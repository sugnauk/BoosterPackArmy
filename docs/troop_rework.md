# Troop rework: design doc (Part D1)

Status: **draft for review**. No code, data or tests change until the user approves this doc (Part D2 starts after).
Measured on v0.0.55 (`develop`). All numbers marked *measured* come from the data files or headless bot runs; numbers
marked *target* are starting values for D2 tuning.

Contents
1. Diagnosis: what is weak today
2. Design pillars
3. The engine: how a board becomes numbers
4. The troop roster (96 troops in 16 styles, plus 8 Legends)
5. Attack behaviours the battle needs
6. Balance plan
7. Implementation plan (D2 engine and data, D3 models, D4 card art)
8. Open questions for the user

---

## 1. Diagnosis: what is weak today

### 1.1 The pool (*measured*, `data/deck/recruits.json`)
- **87 cards:** 77 recruits in 15 styles plus 10 Warband monsters.
  - **Categories:** 17 brawler, 19 reach, 18 ranged, 18 support, 15 economy.
  - **Rarities:** 18 common, 24 uncommon, 23 rare, 9 epic, 3 legendary (Mythic and Secret only come from rolls).
- **29 of the 77 recruits (38%) have no effect at all.** They are plain stat blocks, for example Militia Spears,
  Samurai, Legionary, Marine Sniper, every Space Marine fighter, Wolf Pack and Cave Bear.
- **Category power is lopsided.** Card power is troops × HP × ATK / interval, at base rarity:

  | Category | Common | Uncommon | Rare | Epic |
  |---|---|---|---|---|
  | Brawler | 445 | 594 | 769 | 1,050 |
  | Reach | 281 | 331 | 513 | 789 |
  | Ranged | 110 | 136 | 133 | 512 |
  | Support (own body) | 38 | 38 | 28 | 22 |

  A common brawler is worth 4 common archers and 1.6 common spears. Nothing in the tally pays the archer back for
  standing behind a line.
- **Rarity is a thin lever.** Each step above a card's base rarity is ×1.2 per stat (×1.44 power). A Secret roll
  of a common is ×3 per stat.

### 1.2 Positional play barely exists in the tally
- **The tally (`DeckRun.resolve()`) knows one positional rule:** the Chebyshev distance from a buffer card.
  - There are 22 buff effects. Their radius is 1 for 5 of them, 2 for 8 and 3 for 9.
  - A radius-3 aura covers a 7 × 7 block (48 plots) on a 20 × 10 board that grows to 60 × 30. "Cluster everything
    near the drummer" is the whole positional game.
- **The tally has no rows, no files, no front/back rules, no flanks and no formations.**
  - Rows, files and flanks only matter in the battle's movement (`tactics.gd`): fast units in the outer quarter
    ride round, guards hold their post, and hits from the side and rear do 1.4× and 1.8×.
  - None of that is visible or scored while planning.
- **The board is too roomy for shape to matter.** There is no limit on companies, and the bots reach 25–70 stacks by
  wave 20.

### 1.3 Composition has one lever
- **Style sets (2/4/6 stacks of a style) are the only composition rule.**
  - 12 of the 22 buffs only reach their own style.
  - There are no cross-style types (no "cavalry", "shield" or "musician" that two styles share) and no combos
    between styles.
- **Four set tiers do nothing in the real-time battle.** The resolved path in `DeckCards.sim_squad` ignores their
  keyword:
  - Vikings 2: fury;
  - Dragons 2: burn (only turns the projectile into fire);
  - Arcane 4: chain;
  - Beasts 2: flank.

  Card-level fury and burn only count as a flat ×1.15 ATK.
- **The split exploit.**
  - `split()` makes a second stack, and every count is taken per stack: `style_counts()`, buffs in `resolve()` and
    `econ()`.
  - So **splitting reaches set tiers for free, and every split support applies its multiplier again.** A Drill
    Sergeant (5 troops) split into five 1-troop stacks gives Cadets ×1.5⁵ = **×7.6 ATK**. A Tax Collector split into 4
    pays 4×.
  - The reverse holds too: merging a second copy of a support adds nothing, because its troops don't matter.

### 1.4 Scaling and curves (*measured*)
- **Scaling sources are few.**
  - Growth: 2 cards (Cadet +0.5 ATK a wave, Gear Mint +2 HP) and the Cadets 4-set.
  - Troops: Recruiting Officer, Imperial Potter and the Militia 4-set.
  - There are **no retriggers, no copy effects, no rule-breakers, no sell or economy scaling, and no run-long
    upgrades of a type**.
- **Player troops:** `scale_card` grows new cards by +6% troops a wave, so a wave-100 card has ×6.9 the troops.
  Cards merge only with the same unit *and* rarity.
- **Enemy:** troops are `60 × (1 + 0.6(w−1))^1.15`: 60 at wave 1, 1,085 at 20, 3,745 at 60 and 6,704 at 100.
  - Per-troop stats follow the rarity band (×0.85 to ×2.6) and the army's archetypes.
  - Enemy Might (troops × HP × DPS ÷ 10, with the support bonus) climbs ×5,800 from stage 1 to 100, but in lumps:

  | Stage | 1 | 10 | 20 | 30 | 40 | 50 | 60 | 70 | 80 | 90 | 100 |
  |---|---|---|---|---|---|---|---|---|---|---|---|
  | Enemy Might (*measured*) | 140 | 921 | 2,871 | 6,814 | 9,934 | 16,984 | 24,051 | 44,014 | 294,917 | 243,858 | 814,368 |

  - **The mid game is flat**: 40 → 70 is only ×4.4.
  - **The late game spikes**: stage 77 → 78 (Ceratopsian) is ×7.7, and 81, 83 and 98 drop by half. The mythic and
    future archetypes (titans, sauropods) inflate per-troop stats.

### 1.5 Bot runs (*measured*, `tests/deck_battle.tscn`, seed 2024, v0.0.55)

| Run | Result |
|---|---|
| Fresh run, `greedy` (keeps the biggest cards, places left to right, no positional thought) | **Cleared 20 of 20**, losing 0–8% a wave. Army 1,659 troops in 70 stacks at wave 20 vs 651–1,025 enemies. |
| Fresh run, `careful` (supports beside the melee, fast units on the flanks, scouting) | Cleared 15, the king fell at 16 (198 troops vs 848). |
| `careful` from stage 21 / 40 / 61 / 75 with packs | King fell at once every time (army about 200 vs 1,146 / 1,418 / 3,816 / 2,897). |
| `greedy` from stage 41 (40 packs) | Won 41–45 with about 2,400 troops. |
| `greedy` from stage 61 (60 packs) | Won 61 (4,625 troops vs 3,816), the king fell at 62. |
| `careful` from 61 with a veteran Town (era 11, Spetsnaz guard, Rocket Barrage) | Same loss. The guard did 2,096 damage and 0 kills; the king step is +22% HP, +10% damage. |

- **Reading:** quantity wins and positioning loses.
  - The careful bot still sells down to 287 troops, a leftover of the removed 250-troop village supply cap (it should
    be fixed in D2).
  - Even so, its supports-beside-melee play adds too little to make up the gap.
  - The early game is too easy for a pile of cards.
  - The Town is already weak late, as intended.

### 1.6 Summary of problems
1. Troop count (chips) is the only thing that matters, and it is uncapped.
2. Position is "near a buffer", nothing more.
3. Composition means "same style", nothing more, and splits break it.
4. 38% of cards are vanilla, and ranged and support cards are under-costed or exploitable.
5. No run-long scaling engine (no levels, retriggers, copies or rule-breakers).
6. The enemy curve is front-loaded early, flat mid and spiky late.

---

## 2. Design pillars

1. **Position × Type × Scaling, multiplied.** Final Might is the *product* of three equal pillars. Each one alone
   reaches about ×3–×6 late; all three together reach ×40–×70. A late army that ignores any one of them loses.
2. **Shape is visible and named.**
   - Every positional bonus is a named shape the player can see on the grid: Shield Wall, Wedge, Battery, Screened,
     Wings.
   - The board highlights it while planning, and the tally fires it by name.
3. **Types cross styles.**
   - Every card has 2–3 tags (Infantry, Shield, Cavalry...). Tag doctrines and alliances reward mixing styles.
   - Style sets still reward committing to one style.
4. **Few companies, deep stacks.**
   - A **Command** cap limits the companies on the field (8 at the start, up to 20).
   - Troops (chips) grow by merging duplicates and by musters.
   - Choosing *which* companies to field, and *where*, is the game.
5. **The tally is the Balatro moment.** One fixed, visible order: Troops (chips) → +ATK/+HP → ×ATK/×HP →
   Doctrines. Every step pops on the board, and the army's Might counter rolls up against the enemy's.
6. **Every card has a hook.** No vanilla cards: every troop has at least one positional or compositional line, and the
   cheap ones stay simple.
7. **The battle honours the card.** Every attack text a card shows (brace, kite, arc fire, deep strike) is a real
   behaviour in the sim, never a hidden ×1.15.

---

## 3. The engine: how a board becomes numbers

### 3.1 Base values
- **Troops (the chips):**
  - A card's troops are its unit's `n`, × the Finish (×1.25), × the wave growth `1 + 0.05(w−1)` (was 0.06).
  - **Merging:** any copy of the same unit merges into its stack, whatever its rarity. The stack keeps the higher
    rarity and adds the troops.
- **Level (the "planet" of a stack):** the number of copies merged gives the Level.

  | Copies | 1 | 2 | 4 | 8 | 16 |
  |---|---|---|---|---|---|
  | Level | 1 | 2 | 3 | 4 | 5 |

  - Each Level above 1 gives +10% ATK and HP, and **scales the card's own effects**:
    - adds × (1 + 0.5(L−1));
    - the bonus part of a multiplier × (1 + 0.5(L−1)), so ×1.3 becomes ×1.45 at L2 and ×1.6 at L3.
  - A split keeps the Level on the bigger half; the smaller half is Level 0 and has **no effects**. This closes the
    split exploit.
- **Per-troop ATK and HP:** the card's base, × 1.2 per rarity step above the unit's base rarity (unchanged).
- **Might:** the forecast number, and the "score".
  - Stack Might = Troops × (ATK ÷ interval) × HP ÷ 10.
  - Army Might = the sum over deployed stacks (the king and the Town guard are left out).
  - Enemy Might uses the same formula on the wave's groups and appears next to it.

### 3.2 Grid vocabulary (plots; row 0 is the front)

| Term | Definition |
|---|---|
| Adjacent | Orthogonal neighbour (Manhattan distance 1). |
| Touching | Any of the 8 neighbours (Chebyshev 1). |
| Row / File | Same y / same x. |
| Front | No friendly stack ahead in its file. |
| Rear | No friendly stack behind in its file. |
| Screened | A friendly stack directly ahead (x, y−1). |
| Backed | A friendly stack directly behind (x, y+1). Its owner "Backs" the stack ahead. |
| Flank | The leftmost or rightmost occupied file of the army (2 files each side when the army spans more than 12 files). |
| Alone | Nothing touching. |
| Unmoved | On the same plot as at the end of the last wave. |
| Diagonal line | Plots at (x±k, y±k), k ≤ 3. |

**Command:** at most C stacks deployed (Coin cards count).
- C starts at 8 and gains +1 per age won (up to 17).
- Up to +3 more can be bought as Muster Tents (8, 16 and 24 gold).
- Endless adds +1 per 20 waves.

### 3.3 Positional sources: formations (detected each tally, drawn as outlines while planning)

| # | Formation | Shape (exact rule) | Effect | Battle side |
|---|---|---|---|---|
| F1 | Shield Wall | ≥3 Shield stacks, contiguous in one row | Each ×1.5 HP (5+ stacks: ×1.75) | Frontal damage −30% |
| F2 | Testudo | A 2 × 2 block of Shield stacks | ×1.3 HP | Ranged damage −60%, speed −30% |
| F3 | Pike Hedge | A Spear stack Backed by a Spear stack | Both +2 ATK | Brace: ×2 damage to chargers, and the charge stops |
| F4 | Battle Line | ≥4 contiguous Infantry stacks in a row | Each +1 ATK per stack beyond 3 (max +4) | – |
| F5 | Screened Fire | A Missile stack Screened by Infantry | ×1.3 ATK | Shoots over the screen |
| F5b | Exposed | A Missile stack in the Front with no screen | ×0.75 HP | – |
| F6 | Wedge | A Cavalry stack with Cavalry on both rear diagonals (x±1, y+1) | Tip ×2 ATK, the other two ×1.25 | The tip's lance hits 2.0× instead of 1.6× |
| F7 | Wings | A Cavalry stack on a Flank file | ×1.5 ATK | Rides round the flank (existing flank move) |
| F8 | Battery | ≥2 Siege stacks contiguous in a row, all Rear | Each ×1.25 ATK, +1 range | – |
| F9 | In Support | A Musician, Medic or Leader stack Backing a melee stack | Its effects on that stack retrigger once | Escorts that stack |
| F10 | Pack | Beast stacks Touching | +2 ATK per touching Beast (max +8) | – |
| F11 | Ley Line | Magic stacks on a shared diagonal line | ×1.1 ATK per link (max ×1.5) | – |
| F12 | Drill Line | ≥3 contiguous Cadet stacks in a row | Their growth counts double | – |

Formations count **stacks**, so splitting a big stack into a wall is a fair tactical trade, because its troops are
divided. Composition (below) counts **distinct units**.

### 3.4 Composition sources

**Tags** (2–3 per card, 15 in all): Infantry (INF), Shield (SHD), Spear (SPR), Missile (MIS), Cavalry (CAV),
Siege (SIG), Magic (MAG), Beast (BST), Undead (UND), Construct (CON), Leader (LDR), Musician (MUS), Medic (MED),
Engineer (ENG), Coin (COIN).

**Doctrines** fire when enough **distinct units** carrying a tag are deployed (the Elder Dragon counts twice):

| Tag | At 2 | At 3–4 | At 5–9 |
|---|---|---|---|
| Infantry | – | 3: Infantry +2 HP | 6: +2 ATK; 9: ×1.2 ATK and HP |
| Shield | 2: Shield Walls ×1.75 (not ×1.5) | 4: Walls need 2 stacks | – |
| Spear | 2: every Spear braces | 4: Spears +3 ATK | – |
| Missile | – | 3: +1 range | 5: ×1.25 ATK; 7: every 4th volley retriggers |
| Cavalry | 2: Wings counts 2 files | 4: ×1.3 ATK | 6: lance retriggers |
| Siege | 2: +1 range | 3: ×1.5 ATK | – |
| Magic | 2: +2 ATK | 4: chain (every 3rd shot jumps to 2 more) | 6: ×1.5 ATK |
| Beast | 2: +3 ATK | 4: Pack reaches 2 plots | – |
| Undead | 2: rise 15% | 4: Raise +5% of kills | – |
| Construct | 2: regen 2% | 4: +20% HP | – |
| Leader | 2: Leader areas +1 plot | 3: Leader effects retrigger | – |
| Musician | 2: Musician areas +1 plot | 3: Musician effects ×1.5 | – |
| Medic | 2: heals +50% | 3: revive one troop per stack per wave | – |
| Engineer | 2: formations need one fewer stack | 3: Siege +1 range | – |
| Coin | – | 3: interest cap +1 | – |

**Style sets** stay at 2, 4 and 6, but now count **distinct units** of the style. Each style's tiers are in §4.

**Alliances:** cross-style combos, active when ≥2 distinct units of **each** style are deployed.

| Alliance | Styles | Effect |
|---|---|---|
| Code of Honour | Samurai + Knights | Samurai and Knight Infantry and Cavalry ×1.25 ATK |
| Wolf-Brothers | Vikings + Beasts | Vikings count for Pack; Fury builds twice as fast |
| Two Empires | Legion + Terracotta | Unmoved also works for Legion; Shield Walls ×1.2 more |
| Boarding Party | Pirates + Marines | Infantry ×1.2 ATK; +1 gold per 10 kills |
| Necromancy | Undead + Arcane | Raise ×2; Magic ×1.2 ATK |
| Forge of War | Constructs + Space Marines | Regen applies to Space Marines; Space Marines ×1.2 HP |
| Dragonlords | Dragons + Arcane | Dragons join Ley Lines; Dragons ×1.2 ATK |
| Horse and Hound | Steppe + Beasts | Cavalry and Beasts haste +20% |
| Levy and Drill | Militia + Cadets | Cadet growth applies to Militia; Massed Ranks applies to Cadets |

### 3.5 Scaling sources
- **+ATK and +HP:** flat adds from cards, formations, doctrines and tag levels. They are strong early and diluted
  late.
- **×ATK and ×HP:** Leaders, Musicians, formation and set tiers, and the rare cards. They are the late game.
- **Retriggers:** "apply this effect again".
  - Sources: In Support (F9), Leader 3, Musician cards (Skald, Chaplain, Archmage), the Missile 7 volley and the
    Legends.
  - A retriggered ×1.3 gives ×1.69. A retrigger never repeats a retrigger.
- **Copy:** the Blueprint Automaton copies the tally effect of the stack to its left.
- **Growth across waves** is stored on the stack for the run:
  - Cadets: +ATK or +HP each wave survived, doubled in a Drill Line.
  - Terracotta Unmoved: +1 HP a wave on the same plot, up to +15.
  - Viking Saga: +0.5 ATK per friendly stack wiped this run.
  - Undead Raise: +5% of the enemies they killed join them.
  - Gear Mint: +2 HP.
  - Troops: Recruiting Officer, Imperial Potter, Remount Herd and Squire.
- **Tag levels (Manuals, the "planet cards").** A Manual is a shop consumable: "Manual of the Shield: Shield stacks
  +1 tag level".
  - Each tag level gives that tag's stacks +10% troops and +1 ATK for the rest of the run.
  - Price 4 + w/15. A level can be bought several times.
- **Economy and sell scaling:**
  - Treasure Hunter: every stack's sell value +1 each wave.
  - Pirate Captain: +0.1× ATK for the run each time you sell a stack.
  - Hoards: Whelp, Musket Pirate, Dragon's Hoard and the Pirates 6-set scale with gold held.
- **Rule-breakers (Legends, Mythic):** they sit in the **War Council**, a row of slots beside the board.
  - 2 slots at the start, +1 at ages 3, 6 and 9 (5 at most).
  - Legends have no troops. They change rules and apply in slot order, left to right. See §4.17.

### 3.6 Order of operations (the tally)
Every deployed stack is worked out in this order. Within a phase, sources go in board order: front row first, left to
right, then the War Council left to right.

| Phase | Name | What happens | Colour on the board |
|---|---|---|---|
| 0 | Read the board | Flags (Front, Screened, Flank, Alone, Unmoved...), formations, tag counts, sets and alliances | Outlines and labels |
| 1 | Base | Troops; per-troop ATK and HP from card, rarity and Level | White |
| 2 | Veterans | Stored growth (+ATK, +HP) | White |
| 3 | Muster | +Troops and ×Troops (Massed Ranks, Pitchfork Front, tag levels, Militia 4) | Blue "+3 TROOPS" |
| 4 | Drill | Every +ATK and +HP (formations, cards, doctrines, sets, tag levels) | Green "+2 ATK", cyan "+4 HP" |
| 5 | Rally | Every ×ATK and ×HP (formations, Leaders, Musicians, sets, alliances, Camp/palisade) | Gold "×1.5 ATK" |
| 6 | Doctrines | Retriggers and copies (re-applying a phase-4 or phase-5 step), then Legends in slot order | Purple "AGAIN!" |
| 7 | Soft cap | The total ATK and HP multipliers of a stack beyond ×12 are square-rooted (keeps the sim stable) | Grey |
| 8 | Totals | Troops × ATK and HP per stack; Army Might rolls up | Gold |

- **Strict phases:** adds always come before multipliers, so within a phase the order is only cosmetic. Order matters
  in phase 6: a retrigger repeats an earlier step, and Legends can change rules for the later ones.
- **Battle keywords** (brace, kite, burn...) are attached to the stack's resolved record (`fx`) for the sim, exactly
  as today.

### 3.7 How it is shown (the card designs stay as they are)
- **Planning board:**
  - Each formation draws its outline and name tag ("SHIELD WALL ×1.5 HP").
  - Flags show as small corner pips on plots (front chevron, flank arrow, screen bar, unmoved stone).
  - Dragging a stack previews the formations it would make or break.
- **Tally** (extends `DeckScreen._draw_tally`):
  - Every step floats over the target in its phase colour, as now, and pulses its source.
  - Then the stack's three counters tick: Troops (blue chip), ATK (red), HP (green).
  - A top bar shows **Army Might vs Enemy Might**. It rolls up live, Balatro-style, on a log-scaled bar.
  - Retriggers flash "AGAIN!" in purple. Tap to skip, as now.
- **Cards** (`DeckCardView`, `UnitCard`): the frames stay the same. Additions:
  - a tag row (small icons) under the name;
  - the synergy text in the existing description area;
  - Level pips by the troop count;
  - a "move · attack" line, as now.
- **Panels:**
  - The Styles panel becomes **Army**: style sets, tag doctrines (count and next threshold) and alliances.
  - The War Council bar sits under the top bar.

### 3.8 Data schema (recruits.json v2)
```json
{"id": "legionary", "name": "Legionary", "style": "legion", "tags": ["INF", "SHD"], "r": "common",
 "n": 10, "hp": 15, "atk": 3, "iv": 1.0, "rng": 1, "body": "soldier",
 "move": "charge", "attack": "strike", "kw": [{"k": "shield_front"}],
 "fx": [{"k": "mod", "phase": "add", "stat": "atk", "v": 2, "area": "self", "when": "in:shield_wall"}],
 "text": "In a Shield Wall: +2 ATK.",
 "model": "Lorica segmentata, red curved scutum, gladius, plain galea; marching with shield up.",
 "art": "Roman legionary bust, red scutum rim in frame, galea cheek guards, sunlit."}
```
- **`fx.k`:**
  - `mod`: a stat change. `phase` is troops, add or mult; `stat` is troops, atk or hp.
  - `grow`: stored per wave, with an optional `when`.
  - `retrigger` and `copy`.
  - `rule`: Legends.
  - The economy keys stay as they are: `gold_wave`, `gold_kill`, `interest`, `pack_extra`, `reroll_free`,
    `rarity_up`, `sell_up`.
- **`area`:** self, adj, touch, row, file, ahead, behind, diag, `r:N` (Chebyshev), all, `same_style`.
- **`to`:** all, `tag:X`, `style:X`, `unit:X`, plus combinations.
- **`when`:** front, rear, screened, backed, flank, alone, unmoved, `in:<formation>`, `backs:<tag>`,
  `tag_count:X>=n`, `gold>=n`.
- **Shared rules** live in a new `data/deck/doctrine.json`: the formations, tag doctrines, alliances, Legends and
  Command, written by the same tool.

---

## 4. The troop roster

**96 troops in 16 styles, 6 per style, plus 8 Legends: 104 cards.**
- **Cut:** the **Warband** (the old monster recruits: generic, art-less and outside the style system). The Highland
  origin's Bog Spear becomes a Levy Spears.
- **Added:** the **Steppe Horde**. Light cavalry and horse archers were missing; Knights were the only cavalry style.
- **Kept:** the other 15 styles, each with a sharper signature.
- **Coin cards:** one per style (16 in all). Each takes a Command slot, which is its real cost.
- **Columns:** stats are per troop at the base rarity. Move · attack names come from `tactics.gd`; *italics* mark a
  new behaviour (see §5). n is troops per card, iv is the attack interval in seconds, rng is the range in tiles.
- **Effects** are at Level 1 (see §3.1 for Level scaling).
- **Budget** (*target*): a fighter's own Might at base rarity is about 30–50 for common, ×1.4 per rarity step. A
  card's hook is paid for out of that budget.

### 4.1 Militia: the levy (signature: **Massed Ranks**, the troops engine)
**Identity:** cheap, many, and better side by side.
- **Massed Ranks:** a Militia stack gains +10% troops per adjacent Militia stack.
- **Set:** 2: Militia +2 HP; 4: Militia +20% troops; 6: Militia ×1.4 HP.

| id | Name | Tags | Rar | Move · attack | n | HP | ATK | iv | rng | Synergy | Model brief |
|---|---|---|---|---|---|---|---|---|---|---|---|
| levy_spear | Levy Spears | INF SPR | C | Charge · Strike, *brace* | 14 | 10 | 3 | 1.1 | 2 | +1 ATK per adjacent Militia stack (max +3) | Farmhand in a quilted jacket and straw kettle hat, long ash spear, cloth leg wraps |
| pitchfork_mob | Pitchfork Mob | INF | C | Charge · Strike | 12 | 11 | 3 | 0.9 | 1 | Front: +25% troops | Angry villagers with pitchforks, flails and a torch, patched tunics, one bald with an apron |
| village_bowmen | Village Bowmen | MIS | C | Skirmish · Volley | 10 | 7 | 3 | 1.3 | 4 | Screened: ×1.3 ATK (stacks with F5) | Hooded yeoman with a self bow, hip quiver, green-brown cloak |
| levy_shield | Shield Levy | INF SHD | U | Guard · Strike, shield front | 12 | 15 | 2 | 1.0 | 1 | Counts as 2 Shield stacks for a Shield Wall | Big round wicker shield, cudgel, padded cap |
| village_priest | Village Priest | MED | C | Escort · Mend | 4 | 9 | 1 | 1.2 | 1 | Adjacent stacks ×1.2 HP | Tonsured friar in a brown habit, staff with a lantern |
| tax_collector | Tax Collector | COIN | U | Escort · Strike | 3 | 7 | 1 | 1.3 | 1 | +2 gold a wave, +1 per adjacent Militia stack (max +3) | Portly reeve with a ledger, coin purse and feathered cap |

### 4.2 Cadets: the drill school (signature: **Drill Line**, growth)
**Identity:** weak today, strong in 20 waves.
- **Drill Line:** ≥3 contiguous Cadet stacks in a row double their growth.
- **Set:** 2: Cadets +1 ATK; 4: all Cadets +1 ATK every wave; 6: Cadets ×1.5 ATK.

| id | Name | Tags | Rar | Move · attack | n | HP | ATK | iv | rng | Synergy | Model brief |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cadet | Cadet | INF SPR | C | Charge · Strike | 10 | 11 | 3 | 1.0 | 2 | Grows +0.5 ATK each wave survived | Young recruit in a navy tunic and forage cap, musket with fixed bayonet held high |
| cadet_brawler | Boot-Camp Brawler | INF | C | Charge · Strike | 10 | 13 | 3 | 0.8 | 0 | Grows +1 HP each wave survived | Shaven-headed trainee in a vest and taped fists, boots |
| cadet_marksman | Cadet Marksman | MIS | C | Skirmish · Snipe | 8 | 7 | 4 | 1.4 | 4 | After 5 waves survived: +1 range, ×1.2 ATK ("Qualified") | Prone-ready rifle trainee with a peaked cap and range-flag armband |
| drummer_boy | Drummer Boy | MUS | U | Escort · Strike | 4 | 8 | 1 | 1.2 | 1 | Stacks in its row +1 ATK; Cadets in its row grow +50% faster | Small boy with a side drum and white crossbelts |
| drill_sergeant | Drill Sergeant | LDR MUS | R | Escort · Strike | 3 | 14 | 3 | 1.0 | 1 | Cadets in its row and file ×1.3 ATK; retriggers the growth of the stack it Backs | Barrel-chested sergeant with a campaign hat, swagger stick and pointing arm |
| recruiting_officer | Recruiting Officer | COIN LDR | U | Escort · Strike | 3 | 8 | 1 | 1.3 | 1 | Adjacent stacks +10% troops each wave | Officer with a poster roll and a purse of shillings, cockaded hat |

### 4.3 Legion: Rome (signature: **Testudo and Shield Wall**, rectangles)
**Identity:** formations win.
- **Set:** 2: Legion +3 HP; 4: formations need one fewer Legion stack; 6: Legion in any formation ×1.5 ATK.

| id | Name | Tags | Rar | Move · attack | n | HP | ATK | iv | rng | Synergy | Model brief |
|---|---|---|---|---|---|---|---|---|---|---|---|
| legionary | Legionary | INF SHD | C | Charge · Strike, shield front | 10 | 15 | 3 | 1.0 | 1 | In a Shield Wall or Testudo: +2 ATK | Lorica segmentata, red curved scutum, gladius, plain galea |
| hastatus | Hastatus | INF MIS | C | *Volley-then-charge* (pila at 3, then melee) | 9 | 12 | 5 | 1.6 | 3 | Screened by Legion: the opening pila volley retriggers | Lighter legionary with two pila, mail shirt, feathered helmet |
| triarii | Triarii | INF SPR SHD | U | Guard · Strike, *brace* | 8 | 17 | 3 | 1.1 | 2 | Backing an Infantry stack: ×1.5 ATK, and that stack +3 HP | Veteran with a grey beard, long hasta, oval shield, crested helmet |
| signifer | Signifer | LDR MUS | U | Escort · Strike | 3 | 10 | 1 | 1.2 | 1 | Adjacent stacks +2 ATK, +4 HP; in a Wall, the whole Wall | Bearskin-hooded standard-bearer with the signum of discs |
| centurion | Centurion | LDR INF | R | Charge · Cleave | 2 | 30 | 6 | 1.0 | 1 | Legion stacks in its row and file ×1.3 ATK; formations it stands in ×1.2 more | Transverse-crested helmet, phalerae on a mail shirt, vine stick |
| quartermaster | Quartermaster | COIN | R | Escort · Strike | 3 | 8 | 1 | 1.3 | 1 | Boosters show +1 card (+2 at Level 3) | Roman clerk with wax tablets, a mule's packs behind |

### 4.4 Knights: chivalry (signature: **Wedge and Wings**, cavalry geometry)
**Identity:** heavy horse that must be aimed.
- **Set:** 2: lance hits ×2.0 (not ×1.6); 4: Knights ×1.3 HP; 6: the lance retriggers (the first two blows).

| id | Name | Tags | Rar | Move · attack | n | HP | ATK | iv | rng | Synergy | Model brief |
|---|---|---|---|---|---|---|---|---|---|---|---|
| squire | Squire | INF | C | Escort · Strike | 8 | 12 | 3 | 1.0 | 1 | Backing a Cavalry stack: that stack +15% troops each wave | Youth in a padded gambeson with a spare lance and a shield on his back |
| men_at_arms | Men-at-Arms | INF SHD | U | Charge · Strike, shield front | 10 | 17 | 3 | 1.0 | 1 | Adjacent Cavalry: both +3 HP | Mail and coat of plates, kettle hat, heater shield, arming sword |
| knight | Knight | CAV | R | Flank · Lance | 4 | 26 | 7 | 1.3 | 1 | Wings and Wedge (as F6 and F7, ×1.25 more) | Great helm, heraldic surcoat, caparisoned destrier, couched lance |
| arbalester | Arbalester | MIS | U | Skirmish · Snipe, *pierce* | 6 | 9 | 7 | 2.0 | 4 | Screened: ×1.3 ATK; bolts ignore half of armour | Crossbowman with a pavise on his back and a windlass at the belt |
| herald | Herald | MUS LDR | R | Escort · Strike | 3 | 10 | 1 | 1.2 | 1 | Cavalry in its row or file +3 ATK; a Wedge it Backs ×1.25 | Tabard-clad herald with a long trumpet and banner |
| royal_treasurer | Royal Treasurer | COIN | R | Escort · Strike | 2 | 8 | 1 | 1.3 | 1 | Interest cap +2 (+3 at Level 3) | Fur-trimmed robe, chain of office, strongbox under the arm |

### 4.5 Samurai (signature: **Yumi and Katana files**, bow behind blade)
**Identity:** files that pair a bow with a blade, and a duel ethic.
- **Set:** 2: Samurai +2 ATK; 4: haste 20%; 6: Bushido, Samurai ×1.6 ATK.

| id | Name | Tags | Rar | Move · attack | n | HP | ATK | iv | rng | Synergy | Model brief |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ashigaru | Ashigaru Spears | INF SPR | C | Charge · Strike, *brace* | 12 | 10 | 3 | 1.1 | 2 | +1 ATK per adjacent Samurai-style stack | Jingasa hat, lacquered do, long yari, sashimono flag on the back |
| yumi_archer | Yumi Archer | MIS | U | Skirmish · Volley | 8 | 8 | 4 | 1.3 | 4 | Directly behind a Samurai-style Infantry stack: both ×1.3 ATK | Archer with a tall asymmetric yumi, ebira quiver, hachimaki |
| samurai | Samurai | INF | R | Charge · Cleave, *first strike ×3* | 8 | 14 | 6 | 1.0 | 1 | Front: ×1.25 ATK | O-yoroi, kabuto with kuwagata horns, katana drawn two-handed |
| ronin | Ronin | INF | U | Charge · Strike | 4 | 16 | 7 | 0.9 | 1 | Alone: ×1.6 ATK | Straw hat, worn kimono, single katana, unshaven |
| taiko_drummer | Taiko Drummer | MUS | R | Escort · Strike | 4 | 10 | 1 | 1.2 | 1 | Every stack in its row ×1.25 ATK | Drummer behind a big taiko on a frame, bare arms, headband |
| rice_merchant | Rice Merchant | COIN | U | Escort · Strike | 3 | 7 | 1 | 1.3 | 1 | +1 gold a wave, interest cap +1; +1 gold per Samurai stack in its row (max +2) | Merchant with rice bales on a carrying pole, abacus at the hip |

### 4.6 Vikings (signature: **Saga**, scaling from losses)
**Identity:** they hit harder as they bleed, and remember the dead.
- **Set:** 2: Fury for all Vikings (in battle, +1% ATK per 1% of troops lost, max +100%); 4: Vikings ×1.3 ATK;
  6: Saga, Vikings +0.5 ATK for the run per friendly stack wiped this run (max +10).

| id | Name | Tags | Rar | Move · attack | n | HP | ATK | iv | rng | Synergy | Model brief |
|---|---|---|---|---|---|---|---|---|---|---|---|
| shieldmaiden | Shieldmaiden | INF SHD | C | Charge · Strike, shield front | 10 | 15 | 3 | 1.0 | 1 | Skjaldborg: a Shield Wall needs only 2 Viking shields | Braided warrior with a painted round shield and a spear, mail-less tunic |
| berserker | Berserker | INF | U | Charge · Cleave, *fury* | 8 | 13 | 5 | 0.8 | 0 | Front: ×1.5 ATK | Bear-pelt-cloaked axeman, bare chest, two axes, wild beard |
| axe_thrower | Axe Thrower | MIS INF | U | *Volley-then-charge* | 8 | 10 | 5 | 1.4 | 3 | Screened by Vikings: +2 ATK | Raider with a bandolier of throwing axes, nasal helm |
| huscarl | Huscarl | INF SHD | R | Guard · Cleave | 6 | 22 | 6 | 1.2 | 1 | Adjacent Viking stacks +3 HP; Backing a Berserker: retriggers its Front bonus | Mailed guard with a Dane axe, kite shield on the back, spangenhelm |
| skald | Skald | MUS | R | Escort · Strike | 3 | 10 | 1 | 1.2 | 1 | Touching Vikings ×1.3 ATK; their Fury builds twice as fast | Bard with a lyre and a horn, cloak with a brooch |
| raider_chief | Raider Chief | COIN LDR | R | Charge · Strike | 2 | 14 | 3 | 1.0 | 1 | +2 gold per 10 kills; each boss beaten: Vikings +1 ATK for the run | Jarl with arm rings, gilded helmet, gold-hilted sword |

### 4.7 Terracotta (signature: **Unmoved**, standing still pays)
**Identity:** a buried army; fixed ranks that harden and reassemble.
- **Set:** 2: reassemble 20%; 4: Terracotta ×1.3 HP; 6: reassemble 50%.

| id | Name | Tags | Rar | Move · attack | n | HP | ATK | iv | rng | Synergy | Model brief |
|---|---|---|---|---|---|---|---|---|---|---|---|
| terracotta_spear | Terracotta Spearman | INF SPR CON | C | Guard · Strike, reassemble 25% | 10 | 12 | 3 | 1.0 | 2 | Unmoved: +1 HP each wave on its plot (max +15) | Clay-orange soldier in lamellar, topknot, ji halberd, cracked glaze |
| terracotta_xbow | Terracotta Crossbowman | MIS CON | U | Guard · Volley, reassemble 20% | 8 | 8 | 5 | 1.8 | 4 | Rank Fire: ×1.15 ATK per other Terracotta Missile stack in its row (max ×1.6) | Kneeling clay crossbowman, bow at the shoulder, scale armour |
| terracotta_chariot | Terracotta Chariot | CAV CON | R | Flank · Lance, trample | 2 | 40 | 8 | 1.3 | 1 | Wings: ×1.5 ATK | Clay four-horse chariot with a driver and halberdier, bronze fittings |
| kiln_master | Kiln Master | ENG MED | R | Escort · *Mend (repair)* | 3 | 10 | 1 | 1.2 | 1 | Terracotta within 2 ×1.4 HP; +10% reassemble | Potter-engineer with a leather apron, tongs and a glowing kiln pack |
| terracotta_general | Terracotta General | LDR CON | E | Guard · Strike | 1 | 60 | 8 | 1.0 | 1 | Terracotta that are Unmoved ×1.5 ATK | Tall clay general with a pheasant-tail cap, hands folded on a sword |
| imperial_potter | Imperial Potter | COIN ENG | R | Escort · Strike | 3 | 7 | 1 | 1.3 | 1 | Every Terracotta stack +5% troops each wave | Court artisan with moulds and a clay head under the arm |

### 4.8 Steppe Horde: new (signature: **Loose Order**, diagonals)
**Identity:** horse archers who hate a crowded line.
- Steppe cards count **diagonal** neighbours for their own "touching" effects.
- **Loose Order:** ×1.3 ATK with no orthogonal neighbour.
- **Set:** 2: Steppe Missile +1 range; 4: Steppe Cavalry haste 20%; 6: Steppe ×1.5 ATK.

| id | Name | Tags | Rar | Move · attack | n | HP | ATK | iv | rng | Synergy | Model brief |
|---|---|---|---|---|---|---|---|---|---|---|---|
| horse_archer | Horse Archer | CAV MIS | C | *Kite* · Volley | 6 | 11 | 3 | 1.1 | 3 | Loose Order | Steppe rider on a shaggy pony, composite bow drawn backwards, fur hat |
| steppe_lancer | Steppe Lancer | CAV | U | Flank · Lance | 5 | 16 | 5 | 1.1 | 1 | Wings ×1.5; +1 ATK per Steppe stack on its diagonals | Lamellar rider with a hooked lance and a horsetail standard |
| mangudai | Mangudai | CAV MIS | R | *Kite* · Snipe, *feigned retreat* | 4 | 13 | 5 | 1.2 | 4 | Enemies chasing it take +50% from your other troops (battle) | Masked elite archer, double quiver, leaning back in the saddle |
| steppe_shaman | Steppe Shaman | MAG MUS | R | Escort · Volley | 3 | 9 | 2 | 1.2 | 3 | Cavalry on its diagonals: haste +20%, +2 ATK | Drummer-shaman with a frame drum, feathered headdress and bells |
| keshig | Keshig Guard | CAV LDR | E | Flank · Lance | 3 | 30 | 8 | 1.2 | 1 | Every Cavalry stack on a Flank ×1.5 ATK; Flank counts 2 files | Khan's bodyguard in gilded lamellar, a barded horse, a yak-tail plume |
| remount_herd | Remount Herd | COIN BST | U | Escort · Strike | 4 | 12 | 1 | 1.3 | 1 | Cavalry stacks +10% troops each wave; +1 gold a wave | Herd boy riding with a string of spare horses |

### 4.9 Pirates (signature: **Plunder**, gold is power)
**Identity:** greedy, risky and rich.
- **Set:** 2: +1 gold per 10 kills; 4: Pirates +3 ATK; 6: Plunder, Pirates ×(1 + 0.05 per 10 gold held) (max ×2).

| id | Name | Tags | Rar | Move · attack | n | HP | ATK | iv | rng | Synergy | Model brief |
|---|---|---|---|---|---|---|---|---|---|---|---|
| buccaneer | Buccaneer | INF | C | Charge · Strike | 10 | 12 | 3 | 0.8 | 0 | Front: +1 gold per 10 kills this stack makes | Bare-chested sailor with a cutlass, bandana and hoop earring |
| musket_pirate | Musket Pirate | MIS | U | Skirmish · Volley | 6 | 8 | 7 | 2.2 | 4 | +1 ATK per 20 gold held (max +5) | Tricorn, long coat, a brace of pistols and a musket |
| powder_monkey | Powder Monkey | ENG | U | Charge · Strike, *death blast* | 6 | 8 | 2 | 1.0 | 1 | Explodes when killed (splash of 3× ATK); adjacent Siege +1 ATK | Small deckhand hugging a powder keg with a lit fuse |
| ships_cannon | Ship's Cannon | SIG | R | Guard · Barrage | 2 | 18 | 16 | 4.5 | 6 | Rear: +1 range | Naval gun on a truck carriage with a two-man crew |
| pirate_captain | Pirate Captain | LDR INF | E | Charge · Cleave | 1 | 40 | 8 | 1.0 | 1 | Pirates ×1.5 ATK; each stack you sell: +0.1× for the run | Feathered hat, red coat, hook hand, parrot, pointing cutlass |
| treasure_hunter | Treasure Hunter | COIN | R | Escort · Strike | 2 | 8 | 1 | 1.3 | 1 | +1 gold a wave; every stack's sell value +1 each wave | Map-reading rogue with a shovel and a chest on the back |

### 4.10 Marines: modern combined arms (signature: **Combined Arms**, variety)
**Identity:** every arm present, each one making the others better.
- **Combined Arms:** Marines ×1.08 ATK and HP per **distinct tag** among your Marine stacks (6 tags gives ×1.59).
- **Set:** 2: Marine Missile +1 range; 4: Medic heals ×2; 6: Combined Arms doubles (×1.16 per tag).

| id | Name | Tags | Rar | Move · attack | n | HP | ATK | iv | rng | Synergy | Model brief |
|---|---|---|---|---|---|---|---|---|---|---|---|
| rifleman | Rifleman | INF MIS | C | Skirmish · Volley | 8 | 10 | 5 | 1.6 | 4 | Fire Team: ×1.2 ATK when touching another Marine stack | Helmeted rifleman in olive drab, webbing, rifle at the ready |
| combat_engineer | Combat Engineer | ENG INF | U | Guard · Strike | 6 | 12 | 3 | 1.0 | 1 | Sandbags: the stack ahead takes −30% ranged damage; formations need one fewer stack | Engineer with a shovel, sandbag and satchel charge |
| marine_sniper | Marine Sniper | MIS | R | Guard · Snipe | 2 | 8 | 22 | 3.0 | 7 | Rear: ×1.5 ATK | Ghillie-draped sniper with a long scoped rifle |
| field_medic | Field Medic | MED | R | Escort · Mend | 3 | 9 | 0 | 1.2 | 1 | Stacks within 2 ×1.4 HP | Medic with a red-cross armband and helmet, med bag |
| mortar_team | Mortar Team | SIG | R | Guard · *Arc* (indirect, min range) | 2 | 12 | 14 | 3.5 | 6 | Rear: ×1.25 ATK | Two-man crew with a tube mortar and ammo crate |
| logistics_officer | Logistics Officer | COIN | U | Escort · Strike | 2 | 8 | 1 | 1.3 | 1 | One free reroll a wave (two at Level 3) | Officer with a clipboard and a radio pack |

### 4.11 Space Marines: elite few (signature: **Kill-team**, compounding ×)
**Identity:** tiny stacks of giants that multiply each other.
- **Set:** 2: Space Marines ×1.25 HP; 4: ×1.3 ATK; 6: every Space Marine Infantry stack in the Rear *deep strikes*.

| id | Name | Tags | Rar | Move · attack | n | HP | ATK | iv | rng | Synergy | Model brief |
|---|---|---|---|---|---|---|---|---|---|---|---|
| space_marine | Space Marine | INF MIS | E | Charge · Volley | 4 | 34 | 7 | 1.0 | 3 | Kill-team: ×1.2 ATK per touching Space Marine stack (max ×1.73) | Bulky power armour, shoulder pauldrons, boxy bolt rifle |
| assault_marine | Assault Marine | INF | E | *Deep strike* · Cleave | 4 | 32 | 8 | 0.8 | 0 | Must start in the Rear; drops behind the enemy line at 8 s | Power armour with a jump pack, chainsword and pistol |
| heavy_gunner | Heavy Gunner | MIS SIG | E | Guard · Volley, *suppress* | 3 | 30 | 9 | 1.0 | 5 | Battery with any Siege; hits slow targets −30% | Armoured gunner with a heavy gun and an ammo backpack |
| apothecary | Apothecary | MED | E | Escort · Mend, *revive* | 2 | 30 | 3 | 1.2 | 1 | Touching Space Marines ×1.3 HP; revives one fallen every 10 s | White-armoured medic with a gauntlet injector |
| chaplain | Chaplain | LDR MUS | L | Escort · Strike | 2 | 34 | 6 | 1.0 | 1 | Space Marines within 2 ×1.5 ATK; retriggers Kill-team | Black power armour, skull helm, winged mace |
| forge_master | Forge Master | COIN ENG | E | Escort · Strike | 2 | 30 | 3 | 1.0 | 1 | Boosters roll one rarity better 30% of the time (×2 at Level 3) | Techno-smith with servo arms and a glowing hammer |

### 4.12 Arcane (signature: **Ley Lines**, diagonals and retriggers)
**Identity:** few bodies, huge multipliers, set along diagonals.
- **Set:** 2: Magic +2 ATK; 4: *chain* (every 3rd Magic shot jumps to 2 more); 6: Magic ×1.7 ATK.

| id | Name | Tags | Rar | Move · attack | n | HP | ATK | iv | rng | Synergy | Model brief |
|---|---|---|---|---|---|---|---|---|---|---|---|
| apprentice | Apprentice | MAG MIS | C | Skirmish · Volley (bolt) | 6 | 7 | 3 | 1.3 | 4 | +1 ATK per Magic stack on its diagonal lines | Young mage in a blue robe with a short wand and a satchel of scrolls |
| battle_monk | Battle Monk | INF MAG | U | Charge · *Flurry* (fast strikes) | 8 | 13 | 3 | 0.6 | 0 | +1 ATK and +3 HP per adjacent Magic stack | Shaved monk in saffron, wrapped fists, prayer beads |
| fire_mage | Fire Mage | MAG MIS | R | Skirmish · Barrage, *burn* | 4 | 8 | 6 | 2.0 | 4 | Ley Line ×1.2 per Magic stack on its diagonals (instead of ×1.1) | Red-robed mage casting a fireball, singed hem |
| enchanter | Enchanter | MAG MUS | E | Escort · Strike | 3 | 9 | 1 | 1.2 | 1 | Stacks within 2 ×1.35 ATK | Violet-robed mage holding a floating rune circle |
| archmage | Archmage | MAG LDR | L | Skirmish · *Chain* | 1 | 30 | 12 | 2.0 | 4 | Retriggers every ×ATK effect on stacks on its diagonal lines | Old wizard with a star-tipped staff, long beard, orbiting sigils |
| alchemist | Alchemist | COIN MED | R | Escort · Strike | 3 | 7 | 1 | 1.3 | 1 | +1 gold a wave, interest cap +1; adjacent stacks ×1.1 HP | Goggled alchemist with bubbling flasks on a bandolier |

### 4.13 Undead (signature: **Raise**, the army grows from the enemy)
**Identity:** their dead come back and the enemy's join them.
- **Set:** 2: rise 20%; 4: Undead +5 HP; 6: rise 50%, and Raise doubles.

| id | Name | Tags | Rar | Move · attack | n | HP | ATK | iv | rng | Synergy | Model brief |
|---|---|---|---|---|---|---|---|---|---|---|---|
| skeleton | Skeleton Warrior | INF UND | C | Charge · Strike, reassemble 20% | 14 | 8 | 3 | 1.0 | 1 | Raise: +5% of the enemies it kills join it for the run | Skeleton with a rusted sword and a broken round shield |
| ghoul | Ghoul | INF UND BST | C | Charge · Strike, *lifesteal 20%* | 10 | 12 | 3 | 0.8 | 0 | Front: +2 ATK | Hunched grey ghoul with long claws, rags |
| skeleton_archer | Skeleton Archer | MIS UND | U | Skirmish · Volley | 8 | 7 | 3 | 1.3 | 4 | Screened by Undead: ×1.3 ATK | Skeleton with a black longbow, tattered hood |
| death_knight | Death Knight | CAV UND | R | Flank · Lance, last stand | 3 | 28 | 7 | 1.2 | 1 | Wings ×1.5; stacks it touches never rout | Black-armoured rider on a skeletal horse, green eye glow |
| necromancer | Necromancer | MAG LDR UND | E | Escort · *Summon* | 3 | 9 | 2 | 1.2 | 3 | Undead within 3 +2 ATK, +6 HP; in battle raises fallen enemies near it as skeletons | Hooded necromancer with a skull-topped staff and green flames |
| grave_robber | Grave Robber | COIN UND | U | Escort · Strike | 3 | 6 | 1 | 1.3 | 1 | +3 gold a wave; +1 per friendly stack wiped last wave | Gaunt digger with a lantern, spade and a sack of loot |

### 4.14 Constructs (signature: **Blueprint and repair**, copying)
**Identity:** engineers and machines; they repair, and copy what works.
- **Set:** 2: regen 3%; 4: Constructs ×1.4 HP; 6: regen 8%.

| id | Name | Tags | Rar | Move · attack | n | HP | ATK | iv | rng | Synergy | Model brief |
|---|---|---|---|---|---|---|---|---|---|---|---|
| clockwork | Clockwork Soldier | INF CON | C | Charge · Strike, regen 3% | 9 | 12 | 3 | 1.0 | 2 | Adjacent Engineer: +3 HP | Brass automaton with a wind-up key and a halberd |
| golem | Stone Golem | CON | R | Guard · Cleave, regen 2% | 2 | 64 | 8 | 1.4 | 1 | Front: ×1.5 HP (a one-golem Shield Wall) | Hulking rune-carved stone golem with moss |
| ballista_auto | Ballista Automaton | SIG CON | R | Guard · Snipe, *pierce* | 2 | 30 | 10 | 2.4 | 5 | Battery member | Four-legged brass walker with a mounted ballista |
| tinker | Tinker | ENG MED | R | Escort · *Mend (repair)* | 4 | 10 | 1 | 1.2 | 1 | Constructs within 2 ×1.35 HP, +2 ATK | Goggled tinker with a wrench and an oil can |
| blueprint | Blueprint Automaton | CON ENG | E | Escort · Strike | 2 | 30 | 4 | 1.0 | 1 | Copies the tally effect of the stack to its left | Faceless mannequin automaton with blueprint panels and a drafting arm |
| gear_mint | Gear Mint | COIN CON | R | Guard · Strike | 1 | 40 | 1 | 1.3 | 1 | +2 gold a wave; grows +2 HP every wave | Squat coin-press machine on legs, spitting gears |

### 4.15 Beasts (signature: **Pack**, touching beasts)
**Identity:** packs that hunt together and their masters.
- **Set:** 2: flank and rear hits +30% (real, in the sim); 4: Beasts ×1.3 ATK; 6: haste 30%.

| id | Name | Tags | Rar | Move · attack | n | HP | ATK | iv | rng | Synergy | Model brief |
|---|---|---|---|---|---|---|---|---|---|---|---|
| wolf_pack | Wolf Pack | BST | C | Flank · Strike | 8 | 10 | 4 | 0.7 | 0 | Pack (as F10) | Lean grey wolves, hackles up |
| boar_rider | Boar Rider | CAV BST | U | Flank · Lance | 6 | 16 | 4 | 1.0 | 1 | Wings ×1.5 | Tusked boar with a fur-clad rider and a spear |
| cave_bear | Cave Bear | BST | R | Charge · Cleave | 2 | 48 | 8 | 0.9 | 1 | Front: ×1.3 HP | Huge cave bear rearing, scarred muzzle |
| war_elephant | War Elephant | BST SIG | E | Charge · Cleave, trample, knockback | 1 | 140 | 14 | 1.8 | 1 | Front: Screens the 3 files around it | Armoured elephant with a howdah of two archers, tusk blades |
| beastmaster | Beastmaster | LDR MUS | R | Escort · Strike | 3 | 12 | 2 | 1.2 | 1 | Touching Beasts ×1.4 ATK; Pack reaches 2 plots | Tattooed handler with a whip and a horn, wolf-pelt hood |
| trapper | Trapper | COIN MIS | U | Skirmish · Volley | 3 | 8 | 2 | 1.3 | 4 | +1 gold per 10 kills; boosters show +1 card | Fur trapper with snares, a short bow and pelts |

### 4.16 Dragons (signature: **Hoard**, few, huge, rich)
**Identity:** a handful of monsters fed by gold.
- **Set:** 2: burn 30% (real damage over time); 4: Dragons ×1.4 HP; 6: Dragons ×1.8 ATK.

| id | Name | Tags | Rar | Move · attack | n | HP | ATK | iv | rng | Synergy | Model brief |
|---|---|---|---|---|---|---|---|---|---|---|---|
| whelp | Dragon Whelp | BST MAG | R | Charge · Cleave, *burn* | 3 | 24 | 6 | 0.8 | 1 | +1 ATK per 10 gold held (max +5) | Dog-sized red dragon, stubby wings, smoke from the nostrils |
| drake_rider | Drake Rider | CAV BST | E | Flank · Lance, *fly* | 2 | 50 | 10 | 1.0 | 1 | Wings ×1.5 | Armoured rider on a green wyvern |
| fire_drake | Fire Drake | BST MAG MIS | E | Skirmish · Barrage, *burn*, *fly* | 2 | 44 | 11 | 2.0 | 4 | Ley Line member | Long-necked orange drake breathing a fire cone |
| dragon_priest | Dragon Priest | MAG MUS | E | Escort · Strike | 3 | 10 | 1 | 1.2 | 1 | Dragons within 3 ×1.5 HP, ×1.2 ATK | Scale-robed priest with a dragon-skull staff |
| elder_dragon | Elder Dragon | BST MAG LDR | L | Charge · Cleave, splash, *fly* | 1 | 170 | 24 | 1.8 | 2 | Counts as 2 units for every set, doctrine and alliance | Vast black-gold dragon, horned crown, wings spread |
| dragon_hoard | Dragon's Hoard | COIN | L | Guard · Strike | 1 | 40 | 1 | 1.3 | 1 | Interest cap +3; Dragons ×(1 + 0.01 per gold held) ATK (max ×1.5) | Small dragon curled on a heap of coins and goblets |

### 4.17 Legends: Mythic, the War Council (rule-breakers; no troops, no models, card art only)

| id | Name | Rule |
|---|---|---|
| art_of_war | The Art of War | Flank counts the 2 outermost files; every formation needs one fewer stack |
| iron_discipline | Iron Discipline | Diagonal neighbours count as adjacent everywhere |
| old_guard | The Old Guard | The stack with the most waves survived retriggers all its effects |
| mercenary_contract | Mercenary Contract | Every style set counts one extra unit |
| grand_battery | Grand Battery | Siege ×2 ATK; any 2 Siege stacks in one row form a Battery |
| hall_of_heroes | Hall of Heroes | Leader effects reach the whole board |
| royal_standard | Royal Standard | The Front stack of every file ×1.5 ATK |
| echo_of_drums | Echo of Drums | Every Musician effect retriggers |

Legends come from Legend boosters (shop, from stage 25), from age-climax boss packs (one guaranteed offer), and at
1% from Mythic boosters.

### 4.18 Roster check
- **Tags** (units carrying each):
  - INF 29, MIS 19, COIN 16, LDR 14, MUS 11, MAG 11, BST 10, CAV 9, CON 9, ENG 7, SHD 6, MED 6, UND 6, SPR 5,
    SIG 5.
  - Every doctrine is reachable from at least 3 styles. Only UND (one style) is not, by design. The highest
    threshold of each tag is reachable (for example CAV 6 of 9, MIS 7 of 19, SHD 4 of 6).
- **Rarities:**
  - 21 common, 25 uncommon, 31 rare, 15 epic, 4 legendary in the 96, and the 8 Legends are Mythic.
  - Every style has at least one common, except Space Marines and Dragons (deliberately elite: Space Marines
    E,E,E,E,L,E; Dragons R,E,E,E,L,L).
- **Archetypes** every style has: a line or melee unit, a missile or reach option, a support (MUS, MED or LDR) and a
  Coin card. Cavalry is in Knights, Steppe, Terracotta, Undead, Beasts and Dragons.

---

## 5. Attack behaviours the battle needs

**Existing** (`tactics.gd`, `sim.gd`), kept:
- moves: Charge, Flank, Skirmish, Escort, Guard;
- attacks: Strike, Cleave, Lance, Volley, Snipe, Barrage, Mend;
- keywords: regen, rise, reassemble, splash/aoe, charge to cavalry role, armour keywords, haste, range, trample and
  knockback (big bodies), shield front (`F_SHIELD`), lifesteal (`lsteal`), revive and convert (`_revive`,
  `_convert`), flying (`F_FLY`), side and rear hit multipliers.

**New or rewired.** The code goes into `sim.gd` (unit arrays and the hot path), `deck_cards.gd sim_squad` (keyword
to sim field) and `tactics.gd` (names and descriptions):

| Behaviour | Used by | Work needed | Size |
|---|---|---|---|
| Brace (anti-charge) | Spears, Pike Hedge, Triarii, Ashigaru | Generalise the `pikemen` check in `_dmg_mult` to a per-unit flag: ×2 vs cavalry and chargers, the charger is stunned | S |
| Volley-then-charge | Hastatus, Axe Thrower | A new move: skirmish until the first volley lands (1 shot each), then switch the company to Charge | M |
| Kite | Horse Archer, Mangudai | A new move: shoot at range; when an enemy closes within half range, ride away 60 px and turn; never melee | M |
| Arc fire | Mortar Team | A new attack: lobbed shell with a minimum range of 80 px and a 0.8 s telegraph; ignores Screens | M |
| Fury | Berserker, Vikings 2-set | A per-squad damage multiplier from troops lost (needs `squad` start counts; `_start_alive` exists) | S |
| Burn | Whelp, Fire Mage, Fire Drake, Dragons 2-set | A damage-over-time on hit; reuse the abilities' burn tick (`_abil_burn`) | S |
| Chain | Archmage, Arcane 4-set, Magic 4 | Every Nth hit jumps to N more within 40 px at half damage (projectile bolt exists) | S |
| Summon / raise | Necromancer, Undead Raise | Convert fallen enemies near the caster into allied skeletons (reuse `_convert`, `F_SUMMONED`), capped per wave | M |
| Buff aura | Musicians in battle (Taiko, Skald, Shaman) | Live aura: allies within 60 px get haste and damage (extend `_aura_tick`, which only heals today) | M |
| Deep strike | Assault Marine, Space Marines 6-set | Company hidden at start, appears behind the enemy's rear rank at 8 s (DeckField spawn) | M |
| Death blast | Powder Monkey | Splash damage on `_kill` for flagged units | S |
| Suppress | Heavy Gunner | Hits apply a speed −30% slow for 2 s (stun array exists; add a slow array) | S |
| First strike | Samurai | The first blow of each soldier ×3 (reuse `prime` and lance logic) | S |
| Flurry | Battle Monk | A short interval with a combo every 4th hit (data only: iv 0.6 plus a retrigger flag) | S |
| Pierce | Arbalester, Ballista | Projectile passes through 1–2 targets and ignores half of armour | S |
| Fly | Drake Rider, Fire Drake, Elder Dragon | Use `F_FLY` for player units: ignore blocking, may target the back rank | S |
| Repair mend | Kiln Master, Tinker | Mend that only targets Constructs, for more | S |
| Feigned retreat | Mangudai | A pursuing enemy is marked; marked targets take +50% from others (`mark` fx exists for monsters) | M |
| Volley retrigger | Missile 7 | Every 4th volley fires twice | S |
| Shield Wall and Testudo in battle | F1, F2 | Frontal −30% (`shield_front`); Testudo ranged −60% and speed −30% | S |
| Screened fire | F5 | Screened Missile companies shoot over friends (today they already do; nothing to add); Exposed companies get no help | – |

**Fix the dead keywords** (§1.3): fury, burn, chain and flank must reach the sim from the resolved `fx`, not only
from `keyword_mult`.

---

## 6. Balance plan

### 6.1 Targets by stage
- **Pile:** a Command-capped army of average cards with no synergy.
- **S:** the synergy multiplier that a stage requires.
- **Max:** the best positional × composition × scaling multiplier reachable by then.
- **Decent:** √max, a build that uses about half of what it could.

| Stage | Command | Troops per stack | Pile troops | Pile Might | S required | Enemy Might (*target*) | Enemy Might now | Max (pos × comp × scale) | Decent |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 8 (4 used) | 9 | 36 | 120 | 0.9 | 140 | 140 | 1.5 (1.3 × 1.0 × 1.1) | 1.2 |
| 5 | 8 | 12 | 98 | 347 | 0.95 | 330 | 460 | 2.2 | 1.5 |
| 10 | 8 | 17 | 137 | 492 | 1.0 | 490 | 921 | 3.4 | 1.8 |
| 15 | 9 | 23 | 205 | 749 | 1.2 | 920 | 1,465 | 4.9 | 2.2 |
| 20 | 9 | 29 | 263 | 978 | 1.5 | 1,470 | 2,871 | 6.8 | 2.6 |
| 30 | 10 | 44 | 444 | 1,714 | 2.1 | 3,640 | 6,814 | 12 | 3.5 |
| 40 | 11 | 63 | 691 | 2,764 | 3.0 | 8,290 | 9,934 | 19 | 4.4 |
| 50 | 12 | 84 | 1,012 | 4,198 | 3.9 | 16,260 | 16,984 | 29 | 5.4 |
| 60 | 13 | 109 | 1,416 | 6,097 | 5.0 | 30,480 | 24,051 | 41 | 6.4 |
| 70 | 14 | 137 | 1,915 | 8,548 | 7.1 | 60,440 | 44,014 | 56 | 7.5 |
| 80 | 15 | 168 | 2,516 | 11,648 | 10 | 116,500 | 294,917 | 65 | 8.1 |
| 90 | 15 | 202 | 3,028 | 14,538 | 14 | 205,600 | 243,858 | 72 | 8.5 |
| 100 | 16 | 239 | 3,826 | 19,052 | 20 | 381,000 | 814,368 | 72 (3 × 4 × 6) | 8.5 |

- **Model** (scratch script, *target*):
  - Pile Might = Command × troops per stack × per-troop HP·DPS ÷ 10.
  - Troops per stack = 9 × (1 + 0.05(w−1)) × (1 + 0.035(w−1)), from wave growth plus merges and musters.
  - Per-troop HP·DPS = 31 × 1.2^(2(0.3 + w/100)).
  - The ceilings:
    - positional = min(3, 1.3 + w/40);
    - composition = min(4, 1 + w/25);
    - scaling = min(6, 1 + w/18).
- **What it means:**
  - **Early (1–20):** a pile wins stages 1–10 with the king's help. From about 12 it needs one idea: a Shield Wall,
    Screened archers or a style 2-set. Stage 20 needs ×1.5; a decent build has ×2.6.
  - **Mid (21–60):** S rises from 1.5 to 5. A decent build (×3.5–×6.4) passes with a few losses. A pile fails around
    stage 30–35. One pillar alone tops out at ×3–×4, so stage 50+ needs two pillars.
  - **Late (61–100):** S rises from 5 to 20, above "decent" from about stage 75. The run must combo all three
    pillars: formations, doctrines and sets, and Levels, tag levels, retriggers and Legends. That is the "builds must
    combo to survive late" requirement.
- **Enemy changes (*target*):**
  - Keep the troop formula and the rarity bands. Replace per-stage stat lumps with a **normaliser**: build_roster
    computes each stage's raw Might and scales the enemy's per-troop HP and ATK so that Might lands on the target
    ±15%.
  - Bosses get +25%, and the last stage of each age +15%.
  - This lowers early stages 5–30 by about ½ (they are harsh for a capped army), lifts 40–70 by ×1.0–1.4, and cuts the
    78–100 spikes by ½–⅔.

### 6.2 Troops and stats by phase
- **Early:**
  - Commons and uncommons with n 8–14.
  - Merges are rare, so Levels stay 1–2. Formations of 3 stacks are the first lever.
- **Mid:**
  - Style and tag boosters make merges common: Levels 2–3 and stacks of 40–110.
  - Rare and epic cards with ×1.3–×1.5 effects arrive.
- **Late:**
  - Royal-tier odds give epic and legendary bases.
  - Level 4–5 stacks of 150–250 troops, tag levels 3–6 and 3–5 Legends.
  - The soft cap (×12 per stat) keeps the sim sane.
- **Rarity rolls** stay at ×1.2 per stat per step. A Secret roll is a jackpot, not a requirement.

### 6.3 Shop and pack odds by stage
- **Free booster:** 4 cards, keep 2 (unchanged). Its tier follows the stage.
  - Recruit tier for stages 1–20: [62, 25, 9, 3.4, 0.55, 0.05, 0] for common to secret.
  - Veteran for 21–40: [40, 30, 18, 9, 2.5, 0.45, 0.05].
  - Elite for 41–60: [20, 30, 26, 16, 6, 1.8, 0.2]. The bands move from 20/50/80 to 20/40/60 to match the three
    phases.
  - Royal for 61–100: [5, 18, 30, 27, 14, 5, 1].
- **Shop:** 3 slots. Weights by phase (early / mid / late) and price, where `w` is the stage:

| Kind | Contents | Price | From | Early | Mid | Late |
|---|---|---|---|---|---|---|
| Attack | INF, MIS, CAV, SIG cards | 4 + w/10 | 1 | 3 | 2 | 1 |
| Style | One style (builds sets and merges) | 6 + w/10 | 2 | 2 | 3 | 3 |
| Tag (new; replaces Support) | Cards sharing one tag, e.g. a "Cavalry Booster" | 6 + w/10 | 6 | 1 | 3 | 3 |
| Coin | COIN cards | 5 + w/10 | 1 | 2 | 1 | 1 |
| Manual (new, a consumable) | +1 tag level for a named tag | 4 + w/15 | 5 | 1 | 2 | 3 |
| Elite | Rare or better | 9 + w/10 | 8 | 1 | 2 | 2 |
| Mythic | Epic or better; 1% Legend | 16 + w/10 | 30 | 0 | 1 | 2 |
| Legend (new) | 2 Legends, keep 1 | 20 + w/10 | 25 | 0 | 0.5 | 1 |

- **Reroll:** 2 gold, +1 each time (unchanged).
- **Muster Tent:** +1 Command for 8, 16 and 24 gold (three per run).

### 6.4 Economy (*target*)
- **Income a wave:**
  - clear 5, +1 per 10 stages, boss +5;
  - interest +1 per 10 gold held, capped at 3 plus Coin raises;
  - Coin cards.
- **Expected gold:** early 8–11 a wave, mid 13–17, late 18–26. Prices rise by +1 per 10 stages, so a careful player
  buys about 2 boosters a wave all run, and saving for interest stays a real choice.
- **Coin cards pay per card, not per stack.**
  - A split Coin card's small half is Level 0 and pays nothing.
  - Level scales the payout (×1, ×1.5, ×2...).
  - A Coin card takes a Command slot: the price of greed is one fewer fighter.
- **Selling:** the rarity value + troops ÷ 10 + 2 per Level (Treasure Hunter adds +1 a wave).

### 6.5 The Town stays weak late (*measured* and *target*)
- **The guard:**
  - It is flat stats, never scaled by the stage. Era 1 Trojan Spear Guard: 15 troops, 21.6 HP, 5.6 ATK. Era 11
    Spetsnaz: 18 troops, 48 HP, 17.5 ATK.
  - It is **kept out of the tally:** no formations, doctrines, sets, Levels or Legends.
  - **Share of Might** (≈ 15 × 5.6 × 21.6 ÷ 10 = 180 at era 1; ≈ 1,500 at era 11): ≤ 35% at stages 1–5, ≤ 5% at
    20–40, ≤ 1% after 60.
- **The king step** (+2% HP and +1% damage per era, capped at +30% and +12%) and the abilities are unchanged. The king
  is not in Might.
- **Test:** a bot run at stage 61 with a veteran Town must be within ±1 wave of the same run without one.

### 6.6 Run systems (unchanged; how they meet the new engine)
- **Supply:** no cap exists today, and Command is a separate rule.
- **Legs and the palisade:** "Fortified ×1.15 HP" moves into phase 5 (Rally) under the label "Camp". The palisade
  resets on a new leg, as now.
- **Settlement camp:**
  - Rest heals 25% of the losses and adds +10% enemy troops. Troops are chips, so Rest is a real trade.
  - Press On (+10% cash) speeds up Manuals and Muster Tents.
- **Deeds:**
  - "Tactics" (won while outnumbered) becomes common with combo armies (a pile of 3,800 beats 6,700). Watch the
    leadership XP rate.
  - "Logistics" (≥250 soldiers) is reached from about stage 15.
- **Unmoved, Saga and other run-long growth** live on the stack and are saved with the run, like `grow` today.

### 6.7 The bots (D2 acceptance)
- **pile** (today's greedy, Command-capped): clears 15–20 from a fresh start; dies by 30–40.
- **combo** (new planner: builds formations, chases two doctrines and one style, buys Manuals and Muster Tents):
  reaches 60–80 from a fresh start.
- **combo with a late start** (`BOT_START` = 41, 61, 81 with packs): wins at least 3 of 5 waves at 41, 61 and 81.
- **pile with a late start:** loses at 61 and 81 within 2 waves.
- **Might forecast check:** in bot runs, Army Might / Enemy Might > 1.3 wins ≥ 80% of the time, and < 0.7 loses
  ≥ 80% of the time. That validates the forecast bar.

---

## 7. Implementation plan

### D2: engine and data
1. **`tools/build_recruits.py`:** rewrite the roster to the §4 tables and the v2 schema (tags, move, attack, kw, fx,
   text, model, art).
   - Write `data/deck/recruits.json` and the new `data/deck/doctrine.json`: formations, doctrines, alliances,
     Legends, Command and Manuals.
   - Add an id migration map (cut units → nearest new id) for saves mid-run.
2. **`scripts/deck/synergy.gd` (new, pure static):**
   - `flags(board, stacks)` per plot;
   - `formations(...)`, a list of `{id, plots, sids}`;
   - `tag_counts(...)` counting distinct units, `sets(...)` and `alliances(...)`;
   - `area(tile, spec)`.
3. **`scripts/deck/deck_run.gd`:**
   - `resolve()` v2 with phases 0–8, logging each step for the tally;
   - Level from copies, merging any rarity, split levels;
   - Command cap (`can_deploy`), War Council slots, Manuals (`tag_levels`), Muster Tents;
   - `style_counts` by distinct unit; `econ()` per card with Level;
   - growth (`unmoved`, Saga, Raise);
   - `might()` and `enemy_might(W)`;
   - shop kinds from §6.3, tier bands.
4. **`scripts/deck/deck_cards.gd`:** `tags()`, `level()`; `sim_squad` maps the new keywords; remove `keyword_mult`
   use in `resolve()`.
5. **`scripts/deck/tactics.gd`:** moves Kite, Volley-then-charge and Deep strike; attacks Arc, Chain and Flurry; the
   texts. Explicit `move` and `attack` from data for every recruit.
6. **`scripts/action/sim.gd` and `scripts/deck/deck_field.gd`:** the §5 behaviours.
   - Deep-strike spawn, summons, burn, auras and slow.
   - Keep the packed arrays and the hot path cheap: per-unit flags, no per-frame dictionaries.
7. **`scripts/deck/deck_screen.gd`:**
   - the tally v2 display (phase colours, the Troops/ATK/HP counters, the Might bar, "AGAIN!");
   - formation outlines and plot flags while planning;
   - the Command counter, the War Council bar, Manual use, and the Army panel (sets, doctrines, alliances).
8. **`scripts/deck/unit_card.gd` and `deck_card_view.gd`:** a tag row, Level pips and synergy text. **Frames
   unchanged.**
9. **`tools/build_roster.py` → `data/deck/run.json`:**
   - `enemy_might` targets, per-stage `enemy_norm`;
   - tier bands 20/40/60;
   - `recruit_growth` 0.05, `command`.
10. **`tools/build_recruit_models.py`:** temporary stand-ins for the new ids, until D3.
11. **Tests (`tests/deck_tests.gd`, no new suite, so CI stays at nine):**
    - phase order (adds before multipliers);
    - each formation's shape, yes and no cases;
    - flags at board edges and after expansion;
    - the split exploit is closed (sets, buffs and Coin);
    - doctrines count distinct units; the Elder Dragon counts 2;
    - alliance activation, retrigger once and no recursion, Blueprint copy;
    - Level thresholds and effect scaling; the Command cap; Manual levels; the soft cap;
    - determinism;
    - every recruit has a valid move, attack, tags, model and art string; every effect key is known to the resolver
      or the sim (no dead keywords);
    - the save migration of cut ids.
12. **Tests (`tests/action_tests.gd`):** sim unit tests for brace, kite, arc, fury, burn, chain, deep strike, death
    blast and suppress.
13. **Bots (`tests/deck_battle.gd`):**
    - `BOT_STRAT=pile|combo`; the combo planner (§6.7);
    - drop the stale 250-troop sell-down;
    - `BOT_SWEEP=11,21,41,61,81` to print a table of waves won and Might ratios;
    - the Town A/B with `BOT_TOWN`.
14. **`tests/deck_flow.gd`:** walk the new tally, the War Council and a Manual purchase.
15. **Docs:** update `README.md` ("Your army", "The tally" and the test descriptions). CLAUDE.md is unchanged: the
    same nine suites.

**Order:**
1. Data and resolver, with unit tests.
2. Board UI and tally.
3. Sim behaviours.
4. Shop and economy.
5. Bots and tuning.

Each step is one versioned commit.

### D3: bespoke 3D models (Blender kit)
- **Faction files:** `design/models3d/factions/p01_militia.py` … `p16_dragons.py`, one per style, following the
  README's "How to add a faction".
  - `FACTION = {"id": "player_<style>", "units": {...}}` in the §4 order, using the model briefs.
  - Shared player parts go in a new `parts/player.py`. It adds a recolour channel (`player_primary` and
    `player_secondary`) so the king's colours can tint the army, like the `king_` channels.
- **New builders the kit lacks:**
  - dragons (wings, neck, flight hover and breath attack, via `@kit.part_anim`);
  - a wolf variant of the beast builder;
  - the boar mount;
  - a golem (big humanoid);
  - the walker for the Ballista Automaton (`av.mech`);
  - the Gear Mint machine;
  - power armour proportions (scaled humanoid);
  - a mortar and a ship's cannon (`av.wheeled_gun`).
- **Budgets:** as in the README (foot 1,300–2,800 tris, cavalry and elites up to 3,300, monsters up to 5,000; the
  Elder Dragon may take 6,000).
- **Build:** `python3 build.py P01..P16`, then review GIFs; `tools/import_units3d.py` bakes them into
  `assets/gen/units3d` and `data/deck/units3d.json`.
- **Mapping:** `tools/build_recruit_models.py` maps each recruit to its own `player_<style>/<unit>`, and
  `recruit_models.json` loses its enemy stand-ins.
- **Order:** the styles in the first booster (Militia, Cadets, Legion, Knights), then by rarity.
- **Tests:** "every recruit has its own model" (replacing the stand-in check), and the `Units3D.recruit_stand_ins()`
  path is removed.

### D4: card pictures
- **`tools/gen_portraits.py`:** recruit busts from the new `art` briefs and tags, in the existing heroic bust style.
  Live loops for epic and above. The Legends get banner or relic still-lifes in the same frames.
- **Data:** add rows to `design/cards/card_art_list.csv`; regenerate `assets/gen/cardart/rec_*.png`, then run
  `godot --headless --import` and commit the `.import` files.
- **Cleanup:** delete the art of cut ids only after a grep shows nothing references it.
- **Tests:** "every recruit has card art", and the existing sprite check.

---

## 8. Open questions for the user

| # | Question | Options | Recommendation |
|---|---|---|---|
| 1 | Cap the companies on the field (Command)? | (a) 8 at the start, up to 20; (b) no cap | **(a)**: without it, position stops mattering and the pile wins |
| 2 | Add the War Council (Legend slots, joker-like)? | (a) yes, 2–5 slots; (b) Legends as ordinary cards on plots | **(a)**: the clearest Balatro hook, and slot order matters |
| 3 | Add Manuals (tag levels, like planet cards)? | (a) yes; (b) no | **(a)**: a cheap run-long scaling lever that ties composition to scaling |
| 4 | Merge copies of a unit whatever their rarity? | (a) yes, keep the higher rarity; (b) same rarity only (today) | **(a)**: Levels and deep stacks need merges to happen |
| 5 | Cut the Warband and add the Steppe Horde? | (a) yes; (b) keep both (112 cards); (c) keep the Warband only | **(a)**: the Warband has no identity or art; light cavalry is missing |
| 6 | Strict tally phases, or Balatro-style order-dependent mixing? | (a) strict phases, with only the War Council order-dependent; (b) fully order-dependent | **(a)**: readable on a phone; the War Council keeps an order puzzle |
| 7 | Show Enemy Might before scouting? | (a) a rough band free, exact after scouting; (b) only after scouting | **(a)**: the bar is the Balatro "blind target" |
| 8 | Smooth the enemy curve with a per-stage normaliser? | (a) yes, ±15% of the target; (b) keep today's lumps | **(a)**: stage 78 is ×7.7 its neighbour today |
| 9 | Saves in the middle of a run that hold cut units | (a) convert to the nearest new id; (b) end the run with a refund | **(a)** |
