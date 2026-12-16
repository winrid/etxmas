"""Read / modify / write Q3-family IBSP v47 (Enemy Territory) maps.

Only what xmasify needs: shader table, surfaces, entities, lightgrid,
and a brush ray-trace for placing props on floors / against walls.
"""
import re
import struct

import numpy as np

LUMPS = ["entities", "shaders", "planes", "nodes", "leafs", "leafsurfaces",
         "leafbrushes", "models", "brushes", "brushsides", "drawverts",
         "drawindexes", "fogs", "surfaces", "lightmaps", "lightgrid", "visibility"]

CONTENTS_SOLID = 0x1
CONTENTS_PLAYERCLIP = 0x10000
ALL_MODELS = 1 << 40  # trace flag (not a contents bit): include brush entities, not just world
TRACE_CELL = 256.0  # broadphase grid cell (XY) for traces

SURF_SKY = 0x4
SURF_NODRAW = 0x80
SURF_GRASS = 0x80000
SURF_GRAVEL = 0x100000
SURF_SNOW = 0x400000
SURF_ROOF = 0x800000
SURF_LANDMINE = 0x80000000

SURFACE_DTYPE = np.dtype([
    ("shader", "<i4"), ("fog", "<i4"), ("type", "<i4"),
    ("firstVert", "<i4"), ("numVerts", "<i4"),
    ("firstIndex", "<i4"), ("numIndexes", "<i4"),
    ("lmNum", "<i4"), ("lmX", "<i4"), ("lmY", "<i4"), ("lmW", "<i4"), ("lmH", "<i4"),
    ("lmOrigin", "<f4", 3), ("lmVecs", "<f4", (3, 3)),
    ("patchW", "<i4"), ("patchH", "<i4"),
])
DRAWVERT_DTYPE = np.dtype([
    ("xyz", "<f4", 3), ("st", "<f4", 2), ("lm", "<f4", 2),
    ("normal", "<f4", 3), ("color", "u1", 4),
])
MODEL_DTYPE = np.dtype([
    ("mins", "<f4", 3), ("maxs", "<f4", 3),
    ("firstSurface", "<i4"), ("numSurfaces", "<i4"),
    ("firstBrush", "<i4"), ("numBrushes", "<i4"),
])


class Shader:
    def __init__(self, name, sflags, cflags):
        self.name, self.sflags, self.cflags = name, sflags, cflags

    def pack(self):
        return struct.pack("<64sIi", self.name.encode("latin1"), self.sflags & 0xFFFFFFFF, self.cflags)


def parse_entities(text):
    ents = []
    for block in re.findall(r"\{([^{}]*)\}", text):
        ents.append([(k, v) for k, v in re.findall(r'"([^"]*)"\s+"([^"]*)"', block)])
    return ents


def format_entities(ents):
    out = []
    for e in ents:
        out.append("{\n" + "".join('"%s" "%s"\n' % kv for kv in e) + "}\n")
    return "".join(out)


def ent_get(e, key, default=None):
    for k, v in e:
        if k == key:
            return v
    return default


def ent_set(e, key, value):
    for i, (k, _) in enumerate(e):
        if k == key:
            e[i] = (key, value)
            return
    e.append((key, value))


class BSP:
    def __init__(self, path):
        data = open(path, "rb").read()
        magic, self.version = struct.unpack_from("<4si", data, 0)
        assert magic == b"IBSP" and self.version == 47, (magic, self.version)
        self.raw = {}
        for i, name in enumerate(LUMPS):
            ofs, ln = struct.unpack_from("<ii", data, 8 + i * 8)
            self.raw[name] = data[ofs:ofs + ln]

        sh = self.raw["shaders"]
        self.shaders = []
        for i in range(len(sh) // 72):
            name, sf, cf = struct.unpack_from("<64sIi", sh, i * 72)
            self.shaders.append(Shader(name.split(b"\0")[0].decode("latin1"), sf, cf))

        self.surfaces = np.frombuffer(self.raw["surfaces"], SURFACE_DTYPE).copy()
        self.drawverts = np.frombuffer(self.raw["drawverts"], DRAWVERT_DTYPE).copy()
        self.models = np.frombuffer(self.raw["models"], MODEL_DTYPE).copy()
        self.lightgrid = bytearray(self.raw["lightgrid"])
        text = self.raw["entities"].split(b"\0")[0].decode("latin1")
        self.entities = parse_entities(text)
        self._trace_cache = None

    # ---- shaders -------------------------------------------------------
    def shader_index(self, name):
        for i, s in enumerate(self.shaders):
            if s.name.lower() == name.lower():
                return i
        return -1

    def add_shader(self, name, sflags, cflags):
        self.shaders.append(Shader(name, sflags, cflags))
        return len(self.shaders) - 1

    # ---- entities ------------------------------------------------------
    def find(self, **kv):
        return [e for e in self.entities if all(ent_get(e, k) == v for k, v in kv.items())]

    @property
    def worldspawn(self):
        return self.find(classname="worldspawn")[0]

    # ---- surfaces ------------------------------------------------------
    def split_surfaces(self, splits):
        """Split world surfaces by triangle. splits: [(surface, keep_tris, new_tris, new_shader)],
        tris as (k, 3) vertex-index arrays (relative to firstVert). The original keeps keep_tris;
        a new surface sharing its verts and lightmap gets new_tris with new_shader. New surfaces
        go at the end of the world model's range, so brush model ranges and leaf lists shift."""
        if not splits:
            return
        idx = np.frombuffer(self.raw["drawindexes"], "<i4").copy()
        n0 = int(self.models[0]["numSurfaces"])
        assert int(self.models[0]["firstSurface"]) == 0
        new_rows, extra, base, new_of = [], [], len(idx), {}
        for si, keep, new, shader in splits:
            assert si < n0, "only world surfaces can be split"
            row = self.surfaces[si].copy()
            # both halves get fresh index ranges: q3map2 lets surfaces share index runs,
            # so rewriting one in place would corrupt another
            self.surfaces[si]["firstIndex"], self.surfaces[si]["numIndexes"] = base, keep.size
            base += keep.size
            row["shader"], row["firstIndex"], row["numIndexes"] = shader, base, new.size
            base += new.size
            extra += [keep.ravel().astype("<i4"), new.ravel().astype("<i4")]
            new_of[si] = n0 + len(new_rows)
            new_rows.append(row)
        k = len(new_rows)
        self.raw["drawindexes"] = np.concatenate([idx] + extra).astype("<i4").tobytes()
        self.surfaces = np.concatenate([self.surfaces[:n0], np.array(new_rows, SURFACE_DTYPE), self.surfaces[n0:]])
        self.models[0]["numSurfaces"] += k
        self.models[1:]["firstSurface"] += k
        self.raw["models"] = self.models.tobytes()
        # every leaf that draws a split surface also draws its new half
        ls = np.frombuffer(self.raw["leafsurfaces"], "<i4").astype(np.int64)
        leafs = np.frombuffer(self.raw["leafs"], np.dtype("<i4")).reshape(-1, 12).copy()
        out = []
        for leaf in leafs:
            first, num = leaf[8], leaf[9]
            lst = [int(s) for s in ls[first:first + num]]
            add = [new_of[s] for s in lst if s in new_of]
            leaf[8] = len(out)
            out += [s + k if s >= n0 else s for s in lst] + add
            leaf[9] = len(lst) + len(add)
        self.raw["leafsurfaces"] = np.array(out, "<i4").tobytes()
        self.raw["leafs"] = leafs.tobytes()
        for attr in ("_nodes", "_leafs"):
            if hasattr(self, attr):
                delattr(self, attr)

    # ---- writing -------------------------------------------------------
    def save(self, path):
        lumps = dict(self.raw)
        lumps["shaders"] = b"".join(s.pack() for s in self.shaders)
        lumps["surfaces"] = self.surfaces.tobytes()
        lumps["drawverts"] = self.drawverts.tobytes()
        lumps["lightgrid"] = bytes(self.lightgrid)
        lumps["entities"] = format_entities(self.entities).encode("latin1") + b"\0"
        header_len = 8 + 8 * len(LUMPS)
        body = bytearray()
        dir_ = []
        for name in LUMPS:
            blob = lumps[name]
            dir_.append((header_len + len(body), len(blob)))
            body += blob
            body += b"\0" * (-len(body) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<4si", b"IBSP", self.version))
            for ofs, ln in dir_:
                f.write(struct.pack("<ii", ofs, ln))
            f.write(body)

    # ---- visibility ----------------------------------------------------
    def point_cluster(self, p):
        """PVS cluster of the leaf containing point p; -1 means solid / outside the world.
        The client never draws a static model whose origin is in such a leaf."""
        if not hasattr(self, "_nodes"):
            self._planes = np.frombuffer(self.raw["planes"], np.dtype([("n", "<f4", 3), ("d", "<f4")]))
            self._nodes = np.frombuffer(self.raw["nodes"], np.dtype([("plane", "<i4"), ("ch", "<i4", 2),
                                                                      ("mins", "<i4", 3), ("maxs", "<i4", 3)]))
            self._leafs = np.frombuffer(self.raw["leafs"], np.dtype([("cluster", "<i4"), ("area", "<i4"),
                                                                     ("mins", "<i4", 3), ("maxs", "<i4", 3),
                                                                     ("x", "<i4", 4)]))
        i = 0
        while i >= 0:
            nd = self._nodes[i]
            pl = self._planes[nd["plane"]]
            i = nd["ch"][0] if float(np.dot(pl["n"], p)) - float(pl["d"]) >= 0 else nd["ch"][1]
        return int(self._leafs[-i - 1]["cluster"])

    # ---- tracing -------------------------------------------------------
    def _build_trace(self, mask):
        planes = np.frombuffer(self.raw["planes"], np.dtype([("n", "<f4", 3), ("d", "<f4")]))
        brushes = np.frombuffer(self.raw["brushes"], np.dtype([("first", "<i4"), ("num", "<i4"), ("shader", "<i4")]))
        sides = np.frombuffer(self.raw["brushsides"], np.dtype([("plane", "<i4"), ("shader", "<i4")]))
        if mask & ALL_MODELS:
            # brush entities too (func_static roofs, doors...), at their compiled positions
            b0, nb = 0, len(brushes)
        else:
            world = self.models[0]
            b0, nb = world["firstBrush"], world["numBrushes"]
        keep = []
        for bi in range(b0, b0 + nb):
            cf = self.shaders[brushes[bi]["shader"]].cflags
            if cf & mask:
                keep.append(bi)
        keep = np.array(keep)
        firsts = brushes["first"][keep]
        nums = brushes["num"][keep]
        idx = np.concatenate([np.arange(f, f + n) for f, n in zip(firsts, nums)])
        n = planes["n"][sides["plane"][idx]].astype(np.float64)
        d = planes["d"][sides["plane"][idx]].astype(np.float64)
        starts = np.concatenate([[0], np.cumsum(nums)[:-1]])
        # brush bounds from the axial sides (q3map2 always emits them)
        bmin = np.full((len(nums), 3), -1e9)
        bmax = np.full((len(nums), 3), 1e9)
        owner = np.repeat(np.arange(len(nums)), nums)
        for axis in range(3):
            pos = np.isclose(n[:, axis], 1.0)
            neg = np.isclose(n[:, axis], -1.0)
            bmax[owner[pos], axis] = d[pos]
            bmin[owner[neg], axis] = -d[neg]
        # broadphase: brushes bucketed on an XY grid, so a trace only tests brushes near it
        # instead of every brush in the map (that scan was most of a build's run time)
        g0 = np.array(self.models[0]["mins"][:2], np.float64) - TRACE_CELL
        g1 = np.array(self.models[0]["maxs"][:2], np.float64) + TRACE_CELL
        dims = ((g1 - g0) // TRACE_CELL).astype(int) + 1
        c0 = np.clip(((bmin[:, :2] - g0) // TRACE_CELL).astype(int), 0, dims - 1)
        c1 = np.clip(((bmax[:, :2] - g0) // TRACE_CELL).astype(int), 0, dims - 1)
        cells = [[] for _ in range(dims[0] * dims[1])]
        for b in range(len(nums)):
            for gx in range(c0[b, 0], c1[b, 0] + 1):
                row = gx * dims[1]
                for gy in range(c0[b, 1], c1[b, 1] + 1):
                    cells[row + gy].append(b)
        counts = np.array([len(x) for x in cells])
        cell_start = np.concatenate([[0], np.cumsum(counts)])
        cell_items = np.array([b for x in cells for b in x], np.int64)
        return dict(n=n, d=d, side_shader=sides["shader"][idx], starts=starts, nums=nums,
                    bmin=bmin, bmax=bmax, g0=g0, dims=dims, cell_start=cell_start, cell_items=cell_items)

    def _trace_data(self, mask):
        if self._trace_cache is None:
            self._trace_cache = {}
        if mask not in self._trace_cache:
            self._trace_cache[mask] = self._build_trace(mask)
        return self._trace_cache[mask]

    @staticmethod
    def _near_brushes(c, lo, hi):
        """Indices of brushes whose bounds overlap the box lo..hi."""
        # plain Python arithmetic: this runs once per trace, and numpy calls on 2-element arrays
        # cost more than the maths
        nx, ny = int(c["dims"][0]), int(c["dims"][1])
        gx0, gy0 = float(c["g0"][0]), float(c["g0"][1])
        ax = min(max(int((float(lo[0]) - gx0) // TRACE_CELL), 0), nx - 1)
        ay = min(max(int((float(lo[1]) - gy0) // TRACE_CELL), 0), ny - 1)
        bx = min(max(int((float(hi[0]) - gx0) // TRACE_CELL), 0), nx - 1)
        by = min(max(int((float(hi[1]) - gy0) // TRACE_CELL), 0), ny - 1)
        if (bx - ax + 1) * (by - ay + 1) > 64:
            cand = None  # a very long trace: cheaper to test every brush
        else:
            cs, items = c["cell_start"], c["cell_items"]
            parts = [items[cs[gx * ny + ay]:cs[gx * ny + by + 1]] for gx in range(ax, bx + 1)]
            cand = parts[0] if len(parts) == 1 else np.unique(np.concatenate(parts))
            if not len(cand):
                return cand
        bmin = c["bmin"] if cand is None else c["bmin"][cand]
        bmax = c["bmax"] if cand is None else c["bmax"][cand]
        ok = ((bmax[:, 0] >= lo[0]) & (bmax[:, 1] >= lo[1]) & (bmax[:, 2] >= lo[2]) &
              (bmin[:, 0] <= hi[0]) & (bmin[:, 1] <= hi[1]) & (bmin[:, 2] <= hi[2]))
        return np.nonzero(ok)[0] if cand is None else cand[ok]

    def trace_fracs(self, starts, ends, mask=CONTENTS_SOLID | CONTENTS_PLAYERCLIP):
        """Fraction along each segment starts[i]->ends[i] where it first enters solid (1.0 if
        it doesn't): many rays tested together, for visibility checks like shadow rays."""
        c = self._trace_data(mask)
        starts = np.asarray(starts, np.float64).reshape(-1, 3)
        ends = np.asarray(ends, np.float64).reshape(-1, 3)
        out = np.ones(len(starts))
        lo = np.minimum(starts, ends).min(0) - 1
        hi = np.maximum(starts, ends).max(0) + 1
        sel = self._near_brushes(c, lo, hi)
        if not len(sel):
            return out
        lens = c["nums"][sel]
        local_starts = np.concatenate([[0], np.cumsum(lens)[:-1]])
        idx = np.repeat(c["starts"][sel] - local_starts, lens) + np.arange(lens.sum())
        nn, dd = c["n"][idx], c["d"][idx]
        chunk = max(1, 4000000 // len(idx))
        for r0 in range(0, len(starts), chunk):
            s, e = starts[r0:r0 + chunk], ends[r0:r0 + chunk]
            d1 = s @ nn.T - dd
            d2 = e @ nn.T - dd
            both_out = (d1 > 0) & (d2 >= 0)
            entering = d1 > d2
            f = d1 / np.where(d1 != d2, d1 - d2, 1)
            enter = np.where(entering & (d1 > 0), f, -np.inf)
            leave = np.where(~entering & (d2 > 0), f, np.inf)
            b_out = np.logical_or.reduceat(both_out, local_starts, axis=1)
            b_enter = np.maximum.reduceat(enter, local_starts, axis=1)
            b_leave = np.minimum.reduceat(leave, local_starts, axis=1)
            hit = (~b_out) & (b_enter < b_leave) & (b_enter >= 0)
            out[r0:r0 + chunk] = np.where(hit, b_enter, np.inf).min(1).clip(max=1.0)
        return out

    def trace(self, start, end, mask=CONTENTS_SOLID | CONTENTS_PLAYERCLIP):
        """Return (fraction, hit_point, plane_normal, shader_name) for a line trace."""
        c = self._trace_data(mask)
        start = np.asarray(start, np.float64)
        end = np.asarray(end, np.float64)
        lo, hi = np.minimum(start, end) - 1, np.maximum(start, end) + 1
        sel = self._near_brushes(c, lo, hi)
        if not len(sel):
            return 1.0, end, None, None
        lens = c["nums"][sel]
        local_starts = np.concatenate([[0], np.cumsum(lens)[:-1]])
        idx = np.repeat(c["starts"][sel] - local_starts, lens) + np.arange(lens.sum())
        nn, dd = c["n"][idx], c["d"][idx]
        d1 = nn @ start - dd
        d2 = nn @ end - dd
        both_out = (d1 > 0) & (d2 >= 0)
        entering = (d1 > d2)
        denom = np.where(d1 != d2, d1 - d2, 1)
        f = d1 / denom
        enter = np.where(entering & (d1 > 0), f, -np.inf)
        leave = np.where(~entering & (d2 > 0), f, np.inf)
        b_out = np.logical_or.reduceat(both_out, local_starts)
        b_enter = np.maximum.reduceat(enter, local_starts)
        b_leave = np.minimum.reduceat(leave, local_starts)
        hit = (~b_out) & (b_enter < b_leave) & (b_enter >= 0)
        if not hit.any():
            return 1.0, end, None, None
        bi = np.argmin(np.where(hit, b_enter, np.inf))
        frac = b_enter[bi]
        s = local_starts[bi]
        side = s + int(np.argmax(enter[s:s + lens[bi]]))
        point = start + (end - start) * frac
        return frac, point, nn[side], self.shaders[c["side_shader"][idx[side]]].name
