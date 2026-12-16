# etdo6 (Oil Kombinat) - Christmas ideas, ranked

Map read (all from the BSP): the Allies spawn on a high sand plateau in the W (-6015,-1792,888). The sky
there is only ~160u above the floor. A ramp runs S to z 768 (sky about 256u up). The route then drops into a
canyon that climbs N (x -4900..-4300) to a sand area at z 256 (x -4800..-3600, y -1000..400), then runs E
down a z 0 corridor (y -500..90) to the Forward Bunker cave (128,0, rock ceiling). S of that is open ground
(x -1500..2000, y -1700..-450) up to the yard wall (y -1850..-1980). The Sleigh/Assault Ramps (-896 / 1280,
-1752) and the CP (416,-1716,256) are on this wall. The big open yard (x -1440..1800, y -2000..-4900, z 0)
has four oil tanks in bunds at (-700/1060, -2700/-3750), an E-W trench at y -3230 and a pillared
building at the S end. The Axis base is indoors further S: Oil Valve (3700,-5260), Motor Pump (-2810,-6730),
MG42 (-2912,-5896), Axis spawn (448,-8000,288). A side route goes through the SW basin (x -5600..-4600,
y -4700..-3850, z 0, with a palm and a crater pond). When both objectives are gone the script fires
`td_missile`, which launches 32 `shooter_rocket`s over the yard at z 992.

## Built in `maps/etdo6.json`

1. **Snow on the Kombinat.** Uses the same `auto_snow` rules as etdo1, since the textures are shared
   (`sand_small`, `rock_cliff`, concrete, roofs, crates), plus `battery_wall`, `miltary_m04`, `debri` and girders.
   The pond (`y_texture/water`) is skipped. Daytime `winter_sky`, light fog and a cool `lightmap_tint`. No night
   mode, because the Axis half of the map is all corridors.
2. **Hero props.** Every position below was floor-checked, clearance-checked and kept at the edge of its area:
   - Allied plateau: presents only on the spawn plateau (-5880/-6200,-2200), S of the spawn points, because
     the 160u sky has no room for a tree. A small tree (scale 0.5, sky 256u) and a snowman go on the W edge
     of the S ramp at (-6340,-2750/-3000).
   - SW basin: tree (-4700,-3960) and a snowman against the N wall, presents nearby.
   - N sand area: a snowman and presents in the NE nook (-3850,150 / -3900,330) next to the palm (no tree,
     because the palm is there).
   - Open ground in front of the wall: tree (-1400,-1100), presents and a snowman, kept 400u+ away from the W ramp.
   - Yard: one tree in each corner (+-1250/1700, -2150/-4700, scale 0.85; each is ~170u from both walls and
     ~580u from the E ramp landing). Presents and a snowman beside them. Two pairs of candy canes flank the W
     and E mouths of the trench (x -1380 / 1720, y -3100 / -3360).
3. **Lights.** `outline_lights` in five tight regions: the yard wall with the central tower, the two tank pairs
   (strings run around the bund rims), the S yard building roof, and the NW roofs. Each region was test-run
   (0.7-1.5 s, 167-478 bulbs). `trunk_lights` wrap all six palms (`palm_trunk`). `arches` swag the many doors
   and tunnel mouths. `glow` bake, plus `festive_coronas` on the m4/xlight/c02 fixtures.
4. **Giftwrap.** The breakable crates `*36-*40` (outside the oil valve building) alternate red and gold.
   The breakable window boards (`*3-*9`, `*12`, `*31`, `*43`) get candy stripes. The objectives and the
   `fe_side` dynamite walls (`*41/*42`) are left alone, so the hidden side routes look the same as before.
5. **Renames.** Grinch's Oil Valve, Grinch's Motor Pump, Sleigh Ramp West/East, Nutcracker MG42, Milk and
   Cookies Cabinets, Elf Command Post. The "Forward Bunker", "Allied Spawn" and "Axis Spawn" descriptions stay
   as they are (`setautospawn` uses them).
6. **Announcements.** All 15 distinct `wm_announce` texts are swapped (each key was checked to occur exactly once),
   including the CP time bonus ("10 minute Christmas bonus").
7. **Santa reskins**, plus auto wreaths and garlands near the spawns, the FB cave, the cabinets and the Axis
   corridors (from `extra_seeds`).

## Not built yet (ranked)

1. **Victory fireworks.** The ending already fires 32 rockets into the sky over the yard. Remapping their
   trail/explosion to red/green/gold sparks (a `remapshader` in the end-round script, or a new
   `target_effect` set) would make the Allied win a real fireworks show.
2. **Oil tanks as giant baubles.** The four tank meshes (patch + caulk at z 272) could be retextured as red/gold
   ornaments with a cap and hook. They are the yard's main landmarks and do not affect gameplay.
3. **Snowball smoke.** Change `ts_oil_valve_smoke` / `ts_motor_pump_smoke` and the `wilsflame2` fires into white
   "snow burst" puffs, and maybe a candy-coloured fire.
4. **Wrapped side walls.** `fe_side` `*41/*42` in `gift_blue`, so the "present" can be blown open. This was held back
   because it would make the hidden routes more obvious. Ask the server regulars first.
5. **Pond ice.** Freeze the SW crater pond (`y_texture/water`) into an ice shader and add a snowman on the bank.
6. **Lights on the Allied spawn cliffs.** A short `path_lights` / outline string along the spawn ramp. It was
   skipped because a region there would also light the canyon terrain.
7. **Levelshot.** A snowy `levelshots/etdo6.jpg` with the tanks as baubles.
