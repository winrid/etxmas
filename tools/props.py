"""Build the shared Christmas prop set: models, textures and scripts/xmasify.shader.

Everything lives under models/mapobjects/xmasify/ and textures/xmasify/ so it
never collides with a map's own assets, and every converted map ships an
identical copy.
"""
import math
import os

import numpy as np

import md3
import texgen as tg
from md3 import Mesh, transform

M = "models/mapobjects/xmasify"
TREE_VARIANTS = ("", "_b", "_c")
T = "textures/xmasify"

GIFTS = {
    # name: (paper, pattern accent, ribbon, pattern)
    "gift_red": ((0.72, 0.04, 0.06), (0.95, 0.78, 0.25), (0.96, 0.82, 0.30), "stars"),
    "gift_green": ((0.05, 0.40, 0.14), (0.85, 0.10, 0.10), (0.85, 0.08, 0.10), "dots"),
    "gift_blue": ((0.10, 0.22, 0.62), (0.85, 0.88, 0.95), (0.92, 0.92, 0.96), "stars"),
    "gift_gold": ((0.85, 0.65, 0.20), (0.70, 0.05, 0.05), (0.75, 0.05, 0.08), "stripes"),
    "gift_white": ((0.93, 0.93, 0.95), (0.80, 0.08, 0.10), (0.10, 0.45, 0.18), "dots"),
    "candy_stripe": ((0.96, 0.95, 0.93), (0.82, 0.05, 0.08), (0.95, 0.78, 0.25), "stripes"),
}
ORNAMENTS = {
    "orn_red": (0.80, 0.03, 0.05),
    "orn_gold": (0.95, 0.70, 0.18),
    "orn_blue": (0.10, 0.30, 0.85),
    "orn_silver": (0.85, 0.87, 0.92),
}
STOCKINGS = {
    "stocking_red": (0.72, 0.05, 0.06),
    "stocking_green": (0.06, 0.40, 0.15),
}
LIGHTS = {
    # name: (color, phase)
    "light_red": ((1.0, 0.15, 0.10), 0.0),
    "light_green": ((0.20, 1.0, 0.25), 0.25),
    "light_gold": ((1.0, 0.75, 0.25), 0.5),
    "light_blue": ((0.25, 0.45, 1.0), 0.75),
}
GLOWS = set(LIGHTS) | {"star_glow"}  # additive sprites, see _sh


# ---------------------------------------------------------------- textures

def build_textures(root):
    p = lambda rel: os.path.join(root, rel)
    tg.save(tg.needles(256, seed=4), p(M + "/needles.tga"))
    # the tree's inner core: plain dark needles, no snow, so it reads as shadow between branches
    core = tg.fbm(128, 6, 3, 21)
    tg.save(np.stack([0.02 + 0.03 * core, 0.07 + 0.08 * core, 0.04 + 0.04 * core], -1), p(M + "/core.jpg"))
    spray, alpha = tg.pine_spray(256, 128, seed=4)
    tg.save(spray, p(M + "/spray.tga"), alpha)
    bark = tg.fbm(128, 12, 3, 8)
    tg.save(np.stack([0.25 + 0.15 * bark, 0.15 + 0.1 * bark, 0.08 + 0.05 * bark], -1), p(M + "/bark.jpg"))
    for name, (paper, accent, ribbon, pat) in GIFTS.items():
        tg.save(tg.gift_paper(256, paper, accent, ribbon, pat, seed=sum(map(ord, name))), p(M + "/%s.jpg" % name))
        # plain ribbon colour for bows
        tg.save(np.ones((16, 16, 3)) * np.array(ribbon), p(M + "/%s_bow.jpg" % name))
    for name, c in ORNAMENTS.items():
        n = tg.fbm(64, 16, 2, 3)
        tg.save(np.ones((64, 64, 3)) * np.array(c) * (0.9 + 0.1 * n[..., None]), p(M + "/%s.jpg" % name))
    for name, (c, _) in LIGHTS.items():
        # wide soft halo with a hot core: reads as a lit bulb even in daylight. Shape in alpha
        # (see texgen.glow_sprite): an additive jpg showed its square outline in distance fog
        rgb, alpha = tg.glow_sprite(64, c, falloff=1.4, core=0.35)
        tg.save(rgb, p(_sh(name) + ".tga"), alpha)
        bulb = np.clip(np.array(c) * 1.1 + 0.25, 0, 1)
        tg.save(np.ones((16, 16, 3)) * bulb, p(M + "/%s.jpg" % name.replace("light_", "bulb_")))
    tg.save(np.ones((16, 16, 3)) * np.array([0.04, 0.12, 0.05]), p(M + "/wire.jpg"))
    rgb, alpha = tg.glow_sprite(128, (1.0, 0.85, 0.4), falloff=1.6, core=0.2)
    tg.save(rgb, p(_sh("star_glow") + ".tga"), alpha)
    tg.save(np.ones((32, 32, 3)) * np.array([1.0, 0.80, 0.25]), p(M + "/star.jpg"))
    tg.save(tg.candy_stripes(128), p(M + "/candy.jpg"))
    snow = tg.snow_layer(128, 5)
    tg.save(snow, p(M + "/snowman.jpg"))
    tg.save(np.ones((16, 16, 3)) * 0.06, p(M + "/coal.jpg"))
    tg.save(np.ones((16, 16, 3)) * np.array([0.95, 0.45, 0.08]), p(M + "/carrot.jpg"))
    tg.save(np.ones((16, 16, 3)) * np.array([0.08, 0.08, 0.10]), p(M + "/hat.jpg"))
    scarf = tg.candy_stripes(64, turns=0)
    tg.save(scarf, p(M + "/scarf.jpg"))
    tg.save(np.ones((16, 16, 3)) * np.array([0.30, 0.18, 0.08]), p(M + "/twig.jpg"))
    # knitted stocking: felt colour with one white band per tile (bands run round the leg)
    for name, c in STOCKINGS.items():
        felt = tg.fbm(64, 10, 3, 31)[..., None]
        img = np.ones((64, 64, 3)) * np.array(c) * (0.85 + 0.15 * felt)
        img[26:36] = np.array([0.92, 0.92, 0.90]) * (0.9 + 0.1 * felt[26:36])
        tg.save(img, p(M + "/%s.jpg" % name))


def shader_text():
    out = ["// xmasify shared props - generated, do not edit by hand\n"]

    def lit(name, img, extra=""):
        # second stage is a small ambient floor: many maps have near-black shadow areas
        out.append("""%s/%s
{
	cull disable
	surfaceparm trans
	surfaceparm nonsolid
	{
		map %s
		rgbGen lightingDiffuse
	}
	{
		map %s
		blendFunc add
		rgbGen const ( 0.22 0.22 0.22 )
	}%s
}
""" % (M, name, img, img, extra))

    lit("needles", M + "/needles.tga")
    # alpha-tested branch cards; the ambient floor only lands where the needles were drawn
    out.append("""%s/spray
{
	cull disable
	surfaceparm trans
	surfaceparm nonsolid
	surfaceparm alphashadow
	{
		map %s/spray.tga
		alphaFunc GE128
		depthWrite
		rgbGen lightingDiffuse
	}
	{
		map %s/spray.tga
		blendFunc add
		depthFunc equal
		rgbGen const ( 0.12 0.12 0.12 )
	}
}
""" % (M, M, M))
    lit("bark", M + "/bark.jpg")
    lit("core", M + "/core.jpg")
    for g in GIFTS:
        lit(g, M + "/%s.jpg" % g)
        lit(g + "_bow", M + "/%s_bow.jpg" % g, """
	{
		map textures/effects/envmap_ice2.tga
		tcGen environment
		blendFunc add
		rgbGen const ( 0.25 0.25 0.25 )
	}""")
    for o in ORNAMENTS:
        # a little self-illumination so the shaded side of a bauble doesn't go black
        lit(o, M + "/%s.jpg" % o, """
	{
		map %s/%s.jpg
		blendFunc add
		rgbGen const ( 0.35 0.35 0.35 )
	}
	{
		map textures/effects/envmap_ice2.tga
		tcGen environment
		blendFunc add
		rgbGen const ( 0.5 0.5 0.5 )
	}""" % (M, o))
    for name, (_, phase) in LIGHTS.items():
        out.append("""%s
{
	cull disable
	nopicmip
	surfaceparm trans
	surfaceparm nonsolid
	surfaceparm nomarks
	deformVertexes autosprite
	{
		map %s.tga
		blendFunc GL_SRC_ALPHA GL_ONE
		rgbGen wave sin 1.0 0.3 %.2f 0.6
	}
}
""" % (_sh(name), _sh(name), phase))
        # the bulb itself: full-bright, ignores the map's lighting so it always looks lit
        bulb = name.replace("light_", "bulb_")
        out.append("""%s/%s
{
	cull disable
	surfaceparm trans
	surfaceparm nonsolid
	surfaceparm nomarks
	{
		map %s/%s.jpg
		rgbGen identity
	}
}
""" % (M, bulb, M, bulb))
    lit("wire", M + "/wire.jpg")
    out.append("""%s
{
	cull disable
	nopicmip
	surfaceparm trans
	surfaceparm nonsolid
	deformVertexes autosprite
	{
		map %s.tga
		blendFunc GL_SRC_ALPHA GL_ONE
		rgbGen wave sin 0.8 0.2 0 0.3
	}
}
""" % (_sh("star_glow"), _sh("star_glow")))
    lit("star", M + "/star.jpg", """
	{
		map textures/effects/envmap_ice2.tga
		tcGen environment
		blendFunc add
		rgbGen const ( 0.6 0.5 0.2 )
	}""")
    for name in ("candy", "snowman", "coal", "carrot", "hat", "scarf", "twig") + tuple(STOCKINGS):
        lit(name, M + "/%s.jpg" % name)
    return "".join(out)


# ---------------------------------------------------------------- models

def _sh(name):
    # the glow sprites changed from additive jpgs to alpha tgas: they get new names, because
    # shaders are global and an older Christmas map pk3 alongside would redefine the old ones
    return "%s/%s%s" % (M, name, "_a" if name in GLOWS else "")


def gift(kind, sx, sy, sz, bow=True):
    meshes = [md3.box(_sh(kind), sx, sy, sz)]
    if bow:
        b = Mesh(_sh(kind + "_bow"))
        loop = min(sx, sy) * 0.22
        for yaw in (35, 215):
            b.merge(md3.sphere("", 1.0, 8, 6),
                    transform(scale=(loop, loop * 0.45, loop * 0.75), yaw=yaw,
                              offset=(math.cos(math.radians(yaw)) * loop * 0.7,
                                      math.sin(math.radians(yaw)) * loop * 0.7, sz + loop * 0.35)))
        b.merge(md3.sphere("", loop * 0.3, 6, 4), transform(offset=(0, 0, sz + loop * 0.1)))
        meshes.append(b)
    return meshes


def collect(meshes_with_xforms):
    """Merge (meshes, xform) pairs into one mesh per shader."""
    by = {}
    for meshes, xf in meshes_with_xforms:
        for m in meshes:
            tgt = by.setdefault(m.shader, Mesh(m.shader))
            tgt.merge(m, xf)
    return list(by.values())


def present_pile(seed):
    r = np.random.default_rng(seed)
    kinds = list(GIFTS)
    parts = []
    layout = [(0, 0, 0), (34, 10, 0), (-28, 18, 0), (8, -30, 0), (4, 6, 1)]
    for i, (x, y, stacked) in enumerate(layout[:3 + int(r.integers(0, 3))]):
        sx, sy = r.uniform(18, 34), r.uniform(18, 34)
        sz = r.uniform(12, 28) if not stacked else r.uniform(10, 16)
        z = 0 if not stacked else 24
        if stacked:
            sx, sy = sx * 0.6, sy * 0.6
        kind = kinds[int(r.integers(len(kinds)))]
        parts.append((gift(kind, sx, sy, sz), transform(yaw=r.uniform(0, 90), offset=(x, y, z))))
    return collect(parts)


def bulb_shader(light_kind):
    """Full-bright bulb shader matching a light colour ("light_red" -> .../bulb_red)."""
    return _sh(light_kind.replace("light_", "bulb_"))


def _spray(mesh, pts, side, width, fold):
    """A folded needle-spray card along polyline `pts` (base to tip): a V cross-section so the
    branch reads from the side as well as from above. `side` is the horizontal perpendicular."""
    n = len(pts)
    rows = []
    for k, p in enumerate(pts):
        u = k / (n - 1)
        row = []
        for j, s in enumerate((-1.0, 0.0, 1.0)):
            q = p + side * s * width / 2 + np.array([0, 0, abs(s) * fold * width / 2])
            nrm = np.array([0, 0, 1.0]) - side * s * 0.4
            row.append(mesh.vert(tuple(q), tuple(nrm), (u, j / 2)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for j in range(2):
            mesh.tri(a[j], b[j], b[j + 1])
            mesh.tri(a[j], b[j + 1], a[j + 1])


def _branch_path(base, yaw, length, rise, droop, steps=6):
    """Centre line of one branch: out from the trunk, lifting a little, then sagging at the tip."""
    d = np.array([math.cos(yaw), math.sin(yaw), 0.0])
    t = np.linspace(0, 1, steps + 1)[:, None]
    return base + d * length * t + np.array([0, 0, 1.0]) * (rise * t - droop * t ** 2)


def _drape(hooks, sag, spacing, kinds, r, bulbs, light_size=22):
    """A light string hung between hook points, sagging between each pair. Returns parts."""
    hooks = np.asarray(hooks, float)
    path = []
    for a, b in zip(hooks, hooks[1:]):
        dist = np.linalg.norm(b - a)
        s = sag * r.uniform(0.6, 1.4) * dist / 60.0
        for t in np.linspace(0, 1, max(4, int(dist / 20)))[:-1]:
            path.append(a + (b - a) * t - np.array([0, 0, s * 4 * t * (1 - t)]))
    path.append(hooks[-1])
    path = np.array(path)
    parts = [([md3.wire(_sh("wire"), [tuple(p) for p in path], 0.7)], None)]
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    for i, s in enumerate(np.arange(spacing / 2, cum[-1], spacing)):
        p = np.array([np.interp(s, cum, path[:, k]) for k in range(3)]) - [0, 0, 2]
        kind = kinds[i % len(kinds)]
        parts.append(([md3.bulb(bulb_shader(kind), 1.8)], transform(offset=tuple(p))))
        parts.append(([md3.sprite_quad(_sh(kind), light_size)], transform(offset=tuple(p))))
        if bulbs is not None:
            bulbs.append((*p, *LIGHTS[kind][0], 0.4))
    return parts


def string_height(s, pitch, level):
    """How far down the string has come after `s` turns. level=0 is a steady spiral; higher values
    keep each row level for that fraction of the turn, then step down to the next row (garland rows)."""
    k, f = np.floor(s), s - np.floor(s)
    t = np.clip((f - level) / max(1e-6, 1 - level), 0, 1)
    return pitch * (k + t * t * (3 - 2 * t))


def light_scheme(r, kinds):
    """Colour order for one string: rotated, shuffled, or a one/two-colour theme."""
    kinds = list(kinds)
    x = r.random()
    if x < 0.4:
        off = int(r.integers(len(kinds)))
        return kinds[off:] + kinds[:off]
    if x < 0.6:
        r.shuffle(kinds)
        return kinds
    themes = [["light_gold"], ["light_red", "light_green"], ["light_blue", "light_gold"],
              ["light_red", "light_gold"], ["light_red", "light_green", "light_gold"]]
    return [k for k in themes[int(r.integers(len(themes)))] if k in kinds] or kinds


def _string_hooks(branches, env, z_lo, z_hi, r):
    """Hook points for one string wound round the placed tree the way a person does it: start at
    the top, walk round and round, laying the wire over a branch end every arm's length so each
    row sits a fairly even distance below the last, all the way to the bottom skirt."""
    outer = np.array([p[4:] for p, _, _ in branches])  # (branch, point, xyz): outer third of each branch
    orad = np.linalg.norm(outer[:, :, :2], axis=2)
    yaws = np.array([yaw for _, yaw, _ in branches])
    turns = (z_hi - z_lo) / r.uniform(44, 58)
    pitch = (z_hi - z_lo) / turns
    level = 0.0 if r.random() < 0.6 else r.uniform(0.6, 0.75)
    sign = 1 if r.random() < 0.5 else -1
    a = r.uniform(0, 2 * math.pi)
    s, hooks, used = 0.0, [], set()
    while True:
        z = z_hi - string_height(s, pitch, level)
        if z < z_lo:
            break
        # the branch nearest the wanted spot, the wire lying on it where it is level with the
        # row; no branch holds the wire twice
        rr = env(z) * 0.86
        da = np.abs((yaws - a + math.pi) % (2 * math.pi) - math.pi)
        fit = np.abs(outer[:, :, 2] - z) / (pitch * 0.2) + np.abs(orad - rr) / (0.12 * env(z) + 6)
        j = np.argmin(fit, axis=1)
        pt = outer[np.arange(len(outer)), j]
        cost = da / 0.4 + fit[np.arange(len(outer)), j]
        cost[list(used)] = np.inf
        k = int(np.argmin(cost))
        if cost[k] < 2.5:
            used.add(k)
            hooks.append(pt[k] + [0, 0, 2.5])
        else:  # nothing in reach: hang it on the outline
            hooks.append(np.array([math.cos(a) * rr, math.sin(a) * rr, z]))
        step = np.clip(r.uniform(36, 46) / (env(z) * 0.86), 0.3, 1.3)  # about an arm's reach along
        a += sign * step
        s += step / (2 * math.pi)
    return np.array(hooks)


def xmas_tree(seed=1, height=380.0, with_gifts=True, bulbs=None, light_spacing=11.0):
    """A fir built branch by branch: whorls of drooping branches clothed in needle-spray cards
    round a dark core, a few ornaments, bulbs scattered over the branches and one light string
    wound round the whole tree, resting on the branch ends.
    bulbs: optional list that receives (x, y, z, r, g, b, intensity) for every light."""
    r = np.random.default_rng(seed)
    parts = []
    base_z, top_z = 34.0, height - 40
    base_r = height * 0.40

    def env(z):  # outline radius at height z
        f = np.clip((z - base_z) / (top_z - base_z), 0, 1)
        return base_r * (1 - f) ** 0.9 + 6

    trunk = md3.lathe(_sh("bark"), [(13, 0), (10, base_z + 20), (6, (base_z + top_z) / 2), (2, top_z)], 10)
    parts.append(([trunk], None))
    # dark inner core: fills the gaps between branches so the tree has depth, not see-through
    core = [(env(z) * 0.45, z) for z in np.linspace(base_z + 10, top_z, 8)]
    parts.append(([md3.lathe(_sh("core"), core, 14, u_repeat=3, v_scale=96.0)], None))

    spray = Mesh(_sh("spray"))
    twig = Mesh(_sh("bark"))
    branches = []  # (path, yaw, length) for placing lights and ornaments
    z = base_z
    while z < top_z - 12:
        R = env(z)
        n = int(np.clip(R / 14, 4, 9))
        off = r.uniform(0, 2 * math.pi)
        for i in range(n):
            yaw = off + 2 * math.pi * (i + r.uniform(-0.25, 0.25)) / n
            L = R * r.uniform(0.85, 1.1)
            path = _branch_path(np.array([0, 0, z + r.uniform(-3, 3)]), yaw, L,
                                L * r.uniform(0.05, 0.2), L * r.uniform(0.15, 0.32))
            side = np.array([-math.sin(yaw), math.cos(yaw), 0.0])
            twig.merge(md3.tube("", [tuple(p) for p in path[:4]], max(1.0, L * 0.018), 3))
            _spray(spray, path[1:], side, max(18.0, L * 0.55), r.uniform(0.25, 0.5))
            # two side shoots so the branch fans out instead of being one flat blade
            for s in (-1, 1):
                k = int(r.integers(2, 4))
                sy = yaw + s * math.radians(r.uniform(30, 50))
                sl = L * r.uniform(0.35, 0.5)
                sp = _branch_path(path[k] - [0, 0, 2], sy, sl, sl * 0.05, sl * r.uniform(0.15, 0.3), 4)
                _spray(spray, sp, np.array([-math.sin(sy), math.cos(sy), 0.0]), max(12.0, sl * 0.6),
                       r.uniform(0.2, 0.45))
            branches.append((path, yaw, L))
        z += r.uniform(14, 22) * (1 - 0.3 * (z - base_z) / (top_z - base_z))
    # leader: a few upright sprays at the top under the star
    for i in range(4):
        yaw = i * math.pi / 2 + r.uniform(-0.3, 0.3)
        path = np.array([[0, 0, top_z - 18], [math.cos(yaw) * 6, math.sin(yaw) * 6, top_z + 4]])
        path = np.stack([np.linspace(path[0, k], path[1, k], 4) for k in range(3)], -1)
        _spray(spray, path, np.array([-math.sin(yaw), math.cos(yaw), 0.0]), 16, 0.3)
    parts.append(([spray, twig], None))

    # a few ornaments hanging under the branch ends
    orn_kinds = list(ORNAMENTS)
    for path, yaw, L in [branches[int(k)] for k in r.choice(len(branches), min(len(branches), int(r.integers(7, 11))),
                                                            replace=False)]:
        p = path[int(r.integers(4, 6))]
        rad = max(4.5, height * 0.016) * r.uniform(0.85, 1.2)
        kind = orn_kinds[int(r.integers(len(orn_kinds)))]
        parts.append(([md3.tube(_sh("orn_gold"), [tuple(p), tuple(p - [0, 0, 5])], 0.4, 3)], None))
        parts.append(([md3.sphere(_sh(kind), rad, 8, 6, z0=0)], transform(offset=tuple(p - [0, 0, 5 + rad]))))

    # bulbs scattered over the branches, sitting on the needles, each its own colour
    light_kinds = list(LIGHTS)
    if r.random() < 0.35:  # some trees go warm white only
        light_kinds = ["light_gold"]
    n_lights = int(height / light_spacing * 1.2)
    for k in r.choice(len(branches), n_lights, replace=len(branches) < n_lights):
        path, yaw, L = branches[int(k)]
        t = r.uniform(0.45, 0.95) * (len(path) - 1)
        i0 = int(t)
        p = path[i0] + (path[min(i0 + 1, len(path) - 1)] - path[i0]) * (t - i0)
        side = np.array([-math.sin(yaw), math.cos(yaw), 0.0])
        p = p + side * r.uniform(-0.2, 0.2) * L * 0.5 + [0, 0, 2.5]
        kind = light_kinds[int(r.integers(len(light_kinds)))]
        parts.append(([md3.bulb(bulb_shader(kind), 1.9)], transform(offset=tuple(p))))
        parts.append(([md3.sprite_quad(_sh(kind), 24)], transform(offset=tuple(p))))
        if bulbs is not None:
            bulbs.append((*p, *LIGHTS[kind][0], 0.5))
    # one string wound round the whole tree, top to bottom, resting on the branch ends
    hooks = _string_hooks(branches, env, base_z + 16, top_z - 26, r)
    parts += _drape(hooks, 8, 14, light_scheme(r, light_kinds), r, bulbs)

    # star
    star = Mesh(_sh("star"))
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        rad = 26 if i % 2 == 0 else 11
        pts.append((math.cos(a) * rad, math.sin(a) * rad))
    for side in (-1, 1):
        c = star.vert((0, side * 5, 0), (0, side, 0), (0.5, 0.5))
        ring = [star.vert((x, 0, z), (0, side, 0.0), (0.5, 0.5)) for x, z in pts]
        for i in range(10):
            a, b = ring[i], ring[(i + 1) % 10]
            star.tri(c, a, b) if side < 0 else star.tri(c, b, a)
    parts.append(([star], transform(offset=(0, 0, top_z + 22))))
    parts.append(([md3.sprite_quad(_sh("star_glow"), 80)], transform(offset=(0, 0, top_z + 22))))
    if bulbs is not None:
        bulbs.append((0, 0, top_z + 22, 1.0, 0.85, 0.4, 4.0))

    if with_gifts:
        for k in range(5):
            a = 2 * math.pi * k / 5 + 0.4
            rr = base_r * 0.75
            for meshes in [present_pile(seed * 10 + k)]:
                parts.append((meshes, transform(scale=0.8, yaw=math.degrees(a),
                                                offset=(math.cos(a) * rr, math.sin(a) * rr, 0))))
    return collect(parts)


def snowman():
    parts = []
    zs = 0.0
    for rad in (30, 22, 16):
        parts.append(([md3.sphere(_sh("snowman"), rad, 14, 10)], transform(offset=(0, 0, zs + rad * 0.92))))
        zs += rad * 1.75
    head_z = 30 * 1.75 + 22 * 1.75 + 16 * 0.92
    # eyes and buttons
    for side in (-1, 1):
        parts.append(([md3.sphere(_sh("coal"), 2.4, 6, 4)],
                      transform(offset=(14.5, side * 5.5, head_z + 4))))
    for k in range(3):
        parts.append(([md3.sphere(_sh("coal"), 2.8, 6, 4)],
                      transform(offset=(21, 0, 30 * 1.75 + 22 * 0.92 - 8 + k * 9))))
    carrot = md3.lathe(_sh("carrot"), [(3.5, 0), (0.3, 16)], 8)
    parts.append(([carrot], transform(pitch=90, offset=(14, 0, head_z))))
    hat_base = head_z + 12
    brim = md3.lathe(_sh("hat"), [(16, 0), (16, 1.5)], 14, cap_top=True, cap_bottom=True)
    crown = md3.lathe(_sh("hat"), [(10, 0), (10, 18)], 14, cap_top=True)
    parts.append(([brim], transform(roll=-8, offset=(0, 0, hat_base))))
    parts.append(([crown], transform(roll=-8, offset=(0, -0.5, hat_base + 1))))
    # scarf ring between body and head
    ring = [(math.cos(a) * 15, math.sin(a) * 15, 0) for a in np.linspace(0, 2 * math.pi, 17)]
    parts.append(([md3.tube(_sh("scarf"), ring, 4.5, 8, 1 / 20.0)],
                  transform(offset=(0, 0, 30 * 1.75 + 22 * 1.65))))
    tail = [(13, -6, 0), (17, -8, -12), (19, -9, -22)]
    parts.append(([md3.tube(_sh("scarf"), tail, 3.5, 6, 1 / 20.0)],
                  transform(offset=(0, 0, 30 * 1.75 + 22 * 1.65))))
    # twig arms
    mid_z = 30 * 1.75 + 22 * 0.92
    for side in (-1, 1):
        arm = [(0, side * 18, mid_z + 4), (0, side * 34, mid_z + 16), (2, side * 44, mid_z + 28)]
        parts.append(([md3.tube(_sh("twig"), arm, 1.6, 5)], None))
        parts.append(([md3.tube(_sh("twig"), [arm[1], (4, side * 40, mid_z + 30)], 1.1, 5)], None))
    return collect(parts)


def candy_cane(height=150.0):
    rad = 5.0
    hook_r = 20.0
    path = [(0, 0, z) for z in np.linspace(0, height - hook_r, 12)]
    for a in np.linspace(0, math.pi * 1.1, 14)[1:]:
        path.append((hook_r - math.cos(a) * hook_r, 0, height - hook_r + math.sin(a) * hook_r))
    return [md3.tube(_sh("candy"), path, rad, 12, 1 / 60.0)]


def wreath(radius=22.0):
    """Wall wreath, origin at its centre, hanging in the YZ plane and facing +X."""
    r = np.random.default_rng(5)
    parts = []
    ring = [(0, math.cos(a) * radius, math.sin(a) * radius) for a in np.linspace(0, 2 * math.pi, 25)]
    parts.append(([md3.tube(_sh("needles"), ring, 7.5, 10, 1 / 12.0)], None))
    # outer bushy layer, slightly offset so it isn't a perfect donut
    ring2 = [(1.5, math.cos(a) * (radius + 3), math.sin(a) * (radius + 3)) for a in np.linspace(0.13, 2 * math.pi + 0.13, 25)]
    parts.append(([md3.tube(_sh("needles"), ring2, 5.0, 8, 1 / 10.0)], None))
    for i in range(14):
        a = r.uniform(0, 2 * math.pi)
        rr = radius + r.uniform(-4, 4)
        kind = ("orn_red", "orn_gold")[i % 3 == 0]
        parts.append(([md3.sphere(_sh(kind), 2.2, 6, 4)],
                      transform(offset=(6.5, math.cos(a) * rr, math.sin(a) * rr))))
    for side in (-1, 1):
        parts.append(([md3.sphere(_sh("gift_red_bow"), 1.0, 8, 6)],
                      transform(scale=(3, 8, 5), roll=side * 25, offset=(7, side * 7, -radius + 2))))
        tail = [(7, side * 2, -radius), (7.5, side * 6, -radius - 12), (7, side * 9, -radius - 22)]
        parts.append(([md3.tube(_sh("gift_red_bow"), tail, 1.6, 5)], None))
    parts.append(([md3.sphere(_sh("gift_red_bow"), 3.2, 6, 4)], transform(offset=(8, 0, -radius + 2))))
    return collect(parts)


def light_string(width=192.0, swags=3, sag=18.0, bulbs=None):
    """Wall garland with fairy lights, centred on origin in the YZ plane, facing +X."""
    parts = []
    light_kinds = list(LIGHTS)
    hooks = np.linspace(-width / 2, width / 2, swags + 1)
    path = []
    for a, b in zip(hooks, hooks[1:]):
        for t in np.linspace(0, 1, 10)[:-1]:
            path.append((0, a + (b - a) * t, -sag * 4 * t * (1 - t)))
    path.append((0, hooks[-1], 0))
    parts.append(([md3.tube(_sh("needles"), path, 4.0, 8, 1 / 10.0)], None))
    n_lights = int(width / 14)
    for i in range(n_lights):
        y = -width / 2 + (i + 0.5) * width / n_lights
        seg = min(int((y + width / 2) / (width / swags)), swags - 1)
        a = hooks[seg]
        t = (y - a) / (width / swags)
        z = -sag * 4 * t * (1 - t) - 3
        kind = light_kinds[i % len(light_kinds)]
        parts.append(([md3.bulb(bulb_shader(kind), 1.8)], transform(offset=(4, y, z))))
        parts.append(([md3.sprite_quad(_sh(kind), 22)], transform(offset=(5, y, z))))
        if bulbs is not None:
            bulbs.append((5, y, z, *LIGHTS[kind][0], 1.0))
    for y in hooks:
        parts.append(([md3.sphere(_sh("gift_red_bow"), 3.0, 6, 4)], transform(offset=(4, y, 2))))
    return collect(parts)


def stocking(felt="stocking_red"):
    """Christmas stocking hung from a little gold loop at the origin, about 38u long. Like the
    wreath it hangs flat in the YZ plane facing +X (toe towards +Y), and it is only ~7u deep so
    it can sit against a bed end, a mantel or a wall."""
    flat = (0.6, 1.0, 1.0)
    parts = []
    leg = [(0, 0, -5), (0, 0, -14), (0, 0, -23), (0, 1.5, -28.5), (0, 5, -31.5), (0, 10, -32.5), (0, 14, -32)]
    parts.append(([md3.tube(_sh(felt), leg, 5.5, 10, 1 / 14.0)], transform(scale=flat)))
    parts.append(([md3.sphere(_sh(felt), 5.5, 10, 6)], transform(scale=flat, offset=(0, 14, -32))))
    # white fur cuff
    cuff = md3.lathe(_sh("snowman"), [(6.6, -9), (7.0, -4.5), (6.6, 0)], 12, cap_top=True)
    parts.append(([cuff], transform(scale=(0.62, 1.0, 1.0))))
    loop = [(0, math.cos(a) * 2.5, 2.0 + math.sin(a) * 2.5) for a in np.linspace(-0.3, math.pi + 0.3, 8)]
    parts.append(([md3.tube(_sh("orn_gold"), loop, 0.6, 5)], None))
    # a sprig of holly on the cuff
    for side in (-1, 1):
        parts.append(([md3.sphere(_sh("needles"), 1.0, 6, 4)],
                      transform(scale=(1.0, 3.2, 1.3), roll=side * 20, offset=(4.0, side * 3.4, -4.6))))
    for x, y, z in ((4.6, -1.3, -4.0), (4.6, 1.3, -4.0), (4.6, 0.0, -2.6)):
        parts.append(([md3.sphere(_sh("orn_red"), 1.3, 6, 4)], transform(offset=(x, y, z))))
    return collect(parts)


def bauble():
    """Replacement for the carried objective orb: a big glossy ornament."""
    parts = [([md3.sphere(_sh("orn_red"), 10, 16, 12, z0=0)], transform(offset=(0, 0, 10)))]
    cap = md3.lathe(_sh("orn_gold"), [(3.5, 0), (3.5, 3.5)], 10, cap_top=True)
    parts.append(([cap], transform(offset=(0, 0, 19.0))))
    loop = [(math.cos(a) * 2.0, 0, 2.0 + math.sin(a) * 2.0) for a in np.linspace(-0.3, math.pi + 0.3, 8)]
    parts.append(([md3.tube(_sh("orn_gold"), loop, 0.6, 5)], transform(offset=(0, 0, 22))))
    return collect(parts)


def build_models(root):
    """Write all models; returns {model path: [bulb tuples in model space]} for light baking."""
    d = os.path.join(root, M)
    os.makedirs(d, exist_ok=True)
    bulbs = {M + "/lights.md3": []}
    # three versions of each tree, strung differently; placements pick one by position
    for name, seeds, gifts in (("tree", (3, 11, 19), True), ("tree_plain", (7, 13, 23), False)):
        for v, seed in zip(TREE_VARIANTS, seeds):
            path = "%s/%s%s.md3" % (M, name, v)
            bulbs[path] = []
            md3.write_md3(os.path.join(d, "%s%s.md3" % (name, v)),
                          xmas_tree(seed=seed, with_gifts=gifts, bulbs=bulbs[path]))
    for i in range(3):
        md3.write_md3(os.path.join(d, "presents%d.md3" % (i + 1)), present_pile(100 + i))
    md3.write_md3(os.path.join(d, "snowman.md3"), snowman())
    md3.write_md3(os.path.join(d, "candycane.md3"), candy_cane())
    md3.write_md3(os.path.join(d, "bauble.md3"), bauble())
    md3.write_md3(os.path.join(d, "wreath.md3"), wreath())
    md3.write_md3(os.path.join(d, "stocking.md3"), stocking("stocking_red"))
    md3.write_md3(os.path.join(d, "stocking_green.md3"), stocking("stocking_green"))
    md3.write_md3(os.path.join(d, "lights.md3"), light_string(bulbs=bulbs[M + "/lights.md3"]))
    return bulbs


def build(root):
    build_textures(root)
    bulbs = build_models(root)
    os.makedirs(os.path.join(root, "scripts"), exist_ok=True)
    with open(os.path.join(root, "scripts", "xmasify.shader"), "w") as f:
        f.write(shader_text())
    return bulbs


if __name__ == "__main__":
    import sys
    build(sys.argv[1])
