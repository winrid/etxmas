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


def find_trunks(bsp, pattern=TRUNK, min_height=100.0, merge_dist=48.0, tris=False):
    """Return a list of trunks, each an (N,3) array of its vertices (world space); with `tris`,
    (vertices, (T,3) triangle indexes into them) pairs instead."""
    rx = re.compile(pattern, re.I)
    idx = [i for i, s in enumerate(bsp.shaders) if rx.search(s.name)]
    indexes = np.frombuffer(bsp.raw["drawindexes"], "<i4")
    pieces = []
    for s in bsp.surfaces:
        if int(s["shader"]) in idx:
            v = bsp.drawverts[s["firstVert"]:s["firstVert"] + s["numVerts"]]["xyz"].astype(np.float64)
            if len(v):
                n = int(s["numIndexes"]) // 3 * 3
                t = indexes[s["firstIndex"]:s["firstIndex"] + n].reshape(-1, 3).astype(np.int64)
                pieces.append((v, t[(t >= 0).all(1) & (t < len(v)).all(1)]))
    # merge surfaces that belong to the same tree (overlapping footprints)
    trunks = []
    for v, t in pieces:
        lo, hi = v.min(0), v.max(0)
        for tr in trunks:
            tlo, thi = tr["lo"], tr["hi"]
            if (lo[0] - merge_dist <= thi[0] and tlo[0] - merge_dist <= hi[0] and
                    lo[1] - merge_dist <= thi[1] and tlo[1] - merge_dist <= hi[1] and
                    lo[2] - merge_dist <= thi[2] and tlo[2] - merge_dist <= hi[2]):
                tr["t"] = np.vstack([tr["t"], t + len(tr["v"])])
                tr["v"] = np.vstack([tr["v"], v])
                tr["lo"], tr["hi"] = np.minimum(tlo, lo), np.maximum(thi, hi)
                break
        else:
            trunks.append({"v": v, "t": t, "lo": lo, "hi": hi})
    keep = [tr for tr in trunks if tr["hi"][2] - tr["lo"][2] >= min_height]
    return [(tr["v"], tr["t"]) for tr in keep] if tris else [tr["v"] for tr in keep]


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
    s = np.linspace(0, total, max(4, int(total / 20)))  # wire knots; finer bloats the models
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
    parts = [([md3.wire(props._sh("wire"), [tuple(p) for p in local], 0.8)], None)]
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


def string_kinds(cfg, p, kinds):
    """The bulb colours for a light string centred at p: cfg['string_colors'] is a list of
    {"box": [x0, y0, z0, x1, y1, z1], "colors": ["light_red", "light_green"]}; the first box
    holding p wins, otherwise `kinds`."""
    for rule in cfg.get("string_colors", []):
        x0, y0, z0, x1, y1, z1 = rule["box"]
        if x0 <= p[0] <= x1 and y0 <= p[1] <= y1 and z0 <= p[2] <= z1:
            return list(rule["colors"])
    return kinds


def outline_light_models(bsp, cfg, log=print):
    """Light strings along the top edges of buildings / walls inside cfg['regions'].
    An edge is where the top surface drops by more than min_drop to the next cell.
    cfg['exclude'] is an optional list of [x0, y0, x1, y1] boxes: a string whose centre lies in
    one is dropped (e.g. short straight runs across a pointed wall tip). Other strings are unchanged.
    cfg['shaders'] is an optional regex: only edges whose top surface's shader matches it get lights
    (roofs, not the cliff tops and terrain steps of an outdoor map)."""
    kinds = list(props.LIGHTS)
    step = cfg.get("step", 32.0)
    exclude = cfg.get("exclude", [])
    roof = re.compile(cfg["shaders"], re.I) if cfg.get("shaders") else None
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
                if roof and not roof.search(S[j, i] or ""):
                    continue
                for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    if h - Hf[j + dj, i + di] > drop:
                        # hang it at the surface just inside the edge: h is the highest of the
                        # neighbours (crenel fill), which on a sloping roof is the cell uphill
                        x, y = xs[i] + di * (step * 0.5 - 3), ys[j] + dj * (step * 0.5 - 3)
                        z, _ = top_hit(bsp, x, y, h + 64, h - 200)
                        pts.append((x, y, (z if z is not None else Hf[j, i]) - 4))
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
                                                     cfg.get("spacing", 14.0), string_kinds(cfg, piece.mean(0), kinds),
                                                     rng=_rng_at(piece[0], 1))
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


def _branch_drapes(cl, branch, cfg, rng, kinds, centre=None):
    """One light string laid over a tree the way a person does it from a ladder: starting near the
    top and going round and round down to the skirt, the wire resting on the leaves themselves.
    Every hook is a real point of the visible foliage near the outline, so the string sits on the
    canopy instead of floating in the air outside it (a smoothed outline of sparse winter cards
    put the old loops well clear of any leaf), and it drops steadily with an uneven pitch, so it
    reads as a loose spiral over the tree rather than a stack of level rings.
    Returns [(origin, meshes, bulbs)]."""
    c = cl[:, 1:3].mean(0) if centre is None else np.asarray(centre, float)
    if len(branch) < 20:  # no foliage of its own (a palm, a bare trunk)
        return []
    rad = np.linalg.norm(branch[:, :2] - c, axis=1)
    near = branch[rad < min(cfg.get("radius", 360.0), np.percentile(rad, 90) * 1.6 + 1)]
    if len(near) < 20:
        return []
    zs, R = _tree_envelope(near, c, q=cfg.get("percentile", 0.95))
    na = R.shape[1]
    Rz = R.mean(1)
    # only where the crown is full enough to carry a loop: not a pine's bare tip, nor the few
    # stray cards under a deciduous crown
    thr = max(30.0, 0.18 * Rz.max())
    ok = np.nonzero(Rz >= thr)[0]
    i0, i1 = ok.min(), ok.max()
    z_hi = zs[i1] if i1 == len(zs) - 1 else np.interp(thr, [Rz[i1 + 1], Rz[i1]], [zs[i1 + 1], zs[i1]])
    z_lo = zs[i0] if i0 == 0 else np.interp(thr, [Rz[i0 - 1], Rz[i0]], [zs[i0 - 1], zs[i0]])
    z_lo = max(z_lo, zs[0] + (zs[-1] - zs[0]) * 0.06)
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
    rel = near[:, :2] - c
    pang, prad = np.arctan2(rel[:, 1], rel[:, 0]), np.linalg.norm(rel, axis=1)
    lo, hi = cfg.get("loops", (1.8, 3.2))  # few turns: a steep helix, not a stack of rings
    pitch = (z_hi - z_lo) / rng.uniform(lo, hi)
    sign = 1 if rng.random() < 0.5 else -1
    inset, reach = rng.uniform(0.86, 0.96), rng.uniform(50, 70)
    a, z, drop, gap = rng.uniform(0, 2 * math.pi), z_hi, 1.0, 0.0
    hooks, used = [], set()
    while z >= z_lo:
        # the wanted spot: on the outline here, pulled towards the all-round profile so the loop
        # stays roundish where a few sparse cards make the outline jagged
        want = (0.6 * env(z, a) + 0.4 * np.interp(z, zs, Rz)) * inset
        # the leaf nearest the wanted spot on the outline. A little below or inside it is fine
        # (the wire lies over the leaf), outside it or far off the row is not
        da = np.abs((pang - a + math.pi) % (2 * math.pi) - math.pi)
        dz, dr = near[:, 2] - z, prad - want
        cost = ((da / 0.3) ** 2 + (dz / (0.18 * pitch)) ** 2 +
                np.where(dr > 0, dr / (0.08 * want + 5), dr / (0.2 * want + 6)) ** 2)
        if used:
            cost[list(used)] = np.inf
        k = int(np.argmin(cost))
        if cost[k] < 3.0:
            used.add(k)
            hooks.append((near[k, 0], near[k, 1], near[k, 2] + 2.0))
            gap = 0.0
        elif gap > 1.0:  # a long way since the last leaf: hang it a little inside the outline
            r = want * 0.9
            hooks.append((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, z))
            gap = 0.0
        step = np.clip(reach / max(want, 1.0), 0.2, 1.2)  # about an arm's reach round the tree
        a += sign * step
        gap += step
        # an uneven pitch: now and then the string drops faster or dawdles for a while
        drop = float(np.clip(drop + rng.normal(0, 0.15), 0.6, 1.5))
        z -= pitch * drop * step / (2 * math.pi)
    if len(hooks) < 5:
        return []
    return [_swag_string(np.array(hooks), None, cfg.get("sag", 14.0), cfg.get("spacing", 16.0),
                         kinds, 22, 1.8, rng=rng)]


def _dijkstra(n, adj, sources):
    """Shortest path lengths over a weighted graph (adj[i] = [(j, w), ...]) from a set of source
    vertices. Returns (dist, parent), parent -1 at the sources and wherever nothing is reachable."""
    import heapq
    dist, parent = np.full(n, np.inf), np.full(n, -1)
    heap = [(0.0, int(s)) for s in sources]
    dist[list(sources)] = 0.0
    heapq.heapify(heap)
    while heap:
        d, i = heapq.heappop(heap)
        if d > dist[i]:
            continue
        for j, w in adj[i]:
            if d + w < dist[j]:
                dist[j], parent[j] = d + w, i
                heapq.heappush(heap, (d + w, j))
    return dist, parent


def _trunk_skeleton(verts, tris, n_limbs=3, min_limb=60.0):
    """Centre lines of a tree's trunk and main limbs from its trunk mesh: a list of (points (M,3),
    radii (M,)) polylines. The first runs up the trunk from the ground and on out along the biggest
    limb to its tip; each of the others runs from where it leaves the trunk (or another limb) to
    its own tip. None if the mesh gives no usable path.
    The mesh is walked as a graph from its lowest ring; the vertex farthest along it is the first
    tip, and after that whichever vertex is farthest from the paths found so far. Each path is then
    re-centred on the ring of vertices round it to get the limb's axis and thickness, which the
    per-slice averages of all the trunk's vertices could not give: around the fork, the ends of the
    limbs made the old centre line wander and its radius balloon, so the string wound round it
    flared out into wide rings hanging in the air."""
    if len(verts) < 6 or not len(tris):
        return None
    # weld coincident vertices (UV seams, limbs modelled as separate surfaces) into one graph
    _, uniq, inv = np.unique(np.round(verts * 2).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    V = verts[uniq]
    n = len(V)
    t = inv[tris]
    pairs = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    pairs = np.unique(np.sort(pairs[pairs[:, 0] != pairs[:, 1]], 1), axis=0)
    adj = [[] for _ in range(n)]

    def add_edge(i, j):
        w = float(np.linalg.norm(V[i] - V[j]))
        adj[i].append((j, w))
        adj[j].append((i, w))
    for i, j in pairs:
        add_edge(int(i), int(j))
    z0, z1 = V[:, 2].min(), V[:, 2].max()
    base = np.nonzero(V[:, 2] <= z0 + max(8.0, (z1 - z0) * 0.05))[0]
    dist, parent = _dijkstra(n, adj, base)
    # pieces not stitched to the rest: join each to its nearest reached vertex, if it is close
    # enough to be the same tree
    for _ in range(12):
        far = np.nonzero(~np.isfinite(dist))[0]
        if not len(far):
            break
        ok = np.nonzero(np.isfinite(dist))[0]
        dd = np.linalg.norm(V[far][:, None] - V[ok][None], axis=2)
        k = np.unravel_index(np.argmin(dd), dd.shape)
        if dd[k] > 64:
            break
        add_edge(int(far[k[0]]), int(ok[k[1]]))
        dist, parent = _dijkstra(n, adj, base)
    reach = np.where(np.isfinite(dist), dist, -1.0)
    chains, on_path = [], np.zeros(n, bool)
    for k in range(1 + n_limbs):
        tip = int(np.argmax(reach))
        if reach[tip] < (min_limb if k else 0.5 * (z1 - z0)):
            break
        chain = [tip]
        while parent[chain[-1]] >= 0 and not on_path[chain[-1]]:
            chain.append(int(parent[chain[-1]]))
        chain = chain[::-1]  # from the ground (or the fork) out to the tip
        on_path[chain] = True
        chains.append(chain)
        reach, _ = _dijkstra(n, adj, np.nonzero(on_path)[0])
        reach = np.where(np.isfinite(reach), reach, -1.0)
    if not chains:
        return None
    # re-centre each chain vertex on the ring of vertices round it: the mesh path runs along the
    # bark, zigzagging round each ring, and the ring's centroid is the axis
    bc = V[base].mean(0)
    r_base = max(2.0, float(np.linalg.norm(V[base][:, :2] - bc[:2], axis=1).mean()))
    out = []
    for chain in chains:
        pts, rads, r_prev = [], [], r_base
        for i in chain:
            sel = V[np.linalg.norm(V - V[i], axis=1) <= max(14.0, 2.4 * r_prev)]
            cen = sel.mean(0)
            if pts and np.linalg.norm(cen - pts[-1]) < 3.0:
                continue
            pts.append(cen)
            rads.append(r_prev)
        pts = np.array(pts)
        if len(pts) < 2:
            continue
        # thickness: mean distance of the ring vertices from the axis, measured across it
        for m, p in enumerate(pts):
            tangent = pts[min(m + 1, len(pts) - 1)] - pts[max(m - 1, 0)]
            tangent /= max(np.linalg.norm(tangent), 1e-6)
            rel = V - p
            along = rel @ tangent
            perp = np.linalg.norm(rel - along[:, None] * tangent, axis=1)
            ring = perp[(np.abs(along) < 6.0) & (perp < max(14.0, 2.4 * (rads[m - 1] if m else r_base)))]
            rads[m] = float(ring.mean()) if len(ring) >= 3 else (rads[m - 1] if m else r_base)
        rads = np.array(rads)
        # a limb's mesh path reaches the ground down its own column of trunk vertices without
        # ever touching the first path's: it only becomes a limb where it leaves the trunk (or the
        # limb it grows from), so cut away the part that runs inside an earlier path
        if out:
            prev, prev_r = [], []
            for p, r in out:  # earlier axes, densified
                cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
                s = np.linspace(0, cum[-1], max(2, int(cum[-1] / 4)))
                prev.append(np.stack([np.interp(s, cum, p[:, k]) for k in range(3)], 1))
                prev_r.append(np.interp(s, cum, r))
            prev, prev_r = np.vstack(prev), np.concatenate(prev_r)
            d = np.linalg.norm(pts[:, None] - prev[None], axis=2)
            near = np.argmin(d, 1)
            free = np.nonzero(d[np.arange(len(pts)), near] > np.maximum(prev_r[near], rads) * 1.5 + 4)[0]
            if not len(free):
                continue
            m = max(int(free[0]) - 1, 0)
            pts, rads = pts[m:], rads[m:]
            if len(pts) < 2 or np.linalg.norm(pts[-1] - pts[0]) < 24:
                continue
        out.append((pts, rads))
    return out or None


def _spiral_along(axis, radii, turns_per_100, rng, phase=None):
    """Points of a string wound round a limb: `axis` (M,3) is its centre line, `radii` its thickness
    there. The string sits a little proud of the bark, winds at `turns_per_100` per 100 units of
    length with a little unevenness, and its frame is carried along the axis so it follows bends."""
    seg = np.linalg.norm(np.diff(axis, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seg)])
    s = np.linspace(0, cum[-1], max(12, int(cum[-1] / 6)))
    p = np.stack([np.interp(s, cum, axis[:, k]) for k in range(3)], 1)
    r = np.interp(s, cum, radii) + 2.5
    tan = np.gradient(p, axis=0)
    tan /= np.maximum(np.linalg.norm(tan, axis=1), 1e-6)[:, None]
    ref = np.array([1.0, 0, 0]) if abs(tan[0, 0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(tan[0], ref)
    us = []
    for t in tan:  # parallel transport: no sudden twists of the spiral at bends
        u = u - t * (u @ t)
        u /= max(np.linalg.norm(u), 1e-6)
        us.append(u)
    us = np.array(us)
    vs = np.cross(tan, us)
    phase = rng.uniform(0, 2 * math.pi) if phase is None else phase
    ang = (phase + 2 * math.pi * turns_per_100 * s / 100.0 +
           0.45 * np.sin(s / rng.uniform(18, 45) + rng.uniform(0, 2 * math.pi)))
    return p + us * (np.cos(ang) * r)[:, None] + vs * (np.sin(ang) * r)[:, None]


def _cut_axis(pts, rads, s1, z_min, z_max):
    """The first `s1` (fraction) of a limb's length, resampled, less whatever lies below z_min at
    its start, and cut off where it first rises above z_max. None if too little is left."""
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seg)])
    if cum[-1] < 1:
        return None
    s = np.linspace(0, cum[-1] * s1, max(4, int(cum[-1] * s1 / 4)))
    p = np.stack([np.interp(s, cum, pts[:, k]) for k in range(3)], 1)
    r = np.interp(s, cum, rads)
    above = np.nonzero(p[:, 2] >= z_min)[0]
    if not len(above):
        return None
    p, r = p[above[0]:], r[above[0]:]
    high = np.nonzero(p[:, 2] > z_max)[0]
    if len(high):
        p, r = p[:high[0]], r[:high[0]]
    if len(p) < 2 or np.linalg.norm(p[-1] - p[0]) < 12:
        return None
    return p, r


def trunk_light_models(bsp, cfg, lib=None, log=print):
    """Returns ([(origin, yaw, meshes)], [bulb tuples]) for every trunk found. `lib` (a
    ShaderLibrary) lets the drape read the leaf textures' alpha to find the visible foliage."""
    trunks = find_trunks(bsp, cfg.get("pattern", TRUNK), cfg.get("min_height", 100.0), tris=True)
    kinds = list(props.LIGHTS)
    pieces, bulbs = [], []
    drape = cfg.get("drape")
    trees = []  # (centre line of the whole trunk mesh, skeleton of trunk + limbs or None)
    for v, t in trunks:
        cl = centerline(v)
        if len(cl) >= 3:
            trees.append((cl, _trunk_skeleton(v, t, cfg.get("limbs", 3))))
    lines = [cl for cl, _ in trees]
    # a tree's centre is where its trunk forks (the crown sits round that), or without a usable
    # skeleton the mean of the trunk's slices
    centres = np.array([(min((sk[k][0][0] for k in range(1, len(sk))), key=lambda p: p[2])[:2]
                         if len(sk) > 1 else sk[0][0][-1][:2]) if sk else cl[:, 1:3].mean(0)
                        for cl, sk in trees]).reshape(-1, 2)
    owner = branch = None
    if drape and lines:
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
    wrapped = limbs = 0
    for ti, (cl, sk) in enumerate(trees):
        if branch is not None:
            for o, meshes, b in _branch_drapes(cl, branch[owner == ti], drape, _rng_at(cl[0, 1:3], 7), kinds,
                                               centre=centres[ti]):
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
        paths = []
        if sk:
            # one string up the trunk and on out along its biggest limb, stopping short of the tip,
            # then one from the fork out along each other main limb
            r_trunk = max(1.0, float(np.median(sk[0][1])))
            for k, (pts, rads) in enumerate(sk):
                cut = _cut_axis(pts, rads, rng.uniform(0.8, 1.0) if k == 0 else rng.uniform(0.7, 0.92),
                                z_lo if k == 0 else -np.inf, z_hi)
                if cut is None:
                    continue
                limbs += k > 0
                tight = turns * np.clip(r_trunk / max(1.0, float(np.median(cut[1]))), 1.0, 2.0)
                paths.append(_spiral_along(cut[0], cut[1], tight, rng))
        else:  # no mesh to walk: a spiral round the slice-average centre line
            z_hi -= rng.uniform(0, 0.2) * (z_hi - z_lo)
            zs = np.linspace(z_lo, z_hi, max(24, int((z_hi - z_lo) / 9)))
            cx = np.interp(zs, cl[:, 0], cl[:, 1])
            cy = np.interp(zs, cl[:, 0], cl[:, 2])
            rr = np.interp(zs, cl[:, 0], cl[:, 3]) + 2.5
            ang = (rng.uniform(0, 2 * math.pi) + 2 * math.pi * turns * (zs - z_lo) / 100.0 +
                   0.45 * np.sin((zs - z_lo) / rng.uniform(18, 45) + rng.uniform(0, 2 * math.pi)))
            paths.append(np.stack([cx + np.cos(ang) * rr, cy + np.sin(ang) * rr, zs], 1))
        if not paths:
            wrapped -= 1
            continue
        tree_kinds = _scheme(rng, kinds)
        bulb_every = spacing * rng.uniform(0.85, 1.25)
        for path in paths:
            origin = path[0].copy()
            local = path - origin
            parts = [([md3.wire(props._sh("wire"), [tuple(p) for p in local], 0.7)], None)]
            cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(local, axis=0), axis=1))])
            for i, s in enumerate(np.arange(3, cum[-1], bulb_every)):
                p = np.array([np.interp(s, cum, local[:, k]) for k in range(3)])
                kind = tree_kinds[i % len(tree_kinds)]
                parts.append(([md3.bulb(props.bulb_shader(kind), 1.8)], transform(offset=tuple(p))))
                parts.append(([md3.sprite_quad(props._sh(kind), 22)], transform(offset=tuple(p))))
                bulbs.append((*(p + origin), *props.LIGHTS[kind][0], 0.6))
            pieces.append((origin, 0.0, props.collect(parts)))
    log("trunk lights: wrapped %d trunks (%d limbs), %d draped strings (%d bulbs)" %
        (wrapped, limbs, len(pieces) - wrapped - limbs, len(bulbs)))
    return pieces, bulbs
