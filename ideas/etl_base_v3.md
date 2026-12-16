# TC Base (ETL v3) -> etl_base_xmas: ideas

Theme: **"Silent Night at the radar base."** It is a night map (`darkness_sky`: dark blue
skybox, moonlight sun 0.68 0.68 0.90). The Axis radar towers are tracking Santa's sleigh.
The Allies have to knock both radars out so he can get through. The night sky stays, it
starts snowing, the mountains turn white, and the baked bulb glow stands out against the
dark lightmaps.

Layout notes (from traces): the outdoor yards are all at z~0. They are the west yard by
the Allied cabinet hut (-2400..-1650, 1050..2300), the gate road (-650..500, 1830..2150),
the north yard by the Axis cabinets (1250..1700, 2300..2900) and the Axis courtyard
(1900..2930, 1860..2340). The Allied spawn is indoors (floor 296, ceiling ~456). The
road south of the west yard is a metal bridge over decorative ravines (floor ~-600).

## (a) Done in `maps/etl_base_v3.json`

1. **Remapshader fix (required).** The map script remaps `textures/etl_base/...`
   (gate/bridge-door status lights, radar/documents wall colours), but the pipeline renames
   every map shader to `textures/etl_base_xmas/...`. Without the
   `"textures/etl_base/" -> "textures/etl_base_xmas/"` script_replace the gate lights and
   yellow radar walls would stop changing. (Other maps whose scripts remapshader their own
   textures probably have the same bug; see b-4.)
2. **Night kept, snow added.** `winter_sky: false`, snowfall `atmosphere` (the map ships a
   tracemap), cold moonlight `lightmap_tint [0.92,0.97,1.10]`, stronger glow
   (`radius 190, strength 0.3`) because the bulbs are the main light source at night.
3. **White mountains.** `auto_snow` overrides: the terrain shaders `_mountain*` and `_rubble`
   go full snow. `_rock*` gets heavy overlay. `_road` gets a lighter overlay so it reads
   as a packed track, and `_road_border` is heavier. The corrugated `mroof_m01a` hut roofs
   get 0.85. The diamond-plate bridge gets a light 0.4. `models/` is skipped. `_grass`
   and `_sand` go full snow by the default regex.
4. **Gift-wrapped tunnel gate.** `giftwrap` on `*104` (`script_mover gate`, 24
   `xlab_wall/xtrim_c07` faces, lightmapped). Each big panel gets one red/gold ribbon
   cross. The see-through `mesh_c02` is untouched, so sightlines don't change.
5. **Hero props.** All positions were checked with `Placer.floor` + `Placer.clear`, are
   sky-exposed corner spots, and are 300u+ from any spawn:
   - Axis courtyard NE corner: big decorated `tree.md3` x0.85 at (2536,2216,0), with candy
     canes on the N and E walls.
   - North yard NW corner by the Axis cabinets: `tree.md3` x0.7 at (1320,2610,0) plus a
     candy cane.
   - South end of the Axis yard: small `tree_plain` x0.6 at (2208,1688,0) with presents.
   - West yard SW corner: snowman + presents at (-2330,1180,0).
   - Allied spawn room corner: tabletop `tree.md3` x0.38 at (-2704,-1452,296), which fits
     under the low ceiling.
6. **Auto props.** Moderate counts for a mid-size map (6 trees, 6 snowmen, 24 presents,
   10 canes, 32 wreaths, 36 garlands). `extra_seeds` cover the yards, the gate road, the
   south radar road and the bridge, so arches and garlands reach beyond the spawns.
   Arch height is capped at 448 because the tunnels are low.
7. **Santa reskins** (`santa: true`). The script uses 8 of the 32 shader slots, so the
   budget is fine.
8. **Texts.** Longname `^1ETL ^7Base ^1X^2m^1a^2s`. The briefing and win texts tell the
   "radars tracking Santa" story. The announcements are swapped: radars "down - Santa
   slips past", the documents become "Santa's Naughty List", the gate is "unwrapped", the
   CP serves "hot cocoa", and the Upper Offices become the "Christmas party".
   `team_CTF_redflag` (documents, only used in the optional Brewdog mode) becomes the
   bauble.

## (b) Would need new pipeline features (ranked)

1. **Fog and sky extras for `skyParms` sky shaders (bug + feature).** `fog` is only appended
   to shader blocks whose name ends in `/skybox`, and `sky_tint` only touches
   `textures/<map>/skybox*` images. Here the sky is `textures/etl_base/darkness_sky` and its
   farbox images live in `textures/darkness_sky/`, so both are currently ignored without
   a warning.
   *Implementation:* in the shader-merge loop, treat any block containing `skyParms`
   (or any BSP shader with `SURF_SKY`) as the sky. Append `fogvars`, and parse the
   `skyParms <farbox>` path to tint `<farbox>_{bk,dn,ft,lf,rt,up}` from the source pk3.
   On a night map, also append a generated **twinkling starfield** cloud stage
   (`skyParms <farbox> 512 -`, a sparse white-dot texture with `blendFunc add`,
   `rgbGen wave noise`) and optionally a faint green **aurora** band with slow `tcMod scroll`.
2. **Frosted foliage and pines.** The map has 153 baked `etl_plants/tempbranch03` pine
   branch surfaces, `leaves_temperate1`, and q3map foliage tufts (`models/foliages/foliage01/03`)
   that will stay summer-green on white ground.
   *Implementation:* like `autosnow.variant`, but copy the original shader block (keep
   `alphaFunc`, `cull none`, `deformVertexes`) under a new name. Swap its diffuse `map` for
   a frosted copy with the alpha kept and the RGB pushed toward white on upward-facing
   texels (use the vertex normals of the baked surfaces, or just a top-weighted blend
   from the image's V coordinate). Then repoint the BSP surface shader index. These are
   world surfaces, so there's no entity or model cost.
3. **Multi-shader / per-model reskin (generalised `giftwrap`).** The Upper Offices crate
   blockade (`*77`, which is visible by default) uses 5 box shaders, and so does the CP
   corridor crate stack (`*73`). Today only one shader can be wrapped.
   *Implementation:* `giftwrap: [{"models":[...], "shaders":"*"|[...], "paper": ...}]`, with
   each crate face getting its own 0..1 UVs as now. Pick the paper per brush (cluster
   faces by brush bounds) so a stack becomes mixed red/green/gold gifts. The same hook can
   assign an **emissive candy/bulb shader** to the rotating radar antennas (`*1`, `*2`,
   `func_rotating`, `battery_wall/metal_trim1`). Because the surfaces belong to the
   entity, the lights turn with the dish. Lit "Santa-tracking" radars are the visual
   centrepiece.
4. **Auto-detect script remaps of the map's own shaders.** Warn, or auto-apply, when the
   source script contains `remapshader textures/<src>/...` (or `setshader`/custom
   objective images with `<src>` paths), since the shader rename breaks them silently.
   *Implementation:* in `run()`, regex the script for `textures/<src>/` and rewrite it to
   `textures/<dst>/`, like the entity values already are.
5. **Santa sleigh fly-over on radar death.** Add a tiny new BSP model: append a
   `models` lump entry with one nodraw/origin brush, plus brushes and brushsides. Spawn
   it as a `script_mover` with `model2 models/mapobjects/xmasify/sleigh.md3`, and add 3-4
   `path_corner_2` entities high over the yards. Inject script hooks: in `north_radar`
   / `south_radar` `death`, `trigger sleigh fly`. The sleigh does `followspline`/`gotomarker`
   across the sky, then `setstate invisible`. It's purely cosmetic and costs 1 entity
   plus 1 model slot.
6. **Lit stars on the radar masts and transmitter.** A standalone `star.md3` (the tree's
   star mesh + glow sprite + one bulb for baking). Place it with `"drop": false` on top of
   the radar towers (~(96,2492,1000) and (480,356,1000)). To hide it when the radar
   blows, the prop needs a `scriptname`. Then append `setstate <star> invisible` to the
   radar `death` blocks via generated script, instead of a client-only gamemodel.
7. **Jingle bells instead of the alarm.** The 8 `target_speaker sound_alarm` entities
   play `sound/world/alarm_03.wav` when a radar dies.
   *Implementation:* synthesise a short sleigh-bell jingle WAV and add it under
   `sound/xmasify/`. Repoint the speakers' `noise` key (an entity edit), and optionally
   `sound/scripts/etl_base.sounds` entries. Don't overwrite the stock path.
8. **Frosted, warm-glowing hut windows.** `miltary_wall/window_m03` and
   `windows/dam_window1` (huts, gate building) could get a frost-edged copy with an
   additive warm-orange stage. That sells "cosy inside, cold outside" at night. It's a
   per-surface shader swap for sky-exposed outward faces, the same pattern as auto_snow.
9. **Icicles on roof edges.** Find the boundary edges of sky-exposed `mroof_m01a` / roof
   surfaces that have a drop below them. Generate non-solid icicle strips (small tapered
   cones with an `alphaFunc`/additive sparkle) and merge them per 1024u cell like
   arches/towers.
10. **Snowy command map.** Re-render `levelshots/etl_base_xmas_cc.tga` by whitening the
    texels whose top-down trace hits a snowed surface (`auto_snow` already knows which).
    Optionally add a santa-hat overlay to the `gfx/limbo/etl_base_xmas/cm_*.tga` objective
    icons.
11. **Generated levelshot.** There's no `levelshot` for this map. Once the user has
    screenshots, crop one of the Axis courtyard tree at night.
