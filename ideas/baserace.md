# Baserace Xmas: ideas

Theme: **a snowed-in night race to finish your base before Christmas morning.** Both teams steal the
enemy's *gift-wrapped Construction Materials* and deliver them to their own capture pads. The base
sites, spawns and outposts are strung with fairy lights. The open field is under deep snow.

Config: `maps/baserace.json`. Not built and not run in game. I checked placements with `bsp.trace`
against `src/maps/baserace.bsp`.

## Map facts that drove the design

- The map is **point-symmetric**: (x, y) -> (240 - x, 512 - y). Axis main spawn is (-259,-3976) and
  Allied main spawn is (499,4488). The outposts are at (-2089,-284) and (2329,796). Every
  hand-placed prop is mirrored with this formula, so neither team gets extra cover. I checked each
  pair: both copies get identical trace results.
- The map is almost all open grass (`baseracegrass`, z 0), with `long_dirt` perimeter cliffs and
  `ter_dirt` trenches in midfield. A world ceiling at z 608 rules out props on the cliff tops.
- Nearly every base structure is a hidden `script_mover` construction (walls, fences, towers,
  shacks). The `Placer` treats brush models as no-go areas. Hand-placed props keep more than 300u
  from any brush-model box at the ground.
- The map already has a dark, foggy look: global `_fog textures/radar/fog`, colour (0.09 0.10 0.13)
  at **3192u**. That distance sets the sightlines.

## Done in the config

1. **Night, sightlines unchanged.** `night` uses darken 0.6, milder than oasis's 0.3 because the
   map is already dusk. The swapped global fog keeps the original **3192** distance in a deeper
   blue, so view range is unchanged. Snow on the ground makes up for the darker light. Glow
   lights get the night boost of 1.8.
2. **Snow** (`auto_snow`): grass at 0.85, cliffs at 0.75, trenches at 0.55 with crevice bias, and
   sandbags, crates and floors. Team-coloured walls (`*_red`, `*_blue`) get only 0.35, so you can
   still tell red from blue. **Skipped so they stay readable:** the capture-pad signs (`cp_axis*`,
   `cp_allied*`), supply boxes, `ops_*` panels, base and ladder signs, the team door and
   `sfx/construction`. The grass shader has `surfaceparm landmine`. autosnow keeps the BSP surface
   flags and only clears grass, gravel and roof, so mines can still be planted. **Verify this in
   game.**
3. **Lights:** `outline_lights` on the two spawn blocks, the centre structure and both outposts
   (the spawn regions alone gave 8 strings and 171 bulbs in a dry run). `path_lights` along the
   trench edges (13 posts, 34 bulbs: little light, nothing in the way). `festive_coronas` covers
   the 38 lamp coronas, plus `arches`, `glow` and wall-hung wreaths and garlands (`auto_props`).
4. **No random floor props.** Auto trees, snowmen and presents would be seeded randomly and differ
   between the two sides, so they are off. Hand-placed, mirrored props only:
   - Decorated tree at scale 0.6 in the dead-end pocket between each back-corner tower and the
     cliff: (2100,-3750) and (-1860,4262). It is 124u from the wall and 2270u from the spawn,
     with presents beside it.
   - Presents flanking each spawn exit: (-560/40, -3760) and (800/200, 4272). They are 60u tall
     and 300u to each side of the exit line.
   - Snowmen against the side cliffs, about 80–95u from the wall, so they stay out of the flank
     corridors: (-1870,-2450) and (2110,2962), and in midfield (-1890,1000) and (2130,-488).
   - I first tried the west corner at (-1720,-3800), but it sits in the ~300u corridor beside
     `teamdoor_axis`, so I moved the tree.
5. **Gift wrap in team colours:** the Underbase Walls `*100` (red) and `*221` (blue), and the door
   faces of the Underbase Doors `*102` (red) and `*223` (blue). The red and blue still show which
   team each one belongs to.
6. **Text:** the flag `message` and TOI tracks say "gift-wrapped Construction Materials" and
   "gift-wrapped Underbase Wall/Door". The arena has a festive briefing and win texts. There are 12
   `script_replace` swaps, each checked to occur exactly once: a round-start greeting after the
   unique `wm_setwinner<TAB>-1`, both win announces, the tied and commanding-lead lines,
   "elf detected under base", outpost destroyed and Wooden Tower. Team colour codes are kept.
   The matbox crate models are **not** replaced, because their red and blue colour tells you
   which team owns them.

## Risks / check on first build

- Renaming `baserace` -> `baserace_xmas` also matches inside `cptnt_baseracefinal` and
  `cptnt_baseracebeta3`, which become `cptnt_baserace_xmasfinal` and so on. The longest name is
  about 58 chars, which is under the limit. Check that the spawn-flag md3s
  (`models/baserace/flag_*_spawn.md3`) and the script's `remapshader` flag lines still resolve
  after the rename.
- Several `cptnt_baseracefinal/ops_*` and `br_skybox` shaders are listed as "stock" (no image in
  the pk3). They are probably missing in the original too. The night sky replaces the skybox anyway.
- The base-wall `script_mover`s are large. Check that no wall-mounted wreath ends up on a face a
  construction later covers. Wall-mounted items go on world walls only, so this should be fine.

## Not built / ideas

- `trunk_lights` on `bunker_sd/girder02`: 16x16 underbase support posts would look nice, but the
  same shader also covers two 256x68 beams and the centre bridge girders. That would need a size
  filter in `find_trunks`.
- Recolour the capture-pad coronas: red pads red and blue pads green-gold.
- A script-driven "Christmas star" corona over a base that switches on when that team's base
  is complete.
