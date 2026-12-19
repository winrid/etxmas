"""Find round / polygonal towers in a compiled map and string big light lines from them.

Towers are found by voting: every vertical face votes for possible tower centres
behind it (along its inward normal, at several radii). A real tower gets votes
from faces pointing in many different directions at one consistent radius;
flat walls only ever vote along a line.
"""
import math

import numpy as np

import md3
import props
from md3 import transform


def _span(dbins):
    """Angular extent (degrees) covered by a set of 15-degree direction bins."""
    b = sorted(dbins)
    gaps = [(b[(i + 1) % len(b)] - b[i]) % 24 for i in range(len(b))]
    return (24 - max(gaps)) * 15 if len(b) > 1 else 0


def find_towers(bsp, r_min=96, r_max=420, cell=24, min_dirs=5, min_span=135, log=print):
    """Towers half-buried in a wall only show their outer half, so we need >= min_dirs
    face directions spanning >= min_span degrees (rectangular buildings only show 4)."""
    w = bsp.models[0]
    idx = np.frombuffer(bsp.raw["drawindexes"], "<i4")
    cents, norms, zlo, zhi = [], [], [], []
    for si in range(w["firstSurface"], w["firstSurface"] + w["numSurfaces"]):
        s = bsp.surfaces[si]
        if s["type"] != 1:
            continue
        sh = bsp.shaders[s["shader"]]
        if not (sh.cflags & 1) or sh.sflags & 0x84:
            continue
        v = bsp.drawverts[s["firstVert"]:s["firstVert"] + s["numVerts"]]
        n = v["normal"].mean(0)
        if abs(n[2]) > 0.1 or np.ptp(v["xyz"][:, 2]) < 64:
            continue
        n = np.array([n[0], n[1]]) / (np.hypot(n[0], n[1]) + 1e-9)
        c = v["xyz"].mean(0)
        cents.append(c[:2]); norms.append(n); zlo.append(v["xyz"][:, 2].min()); zhi.append(v["xyz"][:, 2].max())
    cents, norms = np.array(cents), np.array(norms)
    zlo, zhi = np.array(zlo), np.array(zhi)
    radii = np.arange(r_min, r_max + 1, 8)
    raw = {}
    for i in range(len(cents)):
        dbin = int((math.degrees(math.atan2(norms[i][1], norms[i][0])) + 360) % 360 // 15)
        for r in radii:
            p = cents[i] - norms[i] * r
            key = (int(p[0] // cell), int(p[1] // cell))
            raw.setdefault(key, []).append((dbin, r, i))
    # pool each cell with its neighbours so votes split across a cell boundary still count
    votes = {}
    for (kx, ky) in raw:
        pooled = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                pooled.extend(raw.get((kx + dx, ky + dy), ()))
        votes[(kx, ky)] = pooled
    towers = []
    for key, vs in votes.items():
        dirs = {d for d, _, _ in vs}
        if len(dirs) < min_dirs:
            continue
        rs = np.array([r for _, r, _ in vs])
        r_med = np.median(rs)
        good = [(d, r, i) for d, r, i in vs if abs(r - r_med) < 24]
        gd = {d for d, _, _ in good}
        if len(gd) < min_dirs or _span(gd) < min_span:
            continue
        faces = sorted({i for _, _, i in good})
        towers.append(dict(xy=np.mean(cents[faces] - norms[faces] * np.array([[r_med]]), axis=0),
                           r=float(r_med), dirs=len({d for d, _, _ in good}),
                           zlo=float(zlo[faces].min()), zhi=float(zhi[faces].max())))
    # merge neighbouring cells that found the same tower
    towers.sort(key=lambda t: -t["dirs"])
    merged = []
    for t in towers:
        if any(np.hypot(*(m["xy"] - t["xy"])) < max(m["r"], t["r"]) for m in merged):
            continue
        merged.append(t)
    log("  towers: %d candidates from %d vertical faces" % (len(merged), len(cents)))
    return merged


def top_height(bsp, x, y, z_start=16000, z_end=-16000):
    """Height of the highest visible solid surface at (x, y), skipping sky / caulk brushes."""
    z = z_start
    for _ in range(10):
        f, p, n, sh = bsp.trace((x, y, z), (x, y, z_end), 1)
        if f >= 1.0:
            return None
        if "sky" not in sh and "common/" not in sh:
            return p[2]
        z = p[2] - 2
        while z > z_end and bsp.trace((x, y, z), (x, y, z - 31), 1)[0] < 1.0:
            z -= 32
    return None


def _curve(p0, p1, sag, n=48):
    t = np.linspace(0, 1, n)[:, None]
    pts = p0 + (p1 - p0) * t
    pts[:, 2] -= sag * 4 * t[:, 0] * (1 - t[:, 0])
    return pts


def plan_line(bsp, tower, center, cfg, why=None):
    """From a tower top, find the next wall inward and return the light-line points or None.
    `why` (optional list) collects the reason each attempted direction was rejected."""
    why = why if why is not None else []
    c = np.asarray(center, float)
    t_xy = tower["xy"]
    t_top = top_height(bsp, *t_xy)
    if t_top is None:
        return None
    base_dir = (c - t_xy) / (np.linalg.norm(c - t_xy) + 1e-9)
    for turn in (0, 8, -8, 16, -16):
        a = math.radians(turn)
        d = np.array([base_dir[0] * math.cos(a) - base_dir[1] * math.sin(a),
                      base_dir[0] * math.sin(a) + base_dir[1] * math.cos(a)])
        # start above the battlements, not inside them
        start = np.array([*(t_xy + d * (tower["r"] * 0.6)), max(t_top, tower["zhi"]) + 20])
        prev = None
        end = None
        for dist in np.arange(tower["r"] + 160, cfg.get("max_span", 2200), 32):
            q = t_xy + d * dist
            h = top_height(bsp, *q)
            if h is None:
                prev = None
                continue
            if prev is not None and h - prev > cfg.get("min_rise", 140):
                # found the face of the next wall up; land on its top edge
                tops = [top_height(bsp, *(q + d * k)) for k in (8, 32, 64)]
                tops = [v for v in tops if v is not None]
                end = np.array([*(q + d * 12), max(tops) + 16])
                break
            prev = h
        if end is None:
            why.append("no wall")
            continue
        if abs(end[2] - start[2]) > 0.9 * np.linalg.norm(end[:2] - start[:2]):
            why.append("too steep")  # light lines hang across, not straight down
            continue
        span = np.linalg.norm(end - start)
        sag = cfg.get("sag", 0.08) * span
        pts = _curve(start, end, sag)
        # keep it well above anyone's head over the open span (the ends sit on masonry,
        # so the first / last stretch is naturally close to a surface)
        horiz = np.linalg.norm(pts[:, :2] - pts[0, :2], axis=1)
        to_end = np.linalg.norm(pts[:, :2] - pts[-1, :2], axis=1)
        mid = (horiz > 220) & (to_end > 220)
        for _ in range(4):
            ground = np.array([top_height(bsp, x, y, z + 4, z - 4000) or -1e9 for x, y, z in pts[mid]])
            if np.all(pts[mid, 2] - ground > cfg.get("clearance", 180)):
                break
            sag *= 0.5
            pts = _curve(start, end, sag)
        else:
            why.append("too low")
            continue
        blocked = None
        for k, (p, q) in enumerate(zip(pts[1:-3], pts[2:-2])):  # landing segments may touch parapets
            if bsp.trace(p, q, 1)[0] < 1.0:
                blocked = k
                break
        if blocked is None:
            return pts
        why.append("blocked@%d/%d" % (blocked, len(pts) - 1))
    return None


def line_models(pts, bulb_spacing=22.0, chunk=700.0):
    """Split a long light line into MD3-sized chunks. Returns [(origin, meshes, bulbs_local)]."""
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seg)])
    total = cum[-1]
    n_chunks = max(1, int(math.ceil(total / chunk)))
    kinds = list(props.LIGHTS)
    out = []
    bulb_i = 0
    for k in range(n_chunks):
        a, b = total * k / n_chunks, total * (k + 1) / n_chunks
        s = np.linspace(a, b, max(4, int((b - a) / 8)))
        path = np.stack([np.interp(s, cum, pts[:, j]) for j in range(3)], -1)
        origin = path.mean(0)
        local = path - origin
        parts = [([md3.tube(props._sh("needles"), [tuple(p) for p in local], 2.2, 6, 1 / 10.0)], None)]
        bulbs = []
        for t in np.arange(a + bulb_spacing / 2, b, bulb_spacing):
            p = np.array([np.interp(t, cum, pts[:, j]) for j in range(3)]) - origin - [0, 0, 4]
            kind = kinds[bulb_i % len(kinds)]
            bulb_i += 1
            parts.append(([md3.bulb(props.bulb_shader(kind), 2.6)], transform(offset=tuple(p))))
            parts.append(([md3.sprite_quad(props._sh(kind), 26)], transform(offset=tuple(p))))
            bulbs.append((p, props.LIGHTS[kind][0]))
        out.append((origin, props.collect(parts), bulbs))
    return out


def _wall_point(bsp, p, toward, max_drop=320):
    """Where a string anchored near p meets its wall: from the other end, trace across to p and
    a little beyond, and stop 4 units short of the first face hit. Above a sloping wall top (a
    pediment, a gable) the trace misses, so it is retried lower until it meets the wall; None
    when there is no wall within max_drop below p."""
    d = p - toward
    d[2] = 0.0
    d /= np.linalg.norm(d) + 1e-9
    for drop in np.arange(0, max_drop + 1, 16):
        q = p - [0, 0, drop]
        f, hit, n, _ = bsp.trace(q - d * 160, q + d * 160, 1)
        if f < 1.0 and n is not None and abs(n[2]) < 0.5:
            return hit - d * 4
    return None


def _span_string(bsp, a, b, sag, cfg, salt):
    """A sagging string from a to b as (pieces, bulbs), or the point where it runs into the map."""
    import decor
    span = np.linalg.norm(b - a)
    pts = _curve(a, b, sag * span, n=max(8, int(span / 16)))
    for p, q in zip(pts[2:-3], pts[3:-2]):
        if bsp.trace(p, q, 1)[0] < 1.0:
            return None, p
    kinds = decor.string_kinds(cfg, pts.mean(0), list(props.LIGHTS))
    pieces, bulbs = [], []
    for piece in decor._split_long(pts, 600.0):
        origin, meshes, b_ = decor._swag_string(piece, None, 0.0, cfg.get("spacing", 16.0), kinds,
                                                rng=decor._rng_at(pts[0], salt))
        pieces.append((origin, 0.0, meshes))
        bulbs += b_
    return (pieces, bulbs), None


def span_models(bsp, cfg, log=print):
    """Festoon strings hung across open space (a square, a canal) between two facades.
    cfg['spans']: [{"from": [x, y, z], "to": [x, y, z], "sag": 0.05}]; each end is pulled onto
    the facade it is near (down a sloping top such as a pediment until it meets it), and `sag`
    is the droop at mid span as a share of the span's length. cfg['canal_spans'] adds strings
    across waterways, see canal_spans. Returns (pieces, bulbs) like decor's light builders."""
    pieces, bulbs, mids = [], [], []
    for i, s in enumerate(cfg.get("spans", [])):
        a0, b0 = np.asarray(s["from"], float), np.asarray(s["to"], float)
        a, b = _wall_point(bsp, a0, b0), _wall_point(bsp, b0, a0)
        if a is None or b is None:
            log("WARNING: span %d: no wall near %s, skipped" % (i, (a0 if a is None else b0).astype(int)))
            continue
        made, hit = _span_string(bsp, a, b, s.get("sag", 0.05), cfg, 7 + i)
        if made is None:
            log("WARNING: span %d from %s to %s runs into the map at %s, skipped"
                % (i, a.astype(int), b.astype(int), hit.astype(int)))
            continue
        pieces += made[0]
        bulbs += made[1]
        mids.append((a + b) / 2)
    log("span lights: %d of %d spans" % (len(mids), len(cfg.get("spans", []))))
    if cfg.get("canal_spans"):
        p, b_ = canal_spans(bsp, dict(cfg["canal_spans"], string_colors=cfg.get("string_colors", [])), mids, log)
        pieces += p
        bulbs += b_
    return pieces, bulbs


def canal_spans(bsp, cfg, taken=(), log=print):
    """Strings across waterways, hung from the buildings on either bank.
    cfg: {"floor": regex of the canal bed's shader, "every": 650 (spacing along the canals),
    "lift": 420 (anchor height above the bed), "skew": 25 (degrees off square across, so they
    don't read as stamped-out rungs), "max_span": 900, "sag": 0.05}. Starting from canal-bed
    cells, it finds the narrowest way across, turns it by +-skew, and keeps it when both ends
    meet a wall that stands at least 24 units above the anchor."""
    import re
    import decor
    floor = re.compile(cfg["floor"], re.I)
    every, lift, max_span = cfg.get("every", 650.0), cfg.get("lift", 420.0), cfg.get("max_span", 900.0)
    m = bsp.models[0]
    xs, ys, H, S = decor._grid(bsp, (m["mins"][0], m["mins"][1], m["maxs"][0], m["maxs"][1]), 64.0)
    bed = [np.array([xs[i], ys[j], H[j, i]]) for j in range(len(ys)) for i in range(len(xs))
           if S[j, i] and floor.search(S[j, i])]
    rng = np.random.default_rng(cfg.get("seed", 3))
    rng.shuffle(bed)
    taken = [np.asarray(t, float) for t in taken]
    pieces, bulbs, made = [], [], 0

    def across(c, ang):
        """Both wall hits from c along ang (degrees), or None."""
        d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0.0])
        ends = []
        for s in (1, -1):
            f, hit, n, _ = bsp.trace(c, c + s * d * max_span, 1)
            if f >= 1.0 or n is None or abs(n[2]) > 0.5:
                return None
            ends.append(hit - s * d * 4)
        return ends

    for c in bed:
        anchor = c + [0, 0, lift]
        if any(np.linalg.norm((anchor - t)[:2]) < every for t in taken):
            continue
        widths = [(np.linalg.norm(e[0] - e[1]), ang) for ang in range(0, 180, 15)
                  for e in [across(anchor, ang)] if e is not None]
        if not widths:
            continue
        _, square = min(widths)
        for skew in sorted((cfg.get("skew", 25), -cfg.get("skew", 25)), key=lambda _: rng.random()):
            ends = across(anchor, square + skew)
            if ends is None or not 150 < np.linalg.norm(ends[0] - ends[1]) < max_span:
                continue
            # each end must hang on a wall, not past the top of a low parapet
            tops = []
            for e in ends:
                inward = (e - anchor) / (np.linalg.norm(e - anchor) + 1e-9)
                tops.append(decor.top_hit(bsp, *(e + inward * 16)[:2], e[2] + 2000, e[2] - 100)[0])
            if any(t is None or t < anchor[2] + 24 for t in tops):
                continue
            mid = (ends[0] + ends[1]) / 2
            got, _ = _span_string(bsp, ends[0], ends[1], cfg.get("sag", 0.05), cfg, 31 + made)
            if got is None:
                continue
            pieces += got[0]
            bulbs += got[1]
            taken.append(mid)
            made += 1
            break
    log("canal spans: %d strings across the water" % made)
    return pieces, bulbs
