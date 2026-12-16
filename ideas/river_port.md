# River Port Xmas: ideas

Theme: **Christmas Eve at the freezing harbour.** The Axis plan to fire a V2 from their U-boat on
Christmas morning, and every Allied capital is on their Naughty List. The Allies escort the
**M8 Rudolph** across the river, unwrap the gift-wrapped Headquarter, radio the U-boat "home for
Christmas", steal the **V2 Naughty List**, and hack the rocket into a giant Christmas firework (the
**V2 Firework Hack**). Snow covers the cobbled streets, roofs and riverbanks. The river and the
harbour stay real water.

Config: `maps/river_port.json`. I checked every hand-placed coordinate with `Placer.floor`,
`Placer.clear` and `bsp.trace` against `river_port.bsp`. I also checked headroom, wall distance, sky
exposure, the distance to spawn points and the distance to the M8 spline (`spln_*`, from
(-440,2136) across the bridge at y≈-1584 to (-360,-2056)) and the U-boat/V2 splines. I ran the
placement part of `run()` in a scratch script (no textures, no pk3, no etl.exe). With seed 3 it
gives: trees 7/7, snowmen 8/8, presents 26/26, candy canes 12/12, wreaths ~15/40 and wall
garlands ~8/44. The walls are long and plain, so the wall finder gets few hits; this matches the
other maps. Arch swags come on top of that. I picked seed 3 over seed 7 because seed 7 put an auto
`tree_plain` 165u from the hand-placed mansion-garden tree. The auto `Placer` doesn't count
hand-placed models as the same kind. Seed 3 still drops a few snowmen indoors, for example in
the church tower room (-1303,-1845) and the Port Spawn hall (-2076,-3352).

## (a) Done in the config, ranked

1. **City square tree (Allied first spawn).** `tree.md3` at scale 0.8 stands at (-700,2850,920)
   on the cobbled square west of the City Spawn building. Wall clearance is 222u. There is a clip
   ceiling at z 1256, so the 304u tree fits under it. The nearest spawn point is 418u away. The
   M8 start (-624,2136) is ~700u south, and the spline runs east from there, so the tree is never
   on the route. Presents stand at (-540,2700) and (-860,2700), and a snowman at (-700,3060).
2. **Gift-wrapped objectives** (`giftwrap`, four papers):
   - `*12` `hq_door`, the Headquarter Entrance the M8 breaches. Only the `castle_door/door_c17`
     faces are wrapped, in red. `*14` `hq_side_door` (the Sixth-test back door) gets the same
     red paper on its door faces. The debris model `*13` is left alone, so the breach still
     reads as "opened".
   - `*17` `barrier`, the Axis tank barrier on the bridge, in green: "Axis build a present
     across the bridge".
   - `*15` `woodenbar`, the explosive bar on the tank route by the River Spawn, in
     `candy_stripe`: a candy-cane boom gate.
   - `*35` `uboat_door` and `*46` `uboat_door_s`, the U-boat's moving doors. Only the
     `metal_m04dg` faces are wrapped, in gold.
3. **Candy-cane guard at the HQ door.** Two `candycane.md3` stand at (-620,-4880) and (-340,-4880),
   32u in front of the pink HQ façade (y -4912) and flanking the 104u door. Their hooks point
   outward. They are thin, non-solid and off the door's centre line (x -480), so the M8's shot
   and the doorway sightline are unchanged.
4. **Story rewrite.**
   - Arena: longname `River Port ^1X^2m^1a^2s`, the Naughty-List briefing (credits Sage and
     Pegazus / SM-Mapping), and both win texts (Axis: "U-boat slips back under the ice"; Allies:
     "V2 lights up the sky like a Christmas star").
   - `entity_edits`: M8 Greyhound becomes **M8 Rudolph** (tank `description`, `tank_build`
     name/track). The AT gun becomes the Grinch's. The tank barrier and HQ entrance tracks say
     "gift-wrapped". The secret documents become the **V2 Naughty List** (flag `message` and the
     TOI). All four V2 hack TOIs become the **V2 Firework Hack**. Radio, U-boat Controls and the
     Balcony MG Nest get festive tracks. I did not touch the `team_WOLF_objective` descriptions
     ("River Spawn" etc.), because the script's `setautospawn` calls depend on them.
   - `script_replace`: 17 `wm_announce` swaps, each found exactly once in the script. They keep
     the new names consistent (Rudolph, Grinch's AT gun, Naughty List, Firework Hack). There is
     also a round-start "Merry Christmas from the River Port" greeting, added after the unique
     "Escort the Tank!" announce.
5. **Harbour tree.** `tree.md3` at scale 0.75 stands at (-2800,-4040,427) on the grass between the
   harbour warehouses, west of the Axis Port Spawn. Wall clearance is 250u, and the nearest spawn
   is 626u away. A present pile is at (-2640,-4130).
6. **Mansion garden.** `tree.md3` at scale 0.75 stands at (-3600,-5550,474) on the fan-cobble
   garden west of the Mansion Spawn, by the round well, with 261u clearance. A snowman is at
   (-3420,-5600) and a present pile at (-3600,-5370).
7. **Church.** `tree.md3` at scale 0.5 stands on the north lawn beside the church steps
   (-1100,-1560,386), with 89u clearance, so the tree's 85u skirt just fits. It is 363u from the
   church spawns, and the church front is the backdrop of the tank-barrier view. Inside, present
   piles sit in the two corners at the altar end, (-1990,-1600) and (-1990,-1930), behind the
   Allied church spawns. I deliberately put no tree in the nave: the spawn grid comes within
   ~100u of the back wall, so any tree would overlap spawn points.
8. **Spawn-exit touches.** A snowman stands north of the Port Spawn (-2080,-3080), a present pile
   in the yard east of it (-1450,-4180), and a snowman and present pile south of the River
   Spawn courtyard (3160,-3700) / (3100,-3580).
9. **Snow.** `auto_snow` covers the map's own `sm_*` textures and the stock ones. The four
   paving textures (`ground_01..04`: cobbles, slabs, sandstone pavers, fan cobbles) are
   `overlay` with a high `crevice_bias`, so the stone pattern still reads under the snow instead
   of going flat white. Marble steps and tiles get a light 0.5 overlay. The terrain
   (`sm_terrain/*`, `grass_foliage`) goes full snow by the default rule, and `sm_roofs/*` get the
   heavy roof rule. `seabed` is skipped (the sky trace passes through water), as is `3_to_sea`,
   which is kept light so the shoreline doesn't look snowed under water. `sm_uboat/` is skipped:
   the sub surfaces from the sea. Carpets, bedlinen, pictures and control panels are skipped.
   Water is non-solid, so the pipeline never touches it.
10. **Atmosphere.** `winter_sky` (there's no sky portal; the map uses a plain `textures/sm/sky`
    box), fog `[0.80,0.84,0.90,14000]`, falling snow (the tracemap ships in the pk3), a cool
    `lightmap_tint`, `festive_coronas` for the map's 19 lamp coronas, `glow` 0.24, `arches` and
    `santa`.

## (b) Would need new pipeline features, ranked

1. **Frozen harbour (ice look, still water).** A `water_tint`/`water_shader` option that swaps the
   map's water shaders (`sm/new_water`, `new_water2`, `water_wave`, `river_foam`, `water_seam`,
   `water_flow`) for a pale blue-white, less-scrolling "slush and ice floe" version. It would
   keep the shaders' contents (`water`, non-solid) so swimming and the U-boat are unchanged.
   Today we can only snow solid surfaces.
2. **Candy-striped V2 / gift-wrapped U-boat.** The V2 (`models/mapobjects/sm/v2.md3`, `v2`
   script_mover `*49`) and the U-boat hull (`uboat_tags.md3` at modelscale 12) are MD3s, so
   `giftwrap` (brush models only) can't reach them. A per-map `remapshader` of their skins to a
   candy-stripe shader (`santa` already has the slot budgeting) would make the "Christmas
   firework" launch a red-and-white rocket.
3. **Rudolph nose.** Add a red corona / glowing sphere attached to the M8's `tag_` (like
   `tank_flash`), or remap the M8 Greyhound skin (`models/mapobjects/m8_greyhound/*`, which ships
   in this pk3) to a festive livery with a red nose light.
4. **Objective descriptions in `.objdata`.** The limbo-menu objective texts
   (`wm_objective_allied_desc`, `wm_mapdescription`) live in `maps/river_port.objdata`. A
   `objdata_replace` key, like `script_replace`, would let them say "Escort the M8 Rudolph" and
   "Steal the V2 Naughty List".
5. **Icicles on eaves.** Many long roof edges (`sm_roofs/round_*`) border the streets. An
   `icicles` generator could find roof-edge brush lines and hang a merged icicle strip under
   them (non-solid, above head height).
6. **Floating "ice floes" and boat snow.** The moored boats (`sm_boat_01..03.md3`, `boat_red`,
   `sm_ship`) are MD3s on script_movers. Snow-capped skin remaps, plus a few flat white ice-floe
   meshes on the river surface (non-solid, client-side), would sell the frozen river.
7. **Lights on the church spire and the U-boat periscope/mast.** These are good candidates for
   `tower_lines`, but `towers.find_towers` looks for round towers. The spire is square and the
   sub's mast is part of a moving brush model.
8. **Wall decoration hit rate.** Only ~16/40 wreaths and ~5/44 garlands find walls. The house
   fronts are long `white1` / `concrete_wall` planes with windows. A "façade mode" that hangs
   wreaths centred between windows (the `window_*` shaders give their positions) would decorate
   the streets far better.
9. **Snowy indoor spawn rooms.** The plain spawn rooms (Port, Mansion, River) have ~167u
   ceilings, too low for a tree. A short "tabletop tree" model (~120u) would fit there.
