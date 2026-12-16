# Siwa Oasis TE Xmas (`sw_oasis_b3` -> `sw_oasis_b3_xmas`): ideas

## Theme: "Snow on the Sahara" (a mix)

Two options were on the table. Full snow, the way `goldrush-gals` does it, wipes out what makes
Oasis Oasis: the palms, the water and the sand-coloured town. A purely warm "desert Christmas"
(lanterns and a star, no snow) is what I'd prefer, but the pipeline can't make lanterns, stars or
palm lights yet (see (b)). With only today's props it would just look like Oasis with a few trees
dropped in.

So the config goes for a mix based on something that really happens. Snow has fallen on the
Sahara dunes at Ain Sefra, Algeria, several times (2016, 2018, 2021). In the photos the snow
lies on the flat sand and the ripples, while the steep faces and crests stay orange. Here is how
the config copies that:

- `auto_snow` uses `overlay` (not `full`) on the `mp_siwa` terrain at about 72% coverage, so some
  sand still shows through. `min_up` 0.6 keeps the steep dune faces and the cliffs as sand.
- Grout gets snow on the plaza tiles (`block-16sq`, `large_block-4sq`), and wall tops and crates
  get snowy rims. Carpets, canvas awnings and indoor floors are skipped.
- A light snowfall (`D=1500`, half of goldrush's density).
- The original desert sky stays (`winter_sky: false`), with a slightly warm evening
  `lightmap_tint` `[1.0, 0.96, 0.93]` and a stronger bulb `glow` (0.26 / 180u), so the
  fairy lights read like warm lanterns against blue sky and pale sand.
- There's no `fog` key: the sky is the stock `skies_sd/sd_siwasky`, and the pipeline only adds
  fog to map-owned `/skybox` shaders or to the generated winter sky.

Layout (from a traced top-down of the BSP): the Allied start is in the SW (around 760,2590), and
the oasis plaza with the pump is at (3208,2934). The flooded caves run through the middle. The
Old City, with its flag and spawn, is north at (3736,7352), and the Old City wall is brush model
`*20` at x 5123-5192. The Axis garrison is east at (7323,4341), and the two PAK 75 guns are on
the east rampart at (9812,4704) and (9812,3936).

## (a) Done in the config, ranked

1. **Presents at the foot of the palms.** Thirteen present piles sit about 64u from real palm
   trunk bases. I found the bases from the `palm_trunk` surfaces in the BSP (lowest-30u vertex
   centroid), then checked each spot with `Placer.floor`, `clear(34,60)`, `ok_spacing` and sky
   exposure. Palms are already sight blockers, so the piles add almost no new cover. The palms are
   in the oasis (2890,3143), (2197,3368), (3011,3773), (2267,2431) and (510,3220); the Old City
   lanes (4007,6341), (4038,6547) and (2755,6605); the garrison (7921,5801), (8562,5010),
   (7376,3165) and (7038,3710); and behind the guns at (10458,4030). This is the cheapest way to
   make the palms feel decorated.
2. **Gift-wrapped Old City wall.** `giftwrap` on `*20` (func_explosive `oldcitywall`), using its
   `egypt_walls_sd/stucco09g` faces (14 of its 29 surfaces; the other 15 are
   `siwa_rubble_1`). The announcement now says "Allies have unwrapped the Old City wall…".
3. **Three hero trees in corners, out of the main sightlines.** I picked each spot from walls in
   two adjacent directions with an open front, and checked it is clear for r=120 and h=270:
   - Allied main spawn (877,2278,-544), scale 0.75, facing the spawn. It has walls E 154 and
     S 215, with N open to 1099.
   - Old City south lane (4252,6664,-480), scale 0.7. It sits in a corner with walls E 168,
     S 127 and SE 181, next to a palm with presents.
   - Garrison north yard (7611,4981,-476), scale 0.75. It has walls E 136, NE 188 and N 139.
   - I rejected (3588,7036): it is in the field of fire of the Old City MG nest (3368,7056,
     angle 315). I also rejected (2696,3252) on the oasis plaza because it is open 1500u to the
     N and W.
4. **"Santa's delivery" pile between the two PAK guns.** Three present piles sit in the yard
   below the gun rampart at (9720,4300), about 400u from each gun's objective trigger. The
   win/announce text frames each gun as "one present unwrapped".
5. **Snowmen at two palms.** One is at the tunnel spawn exit (2787,1784) and one is on the Axis
   LMS side (7099,5734).
6. **Story rewrite.** The longname keeps the original `^s` colour code: `^sSiwa Oasis TE ^1X^2m^1a^2s`.
   The briefing, LMS briefing and both win texts are rewritten. Seven `wm_announce` swaps (each
   string appears exactly once in the script): Old City capture/reclaim, wall breach, pump
   built (it really does drain the caves: `trigger water_tunnel down`), both single-gun kills,
   and the double-gun kill.
7. **Auto props, arches and glow.** I added extra seeds in the oasis plaza, the Old City lane, the
   garrison yard, the Axis CP approach, the gun yard and the LMS CP, so the arch finder and wall
   props reach the town lanes and not just the spawns. The arch max is lowered to 420x448: Oasis
   has small doorways, and big values would catch the cave mouths.
   Counts: 7 plain trees, 5 snowmen, 22 presents, 10 canes, 34 wreaths and 40 wall garlands.

Things to watch in screenshots:
- The `lmterrain_XtoY` blend shaders have their two-texture vertex-alpha blend flattened. The
  overlay uses only the first stage's image, so seams may show where blend groups meet. If they
  are ugly, raise the `mp_siwa/lmterrain` snow to about 0.85.
- Landmines should still work: the snowed shader keeps the BSP surface flags (the `0x80000000`
  landmine bit survives; only grass/gravel/roof/wood/metal step bits are cleared). It's still
  worth checking that an engineer can plant on the snowy sand.

## (b) Would need new pipeline features, ranked

1. **Palm-tree fairy lights (`palm_lights`).** This one is the signature look for this map. The
   45 palms are compiled into the BSP as `misc_model` triangle soup (shaders
   `tree_desert_sd/palm_trunk` and `palm_leaf1`), so their geometry is in the BSP.
   - Group the `palm_trunk` surfaces by connectivity to find each trunk.
   - Fit the trunk axis: the lowest-ring centroid gives the base and the highest gives the top
     (palms lean).
   - Generate a helix of bulbs around the trunk, plus a short ring under the crown.
   - Feed them through `merge_generated` (one model per 1024u cell, so the model-slot budget is
     safe) and add every bulb to the `glow` bake, so the sand around each palm gets coloured pools
     of light.
   - Optionally, drape short strings from the crown down along a few `palm_leaf1` fronds: take
     the frond surface's long axis and sag the string a little.
2. **Star of Bethlehem over the oasis, plus a warm "night" mode.** Generate `star.md3`: a 5- or
   8-point star with an additive glow shader (`blendFunc add`, `deformVertexes autosprite` for
   the halo). Place it high above the pump plaza (around 3200,2900,+900), so it is visible from the
   Allied spawn and works as a compass toward the pump.
   - With it, a `night` option: a dark-blue `lightmap_tint` (about `[0.45,0.5,0.75]`) combined with
     a higher `glow` strength. The bulbs and lanterns then carry the scene.
   - That needs `bake.bake` to add the bulb light after the tint, not before (today the tint
     applies to the whole lightmap first, which is fine), plus a floor on lightgrid brightness so
     players stay visible.
   - For the sky it needs a `sky_replace` with a generated starfield (the `winter_sky` code with
     a dark gradient and point stars), because `sky_tint` only works on map-owned skyboxes and
     this sky is stock.
3. **Hanging lanterns (`lantern.md3`) on the map's own lights.** The map has 37
   `props_sd/xlight_fg2_oasis.md3` gamemodels with known origins and angles. A `decorate_models`
   option would take `{model substring: prop}` and spawn a prop at each match's origin with an
   offset. Two uses:
   - Paper-star lanterns hung from each existing lamp.
   - A wreath under each lamp, plus extra glow seeded at each lamp's position.
   - This is pure entity work: read `misc_gamemodel` origin/angle and append new `misc_gamemodel`s.
4. **Terrain-aware snow for blend shaders.** Today `auto_snow` overlay picks one stage image,
   which flattens `mp_siwa/lmterrain_*` blends. Instead, emit a copy of the original multi-stage
   shader with one extra stage: a snow texture blended by a mask. The mask comes from vertex alpha
   or from `alphaGen vertex` using per-vertex snow weights we write into `drawverts.color.a`
   (weight = up-facing x sky-exposed x noise). That gives smooth dune snow that follows the real
   terrain, stays sand on steep faces and has no seams.
5. **Frozen/icy oasis water.** The `liquids_sd/siwa_water` surfaces (the pond and the cave water
   tied to the pump) are `SKIP`ped now. Add an `ice` rule: a frosted shader with a pale blue tint,
   a cracked-ice texture from `texgen` and a light env sparkle. Keep the water contents and
   `surfaceparm` flags, so swimming and draining still work. Apply it only to the surface pond
   (sky-exposed), never to the cave water, or the flood/drain mechanic gets confusing. This
   could be an `auto_snow.textures` mode, `{"mode": "ice"}`.
6. **A multi-shader `giftwrap`.** Its `shader` takes a single name, so only 14 of the Old City
   wall's 29 faces get wrapped (the `siwa_rubble_1` faces don't). Accept `"shader": [..]` or
   `"all"`, so a brush model is wrapped whatever it is textured with. The same goes for the
   Garrison Side Door `*53` (`miltary_wall/mroof_m01a`) and the tunnel door `*48/*50`
   (`metals_sd/door_a`, `wall_b`). With a list, each could get its own paper (e.g. `gift_green`
   for the door the Axis rebuild).
7. **Pump that sprays snow and sparkles.** Once the Oasis Water Pump is built, the script runs
   `enablespeaker wp1_sound` and `trigger water_discharge up`. A `script_inject` option could add
   to the `water_pump_1 built final` block:
   - `alertentity` on a new `target_effect` / `misc_particle`-style snow burst at the discharge
     pipe (2432,1344,-594);
   - or a `setstate` that shows a hidden "lit up" garland model around the pump. The garland
     would be a `misc_gamemodel` with a `targetname`, starting invisible; it costs one entity
     slot.
8. **The Allied victory as a "Santa's tank".** The end cutscene tank `end_tank`
   (`tanks_sd/churchhill_oasis.md3` at 11540,4312) gets driven by the script. A
   `replace_models`-style per-targetname option, `{"targetname:end_tank": {"skin": ...}}`, could
   point it at a `.skin` that remaps the hull shader to red-and-white gift paper, and place a
   tree/presents model on the deck as a `script_mover` child, or attach it with `attachtotag` in
   the script.
9. **Snowball fights in the Old City.** Today `santa` reskins grenades as snowballs. On this
   map that could also add a `misc_gamemodel` snow-heap prop next to each health/ammo cabinet
   (4248/4112, 7474), as a hint about where the snowballs come from. That needs a cabinet-aware
   placement mode in `auto_props` (seed from `misc_cabinet_*` and stand off 80u along the cabinet's
   facing).
