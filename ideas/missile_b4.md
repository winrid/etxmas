# missile_b4 -> missile_b4_xmas: ideas

Theme: **Christmas Eve, Operation Krampus.** The Axis have gift-wrapped their C2 rocket in gold and
red, filled it with coal and aimed it at the North Pole. The Allies must power the gate, "unwrap"
the rocket controls and sleigh them out on the escape truck before launch. The map is already a
moonlit snow map, so the plan keeps its starry night sky (no `winter_sky`) and adds lights, glow
and props to make it feel like Christmas Eve rather than an overcast day.

Map facts that shaped the config:
- Most of the map is low indoor bunkers (ceilings 168-250u: rocket hall spawn 168, CP 168,
  bunker 216, gate spawn 208). Only the rocket courtyard (~470u to the sky clip) and the gate
  courtyard (~430u) have room for full-size trees.
- The map's own textures live in `textures/props`, `props_sd`, `rocketbase`, `battery_wall`,
  and so on. None are under `textures/missile_b4/`, so `textures` rules can't touch them
  (see b2).
- The sky shader is `textures/rocketbase/snowy_skybox`. The fog injector only matches names ending in
  `/skybox`, so **the `fog` value in the config currently does nothing** (see b1).
- The rocket on its pad is `rocketfake` (*89, func_static). The launch copy is `rocket` (*84,
  script_mover at z -1072, hidden until `timelimit_hit`, then flown up rocket_1..4). Both bodies
  use `textures/swf/metal_m02` (32 faces).
- `textures/rocketbase/mxrock4b_snow.tga` is 0 bytes, so the terrain blend shaders
  `terrain1_1`, `terrain1_0to1` and `terrain1_1to2` (~260 surfaces) are broken in the original.

---

## (a) Done in `maps/missile_b4.json`

1. **The gift-wrapped "coal rocket".** `giftwrap` puts `gift_gold` paper (gold with red diagonal
   stripes and a red ribbon) on the rocket body faces of *89 (pad rocket) and *84 (launch
   rocket). It's the closest available paper to candy stripes. The rocket that flies off on an
   Axis win is wrapped as well.
2. **Santa's launch pad.** Hand-placed at verified floor spots around the pad frame (7680-7940,
   -2690..-2970, floor -384), all outside the Rocket Controls trigger (7696-7920, -3000..-2896):
   - presents at the 4 pad corners: (7655,-2640), (7965,-2640), (7640,-2790), (7975,-2790)
   - two candy canes flanking the rail entrance, hooks facing out: (7700,-2620), (7915,-2620)
   - a snowman watching the rocket: (7440,-2972)
   - a decorated tree (scale 0.9, 362u) in the courtyard's SE corner: (8008,-3512). The nearest wall is 188u away; clearance was checked with the model's real 170u branch radius.
3. **Gate courtyard.** Decorated tree (0.9) in the SW terrain pocket at (3228,-3964), which is off the road
   and the gate-control route. A snowman in the nook west of the road at (3160,-2874) and a candy
   cane by the gate at (3330,-2420).
4. **A tree in every spawn that fits one.** tree.md3 at 0.42-0.45 scale (180-190u) under the
   200-250u ceilings: Allied bunker (4340,568), Forward Allies bunker (-776,608), Forward bunker
   (-288,864) with presents beside it. Presents only in the 168-208u rooms: Axis gate spawn
   (4380,-3868), CP spawn (292,-3752), Rocket hall spawn (8092,-1556), plus Allied bunker
   (4324,-356) and Forward Allies (-376,576). Every spot passed `Placer.clear` at the scaled radius
   and height and is at least 150u from spawn points. misc_gamemodels have no collision, so
   they only affect what you can see, never movement.
5. **Objective items become presents.** `replace_models` gives `team_CTF_redflag` (the Power Supply
   and the Rocket Control) the model `presents1.md3`.
6. **Fresh snow.** `auto_snow` gives all sky-exposed terrain plain snow. That also covers the outdoor
   uses of the broken `terrain1_1*` blends, since the new snow shaders don't reference the
   corrupt image. It also adds overlay snow to the courtyard concrete (0.65), crate tops (0.75)
   and wet wood decks. Textures that are already snowy (`textures/snow/`, `snow_sd/`) are
   skipped so they don't turn solid white.
7. **Christmas Eve night mood.** Keeps the original starry snow sky. Heavier snowfall
   (`atmosphere`), a light cool `lightmap_tint` (0.94, 0.98, 1.08; the map is already dark),
   `glow` 0.26 so the bulbs light up the dim bunkers, and `arches` swags on doorways.
   Wreaths are hung at 110u and light garlands at 150u to fit the low ceilings.
8. **Story text.** Arena longname, briefing and win texts (Operation Krampus), 8 announcement swaps
   (cookie stash, gift-wrap seal, sleighed controls), plus a new `wm_announce` in front of
   `trigger rocket move0` in `timelimit_hit`: "Operation Krampus: the coal rocket is away!"
9. **Santa reskins** (`santa: true`). The map script uses no `remapshader`, so the whole slot budget is free.

---

## (b) Needs new pipeline features (ranked)

### 1. Fog and sky edits for any sky shader, under a new name
`xmasify.py` only adds `fogvars` to blocks named `*/skybox`. This map's sky is
`textures/rocketbase/snowy_skybox`, so the configured night-blue fog is ignored.
**Implementation:** pick sky shaders by BSP flags (`sflags & SURF_SKY`), as `winter_sky` does,
not by name. **Also rename the shader**: copy its block as `textures/<target_map>/sky` with
`fogvars` added, and point the BSP shader entries at it. If the edited block kept its original
name, it would also be defined in the xmas pk3 and change the fog in the original missile_b4
whenever both pk3s are loaded, because shader names are global and the last definition wins. The
same collision applies to anything else copied under a non-renamed path (b2, b10).

### 2. `textures` rules for any map-owned texture path, renamed per map
The map's own images are under shared-looking paths (`textures/props/flags_m1_snow`,
`textures/props_sd/s_rocket`, `textures/rocketbase/dragons`, and so on). The best candidates:
- **flags_m1_snow**: the red Wolf banners. 12 hang around the rocket courtyard (t33/t39-t44 and
  their func_explosive halves) and more over the forward bunker and the gate. Repaint them as
  Christmas banners: same red cloth, with the Wolf emblem swapped for a white snowflake or gold
  star in the ellipse. Keep the alpha channel so the torn edges stay.
- **s_rocket** (the "rocket this way" sign): repaint the rocket in gold and red stripes and add a small
  sleigh, so the signs still point the right way.
- **dragons**: a poster on func_explosive *53 near the CP. Replace it with a generated Christmas poster.
**Implementation:** rules keyed by full texture path. Write the edited image to
`textures/<target_map>/<base>`, then rewrite the BSP shader names and any shader blocks that
reference it (`map ...` lines) to the new path. The original pk3 is then untouched.

### 3. Several giftwrap groups, plus cylindrical candy-stripe UVs
- Make `giftwrap` a list of `{shader, paper, models}` groups. Second group:
  `textures/metal_misc/ametal_m02` on the rocket gates *11/*48, which swing open when the
  "gift-wrap seal" breaks, on the forklift *64, and on the blowable door-control front *67/*68.
  Third group: `wood/wood_m16` on the wooden board barricades (*1-*6, *24, *25, *44, *45, *71,
  *72) in `gift_green`, so blowing one up "opens a present".
- New paper `candy` (from `tg.candy_stripes`) and a UV mode `"uv": "cylinder"`. Take
  u = atan2(y - cy, x - cx) / 2pi and v = z / pitch around the model's bounds centre, so the
  stripes spiral continuously around all 32 faces. The rocket then becomes a real candy cane
  instead of a gold box per face.

### 4. A launch finale with fireworks
`timelimit_hit` already flies the `rocket` mover up through rocket_1..4, and a `target_smoke`
named `rocket` sits at the pad. Add an `add_entities` config key (new path_corner / speaker
entities) and a `script_append` key (insert after a matched line). With those:
- a jingle-bells `target_speaker` that plays on launch;
- a few `misc_gamemodel` star bursts with `scriptname`s, shown with `setstate default` as the
  rocket passes rocket_3. Script-visible models cost entity slots; there are plenty here
  (388 entities).
- On an Allied win, from the `rocketcontrol` `trigger captured` block: show a "Christmas is saved"
  present burst at the escape truck.

### 5. Replace models by targetname, not just classname
The objective boxes shown in the trucks (`truckbox1/2/3`, `truckboxtrans1/2`, all
`portable_radar_box*.md3`) are misc_gamemodels, so `replace_models` can't reach them without
also replacing the truck. Add `replace_models_by_name: {targetname: md3}` so they match the
carried present. A `_tr` (transparent build-preview) variant of the present is also needed.

### 6. Sleigh-truck reskin
The escape truck (`truckmodel` blitzbody3 and its wheels at 6337,-694) is where the Allies
deliver the controls. Add a script `remapshader` of the blitz textures
(`models/mapobjects/blitz_sd/*`) to a generated red sleigh paint with gold trim, using the slot
budget logic in santa.py. Add a pair of generated reindeer md3s in front of the truck as
client-side props. They don't need to move, but they only work if the truck stays put; it is
static here.

### 7. Explicit light lines (rocket gantry garland)
`tower_lines` only finds round towers. Add `light_lines: [{"from":[x,y,z], "to":[x,y,z],
"sag":0.05}]` that reuses `towers.line_models` and the bulb baking. For example, run strings from the
gantry arm pivots (7708,-2768,26 / 7708,-2864,26) to the pad corners, so the rocket sits under a
lit canopy. Also run them along the rail track to the rocket hall spawn exit.

### 8. Props that ride movers (ornament on the rocket's nose)
A big gold bauble on the rocket nose (flat top at 7808,-2816,224) would be perfect. As a static
misc_gamemodel, though, it would float in the air after launch, so it isn't in the config.
**Implementation:** merge prop geometry into the brush model itself: append surfaces to
model *89 and *84 with a new shader, as `giftwrap` already edits model surfaces. That needs
the BSP writer to rebuild the surface, drawvert and index lumps (vertex-lit, `lmNum = -1`, so
no lightmap packing).

### 9. Ceiling-hung decorations for low interiors
Most of this map is 170-250u rooms, where trees don't fit and wall garlands are the only thing
that reads. Add a `ceiling_props` kind: trace up from seed floor spots and hang baubles,
mistletoe over doorways (reusing the arch finder's opening list) and short bulb strings from the
ceilings. The cage lights (`models/mapobjects/light/cage_lightn*`) are good anchors, since their
surfaces mark lit points.

### 10. Repair broken source textures
When `zin.read` fails for an image, look for a stock image with the same basename (here
`textures/snow_sd/mxrock4b_snow` in pak0). Write it under a renamed path and point the affected
shader stages at it. That fixes the indoor terrain blend surfaces that `auto_snow` doesn't
touch, without overriding the file for the original map.

### 11. Snow drifts and icicles
Outdoors along wall/floor junctions (the rocket courtyard edges, the gate road kerbs), generate
low wedge-shaped drift meshes in snow texture, using `wall_spots` plus `_sky_exposed`. Along
sky-exposed roof edges (brush top faces with a free edge), generate icicle strips. Both are
merged per 1024u cell like the arch swags.

### 12. Christmas levelshot, command map and sounds
- Levelshot / command map (`levelshots/missile_b4.tga`, `_cc.tga`): snow-tint them and stamp
  small trees and presents at the spawn and objective positions using `mapcoordsmins/maxs`.
- Sound: `gate` and `gate2` play `sound/movers/doors/door5_open.wav`. `script_replace` can
  already swap that path, but the pipeline needs a sound generator for a short sleigh-bell
  jingle wav to ship in the pk3.
