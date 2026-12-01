# Booster Pack Army

Sealed booster packs lie buried across a wild land, and each one holds a whole army.
Dig them up, tear them open, and lead your squadrons across a world that wants them dead.
Bring them home alive and your village grows around them.

**Play in the browser:** https://sugnauk.github.io/BoosterPackArmy/ — best on a phone held sideways.

Built with Godot 4.4 (GDScript, Compatibility renderer), landscape-first for touch.

## How it plays

- **A pack is an army.** Opening one gives a fixed squad of 6–10 cards: soldiers, with monsters and
  legendary beasts as the rarer pulls. You can't edit an army; you get what you pulled.
- **The holo card is the leader.** A led army plays 2 cards a round and has a once-per-battle command.
  A leaderless army plays 1, and its cards sometimes hesitate.
- **Expeditions.** Take up to 4 armies and a satchel of sealed packs into a newly generated world with
  five territories (Marshlands, Frost North, Steppe, Kiln Lands, and the Crown Wastes at the centre).
  There's fog of war, day and night, and rations to forage. Packs are buried in caches, ruins and guarded war-camps.
  **Moonlit packs only appear at night.** **Rival collectors** race you to the caches.
- **Quick card battles.** 3 rounds. Draw 3 and play 1 or 2. The enemy's intent is shown. Every card you
  didn't play skirmishes. Your other armies standing nearby join in. Retreat costs one card.
- **If it dies, it dies.** Fallen cards are gone and their names go on the village memorial.
  Survivors earn scars that make them stronger. If every army on the expedition falls, the expedition is lost.
- **The village** grows from a campfire to tents, huts, houses and finally a walled town as you open packs.
  Armies at home are safe and can work: Farm (rations), Forge (armour), Scout (reveals packs), Guard (storage).

## Controls

| Action | Touch | Desktop |
|---|---|---|
| Move the selected army | Thumb stick (bottom left) or tap the ground | WASD / arrows, or click |
| Switch army | Tap its card (top left) or its banner | Click |
| Dig / forage / rest / send home | Big action button (bottom right) | Click |
| Open a sealed pack | Packs button → Open, then swipe across the wrapper | Same, drag or click |
| Battle | Tap cards in your hand, tap an enemy to aim, FIGHT | Same |

Menu → **Low effects** turns off the dynamic lights for weaker phones (or add `?lowfx` to the URL).
Menu → **Reduced flashes** tones down the pack-reveal flashes.

## Run it locally

1. Install [Godot 4.4.1](https://godotengine.org/download) (standard build).
2. Open `project.godot` and press Play.

Web build: install the 4.4.1 export templates, then

```bash
godot --headless --export-release "Web" build/web/index.html
```

Serve `build/web/` with any static server. The build has threads off, so it needs no special headers.

### Tests

```bash
godot --headless --path . --script tests/run_tests.gd
```

```bash
godot --headless --path . res://tests/flow_test.tscn
```

`run_tests.gd` covers the rules: pack odds and determinism, battle determinism and balance, leader rules,
world generation, save/reload, and that a pack can't be opened twice. `flow_test.tscn` drives the real scenes:
dig, open in the field, fight, send home, and lose everything. GitHub Actions runs both on every push and then
publishes the web build to GitHub Pages.

Preview hooks for the web build (they never touch your save): `?demo=pack`, `?demo=battle`.

## Project layout

```
data/            cards.json (24 card types, abilities, leaders), world.json (factions, pack tiers, village, expedition tuning)
scripts/core/    data_db.gd (loads data), game_state.gd (profile, saves, village and expedition rules)
scripts/rules/   pack_rules.gd (seeded pack opening), battle_rules.gd (deterministic quick battle)
scripts/world/   world_gen.gd, expedition.gd, unit_group.gd, village.gd
scripts/ui/      battle_view.gd, pack_view.gd, card_view.gd, mini_card.gd, joystick.gd, pointers.gd, ui_kit.gd
shaders/         holo.gdshader (leader foil)
tools/gen_art.py placeholder pixel-art generator (writes assets/gen/)
tests/           run_tests.gd, flow_test.tscn
```

Every number (odds, sizes, stats, ration timings, village thresholds) lives in `data/*.json`.

## Saves

Desktop: `user://profile.json`, written to a temp file then renamed. Web: browser `localStorage`, one synchronous
write per change. A pack's contents come from its stored seed, and it is turned into an army and saved *before*
the reveal plays, so closing mid-reveal never loses or duplicates anything.

## Performance notes

Measured in this repo's CI-style environment: headless Chromium with **software** WebGL (SwiftShader, no GPU),
1040×480 viewport. That gives about 3 FPS with dynamic lights and about 12 FPS with Low effects. These numbers only show
that lights are the main GPU cost. They are not representative of phones with a real GPU, which have not been measured yet.
The world uses one TileMapLayer (150×150), about 900 decoration sprites, at most 6 representative sprites per army,
and no physics bodies.

## Art placeholders

All art is original and generated by `tools/gen_art.py`. Every image is a placeholder meant to be replaced by hand-made
pixel art at the same sizes; no code changes are needed.

- `assets/gen/units/*.png`: 24 unit sprite strips, 8 frames each (idle ×2, walk ×2, attack ×2, hurt, die).
  Soldiers 16 px, monsters 24 px, legends 32 px.
- `assets/gen/tiles.png`: 12 terrain rows × 4 variants, 16 px.
- `assets/gen/props/`: trees per territory, rocks, reeds, bones, berry bush (full/empty), ruin, shrine, war-camp tent,
  signpost, campfire and big fire (2 frames), buried and moonlit caches (2 frames), ground pack.
- `assets/gen/buildings/`: tents, huts and houses for 4 factions (stilt house, longhouse, yurt, clay hut), landmark hall,
  abandoned dwelling, palisade, memorial stone, storehouse, bedroll.
- `assets/gen/cards/`: card frames per rarity, card back. `assets/gen/packs/`: wax-paper wrappers for 5 factions.
- `assets/gen/icons/`: ration, pack, crown, sword, heart, shield, star, skull, moon, sun, armour.
- No sound or music yet.
