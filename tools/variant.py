"""Write a copy of a config with some keys removed/overridden, under a new target map name.

usage: variant.py <config.json> <suffix> <out.json> [key=json ...]
e.g. variant.py ../maps/etl_warbell_v3.json nofog /tmp/a.json fog=null
A value of null deletes the key.
"""
import json
import sys

src, suffix, out = sys.argv[1:4]
cfg = json.load(open(src))
cfg["target_map"] = cfg["target_map"].replace("_xmas", "_" + suffix)
for kv in sys.argv[4:]:
    k, v = kv.split("=", 1)
    v = json.loads(v)
    if v is None:
        cfg.pop(k, None)
    else:
        cfg[k] = v
json.dump(cfg, open(out, "w"), indent=1)
print(cfg["target_map"])
