# Special Delivery Xmas (`etl_sp_delivery` -> `etl_sp_delivery_xmas`): ideas

Theme: **"Special Delivery."** It is Christmas Eve and the Axis have hoarded Santa's presents in
their storehouse. The Allies blow the East and West Walls, take the Forward Bunker, rig the Loading
Door Controls, unwrap the Gift Vault and carry both sacks of presents to the getaway trucks.

Layout notes from the BSP:
- **Allied main spawn:** inside the train cars. The platforms are at z=-104 (x -480..-320 and
  -32..160, y -3960..-2950). The exits go up two staircases to the flanks: left at about
  (-1050,-2500) and right at about (750,-2500).
- **Stage 1:** the only big outdoor area. It is a valley at z of about -140 (grass and mud
  terrain). Two flank basins at x of about -1400 and 900 lead north around a central rock hill
  (plateau at z of about 585, (-720..-80, -2800..-2560); its north face is too steep to walk
  up) to the walls at y of about -300.
- **Forward bunker:** spawns at (-214,238). It is roofed (ceiling 168) and has two floor levels
  (48 and 8).
- **Vault:** gold at (-1162,1196/1468,88). The doors are `golddoor1`/`golddoor2` = `*52`/`*51`.
- **Axis spawn ("The Offices"):** (2758,1782,64), ceiling only 144. It has the gramophone (`grammy`).
- **Loading bay (the delivery point):** x 944..2171, y 3648..4192, floor -200, ceiling 304. The
  loading doors are `*49`/`*24` at x 1336/1576. The truck beds sit behind them, at y >4204 in
  the walled outdoor truck yard (x 512..1832, y 4230..5540, floor -260). The yard seems to be
  scenery that you see through the doors, not ground you can walk on.
- There are no landmine surface flags, so snowing the terrain changes no gameplay rule.

## (a) Done in `maps/etl_sp_delivery_v5.json`

Ranked by how much they add:

1. **Gold -> presents.**
   - `replace_models` turns both `team_CTF_redflag` items (the crates you carry) into a
     present pile (`presents2.md3`). The pile is about 90u wide and fits between the vault
     shelves at y 1086/1306/1358/1578.
   - The `wm_announce` lines are rewritten (all except "Loading Doors are closing" and
     "secured the forward bunker"): "grabbed the first sack of presents",
     "first sack of presents is loaded on the truck", "Gift Vault is now unwrapped", "the
     sleigh trucks are waiting", and the win line "Special Delivery! The Allies escaped
     with the presents!". Every string was checked against the script (13 strings; the
     "intercepted" line appears twice).
2. **Gift-wrapped Gift Vault doors.** `giftwrap` on `textures/xlab_wall/xmetal_m03l` for
   `*51`/`*52` (13 faces each, 72x136). When the Door Controls are built the doors slide open:
   the vault literally gets unwrapped.
3. **Hero tree on the rock hill** at (-420,-2730) (floor 585), `tree.md3` at scale 1.3:
   - It passed `Placer.clear` at radius 198 / height 494, and the sky is at 1344.
   - It stands above the Allied station exits as a landmark you can see across the whole
     first stage.
   - It sits on rock no one can reach, above every firing lane between the walls and the
     valley.
4. **Delivery-point scene.**
   - Present piles in the loading bay's two back corners, (1012,4114) and (2068,4114). Both
     are clear of the 136u door openings.
   - A third pile in the crate corner at (1716,3698).
   - A big `tree.md3` (scale 1.2) and a snowman in the truck yard at (1146,5332) and
     (1018,5076). You see them through the doorways when the loading doors open.
5. **Spawn presents.**
   - Forward bunker: lower level, (-440,380,8) and (40,348,8).
   - Train station: both platform heads, (-480,-2970) and (-4,-2954).
   - Axis office: a tabletop `tree_plain` (scale 0.34, 129u under a 144u ceiling) at
     (2596,1492), and presents at (2564,2004).
   - Flank pockets: a plain tree in the left flank's SW dead-end (-1518,-2408) and a snowman
     in the right flank pocket (1020,-2408). Both are away from where the stairs come out.
6. **Winter outdoors.**
   - `winter_sky` replaces the map-owned `lbsky2` skybox. There is no portal sky.
   - Fog 14000. Snowfall `atmosphere`; the map has a tracemap, so snow only falls outdoors.
   - Cool `lightmap_tint` `[0.93,0.97,1.07]`. It is kept mild because most of the map is lit
     by warm interior lamps.
   - `auto_snow` with `min_up` 0.65:
     - Full snow on the terrain (`grass_01`, `mud_*`, `rock_01`, `pebble_01`) and on
       sky-exposed wall caps (`wall03_mid_c`, `wall04_mid_c`).
     - 0.7 overlay on outdoor concrete.
     - Skipped: carpets, marble and the map-owned metal trim.
7. **Generic dressing:**
   - `santa` reskins. The map's script uses 3 of the 32 shader slots.
   - `arches`, `glow`.
   - `auto_props`:
     - 6 small trees and 5 snowmen.
     - 24 presents and 10 candy canes.
     - 30 wreaths and 35 light strings. Lights are mounted at 150; the 144u office
       rooms reject them automatically.
   - Extra seeds in the bay, the valley, both flanks, the elevator hall and the vault
     corridor.
8. **Workaround for a pipeline bug.** `script_replace` maps `models/etl_sp_delivery/` to
   `models/etl_sp_delivery_xmas/`:
   - The script remaps the loading-door warning lights with `remapshader
     models/etl_sp_delivery/dt_nolight_orange1 ...`.
   - The BSP and shader file are renamed to `_xmas`, but the script text is not. Without
     this the door lights would never switch.

## Pipeline bugs found on this map (worth fixing generally)

- **The folder rename does not reach file contents.** `run()` renames *paths* (`src` -> `dst`),
  but copies these files byte-for-byte:
  - `sound/maps/etl_sp_delivery.sps`, whose speakers point at
    `sound/etl_sp_delivery/frostbite_record_*.wav`.
  - `sound/scripts/*.sounds` (`sound/vo/etl_sp_delivery/...`).
  - `maps/<map>.objdata`.

  The gramophone and the custom VO only work while the original pk3 is also loaded. Fix: run
  `rename()` on the text of `.sps`/`.sounds`/`.script`/`.objdata`. On other maps, also patch
  the 64-byte shader names inside any shipped `.md3` that is used as a `misc_gamemodel`. Here
  that does not apply: `chat_chair_S.md3` is baked into the BSP and has no map-path shaders.
- **`auto_snow` overlay silently fails for map-owned textures.** `ShaderLibrary` holds the
  *original* shader names and image paths, but `autosnow.apply` asks for the *renamed*
  `textures/etl_sp_delivery_xmas/...`. `diffuse_image` falls back to that name, `image()`
  returns None, and the surface is left as it was. Fix: pass `src`/`dst` and un-rename before
  the lookup. Until then, map-owned textures can only use `full` or `skip`, which is why the
  wall caps here use `full`.

## (b) Would need new pipeline features

Ranked:

1. **Replace models by model path / targetname, plus a Santa sack model.**
   - `replace_models` only matches on classname, and all 46 `misc_gamemodel`s share one.
     This map has:
     - 24 decorative `goldbox_sd/goldbox.md3` in four stacks of six in the vault.
     - `axis_goldN_captured` (goldbox) and `axis_goldN_red` (`goldbox_trans_red`, the ghost
       that shows where to deliver) on the truck beds.
   - Add `replace_gamemodels: {"models/mapobjects/goldbox_sd/goldbox.md3": "...", ...}`
     that matches the `model` key (optionally filtered by `targetname`). Keep
     `targetname`/`origin` so the script's `setstate` still shows and hides them.
   - Give the ghost a translucent present: an MD3 copy whose shader uses `blendFunc add`
     and a red tint.
   - Add a `sack()` to props.py: a lathe sack with a rope tie, with present corners poking
     out of the top. Use it for both the carried item and the vault stacks.
2. **Sound replacement: a carol on the gramophone, sleigh bells at the trucks.**
   - The Axis office has a working gramophone (`grammy` speaker,
     `frostbite_record_music.wav`, toggled by `func_invisible_user *53`).
   - Generate a public-domain carol (Jingle Bells / We Wish You a Merry Christmas) as a
     22 kHz mono WAV with numpy. Simple additive synth plus a vinyl-crackle noise bed.
     Write it to `sound/xmasify/carol.wav` and point the speakerDef `noise` in the `.sps`
     at it.
   - The two `target_speaker`s at (1336/1576,4540,-200) loop `sound/vehicles/truck/truck_idle.wav`.
     Mix a sleigh-bell loop into a copy and swap their `noise` key.
   - Config: `replace_sounds: {old: new|"generate:jingle"}`. Apply it to entity `noise`
     keys and to `.sps`/`.sounds` text.
3. **Entity-key and objdata text overrides.**
   - Objective names come from entity keys: `trigger_objective_info` `shortname`/`track`
     ("Axis Gold", "Getaway Trucks") and `team_CTF_redflag` `message` ("the Axis Gold").
   - Limbo descriptions come from `maps/<map>.objdata` ("steal two crates of gold").
   - Add `entity_keys: [{"match": {"targetname": "axis_gold_toi"}, "set": {"shortname":
     "Santa's Presents", "track": "Santa's Presents"}}]` and
     `objdata_replace` (same as `script_replace`).
   - That makes the HUD, the objective popups and the limbo screen match the
     announcements.
4. **Reskin the Blitz trucks as sleigh trucks.**
   - Copy `blitz_sd/blitzbody*.md3` into `models/mapobjects/xmasify/<map>/`.
   - Rewrite the surface shader names to new shaders: red-tinted body texture and gold trim.
   - Add a generated garland along the bed rail, a wreath on the grille, and antlers plus a
     red nose at the cab front (positions from the MD3 bounds).
   - Update the entities' `model` keys. The four visible trucks only cost 2-3 extra model
     slots.
5. **Christmas loading-door warning lights.**
   - The script flips `dt_nolight_orange1/2` <-> `dt_nolight` with `remapshader`.
   - Generate `dt_nolight_orange*` replacements whose stage alternates red and green
     (`rgbGen wave square`). The "door opening" alarm then blinks in Christmas colours.
   - Same slot budget as now.
6. **`reskin_models`: giftwrap generalised to any texture.**
   - The office paintings (`func_explosive` `*6,*7,*8,*13,*15,*16,*48`, `chat/picture_05`)
     and the banners (`*32-35`, `flag_m02/02b`, alpha-blended `textures/props/flag_m02.tga`)
     could show generated winter landscapes, a Santa portrait, and red/green
     "Frohe Weihnachten" banners.
   - These textures are in the pk3's own copies of stock folders, so overwriting the image
     would leak into other maps. Instead add a new shader and re-point only those models'
     surfaces, as `giftwrap` does.
   - Config: `{models, shader, image: "generate:painting_winter"}`.
7. **Icicles and snow drifts as geometry.**
   - Icicles: find sky-exposed roof and wall-cap edges (an up-facing surface with a drop
     of more than 64u beyond its edge). Hang tapered cone strips under them.
   - Drifts: sweep low wedge meshes along wall bases where an outdoor floor meets a
     vertical wall.
   - Merge both per 1024u cell, the same way arches are.
   - The two outdoor areas here have long straight wall bases: the station walls on
     stage 1 and the bunker walls.
8. **Frosted glass.** Give the glass shaders (`sfx/glass`, `sfx/tramglass2`,
   `villwin_c12m_glass_noDW`) a frost-edge overlay stage. Again use new shader names
   re-pointed per surface, so stock maps are untouched.
9. **Festive levelshot and command map.**
   - Snow-tint the existing `levelshots/etl_sp_delivery.tga` automatically: brighten
     green/brown terrain pixels towards white and add a snowfall overlay.
   - Do the same for `etl_sp_delivery_cc.tga` (the command map). Its terrain then matches
     the white valley.
10. **Mistletoe and ribbon on objectives.**
    - Hang a small mistletoe prop above the forward bunker flag (-192,448), at the
      ceiling (168).
    - Tie a ribbon bow on the Door Controls constructible (`*23`).
    - Needs props.py models plus a "hang from the ceiling above point" placement helper
      (trace up, offset down by the model height).
