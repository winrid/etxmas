# Supply Depot Xmas (`etl_supply` -> `etl_supply_xmas`): ideas

Theme: **"The Golden Present."** It is Christmas Eve. The Axis have wrapped their gold
shipment as one giant present and parked it under the crane in a snowed-in depot. The
Allies drive the truck in, hoist the present onto it and get away before morning.

Layout notes from the BSP:
- Allied start: barn at (-2176,-111,0), ceiling 168.
- Truck route (spline `truckpath*`, 116 points): north up the west valley (x=-2272), east
  through the forward bunker (y=2368), south via x=1184 through the Depot Gate (704,-328),
  round the depot ring road to the crane (288,-1760), then out east along y=1376 to the CP
  yard (~2600,1376).
- Axis depot spawn: underground at z=-160.
- Forward bunker spawn: upstairs at z=239.
- CP hut: (2432,924,224).

## (a) Done in `maps/etl_supply_v14.json`

Ranked by how much they add:

1. **The gold crate becomes a present.** `giftwrap` on `textures/props/sho_box_c03`, models
   `*36` (`gold_crate`, hangs from the crane) and `*39` (`truck_crate`, the copy shown on the
   truck once it is loaded). The four long faces get red paper with a gold ribbon. The end caps
   (`sho_box_c02`) and the stencil decals stay as they are. The whole objective now reads as
   "steal the present".
2. **Ploughed road, snowy fields, and mine readability kept.** `auto_snow` turns `_grass`,
   `_rock` and the boulders (`rock_autoclip`) into full snow. `_road`, `_road_border` and
   `_sand` are skipped on purpose:
   - Only `_grass` has `surfaceparm landmine`.
   - v13 of the remaster redesigned the road edges so you can see where mines go.
   - Keeping the road and its border brown keeps that rule: **white ground = mineable**.
   - It also looks like a cleared truck road through the snow.

   Other overrides:
   - Crate tops get heavier snow (0.75).
   - Metal walkway grating and girders get light snow (0.4 and 0.35), so they don't look
     like solid slabs.
   - The landmine bit is kept on the snowed copies; `autosnow` only clears the footstep bits.
3. **Hero trees at verified floor points.** Each one passed `Placer.clear`, is at least 235u
   from the truck spline, and is in a corner rather than a firing lane:
   - Big decorated tree (scale 1.0) in the dead-end grass pocket east of the Allied barn,
     (-1760,330,0). You see it on leaving spawn, and it is 543u from the road.
   - Decorated tree (scale 0.9) in the NE inner corner of the depot compound,
     (1484,-672,0). This is the tree the Axis "keep the present under".
   - Plain tree (scale 0.7) against the obstacle at the edge of the CP yard,
     (2134,1108,192). It is 268u from the escape road.
4. **Presents in every spawn,** tucked against walls, out of doorways and off spawn points:
   - Allied barn: (-2352,129,0) and (-2032,289,0).
   - Axis bunker: under the stairs at (728,-1608,-160), and (824,-1688,-160).
   - Forward bunker corridor ends: (-284,2064,239) and (-284,2672,239).
5. **Two snowmen:**
   - Next to the Allied tree in the valley, (-1900,600,0).
   - In the CP yard, "watching the getaway", (1990,580,192).
6. **Story text.**
   - The arena longname, briefing and both win texts are rewritten for the Golden Present
     story, with the original credits kept.
   - 10 `wm_announce` swaps, all checked to occur exactly once in the script. Objective
     names stay recognisable and only get festive endings ("the elves are on strike!",
     "someone is on the naughty list!", "^1Ho ho ho! ^7The Allies have escaped with the
     ^3Golden Present^7!").
7. **Atmosphere:**
   - `winter_sky`: the sky is the stock `wurzburg_env` plus a mask, and there is no skyportal.
   - Snowfall: the map has a tracemap.
   - A cool `lightmap_tint` of [0.91,0.97,1.10]. It is kept mild because the bunkers are
     already dark.
   - Light fog at 18000u, so sightlines in the 6.5k-wide map stay intact.
8. **Auto props**, toned down for this map:
   - Only 4 small auto trees (scale 0.6, spacing 1600). The placer does not know about the
     truck spline, and a 110u-radius tree 118u off a depot wall can reach onto the ring road.
   - Presents, candy canes, wreaths and garlands use the usual counts.
   - 5 `extra_seeds` (Allied valley, CP yard, the depot NE and NW corners, the first valley
     bend) spread decorations beyond the spawn and objective clusters.
9. Santa reskins and arch lights as usual. The map script already uses about 9 remapshader
   slots, plus custom objective icons. `santa` fits itself into the rest.

## (b) Would need new pipeline features

Ranked by value for this map and others like it:

1. **Fix `auto_snow` for the map's own renamed shaders (bug, small).**
   - `ShaderLibrary.diffuse_image()` is called with the *renamed* name
     (`textures/etl_supply_xmas/_road`). The library only knows the source names, so it gets
     no image and every map-owned terrain shader can only be `full` or `skip`. Checked:
     `textures/etl_supply/_road` resolves to `temperate_sd/dirt3`; the renamed name resolves
     to nothing.
   - Fix: in `autosnow.apply`, map `dst` back to `src` before the lookup (pass `src` in, or
     have the library try `name.replace(dst, src)`).
   - Then `_road` could get a light dusting with wheel ruts (`snow: 0.25`) and `_road_border`
     a snow bank (`0.7`), and they would still look different from mineable grass.
2. **`avoid_paths`: keep props off train/truck splines.**
   - Read every `info_train_spline_main` / `path_corner` chain (follow `target`). Add each
     segment to `Placer.avoid` as a capsule whose radius is the half-width of the mover's
     bmodel (`*3` truck: ±58u) plus a margin.
   - This would let the auto trees run at full count on escort maps (Supply, Goldrush, Fueldump).
3. **Several `giftwrap` entries, each with its own paper.**
   - Change `giftwrap` to a list of `{shader, paper, models}`.
   - Here: wrap the Depot Gate `*15` and Forward Bunker Gate `*20` (`textures/etl_supply/mdoor_c03`,
     renamed) in green paper and the gold present in gold paper.
   - Each extra paper is one more lightmapped shader. No remap slots are used, because it is
     a BSP shader-index swap.
   - Also: an option to drop the decal surfaces (`etl_decals/*`) on wrapped models by setting
     those surfaces to `numIndexes=0`, so "S_DANGER" isn't printed over the wrapping paper.
4. **Frosted foliage.**
   - The remaster's grass tufts (`models/foliages/foliage01/03`, 400+ surfaces generated by
     `q3map_foliage`), the tree leaves (`branch_leaves_big`) and the ivy stay summer-green
     sticking out of the snow.
   - Add a `frost` rule for any shader the map pk3 ships, not only `textures/<map>/`. Rewrite
     its diffuse image with a white tip gradient (alpha kept for alphaFunc), or for grass
     tufts simply hide the up-facing foliage surfaces (`numIndexes=0`) on full-snow ground.
   - The shaders are already copied from the pk3, so this is image processing plus a renamed
     copy of the shader.
5. **Truck as Santa's sleigh truck.**
   - The truck body is `*3` (a brush model) plus the wheel `misc_gamemodel`s `truck_wfront` /
     `truck_wback`.
   - Snow on the cab roof: a `bmodel_snow` option that runs the autosnow re-texturing on the
     up-facing surfaces of chosen brush models. The surfaces are lightmapped, and it is a
     shader-index swap.
   - Fairy lights on the truck. They can't be a `misc_gamemodel`, because those are
     client-side and don't move with the mover. There are two ways:
     - **Simple:** a new lightmapped shader on the side faces of `*3`, with an additive
       bulb-row stage using `rgbGen wave` to twinkle.
     - **Proper:** inject a `script_mover` (`model2` = a light-string MD3, `truck_lights`).
       Then `script_replace` each `followspline`/`setposition` call in the `truck` script
       block so the same call is also sent to `truck_lights`. This needs entity injection
       for movers, and a regex-based script patch rather than exact strings.
6. **Red-nosed truck lights / twinkling beacons via script.**
   - The script already remaps `lights_neutral` -> `lights_red` / `lights_green` for crane
     state.
   - A script-friendly twinkle: add a new shader `textures/xmasify/twinkle` (`rgbGen wave
     noise`) and append a `remapshader textures/etl_lights/lights_neutral
     textures/xmasify/twinkle` to `crane_control`'s built state. It needs one free remap slot,
     so it has to be counted in the santa budget.
7. **Christmas music when the present is loaded.**
   - Add a `target_speaker` (no-PVS / global) entity and a short generated jingle `.wav` in
     `sound/xmasify/`.
   - `script_replace` the `wm_announce` of the gold load to also `alertentity` the speaker.
     Needs: the entity injector (entities already writable) plus a `sounds` config key.
8. **Snow piles on wall tops and window sills.**
   - Narrow up-facing brush tops under 32u wide are skipped today by `min_up` probes (center
     is often under an overhang). A thin generated "snow cap" mesh extruded along exposed
     wall-top edges, merged per 1024 cell like the arches, would make the depot walls and
     the bunker parapets read as wintery from a distance.
9. **Icicles on the barn and depot roof eaves.**
   - Find sky-exposed, down-facing roof edge segments: the HEAVY roof shaders `wb_roof_wood01`
     and `mroof_m01a`, where the next surface below is open air.
   - Hang generated icicle strips (cones, `alphaFunc`-free, translucent blue shader) merged
     per cell. Purely visual, client-side.
10. **Crane rope candy-cane stripes.** Remap `mp_railgun/cable`, used only by the crane
    ropes `*31`–`*35`, to a red/white spiral (`tcMod scroll`). This is a BSP shader-index swap
    on those 5 models, like giftwrap, and needs no remap slot.
11. **Gift-wrapped constructibles.** The Depot Fence (`*8`, `cwood_c10`) could get candy-cane
    texturing (red/white stripes) on its posts through the same per-model shader swap. It is
    a func_constructible, so its build-state shaders (`textures/sfx/construction`) still
    apply while it is being built.
12. **Levelshot.** Render a top-down or loading-screen snowy shot after the first build and
    set `levelshot`. This needs a screenshot pass, not a new feature.
