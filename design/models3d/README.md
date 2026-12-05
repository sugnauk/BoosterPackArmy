# Low-poly 3D army units

Low-poly 3D models for each faction's units, generated procedurally in Blender. Each `out/<faction>/<unit>.glb` holds one
unit: a mesh skinned to a simple rig, with its animation clips on NLA tracks (exported as glTF animations). All units
share one palette texture.

This folder sits under `design/`, which Godot ignores (`.gdignore`), so nothing here is imported into the game yet.

## Layout
- `kit.py`: shared parts (bodies, helmets, weapons, shields, horses, chariots, elephants), poses, boss extras and the
  animation system (the "Animation" section).
- `parts/*.py`: shared part modules loaded before the factions (`parts.<name>`):
  - `classical.py`: Classical-era helmets (attic, phrygian, boeotian, petasos, kausia, wreath), linothorax, sarissa,
    aulos, pelte, emblems (vergina_star, theban_club, sigma), the `pike` and `aulos` attacks.
  - `anim_vehicles.py`: Walk/Attack for machines (wheeled guns, tanks, hovering craft, mechs) + placeholder test bodies.
- `build.py`: builds factions into `out/`.
- `review.py`: renders Walk + Attack GIFs from the battle camera, for checking animation.
- `factions/lNN_<id>.py`: one design file per level (`l00_kit_tests.py` is not a game faction: one of each body type).
- `out/<faction>/`: the unit `.glb` files, `_info.json`, and preview renders (`_lineup`, `_walk`, `_attack`).
- `ref/`: the sprite sheets and rosters used as design references.
- `viewer.html`: browser viewer for every unit and clip.
- `king/`: the general's modular kit (see "The general's kit" below).

## Build
Blender as a Python module (`pip install bpy`, `python3 -c "import bpy"`):
```
python3 build.py <faction-id | L10 | age1 | all> [...] [--no-render]
python3 review.py <faction-id | L10> [unit ... | faction:unit ...] [--out DIR] [--size 240] [--cols 4]
python3 make_viewer.py
```
or with a Blender binary: `blender -b --factory-startup --python build.py -- <target> [--no-render]`.
Renders use EEVEE where a GPU context exists and fall back to Cycles on the CPU (headless servers); force one with
`KIT_ENGINE=CYCLES|EEVEE`, set Cycles samples with `KIT_SAMPLES` (default 24). `KIT_OUT=dir` writes somewhere else
than `out/`. One faction takes about two minutes with Cycles renders, seconds with `--no-render`.

## The battlefield props
`props/` builds the battlefield's static props in the units' language (chamfered blocks, square posts, the kit palette
plus `prop_*` colours): trees, bushes, grass, rocks and cliffs per biome (`nature.py`), tents, banners, supplies, fires,
debris and era dressing (`camp.py`), the dropped arms and armour of every era, true to scale (`gear.py`: swords,
spears, shields and helmets, lying or stuck in the ground, strewn over the battlefield; what a fallen man drops is his own kit, cut from his model by `tools/gen_gear3d.py`), the conquest
globe's landmarks (`globe.py`), and the placement board's tiles (`board.py`). `prop_tint*` greys are recoloured in
the game (army colours, region grass and stone).
```
cd design/models3d && python3 build.py props [--no-render]   # or python3 props/build_props.py [--only a,b]
python3 tools/import_props3d.py [--sheet PATH]                # -> assets/gen/props3d/props.p3d + props3d.json
```

## The general's kit
`king/` builds the player's general as interchangeable parts on one shared skeleton (the kit humanoid in the bind
stance `king_stance`): `kit_king.py` holds the builders (head, faces, hair, beards and moustaches, headgear, capes,
shields with heraldic divisions and charges, items, pets), `library.py` the catalogue (categories, options, eras, builds,
old pixel-id mapping), `build_king.py` exports every part's geometry and every weapon's Idle/Walk/Attack bone animation
(with and without a shield) into `out/king/king_kit.{npz,json}`; `--sheets` renders contact sheets of the library into
`out/king/_sheet_*.jpg`. Recolour channels are the `king_` palette entries (skin, hair, primary, secondary, metal and
their shades, field, field2, charge); the game fills them with the player's colours.
```
cd design/models3d && python3 king/build_king.py [--sheets] [--only CAT ...]
python3 tools/import_king3d.py    # -> assets/gen/king3d/king.k3d + data/deck/king3d.json
```
In the game, `scripts/action/king3d.gd` mixes a look's parts into one skinned mesh (drawn by the units' shader) and
`scripts/action/king_pixel_view.gd` renders it as pixel art for the creator, camp and village.

## The two-clip rule: Walk and Attack, one house style
Every unit gets exactly `Walk` (a seamless 20-frame loop) and `Attack` (one 22-frame attack), plus the `Idle` loop
(48 frames) the kit has always made. 24 fps. Nothing else: no hit, death or second attacks.

The style is the Neanderthal Spear Band's (tools/gen_units_3d.py), ported to the kit:
- **Walk**: two steps per loop; thighs swing ±26° with a sharp knee lift on the forward swing; the hips drop with the
  stride so the feet stay on the ground and bob at the passing pose; hips twist and the shoulders counter-twist; free
  arms swing opposite the legs while held weapons stay steady. Riders post with the mount's two-beat bounce, crews
  soak up bumps in their knees; mounts, beasts and machines bob, pitch and lag (neck, tail, trunk, turret) the same way.
- **Attack**: the same four beats for every weapon and body type (`kit.ANTIC`, `kit.IMPACT`, `kit.FOLLOW`):
  `rest -(frames 0-7, ease)-> COCK -(7-10, fast ease-out)-> STRIKE -(10-14)-> FOLLOW -(14-22, ease)-> rest`.
  COCK = anticipation (weight back, hips and shoulders wound away, weapon drawn), STRIKE = the impact (lunge, the
  weapon driven through, the off arm flung back for balance), FOLLOW = follow-through / hold. `kit.beats(t)` gives the
  `(w, k)` envelopes for non-humanoid parts; `kit.impact(t)` is a short jolt just after the impact.
- Projectiles (arrow, javelin, sling stone: the `proj` bone) leave the hand at release and fly on in world space, are
  hidden while "reloading" and grow back in the hand at the end of the clip.

Built-in attack styles (picked from the gear, or set `"attack"`): `thrust` (spear; overhand when the hand is above the
shoulder), `thrust_low`, `couch` (lance), `pike` (two-handed sarissa), `swing` (sword, club, axe, mace), `chop`
(two-handed overhead), `punch`, `throw` (javelin), `sling`, `shoot` (bow: draw, hold, loose), `drum`, `horn`,
`aulos`, `wave` (banner), `cast` (staff), `command`, `bash` (shield), `drive` (charioteer, automatic for the `drive`
pose). Bears rear and swipe, elephants rear, trumpet and stomp, mounts and chariot teams gather and surge with their
riders.

### Animating a new body type
- Humanoids (on foot, riding, crew), quadrupeds, chariots and elephants need nothing: the builders register their parts.
- Reins: a mount's tack `rein_to = {"rider": prefix}` (cavalry) or `{"driver": prefix, "side", "rail", "rail_bone"}`
  (chariot teams) leaves them to `kit.finish_reins` (run by `make_unit`): each rein is a cord from the bit (on the
  head bone) to the rider's left, rein hand (both reins, skinned to that hand) when it is free and stays near the
  mount in every clip, else to the pommel; the weapon hand never takes one. Blades are rigid on the hand bone.
- A new attack: `@kit.attack("name")` returning keys, normally
  `kit.body_keys(c, cock, strike, follow)` with three `kit.Pose(c)`s. On a Pose: `R(bone, x, y, z, tr=...)` adds a
  rotation (degrees about the bone's rest head, armature axes) / move; `arm("R", wrist=(out, fwd, up) | dw=..., aim=dir,
  turn=..., pole=...)` places a hand by IK (`wrist` is relative to the shoulder, +x outward for either hand; `aim` is the
  world direction the held item should point). See `a_thrust`, `a_swing`, `a_shoot` in kit.py and `a_pike` in
  parts/classical.py.
- Machines: build the geometry and bones, then call one helper from `parts/anim_vehicles.py`
  (`from parts import anim_vehicles as av`): `av.wheeled_gun(k, carriage, barrel, wheels, radius, recoil, flash)`,
  `av.tank(k, hull, turret, gun, wheels, radius, recoil, flash)`, `av.hover(k, body, rotors, rotor_axis, gun, bank,
  flash)`, `av.mech(k, pelvis, torso, legs, arms, guns, flash)`. A muzzle-flash bone with glow geometry pops at the shot.
  The test bodies there (`test_field_gun`, `test_tank`, `test_helicopter`, `test_drone`, `test_mech`) show the setup.
- Anything else: `@kit.part_anim("kind")` with `fn(c, clip, t) -> kit.solve(pose, prefix)`, and append
  `{"kind": "kind", "prefix": k.prefix, ...}` to `k.parts`. Use `kit.beats(t)` so it keeps the house rhythm.
- Check it: `python3 review.py <faction> <unit>` and look at the GIF (Walk twice, then the Attack).

## How to add a faction
1. Read the level's units and roles in `design/cards/card_art_list.csv` and `data/deck/campaign.json` (`roles` per
   stage, in order; `bosses`), and the army colours in `data/deck/factions.json` where the faction is listed.
2. Copy the nearest faction file to `factions/lNN_<faction_id>.py` (`NN` = level, `id` = snake_case army name). Set
   `FACTION = {"id", "level", "age", "name", "style": {...shared look...}, "units": {unit_id: {...}}}`, units in the
   roster's role order, unit ids = snake_case card names, `"name"` = the card name, `"role"` = the roster role, and the
   boss last with `"boss": True` (ring, back banner, 1.45 scale).
3. Army colours go in `PALETTE_EXTRA` / `SHADE_EXTRA` (prefix the names with the army). Prefer kit and `parts/` gear,
   helmets and poses; put era parts other factions will reuse in a `parts/` module, one-offs in the faction file.
4. Body types: `"type": "cavalry" | "chariot" | "elephant" | "beast"` (see the builders' docstrings) or a custom
   `"build": fn`.
5. Budgets: foot soldiers 1,300-2,800 tris, elites and cavalry up to ~3,300, chariots / elephants / bosses up to
   ~5,000. Keep silhouettes distinct inside a faction (headgear, weapon, shield shape, pose).
6. `python3 build.py LNN`, look at `_lineup.jpg`, `_walk.jpg`, `_attack.jpg` and a `review.py` GIF, iterate, then
   `python3 make_viewer.py`.

## Your own troops (player/)
The player's troops of the roster (docs/tactical_design_v2.md §6.6) are built like a faction, one file per age:
`player/age1_ancient_legends.py`, `age2_classical_empires.py`, `age3_age_of_legends.py`, `age4_age_of_myth.py`,
`age5_medieval_warfare.py`, `age6_exploration_and_gunpowder.py`, `age7_revolution_and_empire.py`,
`age8_the_world_wars.py`, `age9_cold_war_and_modern.py`, `age10_the_far_future.py`
(`FACTION = {"id": "player_ageN", "level": 0, "age": N, "player": True, ...}`; unit ids = the roster's troop ids).
- Build: `python3 build.py player` (all of them) or `python3 build.py player_age2`; levels and ages (`L10`, `age1`)
  never pick them. Preview: `python3 player/_lineup.py player_age2 [--per 5] [--only a,b] [--out DIR]`, or a mixed
  lineup next to enemy units with `--mix faction/unit,... --name NAME`.
- The house look (`parts/player.py`), on every troop so they never read as an enemy army: house colours (a tabard,
  sash or belt panel; on beasts and mounts a caparison) in the `player_` palette entries, the house plaque (heater
  shield, crown charge, polished rim) on shields, chests, chariots and flanks, a small plume on the helmet or a
  swallow-tailed pennant on the spear, polished trim. Write troops with `troop(name, role, house=..., **spec)` and
  `crewed(...)`; build each from kit and `parts/` pieces with its own silhouette, never an enemy unit recoloured.
- Bodies of their own: `parts/player_builds.py` (an archer and shield-bearer pair, the battering ram, the scorpion,
  the fire siphon), `parts/myth.py` (wyvern, dragon and eagle fliers, wolves, beasts in the house caparison, the
  mammoth, the hound handler, arcane gear), `parts/player_gunpowder.py` (the trebuchet, the war wagon with its pavise
  wall, cannon with an optional horse team and mounted driver, the fire-arrow cart, the Gatling gun; the house
  banner; apron, saw, hussar wings, gabions, grenade pouch), `parts/player_modern.py` (the dive bomber, the
  gunship, the rocket and missile trucks, the hover skimmer, drone swarms, the four-legged rail walker; `pb_house`
  wraps any kit builder with national markings off and adds house plaques, stripes, boxes, the banner, sandbags
  and crates; gear: ghillie, riot shield, night goggles, jump pack, nanite cloud, phase echo, house robe, psi halo).
- Uniformed eras (gunpowder on): the house colour goes on facings, cuffs, collars, sashes and armbands
  (`house=("sash", "hat_plate")` or `("badge", "armband")`), the plaque on the shako or bearskin plate
  (`hat_plate_at`), a chest badge (`badge_at`), a sashimono or a pavise. Never a real nation's cockade, cross,
  eagle or star.
- Modern and future eras: slate or sand uniforms and hulls with the house colour on helmet bands, berets, armbands
  and stripes, the plaque where a national marking would sit (helmets, hull and turret sides, mech chests), the
  house pennant on an aerial; future armour in `player_sec` plates with `player_pri` trim. The red cross stays on
  medics as a protective sign.
- In the game: `tools/import_units3d.py` lists these factions with `"player": true` (no stage) and each unit's
  `player_channels` (where each house colour sits in its colour table: `Units3D.house_colors` recolours them);
  `tools/build_recruit_models.py` maps every troop id to its own model in `data/deck/recruit_models.json`.

## View
Serve this folder over http (`python -m http.server 8765`), then open `http://localhost:8765/viewer.html`.

## Status
Age I (levels 1–12) is done; Age II has levels 13 (Greek City-State Coalition) and 14 (Macedonian Empire). The rest of
Ages II–IX are in progress.
