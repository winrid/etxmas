# Special Delivery TE Xmas (`sp_delivery_te` -> `sp_delivery_te_xmas`): ideas

This is the original (pre-ETL) Special Delivery TE, played on the Fearless Assassins Jaymod server.
The theme is reused from `etl_sp_delivery_v5`: **"Special Delivery."** It is Christmas Eve, and the
Axis have hoarded Santa's presents in their storehouse. The Allies have to:

1. blow the East and West Walls,
2. take the Forward Bunker,
3. build the Door Controls, which unwrap the Gift Vault and open the Loading Doors,
4. carry both sacks of presents to the sleigh trucks.

Every coordinate below was measured again on this BSP, because the geometry is *not* the same
as the remaster's. In particular, the remaster's rock-hill hero-tree spot doesn't exist here.

## Layout notes (from traces)

- **Allied spawn ("The Train Cars"):**
  - Spawns at x -408..24, y -3752..-3584.
  - The platforms (z -104) open onto a concourse at y -2850..-3000.
  - The exit stairs are at about (-1050,-2500) and (650,-2500).
- **Stage 1:**
  - The flank basins are at z -144: left x -1600..-1100, right x 700..1250, y -2500..-1900.
  - In the middle, a covered tunnel and trench at x about -200 runs north to the walls at
    y -572..-10. The walls are `*10` / `*29`, with rubble `*45` / `*34`.
  - South of the bridge (y -1900, z 138), the rock is steep and sits under a playerclip ceiling
    at 448; the sky is at 680. There is no flat, unreachable plateau for a big tree.
- **Forward Bunker:**
  - Interior x -480..80, y 160..480, floor 8, ceiling 160.
  - The flag is at (-192,384). The spawns are in a row at y 326..384.
- **Vault:**
  - The presents (`team_CTF_redflag`) are at (-1162,1339/1515).
  - The doors are `golddoor1`/`golddoor2` = `*38`/`*39`, and the fakes are `*40`/`*41`. All of
    them use `fueldump/door_m01asml`.
  - Building the Door Controls (`*37`) runs `trigger golddoor1 auf`.
- **Axis spawn ("The Offices"):** x 2480..2830, y 1440..2040, floor 64, ceiling only 200.
  The spawns fill the middle of the room. There are desks at z 108.
- **Loading bay:**
  - x 800..2200, y 3400..4200, floor -200. There is a balcony overhead (z 4) along the sides.
  - The loading doors are `door3`/`door2` = `*43`/`*42`. They sit at x 1274..1398 and
    1514..1638, y about 4206, and use `miltary_door/mdoor_c03`.
- **Truck yard:**
  - x 1000..1900, y 4230..4728, floor -256, sky at 240.
  - Playerclip at y 4244 in both door openings means the yard is scenery, not ground you can
    walk on. Props there cannot block anything.
  - The truck beds (the `trigger_flagonly_multiple` `*44` and `*4`) are at y 4224..4359.
- The trucks are static `misc_gamemodel`s. The only `path_corner`s are for the elevator, the
  doors and the lever, so there is no vehicle route.
- The terrain shaders (`d3grass`, `d3dirt`, `d3rockpaths`) carry `surfaceparm landmine`.
  `autosnow` keeps the landmine flag on the snow copies, so mines still work.

## (a) Done in `maps/sp_delivery_te.json`

1. **Gold -> presents:**
   - `replace_models` turns both carried crates into `presents2.md3`.
   - `entity_edits` rename the flag `message` and the vault TOI `shortname`/`track` to
     "Santa's Presents", and the truck TOI to "Santa's Sleigh Trucks". The HUD and the popups
     then match the announcements.
2. **Script text** (15 `script_replace` keys, each checked to occur exactly once in the
   CRLF script):
   - The "stolen / intercepted / secured a gold crate" lines appear twice each (`axis_gold1` and
     `axis_gold2`). Each key is therefore extended with the line that follows it, which is
     different for each crate: the `cm_marker` setstate, the `gold2_taken`, `gold1/2_returned`
     voice line, or `wm_objective_status 6`/`7`.
   - Also rewritten: both walls, both bunker capture lines, both loading-door lines, "Door
     Controls ... Gift Vault is unwrapped", and the win line.
   - A "Merry Christmas" greeting is announced one second after spawn, after
     `setstate forwardbunker_wo invisible` + `wait 1000`. That pair is unique; the
     `setautospawn "The Train Cars"` line is not.
   - The script has no `remapshader` lines and no references to `sp_delivery_te` paths, so no
     path fix is needed (unlike in v5).
3. **Gift-wrapped doors:**
   - Red paper on the vault doors and their fakes (`*38-41`). They open when the Door Controls
     are built: the vault gets unwrapped.
   - Green paper on the two Loading Doors (`*42`, `*43`).
4. **Delivery scene in the truck yard,** seen through the loading doors:
   - A decorated `tree.md3` at scale 0.65 (about 250u, under the 240 sky) at (1462,4631). It
     sits in the gap between the two trucks, so you see it through both doors.
   - A snowman at (1826,4616), and presents in both front corners of the yard.
5. **Presents placed by hand.** Each spot passed `Placer.clear` at r 40 / h 60:
   - Loading bay: three corners.
   - Forward Bunker: both south corners, (-434,210) and (40,220), away from the spawn row and
     the flag.
   - Station concourse: both ends, (-632,-2976) and (242,-2966).
   - Offices: a half-scale present on the desk at (2732,1492,108).
6. **Flank pockets on Stage 1:**
   - A plain tree (scale 0.6) in the dead-end SW corner of the left basin, (-1544,-2440).
   - A snowman at the east wall of the right basin, (1150,-2420).
   - Both are far from the station exits.
7. **Winter outdoors:**
   - `winter_sky` replaces the stock `sd_siwasky`. There is no portal sky.
   - Fog 14000 and snowfall `atmosphere`. The map ships a tracemap.
   - Mild `lightmap_tint`.
   - `auto_snow`:
     - Full snow on grass and dirt.
     - Overlay on rock, rubble, concrete, the castle wall caps, crates and wood.
     - Skipped: office floors, marble, chateau and chat woods, bedlinen.
8. **Lights:**
   - `festive_coronas` recolours 44 lamp glows. Most are the station platform and bay lamps.
   - `trunk_lights` spiral the few `trunk_temperate` trees.
   - `outline_lights` use two tight regions: the Forward Bunker roof edges and the truck-yard
     wall tops.
   - `arches`, `glow`, and `auto_props` wreaths and light strings. The 160 bunker ceiling
     rejects the 150-mount light strings automatically. The offices (ceiling 200, floor 64)
     can still get one just under the ceiling.
   - `path_lights` are not used: no road texture here.
9. **Generic dressing:** `santa` reskins. The script itself uses no shader slots.

## (b) Would need new pipeline features

Ranked:

1. **`replace_gamemodels` by model path.**
   - The vault has 36 decorative `goldbox_sd/goldbox.md3` stacks.
   - The truck beds have `axis_gold_captured1/2` (goldbox) and `axis_gold_red1/2` (the ghost
     `goldbox_trans_red`).
   - Swap them for present stacks / a translucent present, keeping `targetname` so `setstate`
     still works.
2. **`objdata_replace`.** The limbo text in `maps/sp_delivery_te.objdata` still says "steal two
   crates of gold". It could use the same mechanism as `script_replace`.
3. **Sleigh trucks.** Reskin the two `blitz_sd/blitzbody3` trucks red with gold trim, put a
   wreath on the grille and antlers on the cab. Only 2-3 model slots.
4. **Office paintings.** `func_explosive` `*7,*8,*9,*22,*23,*25,*26` (`chat/picture_05`,
   `picture_03`) could show winter landscapes or a Santa portrait. This needs giftwrap-style
   per-model shader re-pointing with a generated image.
5. **Sleigh bells / carol.** Swap the `door_open` speaker and the elevator ding
   (`sound/world/elevatording.wav`, shipped in the pk3) for a jingle. That needs a
   `replace_sounds` feature.
6. **A hero tree on Stage 1.** No flat ground out of reach was found. A "tree on slope" mode
   (sink the base into rock with n.z down to 0.6) would allow a landmark on the rock at about
   (250,-2250,340), above the right station exit and below the clip ceiling.
7. **Mistletoe** over the Forward Bunker flag (-192,384), hanging from the 160 ceiling.
