# BBA Castle CTF Xmas (`bba0-beta2` -> `bba0-beta2_xmas`): ideas

## Theme: "Stockings in the Keep"

The map is a dark, mostly indoor castle that is built point-symmetric: (x,y) maps to (-x,-y).
The Axis keep is in the north (flag at 0,3240,1760; base objective at 536,2192). The Allied keep
mirrors it in the south. Neutral crypt spawns sit at x=+-4660, and the only real outdoor areas are
two graveyard gardens on the way to them, at x 1900..3800 / y -500..500 (z ~1700, sky-exposed)
and the mirror image in the west. In CTF each team's flag becomes its "Christmas stocking".
Every hand-placed prop is mirrored, so neither team gets more cover than the other.

## (a) Done in the config

1. **Snowy gardens with lit trees.** Each garden has four existing `trunk_temperate` trees at
   (2348,331), (2371,-318), (3061,-337), (3065,401) plus their mirrors. `trunk_lights` wraps
   them. `auto_snow` overlays the `castle_ctf` grass/dirt blends and the tombstones.
   `outline_lights` traces the roof edges of both garden regions.
2. **Presents at the foot of every garden tree.** That's 8 piles, each 100u outward (larger |y|)
   from its trunk, checked with `Placer.floor`/`clear(34,60)`. The trunks already block sight,
   so the piles add no new cover, and the dirt path in the middle (x~2700,y~0) stays empty.
3. **Hero trees in the flag halls.** (516,2928,1696) and its mirror (-516,-2928,1696), scale
   0.55 (~220u in a ~500u room). They sit in corners with walls E 120 and N 188, about 590u from
   the flag, and pass `clear(110,280)` and `ok_spacing`.
4. **Gift-wrapped bunker doors.** The Axis doors `*46`/`*50` (`ax_*_bgate`) are red, the Allied
   doors `*54`/`*58` are blue, and their announcements now say "unwrapped".
5. **Text.** Flags/TOIs are renamed to "Christmas Stocking". Capture, crypt, win and
   "voices" -> "sleigh bells" messages are swapped (all 14 keys occur exactly once). The arena
   wintexts are now the right way round (the original has them swapped).
6. `winter_sky` + light fog, a mild cold `lightmap_tint`, snowfall D=2500, festive coronas,
   glow, arches, and auto props seeded at the gardens, flag halls, bases, crypts and the lava pit.

Not used: `night`. The castle is already dim (ambient 18), and darkening it would hurt
visibility indoors. `path_lights`: the only path texture (`castle_ctf/dirt3`) runs through the
middle of the gardens, and posts there would add cover on the main route.

## (b) Ideas not built yet

- A star or bauble on top of the flag model (`replace_models` for `team_CTF_redflag` /
  `team_CTF_blueflag` with a stocking md3), if a stocking mesh gets generated.
- Swap the `axis_wall_flag1` / `allied_wall_flag1` banners for red/green festive versions.
- Recolour the `light_c06_25000` wall lamps (990 surfaces) to alternate red/green; that needs
  a shader-colour rule, not coronas.
- A snowman pair beside the graveyard tombstones (3456..3560, +-248..416), if a spot off the
  crypt route proves clear.
