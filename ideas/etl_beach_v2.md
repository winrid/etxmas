# Beach Invasion Xmas (`etl_beach` -> `etl_beach_xmas`): ideas

Theme: **"Silent Night on the Atlantic Wall."** It is Christmas Eve, at night (the map's own
moonlit night sky and night lighting are kept), and a snowstorm blows in off the sea. The
Allies land through the snow to steal **Santa's Naughty List** (the War Documents) and radio it
to the North Pole. The beach is white, but a dark strip of wet sand is left along the tide line.

Layout notes from the BSP:
- Sea: `water_beach_nerve`, x < -1408, surface at z=64. The seabed is `stone/mxsand0` (z -32..0).
- Tide line: `etl_beach_terrain/sanddark`, x -3840..-960. The dry beach and hill paths are `sand`.
- Allied north beach: two LCVPs (`models/mapobjects/vehicles/luv2`, clipped with `clipweap`).
  The deck is at z=84.
  - Boat A: spawns around (-2042,3350). Its long axis runs NW-SE and the stern is NW.
  - Boat B: deck x -2500..-2144, y 2010..2140. The ramp faces +x.
  - Shore spawns: (-1728..-1984, 1984..3264).
- Allied south beach spawn: a grass shelf at z~508, (-1024..-1216, -1728..-2048). The cliff is
  at x > -950.
- Axis main bunker: floor z=1152 with a 156u ceiling. The MG slit window is at x~2360,
  z 1184-1228.
- Radio room: around (3100..3500, 2990..3330, 1152).
- Documents: on a 32u dais at (3260,1664,480) in a room at x 3000..3580, y 1500..1950. The
  north platform is at z=512.
- Sea Wall breach: `*6` (func_explosive, `concrete_cammo_m01_rf` + `debri_m05`), x=1536..1568,
  y=976..1280.
- Side Door: `*40`/`*42` (invisible explosives) plus `*41` (`axisteamdoor`, `door_m01asml`).
- Every indoor bunker floor is `miltary_wall/concrete_c07bcmp`. The supply bunker is
  `assault_rock/ground_c07a`.

## (a) Done in `maps/etl_beach_v2.json`

1. **Snowy beach with a wet tide line, and the sea left alone.**
   - `auto_snow` makes the remaster's terrain shaders (`sand`, `grass`, `grasssand`,
     `rocksand`, `grassrock`, `rock`) full snow. They are map-owned and renamed to
     `etl_beach_xmas_terrain`, so only `full` works for them (see b5).
   - `sanddark` is **skipped**. The wet sand along the waterline stays dark, which reads as
     salt water melting the snow and frames the landing.
   - `mxsand0` is **skipped** too. It is the seabed under the water. The sky-exposure probe
     traces through non-solid water, so without this override the sea floor would turn white
     under the waves.
   - The water itself is skipped (liquid and non-solid).
   - `min_up` is 0.65, so steep cliff faces stay rock and only the ledges get snow.
   - Bunker roofs (`concrete_c07bcmp` where it is sky-exposed) get heavy overlay snow (0.75)
     and diamond plates 0.6. Indoor floors with the same texture are untouched (sky test).
2. **The Sea Wall is a present.** `giftwrap` on `*6`'s `concrete_cammo_m01_rf` faces (10
   surfaces) in red paper with a ribbon cross. The rubble trim stays. The announcement reads
   "The Sea Wall has been unwrapped!"
3. **The documents are an ornament.** `replace_models` turns `team_CTF_redflag` into
   `bauble.md3` on the dais. This changes the model only, so the pickup and capture logic are
   unchanged.
4. **Hero props.** Each was checked with `Placer.floor`/`Placer.clear` and kept away from
   spawns, firing lanes and the open beach:
   - A big decorated tree (scale 0.75, ~300u) at the back (south end) of the south-beach
     spawn shelf, (-1220,-2320,508). It is behind the spawn, away from the fighting, and
     272u from the nearest spawn point.
   - A snowman next to it at (-1300,-2180,505).
   - Present piles on the sterns of both landing craft, behind the spawn points. They are
     lower than the boat walls, so they can't be seen from the bunkers:
     - Boat B: (-2400,2074,84).
     - Boat A: (-2181,3489,84).
     - Both use `drop:false`, because the deck is a `clipweap` brush, which the floor finder
       ignores.
   - Presents in the documents room, on the north platform corner at (3500,1870,512).
     They are off the dais and out of the doorway line.
   - Presents in the Allied supply bunker, (1866,2192,577).
   - No hand-placed trees in the bunkers. The ceilings are 136-156u, and every open floor
     there is either a spawn cluster or a doorway sightline.
5. **Conservative auto props, kept indoors.**
   - `floor_shaders` is limited to `concrete_c07bcmp` + `ground_c07a`, so floor props
     (12 present piles, 6 candy canes) only land on bunker floors and never on the beach.
   - No auto trees or snowmen. Non-solid props would give players places to hide.
   - Wall props: 18 wreaths and 18 garlands. They hang flat on walls, so they change no
     sightlines.
   - `extra_seeds` cover the documents room, the CP room, the main bunker and the radio room.
6. **Arches** are restricted to 96-320u tall and up to 320u wide. Swags go over bunker
   doorways, but the 44u-tall MG slits and the wide beach-facing openings are never matched.
7. **Story text.**
   - The longname becomes `^1ETL ^7Beach Invasion ^1X^2m^1a^2s`.
   - Briefing and win texts tell the Naughty List story (coal for the losers). They are kept
     shorter than the originals so the arena info string stays under 1024 chars.
   - 8 `wm_announce` swaps, each checked to occur exactly once:
     - Naughty List radioed to the North Pole.
     - Walls "unwrapped".
     - List "dropped in the snow".
     - "Ho ho ho!" on the Forward Bunker capture.
     - Santa's grotto and Krampus' lair for the CPs.
8. **Atmosphere:**
   - Snowfall (the map ships a tracemap). The draw distance is 4000 for the long beach.
   - A cool `lightmap_tint` of [0.90,0.96,1.10].
   - Bulb glow at 0.25. It is slightly stronger than usual because the night lightmaps make
     garlands pop.
   - Santa reskins. The script uses no remapshader, so all slots are free.
   - `winter_sky` is **off** on purpose. It is an overcast *day* sky, and it would clash with
     the baked night lighting, the moon sunshader and the searchlights.
   - `fog` is in the config, but **today it is a no-op on this map** (see b1).

## (b) Would need new pipeline features

Ranked by value for this map:

1. **Fog/sky hooks for any sky shader, plus a night variant of `winter_sky`.**
   - The fog hook in `xmasify.run` only patches shader blocks whose name ends in
     `/skybox`. This map's sky is `textures/etl_beach/sky`, so the `fog` key does nothing.
   - Fix: append `fogvars` to every shader block containing `surfaceparm sky`. Or use the
     BSP: any shader with `SURF_SKY` whose block is in the map's shader files.
   - Then add `winter_sky: "night"`. It would keep the map's `skyparms` box and `sunshader`
     (the moon), and add one dark, slowly scrolling snow-cloud stage (`blendFunc blend`, low
     alpha, navy-grey) that dims the stars. That gives "snowstorm at night" without
     relighting the map.
   - Fog colour for night maps should be a dark blue-grey at long distance (~30000), so it
     adds depth without hiding players at beach ranges (2-4k).
2. **Entity key overrides (`entities` config).**
   - The HUD still says "Allies have stolen **the War Documents**" and the objective popup
     says "War Documents", because those strings live in entity keys:
     - `team_CTF_redflag.message`
     - `trigger_objective_info.track` / `shortname` on `documents_toi`, `allied_obj2`,
       `seawallbreach_toi`
   - Add `"entities": [{"match": {"targetname": "documents_toi"}, "set": {"track": "Santa's Naughty List", "shortname": "Naughty List"}}, ...]`.
   - The entity lump is already parsed and rewritten (`B.ent_set`), so this is a few lines.
     It also enables other per-entity tweaks, such as the `noise` key of a speaker (see b9).
3. **Icy sea.**
   - Add a map-owned copy of `textures/liquids/water_beach_nerve` (e.g.
     `textures/xmasify/sea_ice_<hash>`) and swap the shader index on the 2 water surfaces
     (BSP shader swap; keep `surfaceparm water`/`nonsolid`/`trans`, so swimming and contents
     are identical). The copy would:
     - halve the `deformVertexes wave` amplitude (choppy -> sluggish),
     - tint the ocean stage cold blue-grey,
     - add a drifting ice-floe stage: generated alpha-blended white patches, `tcMod scroll`
       very slow.
   - The sea becomes a half-frozen Channel. This is purely visual and adds no geometry. Also
     tint `waterfogvars` slightly blue.
4. **Frosted foliage.**
   - The `q3map_foliage` grass tufts (`models/foliage/grassfoliage1-3`, compiled into the
     BSP as non-lightmapped surfaces) stay green, poking out of full-snow ground. This is very
     visible on the south spawn shelf and the hill paths.
   - Option 1: set `numIndexes=0` on foliage surfaces whose base point is on a full-snowed
     surface (the grass is buried).
   - Option 2: swap them to a renamed frosted copy: the tuft image with a white tip gradient,
     alpha kept.
   - The shader must be renamed, not overridden by path. Overriding
     `models/foliage/...` in the xmas pk3 would also change every other map that uses it.
5. **`auto_snow` overlay for renamed map-owned shaders (bug).**
   - `ShaderLibrary` is keyed by source names, but `autosnow.apply` asks for the renamed
     name (`textures/etl_beach_xmas/trenchwood2`, `textures/etl_beach_xmas_terrain/...`), so
     the lookup fails. Overlay mode silently does nothing, and only `full`/`skip` work.
   - Here this leaves the outdoor trench planking (`trenchwood2`) bare. It would also allow a
     light 0.25 dusting on `sanddark` (a wet, slushy tide line) instead of skipping it.
   - Fix: pass `src`/`dst` into `apply` and look up `name.replace(dst, src)`.
6. **Stale trace cache after `auto_snow` (bug).** `autosnow` builds the mask-1 trace cache,
   then rewrites `brushsides`, and `Placer` reuses that cache. So `floor_shaders` sees
   pre-snow names and can't tell an indoor floor from a snowed roof of the same texture.
   - Fix: `m._trace_cache = None` after `autosnow.apply`.
   - Then add an `indoor_only: true` option for `auto_props` (a sky-exposure test per spot).
     That is the rule this map really wants: props in bunkers, never on the beach.
7. **Candy-cane beach obstacles (retexture by region).**
   - The wooden Czech hedgehogs and the concrete dragon's teeth on the beach are brushes.
     Re-texturing them changes no geometry and no sightlines: hedgehogs in red/white
     candy-cane stripes, dragon's teeth with snow caps.
   - Add a `retexture` rule: `{"shader": "...", "box": [mins, maxs], "new": "candy_stripe"}`.
     It would swap the shader index for world surfaces inside the box, regenerate per-face
     st like `giftwrap`, and also update brush sides (footsteps).
   - The same mechanism would cover several `giftwrap` entries at once: the Side Door `*41`
     (`door_m01asml`) in green paper, and the barracks crates `*27/*28` (`cwood_c10`).
8. **Landing craft as Santa's sleighs.**
   - `models/mapobjects/vehicles/luv2` is only used by the four LCVPs.
   - Add a `retint` rule for non-own shaders: copy the diffuse image, tint it sleigh-red with
     a gold trim band, write it under a new map-unique name, and swap the shader index.
   - Garlands could then run along the gunwales (z~155), using `wall_mount` against the boat
     sides. Their bulbs would also get baked glow on the wet sand.
9. **Jingle sirens.**
   - The alarm (`siren_relay` -> `alertentity sirens`, which fires when either wall is
     breached) plays `sound/world/siren.wav` from the map pk3.
   - Generate a short sleigh-bell loop to `sound/xmasify/sleighbells.wav`. Then, with entity
     overrides (b2), point the siren `target_speaker`s' `noise` key at it.
   - Don't override `sound/world/siren.wav` by path: other maps use it.
10. **Red/green twinkling bunker lights.**
    - `textures/etl_beach/redlight` (84 surfaces) is map-owned. Add a `shader_patch` rule
      that rewrites its additive stage to `rgbGen wave noise`, alternating red/green between
      two renamed copies (assigned per surface by index parity, a BSP shader swap).
    - It needs no remap slots.
11. **Coloured searchlights.**
    - The three beams (`textures/sfx/beam_dusty2`, 3 surfaces) can each get a tinted
      map-owned copy (red / green / white) through a per-surface shader swap. Only the beam
      colour changes; the beams stay where they are.
12. **Snow caps on sea-wall and bunker parapets.**
    - Narrow, sky-exposed brush tops (sea wall, trench revetments, sandbag lines) fail the
      surface-centre probe.
    - Fix: a generated thin snow-cap mesh along exposed top edges, merged per 1024 cell. It
      would be at most 4u high, so it can't affect sightlines over the parapets.
13. **Levelshot.** Take a snowy screenshot of the beach and landing craft after the first
    build and set `levelshot`. This needs no new feature.
