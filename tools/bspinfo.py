"""Dump shader usage and entities from a Q3/ET IBSP v47 file."""
import struct
import sys
from collections import Counter

LUMPS = ["entities", "shaders", "planes", "nodes", "leafs", "leafsurfaces",
         "leafbrushes", "models", "brushes", "brushsides", "drawverts",
         "drawindexes", "fogs", "surfaces", "lightmaps", "lightgrid", "visibility"]


def read_lumps(data):
    magic, version = struct.unpack_from("<4si", data, 0)
    assert magic == b"IBSP", magic
    lumps = {}
    for i, name in enumerate(LUMPS):
        ofs, ln = struct.unpack_from("<ii", data, 8 + i * 8)
        lumps[name] = (ofs, ln)
    return version, lumps


def shaders(data, lumps):
    ofs, ln = lumps["shaders"]
    out = []
    for i in range(ln // 72):
        name, sflags, cflags = struct.unpack_from("<64sii", data, ofs + i * 72)
        out.append((name.split(b"\0")[0].decode("latin1"), sflags, cflags))
    return out


def surface_counts(data, lumps):
    ofs, ln = lumps["surfaces"]
    c = Counter()
    for i in range(ln // 104):
        shader, fog, stype = struct.unpack_from("<iii", data, ofs + i * 104)
        c[shader] += 1
    return c


if __name__ == "__main__":
    data = open(sys.argv[1], "rb").read()
    version, lumps = read_lumps(data)
    print("version", version)
    sh = shaders(data, lumps)
    counts = surface_counts(data, lumps)
    print("== shaders (index, surfaces, name)")
    for i, (n, sf, cf) in enumerate(sh):
        print(i, counts.get(i, 0), n, hex(sf), hex(cf))
    ofs, ln = lumps["fogs"]
    print("== fogs", ln // 72)
    ofs, ln = lumps["entities"]
    ents = data[ofs:ofs + ln].split(b"\0")[0].decode("latin1")
    open(sys.argv[2], "w", encoding="latin1").write(ents)
    print("entities ->", sys.argv[2], len(ents), "chars")
