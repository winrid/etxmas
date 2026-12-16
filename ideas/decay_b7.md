# Decay Xmas (`decay_b7` -> `decay_b7_xmas`): ideas

## Theme: "Santa's Gold"

Decay is a gold-heist map: the Allies steal the access codes, radio them in to open the main gate,
blow the generator and carry two gold crates from the vault to a getaway truck. The Christmas version
keeps that plot. The gold becomes Santa's Gold, the access codes are radioed to the North Pole, the
gates are gift-wrapped and the truck is Santa's getaway truck.

Look: a snowed-in ruined town under an overcast winter sky. The map's own sky is a smoky sunset
skybox (`textures/sky/decay`, no skyportal), so `winter_sky` replaces it and carries the fog.

I decided against `night`. `darken` scales every lightmap (bunkers included), and Decay's
interiors (vault, locker room, garrison, tunnels) are already dim in the baseline shots. On a
competitive Jaymod server that would hurt visibility. See (b) for a softer version.

Layout (from a traced top-down of the BSP, using a solid-only mask, because the map has
`common/clip` ceilings at z 645/828 over the whole outdoor area that hide the sky from normal traces):

- Allied Camp spawn (3784,514), under a low tent (ceiling 137u).
- Lamp avenue (x 4604-5052, two rows of coronas) east of the camp.
- Ruined town, roofs `town_roof/roof_c03a`, between x 1500-3800 and y -2100-1800.
- Forward Flag yard (148,-305) and forward spawn building (-425,782). Big roof at -1100..1100, 400..1750.
- Side Entrance (-1116,1439), side gate `*10`. Neutral CP (-900,2300). Locker Room (-349,2237).
- Vault: generator `*15` (1030,3200), vault doors `*18/*19` (840,4068) and `*48/*49` (1370,4423),
  gold at (1375,4301) and (1376,4132).
- Axis Garrison (2941,3980), indoors. Getaway truck bed triggers x 3321-3474, y 2532-2627.

## (a) Done in the config

1. **Hero trees, each against walls on at least one side.** I found every spot with a
   clearance search (vertical clearance at the full tree height, a radius ring at 3 heights, flat
   ground under the rim) and scored them by nearest walls.
   - Allied Camp (3244,390), scale 0.75, facing the spawn. Walls W 107 / SW 151 / NW 192, open east.
     It's 540u west of the spawn centroid, so the spawn exits stay clear.
   - Forward Flag yard (432,284), scale 0.65. Walls W 136, S 132, SW 186. About 650u from the flag
     and off the spawn-to-flag line.
   - Town square (2248,-1244), scale 0.65, on the east edge of the square (E 200, SE 135).
   - Lamp avenue (4938,592), `tree_plain` 0.6, hugging the east wall (E 97).
2. **Gift-wrapped doors.** Side gate `*10` in red and main gate `*99` in gold (`mdoor_c03` faces only;
   the snowy metal frame stays). Outer vault doors `*18/*19` in green and inner vault doors
   `*48/*49` in candy stripe (the `swf/door_m01swf` faces). These are all moving/destructible brush
   models, so collision is unchanged.
3. **Present piles at the objectives.** One in the nook east of the inner vault door (1551,4504;
   walls E 60 / NE 84 / SE 84). One in each of two Garrison room corners. Two by the truck at
   (3744,2521/2649), against the west wall about 270u east of the truck-bed triggers.
4. **Snowmen.** One at the Side Entrance approach (-944,1547, a nook with E 95 / SE 90). One on the
   town grass (1614,-404).
5. **Lights.** `outline_lights` on the two roofed regions (forward-spawn block and the town).
   `path_lights` along `radar/road` (the road from the camp through the town to the side
   entrance). `trunk_lights` on the `tree_temperate_sd` trunks (18 trunk surfaces). `festive_coronas`
   recolours all 44 lamp glows, including the two lamp rows on the avenue. `glow` is 0.24 / 170u.
6. **Snow.** `auto_snow` with overlay presets on the grass (0.85), roofs (0.85), roads/gravel (0.6),
   rubble and rock. Snow textures, mesh, canvas, decals and the indoor `xlab_floor` are skipped.
   Snowfall is `D=3000` (the map ships a tracemap). Fog is set at 14000 so it never shortens
   real sightlines (the map is about 8300u across).
7. **Text.** Santa's Gold on the crates and the objective info, North Pole Access Codes, the
   radio to the North Pole, Santa's getaway Truck, and 11 announcement swaps. Every key occurs exactly
   once in the script. I left the two duplicated strings ("The Allies have secured a gold
   crate!" and "The Axis have intercepted the stolen gold crate!") alone because each appears twice.

## (b) Not done / for later

- **Soft night variant.** `night` with `darken` around 0.6 (not 0.3) plus the existing glow would
  make the town lights pop. Needs an in-game check of the vault and tunnels first.
- **Gold as presents.** The vault has 28 decorative `goldbox.md3` gamemodels. Swapping them for
  present piles needs a per-model match (`entity_edits` on `model`), but presents are bigger than
  the gold boxes and would clip into the shelves. A small gift-box model the size of a goldbox would
  be better.
- **Santa's sleigh truck.** The truck is world brushes, not a model. Wrapping it would need a new
  per-surface giftwrap by region.
- **Neutral CP.** No hero prop there: the only clear spots are within 60u of the constructible or in
  the 200u-wide corridor.
- **Duplicated gold-crate announcements.** These need a `script_replace` mode that replaces all
  occurrences.
