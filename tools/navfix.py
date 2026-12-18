"""Point each Christmas map's Omni-bot scripts at its Christmas announcements.

Omni-bot map scripts react to the exact text of map announcements (OnTrigger("Main blast
door opening!", ...)), and of flag pickups ("Allies have stolen <flag message>!"). The
Christmas maps reword both, so the copied nav scripts would never see their events. This
rewrites those OnTrigger strings; waypoints and goals are copied unchanged.

usage: navfix.py <nav dir> <built pk3 dir> <out dir> <map config>...
  nav dir: Omni-bot nav files, either already named for the Christmas map or still named for
  the original map (the Christmas name wins)."""
import difflib
import json
import os
import re
import shutil
import struct
import sys
import zipfile

import bsp as B

TRIGGER_LEN = 71  # Omni-bot keeps the first 71 characters of a trigger name


def entities(pk3, mapname):
    with zipfile.ZipFile(pk3) as z:
        name = next(n for n in z.namelist() if n.lower() == "maps/%s.bsp" % mapname.lower())
        d = z.read(name)
    ofs, size = struct.unpack_from("<ii", d, 8)
    return B.parse_entities(d[ofs:ofs + size].decode("latin1"))


def script(pk3, mapname):
    with zipfile.ZipFile(pk3) as z:
        name = next(n for n in z.namelist() if n.lower() == "maps/%s.script" % mapname.lower())
        return z.read(name).decode("latin1")


def strings(text):
    # line by line: a stray quote (in a comment, say) must not pair up across lines
    return [s for line in text.split("\n") for s in re.findall(r'"([^"]*)"', line)]


def text_changes(cfg, src_pk3, out_pk3):
    """(old, new) pairs of the trigger texts the Christmas map changed."""
    def alike(a, b):
        return difflib.SequenceMatcher(None, a, b).ratio()

    def pair_up(olds, news):
        news = [b for b in news if b in new]
        if len(olds) == len(news):  # reworded in place, however different the new text is
            pairs.extend((a, b) for a, b in zip(olds, news) if a != b)
            return
        # a replacement may also add strings (an extra announcement): take the most alike
        for a in olds:
            if news and a not in news:
                best = max(news, key=lambda b: alike(a, b))
                if alike(a, best) > 0.4:
                    pairs.append((a, best))

    orig = script(src_pk3, cfg["source_map"])
    new = strings(script(out_pk3, cfg["target_map"]))
    pairs = []
    # 1. the map's own replacements, applied line by line
    for line in orig.split("\n"):
        changed = line
        for a, b in cfg.get("script_replace", {}).items():
            changed = changed.replace(a, b)
        if changed != line:
            pair_up(strings(line), strings(changed))
    # 2. anything else that changed (replacements spanning lines): line up the strings
    done = {a for a, _ in pairs}
    old = strings(orig)
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if op == "replace":
            pair_up([a for a in old[i1:i2] if a not in done], new[j1:j2])
    flags = ("team_ctf_redflag", "team_ctf_blueflag")
    before, after = entities(src_pk3, cfg["source_map"]), entities(out_pk3, cfg["target_map"])
    for a, b in zip(before, after):
        if (B.ent_get(a, "classname") or "").lower() not in flags:
            continue
        mo, mn = B.ent_get(a, "message"), B.ent_get(b, "message")
        if mo and mn and mo != mn:
            for team in ("Allies", "Axis"):
                pairs.append(("%s have stolen %s!" % (team, mo), "%s have stolen %s!" % (team, mn)))
    return pairs


def fix(cfg_path, nav_dir, pk3_dir, out_dir):
    cfg = json.load(open(cfg_path))
    src, dst = cfg["source_map"], cfg["target_map"]
    out_pk3 = os.path.join(pk3_dir, dst + ".pk3")
    base = next((n for n in (dst.lower(), src.lower())
                 if os.path.exists(os.path.join(nav_dir, n + ".way"))), None)
    if base is None:
        print("%s: no nav files for %s or %s" % (dst, dst.lower(), src.lower()))
        return
    src_pk3 = os.path.expandvars(os.path.expanduser(cfg["source_pk3"]))
    pairs = {o[:TRIGGER_LEN]: n[:TRIGGER_LEN] for o, n in text_changes(cfg, src_pk3, out_pk3)}
    ours = script(out_pk3, dst)

    name = dst.lower()  # the server lowercases map names when it looks for nav files
    shutil.copyfile(os.path.join(nav_dir, base + ".way"), os.path.join(out_dir, name + ".way"))
    fixed, live, total = 0, 0, 0
    for suffix in (".gm", "_goals.gm"):
        path = os.path.join(nav_dir, base + suffix)
        if not os.path.exists(path):
            continue
        text = open(path, "rb").read().decode("latin1")

        def sub(mm):
            nonlocal fixed, live, total
            s = mm.group(2)
            if s in pairs:
                print("  %r -> %r" % (s, pairs[s]))
                s = pairs[s]
                fixed += 1
            total += 1
            live += s in ours  # engine messages (flag pickups etc.) are not in the script
            return mm.group(1) + s + mm.group(3)
        text = re.sub(r'(OnTrigger\(\s*")([^"]*)(")', sub, text)
        open(os.path.join(out_dir, name + suffix), "wb").write(text.encode("latin1"))
    print("%s: from %s.*, %d trigger(s) rewritten, %d of %d now match the map script"
          % (name, base, fixed, live, total))


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    nav_dir, pk3_dir, out_dir = sys.argv[1:4]
    os.makedirs(out_dir, exist_ok=True)
    for cfg_path in sys.argv[4:]:
        fix(cfg_path, nav_dir, pk3_dir, out_dir)


if __name__ == "__main__":
    main()
