"""Screenshot every active map from its views/<target_map>.json, numbered for the website.

usage: shoot_all.py <ethome> <pk3_dir> <out_dir> [target_map...]
<ethome>/legacy gets the built pk3s from <pk3_dir> plus the extra originals the server keeps
(EXTRA_PK3S, from the local etmain), so the shots match what players see. Each map's shots
land in <out_dir>/<target_map>/00.jpg, 01.jpg, ... in the order of its views file.
"""
import glob
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
ETMAIN = os.path.expanduser("~/Documents/ETLegacy/etmain")
EXTRA_PK3S = ["etdo_f2.pk3", "missile_b4.pk3"]  # still used by etdo1/etdo6 and missile_b4


def main():
    home, pk3_dir, out_dir = sys.argv[1:4]
    targets = sys.argv[4:] or sorted(json.load(open(c, encoding="utf8"))["target_map"]
                                     for c in glob.glob(os.path.join(ROOT, "maps", "*.json")))
    legacy = os.path.join(home, "legacy")
    os.makedirs(legacy, exist_ok=True)
    extra = [next(p for p in (os.path.join(ETMAIN, n), os.path.join(ETMAIN, "dlcache", n)) if os.path.exists(p))
             for n in EXTRA_PK3S]
    for p in glob.glob(os.path.join(pk3_dir, "*.pk3")) + extra:
        dst = os.path.join(legacy, os.path.basename(p))
        if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(p) or \
                os.path.getmtime(dst) < os.path.getmtime(p):
            shutil.copy2(p, dst)
    for target in targets:
        views_path = os.path.join(ROOT, "views", target + ".json")
        if not os.path.exists(views_path):
            print("no views", target)
            continue
        views = json.load(open(views_path))
        raw = os.path.join(out_dir, "_raw", target)
        shutil.rmtree(raw, ignore_errors=True)
        subprocess.run([sys.executable, os.path.join(HERE, "shots.py"), home, target, raw, views_path],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        dst = os.path.join(out_dir, target)
        shutil.rmtree(dst, ignore_errors=True)
        os.makedirs(dst)
        n = 0
        for v in (v for v in views if "pos" in v):
            src = os.path.join(raw, v["name"] + ".jpg")
            if os.path.exists(src):
                shutil.copy(src, os.path.join(dst, "%02d.jpg" % n))
                n += 1
        print("%-28s %d/%d shots" % (target, n, sum(1 for v in views if "pos" in v)), flush=True)


if __name__ == "__main__":
    main()
