"""Minimal MD3 (single frame) writer plus a mesh builder for procedural props."""
import math
import struct

import numpy as np

MAX_VERTS = 990  # stay under vanilla SHADER_MAX_VERTEXES (1000)


class Mesh:
    """Triangles for one shader. Coordinates in game units (Z up)."""

    def __init__(self, shader):
        self.shader = shader
        self.v, self.n, self.uv, self.t = [], [], [], []

    def vert(self, p, n, uv):
        self.v.append(tuple(p))
        ln = math.sqrt(sum(c * c for c in n)) or 1.0
        self.n.append(tuple(c / ln for c in n))
        self.uv.append(tuple(uv))
        return len(self.v) - 1

    def tri(self, a, b, c):
        self.t.append((a, b, c))

    def merge(self, other, xform=None):
        base = len(self.v)
        for p, n, uv in zip(other.v, other.n, other.uv):
            if xform:
                p, n = xform(p, n)
            self.vert(p, n, uv)
        for a, b, c in other.t:
            self.tri(a + base, b + base, c + base)


def transform(scale=1.0, yaw=0.0, pitch=0.0, roll=0.0, offset=(0, 0, 0)):
    """Rotate (roll about X, pitch about Y, yaw about Z, in degrees), scale, then translate."""
    cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
    rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    m = rz @ ry @ rx
    s = np.array(scale if isinstance(scale, (tuple, list)) else (scale,) * 3, float)
    o = np.array(offset, float)

    def f(p, n):
        p2 = m @ (np.array(p) * s) + o
        n2 = m @ (np.array(n) / s)
        return tuple(p2), tuple(n2)
    return f


def _encode_normal(n):
    x, y, z = n
    if abs(x) < 1e-6 and abs(y) < 1e-6:
        return 0 if z > 0 else (128 << 8)
    lng = int(math.atan2(y, x) * 255 / (2 * math.pi)) & 255
    lat = int(math.acos(max(-1.0, min(1.0, z))) * 255 / (2 * math.pi)) & 255
    return (lat << 8) | lng


def _split(mesh):
    """Split a mesh into chunks that respect the per-surface vertex limit."""
    if len(mesh.v) <= MAX_VERTS:
        return [mesh]
    chunks, cur, remap = [], Mesh(mesh.shader), {}
    for tri in mesh.t:
        need = sum(1 for i in tri if i not in remap)
        if len(cur.v) + need > MAX_VERTS:
            chunks.append(cur)
            cur, remap = Mesh(mesh.shader), {}
        ids = []
        for i in tri:
            if i not in remap:
                remap[i] = cur.vert(mesh.v[i], mesh.n[i], mesh.uv[i])
            ids.append(remap[i])
        cur.tri(*ids)
    chunks.append(cur)
    return chunks


def write_md3(path, meshes, name="xmas"):
    surfaces = []
    for m in meshes:
        if m.t:
            surfaces.extend(_split(m))
    allv = np.array([p for s in surfaces for p in s.v])
    mins, maxs = allv.min(0), allv.max(0)
    assert np.abs(allv).max() < 511, "MD3 coords must stay within +-511 units"
    radius = float(np.linalg.norm(np.maximum(np.abs(mins), np.abs(maxs))))

    surf_blobs = []
    for i, s in enumerate(surfaces):
        nv, nt = len(s.v), len(s.t)
        hdr = 4 + 64 + 4 * 10
        ofs_shaders = hdr
        ofs_tris = ofs_shaders + 68
        ofs_st = ofs_tris + nt * 12
        ofs_xyz = ofs_st + nv * 8
        ofs_end = ofs_xyz + nv * 8
        b = bytearray()
        b += struct.pack("<4s64siiiiiiiiii", b"IDP3", ("s%d" % i).encode(), 0, 1, 1, nv, nt,
                         ofs_tris, ofs_shaders, ofs_st, ofs_xyz, ofs_end)
        b += struct.pack("<64si", s.shader.encode(), 0)
        for t in s.t:
            b += struct.pack("<3i", *t)
        for u, v in s.uv:
            b += struct.pack("<2f", u, v)
        for p, n in zip(s.v, s.n):
            b += struct.pack("<3hH", *(int(round(c * 64)) for c in p), _encode_normal(n))
        assert len(b) == ofs_end
        surf_blobs.append(bytes(b))

    hdr_len = 4 + 4 + 64 + 4 * 9
    ofs_frames = hdr_len
    ofs_tags = ofs_frames + 56
    ofs_surfs = ofs_tags
    ofs_end = ofs_surfs + sum(len(b) for b in surf_blobs)
    out = bytearray()
    out += struct.pack("<4si64siiiiiiiii", b"IDP3", 15, name.encode(), 0, 1, 0, len(surf_blobs), 0,
                       ofs_frames, ofs_tags, ofs_surfs, ofs_end)
    out += struct.pack("<3f3f3ff16s", *mins, *maxs, 0, 0, 0, radius, b"frame0")
    for b in surf_blobs:
        out += b
    assert len(out) == ofs_end
    with open(path, "wb") as f:
        f.write(out)
    return mins, maxs


def read_md3(data):
    """Parse frame 0 of an MD3: list of dicts {name, shader, xyz (N,3), st (N,2), tris (T,3)}."""
    ident, ver, _, _, nframes, ntags, nsurf, _, _, _, ofs_surf, _ = struct.unpack_from("<4si64siiiiiiiii", data, 0)
    assert ident == b"IDP3", ident
    out, o = [], ofs_surf
    for _ in range(nsurf):
        (_, name, _, sframes, nsh, nv, nt, ofs_t, ofs_sh, ofs_st, ofs_xyz,
         ofs_end) = struct.unpack_from("<4s64siiiiiiiiii", data, o)
        shader = struct.unpack_from("<64s", data, o + ofs_sh)[0].split(b"\0")[0].decode("latin1") if nsh else ""
        tris = np.frombuffer(data, "<i4", nt * 3, o + ofs_t).reshape(-1, 3)
        st = np.frombuffer(data, "<f4", nv * 2, o + ofs_st).reshape(-1, 2)
        xyz = np.frombuffer(data, "<i2", nv * 4, o + ofs_xyz).reshape(-1, 4)[:, :3] / 64.0
        out.append(dict(name=name.split(b"\0")[0].decode("latin1"), shader=shader, xyz=xyz, st=st, tris=tris))
        o += ofs_end
    return out


# ---- primitives ---------------------------------------------------------

def lathe(shader, profile, segments=16, u_repeat=1.0, v_scale=None, cap_top=False, cap_bottom=False):
    """Revolve a (radius, z) profile around Z. Profile goes bottom to top."""
    m = Mesh(shader)
    # cumulative length along the profile for V
    lens = [0.0]
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        lens.append(lens[-1] + math.hypot(r1 - r0, z1 - z0))
    total = lens[-1] or 1.0
    rows = []
    for k, (r, z) in enumerate(profile):
        # profile tangent for normals
        a = profile[max(k - 1, 0)]
        b = profile[min(k + 1, len(profile) - 1)]
        dr, dz = b[0] - a[0], b[1] - a[1]
        nr, nz = dz, -dr  # outward normal in (r, z)
        row = []
        for j in range(segments + 1):
            ang = 2 * math.pi * j / segments
            c, s_ = math.cos(ang), math.sin(ang)
            v = (lens[k] / v_scale) if v_scale else (1 - lens[k] / total)
            row.append(m.vert((r * c, r * s_, z), (nr * c, nr * s_, nz), (u_repeat * j / segments, v)))
        rows.append(row)
    for k in range(len(rows) - 1):
        for j in range(segments):
            a, b, c, d = rows[k][j], rows[k][j + 1], rows[k + 1][j + 1], rows[k + 1][j]
            m.tri(a, c, b)
            m.tri(a, d, c)
    for cap, k, nz in ((cap_bottom, 0, -1), (cap_top, len(profile) - 1, 1)):
        if not cap:
            continue
        r, z = profile[k]
        center = m.vert((0, 0, z), (0, 0, nz), (0.5, 0.5))
        ring = [m.vert((r * math.cos(2 * math.pi * j / segments), r * math.sin(2 * math.pi * j / segments), z),
                       (0, 0, nz),
                       (0.5 + 0.5 * math.cos(2 * math.pi * j / segments), 0.5 + 0.5 * math.sin(2 * math.pi * j / segments)))
                for j in range(segments + 1)]
        for j in range(segments):
            if nz > 0:
                m.tri(center, ring[j], ring[j + 1])
            else:
                m.tri(center, ring[j + 1], ring[j])
    return m


def sphere(shader, radius, segments=12, rings=8, z0=0.0):
    prof = [(radius * math.sin(math.pi * i / rings), z0 - radius * math.cos(math.pi * i / rings))
            for i in range(rings + 1)]
    return lathe(shader, prof, segments)


def bulb(shader, radius):
    """A string-light bulb: a tetrahedron (4 verts, 4 tris), tip down like a hanging bulb.
    Maps carry tens of thousands of bulbs, and ET copies all of a map's MD3 data into a 24 MB
    model cache when the map ends (r_cache); a lathed sphere per bulb overflowed it."""
    m = Mesh(shader)
    ring = [m.vert((radius * math.cos(a), radius * math.sin(a), radius * 0.4),
                   (math.cos(a), math.sin(a), 0.3), (k / 3.0, 0.3))
            for k, a in enumerate(2 * math.pi * k / 3 for k in range(3))]
    tip = m.vert((0, 0, -radius * 1.4), (0, 0, -1), (0.5, 1))
    for k in range(3):
        m.tri(tip, ring[k], ring[(k + 1) % 3])
    m.tri(ring[0], ring[2], ring[1])
    return m


def box(shader, sx, sy, sz, uv_mode="face"):
    """Axis-aligned box from (-sx/2,-sy/2,0) to (sx/2,sy/2,sz); each face maps 0..1."""
    m = Mesh(shader)
    hx, hy = sx / 2, sy / 2
    faces = [
        ((0, 0, 1), [(-hx, -hy, sz), (hx, -hy, sz), (hx, hy, sz), (-hx, hy, sz)]),
        ((0, 0, -1), [(-hx, hy, 0), (hx, hy, 0), (hx, -hy, 0), (-hx, -hy, 0)]),
        ((1, 0, 0), [(hx, -hy, 0), (hx, hy, 0), (hx, hy, sz), (hx, -hy, sz)]),
        ((-1, 0, 0), [(-hx, hy, 0), (-hx, -hy, 0), (-hx, -hy, sz), (-hx, hy, sz)]),
        ((0, 1, 0), [(hx, hy, 0), (-hx, hy, 0), (-hx, hy, sz), (hx, hy, sz)]),
        ((0, -1, 0), [(-hx, -hy, 0), (hx, -hy, 0), (hx, -hy, sz), (-hx, -hy, sz)]),
    ]
    for n, quad in faces:
        ids = [m.vert(p, n, uv) for p, uv in zip(quad, [(0, 1), (1, 1), (1, 0), (0, 0)])]
        m.tri(ids[0], ids[2], ids[1])
        m.tri(ids[0], ids[3], ids[2])
    return m


def wire(shader, path, radius, v_per_unit=1 / 20.0):
    """A light-string wire: a 3-sided tube with no UV seam (3 verts and 6 tris per knot; the
    wire texture is plain, so the seam column of tube() is wasted)."""
    m = Mesh(shader)
    path = [np.array(p, float) for p in path]
    rows, dist, side = [], 0.0, None
    for k, p in enumerate(path):
        t = path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]
        t /= np.linalg.norm(t)
        if side is None:
            ref = np.array([0, 0, 1.0]) if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])
            side = np.cross(t, ref)
        else:
            side = side - t * np.dot(side, t)
        side /= np.linalg.norm(side)
        up = np.cross(side, t)
        if k:
            dist += np.linalg.norm(p - path[k - 1])
        row = []
        for j in range(3):
            a = 2 * math.pi * j / 3
            n = side * math.cos(a) + up * math.sin(a)
            row.append(m.vert(p + n * radius, n, (j / 3.0, dist * v_per_unit)))
        rows.append(row)
    for r0, r1 in zip(rows, rows[1:]):
        for j in range(3):
            a, b, c, d = r0[j], r0[(j + 1) % 3], r1[(j + 1) % 3], r1[j]
            m.tri(a, b, c)
            m.tri(a, c, d)
    return m


def tube(shader, path, radius, segments=10, v_per_unit=1 / 32.0):
    """Sweep a circle along a polyline path (list of xyz)."""
    m = Mesh(shader)
    path = [np.array(p, float) for p in path]
    rows, dist = [], 0.0
    prev_side = None
    for k, p in enumerate(path):
        t = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)])
        t /= np.linalg.norm(t)
        if prev_side is None:
            ref = np.array([0, 0, 1.0]) if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])
            side = np.cross(t, ref)
        else:
            side = prev_side - t * np.dot(prev_side, t)
        side /= np.linalg.norm(side)
        prev_side = side
        up = np.cross(side, t)
        if k:
            dist += np.linalg.norm(p - path[k - 1])
        row = []
        for j in range(segments + 1):
            a = 2 * math.pi * j / segments
            n = side * math.cos(a) + up * math.sin(a)
            row.append(m.vert(p + n * radius, n, (j / segments, dist * v_per_unit)))
        rows.append(row)
    for k in range(len(rows) - 1):
        for j in range(segments):
            a, b, c, d = rows[k][j], rows[k][j + 1], rows[k + 1][j + 1], rows[k + 1][j]
            m.tri(a, b, c)
            m.tri(a, c, d)
    return m


def sprite_quad(shader, size, center=(0, 0, 0)):
    """One quad for a 'deformVertexes autosprite' shader (glows, lights)."""
    m = Mesh(shader)
    cx, cy, cz = center
    h = size / 2
    for quad in [[(-h, 0, -h), (h, 0, -h), (h, 0, h), (-h, 0, h)]]:
        ids = [m.vert((cx + x, cy + y, cz + z), (0, 0, 1), uv)
               for (x, y, z), uv in zip(quad, [(0, 1), (1, 1), (1, 0), (0, 0)])]
        m.tri(ids[0], ids[1], ids[2])
        m.tri(ids[0], ids[2], ids[3])
    return m
