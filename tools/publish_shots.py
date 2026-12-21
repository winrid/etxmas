"""Publish map screenshots: website, forum folders and a merged folder for the gallery.

usage: publish_shots.py <shots_dir> <merged_dir> [--forum <submit_dir>] [--no-upload] [target_map...]

<shots_dir>/<target_map>/NN.jpg is shoot_all.py output. Hand-taken shots win: when
shots_override/<target_map>/ holds pictures (see import_shots.py) they replace the automated
ones everywhere. For each map:
  1. <merged_dir>/<target_map>/NN.jpg gets the pictures in use (gallery5_build.py reads these),
  2. with --forum, <submit_dir>/<target_map>/screenshots/ gets them too (only for maps that
     have a forum folder; the old pictures move to screenshots_old/<time>/),
  3. unless --no-upload, they go to /var/www/et.winricklabs.com/images/<target_map>/ on the
     server (the old pictures move to ~/img_old/<time>/<target_map>/ there), maps.json tile
     picks are set for override maps (their tile.json, or the first three), and the site is
     regenerated with et-update-site.
Nothing is deleted: replaced pictures are always moved aside.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
OVERRIDES = os.path.join(ROOT, "shots_override")
KEY = os.environ.get("ET_KEY", "E:/et_winricklabs_etadmin_ed25519")
HOST = "etadmin@et.winricklabs.com"
WEB = "/var/www/et.winricklabs.com/images"
SETTINGS = "/opt/etlegacy/site/maps.json"
OPTS = ["-i", KEY, "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes"]
STAMP = time.strftime("%Y%m%d-%H%M%S")


def ssh(cmd):
    return subprocess.run(["ssh"] + OPTS + [HOST, cmd], check=True, capture_output=True, text=True).stdout


def scp(srcs, dst):
    # Windows scp names the remote file after everything past the last "/", so a path with
    # backslashes ("..\shots\00.jpg") would arrive as a file literally called that; and
    # "C:/..." could be taken for a host. So run it from the local folder with bare names.
    local = [p for p in list(srcs) + [dst] if not p.startswith(HOST)]
    cwd = os.path.dirname(os.path.abspath(local[0]))
    assert all(os.path.dirname(os.path.abspath(p)) == cwd for p in local), "local files must share a folder"
    srcs = [s if s.startswith(HOST) else os.path.basename(s) for s in srcs]
    dst = dst if dst.startswith(HOST) else os.path.basename(dst)
    for attempt in range(3):
        if subprocess.call(["scp", "-q"] + OPTS + srcs + [dst], cwd=cwd) == 0:
            return
    raise SystemExit("scp failed: %s -> %s" % (srcs, dst))


def jpgs(folder):
    return sorted(glob.glob(os.path.join(folder, "[0-9][0-9].jpg")))


def source(target, shots_dir):
    """(pictures, tile picks or None) for a map: its override if it has one, else the automated shots."""
    over = os.path.join(OVERRIDES, target)
    if jpgs(over):
        tile = os.path.join(over, "tile.json")
        picks = json.load(open(tile)) if os.path.exists(tile) else [os.path.basename(p) for p in jpgs(over)[:3]]
        return jpgs(over), picks
    return jpgs(os.path.join(shots_dir, target)), None


def replace_folder(folder, files, old):
    """Move folder's pictures into old, then copy files in."""
    if os.path.isdir(folder) and os.listdir(folder):
        os.makedirs(os.path.dirname(old), exist_ok=True)
        shutil.move(folder, old)
    os.makedirs(folder, exist_ok=True)
    for f in files:
        shutil.copy2(f, folder)


def main():
    args = sys.argv[1:]
    forum = None
    if "--forum" in args:
        i = args.index("--forum")
        forum = args[i + 1]
        del args[i:i + 2]
    upload = "--no-upload" not in args
    args = [a for a in args if a != "--no-upload"]
    shots_dir, merged = args[:2]
    found = set(os.listdir(shots_dir)) | (set(os.listdir(OVERRIDES)) if os.path.isdir(OVERRIDES) else set())
    targets = args[2:] or sorted(found - {"_raw", "_old"})
    picks = {}
    used = {}
    for t in targets:
        files, tile = source(t, shots_dir)
        if not files:
            print("%s: no pictures, skipped" % t)
            continue
        used[t] = files
        if tile:
            picks[t] = tile
        replace_folder(os.path.join(merged, t), files, os.path.join(merged, "_old", STAMP, t))
        if forum and os.path.isdir(os.path.join(forum, t)):
            replace_folder(os.path.join(forum, t, "screenshots"), files,
                           os.path.join(forum, t, "screenshots_old", STAMP))
        print("%s: %d %s pictures" % (t, len(files), "override" if tile else "automated"))
    if not upload or not used:
        return
    for t, files in used.items():
        stage = "img_stage/%s/%s" % (STAMP, t)
        ssh("mkdir -p ~/%s" % stage)
        scp(files, "%s:%s/" % (HOST, stage))
        ssh("set -e; d=%s/%s; mkdir -p $d ~/img_old/%s/%s; "
            "if ls $d/*.jpg >/dev/null 2>&1; then mv $d/*.jpg ~/img_old/%s/%s/; fi; "
            "mv ~/%s/*.jpg $d/; chmod o+r $d/*.jpg" % (WEB, t, STAMP, t, STAMP, t, stage))
    if picks:
        tmp = tempfile.mkdtemp()
        local = os.path.join(tmp, "maps.json")
        scp(["%s:%s" % (HOST, SETTINGS)], local)
        settings = json.load(open(local, encoding="utf8"))
        for t, p in picks.items():
            settings.setdefault("maps", {}).setdefault(t, {})["shots"] = p
        json.dump(settings, open(local, "w", encoding="utf8"), indent=2)
        ssh("cp %s ~/maps.json.bak_%s" % (SETTINGS, STAMP))
        scp([local], "%s:%s" % (HOST, SETTINGS))
    print(ssh("et-update-site 2>&1 | tail -6"))


if __name__ == "__main__":
    main()
