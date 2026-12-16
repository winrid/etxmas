# etdo1 (Fuel Depot) - Christmas ideas, ranked

Map read: a desert canyon base (sand_small ground, stucco houses, palm, tunnels and a big
concrete bunker complex). Allies spawn in a low-skied courtyard in the SW (-3035,-2860,0;
sky ceiling only ~252u up). Axis spawn indoors in the E (2266,-480,256; 220u ceiling).
Forward Bunker sits in the centre (0,0,132). Main objective is the Fuel Depot in the S building
(-384,-3200,0). Generator (1650,-2000,-64) closes the gates `*24/*25` (-904,-1504). Open sand areas:
the NW basin with the Assault Ramp (z -192), the W canyon (z 0), the N plaza (z 0, x -1300..500)
and a SW sand stretch (z 0). Story: snow falls on the desert for the first time, and the
"Grinch's" Axis garrison has hoarded all the fuel Santa's sleigh needs.

## Built in `maps/etdo1.json`

1. **First snow in the desert.** `auto_snow` with heavy overlay on `y_texture/sand_small` and
   `rock_cliff`, lighter on stucco roofs, wood and crates. `winter_sky`, light fog and a cool
   `lightmap_tint`. Day, not night, because most of the map is indoors and night would darken the corridors too much.
2. **Hero trees on the edges of the open areas** (all floor-checked, clearance-checked and kept
   next to walls so the open lanes and sightlines stay the same):
   - Allied courtyard (-3240,-2500,0), scale 0.5 to fit under the 252u sky, with presents and a snowman.
   - NW basin (-3100,840,-192) scale 0.9 and (-2700,1400,-192) scale 0.7, with snowmen and presents.
   - N plaza (-1280,1400,0) scale 0.85 on the north wall, snowmen at (-440,1700) and (480,760).
   - W canyon (-3200,120,0) scale 0.8 against the west wall.
   - SW sand (-2650,-1450,0) scale 0.7.
3. **Breakable crates as presents.** The func_explosive crates `*41-*47` (NW) are wrapped green
   and `*55-*62` (centre, -900,-1650) alternate red and gold. Shooting presents open is the joke.
4. **Gates in candy stripes.** The generator gates `*24/*25` get `candy_stripe` and the generator
   room doors `*65/*66` get `gift_blue`. All of them still move as before.
5. **Objective renames.** Grinch's Fuel Depot, Gingerbread Depot Defense, Light-Show Generator,
   Sleigh Ramp, Nutcracker MG42, Milk and Cookies Cabinets, Elf Command Post. The
   "Forward Bunker" description stays as it is, because `setautospawn "Forward Bunker"` depends on it.
6. **Announcements.** All 16 `wm_announce` texts get a Christmas line (each one checked to occur
   exactly once in the script). The generator lines now say what really happens (gates open or close).
7. **Light swags and outlines.** `arches` across the many doorways and tunnel mouths.
   `outline_lights` along the roof edges in the four open areas. `glow` bake, `festive_coronas` on the
   many cage and fluorescent lamps. `trunk_lights` for the palm.
8. **Santa reskins** (`santa`) and auto wreaths and garlands on walls near the spawns and objectives (the Axis
   spawn is indoors, so wall-hung items are the main decoration there).

## Not built yet (ranked)

1. **Fuel Depot tank as a giant ornament.** `*32` (the dynamite target) in `gift_red` or a bauble-style
   shader. Not done yet because the objective should be checked in game first, to make sure it is still obvious.
2. **Sleigh on the Assault Ramp.** A small sleigh model on the ramp materials spot (-2048,1408,-192),
   placed only after the ramp is built (needs a new prop plus a script hook).
3. **Generator light show.** The red/green signal shaders (`fs_sig_red` / `fs_sig_green`, `y_texture/signal_*`)
   could blink red and green while the generator is up. This needs an animated shader copy.
4. **Snowball smoke.** Turn the depot's `target_smoke` (ts_smoke) and the explosion `target_effect`s into white
   "snow burst" puffs when the depot blows.
5. **Palm into Christmas palm.** Remap `tree_desert_sd/palm_leaf1` to a frosted, light-strung palm frond.
6. **Moonlit variant.** `night` with darken 0.45 as a second pk3, once the indoor corridors are checked
   for brightness. The many fluorescent fixtures would carry it.
7. **Levelshot / loading screen.** A snowy version of `levelshots/etdo1.jpg` (the fuel tank with a bow).
8. **Pack-wide Christmas.** The other ETDO maps (etdo2-6, etdotj) share `y_texture`. The same auto_snow rules
   should carry over with few changes.
