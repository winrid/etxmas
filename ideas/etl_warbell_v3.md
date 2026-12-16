# Jingle Warbell (`etl_warbell` -> `etl_warbell_xmas`)

Theme: **Silent Night at the Warbell**. It's Christmas Eve in a snowed-in mountain abbey under the
full moon. The old Warbell in the church tower doesn't summon Santa. It summons Heinrich, the
*Krampus of war*, and the Axis have his Naughty List (the Book of Death). Axis carry the List to
the altar, fix the bell mechanism and ring the Christmas bell. The Allies keep the bells silent.
The map's own climax stays as it is: when the List is delivered, the snow turns to embers under a
purple sky and a red moon. That's Krampus arriving.

Map facts used (from BSP, entities, script):
- Main castle yard ("church square") is `_road`/`_grass` at z -144, x 720..1500, y -2510..-1720.
  The church's south facade is the yard's north wall (y -1720), with gothic windows recessed to
  -1688/-1696 and a pilaster at x 1232..1264. The Abbey Main Gate (`*22`) opens into the yard from
  the west.
- Bell tower: the bell is at (1604,-1408,920). The visible bell is the `misc_gamemodel` `bell_ball`.
  The `*30` script_mover has no surfaces. The belfry has open arches north and south at z 740..920
  with a solid beam band at z 660..700 (south face y -1536, north face y -1280) between pillars
  x 1484..1508 / 1708..1732.
- Garden (behind the Garden Gate `*32`): z -132, x 2050..3040, y -2722..-2242.
- Axis spawn is an outdoor field, x 768..1024, y 1784..2256, z 352.
- The script uses **21** remapshader names, which leaves 9 slots for the santa reskins (some will be
  skipped). On map start it remaps `gfx/misc/snow -> textures/common/nodraw`: the map already has
  an `atmosphere` key that it hides, then turns into `ember` when the Book is delivered.
- Sky is the map's own `textures/etl_warbell/_sky` (night, full-moon sunshader). There's no
  `*/skybox` shader. Global fog is `textures/etl_warbell/_fog` (fogparms, via the worldspawn `_fog`
  key). The script swaps both at the climax.

## (a) Done in `maps/etl_warbell_v3.json`

1. **Snow that actually falls.** `script_replace` turns the start-of-round
   `remapshader gfx/misc/snow textures/common/nodraw` into a no-op (`snow -> snow`), so the new
   `atmosphere` snowfall shows. It still becomes embers when the List is delivered.
2. **Fixed the map's own shader remaps after the rename.** xmasify renames
   `textures/etl_warbell/*` to `textures/etl_warbell_xmas/*` in shaders and the BSP, but not in the
   script. Without the `"textures/etl_warbell/" -> "textures/etl_warbell_xmas/"` swap, the climax
   sky/fog/moon change, the moving bell cables and the green "gate open" lights would silently stop
   working.
3. **auto_snow tuned for this map.** Mountains get `_mountain` overlay 0.85. Roads and paths are
   trodden: `_road` 0.6, `floor_c04c` 0.5, `floor_c03` 0.55, with crevice bias. Roofs get
   `wb_roof_wood01` 0.85 and `town_c33` wall tops 0.75. Rubble gets `debri_m05` 0.7. `_grass` and
   the `_rock*` terrain are full snow by default.
   **Skipped:** the church nave floor (`crypt_darkfloor`, `crypt_sarcoph`, `wood_m05a_usata_dm`,
   `castle_props/castle_c15`). The church roof is a `func_static` (`*26`, it blows off at the
   climax), so autosnow treats the nave as open sky. See (b) 2.
4. **Bell tower lights.** A hand-placed garland hangs on each belfry beam band, south
   `(1608,-1539,696)` yaw 270 and north `(1608,-1277,696)` yaw 90, at scale 0.95 so it fits between
   the pillars. Wall flatness is verified at 9 points, 3u off the wall. Their bulbs bake glow into
   the tower lightmap.
5. **Church-square tree.** A decorated `tree.md3` (scale 0.75) stands in the yard's north-east
   pocket at (1380,-1845,-137), in front of the east stained-glass window. It's out of the gate
   lane and the box-cover lane, and passes `Placer.clear`. A 1.3x wreath hangs on the facade
   pilaster at (1248,-1723,300), facing the yard.
6. **More hero props.** A decorated tree in the garden's east corner at (2920,-2380), away from
   the gate-to-north path. A plain tree just NW of the Axis spawn field at (690,2430). A snowman in
   the yard's SW corner at (880,-2470), outside the Abbey Gate objective radius.
7. **Gift-wrapped gates.** The Guardhouse Gate `*20`, Abbey Main Gate `*22` and Crypt Gate `*33`
   all use `castle_door/door_c12`, which is 80-95% of their area. The Garden Gate is ivy over metal,
   so it was left alone.
8. **Red/green lantern coronas.** `entity_edits` recolours 27 of the map's 40 warm lamp coronas,
   alternating red and green, so every third lamp stays warm gold.
9. **The Naughty List.** `entity_edits` renames the Book's carry message and command-map track,
   so the pickup reads "Axis have stolen the Naughty List!". All objective announcements now carry
   the Krampus/bells story: "Jingle Warbell! Heinrich the Krampus awaits his first naughty soul!",
   "Axis have delivered the Naughty List! Heinrich is checking it twice...", gates are "unwrapped",
   and there's a "Merry Christmas from Warbell" greeting at round start.
10. **Arena:** longname `^1ETL ^7Jingle ^1War^7bell ^2X^1m^2a^1s`, a Krampus briefing and
    bells-themed win texts.
11. **Lighting.** A light cool tint `[0.95,1.0,1.1]`; the map is already a cold, dark night and
    snow brightens the floors. Glow strength 0.26 so bulbs read at night. Santa reskins are on and
    fit whatever slots are left. Arches, auto props and extra seeds cover the yard, garden,
    guardhouse road and Axis field.

Deliberately **not** used:
- `winter_sky`. It would rename the `_sky` surfaces, which breaks the script's climax sky remaps
  (`_sky -> _sky_lightning/_sky_purple`), and it would lose the full moon. A moonlit Silent Night
  suits the map better.
- `fog` is in the config, but it's a **no-op here**: it only patches `*/skybox` shaders. See
  (b) 4.

## (b) Would need new pipeline features (ranked)

1. **Rename inside text assets (bug, high).** `sound/scripts/etl_warbell.sounds` gets moved to
   `etl_warbell_xmas.sounds`, but its contents still point at `sound/vo/etl_warbell/...`, and those
   files are now under `sound/vo/etl_warbell_xmas/`. All objective voice-overs break unless the
   original pk3 happens to be loaded. The `.script` isn't renamed either; I worked around that by
   hand above.
   *Fix:* in step 2 of `xmasify.run`, run `rename()` over the text of `.sounds`, `.sps`, `.script`,
   `.objdata` and `.arena` files (latin1) before `out.add`, the same way it's already done for
   shaders. `script_replace` should then apply to the renamed text.
2. **Brush-entity roofs as cover, and snow on them.** `autosnow._sky_exposed` traces only the
   world model. Here the church roof (`*26`/`*35`) is a `func_static`, so the nave reads as
   outdoors, and the roof itself never gets snow while every other roof does.
   *Fix:* build a second trace set from the brushes of non-trigger `func_static`, `script_mover` and
   `func_explosive` models (cflags & SOLID), and treat a hit as cover. Then run the same up-facing
   surface pass over those models' surfaces (`m.models[i].firstSurface..`), so the roof gets
   `roof_c04dm` heavy snow and keeps it until it explodes.
3. **Christmas bell sounds and a carol on the gramophones.** The Warbell toll (`bell_sound`
   speaker, `sound/world/bell.wav`) and the two gramophones playing `lili_marlene_germ_cut.wav`
   are the map's signature audio.
   *Feature:* `sounds: {"<path>": {"generate": "sleighbells" | "musicbox", "notes": "..."}}`. Write
   procedurally synthesised WAVs (22 kHz mono: a bell partial series plus jingle noise bursts, or a
   music-box "Stille Nacht" from a note list) to a **new** path like
   `sound/maps/etl_warbell_xmas/bell.wav`. Then rewrite references in the `.sps`, entity `noise`
   keys and the script. Never overwrite `sound/world/bell.wav` in place: pk3s load alphabetically,
   so `etl_warbell_xmas.pk3` would override the original map's sounds too.
4. **`fog` should handle maps without a skybox.** Patch the shader named by the worldspawn `_fog`
   key (its `fogparms ( r g b ) dist`), or any sky shader (`surfaceparm sky`), not just `*/skybox`.
   Here that means a pale blue-white `_fog` and a deep-red/green `_fog_purple` climax instead of
   purple.
5. **`shader_tweaks` for map-owned shaders.** These are regex edits on one shader block by name,
   e.g. tint `_sky`'s cloud stage with `rgbGen const ( 0.8 0.85 1 )`, or make `ember` white and
   slower so post-climax "snow" reads as glittering frost. This is simpler than generating images,
   and fits the 32-slot limit because it changes existing shaders instead of adding remaps.
6. **Star of Bethlehem instead of the moon.** `full_moon.tga` is the sky's `sunshader`. Add a
   `textures` rule `{"generate": "star"}`: a procedural 8-point warm-white star glow with a soft
   halo, written over the map's own image. The climax `red_moon` could stay as Krampus' eye.
7. **Christmas bell model.** The visible bell is `misc_gamemodel bell_ball`
   (`models/mapobjects/etl_props/bell_ball.md3`), which the script animates with
   `trigger bell_ball ring`. Generate a gold-shaded copy of that md3 with a holly sprig and red bow
   (copy the source md3's surfaces, swap their shader to a generated gold metal, and merge a holly
   mesh at the crown). Point the entity's `model` key at it with `entity_edits`. The pivot is
   unchanged, so the swing animation still works.
8. **Multiple giftwrap entries.** `giftwrap` should take a list of `{shader, paper, models}` so
   different gates get different papers. Example: Guardhouse Gate red, Abbey Gate gold, Crypt Gate
   green. It could also wrap a second shader per model (`wood_m05a_usata` trim on `*20`/`*22`).
9. **Frosted pines.** The map's trees are baked misc_models (`etl_plants/tree_vil1`,
   `tempbranch02`, alpha-tested), and autosnow skips alpha shaders.
   *Feature:* write a frosted copy of the foliage image (whiten pixels near the top edge of each
   alpha island, i.e. where alpha above is 0). Redirect only the up-facing triangles of those
   surfaces to a new shader that keeps the same `alphaFunc`/`cull` lines. Optionally use
   `deformVertexes` to stay in sync with the original's wind.
10. **Placer bug: brush models with an `origin` key.** Movers like the river (`*55`), the bell
    wheels and `depot_door` store model-local bounds. `Placer.__init__` reads them as world bounds,
    so it puts avoid zones near the world origin (e.g. at (0,0,-68) for `*30`). Huge ones are now
    dropped by the size filter, but small ones still land in the wrong place.
    *Fix:* add the entity's `origin` to the model centre, or skip models whose entity has one.
11. **objdata text swaps.** `objdata_replace` would work like `script_replace` on
    `maps/<dst>.objdata`, so the limbo-menu objective texts match the story ("Seize the Naughty
    List", "Toll the Christmas Warbell"...).
12. **Stockings at the cabin fireplace.** The Axis CP cabin has a lit fireplace at around
    (-960,-3216,184), but the CP spawn points fill the floor in front of it. A new wall-hung
    `stocking.md3` (hook on +X like the wreath) could go on the mantel face via `wall_mount`, where
    it can't overlap spawns.
