# Braundorf Xmas (`etl_braundorf` -> `etl_braundorf_xmas`)

Theme: **Christmas Eve in a Bavarian village**. Snow on the half-timbered (fachwerk) roofs and
the cobbles, a decorated tree by the church and another at the Allied spawn, presents in every
spawn and at the bunker controls (where the end-of-round camera looks). The City Gate and the
Castle Gate are gift-wrapped, and the church bells already ring when the Main Gate blows.

Map facts used (from BSP / entities / script):
- Village streets are `_road*` / `castle_floor/floor_c04c` at z 128-336, x 1280-4064, y -5500..-1760.
  The church street runs along the graveyard wall (`graveyard/gy_wall_03`) at y -3744.
- `city_gate` = `*1` and `castle_gate` = `*34`. Both are `func_explosive` using
  `textures/etl_braundorf/ca_door_c01` (renamed to `etl_braundorf_xmas` before giftwrap runs).
- Rear entrance (`*38`, constructible) uses `door_loper2` + `alpha/fence_c10`. Bunker controls
  (`*42`) use about 15 different shaders, so the current single-shader giftwrap can't do either.
- The terrain shaders (`_grass`, `_rock_top`, `_road`...) are map shaders that vertex-blend two
  textures, and they carry `q3map_foliage`. Snowing them is done by auto_snow, not `textures`,
  because the map has no images of its own under `textures/etl_braundorf/`.
- Sky: `textures/etl_braundorf/vanilla_sky` (farbox `vanilla_sky_frost`). There's no skyportal,
  so `winter_sky` applies.
- The script uses 4 remapshader names (flag_dam, nodraw, german, american), which leaves plenty
  of room for the santa reskins.

## (a) Done in `maps/etl_braundorf_v2.json`

Ranked by visual impact:

1. **Snowy village (auto_snow).** Terrain gets full snow (`_grass*`, `_rock*`, dirt). Fachwerk
   roofs get heavy snow (`fachwerk_dach` 0.85, since the default HEAVY regex misses "dach";
   `roof_*` 0.8 by default). Roads stay "trodden": `_road` 0.6 with crevice bias, borders 0.75,
   `_path` 0.7. Cobbles 0.5, so the stones still read. Light snow (0.35) on outdoor carpets and
   metal plates. Skipped: `_net_rock` (alpha net), `toxic_waste`, `xgrid`, bed linen. `min_up`
   is 0.55 so the steeper roofs catch snow too. Landmine flags survive, because autosnow only
   clears the grass/gravel/roof/wood/metal step flags.
2. **Winter sky + fog + snowfall.** An overcast scrolling sky replaces the pink `vanilla_sky`.
   Fog is set to 15000 so sniper sightlines (2-3k units) stay clear. Snowfall uses the map's
   tracemap.
3. **Cool lightmap tint** `[0.86, 0.94, 1.12]`. This offsets the warm pink compile sun
   (`q3map_sun 0.9 0.8 0.85`).
4. **Gift-wrapped City Gate (`*1`) and Castle Gate (`*34`).** Red paper with a ribbon cross on
   each face. When a gate is blown, the existing `city_gate_debris` appears unchanged.
5. **Hero props at verified floors.** All were checked with `Placer.floor` + `Placer.clear`: sky
   exposure, no overhang, at least 110u from spawn points.
   - Decorated tree, 0.7x, in the Allied spawn forecourt, the open road yard west of the spawn
     (2190, -5330, z 320). It sits on the west side, away from the exit toward the north.
   - Decorated tree, 0.85x, on the churchyard lawn next to the church (980, -3120, z 336).
   - Plain tree, 0.6x, in the dirt backyard east of the cobble plaza (3880, -3760, z 142).
   - Snowmen: against the graveyard wall on the church street (2230, -3795) and in the
     churchyard (1120, -2860).
   - Present piles: Allied forecourt and spawn exit, the south wall of the Factory District
     spawn hall (z 176, outside the spawn cluster), both ends of the Axis bunker spawn, the CP
     spawn, and both sides of the bunker controls hall. The last two are in shot of the
     end-round `end_cam` (1920 912 192 -> 1920 1232).
6. **Auto props.** 7 plain trees, 6 snowmen, 24 present piles, 10 candy canes, 36 wreaths and
   32 light garlands. Extra seeds cover the church street, churchyard, west road, N-S road,
   cobble plaza, backyard, road-loop meadow and the rear-entrance meadow, so the decorations
   reach the village and not just the spawns.
7. **Arches + glow.** Light swags across the many village doorways, with bulb glow baked into
   the lightmaps.
8. **Santa reskins** (helmets, snowball grenades, wrapped packs).
9. **Texts.**
   - Arena: the longname is `ETL Braundorf Xmas`, plus a Christmas Eve briefing and
     Frohe Weihnachten / Merry Christmas win texts.
   - A round-start `wm_announce` is injected after `wm_number_of_objectives`.
   - Gate, Side Door and Side Gate messages say "unwrapped". The Main Gate message mentions the
     bells, which really do ring because the script triggers `bell` and `bell2`.
   - The Factory District becomes "Santa's Workshop (Factory District)". The original name is
     kept in brackets so callouts still work.

## (b) Would need new pipeline features

Ranked by how much each would add for Braundorf:

1. **Frosted foliage and trees.** The biggest remaining "summer" tell.
   - The problem: `q3map_foliage` grass tufts (`models/foliages/foliage01/03/04/06`, 320
     surfaces) and the leafy trees (`branch_leaves_big`, `bark_big`, `etl_plants/ivy`) stay
     green on top of full snow.
   - Implementation: a `foliage` config `{ "<substring>": "frost" | "hide" | "bare" }`.
   - In the BSP shader lump, point every surface that uses those shaders (any surface type,
     including non-lightmapped triangle soups) at a map-namespaced copy such as
     `textures/xs_<hash>/fNN`. Don't override the global shader name, which would leak into
     the original map.
   - The copy keeps the source's alphaFunc / cull stages, but its image is desaturated and
     white-tipped (texgen `overlay_snow` applied to the RGB, alpha untouched).
   - `hide` sets `numIndexes = 0` on the ground tufts. `bare` swaps leaf shaders to a
     `textures/common/nodraw`-style copy so only bark remains.
2. **Icicles and snow drifts.** Village-scale detail, zero gameplay impact.
   - Icicles: find roof eaves, i.e. edges of up-facing `roof`/`dach` surfaces where a downward
     trace just outside the edge falls more than 128u. Hang generated icicle strips there (MD3,
     merged per 1024u cell like the arches).
   - Drifts: along outdoor wall/floor seams (`Placer.wall_spots` + sky check), add low
     (16-24u) wedge meshes. They stay below crouch height and add no collision, so sightlines
     don't change.
3. **Multi-shader giftwrap with bows that vanish on destruction.**
   - Make `giftwrap` a list of `{models, shaders|"*", paper}`. Then the Rear Entrance (`*38`,
     `door_loper2`) can use green paper and the bunker controls' casing (`*42`) can be wrapped
     too.
   - Spawn a bow `misc_gamemodel` with `targetname`/`scriptname` on top of each wrapped model.
   - Inject `setstate <name>_bow invisible` into the matching `death` (and, for constructibles,
     `built final` -> default) script blocks with regex edits like the existing remap injection.
4. **Christkindlmarkt stalls.**
   - A procedural gabled market booth (wood, red/white awning, light string, Glühwein mugs) in
     `props.py`.
   - A placement mode `dead_end` that only accepts spots where three of the four directions hit
     a wall within ~300u, away from the attack lanes. Candidates are the Allied forecourt and the
     cobble-plaza backyard.
   - Non-solid, so it never blocks, but it must stay out of lanes visually.
5. **Bells and sound.**
   - The script already has `bell`/`bell2` movers and `bell_sound`/`bell2_sound` speakers. The
     speakers are defined in the speaker script `sound/maps/etl_braundorf.sps`, which the
     pipeline already copies as `etl_braundorf_xmas.sps`.
   - Add a `sounds` option that edits `.sps` speaker `noise` paths (and `.sounds` entries) to
     point at generated or bundled jingle-bell wavs.
   - Add an optional quiet looping music-box speaker block at the churchyard tree.
6. **Festive coronas and lit windows.**
   - 195 `corona` entities (street lamps, lanterns). An `entity_edit` option could recolour them
     by classname/radius (e.g. warm gold and alternating red/green on the CP balcony) through
     their colour key. It costs no slots.
   - Put candle arches (Schwibbogen MD3) on sills of outward-facing `villwin*` /
     `tobruk_windows_on1` surfaces.
7. **Snowy command map and levelshot.**
   - Post-process `levelshots/etl_braundorf_cc.tga` (and the levelshot): push greens and browns
     toward white, keep roofs and roads readable, and write them under the new name.
   - Config: `commandmap_snow: {strength}`.
8. **Smoking chimneys.**
   - Detect chimney stacks: small vertical brushes poking more than 64u above roof surfaces, as
     seen on the CP-view screenshot.
   - Add `target_smoke` entities there. They cost entity slots, so cap the count (around 6).
9. **Christmas banners.** The script remaps `models/mapobjects/flag/flag_dam` on CP build/destroy.
   An option could swap the remap targets for festive banner shaders (one extra slot each).
10. **Generic `entity_edit` / `script_insert` keys.** Several items above need small, targeted
    entity or script edits (by targetname or block name). A tiny generic layer would let configs
    do that safely instead of using `script_replace` anchors like `wm_number_of_objectives\t6`.
