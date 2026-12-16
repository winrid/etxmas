# Pirates (pirates) - Christmas Eve in the pirate harbour

Theme: the harbour town is already a night map (psky_night, lit windows, lanterns), so
the Christmas version keeps the original night sky and adds snow, cold blue light, lit
palms and gift-wrapped gates. The Axis hide "Santa's Treasure Chests" on the pirate ship.

## Built (maps/pirates.json)
- No `night`: the map is dark already. A mild `lightmap_tint` (0.92, 0.96, 1.10), dark
  blue fog at 14000 on the existing sky (`winter_sky` off), snowfall `D=2500`.
  `glow` strength 0.3 to make up for no night glow boost.
- Snow (`auto_snow`): red tile and slate roofs heavy; beach light (0.4); grass, sd_path /
  sd_road terrain and courtyard floors as overlays with crevice bias; ship decks, crates and
  wood light. Skipped: all `/ocean/` shaders (sea, shore, horizon, sewer, sewergoo; water
  must never snow), `psky`, `/editor/` (the map's own p_caulk), sd_beach_deform, canvas,
  metalcull, church/marble floors. Keys omit "pirates/" because shader names are already
  renamed to pirates_xmas when the rules run.
- `trunk_lights` on the 12 palm/temperate trunks (beach, old city, courtyard, truck
  area, behind the ship). Two short trunks under 100u are skipped.
- Giftwrap: Main Entrance bigdoor *2 red, small axis doors *1/*6 green, Allied door *18 gold.
  The Side Entrance (*4) has no visible surfaces, so it only gets a renamed track.
- Renames: Santa's Treasure Chests (gold crates), Santa's Escape Truck, Snowy Old City,
  Frozen Seaport. All 11 wm_announce lines are swapped (the Old City/CP ones use a tab after
  wm_announce, as in the original script). Every key occurs once.
- Hand props only on traced, sky-exposed floor spots at least 260u from spawns and away
  from objectives: beach corner tree and presents, old city snowman and presents, seaport
  tree (mt_floor2 at -1316,3617), snowman near the truck yard. Auto props use the same
  seeds with lower counts than river_port.

## Not built / ideas
- `outline_lights`: does not work here. The map is boxed in by its own
  `textures/pirates/editor/p_caulk` above the sky, and `decor.top_hit` only skips
  `common/` and sky, so every roof probe stops at z 1344-2304. Fix: also skip shaders whose
  name contains "caulk" (or start traces below `world_maxs` z). Then try tight regions
  over the seaport houses (-1300..-200, 2600..3300) and the courtyard (1300..2600, 2300..3000).
- `path_lights`: sd_path is the terrain blend used almost everywhere, so posts would be
  everywhere. Skipped.
- Ship masts (wood/wood_m16, x ~ -60, 500, 910, y 4880, up to z 2160): would be lovely
  with spiral lights, but `find_trunks` merges each mast with its yard arms (y 4500-5250), so
  the centreline radius breaks. Needs either a region filter or a "max_radius" for
  trunk_lights. Light lines from mast tops to the deck rails (like `tower_lines`) also fit.
- Lighthouse (lighthouse_red/yellow near 1080,-1616 and -736,5472): candy-stripe it with a
  texture rule, or put a ring of bulbs around the lamp room.
- The swinging buoy (func_pendulum *14) could be wrapped as a bauble (giftwrap it).
- Lanterns (models/pirates/ar_lamp) are too small for trunk_lights; festive_coronas
  recolours their 21 coronas instead.
- Check in game: whether the beach sd_beach snow looks too bright next to the waterline,
  and that the seaport tree on mt_floor2 does not hide anyone on the stairs.
