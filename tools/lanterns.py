"""Recolour chosen lanterns so neighbours alternate red / green.

A lantern is a misc_gamemodel housing (config "model": a substring of its path) with lamp
glass next to it, compiled into the BSP as brush faces (config "glass": shader names). Each
lantern in the chosen regions gets a colour, and then its glass faces are pointed at a tinted
copy of the glass shader. Any corona beside it is recoloured, and a coloured glow is returned
for the lightmap bake.

The colours come from 2-colouring the lanterns' minimum spanning tree. A lantern's nearest
neighbour is always joined to it in that tree, so the nearest neighbour always has the other
colour, and rows of lamps along a corridor alternate.

    "lantern_colors": {
        "model": "gothl",                               # lantern housing model (substring)
        "glass": ["textures/lights/light_c06_25000"],   # glass shader(s) beside each housing
        "regions": [[x0, y0, z0, x1, y1, z1], ...],     # only lanterns inside (omit: all)
        "colors": [[1, 0.12, 0.08], [0.15, 1, 0.22]],   # alternated (default red, green)
        "glass_radius": 24, "corona_radius": 64,
        "glow": 2.0                                     # baked light weight per lantern, 0 = off
    }
"""
import hashlib
import io
import re

import numpy as np
from PIL import Image

import bsp as B
import texgen as tg

RED_GREEN = [[1.0, 0.12, 0.08], [0.15, 1.0, 0.22]]


def _origin(e):
    return np.array(list(map(float, B.ent_get(e, "origin").split())))


def _in_regions(p, regions):
    if not regions:
        return True
    return any(r[0] <= p[0] <= r[3] and r[1] <= p[1] <= r[4] and r[2] <= p[2] <= r[5] for r in regions)


def alternate(points):
    """0/1 per point: a 2-colouring of the points' minimum spanning tree (Prim), rooted at the
    lowest point so the result doesn't depend on entity order."""
    n = len(points)
    if n == 0:
        return np.zeros(0, int)
    d = np.linalg.norm(points[:, None] - points[None], axis=2)
    root = int(np.lexsort(points.T[::-1])[0])
    colour = np.full(n, -1)
    colour[root] = 0
    best = d[root].copy()
    parent = np.full(n, root)
    done = np.zeros(n, bool)
    done[root] = True
    for _ in range(n - 1):
        cand = np.where(done, np.inf, best)
        k = int(np.argmin(cand))
        done[k] = True
        colour[k] = 1 - colour[parent[k]]
        closer = (~done) & (d[k] < best)
        best[closer] = d[k][closer]
        parent[closer] = k
    return colour


def _tinted_image(img, rgb):
    lum = img[..., :3] @ np.array([0.30, 0.59, 0.11])
    return np.clip(lum[..., None] * np.array(rgb) * 1.25, 0, 1)


def _shader_name(dst, k, base):
    name = "textures/%s/lantern%d_%s" % (dst, k, base)
    if len(name) > 63:
        name = "textures/%s/lantern%d_%s" % (dst, k, hashlib.md5(base.encode()).hexdigest()[:8])
    return name


def tinted_shader(lib, out, src_name, new_name, rgb, dst, k):
    """Copy of shader `src_name` named `new_name` with every image stage tinted to rgb."""
    block = lib.blocks.get(src_name.lower())
    if block is None:  # implicit shader: lightmap x image
        block = "{\n\t{\n\t\tmap $lightmap\n\t\trgbGen identity\n\t}\n\t{\n\t\tmap %s.tga\n" \
                "\t\tblendFunc filter\n\t\trgbGen identity\n\t}\n}" % src_name
    done = {}

    def swap(mm):
        path = mm.group(2)
        if path.startswith("$"):
            return mm.group(0)
        if path not in done:
            img = lib.image(re.sub(r"\.(tga|jpg)$", "", path, flags=re.I))
            if img is None:
                done[path] = path
            else:
                base = re.sub(r"\W", "_", re.sub(r"\.(tga|jpg)$", "", path.split("/")[-1], flags=re.I))
                new = "textures/%s/lantern%d_%s.jpg" % (dst, k, base)
                buf = io.BytesIO()
                tg.to_img(_tinted_image(img, rgb)).save(buf, "JPEG", quality=92)
                out.add(new, buf.getvalue())
                done[path] = new
        return mm.group(1) + done[path]
    block = re.sub(r"(\b(?:map|clampmap|qer_editorimage|q3map_lightimage)\s+)(\S+)", swap, block, flags=re.I)
    return "%s\n%s\n\n" % (new_name, block.strip())


def _glow_point(m, p):
    """A point by the lamp that is off any wall, for the light bake's shadow rays."""
    for _ in range(3):
        push = np.zeros(3)
        for a in range(0, 360, 45):
            d = np.array([np.cos(np.radians(a)), np.sin(np.radians(a)), 0.0])
            f, _, n, _ = m.trace(p, p + d * 16, B.CONTENTS_SOLID)
            if f < 1.0 and n is not None:
                push += n * (1 - f) * 16
        if not push.any():
            break
        p = p + push
    return p


def recolour(m, lib, out, cfg, dst, log=print):
    """Returns (shader text, glow bulbs [(x, y, z, r, g, b, w)])."""
    pat = cfg.get("model", "")
    regions = cfg.get("regions")
    colours = cfg.get("colors", RED_GREEN)
    ents = [e for e in m.entities if B.ent_get(e, "classname") == "misc_gamemodel" and pat
            and pat in (B.ent_get(e, "model") or "") and B.ent_get(e, "origin")
            and _in_regions(_origin(e), regions)]
    if not ents:
        log("lantern colours: no lanterns matched %r" % pat)
        return "", []
    pts = np.array([_origin(e) for e in ents])
    col = alternate(pts) % len(colours)

    # the glass faces beside each lantern
    glass = {g.lower() for g in cfg.get("glass", [])}
    radius = cfg.get("glass_radius", 24.0)
    new_idx, text, lamp_glass = {}, [], {}
    n_faces = 0
    for si, s in enumerate(m.surfaces):
        sh = m.shaders[s["shader"]]
        if sh.name.lower() not in glass:
            continue
        c = m.drawverts[s["firstVert"]:s["firstVert"] + s["numVerts"]]["xyz"].mean(0)
        dist = np.linalg.norm(pts - c, axis=1)
        k = int(np.argmin(dist))
        if dist[k] > radius:
            continue
        key = (int(col[k]), int(s["shader"]))
        if key not in new_idx:
            base = sh.name.split("/")[-1]
            name = _shader_name(dst, key[0], base)
            new_idx[key] = m.add_shader(name, sh.sflags, sh.cflags)
            text.append(tinted_shader(lib, out, sh.name, name, colours[key[0]], dst, key[0]))
        m.surfaces[si]["shader"] = new_idx[key]
        lamp_glass.setdefault(k, []).append(c)
        n_faces += 1

    # coronas beside a lantern take its colour
    n_cor = 0
    for e in m.find(classname="corona"):
        if not B.ent_get(e, "origin"):
            continue
        dist = np.linalg.norm(pts - _origin(e), axis=1)
        k = int(np.argmin(dist))
        if dist[k] <= cfg.get("corona_radius", 64.0):
            B.ent_set(e, "_color", "%.2f %.2f %.2f" % tuple(colours[col[k]]))
            n_cor += 1

    bulbs = []
    w = cfg.get("glow", 2.0)
    if w > 0:
        for k in range(len(pts)):
            c = np.mean(lamp_glass[k], 0) if k in lamp_glass else pts[k]
            p = _glow_point(m, np.asarray(c, float))
            bulbs.append((*p, *colours[col[k]], w))
    counts = np.bincount(col, minlength=len(colours))
    log("lantern colours: %d lanterns (%s), %d glass faces, %d coronas, %d glows"
        % (len(pts), "/".join(str(c) for c in counts), n_faces, n_cor, len(bulbs)))
    return "".join(text), bulbs
