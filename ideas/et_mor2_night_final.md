# Marrakech Streets 2 - By Night Xmas (`et_mor2_night_final` -> `et_mor2_night_final_xmas`): ideas

## Theme: "Christmas Eve in the souk" (a dusting, not a whiteout)

The map is already lit like a Christmas card: warm yellow windows, wall sconces and cage lamps
against a dark blue Wurzburg night sky, and Moroccan arches everywhere. A full `goldrush-gals`
snow cover would bleach out the orange stucco and the sand that give the town its look. So the
config goes for a **dusting with gentle snowfall**:

- `auto_snow` `default_snow` 0.4. The sand and terrain (`morocco/sand1/2`, `morocco/terrain_*`)
  are overlays at 0.55-0.6 with a low crevice bias, so the snow settles in hollows. The street
  blocks and courtyard marble only get snow in the grout (0.35-0.4, crevice 0.9), and the roofs
  (`tobruk_roof2`) get the most snow (0.65), which reads well from the MG nests. Rugs, tables,
  tiles, cushions, carpets, canvas, water and indoor floors are skipped.
- A light snowfall (`B=3 7`, `D=2500`). The map ships a tracemap.
- The night sky stays (`quotidian/quo_sky`, Wurzburg env plus full moon). A faint blue-black `fog`
  `[0.10,0.11,0.16,12000]` goes on a per-map copy of the sky.
- `lightmap_tint` `[0.95,0.97,1.06]` is only slightly cold, so the lit windows stay warm. `glow`
  0.24/170 and `festive_coronas` turn the 289 lamp coronas red/green/gold/blue.

Story twist: the Axis scientists in their lab have stolen **Santa's Sleigh Blueprints** (the
documents case). The Allies tank-blast the gift-wrapped town gate, unwrap the back door and the
lab entrance, and run the blueprints to the escape truck, which is now "Santa's sleigh".

Layout notes (BSP and entities): the Allied start is the desert camp (9693,1568,-288). The tank
crosses the bridge at (6200,-300), then shoots the church tower `*42` and the town gate `*23`
(x 2104-3064). Gate House spawns are at (1563,778); Axis fall back to the North Market
(-1280,1512). The villa courtyard is at (-1300,-1000), the lab and its documents at
(-2392,-1656), and the truck exit at (3208,2514).

**Do not rename the `team_WOLF_objective` descriptions** ("Gate House", "North Market", "Desert
Camp"). The script's `setautospawn` calls look spawns up by those strings.

## (a) Done in the config, ranked

1. **Gift-wrapped objectives.** Main town gate `*23` and its debris `*50` (`castle_door/door_c17`
   faces only) are red. The lab entrance `*48` (`siwa_door2`) and lab doors `*70`/`*85`
   (`door_c05`) are gold. The back door `*59` (`chateau/wood_c05`) is green. The neutral doors
   `*81-*83` are blue, the double door `*87/*88` near the hammo cabinets is candy-striped, and the
   breakable crate `*78` is gold. The Axis team doors (`siwa_door_axis`) are left alone on purpose
   so players can still read the team emblem.
2. **Hero trees at each spawn and objective area.** All spots were checked with
   `Placer.floor`/`clear`/`ok_spacing`, with sky exposure and wall distance tested:
   - desert camp tree (9345,1700,-319) at scale 0.7, with presents
   - North Market tree (-1730,1124,8) at scale 0.6 (under the market roof, with clear headroom)
   - villa courtyard tree (-1548,-960,0) at scale 0.6, with two present piles
3. **Presents beside the blueprints** in the lab (-2134,-1622/-1690,16), about 260u from the
   case and clear of the lab barricade's trigger.
4. **Snowmen on the attack route**: tank-bridge bank (6612,-688,-82), the Allied CP sand
   (2922,-722,0) and the escape truck (3268,2320,0). There's also a present pile at the
   hammo-cabinet yard (984,-1864,56).
5. **Light swags across the arches** (`arches` 56-420 wide, up to 448 high), plus 44 wall
   garlands at 190u and 34 wreaths. The town is mostly lanes, so this is the bulk of the effect.
6. **Texts**: an arena longname/briefing/lms/win texts retold around the blueprints, a "Merry
   Christmas from Marrakech" announce at round start, and every destroy/build announce reworded
   ("unwrapped the Main town gate", "the elves charge faster", "coal for the Allies").
7. **Entity names**: flag message and `case1_trigger` become "Santa's Sleigh Blueprints". The
   lab entrance and back door are now "gift-wrapped", and the truck is "the Escape Truck (Santa's
   sleigh)".

Auto counts are moderate (4 plain trees, 4 snowmen, 20 presents, 10 canes) because the town's
lanes are narrow. The Placer's path clearance keeps the tank route clear.

## Things to check in screenshots

- North Market tree: confirm the spot is under the market canopy and not in a doorway lane.
- Snow on `tobruk_roof2` and on the `block-16sq` streets: make sure the streets still read as
  streets (lower to 0.3 if they turn too white).
- The gift-wrapped town gate `*23` before it is shot, and its `*50` debris after.
- Fog: 12000 should be barely visible. Drop it if the moon disappears.

## (b) Would need new pipeline features

1. **Lantern strings and Moroccan star lamps.** A `lantern.md3` / `star_lamp.md3` (pierced brass
   star) prop hung from the arches instead of European swags. This would be the single best fit
   for this map.
2. **Lights on the palms.** Spiral fairy lights wound up the `palm_trunk`/`palm_bark` surfaces.
   Needs a trunk-detector plus a helix mesh generator (the same need as Oasis).
3. **Recoloured window glow.** Swap a few `morocco/window_night_1/2` and `light_m5_blue` panes
   to red/green tints (a per-surface shader variant for map-owned emissive textures).
4. **The objective as a present.** `replace_models` could swap the radar-box case for a
   gift-box or scroll model. The current `bauble.md3` doesn't fit "blueprints", so it's left as
   is. Needs a `scroll.md3` or `giftbox_small.md3`.
5. **The church tower as a lit minaret / star tower.** A star on top of `*42` that falls with it
   when the tank shoots it (needs props attached to script_movers).
6. **Snow on the palm leaves.** `frost_foliage` frosts the alpha leaves, but a real snow cap on
   the leaf tops needs vertex-normal-aware snow on md3 surfaces.
7. **Snow piles against walls/doorsteps** (decal drifts), which the sand/snow mix would suit.
