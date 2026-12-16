# F|A Bremen Xmas: ideas

Theme (same as `bremen_final`): **Christmas Eve in Bremen.** The Axis have hoarded the town's
presents in the garage by the market. The Allies unwrap the main gate, start the generator with
the keycard, repair Santa's truck and drive the presents out of town. A tree crowns the market
monument, piles of presents mark the truck route, and the truck now literally carries presents.

Config: `maps/fa_bremen_final.json`. Every position below was re-checked with `bsp.trace` /
`Placer.floor` against `fa_bremen_final.bsp` (not copied blindly from `bremen_final`).

## How this BSP differs from bremen_final

- Same street layout, truck spline and monument plinth. The plinth top is z=224 over
  x -1248..-1104, y -204..-60 (scanned on a 24u grid).
- The streets are `dersaidin10/t4_pave` / `t4_pave_nomines` (blended terrain, `pave1`/`pave2` don't exist).
  Other materials are `town_floor/floor_d01`, `rubble/debri_m01` and `bremen/pavement`.
- The main gate `*1` uses `textures/doors/heavy_door_01` (not `bremen/heavy_door`).
- The side door is a **func_constructible** `*34` (`bremen/door` + `castle_door/door_c17`).
- There are 6 real `tree_temperate_sd` misc_model trees. The default trunk regex also matches
  `bremen/trunk` beams, so `trunk_lights` uses the pattern `tree_temperate_sd/trunk`, which finds
  6 trunks and 256 bulbs.
- No `corona` entities, so `festive_coronas` is enabled but does nothing (harmless).
- Sky is `dersaidin3/crevassesky` (overcast, no skyportal), so `winter_sky` applies.

## (a) Done in the config

1. **Tree on the market monument.** `tree_plain` at scale 0.9 on the plinth top (-1168,-124,224);
   `Placer.clear` passes at r110/h240. Two present piles at its foot: (-1168,-262) and
   (-1020,-110). These are 46-52u from the plinth and over 420u from the spline.
2. **The truck carries presents.** `entity_edits` swaps the two `goldbox` misc_gamemodels
   (`gold_full_0/1`, attached by the script to `truck tag_obj1/tag_obj2`) for `presents2` / `presents3`. They ride
   the truck for the whole escort. No new model slot is used, because the presents are already loaded.
3. **Gift-wrapped gates.** The main gate `*1` gets red paper (`heavy_door_01` faces) and the
   constructible side door `*34` gets green paper (`bremen/door` faces).
4. **Present trail along the truck route.** I re-traced all 10 bremen positions. They all have a
   floor at z 57-80. Wall distance is 43-157u and spline distance is 162-436u, so the truck never
   touches them. A snowman at (-2630,-445) waves the truck off at the exit (209u from the spline).
5. **Spawn trees.** `tree` 0.8 at (-1880,-2370) in the allied first-spawn courtyard has 110u to
   the nearest wall and an open sky. `tree` 0.65 in the dead-end SW corner of the flag yard at (-3180,1195) has 84u
   to the nearest wall. As before, I kept it off the spawn-door to north-passage diagonal.
6. **Lights.**
   - `trunk_lights` wraps the 6 street trees.
   - `outline_lights` covers two tight regions. The market plaza `[-1750,-750,-650,350]` gives
     6 strings, including a ring around the plinth rim under the tree. The garage / truck yard
     `[1300,-1300,2700,-300]` gives 14 strings on the eaves.
   - `arches` drapes doorway swags, wall `lights` / `wreath` auto props are added, and `glow`
     bakes them into the lightmaps.
   - I didn't use `path_lights`: posts along every street edge would clutter the fight lanes.
     I also didn't use `night`, so the F|A server keeps full daylight visibility.
7. **Snow.** `t4_pave*` is full snow. Floors, rubble, pavement and grass get overlays.
   Marble, carpet, pictures, books, panels and the F|A banners are skipped. `min_up` is 0.55.
8. **Atmosphere and text.**
   - Atmosphere: winter sky, cool tint, light fog at 16000, snowfall (the tracemap is present), `santa` reskins (the
     script uses 2 remaps).
   - The arena keeps the F|A longname tag and Smiley's credit.
   - 12 `wm_announce` swaps; each key occurs exactly once in `fa_bremen_final.script`.
9. **auto_props.** Same 10 `extra_seeds` as bremen; all of them land on `t4_pave_nomines` floor.

## (b) Ideas needing pipeline work

1. **Santa-red Blitz.** The script already remaps `blitz_sd_body -> textures/bremen/blitz_body`.
   A generated red/white skin plus a `script_replace` on that line would cost no extra slots.
2. **Generator switches on the lights.** On the keycard capture (`keycard_cap`), toggle scripted
   light-string gamemodels or remap an unlit bulb shader to a lit one.
3. **Sleigh bells on the truck.** Add a looped `target_speaker` attached to `tag_wfront` and
   toggle it alongside `truck_engine`.
4. **"Santa's Truck" HUD text.** Renaming the `truck_build` objective `track` is cosmetic, but
   I left it out until the build confirms that nothing else keys off it.
5. **Wooden Cover announcements.** This F|A variant adds "the First Wooden Cover has been
   contructed!/destroyed!" (sic). These could become "snow fort" lines.
6. **Snowy command map** (`cm_bremgen.tga`), icicles on the `roof1/roof2` eaves, and drifts
   along wall bases, as in the bremen notes.
