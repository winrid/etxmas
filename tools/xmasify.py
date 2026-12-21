"""Turn an ET map pk3 into a standalone Christmas variant.

usage: xmasify.py <config.json> [--out <pk3 path>]

The new map gets its own name (e.g. mml_minastirith_xmas) so it can sit next
to the original and be put on a server without checksum clashes. All of the
original map's own assets are copied under the new name; stock ET assets
(pak0-2) are referenced as-is.
"""
import argparse
import hashlib
import io
import json
import math
import os
import re
import shutil
import zipfile

import numpy as np
from PIL import Image

import arches
import autosnow
import bake
import bsp as B
import decor
import lanterns
import md3 as md3_mod
import props
import santa
import texgen as tg
import towers

HERE = os.path.dirname(os.path.abspath(__file__))
MD3_BUDGET_MB = 12.0  # of ET's 24 MB model cache; see the check after the pk3 is written
PAK1 = os.path.join(os.path.dirname(tg.PAK0), "pak1.pk3")
PAK2 = os.path.join(os.path.dirname(tg.PAK0), "pak2.pk3")
GREETING = "Merry Christmas from WinrickLabs!"  # opens every map's briefing


# ------------------------------------------------------------------ shaders

def split_shader_blocks(text):
    """Yield (name, full_text) for each top-level shader block, comments kept with the block."""
    blocks, i, n = [], 0, len(text)
    clean = re.sub(r"//[^\n]*", lambda m: " " * len(m.group(0)), text)
    while i < n:
        j = clean.find("{", i)
        if j < 0:
            break
        name = clean[i:j].strip().split()[-1] if clean[i:j].strip() else ""
        depth, k = 0, j
        while k < n:
            if clean[k] == "{":
                depth += 1
            elif clean[k] == "}":
                depth -= 1
                if depth == 0:
                    break
            k += 1
        blocks.append((name, text[i:k + 1]))
        i = k + 1
    return blocks


def lightmapped_shader(name, image, steps=None, extra_stages=""):
    sp = "\tsurfaceparm %ssteps\n" % steps if steps else ""
    return """%s
{
	qer_editorimage %s
%s	{
		map $lightmap
		rgbGen identity
	}
	{
		map %s
		blendFunc filter
		rgbGen identity
	}%s
}
""" % (name, image, sp, image, extra_stages)


SNOW_SPARKLE = """
	{
		map textures/xmasify/sparkle.tga
		blendFunc add
		tcGen environment
		tcMod scale 6 6
		rgbGen const ( 0.35 0.35 0.4 )
	}"""


# ------------------------------------------------------------------ helpers

class Pk3Out:
    def __init__(self):
        self.files = {}

    def add(self, path, data):
        path = path.replace("\\", "/")
        if len(path) > 63 and not path.lower().endswith(".txt"):
            print("WARNING: %s is %d chars; ET can't load paths over 63" % (path, len(path)))
        self.files[path] = data

    def add_image(self, path, arr, alpha=None):
        buf = io.BytesIO()
        if alpha is not None:
            tg.to_img(np.concatenate([arr, alpha[..., None]], -1), "RGBA").save(buf, "TGA")
        elif path.endswith(".jpg"):
            tg.to_img(arr).save(buf, "JPEG", quality=90)
        else:
            tg.to_img(arr).save(buf, "TGA")
        self.add(path, buf.getvalue())

    def add_tree(self, root):
        for dp, _, fs in os.walk(root):
            for f in fs:
                full = os.path.join(dp, f)
                self.add(os.path.relpath(full, root), open(full, "rb").read())

    def write(self, path):
        tmp = path + ".tmp"
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            for name in sorted(self.files):
                z.writestr(name, self.files[name])
        os.replace(tmp, path)


def load_image(data):
    im = Image.open(io.BytesIO(data))
    return tg.from_img(im)


def tint(arr, t):
    return np.clip(arr * np.array(t), 0, 1)


# ------------------------------------------------------------------ placement

class Placer:
    def __init__(self, bsp, cfg):
        self.bsp = bsp
        self.cfg = cfg
        self.spawns = []
        self.avoid = []  # (xyz, radius)
        self.fire = []  # (xyz, radius) mounted guns' fields of fire: nothing may stand there
        for e in bsp.entities:
            cls = B.ent_get(e, "classname")
            org = B.ent_get(e, "origin")
            if org is None:
                continue
            p = np.array(list(map(float, org.split())))
            if cls in ("team_CTF_redspawn", "team_CTF_bluespawn"):
                self.spawns.append(p)
                self.avoid.append((p, 80.0))
            elif cls in ("trigger_objective_info", "team_WOLF_checkpoint", "misc_cabinet_health",
                         "misc_cabinet_supply", "team_CTF_blueflag", "func_constructible"):
                self.avoid.append((p, 220.0))
            elif cls in ("path_corner", "path_corner_2", "info_train_spline_main", "info_train_spline_control"):
                self.avoid.append((p, cfg.get("path_clearance", 260.0)))  # vehicle routes
            elif cls in ("misc_mg42", "misc_aagun"):
                # its field of fire: a cone out in front of the gun, widening with distance
                yaw = math.radians(float(B.ent_get(e, "angle") or 0))
                d = np.array([math.cos(yaw), math.sin(yaw), 0.0])
                self.fire += [(p + d * k, 64.0 + k * 0.45) for k in range(0, 1201, 96)]
                self.fire.append((p, 300.0))  # and the space round it, where the gunner walks up
        # vehicle routes: also block the stretch between consecutive path points
        paths = {B.ent_get(e, "targetname"): e for e in bsp.entities
                 if (B.ent_get(e, "classname") or "").startswith(("path_corner", "info_train_spline"))}
        for e in paths.values():
            nxt = paths.get(B.ent_get(e, "target"))
            if nxt is None or not B.ent_get(e, "origin") or not B.ent_get(nxt, "origin"):
                continue
            a = np.array(list(map(float, B.ent_get(e, "origin").split())))
            b = np.array(list(map(float, B.ent_get(nxt, "origin").split())))
            for t in np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / 128))):
                self.avoid.append((a + (b - a) * t, cfg.get("path_clearance", 260.0)))
        for m in self.bsp.models[1:]:
            c = (m["mins"] + m["maxs"]) / 2
            size = float(np.linalg.norm(m["maxs"] - m["mins"]))
            # brush entities with world-space bounds; skip huge ones (map-wide triggers etc.)
            if np.linalg.norm(c) > 1 and size < 1200:
                self.avoid.append((c, 160.0 + size / 2))
        self.placed = []
        self.rejects = {}  # corner_ok rejection reasons, for the build log
        self.floor_shaders = [s.lower() for s in cfg.get("floor_shaders", [])]

    def visible(self, start, end):
        """Trace against real geometry only (no clip brushes), so props sit on things you can see."""
        f, p, n, sh = self.bsp.trace(start, end, B.CONTENTS_SOLID)
        # caulk is fine: it's the hidden side of a brush, usually right under a terrain or
        # patch surface you can see. Clip / nodraw / trigger brushes are invisible.
        if f < 1.0 and "common/" in sh and "caulk" not in sh:
            return 0.0, p, None, sh
        return f, p, n, sh

    def floor(self, xy, z_from, max_drop=256):
        f, p, n, sh = self.visible((xy[0], xy[1], z_from), (xy[0], xy[1], z_from - max_drop))
        if f >= 1.0 or n is None or n[2] < 0.85:
            return None, None
        return p, sh

    def clear(self, p, radius, height):
        """Room for a prop: no walls within radius at a few heights, nothing overhead.
        Rays every 20 degrees: at 45 a post or a doorframe slips between two rays and ends
        up inside the tree."""
        for h in (16, height * 0.5, height * 0.95):
            for a in range(0, 360, 20):
                d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0.0])
                s = p + np.array([0, 0, h])
                f, _, _, _ = self.bsp.trace(s, s + d * radius)
                if f < 1.0:
                    return False
        f, _, _, _ = self.bsp.trace(p + [0, 0, 8], p + [0, 0, height])
        return f >= 1.0

    def ok_spacing(self, p, kind, spacing, standing=True):
        """standing: the prop stands on the floor, so it must also stay out of fields of fire
        (things hung flat on a wall block no one's view)."""
        for q, r in self.avoid + (self.fire if standing else []):
            if np.linalg.norm((q - p)[:2]) < r and abs(q[2] - p[2]) < 200:
                return False
        for q, k in self.placed:
            min_d = spacing if k == kind else 160
            if np.linalg.norm(q - p) < min_d:
                return False
        return True

    def wall_spots(self, seed_point, reach=700, standoff=56, step=30):
        """Points near walls around a seed: walk out in several directions until a wall."""
        out = []
        base = seed_point + np.array([0, 0, 24.0])
        for a in range(0, 360, step):
            d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0.0])
            f, hit, n, _ = self.visible(base, base + d * reach)
            if f >= 1.0 or n is None or abs(n[2]) > 0.3:
                continue
            spot = hit - d * standoff
            # face away from the wall (toward the seed)
            yaw = math.degrees(math.atan2(-d[1], -d[0]))
            out.append((spot, yaw))
        return out

    def wall_mount(self, spot, yaw, mount_height, half_width, half_height):
        """Hang something flat on the wall behind a floor spot. Returns origin or None."""
        d = -np.array([math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0.0])
        side = np.array([-d[1], d[0], 0.0])
        p, _ = self.floor(spot, spot[2] + 40)
        if p is None:
            return None
        center = p + np.array([0, 0, mount_height])
        # under a low ceiling the mount height lands in the room above, on its floor
        top = center + np.array([0, 0, half_height])
        if self.bsp.trace(p + np.array([0, 0, 8.0]), top, B.CONTENTS_SOLID)[0] < 1.0:
            return None
        dists = []
        for off in (0, half_width, -half_width):
            for dz in (-half_height, half_height):
                s = center + side * off + np.array([0, 0, dz])
                f, hit, n, sh = self.visible(s, s + d * 256)
                # nothing invisible (clip) may sit in front of the wall either
                if self.bsp.trace(s, s + d * 256)[0] < f - 1e-3:
                    return None
                if f >= 1.0 or n is None or abs(n[2]) > 0.1 or "sky" in sh:
                    return None
                dists.append(f * 256)
        if max(dists) - min(dists) > 10:  # wall must be (nearly) flat behind the whole thing
            return None
        return center + d * (dists[0] - 3)

    def sky_exposed(self, p, radius):
        """Open sky straight above the prop's footprint (centre and four points round it): the
        first thing a vertical trace meets is a sky brush, and no patch / roof mesh hangs over it
        either (brush traces can't see curved patches)."""
        if getattr(self, "render", None) is None:
            self.render = arches.RenderGeometry(self.bsp)
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            q = p + np.array([dx, dy, 0.0]) * radius * 0.7 + [0, 0, 8]
            if not autosnow._sky_exposed(self.bsp, q, {}) or self.render.ceiling(q, 8192) is not None:
                return False
        return True

    def corner_spots(self, seed_point, standoff, reach=700, step=15):
        """Inside corners near a seed: walk out to a wall, then slide along it (`standoff` off
        it) until a second wall meets it square-on. Returns (spot, yaw, n1, n2) with the spot
        `standoff` from both walls and yaw pointing out of the corner."""
        out, seen = [], set()
        base = seed_point + np.array([0, 0, 24.0])
        for a in range(0, 360, step):
            d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0.0])
            f, hit, n1, _ = self.visible(base, base + d * reach)
            if f >= 1.0 or n1 is None or abs(n1[2]) > 0.3:
                continue
            n1 = np.array([n1[0], n1[1], 0.0]) / math.hypot(n1[0], n1[1])
            rail = hit + n1 * standoff
            for sgn in (1.0, -1.0):
                t = np.array([-n1[1], n1[0], 0.0]) * sgn
                f2, hit2, n2, _ = self.visible(rail, rail + t * reach)
                if f2 >= 1.0 or n2 is None or abs(n2[2]) > 0.3:
                    continue
                n2 = np.array([n2[0], n2[1], 0.0]) / math.hypot(n2[0], n2[1])
                if float(np.dot(n2, -t)) < 0.96:  # second wall within ~15 degrees of square
                    continue
                spot = hit2 - t * standoff
                key = tuple(np.round(spot / 24).astype(int))
                if key in seen:
                    continue
                seen.add(key)
                b = n1 + n2
                out.append((spot, math.degrees(math.atan2(b[1], b[0])), n1, n2))
        return out

    def corner_ok(self, spot, n1, n2, radius, open_min=176.0):
        """A real floor corner: two tall, unbroken walls meeting square, a flat floor (no stairs,
        slope or ledge) round the whole footprint, and plenty of room in front so the prop
        isn't standing in a corridor or a doorway. Returns the floor point or None (the reason
        is counted in self.rejects)."""
        def no(why):
            self.rejects[why] = self.rejects.get(why, 0) + 1
            return None
        f, p, n, _ = self.visible((spot[0], spot[1], spot[2] + 40), (spot[0], spot[1], spot[2] - 216))
        if f >= 1.0 or n is None or n[2] < 0.97:
            return no("floor")
        off = radius + 8
        # the walls were found from the seed's height; measure them again from this spot's own
        # floor (waist high, above skirting) and sit the prop exactly `off` from both
        for wall_n in (n1, n2, n1):
            q = p + [0, 0, 32]
            fw, _, nw, _ = self.visible(q, q - wall_n * (off + 96))
            if fw >= 1.0 or nw is None or float(np.dot(nw[:2], wall_n[:2])) < 0.95:
                return no("no corner at floor height")
            p = p + wall_n * (off - fw * (off + 96))
        f, p, n, _ = self.visible(p + [0, 0, 40], p - [0, 0, 40])
        if f >= 1.0 or n is None or n[2] < 0.97:
            return no("floor")
        # level floor over the footprint and a margin out from the corner: a stair step (8u+),
        # a ramp or a drop anywhere near rules it out. Tile borders and trim (~4u) are fine.
        for u in (-0.7 * radius, 0.0, 0.7 * radius, radius + 40):
            for v in (-0.7 * radius, 0.0, 0.7 * radius, radius + 40):
                q = p + n1 * u + n2 * v
                fq, pq, nq, _ = self.visible(q + [0, 0, 40], q - [0, 0, 40])
                if fq >= 1.0 or nq is None:
                    return no("ledge / drop")
                if nq[2] < 0.97 or abs(pq[2] - p[2]) > 6:
                    return no("stairs / slope / step")
        # both walls solid along the prop and a bit beyond: no doorway or opening beside it
        for wall_n, along in ((n1, n2), (n2, n1)):
            for s in (0.0, radius + 8, radius + 40):
                for h in (32.0, 56.0):
                    q = p + along * s + [0, 0, h]
                    fw, _, nw, _ = self.visible(q, q - wall_n * (off + 16))
                    if fw >= 1.0 or nw is None or float(np.dot(nw[:2], wall_n[:2])) < 0.95:
                        return no("wall gap / low wall")
        # out of the walkway: open floor in front of the corner, in both wall directions and
        # along the diagonal, so the room is far wider than the prop
        diag = (n1 + n2) / np.linalg.norm(n1 + n2)
        for d, need in ((n1, open_min), (n2, open_min), (diag, open_min * 1.2)):
            for h in (24.0, 56.0):
                q = p + [0, 0, h]
                if self.bsp.trace(q, q + d * need)[0] < 1.0:
                    return no("walkway (too narrow)")
        # stairs or a drop a little further out mean a landing / stairwell, which players run
        # straight through. Walk out across the open quadrant in 16u steps: a stair step or
        # ledge is a sudden jump in floor height (gently rolling terrain is fine)
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            d = n1 * (1 - t) + n2 * t
            d = d / np.linalg.norm(d)
            z_prev = p[2]
            for k in range(1, int((radius + 144) / 16) + 1):
                q = p + d * 16 * k
                if self.visible(p + [0, 0, 24], q + [0, 0, 24])[0] < 1.0:
                    break  # a wall or object: the room ends here
                fq, pq, nq, _ = self.visible(q + [0, 0, 40], q - [0, 0, 64])
                if fq >= 1.0 or nq is None or abs(pq[2] - z_prev) >= 8:
                    return no("stairs / drop nearby")
                z_prev = pq[2]
        return p

    def place(self, kind, radius, height, spacing, seeds, limit, rng, mount_height=None, half_height=None,
              sky=False, corners=False, open_min=176.0, spawn_clear=0.0):
        """sky: only where the footprint sees open sky (outdoors, where it snows).
        corners: only in square floor corners off the walkways (see corner_ok).
        spawn_clear: keep this far (XY) from every spawn point on the same level: spawn rooms
        and the corridors / stairs out of them are the busiest walkways on a map."""
        results = []
        order = list(range(len(seeds)))
        rng.shuffle(order)
        spawns = np.array(self.spawns).reshape(-1, 3)

        def near_spawn(p):
            if not spawn_clear or not len(spawns):
                return False
            d = spawns - p
            return bool(np.any((np.hypot(d[:, 0], d[:, 1]) < spawn_clear) & (np.abs(d[:, 2]) < 200)))
        for si in order:
            if len(results) >= limit:
                break
            if corners:
                spots = []
                for spot, yaw, n1, n2 in self.corner_spots(seeds[si], radius + 8):
                    if near_spawn(spot):
                        continue
                    p = self.corner_ok(spot, n1, n2, radius, open_min)
                    if p is not None:
                        spots.append((p, yaw))
            else:
                spots = self.wall_spots(seeds[si], standoff=radius + 8)
            rng.shuffle(spots)
            if sky:
                # the strip along a wall is often under a roof (cloisters, eaves, balconies):
                # also try stepping out from the wall, back towards the seed, into the open
                spots = [(s + np.array([math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0.0]) * k, yaw)
                         for s, yaw in spots
                         for k in np.arange(0.0, np.linalg.norm((s - seeds[si])[:2]) + 1, 48.0)[:8]]
            for spot, yaw in spots:
                if mount_height is not None:
                    org = self.wall_mount(spot, yaw, mount_height, radius, half_height or radius)
                    if org is None or not self.ok_spacing(org, kind, spacing, standing=False):
                        continue
                    self.placed.append((org, kind))
                    results.append((org, yaw))
                    break
                p, sh = self.floor(spot, spot[2] + 40)
                if p is None or abs(p[2] - seeds[si][2]) > 160:
                    continue
                if self.floor_shaders and sh.lower() not in self.floor_shaders:
                    continue
                if not self.ok_spacing(p, kind, spacing) or not self.clear(p, radius, height):
                    continue
                if near_spawn(p) or (sky and not self.sky_exposed(p, radius)):
                    continue
                self.placed.append((p, kind))
                results.append((p, yaw))
                break
        return results


def auto_seeds(placer, m, cfg, rng):
    """Floor points auto placement starts from: spawns, objectives, extra_seeds, plus
    `seed_jitter` random reachable points round each."""
    seeds = [s for s in placer.spawns]
    for e in m.entities:
        if B.ent_get(e, "classname") in ("team_WOLF_objective", "trigger_objective_info", "team_WOLF_checkpoint") \
                and B.ent_get(e, "origin"):
            seeds.append(np.array(list(map(float, B.ent_get(e, "origin").split()))))
    seeds += [np.array(s, float) for s in cfg.get("extra_seeds", [])]
    seeds = [s for s in seeds if placer.floor(s[:2], s[2] + 32, 512)[0] is not None]
    seeds = [placer.floor(s[:2], s[2] + 32, 512)[0] for s in seeds]
    # extra seeds scattered around the real ones so props reach beyond spawn areas
    extra = []
    for s in seeds:
        for _ in range(cfg.get("seed_jitter", 0)):
            off = rng.uniform(-700, 700, 2)
            start = s + np.array([off[0], off[1], 0.0])
            # must be reachable-ish: no wall between the seed and the new point
            if placer.visible(s + [0, 0, 32], start + [0, 0, 32])[0] < 1.0:
                continue
            fp, _ = placer.floor(start[:2], s[2] + 64, 256)
            if fp is not None and abs(fp[2] - s[2]) < 96:
                extra.append(fp)
    return seeds + extra


def place_auto(placer, auto, seeds, rng):
    """One auto_props entry -> [(floor point or wall origin, yaw)]. Snowmen only go where it
    snows (open sky overhead) and presents only into floor corners, and both stay out of the
    spawn areas (presents also their exits), unless the entry says otherwise with
    "require_sky" / "corners" / "spawn_clearance"."""
    spawn_clear = {"snowman": 320.0, "presents": 512.0}.get(auto["kind"], 0.0)
    return placer.place(auto["kind"], auto["radius"], auto["height"], auto["spacing"], seeds,
                        auto["count"], rng, auto.get("mount_height"), auto.get("mount_half_height"),
                        sky=auto.get("require_sky", auto["kind"] == "snowman"),
                        corners=auto.get("corners", auto["kind"] == "presents"),
                        open_min=auto.get("corner_open", 176.0),
                        spawn_clear=auto.get("spawn_clearance", spawn_clear))


def merge_generated(pieces, dst, out, bsp_map, cell=1024.0, scale=3.0):
    """Merge per-map generated meshes into one MD3 per grid cell. Vertices are stored at
    1/scale and the entity is drawn at `scale`, tripling MD3's +-511 coordinate range.

    The model is anchored on one of its own pieces, never the cell centre: the client culls
    a static model whose origin is in solid (or above the sky), which a cell centre often is.
    Pieces are also grouped by their own vis cluster: the whole model is culled when the
    anchor's cluster is out of view, so a tunnel string sharing a model with a rooftop one
    would blink in and out as the player walks through the tunnel."""
    def cluster(o):
        for lift in (2.0, 16.0, 48.0):
            c = bsp_map.point_cluster(o + [0, 0, lift])
            if c >= 0:
                return c
        return -1
    tagged = []
    for origin, yaw, meshes in pieces:
        o = np.asarray(origin, float)
        tagged.append((tuple((o // cell).astype(int)), cluster(o), o, yaw, meshes))
    cells = {}
    for c, cl, o, yaw, meshes in tagged:
        if cl < 0:  # origin buried in solid: ride along with the nearest visible piece of the cell
            near = [(np.linalg.norm(o2 - o), cl2) for c2, cl2, o2, _, _ in tagged if c2 == c and cl2 >= 0]
            cl = min(near)[1] if near else -1
        cells.setdefault(c + (cl,), []).append((o, yaw, meshes))
    ents = []
    for n, (key, items) in enumerate(sorted(cells.items())):
        origins = np.array([o for o, _, _ in items])
        mean = origins.mean(0)
        center = None
        for o in sorted(origins, key=lambda o: np.linalg.norm(o - mean)):
            for lift in (2.0, 16.0, 48.0):
                if bsp_map.point_cluster(o + [0, 0, lift]) >= 0:
                    center = o + [0, 0, lift]
                    break
            if center is not None:
                break
        if center is None:
            # every piece here is buried in solid (bogus detections, e.g. a tunnel mouth
            # sloping underground): they would never be drawn, so leave them out
            print("skipped %d buried light piece(s) near %s" % (len(items), origins[0].astype(int).tolist()))
            continue
        merged = {}
        for origin, yaw, meshes in items:
            xf_rot = md3_mod.transform(yaw=yaw)

            def xf(p, nrm, origin=origin, xf_rot=xf_rot):
                p2, n2 = xf_rot(p, nrm)
                return tuple((np.array(p2) + origin - center) / scale), n2
            for mesh in meshes:
                tgt = merged.setdefault(mesh.shader, md3_mod.Mesh(mesh.shader))
                tgt.merge(mesh, xf)
        rel = "models/mapobjects/xmasify/%s/g%03d.md3" % (dst, n)
        tmp = os.path.join(HERE, "..", "_build", dst, "gen.md3")
        md3_mod.write_md3(tmp, list(merged.values()))
        out.add(rel, open(tmp, "rb").read())
        os.remove(tmp)
        ents.append(gamemodel(rel, center, 0, scale, lift=0.0))  # vertices are relative to center
    print("generated models: %d pieces merged into %d models" % (len(pieces), len(cells)))
    return ents


def rename_model_shaders(data, rename):
    """Run rename over the shader names stored in an MD3 / MDC model's surfaces. The map's own
    models point at its own textures ("textures/baserace/matbox_red.tga"); those files are
    renamed in the new pk3, so unrenamed models only look right on clients that also have
    the original map's pk3, and show untextured otherwise."""
    import struct
    data = bytearray(data)
    ident = bytes(data[:4])
    if ident == b"IDP3":    # surfaces: count at 84, offset at 100; shaders: count at 76, offset at 92
        n_surf, ofs_surf, n_sh_at, ofs_sh_at = struct.unpack_from("<i", data, 84)[0], struct.unpack_from("<i", data, 100)[0], 76, 92
    elif ident == b"IDPC":  # MDC: an extra tag-names offset shifts the surface offset to 104
        n_surf, ofs_surf, n_sh_at, ofs_sh_at = struct.unpack_from("<i", data, 84)[0], struct.unpack_from("<i", data, 104)[0], 80, 96
    else:
        return bytes(data), 0
    changed = 0
    for _ in range(n_surf):
        n_sh, ofs_sh = struct.unpack_from("<i", data, ofs_surf + n_sh_at)[0], struct.unpack_from("<i", data, ofs_surf + ofs_sh_at)[0]
        for k in range(n_sh):
            at = ofs_surf + ofs_sh + k * 68
            old = bytes(data[at:at + 64]).split(b"\0")[0].decode("latin1")
            new = rename(old)
            if new != old:
                assert len(new) <= 63, "renamed model shader too long: %s" % new
                data[at:at + 64] = new.encode("latin1").ljust(64, b"\0")
                changed += 1
        ofs_surf += struct.unpack_from("<i", data, ofs_surf + (104 if ident == b"IDP3" else 120))[0]
    return bytes(data), changed


def gamemodel(model, origin, yaw, scale=1.0, lift=2.0):
    """misc_gamemodel entity. The origin is lifted off the floor a little: the client only
    draws static models whose origin is in a visible part of the map, and a point exactly
    on a floor can land inside the floor brush, hiding the model entirely."""
    tree = re.match(r"(%s/tree(?:_plain)?)\.md3$" % re.escape(props.M), model)
    if tree:  # mix the differently strung tree variants, stable per position
        v = props.TREE_VARIANTS[(int(round(origin[0])) * 7 + int(round(origin[1])) * 13) % len(props.TREE_VARIANTS)]
        model = "%s%s.md3" % (tree.group(1), v)
    assert len(model) <= 63, "ET model paths are limited to 63 chars: %s" % model
    origin = (origin[0], origin[1], origin[2] + lift)
    e = [("classname", "misc_gamemodel"), ("model", model),
         ("origin", "%d %d %d" % tuple(int(round(c)) for c in origin)),
         ("angle", "%d" % int(round(yaw)) )]
    if abs(scale - 1.0) > 1e-3:
        e.append(("modelscale", "%.2f" % scale))
    return e


def bot_name(e):
    """The name Omni-bot knows an entity by (ET: Legacy's _GetEntityName): its goals, map
    scripts and triggers use it, so edits must not change it."""
    keys = {k.lower(): v for k, v in e}
    name = next((keys[k] for k in ("track", "scriptname", "targetname", "shortname", "message") if keys.get(k)), "")
    name = re.sub(r"\^.", "", name).replace("-", "_")
    name = re.sub(r"[\[\]#!*`^&<>+=|'%.:/()]", "", name)
    return name[4:] if name[:4].lower() == "the " else name


# ------------------------------------------------------------------ main

def run(cfg_path, out_path=None):
    cfg = json.load(open(cfg_path))
    src, dst = cfg["source_map"], cfg["target_map"]
    zin = zipfile.ZipFile(os.path.expandvars(os.path.expanduser(cfg["source_pk3"])))
    names = zin.namelist()
    out = Pk3Out()
    tex_rules = cfg.get("textures", {})
    tint_lm = cfg.get("lightmap_tint", [1, 1, 1])
    # night: darker, bluer baked light everywhere (lightmaps, vertex light, lightgrid)
    night = cfg.get("night")
    if night:
        tint_lm = list(np.array(tint_lm) * night.get("darken", 0.4) * np.array(night.get("tint", [0.8, 0.9, 1.25])))

    # src -> dst, but idempotent: dst usually starts with src ("x" -> "x_xmas"), so a plain
    # replace run twice would give "x_xmas_xmas"
    suffix = dst[len(src):] if dst.startswith(src) else ""
    # case-insensitive like ET's pk3 lookups: packs mix "UJE_00" and "uje_00" in paths
    rename_re = re.compile(re.escape(src) + ("(?!%s)" % re.escape(suffix) if suffix else ""), re.I)

    def rename(text):
        return rename_re.sub(dst, text)

    # 1. shared props (models + common shader)
    work = os.path.join(HERE, "..", "_build", dst)  # per-map scratch, so builds can run in parallel
    os.makedirs(work, exist_ok=True)
    common = os.path.join(work, "common")
    shutil.rmtree(common, ignore_errors=True)
    model_bulbs = props.build(common)
    out.add_tree(common)
    lightmaps = {}  # lm index -> (path, float image); baked + written after props are placed

    # 2. copy / transform the map's own files
    shader_files = [n for n in names if n.startswith("scripts/") and n.endswith(".shader")]
    # a stock pak (pak0 holds every original map): take only this map's own files - every
    # path containing its name, since those are exactly the paths the rename rewrites.
    # A custom pack with several maps (etdo_f2.pk3) is not stock: its shared shaders and
    # textures must come along, only the other maps' bsps / scripts / levelshots stay behind
    pk3_base = os.path.basename(cfg["source_pk3"]).lower()
    stock_pak = re.match(r"pak\d+\.pk3$", pk3_base) is not None
    other_maps = [os.path.basename(n)[:-4].lower() for n in names
                  if n.lower().startswith("maps/") and n.lower().endswith(".bsp") and os.path.basename(n)[:-4].lower() != src.lower()]
    if stock_pak:
        print("stock pak: copying only files named after %s" % src)
    elif other_maps:
        print("multi-map pack: copying shared assets, skipping files of %s" % ", ".join(other_maps))
    for n in names:
        if n.endswith("/"):
            continue
        if stock_pak and src.lower() not in n.lower():
            continue
        if not stock_pak and any(o in os.path.basename(n).lower() for o in other_maps) and src.lower() not in n.lower():
            continue  # another map's bsp, script, lightmaps, levelshot, sound script
        try:
            data = zin.read(n)
        except zipfile.BadZipFile:
            print("WARNING: skipping corrupt file in source pk3:", n)
            continue
        low = n.lower()
        base = os.path.splitext(os.path.basename(n))[0]
        if low.endswith(".bsp") or low.endswith(".arena") or low.endswith(".script") or n in shader_files:
            continue  # handled below
        if low.lower().endswith("readme.txt"):
            out.add("readme_%s.txt" % src, data)
            continue
        lm_match = re.search(r"maps/[^/]+/lm_(\d+)\.tga$", n)
        if lm_match:
            lightmaps[int(lm_match.group(1))] = (rename(n), tint(load_image(data)[..., :3], tint_lm))
            continue
        if n.startswith("textures/%s/" % src) and low.endswith((".tga", ".jpg", ".png")):
            rule = tex_rules.get(base, {})
            img = load_image(data)
            has_alpha = img.shape[2] == 4
            rgb = img[..., :3]
            if base.startswith("skybox"):
                rgb = tint(rgb, cfg.get("sky_tint", [1, 1, 1]))
            if "stock" in rule:
                # swap in a stock ET texture (pak0), resized to keep the original tiling
                stock = tg.load_pk3_image(tg.PAK0, rule["stock"]).convert("RGB")
                rgb = tg.from_img(stock.resize((rgb.shape[1], rgb.shape[0]), Image.LANCZOS))
            elif "snow" in rule:
                rgb = tg.overlay_snow(rgb, rule["snow"], seed=len(base), dust=rule.get("dust", 0.12),
                                      crevice_bias=rule.get("crevice_bias", 0.5),
                                      edge=rule.get("edge", 0.08), feature=rule.get("feature", 4))
            elif "dust" in rule:
                rgb = tg.overlay_snow(rgb, 0.0001, seed=len(base), dust=rule["dust"])
            if "tint" in rule:
                rgb = tint(rgb, rule["tint"])
            target = rename(n)
            if has_alpha:
                out.add_image(os.path.splitext(target)[0] + ".tga", rgb, img[..., 3])
            else:
                out.add_image(os.path.splitext(target)[0] + ".jpg", rgb)
            continue
        if low.endswith((".sounds", ".soundscript", ".objdata", ".cfg", ".voice", ".campaign", ".skin")):
            data = rename(data.decode("latin1")).encode("latin1")  # paths inside point at renamed files
        if low.endswith((".md3", ".mdc")):
            data, changed = rename_model_shaders(data, rename)
            if changed:
                print("model shaders: renamed %d in %s" % (changed, n))
        out.add(rename(n), data)

    # generated full-snow textures (e.g. replacing grass)
    for base, rule in tex_rules.items():
        if rule.get("generate") == "snow":
            size = rule.get("size", 512)
            out.add_image("textures/%s/%s.jpg" % (dst, base), tg.snow_layer(size, seed=11))
    # sparkle overlay for snow surfaces
    sp = (np.random.default_rng(4).random((128, 128)) > 0.992).astype(float)
    out.add_image("textures/xmasify/sparkle.tga", np.stack([sp] * 3, -1))
    # gift wrap for brush models (gates, crates...): one entry or a list, each with its own paper
    gw_list = cfg.get("giftwrap") or []
    if isinstance(gw_list, dict):
        gw_list = [gw_list]
    papers = sorted({g.get("paper", "gift_red") for g in gw_list})
    for p_name in papers:
        paper, accent, ribbon, pat = props.GIFTS[p_name]
        out.add_image("textures/xmasify/wrap_%s.jpg" % p_name,
                      tg.gift_paper(512, paper, accent, ribbon, pat, seed=2, ribbon_width=0.16))

    # 3. shader file
    shader_out = []
    overridden = set()
    for base, rule in tex_rules.items():
        name = "textures/%s/%s" % (dst, base)
        if "snow" in rule or "generate" in rule or "dust" in rule or "stock" in rule:
            overridden.add(name.lower())
            stages = SNOW_SPARKLE if rule.get("sparkle") else ""
            shader_out.append(lightmapped_shader(name, name + ".jpg", rule.get("steps"), stages))
    for sf in shader_files:
        text = rename(zin.read(sf).decode("latin1"))
        for name, block in split_shader_blocks(text):
            if name.lower() in overridden:
                continue
            if stock_pak and dst.lower() not in name.lower():
                continue  # other stock shaders keep loading from the stock pak
            if name.lower().endswith("/skybox") and cfg.get("fog"):
                block = block.rstrip()[:-1] + "\t%s\n}" % autosnow.fogvars(cfg["fog"])
                block = block.replace("//	fogvars", "//	old_fogvars")
            shader_out.append(block.strip() + "\n\n")
    for p_name in papers:
        shader_out.append(lightmapped_shader("textures/xmasify/wrap_%s" % p_name,
                                             "textures/xmasify/wrap_%s.jpg" % p_name, "wood"))
    # map-only reskins of stock models (helmets, grenades, packs) via script remapshader
    remaps = []
    if cfg.get("santa", False):
        # ET's shader configstring table has 32 slots. The map's script remaps use some, and
        # so do objective icons (trigger_objective_info custom*image keys).
        try:
            src_script = re.sub(r"//[^\n]*", "", zin.read("maps/%s.script" % src).decode("latin1"))
        except KeyError:
            src_script = ""
        own = {a.lower() for pair in re.findall(r'remapshader\s+"?([^\s"]+)"?\s+"?([^\s"]+)"?', src_script, re.I)
               for a in pair}
        ent_text = zin.read("maps/%s.bsp" % src)
        own |= {v.decode("latin1").lower() for v in
                re.findall(rb'"custom(?:axis|allies)?image"\s+"([^"]+)"', ent_text)}
        budget = 32 - len(own) - 2
        text, remaps, used = santa.build(out, tg.PAK0, budget)
        shader_out.append(text)
        print("santa reskins: %s (map script uses %d of 32 shader slots)" % (", ".join(used) or "none", len(own)))

    # 4. the BSP
    bsp_name = "maps/%s.bsp" % src
    tmp_in = os.path.join(work, "in.bsp")
    with open(tmp_in, "wb") as f:
        f.write(zin.read(bsp_name))
    m = B.BSP(tmp_in)
    for s in m.shaders:
        s.name = rename(s.name)
        base = s.name.split("/")[-1]
        rule = tex_rules.get(base) if s.name.startswith("textures/%s/" % dst) else None
        if rule and rule.get("steps") == "snow":
            s.sflags = (s.sflags & ~(B.SURF_GRASS | B.SURF_GRAVEL | B.SURF_ROOF)) | B.SURF_SNOW
    # fog volumes reference their shader by name too (e.g. a worldspawn "_fog" global fog);
    # missing this leaves the fog pointing at a shader that no longer exists -> black world
    fogs = bytearray(m.raw["fogs"])
    for k in range(len(fogs) // 72):
        name = bytes(fogs[k * 72:k * 72 + 64]).split(b"\0")[0].decode("latin1")
        new = rename(name).encode("latin1")[:63]
        fogs[k * 72:k * 72 + 64] = new + b"\0" * (64 - len(new))
    m.raw["fogs"] = bytes(fogs)
    # vertex colours + lightgrid get the same tint as the lightmaps
    col = m.drawverts["color"].astype(np.float64)
    col[:, :3] = np.clip(col[:, :3] * np.array(tint_lm), 0, 255)
    m.drawverts["color"] = col.astype(np.uint8)
    grid = np.frombuffer(bytes(m.lightgrid), np.uint8).reshape(-1, 8).astype(np.float64)
    grid[:, 0:3] = np.clip(grid[:, 0:3] * np.array(tint_lm), 0, 255)
    grid[:, 3:6] = np.clip(grid[:, 3:6] * np.array(tint_lm), 0, 255)
    m.lightgrid = bytearray(grid.astype(np.uint8).tobytes())

    # gift-wrap brush models: new shader, per-face 0..1 texture coords so each face gets a
    # ribbon cross. "shader" (name or list) limits which textures get wrapped; omit it to
    # wrap every visible surface of the models.
    wrap_idx = {}
    for gw in gw_list:
        p_name = gw.get("paper", "gift_red")
        only = gw.get("shader")
        only = {rename(s).lower() for s in ([only] if isinstance(only, str) else only)} if only else None
        for mref in gw["models"]:
            mod = m.models[int(str(mref).lstrip("*"))]
            for si in range(mod["firstSurface"], mod["firstSurface"] + mod["numSurfaces"]):
                surf = m.surfaces[si]
                s0 = m.shaders[surf["shader"]]
                if only is not None and s0.name.lower() not in only:
                    continue
                if s0.sflags & (B.SURF_NODRAW | B.SURF_SKY) or "common/" in s0.name or surf["type"] not in (1, 3):
                    continue
                key = (p_name, s0.sflags, s0.cflags)
                if key not in wrap_idx:
                    wrap_idx[key] = m.add_shader("textures/xmasify/wrap_%s" % p_name, s0.sflags, s0.cflags)
                surf["shader"] = wrap_idx[key]
                v0, nv = surf["firstVert"], surf["numVerts"]
                verts = m.drawverts[v0:v0 + nv]
                nrm = np.abs(verts["normal"].mean(0))
                ax = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[int(np.argmax(nrm))]
                a, b_ = verts["xyz"][:, ax[0]], verts["xyz"][:, ax[1]]
                st = np.stack([(a - a.min()) / max(np.ptp(a), 1), 1 - (b_ - b_.min()) / max(np.ptp(b_), 1)], -1)
                m.drawverts["st"][v0:v0 + nv] = st

    # per-surface snow for maps built from stock textures
    lib = autosnow.ShaderLibrary(zin, [tg.PAK0, PAK1, PAK2])
    orig_name = lambda n: n.replace(dst, src)
    if cfg.get("auto_snow"):
        shader_out.append(autosnow.apply(m, dst, lib, out, cfg["auto_snow"], orig_name=orig_name))
    if cfg.get("frost_foliage", bool(cfg.get("auto_snow"))):
        shader_out.append(autosnow.frost_foliage(m, lib, out, dst, orig_name, rename,
                                                 cfg.get("frost_amount", 0.55)))
    if cfg.get("fog") and not cfg.get("winter_sky"):
        # fog lives in the sky shader: give the map a fogged copy of its own sky
        shader_out.append(autosnow.fog_existing_sky(m, lib, dst, cfg["fog"], orig_name, rename))
    # A map-wide fog (worldspawn "_fog" + fog lump, e.g. Oasis's sandy desert haze) tints the
    # sky and everything else; for night / winter maps swap it for one in our own colour.
    global_fog = B.ent_get(m.worldspawn, "_fog")
    want_fog = (night or {}).get("fog") if night else (cfg.get("fog") if cfg.get("winter_sky") else None)
    if global_fog and want_fog:
        r_, g_, b2, dist = want_fog
        new_fog = "textures/xs_%s/fog" % hashlib.md5(dst.encode()).hexdigest()[:6]
        shader_out.append("""%s
{
	qer_editorimage textures/common/fog.tga
	surfaceparm fog
	surfaceparm nodraw
	surfaceparm nonsolid
	surfaceparm trans
	fogparms ( %.2f %.2f %.2f ) %d
}
""" % (new_fog, r_, g_, b2, dist))
        fogs = bytearray(m.raw["fogs"])
        for k in range(len(fogs) // 72):
            enc = new_fog.encode("latin1")
            fogs[k * 72:k * 72 + 64] = enc + b"\0" * (64 - len(enc))
        m.raw["fogs"] = bytes(fogs)
        for s in m.shaders:
            if s.name.lower() == global_fog.lower():
                s.name = new_fog
        B.ent_set(m.worldspawn, "_fog", new_fog)
        print("global fog: replaced %s" % global_fog)
    if night and night.get("sky", True):
        fog = night.get("fog", [0.03, 0.04, 0.08, 12000])
        shader_out.append(autosnow.night_sky(out, fog[:3], fog[3], dst))
        n_sky = 0
        for s in m.shaders:
            if s.sflags & B.SURF_SKY:
                s.name = autosnow.sky_name(dst)
                n_sky += 1
        print("night sky: replaced %d sky shader(s)" % n_sky)
    elif cfg.get("winter_sky"):
        if any("portal" in (B.ent_get(e, "classname") or "") for e in m.entities):
            print("WARNING: map uses a portal/skyportal; leaving its sky alone")
        else:
            fog = cfg.get("fog", [0.8, 0.84, 0.9, 24000])
            shader_out.append(autosnow.winter_sky(out, fog[:3], fog[3], dst))
            n_sky = 0
            for s in m.shaders:
                if s.sflags & B.SURF_SKY:
                    s.name = autosnow.sky_name(dst)
                    n_sky += 1
            print("winter sky: replaced %d sky shader(s)" % n_sky)

    ws = m.worldspawn
    if cfg.get("atmosphere"):
        B.ent_set(ws, "atmosphere", cfg["atmosphere"])
    for k, v in cfg.get("worldspawn", {}).items():
        B.ent_set(ws, k, v)
    for e in m.entities:
        for k, v in list(e):
            if src in v:
                B.ent_set(e, k, rename(v))
    for cls, model in cfg.get("replace_models", {}).items():
        for e in m.find(classname=cls):
            B.ent_set(e, "model", model)
    # recolour the map's lamp glows (corona entities) in a red / green / gold / blue cycle
    if cfg.get("festive_coronas"):
        palette = ["1 0.15 0.1", "0.2 1 0.25", "1 0.75 0.25", "0.3 0.5 1"]
        coronas = m.find(classname="corona")
        for i, e in enumerate(coronas):
            B.ent_set(e, "_color", palette[i % len(palette)])
        print("festive coronas: recoloured %d lamp glows" % len(coronas))
    # chosen lanterns (model + glass surfaces + coronas + baked glow) alternate red / green
    lantern_bulbs = []
    if cfg.get("lantern_colors"):
        text, lantern_bulbs = lanterns.recolour(m, lib, out, cfg["lantern_colors"], dst)
        shader_out.append(text)
    # targeted entity edits: [{"match": {"scriptname": "crate1"}, "set": {"model2": "..."}}]
    spawn_renames = {}  # the script's setautospawn finds spawns by description, so follow renames
    for edit in cfg.get("entity_edits", []):
        hits = m.find(**edit["match"])
        if not hits:
            print("WARNING: entity_edits matched nothing for", edit["match"])
        for e in hits:
            name = bot_name(e)
            for k, v in edit.get("set", {}).items():
                old = B.ent_get(e, k)
                if k == "track":
                    continue  # bot goal names and dynamite/construction triggers come from it
                if k == "description" and B.ent_get(e, "classname") == "team_WOLF_objective" and old and old != v:
                    spawn_renames[old] = v
                B.ent_set(e, k, v)
                if bot_name(e) != name:  # e.g. a flag with no scriptname is named by its message
                    print("entity_edits: kept %s %r, Omni-bot names %s by it" % (k, old, edit["match"]))
                    if old is None:
                        e[:] = [kv for kv in e if kv[0] != k]
                    else:
                        B.ent_set(e, k, old)

    # props
    rng = np.random.default_rng(cfg.get("seed", 1))
    placer = Placer(m, cfg)
    added = []
    for p in cfg.get("props", []):
        org = np.array(p["origin"], float)
        if p.get("drop", True):
            fp, _ = placer.floor(org[:2], org[2] + 64, 2048)
            if fp is not None:
                org = fp
        placer.placed.append((org, p["model"]))
        added.append(gamemodel(p["model"], org, p.get("angle", 0), p.get("scale", 1.0)))
    seeds = auto_seeds(placer, m, cfg, rng)

    # fairy lights fitted to every archway / doorway
    bulbs = list(lantern_bulbs)
    generated = []  # (world origin, yaw, meshes) for per-map models, merged per cell below
    arch_cfg = cfg.get("arches")
    if arch_cfg:
        placer.render = arches.RenderGeometry(m)
        uniq = {}
        arch_seeds = list(seeds)
        if arch_cfg.get("grid_seeds", True):
            grid = arches.grid_seeds(placer, seeds, arch_cfg.get("grid_step", 384.0))
            print("arches: %d grid seeds" % len(grid))
            arch_seeds += grid
        for s in arch_seeds:
            uniq.setdefault(tuple((s // arch_cfg.get("seed_cell", 200)).astype(int)), s)
        found = arches.find(placer, list(uniq.values()), arch_cfg)
        for i, arch in enumerate(found):
            meshes, arch_bulbs, zoff = arches.light_string_model(
                arch, kinds=decor.string_kinds(cfg, arch.origin, list(props.LIGHTS)),
                max_tail=arch_cfg.get("tail", 90.0))
            arch.origin = arch.origin + np.array([0, 0, zoff])
            generated.append((arch.origin, arch.yaw, meshes))
            placer.placed.append((arch.origin, "arch"))
            yaw = math.radians(arch.yaw)
            rot = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
            for p, c in arch_bulbs:
                bulbs.append((*(rot @ p + arch.origin), *c, 1.0))
        print("arches: lit %d openings" % len(found))

    # big light lines from each tower to the next wall inward
    tl = cfg.get("tower_lines")
    if tl:
        center = np.array(tl["center"], float)
        found = towers.find_towers(m)
        if tl.get("rings"):
            found = [t for t in found
                     if min(abs(np.linalg.norm(t["xy"] - center) - r) for r in tl["rings"]) < tl.get("ring_tol", 260)]
        n_lines = n_chunks = 0
        for i, t in enumerate(found):
            pts = towers.plan_line(m, t, center, tl)
            if pts is None:
                continue
            n_lines += 1
            for k, (origin, meshes, line_bulbs) in enumerate(towers.line_models(pts)):
                generated.append((origin, 0.0, meshes))
                n_chunks += 1
                for p, c in line_bulbs:
                    bulbs.append((*(p + origin), *c, 1.0))
        print("tower lines: %d lines (%d model pieces) from %d towers" % (n_lines, n_chunks, len(found)))

    # decorations derived from the map's own geometry. They analyse a pristine copy of the
    # BSP: by now auto_snow has renamed outdoor textures, which path detection relies on.
    if (cfg.get("trunk_lights") is not None or cfg.get("outline_lights") or cfg.get("path_lights") or
            cfg.get("ring_wall_lights") or cfg.get("spans") or cfg.get("canal_spans")):
        pristine = B.BSP(tmp_in)
        if cfg.get("trunk_lights") is not None and cfg.get("trunk_lights") is not False:
            tl_cfg = cfg["trunk_lights"] if isinstance(cfg["trunk_lights"], dict) else {}
            pieces, extra = decor.trunk_light_models(pristine, tl_cfg, lib)
            generated += pieces
            bulbs += extra
        if cfg.get("outline_lights"):
            pieces, extra = decor.outline_light_models(
                pristine, dict(cfg["outline_lights"], string_colors=cfg.get("string_colors", [])))
            generated += pieces
            bulbs += extra
        if cfg.get("spans") or cfg.get("canal_spans"):
            pieces, extra = towers.span_models(pristine, {"spans": cfg.get("spans", []),
                                                          "canal_spans": cfg.get("canal_spans"),
                                                          "string_colors": cfg.get("string_colors", [])})
            generated += pieces
            bulbs += extra
        if cfg.get("path_lights"):
            pieces, extra = decor.path_light_models(pristine, cfg["path_lights"])
            generated += pieces
            bulbs += extra
        if cfg.get("ring_wall_lights"):
            rw_cfg = dict(cfg.get("tower_lines", {}))  # same centre / rings by default
            if isinstance(cfg["ring_wall_lights"], dict):
                rw_cfg.update(cfg["ring_wall_lights"])
            pieces, extra = decor.ring_wall_light_models(pristine, rw_cfg)
            generated += pieces
            bulbs += extra

    # one model per grid cell instead of one per arch / line piece: every unique model
    # path costs a slot in ET's model table, which busy maps nearly fill already
    added += merge_generated(generated, dst, out, m)

    for auto in cfg.get("auto_props", []):
        got = place_auto(placer, auto, seeds, rng)
        models = auto["models"]
        jitter = auto.get("yaw_jitter", 20)
        for i, (p, yaw) in enumerate(got):
            mdl = models[i % len(models)]
            yaw += auto.get("yaw_offset", 0) + rng.uniform(-jitter, jitter)
            added.append(gamemodel(mdl, p, yaw, auto.get("scale", 1.0)))
        print("auto %-10s placed %d/%d" % (auto["kind"], len(got), auto["count"]))
    if placer.rejects:
        print("  corner candidates rejected: %s" % ", ".join("%s %d" % kv for kv in sorted(placer.rejects.items())))
    # the client never draws a static model whose origin is in a solid leaf: nudge such
    # origins up into open air, or drop the prop if there is none close by
    kept = []
    for e in added:
        o = np.array(list(map(float, B.ent_get(e, "origin").split())))
        for lift in (0.0, 8.0, 24.0, 48.0):
            if m.point_cluster(o + [0, 0, lift]) >= 0:
                if lift:
                    B.ent_set(e, "origin", "%d %d %d" % tuple(int(round(c)) for c in o + [0, 0, lift]))
                kept.append(e)
                break
        else:
            print("WARNING: dropped %s at %s (origin inside solid)" % (B.ent_get(e, "model"), o.astype(int)))
    added = kept
    m.entities.extend(added)
    print("entities:", len(m.entities), "(added %d props)" % len(added))

    # bake bulb glow from every lit prop into the lightmaps
    for e in added:
        local = model_bulbs.get(B.ent_get(e, "model"))
        if not local:
            continue
        org = np.array(list(map(float, B.ent_get(e, "origin").split())))
        yaw = math.radians(float(B.ent_get(e, "angle", "0")))
        sc = float(B.ent_get(e, "modelscale", "1"))
        rot = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
        for x, y, z, r, g, b_, w in local:
            bulbs.append((*(rot @ (np.array([x, y, z]) * sc) + org), r, g, b_, w))
    glow = cfg.get("glow", {})
    if glow.get("enabled", True) and bulbs:
        imgs = {k: v[1] for k, v in lightmaps.items()}
        # at night the bulbs are the main light, so they throw more of it
        strength = glow.get("strength", 0.22) * (night.get("glow_boost", 1.8) if night else 1.0)
        bake.bake(m, imgs, np.array(bulbs), glow.get("radius", 170.0), strength)
        lightmaps = {k: (lightmaps[k][0], imgs[k]) for k in lightmaps}
    for path, img in lightmaps.values():
        out.add_image(path, img)

    tmp_out = os.path.join(work, "out.bsp")
    m.save(tmp_out)
    out.add("maps/%s.bsp" % dst, open(tmp_out, "rb").read())
    os.remove(tmp_in)
    os.remove(tmp_out)
    out.add("scripts/%s.shader" % dst, "".join(shader_out).encode("latin1"))

    # 5. arena + script
    try:
        arena = rename(zin.read("scripts/%s.arena" % src).decode("latin1"))
    except KeyError:  # some maps ship no arena file; give it a minimal one so it shows in menus
        arena = '{\n\tmap\t\t"%s"\n\tlongname\t"%s"\n\ttype\t\t"wolfmp"\n}\n' % (dst, dst)
    for key, val in cfg.get("arena", {}).items():
        if key == "briefing":  # first, so the loading screen's briefing box never cuts it off
            val = GREETING + "**" + val
        val = val.replace("\r", "").replace("\n", "*")  # arena strings can't span lines; ET uses '*'
        # a value may be several quoted strings in a row, one per line; replace all of them
        arena, n = re.subn(r'(\n\s*%s\s+)"[^"]*"(?:\s*"[^"]*")*' % key, lambda mm: mm.group(1) + '"%s"' % val, arena)
        if not n:
            arena = arena.replace("{", '{\n\t%s\t"%s"' % (key, val), 1)
    out.add("scripts/%s.arena" % dst, arena.encode("latin1"))
    # the script references the map's own (now renamed) textures, sounds and models
    script = rename(zin.read("maps/%s.script" % src).decode("latin1"))
    for old, new in cfg.get("script_replace", {}).items():
        script = script.replace(rename(old), rename(new))
    for old, new in spawn_renames.items():
        script, n = re.subn(r'(setautospawn\s+)"%s"' % re.escape(old), lambda mm: mm.group(1) + '"%s"' % new, script)
        print("spawn rename: %r -> %r (%d setautospawn lines updated)" % (old, new, n))
    if remaps:
        lines = "".join('\t\tremapshader "%s" "%s"\n' % r for r in remaps) + "\t\tremapshaderflush\n"
        script, n = re.subn(r"(game_manager\s*\{.*?\bspawn\s*\{[^\n]*\n)",
                            lambda mm: mm.group(1) + "\t\t// xmasify: Christmas reskins for this map only\n" + lines,
                            script, count=1, flags=re.S)
        if not n:
            print("WARNING: no game_manager spawn block found; reskins not applied")
    out.add("maps/%s.script" % dst, script.encode("latin1"))

    # levelshot: the loading screen's picture; without one the renamed original (no snow) shows
    shot = os.path.join(os.path.dirname(os.path.abspath(cfg_path)),
                        cfg.get("levelshot", "../levelshots/%s.jpg" % dst))
    if os.path.exists(shot):
        im = Image.open(shot).convert("RGB")
        side = min(im.size)  # ET draws it square: crop a wide screenshot rather than squash it
        left, top = (im.size[0] - side) // 2, (im.size[1] - side) // 2
        im = im.crop((left, top, left + side, top + side)).resize((512, 512), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=90)
        for ext in ("tga", "jpg"):
            out.files.pop("levelshots/%s.%s" % (dst, ext), None)
        out.add("levelshots/%s.jpg" % dst, buf.getvalue())
    else:
        print("WARNING: no levelshot %s, the loading screen shows the original map" % shot)

    out_path = out_path or cfg["output"]
    out.write(os.path.expanduser(out_path))
    print("wrote", out_path, "%.1f MB" % (os.path.getsize(os.path.expanduser(out_path)) / 1e6))
    # when a map ends, ET copies every MD3 it used into a 24 MB model cache (r_cache); going
    # over crashes the client with "VirtualAlloc commit failed". Stock player, weapon and item
    # models need room too, so keep this map's own MD3s well under it.
    md3_mb = sum(len(v) for k, v in out.files.items() if k.lower().endswith(".md3")) / 1e6
    print("%sMD3 data: %.1f MB (ET's model cache is 24 MB)" % ("WARNING: " if md3_mb > MD3_BUDGET_MB else "", md3_mb))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--out")
    a = ap.parse_args()
    run(a.config, a.out)
