# Fuel Dump Xmas (`fueldump` -> `fueldump_xmas`): ideas

Source: the stock `etmain/pak0.pk3`, which holds several maps (`battery`, `fueldump`, ...).
As in `etdo6.json`, only `source_map` selects the map, and the pipeline pulls just that BSP
and its script, arena, sounds and levelshot. Fuel Dump also ships `fueldump_lms.script`,
which is not touched.

Theme: **"The Christmas Express."** The Grinch's Axis garrison has filled the Antarctic fuel
dump to run a fleet of snow sleds that will chase Santa's sleigh. The Allied Churchill
becomes the *Christmas Express*, loaded with presents for the front. It rolls over the
bridge, through the tunnels and into the depot so the Allies can blow the
*Grinch's Fuel Dump*. The map is already deep snow, so nothing extra is snowed. The work
goes into night lighting, lit pines, outlined huts, and presents at every spawn.

Layout notes from the BSP:
- Allied start: spawns are at x -1032..216, y -8528..-7472, z ~320. The tank starts at
  (-388,-7584). The Allied hut (cabinets) is at x -3400..-2872, y -8496..-8096.
- Tank route (info_train_spline): west along y ~ -7500. It turns north at (-2800,-7000),
  crosses the bridge at (-3712,-4736) and goes north to (-3700,-2800). It then turns west
  through the Tunnel Doors (-5368,-2816) and the tunnel to (-9000,-2800), and ends in the
  tank bay at (-10700,-2000).
- Tunnel Store Room spawn (forward flag): x -5690..-5022, y -2500..-1666, z ~520,
  indoors on `xfloor_c05` at z 496.
- Axis spawn: x -8830..-8416, y -6780..-5776, floor at z 208 and 304 (indoors).
- Depot: the Fuel Dump `*40` is at (-10832,-7312). The front gates `*42` are at
  (-9792,-5376) and the side wall `*13` at (-11584,-5568).
- Axis CP hut: x -2304..-1792, y -1760..-1312.
- There are 86 baked `trees_sd/wintertrunk01` pines with trunks 450..1100u tall, and
  117 coronas.
- Road textures (`snow_road01`, `snow_path01`) only cover a few small patches, so
  `path_lights` would scatter posts at random. It is left out.

## (a) Done in `maps/fueldump.json`

1. **Night + glow + festive coronas.**
   - `darken` is 0.6, which is milder than other night maps because the tunnels and the
     store room are already dim.
   - The 117 lamp coronas turn red, green, gold and blue.
2. **Trunk lights on the pines.**
   - Pattern: `trees_sd/wintertrunk01$`, with `min_height` 300 to skip the one stub.
   - The spiral is loose (0.6 turns per 100u, 60u top margin), so tall trunks do not turn
     into solid columns of bulbs.
3. **Outline lights** on six building footprints taken from the roof clusters:
   - the Allied hut;
   - the Allied spawn building;
   - the Axis CP hut;
   - three depot buildings.

   The regions are tight so the terrain doesn't light up.
4. **Hero props.** Every spot passed four checks: `Placer.floor` (|dz| < 10),
   `Placer.clear` at the scaled radius and height, `ok_spacing` (clear of spawns,
   objectives and spline clearance), and `point_cluster` >= 0.

   | where | props |
   |---|---|
   | Allied spawn, west side of the spawn building | tree 0.6 + presents |
   | Allied spawn, behind the tank start (east) | tree 0.55 + presents |
   | Allied hut | tree, presents, snowman |
   | Bridge approach (SW bank) | tree + presents |
   | Tunnel Store Room (indoors) | small tree 0.35 + 2 presents |
   | Axis CP hut | tree + presents |
   | Tank bay | tree, presents, snowman |
   | Axis spawn (indoors) | 2 presents + snowman |
   | Depot yard | tree 0.65 + snowman |
5. **Giftwrap**, applied to the door shaders only. All of these are opaque, so sightlines
   stay the same:
   - Tunnel Doors `*23`/`*12`: red;
   - Depot Gates `*41`/`*42`: green;
   - Tunnel Grate `*3`/`*90`: candy stripe (`xmetal_c03`, opaque);
   - the small Axis doors `*44`/`*45`: gold.
6. **Story text.**
   - Arena briefing and win texts.
   - 21 announce swaps; each key occurs exactly once in the script.
   - Objective renames:
     - Grinch's Fuel Dump;
     - Christmas Express;
     - Jingle Footbridge;
     - Nutcracker Tunnel MG;
     - Milk and Cookies Cabinets;
     - Elf Command Posts.

     Spawn `description`s are unchanged.
7. **Extras.** `santa` reskins, `arches`, and modest `auto_props` (presents, candy canes,
   wreaths, wall garlands).

## (b) Not built yet

- **A sleigh hitched to the tank.** A sleigh md3 parented to the `tank` script_mover (via
  `attachtotag` or a script_mover follower) would sell the "Christmas Express". This needs
  a new model and script edits to the tank's spline moves.
- **Reindeer silhouettes** on the ridge above the bridge. They would have to stay out of
  playable sightlines.
- **Fuel Dump explosion as fireworks.** Swap the `fueldump_explo*` target_effects for a
  coloured firework effect.
- **Fence garlands.** Light strings along the `alpha/fence_m06` runs at the depot
  (x -12512..-11724, y ~ -5800) and the bridge (x -3568..-2004). This needs a
  fence-following light mode like `path_lights` keyed on the alpha fence shader.
- **Wrap the fuel tanks themselves** (`*40`, `wood_m05a_snow` / `xmetal_m02_snow`) in gold
  paper. Skipped for now because the brush also carries the `mesh_c02` alpha and the
  dump's floor pieces.
