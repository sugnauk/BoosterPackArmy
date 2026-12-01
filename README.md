# Booster Pack Army

Sealed booster packs lie buried across a wild land, and each one holds a whole army.
Dig them up, tear them open, and lead your squadrons across a world that wants them dead.
Bring them home alive and your village grows around them.

**Play in the browser:** https://sugnauk.github.io/BoosterPackArmy/ — best on a phone held sideways.

Built with Godot 4.4 (GDScript, Compatibility renderer), landscape-first for touch.

## How it plays

- **A pack is an army.** Opening one gives a fixed squad of **4–10 cards** (better packs run bigger): soldiers, with monsters and legendary beasts as the rarer pulls.
  You can't edit an army; you get what you pulled. Each army also rolls a **trait**: Brave, Greedy, Cowardly, Pious, Hardy or Swift.
- **Every pack's last card is its leader**, printed on a bigger card and revealed last. A led army plays 2 cards a round and has a once-per-battle command. If the leader falls,
  the most seasoned survivor becomes an **acting leader**. A leaderless army plays 1, and its cards sometimes hesitate.
- **Packs have character.** A **Moon-dewed** pack is dug at night (+leader chance). A **Torn** pack is dug with enemies close
  (one card fewer). A **Bloodied** pack is taken in battle (rarer cards, one fewer). **Cursed** packs have a black seal: an epic or
  better is guaranteed, but the army arrives starving and cowardly. About 1 in 100 cards is **gilded**, and a card type you've never
  seen gets a **NEW!** stamp. Any card can come out **foil** (+1 ATK, about 8%) or **holo** (+1 ATK and +2 HP, about 3%).
- **Expeditions.** Take up to 4 armies and a satchel of sealed packs into a newly generated world with six territories (Marshlands,
  Frost North, Steppe, Kiln Lands, the **Tide Coast** and the Crown Wastes). Every expedition has a **season** and a **goal**,
  and each day has **weather** (rain, snow, heat, fog) that changes speed, rations and how far you can see. **Danger** rises
  each day you stay out.
- **The land:** buried caches, moonlit packs (night only), ruins, cursed caches, **wells**, **forts**, blessing **shrines**,
  **map scraps**, rickety **bridges**, a **trading caravan**, rival collectors, **warlords** with their own battle rules, a
  patrol in the Crown Wastes, and **legend hunts** (clues across expeditions lead to a legend's lair). Enemies leave **tracks**.
  You can **make camp** anywhere at night, and **rumours** point you at hidden packs.
- **Morale** drops with hunger, losses and nightfall, and rises with victories, rest and prayer. Armies at very low morale
  lose **deserters** at dawn, and the deserters come back later as an enemy band.
- **Quick card battles.** A preview shows the **threat** (Easy, Even or Deadly) and which of your cards are likely to be hit. Then
  3 rounds of drawing 3 and playing 1 or 2. Terrain, night, **ambushes** (hit them from behind, or get caught holding still),
  **combos** (e.g. Shield and Bow), pure-blood and motley armies, and warlord rules all matter. 1×/2× speed and Auto are available.
  A crushing win lets you **take a prisoner** or ransom one.
- **If it dies, it dies.** Fallen cards go on the memorial. Survivors earn scars. If every army on the expedition falls, the
  expedition is lost. In **Hardcore**, the village falls with it.
- **The village is home base.** Armies you aren't using wait there safely and work an **activity** (Fishing, Gathering,
  Woodcutting, Mining, Hunting or Guard) that earns **Silver** in real time, even while you're away or the game is closed
  (up to 8 hours). Each faction is better at some activities. Silver buys **supplies** for the next expedition (rations,
  armour, camp kits, scout's maps), **buildings** and **storehouse space**. It never buys packs: packs come only from
  expeditions, so when you run out you go back out with the armies you have.
- **The village grows** from a campfire to a walled town as you open packs. Each tier lets you **raise a building**
  (Tavern, Infirmary, Watchtower, Training Yard, Granary, Lantern Shrine), paid for in Silver. Retire veterans as **elders**, **pay respects** at the memorial, and visit the **statues** of the great dead. Between
  expeditions you may get **visitors** (a trader, a bard, refugees) or **raids** on the storehouse, and sealed packs in store
  **ripen** into better tiers. Rename armies and pick their **banner colour**. Completing a faction's page in the **book**
  raises its landmark and gilds its wrappers. Try the **Daily world**: same map for everyone today, with your local best kept.

## Controls

| Action | Touch | Desktop |
|---|---|---|
| Move the selected army | Thumb stick (bottom left) or tap the ground. Keep a thumb on the stick and tap the action button or an army card with the other | WASD / arrows, or click |
| Switch army | Tap its card (top left) or its banner | Click |
| Zoom | Pinch, or double-tap | Mouse wheel, or double-click |
| Send an army home on its own | "Home" on its army card | Same |
| Full map | Tap the minimap | Click |
| Dig / forage / rest / send home | Big action button (bottom right) | Click |
| Open a sealed pack | Packs button → Open, then swipe across the wrapper | Same, drag or click |
| Battle | Tap cards in your hand, tap an enemy to aim, FIGHT | Same |

Menu → **Low effects** turns off the dynamic lights for weaker phones (or add `?lowfx` to the URL).
On phones: play **sideways** (held upright, the game pauses and asks you to turn it). The title screen has **Play fullscreen**,
and the menus have a Fullscreen toggle. On iPhone, Share → Add to Home Screen installs it as a fullscreen landscape app
(it's a web app with an offline cache). On its first map the game measures its frame rate and turns on **Low effects**
automatically if the phone struggles.

Menu → **Reduced flashes** tones down the pack-reveal flashes. The village Menu also has **Text size** (Normal, Large, Huge),
Music, Sound effects, Vibration, and **Auto-battle easy fights**. Rarity is shown by gem **shape** as well as colour.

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

`run_tests.gd` (about 550 checks) covers the rules: pack odds and determinism, battle determinism and balance, leader rules,
world generation, save/reload, and that a pack can't be opened twice. `flow_test.tscn` drives the real scenes:
dig, open in the field, fight, send home, and lose everything. GitHub Actions runs both on every push and then
publishes the web build to GitHub Pages.

Preview hooks for the web build (they never touch your save): `?demo=pack`, `?demo=battle`.

## Project layout

```
data/            cards.json (24 card types, abilities, leaders), world.json (factions, pack tiers, village, expedition tuning)
scripts/core/    data_db.gd (loads data), game_state.gd (profile, saves, village and expedition rules)
scripts/rules/   pack_rules.gd (seeded pack opening), battle_rules.gd (deterministic quick battle)
scripts/world/   world_gen.gd, expedition.gd, unit_group.gd, village.gd, atmosphere.gd (fog/rain/grade), pathing.gd (A*)
scripts/ui/      battle_view.gd, pack_view.gd, card_view.gd, mini_card.gd, joystick.gd, pointers.gd, minimap.gd, ui_kit.gd
scripts/core/sound.gd  music crossfades, ambience, sound effects, haptics
shaders/         holo.gdshader (leader foil), postfx.gdshader (grade), fog.gdshader (drifting fog)
tools/gen_art.py   placeholder pixel art, normal maps, portraits (writes assets/gen/)
tools/gen_audio.py placeholder sound effects and music (writes assets/audio/)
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

## Look and sound

The map and village use a **low 3/4 camera**: the ground is drawn at 75% height (foreshortened 16×12 tiles, so pixels stay
crisp) while soldiers, trees and buildings stand upright with soft contact shadows. Light pools and fog lie flat on the ground,
fog drifts in horizontal banks, and the top of the screen fades into a horizon haze, so the 2D world reads as a 3D stage.

The art aims at a REPLACED-like mood using generated placeholders: sprites are shaded with a rim light and carry **normal maps**,
so campfires, lanterns and moonlight wrap around them. A post-process pass adds a soft bloom, cool shadows and warm highlights,
a vignette and film grain. Drifting fog, rain and snow layers and a dark foreground foliage layer that parallaxes faster than the
ground add depth, and light shafts rise over fires. **Low effects** turns the lights and the grade off.

All audio is original and synthesised by `tools/gen_audio.py`: sound effects (paper tear, flips, holo chime, hits, horns),
looping ambience (fire, rain, wind) and a music loop per territory plus night, village and battle.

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
- `assets/gen/portraits/`: lit card portraits; `cards/gem_*.png`: rarity shapes; `cards/frame_gilded.png`, `scar.png`, `new_stamp.png`.
- `assets/gen/packs/`: cursed, warlord and legend wrappers; condition overlays (torn, bloodied, dew); gold trim.
- `assets/gen/props/`: well, fort, shrine, caravan, map scrap, lone leader, cursed cache, clue, lair, warlord tent, footprints.
- `assets/gen/buildings/`: tavern, infirmary, watchtower, training yard, granary, lantern shrine, statue, faction landmarks.
- `assets/gen/people/`: elder, villager, trader, bard, refugee. `assets/gen/fx/`: fog noise, light shaft, foreground foliage.
- `assets/audio/`: generated WAVs, all placeholders too.
