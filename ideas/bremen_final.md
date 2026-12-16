# Bremen Xmas: ideas

Theme: **Christmas Eve in Bremen.** The Axis have hoarded the town's presents (and the gold) in
the garage by the market. The Allies repair the truck and drive "Santa's delivery" out of town.
The route is marked with present piles, there's a big tree on the market monument, and the main gate
is gift-wrapped.

Config: `maps/bremen_final.json`. Coordinates below were checked with `bsp.trace` / `Placer.floor`
against `bremen_final.bsp`.

## Pipeline caveat for this map

Bremen's own textures live in `textures/bremen/`, not `textures/bremen_final/`. `xmasify.py` only
applies `textures` rules to `textures/<source_map>/` (`n.startswith("textures/%s/" % src)` and
`s.name.startswith("textures/%s/" % dst)`). A `textures` rule for `roof1` etc. would do nothing,
so the config handles every Bremen texture through `auto_snow.textures` overrides. Those
overrides write snowy copies under `textures/xs_<hash>/`, so the original map's textures are not
overridden. See feature request B1.

## (a) Done in the config, ranked

1. **Town-square tree on the market monument.** `tree_plain` at scale 0.9 on top of the
   `bremen/mmain` plinth at (-1168,-124). The plinth top is z=224, x -1256..-1080, y -204..-44.
   The plinth already blocks ground-level views (top 224 > eye ~120), so the tree is all above
   head height and is about 330u from the truck spline. I used `tree_plain` because the gifted
   `tree.md3` would put its present ring (r≈103 at this scale) in mid-air past the plinth edge.
   Instead, two present piles sit at the plinth's foot: (-1168,-262) and (-1020,-110).
2. **Gift-wrapped Main Gate.** `giftwrap` on `*1` (func_explosive `maingate`, the
   `textures/bremen/heavy_door` faces). The announcement now says "unwrapped".
3. **Trail of presents along the truck route.** Ten piles on kerbs next to walls, each 150-310u
   off the spline, so the truck never drives through them:
   - garage stash at (1580,-540) and (1900,-600), in the same garage as the gold crates
   - outside the garage door (2155,-727)
   - then (1890,219), (1212,669) near Barrier #1, (1066,1623), (-124,1771), (-439,1619),
     (-1428,668) near Barrier #2, and (-1804,-469)
   - at the city exit, a snowman (-2630,-445) waves the truck off
   - I skipped the materials crate at (1493,1004) because it is on top of the Barrier #1
     constructible marker.
4. **The story is rewritten for the season.** It changes the arena longname, briefing and both
   win texts. It also swaps 12 `wm_announce` strings, all matched exactly from the script:
   escape, gate "unwrapped", side door, generator "lights are on", Santa's truck repaired /
   accessed / damaged, barriers "Bah, humbug!" / "road is clear for Christmas", and forward
   bunker "mulled wine".
5. **Spawn trees.**
   - Allied first spawn: `tree.md3` at scale 0.8 against the south wall of the courtyard at
     (-1880,-2370), 270u from the nearest spawn point.
   - Forward-flag yard: `tree.md3` at scale 0.65 in the dead-end SW corner at (-3180,1195).
   - I rejected the yard's NW corner. It sits right on the diagonal between the spawn-building
     door (W wall, y 1342-1406) and the north passage (x≈-2990), so it would block that line.
6. **auto_snow tuned for Bremen.**
   - `pave1`/`pave2` (blended terrain streets, normal z≈1.0) become full snow.
   - `floor` (outdoor brick) gets overlay 0.65. `rubble` gets 0.75. `pave3` gets 0.6.
   - Roofs get the stock 0.8 through the HEAVY regex.
   - `vase` (envmap stage), pictures, books, carpet, control panels and tool panels are skipped.
   - `floor_marble` is listed before `floor` so the substring rule doesn't catch it.
   - `min_up` is 0.55 so the rubble slopes (normal z 0.55-0.66) also get snow. Roof normals
     are ≥0.71 anyway.
7. **Atmosphere.**
   - `winter_sky` replaces the orange sunset `textures/bremen/env/sky`. There's no skyportal.
   - Cool lightmap tint [0.88,0.94,1.10] cancels the warm sunset bake.
   - Fog at 16000, kept light so it doesn't hurt long-street sightlines.
   - Snowfall (the map has a tracemap), `santa` (the script uses 2 remaps, leaving 26 slots),
     arches and glow.
8. **auto_props.** I added 10 `extra_seeds` along the route, the monument plaza, the east part
   of the allied courtyard and the axis rear yard. Tree `height` is 240 rather than 280 because
   Bremen has `common/clip` ceilings at z≈320 over courtyards, and taller trees fail
   `Placer.clear`. The meshes poke harmlessly through that invisible clip.

## (b) Would need new pipeline features, ranked

1. **The truck carries presents instead of gold.** This is the single best change for this map.
   The two gold crates are `misc_gamemodel`s, `scriptname gold_full_0/1`, model
   `goldbox_sd/goldbox.md3`. The script mounts them with `attachtotag truck tag_obj1/tag_obj2`.
   - The fix: set their `model` to `models/mapobjects/xmasify/presents2.md3` (or a bigger stacked
     pile). They then ride on the truck through the whole escort.
   - `replace_models` can't do this: it matches by classname and would hit all 75
     misc_gamemodels.
   - Feature: `entity_edits: [{"match": {"scriptname": "gold_full_0"}, "set": {"model": "..."}}]`,
     a few lines in `xmasify.run` next to `replace_models`. It costs no model slot because the
     presents models are already loaded.
   - The same mechanism could rename HUD objective text (`trigger_objective_info` `track` /
     `shortname`, e.g. "the Truck" -> "Santa's Truck") and give the keycard (`team_CTF_redflag`
     `keycard_flag`) a bauble model.
2. **Santa-red truck paint.** The script already does `remapshader blitz_sd_body ->
   textures/bremen/blitz_body`, and that shader maps `textures/bremen/opel_blitz.tga`.
   - Generate a red/white recolour with snow on the cab roof and bonnet, using the up-facing
     texels of the skin or just the top band.
   - Write it as `textures/bremen_final_xmas/blitz_red.jpg` plus a shader, and point the existing
     remap at it via `script_replace`.
   - This uses no extra shader slots. Feature: a generic `generate_textures` entry
     (`{"src": image, "dst": path, "recolor"/"snow": ...}`) plus custom shader text, so that
     `script_replace` can reference it.
3. **`textures` rules for non-mapname folders, and tcMod kept in snowy copies.**
   - Let `textures` rules target any folder the map ships, e.g. `"bremen/roof1"`.
   - Copy the modified image to `textures/<dst>/...` and rename the shader both in the BSP shader
     lump and in the copied shader script. Never overwrite `textures/bremen/*`, because pk3 load
     order would also change the original map.
   - Separately, `autosnow` writes a 2-stage shader with no `tcMod`. Bremen's `floor` (tcmod 2 2),
     `concrete` (3 3), `rubble1` (2 2) and `wall_old` (1 2) therefore tile 2-3x bigger outside
     than inside.
   - Fix: parse `tcMod scale` from the source stage that `diffuse_image` picked and emit it in
     the snowy shader.
4. **Fix the brush-model avoid zone.** `Placer.__init__` avoids `centre + half-diagonal + 160`
   for every brush entity. Bremen's `*33` is a func_explosive of `chat/picture_05` panes
   scattered over x -338..337, y -902..1185. That makes a ~1260u no-prop disc over the town
   centre. Use the distance to each model's surfaces (or its bbox) instead of a sphere around
   its centre. This change would let the auto props reach the middle of the map.
5. **Jingle bells while the truck moves.**
   - Ship a short procedurally generated sleigh-bell loop (`sound/xmasify/sleighbells.wav`).
   - Add a `target_speaker` `truck_bells` (looped, off) and `attachtotag truck tag_wfront` it in
     a new script block, as `truck_engine` already does.
   - Inject `alertentity truck_bells` wherever the script starts and stops the engine's move
     sound.
6. **The generator turns on the Christmas lights.**
   - The keycard capture trigger (announce "The generator has been started") is a natural event.
   - Spawn a few big light lines as *scripted* `misc_gamemodel`s (scriptname, `setstate
     invisible` at spawn). `setstate ... default` them in that trigger, the same way the CP
     models toggle.
   - Alternatively: one `remapshader` from an unlit bulb shader to a lit one (1 slot), so every
     generated garland "switches on" when the gen starts.
7. **Ornaments on the existing lamps.** Bremen has 10 `bel_lamp_2k_gm` street lamps and 30
   `pendant10k` pendants as misc_gamemodels. A `decorate_models` rule
   (`{"model": "light/bel_lamp_2k_gm", "add": "wreath.md3", "offset": [x,y,z]}`) would add a
   bow or wreath to each lamp at its origin plus a rotated offset. This is cheap and reads as
   "the town decorated its streets".
8. **More than one giftwrap group.** `giftwrap` takes a single shader. Making it a list would
   allow `*37` (Side Door, `textures/bremen/door`) in green paper. The breakable window frames
   `*7 *8 *13 *43 *44` (`castle_wood/cwood_c10`) could also take a ribbon.
9. **Snowy command map.** `levelshots/bremen_final_cc.tga` is copied as-is.
   - Whiten the pixels that the tracemap / sky-exposure pass marks as outdoor floor.
   - Tint the truck route with a dotted "sleigh trail".
   - This is pure image work on the renamed `_cc` file.
10. **Icicles and eave snow.** For each sky-exposed `roof1`/`roof2`/`roof_c02` surface, find its
    lowest edge where the outward horizontal is open air. Generate an icicle strip mesh there,
    merged per 1024u cell exactly like the arches. It's purely visual and has no collision.
11. **Snow drifts along wall bases.** At the sky-exposed floor/wall seams from
    `Placer.wall_spots`, emit low (≤12u) wedge meshes. They must stay below step height and be
    non-solid so movement and sightlines are untouched.
12. **Shared sky shader name.** `textures/xmasify/sky_winter` is defined by every xmas pk3 with a
    per-map fogvars. With several xmas maps installed, the first-loaded definition wins. Name it
    `textures/xmasify/sky_winter_<dst>` instead.
