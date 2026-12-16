# Supply Depot 2 Xmas (`supplydepot2` -> `supplydepot2_xmas`): ideas

This is the original ginc Supply Depot ("fixed / spawnfix" v2), played on the FA Jaymod server.
Theme: **"Santa's Gold"**, a sibling of the ETL remaster's "Golden Present". It is Christmas Eve.
The Axis have parked their gold under the crane like one giant present. The Allies drive the truck
through the snow, unwrap the gates, hoist the gold and get away before morning.

Layout notes from this BSP (all checked with traces, none copied from the remaster):
- Allied spawn: barn, centroid (-2176,-174,24). The barn spans about x -2380..-1950, y -260..400,
  with its roof at z 288-384.
- Truck spline `truckpath0..115` (116 points): north up x=-2272, east along y=2368 through the
  Forward Bunker Gate (`*1`), south on x=1184, through the Depot Gate (`*3`, 576..832,-328), round
  the depot ring road ((-96,-1024) -> (64,-2176) -> (1376,-1824) -> (1376,-1056)), then out to
  y=1376 and east to the CP yard.
- Axis depot spawn: underground at z=-160 around (480,-1824). Forward bunker spawn: upstairs at z=240.
  Allied CP spawn: (2394,744,248). CP hut: (2432,924,224), roof about z 384-480.
- The gold is `goldcrate` (script_mover `*17` with `model2 goldbox_sd/goldbox.md3`, modelscale 2)
  plus `truckcrate` (a misc_gamemodel goldbox). It is **not** a brush, so `giftwrap` can't wrap it.
  That is why the remaster's "wrap `*36`/`*39`" idea doesn't carry over.
- 15 baked `tree_temperate_sd` misc_models (`trunk_temperate`), for example (-1636,720),
  (2354,433), (946,1360), (1149,64) and (-707,-288). `trunk_lights` finds all 15.
- There are no corona entities, so `festive_coronas` is on but recolours nothing. Sky:
  `skies_sd/sd_siwasky`, no skyportal. The map has a tracemap, so snowfall works.
- The script has no `remapshader`, so `santa` gets the full slot budget.

## (a) Done in `maps/supplydepot2.json`

1. **Gift-wrapped objectives** (brush-model shader swaps, no remap slots used):
   - Forward Bunker Gate `*1` is wrapped in red paper (`mdoor_c03` faces only).
   - Depot Gate `*3` is wrapped in green paper. Its `s_generator01` faces stay as they are.
   - The East and West Depot Walls `*10`/`*11` are wrapped in gold paper (`concrete_c05`, 2
     faces each), so the dynamite walls read as "presents to unwrap".
   - The Depot Fence constructible `*16` (`cwood_c10`) gets candy stripes. The construction
     shader still applies while it is being built.
   - The crane rope `cranearmz2` (`*34`, 4x4x128, `mroof_m01a`) is candy-striped.
   - The objective tracks are renamed to "the gift-wrapped ... Gate", and the truck to
     "Santa's Truck".
2. **Snow that keeps mine rules readable.**
   - `ginc/grass1_mines` and `grass2_mines` are the only landmine surfaces, and they go full snow.
   - `radar/road` and `radar/borderroad` are skipped, so the truck road stays brown:
     **white = mineable**.
   - `dirt3` (not mineable) only gets a 0.25 dusting.
   - Roofs, crates, wood, grating and girders get the usual overlays.
3. **Hero trees** at traced floor points. Each passed `Placer.clear` at full height, is at least
   270u from the spline and at least 290u from the baked trees, and sits in a wall corner (8-way
   wall traces):
   - Decorated tree, scale 0.9, in the grass pocket east of the barn, (-1676,328,0).
   - Decorated tree, scale 0.75, in the depot NE inner corner, (1476,-620,0). This is the tree
     the Axis keep their present under.
   - Plain tree, scale 0.65, in the CP yard corner, (2016,524,192).
   - Plain tree, scale 0.65, in the dead-end pocket north of the forward bunker, (124,2828,-128).
4. **Presents in all four spawns**, in corners at least 134u from any spawn point:
   - Barn: (-2340,154,0) and (-2364,-38,0).
   - Axis bunker: (820,-1664,-160) and (868,-1964,-160).
   - Forward bunker corridor ends: (-275,2060,240) and (-275,2684,240).
   - CP spawn: (2230,760,192).
   - Forward pocket: (40,2780,-128).
5. **Snowmen** at (-1860,-110,0), next to the Allied spawn, and (2596,396,192), in the CP yard
   watching the getaway.
6. **Lights:**
   - `trunk_lights` spirals bulbs up all 15 existing trees.
   - `outline_lights` lines the barn eaves, the CP hut roof and the depot main building and
     crane gantry. The regions are tight, taken from a 64u height grid.
   - `path_lights` puts gold bulb posts every 220u along the outer edge of the road
     (`radar/(border)?road`). They are client-side gamemodels and non-solid, so they don't
     block the truck or players.
   - Arch swags, wall wreaths and garlands, plus the `glow` bake.
7. **Atmosphere.** Winter sky, snowfall, a mild cool tint [0.90,0.96,1.10] and fog at 17000u,
   so long sightlines are unchanged. There is no `night`: the bunkers are already dark, and on a
   public server visibility matters more.
8. **Text.** New arena longname, briefing and win texts (ginc credited). 16 `script_replace`
   swaps, each checked to occur exactly once in the CRLF script. They include a "Merry
   Christmas" `wm_announce` added after the opening voice-overs in `game_manager` spawn.
   Objective names stay recognisable.

## (b) Would need new pipeline features

1. **Gold as a giant present.** Add a `gift_box.md3` prop roughly the size of the goldbox at
   scale 2, and set it as `model2` on `goldcrate` and as `model` on `truckcrate` (entity_edits
   can already do this once the model exists). Combined with a `replace_gamemodels` option this
   would also cover decay, delivery and bremen.
2. **`avoid_paths`** with real truck half-width capsules, so more auto trees can be placed
   along the valley and the ring road.
3. **Lights on the truck** (`*7` with `model2 blitzbody.md3`): a tag-attached light string, or
   a twinkle remap of the body shader.
4. **Crane hook block.** `cranearmz` (`*33`, `mroof_m01a` + `ametal_m03dm`) could get
   gold paper, but `giftwrap` with a shader filter can't take a different paper per shader
   inside one model without a second entry, and its mroof faces are tiny. It is low value.
5. **Christmas radio.** The map has `radiomusic` speakers at (832,-320,224) and
   (-160,2544,256). Swapping their sound file for a generated jingle would need a `sounds`
   config key that rewrites the sound script / speaker noise.
6. **Icicles on the barn eaves**, along the same edges `outline_lights` finds.
7. **Snowy levelshot** after the first build.
