# Booster Pack Army

You are the king. Build an army out of booster packs, set it out on a battlefield in front of your camp, then take the field
yourself and hold the line against a hundred armies from history, prehistory, myth and the future. If the king falls, the
run is over. Runs are the whole game: what carries over between them is your **Binder** of collected cards, your King's
look, your records and your settings.

**Play in the browser:** https://sugnauk.github.io/BoosterPackArmy/ (best on a phone held sideways).

Built with Godot 4.4 (GDScript, Compatibility renderer), landscape-first for touch, and playable with mouse and keyboard.

## Your king

On first launch the **King creator** opens (and the **King** tab reopens it any time):

- **Looks:** build, skin, face, hair and beard, headgear (a crown, circlet, plumed or horned helm, hood or laurel), armour,
  cape, weapon and shield, in your own colours and metal. It's a layered pixel paper doll, and it *is* the sprite you play.
- **Name and heraldry:** a name and epithet ("Aldric the Bold"), and a coat of arms (division, colours, charge) carried
  on your banner in battle.
- **Origin and class:** an origin gives a small edge every run (an extra squad, gold, a faster retinue, more health, a
  sturdier camp or a premium wildcard in the starting hand); the class (Warlord, Marshal, Ranger, Priest) shapes how the king fights.
- **Voice:** a battle cry and pitch, heard at the start of every wave and when you rally or charge.

The king doesn't level up: the army is what wins. He fights with a 3-hit combo, a charged sweep, block and **parry**
(block just before a hit) and a dodge, and wears the gear from the Merchant.

## A run

**The conquest globe.** The campaign is the conquest of Earth: a 3D pixel globe floating in space (World map in the
Enemy panel, and after every victory), with the 100 stages as territories where their armies stood: Troy, Thebes,
Rome, Hastings, Tenochtitlan, Waterloo, Stalingrad... and the far future's Neo-Tokyo and Antarctic Hive. The campaign
moves through its **nine ages** (I Ancient Legends to IX The Far Future). Within the current age you choose which open
territory to march on (gold flags; red banners are bosses); its army and difficulty are that stage's own. **Beat every
boss of the age** to reach the next; the other territories are optional (take them for cash and growth, or march
straight on the bosses), and once the age is over the ones left are passed by. Beating the last age's bosses wins the
campaign; Endless follows. Drag to turn the globe, scroll or pinch to zoom, click a territory to see its army and boss;
your army's shield travels along an arc to the territory you march on. The globe is low-poly: a faceted icosphere with
raised continents and ranges, low-poly clouds, and a low-poly landmark per territory (temple, castle, city, base) in its
state's colour. (`scripts/deck/globe_view.gd`; the relief map and places come from `tools/gen_globe.py`, coastlines from
Natural Earth; the landmarks from `design/models3d/props/globe.py`.)

The 100 stages are the armies of the level roster, in time order (the prehistoric tribes to the far future); 42 of
them are led by a featured boss.

The campaign is being rebuilt as **100 stages** (design/campaign/blueprint.md), each with its own hand-drawn army
(design/art/). Stages with art so far (1-11: the Neanderthal Tribe to the Neo-Babylonian Empire) fight with those units, animated and turning
through their three-quarter views, and their boss appears on the blueprint's boss waves (Hector on 3, Achilles on 5,
Sun Tzu on 7, Leonidas on 10). Beating a boss gives **their pack**: the boss as a mini figure leading a **squadron** of
their own troops on one plot (no aura: the squadron has **fight IQ** instead: it gangs up on the wounded, pulls back to
catch its breath when hurt, and its shooters keep their distance), plus Rare-or-better troops of that army. Later waves
keep the older armies' look (but fight under their roster name and boss) until their art arrives. The level roster
(design/campaign/level_roster_13_100.csv, plus the blueprint for 1-12) is the authority: tools/build_campaign.py stops if
the blueprint and the roster ever disagree.

Your **general stands on the grid** too: he starts each round on his own plot (a royal plate with a gold frame and a crown). Click his plot, then
another, to move him; a company on that plot swaps with him. The planning camera always frames the whole placing area.
Enemy archers and casters stand their ground when you close in (they no longer back away).
Beat wave 100 and the run is won, then it carries on into **Endless**: every wave a random mix of armies, a little
stronger each time. Each wave:

1. **Open your packs and keep up to 2 of each one's 4 cards.** A run starts with a **hand of five packs** (Attack, Support,
   your age's own, Recruit and a Wildcard with better odds; Merchant Princes make it premium): pick three, and they open
   one after another. After that, every pack the game hands you arrives in its own short scene (tap to skip): a beaten
   army's pack is pulled from its fallen banner and slammed onto the table, a boss's drops in front of a burning skyline
   with the boss towering behind it, a Legend sinks down a column of gold light. Packs you buy wait in plain sight, a
   fanned stack in the corner of the field with a count on it (tap one to open it, or **Open all**); the shop offers
   **Open now** after a buy, and START WAVE asks before leaving any unopened. Opening is a show: the pack floats in under god-rays (and strains, leaking light at the seam, when something big is inside); drag across its top to tear it (it rumbles, ticks and sparks along the tear in the colour of the best card inside; a tap squeezes it first, and the foil flares as it rips); packs in the shop and the stack tilt, lean and wiggle under the pointer like the cards do; the cards slide out into a fan with their backs glowing in their rarity colour; hover a face-down card (Epic and up tremble and hum) and flip each one (Rare and up shiver first and flash as they land) for a celebration that grows with rarity (Epic and Legendary get rays, a banner and a shake; Mythic and Secret must be **held** to reveal, then burst); the keepers fly to your bench and the rest burn away. **Fast** speeds it up, and Reduced flashes tones it down. Keeping fewer cards than you may asks first (switch that off in the prompt or in Settings). Then visit the **shop**, which sells boosters only: Attack,
   Support, Economy, Style (every card from one style), Elite (Rare+) and, late on, Mythic. Three are on offer each
   round; rerolling costs 2 gold, +1 each time. Bosses drop a premium booster (Rare or better). You can sell a stack for
   gold.
2. **Set your formation.** Your battle line is a grid of plots facing the enemy's line across no-man's-land: **20 wide by 10 deep** at the start,
   bought bigger 4 columns or 2 rows at a time (60 by 30 by the end game, and no cap in Endless). Every card is a squad;
   the same unit and rarity merges into one stack with no cap. The grid reads on any ground: free plots are sunken
   sockets with bright corner brackets and a faint "+", occupied plots are raised plates in the company's **category
   colour** (red brawler, orange reach, green ranged, blue support, yellow economy) with a dark seam between neighbours.
   Selecting a stack frames it in gold, makes every free plot glow where it can go (green under the pointer; amber where
   it would swap with a company) and lights up the plots and allies it affects and its attack reach. Pick one stack as your **retinue**: it marches with the king and obeys Rally, Charge,
   Hold and Retreat. Or lead alone. Arrows show the selected and hovered company's plan (every company's, faintly, on
   a small army): straight at the enemy, or, for fast units
   (cavalry, chariots, beasts) on the outer quarter of your line, a ride round the flank. There is **no fog of war**:
   the whole enemy army, its boss and its formation stand in plain view while you plan, and the Enemy panel's free
   recon cards say what they will do (their plan, riders on a wing, the boss's timing) and the counter to each.
3. **The tally.** Press START WAVE and every effect is worked out, Balatro-style, into a final **Attack and Health** per
   troop for each stack: base card and rarity, then scaling (veterans), then buffer cards' **adds**, then their
   **multipliers**, then **style sets**, in board order. Each support card pulses and floats "+2 ATK" or "x1.5" over the
   stacks it boosts, then every stack shows its totals (tap to skip). The troops then spawn with exactly those numbers
   and simply fight.
4. **The stand-off.** The grid fades away and the two lines go all out. Every soldier fights by two patterns
   (`scripts/deck/tactics.gd`), shown on its card as e.g. "CHARGE · CLEAVE":
   - **Movement pattern** (the whole company): **Charge** (nearly everyone: the company marches straight at the nearest
     enemy from the first second and never falls back), **Flank** (fast units on the outer quarter of the line ride round
     and hit from behind), **Skirmish** (shooters walk up into range, then shoot), **Escort** (healers, drummers and
     quartermasters follow the nearest charging company) and **Guard** (defends on purpose: holds its post, fights only
     what comes near it and takes 25% less damage while braced there; shield walls, pike and spear walls, artillery,
     machine guns, anti-tank and air-defence teams, engineers and trap-setters).
   - **Attack pattern** (each soldier): **Strike** (the nearest foe), **Cleave** (also hits up to two beside it for half),
     **Lance** (the first blow after a run hits 1.6x), **Volley** (spread fire), **Snipe** (the wounded, shooters and
     healers first), **Barrage** (area fire at the thickest knot) and **Mend** (heals the most hurt ally).

   Both armies use the same rules. A guard's plot shows a ring instead of an arrow. **Hits from the
   side do 1.4x and from the rear 1.8x** (and shake morale), and the enemy's fast units do the same to you. After 45
   seconds even the guards leave their posts and everyone hunts the nearest foe. You play the king in real time. Bosses lead from the rear, charging through
   your line or dropping a barrage on telegraphed plots.
   **You are the king, and only his fall ends the run.** He is a chess king: slow, a short sidestep rather than a dash,
   steady melee without burst; he tips the last few fights and the early waves. If your whole army falls he fights on
   alone, and a king who survives rebuilds from his cash. **His aura** is a golden circle on the ground around
   him (dashed rim, a pulse rolling outward): soldiers inside it hit harder and take less damage, so it pays to push
   with your troops rather than hang back. A small ring under every soldier shows its side (blue yours, gold while
   inside the aura, red the enemy). While planning, each of your companies carries a small badge in its category colour
   (icon and troops) sized to fit its plot, so a packed board stays readable; the hovered and the selected company's
   badge adds its name. In the fight the badges are gone so nothing hides the action.
   **Every death is felt.** Your soldiers die slowly enough to see it: a flash as the blow lands, a stagger back, the
   knees buckling, a heavy topple and a thud with a puff of dust, the colour draining from them as they fall; a helmet
   or sword flies off and lies on the ground a moment. They bleed in the colour you chose in the King
   creator (splashes, spatter on hits and a pool spreading under every body) (enemies bleed red, or blue if yours is too close to red); the bodies
   stay on the field for the wave, the troop count blinks and the screen's edge reddens when many fall at once, and a
   company wiped out tolls a bell. Enemies are flung away with a white flash and a splash and a crunchy ting; each one is squashed by the hit, launched
   through the air turning over (some in a full spin) and slammed into the dirt with a bounce and a puff of dust; the
   king's kills chain into a streak, and elites and bosses burst with coins. A few deaths get their card: a boss's card
   flips out of him and shatters into foil shards, one of your Rare-or-better (or honour-finish) cards wiped out flips
   out small and burns away from its edges in red, and an elite your side kills has its card torn in half. Every kill
   by the king or his retinue flicks a small gold notch up from the body, tallied over him in gates of five.
5. **The report:** troops lost (for good), damage, healing and kills per stack, the MVP, the king's kills, the gold
   breakdown, flank hits landed and taken, and what grew.

### Supply

Boosters decide **which** troops you recruit; nothing caps **how many** you field.

- **Two economies.** In the run you spend Balatro-style **cash ($)** on boosters, rerolls and the grid. Each wave also
  adds to the run's **spoils**: **gold** for the King's Armoury, all of it banked when the run ends, in victory or defeat.
- **Nothing limits the army.** There is no support cap, no food to run short of, and no tents or horses to ration: field
  as big an army as your boosters give you. As you conquer, the front moves across the world in 10 legs (the Ice Age
  steppe ... the stars).
- **Break camp** once between waves: **Press on** (+10% cash and haul), **Rest** (heal some of the fallen, but the
  enemy gathers), **Improve the settlement** (a palisade, for cash) or **Return home**.

### Retired hubs

The village hub and the Town that replaced it (its buildings, Treasury coin, raids and heroes) are retired: the title
menu is the hub now. Loading an older save drops them once (`Progress.ensure`) and keeps the Binder (its old slot ids
brought up to date), the King, the records, the settings and the campaign progress (moved onto the current timeline).

**Leadership:** deeds on runs earn the king leadership XP:
- keeping a large army in the field;
- winning while outnumbered;
- bringing companies through with few casualties;
- long campaigns, foraging and resting.

Each level is a point to spend in the King area on Logistics, Tactics,
Recovery or Fieldcraft.

### Your army: a deck of soldiers

Your boosters draw from **your own pool, never the enemy armies**: 87 soldiers in **16 styles**: Cadets, Militia,
Knights, Samurai, Vikings, **Terracotta**, Legion, **Marines**, **Space Marines**, Pirates, Arcane, Undead, **Dragons**
(whelps up to the Elder Dragon), Constructs, Beasts, and the Warband (the old Monster recruits). Every soldier has a
**category**:

- **Brawler** (fists, claws, clubs: short reach, fast and tough), **Reach** (spears and swords), **Ranged** (bows, guns,
  fire);
- **Support**, buffer cards that boost the plots around them, e.g. "Drill Sergeant: Cadets within 3 plots x1.5 ATK",
  "Signifer: adjacent stacks +2 ATK, +4 HP", "Field Medic: x1.4 HP within 2". Some boost everyone, some only a style;
- **Economy:** Tax Collectors (gold per wave), Royal Treasurers (raise the interest cap), Quartermasters (+1 card in every
  booster), Logistics Officers (a free reroll), Forge Masters (better rarities), Recruiting Officers (neighbours gain
  troops every wave), Pirates (gold per kill). Economy cards pay only while they're on the board.

**Scaling cards** grow for the rest of the run (Cadets +ATK every wave they survive, the Gear Mint +HP). **Style sets:**
field 2, 4 or 6 stacks of one style for its bonus (Terracotta reassembles, Dragons burn, Marines gain range, Space Marines
toughen, Undead rise, Constructs regenerate, Pirates plunder gold). The planning panel lists your sets and the next
wave's income. **Gold:** a clear pays 5 (more every 10 waves and on bosses) plus **interest**, +1 per 10 gold held, up to
3, so saving pays. Gold buys boosters, rerolls and board expansions.

The run ends when the **king falls** (or you abandon it, or return home); losing your whole army does not end it.

**Difficulty.** Enemy armies grow to roughly match a well-run army: about 60 at wave 1, 300 by wave 6 and 600 by
wave 12. In the battle-bot tests, a **careful** king clears about 13 waves: quality over quantity, supports behind the
melee, fast units on the flanks, and resting before bosses. A **greedy** king who takes every big company and
over-expands falls first.

### 100 armies, 7 variants each

**Every army has its own leader**, drawn as a detailed 40–56 px sprite. Some examples: Alexander on Bucephalus, Hannibal
with an eyepatch on a war elephant, Ramesses in his chariot, Qin Shi Huang in his bead-strung crown, Sobieski with hussar
wings, Napoleon on a white horse, Odin on eight-legged Sleipnir with his ravens, Sun Wukong on his cloud, Ravana's ten
heads, Emperor Sol's sun halo, the Brood Queen and the Omega titan. Each leader has an animated aura (lightning, fire,
frost, holy light, void, plasma, time...). When a boss takes the field, a portrait card slides in with their name.

Every wave is one of **100 armies**: 70 historical, 10 prehistoric, 10 mythological and 10 futuristic, each with its own
units, a commander and a **signature mechanic** (Roman formations, Mongol mobility, Hannibal's elephant charge, Terracotta
reassembly, Aztec captures, nanite self-replication, dinosaur knockback...). **Rarity is separate from identity:** every army
has 7 named variants, from Common to Secret (Roman Militia → ... → Holographic Caesar's Legion). The campaign climbs from
Common to Secret over the 100 waves.

Each army brings **5 signature units**, one per category, each with its own sprite: a brawler, a reach unit, a ranged
unit, a **support** and an **elite** (Phalangites, Companion Cavalry, War Drummers, Cyclopes, Battle Tanks...), plus its
era's **shared basics** (16 in all: levy, tribesmen, thralls and patrol bots). Early, low-rarity waves are mostly basics;
higher rarities bring more signatures and elites. Enemies resolve the same way you do: each support group in a wave
raises the whole wave's ATK and HP (+8% each, up to +40%). Enemies have no economy.

### Screens and layout

The game is laid out for **landscape**: desktops of any size (1024×600 up to ultrawide) and phones or tablets held
sideways. Every screen re-lays itself out live when the window is resized or the device rotated.

- **Title (the hub):** one big **MARCH** (straight into a run) with a dock either side: the **Binder**, the **King**
  (his look, leadership, class and Armoury), **Records** (journal and Hall of Fame) | **Settings**, Fullscreen and Sound
  (`scripts/hub.gd`). Each opens full screen over the title with a way back; a run ends back on the title.
- **Planning:** a top bar (wave, cash, army size, Fit, Menu); separate panel buttons on the right
  edge (**Enemy, Unit, Styles, Supply, Board**), each opening its own panel (Enemy on the left, the rest on the right);
  and a bottom tray with the bench and an always-visible **Booster, Shop and START WAVE**. Phones start with the panels
  closed so the field gets the screen; selecting a company opens Unit. In the shop, buying a booster spends all your
  gold on as many of it as you can afford ("Buy x3 ($24)"), and they open one after another. Boosters, the shop, camp and the report are modals
  with a fixed footer, so their buttons never scroll away.
- **Battle:** the king plate top left with Rally, Charge, Hold and Retreat under it; top centre the wave and flank
  counter over the **tug of war** (`scripts/deck/battle_tug.gd`): one wide bar the two armies push across, weighted
  by health still standing, with each side's troops on its ends, a sparking clash line that slides smoothly, a pale
  strip for ground just lost, chevrons scrolling across the side that is gaining, an even-point notch and a verdict
  under it (EVEN, GAINING, WINNING, ROUTING THEM, LOSING, ON THE BRINK); toasts queue under it and fade.

### Between runs

Every company you field goes into the **Binder** (`scripts/deck/binder.gd`, rules in `scripts/deck/binder_rules.gd`,
pages from `tools/build_binder.py`): one page of troops per age, one per campaign army (its bosses and five units), and
the Retired cards. The spoils' gold buys the King's gear in the Armoury, and leadership points from his deeds go into
Logistics, Tactics, Recovery and Fieldcraft. The Hall of Fame keeps your best runs and their seeds.

**A run isn't saved mid-way:** closing the tab during a run loses it. The earlier expedition mode is retired; its engine now
runs the battles.

## Controls

| Action | Desktop | Touch |
|---|---|---|
| Select a stack / move it | Click it, then click a plot | Tap, then tap a plot |
| Bench a stack | Right click, or Bench | Bench button |
| Move the planning view | Mouse wheel zooms, middle-drag or WASD pans, Fit | Pinch, two-finger drag, Fit |
| King: move | WASD / arrows | Left stick |
| King: attack / charged sweep | Left click / hold | Sword button / hold |
| King: block, parry | Right click (just before a hit to parry) | Block button |
| King: dodge | Space | Dodge button |
| Retinue: Rally, Charge, Hold, Retreat | 1, 2, 3, 4 | Bottom row |
| Gear abilities | Q, E | |
| Battle camera: zoom, back to his shoulder | Wheel, F | Pinch, double tap |
| Look at a dispatch | Click the banner | Tap the banner |
| Pause | Esc | II |

On short screens (phones held sideways) the interface scales up and the deck screen switches to a compact layout. Settings
has volume sliders (music, effects, ambience), text size, vibration, **Graphics** (Auto, Low, Medium, High; Auto is
Low on a phone and High elsewhere; `?lowfx` in the URL means Low), reduced flashes and fullscreen. The preset
(`scripts/core/gfx.gd`, the one place anything asks "is this a phone?") sets the battlefield's render scale and how low
the dynamic resolution may go, shadows, glow and lights, the units' level of detail, the effects' caps (blood, sparks,
dust, flames, shots, stuck arrows), weather and ability particles, the see-through troops in the shoulder view and the
sound voices. Low: render scale 0.67 (floor 0.5), no shadows, glow or dynamic lights, a quarter of the effects; Medium:
0.85, glow and three lights, half the effects; High: everything. The battles play the same on every preset. On iPhone, Share, then Add to Home Screen, installs it as a fullscreen app.

## Run it locally

1. Install [Godot 4.4.1](https://godotengine.org/download) (standard build).
2. Open `project.godot` and press Play.

Web build: install the 4.4.1 export templates, then

```bash
godot --headless --export-release "Web" build/web/index.html
```

Serve `build/web/` with any static server. The build has threads off, so it needs no special headers.

The published build uses a **slim web engine**: Godot's release web template rebuilt from source without the modules and
engine classes the game never uses (`tools/web_build/`: `custom.py` lists each module and why, `profile.gdbuild` the
disabled classes, `build_template.sh` builds it with emsdk 3.1.64). CI builds it once per Godot version + profile, caches
it, exports with it (`custom_template/release`) and falls back to the stock template if that fails; the job summary
shows which one shipped and every file's size. To use it locally:

```bash
source emsdk/emsdk_env.sh   # emsdk 3.1.64; pip install scons
tools/web_build/build_template.sh path/to/godot-4.4.1-stable build/slim/web_nothreads_release.zip
# then point the Web preset's custom_template/release at that zip (don't commit the path), export, and finish:
python3 tools/web_build/finish_web.py build/web --engine slim
```

`finish_web.py` swaps in a service worker that caches every file by its content hash, so a returning player only
downloads what changed (a game update keeps the cached engine). If the game starts using something the profile switched
off (physics bodies, navigation, Ogg/MP3, glTF, networking, non-Latin text), turn it back on in `tools/web_build/`.

### Tests

```bash
godot --headless --path . --script tests/deck_tests.gd
```

```bash
godot --headless --path . res://tests/deck_flow.tscn
```

```bash
BOT_QUICK=1 godot --headless --path . res://tests/deck_battle.tscn
```

```bash
godot --headless --path . res://tests/quick_battle.tscn
```

```bash
godot --headless --path . --script tests/action_tests.gd
```

```bash
godot --headless --path . --script tests/hub_tests.gd
```

```bash
godot --headless --path . res://tests/hub_flow.tscn
```

`deck_tests.gd` covers the deckbuilder rules: the two pools (5 categorised units and sprites per army, 16 basics, 70+
player soldiers in 14+ styles, no enemy cards or economy in the wrong pool), the tally (adds before multipliers, filters,
moving a support, sets, determinism, soldiers spawning with exactly the tallied numbers), interest and its cap, economy
cards, scaling, the shop (kinds, prices, rerolls, free rerolls), selling, enemy waves mixing signatures and basics, packs
and keep-2, merging and placement, no edits during a wave, the big
grid (contiguous growth from 20x10 to 60x30 with placements kept), rewards that can't be claimed twice, the boss premium
pack, the 100-wave campaign (one army per wave in order, bosses every 5th, rarity climbing, Endless mixes and growth,
winning at 100 without ending, the king's fall ending a run), all 100 armies having 7 variants and a mechanic, and a
benchmark. `deck_flow.tscn` drives the real screens from the title's MARCH through packs, a wave on the battlefield and the
end of the run, including the shop and the tally. `deck_battle.tscn` runs two **battle bots** (careful and greedy). Each buys boosters, and a scripted king plays 15 waves on the real battlefield (both early
bosses included) and must clear at least 6.
With `BOT_QUICK=1` (as CI runs it) every wave is a **quick battle** (below); without it the bots fight on the full 3D
battlefield. Each wave's line starts with its wall time, so the two can be set side by side; `BOT_PROF=1` adds where the
time went. `quick_battle.tscn` plays the careful bot's first 3 waves and the greedy bot's first 2 (its boxes on drawn
routes), once in full 3D and once quick from the same seed, and checks every wave ends identically: the winner, each
company's troops, losses and kills, the battle's length to the tick, the king's kills, flanks and the
gold.

**Quick battles** (for playtesting the shop, packs and battalions fast): add `?quick` to the web URL, set `BOT_QUICK=1`
for the bots, or switch on *Dev: quick battles* in Settings (from the next run). The fight is the real one: every tick
is `DeckField._battle_tick` (the sim and its physics, the battalions, the king on autopilot), and the
unseen opening move keeps its length. What is skipped is the presentation: no 3D unit models or animation, effects,
blood, shots, weather, camera beats, opening tour or cinematics, hit-stops or slow motion. Each frame runs as many ticks
as fit in 12 ms, and the screen shows the armies as dots from above, the battle clock and a **Skip to result** button;
the wave then ends in the normal report. `scripts/deck/quick_battle.gd` holds it; DeckField only has guards (`quick`).
Outcomes match the full battle exactly because nothing the battle decides reads the presentation: the hit-stops and
slow motion only delay ticks, and the one logic roll that used the global random stream (the order of an army pack's
offers, which the battle's effects also roll) now uses the run's own. The speedup is bounded by the sim itself (about
half to two thirds of a full battle's time headless): about 2-3x. Measured in CPU seconds a wave, careful bot,
waves 1-10: 11.3 full, 5.2 quick; stage 72 (BOT_START=72): 14.5 full, 6.2 quick.

`action_tests.gd` covers the battle engine the deck battlefield runs on (`scripts/action/sim.gd`): squads built from real
deck cards fighting on their own, ranged units keeping their distance, abilities, commands and cooldowns, the general's
parry and block, and a 600-unit benchmark. `hub_tests.gd` covers what carries over between runs: the Binder's pages and
slots, a finished run's record, and old saves (the Town, its coin, raids and heroes dropped; the binder, the King, records,
settings and campaign progress kept). `hub_flow.tscn` drives the title menu: an old save loading, MARCH into a run and
back, the Binder, the King, Records and Settings.
GitHub Actions runs all seven on every push and then publishes the web build to GitHub Pages.

## Branches and versions

- **`develop`** is where new work goes. Every push to it (and every pull request) is built and runs all seven test suites,
  but it doesn't change the live game.
- **Publishing:** merging `develop` into the release branch (`claude/gallant-dirac-ixjz1u`, the repository's default; `main` also
  publishes) builds, tests and deploys to GitHub Pages.
- **Every update has a version number.** `VERSION` holds the full number, and each update (every commit pushed to
  `develop` or the release branch) bumps it once with `python3 tools/bump_version.py`: 0.0.1, 0.0.2, ... **0.0.100**, then
  **0.1.0**, 0.1.1, ... 0.1.100, then 0.2.0. Commit messages start with the version (`v0.0.4: ...`). CI builds the game
  with exactly that number (it fails on a malformed `VERSION`), and published builds are tagged `v<version>`. The game
  shows its version on the title screen and in Settings. The rule is in `CLAUDE.md`, so every Claude session follows it.

## Project layout

```
data/economy.json       the army's economy: route legs, healing, the spoils, leadership
                        (written by tools/build_economy.py; rules in scripts/deck/supply.gd)
data/deck/              factions.json (the 100 armies: 5 units each, 7 variants), recruits.json (your pool: soldiers,
                        styles and set bonuses, the shop, interest, selling), monsters.json (the Warband's stats),
                        run.json (every other number: waves, gold, board costs, era basics, bosses, mechanics)
scripts/deck/           deck_run.gd (the run: 100 waves + Endless, resolve(): the pre-battle tally, gold, the shop), deck_board.gd (the grid), deck_cards.gd (cards, and
                        sim_squad: a card becomes real soldiers), deck_field.gd (the battlefield: the king, squads on
                        their plots, the retinue, marching enemies, bosses, the battle HUD), deck_map.gd (its terrain),
                        deck_screen.gd (planning and the run's screens), deck_sim.gd (the older tile resolver, tests only)
scripts/action/         king_look.gd (the king's paper doll), king_creator.gd, heraldry.gd, plus the battle engine below
tools/gen_ui_dark.py    the base pixel UI kit; tools/gen_ui_skins.py its Slate & Parchment skin;
                        tools/gen_ui_art.py the deckbuilder battlefield textures; tools/gen_logo.py the logo
tools/gen_king_parts.py the King creator's paper-doll parts (assets/gen/king)
tools/build_roster.py   writes data/deck (armies and run); tools/build_recruits.py writes recruits.json;
                        tools/gen_leaders.py draws the 100 unique army leaders (40-56 px, mounts, beasts, auras);
                        tools/gen_deck_art.py generates every deck sprite (500 enemy units, 100 commanders, 16 basics,
                        77 recruits incl. dragons, golems, mechs and power armour) and the category icons
data/action.json        rarities, the general, monsters, commands and the gear tables the battle engine and Armoury use
data/armies/units.json  the battle engine's unit classes
scripts/action/         sim.gd (data-oriented battle sim and doctrines), unit_render.gd (MultiMesh drawing), fx_layer.gd,
                        general.gd, camp.gd (the Camp: King, Armoury, Records, Settings), progress.gd (king level, gear,
                        settling a run), king3d.gd, touch_button.gd
scripts/hub.gd          the title menu, the hub between runs (MARCH, Binder, King, Records, Settings)
scripts/deck/binder*.gd the Binder (binder.gd) and its rules and save migrations (binder_rules.gd; data/deck/binder.json
                        from tools/build_binder.py)
scripts/core/           data_db.gd, game_state.gd (profile and saves), sound.gd
scripts/world/          atmosphere.gd and ground_layer.gd (shared by the battlefield)
shaders/                unit_mm.gdshader (sprite-strip frames for MultiMesh), holo/foil (card finishes), postfx, fog
tools/gen_army_art.py   the general, barricade and rival strips, command icons (and elephant/siege strips for gen_deck_art)
tools/import_units3d.py the 3D army units: bakes design/models3d/out into assets/gen/units3d + data/deck/units3d.json
tools/gen_art.py        the older monster and soldier strips, icons, fx, and the drawing helpers the other tools share;
                        tools/gen_audio.py sound and music
tests/                  deck_tests.gd, deck_flow.tscn, deck_battle.tscn, quick_battle.tscn, action_tests.gd, hub_tests.gd, hub_flow.tscn,
                        perf_bench.tscn (the combat benchmark, not a CI suite)
tools/web_build/        the slim web engine (custom.py, profile.gdbuild, build_template.sh) and finish_web.py (the
                        content-hashed service worker and the size report, run after every web export)
```

Every number (odds, stats, costs, escalation, doctrines) lives in `data/`.

## Saves

Desktop: `user://profile.json`, written to a temp file then renamed. Web: browser `localStorage`. The new game lives under
`bpa` in the same profile. A run is saved when it starts (the army is spent at that moment) and settled when it ends;
a run that was interrupted counts as a loss on the next load, so closing the tab can't duplicate an army.

## Performance notes

The battle sim keeps every unit in packed arrays with a counting-sort spatial grid, staggers AI thinking, routes around
obstacles with a flow field toward the general, and draws all units through one MultiMesh per sprite strip plus one for
shadows. Headless (native, this repo's CI-style machine) a step with 600 units takes about 5-6 ms. A normal expedition runs
100-250 units at once (the director caps monsters at 260). Web builds run slower than native, and real phone frame rates
haven't been measured yet. The browser screenshots in development came from headless Chromium with software WebGL.

What the battlefield does to stay fast:

- **A fixed-rate sim:** the fight ticks 20 times a second (`DeckField.sim_hz`) whatever the frame rate, and the units
  are drawn between the last two ticks (`UnitRender.ipos`; falls by their own clock; headings turn smoothly every frame). Everything
  that decides a battle (the king's input and abilities, the sim, its events, the end of the wave) runs in the ticks, so
  a seed plays out the same at 60, 30 or 20 frames a second (`BOT_DT` in `deck_battle` checks it). Below 4 frames a
  second the game slows down rather than piling up ticks.
- **The ground** (`ground3d.gdshader`) lays the blood (painted once into its own never-cleared texture) and the king's
  marks (his ring, aim, charge and swing arcs, the golden aura) on itself. The live 2D layer under it (planning marks,
  telegraphs, impact rings) re-renders only on frames those change.
- **Soldiers' animation** (`unit_vat.gdshader`): the shader plays each soldier's clip from its start time and speed
  and crossfades between clips itself, so a soldier keeps one slot in a persistent buffer per model and level of detail
  and is rewritten only when he moves, turns, flashes or changes clip (nothing per frame for a standing line; in the
  thick of a fight most still move every frame). Only buffers that changed are uploaded. The Compatibility renderer
  passes instance colour and custom data as half floats, so times go in on a clock that wraps every 32 s.
- **Bodies that have settled** stop ticking in the sim after 8 s (`BattleSim.DEAD_SETTLED`).
- **Shadows:** units cast no sun shadow (each has a contact blob under it); the props do, on a 2048 shadow map.
- **Bodies:** a body that has settled is written once into a static MultiMesh per model and level of detail (no shadow,
  never rewritten; an enemy body fades out in the shader) and leaves the per-frame unit lists.
- **Blood on the floor, nothing in the air:** a blow's spatter is not flown. Each droplet's landing spot is worked out
  from its throw (the same arc the flying blood used to have) and its speck is painted into the stain texture at once,
  so a hit shows as a fresh splat on the ground the same frame. Arterial jets lay their whole streak at once. The
  Blood setting (Full, Reduced, Off) still decides how much is laid. The blood is small, dense and messy: many tiny
  specks in a short cone plus a finer mist, drip trails from the faster ones, and small pools with specks around them.
  Shots and bodies leave scuffs, grains and scorches on the ground in the same way, with no sparks, clods, dust clouds
  or droplets in the air. Only smoke, fire and light still rise as motes.
- **The HUD** tallies every count and the tug of war in one pass over the soldiers five times a second (troops per
  soldier from a packed table by squad), and sets a label only when its text changes; the king's and the boss's bars
  follow every frame.

### Combat benchmark

`tests/perf_bench.tscn` is a measuring tool, not a CI suite. It plays fixed waves with a fixed seed, king and bot (the
greedy deploy of `deck_battle`), fast-forwards to first contact, then records per-frame timings: wall time, the timing
hooks in the code (`scripts/core/prof.gd`: the sim, gathering and writing the units, effects, HUD; off and nearly free
outside the benchmark), draw calls and primitives per viewport.

A phone-shaped window (wider than 2:1, e.g. 2400x1080) takes the phone limits, so Auto graphics is Low there;
`PB_GFX=low|medium|high` picks a preset. `tests/screen_bench.tscn` times the title menu (the hub) and a wave's planning view the same
way (`SB_WAVE`, `SB_FRAMES`, `SB_OUT`, `SB_SHOT`).

```
# headless: script CPU only (no rendering)
PB_WAVES=1,9,30,72,95 PB_FRAMES=300 PB_OUT=/tmp/bench.json godot --headless --path . res://tests/perf_bench.tscn
# windowed (renders; under Xvfb it's software GL, so compare runs relative to each other)
PB_WAVES=9,72 PB_FRAMES=120 PB_OUT=/tmp/bench.json xvfb-run -a -s "-screen 0 1280x720x24" \
  godot --path . --rendering-driver opengl3 res://tests/perf_bench.tscn
```

Each wave prints a summary line (means of every key) and the JSON holds every frame. Other knobs: `PB_DT` (the frame
step, default 1/30 s), `PB_SKIP` (frames left out of the summary), `PB_SHOT=<dir>` with `PB_SHOT_EVERY=n` (screenshots
of the whole screen), `PB_LIGHT=1` (the weak-device tier), `PB_ABL=noshadow,nounits,...` (switch parts off, see
`_ablate`), `PB_COLL=1` (crowd-motion metrics). In a web build the same names go in the page's query string
(`index.html?PB_WAVES=9,72&PB_FRAMES=60`), and summaries are printed to the console as `PB_SUMMARY {...}` lines: export
with a preset whose custom feature is `bench` and add `run/main_scene.bench="res://tests/perf_bench.tscn"` to
`project.godot` locally (the shipped Web preset leaves `tests/` out).

## Look and sound

**The battlefield is HD-2D, in real 3D** (`scripts/deck/deck_field.gd`): a perspective camera (`battle_camera.gd`)
looks down on a valley floor that rises into hills; soldiers, tents and trees are pixel sprites standing as billboards
(`unit_render_3d.gd`, `shaders/unit_billboard.gdshader`) that cast sun shadows, and bodies lie flat where they fell. Flat
things (the painted terrain, stains, plots, planning arrows, rings) draw top-down into a texture laid on the 3D ground
(`shaders/ground3d.gdshader`); numbers, projectiles and squad banners draw over the scene. A sun by time
of day, torches at dusk and night, depth haze and a tilt-shift blur finish it. The field is dressed like a war-torn
stage (`tools/gen_field_props.py`, `assets/gen/field/`): grass and reeds tinted per region, rocks and mossy boulders
on the flanks and hills; no-man's land littered with the mess of old battles (swords and spears stuck in the
ground, arrow clusters, shields, helmets, skeletons, bones, stakes, wrecked carts) over craters, scorch marks and mud
tracks painted into the ground; torn banners in the enemy's colours and campfires behind their line; crates,
barrels and braziers in your camp; burning wrecks with flickering firelight, smoke columns and rising embers, and
ash drifting across the field. Round the field, clear of the lanes and the boxes, stand **ruined buildings** in the
era's style, the old Town's buildings remade battle-damaged (`design/models3d/props/ruins.py`: a house, a farmstead and
a hall per era, roofs fallen in, walls broken off, timber burnt black, rubble at their feet; shell holes and a crater
from the Napoleonic era on): farms on the plains, a burning hamlet by a ford, gutted halls round a fortress or a dead
city (`tools/build_battlefields.py` "ruins", scaled by the biome). Some still burn. They aren't destructible, and the
Medium and Low graphics presets stand fewer. Your plots stay clear so the board reads. The 3D renders at full resolution and every
pixel texture is sampled with pixel-art anti-aliasing (texel centres held, only the one-screen-pixel seam between
texels blended), so sprites and ground stay crisp and steady while the camera moves, with no shimmer or crawl. The
battlefield's ground is HD: twice the texels per pixel of the 2D maps (`swatches_hd.png`, `decals_hd.png`, finer grass,
pebbles, cracks and bevelled decals), painted once; the live layer (stains, plots, rings) is drawn over it in the ground
shader. Starting a wave is one unbroken camera move from the planning view (a curve through three poses, eased at
both ends, no cuts): up and over the field to an establishing shot over the enemy line under a painted sky (`shaders/battle_sky.gdshader`:
a dithered gradient, the sun's glow and pixel clouds lit from its side), with a conifer treeline and two mountain
ranges on the horizon (`shaders/ridge.gdshader`: ridged peaks, faces lit or shaded by where the sun sits, gullies, rock
strata, snowcaps, mist pooling at their feet, hazing with distance), then swoops down behind the king. The fight camera rides **over the General's shoulder**, low among his men (about
5 m behind and 2 m up), looking where he walks or faces, smoothed; soldiers standing between the lens and him fade
to a dithered ghost (`unit_vat.gdshader`), and the nearer soldiers keep lighter levels of detail (it draws about a
quarter fewer triangles than the old thresholds would there). The wheel or a pinch zooms smoothly out to the
commander's view (high, about 29 degrees, framing between the king and where the fighting is, wide for a big clash
and pushing in on the last few, with short beats: a lean onto the boss's entrance, a pull-back toward a flank as it
lands, a slow turn at the end) and wider still, and back in; the zoom is remembered from wave to wave, and F or a
double tap returns to his shoulder. Middle-drag (two fingers on a phone) pans the wide view; it drifts back after a
few seconds. Whatever the zoom, pan or beat, while the king lives he never leaves the middle of the screen (70% across,
65% down, clear of the HUD). **Messengers** (`scripts/deck/dispatches.gd`) read the fight from the simulation and
shout short dispatches with a voiced bark: a flank breaking (a company losing a quarter of its men within 4 s), the
enemy on your rear, reserves needed on a side, archers overrun, the boss walking on, a captain or a champion down.
One shows at a time, the most urgent first, each kind at most every 14 s; tap one and the camera swings there for a
moment, then back. The wave's report keeps every dispatch for the debrief. **Impact**: a hit-stop at first contact
and on heavy blows in view (with a grunt, a clang of metal or a shield splitting), a moment of slow motion when the
charge lands, a captain falls or a boss is slain, the host's war cry with the horn, and war drums under the music
that build with the number of duels on the field (two loops in step, through the Music bus and the master limiter).
**Physics and elements** (`scripts/action/sim_physics.gd`, design v2 §18; who gets what is data: `tools/build_physics.py`
writes `data/deck/physics.json`, by body type, archetype and the unit's own data, the same for both sides): siege,
cannon and tank shots fly real arcs (drawn at their height with a shadow), scatter more the farther they go and hit
whoever is where they land, friends too; a boulder rolls on and a cannonball ploughs on through a file, weaker with
each man; blasts and big chargers (chariots, elephants, mammoths, beasts) knock men down: flung, lying, getting up,
fighting none of the while (bosses and heavy beasts stand). Dragons, fire troops and fire abilities set men alight
(damage over time, a short panic, a low chance to spread) and the ground burning in patches that hurt anyone inside and
leave a scorch, and men caught in it walk out; rain and snow shorten fires; frost slows, gas leaves poison clouds, and
smoke blocks sight (most shots through a cloud go astray). The messengers call "Friendly fire!" and "Our men are
burning!". A charge is spent once it hits, and a man just up again braces a moment. The battle runs at
a slower, readable pace (marching ×0.75, the charge's build-up ×0.8, lobbed shots and arrows longer in the air).
Every shot looks like its weapon, on both sides (physics.json `shots`, stamped per unit from its name, look and attack
text with era defaults, by `tools/build_physics.py` from the generated troops, armies, monsters and bosses; a boss by
each pattern that throws): fletched arrows and javelins arc and stick in the ground, sling stones skip on, grenades roll
on a fuse and burst, rockets wobble, fire pots shatter into burning ground, musket tracers, plasma and lasers in the
army's colour, a harrier's lightning, a leviathan's water, a colossus's clay. Each family feels its own (`fx` per
shot, drawn only, never part of the battle): arrows flex off the string and quiver where they stick, javelins and pila
nose up, sway, plunge and glance off men end over end, sling stones skip in low hops, crossbow bolts fly flat with a
speed streak, fire arrows and fireballs shed embers, musket balls are all but invisible behind a cloud of smoke at the
muzzle, cannonballs bounce and plough a furrow strewn with clods, siege stones tumble and land in a ring of churned earth,
grenades fizz on their fuse then flash and fling shrapnel, rockets weave on a smoke trail, lasers draw out as beams,
plasma pulses, lightning re-forks every frame, spells trail circling motes; each hit has its own impact, left on the
ground (a scuff and grains of dirt, a crater's clods, a scorch, a stain, a burst of colour), with nothing thrown up to
fall back down. The smoke, embers and flashes are motes flown on the GPU (`shaders/fx_motes.gdshader`, written once each), thinned by the
graphics preset (a ring of 2048 on High, 512 on Low, fewer per hit). Each
look is a mesh baked once and drawn as one MultiMesh (a frame only writes each shot's place and heading); past a cap
(500, half on phones) and far away a shot is a plain streak, with at most 96 stuck in the ground. Men truly ablaze
carry the fire to one neighbour at a time; a burn keyword's sear only smoulders. Friends under a falling shell take
0.4 of it (`friendly_fire.k`).
Everything is pooled arrays with fixed caps (24 patches, 64 men down, 24 burning men drawn with flames; half on
phones), far effects draw cheaper, and the overlay's dots and flames are batched primitives.
While planning,
both panels start closed so the battlefield fills the screen (the Unit panel opens when you pick a company), the
camera glides in close on your army (its plots and soldiers fill the view, a little room round them for the next
placement) and pulls back to fit as the army grows (Fit shows the whole field), and text, buttons and bench cards are bigger. The enemy's companies
stand on their half in 3D with plates (no fog of war). Overlay plates and numbers are sized for their
own depth. Planning: right-drag or Q/E turns the view, the wheel zooms toward the cursor,
middle-drag pans (two fingers twist, pinch and pan on phones); in battle Z/C turn the wide view, the wheel or a pinch zooms between his shoulder and the commander's view,
middle-drag pans, and WASD stays relative to the camera. The Low graphics preset renders the fight coarser, without shadows and with the
standard ground; on a slow device shadows and glow switch off by themselves, then the resolution steps down.

**3D army units.** Every army unit with a low-poly model fights as that model instead of its sprite: walking (the
Walk loop played at the speed of its feet), striking (the Attack clip started so its impact frame lands on the sim's
hit), standing at ease (Idle), turning smoothly toward where it goes or whom it fights, toppling over toward the blow
when it dies and lying still after. Rings, contact shadows, sun shadows, the hit flash, the fall and corpse rules, the
wave-end cheer and the pixel-render look are the sprites'. Models and sprites mix freely: recruits, monsters, the king
and stages without models keep their sprites. The enemy preview while planning uses the models too.
- Source: the procedural Blender kit in `design/models3d/` (its README) builds `out/<faction>/<unit>.glb`.
- Import: `python3 tools/import_units3d.py` bakes every faction there (rerun it whenever more arrive; `--check`
  compares a few baked poses with the glb) into `assets/gen/units3d/<faction>/<unit>.u3d` and the index
  `data/deck/units3d.json`. A `.u3d` is a zlib-packed rigid-skinned mesh (16-bit positions, 8-bit normals, a palette
  index and one bone per vertex) plus every bone's 3x4 matrix at every frame of Idle, Walk and Attack (half floats),
  about 37 KB a unit; no glb or texture ships. They aren't Godot resources, so there is nothing to `--import`; the Web
  preset's include filter ships them.
- In game (`scripts/deck/units3d.gd`): the mapping from a battle unit to its model goes by the card's campaign stage
  (its skin, its stage stamp, the wave it is fought in, or the stage named after its army), then by the stage's unit
  name ("Neanderthal Spear Band" -> `neanderthal_spear_band`) or, before a stage's sprites exist, by roster order (an
  army's unit u wears the faction's u-th unit, an era basic the sixth, a commander the boss).
- Drawing (`unit_render_3d.gd`, `shaders/unit_vat.gdshader`): one MultiMesh per model; each instance carries its pose
  as two bone-texture rows and a blend (frame interpolation, and a short crossfade when the clip changes), and the
  vertex shader skins it, so a few hundred animated soldiers cost a draw call per unit type (plus its shadow passes).
  `?units=sprite|3d` or the Camp setting "3D units in battle" switch it; `?lowfx` draws sprites.
  `?demo=army3d&stage=N` shows a stage's whole army at rest, marching and striking.

The older 2D maps used a **low 3/4 camera**: the ground is drawn at 75% height (foreshortened 16×12 tiles, so pixels stay
crisp) while soldiers, trees and buildings stand upright with soft contact shadows. Light pools and fog lie flat on the ground,
fog drifts in horizontal banks, and the top of the screen fades into a horizon haze, so the 2D world reads as a 3D stage.

**The ground** is one shader (`shaders/ground.gdshader`, built by `scripts/world/ground_layer.gd`) over a map of terrain
cells, not a tile grid: each terrain has a seamless, detailed swatch (grass blades, pebbles, cracks, ripples, snow sparkle,
embers) and a set of scatter decals (tufts, flowers, stones, shrubs, crystals, bones, shells), all from
`tools/gen_ground.py`. Terrains meet along wobbly, frayed edges with a small lip, decals gather in clumps, repeats are hidden
by offsetting the swatch per patch, and dithered cloud-shade drifts across the field. The 2D maps all use it. The planning plots are drawn crisp, one texel per pixel, with a dark under-stroke so they stand out on any terrain.

The art aims at a REPLACED-like mood using generated placeholders: sprites are shaded with a rim light and carry **normal maps**,
so campfires, lanterns and moonlight wrap around them. A post-process pass adds a soft bloom, cool shadows and warm highlights,
a vignette and film grain. Drifting fog, rain and snow layers and a dark foreground foliage layer that parallaxes faster than the
ground add depth, and light shafts rise over fires. The **Low** graphics preset turns the lights and the grade off.

**Interface.** The UI is a 9-slice kit called **Slate & Parchment**: cool slate glass panels with a faint map grid, thin
rules with a parchment-cream top edge and a dispatch-tab notch, parchment folder tabs, a soft gold call to action,
red-pencil dividers, resource chips, bars and ribbons, assembled in `scripts/ui/ui_kit.gd` (`UIKit.install` applies the
theme everywhere). `tools/gen_ui_skins.py` draws it into `assets/gen/ui/slate/`, plus a few brighter-gold celebration
pieces in `assets/gen/ui/slate_gold/` (ribbons, banners, dividers) for the headers that celebrate: a booster's name, a won
wave, victory, a new era, a hero. Pieces it does not draw fall back to the base kit from `tools/gen_ui_dark.py`
(`assets/gen/ui/dark/`). Screens still mark their regions (`UIKit.region(control, "plan" | "battle" | "celebrate")`);
planning and battle share the look, and celebrate adds the gold. The deckbuilder's plots and the camp palisade come from
`tools/gen_ui_art.py`. Text uses three open-licence fonts in `assets/fonts/`: **Handjet Bold** for titles, headers and big
numbers, **Barlow Semi Condensed** (medium and semibold, tabular figures, smooth antialiased) for body text, labels and
small numbers, and **Jersey 10** for the end-of-wave banner (SIL Open Font License; the licence files sit next to the
fonts). Body text never drops below 14 px on screen and stat numbers below 18 px; on a phone's shrunken canvas UIKit scales
them back up. The logo (a torn booster wrapper in dark iron, lit by an ember glow through the tear) is drawn by
`tools/gen_logo.py` with Silkscreen and Jersey 25, which live in `tools/fonts/` with their licences and are not shipped
with the game.

All audio is original and synthesised by `tools/gen_audio.py` (numpy + scipy): band-limited sources through biquad
filters, click-free envelopes, a light reverb and a loudness target per sound, so nothing hisses or clips. Effects (sword
clashes, shields, arrows, war drums, brass horns, battle cries, the camp alarm, a boss roar, UI ticks and chimes) are
44.1 kHz; music and ambient loops are 32 kHz with crossfaded seams: the title, the war table, a battle theme per era
(historical, prehistoric, myth, future) and the boss. `--check` reports peak, loudness, clipping and loop seams. In game
(`scripts/core/sound.gd`) everything plays through Music, Effects and Ambience buses into a compressor and limiter
(`default_bus_layout.tres`), with per-sound throttling so a melee of hundreds can't stack up noise.

## Art placeholders

All art is original and generated by the scripts in `tools/` (see Project layout). Every image is a placeholder
meant to be replaced by hand-made pixel art at the same sizes; no code changes are needed. The older generators,
`tools/gen_art.py` and `tools/gen_army_art.py`, still make:

- `assets/gen/units/*.png`: 30 unit sprite strips, 8 frames each (idle ×2, walk ×2, attack ×2, hurt, die), plus the
  barricade and rival. Soldiers 16 px, monsters 24 px, legends 32 px.
- `assets/gen/army/general.png`: the general (the Camp's King tab and the battle engine's commander).
- `assets/gen/buildings/tent_steppe.png` and `assets/gen/props/campfire.png`: the Camp's tent and fire.
- `assets/gen/icons/`: ration, pack, crown, sword, heart, shield, star, skull, moon, sun, armour and the command icons.
- `assets/gen/fx/`: fog noise, shadow, foreground foliage.
- `assets/gen/packs/`: the booster packs (tools/gen_packs.py composites them from the battle scenes tools/gen_pack_scenes.py renders with Blender into build/pack_art/).
- `assets/audio/`: generated WAVs, all placeholders too.
