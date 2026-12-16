# Jingle Warbell, original (`warbell` -> `warbell_xmas`)

Theme: the same **Silent Night at the Warbell** story as `etl_warbell_v3`, moved to McNite's
original pre-ETL map. It's Christmas Eve in a snowed-in mountain abbey. The Warbell's toll
doesn't call the Wargod tonight. It calls Heinrich, the *Krampus of war*, and the Axis carry his
Naughty List (the Book of Death) to the altar. The Allies keep the bells silent. As the user
asked, there are light strings on the castle and glowing posts along every road.

Map facts (from this BSP, entities and script; the ETL coordinates do **not** carry over):
- Own textures are `wb_*` folders (no `warbell` in the names), so no texture-rename script fix is
  needed. The script only uses 2 `remapshader`s, which leaves plenty of santa slots. There is no
  snow remap and no sky remap.
- Sky is `textures/wb_t/wb_skylow2` (overcast wurzburg clouds plus a `wb_moon` sunshader). There's
  no worldspawn `_fog` and no `atmosphere`, but the map has a tracemap.
- Roads are terrain brushes. Traced top shaders are `wb_t/wb_road` (566 cells at 64u),
  `wba_grassroad` (205), `wb_path` (44) and `wba_grasspath` (43). `wb_pavement` is the abbey yard
  and is left out of path lights.
- Gates: Guard House Gate `*24` (`wood_m12a`), Abbey Main Gate `*20` (`metal01` + `wood_m12a`),
  Crypt Gate `*35` (`wood_m16cm`), Garden Gate `*22` (metal bars, left alone).
- Spawns: Guardhouse (-2705,-124,504), Axis start (785,1848,419), Monastery (Allied,
  2622,-2001,75), CP (-964,-3460,224). Altar (2580,-1408,96). Bell tower top z ~950-1017 around
  (1500..1770, -1550..-1340).

## (a) Done in `maps/warbell.json`

1. **Castle lights (`outline_lights`).** Eight tight regions: the abbey/church/bell tower (split
   in four so the crypt stairwell rim at x 1140..1268, y -2168..-1848 doesn't get a floor-level
   string), the guardhouse (split to drop the rock cliff at x > -2130 on the south edge and
   x > -1700), and the two Axis-start buildings (split to avoid a road edge at (950..1200,
   1850..2040)). I re-traced the edge points: about 960, all roof_01 / stone / wood wall tops, with
   no terrain or road left. The bell tower crown is included.
2. **Path lights.** The pattern is `wb_t/(wb_road|wba_grassroad|wb_path|wba_grasspath)$`, with
   post_spacing 200. The test run gave 108 posts and 48 strings along the main valley road,
   guardhouse road, CP track and garden path. No post is within 120u of a spawn point.
3. **Trunk lights** on the baked `tree_temperate_sd/trunk_temperate` trees.
4. **Night.** darken 0.7 with a blue tint (milder than the default 0.4, because the map is already
   dim dusk and the server is competitive). It uses a starry night sky and dark-blue fog at 11000.
   Snowfall comes from `atmosphere`. Glow is 0.26 so bulbs bake light into the walls.
5. **auto_snow** tuned for the `wb_*` set. Roads, paths and pavement get overlays with crevice
   bias. Roofs (`wb_b/roof_`) get 0.85 and rock 0.8. Candles, wax, skyline, riverbed and cave sand
   are skipped. Grass is full snow.
6. **Gift-wrapped gates:** Guard House red, Abbey Main gold, Crypt green.
7. **Hero props.** Each spot was checked with `Placer.floor`, `clear` and `ok_spacing`:
   - decorated tree and presents in the abbey yard's NE corner (1360,-1896,-160)
   - decorated tree and presents in the Monastery courtyard (3078,-2169,32)
   - plain trees east of the Axis-start building (1289,1680) and north of the CP (-984,-2888)
   - snowmen in the guardhouse meadow (-2205,-904) and at the CP (-1224,-3176)
8. **Festive coronas** (83 lamps), santa reskins and arches. Auto props are seeded in the yard,
   monastery, Axis field, guardhouse, CP and roads.
9. **Story texts.** The Book is now the Naughty List (carry message, track and shortname), and 27
   `script_replace` keys each occur exactly once in the script. Gates are "unwrapped". "Heinrich
   the Krampus awaits his first/second/third naughty soul" replaces the Wargod lines, "Jingle
   Warbell!" plays when the bell tolls, CP messages mention cocoa, and a "Merry Christmas from
   Warbell" greeting plays at round start. The arena has a new longname, briefing and win texts.

## (b) Ideas for later

1. Hand-placed garlands on the belfry beam band and a wreath on the church facade. That needs
   a `wall_mount` scan of the tower faces around (1600,-1400,700).
2. A sleigh-bell / music-box version of the bell toll (`bell1toll` speakers), as in the ETL notes.
3. A gold, holly-trimmed `openbook_glow.md3` on the altar for the delivered Naughty List.
4. `objdata_replace` so the limbo objective texts match the story.
