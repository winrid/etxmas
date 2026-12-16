# Teuthonia Xmas (`teuthonia_final` -> `teuthonia_final_xmas`): ideas

## Theme: "Snow on a desert town at night"

Teuthonia is a Goldrush-style desert town (egypt_sd textures, palms, a bank with a gold vault, a
Jagdpanther, a truck escape). It is not a snow map: there are no snow shaders, and the screenshots
show sand, stucco and palms. It is already lit as a night map, with a starry sky, lanterns and
lit windows. So the config:

- uses `auto_snow` (overlay) on the terrain (`terrain_example/ter_rockmud`, which covers the
  courtyards), the sandy dirt, the pavement and the roofs. Carpets, canvas, water and the depot
  carpet are skipped.
- uses a mild `night` (`darken` 0.85, slightly blue tint) instead of the full 0.4. The map is
  already dark, so the full setting would make it unplayable. It still gets the night sky and
  fog, plus the extra glow boost for the bulbs, which suits the lantern-lit lanes.
- uses moderate snowfall (`D=2500`), `trunk_lights` for the 10 palms, `festive_coronas` for the
  12 coronas, and `arches`, `glow` and `santa`.
- adds `outline_lights` over the bank square and the truck yard (700,1000)-(2700,3500), with
  `min_drop` 150. Check in game that this region isn't too busy.

## Hand placed (all traced with `Placer.floor` / `clear` / `ok_spacing`)

- **Allied spawn courtyard tree** (-2394,3800,-184), scale 0.7. It stands against the courtyard's
  north wall, about 400u north of the spawn points (spawns are at x -2419..-2109,
  y 3123..3416). It passed a clear check at r=120, h=280.
- **Truck yard tree** (2330,2564,-320), scale 0.7. It sits against the east wall south of the
  truck, and it passed the spline clearance.
- **Tank depot plain tree** (-912,-818,64), scale 0.6. It is on sandy ground against a south
  wall, about 670u from the Jagdpanther spline.
- **Presents in the bank vault**: two piles on the wood floor at (1845,1402,-256), in the NE
  corner, and at (1685,1402,-256). They are about 130u from the gold crate, out of the walk
  line.
- **Presents at palm bases**: 9 piles 64u from the trunk bases (the bases came from the
  `palm_trunk` surfaces): the town (-1754,1980), the truck yard (2135,3301), (1499,3165) and
  (1120,3209), the depot side (1317,-882), (557,-1274) and (853,-1242), and the Jagdpanther
  yard (-964,198) and (-1183,-20). The palm at (-306,93) had no clear spot.
- **Snowman** in the allied courtyard's NE corner (-1860,3180,-184).
- **Giftwrap**: the main bank doors `*18` (`func_explosive bank_door1`, door_c01 faces) in red,
  and the bank backdoor `*63` (its door_c01 faces) in green.
- **Text**: Santa's Gold (flag message and objective track), the gift-wrapped doors, a
  Christmas greeting at round start, and sleigh-themed announcements. Each `script_replace`
  key occurs exactly once in the script (checked).

## Rejected / not done

- The Axis spawn is an underground cellar (spawns at x 508..1310, y 3800..4100, z -286). The
  only clear tree spot (800,4120) sits right at the spawn line, so I skipped it. Auto
  wreaths/lights may still decorate the walls.
- No tree in the bank vault: no spot was clear for r=80.
- A replacement gold model (bauble) is left off. The crate is carried and shown on the truck,
  so keep the stock goldbox.

## Future ideas

- Lanterns recoloured red/green (the `cage_lightn` / `bel_lampm_gm` models are used a lot) would
  suit this lantern-heavy map well.
- Wrap the Tank Barrier constructibles as presents once they are built.
