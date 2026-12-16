"""Collect chosen screenshots into a gallery folder + data.js manifest.

usage: gallery.py <work_dir> <shots_dir> <out_dir>
"""
import json
import os
import sys

from PIL import Image

work, shots, out = sys.argv[1:4]

# (key, display name, map file, theme, [(source, caption)])
def gal(pk, picks):
    files = sorted(f for f in os.listdir(os.path.join(work, pk, "gal")) if f.endswith(".jpg") and not f.startswith("warmup"))
    return [os.path.join(work, pk, "gal", files[i]) for i in picks]


MAPS = [
    ("minas", "Minas Tirith", "mml_minastirith_xmas", "Winter in the White City: snow on all seven levels, light lines from every tower, gift-wrapped gates and a Palantir ornament.",
     [os.path.join(shots, p) for p in ("ls/ls_a.jpg", "x3/court.jpg", "x8/a_gate.jpg", "x8/p_arch_000_1.jpg",
                                         "tl3/line_07.jpg", "tl3/line_03.jpg", "x2/p_snowman_1.jpg",
                                         "santa/s_allied_nade.jpg", "santa2/m_bank6.jpg")]),
    ("goldrush", "Goldrush", "goldrush-gals_xmas", "Santa's gold is locked in the Tobruk bank; the doors, wall and vault are gift-wrapped.", gal("goldrush-gals", [0, 2, 4, 6, 11, 8])),
    ("supply", "Supply Depot", "etl_supply_xmas", "The Golden Present: the gold crate is wrapped, the depot snowed in.", gal("etl_supply_v14", [7, 10, 5, 6, 1])),
    ("adlernest", "Adlernest", "etl_adlernest_xmas", "Silent Night at the Eagle's Nest: the documents are Santa's Naughty List.", gal("etl_adlernest_v4", [2, 4, 5, 7, 1])),
    ("braundorf", "Braundorf", "etl_braundorf_xmas", "Christmas Eve in a Bavarian village, with gift-wrapped city and castle gates.", gal("etl_braundorf_v2", [6, 4, 9, 2, 0, 8])),
    ("bremen", "Bremen", "bremen_final_xmas", "The truck delivers the town's hoarded presents; a tree crowns the market monument.", gal("bremen_final", [3, 6, 1, 0, 13])),
    ("oasis", "Oasis", "sw_oasis_b3_xmas", "Snow on the Sahara: a dusting over the dunes, presents under the palms.", gal("sw_oasis_b3", [6, 7, 5, 0, 8, 13])),
    ("delivery", "Special Delivery", "etl_sp_delivery_xmas", "The gold becomes Santa's presents; snowmen guard the truck yard.", gal("etl_sp_delivery_v5", [1, 3, 4, 5])),
    ("missile", "Missile", "missile_b4_xmas", "Operation Krampus: a gift-wrapped rocket full of coal aimed at the North Pole.", gal("missile_b4", [5, 6, 7, 11, 10])),
    ("erdenberg", "Erdenberg", "erdenberg_ga_xmas", "Operation Silent Night: silence the flak guns so Santa's airdrop gets through.", gal("erdenberg_ga_v5.1", [4, 8, 3, 0, 7])),
    ("warbell", "Warbell", "etl_warbell_xmas", "Jingle Warbell: ring the bell and Heinrich the Krampus comes for the Naughty List.", gal("etl_warbell_v3", [7, 6, 2, 5, 4, 1])),
    ("beach", "Beach Invasion", "etl_beach_xmas", "Silent Night on the Atlantic Wall: a moonlit snowy beach and a wrapped sea wall.", gal("etl_beach_v2", [5, 0, 8, 10, 12, 14])),
    ("base", "TC Base", "etl_base_xmas", "The radars are tracking Santa's sleigh; knock them out so he gets through.", gal("etl_base_v3", [4, 5, 7, 8, 2])),
    ("frostbite", "Frostbite", "etl_frostbite_xmas", "Christmas Eve at the depot: decorated barracks, trees in the snowfields.", gal("etl_frostbite_v18", [2, 4, 5, 3, 6, 9])),
]

data = []
for key, name, mapname, theme, sources in MAPS:
    shots_out = []
    for i, srcf in enumerate(sources):
        rel = "img/%s/%02d.jpg" % (key, i)
        dst = os.path.join(out, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        Image.open(srcf).convert("RGB").resize((1280, 720), Image.LANCZOS).save(dst, quality=82)
        shots_out.append(rel)
    data.append({"key": key, "name": name, "map": mapname, "theme": theme, "shots": shots_out})

with open(os.path.join(out, "data.js"), "w", encoding="utf-8") as f:
    f.write("window.GALLERY = " + json.dumps(data, indent=1) + ";\n")
print(sum(len(d["shots"]) for d in data), "images")
