# Goldrush-gals Xmas: ideas

Theme: **Santa's gold in Tobruk.** Snow has fallen on the desert town. The Axis have locked Santa's
gold in the Tobruk Central Bank and gift-wrapped every way in. The Allies steal the Jagdpanther,
"unwrap" the bank (bank doors, back door, the Greater Access wall breach and the vault doors are all
wrapped like presents), and drive Santa's gold out in the truck. The vault's gold table is ringed
with presents. The central courtyard garden gets a decorated tree between the palms.

Config: `maps/goldrush-gals.json`. I checked every hand-placed coordinate with `bsp.trace`,
`Placer.floor` and `Placer.clear` against `goldrush-gals.bsp`. I also checked headroom, the distance to
spawn points and the distance to both vehicle splines (`spln*` = tank, `tspln_*` = truck). I ran the
placement steps of `run()` in a scratch script (no textures, no pk3, no etl.exe) to see where the auto
props land with the current `Placer` (vehicle-path avoidance included). Expected counts: snowman
7/7, presents 17/24, candy canes 12/12, wreaths ~11/34, wall garlands ~7/40, plus ~14 arch swags.

## (a) Done in the config, ranked

1. **Every bank entrance is a present.** `giftwrap` is a list with one paper per entry:
   - `*18` `bank_door1`, the main bank doors the tank shoots. Only the `chateau/door_c01` faces
     are wrapped, in red.
   - `*19` `bank_door2`, the back wall the tank blows with `bankbackboom`, in green.
   - `*84`/`*85`, the vault's double doors at (2420/2536,-1948). Only the `door_c01` faces are
     wrapped, so the wooden edges stay, in gold.
   - `*71` `bank_wall_breach2`, RayBan's dynamite breach, in blue.

   I left out `*61` (`doorframe`): its `door_c01` faces are 8u hinge strips, and a ribbon cross on
   those looks like noise. Wrapping also tells players what can be destroyed.
2. **Courtyard tree among the palms.** `tree.md3` at scale 0.7 sits at (1615,-1085), z -369, in the
   middle of the raised garden bed (x 1296..1904, y -1328..-848). It stands between the five
   palm trunks: (1375,-1137), (1471,-1023), (1767,-976), (1770,-1177) and (1407,-930). It is
   ~470u from the truck spline. The bed's desert bushes already reach z≈-303, which is above
   standing eye height (≈-364), so ground-level sightlines across the bed are unchanged. The tree
   only adds cover above head height (top ≈ -100, under the palm crowns). The end-of-round
   `info_player_intermission` camera at (2000,-664) yaw 236 looks straight at it.
3. **Santa's vault.** Four present piles stand ~70u off the gold table, at (2405,-2185),
   (2405,-2315), (2560,-2190) and (2560,-2310) (floor -376, table top -332). They are low and
   non-blocking. Players walking in through the gold-wrapped double doors see "presents under
   the gold". There is deliberately no tree in the vault: a non-solid tree in a corner would be a
   new hiding spot.
4. **Story rewrite.**
   - Arena: longname `^3Goldrush^7-gals ^1X^2m^1a^2s`, a Santa's-gold briefing (credits Splash
     Damage and RayBan), and both win texts.
   - `entity_edits`: the gold flag's `message` and the `goldbars_toi` name become "Santa's Gold".
     The bank doors and wall breach tracks become "the gift-wrapped …". I did not touch the
     `team_WOLF_objective` descriptions, because the script's `setautospawn "Tank Depot"`
     depends on them.
   - `script_replace`: 8 `wm_announce` swaps, all matched exactly once in the script. These cover
     tank stolen ("Santa's sleigh is rolling"), doors/wall "unwrapped", both crates "loaded",
     truck repaired ("the sleigh is ready") and the "Ho ho ho!" win. There is also a
     round-start greeting, inserted after the unique line
     `accum 4 set 0 // have the Allies stolen the tank?`.
5. **Allied spawn square tree.** `tree.md3` at scale 0.6 stands at (-3740,-612) in the dead-end
   south-west pocket, between the olive-tree planter (centre -3600,-470) and the south wall. It
   is 264u from the nearest spawn point and 565u from the truck's final stretch. It sits out of
   the walking lines from spawn to the east and south exits, and is visible from the spawn and the
   warmup camera.
6. **A few smaller hero spots.**
   - `tree_plain` at (-2000,1554), the north-west street by the north health/ammo cabinets
     (wall clearance 113, headroom 318, 1600u from any route).
   - Presents under the bookcase wall in the tank-depot hall at (-40,3505). It is 119u from the
     nearest spawn, so I kept it to presents only: the hall is wall-to-wall spawn points.
   - A snowman beside the palm planter in the tank yard at (-640,2600).
7. **Auto props retuned for this map.**
   - I dropped the auto trees. `Placer.avoid` keeps only 80u from spawn points, so trees landed
     among the Axis spawn points (players would spawn inside branches) and in the open allied
     square. All trees are now hand-placed.
   - I added 21 `extra_seeds` (vault, bank lobby, both courtyard sides, CP, tank yard, depot
     hall, north-west streets, the west street), so wall decorations reach beyond the spawns.
   - `seed_jitter` is 3, and the garland spacing is down to 380.
8. **Snow tuning (`auto_snow.textures`).**
   - `sandy_dirt_01` is used for outdoor stair treads. The FULL_SNOW heuristic turned every tread
     pure white, which looked like glowing stripes in the truck barrier #2 shot, so it is now an
     overlay at 0.6.
   - Wood beams and balconies (`wood_c13`, `wood_c05`, `chwood_c04`, `wood_m02a`) are an overlay
     at 0.4. These are thin tops, and 0.55 read as white lines.
   - Pavements are a crevice-biased 0.65.
   - Skipped: hanging carpets, canvas awnings and the paintings that are `func_explosive` brushes.
9. **`festive_coronas`.** The map's 147 lamp coronas cycle red, green, gold and blue.

## (b) Would need new pipeline features, ranked

### B1. Per-vertex snow on terrain (fixes the biggest remaining visual flaw)
The draft screenshots show a hard seam where a snowy area meets bare road: the road strip in
`tank_barrier_1_3`, and the ground under the truck in `truck_0`. The cause is that goldrush's ground
is ~100 `goldrush/lmterrain_*` surfaces, and some are huge: 15344 is 2176×1152u, 15333 (the bank
courtyard) is 1408×896u. `autosnow` decides per surface with 5 probes, so a whole chunk is either
white or bare. Borderline chunks flip between builds, because the 64u probe cache depends on visit
order (15333 scores exactly 3/5).

How to build it:
- For surfaces whose shader uses `alphaGen vertex` (all lmterrain blends), compute sky exposure
  per vertex. Also fade near cover: exposure × min(1, distance to the nearest overhang / 96).
- Write the result into the drawvert colour alpha.
- Emit a variant shader with these stages:
  1. the original base layer (e.g. `sand_bubbles_bright`, with `tcMod scale 1.75 1.75`)
  2. the snow layer, with `blendFunc blend` and `alphaGen vertex`
  3. `$lightmap` with `blendFunc filter`

  This drops the original road/sand vertex blend, which snow covers anyway. To keep it, pre-mix
  the road texture into the base image.
- Point every lmterrain surface at that shader, ignoring the per-surface sky test.
- This is a drawverts and shader-text edit only. No BSP lump sizes change.

A 10-minute stopgap: support `"exposure": "always"` in an `auto_snow.textures` rule, so a
texture is snowed regardless of probes. For goldrush every lmterrain surface is outdoor ground.

### B2. Winter-whitewashed Jagdpanther + sleigh truck (cheap, very visible)
The Jagdpanther (`jagdpanther_africa*` md3s) is the map's star. A white-washed winter camo is
the classic "winter tank".
- Add a `vehicle_reskins` option that reuses the `santa` remap machinery: generate a white-washed
  copy of the tank body texture (desaturate, then overlay with streaky white), then
  `remapshader <body shader> <new>` in `game_manager spawn`.
- Budget: the map script already uses ~16 of the 32 shader slots (mg42turret, plus 12 jag
  track/wheel/cog remaps). One or two more slots fit if `santa` gives up one.
- The same approach can paint the Blitz truck (`blitz_sd`) red with gold trim, making it "the
  sleigh".

### B3. Props that ride the movers (presents in the truck bed, wreath on the tank)
Movers are script_movers, and decorative misc_gamemodels can't follow them. ET supports
`tagconnect "<targetname> <tag>"` on misc_gamemodel/script_mover; goldrush's own tank turret
uses it.
- Add a `mover_props` option, `[{"model", "target": "tank", "tag": "tag_turret", "offset"}]`. It
  would append a `misc_gamemodel` with `tagconnect`, or a `script_mover` with `model2` and an
  `attachtotag` line in that mover's `spawn` block.
- Uses: a present pile in the truck bed (truck model tag), and a wreath on the Jagdpanther
  mantlet.
- Each one is a real entity (1115 now, so there is headroom).

### B4. Hide baked misc_models and replace them (olive tree → Christmas tree in the allied planter)
The allied spawn square's centrepiece is a planter whose olive tree is baked into the world. Its
trunk is `trunk_temperate` at (-3600,-489) and its leaves are `leaves_temperate1/2`, with a
bbox of about (-3731..-3480, -636..-378). The palms in the bank garden are baked too.
- Add a `hide_surfaces` option, `[{"shader_prefix": "models/mapobjects/tree_temperate_sd/",
  "bbox": [[x0,y0,z0],[x1,y1,z1]]}]`. It sets `numIndexes = 0` on the matching world surfaces,
  or points them at a nodraw shader.
- Then a `tree.md3` goes in the planter at (-3600,-470,-82), the ideal hero spot. The same
  trick could swap one garden palm for a fir.
- Collision is unaffected: baked models here are not clipped, except the palm-trunk poles.

### B5. Solid hero props (no hiding inside trees)
Decorative md3s have no collision, so a crouching player inside `tree.md3` is invisible. That is
fine in the bushy garden, but it rules out trees in the vault, the courtyard corners or the
depot hall.
- Add `"solid": true` on a `props` entry. It would append a new BSP model (brushes + brushsides
  + planes, plus a `models` lump entry) made of 3-4 stacked boxes that approximate the cone,
  with `CONTENTS_PLAYERCLIP|CONTENTS_SOLID`.
- Each needs a `func_static` entity with `"model" "*N"`.
- Brush entities don't need BSP nodes/leafs (the game collides with them through the entity), so
  only lump appends are needed.

### B6. Prop-aware spawn/objective avoidance
`Placer.ok_spacing` uses a fixed 80u around spawn points whatever the prop's size. A 0.65 tree
(r≈110) still lands on spawn points. Use `max(80, radius + 48)` for spawns and
`220 + radius` for objectives. A per-auto-prop `"avoid_spawns": 300` override would let trees
come back to auto placement on maps like this.

### B7. Frosted foliage and lit palms
- **Frost:** the palms (`tree_desert_sd/palm_leaf1`), bushes (`plants_sd/bush_desert*`) and grass
  are baked surfaces with stock shaders. Add a `frost` rule that points those surfaces at copied
  shaders: the same `alphaFunc`/`cull none` stages, plus a white `blendFunc add` stage masked by
  the upper part of each frond (from vertex normal z). Snow on palm fronds is the signature image
  of "Christmas in the desert".
- **Lit palms:** bulb helices around the palm trunks. Base and top come from the `palm_trunk`
  surfaces: (1375,-1137), (1471,-1023), (1767,-976), (1770,-1177), (1407,-930), (-539,1573),
  (-633,2722) and (-2064,319). Generate them like `tower_lines`, merged per 1024u cell, and bake
  their glow.

### B8. `objdata_replace` + levelshot
- The limbo objective texts live in `maps/<map>.objdata` (copied as-is today): "Gold bars worth
  millions of Reichsmarks…". A `objdata_replace` map, like `script_replace`, would finish the
  story: "Steal two crates of Santa's Gold from the Bank Vault."
- Also, render a levelshot from the courtyard-tree view after the build.

### B9. Advent windows
`tobruk_windows_bright`, `tobruk_tobruk_lwind` and `tobruk_tobruk_mwind` are the lit windows
(surface lights). Redirect their surfaces to tinted copies (warm candle orange, with every 4th
window red or green), the same way `autosnow` swaps shaders. Optionally add a small generated
candle-arch quad on the sill. It is cheap, and the town reads as "Christmas evening" from every
angle.
