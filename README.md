# xmasify

Turns an Enemy Territory map pk3 into a standalone Christmas version (`<map>_xmas`)
without the map's .map source: the compiled BSP, lightmaps, entities and script
are edited directly, and all props / textures are generated procedurally.

    cd tools
    python xmasify.py ../maps/<map>.json [--out <pk3>]

## Config reference (`maps/<map>.json`)

| key | what it does |
|---|---|
| `source_pk3`, `source_map`, `target_map`, `output` | input pk3, BSP name inside it, new map name, output pk3 |
| `lightmap_tint` `[r,g,b]` | multiplies lightmaps, vertex colours, lightgrid (colder winter light) |
| `fog` `[r,g,b,dist]` | distance fog (added to the sky shader) |
| `atmosphere` | worldspawn snowfall string, e.g. `T=SNOW,B=5 10,C=0.5,G=0.3 2,BV=50 50,GV=200 200,W=1 2,D=3000` (needs the map's tracemap) |
| `winter_sky` | replace the sky with a generated overcast winter sky (skipped on skyportal maps) |
| `sky_tint` | tint a map-owned skybox image instead |
| `textures` | rules for the map's *own* textures (`textures/<mapname>/x`): `{"snow":0.45}`, `{"dust":0.1}`, `{"generate":"snow"}`, `{"stock":"textures/snow_sd/..."}`, `"steps":"snow"` |
| `auto_snow` | per-surface snow for stock-texture maps: every up-facing, sky-exposed surface gets a snowy copy of its texture; indoor uses are untouched. Options: `min_up` (0.6), `default_snow` (0.55), `textures`: `{ "<substring>": {"mode":"full"|"overlay"|"skip", "snow":0.8} }` |
| `giftwrap` | one entry or a list of `{"paper": "gift_red", "models": ["*6", ...], "shader": <optional texture or list>}`; wraps those brush models (gates, crates, doors) like presents. Omit `shader` to wrap every visible face. Papers: `gift_red/green/blue/gold/white`, `candy_stripe` |
| `replace_models` | `{classname: md3}` e.g. objective carry item -> `models/mapobjects/xmasify/bauble.md3` |
| `entity_edits` | `[{"match": {"scriptname": "x"}, "set": {"message": "Santa's Gold"}}]` change any entity keys |
| `festive_coronas` | recolour the map's lamp glows red / green / gold / blue |
| `lantern_colors` | `{"model":"bfp/gothl/", "glass":["textures/lights/light_c06_25000"], "regions":[[x0,y0,z0,x1,y1,z1],...], "colors":[[1,0.12,0.08],[0.15,1,0.22]], "glass_radius":24, "corona_radius":64, "glow":2.0}`: lanterns (misc_gamemodels whose path contains `model`, inside `regions`) alternate red / green, neighbours always differing (2-coloured spanning tree). Their glass faces (`glass` shaders within `glass_radius`) get tinted shader copies, nearby coronas take the colour, and `glow` bakes a coloured light at each lamp (0 = off). See `tools/lanterns.py` |
| `frost_foliage`, `frost_amount` | frosted copies of see-through plant textures (default on when `auto_snow` is on) |
| `path_clearance` | how far auto props keep from vehicle routes (path_corner / spline entities), default 260 |
| `santa` | map-only reskins via `remapshader`: Santa helmets, snowball grenades, gift-wrapped health/ammo packs, covert-ops caps. Auto-fits ET's 32-slot shader table |
| `arches` | `{"min_width","max_width","min_height","max_height"}` finds doorways/archways and drapes light swags across each; `"tail"` (default 90, 0 for none) caps the loose ends hanging down the sides |
| `spans` | `[{"from":[x,y,z], "to":[x,y,z], "sag":0.05}]` festoon strings hung across a square or canal between two facades; each end is pulled onto the wall it is near, `sag` is the mid-span droop as a share of the length. Spans that would run into the map are skipped with a warning |
| `string_colors` | `[{"box":[x0,y0,z0,x1,y1,z1], "colors":["light_red","light_green"]}]` arch, outline and span strings centred in a box use only those bulb colours, in turn |
| `tower_lines` | `{"center":[x,y], "rings":[...], "sag":0.08, "clearance":180}` finds round towers and strings a big light line from each to the next wall inward |
| `outline_lights` | `{"regions":[[x0,y0,x1,y1],...], "min_drop":150, "hook_every":96, "sag":12, "min_points":5, "exclude":[[x0,y0,x1,y1],...]}` strings lights along wall / roof top edges inside each region. `exclude` drops any string whose centre falls in one of the boxes, for example short straight runs across pointed wall tips. `shaders` (regex) keeps only edges whose top surface matches, e.g. roofs and not cliff tops |
| `glow` | `{"radius":170, "strength":0.22}` bakes coloured bulb light into the lightmaps |
| `props` | hand-placed: `[{"model","origin":[x,y,z],"angle","scale"}]` (z is dropped to the floor; `"drop": false` keeps it, for things hung on walls or bed ends) |
| `auto_props` | auto-placed along walls near spawns/objectives: `kind, models, radius, height, spacing, count, scale, yaw_offset`, and for wall-hung items `mount_height`, `mount_half_height`. Per-kind rules, each overridable per entry: `require_sky` (default on for `snowman`: the whole footprint must see sky straight up, so they only stand outdoors where it snows), `corners` (default on for `presents`: only in square floor corners with level floor, no stairs or drop nearby and room in front; `corner_open`, default 176, is the free floor needed in front), `spawn_clearance` (default 320 for snowmen, 512 for presents: XY distance kept from every spawn point on the same level, which keeps them out of spawn rooms and their exits) |
| `extra_seeds` | extra floor points `[x,y,z]` the auto placement / arch finder should start from |
| `floor_shaders` | restrict floor props to these surfaces |
| `arena`, `script_replace`, `levelshot` | longname / briefing / win texts, script text swaps, loading screen image (default `levelshots/<target_map>.jpg`, centre-cropped square; every briefing opens with a WinrickLabs greeting) |

### Prop models (`models/mapobjects/xmasify/`)

`tree.md3` (decorated tree with presents, ~400u), `tree_plain.md3`, `presents1-3.md3`,
`snowman.md3`, `candycane.md3` (150u, hook along +X), `wreath.md3` (wall, faces +X),
`lights.md3` (192u wall garland, faces +X), `bauble.md3` (objective ornament),
`stocking.md3` / `stocking_green.md3` (38u, hangs from a loop at the origin, faces +X).

## Engine limits learned the hard way

- Names/paths max 63 chars (models, textures, shaders).
- 32 shader slots for `remapshader` + objective icons.
- Decorative `misc_gamemodel`s are client-side (no entity slots), but every unique model path uses a model slot, so per-map generated meshes are merged per 1024u cell.
- MD3 vertices must stay within +-511 units (merged cells are stored at half size, drawn at modelscale 2).
- Renaming a map must also rename names inside the BSP fog lump, the map script and sound scripts
  (a fog volume pointing at a missing shader turns everything inside it black).
- Remaster maps use 2048x2048 external lightmaps; the glow bake samples them on a ~12u grid.
- Fog lives in the sky shader: the pipeline gives each map its own fogged copy of its sky.

## Building every map

    python tools/batch.py <out_dir> maps/*.json --jobs 4

Per-map design notes from the idea agents are in `ideas/` (including features not built yet).

## Testing

`tools/prep.py <pk3> <dir>` builds an analysis pack (shader usage, entities, camera views).
`tools/shots.py <home> <map> <outdir> <views.json>` starts etl.exe in an isolated homepath,
flies to each view and screenshots it.

## Screenshots for the website, gallery and forum

    python tools/shoot_all.py <home> <pk3_dir> <shots_dir> [target_map...]
    python tools/publish_shots.py <shots_dir> <merged_dir> [--forum <submit_dir>] [target_map...]

Hand-taken shots always win over the automated ones. `tools/import_shots.py <target_map>`
copies the in-game screenshots (game keybind, `Documents/ETLegacy/legacy/screenshots/*/`) into
`shots_override/<target_map>/`; `shots_override/<target_map>/tile.json` picks the three pictures
on the website tile, first one large. `publish_shots.py` then uses the override for that map on
the website (setting its tile picks in the server's `maps.json`), in the forum folder and in
`<merged_dir>` for the gallery. Replaced pictures are moved aside, never deleted.
Hide the HUD for hand-taken shots with `/cg_draw2d 0`.
