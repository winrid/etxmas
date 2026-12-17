"""Snow for maps built from stock textures, decided per surface.

A texture like wood_c13 can be a sunny deck outside and a floor indoors, so we
can't simply snow the texture. Instead every up-facing surface that can see
the sky is pointed at a snowy copy of its shader (textures/<map>/snow/...),
leaving indoor uses untouched. Brush sides under those surfaces get the snow
surface flag so footsteps crunch outside only.
"""
import hashlib
import io
import re
import zipfile

import numpy as np
from PIL import Image

import bsp as B
import texgen as tg

FULL_SNOW = re.compile(r"grass|dirt|sand|terrain|ground|mud|soil|earth|desert|gravel|field|meadow|"
                       r"rock|cliff|hill|snow|ice|blend", re.I)
HEAVY = re.compile(r"roof|tile|shingle", re.I)
SKIP = re.compile(r"common/|sky|liquid|water|alpha|decal|glass|window|fence|ladder|effects|light|"
                  r"fog|mirror|portal|trigger|clip|caulk|hint|origin|nodraw|grate|mesh", re.I)


class ShaderLibrary:
    """Shader scripts + images from the map pk3 and the stock paks (map pk3 wins)."""

    def __init__(self, map_zip, stock_paths):
        self.zips = [map_zip] + [zipfile.ZipFile(p) for p in stock_paths]
        self.blocks = {}
        for z in reversed(self.zips):  # later (map pk3) overrides earlier (stock)
            for n in z.namelist():
                if n.startswith("scripts/") and n.endswith(".shader"):
                    try:
                        text = z.read(n).decode("latin1")
                    except zipfile.BadZipFile:
                        continue
                    for name, block in _split_blocks(text):
                        self.blocks[name.lower()] = block

    def read(self, path):
        for z in self.zips:
            for ext in ("", ".tga", ".jpg", ".TGA", ".JPG"):
                p = path + ext
                try:
                    return z.read(p)
                except (KeyError, zipfile.BadZipFile):
                    continue
        return None

    def diffuse_image(self, shader_name):
        """Path of the main colour image of a shader (script or implicit), or None."""
        block = self.blocks.get(shader_name.lower())
        if block is None:
            return shader_name
        if re.search(r"\b(alphaFunc|surfaceparm\s+trans|deformVertexes|cull\s+(none|disable|twosided))", block, re.I):
            return None  # see-through / animated: leave alone
        m = re.search(r"implicit\w*\s+(\S+)", block, re.I)
        if m:
            return shader_name if m.group(1) == "-" else re.sub(r"\.(tga|jpg)$", "", m.group(1), flags=re.I)
        for mm in re.finditer(r"^\s*(?:map|clampmap)\s+(\S+)", block, re.I | re.M):
            if not mm.group(1).startswith("$"):
                return re.sub(r"\.(tga|jpg)$", "", mm.group(1), flags=re.I)
        return None

    def tcmods(self, shader_name):
        """tcMod lines from the stage holding the diffuse image, so snowy copies tile the same."""
        block = self.blocks.get(shader_name.lower())
        if not block:
            return []
        for stage in re.findall(r"\{([^{}]*)\}", block):
            if re.search(r"^\s*(?:map|clampmap)\s+(?!\$)\S+", stage, re.I | re.M):
                return [ln.strip() for ln in stage.splitlines() if ln.strip().lower().startswith("tcmod")]
        return []

    def image(self, path):
        data = self.read(path)
        if data is None:
            return None
        try:
            return tg.from_img(Image.open(io.BytesIO(data)).convert("RGB"))
        except Exception:
            return None


def _split_blocks(text):
    clean = re.sub(r"//[^\n]*", lambda m: " " * len(m.group(0)), text)
    out, i, n = [], 0, len(text)
    while i < n:
        j = clean.find("{", i)
        if j < 0:
            break
        head = clean[i:j].split()
        depth, k = 0, j
        while k < n:
            if clean[k] == "{":
                depth += 1
            elif clean[k] == "}":
                depth -= 1
                if depth == 0:
                    break
            k += 1
        if head:
            out.append((head[-1], text[j:k + 1]))
        i = k + 1
    return out


def _sky_exposed(m, p, cache):
    key = tuple((p // 64).astype(int))
    if key in cache:
        return cache[key]
    # include brush entities: a func_static roof still keeps the snow off the floor below
    start = p + [0, 0, 4]
    for _ in range(8):
        f, hit, n, sh = m.trace(start, p + [0, 0, 16384], B.CONTENTS_SOLID | B.ALL_MODELS)
        # invisible clip brushes (e.g. a map-wide common/clipweap ceiling) don't keep snow off:
        # step through them and keep looking up
        if f >= 1.0 or sh is None or not re.search(r"common/.*clip", sh.lower()):
            break
        z = hit[2] + 2
        while z < p[2] + 16384 and m.trace((p[0], p[1], z), (p[0], p[1], z + 31), B.CONTENTS_SOLID)[0] < 1.0:
            z += 32
        start = np.array([p[0], p[1], z])
    exposed = f >= 1.0 or (sh is not None and "sky" in sh.lower())
    if not exposed and f < 1.0:
        idx = m.shader_index(sh)
        exposed = idx >= 0 and bool(m.shaders[idx].sflags & B.SURF_SKY)
    cache[key] = exposed
    return exposed


def apply(m, dst, lib, out, cfg, log=print, orig_name=lambda n: n):
    """Redirect sky-exposed floors/roofs to snowy shader copies. Returns shader text to add.
    orig_name maps a (possibly renamed) BSP shader name back to the name in the source pk3."""
    min_up = cfg.get("min_up", 0.6)
    overrides = cfg.get("textures", {})  # shader name substring -> {"mode": full|overlay|skip, "snow": f}
    cache = {}
    variants = {}  # original shader index -> new index (or None = not snowable)
    shader_text = []
    exposed_pts = []
    counts = {"full": 0, "overlay": 0, "surfaces": 0}

    def mode_for(name):
        for key, rule in overrides.items():
            if key.lower() in name.lower():
                return rule
        if SKIP.search(name):
            return {"mode": "skip"}
        if FULL_SNOW.search(name.split("/")[-1]):
            return {"mode": "full"}
        if HEAVY.search(name):
            return {"mode": "overlay", "snow": 0.8}
        return {"mode": "overlay", "snow": cfg.get("default_snow", 0.55)}

    def variant(si):
        if si in variants:
            return variants[si]
        sh = m.shaders[si]
        rule = mode_for(sh.name)
        variants[si] = None
        if rule["mode"] == "skip" or sh.sflags & (B.SURF_SKY | B.SURF_NODRAW) or not sh.cflags & 1:
            return None
        flat = sh.name.replace("textures/", "").replace("/", "_")
        # short, map-unique name: ET names are capped at 63 chars and different maps'
        # snowed copies of the same stock texture must not collide
        new_name = "textures/xs_%s/%03d" % (hashlib.md5(dst.encode()).hexdigest()[:6], len(variants))
        img_path = new_name + ".jpg"
        if rule["mode"] == "full":
            out.add_image(img_path, tg.snow_layer(256, seed=len(flat)))
            counts["full"] += 1
        else:
            src = lib.diffuse_image(orig_name(sh.name))
            img = lib.image(src) if src else None
            if img is None:
                return None
            if max(img.shape[:2]) > 512:
                im = Image.fromarray((img * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS)
                img = np.asarray(im, np.float64) / 255
            out.add_image(img_path, tg.overlay_snow(img, rule.get("snow", 0.55), seed=len(flat),
                                                    crevice_bias=rule.get("crevice_bias", 0.6)))
            counts["overlay"] += 1
        tcmods = "".join("\t\t%s\n" % t for t in lib.tcmods(orig_name(sh.name)))
        shader_text.append("""%s
{
	qer_editorimage %s
	surfaceparm snowsteps
	{
		map $lightmap
		rgbGen identity
	}
	{
		map %s
		blendFunc filter
		rgbGen identity
%s	}
}
""" % (new_name, img_path, img_path, tcmods))
        flags = (sh.sflags & ~(B.SURF_GRASS | B.SURF_GRAVEL | B.SURF_ROOF | 0x40000 | 0x1000)) | B.SURF_SNOW
        variants[si] = m.add_shader(new_name, flags, sh.cflags)
        return variants[si]

    # every surface, brush entities included (a func_static roof should get snow too).
    # World surfaces that are partly covered (one floor face running from a yard into a
    # cave) are split by triangle so only the open-air part gets snow.
    indexes = np.frombuffer(m.raw["drawindexes"], "<i4")
    n_world = int(m.models[0]["numSurfaces"])
    splits = []
    for si in range(len(m.surfaces)):
        s = m.surfaces[si]
        if s["type"] not in (1, 2, 3) or s["lmNum"] < 0:
            continue
        v = m.drawverts[s["firstVert"]:s["firstVert"] + s["numVerts"]]
        pts = v["xyz"].astype(np.float64)
        c = pts.mean(0)
        if s["type"] in (1, 3) and si < n_world and s["numIndexes"] > 3:
            # slope from the real faces (area-weighted), not the smoothed vertex normals that
            # make a gentle ramp look steep. Judged per surface: per-triangle slope cuts
            # terrain into hard-edged snow / rock triangles
            f = int(s["firstIndex"])
            tris = indexes[f:f + int(s["numIndexes"])].reshape(-1, 3)
            a, b, cc = pts[tris[:, 0]], pts[tris[:, 1]], pts[tris[:, 2]]
            fn = np.cross(b - a, cc - a)
            vn = v["normal"][tris].mean(1)
            fn *= np.where((fn * vn).sum(1) < 0, -1.0, 1.0)[:, None]
            up = fn.sum(0)
            if up[2] / max(np.linalg.norm(up), 1e-9) < min_up:
                continue
            # but split by sky: a floor running from a yard into a cave only snows outside
            open_air = np.array([_sky_exposed(m, pts[t].mean(0), cache) for t in tris])
            if not open_air.any():
                continue
            new = variant(int(s["shader"]))
            if new is None:
                continue
            if open_air.all():
                m.surfaces[si]["shader"] = new
            else:
                splits.append((si, tris[~open_air].copy(), tris[open_air].copy(), new))
            counts["surfaces"] += 1
            exposed_pts.append(c)
            continue
        if v["normal"][:, 2].mean() < min_up:
            continue
        # sample a few points: centre and toward the corners
        probes = [c] + [c + (p - c) * 0.7 for p in pts[:: max(1, len(pts) // 4)][:4]]
        if sum(_sky_exposed(m, p, cache) for p in probes) < (len(probes) + 1) // 2:
            continue
        new = variant(int(s["shader"]))
        if new is None:
            continue
        m.surfaces[si]["shader"] = new
        counts["surfaces"] += 1
        exposed_pts.append(c)
    m.split_surfaces(splits)

    # brush sides: footsteps come from collision, not render surfaces
    planes = np.frombuffer(m.raw["planes"], np.dtype([("n", "<f4", 3), ("d", "<f4")]))
    brushes = np.frombuffer(m.raw["brushes"], np.dtype([("first", "<i4"), ("num", "<i4"), ("shader", "<i4")]))
    sides = np.frombuffer(m.raw["brushsides"], np.dtype([("plane", "<i4"), ("shader", "<i4")])).copy()
    n_sides = 0
    for bi in range(len(brushes)):
        b = brushes[bi]
        for k in range(b["first"], b["first"] + b["num"]):
            pl = planes[sides[k]["plane"]]
            if pl["n"][2] < 0.7:
                continue
            new = variants.get(int(sides[k]["shader"]))
            if new is None:
                continue
            # top face of this brush: probe its middle
            lo, hi = _brush_bounds(planes, sides, b)
            mid = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2]])
            if _sky_exposed(m, mid, cache):
                sides[k]["shader"] = new
                n_sides += 1
    m.raw["brushsides"] = sides.tobytes()
    log("  autosnow: %d surfaces snowed (%d split at a roof edge) using %d overlay + %d full-snow textures; "
        "%d brush sides crunch" % (counts["surfaces"], len(splits), counts["overlay"], counts["full"], n_sides))
    return "".join(shader_text)


def _brush_bounds(planes, sides, b):
    lo, hi = np.full(3, -1e9), np.full(3, 1e9)
    for k in range(b["first"], b["first"] + b["num"]):
        n = planes[sides[k]["plane"]]["n"]
        d = planes[sides[k]["plane"]]["d"]
        for a in range(3):
            if np.isclose(n[a], 1):
                hi[a] = d
            elif np.isclose(n[a], -1):
                lo[a] = -d
    return lo, hi


def fogvars(fog):
    """fogvars line for [r, g, b, distance]. ET reads a value above 1 as linear fog out to that
    distance, and then never draws the sky (the screen is cleared to the fog colour), so night
    skies lost their stars and skyboxes went flat. Below 1 it is an exponential density and the
    sky still draws; 2 / distance leaves ~86% fog at the configured distance."""
    return "fogvars ( %.2f %.2f %.2f ) %.6f" % (fog[0], fog[1], fog[2], 2.0 / fog[3])


WINTER_SKY = """%(name)s
{
	qer_editorimage textures/xmasify/sky_clouds.jpg
	surfaceparm noimpact
	surfaceparm nolightmap
	surfaceparm sky
	surfaceparm nodlight
	nopicmip
	skyparms - 512 -
	%(fogvars)s
	{
		map textures/xmasify/sky_base.jpg
		tcMod scale 1 1
	}
	{
		map textures/xmasify/sky_clouds.jpg
		blendFunc blend
		tcMod scale 3 3
		tcMod scroll 0.004 0.0015
	}
	{
		map textures/xmasify/sky_clouds2.jpg
		blendFunc filter
		tcMod scale 5 5
		tcMod scroll -0.002 0.003
	}
}
"""


def fog_existing_sky(m, lib, dst, fog, orig_name, rename, log=print):
    """Copy each of the map's sky shaders under a per-map name with fogvars set, and point
    the BSP at the copy (the original map keeps its own sky). Returns shader text.
    orig_name: BSP name -> name in the source pk3; rename: source path -> path in our pk3."""
    out = []
    copies = {}
    for s in m.shaders:
        if not s.sflags & B.SURF_SKY:
            continue
        if s.name not in copies:
            block = lib.blocks.get(orig_name(s.name).lower())
            if block is None:
                log("  fog: no shader script for sky %s; skipped" % s.name)
                continue
            new = "%s%d" % (sky_name(dst), len(copies))
            body = re.sub(r"^[ \t]*fogvars[^\n]*\n", "", block, flags=re.I | re.M).rstrip()
            body = body[:-1] + "\t%s\n}" % fogvars(fog)
            out.append("%s\n%s\n" % (new, rename(body)))  # map-owned sky images were renamed too
            copies[s.name] = new
        s.name = copies[s.name]
    log("  fog: applied to %d sky shader(s)" % len(copies))
    return "".join(out)


FOLIAGE = re.compile(r"grass|leaf|leaves|bush|shrub|tree|branch|plant|fern|foliage|hedge|ivy|weed|reed|palm", re.I)


def frost_foliage(m, lib, out, dst, orig_name, rename, amount=0.55, log=print):
    """Give see-through plant textures (alphaFunc cut-outs: grass tufts, leaves, bushes) a
    frosted copy and point the map at it. Alpha is kept so the shapes don't change."""
    tag = hashlib.md5(dst.encode()).hexdigest()[:6]
    text, done = [], {}
    for s in m.shaders:
        src_name = orig_name(s.name)
        if not FOLIAGE.search(src_name.split("/")[-1]) and not FOLIAGE.search(src_name):
            continue
        block = lib.blocks.get(src_name.lower())
        if block is None or not re.search(r"alphaFunc", block, re.I):
            continue
        if s.name in done:
            s.name = done[s.name]
            continue
        maps = [mm.group(1) for mm in re.finditer(r"^\s*(?:map|clampmap)\s+(\S+)", block, re.I | re.M)
                if not mm.group(1).startswith("$")]
        if not maps:
            continue
        img_path = re.sub(r"\.(tga|jpg)$", "", maps[0], flags=re.I)
        data = lib.read(img_path)
        if data is None:
            continue
        try:
            rgba = tg.from_img(Image.open(io.BytesIO(data)).convert("RGBA"))
        except Exception:
            continue
        rgb, alpha = rgba[..., :3], rgba[..., 3]
        h, w = alpha.shape
        n = tg.fbm(max(h, w), max(h, w) / 6, 3, len(img_path))[:h, :w]
        # more frost toward the top of the texture (tips of grass / upper leaves)
        top = np.linspace(1.0, 0.6, h)[:, None]
        k = np.clip(amount * top * (0.7 + 0.6 * n), 0, 0.9)[..., None]
        frosted = rgb * (1 - k) + np.array([0.93, 0.96, 1.0]) * k
        new = "textures/xs_%s/f%02d" % (tag, len(done))
        out.add_image(new + ".tga", frosted, alpha)
        body = block.replace(maps[0], new + ".tga")
        text.append("%s\n%s\n" % (new, rename(body)))
        done[s.name] = new
        s.name = new
    log("  frost: %d foliage textures frosted" % len(done))
    return "".join(text)


NIGHT_SKY = """%(name)s
{
	qer_editorimage textures/xmasify/night_stars.jpg
	surfaceparm noimpact
	surfaceparm nolightmap
	surfaceparm sky
	surfaceparm nodlight
	nopicmip
	nomipmaps
	skyparms - 512 -
	%(fogvars)s
	{
		map textures/xmasify/night_stars.jpg
		tcMod scale 3 3
	}
	{
		map textures/xmasify/night_clouds.jpg
		blendFunc add
		tcMod scale 2 2
		tcMod scroll 0.002 0.001
	}
}
"""


def night_sky(out, fog, dist, dst):
    """Dark blue starry sky with a faint drifting haze; returns its shader text."""
    size = 512
    r = np.random.default_rng(12)
    y = np.linspace(0, 1, size)[:, None] * np.ones((1, size))
    base = np.stack([0.02 + 0.03 * y, 0.03 + 0.04 * y, 0.08 + 0.08 * y], -1)
    stars = np.zeros((size, size))
    n = 900
    xs, ys = r.integers(0, size, n), r.integers(0, size, n)
    # 2x2 texels at least: single texels were lost to JPEG and texture filtering
    val = 0.35 + 0.65 * r.uniform(0.3, 1.0, n) ** 2
    for x, y, v in zip(xs, ys, val):
        stars[y:y + 2, x:x + 2] = np.maximum(stars[y:y + 2, x:x + 2], v)
    bright = r.choice(n, 60)  # a few bigger stars
    for i in bright:
        stars[max(ys[i] - 1, 0):ys[i] + 3, max(xs[i] - 1, 0):xs[i] + 3] = np.maximum(
            stars[max(ys[i] - 1, 0):ys[i] + 3, max(xs[i] - 1, 0):xs[i] + 3], 0.9)
    img = np.clip(base + stars[..., None] * np.array([0.95, 0.97, 1.0]), 0, 1)
    out.add_image("textures/xmasify/night_stars.jpg", img)
    haze = tg.fbm(256, 64, 4, 91)
    out.add_image("textures/xmasify/night_clouds.jpg",
                  np.clip((haze - 0.45) * 0.25, 0, 1)[..., None] * np.array([0.6, 0.7, 1.0]))
    return NIGHT_SKY % {"name": sky_name(dst), "fogvars": fogvars(list(fog) + [dist])}


def sky_name(dst):
    """Per-map sky shader name: fog lives in the sky shader, and maps want different fog."""
    return "textures/xs_%s/sky" % hashlib.md5(dst.encode()).hexdigest()[:6]


def winter_sky(out, fog, dist, dst):
    """Overcast winter sky (a scrolling cloud layer); returns its shader text."""
    base = np.ones((64, 64, 3)) * np.array([0.72, 0.76, 0.84])
    out.add_image("textures/xmasify/sky_base.jpg", base)
    n = tg.fbm(256, 64, 5, 41)
    clouds = np.clip(0.75 + 0.35 * (n[..., None] - 0.5), 0, 1) * np.array([0.92, 0.94, 0.98])
    alpha = np.clip((n - 0.35) * 2.2, 0, 1)
    out.add_image("textures/xmasify/sky_clouds.jpg", clouds * alpha[..., None] + np.array([0.72, 0.76, 0.84]) * (1 - alpha[..., None]))
    n2 = tg.fbm(256, 40, 4, 77)
    out.add_image("textures/xmasify/sky_clouds2.jpg", np.clip(0.85 + 0.25 * n2, 0, 1)[..., None] * np.ones(3))
    return WINTER_SKY % {"name": sky_name(dst), "fogvars": fogvars(list(fog) + [dist])}
