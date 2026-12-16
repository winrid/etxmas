"""Build several map configs in parallel.

usage: batch.py <out_dir> <config.json>... [--jobs N]
Each build's log goes to <out_dir>/<target_map>.log; prints a one-line summary per map.
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))


def build(cfg_path, out_dir):
    cfg = json.load(open(cfg_path))
    target = cfg["target_map"]
    out = os.path.join(out_dir, target + ".pk3")
    log = os.path.join(out_dir, target + ".log")
    with open(log, "w") as f:
        rc = subprocess.call([sys.executable, os.path.join(HERE, "xmasify.py"), cfg_path, "--out", out],
                             stdout=f, stderr=subprocess.STDOUT, cwd=HERE)
    lines = [ln.strip() for ln in open(log, encoding="latin1") if "arch scan" not in ln]
    keep = [ln for ln in lines if ln.startswith(("santa", "autosnow", "fog", "frost", "winter", "arches", "tower",
                                                 "baked", "festive", "entities", "wrote", "WARNING", "Traceback"))
            or "Error" in ln]
    return target, rc, keep


def main():
    args = sys.argv[1:]
    jobs = 4
    if "--jobs" in args:
        jobs = int(args[args.index("--jobs") + 1])
        del args[args.index("--jobs"):args.index("--jobs") + 2]
    out_dir, configs = args[0], args[1:]
    os.makedirs(out_dir, exist_ok=True)
    with ThreadPoolExecutor(jobs) as pool:
        for target, rc, keep in pool.map(lambda c: build(c, out_dir), configs):
            print("=== %s (exit %d)" % (target, rc))
            for ln in keep:
                print("   ", ln)


if __name__ == "__main__":
    main()
