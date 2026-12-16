"""Rebuild the gallery from the latest check shots (newest builds first).

usage: gallery2.py <chk_dir> <work_dir> <out_dir>

Maps with fewer than MIN_SHOTS latest shots are topped up from the
earlier hand-picked gallery images already in <out_dir>/img/<key>/.
"""
import json
import os
import shutil
import sys

from PIL import Image

chk, work, out = sys.argv[1:4]
MIN_SHOTS = 5
# (check dir, file) shots that are bad camera placements, not map views
SKIP = {("fd", "hero_01.jpg"), ("all_fueldump", "s05_hero_01.jpg"), ("all_etl_adlernest_v4", "s01_hero_01.jpg"),
        ("all_capuzzo", "s00_hero_00.jpg"), ("all_etdo6", "s00_hero_00.jpg"), ("all_etdo6", "s02_hero_02.jpg"),
        ("all_etdo6", "s03_hero_03.jpg"), ("all_venice_ne4", "s01_hero_01.jpg"), ("all_uje_00", "s00_spinnertal_0.jpg")}

# (key, display name, map file, theme, [check dirs, newest first])
MAPS = [
    ("fueldump", "Fuel Dump (new)", "fueldump_xmas", "The Christmas Express: the tank hauls presents; blow the Grinch's fuel dump so Santa can fly. 85 pines wrapped in lights.", ["fd", "fdb"]),
    ("warbell_orig", "Warbell (original, new)", "warbell_xmas", "Jingle Warbell on the original map: the Krampus story, castle roofline lights and glowing path posts.", ["wb", "wbb"]),
    ("adlernest_orig", "Adlernest (original, new)", "adlernest_xmas", "Silent Night at the Eagle's Nest at midnight: radio Santa's Naughty List to the North Pole.", ["adl", "adlb"]),
    ("fa_bremen", "F|A Bremen (new)", "fa_bremen_final_xmas", "The truck drives the town's hoarded presents out of Bremen; a tree crowns the market monument.", ["fab", "fabb"]),
    ("pirates", "Pirates (new)", "pirates_xmas", "Christmas Eve in the pirate harbour: snow, lit palms, gift-wrapped gates and Santa's Treasure Chests.", ["pir", "pirb"]),
    ("sp_delivery_te", "Special Delivery TE (new)", "sp_delivery_te_xmas", "Special Delivery: the Axis have hoarded Santa's presents; unwrap the Gift Vault.", ["spd", "spdb"]),
    ("supplydepot2", "Supply Depot 2 (new)", "supplydepot2_xmas", "Santa's Gold: the gold waits under the crane like one giant present.", ["sd2", "sd2b"]),
    ("venice", "Venice (new)", "venice_ne4_xmas", "Christmas Eve on the canals: snowy terracotta roofs and lights along the squares.", ["venice", "venice_b"]),
    ("uje", "UJE_00 (new)", "UJE_00_xmas", "A snowy temperate valley: villages, the river bridge and the tank route under snow.", ["uje"]),
    ("etdo6", "Etdo6 (new)", "etdo6_xmas", "Oil Kombinat in the snow: snowy plateau and canyon, the caves stay dry.", ["etdo6e", "etdo6d", "etdo6c", "etdo6"]),
    ("braundorf_final", "Braundorf original (new)", "braundorf_final_xmas", "Christmas Eve in a Bavarian village on the original 2009 map.", ["re_braundorf_final", "braunf"]),
    ("baserace", "Baserace (new)", "baserace_xmas", "A snowed-in night race to finish your base before Christmas morning with gift-wrapped materials.", ["re_baserace", "baserace"]),
    ("oasis", "Oasis (night)", "sw_oasis_b3_xmas", "Christmas night in the desert: starry sky, lit horseshoe arches and palm trunks wrapped in lights.", ["re_sw_oasis_b3", "fix_sw_oasis_b3", "oasis_night"]),
    ("fa_oasis", "F|A Oasis (night)", "fa_oasis_b3_xmas", "The Fearless Assassins' Oasis, also at night, with lit arches and palm lights.", ["re_fa_oasis_b3", "fa_oasis"]),
    ("warbell", "Warbell (ETL)", "etl_warbell_xmas", "Jingle Warbell: light strings along the castle walls and rooflines, glowing posts along the paths.", ["re_etl_warbell_v3", "fix_etl_warbell_v3"]),
    ("goldrush", "Goldrush", "goldrush-gals_xmas", "Santa's gold is locked in the Tobruk bank; the palms are wrapped in lights.", ["re_goldrush-gals", "fix_goldrush-gals", "goldrush_palms"]),
    ("supply", "Supply Depot", "etl_supply_xmas", "The Golden Present: the depot is snowed in and its trees are wrapped in lights.", ["re_etl_supply_v14", "fix_etl_supply_v14"]),
    ("decay", "Decay (F|A)", "decay_b7_xmas", "Santa's Gold: outline lights on the rooflines, road post lights, gift-wrapped gates.", ["re_decay_b7", "fx_decay_b7"]),
    ("teuthonia", "Teuthonia (F|A)", "teuthonia_final_xmas", "A desert town at night with snow, draped arch lights, lit palms and gift-wrapped bank doors.", ["re_teuthonia_final", "teuth"]),
    ("italy", "F|A Italy", "fa_italy_b3_xmas", "Christmas Eve night: lit rooflines, gift-wrapped gates, Santa's Gold and Santa's Jeep.", ["italy3", "italy2", "italy"]),
    ("bba0", "bba0-beta2 (F|A)", "bba0-beta2_xmas", "Stockings in the Keep: each flag is a team's Christmas stocking; snowy graveyard gardens with lit trees.", ["re_bba0-beta2", "bba0"]),
    ("minas", "Minas Tirith", "mml_minastirith_xmas", "Winter in the White City: snow on all seven levels, light strings along the ring walls and from every tower.", ["minas_rings2", "re_minas", "f3_minas"]),
    ("adlernest", "Adlernest (ETL)", "etl_adlernest_xmas", "Silent Night at the Eagle's Nest: the documents are Santa's Naughty List.", ["re_etl_adlernest_v4", "fix_etl_adlernest_v4"]),
    ("braundorf", "Braundorf (ETL)", "etl_braundorf_xmas", "Christmas Eve in a Bavarian village, with gift-wrapped city and castle gates.", ["re_etl_braundorf_v2", "fx_etl_braundorf_v2"]),
    ("bremen", "Bremen", "bremen_final_xmas", "The truck delivers the town's hoarded presents; a tree crowns the market monument.", ["re_bremen_final", "fx_bremen_final"]),
    ("delivery", "Special Delivery (ETL)", "etl_sp_delivery_xmas", "The gold becomes Santa's presents; snowmen guard the truck yard.", ["re_etl_sp_delivery_v5", "fx_etl_sp_delivery_v5"]),
    ("missile", "Missile", "missile_b4_xmas", "Operation Krampus: a gift-wrapped rocket full of coal aimed at the North Pole.", ["re_missile_b4", "fx_missile_b4"]),
    ("erdenberg", "Erdenberg", "erdenberg_ga_xmas", "Operation Silent Night: silence the flak guns so Santa's airdrop gets through.", ["re_erdenberg_ga_v5.1", "fx_erdenberg_ga_v5.1"]),
    ("beach", "Beach Invasion", "etl_beach_xmas", "Silent Night on the Atlantic Wall: a moonlit snowy beach and a wrapped sea wall.", ["re_etl_beach_v2", "f3_etl_beach_v2"]),
    ("base", "TC Base", "etl_base_xmas", "The radars are tracking Santa's sleigh; knock them out so he gets through.", ["re_etl_base_v3", "f3_etl_base_v3"]),
    ("frostbite", "Frostbite", "etl_frostbite_xmas", "Christmas Eve at the depot: decorated barracks, trees in the snowfields.", ["re_etl_frostbite_v18", "f3_etl_frostbite_v18"]),
    ("capuzzo", "Capuzzo", "capuzzo_xmas", "Snow on the desert fort, with trees and presents.", ["re_capuzzo", "f3_capuzzo"]),
    ("etdo1", "Etdo1", "etdo1_xmas", "Decorated trees, snowmen and presents.", ["re_etdo1", "f3_etdo1", "etdo1"]),
    ("river_port", "River Port", "river_port_xmas", "A snowy harbour town with trees, presents and light strings wound up the street lamps.", ["rp_lamps", "re_river_port", "f3_river_port"]),
    ("mor2", "Mor2 Night", "et_mor2_night_final_xmas", "Christmas on the night map: snow, trees and lights.", ["re_et_mor2_night_final", "f3_et_mor2_night_final"]),
]


# newest full-pass shots (chk/all_<config name>) take priority over the per-map check dirs
CONFIG = {"fueldump": "fueldump", "warbell_orig": "warbell", "adlernest_orig": "adlernest",
          "fa_bremen": "fa_bremen_final", "pirates": "pirates", "sp_delivery_te": "sp_delivery_te",
          "supplydepot2": "supplydepot2", "venice": "venice_ne4", "uje": "uje_00", "etdo6": "etdo6",
          "braundorf_final": "braundorf_final", "baserace": "baserace", "oasis": "sw_oasis_b3",
          "fa_oasis": "fa_oasis_b3", "warbell": "etl_warbell_v3", "goldrush": "goldrush-gals",
          "supply": "etl_supply_v14", "decay": "decay_b7", "teuthonia": "teuthonia_final",
          "italy": "fa_italy_b3", "bba0": "bba0-beta2", "minas": "minas", "adlernest": "etl_adlernest_v4",
          "braundorf": "etl_braundorf_v2", "bremen": "bremen_final", "delivery": "etl_sp_delivery_v5",
          "missile": "missile_b4", "erdenberg": "erdenberg_ga_v5.1", "beach": "etl_beach_v2",
          "base": "etl_base_v3", "frostbite": "etl_frostbite_v18", "capuzzo": "capuzzo",
          "etdo1": "etdo1", "river_port": "river_port", "mor2": "et_mor2_night_final"}
MAPS = [(k, n, m, t, ["all_" + CONFIG[k]] + d if k in CONFIG else d) for k, n, m, t, d in MAPS]


def shots_in(d):
    p = os.path.join(chk, d)
    if not os.path.isdir(p):
        return []
    return [os.path.join(p, f) for f in sorted(os.listdir(p))
            if f.endswith(".jpg") and not f.startswith("warmup") and (d, f) not in SKIP]


tmp = os.path.join(out, "img_new")
shutil.rmtree(tmp, ignore_errors=True)
data = []
for key, name, mapname, theme, dirs in MAPS:
    sources = []
    for d in dirs:
        sources += shots_in(d)
    old = os.path.join(out, "img", key)
    if len(sources) < MIN_SHOTS and os.path.isdir(old):
        sources += [os.path.join(old, f) for f in sorted(os.listdir(old))][:MIN_SHOTS - len(sources)]
    sources = sources[:8]
    rels = []
    for i, srcf in enumerate(sources):
        rel = "img/%s/%02d.jpg" % (key, i)
        dst = os.path.join(tmp, key, "%02d.jpg" % i)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        Image.open(srcf).convert("RGB").resize((1280, 720), Image.LANCZOS).save(dst, quality=82)
        rels.append(rel)
    data.append({"key": key, "name": name, "map": mapname, "theme": theme, "shots": rels})

shutil.rmtree(os.path.join(out, "img_old"), ignore_errors=True)
if os.path.isdir(os.path.join(out, "img")):
    os.rename(os.path.join(out, "img"), os.path.join(out, "img_old"))
os.rename(tmp, os.path.join(out, "img"))
with open(os.path.join(out, "data.js"), "w", encoding="utf-8") as f:
    f.write("window.GALLERY = " + json.dumps(data, indent=1) + ";\n")
print(len(data), "maps", sum(len(d["shots"]) for d in data), "images")
