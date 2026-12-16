# Frostbite Xmas (`etl_frostbite` -> `etl_frostbite_xmas`): ideas

Theme: **"Christmas Eve at the Depot."** The Axis supply convoy is loaded with every
present in the region and leaves at dawn. The Allies unwrap the depot doors, steal the
convoy's delivery list (the Supply Documents, now sitting in a glass ornament on the
office desk) and radio it from the transmitter bunker. The map is already snowy and set at
night, so the makeover adds warm light: decorated trees, garlands and wreaths in every
spawn, and bulb glow baked into the dark interiors.

Layout notes from the BSP:
- Allied barracks: two huts at about (-4800,250) and (-4700,-400), floor -160. Each hut has a
  stove with a fire.
- Outdoors is a loop around a central rock that you can't climb (about x -3900..-2700,
  y 500..1600):
  - South field: y -700..300. The mud path runs at y -350..-100.
  - North route: y 1650..2200. The Storage Wall sits at x -2848, with the team door at
    (-2849,2116).
- The brown `_mud_path` texture is the walking route. The grey `_snow_mud` is its shoulder.
- Depot interiors:
  - Allied CP room: x -1856..-1248, y 192..800, floor 288, ceiling +220.
  - Axis barracks: x -416..128, y 1088..1888, floor 256, ceiling only +150. The gramophone
    is at (-390,1314,300).
  - Axis garage: x -1272..-448, y 992..1888, floor 0, ceiling +450.
  - Documents office: x 768..1216, y -130..450, floor 352. The desk is at x 800-840.
- The transmitter bunker is the 45-degree building at the NW corner. The Axis CP is inside
  it at (-5035,1879,-224).
- Worldspawn has **no** `atmosphere` key, so snowfall is added. The map has a tracemap.
- The sky shader is `textures/etl_frostbite/sky`, not `*/skybox`, so `fog` would never be
  applied. It is left out on purpose: grey fog on a night map would look wrong anyway.

## (a) Done in `maps/etl_frostbite_v18.json`

Ranked by how much they add:

1. **Hero trees at verified floor points.** Each spot was checked:
   - by a raw BSP trace for the floor and the ceiling;
   - with a radial clearance test at the tree's scaled radius and height;
   - for its distance from spawns, objectives and the brown walking path.

   | where | origin | scale | why there |
   |---|---|---|---|
   | Allied yard, NE corner of the north hut | (-4550,520,-197) | 1.0 | first thing Allies see; on snow, about 150u west of the path |
   | South field, against the south boundary | (-3400,-500,-155) | 1.1 | next to an existing pine; about 200u off the path |
   | Transmitter: dead-end snow pocket north of the bunker | (-4345,2315,-208) | 0.75 | "Santa's radio tree" |
   | Documents office, NE corner beside the metal cabinet | (1120,400,352) | 0.5 | ceiling +213. Kept away from the north stairs (x 840-960) and the desk |
   | Axis barracks, NE corner | (70,1730,256) | 0.35 | ceiling only +150. 190u from the nearest spawn |

   Indoor floors here are caulk-topped, so `Placer.floor` returns None on them (see b-2).
   Indoor props therefore use `"drop": false` with the exact floor z.
2. **Garlands and wreaths in every spawn, hand-placed on walls.**
   - Origins come from a raw-trace version of `wall_mount`: the wall had to be flat within
     10u across the whole width, and there could be no clip in front.
   - Garlands (`lights.md3`):
     - over the documents desk (771,160,542);
     - Axis barracks north wall, above the lockers;
     - Allied CP south wall;
     - Axis garage south and east walls.
   - Wreaths:
     - both walls of the Axis barracks;
     - CP east wall (x2);
     - garage south wall.
   - The tree and garland bulbs feed `glow`, so the dark depot rooms get warm coloured
     light pools.
3. **Main Door and Service Door are gift-wrapped.** `giftwrap` is on
   `textures/assault/adoor_m01`, models `*5` (main_door) and `*20` (service_door). On the
   service door, the frame trim, safety glass and decals keep their textures.
4. **The documents become an ornament.** `team_CTF_redflag` uses `bauble.md3`, which sits on
   the desk at (816,160,384). Once taken, the carried and dropped item is the normal docs
   model.
5. **Snowmen and presents on the snow edges:**
   - Snowmen:
     - north path, west side (-4550,1200);
     - east end of the south field beside the CP building (-2300,-450);
     - north route, west of the Storage Wall (-3250,2100). It is kept 400u from the team
       door so the door's sightline stays clear.
   - Present piles:
     - beside the south-field snowman;
     - north route by the MG platform approach (-2200,2100);
     - Axis barracks NW corner.
6. **Snowfall.** The `atmosphere` key is added; the map had none.
7. **Story text.**
   - The longname, `lmsbriefing`, briefing and both win texts are rewritten, and the
     original credits (Moonkey, kemon) are kept.
   - 11 `wm_announce` swaps. Each key is the quoted string only, so the tab and space
     differences in the script don't matter. Each was checked to occur exactly once.
   - Examples: doors are "unwrapped", the Storage Wall puts "someone on the naughty list",
     and the MG nest is "the nutcracker".
8. **Auto props, toned down and kept off the walking route.**
   - `floor_shaders` only allows `_snow`, `_snow_tiles` and the two depot concrete floors.
     It leaves out `_mud_path` and `_snow_mud`, so floor props never land on the path or
     its shoulder.
   - 7 `extra_seeds` spread decoration around the outdoor loop: the yard, the south field,
     the east field, the north path, both halves of the north route, and the transmitter
     approach.
   - Counts: 4 plain trees at scale 0.6, 4 snowmen, 18 present piles, 10 candy canes,
     26 wreaths, 26 garlands.
9. `santa` reskins and `arches` as usual. The script only remaps
   `lights_neutral/red/green` (3 slots), so `santa` has plenty of room.
   - No `lightmap_tint`: a global tint would either make the night snow yellow or make the
     interiors colder.
   - No `winter_sky` and no `auto_snow`: the map is already a snow map.

Views worth screenshotting:
- Allied yard looking NE from (-4700,0,-120).
- South field looking S from (-3400,-150,-120).
- Documents office looking NE from (850,0,420).
- Axis barracks looking NE from (-250,1300,320).
- Garage looking S from (-850,1700,80).
- CP room looking SE from (-1700,500,360).

## (b) Would need new pipeline features

Ranked by value for this map and others like it:

1. **Make `Placer` avoid zones use real distances (bug, small, unlocks indoor auto props).**
   `Placer.__init__` turns every brush model into a circle: its centre plus half the
   bounding-box diagonal, plus 160. On Frostbite this blocks a huge area:
   - `guidance_system` (`*56`, a decorative cable network that runs across the whole map)
     becomes a circle of radius 3445u at z=374. It blocks every floor between z 174 and
     574, which is every upper interior: barracks, CP room, office.
   - `world_clip` (`*43`) does the same with radius 4446u at z=748.

   So auto wreaths, garlands and presents can never reach the spawn rooms. That is why
   they are hand-placed here.

   Fix: measure the distance from the point to the model's AABB instead of its centre. Skip
   models with no drawable surfaces, models whose only content is clip, and any model
   whose AABB is larger than about 2000u. The same bug probably hits other maps with
   map-spanning `func_static` detail.
2. **Accept caulk-topped floors in `Placer.floor` / `wall_mount` (bug, small).**
   `visible()` treats any `common/` hit as invisible. Many depot floors have a caulk top
   face, and the visible floor is a separate detail surface at the same height. The Axis
   barracks floor (256), parts of the office, and the CP landing are examples.

   Fix: on a `common/caulk` hit, check the render geometry (`arches.RenderGeometry` already
   exists) for a drawn up-facing triangle within 2u. Accept the hit if there is one. Keep
   rejecting `clip` and `clipweap`.
3. **The gramophone plays a Christmas carol.**
   - The Axis barracks gramophone (`gramophone_hint`, `*42` at (-390,1314,300)) plays
     `sound/world/gramophone.wav`. It is the `record_music` speaker in
     `sound/maps/etl_frostbite.sps`. The script disables it after `wait 39414`.
   - Feature: a `sounds` config key:
     - Synthesise a public-domain melody procedurally. "Jingle Bells", "O Tannenbaum" or
       "Stille Nacht" would work, as a music box (additive bell partials with exponential
       decay, 22 kHz mono, about 40 s).
     - Write it to `sound/xmasify/carol.wav`.
     - Rewrite the `noise` line of the renamed `.sps` (it is already copied through
       `rename()`, so this is a text substitution).
     - Patch `wait 39414` to the new length. `script_replace` can already do that part.
   - Interactive, harmless, and the most "cozy depot" thing possible. A generic version
     ("replace any speaker's noise with a generated jingle") also works on other maps.
4. **Candy-cane guidance cable / multi-entry `giftwrap`.**
   - The `guidance_system` func_static (`*56`) is 1179 surfaces of
     `textures/metal_misc/metal_m04r2`. It is a cable or pipe that visually links the
     documents to the transmitter.
   - Feature: turn `giftwrap` into a list of `{shader, paper|texture, models, uv}`, with a
     `uv: "keep"` mode that keeps the original texture coordinates. Then this cable can
     use a tiled red/white candy-stripe texture and become a candy-cane pipeline from the
     presents to the radio. It is also a natural route hint for new players.
   - The same list form would let the Storage Wall shutter (`storage_wall_mover` `*10`,
     `textures/swf/door_m01aaaaswf`) be wrapped in green paper while the doors stay red.
5. **Recolour the 96 coronas red/green/gold.**
   - The map has 96 `corona` entities on its ceiling and wall lamps, in pairs per fixture.
   - Feature: `entity_set: [{match:{classname:"corona"}, set:{"_color": cycle([...])}}]`.
     It would alternate red, green and gold per fixture (round-robin by position).
   - This costs no geometry and no entity slots (they already exist). Every depot lamp
     glints festive.
   - The same `entity_set` would also enable 6 and 7 below.
6. **Objective names in the HUD.** Use `entity_set` on:
   - `trigger_objective_info` `track` / `shortname`;
   - `team_CTF_redflag` `message`.

   For example, `track: "the Delivery List"` and `message: "the Delivery List"` make the
   carry pop-up and the objective panel match the story. Keep `team_WOLF_objective`
   descriptions as they are, because `setautospawn "Axis Barracks"` in the script refers
   to them.
7. **Stockings by the hut stoves and chimney smoke.**
   - Both Allied huts have a stove with an `xflame` fire, at about (-4800,+-320,-168) and
     (-4543,+-320,-168).
   - A `stocking.md3` prop (red and white sock, hook along +X like the candy cane) hung on
     the wall above each stove would make the spawn huts the coziest spawn in ET.
   - Add a `target_smoke` with `_color 0.9 0.9 0.9` above each hut roof stovepipe. The map
     already uses 2 `target_smoke`, so this is a known-good entity. It costs 2-4 server
     entity slots, which the 357-entity map has room for.
8. **Gift-wrap the Opel Blitz trucks.**
   - The `etl_oblitz` trucks are baked misc_models, so they are world surfaces of model 0,
     at about (80..195, 880..1460, 40).
   - Feature: a giftwrap variant scoped by AABB instead of brush model:
     `{shader: "models/mapobjects/etl_oblitz/dt_oblitz_body_gr", bbox: [...]}`. It would
     paint the cargo boxes (`dt_oblitz_box_gr`) as presents and the cab red.
   - That makes them "the Christmas convoy" from the story, at no gameplay cost.
9. **Red/green blinking storage-wall indicator.**
   - The script remaps `textures/etl_lights/lights_neutral` to `lights_green` while the
     storage wall is lever-opened, and to `lights_red` when it is destroyed.
   - Feature: a `shader_patch` config that replaces a copied shader block. The idle
     `lights_neutral` would get an `animMap 1 red green` stage, so the indicator blinks
     like fairy lights until the wall state changes. This needs no new remap slots,
     because the script already references the names.
10. **Warm interiors, cold exteriors.**
    - Classify each lightmapped surface as sky-exposed or indoor. `autosnow` already has
      the sky-exposure test.
    - Then apply `lightmap_tint_indoor` (for example [1.06,1.0,0.9]) only to indoor
      lightmap texels, and keep the moonlit snow blue.
    - This is what "cozy depot at Christmas" really looks like at night.
11. **Christmas command map and levelshot.**
    - Tint `gfx/limbo` / the levelshot TGA and draw a holly border and a "Merry Christmas"
      banner with PIL.
    - The levelshot is a map-owned `levelshots/etl_frostbite.tga`. Two of them exist:
      `etl_frostbite.tga` and `_cc.tga`.
12. **Reindeer, not chicken.** There is one `etl_npc` chicken model baked at
    (-1391,84,273), next to the CP. A remap to a red-nosed variant needs a model shader
    override. Joke value only.
