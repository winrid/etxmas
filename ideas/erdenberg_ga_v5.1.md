# Erdenberg GA v5.1: Christmas ideas

Theme: **"Operation Silent Night"**. It is Christmas Eve in a snowed-in mountain town. The
Axis Flak88s are shooting Santa's supply sleigh out of the sky. The Allies take the forward
bunker, "unwrap" the Main Gate and silence both flak guns so the Christmas airdrop can land.
The map already has an airdrop: at victory a plane flies over and drops a crate on a parachute.

Map facts used below:
- West half: an open valley of terrain (`erdenberg/ter_*`, `erd_terrain/*`) ringed by rocky hills
  (`erd_terrain/cave_dark_2x`). The Allied garage is a cave hangar with a 390-414u ceiling.
- East half: a walled town with large slate roofs (`erd_roof/*`, about 3,000 sky-exposed samples)
  and two courtyards around the flak guns.
- All spawn rooms are low bunkers with 158-246u ceilings, so trees can't go in them.
- All textures live in `erd_*` folders, not `textures/erdenberg_ga/`, so the `textures` rules
  don't apply. Snow is done with `auto_snow` plus overrides.
- The pk3 includes the `.map` source (`maps/erdenberg_ga.map`), which is handy for checking geometry.

## (a) Done in the config (`maps/erdenberg_ga_v5.1.json`)

1. **Snow-covered town and valley** (`auto_snow` + overrides)
   - Roofs get heavy snow (0.85).
   - Rocky hills get 0.7, with the snow pooling in crevices.
   - Dirt and grass terrain and the courtyard dirt become full snow.
   - The trodden path (`ter_dirt_path`), the road and the cobblestones only get 0.45-0.5, so the
     routes still read as routes.
   - Metal 0.4 and crates 0.65 get a light dusting.
   - Doors, rope and the rayban plane texture are skipped.
   - The terrain shaders keep `surfaceparm landmine`, because autosnow keeps the flag bits and
     only swaps the step sound.
2. **Winter sky** in place of the "heat" sky (`heat_sky_sd/horizon_sky`, no skyportal).
   - Fog is 16000u, more than the whole map diagonal (~10.5k), so nothing gets far-clipped.
   - `atmosphere` adds snowfall; the map ships a tracemap.
   - `lightmap_tint` is a mild cool tint (0.92/0.97/1.08) because the map is already dark indoors.
3. **Gift-wrapped Main Gate**: `giftwrap` on `*39` (`main_gate`).
   - The gate uses only `erd_doors/door_heavy_01_2x`, on exactly 2 faces, so each face gets a
     clean ribbon cross.
   - The script now says "Main Gate has been unwrapped" and "+4 mins when Allies unwrap the Main Gate".
4. **Hero props.** All coordinates were checked with traces: floor normal, clearance radius,
   ceiling height and distance to spawns.
   - Decorated tree at (1230, 1575, -192), scale 0.85, in the NE corner of the Allied garage.
     That corner is behind the spawn block (nearest spawn 381u), away from both exits, and the
     ceiling there is 390u.
   - A **hillside tree grove above the valley** at (396, -740, 305) and (492, -1380, 312). These
     are flat rock pockets on the west rim that open to the east. They are out of the play
     space, so there is zero gameplay cost, and they show against the sky from the mid and
     east valley.
   - Decorated tree at (5070, 575, -488), scale 0.9, in the NW corner of the West Flak
     courtyard. It hugs two walls and sits clear of the forward door and window_13.
   - Snowmen in courtyard corners and pockets: (7628, -896), (6900, -1780), (5964, -1216).
   - A present pile in the corner of the CP side room (5096, -2244).
   - Rejected: a snowman in front of `garage_door_1`'s opening, and presents in the Axis
     backspawn (they would sit on spawn points).
5. **Story text.**
   - `arena`: longname, briefing and both win texts are rewritten around Santa's sleigh and the airdrop.
   - `script_replace` swaps 7 exact announcement strings: the welcome line, both time-bonus
     lines, the gate line, each flak line and the final "both flaks" line.
6. **Standard dressing.**
   - `santa` reskins: the script uses no remapshader, so the whole slot budget is free.
   - `arches` light up the many bunker doorways; `glow` is 0.24.
   - `extra_seeds` cover the valley, the flag hall and both courtyards, so `auto_props` reach
     outdoors and not only the low spawn bunkers.

## (b) Would need new pipeline features (ranked)

1. **Santa's sleigh flies over at victory.** This is the best one for this map.
   - What's there now:
     - In `end_map`, the script runs `trigger rb_airdrop1 activate`.
     - `rb_airplane1` (`*17`) is a 256x256 two-sided quad using `textures/rayban/alpha/axis_1`
       (`implicitMask`). It follows a spline at z 1304 across the whole map and drops
       `rb_box_obj1` under the parachute md3 `rb_chute1`.
   - Feature: `retexture_models: {"*17": {"generate": "sleigh"}}`.
     - texgen draws an alpha-masked silhouette of a sleigh with reindeer (the quad is seen
       from below, so a silhouette with a red sleigh and a glowing Rudolph nose works).
     - The pipeline adds a new shader (`textures/xmasify/sleigh`, alphaFunc GE128, cull none)
       and points only `*17`'s surfaces at it, the same way giftwrap repoints `*39`.
   - Present instead of a crate: remap `models/mapobjects/rayban/para_objs/box_metal` to the
     gift-paper shader with one extra `remapshader` line (1 shader slot).
   - Bells: add `sound/xmasify/sleighbells.wav` (generated or CC0) and use `script_replace`
     to put `playsound sound/xmasify/sleighbells.wav looping` into `trigger start_fly`. That
     needs a small `add_files` option so arbitrary files go into the output pk3.
2. **Destructible crates become presents** (giftwrap with several shaders or all faces).
   - `crate_1`..`crate_10` (`*65 *74 *76 *79 *80 *81 *82 *83 *85 *90`) are func_explosives.
   - They mix `erd_crates/p_nbox_1_2x`, `p_nbox_2_2x` and `p_nbox_3_2x` on different faces, so
     one source shader only wraps some faces.
   - Allow `"shader": "*"` (wrap every surface of the listed models) and a per-model paper
     (`{"*65": "gift_green", ...}`) so neighbouring crates differ.
   - The code change is in the giftwrap loop: drop the `surf["shader"] != src_idx` check when
     the shader is `*`, and add one wrap shader per paper.
   - Collision is unchanged, because brush sides keep their own shader.
3. **Festive corona colours** (an entity edit, cheap and very visible).
   - The map has **91 `corona` entities** over every lamp.
   - A generic `entity_edit` option, e.g.
     `{"match": {"classname": "corona"}, "cycle": {"_color": ["1 0.2 0.2", "0.2 1 0.3", "1 0.8 0.3"]}, "set": {"scale": "1.2"}}`,
     would turn the lamp glows into alternating red, green and gold bulbs.
   - Pure entity-lump text; no lightmaps change.
4. **Snow on brush-model tops** (`auto_snow.models`).
   - Autosnow only walks model 0. The flak guns (`*6`, `*7`, destroyed versions `*13`/`*14`),
     the crates and the West Flak platform are brush models, so they stay bare in a white world.
   - Run the same up-facing and sky-exposed test over listed brush models' surfaces, skipping
     brush-side flag changes for movers.
5. **Icicles along roof eaves.**
   - For every `erd_roof/*` surface, find its boundary edges that are roughly horizontal and
     have >= 96u of air below them (trace down from just outside the edge).
   - Generate jagged translucent icicle strips along those edges, merged per 1024u cell like
     arches and tower lines.
   - The town's big slate roofs line both courtyards, so this would read from everywhere.
   - Keep them small (<= 24u) so window and roof sightlines don't change.
6. **`textures` rules for map-owned folders** (`erd_*`, `coroner*`).
   - Today only `textures/<mapname>/` is processed. Erdenberg puts everything in `erd_*`.
   - Feature: accept full paths (`"erd_structure/int_wall01_2x": {"dust": 0.08}`).
   - Write the edited image under `textures/<dst>/...`, rename the shader in the BSP shader lump
     and in the copied shader block. That avoids overriding the original pk3's file of the same
     name when both pk3s are on a server.
   - Uses: frosty tint on the cave rock that frames the garage exit, dust on interior bunker walls.
7. **Frosted windows.**
   - The 17 breakable `window_*` func_explosives use `sfx/tramglass2`.
   - Point their surfaces at a copy whose extra blend stage adds frost only in the corners and
     edges (with an alpha mask), so the centre stays fully see-through. Sightlines don't change.
8. **`objdata_replace`.**
   - `maps/erdenberg_ga.objdata` holds the objective texts ("Destroy the main gate", "Destroy
     both of the Flak88 guns") and is copied verbatim.
   - Handle `.objdata` like `.script` in step 2 so the limbo-menu texts can say "Unwrap the Main
     Gate" and "Silence the Flak88s".
9. **Output hygiene: an `exclude` option.**
   - The source pk3 ships `maps/erdenberg_ga.map`, `.srf`, `.prt` and a stray
     `erdenberg_ga_withtimer.script` at the root.
   - These are copied (renamed) into the Christmas pk3 and inflate every client download.
   - Add `"exclude": ["\\.map$", "\\.srf$", "\\.prt$", "^[^/]+\\.script$"]`.
10. **Frost on the cave ceilings near openings.**
    - The garage and bunker caves are `cave_dark_2x` on their down-facing sides.
    - Tint only the surfaces within ~400u of a sky-exposed opening a pale blue-white, using a
      per-surface shader copy like autosnow but for `nz < -0.6`. That gives a "cold air coming
      in" gradient.
