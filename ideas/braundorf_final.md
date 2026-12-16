# Braundorf Xmas (`braundorf_final` -> `braundorf_final_xmas`)

Theme: the same **Christmas Eve in a Bavarian village** as `etl_braundorf_v2`, adapted to the
original 2009 final version (Brevik, reworked by Sid & Etch). This version's geometry, entities,
shaders and script all differ from the ETL remaster, so every position and script key was
re-checked against this BSP and script.

Map facts used (from the BSP, entities and script):
- The town is at x 1400-4100, y -5600..-2300. Streets are `braundorf/pave2` (z 120-320) and
  `braundorf/pave1` (z 140). Allied spawn: an outdoor platform at (2750, -5310, z 400). Factory
  District spawn (`forwardflag_wobj`, "Factory District Spawn"): (3456, -2200).
- The Main Gate square is at x 2300-3060, y -2350..-2950, z 128. North of the gate is the meadow
  (x 500-3200, y -500..-1550, z 0-300). The bunker is underground at y > 0.
  - Axis bunker spawn: x 2440-2900, y 920-1400, z 0.
  - Bunker Controls: `*26`, `*35`-`*39`, at x 1700-2150, y 1224-1700.
  - CP / CP spawn: (4800, -344, z 288). Side Door `*3`: (5500, -516).
- Building tops are flat caulk under a low sky ceiling (caulk at z 496/640). `decor.top_hit`
  skips caulk, so it lands on indoor floors and street tiles alike. That makes
  **`outline_lights` unsafe here**: it would hang strings along wall lines at indoor floor
  height. **`path_lights`** wouldn't help either: the streets are paved wall to wall, so
  there are no path edges to put posts on. Both are left off.
- The map's own textures live in `textures/braundorf/`, not `braundorf_final`, so the `textures`
  rule block never matches them. Snow comes from `auto_snow`, which handles the vertex-blended
  `grass2dirt` and `rock2grass` terrain shaders.
- `decor.find_trunks` finds 12 `braundorf/trunk` trees (meadow, east fields, one by the Allied
  courtyard), so `trunk_lights` spirals lights up them.
- 158 `corona` entities, no skyportal, has a tracemap. The script has no `remapshader`, so all
  32 slots are free for the santa reskins.
- The script uses plain messages with no colour codes. `wm_number_of_objectives 7`.

## (a) Done in `maps/braundorf_final.json`

1. **Snowy village (auto_snow).** Terrain gets full snow by default.
   - Streets (`pave1`/`pave2`) get 0.6 with crevice bias, so they read as trodden.
   - Roofs (`braundorf/roof`, `mroof_m01a`) get 0.85 / 0.8. `braundorf/mountain` gets 0.8.
   - Light snow on outdoor floors, boxes and wood decks.
   - Skipped: `alpha/` fences and trusses, glass, signs, lamps, beds and `xgrid`.
2. **Winter sky, fog at 15000, snowfall, and a cool lightmap tint** `[0.88, 0.95, 1.12]`. Fog
   is far enough out that the long meadow sightlines don't change.
3. **Gift-wrapped objectives** (only those models' surfaces are changed):
   - Main Gate `*2` (`braundorf/door_heavy`) in red paper.
   - Side Door `*3` (`swf/door_m01aswf`) in green paper.
   - The constructible Side Gate `*10` (`ametal_m02` panels) in candy stripe. Its fence alpha
     is left as it is.
4. **Hero props.** Every spot was checked with `Placer.floor` + `Placer.clear`, needs sky
   above when outdoors, and sits in a corner or dead end, not a lane:
   - Decorated tree, 0.65x, plus presents in the SW dead-end corner of the Allied courtyard
     (2230, -5470, z 320).
   - Decorated tree, 0.6x, plus two present piles on the east side of the east town square
     (3880, -3900, z 144).
   - Plain tree, 0.6x, against the west ridge wall of the meadow (600, -1100, z 288), away from
     the map tree at (769, -701).
   - Snowman on the east edge of the meadow (2950, -1250, z 128).
   - Present piles:
     - Bunker spawn: NW and SE corners.
     - Bunker Controls hall: the south end. Deliberately not next to the controls, so nothing
       hides planted dynamite.
     - CP building: two corners.
5. **Auto props.** 6 plain trees, 5 snowmen, 20 present piles, 10 candy canes, 34 wreaths and
   30 garlands. Extra seeds cover the Allied courtyard and road, the west lane, the main street,
   the gate square, the east square, the meadow and the east fields.
6. **Arches + glow + trunk lights + festive coronas.** Swags over doorways, lights spiralling
   up the 12 map trees, and lamp glows recoloured red / green / gold / blue.
7. **Santa reskins** (helmets, snowball grenades, wrapped packs).
8. **Texts.**
   - Arena: the longname becomes `Braundorf Xmas`, with a Christmas Eve briefing and new win
     texts.
   - A round-start `wm_announce` is injected before the first `wm_teamvoiceannounce`, after
     `wait 1000`, so it shows.
   - Gate, Side Door and Side Gate messages say "unwrapped".
   - The Factory District becomes "Santa's Workshop (Factory District)".
   - CP messages mention hot cocoa.
   - The spawn name "Factory District Spawn" is left alone because `setautospawn` uses it.
   - Each `script_replace` key was verified to occur exactly once.

## (b) Ideas needing pipeline work

1. **Caulk-aware `top_hit`.** If a caulk top face counted as "roof" (stop there and mark the
   cell as not visible), `outline_lights` could still work on maps with flat caulked building
   tops like this one. You'd trace upward from street level to find visible eaves.
2. **Frosted foliage.** `braundorf/tree1`, `tree2` and `plant` are alphamasked map textures. A
   frosted copy with the alpha untouched would remove the last summer green.
3. **Bunker Controls wrap with a bow.** The controls are six models with about 12 shaders. A
   multi-shader giftwrap plus a bow removed in `bunker_controls_script` `death` would make the
   final objective a giant present.
4. **Snowy command map.** Whiten `levelshots/braundorf_final_cc.tga` and the levelshot.
5. **Bunker fairy lights.** The bunker corridors use `cagelight` gamemodels (about 50). A
   coloured corona or bulb string per cagelight would make the Axis side festive without
   touching gameplay.
