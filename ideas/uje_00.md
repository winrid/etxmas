# UJE_00 (UJE map 00) -> UJE_00_xmas

## The map

- Temperate valley, 8192x8192 (z -192..1024): grass/dirt terrain hills (`textures/UJE_00/ujeterrain_*`,
  vertex-blended `XtoY` shaders on stock `temperate_sd` images), a river with a constructible
  bridge, villages (`town_wall/town_c61a` everywhere, flat roofs at z 512-552), a cafe with
  slot machines, a church/memorial, 23 temperate trees (`tree_temperate_sd/trunk_temperate`).
- Axis attack. Steal the tank at the depot (2228,-3392), refuel it with 8 fuelcans (three
  cabinets: (-1984,-3648), (2624,-576), (3376,-3496)), build the bridge (-189,888), and escort it
  to Braboheim (3072,3712). Spawns: Memorial Plane (-2528,872), Boozaka Town (-1952,-2528),
  Spinnertal (2248,-2408), Old Skool (3344,-1488), Braboheim. Neutral CP at (3560,164).
- Tank route is an `info_train_spline_main` chain of 141 points, so `path_clearance` keeps
  auto props off it.
- No skyportal. Sky is `textures/UJE_00/ujesky` (skyparms box, not named `skybox`).
- The map has a tracemap (`maps/uje_00_tracemap.tga`, lower case), so snowfall works.

## Case and texture-folder notes

- The pack mixes cases: `maps/UJE_00.bsp`, `textures/UJE_00/...`, `scripts/UJE_00*.shader`, but
  `maps/uje_00_tracemap.tga`, `sound/maps/uje_00.sps` and lower-case `textures/uje_00/...` in the
  script's `remapshader` lines. `rename()` is case-insensitive, so all of these become
  `UJE_00_xmas`.
- The per-texture `textures` rules only touch images under `textures/<source_map>/`, and that
  check (`n.startswith("textures/%s/" % src)`) **is case-sensitive**. It works here only because
  `source_map` is `UJE_00` and the folder is `textures/UJE_00/`. With `source_map: "uje_00"` it
  would silently do nothing.
- I didn't use `textures` rules anyway. They replace the shader with a plain lightmapped one,
  and the terrain shaders carry vertex-alpha blending, `surfaceparm landmine` and
  `grasssteps`/`gravelsteps`. That would break landmines and the blends. `auto_snow` keeps the
  flags. It resolves the map's own shaders via `orig_name` (`replace(dst, src)`, case-sensitive
  but consistent here), and its `textures` keys match case-insensitively.

## Done in `maps/uje_00.json`

1. **Snowy valley.** `auto_snow` gives full snow on `ujeterrain_*` (and on the stock
   `sand_disturb_bright` patches). The rock layer `ujeterrain_5` and `uje_rocks` /
   `rock_edged_smooth` get a crevice-biased overlay so the cliffs stay readable. The asphalt road
   gets a light overlay that keeps its yellow line visible. Roofs get 0.75.
2. **Skipped surfaces.** Every shader the script `remapshader`s (`sign_*`, `uje_hold*`,
   `uje_gamble*`) is skipped, because a renamed snowy copy would stop the cafe slot machines and
   signs animating. Also skipped: cafe game boards and decals (`uje_pacman`, `uje_cards`,
   `uje_dom*`, `uje_pilsje*`, `uje_goud*`, `uje_objective`), water, the cave, the visblocker and
   indoor floors.
3. **Winter sky, fog and snowfall.** `winter_sky`, fog at 12000, and a light lightmap tint. The
   map stays in daylight for Jaymod visibility (the map ships an unused `ujenightsky`; see
   ideas).
4. **Tree lights.** `trunk_lights` with pattern `trunk_temperate` (23 trunks found; `trunk_cut`
   stumps are filtered by height). Leaves get frosted through the default `frost_foliage`.
5. **Lights.** `festive_coronas` recolours the 17 coronas (church spire, depot hall, lanterns).
   `glow` is on, and `arches` drape swags over the village doorways.
6. **Candy-striped tank barrier.** The `defense1` constructible `*6` (stucco01) gets
   `candy_stripe` giftwrap.
7. **Props.** A tree, presents and a snowman near each spawn and the CP. Each spot was checked
   with `Placer.floor/clear/ok_spacing` (clear of spawns, objectives and the tank spline), sits
   on ground-level terrain beside a wall, and is not on a rooftop. Auto props are kept a bit
   lighter than on river_port.
8. **Texts.** Tank renamed to "Santa's Tank", "Candy Barrier", "the Christmas supplies", plus
   arena texts and 11 one-off `script_replace` announcements (each key occurs exactly once).

## Risks / check in game

- `santa`: the script already uses 25 of the 32 remap slots, so only about 5 slots are left.
  Expect only some of the reskins (the build prints which).
- Full snow on the blended terrain may show a seam where `XtoY` meets `ujeterrain_5` rock
  overlay.
- Check the snowman at (-69,1188) by the bridge: it stands on the riverbank below the bridge
  deck, out of the build area. Drop it if it gets in the way.
- Tree at (-1472,-2528) east of Boozaka: confirm it doesn't cover the flag approach.

## Not built (ideas)

- **Christmas Eve ceremony at night.** The script's 20:00 memorial ceremony (choir "Credo",
  Last Post, salute) plus the unused `ujenightsky`/`uje_moon` make a `night` variant natural:
  `{"darken":0.45,"tint":[0.8,0.9,1.25],"sky":true}`. It's skipped for visibility on a public
  server.
- Fuelcans as eggnog jugs: `replace_models` would only swap the `team_CTF_blueflag` model, not
  the delivered `fuel_can` gamemodels or `fuel_can_trans`. That needs a shared model swap.
- `outline_lights` on the Braboheim castle walls (region about [2400,3000,3800,4100]), kept
  tight to avoid lighting the hills.
- `path_lights` along `UJE_00/asphalt`. Skipped because the road is the tank route.
