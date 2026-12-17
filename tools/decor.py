"""Map-specific light decorations built from the map's own geometry.

trunk_lights: find tree trunks (palm trunks, bark) baked into the BSP and wind a
spiral string of fairy lights up each one, following the trunk's lean.
"""
import io
import math
import re

import numpy as np
from PIL import Image

import md3
import props
from bsp import ALL_MODELS, ent_get
from md3 import transform

TRUNK = r"palm_trunk|trunk|bark"


def find_trunks(bsp, pattern=TRUNK, min_height=100.0, merge_dist=48.0):
    """Return a list of trunks, each an (N,3) array of its vertices (world space)."""
    rx = re.compile(pattern, re.I)
    idx = [i for i, s in enumerate(bsp.shaders) if rx.search(s.name)]
    pieces = []
    for s in bsp.surfaces:
        if int(s["shader"]) in idx:
            v = bsp.drawverts[s["firstVert"]:s["firstVert"] + s["numVerts"]]["xyz"].astype(np.float64)
            if len(v):
                pieces.append(v)
    # merge surfaces that belong to the same tree (overlapping footprints)
    trunks = []
    for v in pieces:
        lo, hi = v.min(0), v.max(0)
        for t in trunks:
            tlo, thi = t["lo"], t["hi"]
            if (lo[0] - merge_dist <= thi[0] and tlo[0] - merge_dist <= hi[0] and
                    lo[1] - merge_dist <= thi[1] and tlo[1] - merge_dist <= hi[1] and
                    lo[2] - merge_dist <= thi[2] and tlo[2] - merge_dist <= hi[2]):
                t["v"] = np.vstack([t["v"], v])
                t["lo"], t["hi"] = np.minimum(tlo, lo), np.maximum(thi, hi)
                break
        else:
            trunks.append({"v": v, "lo": lo, "hi": hi})
    return [t["v"] for t in trunks if t["hi"][2] - t["lo"][2] >= min_height]


def centerline(verts, slice_h=20.0):
    """Trunk centre and radius per height slice: (z, cx, cy, r) rows, bottom to top."""
    z0, z1 = verts[:, 2].min(), verts[:, 2].max()
    rows = []
    for z in np.arange(z0, z1, slice_h):
        sel = verts[(verts[:, 2] >= z) & (verts[:, 2] < z + slice_h)]
        if len(sel) < 3:
            continue
        c = sel[:, :2].mean(0)
        r = np.linalg.norm(sel[:, :2] - c, axis=1).mean()
        rows.append((z + slice_h / 2, c[0], c[1], r))
    return np.array(rows)


def top_hit(bsp, x, y, z_start=16000, z_end=-16000):
    """(height, shader) of the highest visible solid surface at (x, y), skipping sky / common."""
    z = z_start
    for _ in range(10):
        f, p, n, sh = bsp.trace((x, y, z), (x, y, z_end), 1)
        if f >= 1.0:
            return None, None
        if "sky" not in sh and "common/" not in sh:
            return p[2], sh
        z = p[2] - 2
        while z > z_end and bsp.trace((x, y, z), (x, y, z - 31), 1)[0] < 1.0:
            z -= 32
    return None, None


def _grid(bsp, region, step):
    x0, y0, x1, y1 = region
    xs, ys = np.arange(x0, x1, step), np.arange(y0, y1, step)
    H = np.full((len(ys), len(xs)), np.nan)
    S = np.empty((len(ys), len(xs)), dtype=object)
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            h, sh = top_hit(bsp, x, y)
            if h is not None:
                H[j, i], S[j, i] = h, sh
    return xs, ys, H, S


def _chains(points, link):
    """Greedy nearest-neighbour chaining of 2D/3D points into polylines."""
    pts = [np.asarray(p, float) for p in points]
    left = set(range(len(pts)))
    chains = []
    while left:
        cur = [left.pop()]
        for direction in (0, 1):
            while True:
                tip = pts[cur[-1] if direction == 0 else cur[0]]
                best, bd = None, link
                for k in left:
                    d = np.linalg.norm(pts[k][:2] - tip[:2])
                    if d < bd:
                        best, bd = k, d
                if best is None:
                    break
                left.discard(best)
                if direction == 0:
                    cur.append(best)
                else:
                    cur.insert(0, best)
        chains.append(np.array([pts[k] for k in cur]))
    return chains


SLOPPY_CHANCE = 0.3  # share of short strings hung by their two ends only (see _swag_string)


def _rng_at(p, salt=0):
    """Deterministic per-object random generator keyed on its position."""
    return np.random.default_rng([int(round(p[0])) & 0xffffffff, int(round(p[1])) & 0xffffffff, salt])


def _scheme(rng, kinds):
    """A colour sequence for one string: rotated, shuffled, or a one/two-colour theme."""
    r = rng.random()
    if r < 0.4:
        off = int(rng.integers(len(kinds)))
        return kinds[off:] + kinds[:off]
    if r < 0.6:
        k = list(kinds)
        rng.shuffle(k)
        return k
    themes = [["light_gold"], ["light_red", "light_green"], ["light_blue", "light_gold"],
              ["light_red", "light_gold"], ["light_red", "light_green", "light_gold"]]
    return [k for k in themes[int(rng.integers(len(themes)))] if k in kinds] or kinds


def _swag_string(points, hook_every, sag, bulb_spacing, kinds, light_size=20, bulb_r=1.8, rng=None,
                 sloppy=SLOPPY_CHANCE, sloppy_max_len=300.0, max_droop=36.0):
    """A light string through `points` (world), sagging between hooks. Returns (origin, meshes, bulbs).
    Hooks are every `hook_every` units, or at each of `points` when it is None (draped over branches).
    With `rng`, the colours, sag per swag and bulb spacing vary so strings don't look stamped out,
    and a short, fairly level run is now and then hung sloppily: only its two ends are hooked, one
    a little lower than the other, and the whole run droops between them (up to `max_droop`)."""
    seg = np.linalg.norm(np.diff(points, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seg)])
    total = cum[-1]
    s = np.linspace(0, total, max(4, int(total / 12)))  # wire knots; finer bloats the models
    if hook_every is not None:  # knots on the hooks too, so the swags keep their sharp tops
        s = np.union1d(s, np.arange(0, total, hook_every))
    path = np.stack([np.interp(s, cum, points[:, k]) for k in range(3)], -1)
    if hook_every is None:
        swag = np.clip(np.searchsorted(cum, s, side="right") - 1, 0, len(seg) - 1)
        t = (s - cum[swag]) / np.maximum(seg[swag], 1e-6)
        span = seg[swag] / 100.0  # longer reaches droop further
    else:
        swag = (s // hook_every).astype(int)
        t = (s % hook_every) / hook_every
        span = 1.0
    if rng is not None:
        kinds = _scheme(rng, kinds)
        bulb_spacing *= rng.uniform(0.85, 1.2)
        sag = sag * rng.uniform(0.6, 1.4, swag.max() + 1)[swag]
        # drawn last so strings that stay neat come out exactly as before
        if (hook_every is not None and total <= sloppy_max_len and np.ptp(points[:, 2]) < 24
                and rng.random() < sloppy):
            u = s / max(total, 1e-6)
            z0, z1 = points[0, 2], points[-1, 2]
            low = rng.uniform(5, 14)
            z0, z1 = (z0 - low, z1) if rng.random() < 0.5 else (z0, z1 - low)
            droop = min(max_droop, total * rng.uniform(0.12, 0.18))
            path[:, 2] = z0 + (z1 - z0) * u - droop * 4 * u * (1 - u)
            sag, t = 0.0, u
    path[:, 2] -= sag * span * 4 * t * (1 - t)
    origin = path.mean(0)
    local = path - origin
    parts = [([md3.tube(props._sh("wire"), [tuple(p) for p in local], 0.8, 3, 1 / 20.0)], None)]
    pc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(local, axis=0), axis=1))])
    bulbs = []
    for i, d in enumerate(np.arange(bulb_spacing / 2, pc[-1], bulb_spacing)):
        p = np.array([np.interp(d, pc, local[:, k]) for k in range(3)]) - [0, 0, 2.5]
        kind = kinds[i % len(kinds)]
        parts.append(([md3.bulb(props.bulb_shader(kind), bulb_r)], transform(offset=tuple(p))))
        parts.append(([md3.sprite_quad(props._sh(kind), light_size)], transform(offset=tuple(p))))
        bulbs.append((*(p + origin), *props.LIGHTS[kind][0], 0.6))
    return origin, props.collect(parts), bulbs


def _split_long(chain, max_len=700.0):
    """Split a polyline into pieces short enough for one MD3 (coords within +-511)."""
    out, cur, length = [], [chain[0]], 0.0
    for a, b in zip(chain, chain[1:]):
        length += np.linalg.norm(b - a)
        cur.append(b)
        if length >= max_len:
            out.append(np.array(cur))
            cur, length = [b], 0.0
    if len(cur) > 1:
        out.append(np.array(cur))
    return out


def outline_light_models(bsp, cfg, log=print):
    """Light strings along the top edges of buildings / walls inside cfg['regions'].
    An edge is where the top surface drops by more than min_drop to the next cell.
    cfg['exclude'] is an optional list of [x0, y0, x1, y1] boxes: a string whose centre lies in
    one is dropped (e.g. short straight runs across a pointed wall tip). Other strings are unchanged."""
    kinds = list(props.LIGHTS)
    step = cfg.get("step", 32.0)
    exclude = cfg.get("exclude", [])
    pieces, bulbs = [], []
    for region in cfg["regions"]:
        xs, ys, H, S = _grid(bsp, region, step)
        Hf = np.nan_to_num(H, nan=-1e9)
        # fill crenel gaps so battlements read as one wall top
        Hm = Hf.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                Hm = np.maximum(Hm, np.roll(np.roll(Hf, dy, 0), dx, 1))
        pts = []
        drop = cfg.get("min_drop", 150.0)
        for j in range(1, len(ys) - 1):
            for i in range(1, len(xs) - 1):
                h = Hm[j, i]
                if h < -1e8 or Hf[j, i] < h - 40:  # only cells that are themselves on the top
                    continue
                for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    if h - Hf[j + dj, i + di] > drop:
                        pts.append((xs[i] + di * step * 0.5, ys[j] + dj * step * 0.5, h - 6))
                        break
        # thin to one point per ~step so chains are clean
        thin = {}
        for p in pts:
            thin.setdefault((int(p[0] // step), int(p[1] // step)), p)
        # chains link edge points by XY distance only, so where a roof edge meets a lower
        # wall top (buttresses, a porch, a stepped gable) one chain would run straight down
        # the wall or across open air: cut it wherever neighbouring points differ in height
        max_step = cfg.get("max_step", 64.0)
        for whole in _chains(list(thin.values()), step * 1.8):
            cuts = np.nonzero(np.abs(np.diff(whole[:, 2])) > max_step)[0] + 1
            for chain in np.split(whole, cuts):
                if len(chain) < cfg.get("min_points", 5):
                    continue
                cx, cy = chain[:, :2].mean(0)
                if any(x0 <= cx <= x1 and y0 <= cy <= y1 for x0, y0, x1, y1 in exclude):
                    continue
                for piece in _split_long(chain):
                    origin, meshes, b = _swag_string(piece, cfg.get("hook_every", 96.0), cfg.get("sag", 12.0),
                                                     cfg.get("spacing", 14.0), kinds, rng=_rng_at(piece[0], 1))
                    pieces.append((origin, 0.0, meshes))
                    bulbs += b
    log("outline lights: %d strings (%d bulbs)" % (len(pieces), len(bulbs)))
    return pieces, bulbs


def ring_wall_light_models(bsp, cfg, log=print):
    """Light strings along the outer top edge of circular ring walls (Minas Tirith style).
    For each ring radius, walk around the circle and look along each radial line for the
    biggest outward drop: that is the wall's outer edge."""
    kinds = list(props.LIGHTS)
    cx, cy = cfg.get("center", [0, 0])
    tol, rstep = cfg.get("ring_tol", 260.0), cfg.get("radial_step", 16.0)
    arc, drop = cfg.get("arc_step", 32.0), cfg.get("min_drop", 150.0)
    pieces, bulbs = [], []
    for r in cfg["rings"]:
        ds = np.arange(r - tol, r + tol + 1, rstep)
        n_ang = int(2 * math.pi * r / arc)
        pts = []  # (angle index, point) or None where there is no wall
        for a in range(n_ang):
            th = 2 * math.pi * a / n_ang
            c, s = math.cos(th), math.sin(th)
            h = np.array([top_hit(bsp, cx + c * d, cy + s * d)[0] or np.nan for d in ds], float)
            hf = np.nan_to_num(h, nan=-1e9)
            hm = np.maximum(hf, np.maximum(np.roll(hf, 1), np.roll(hf, -1)))  # bridge crenels
            hm[0], hm[-1] = hf[0], hf[-1]
            gaps = hm[:-1] - hf[1:]
            k = int(np.argmax(gaps))
            if gaps[k] < drop or hm[k] < -1e8 or hf[k + 1] < -1e8:  # no drop into the void
                pts.append(None)
                continue
            # refine to the exact edge, then hang the string just outside the face
            lo_d, hi_d, cut = ds[k], ds[k + 1], hm[k] - gaps[k] * 0.5
            for _ in range(4):
                mid = (lo_d + hi_d) / 2
                hz = top_hit(bsp, cx + c * mid, cy + s * mid)[0]
                if hz is not None and hz > cut:
                    lo_d = mid
                else:
                    hi_d = mid
            d = hi_d + cfg.get("offset", 5.0)
            pts.append(np.array([cx + c * d, cy + s * d, hm[k] - 6]))
        # the ring's walls share one height band; edges far off it are mountain or rooftops
        zs = [p[2] for p in pts if p is not None]
        if zs:
            zmed = float(np.median(zs))
            pts = [p if p is not None and abs(p[2] - zmed) <= cfg.get("z_tol", 250.0) else None for p in pts]
        # chain neighbouring angles; break at gaps, sudden jumps (towers, gates) and wherever
        # the drooping string between two points would pass through masonry (wall corners)
        sag = cfg.get("sag", 14.0)

        def blocked(p, q):
            for dz in (0.0, sag, sag * 1.4 + 3.0):  # strings sag up to 1.4x (see _swag_string)
                a, b = p - [0, 0, dz], q - [0, 0, dz]
                if bsp.trace(tuple(a), tuple(b), 1)[0] < 1.0 or bsp.trace(tuple(b), tuple(a), 1)[0] < 1.0:
                    return True
            return False

        chain = []
        for p in pts + [None]:
            if p is not None and chain and (abs(p[2] - chain[-1][2]) > cfg.get("max_step_z", 48.0) or
                                            np.linalg.norm(p[:2] - chain[-1][:2]) > arc * 2.5 or
                                            blocked(chain[-1], p)):
                p_break, p = p, None
            else:
                p_break = None
            if p is None:
                if len(chain) >= cfg.get("min_points", 4):
                    for piece in _split_long(np.array(chain)):
                        origin, meshes, b = _swag_string(piece, cfg.get("hook_every", 96.0), cfg.get("sag", 14.0),
                                                         cfg.get("spacing", 16.0), kinds, rng=_rng_at(piece[0], 2))
                        pieces.append((origin, 0.0, meshes))
                        bulbs += b
                chain = [p_break] if p_break is not None else []
            else:
                chain.append(p)
    log("ring wall lights: %d strings (%d bulbs)" % (len(pieces), len(bulbs)))
    return pieces, bulbs


def _spline_chains(bsp, name_rx):
    """The vehicle route(s) as polylines: info_train_spline_main entities whose targetname
    matches, followed along their target links."""
    rx = re.compile(name_rx)
    nodes = {}
    for e in bsp.find(classname="info_train_spline_main"):
        name = ent_get(e, "targetname", "")
        if rx.search(name):
            nodes[name] = (np.array([float(v) for v in ent_get(e, "origin").split()]), ent_get(e, "target"))
    targeted = {t for _, t in nodes.values() if t in nodes}
    chains = []
    for start in [n for n in nodes if n not in targeted] or list(nodes)[:1]:
        cur, seen = [], set()
        while start in nodes and start not in seen:
            seen.add(start)
            cur.append(nodes[start][0])
            start = nodes[start][1]
        if len(cur) > 1:
            chains.append(np.array(cur))
    return chains


def _spline_posts(bsp, cfg, spacing):
    """Posts both sides of a vehicle route at `half_width` from its centre line. A post is
    dropped where the ground there isn't road height, where something (a wall, a gate)
    stands between it and the road, or where the road is roofed over (tunnels, arches).
    Returns (posts, pairs of post indices to string together)."""
    half = cfg.get("half_width", 180.0)
    posts, pairs = [], []
    for chain in _spline_chains(bsp, cfg["spline"]):
        seg = np.linalg.norm(np.diff(chain[:, :2], axis=0), axis=1)
        cum = np.concatenate([[0], np.cumsum(seg)])
        for side in (1, -1):
            prev = None
            for s in np.arange(spacing / 2, cum[-1], spacing):
                c = np.array([np.interp(s, cum, chain[:, k]) for k in range(3)])
                a = np.array([np.interp(min(s + 24, cum[-1]), cum, chain[:, k]) for k in range(2)])
                b = np.array([np.interp(max(s - 24, 0), cum, chain[:, k]) for k in range(2)])
                t = (a - b) / (np.linalg.norm(a - b) + 1e-9)
                n = np.array([-t[1], t[0]]) * side
                rng = _rng_at(c, 6 + side)
                p = None
                for w in (half, half * 0.85):
                    q = c[:2] + n * w * rng.uniform(0.95, 1.05)
                    hc, _ = top_hit(bsp, c[0], c[1])
                    h, sh = top_hit(bsp, q[0], q[1])
                    if hc is None or h is None or abs(hc - c[2]) > 40 or abs(h - c[2]) > 40:
                        continue
                    if bsp.trace((c[0], c[1], c[2] + 32), (q[0], q[1], h + 32), 1 | ALL_MODELS)[0] < 1.0:
                        continue
                    p = np.array([q[0], q[1], h])
                    break
                if p is None:
                    prev = None
                    continue
                if any(np.linalg.norm(p[:2] - o[:2]) < spacing * 0.5 for o in posts):
                    prev = None
                    continue
                posts.append(p)
                if prev is not None and abs(posts[prev][2] - p[2]) < 48:
                    pairs.append((prev, len(posts) - 1))
                prev = len(posts) - 1
    # a lone post with no string to its neighbours looks lost
    keep = sorted({i for pr in pairs for i in pr})
    remap = {old: new for new, old in enumerate(keep)}
    return [posts[i] for i in keep], [(remap[a], remap[b]) for a, b in pairs]


def path_light_models(bsp, cfg, log=print):
    """Short posts with glowing bulbs along both edges of path surfaces (shader regex), or both
    sides of a vehicle route ("spline": targetname regex), linked by drooping light strings."""
    kinds = list(props.LIGHTS)
    spacing = cfg.get("post_spacing", 200.0)
    pairs = None
    if cfg.get("spline"):
        posts, pairs = _spline_posts(bsp, cfg, spacing)
    else:
        rx = re.compile(cfg["pattern"], re.I)
        step = cfg.get("step", 48.0)
        region = cfg.get("region") or [float(v) for v in (*bsp.models[0]["mins"][:2], *bsp.models[0]["maxs"][:2])]
        xs, ys, H, S = _grid(bsp, region, step)
        is_path = np.vectorize(lambda s: bool(s) and bool(rx.search(s)))(S)
        edge = []
        for j in range(1, len(ys) - 1):
            for i in range(1, len(xs) - 1):
                if not is_path[j, i]:
                    continue
                for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    nj, ni = j + dj, i + di
                    if not is_path[nj, ni] and not np.isnan(H[nj, ni]) and abs(H[nj, ni] - H[j, i]) < 48:
                        edge.append((xs[i] + di * step * 0.75, ys[j] + dj * step * 0.75, H[nj, ni]))
                        break
        # posts every `post_spacing` along the edges
        posts = []
        for p in edge:
            if all(np.linalg.norm(np.array(p[:2]) - q[:2]) >= spacing for q in posts):
                posts.append(np.array(p))
    post_h = cfg.get("post_height", 52.0)
    pieces, bulbs = [], []
    tops = []
    for p in posts:
        # each post a little different: height, a slight lean, and now and then a coloured lamp
        rng = _rng_at(p, 3)
        h = post_h * rng.uniform(0.8, 1.2)
        lean = rng.normal(0, 1.5, 2)
        top = (lean[0], lean[1], h)
        tops.append(np.array(top))
        kind = "light_gold" if rng.random() < 0.7 else kinds[int(rng.integers(len(kinds)))]
        parts = [([md3.tube(props._sh("wire"), [(0, 0, 0), top], 1.6, 5)], None)]
        lamp = (top[0], top[1], h + 3)
        parts.append(([md3.sphere(props.bulb_shader(kind), rng.uniform(3.0, 4.2), 8, 6)], transform(offset=lamp)))
        parts.append(([md3.sprite_quad(props._sh(kind), 40)], transform(offset=lamp)))
        bulbs.append((p[0] + lamp[0], p[1] + lamp[1], p[2] + lamp[2], *props.LIGHTS[kind][0], 1.5))
        pieces.append((p, 0.0, props.collect(parts)))
    # strings between neighbouring posts on the same side (close, similar height)
    if pairs is None:
        pairs = []
        for a in range(len(posts)):
            for b in range(a + 1, len(posts)):
                d = np.linalg.norm(posts[a][:2] - posts[b][:2])
                mid = (posts[a][:2] + posts[b][:2]) / 2
                mi, mj = int(round((mid[0] - xs[0]) / step)), int(round((mid[1] - ys[0]) / step))
                crosses = 0 <= mj < len(ys) and 0 <= mi < len(xs) and is_path[mj, mi]
                if d < spacing * 1.6 and abs(posts[a][2] - posts[b][2]) < 64 and not crosses:
                    pairs.append((a, b))
    done = set()
    for a, b in pairs:
        d = np.linalg.norm(posts[a][:2] - posts[b][:2])
        if d > spacing * 1.6:
            continue
        done.add((a, b))
        ends = np.array([posts[a] + tops[a] - [0, 0, 2], posts[b] + tops[b] - [0, 0, 2]])
        origin, meshes, bl = _swag_string(ends, d + 1, cfg.get("sag", 16.0), 16.0, kinds, 18, 1.5,
                                          rng=_rng_at(posts[a] + posts[b], 4), max_droop=post_h * 0.5)
        pieces.append((origin, 0.0, meshes))
        bulbs += bl
    log("path lights: %d posts, %d strings, %d bulbs" % (len(posts), len(done), len(bulbs)))
    return pieces, bulbs


def _alpha_mask(lib, name, cache={}):
    """(H, W) bool: where a shader's image is opaque (alpha >= 0.5). None without alpha / image."""
    key = (id(lib), name)
    if key not in cache:
        mask = None
        block = lib.blocks.get(name.lower(), "") if lib else ""
        m = (re.search(r"implicit\w*\s+(\S+)", block, re.I) or
             re.search(r"^\s*(?:map|clampmap)\s+(?!\$)(\S+)", block, re.I | re.M))
        path = name if not m or m.group(1) == "-" else re.sub(r"\.(tga|jpg)$", "", m.group(1), flags=re.I)
        data = lib.read(path) if lib else None
        if data:
            try:
                im = Image.open(io.BytesIO(data))
                if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
                    mask = np.asarray(im.convert("RGBA"))[:, :, 3] >= 128
            except Exception:
                pass
        cache[key] = mask
    return cache[key]


def _foliage_points(bsp, pattern, lib):
    """Points over the visible leaves of every surface matching `pattern`, one (N,3) array per
    surface: each triangle sampled in proportion to its area, keeping samples where the texture
    is opaque. The vertices alone mislead: a deciduous crown is a few big cards whose see-through
    corners reach well above and outside the leaves, so a string hung on them floats."""
    rx = re.compile(pattern, re.I)
    idx = np.frombuffer(bsp.raw["drawindexes"], "<i4")
    bary, out = {}, []
    for s in bsp.surfaces:
        name = bsp.shaders[int(s["shader"])].name
        if not rx.search(name) or s["numIndexes"] < 3:
            continue
        dv = bsp.drawverts[s["firstVert"]:s["firstVert"] + s["numVerts"]]
        tri = idx[s["firstIndex"]:s["firstIndex"] + s["numIndexes"]].reshape(-1, 3)
        xyz, st = dv["xyz"].astype(np.float64)[tri], dv["st"].astype(np.float64)[tri]
        area = np.linalg.norm(np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0]), axis=1) / 2
        order = np.clip(np.sqrt(area) / 24, 0, 6).astype(int)
        mask = _alpha_mask(lib, name)
        pts = []
        for k in np.unique(order):
            if k not in bary:  # lattice strictly inside the triangle (never its corners)
                ij = np.array([(i, j, k - i - j) for i in range(k + 1) for j in range(k + 1 - i)], float)
                bary[k] = (ij + 1 / 3) / (k + 1)
            sel = order == k
            p = np.einsum("mk,tkd->tmd", bary[k], xyz[sel]).reshape(-1, 3)
            if mask is not None:
                uv = np.einsum("mk,tkd->tmd", bary[k], st[sel]).reshape(-1, 2)
                h, w = mask.shape
                p = p[mask[np.floor(uv[:, 1] * h).astype(int) % h, np.floor(uv[:, 0] * w).astype(int) % w]]
            pts.append(p)
        pts = np.vstack(pts)
        if len(pts):
            out.append(pts)
    return out


def _tree_envelope(near, c, na=24, q=0.95):
    """Smoothed outline of a tree's foliage from sample points on its leaves: (zs, R) where R[i, j]
    is the radius at height zs[i] and angle 2*pi*j/na. Each cell takes a weighted q-percentile
    radius (the silhouette, less a few stray points) over a wide kernel in height and angle, thin
    cells lean on the all-round profile, and the grid is smoothed in both directions."""
    rel = near[:, :2] - c
    ang, rad, z = np.arctan2(rel[:, 1], rel[:, 0]), np.linalg.norm(rel, axis=1), near[:, 2]
    z0, z1 = np.percentile(z, 3), np.percentile(z, 97)
    zs = np.linspace(z0, z1, max(5, int((z1 - z0) / 40)))
    angs = np.linspace(0, 2 * math.pi, na, endpoint=False)
    order = np.argsort(rad)
    rs = rad[order]
    wz = np.exp(-(((zs[:, None] - z[None]) / max(10.0, (z1 - z0) * 0.1)) ** 2))[:, order]
    da = np.abs((ang[None] - angs[:, None] + math.pi) % (2 * math.pi) - math.pi)
    wa = np.exp(-((da / 0.55) ** 2))[:, order]

    def wpct(w):
        cw = np.cumsum(w, -1)
        idx = np.argmax(cw / np.maximum(cw[..., -1:], 1e-9) >= q, axis=-1)
        return rs[idx], cw[..., -1]
    Rz, _ = wpct(wz)
    R, weight = wpct(wz[:, None, :] * wa[None, :, :])
    k = np.clip(weight / 3.0, 0, 1)  # cells with fewer than ~3 vertices' worth of weight
    R = k * R + (1 - k) * Rz[:, None]
    R = 0.65 * R + 0.35 * Rz[:, None]  # keep the loop roundish however lumpy the cards are
    for _ in range(2):
        R = (np.roll(R, 1, 1) + 2 * R + np.roll(R, -1, 1)) / 4
        R[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4
    return zs, R


def _branch_drapes(cl, branch, cfg, rng, kinds):
    """One light string wound round a tree the way a person would do it: starting near the top,
    round and round down to the skirt, the wire resting on the outline of the foliage a little
    inside the branch tips, each row a fairly even distance below the last, sagging between
    hooks. Returns [(origin, meshes, bulbs)]."""
    c = cl[:, 1:3].mean(0)
    if len(branch) < 20:  # no foliage of its own (a palm, a bare trunk)
        return []
    rad = np.linalg.norm(branch[:, :2] - c, axis=1)
    near = branch[rad < min(cfg.get("radius", 360.0), np.percentile(rad, 90) * 1.6 + 1)]
    if len(near) < 20:
        return []
    zs, R = _tree_envelope(near, c, q=cfg.get("percentile", 0.95))
    na = R.shape[1]
    Rz = R.mean(1)
    z_lo = zs[0] + (zs[-1] - zs[0]) * 0.06
    # stop where the tree gets too thin to hold a loop (a pine's bare tip)
    thr = max(30.0, 0.18 * Rz.max())
    i = np.nonzero(Rz >= thr)[0].max()
    z_hi = zs[i] if i == len(zs) - 1 else np.interp(thr, [Rz[i + 1], Rz[i]], [zs[i + 1], zs[i]])
    if z_hi - z_lo < 40:
        return []

    def env(z, a):
        i = np.clip(np.interp(z, zs, np.arange(len(zs))), 0, len(zs) - 1)
        j = (a % (2 * math.pi)) / (2 * math.pi) * na
        i0, j0 = int(i), int(j) % na
        fi, fj = i - int(i), j - int(j)
        i1 = min(i0 + 1, len(zs) - 1)
        row = R[i0] * (1 - fi) + R[i1] * fi
        return row[j0] * (1 - fj) + row[(j0 + 1) % na] * fj
    lo, hi = cfg.get("loops", (3, 5))
    pitch = (z_hi - z_lo) / int(rng.integers(lo, hi + 1))
    level = 0.0 if rng.random() < 0.45 else rng.uniform(0.6, 0.75)  # steady spiral or level rows
    sign = 1 if rng.random() < 0.5 else -1
    inset, reach = rng.uniform(0.84, 0.94), rng.uniform(55, 75)
    a, s, hooks = rng.uniform(0, 2 * math.pi), 0.0, []
    while True:
        z = z_hi - props.string_height(s, pitch, level)
        if z < z_lo:
            break
        r = env(z, a) * inset * rng.uniform(0.96, 1.04)
        hooks.append((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, z + rng.uniform(-4, 4)))
        step = np.clip(reach / max(r, 1.0), 0.2, 1.2)  # about an arm's reach round the tree
        a += sign * step
        s += step / (2 * math.pi)
    if len(hooks) < 5:
        return []
    return [_swag_string(np.array(hooks), None, cfg.get("sag", 14.0), cfg.get("spacing", 16.0),
                         kinds, 22, 1.8, rng=rng)]


def trunk_light_models(bsp, cfg, lib=None, log=print):
    """Returns ([(origin, yaw, meshes)], [bulb tuples]) for every trunk found. `lib` (a
    ShaderLibrary) lets the drape read the leaf textures' alpha to find the visible foliage."""
    trunks = find_trunks(bsp, cfg.get("pattern", TRUNK), cfg.get("min_height", 100.0))
    kinds = list(props.LIGHTS)
    pieces, bulbs = [], []
    drape = cfg.get("drape")
    lines = [cl for cl in (centerline(v) for v in trunks) if len(cl) >= 3]
    owner = branch = None
    if drape and lines:
        centres = np.array([cl[:, 1:3].mean(0) for cl in lines])
        mids = np.array([(cl[0, 0] + cl[-1, 0]) / 2 for cl in lines])
        branch, owner = [], []
        for p in _foliage_points(bsp, drape["pattern"], lib):
            lo, hi = p.min(0), p.max(0)
            mid = (lo[:2] + hi[:2]) / 2
            t = np.argmin(np.linalg.norm(centres - mid, axis=1))
            # a bush at the foot of a tree is the same leaf model, and a crown over some other kind
            # of trunk has none of its own: foliage counts only with a trunk standing inside its
            # footprint that it reaches the upper half of
            if hi[2] < mids[t] or np.linalg.norm(centres[t] - mid) > np.linalg.norm(hi[:2] - lo[:2]) / 2:
                continue
            branch.append(p)
            # each leaf point belongs to the nearest trunk, so loops never reach a neighbour's tree
            owner.append(np.argmin(np.linalg.norm(p[:, None, :2] - centres[None], axis=2), axis=1))
        if branch:
            branch, owner = np.vstack(branch), np.concatenate(owner)
        else:
            branch = None
    per_100 = cfg.get("turns_per_100", 1.2)
    spacing = cfg.get("spacing", 12.0)
    wrapped = 0
    for ti, cl in enumerate(lines):
        if branch is not None:
            for o, meshes, b in _branch_drapes(cl, branch[owner == ti], drape, _rng_at(cl[0, 1:3], 7), kinds):
                pieces.append((o, 0.0, meshes))
                bulbs += b
        if not cfg.get("wrap", True):  # loops over the branches only, trunk left bare
            continue
        wrapped += 1
        # every tree wrapped by hand: its own direction, tightness, start angle, how high the
        # string reaches, a little unevenness in the winding, colours and bulb spacing
        rng = _rng_at(cl[0, 1:3], 5)
        turns = per_100 * rng.uniform(0.7, 1.4) * (1 if rng.random() < 0.5 else -1)
        # stop below the crown: palm trunks thin out where the fronds start
        z_lo, z_hi = cl[0, 0] + 6 + rng.uniform(0, 14), cl[-1, 0] - cfg.get("top_margin", 16)
        z_hi -= rng.uniform(0, 0.2) * (z_hi - z_lo)
        zs = np.linspace(z_lo, z_hi, max(30, int((z_hi - z_lo) / 5)))
        cx = np.interp(zs, cl[:, 0], cl[:, 1])
        cy = np.interp(zs, cl[:, 0], cl[:, 2])
        rr = np.interp(zs, cl[:, 0], cl[:, 3]) + 2.5
        ang = (rng.uniform(0, 2 * math.pi) + 2 * math.pi * turns * (zs - z_lo) / 100.0 +
               0.45 * np.sin((zs - z_lo) / rng.uniform(18, 45) + rng.uniform(0, 2 * math.pi)))
        path = np.stack([cx + np.cos(ang) * rr, cy + np.sin(ang) * rr, zs], 1)
        origin = np.array([cx[0], cy[0], z_lo])
        local = path - origin
        parts = [([md3.tube(props._sh("wire"), [tuple(p) for p in local], 0.7, 3, 1 / 20.0)], None)]
        cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(local, axis=0), axis=1))])
        tree_kinds = _scheme(rng, kinds)
        for i, s in enumerate(np.arange(3, cum[-1], spacing * rng.uniform(0.85, 1.25))):
            p = np.array([np.interp(s, cum, local[:, k]) for k in range(3)])
            kind = tree_kinds[i % len(tree_kinds)]
            parts.append(([md3.bulb(props.bulb_shader(kind), 1.8)], transform(offset=tuple(p))))
            parts.append(([md3.sprite_quad(props._sh(kind), 22)], transform(offset=tuple(p))))
            bulbs.append((*(p + origin), *props.LIGHTS[kind][0], 0.6))
        pieces.append((origin, 0.0, props.collect(parts)))
    log("trunk lights: wrapped %d trunks, %d draped strings (%d bulbs)" %
        (wrapped, len(pieces) - wrapped, len(bulbs)))
    return pieces, bulbs
