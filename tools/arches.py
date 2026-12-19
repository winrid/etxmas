"""Find archways / doorways in a compiled map and build light strings fitted to each one.

An archway is found by walking out from known floor points: when the ceiling
suddenly drops from open sky (or a high roof) to something door-height, and
there is a wall face above that spot, we've hit the front of an opening.
"""
import math

import numpy as np

import md3
import props
from md3 import Mesh, transform

UP = np.array([0, 0, 1.0])

MST_PLANAR, MST_PATCH, MST_TRISOUP = 1, 2, 3


def _bezier_patch(ctrl, w, h, steps=6):
    """Tessellate a Q3 biquadratic patch (w x h control points) into triangles."""
    grid = ctrl.reshape(h, w, -1)
    tris = []
    t = np.linspace(0, 1, steps)
    b = np.stack([(1 - t) ** 2, 2 * t * (1 - t), t ** 2], -1)  # (steps, 3)
    for py in range(0, h - 1, 2):
        for px in range(0, w - 1, 2):
            c = grid[py:py + 3, px:px + 3]  # 3x3x3
            pts = np.einsum("ia,jb,abk->ijk", b, b, c)
            for i in range(steps - 1):
                for j in range(steps - 1):
                    tris.append((pts[i, j], pts[i + 1, j], pts[i + 1, j + 1]))
                    tris.append((pts[i, j], pts[i + 1, j + 1], pts[i, j + 1]))
    return tris


class RenderGeometry:
    """World render triangles (incl. tessellated patches) with a vertical-ray query.

    Brush traces miss curved patch arches entirely; this sees what the player sees.
    """

    def __init__(self, bsp, cell=128):
        idx = np.frombuffer(bsp.raw["drawindexes"], "<i4")
        world = bsp.models[0]
        tris = []
        for si in range(world["firstSurface"], world["firstSurface"] + world["numSurfaces"]):
            s = bsp.surfaces[si]
            sh = bsp.shaders[s["shader"]]
            if not (sh.cflags & 1) or sh.sflags & 0x84 or sh.name.startswith("models/"):
                continue  # not solid, or sky / nodraw, or foliage-style models
            v = bsp.drawverts[s["firstVert"]:s["firstVert"] + s["numVerts"]]["xyz"].astype(np.float64)
            if s["type"] in (MST_PLANAR, MST_TRISOUP):
                ii = idx[s["firstIndex"]:s["firstIndex"] + s["numIndexes"]].reshape(-1, 3)
                tris.extend(v[ii])
            elif s["type"] == MST_PATCH:
                tris.extend(np.array(_bezier_patch(v, s["patchW"], s["patchH"])))
        self.tris = np.array(tris)
        self.cell = cell
        lo = self.tris[:, :, :2].min(1)
        hi = self.tris[:, :, :2].max(1)
        self.grid = {}
        for i, (a, b) in enumerate(zip((lo // cell).astype(int), (hi // cell).astype(int))):
            for gx in range(a[0], b[0] + 1):
                for gy in range(a[1], b[1] + 1):
                    self.grid.setdefault((gx, gy), []).append(i)
        self.grid = {k: np.array(v) for k, v in self.grid.items()}

    def ceiling(self, p, max_h):
        """Height above p of the lowest triangle directly overhead (None if none within max_h)."""
        key = (int(p[0] // self.cell), int(p[1] // self.cell))
        cand = self.grid.get(key)
        if cand is None:
            return None
        t = self.tris[cand]
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        # barycentric in XY
        v0, v1 = b[:, :2] - a[:, :2], c[:, :2] - a[:, :2]
        v2 = p[:2] - a[:, :2]
        den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
        ok = np.abs(den) > 1e-6
        den = np.where(ok, den, 1)
        u = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / den
        w = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / den
        inside = ok & (u >= -1e-4) & (w >= -1e-4) & (u + w <= 1 + 1e-4)
        z = a[:, 2] + u * (b[:, 2] - a[:, 2]) + w * (c[:, 2] - a[:, 2])
        h = z - p[2]
        h = h[inside & (h > 8) & (h < max_h)]
        return float(h.min()) if len(h) else None


class Arch:
    def __init__(self, origin, normal, profile, floor_z):
        self.origin = origin      # centre of the opening on the wall face, at floor height
        self.normal = normal      # horizontal, pointing out of the wall toward the viewer
        self.profile = profile    # list of (y across, z above floor) along the opening edge
        self.floor_z = floor_z

    @property
    def yaw(self):
        return math.degrees(math.atan2(self.normal[1], self.normal[0]))

    @property
    def width(self):
        return self.profile[-1][0] - self.profile[0][0]


def _ceiling(placer, p, max_h=640):
    f, hit, n, _ = placer.visible(p + [0, 0, 8], p + [0, 0, max_h])
    brush = None if (f >= 1.0 or n is None) else hit[2] - p[2]
    render = placer.render.ceiling(p, max_h) if getattr(placer, "render", None) else None
    vals = [v for v in (brush, render) if v is not None]
    return min(vals) if vals else None


def _probe(placer, p_out, p_in, d, cfg):
    """Look closer at the step where the ceiling dropped. Returns an Arch or None."""
    # bisect for the face position along the walk
    a, b = p_out.copy(), p_in.copy()
    for _ in range(5):
        m = (a + b) / 2
        fm, _ = placer.floor(m[:2], max(a[2], b[2]) + 48, 200)
        if fm is None:
            return None
        c = _ceiling(placer, fm)
        if c is not None and c < cfg["max_height"]:
            b = fm
        else:
            a = fm
    inside_c = _ceiling(placer, b)
    if inside_c is None:
        return None
    # wall face above the opening, measured from just outside
    # (plain solid trace: the backing above a curved patch arch is usually caulk)
    for lift in (24, 48, 80):
        s = a - d * 24 + UP * (inside_c + lift)
        f, hit, n, _ = placer.bsp.trace(s, s + d * 96, 1)
        if f < 1.0 and n is not None and abs(n[2]) <= 0.2:
            break
    else:
        return None
    n = np.array([n[0], n[1], 0.0])
    n /= np.linalg.norm(n)
    face_pt = hit
    across = np.array([-n[1], n[0], 0.0])
    # width of the opening, just inside the face
    inner = b.copy()
    inner = inner - n * (np.dot(inner - face_pt, n) + 10)  # 10 units behind the face plane
    fl, _ = placer.floor(inner[:2], inner[2] + 48, 160)
    if fl is None:
        return None
    w_pts = []
    for sign in (1, -1):
        s = fl + UP * 40
        f, hit, hn, _ = placer.visible(s, s + across * sign * 400)
        if f >= 1.0:
            return None
        w_pts.append(f * 400)
    width = w_pts[0] + w_pts[1]
    if not (cfg["min_width"] <= width <= cfg["max_width"]):
        return None
    center = fl + across * (w_pts[0] - w_pts[1]) / 2
    # ceiling profile across the opening
    cols = max(5, int(width / 10))
    profile = []
    for t in np.linspace(-width / 2 + 4, width / 2 - 4, cols):
        col = center + across * t
        c = _ceiling(placer, col)
        if c is None or c > cfg["max_height"] + 40:
            return None
        profile.append((t, c))
    zs = np.array([z for _, z in profile])
    # median-smooth so a stray beam or lamp doesn't spike the string
    zs = np.array([np.median(zs[max(0, i - 2):i + 3]) for i in range(len(zs))])
    if zs.min() < cfg["min_height"]:
        return None
    origin = center - n * np.dot(center - face_pt, n) + n * 3
    origin[2] = center[2]
    return Arch(origin, n, [(t, z) for (t, _), z in zip(profile, zs)], center[2])


def grid_seeds(placer, near, step=384.0, max_dist=3000.0, levels=3, headroom=72.0):
    """Walkable floor points on a grid over the playable area (every level under each column),
    so arch detection reaches lanes far from any spawn or objective."""
    import towers
    bsp = placer.bsp
    near = np.asarray(near)
    lo = near.min(0) - max_dist
    hi = near.max(0) + max_dist
    out = []
    for x in np.arange(lo[0], hi[0], step):
        for y in np.arange(lo[1], hi[1], step):
            if np.min(np.linalg.norm(near[:, :2] - [x, y], axis=1)) > max_dist:
                continue
            z = towers.top_height(bsp, x, y)
            for _ in range(levels):
                if z is None:
                    break
                p = np.array([x, y, z])
                f, _, _, _ = bsp.trace(p + [0, 0, 8], p + [0, 0, headroom], 1)
                if f >= 1.0:  # room to stand: a real floor, not a ledge under a ceiling
                    out.append(p)
                # next floor down: start just inside this one and trace on
                f, hit, n, sh = placer.visible(p - [0, 0, 16], p - [0, 0, 4096])
                z = hit[2] if f < 1.0 and n is not None and n[2] > 0.7 else None
    return out


def _same_opening(a, b, min_overlap=16.0):
    """Two arches on the same wall face whose spans across it overlap: one opening lit twice.
    Near-duplicates (origins < 96 apart) count too."""
    if np.dot(a.normal, b.normal) <= 0.5:
        return False
    if np.linalg.norm(a.origin - b.origin) < 96:
        return True
    if np.dot(a.normal, b.normal) < 0.9 or abs(np.dot(b.origin - a.origin, a.normal)) > 32 \
            or abs(a.floor_z - b.floor_z) > 64:
        return False
    across = np.array([-a.normal[1], a.normal[0], 0.0])
    sa = np.dot(a.origin, across) + np.array([a.profile[0][0], a.profile[-1][0]])
    b_across = np.array([-b.normal[1], b.normal[0], 0.0])
    sb = np.dot(b.origin, across) + np.array([b.profile[0][0], b.profile[-1][0]]) * np.dot(b_across, across)
    return min(sa.max(), sb.max()) - max(sa.min(), sb.min()) > min_overlap


def find(placer, seeds, cfg, log=print):
    # 48 directions (7.5 deg): with 24, a ~190u opening a few hundred units away can fall
    # between two search rays. Grid seeds are dense, so a shorter reach is enough.
    dirs = cfg.get("directions", 48)
    step = 32
    arches = []  # every probe hit; overlapping ones are resolved at the end
    for si, s in enumerate(seeds):
        for k in range(dirs):
            ang = 2 * math.pi * k / dirs
            d = np.array([math.cos(ang), math.sin(ang), 0.0])
            p = s.copy()
            prev = _ceiling(placer, p)
            for _ in range(int(cfg.get("reach", 700) / step)):
                q = p + d * step
                if placer.visible(p + UP * 40, q + UP * 40)[0] < 1.0:
                    break
                fq, _ = placer.floor(q[:2], p[2] + 64, 160)
                if fq is None:
                    break
                c = _ceiling(placer, fq)
                low = c is not None and cfg["min_height"] < c < cfg["max_height"]
                if low and (prev is None or prev > c + 96):
                    arch = _probe(placer, p, fq, d, cfg)
                    if arch is not None and not any(
                            np.linalg.norm(arch.origin - o.origin) < 1 and np.dot(arch.normal, o.normal) > 0.99
                            for o in arches):
                        arches.append(arch)
                    break
                prev, p = c, fq
        if si % 100 == 0:
            log("  arch scan %d/%d seeds, %d candidates" % (si, len(seeds), len(arches)))
    # One string per opening. A trim or eave over a plain wall also drops the ceiling, and a
    # probe there measures from inside the wall brush (traces can't see the brush they start
    # in), so it spans the pillars between real openings: two overlapping sets of lights.
    # Narrowest first (found order among similar widths), skipping any that overlap one kept.
    order = sorted(range(len(arches)), key=lambda i: (round(arches[i].width / 24.0), i))
    kept = []
    for i in order:
        if not any(_same_opening(arches[i], arches[j]) for j in kept):
            kept.append(i)
    log("  arches: %d candidates -> %d openings" % (len(arches), len(kept)))
    return [arches[i] for i in sorted(kept)]


def _draped_path(arch, inset, swag_span=80.0, head_clearance=104.0, max_tail=90.0):
    """Hooks along the top edge of the opening with the string sagging between them,
    plus loose tails (up to max_tail long, 0 for none) hanging from the two top corners.
    Returns (path, hooks) in (x, y, z)."""
    prof = np.array(arch.profile)
    left, right = prof[0, 0] + inset, prof[-1, 0] - inset
    edge = lambda y: np.interp(y, prof[:, 0], prof[:, 1]) - inset
    n_swags = max(2, int(round((right - left) / swag_span)))
    hy = np.linspace(left, right, n_swags + 1)
    hz = edge(hy)
    path = []
    # left tail: hangs from the corner, bowing slightly into the opening
    tail = min(hz[0] * 0.45, max_tail)
    for t in (np.linspace(1, 0, 8)[:-1] if tail > 0 else []):
        path.append((0.0, hy[0] + 8 * math.sin(math.pi * t), hz[0] - tail * t))
    for i in range(n_swags):
        span = hy[i + 1] - hy[i]
        # sag like a real string, but never down into players' heads
        sag = min(0.22 * span, 34.0, min(hz[i], hz[i + 1]) - head_clearance)
        sag = max(sag, 3.0)
        for t in np.linspace(0, 1, 12)[:-1]:
            # follow the arch edge between hooks, then hang below it
            y = hy[i] + span * t
            z = min(edge(y), hz[i] + (hz[i + 1] - hz[i]) * t) - sag * 4 * t * (1 - t)
            path.append((0.0, y, z))
    path.append((0.0, hy[-1], hz[-1]))
    for t in (np.linspace(0, 1, 8)[1:] if tail > 0 else []):
        path.append((0.0, hy[-1] - 8 * math.sin(math.pi * t), hz[-1] - tail * t))
    hooks = [(0.0, y, z) for y, z in zip(hy, hz)]
    return path, hooks


def light_string_model(arch, bulb_spacing=14.0, inset=5.0, kinds=None, max_tail=90.0):
    """Returns (meshes, bulbs, zoff). Local frame: +X out of the wall, +Y across the
    opening, origin zoff units above the floor (the entity origin must be raised to match).
    `kinds` are the bulb colours in order (default: all of props.LIGHTS)."""
    path, hooks = _draped_path(arch, inset, max_tail=max_tail)
    # resample evenly so bulbs are spaced nicely
    pts = np.array(path)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    keep = np.concatenate([[True], seg > 0.5])
    pts = pts[keep]
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    total = cum[-1]
    # MD3 coords are limited to +-511: put the model origin half way up the arch
    zoff = float(np.round(pts[:, 2].max() / 2))
    pts[:, 2] -= zoff
    samples = np.linspace(0, total, max(8, int(total / 6)))
    even = np.stack([np.interp(samples, cum, pts[:, i]) for i in range(3)], -1)

    parts = [([md3.tube(props._sh("needles"), [tuple(p) for p in even], 3.0, 6, 1 / 10.0)], None)]
    bulbs = []
    kinds = kinds or list(props.LIGHTS)
    nb = int(total / bulb_spacing)
    for i in range(nb):
        t = (i + 0.5) * total / nb
        p = np.array([np.interp(t, cum, pts[:, j]) for j in range(3)]) + np.array([3.5, 0, 0])
        kind = kinds[i % len(kinds)]
        parts.append(([md3.bulb(props.bulb_shader(kind), 1.8)], transform(offset=tuple(p))))
        parts.append(([md3.sprite_quad(props._sh(kind), 22)], transform(offset=tuple(p + [1, 0, 0]))))
        bulbs.append((p, props.LIGHTS[kind][0]))
    for x, y, z in hooks:
        parts.append(([md3.sphere(props._sh("gift_red_bow"), 3.2, 6, 4)], transform(offset=(x + 3, y, z - zoff))))
    return props.collect(parts), bulbs, zoff
