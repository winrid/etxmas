"""Prepare an analysis pack for a map: extracted pk3, shader usage, entity summary, camera views.

usage: prep.py <pk3> <outdir>
Writes: <outdir>/src/ (extracted), shaders.txt, entities.txt, views.json, info.json
"""
import json
import math
import os
import re
import sys
import zipfile
from collections import Counter, defaultdict

import numpy as np

import bsp as B


def main(pk3, outdir, want=None):
    src = os.path.join(outdir, "src")
    os.makedirs(src, exist_ok=True)
    z = zipfile.ZipFile(pk3)
    for info in z.infolist():
        try:
            z.extract(info, src)
        except zipfile.BadZipFile as e:  # some downloaded pk3s have corrupt members
            print("  skipping corrupt file:", info.filename, e)
    bsps = [n for n in z.namelist() if n.lower().startswith("maps/") and n.lower().endswith(".bsp")]
    if want:  # multi-map packs (etdo): pick the requested map
        bsps = [n for n in bsps if os.path.basename(n).lower() == want.lower() + ".bsp"]
    mapname = os.path.splitext(os.path.basename(bsps[0]))[0]
    m = B.BSP(os.path.join(src, bsps[0]))

    # shader usage with up-facing fraction (floors / roofs vs walls)
    counts, up = Counter(), defaultdict(list)
    for s in m.surfaces:
        counts[s["shader"]] += 1
        v = m.drawverts[s["firstVert"]:s["firstVert"] + s["numVerts"]]
        up[s["shader"]].append(float(v["normal"][:, 2].mean()))
    own_prefix = "textures/%s/" % mapname
    lines = ["# index surfaces upfacing_frac in_pk3 name sflags cflags"]
    names = set(z.namelist())
    for i, sh in enumerate(m.shaders):
        if not counts[i]:
            continue
        upf = np.mean(np.array(up[i]) > 0.7)
        in_pk3 = any(n.startswith(sh.name) for n in names) or sh.name.startswith(own_prefix)
        lines.append("%d %d %.2f %s %s 0x%x 0x%x" % (i, counts[i], upf, "pk3" if in_pk3 else "stock",
                                                     sh.name, sh.sflags & 0xFFFFFFFF, sh.cflags))
    open(os.path.join(outdir, "shaders.txt"), "w").write("\n".join(lines) + "\n")

    # entity summary
    cls = Counter(B.ent_get(e, "classname") for e in m.entities)
    out = ["# classname counts: " + ", ".join("%s=%d" % kv for kv in cls.most_common())]
    out.append("# worldspawn: " + json.dumps(dict(m.worldspawn)))
    spawns = defaultdict(list)
    for e in m.entities:
        c = B.ent_get(e, "classname")
        org = B.ent_get(e, "origin")
        if c in ("team_CTF_redspawn", "team_CTF_bluespawn"):
            spawns[(c, B.ent_get(e, "targetname", ""))].append(list(map(float, org.split())))
        elif c not in ("worldspawn", "path_corner", "info_notnull", "light") and (org or B.ent_get(e, "model")):
            keep = {k: v for k, v in e if k in ("classname", "origin", "targetname", "scriptname", "model",
                                                  "shortname", "track", "description", "message", "angle")}
            out.append(json.dumps(keep))
    for (c, tn), pts in spawns.items():
        p = np.array(pts)
        out.append("SPAWNGROUP %s %s n=%d centroid=%s" % (c, tn, len(p), p.mean(0).astype(int).tolist()))
    open(os.path.join(outdir, "entities.txt"), "w").write("\n".join(out) + "\n")

    # camera views: objectives and spawn groups, looking toward the middle of the action
    pois = []
    for e in m.entities:
        if B.ent_get(e, "classname") in ("team_WOLF_objective", "trigger_objective_info") and B.ent_get(e, "origin"):
            pois.append((B.ent_get(e, "description") or B.ent_get(e, "shortname") or "obj",
                         np.array(list(map(float, B.ent_get(e, "origin").split())))))
    for (c, tn), pts in spawns.items():
        pois.append(("spawn_" + (tn or c[-8:]), np.array(pts).mean(0)))
    center = np.mean([p for _, p in pois], 0) if pois else np.zeros(3)
    views, seen = [], []
    for name, p in pois:
        if any(np.linalg.norm(p - q) < 600 for q in seen):
            continue
        seen.append(p)
        d = center - p
        yaw = math.degrees(math.atan2(d[1], d[0])) if np.linalg.norm(d[:2]) > 1 else 0
        # stand a little back from the point, eye height above its floor
        f, hit, n, sh = m.trace(p + [0, 0, 64], p + [0, 0, -1024], 1)
        floor = hit[2] if f < 1 else p[2]
        back = p - np.array([math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0]) * 200
        views.append({"name": re.sub(r"\W+", "_", name.lower())[:24] + "_%d" % len(views),
                      "pos": [round(back[0]), round(back[1]), round(floor + 80)], "yaw": round(yaw)})
        if len(views) >= 9:
            break
    mins, maxs = m.models[0]["mins"], m.models[0]["maxs"]
    views.insert(0, {"name": "warmup", "pos": views[0]["pos"] if views else [0, 0, 0], "yaw": 0})
    json.dump(views, open(os.path.join(outdir, "views.json"), "w"), indent=1)
    info = dict(mapname=mapname, pk3=pk3, bsp=bsps[0], world_mins=mins.tolist(), world_maxs=maxs.tolist(),
                entities=len(m.entities), shaders=len(m.shaders),
                has_tracemap=any("tracemap" in n for n in names),
                external_lightmaps=len(m.raw["lightmaps"]) == 0,
                own_textures=sorted({n.split("/")[1] for n in names if n.startswith("textures/") and n.count("/") > 1}))
    json.dump(info, open(os.path.join(outdir, "info.json"), "w"), indent=1)
    print(mapname, json.dumps(info))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
