# Venice (venice_ne4) - Christmas Eve on the canals

Theme: Venice at dusk/night on Christmas Eve, snow on the terracotta roofs and campo
paving, coloured lights along the rooftops of the main squares, lit trees in the campi.

## Built (maps/venice_ne4.json)
- `night` (darken 0.38, blue tint, night sky, faint fog at 15000) - milder than fa_italy
  so long canal sightlines stay readable. Raise darken toward 0.3 if players complain.
- Snow: roofs (card_tile_rof1, se_rof2) heavy; er_white (the main paving, ~1400 up-facing
  surfaces) and courtyard_brick2 overlay with crevice bias. Water/canal_fog/canal_mud and
  skies are skipped explicitly - water must never get snow. Indoor tile/wood floors skipped.
- `trunk_lights` on `venice_props_c1/trunk_temperate`: 7 trees (two tall ones near the
  campo at x -2800/-1540, y ~900; island trees ~1800,3000; one at 3270,-1640).
- `outline_lights` in three tight regions: campo/health cabinets (-2900..-1300, 2000..3000),
  library/relic (3700..4900, 3700..5200), Allied spawn square (-4500..-3300, -1500..-500).
- Giftwrap: Library Doors *45 red, Side Entrance *58 green, Library Side Wall *88 gold,
  Tank Barrier *85 candy stripe, Boat Barriers *71/*92 blue.
- Renames: Churchill Rudolph (tank), Santa's Speedboat, Santa's Relic; Buon Natale texts.
- Hand trees/presents only on traced floor spots (brick/xtile) at least 260u from the
  tank and boat splines and 140u from spawns: Allied square, campo, island, boat quay,
  in front of the library.

## Not built / ideas
- Mooring poles (bricole): none found as separate brush geometry (wood_red/wood_green are
  trims), so no candy-cane pole wrapping. If a later map version has them, use
  `trunk_lights` with that shader and a red/white candy-stripe texture rule.
- Floating lantern boats / gondolas with lights in the canals (needs a new prop).
- Replace the relic model with a bauble: skipped because relic_full/relic_trans
  misc_gamemodels at the boat would no longer match.
- Ice on the side canals was rejected: boat route and swimming must stay unchanged.
- Hand prop z-values were traced against brushes only; the pipeline drops props to the
  floor, but check the campo tree in game (patch ground may sit slightly higher).
