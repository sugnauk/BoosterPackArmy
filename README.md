# Booster Pack Army

Two games around one village. The **Army Deckbuilder** is the main game: a tile deckbuilder with boosters for armies. Open a booster before every wave, keep two cards, place your squads on a small
board, and hold your camp against ten waves of armies from history, prehistory, myth and the future. Runs pay your village,
which grows from a Campfire to a Town, a City, a Metropolis and finally a Megacity. The **Leader Expedition** is a real-time
survival extraction game: open boosters, pick one whole army, and lead it into the wild yourself as its general.

**Play in the browser:** https://sugnauk.github.io/BoosterPackArmy/ (best on a phone held sideways).

Built with Godot 4.4 (GDScript, Compatibility renderer), landscape-first for touch, and playable with a mouse.

## The Army Deckbuilder

Start a run from the **Play** tab of the home screen. A run is **10 waves**. Each wave goes like this:

1. **Preview the wave.** The side panel names the enemy army, its rarity, its mechanic, how many troops are coming and in
   how many lanes. On boss waves it shows the boss's telegraph too.
2. **Open a booster and keep up to 2 of its 4 cards.** Choose the pack: the **Monster Pack** (10 neutral recruits), the
   **army you just beat**, or a **Mixed** pack. The rest are discarded. You start with Shield Husk, Blade Goblin and Bone Archer
   squads, so wave 1 is always playable.
3. **Deploy.** Every card is a **squad of troops**. A card of the same unit and rarity merges into the existing stack, with no
   cap, so armies grow into the hundreds and beyond. Tap a stack, then a tile, to move or swap it; bench it, or split it in
   two. A selected stack lights up exactly the tiles and allies it affects (horn auras, banners, healing, attack reach).
4. **Grow the board.** The board starts 3 wide and 2 deep. Spend gold on a column left or right or a row front or back:
   6, then 10, then 15, then +6 each, with no size cap. Hover a button to preview the new tiles.
5. **The wave fights on its own** (1×, 2× or 4× speed). Enemies march down their lanes. Melee squads hit adjacent enemies and
   ranged squads fire over your rows. Every enemy that reaches the camp costs camp HP (10 troops per point, double for a boss).
6. **After the wave:** a per-stack report (damage, healing, shield absorbed, troops lost), **+4 gold** (+3 more for a boss).
   **Dead troops are gone for good;** survivors heal. The camp has 10 HP, and the run ends at 0.

**Bosses** come on waves 5 and 10 and drop a **premium pack** (Rare or better):

- **Wave 5:** a lane-charge commander (Hannibal, Sobieski, Ramesses II, ...) charges down a red lane shown in the preview. Wall it off.
- **Wave 10:** an area commander (Napoleon, Zeus, Omega of the Machine Empire, ...) pounds telegraphed tiles. Spread out, but keep
  your auras overlapping.

### 100 armies, 7 variants each

Every wave is one of **100 armies**: 70 historical, 10 prehistoric, 10 mythological and 10 futuristic. Each has its own units,
a commander and a **signature mechanic** (Roman formations, Mongol mobility, Hannibal's elephant charge, Terracotta
reassembly, Aztec captures, nanite self-replication, dinosaur knockback, and so on). **Rarity is separate from identity:**
every army has 7 named variants, from Common to Secret, for example Roman Militia → Auxiliary Cohort → Legionary Cohort →
Praetorian Guard → Caesar's Legion → Eternal Roman Legion → Holographic Caesar's Legion. Higher variants field better
troops and switch on the mechanic; Legendary and up can bring the commander, whose aura boosts the same army nearby.

Beat an army and its cards can turn up in your next booster. Ten flagship legendaries (Genghis Khan, Alexander, Caesar,
Leonidas, Hannibal, Qin Shi Huang, Oda Nobunaga, Sobieski, Ramesses II and Napoleon) have the most elaborate showcases.
The prehistoric and future commanders are fictional, and the historical roster is a game roster, not a history lesson.

### The village

Each run pays **village Gold**: 15 per wave cleared, 60 per boss and 150 for winning. After a **win**, the squads still on
your board **move into the village** as residents, and commanders, Legendary-or-better and finished cards become heroes.
Residents work in real time (also while you're away, up to 8 hours), the village builds up, and it grows through Tents,
Huts, Houses, a Town, a City, a Metropolis and a Megacity. The Hall of Fame keeps your best runs and their seeds, so you can
replay a seed.

**The run isn't saved mid-way:** closing the tab during a run loses it.

## The Leader Expedition

Plan one from the **Expedition** tab (or **Plan an expedition** on the Play tab). It shares the village, gold, residents and
heroes with the deckbuilder.

You are a **general**. Before each expedition you open **2 boosters** (3 with an upgrade), and **each booster is one whole army**.
Compare them and lead one. The others are broken down for **Salvage**. The army is fixed: you can't edit, merge or reinforce it.

- **Boosters.** 5 to 9 cards: a **faction** card, **unit** cards (class, soldier count, quality), sometimes a **trait**, **gear** or
  **relic** card, and a **leader** card last (printed bigger). Every card rolls its own rarity: Common, Uncommon, Rare, Epic,
  Legendary, **Mythic** or **Secret** (Mythic and Secret cards must be *held* to reveal). Any card can roll a **finish**:
  Holographic, Golden, Prismatic, Corrupted, Ancient or Celestial, each with its own effect. There's a fast mode.
- **Every faction plays differently.** Factions change how the soldiers behave, not just their numbers:

| Faction | Rarity | How to play | Weakness |
|---|---|---|---|
| Medieval Militia | Common | Numbers over quality: let the crowd soak hits while you pick fights. | Breaks and flees when badly hurt |
| Viking Raiders | Uncommon | Charge in and keep fighting: every fallen brother makes the rest more dangerous. | Little armour; poor at holding ground |
| Ottoman Janissaries | Uncommon | Line them up, fire a massive volley, then protect them while they reload. | Long reloads leave gaps; weak when rushed |
| Spartan Phalanx | Uncommon | Face the enemy and advance: the shield wall is nearly unbreakable from the front. | Slow to turn; flanks and the rear are exposed |
| English Expeditionary Force | Rare | Kite and hold chokepoints: longbows out-range everything and hit harder from afar. | Cavalry and fast flankers shred them; thin melee screen |
| Gurkha Regiment | Rare | Dive into enemies already engaged: Gurkhas deal huge damage to distracted foes. | Few in number; fragile if surrounded |
| Persian Immortals | Rare | Fight a long battle: every fallen Immortal is replaced from the reserve, for a while. | Average quality; the reserve runs dry eventually |
| Mongol Horde | Epic | Hit and run: keep moving, the horde shoots on the move and never stands still. | Low HP; bad in tight chokepoints and when pinned |
| Samurai Retinue | Epic | Pick duels carefully: few, elite swordsmen who parry blows and strike back. | Very few soldiers; each loss hurts |
| Teutonic Knights | Epic | Line up a charge: the first lance hit is devastating, then pull back and do it again. | Expensive and few; slow to recover from a failed charge |
| War Elephant Corps | Epic | Point them at the thickest crowd: elephants trample, scatter and stagger everything. | Elephants panic when badly hurt; tiny army |
| Roman Imperial Legion | Legendary | Hold ground: Hold forms a testudo that shrugs off damage, and pila fly on contact. | Slow; weak to massed ranged and to flanks when broken |
| Undead Legion | Legendary | Win long fights: the dead get back up once, and the legion grinds enemies down. | Slow and clumsy; holy and fire damage hurts more |
| The Terracotta Army | Mythic | Attrition and endurance: fallen soldiers reassemble themselves after a short while. | Low damage; cracks (stunned) when hit hard |
| Celestial Guard | Mythic | Few but radiant: their aura heals allies and burns nearby monsters. | Tiny army; every loss is felt |
| The Forgotten Legion | Secret | Snowball: monsters you kill rise as spectral allies and fight for you for a while. | Starts small; spectral allies fade |

  Hidden **synergies** (e.g. pikes and cavalry, pike and shot) add bonuses that the visible power estimate leaves out.
- **Real-time expeditions.** You steer the general. The soldiers fight on their own around you and follow broad orders:
  **Rally**, **Charge** (Mongols do a feigned retreat instead), **Hold** (Romans form a testudo), **Retreat**, plus the faction's
  **army ability**. The general has a 3-hit combo, a charged sweep, block and **parry** (block just before a hit), a dodge with
  i-frames, and up to two gear abilities.
- **The region.** A generated map with forests, lakes and chokepoints. It has monster **nests**, guarded **ruins**, **shrines** (pick a
  blessing), a wandering **merchant**, wrecked **caravans**, **ambush** clearings, sealed **field boosters**, a **boss arena**
  and **extraction points**. Danger escalates over time (Scouting, Hunting, Pressure, Siege, Doom): new monster roles, bigger
  groups, elites with affixes, ambushes, and finally a boss that hunts you.
- **Attrition.** The dead stay dead for the whole expedition, unless the army has a way back (Terracotta reassembly, Undead,
  Persian reserves, a Phoenix Feather...). There is no hunger or crafting.
- **Bring your heroes home.** Every **Legendary, Mythic and Secret** card, every card with a **finish**, and the leader are
  *hero cards*. They join your collection only if you **extract with them alive**. The HUD's **Bringing home** strip shows
  each hero card's surviving soldiers, hero squads wear a coloured ring so you can protect them, and when a hero squad's last
  soldier falls it's **lost forever** (the Heroes tab remembers where). If the general dies, every hero card on the run is lost.
- **Extract or die.** Hold an extraction point for 20 seconds to bank everything you carry. If the general falls you keep only
  a quarter of the gold and salvage, and lose the gear and sealed boosters you found. The army is spent either way, so the
  next expedition starts with new boosters. Closing the game mid-expedition counts as a loss.
- **Loot is for next time.** Gear found on an expedition can be equipped from the **next** expedition on, and sealed boosters
  open next time. Gear bought from the camp merchant can be used straight away.

## Controls

Deckbuilder:

| Action | Desktop | Touch |
|---|---|---|
| Select a stack | Click it (board or bench) | Tap it |
| Move, swap or place | Click a tile | Tap a tile |
| Bench a stack | Right click, or Bench | Bench button |
| Speed | 1× / 2× / 4× button | Same |

Expedition:

| Action | Desktop | Touch |
|---|---|---|
| Move | WASD / arrows | Left stick |
| Aim | Mouse | Automatic (nearest monster) |
| Attack / charged sweep | Left click / hold | Sword button / hold |
| Block, parry | Right click (tap just before a hit to parry) | Block button |
| Dodge | Space | Dodge button |
| Rally, Charge, Hold, Retreat | 1, 2, 3, 4 (Charge aims at the mouse) | Bottom row (Charge aims at the nearest enemy group) |
| Army ability | R | Army button |
| Gear abilities | Q, E | Q / E buttons |
| Use, open, extract | F | Use button (appears when something is close) |
| Zoom | Mouse wheel | Pinch |
| Pause | Esc | II |

On short screens (phones held sideways) the interface scales up and the deck screen switches to a compact layout with the
bench in the side panel. Settings has text size, sound, vibration, **Low effects** (also `?lowfx` in the URL), reduced
flashes and fullscreen. On iPhone, Share, then Add to Home Screen, installs it as a fullscreen landscape app.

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
godot --headless --path . --script tests/deck_tests.gd
```

```bash
godot --headless --path . res://tests/deck_flow.tscn
```

```bash
godot --headless --path . --script tests/action_tests.gd
```

```bash
godot --headless --path . res://tests/action_flow.tscn
```

```bash
godot --headless --path . --script tests/run_tests.gd
```

```bash
godot --headless --path . res://tests/flow_test.tscn
```

`deck_tests.gd` covers the deckbuilder: packs and keep-2, merging and placement, no edits during a wave, aura reach and
highlights, Mark, once-per-wave effects, contiguous expansion past 6×5, rewards that can't be claimed twice, the boss premium
pack, permanent deaths, determinism, all 100 armies having 7 variants and a mechanic, a 1000-versus-500 troop benchmark, and
two playtest bots (horn and arrows, shield wall) that must win a seeded 10-wave run. `deck_flow.tscn` drives the real
screens from the home Play tab through packs, a wave and the end of the run.

`action_tests.gd` covers the expedition-era rules (including heroes coming home only with survivors, lost heroes, residents,
village tiers, buildings, jobs online and offline with the 8-hour cap, and converting old villages): seeded booster generation (determinism, pack shapes, finish rates, luck,
faction rarity and unlocks), army building, that every point of interest in a region is reachable, the army fighting on its own,
each signature mechanic (Terracotta reassembly, Forgotten Legion raising kills, the Roman testudo, English archers keeping
their distance, Mongols firing on the move, Viking berserkers, the Persian reserve, Samurai parries), commands and cooldowns,
the general's parry and block, and a 600-unit benchmark. `action_flow.tscn` drives the real scenes: camp, boosters,
the reveal, compare and pick, deploy, a fight, extraction, banking, the next-expedition gear rule, death rewards,
an interrupted expedition, old-save conversion and prestige. `run_tests.gd` and `flow_test.tscn` still cover the retired card-battle mode's rules.
GitHub Actions runs all six on every push and then publishes the web build to GitHub Pages.

Preview hooks for the old mode (they never touch your save): `?demo=pack`, `?demo=battle`.

## Branches and versions

- **`develop`** is where new work goes. Every push to it (and every pull request) is built and runs all six test suites,
  but it doesn't change the live game.
- **Publishing:** merging `develop` into the release branch (`claude/gallant-dirac-ixjz1u`, the repository's default; `main` also
  publishes) builds, tests and deploys to GitHub Pages.
- **Version numbers are automatic.** `VERSION` holds MAJOR.MINOR (now `0.0`). Each published build gets the next patch number,
  starting at **0.0.1**, and is tagged `v0.0.1`, `v0.0.2`... Develop builds are labelled like `0.0.3-dev+abc1234`. To start a new
  series, change `VERSION` (e.g. to `0.1`) and the next release is `0.1.1`. The game shows its version on the title screen and in Settings.

## Project layout

```
data/deck/              factions.json (the 100 armies, 7 variants each), monsters.json (the Monster Pack), run.json (every
                        deckbuilder number: waves, gold, board costs, scaling, bosses, mechanics)
scripts/deck/           deck_cards.gd, deck_board.gd, deck_sim.gd (stack-level combat and the keyword engine), deck_run.gd
                        (the run), deck_screen.gd, deck_card_view.gd, deck_render.gd (MultiMesh troops)
tools/gen_ui_art.py     the pixel UI kit and the deckbuilder battlefield textures
tools/build_roster.py   writes data/deck; tools/gen_deck_art.py generates the 100 armies' placeholder sprites
data/action.json        rarities, finishes, booster tiers, traits/gear/relics/leaders, synergies, army abilities, commands,
                        the general, monsters, elites, bosses, regions, escalation, events, equipment, progression, prestige
data/armies/            factions.json (16 factions: units, doctrine, ability, weakness, how to play), units.json (classes)
scripts/action/         army_gen.gd (seeded boosters, army build), sim.gd (data-oriented battle sim and doctrines),
                        unit_render.gd (MultiMesh drawing), fx_layer.gd, general.gd, director.gd (escalation),
                        region_gen.gd, field.gd (an expedition), booster_view.gd, acard.gd, camp.gd (menu panel), progress.gd,
                        touch_button.gd, home.gd (the live village home screen), home_rules.gd (heroes, residents, jobs, growth)
scripts/core/           data_db.gd, game_state.gd (profile and saves), sound.gd
scripts/world, rules    the old village mode (village, expedition, card battle), kept as a keepsake
shaders/                unit_mm.gdshader (sprite-strip frames for MultiMesh), holo/foil (card finishes), postfx, fog
tools/gen_army_art.py   faction soldier strips, the general, elephants, card frames for all 7 rarities, booster wrappers, icons
tools/gen_art.py        older placeholder art (monsters, tiles, props, village); tools/gen_audio.py sound and music
tests/                  deck_tests.gd, deck_flow.tscn, action_tests.gd, action_flow.tscn, run_tests.gd, flow_test.tscn
```

Every number (odds, stats, costs, escalation, doctrines) lives in `data/`.

## Saves

Desktop: `user://profile.json`, written to a temp file then renamed. Web: browser `localStorage`. The new game lives under
`bpa` in the same profile. A run is saved when it starts (the army is spent at that moment) and settled when it ends;
an expedition that was interrupted counts as a loss on the next load, so closing the tab can't duplicate an army.

## Performance notes

The battle sim keeps every unit in packed arrays with a counting-sort spatial grid, staggers AI thinking, routes around
obstacles with a flow field toward the general, and draws all units through one MultiMesh per sprite strip plus one for
shadows. Headless (native, this repo's CI-style machine) a step with 600 units takes about 5-6 ms. A normal expedition runs
100-250 units at once (the director caps monsters at 260). Web builds run slower than native, and real phone frame rates
haven't been measured yet. The browser screenshots in development came from headless Chromium with software WebGL.

## Look and sound

The map and village use a **low 3/4 camera**: the ground is drawn at 75% height (foreshortened 16×12 tiles, so pixels stay
crisp) while soldiers, trees and buildings stand upright with soft contact shadows. Light pools and fog lie flat on the ground,
fog drifts in horizontal banks, and the top of the screen fades into a horizon haze, so the 2D world reads as a 3D stage.

The art aims at a REPLACED-like mood using generated placeholders: sprites are shaded with a rim light and carry **normal maps**,
so campfires, lanterns and moonlight wrap around them. A post-process pass adds a soft bloom, cool shadows and warm highlights,
a vignette and film grain. Drifting fog, rain and snow layers and a dark foreground foliage layer that parallaxes faster than the
ground add depth, and light shafts rise over fires. **Low effects** turns the lights and the grade off.

**Interface.** The UI is a pixel-art kit: 9-slice panels with brass trim, chunky buttons with a lip that sinks when pressed
(gold for the main action, red for danger, green for go), tabs, resource chips, pixel bars, ribbons and dividers, all generated
by `tools/gen_ui_art.py` into `assets/gen/ui/` and assembled in `scripts/ui/ui_kit.gd` (`UIKit.install` applies the theme
everywhere). The deckbuilder's battlefield (grass, dirt lanes, fenced plots, the camp palisade) comes from the same script.
Text uses two open-licence pixel fonts in `assets/fonts/`: **Pixelify Sans** for body text and **Jersey 10** for titles
(SIL Open Font License; the licence files sit next to the fonts).

All audio is original and synthesised by `tools/gen_audio.py`: sound effects (paper tear, flips, holo chime, hits, horns),
looping ambience (fire, rain, wind) and a music loop per territory plus night, village and battle.

## Art placeholders

All art is original and generated by `tools/gen_army_art.py` (the new game's soldiers, general, card frames and wrappers:
`assets/gen/army/`, `assets/gen/cards/aframe_*.png`, `agem_*.png`, `assets/gen/packs/booster_*.png`, command icons) and
`tools/gen_art.py`. Every image is a placeholder meant to be replaced by hand-made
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
