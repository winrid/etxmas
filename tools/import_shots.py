"""Turn hand-taken in-game screenshots into a map's screenshot override.

usage: import_shots.py <target_map> [png...]
With no files, takes every <ETHOME>/legacy/screenshots/*/*-<target_map>.png (the game's
screenshot keybind names them so), oldest first. They are saved as
shots_override/<target_map>/00.jpg, 01.jpg, ... (any old override pictures there are moved
to shots_override/_old/<target_map>-<time>/ first). publish_shots.py then uses these instead
of the automated shoot_all.py pictures, everywhere: website, gallery and forum folders.

The website tile shows three pictures, the first one large; list them in
shots_override/<target_map>/tile.json (e.g. ["01.jpg", "00.jpg", "02.jpg"]) to choose,
otherwise it shows the first three.
"""
import glob
import os
import shutil
import sys
import time

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OVERRIDES = os.path.join(HERE, "..", "shots_override")
ETHOME = os.path.expanduser("~/Documents/ETLegacy")


def main():
    target, files = sys.argv[1], sys.argv[2:]
    if not files:
        files = sorted(glob.glob(os.path.join(ETHOME, "legacy", "screenshots", "*", "*-%s.png" % target)),
                       key=os.path.getmtime)
    if not files:
        sys.exit("no screenshots of %s found" % target)
    out = os.path.join(OVERRIDES, target)
    if os.path.isdir(out) and os.listdir(out):
        old = os.path.join(OVERRIDES, "_old", "%s-%s" % (target, time.strftime("%Y%m%d-%H%M%S")))
        shutil.move(out, old)
        print("old override moved to", old)
    os.makedirs(out)
    for i, f in enumerate(files):
        dst = os.path.join(out, "%02d.jpg" % i)
        Image.open(f).convert("RGB").save(dst, quality=92, optimize=True)
        print(os.path.basename(f), "->", os.path.relpath(dst, os.path.join(HERE, "..")))


if __name__ == "__main__":
    main()
