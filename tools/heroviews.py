"""Camera views looking at a config's hand-placed props.

usage: heroviews.py <config.json> <out.json> [max] [bsp_path]
With a BSP, each camera is placed in whichever of 12 directions has a clear line to the prop
(so it doesn't end up inside a wall); without one it uses the prop's facing angle.
"""
import json
import math
import sys

import numpy as np

cfg = json.load(open(sys.argv[1]))
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 8
m = None
if len(sys.argv) > 4:
    import bsp
    m = bsp.BSP(sys.argv[4])

views = [{"name": "warmup", "pos": [0, 0, 0], "yaw": 0}]
for i, p in enumerate(cfg.get("props", [])):
    if "tree" not in p["model"] and "snowman" not in p["model"] and "presents" not in p["model"]:
        continue
    x, y, z = p["origin"]
    d = 420 * p.get("scale", 1.0) if "tree" in p["model"] else 220
    target = np.array([x, y, z + 90.0])
    best = None
    yaws = [p.get("angle", 0) + k * 30 for k in range(12)] if m else [p.get("angle", 0)]
    for yaw in yaws:
        cam = np.array([x + math.cos(math.radians(yaw)) * d, y + math.sin(math.radians(yaw)) * d, z + 72])
        if m is None:
            best = (cam, yaw)
            break
        frac = m.trace(target, cam, 1)[0]
        if best is None or frac > best[2]:
            best = (cam, yaw, frac)
        if frac >= 1.0:
            break
    cam, yaw = best[0], best[1]
    if m is not None and best[2] < 1.0:  # pull the camera in to just before the obstruction
        cam = target + (cam - target) * max(best[2] - 0.08, 0.2)
    views.append({"name": "hero_%02d" % i, "pos": [float(c) for c in cam], "yaw": (yaw + 180) % 360})
    if len(views) > limit:
        break
views[0]["pos"] = views[1]["pos"] if len(views) > 1 else [0, 0, 0]
json.dump(views, open(sys.argv[2], "w"), indent=1)
print(len(views) - 1, "hero views")
