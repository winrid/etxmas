"""Launch ET: Legacy in an isolated homepath, fly to camera spots, take screenshots.

usage: shots.py <ethome> <mapname> <outdir> <views.json>
views.json: [{"name": "gate", "pos": [x, y, z], "yaw": 90, "pitch": 10}, ...]
"pitch" is optional (degrees, positive looks down; ET: Legacy's 7-argument setviewpos form).
"""
import json
import os
import shutil
import subprocess
import sys

ETL = r"C:\Program Files (x86)\ETLegacy\etl.exe"


def main():
    home, mapname, outdir, views_path = sys.argv[1:5]
    views = json.load(open(views_path))
    shotdir = os.path.join(home, "legacy", "screenshots")
    shutil.rmtree(shotdir, ignore_errors=True)

    lines = [
        "set cg_draw2d 0", "set cg_drawgun 0", "set cg_atmosphericEffects 1",
        "devmap " + mapname, "wait 600", "wait 600", "team s", "wait 300",
    ]
    for v in views:
        lines += v.get("cmds", [])  # e.g. join a team, third person, select a weapon
        if "pos" not in v:
            lines += ["wait 250", "screenshotJPEG %s" % v["name"], "wait 20"]
            continue
        x, y, z = v["pos"]
        if "pitch" in v:  # etl 2.76+: setviewpos x y z pitch yaw roll useViewHeight
            setpos = "setviewpos %d %d %d %d %d 0 1" % (x, y, z, v["pitch"], v.get("yaw", 0))
        else:
            setpos = "setviewpos %d %d %d %d" % (x, y, z, v.get("yaw", 0))
        lines += [
            setpos,
            "wait 250",
            "screenshotJPEG %s" % v["name"],
            "wait 20",
        ]
    lines += ["wait 50", "quit"]
    with open(os.path.join(home, "legacy", "shots.cfg"), "w") as f:
        f.write("\n".join(lines) + "\n")

    args = [ETL, "+set", "fs_homepath", home, "+set", "fs_game", "legacy",
            "+set", "r_fullscreen", "0", "+set", "r_mode", "-1",
            "+set", "r_customwidth", "1280", "+set", "r_customheight", "720",
            "+set", "com_introplayed", "1", "+set", "com_maxfps", "125",
            "+set", "sv_pure", "0", "+set", "logfile", "2", "+exec", "shots.cfg"]
    try:
        subprocess.run(args, timeout=240, cwd=os.path.dirname(ETL))
    except subprocess.TimeoutExpired:
        print("timeout; killing")
        subprocess.run(["taskkill", "/F", "/IM", "etl.exe"])

    os.makedirs(outdir, exist_ok=True)
    found = os.listdir(shotdir) if os.path.isdir(shotdir) else []
    for f in found:
        shutil.copy(os.path.join(shotdir, f), os.path.join(outdir, f))
    print("screenshots:", sorted(found))


if __name__ == "__main__":
    main()
