# Resurrection: Christmas ideas

Theme: **"The Ghosts of Christmas Past."** The original story is a rainy night raid on the haunted
Kreiger mansion, where Kreiger reads passages from the *Book of the Resurrection* to raise undead
Axis soldiers. Lt. Johnson's last transmission breaks off at "It must be performed when...". The
Christmas twist finishes that sentence: the last passage must be read **at the stroke of midnight on
Christmas Eve**. The map already has flying ghosts (`flyghost` movers), so it reads as a dark
*Christmas Carol*. The Book becomes the **Book of Christmas Past**, the raft becomes **Santa's Raft**,
and every door the Allies blow is a present. The rain turns to snow. The night sky, the moon and the
lightning stay.

Map facts used (from `entities.txt`, BSP traces, ASCII floor plans and the pipeline's `Placer`):

| area | where | floor z | notes |
|---|---|---|---|
| Allied boathouse spawn | deck x -4410..-3930, y -1440..-600 | 304 | spawns are inside a small hut (x -4290..-4060, ceiling +152); the deck around it is open to the sky |
| Front yard / Main Gate | x -2560..-1700, y 270..590 | 400-430 | gate leaves `*44`/`*45` (hinges at x -2387 / -1949, y 628); gate controls `*24` at (-2470,430) |
| Inner courtyard | x -1500..-760, y 250..1500 | 434 | open sky; a covered arcade runs along the west side, a deep drop lies east of x -760, and stairs go down at about (-1450,280) |
| Forward room (flag) | x -460..230, y 1514..2306 | 482 | ceiling 272; Allied and Axis spawns line the walls |
| Mansion great hall | x 406..1533, y 519..2439 | 482 | 720 high atrium in the middle, balconies (ceiling 270) at the corners, central block at x 1105..1533 / y 1129..1671 |
| Axis upstairs spawn | x 1850..2740, y 2500..2720 | 890 | ceiling 160-192, cluttered: no hero tree |
| Graveyard | x 4250..4950, y -800..1000 | 75-125 | Crypt Gate constructible `*144` at x 4614 |
| Mausoleum (Book) | x 6300..7190, y -450..550 | -390 | Book pedestal at (6974,47,-294) on a raised platform (-340); ceiling about 400 |
| Catacombs | y about 1290, x 2600..7000 | -290..-370 | ceiling 80-166 |
| Cave exit spawn | about (-6530,1330) | -100 | cramped |

## (a) Done in `maps/resurrection.json`

1. **Rain becomes snow, night kept.**
   - `atmosphere` is swapped from `T=RAIN` to the standard snow string. The map ships a tracemap,
     so no snow falls indoors.
   - `winter_sky` is off. The moonlit `rivr_nightsky` with its scrolling clouds and lightning
     flashes is the map's identity.
   - `lightmap_tint` `[0.94,0.98,1.10]` gives colder light.
   - `fog` `[0.13,0.15,0.20,3192]` is a slightly lighter, bluer "snow haze" than the original.
     The map already has a worldspawn `_fog` global fog (`textures/radar/fog`, colour 0.094/0.098/0.125
     at 3192) and `farplanedist 3192`, so the distance stays at 3192 to hide the far-plane cut.
2. **Book of Christmas Past storyline.**
   - `entity_edits`: the flag `message` becomes "Book of Christmas Past", the book objective
     becomes "Christmas Book", and the Main Gate, waterway door and catacomb door become "gift-wrapped".
     The Crypt Gate becomes "candy-striped" and the Raft becomes "Santa's Raft".
   - Spawn names (`axis hellspawn`, `Forward Spawn`, ...) are left alone because the script calls
     `setautospawn` with them.
   - The arena longname, briefing and win texts tell the midnight-ritual story.
3. **Script announcements.** 16 exact-string swaps, each checked to occur exactly once in
   `resurrection.script` (CRLF):
   - gate, waterway and catacomb breaches say "unwrapped";
   - Book escape: "Ho ho ho! ... Christmas is saved!";
   - Forward room capture/reclaim: presents jokes;
   - CP lines: elves, cocoa and coal;
   - bridge, dock and crypt gate lines.
   A "Merry Christmas from the Kreiger mansion! Stop the midnight ritual!" banner is injected
   after the unique `accum 4 set 0 // flag for firing sequence` line in `game_manager` spawn.
4. **Gift-wrapped objectives** (`giftwrap`):
   - Main Gate leaves `*44`/`*45` in gold (their `mtldrk0` faces).
   - Gate controls `*24` in red (`mtldrk0` only, so the `panel_tram3` control panel stays readable).
   - Waterway door `*47` in green.
   - Catacomb door `*50` in blue.
   - Crypt Gate constructible `*144` in candy stripes.
   - Axis-side swing doors `*48`/`*49` in red, and `*84`/`*139` in green.
   - Left alone: the secret bookcase door `*29`, because wrapping would give it away; the fallen
     catacomb door debris `*51`; and the breakable windows.
5. **Hero props.** Every spot was checked with `Placer.floor` and `Placer.clear` at the tree's
   real footprint (radius = 152 x scale, height = 380 x scale).
   - Boathouse deck: a tree x0.55 in the SW deck corner (-4330,-1370), off the path from the hut
     to the east exit.
   - Forward room: a tree x0.5 in the NE corner (92,2194) under the 272 ceiling, with presents
     beside it.
   - Mansion great hall: a tree x0.75 against the west wall under the 720 atrium (590,1494), with
     presents. The wall behind it is solid (no door).
   - Inner courtyard: a tree x0.7 in the SE corner (-900,330) and a snowman at the south wall.
   - Graveyard: a tree x0.8 in the NE nook (4662,764) and a snowman among the tombstones in the
     SW (4380,-640).
   - Mausoleum: **twin trees x0.7 flanking the Book's platform** (7000,440) and (7018,-330), with
     presents on the approach. This is the money shot: the Book under the Christmas trees.
6. **Snow tuning** (`auto_snow.textures`):
   - Terrain blends (`hauntedfront/terrain_*`, `haunted/terrain_*`, `terrain/dirt_m03` mud) get
     full snow.
   - Rock, rubble, roofs, straw, courtyard tiles, asphalt, graveyard stone trims, docks and planks
     get overlay snow.
   - Skipped: the rain-water surfaces (`rs_waterrain`, `rs_waterripple`, waterfall, splashes),
     fog volumes, ghosts, flicker and flash shaders, blood carpets, spiderwebs, graffiti,
     pictures, tyres, flesh, and all `models/`.
7. Also on:
   - `santa` reskins (the script uses no `remapshader`, so the full budget is free);
   - `festive_coronas` on the map's 31 coronas;
   - arch swags, bulb glow baking (radius 170, strength 0.24, as on the Adlernest night map);
   - `auto_props` with modest counts;
   - 18 extra seeds covering every area in the table above, plus the basement cabinets, dining
     room, dock and catacombs.

### Check in the screenshots
- **Fog:** the map now has both its BSP global fog and the new sky `fogvars`. If distant
  geometry looks too dark or double-fogged, drop `fog` (or raise its distance). If the far plane
  shows a hard cut, lower the distance.
- **Courtyard tree** (-900,330): about 150u from the deep drop east of x -760. Make sure it does
  not crowd the walk along the edge.
- **Great hall tree** (590,1494): it narrows the west part of the hall to about 400u. Scale it
  down to 0.6 if it feels in the way.
- **Main Gate leaves** are 512u tall, so the gold wrap is very visible. Check it still looks
  right with the gates swung open.
- **Snowfall** inside the mansion's open atrium and courtyard arcade depends on the tracemap.
- **Mud:** dirt_m03 full snow also applies under sky openings inside the catacomb and cave
  entrances. Switch it to overlay 0.7 if that looks wrong.

## (b) Would need new pipeline features

1. **Rewrite the global fog volume's shader.** The `_fog` global fog points at stock
   `textures/radar/fog`. A `global_fog: [r,g,b,dist]` option could write a per-map fog shader and
   repoint the fogs lump at it, giving one clean snowy-night fog instead of stacking sky `fogvars`
   on top.
2. **Ghosts of Christmas Past, Present and Yet to Come.** Re-texture the four `flyghost` movers
   (`rivr_ghost5`) and the `rivr_ghost2` sprites as Christmas ghosts, for example a pale Santa
   silhouette or a ghost with a scarf. That needs a `retexture` rule for stock shaders the map
   uses, or a generated replacement texture.
3. **Midnight bell.** At the Book steal, play a church-bell "midnight" chime. The map already has
   a `gclock` speaker and a clock texture (`rivrstyx_metal/clock`). This needs sound generation
   or a sound swap, plus a `script_replace` to `playsound`.
4. **Pentagram becomes a snowflake.** The `pentagram` script_mover on the raft (`*119`) and any
   pentagram decals could become a big snowflake. This needs per-model retexturing with a
   generated snowflake texture.
5. **Zombie Santa skins.** The map's optional `z_resurrectionskin` turns the Axis into zombies.
   An undead-Santa variant of the `santa` helmets for the Axis only would need team-specific
   remaps.
6. **Christmas dinner.** The dining room has `props_chair_hiback` entities around (1700,-300)
   but no table brush. A generated festive table (cloth, roast, candles) model would sell it.
7. **Candles in the windows.** Swap the flickering `litwindow` / `flash_litwindow` shaders for a
   warm candle-in-window glow with a red bow.
8. **Frozen river.** The raft river could get thin ice floes (animated `rs_waterrain` copy with
   ice chunks) while staying water for gameplay.
9. **Objective limbo text.** `maps/resurrection.objdata` and the limbo objective descriptions
   still describe the Book of the Resurrection. They need an `objdata_replace` like
   `script_replace`.
10. **Graveyard tombstones in snow.** The tombstone `misc_model`s are compiled into the BSP as
    `models/mapobjects/tombstones/*` surfaces. Snow caps need `auto_snow` to handle model
    surfaces with up-facing tops, which are skipped today.
