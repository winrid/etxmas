# ETL Adlernest (v4): Christmas ideas

Theme: **"Silent Night at the Eagle's Nest."** The map's own lore is a *midnight* raid on an Axis
mountain base in southern Germany, so we keep the moonlit night sky and make it Christmas Eve
midnight in the snowbound Bavarian Alps. The secret documents become **Santa's Naughty List**,
which the Allies have to radio to the North Pole from the transmitter. Every door the Allies
open on the way in is a present: the phase doors, the Door Controls console, the main blast
doors and the swing doors are all gift-wrapped.

Map facts used (from `entities.txt`, BSP traces and a flood-fill floor map):

| area | where | floor z | notes |
|---|---|---|---|
| Main hall / basement (Door Controls) | x -560..1100, y -2380..-960 | -360 (west platform -320) | ceiling about 350-390; Door Controls `*46` at (432,-1160); phase doors `*70`/`*71`; catwalks above are the `girders` func_static `*78` |
| Documents room | x -880..-448, y 440..1120 | 64 | table with docs at (-676,478,96); ceiling about 196 |
| Transmitter room | x -620..-130, y -3570..-2690 | -160 | cap trigger `*1` on the west wall |
| CP spawn room (above transmitter) | x -770..0, y -2950..-2430 | 80 | CP built at (-421,-2064,64) |
| Axis spawn | x -2000..-1170, y -730..-30 | 48 | ceiling 216; floor is caulk under patches |
| Allied tank-spawn garage (cave) | x 2540..3816, y -1400..-640 | -120 | curved rock ceiling 260-300 |
| Tank yard (outdoors) | x 1050..3000, y -3500..-1400 | -120 rim, -320 pit | Churchill at (2800,-2320); main blast doors `*59`/`*75` on the west side |

## (a) Done in `maps/etl_adlernest_v4.json`

1. **Moonlit night kept, plus a blue night haze.** `winter_sky` is off: an overcast daytime
   sky over midnight lightmaps would look wrong, and the map's own sky has the full moon
   sunshader. `fog` `[0.20,0.23,0.30,9000]` goes onto a per-map copy of the map's sky through
   `fog_existing_sky`. `lightmap_tint` `[0.92,0.97,1.10]` makes the light colder. Snowfall
   `atmosphere` covers the outdoor yard, road and canyon; the map ships a tracemap, so no snow
   falls indoors.
2. **The Naughty List storyline.** `entity_edits` rename the documents (`message`, so the
   popups read "...stole Santa's Naughty List"), the docs objective (`track`/`shortname`
   "Naughty List"), the transmitter ("North Pole Radio") and the Door Controls ("the gift-wrapped
   Door Controls"). The arena longname, briefing and win texts use the same story. Spawn
   descriptions are left alone on purpose: the script calls `setautospawn "CP Spawn"`.
3. **Script announcements** (exact strings from `etl_adlernest.script`, CRLF file):
   - transmitted: "Ho ho ho! The Allies radioed Santa's Naughty List to the North Pole!"
   - CP built / destroyed: "the elves charge faster" / "coal for the Allies"
   - door controls: "unwrapped - the doors are opening!!"
   - blast door: "keep the cold out" / "let it snow"
   - a "Merry Christmas from the Eagle's Nest!" banner, injected right after the opening tank
     shot (`trigger tank_turret shoot_wall` is unique in the script).
4. **Gift-wrapped objectives** (`giftwrap` list):
   - phase doors `*70`/`*71`: `mdoor_c03` panels in red.
   - Door Controls console `*46`: the slanted `tug_side` tops and the `xmetal_c03` sides in
     green. The actual control panels (`xpanel_*`) stay visible, and the debris model `*68`
     shown after the blast stays unwrapped.
   - main blast doors `*59`/`*75`: their big `door_loper2` faces in gold.
   - the five swing doors (`*11`, `*64`-`*67`): `door_m01asml` in blue.
5. **Hero trees at verified floor spots.** Each was checked for floor, ceiling and clear
   radius with the pipeline's own `Placer`.
   - Main hall: `tree.md3` x0.72 at (-430,-1720,-320). It stands on the raised west platform
     against the low west wall, with a long view across the hall. It is 200u south of the
     ladder at about (-500,-1500). Its top (290u) stays under the 348u ceiling, and the girder
     at x -504 is clear of the cone.
   - Documents room: a small tree x0.4 in the corner next to the docs table, presents on both
     sides of the table, and two wreaths plus a garland on the wall above the List.
   - Axis spawn: tree x0.47 against the north wall, away from the spawn grid, with presents
     and two garlands.
   - Allied garage: tree x0.55 in the back-left corner, a snowman back-right, wreaths on the
     back wall.
   - Tank yard: a big tree x0.85 in the far south-east corner (behind the tank, off every
     route), with snowmen at the garage exit and next to the Churchill.
   - Transmitter room and CP spawn: presents, a snowman, a garland and wreaths.
6. **Festive coronas.** All 155 lamp-glow coronas cycle red, green, gold and blue. In an indoor
   bunker map this is the cheapest big change.
7. **Snow tuning** (`auto_snow.textures`):
   - Terrain: `_grass` gets full snow. `_mountain` (0.85), `_road` (0.7) and `_rock` (0.75)
     get overlay snow, so the alpine slopes keep their rock texture.
   - Concrete: `concrete_c07bcmp*` would match "sand" and turn plain white, so it gets overlay
     0.65 instead.
   - Light snow on diamond plates and girders; heavy snow on crate tops.
   - Skipped: control panels, `xlab_props`, the meter, bed linen.
8. Also on: `santa` reskins (the script uses 11 of the 32 remap slots), arch light swags across
   doorways, bulb glow baking, and `auto_props` with modest counts plus extra seeds (hall, yard,
   north road, pit, transmitter, docs room, Axis lower area).

Things to check in the screenshots:
- The docs-room wall is caulk at y=440. If a patch surface sits a few units in front of it,
  the wreaths and garland would be hidden; move them to y≈452.
- The Allied garage tree may touch the workbench props on the left wall.
- The main-hall tree is visual cover only (props have no collision). If players complain
  that it hides people, scale it down to 0.6.

## (b) Would need new pipeline features (ranked)

1. **Christmas-coloured bunker lamp fixtures.** The map is mostly lit by compiled light models:
   `etl_lights/dt_bulkhead` (420 surfaces), `dt_light` (190), `dt_light_grill` (198),
   `lights/light_xlight_2500` and `etl_lights/lights_neutral`. The coronas are recoloured now,
   but the fixtures themselves still glow white.
   *How:* for each lamp shader, write three or four per-map copies (`textures/xs_<h>/lamp_r|g|y|b`)
   whose glow stage gets `rgbGen const ( r g b )`. Add them to the shader lump. Point each lamp
   surface at one colour, chosen by a hash of its centroid, so one fixture is one colour. Then
   feed the surface centroids to `bake.bake` as coloured bulbs so walls pick up the tint. This
   needs no remap slots, because the BSP shader names change directly.
   *Catch:* `lights_neutral` is remapped by the script for the blast-door alarm (green/red).
   Leave that one alone, or `script_replace` its remap targets to per-map red/green copies;
   that reuses the same slots.
2. **Whitewashed winter Churchill through the existing remap pair.** The script remaps
   `tanks_sd/churchill_flat` to `etl_tanks/churchill_temp` at spawn and back when the
   documents are captured. Generate a whitewash camo (snow-white with grey-green showing
   through and frosted tracks) and `script_replace` the remap *targets* to it. That costs no
   new remap slots.
   *Needs:* an `extra_shaders` / `extra_images` config key, so a config can ship generated
   textures plus shader text, or a built-in `"whitewash": {"from": <shader>}` texgen rule.
   A wreath prop on the hull front would finish it (needs a hand-placed, non-dropped prop on
   the model, which `props` with `drop:false` already supports).
3. **Placement traces that include static brush entities.** All of Adlernest's catwalks and
   upper walkways are the `girders` func_static `*78` (80 `awf/floor_m4` floor surfaces).
   `bsp.trace` only uses the world model, so `Placer.floor` drops props *through* the
   catwalks to the floor below, and arches and garlands never see the catwalk railings.
   *How:* in `_build_trace`, also include brushes of `func_static` models that the script
   never hides. Read `setstate <name> invisible` from the script; `side_wall`,
   `door_controls_debris` and `spawn_*_dest` toggle, `girders` and `world_clip` do not. Skip
   clip-only models. Then props, garlands and arches work on the upper complex too.
4. **`objdata_replace`.** The limbo objective texts (`maps/etl_adlernest.objdata`:
   `wm_objective_*_desc`, `wm_mapdescription`) still say "documents" and "midnight attack". The
   same exact-string replacement as `script_replace` on the copied `.objdata` would finish the
   Naughty List story ("Steal Santa's Naughty List", "Radio the List to the North Pole").
5. **Naughty-List scroll prop.** Generate a rolled parchment scroll md3 (two lathed rollers and
   a curled quad strip with ruled "names" texture, tied with a red ribbon, about 30u long) and
   point `replace_models: {"team_CTF_redflag": ...}` at it. It fits the 72u gap between the
   docs table and the ceiling. This is better than the bauble for this map, because the story
   is a list, not an ornament.
6. **Frosted windows.** The breakable panes around the docs and upper complex (`sfx/tramglass2`,
   60 surfaces, func_explosives `*2`-`*6`, `*14`, `*47`-`*51`) could use a per-map copy of the
   glass shader with an extra blend stage of a corner-frost vignette. The texture coordinates
   are planar per face, so a `tcGen`-free clamp map works. Swap only those surfaces in the BSP.
   No collision or visibility change.
7. **Snow on alpha foliage.** The yard trees are compiled `etl_plants/tree_vil1` (28 surfaces,
   alpha-tested), so autosnow skips them. Add an autosnow mode that keeps `alphaFunc` and the
   alpha channel while whitening texels by up-facing normals. Or simply swap the leaf shader to
   a frosted copy for the leaves only. Snowy oaks in the yard would sell the scene.
8. **Icicles on outdoor overhangs.** Find sky-exposed brush top edges that drop more than 64u
   on the open side: the garage cave mouth, the yard rim walls, the bunker roof edges over the
   blast doors. Hang procedural icicle strips merged per 1024u cell, the same way as arches.
   These are render-only meshes, so gameplay is untouched.
9. **Sleigh bells at round start.** Ship a procedurally synthesised sleigh-bell / jingle WAV
   (`sound/xmasify/bells.wav`, generated in numpy, no licensing issue) and inject
   `playsound sound/xmasify/bells.wav volume 200` next to the greeting banner through
   `script_replace`. *Needs:* `extra_files`, or a built-in sound generator in `props.build`.
10. **Snowy command map and levelshot.** `levelshots/etl_adlernest_cc.tga` is in the pk3. Use
    the sky-exposure probe that autosnow already computes to paint the outdoor areas white,
    and drop small tree and present icons at the hero-prop positions. Give the levelshot a
    snowfall overlay.
11. **Render-only snow drifts.** Generate wedge meshes against sky-exposed wall bases (yard rim,
    road strip at x 1050-1450, canyon ledges), merged per cell. They have no brushes, so
    routes, sightlines at chest height and collision stay as they were.
12. **Hand-prop sanity check.** A pre-build lint that warns when a `props` footprint overlaps a
    spawn point, an objective trigger, a ladder (`common/ladder` brushes; this map has one
    next to the main-hall platform) or a doorway found by the arch finder. Hand placements
    could then be verified without screenshots.
