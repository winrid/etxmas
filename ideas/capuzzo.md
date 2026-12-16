# Capuzzo Airport Xmas (`capuzzo` -> `capuzzo_xmas`): ideas

## Theme: "Christmas Eve at Capuzzo"

The original story: Allies break into an Axis airfield, steal the blueprints of a new super plane
and fly them out in a Seafire. That needs only a small twist. The Axis engineers are drawing up a
super *sleigh* fast enough to catch Santa. The radio message becomes a call to the North Pole, and
the Seafire is Santa's plane, guided in to land by the lights on the palms.

The map has 44 palms (all compiled `tree_desert_sd/palm_trunk` misc_models, 360-510u tall). They
line the road from the town to the airport and ring the runway, so `trunk_lights` is the signature
look. Fairy lights only really read in the dark, so this map uses `night`:
- `darken` is 0.5 rather than Oasis' 0.4, because Capuzzo is very open, with long tank-road and
  runway sightlines.
- The night fog is pushed out to 16000u, so the sightlines are not shortened.
- `glow` (0.3 / 190u) and the 77 `festive_coronas` carry the light.
- On top there is a frosty dusting rather than full snow: `overlay` at 0.7 on `capuzzo_terrain/*`
  with `min_up` 0.6, so the hill faces stay sand. Light snowfall is `D=1200`.

Layout:
- The Axis city spawn is NW at (-8295,-12739). The tank starts at the Allied first spawn, south at
  (-5712,-18552).
- Barrier #1 is at (-7112,-14432) and barrier #2 at (-4090,-9604). The Allied road spawn is a raised
  rubble terrace at (-3912,-10610,216).
- The CP area is east at (1062,-2581), and the cave spawns are at (-592,-5721).
- At the airport, the Fw-190 hangar is at (-3296,-5120) and the runway/plane flag trigger is at
  (-3399,-4406). The garage spawn is at (-2800,-2696). The command house is at (-5000..-5512,
  -1064..-1504); the blueprints and radio are in its upper room (floor z 216).
- The whole map has an invisible `common/clip` ceiling about 543u above the ground (the mappers'
  FPS trick). Trees at scale 0.65-0.7 (about 280u) stay under it.

## (a) Done in the config, ranked

1. **Palm fairy lights + night.** `trunk_lights` (1.1 turns/100u) on all 44 palms, plus `night`
   with a starry sky. The palm lines along the road and the runway become a lit runway for
   "Santa's pilot", and the announcement says so ("following the palm lights in to land").
2. **Story rewrite.** Arena longname, briefing, LMS briefing and both win texts are rewritten.
   - 18 `script_replace` swaps, each verified to occur exactly once in `capuzzo.script`. They cover
     barriers #1/#2, airport approach, command-house wall, both plane kills, the radio (start,
     jammed, landing), blueprint steal/drop/secure/escape and Seafire damaged/repaired.
   - One extra "Merry Christmas" `wm_announce` is injected after `trigger self tank_remap_shader`
     in `game_manager spawn`.
3. **Objective names** (`entity_edits`): "Santa's Sleigh Blueprints" (flag message plus TOI), "North
   Pole Radio", "Santa's Seafire" (TOI and the `plane` mover description), "gift-wrapped Command
   house wall", Bf-109/Fw-190 "(no Christmas flight)", and the `documents_print` hint.
4. **Giftwrap** (all checked against the brush model's surfaces):
   - The command-house wall `*25` the tank blows is `gift_red`, and the Bf-109 hangar wall `*64` is
     `gift_green`.
   - The Fw-190 hangar door `*28` is `gift_gold`.
   - The command house front doors `*82/*84` and their unlocked twins `*86/*87` are `gift_blue`, on
     the `capuzzo/door_light` faces only.
   - The Allied start gates `*21/*22` are `candy_stripe`.
   - The barriers (constructibles) and the glass panels `*6-11`/`*49-51` are deliberately left alone.
5. **Hero props.** Every spot was checked with `Placer.floor`, `clear()` and `ok_spacing` (vehicle
   splines, objectives, spawns):
   - Trees (scale 0.65-0.7, clear r120/h280 or r110/h290):
     - Axis city spawn nook (-8592,-12442)
     - Allied first spawn (-5306,-18443)
     - Barrier #2 side yard (-4235,-9063)
     - CP area nook (642,-2581)
     - A "Santa's grotto" tree in the Allied cave spawn (-737,-6262; the cave ceiling is 468u)
     - Garage spawn courtyard (-3295,-3191)
   - Presents: next to the spawn trees; two piles inside the Fw-190 hangar (-3296,-5820) and
     (-3115,-5796); three along the runway apron (-3609..-3189,-4042), for "Santa's landing
     strip"; and a small pile in the NE corner of the blueprint room (-5080,-1135,216). Props are
     client-side gamemodels, so the room pile has no collision and doesn't get in the way.
   - Snowmen: the road-spawn terrace (-4172,-10760,216), the airport field (-4820,-4819), the CP
     approach (1557,-3076) and the garage (-3080,-3181).
6. **Auto props / arches.** 21 extra seeds cover the town, the barrier roads, the CP, the caves,
   the hangar, the runway, the garage and the command house. Counts: 6 plain trees, 6 snowmen,
   26 presents, 12 canes, 36 wreaths and 44 garlands. Arches go up to 460x448 for the town gateways.
7. **Snow rules.**
   - Skipped: the cave terrain, the `snow_sd/snow_track03` tank-track decals (already snow),
     carpets, canvas, bedding, the chess table, marble/hangar floors, water, the cave and the sky
     terrain models.
   - Crates and barrel tops get snowy rims.

Things to check in screenshots:
- Night darkness on the long tank road. If players are hard to spot, raise `darken` to 0.6.
- Seams on the `capuzzo_terrain/X_to_Y` blend shaders under the overlay.
- That the night sky also covers the `sky_terrain` horizon mountains sensibly (they are a model,
  not sky).

## (b) Would need new features, ranked

1. **Runway landing lights / beacon chain.** Generate a line of red/green bulbs along both runway
   edges, from the plane spline (`info_train_spline_main` for `plane`). They should switch on via
   `script_inject` only after the landing signal (`radio_counter` reaches 0), so the radio
   objective visibly "lights the runway for Santa".
2. **Santa's Seafire skin.** A per-targetname remap for the `plane` script_mover (brush model
   `*75`) and `seafire_propella.md3`: red/white livery and a sack of presents in the cockpit,
   using a `.skin` or a `giftwrap` variant with livery stripes instead of gift paper.
3. **Star of Bethlehem over the airport.** An additive glowing star sprite high above the runway
   (around -3400,-4400,+1800, under the sky clip), visible from the city as a compass to the
   final objective.
4. **Blueprints -> "Naughty or Nice list" carry model.** A rolled scroll with a red ribbon as a
   `replace_models` target for `team_CTF_redflag` and `secret_documents_dummy`. The stock
   `bauble.md3` doesn't fit "blueprints".
5. **Wrapped barrier constructibles.** Barriers #1/#2 (`*59`, `*20`) are func_constructibles whose
   look changes when built. Giftwrap would need to apply to the built stage only (with the
   `staged`/remap state preserved). They would look like piles of presents blocking the tank.
6. **Snow-dusted planes and vehicles.** Snow caps on the `misc_gamemodel` planes (bf-109, fw_190,
   sdkfz234, vw_beetle, blitz trucks). That needs MD3 up-face detection and a snowy shader copy
   per model (`auto_snow` for models).
7. **Frosted palm crowns.** `frost_foliage` covers `palm_leaf1` already. A per-frond light drape
   (strings hanging from crown to frond tips) would extend `trunk_lights`.
8. **Fireworks on Allied victory.** In the end cutscene, when the Seafire takes off, fire
   `target_effect` bursts through `script_inject` in the escape block.
