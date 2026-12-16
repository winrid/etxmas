"""Make camera views of placed props. usage: propviews.py <pk3> <map> <base_views.json> <out.json> [per_kind]"""
import io
import json
import math
import sys
import zipfile

import bsp

pk3, mapname, base, out = sys.argv[1:5]
per_kind = int(sys.argv[5]) if len(sys.argv) > 5 else 1
tmp = out + ".bsp"
open(tmp, "wb").write(zipfile.ZipFile(pk3).read("maps/%s.bsp" % mapname))
b = bsp.BSP(tmp)
views = json.load(open(base)) if base != "-" else []
count = {}
for e in b.find(classname="misc_gamemodel"):
    m = bsp.ent_get(e, "model").split("/")[-1][:-4]
    if count.get(m, 0) >= per_kind:
        continue
    count[m] = count.get(m, 0) + 1
    x, y, z = map(float, bsp.ent_get(e, "origin").split())
    yaw = float(bsp.ent_get(e, "angle"))
    d = {"tree": 420, "tree_plain": 300, "snowman": 170, "candycane": 170}.get(m, 130)
    if m.startswith("arch_"):
        d = 340
    views.append({"name": "p_%s_%d" % (m, count[m]),
                  "pos": [x + math.cos(math.radians(yaw)) * d, y + math.sin(math.radians(yaw)) * d, z + 40],
                  "yaw": (yaw + 180) % 360})
for e in b.find(classname="team_CTF_blueflag"):
    x, y, z = map(float, bsp.ent_get(e, "origin").split())
    views.append({"name": "p_bauble", "pos": [x + 70, y, z + 10], "yaw": 180})
json.dump(views, open(out, "w"), indent=1)
print(len(views), "views")
