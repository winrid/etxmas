# Adlernest (original, `adlernest`): Christmas ideas

Theme: **"Silent Night at the Eagle's Nest"**, the same story as the ETL remaster
(`etl_adlernest_v4`). The map's own lore is a *midnight* attack on an Axis mountain base in
southern Germany, so it becomes Christmas Eve at midnight. The secret documents are **Santa's
Naughty List**, which the Allies radio to the North Pole from the transmitter. Every door the
Allies open on the way in is gift-wrapped.

This is a different BSP from the remaster: other layout, other brush-model numbers, other
textures (`dersaidin/*`, `egypt_floor_sd/afloor_m02`) and a different script. Nothing below was
copied from the v4 config. Every position was checked with traces against `adlernest.bsp`
(floor, ceiling, wall clearance at 16/80/150u, distance to spawns and objectives). Every
`script_replace` key occurs exactly once in `adlernest.script`.

| area | where | floor z | ceiling above floor | notes |
|---|---|---|---|---|
| Axis spawn | x -2000..-960, y -740..-30 | 48 | 160-213 | spawns at x -1916..-1752 |
| Allied tank spawn garage | x 2540..3816, y -1540..-650 | -120 | 180 | dirt floor `ter_grasspath_nomines`, opens south into the yard |
| Tank yard (outdoors) | x 1176..3824, y -3490..-1540 | -120 (pit -320) | open | Churchill (2800,-2320); bunker roof edge at x≈1176, z 272 |
| Basement hall (Door Controls) | x -512..1100, y -2424..-960 | -360 (west platform -320) | 397 | Door Controls `*14` at (424,-1160); phase doors `*18`/`*19` |
| CP spawn room | x -768..-4, y -2972..-2106 | 80 | 180 | CP built at (-421,-2064,64) |
| Transmitter room | x -568..-100, y -3568..-2753 | -160 | 196 | cap trigger `*3`, opens east to the blast-door corridor |
| Documents room | x -888..-464, y 446..1124 | 64 | 196 | docs on the table at (-676,478,112) |
| Supply hut | around (1850,1000) | -112 | 180 | health/ammo cabinets |

## (a) Done in `maps/adlernest.json`

1. **Midnight instead of afternoon.** The original sky is a daytime cloud sky (`goldrush_clouds`)
   with 8 sun lights, which doesn't fit "midnight". `night` (darken 0.55, blue tint, night sky,
   dark blue fog at 14000) makes it a moonlit night. 0.55 is on the bright side of the other
   night maps (0.3-0.6) because this map is mostly indoor corridors and players need to see.
   Bulb glow gets the night boost. The map ships a tracemap, so the snowfall `atmosphere` stays
   outdoors.
2. **The Naughty List storyline.** `entity_edits` rename:
   - the documents `message`, so the popups read "...stole Santa's Naughty List";
   - the docs objective (`track` "Santa's Naughty List", `shortname` "Naughty List");
   - both transmitter objective triggers ("the North Pole Transmitter" / "North Pole Radio");
   - the Door Controls `doorcontrols_toi` ("the gift-wrapped Door Controls").

   The arena longname, briefing and win texts tell the same story and credit Dersaidin. Spawn
   descriptions are left alone on purpose: the script calls `setautospawn "CP Spawn"`.
3. **Script announcements** (exact strings from `adlernest.script`, CRLF file):
   - a "Merry Christmas from the Eagle's Nest!" banner, injected after `trigger tank_turret
     facewall` in `game_manager` spawn (the moment the tank blows the side wall);
   - transmitted: "Ho ho ho! The Allies radioed Santa's Naughty List to the North Pole!";
   - CP built / destroyed / spawn active: elves, coal and a warm fire;
   - Door Controls: "unwrapped - the doors are opening!!";
   - blast door opening / closing: "let it snow" / "keep the cold out".
4. **Gift-wrapped objectives** (only the named shaders, so control panels stay readable):
   - phase doors `*18`/`*19`: `mdoor_huge` in red;
   - Door Controls `*14`: the `metal_c07a` casing and `panelside_d01` in green. The
     `door1_cpl`/`door2_cpl` panel faces stay visible;
   - main blast doors `*20`/`*21`: `mdoor_m02` in gold;
   - the swing doors `*8`, `*44`, `*56`, `*57`, `*60`: `door_m01asml(_axis)` in blue.
5. **Hand-placed props, all trace-checked** (tree radius ≈152·scale, height ≈400·scale):
   - Basement hall: hero tree x0.7 in the SW corner at (-360,-2290,-360). It is 134u clear of
     the walls, 280u tall under a 397u ceiling, and ~290u from the `axis_td_base` door. A snowman
     sits in the SE corner and presents in the NE corner, both well away from the Door Controls.
   - Axis spawn: tree x0.45 plus presents at the east end (-1190,-170). It is ~570u from the
     spawn grid, and 180u tall under a 213u ceiling.
   - Allied garage: tree x0.4 in the back NE corner (3690,-770), with presents and a snowman
     along the back wall, at least 345u from the spawns.
   - CP spawn: presents at the west wall and a snowman at the east wall. No tree, because the
     ceiling is 180u and the room is busy.
   - Documents room: a small tree x0.34 in the NE corner, and presents by the west wall. Both
     are clear of the table.
   - Transmitter room: tree x0.36 in the south corner and presents beside the cap trigger.
   - Tank yard: big tree x0.75 in the far east (3600,-2600), off the garage → side wall / blast
     door routes. A snowman stands against the south wall.
   - Supply hut: presents next to the cabinets.
6. **Outdoor lights.**
   - `trunk_lights` spiral the 8 compiled `trunk_temperate` trunks in the yard.
   - `path_lights` follow `dersaidin/ter_grasspath`, the yard path. The `$` excludes the indoor
     garage floor `ter_grasspath_nomines`.
   - `outline_lights` cover two tight regions: the bunker roof edge over the yard (x≈1176, a
     ~400u drop) and the garage mouth lintel.
7. **Snow tuning.** Rules are matched in order, first match wins, so `ter_grasspath` comes before
   `ter_grass`.
   - `ter_grass` gets full snow; `ter_grasspath` gets overlay 0.65.
   - Cliffs and rocks get heavy overlay. The roof concrete (`concrete_c07bcmp`) and exposed
     `afloor_m02` get crevice-biased overlay.
   - Crates get heavy snow; diamond plates and girders get light snow.
   - Skipped: signs, banners, glass, panels, the existing `snow_sd` tracks.
8. Also on:
   - `santa` reskins: the script uses no `remapshader`, so all slots are free;
   - `festive_coronas`, `arches` and `glow`;
   - `auto_props` with modest counts and extra seeds in every room listed above, plus the
     north field.

Things to check in screenshots:
- **Darkness.** If the basement or corridors are too dark for comfortable play, raise
  `night.darken` to 0.65.
- **Outline regions.** They were picked from height samples, not screenshots. If the roof-edge
  string over the yard doubles up or floats, narrow `[1120,-3450,1230,-900]`.
- **Docs-room tree.** It is only 1u inside the wall clearance at x0.34; drop it to 0.3 if it
  clips.
- **Path lights.** `ter_grasspath` also runs along the south yard where the snowman stands
  (2450,-3420). Check the posts don't crowd it.

## (b) Would need new pipeline features (ranked)

1. **`objdata_replace`.** `adlernest.objdata` still says "Steal the documents", "Transmit the
   documents" and "midnight attack ... Top secret documents". It even has "Dynamight". An
   exact-string swap on the copied objdata would finish the Naughty List story in the limbo menu.
2. **Christmas-coloured lamp fixtures.** The map is lit by `pendant10k` (74 misc_gamemodels),
   `xlight_fg2_oasis` and `cagelighta5k`. These are client-side models, so the fixtures could be
   swapped for per-map coloured copies (red/green/gold/blue by hash), with matching glow bulbs
   baked at their origins.
3. **Whitewashed Churchill.** The yard tank is a `misc_gamemodel` (`churchhill.md3` + turret).
   With an `extra_shaders`/whitewash texgen, a map-only remap of `tanks_sd/churchill*` to a
   snow camo would cost 1-2 remap slots, and this script uses none. A wreath on the hull front
   would finish it.
4. **Naughty-List scroll** to replace `secretdocs.md3` (`replace_models` on `team_CTF_redflag`).
   It fits the 84u between the docs table and the 196u ceiling.
5. **Frosted windows** on the breakable `tramglass2` panes (docs room `*15`/`*16`/`*40`,
   upper-complex `*4`/`*6`/`*75`, cell windows `*23`-`*27`).
6. **Snow on the alpha leaves** (`leaves_temperate1`, 23 surfaces) and on the five
   `mediumtrunk` gamemodel trees in the north field.
7. **Icicles** along the bunker roof edge over the yard (x≈1176, z 272), the same line the
   outline lights follow.
8. **Sleigh bells** with the greeting banner (`playsound` via `script_replace`, needs
   `extra_files`).
9. **Snowy command map** (`gfx/limbo/cm_adlernest_*`, `levelshots/adlernest_cc.tga`).
