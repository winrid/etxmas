# F|A Oasis Xmas (`fa_oasis_b3` -> `fa_oasis_b3_xmas`): ideas

## Theme: "Christmas Eve on the Oasis" (night, lit palms, partial snow)

The user asked for this one at night with lights wound around the palms. That is the finished
`sw_oasis_b3` look, so this config copies its settings: the `night` block (darken 0.3, blue tint,
night sky, dark-blue fog that replaces the sandy global fog), `trunk_lights` on the
`tree_desert_sd/palm_trunk` misc_models, `festive_coronas` on the 37 `xlight_fg2_oasis` lamps,
`glow` 0.26 / 180u, partial `overlay` snow on the dunes (72%, `min_up` 0.6 keeps the steep faces
as sand), light snowfall `D=1500` and `santa` reskins.

The F|A remake shares the stock Oasis terrain and the 40 palms (same trunk bases as the SW
version), but its entities and brush models are different, so everything below was re-derived
from `fa_oasis_b3.bsp`:

- Sky is the map-owned `praetoria_m1/env/praetoriasky_skybox`. `night.sky` darkens it.
- The map has `common/clip` ceilings at z 64 / -32 over the playfield; sky-exposure checks have to
  trace with `CONTENTS_SOLID` only, or every spot reads as covered.
- Brush models: Old City wall = `*21` (func_explosive `oldcitywall`, 21 `stucco09g` + 15
  `siwa_rubble_1` faces). The F|A-only Side Gate = `*40` (func_explosive `maingate`,
  `heavy_door_01` + `ametal_m02`).
- Own pk3 textures: `ronda/*`, `ronda_b2/*`, `structure/floor_granite_02`. Outdoor floors
  `ff_bridge1_sand` and `floor_granite_02` get overlay snow; `ff_marblefloor` and `ff_spawn1`
  (spawn rooms) are skipped.

## (a) Done in the config

1. **Night + palm fairy lights** (the user's request): `night`, `trunk_lights: {}`, coronas, glow.
2. **Gift-wrapped objectives.** `giftwrap` is a list: the Old City wall `*21` in `gift_red`
   (every face, no `shader` filter, so the rubble faces are wrapped too, unlike the SW config) and
   the Side Gate `*40` in `gift_green`.
3. **Hero trees**, each checked for floor, sky, `clear` and walls on two sides:
   - Allied spawn (877,2278,-544), scale 0.75: walls E 153, S 190, open N 1070.
   - Old City south lane (4252,6664,-480), scale 0.7: walls E 168, S 127, SE 181.
   - Garrison north yard (7588,4988,-478), scale 0.75: walls E 148, NE 209, N 124. The SW spot
     (7611,4981) fails `clear(120,270)` here, so it was moved 23u west.
4. **Santa's delivery pile** under the gun rampart at (9740,4286), (9788,4238) and (9740,4382),
   about 350-420u from each PAK trigger. The SW spot (9720,4300) has a roof over it in this
   version.
5. **Presents at 15 palms**, 64u off real trunk bases (lowest-30u centroid of each trunk), each
   checked with `floor`, `clear(34,60)`, `ok_spacing(300)` and sky: oasis (2890,3143),
   (2197,3368), (3075,3709), (2267,2431), (510,3220); Old City (4007,6341), (4038,6547),
   (2755,6605), (5835,7610); garrison (7921,5801), (8562,5010), (6907,3455), (7038,3710);
   behind the guns (10458,4030).
6. **Snowmen** next to palms at the tunnel exit (2648,1792,-546) and the Axis LMS side
   (6948,5788,-531).
7. **Story.** Longname keeps the F|A tag: `^w=^qF^w|^qA^w= ^dOasis ^1X^2m^1a^2s`; the briefing
   keeps Smiley's remake credit and the forum line. Eight `script_replace` swaps, each confirmed
   to occur exactly once: Old City capture/reclaim, wall breach ("unwrapped"), Side Gate
   ("gift-wrapped Side Gate has been unwrapped"), pump built, North/South/both guns.
8. **Auto props/arches** with extra seeds in the plaza, Old City lane, garrison yard, Axis CP
   approach, gun yard, Forward Allied CP and the Side Gate approach (7300,3500).

Watch in screenshots: the night darkening inside the caves (water mechanic visibility), the
blend-shader snow seams on `lmterrain_XtoY`, and whether the wrapped Side Gate's metal trim looks
odd in gift paper.

## (b) Would need new pipeline features

1. **Star of Bethlehem** above the pump plaza (~3200,2900,+900), with an additive glow halo; it
   would also act as a compass to the pump at night.
2. **Lanterns on the 37 `xlight_fg2_oasis` lamps** (`decorate_models`: spawn a prop at each
   matching misc_gamemodel).
3. **Frozen surface pond** (`{"mode":"ice"}` keeping the water contents), never on the cave water.
4. **Snow burst when the Oasis pump is built** via a `script_inject` into `water_pump_1 built final`.
5. **Santa's tank**: per-targetname skin for `end_tank` (`churchhill_oasis.md3` at 11540,4312).
6. **Wrap the Forward Allied CP and the Side Fence** (`*47`, `*52`): constructibles change state,
   so wrapping needs per-state handling.
