"""Map-only Christmas reskins of stock player/weapon textures via mapscript `remapshader`.

Helmets get Santa red with a white fur band painted exactly where the helmet's
lower rim lands in texture space (found from the helmet MD3), grenades turn to
packed snow, and health / ammo packs get wrapped.
"""
import io
import zipfile

import numpy as np
from PIL import Image, ImageDraw

import md3
import props
import texgen as tg

T = "textures/xmasify/players"


def _tex(z, path):
    for ext in ("", ".tga", ".jpg"):
        try:
            return tg.from_img(Image.open(io.BytesIO(z.read(path + ext))).convert("RGB"))
        except KeyError:
            continue
    raise KeyError(path)


def rim_mask(model, size, band=0.22, surface="helmet", ss=4):
    """Fur band in texture space. ET's helmets are unwrapped with the rim along the bottom
    edge of each UV island, so the band is a strip of `band` (fraction of texture height)
    along the bottom of every covered run in each texel column. Short runs (small islands
    like a cap's crown) are left alone."""
    w, h = size
    W, H = w * ss, h * ss
    cover = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(cover)
    for s in model:
        if s["name"] != surface:
            continue
        st = s["st"] - np.floor(s["st"].min(0))  # drop the integer wrap offset
        for tri in s["tris"]:
            d.polygon([(st[i, 0] * W, st[i, 1] * H) for i in tri], fill=255)
    cov = np.asarray(cover) > 127
    k = band * H
    out = np.zeros((H, W))
    ys = np.arange(H)
    for x in range(W):
        col = cov[:, x]
        if not col.any():
            continue
        edges = np.flatnonzero(np.diff(np.concatenate([[0], col.astype(np.int8), [0]])))
        for top, bottom in zip(edges[::2], edges[1::2]):
            if bottom - top < 1.6 * k:
                continue
            dist = bottom - ys[top:bottom]
            out[top:bottom, x] = np.clip((k - dist) / (0.08 * k) + 0.5, 0, 1)
    img = Image.fromarray((out * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS)
    return np.asarray(img, np.float64) / 255.0


def santa_texture(orig, rim):
    lum = orig.mean(-1, keepdims=True)
    # keep only a hint of the original surface detail (shading, dents) under the red
    detail = 0.85 + 0.18 * np.clip(lum / max(lum.mean(), 1e-3) - 1, -1, 1)
    red = np.clip(np.array([0.70, 0.05, 0.06]) * detail, 0, 1)
    n = tg.fbm(max(orig.shape[:2]), 3, 2, 21)[:orig.shape[0], :orig.shape[1]]
    fur = np.clip(np.array([0.95, 0.95, 0.93]) * (0.86 + 0.14 * n)[..., None], 0, 1)
    return red * (1 - rim[..., None]) + fur * rim[..., None]


def build(out, pak0, budget=30):
    """Adds textures to `out` (Pk3Out); returns (shader text, [(old, new), ...], groups used)."""
    z = zipfile.ZipFile(pak0)
    remaps, shaders = [], []

    def shader(name, image, env=0.0):
        shine = """
	{
		map textures/effects/envmap_ice2.tga
		tcGen environment
		blendFunc add
		rgbGen const ( %.2f %.2f %.2f )
	}""" % (env, env, env) if env else ""
        shaders.append("""%s
{
	{
		map %s
		rgbGen lightingDiffuse
	}%s
}
""" % (name, image, shine))

    # Each group is (name, [(old, new)], builder). remapshader costs one slot in ET's
    # 32-entry shader table per unique old AND new name, and the map's own script uses
    # some, so groups are added in priority order only while they fit `budget`.
    def helmets():
        pairs = []
        for team in ("allied", "axis"):
            helmet = md3.read_md3(z.read("models/players/temperate/%s/helmet.md3" % team))
            orig = _tex(z, "models/players/temperate/%s/soldier/helmet" % team)
            new = "%s/%s_helmet" % (T, team)  # one per team: saves 6 shader slots
            out.add_image(new + ".jpg", santa_texture(orig, rim_mask(helmet, (orig.shape[1], orig.shape[0]))))
            shader(new, new + ".jpg")
            pairs += [("models/players/temperate/%s/%s/helmet" % (team, cls), new)
                      for cls in ("soldier", "medic", "engineer", "fieldops")]
        return pairs

    def caps():
        pairs = []
        for team in ("allied", "axis"):
            cap = md3.read_md3(z.read("models/players/temperate/%s/cap.md3" % team))
            old = "models/players/temperate/%s/cvops/cap" % team
            orig = _tex(z, old)
            new = "%s/%s_cvops_cap" % (T, team)
            out.add_image(new + ".jpg", santa_texture(orig, rim_mask(cap, (orig.shape[1], orig.shape[0]), band=0.18)))
            shader(new, new + ".jpg")
            pairs.append((old, new))
        return pairs

    def snowballs():
        out.add_image(T + "/snowball.jpg", tg.snow_layer(128, 31) * 0.97)
        shader(T + "/snowball", T + "/snowball.jpg", env=0.12)
        return [(old, T + "/snowball") for old in
                ("models/weapons2/grenade/grenade_us", "models/ammo/grenade", "models/weapons2/grenade/grenade")]

    def packs():
        # wrapped presents (pattern only: the packs' UV layout is unknown)
        paper, accent, ribbon, pat = props.GIFTS["gift_green"]
        new = T + "/wrap_gift"
        out.add_image(new + ".jpg", tg.gift_paper(256, paper, accent, ribbon, pat, seed=9, ribbons=False))
        shader(new, new + ".jpg")
        return [(old, new) for old in ("models/multiplayer/supplies/healthbox",
                                       "models/multiplayer/supplies/ammobox",
                                       "models/multiplayer/supplies/ammobox_2")]

    costs = {"helmets": 10, "snowballs": 4, "packs": 4, "caps": 4}
    builders = {"helmets": helmets, "snowballs": snowballs, "packs": packs, "caps": caps}
    used = []
    for group in ("helmets", "snowballs", "packs", "caps"):
        if costs[group] <= budget:
            remaps += builders[group]()
            budget -= costs[group]
            used.append(group)
    return "".join(shaders), remaps, used


def preview(pak0, path):
    """Side-by-side original / santa texture for each helmet, for eyeballing the rim band."""
    z = zipfile.ZipFile(pak0)
    rows = []
    for team in ("allied", "axis"):
        helmet = md3.read_md3(z.read("models/players/temperate/%s/helmet.md3" % team))
        orig = _tex(z, "models/players/temperate/%s/soldier/helmet" % team)
        img = santa_texture(orig, rim_mask(helmet, (orig.shape[1], orig.shape[0])))
        rows.append(np.concatenate([orig, img], 1))
        cap = md3.read_md3(z.read("models/players/temperate/%s/cap.md3" % team))
        orig = _tex(z, "models/players/temperate/%s/cvops/cap" % team)
        img = santa_texture(orig, rim_mask(cap, (orig.shape[1], orig.shape[0]), band=0.18))
        pad = np.zeros((orig.shape[0], 512 - 2 * orig.shape[1], 3))
        rows.append(np.concatenate([orig, img, pad], 1))
    tg.to_img(np.concatenate(rows, 0)).resize((1024, 2 * sum(r.shape[0] for r in rows)), Image.NEAREST).save(path)
