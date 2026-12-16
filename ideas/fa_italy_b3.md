# F|A Italy Xmas (`fa_italy_b3` -> `fa_italy_b3_xmas`): ideas

## Theme: "La Vigilia" (Christmas Eve in a snowed-in Italian town)

An early-evening Christmas Eve: the street lanterns are lit, the terracotta roofs carry snow, the
rooflines have strings of fairy lights, and the market square has a Christmas tree. The night is
milder than the Oasis maps (`darken` 0.45 instead of 0.3) because the streets are narrow and full
of dark corners. Allies drive "Santa's Jeep" to the tower and steal Santa's gold.

Map facts (from `fa_italy_b3.bsp`):

- Own textures live in `textures/italy/*`, not `textures/fa_italy_b3/*`, so the `textures` rules
  do nothing here. All the snow comes from `auto_snow` substring rules: `tileroof01` (roofs),
  `cobble*`, `groundb`, `pcurb*`, `pcon2`, `pipe_wall1_2`, wood and crates. Many outdoor floors
  and walk-on brushes are the stock `metal_misc/ametal_m02` (7359 surfaces), so that gets a light
  overlay as well.
- The sky (`textures/italy/wolken`, wurzburg env) has open ceilings made of `common/clipweap`.
  Sky-exposure probes have to go through `common/` brushes, otherwise every spot reads as indoors.
- There are no `corona` entities, so `festive_coronas` changes nothing. The lamps are
  `lantern2a` / `lampholder*` / `italy/glow` brush faces.
- The Jeep route is an `info_train_spline_main` loop (88 points) through most streets. The
  placer's 260u spline clearance already keeps auto props off it.
- Brush models: Market Gate `*14` (barrier1, `ametal_m02` frame + see-through `irongate01`),
  Tower Wall `*43` (towerwall, rubble/stonewall), Tower Door `*49` (`door_sn01`). The Jeep Barrier
  `*11` and the ramps `*12`/`*13` have no visible faces, or only diamond-plate walk surfaces.

## (a) Done in the config

1. **Night**: `night` darken 0.45, blue tint, night sky, fog `[0.05,0.06,0.12,14000]`, glow
   0.26 / 180u, snowfall `D=2500`.
2. **Outline lights** over the town core (`[-2200,-3000,1800,3700]`, min_drop 150) put strings
   along roof and wall top edges. `trunk_lights` winds lights around the few
   `tree_temperate_sd` trunks.
3. **Gift wrap**: the Market Gate's metal frame `*14` is red. The see-through ironwork is left
   alone so the sightline through the gate stays the same. The Tower Wall `*43` is gold and the
   Tower Door `*49` is green.
4. **Hero trees.** Each spot was checked for floor, sky, `clear` and spawn/objective/spline
   spacing, and sits in a corner with walls on two sides:
   - Piazza NE corner (1080,-205,-210), scale 0.7. The SW corner (283,-942) is only about 95u from
     the market forward-spawn points, so it was not used.
   - Allied spawn yard (-456,-2864,-168), scale 0.55. Wider spots fail `clear`.
   - CP spawn yard west corner (-1880,1650,0), scale 0.6. It is about 120u from the nearest spawn
     point, so watch that players do not spawn inside its branches.
   - Near the H/A cabinets (-1070,2545,0), `tree_plain` at 0.65.
   - Axis spawn side (548,3364,331), `tree_plain` at 0.6.
   Presents go under each tree, plus a pile at (1395,-1374) and a snowman at (20,-2000).
5. **Story**: the F|A longname is kept and gets an Xmas suffix. The briefing keeps the remake
   credits and the forum line. The gold is "Santa's Gold" (redflag message and `goldTOI`), the
   Jeep is "Santa's Jeep", and the Tower Wall is gift-wrapped. Nine `script_replace` swaps, each
   checked to occur exactly once, including a "Buon Natale" announcement after
   `wm_set_round_timelimit 30`.
6. **Arches** (archways `entarch1`) plus auto wreaths, light swags, candy canes, presents and
   snowmen, with extra seeds at the spawn yards, the piazza and the H/A area.

Watch in screenshots: how dark the cellars and narrow alleys get at 0.45, whether outline lights
pick up the tower top or the skybox brushes (narrow the region if they do), whether there is
snow on `ametal_m02` walkways, and the CP-spawn tree.

## (b) Would need new pipeline features

1. **Glowing lanterns**: a way to brighten or recolour `italy/glow` / `lantern2a` faces (a shader
   swap to warm gold, red and green), because `festive_coronas` only handles corona entities.
2. **Presepe (nativity crib)** model in the piazza under the awnings. It needs a new procedural
   prop.
3. **Star on the tower** above the gold room (~544,1512,1100): an additive sprite that marks the
   objective.
4. **Laundry lines into garlands**: remap `laundry01a_clipmissle` to a tinsel or light-string
   texture with the same alpha mask.
5. **Sleigh-bell jeep**: give the jeep's move sound loop (`jeep_speakermove`) a sleigh-bell layer.
