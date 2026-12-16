"""Bake extra point lights (Christmas bulbs) into a compiled map's lightmaps.

The map keeps its original lighting; we add each bulb's contribution on top,
texel by texel, with N.L shading, a smooth radius falloff and a shadow ray
per texel so light doesn't bleed through walls.
"""
import numpy as np

import arches

LM_SIZE = 256


def cluster(bulbs, cell=24.0):
    """Merge nearby bulbs (garlands are dense) to keep the bake fast. bulbs: (N,7) array."""
    if not len(bulbs):
        return bulbs
    keys = np.floor(bulbs[:, :3] / cell).astype(np.int64)
    _, inv = np.unique(keys, axis=0, return_inverse=True)
    inv = inv.ravel()
    out = np.zeros((inv.max() + 1, 7))
    w = bulbs[:, 6]
    np.add.at(out[:, :3], inv, bulbs[:, :3] * w[:, None])
    np.add.at(out[:, 3:6], inv, bulbs[:, 3:6] * w[:, None])
    np.add.at(out[:, 6], inv, w)
    out[:, :3] /= out[:, 6:7]
    out[:, 3:6] /= out[:, 6:7]
    return out


def _surface_tris(bsp, s, idx):
    """Triangles of a surface as (T, 3, 8): xyz, normal, lm st."""
    v = bsp.drawverts[s["firstVert"]:s["firstVert"] + s["numVerts"]]
    data = np.concatenate([v["xyz"], v["normal"], v["lm"]], 1).astype(np.float64)
    if s["type"] in (arches.MST_PLANAR, arches.MST_TRISOUP):
        ii = idx[s["firstIndex"]:s["firstIndex"] + s["numIndexes"]].reshape(-1, 3)
        return data[ii]
    if s["type"] == arches.MST_PATCH:
        return np.array(arches._bezier_patch(data, s["patchW"], s["patchH"], steps=5))
    return np.zeros((0, 3, 8))


def bake(bsp, lightmaps, bulbs, radius=170.0, strength=0.22, log=print, sample_size=12.0):
    """lightmaps: {lm index: float (256,256,3)} modified in place. bulbs: (N,7) world space."""
    if not len(bulbs):
        return
    bulbs = cluster(np.asarray(bulbs, np.float64))
    pos, col, inten = bulbs[:, :3], bulbs[:, 3:6], bulbs[:, 6]
    idx = np.frombuffer(bsp.raw["drawindexes"], "<i4")
    add = {k: np.zeros_like(v) for k, v in lightmaps.items()}
    touched = traced = 0
    for si, s in enumerate(bsp.surfaces):
        lm = int(s["lmNum"])
        if lm < 0 or lm not in lightmaps or s["type"] not in (1, 2, 3):
            continue
        v = bsp.drawverts[s["firstVert"]:s["firstVert"] + s["numVerts"]]["xyz"]
        lo, hi = v.min(0) - radius, v.max(0) + radius
        near = np.nonzero(np.all((pos >= lo) & (pos <= hi), 1))[0]
        if not len(near):
            continue
        touched += 1
        lm_h, lm_w = lightmaps[lm].shape[:2]  # 256 for classic maps, up to 2048 for remasters
        for tri in _surface_tris(bsp, s, idx):
            px = tri[:, 6:8] * [lm_w, lm_h] - 0.5
            a, b, c = px
            v0, v1 = b - a, c - a
            den = v0[0] * v1[1] - v1[0] * v0[1]
            if abs(den) < 1e-9:
                continue
            # sample every `step` texels so a sample is ~sample_size world units apart: big
            # remaster lightmaps have tiny texels, and glow is smooth, so this keeps ray counts sane
            world_area = 0.5 * np.linalg.norm(np.cross(tri[1, :3] - tri[0, :3], tri[2, :3] - tri[0, :3]))
            texel = np.sqrt(world_area / max(abs(den) * 0.5, 1e-6))
            # capped: degenerate / squashed lightmap UVs can make `texel` tiny, and each sample
            # expands to step*step texels below
            step = int(min(8, max(1, round(sample_size / max(texel, 1e-3)))))
            x0, y0 = np.floor(px.min(0)).astype(int)
            x1, y1 = np.ceil(px.max(0)).astype(int)
            xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1, lm_w - 1) + 1, step),
                                 np.arange(max(y0, 0), min(y1, lm_h - 1) + 1, step))
            xs, ys = xs.ravel(), ys.ravel()
            if not len(xs):
                continue
            q = np.stack([xs - a[0], ys - a[1]], 1)
            u = (q[:, 0] * v1[1] - v1[0] * q[:, 1]) / den
            w = (v0[0] * q[:, 1] - q[:, 0] * v0[1]) / den
            # a little slack around the triangle so seams get filled too
            slack = (0.75 + step) / max(np.sqrt(abs(den)), 1e-3)
            ok = (u >= -slack) & (w >= -slack) & (u + w <= 1 + slack)
            if not ok.any():
                continue
            xs, ys, u, w = xs[ok], ys[ok], np.clip(u[ok], 0, 1), np.clip(w[ok], 0, 1)
            sw = np.maximum(u + w, 1)
            u, w = u / sw, w / sw
            bary = np.stack([1 - u - w, u, w], 1)
            wp = bary @ tri[:, 0:3]
            wn = bary @ tri[:, 3:6]
            wn /= np.linalg.norm(wn, axis=1, keepdims=True) + 1e-9
            # (texels, lights)
            dv = pos[near][None, :, :] - wp[:, None, :]
            dist = np.linalg.norm(dv, axis=2)
            ndl = np.einsum("tk,tlk->tl", wn, dv) / (dist + 1e-6)
            fall = np.clip(1 - dist / radius, 0, 1) ** 2
            contrib = np.clip(ndl, 0, 1) * fall * inten[near][None, :]
            # shadow rays, one batch per light: all the texels it reaches on this triangle
            lit = contrib > 0.01
            for l in np.nonzero(lit.any(0))[0]:
                ti = np.nonzero(lit[:, l])[0]
                traced += len(ti)
                f = bsp.trace_fracs(np.broadcast_to(pos[near][l], (len(ti), 3)), wp[ti] + wn[ti] * 3, 1)
                contrib[ti[f < 0.999], l] = 0
            rgb = contrib @ col[near] * strength
            if step > 1:
                # spread each sample over its step x step block of texels
                d = np.arange(step)
                dy, dx = np.meshgrid(d, d, indexing="ij")
                ys = np.clip((ys[:, None] + dy.ravel()[None, :]).ravel(), 0, lm_h - 1)
                xs = np.clip((xs[:, None] + dx.ravel()[None, :]).ravel(), 0, lm_w - 1)
                rgb = np.repeat(rgb, step * step, axis=0)
            np.maximum.at(add[lm], (ys, xs), rgb)  # overlapping triangles: don't double count
    for k in lightmaps:
        lightmaps[k] = np.clip(lightmaps[k] + add[k], 0, 1)
    log("  baked %d bulb clusters into %d surfaces (%d shadow rays)" % (len(pos), touched, traced))
