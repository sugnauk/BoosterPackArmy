# Tactical design v2: the merged gameplay design

Status: **design for review.** Nothing in the game's code, data or tests changes until the owner approves it.
Written against `develop` at v0.0.70.

Sources, in order of authority:
1. the owner's decisions (the clash look, collisions, performance, feel, in-battle control, morale, Command, scaling,
   eras, keeps);
2. `docs/tactical_overhaul_brief.md` (**the brief**);
3. `docs/troop_rework.md` (**the troop doc**), which this doc supersedes where they differ;
4. the combat performance bench (`tests/perf_bench.gd` runs, v0.0.69);
5. the current code and data.

Section numbers in "brief §n" refer to the brief.

Contents
1. One-page summary
2. Battle model architecture (sim and render)
3. Recon and deployment
4. Formations
5. Orders, targeting and engagement
6. Troop classifications and the era roster (150 troops in 10 ages, 11 Legends, branching upgrade lines, a pack from every army, migration, art workload)
7. Synergies and the tally
8. Anti-quantity: Command, cost, congestion, reserves
9. Enemy design: 100 armies and 47 bosses
10. Terrain
11. The commander
12. Post-battle tactical analysis
13. Configurable numbers (`data/deck/tactics.json`)
14. Acceptance tests and bot balance
15. Implementation plan
16. Open questions

---

## 1. One-page summary

**The game in one sentence:** open booster packs to raise an army of your era, read the enemy on the recon screen,
deploy battalions with a facing, a formation and an order, then lead your king through a battle that plays out by
physical rules: lines that hold, flanks that fold, charges that break, gaps that let the enemy in.

### The loop (unchanged in shape)
| Step | What happens | What is new |
|---|---|---|
| Pack | The beaten army's own pack (the only free pack), shop boosters | **Every** army you beat gives its own pack, not just bosses; the generic free booster is gone. Your own age's troops are **bought in the shop** with gold: current age (80%), previous (15%), next (5%) |
| Recon | The enemy army stands on its side of the field | **No fog of war (user decision):** the whole enemy army, its boss, formation and positions are in plain view while you plan. Recon is **free** intel on their *intentions*: how their line will advance, who rides round which wing, when the boss strikes, and the counters (§3.1) |
| Deploy | Place battalions on the deployment grid | Each battalion gets **facing, formation, order, target priority, engagement**. Overlays show ranges, shield arcs, paths, flank routes, synergy links |
| Battle | Armies clash; you move and fight with the king | Formed blocks, a hard front line, 1-on-1 duels in the front rank, charges that send soldiers flying, a cinematic camera. A **few limited-charge commands** |
| Debrief | Gold, growth, packs | A **tactical analysis**: which flank broke, who was isolated, what your synergies did |
| Camp | Rest, Press On, Palisade, go home | Unchanged; casualties persist as today, and depleted battalions stand narrower |

### The pillars
1. **Position decides.** The same army with a different deployment must win or lose (tested automatically, §14).
2. **Physical battle, readable at a glance.** Rank-and-file blocks; armies never pass through each other; the front
   rank duels; rear ranks queue. Every advantage is something you can see on the field.
3. **Direction matters.** Each soldier has a front, sides and a rear, with armour arcs by classification.
4. **No morale.** Nothing panics, routs or flees. Formations fail only because soldiers die or are physically shoved.
   The one survivor of the old morale code: the king's "fight harder near me" aura.
5. **Rule-benders, not multipliers.** Legends, Manuals and rarity unlock behaviours (formations, orders, arcs, charge
   rules). Stat multipliers are capped low (×2 per stat from the tally).
6. **Your own army of your own time.** A huge custom roster of 150 player troops (15 per age, from the regions
   that fought in it) across the campaign's 10 ages (nine historical ages plus
   the Age of Myth after Age III), upgraded along clear lines; captured enemy troops from the army packs slot into the
   same system; 11 historical Legends lead them.
7. **Smooth on a phone.** Fixed 20 Hz soldier sim, interpolated rendering, full animation only where the eye is (the front
   rank, heroes, the boss), cheap instanced rear ranks.

### What changes for the player
| Today | v2 |
|---|---|
| Scouting costs gold, otherwise fog | No fog and no scout: everything is visible, and recon reads their intentions for free |
| Only boss stages give the beaten army's pack | Every won stage gives that army's pack; bosses give a bigger one |
| A stack charges, flanks or guards by its card | You choose formation, facing, order, target and engagement per battalion |
| Soldiers jostle, interpenetrate and shuffle | Blocks hold their slots; the front line is a wall; duels are 1-on-1 |
| Unlimited stacks, quantity wins | Command 8 → 20 battalions on the field, reserves behind, congestion and AoE punish blobs |
| 16 fantasy-mixed styles | 150 troops in 10 ages: nine historical (to the Far Future) plus the Age of Myth (Dragons, Arcane, Beasts); each age stronger, with retraining; Undead cut, Space Marines become an enemy |
| Big Balatro multipliers (up to ×72 planned) | A short tally of troops, small capped adds and multipliers, and behaviour chips |
| Morale, fear, routing | Gone, except the king's aura |
| Retinue commands 1–4, Town abilities | Kept exactly, plus 4 commander commands with charges |
| Win/lose screen | Tactical analysis with named events |
| 100 stages in 9 ages | 100 stages in 10 ages: 10 Myth armies replace 10 little-known historical ones (kept in Endless and raids) |

### What stays
The booster pack loop, every enemy army (90 stay in the campaign, 10 move to Endless and raids) with its boss and pack, the 3D models and art, the card designs,
the Town and its raids, Supply, legs, the settlement camp and deeds, the king's controls and abilities, blood (v0.0.69),
the War Table planning skin and the Slim Tactical battle HUD.

---

## 2. Battle model architecture

**In plain words:** today every soldier wanders on its own and a soft "push apart" force keeps them from overlapping.
That push fights everything else, so soldiers vibrate, shuffle, turn back and forth, and drift through the enemy line.
v2 thinks in **battalions** first. A battalion is a block of slots (files across, ranks deep). Each soldier holds a slot
and glides to it. When two enemy blocks meet, the game draws a **contact line** between them that neither side can
cross. Along that line the front-rank soldiers pair up into duels. The men behind wait their turn. Holes appear only
when soldiers die or are knocked out of place, and the enemy can walk through a hole only when it is wide enough.

### 2.1 What the bench shows today (measured, v0.0.69)
The perf bench (`tests/perf_bench.gd`, headless and windowed, waves 1/9/30/72/95; full report from the parallel
performance work in `combat_perf/report.md`) measured:

| Metric | Wave 9 | Wave 72 | Meaning |
|---|---|---|---|
| Soldiers alive (peak) | 431 | 644 | `cap_ally` 340 + `cap_enemy` 300 |
| `sim.step` per frame | 4.4–6.4 ms | 9.1–25 ms | headless / windowed, desktop CPU |
| `_separation` (every 4th frame / every frame) | 0.8 / 2.5 ms | 1.1 / 3.9 ms | the soft push |
| Transform write + animation | 3.2 ms | 5.0–13.8 ms | `units.write` |
| Frame wall, median (p95) | 13.6 (23.4) ms | 22.3 (44.2) ms | headless, no GPU |
| Same-team overlapping pairs | 290–318 | 276 | bodies inside each other |
| Soldiers with an enemy *behind* them | 73% | – | the lines interpenetrate |
| Engaged soldiers playing Walk | 76% | – | duellists shuffle instead of fighting |
| Soldiers whose motion is mostly the push | 33–65% | 18–32% | separation dominates steering |
| Velocity reversals per frame | 10% | 11% | vibration |
| Yaw jitter of engaged soldiers | 0.17–0.27 rad/frame | 0.2–0.25 | 10–15° of twitch every frame |

Reading: the soft separation push is both a cost (about 2.5–4 ms when run every frame) and the main source of the
bad look. v2 removes it rather than tuning it.

### 2.2 Layers
| Layer | Rate | Owns | Cost target (phone) |
|---|---|---|---|
| **Battalion sim** | 10 Hz | Footprint (oriented rectangle), facing, formation, order state machine, path, target battalion, contact edges, breach state, flags (Engaged, Flanked, Encircled, Isolated, Congested, Overextended, Exposed) | ≤ 1.0 ms |
| **Soldier sim** | 20 Hz fixed (`sim_hz`) | Slot following, duels, projectiles, damage, charges and displacement, deaths | ≤ 4.0 ms |
| **Navigation** | 1–2 Hz, time-sliced | Coarse cost grid (32 px), battalion paths, team flow fields | ≤ 0.8 ms average |
| **Tactical log** | 2 Hz | Event detection for the debrief (§12), dynamic synergies (§7) | ≤ 0.3 ms |
| **Render** | every frame | Interpolated transforms, LOD tiers, animation, FX | ≤ 8 ms CPU |

### 2.3 The battalion
A battalion is one card stack on the field.

- **Soldiers:** `ceil(troops / per)`, where `per` is the army-wide troops per soldier (today's `cap_ally`: the army is
  drawn with at most `soldier_cap` soldiers). A depleted battalion has fewer soldiers, so its line is narrower.
- **Slots:** the formation (§4) turns the soldier count into files × ranks and a spacing. Slot (f, r) has a local
  offset; the world position is the battalion centre plus the offset rotated by the facing.
- **Footprint:** the oriented rectangle round the slots plus half a spacing. This is what blocks, collides and is
  pathed around.
- **Order state machine:** `FORM → MARCH → APPROACH → CONTACT → (PURSUE | REFORM | HOLD) …`, driven by the order (§5).
- **Turning:** a battalion wheels at its formation's turn rate (°/s); a column turns fast, a shield wall slowly. While
  wheeling more than 30°, ranged soldiers do not shoot.

### 2.4 The soldier
Soldier states (one byte per soldier, in `sim.gd`'s packed arrays):

| State | Behaviour |
|---|---|
| `SLOT` | Moves toward its slot with a critically damped spring (no overshoot, no jitter). Faces the battalion's facing. |
| `QUEUED` | Rear rank of a file in contact: holds 0.9 spacing behind the man ahead; steps up when he falls. |
| `DUEL` | Paired with one enemy soldier across the contact line. Faces him. Plays Attack / Block / Hit on the duel clock. |
| `SHOOT` | Ranged soldier in its slot, firing at its battalion's chosen target. |
| `CHARGE` | Running with the battalion's charge; impact resolved on contact (§2.7). |
| `DISPLACED` | Knocked back or sent flying: ballistic arc for 0.3–0.8 s, then stunned for `stun_t`, then returns to `SLOT`. |
| `LOOSE` | Out of formation (its battalion is in Loose formation, broken by a breach, or the battalion is wiped to < 3 men): steers by the team flow field with a cheap pairwise constraint. |
| `DEAD` | Corpse (unchanged code). |

### 2.5 Contact and obstruction (replaces `_separation`)
1. **Footprints never overlap across teams.** At 10 Hz the battalion sim tests every pair of enemy footprints whose
   bounding circles touch (a 64 px spatial hash over battalions: about 40 battalions, a few dozen pairs). An overlap
   stops both battalions at the contact and creates a **contact edge**: the shared segment, its normal and, for each
   side, which arc of the battalion it is on (front, left, right, rear).
2. **Soldiers cannot cross a contact edge.** Each soldier's slot target is clamped to its own side of every contact edge
   of its battalion (a half-plane test; most soldiers have none or one). Nothing pushes; positions are clamped.
3. **Duel pairing.** Along each edge the front-rank soldiers of both sides are matched by position along the edge
   (sorted by projection, matched greedily; extra men on the longer side "overlap" and take a second duel slot on a
   neighbour, up to `duel_slots_per_defender` = 2 frontal, 3 when flanked). Duellists face each other and fight on a
   duel clock: attack, the defender's block chance by arc (§2.6), hit or block animation, death.
4. **Rear ranks queue.** Soldiers behind a duellist in the same file are `QUEUED`. When the duellist dies the next man
   steps up in `step_up_t` (0.6 s). This is the visible "line holds" moment.
5. **Same-team spacing needs no push.** Soldiers in a battalion hold distinct slots. Two friendly battalions'
   footprints repel at the battalion level (a hard minimum gap of 2 px, solved at 10 Hz), and a battalion's path
   treats friends as costly ground, so a fast battalion behind a slow one is **trapped** until it paths round.
6. **Loose soldiers** (§2.4) use a pairwise minimum-distance constraint on a 16 px grid, at most 6 neighbours, only for
   `LOOSE` and `DISPLACED` soldiers (typically < 10% of the field).
7. **Narrow passages.** Terrain blocks are in the nav grid; a battalion that does not fit (footprint width > passage
   width) must switch to Column (automatic, at the formation's change time) or stop.

### 2.6 Facing and directional armour arcs
For a hit from attacker position A on defender D with facing θ: the angle α between θ and (A − D).

| Arc | Angle | Default damage taken | Default block chance |
|---|---|---|---|
| Front | \|α\| ≤ 60° | ×1.0 | class value |
| Side | 60° < \|α\| ≤ 120° | ×1.3 | half the class value |
| Rear | \|α\| > 120° | ×1.6 | 0 |

- A soldier in `SLOT` or `SHOOT` uses its battalion's facing; in `DUEL` it faces its partner, but a **second** attacker
  on it is judged against that facing (so the man who turns to his duel exposes his side).
- Each classification has its own profile (§6.1). Formations change the arcs (§4): Square has no rear; Shield wall
  widens the front to ±75°.
- Ranged hits use the projectile's direction of travel: arrows from the front hit the shields.

### 2.7 Charges and displacement
A charge is a battalion order state, not a stat.

- **Run-up:** a battalion with Charge speed `v_c` = speed × `charge_mult` (1.5 cavalry, 1.25 infantry) primes after
  `charge_run` (60 px) of straight movement.
- **Impact** on contact: `I = mass_class × (v / v_ref) × formation_impact`. Stability of the defender's contact arc:
  `S = stability_class × formation_stability × arc_factor (front 1, side 0.6, rear 0.4) × (braced ? brace_mult : 1)`.

| Outcome | Rule | What you see |
|---|---|---|
| **Stopped** | I < S, and the defender is braced (Spearmen on Hold facing the charge; brace multiplies S by `brace_mult` = 3 against cavalry and beasts) | Charger front rank takes `brace_dmg` ×2.5 strike, is stunned 1.0 s; the charge ends at the edge |
| **Held** | I < S | Charge ends at the edge; normal duels start; the charger's first blow gets `lance_k` (×1.6) |
| **Break-in** | S ≤ I < 2S | The charger pushes in `floor(I / S)` ranks (max 2): those defenders are `DISPLACED` (knockback 8–14 px, stun 0.5 s); a breach opens (§2.8) |
| **Shatter** | I ≥ 2S | As Break-in, plus up to `fling_max` (6) soldiers are sent flying (2 s ragdoll arc), 3 ranks pushed, and the defender's formation drops to Loose for 4 s |

- Mass by class: Light cav 1.6, Heavy cav 3.0, War beast / Siege beast 4.0, Armour 5.0, Elite infantry 1.3, Heavy
  infantry 1.2, others 1.0. Stability: Shield 3.0, Spearmen 2.5 (× `brace_mult` when braced against cavalry and beasts), Heavy 2.0, Royal guard 2.5,
  Elite 1.8, Light inf 1.2, Archers/Skirmishers 0.8, Artillery/Support 0.6.
- **Feel hooks** (event `charge_impact {pos, outcome, n_flung}`): hit-stop 60–120 ms, camera shake by outcome, the
  push-in camera beat on the first big impact, a shield-thud layer, war cry at run-up.

### 2.8 Breaches, encirclement and the rest of formation integrity
Every rule is physical and checked by the battalion sim at 10 Hz.

| Condition | Detection | Effect |
|---|---|---|
| **Gap** | A run of empty front-rank slots after rank-closing (`close_ranks_t` 1.5 s: files slide inward, the formation narrows) | None by itself; drawn as a dark notch on the block |
| **Breach** | Gap ≥ `breach_files` (2) **and** an enemy soldier inside the footprint, or a Break-in | Enemy soldiers may enter: they become `LOOSE` inside and attack neighbours from the side (side arc). Event `breach` |
| **Collapse** | Front rank empty across ≥ 50% of the width, or battalion < `collapse_frac` (25%) of its starting soldiers while in contact | Formation becomes Loose; the enemy battalion's footprint may pass through. Event `line_collapsed` |
| **Flanked** | A contact edge on a side or rear arc | Side/rear multipliers on that edge; ranged soldiers in that battalion stop shooting and fight; the battalion must wheel to refuse the flank (turn rate) |
| **Encircled** | Contact on ≥ 3 arcs, or ≥ 50% of the perimeter in contact | All hits use the worst arc; the battalion cannot wheel or move. Event `encircled` |
| **Isolated** | No friendly battalion within `support_r` (90 px) edge to edge | Dynamic synergies off. Event `isolated` after 3 s |
| **Congested** | More than `congest_density` (14) friendly soldiers per 32 px nav cell over ≥ 2 cells, from ≥ 2 battalions | Speed ×0.6, attack rate ×0.8, area damage taken ×1.5. Event `congestion` |
| **Overextended** | More than `overext_r` (160 px) ahead of the friendly mean front and Isolated | Side/rear multipliers +0.2; dynamic synergies off. Event `overextended` |
| **Exposed** | A ranged, artillery or support battalion with no friendly melee footprint crossing the line to its nearest enemy battalion | Its slot spacing loosens, and it counts as Front for targeting. Event `exposed` when its screen dies |

### 2.9 Navigation and pathing
- **Cost grid:** 32 px cells (the 16 px blocked grid of `DeckMap`, downsampled). Costs: open 1, mud 3, forest 2 (+
  blocks cavalry formations except Column/Loose), river 6 except fords and bridges 1, own footprints 8, enemy
  footprints impassable except the battalion's own target.
- **Battalion paths:** Godot's `AStarGrid2D` (C++), one query per battalion, replanned on a staggered 1 Hz schedule and
  at once when its next cell becomes blocked. About 40 battalions → 40 queries/s at under 0.1 ms each.
- **Flow fields:** one per team toward the enemy commander and one per team toward the enemy's mean front, recomputed
  every 0.5 s, time-sliced (a BFS of at most 2,000 cells per frame). Used by `LOOSE` soldiers and as the fallback for
  battalions whose path query fails.
- **Flank routes** are waypoint lists from the order (§5), not search: out to the flank lane, forward past the enemy
  rear, then in. Today's `DeckField.route()` becomes the default flank route.

### 2.10 Fixed timestep and interpolation
- `DeckField._process` keeps an accumulator; the sim steps at `DT = 1/20 s` (`sim_hz` 20, as the
  perf report's fix A recommends; 30 if duels feel late in playtests), at most 4 steps per frame. If it falls
  behind it drops time (the battle slows) rather than spiralling.
- Every soldier keeps `prev_pos` and `prev_yaw`; the renderer draws `lerp(prev, pos, alpha)` with `alpha` = the
  accumulator fraction. Yaw is damped in the renderer (`TURN` 9/s today) toward the sim's facing, never snapped.
- Slow-mo (big kills, the finish) scales the accumulator input; hit-stop pauses it for 60–120 ms.
- The headless tests use the same `step(DT)`; outcomes are deterministic per seed.

### 2.11 Rendering: tiers, instancing and LOD
Today's `UnitRender3D` already draws 3D models as `MultiMeshInstance3D` with GPU vertex animation (VAT) and 3 mesh LODs
by screen height. v2 adds **tiers by role** on top of LOD by size:

| Tier | Who | Mesh | Animation | Update | Shadow |
|---|---|---|---|---|---|
| **Hero** | Front rank in `DUEL` or `CHARGE`, `DISPLACED`, Legends' bearers, the king, bosses | LOD by size (full near) | Per instance: clip, time and crossfade driven by duel and hit events | every frame | real (if lights on) |
| **Rank** | `SLOT`, `QUEUED`, `SHOOT` soldiers | One LOD lower than their size, never LOD0 | Battalion-shared clip and phase (march, idle, brace, volley), a per-soldier phase offset baked into the instance custom data | 15 Hz (alternate frames), interpolated in the shader | blob ring only |
| **Far** | Off screen or below `lod_px[1]` | LOD2 | Phase-only | 7.5 Hz | none |

- Animation clips needed per model: Idle, Walk, Run, Attack (2 variants), Block, Hit, Death, plus Brace and Volley for
  their classes. Block and Hit already exist for some kit units; the rest come in D3 (§15).
- Rear ranks get the formation's look for free: tidy, aligned, shared phase, so they read as a block.

### 2.12 Frame budget
Targets: **60 fps desktop, 30 fps mid-range phone in the web build** (a 2021 mid-range Android, WebGL 2, single-threaded
wasm). Budget per frame at 30 fps (33 ms), with at most 600 soldiers on Low and 900 on High.

| Subsystem | Phone (ms) | Desktop (ms) | Today (wave 72, desktop) |
|---|---|---|---|
| Soldier sim (amortised; one 20 Hz step) | 4.0 | 1.5 | 9–25 (`sim.step`) |
| Battalion sim + nav + log | 1.5 | 0.5 | – |
| Gather + transforms + upload | 4.0 | 1.5 | 5–14 (`units.write`) |
| Animation (hero tier) | 1.5 | 0.5 | 1–3 |
| FX, blood, stains, particles | 3.0 | 1.0 | 2–3 |
| HUD and overlays | 1.5 | 0.5 | 1 |
| Script total | **15.5** | **5.5** | 22–37 |
| Render CPU + GPU | 16 | 8 | – |

The profiling report (`combat_perf/report.md`) measured the web build at **66–75 ms per frame at waves 72–95**:
40–45 ms of combat GDScript plus about 30 ms of renderer CPU for 600–1100 draw calls. Phase 0 applies its ten fixes,
cheapest first:

| Fix | What | Expected gain |
|---|---|---|
| F | Ground viewport updates only on change (stains are already paint-once) | Hundreds of draw calls |
| D | No sun shadows for units (blob shadows exist); 2048 map for props | About 30% of GPU time |
| B | Corpses in a static per-model MultiMesh, no shadow, out of `collect` | 30–45% fewer live instances, 3–4 ms |
| A | Fixed 20 Hz sim with interpolation (§2.10) | Sim cost about ÷3 at 60 fps |
| C | Animation state in the shader, written only on change | Gather + write 13 → 5 ms |
| E | Impostors beyond LOD1; LOD0 only for the Hero tier | 35–40% of late-wave GPU |
| G | FX particles in packed arrays, one MultiMesh | 3 → under 0.5 ms |
| H | Dynamic resolution 0.67–0.75 over budget; one merged post pass; 19 particle systems → 6 | 30–45% of GPU fill |
| I | HUD counts from events at 5 Hz | 2–3.5 → 0.3 ms |
| J | Sim events in typed arrays; settled corpses skip the tick | 1–3 ms |

### 2.13 Reused vs replaced
| File | Kept | Replaced or removed |
|---|---|---|
| `scripts/action/sim.gd` (2,727 lines) | Packed soldier arrays, `damage()`, `_kill`, corpses, projectiles, telegraphs, the ability system (`abil_*`), boss ticks, the king (unit 0), `gen_melee`, `command()` for the retinue, events, the spatial grid (now rebuilt at 10 Hz for queries) | `_separation`, the `sep` term in `_move`, `_line_tick`, the line-mode parts of `_ally`/`_monster` (targeting, breaking ranks), `_facing_mult` (→ arcs), **all morale** (`morale` array, `F_ROUT`, `doc.rout`, `facing.rear_morale`, `db.act.morale.rout/recover/far`), variable `dt` stepping |
| `scripts/deck/deck_sim.gd` (old tile resolver) | Nothing | **Retired.** Its one test moves to a headless `BattleSim` scenario |
| `scripts/deck/deck_field.gd` (3,916 lines) | Terrain, props, camera, intro, HUD, blood, FX hookup, king abilities, retinue | `_build_sim` battalion layout (→ `battle_setup.gd`), the `_process` stepping (→ fixed step), plan overlays (→ `deploy_overlay.gd`), `plan_of`/`route` (→ orders) |
| `scripts/deck/tactics.gd` | The attack patterns (strike, cleave, lance, volley, snipe, barrage, mend) and their texts | The 5 movement patterns become the default *orders* per classification |
| `scripts/deck/formations.gd` | The enemy slot generator and its 14 templates | Also builds player battalion slots from §4 |
| New | – | `scripts/battle/battalion.gd`, `contact.gd`, `nav.gd`, `orders.gd`, `tactical_log.gd`, `battle_setup.gd`, `scripts/deck/deploy_overlay.gd`, `scripts/deck/recon.gd`, `data/deck/tactics.json` |

---

## 3. Recon and deployment

**In plain words:** before every battle you see the whole enemy army laid out, with plain warnings such as "Heavy
cavalry ×2 on your LEFT". You then set each of your battalions like a chess piece: where it stands, which way it
faces, how it is arranged, what it does when the battle starts, whom it goes for and how far it chases. Lines and
arcs on the field show what each choice means before you commit.

### 3.1 Recon (no fog of war; user decision)
**There is no fog of war.** While you plan, the whole enemy army stands on its side of the field in plain view, in 3D
and in the top-down planner: every unit (each soldier on his slot), the boss, their formation and their positions.
There is no paid scout. Recon is **free intel on what they will do**, written from their order of battle by
`scripts/deck/recon.gd` and shown in the Enemy panel as "What they will do":

| Card | When | Example |
|---|---|---|
| The boss (boss waves, first) | A lane or barrage boss | "Boss: he charges down the red lane (left) about 3 s in, then every 3-4 s: keep it clear or wall it off with shields." |
| Their plan (always) | Every wave | "Their plan: of 21 companies, 8 charge straight in, 2 stand off and shoot, 2 follow behind, 9 ride round a wing." |
| Riders on a wing | Riding or flanking companies on a wing | "Elite Cavalry ride round your LEFT wing: put spears on that end." (one card when both wings) |
| War beasts and machines | Elephants, tanks, giants, cannon... | "Asgard Giant ×2: shields and spears in front, don't let them break your line." |
| A shooting army | 40% or more of their men shoot | "10 of 23 companies shoot (51% of their men): close fast." |
| The commander's guard | Elite companies on foot | "The commander stands behind Samurai: send your strongest box at it." |
| A brawling front | 3 or more brawler companies in their front line | "6 brawler companies in their front line: spears in your front row." |
| Their supports | Their supports' buff of +12% or more | "Their supports give +16% ATK and HP: reach their rear." |

At most 5 cards (the boss card, their plan, then the threats in that order). Each names a counter. The thresholds
are in `tactics.json` → `recon` (`tools/build_tactics.py`). Smoke in battle still blocks sight (the physics work); that
is a battle effect, not fog over the plan. Troop abilities and enemy doctrines that say "hidden" (ambushes, reserves)
are shown in plain view too; recon says when they will move.

| Element | Content |
|---|---|
| Enemy battalions | 3D, standing in formation (`_build_preview_3d`), with a plate each: class icon, troop count |
| Tap a battalion | Inspector sheet: name, classification, troops, ATK, HP, range, speed, abilities, the army's tactic line |
| Recon cards | The table above |
| Terrain | Overlays for passable, slow, blocked, high ground, cover, crossings (§10) |
| Strength bar | Army Might vs Enemy Might, labelled "Strength, not a prediction" |

### 3.2 Deployment grid
- The grid stays (`DeckBoard`, `run.json board` 20 × 10, expandable). **A battalion covers several plots**, set by its
  formation and facing (§4: Line 3 × 1, Column 1 × 3, Square 2 × 2 …). Overlap is not allowed. Space is a real limit.
- **The king's plot** stays (`DeckBoard.king`).
- **Reserve row:** a strip behind the grid with `reserve_slots` (2, rising to 4) for battalions that enter only when
  called (§8, §11).

### 3.3 The battalion order card (mobile-first)
Tap a battalion → a bottom sheet in the War Table skin (portrait: bottom; landscape: right side). Five rows, each a
row of large icon buttons (48 px targets), only the options its classification allows (§4, §5):

| Row | Choices | Default |
|---|---|---|
| Facing | 8 directions; or drag the facing handle on the battalion; two-finger twist on touch | Toward the enemy |
| Formation | §4 (icons) | Class default |
| Order | §5 (icons); Protect asks for a friendly battalion (tap it); Flank asks Left/Right | Class default |
| Target | Nearest · Ranged · Cavalry · Weakest · Largest · Commander | Class default |
| Engagement | Hold line · Press · Free | Class default |

- **Drag** moves the battalion; the footprint snaps to plots and turns red where it cannot go.
- **Copy to class:** a long press on any row applies it to every battalion of the same classification.
- **Presets:** "Last battle" (default: keeps everything) and 3 saved layouts per run.
- Changing anything re-runs the tally preview and the overlays at once.

### 3.4 Overlays (drawn when a battalion is selected; faint for all when "Show all" is on)
| Overlay | Drawing | Source |
|---|---|---|
| Attack range | Ring (melee: a thin band on the footprint's front) | `rng` |
| Defensive coverage | Coloured wedges on the footprint: front arc solid, side hatched, rear red | §2.6 profile × formation |
| Intended path | Arrow along the A* path to the order's first goal; dashed past contact | §2.9, §5 |
| Enemy flank routes | Red dashed arrows from each enemy Flank/Charge battalion to its likely target (drawn from their actual orders: there is no fog) | §5 |
| Synergy links | Gold lines between battalions in a deployment synergy; blue dotted for dynamic ones that would be live at the start | §7 |
| Protected allies | Shield icon and line from a Protect/Bodyguard battalion to its charge; the commander's guard ring | §5 |
| Congestion warning | Orange cells where the deployment already exceeds the density limit | §2.8 |
| Interception zone | For Intercept / Countercharge / Hold: the radius it reacts within | §5 |

### 3.5 Battle HUD (Slim Tactical skin)
- Today's bar (king health, abilities, retinue 1–4, pause) unchanged.
- **Command buttons** (§11): 4 small glass buttons with charge pips.
- **Battalion plates** above each block: class icon and a thin strength bar; red edges for Flanked/Encircled, a gap
  notch for a breach. No numbers in the fight.
- **Event toasts** for named tactical events (§12), one line, at most one per 2 s.

---

## 4. Formations

**In plain words:** a formation is how a battalion arranges its soldiers. Each one is good at something and bad at
something; not every troop can use every formation.

### 4.1 The eight formations (all numbers live in `tactics.json` → `formations`)
| Formation | Shape (files : ranks) | Plots (facing up) | Speed | Turn °/s | Front / Side / Rear dmg taken | Stability | Impact | AoE taken | Special | Weakness |
|---|---|---|---|---|---|---|---|---|---|---|
| **Line** | 4 : 1 (3 ranks min) | 3 × 1 | ×1.0 | 40 | ×1.0 / ×1.3 / ×1.6 | ×1.0 | ×1.0 | ×1.0 | Widest frontage; most duels | Flanks |
| **Column** | 1 : 3 | 1 × 3 | ×1.25 | 120 | ×1.0 / ×1.3 / ×1.6 | ×0.8 | ×1.2 (infantry column charge) | ×1.2 | Fits passages and bridges; road march | Few duels at the front |
| **Square** | 1 : 1 hollow | 2 × 2 | ×0.4 | 0 (all-round) | ×1.0 all round | ×1.4 | ×0.5 | ×1.4 | **No side or rear arc**; braced vs cavalry on all faces | Slow; artillery feast |
| **Wedge** | triangle | 3 × 2 | ×1.1 | 60 | ×0.9 / ×1.4 / ×1.7 | ×1.0 | **×1.5** | ×1.1 | Drives a breach: after a Break-in it pushes one rank further | Sides |
| **Loose** | 4 : 2, spacing ×2 | 3 × 2 | ×1.15 | 90 | ×1.1 / ×1.2 / ×1.4 | ×0.5 | ×0.6 | **×0.5** | Halves area damage; skirmish moves | Cohesion: never braces, breaches at 1 file |
| **Shield wall** | 5 : 1 tight | 3 × 1 | ×0.6 | 25 | **×0.5** (±75° front) / ×1.3 / ×1.8 | ×1.5 | ×0.7 | ×1.0 | Ranged from the front ×0.4; frontal block +20% | Slow, weak rear |
| **Crescent** | arc, horns forward | 3 × 2 | ×0.9 | 35 | ×1.0 / ×1.2 / ×1.6 | ×0.9 | ×1.0 | ×1.0 | An enemy in contact with the centre is hit by the horns from its side arc | Centre thin: breach at 1 file when stretched (width > 6 files) |
| **Staggered** | 3 : 2 checker | 3 × 2 | ×1.0 | 60 | ×1.0 / ×1.2 / ×1.5 | ×0.8 | ×0.9 | ×0.8 | Two ranks of ranged fire at once; melee can retire through the gaps | Weaker front cohesion |

- Shapes are generated by `Formations` (the enemy templates already have `line`, `column`, `square`, `wedge`,
  `crescent`, `skirmish`, `checker`; Shield wall is `phalanx` with `wide` and tight spacing).
- **Deterioration:** casualties narrow the formation (rank-closing). Below `min_soldiers` (6 for Square, 4 for
  Wedge/Crescent, 3 otherwise) a formation falls back to Line, then Loose.
- **Changing formation in battle** happens only by commander command (§11) or automatically into Column for a
  passage; it takes `change_t` (2.5 s) during which the battalion counts as Loose.

### 4.2 Availability by classification (Y = allowed; **D** = default)
| Class | Line | Column | Square | Wedge | Loose | Shield wall | Crescent | Staggered |
|---|---|---|---|---|---|---|---|---|
| Light infantry | **D** | Y | – | Y | Y | – | Y | Y |
| Heavy infantry | **D** | Y | Y | Y | – | – | Y | – |
| Shield infantry | Y | Y | Y | – | – | **D** | Y | – |
| Spearmen | **D** | Y | Y | – | – | Y | Y | – |
| Archers | Y | Y | – | – | Y | – | – | **D** |
| Skirmishers | Y | Y | – | – | **D** | – | – | Y |
| Light cavalry | Y | Y | – | Y | **D** | – | Y | – |
| Heavy cavalry | Y | Y | – | **D** | – | – | – | – |
| Artillery | **D** (battery) | Y | – | – | Y | – | – | – |
| Engineers | **D** | Y | – | – | Y | – | – | – |
| Support | **D** | Y | – | – | Y | – | – | – |
| Royal guard | Y | Y | **D** | Y | – | Y | – | – |
| Elite infantry | **D** | Y | – | Y | Y | – | Y | – |
| Siege units | **D** | Y | – | – | Y | – | – | – |

Unlocks beyond this table come from rarity abilities, Manuals and Legends (e.g. Leonidas: Shield wall for Spearmen;
Hannibal: Crescent for all infantry; Napoleon: Column charge impact ×1.5).

---

## 5. Orders, targeting and engagement

**In plain words:** an order is what a battalion does when the battle starts. It is set before the battle and kept
for the whole fight unless the king spends a command charge to change one. Every order follows short, fixed rules so
you can predict it.

### 5.1 Shared rules
- **Goal → path → contact → resolve.** Each order picks a goal (a point or an enemy battalion), paths to it (§2.9), and
  on contact fights by its engagement setting.
- **Retargeting** happens only at fixed moments: on reaching a goal, when the target battalion dies, when a trigger in
  the order fires, or every `retarget_t` (4 s) when not in contact. Never mid-duel.
- **Disengaging** an engaged battalion (Skirmish falling back, a re-order) costs a **free hit**: every enemy duellist
  gets one unblocked blow at rear-arc damage as the soldiers turn (brief §4).
- **Targeting priority** picks among candidate enemy battalions within the order's reach: Nearest (default), Ranged,
  Cavalry, Weakest (lowest soldiers), Largest, Commander. Ties go to the nearest.
- **Engagement:** *Hold line* (leash `leash_hold` 40 px from the post or route; never pursues), *Press* (pursues its
  target battalion to destruction, then resumes the order; leash 200 px), *Free* (after contact ends, takes any target
  within 400 px; formation drops to Loose when it has no contact for 3 s).

### 5.2 The thirteen orders
| Order | Goal and movement | Trigger rules | Contact | Ends / then |
|---|---|---|---|---|
| **Advance** | March at formation speed toward the target battalion picked by priority | Retarget on death | Fight by engagement | Next target |
| **Hold** | Stay on the post; wheel to face the nearest threat within `hold_r` (reach + 60 px) only if it comes from a side | Spearmen and Shield infantry on Hold are **braced** | Fight what touches; never leave the leash | Stays all battle |
| **Flank left / Flank right** | Waypoints: out to the flank lane (`flank_lane` 2 plots beyond the enemy's outermost battalion), forward to the enemy rear rank + 40 px, then in toward the enemy rearmost battalion chosen by priority (default Ranged) | While riding, ignores enemies that do not block the path; if blocked for 2 s, fights the blocker | Hits the target's rear or side arc | Then Advance |
| **Protect (ally)** | Stand `protect_off` (30 px) in front of the chosen friendly battalion, toward the nearest enemy | Intercepts any enemy battalion whose path comes within `protect_r` (80 px) of the ward | Fights; returns to the ward when contact ends | Ward dead → Hold |
| **Bodyguard** | Follow the king at `bg_off` (40 px), on the side facing the nearest enemy | Intercepts anything within `bg_r` (100 px) of the king; always first to react | Fights; never pursues beyond 120 px from the king | Stays all battle |
| **Intercept** | Hold a post; watch enemy battalions moving fast (speed > 80) or flanking | When one enters `intercept_r` (220 px) of the post or of a friendly ranged battalion, move to cut its path (aim at its predicted position 1.5 s ahead) | Fight; a charger met head-on loses its charge if this battalion is Spearmen | Back to the post |
| **Skirmish** | Advance until the target is at `0.85 × rng`, then shoot | When an enemy battalion closes to `0.5 × rng`, step back `kite_step` (60 px) facing it, at most 3 times; then fight | Ranged; melee only if caught | Target dead → next |
| **Charge** | Wait until `charge_delay` (1 s), then run at the target battalion at charge speed | Re-aims only before the run-up primes | Impact resolution (§2.7) | After contact: Advance (Press) |
| **Reserve** | Stay at the post, out of the fight | Releases when: a friendly battalion within `reserve_r` (160 px) is breached or collapses, **or** an enemy battalion crosses `reserve_line` (the friendly front line + 40 px), **or** the king's Call Reserves (§11) | – | On release: Countercharge toward the trigger |
| **Hunt ranged** | Path to the nearest enemy Archer/Skirmisher/Artillery/Support battalion, preferring routes round the flank | Ignores melee unless blocked 2 s | Rear and side arcs | Next ranged target, else Advance |
| **Focus commander** | Path to the enemy commander (the boss on boss waves), round the flank on the side with fewer enemy footprints | Ignores everything that does not block | Fights the commander's guard if they intercept | Commander dead → Advance |
| **Countercharge** | Hold behind the friendly line | When an enemy battalion in Charge or Advance comes within `cc_r` (140 px) of a friendly battalion, charge it **in the flank** (aim at its side point) | Impact with ×1.25 bonus if it hits a side arc | Back to the post when the target dies |

### 5.3 Availability by classification (Y = allowed; **D** = default)
| Class | Adv | Hold | Flank L/R | Protect | Bodyguard | Intercept | Skirmish | Charge | Reserve | Hunt ranged | Focus cmdr | Countercharge |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Light infantry | **D** | Y | Y | Y | Y | Y | – | Y | Y | Y | – | Y |
| Heavy infantry | **D** | Y | – | Y | Y | – | – | Y | Y | – | – | – |
| Shield infantry | Y | **D** | – | Y | Y | Y | – | – | Y | – | – | – |
| Spearmen | Y | **D** | – | Y | Y | Y | – | – | Y | – | – | – |
| Archers | Y | Y | – | – | – | – | **D** | – | Y | – | – | – |
| Skirmishers | Y | Y | Y | – | – | – | **D** | – | Y | Y | – | – |
| Light cavalry | Y | Y | **D** | Y | – | Y | Y | Y | Y | Y | Y | Y |
| Heavy cavalry | Y | Y | Y | – | Y | – | – | **D** | Y | – | Y | Y |
| Artillery | – | **D** | – | – | – | – | Y | – | – | – | – | – |
| Engineers | Y | **D** | – | Y | – | – | – | – | Y | – | – | – |
| Support | Y | Y | – | **D** | Y | – | – | – | Y | – | – | – |
| Royal guard | Y | Y | – | Y | **D** | Y | – | Y | Y | – | – | Y |
| Elite infantry | **D** | Y | Y | Y | Y | Y | – | Y | Y | Y | Y | Y |
| Siege units | **D** | Y | – | – | – | – | – | Y | Y | – | – | – |

Default targeting by class: Light cavalry and Skirmishers → Ranged; Heavy cavalry → Largest; Artillery → Largest
(densest); Archers → Nearest; Elite → Weakest; everyone else → Nearest. Default engagement: Hold line for Shield,
Spearmen, Archers, Artillery, Engineers, Support, Royal guard; Press for the rest.

The enemy uses the same orders (§9).


---

## 6. Troop classifications and the era roster

**In plain words:** your army now comes from your own time. The campaign has **10 ages** (the 9 historical ones plus
a new Age of Myth after the Age of Legends). Each age has **15 troops** of its own, drawn from the
regions that fought in it (the Classical age has Greek, Roman, Persian, Carthaginian, Gallic and Han troops), with
2–3 variants of the core classes. Later ages are stronger. Old troops stay
useful but fall behind; you can **retrain** a battalion into the next age's version for gold and keep everything it has
earned. Rarer troops are not just bigger: they have abilities that change how they fight. And beating **any** army,
not only a boss, gives you that army's own pack of its troops (§6.9).

### 6.1 How the numbers work (read this first)
| Stat | Meaning |
|---|---|
| **n** | Troops per card. On the field each soldier stands for `per` troops (army-wide, so a huge army still draws at most 600–900 soldiers); HP and ATK are per troop |
| **HP** | Health per troop |
| **ATK** and **Every** | Damage per blow, and seconds between blows |
| **Range** | In plots (1 plot = one deployment square, 24 px). Melee is 1; spears 2 (the second rank fights too) |
| **Speed** | Plots per second on open ground |
| **Armour F/S/R** | Damage *taken* from the front, side and rear. ×0.5 front means a frontal blow does half |
| **Block** | Chance to block a blow completely: the class value from the front, half from the side, none from the rear |

**One blow:** `damage = ATK × armour multiplier of the side it lands on × (modifiers)`, unless it is blocked.
Modifiers are small and named: synergies (+10% to +40%), anti-armour ×3, the king's aura (+25%), formation (§4).
The tally's multipliers are capped at ×2 per stat (§7).

**Facing and flanking.** Every battalion faces one way. A hit from the side uses the S multiplier and half the block,
from behind the R multiplier and no block. A battalion hit in the side also stops shooting and must wheel round.

**Charges** (§2.7). A charging battalion's impact is `mass × speed factor × formation`. It meets the defender's
stability on the side it hits. Spearmen on Hold facing the charge triple their stability. Lower impact: the charge is
stopped (and braced spears strike the chargers ×2.5). Higher: the chargers break in, knock soldiers back, and twice as
high sends them flying and opens a breach.

**Range.** Shooters fire over one friendly battalion (Toxotai over two). Artillery has a minimum range and hits an area.
Arrows from the front hit shields: a Shield wall takes ×0.4 from the front.

### 6.2 A worked example
**Companion Cavalry (Age II, Rare, 4 troops) charge 14 Hoplites (Age II, Common) twice: once into their braced front,
once into their side.**

| | Into the braced front | Into the side |
|---|---|---|
| Impact | mass 3 × speed 1.5 (charging at 150 vs 100) × Wedge 1.5 = **6.75** | the same **6.75** |
| Hoplite stability | Spearmen 2.5 × Line 1.0 × front 1.0 × brace 3 = **7.5** | 2.5 × 1.0 × side 0.6, no brace = **1.5** |
| Outcome | 6.75 < 7.5 and braced: **Stopped** | 6.75 ≥ 2 × 1.5: **Shatter** |
| What happens | The 4 riders hit a wall of spears and are stunned 1 s. Four hoplites in contact strike ×2.5: 3.4 × 2.5 = 8.6 each, 34 in all, against riders of 36 HP: one rider dies at once. Then normal duels, two hoplite ranks fighting (Doru) | Up to 6 hoplites are flung, 3 ranks pushed back, the block drops to Loose for 4 s and a breach opens. Each rider's first blow: 8.9 × lance 2.0 × side 1.3 = 23, against hoplites of 13 HP: four dead in the first second |
| After 10 s (headless estimate) | Cavalry 1–2 of 4 left; hoplites lose 1–2 | Hoplites lose 8–10 of 14; cavalry intact |

Same troops, same numbers; facing and position decide the fight.

### 6.3 The power curve by age
Each age multiplies every troop's HP and ATK by **1.14** (so fighting power, HP × damage, by about 1.3 per age). Base
rarity adds a little (Uncommon ×1.06, Rare ×1.12, Epic ×1.2, Legendary ×1.3 per stat); a card *rolled* above its base
rarity still gets ×1.2 per step (unchanged). Might is `n × HP × ATK ÷ Every ÷ 10` for one card.

| Age | Stages | Stat ×  | Power × | Median card Might | Typical common line troop (HP / ATK) |
|---|---|---|---|---|---|
| I Ancient Legends | 1–11 | 1.00 | 1.0 | 42 | Bronze Spear Band 11 / 3.0 |
| II Classical Empires | 12–22 | 1.14 | 1.3 | 55 | Hoplite 13 / 3.4 |
| III The Age of Legends | 23–31 | 1.30 | 1.7 | 71 | Fyrd Spearmen 14 / 3.9 |
| IV The Age of Myth | 32–41 | 1.48 | 2.2 | 79 | Rune Warden 21 / 3.7 |
| V Medieval Warfare | 42–51 | 1.69 | 2.9 | 135 | Men-at-Arms 27 / 6.8 |
| VI Exploration and Gunpowder | 52–61 | 1.93 | 3.7 | 148 | Tercio Pikeman 21 / 5.8 |
| VII Revolution and Empire | 62–71 | 2.19 | 4.8 | 162 | Grenadier 35 / 8.8 |
| VIII The World Wars | 72–81 | 2.50 | 6.3 | 211 | Rifle Squad 25 / 7.5 |
| IX Cold War and Modern | 82–90 | 2.85 | 8.1 | 325 | Mechanised Infantry 46 / 11.4 |
| X The Far Future | 91–100 | 3.25 | 10.6 | 444 | Shield Automata 46 / 8.1 |

Numbers matter, but no more than position: a Stopped charge or a Shatter (§6.2) swings a fight by more than one age.
The enemy keeps the troop doc's per-stage normaliser, now targeting these curves.

### 6.4 The 14 classifications
| Class | Purpose | Strengths | Weaknesses | Counter it with |
|---|---|---|---|---|
| Light infantry | Flexible, fast foot | Speed, many orders, flanks | Low armour, breaks under charges | Heavy infantry, cavalry |
| Heavy infantry | Sustained front line | Armour, stability | Slow, few orders | Artillery, flanking |
| Shield infantry | Obstruction, frontal protection | ×0.5 front, block 40%, Shield wall | Sides and rear, slow | Flankers, artillery arcing fire |
| Spearmen | Anti-cavalry, formation control | Brace ×3, reach 2 | Weak vs heavy infantry and shooters | Shooters, heavy infantry |
| Archers | Sustained ranged | Range 6–10, concentrated fire | Fragile, need a screen | Light cavalry, skirmishers |
| Skirmishers | Mobile harassment | Loose (×0.5 area), kiting | Low damage, no line | Cavalry, archers |
| Light cavalry | Flanks and hunting | Speed 4.7, flank orders | Braced spears, archers in Square | Spearmen, Intercept |
| Heavy cavalry | Charges, disruption | Mass, lance, Shatter | Braced spears, anti-armour | Spearmen, anti-tank |
| Artillery | Long range and area | Range 12–22, area | Minimum range, fragile crews | Light cavalry, Hunt ranged |
| Engineers | Obstacles and cover | Walls, wire, abatis | Weak in melee | Artillery, siege |
| Support | Healing and boosts | Heals, auras, shields | No fighting power | Anything that reaches it |
| Royal guard | Commander protection | Armour, Square, Bodyguard | Few, costly | Ignore it: hit elsewhere |
| Elite infantry | High-value specialists | Abilities, breach running | Few soldiers | Concentrated fire |
| Siege units | Structures and shattering | ×3–×4 vs structures, mass 4+ | Slow, single targets | Anti-armour, swarms |

### 6.5 The new campaign timeline (10 ages, 100 stages)
The Age of Myth goes **after III The Age of Legends**: Camelot and the Round Table lead into myth, and the Medieval
age that follows starts back on solid history. To keep exactly 100 stages, 10 historical armies leave the campaign:
the ones a typical player is **least likely to recognise**, spread so no age loses more than two. None is a boss stage.

| Old stage | Army | Why it goes | Where it goes |
|---|---|---|---|
| 9 | Kingdom of Kush | Little known outside specialists; a second ranged-screen army in Age I | Endless rotation and Town raids |
| 17 | Seleucid Empire | A successor state few players can place; repeats the Macedonian phalanx (14) | Endless, raids |
| 26 | Sasanian Frontier | Generic "frontier" name; repeats the horse-archer problem of 4 and 6 | Endless, raids |
| 28 | Goguryeo Kingdom | Obscure to most players; a generic tercio | Endless, raids |
| 46 | Hussite Army | Niche; its wagon fort lives on as the player's Hussite War Wagon | Endless, raids |
| 54 | Joseon Korea | Less known than the Japanese clans around it; tercio duplicate | Endless, raids |
| 67 | Union Army | Generic name; the plain half of the Union pair (68 Union High Command keeps Lincoln and the Union story) | Endless, raids |
| 71 | Interwar Armoured Corps | Generic; duplicates the armour stages 72 and 77 | Endless, raids |
| 82 | North Korean Armoured Corps | Bland unit-type name; the middle of three Korea stages (81 Korean Border Forces and 83 Kim Il-sung stay) | Endless, raids |
| 87 | Vietnamese Jungle Army | Generic; the middle of three Vietnam stages (86 Viet Minh Forces and 88 Ho Chi Minh stay) | Endless, raids |
| 92 → **Void Marine Chapter** | Autonomous Republic | The least recognisable Far Future name | Replaced in place by the Space Marine enemy army |

Nothing is deleted: the cut armies keep their art, models, packs and Binder pages, and fight on in Endless and as
Town raiders.

| Age | New stages | Old stages |
|---|---|---|
| I Ancient Legends | 1–11 | 1–8, 10–12 |
| II Classical Empires | 12–22 | 13–16, 18–24 |
| III The Age of Legends | 23–31 | 25, 27, 29–35 |
| **IV The Age of Myth** | **32–41** | new |
| V Medieval Warfare | 42–51 | 36–45 |
| VI Exploration and Gunpowder | 52–61 | 47–53, 55–57 |
| VII Revolution and Empire | 62–71 | 58–66, 68 |
| VIII The World Wars | 72–81 | 69, 70, 72–79 |
| IX Cold War and Modern | 82–90 | 80, 81, 83–86, 88–90 |
| X The Far Future | 91–100 | 91–100 (92 replaced) |

`AGE_END` becomes `[11, 22, 31, 41, 51, 61, 71, 81, 90, 100]`.

**The Age of Myth's ten enemy armies** (each needs a `roster.csv` row, a 3D faction file, a formation, a battlefield,
abilities, a leader portrait and a globe territory; §15 phase E):

| Stage | Army | Formation | Arena | Problem | Units (5–6) | Boss |
|---|---|---|---|---|---|---|
| 32 | Beast Horde | horde | wild forest edge | War packs probe for isolated battalions and flank | Dire Wolves, Boar Riders, Hunting Cats, Beast Handlers, Cave Bears, Shaman Drummers | – |
| 33 | Wyvern Riders | swarm | crag aerie | Fliers ignore the front line and dive on your archers | Wyvern Riders, Crag Spearmen, Harpoon Crossbows, Aerie Horns, Wyvern Matriarch, Nest Guard | – |
| 34 | The Fae Court | checker | moonlit glade | Glamoured battalions are invisible until 6 plots away | Thorn Knights, Briar Pikes, Glimmer Archers, Pipers, Stag Riders, Will-o'-Wisps | The Thorn Queen |
| 35 | Elemental Host | line | volcanic rift | Elementals reform beside their binding obelisks until the obelisks fall | Stone Elementals, Fire Sprites, Wind Wisps, Binding Obelisks, Magma Giant, Water Elementals | – |
| 36 | Wizard Conclave | phalanx | arcane tower | Battle mages bombard from behind barriers and blink away from melee | Warded Spearmen, Battle Mages, Apprentices, Rune Wardens, Arcane Golem, Familiars | Archmage Morvane |
| 37 | Orc Warhost | mob | war camp | A huge dense mob on war drums: congestion and area fire cut both ways | Orc Grunts, Goblin Spears, Goblin Archers, War Drummers, Troll Brutes, Wolf Riders | – |
| 38 | Giants of the Peaks | wedge | mountain pass | A few huge giants shatter shield walls; spears and loose order survive | Hill Giants, Boulder Slingers, Mountain Trolls, Rune Chanters, Frost Giant Chieftain, Goat Riders | Hrungnir, the Jotun King |
| 39 | Necromancer Legion (enemy only) | line | barrow field | Your fallen rise for the enemy unless you hold the field | Skeleton Warriors, Ghouls, Bone Archers, Necromancers, Death Knights, Wraiths | – |
| 40 | Dragon Brood | swarm | scorched caldera | Drakes burn your densest blocks from the air | Drakes, Kobold Spearmen, Fire Drakes, Dragon Cultists, Wyrmlings, Dragon Priests | Ashfang the Elder Dragon |
| 41 | The Sorcerer King | square | obsidian citadel | A living wall; the king teleports reserves into any breach | Obsidian Guard, Spell-Pikes, Hex Archers, Warlocks, Chimera, Shadow Knights | The Sorcerer King Malakar |

**Stage 92 becomes the Void Marine Chapter** (Far Future; column; orbital landing zone): "Drop pods deep-strike elite
squads behind your line". Units: Void Marines, Assault Marines (jump packs), Heavy Gunners, Apothecaries, a
Dreadnought, a Chaplain. They reuse the existing Space Marine player models as enemy models (phase E).

### 6.6 The roster: 150 troops in 10 ages
Columns: n troops per card; HP and ATK per troop; Every = seconds between blows; Range in plots; Speed in plots/s;
Armour = damage taken front / side / rear. Formations and orders are the class's (§4.2, §5.3; default first, marked *)
unless the ability adds one. Every age has 5 Commons, 4 Uncommons, 3 Rares, 2 Epics and 1 Legendary. Synergies say **Deployment** (set by starting positions, kept all battle) or **Dynamic**
(live only while true on the field).

| Class | Formations (* default) | Orders (* default) |
|---|---|---|
| Light infantry | Line*, Column, Wedge, Loose, Crescent, Staggered | Advance*, Hold, Flank, Protect, Bodyguard, Intercept, Charge, Reserve, Hunt ranged, Countercharge |
| Heavy infantry | Line*, Column, Square, Wedge, Crescent | Advance*, Hold, Protect, Bodyguard, Charge, Reserve |
| Shield infantry | Shield wall*, Line, Column, Square, Crescent | Hold*, Advance, Protect, Bodyguard, Intercept, Reserve |
| Spearmen | Line*, Column, Square, Shield wall, Crescent | Hold*, Advance, Protect, Bodyguard, Intercept, Reserve |
| Archers | Staggered*, Line, Column, Loose | Skirmish*, Advance, Hold, Reserve |
| Skirmishers | Loose*, Line, Column, Staggered | Skirmish*, Advance, Hold, Flank, Reserve, Hunt ranged |
| Light cavalry | Loose*, Line, Column, Wedge, Crescent | Flank*, Advance, Hold, Protect, Intercept, Skirmish, Charge, Reserve, Hunt ranged, Focus commander, Countercharge |
| Heavy cavalry | Wedge*, Line, Column | Charge*, Advance, Hold, Flank, Bodyguard, Reserve, Focus commander, Countercharge |
| Artillery | Line*, Column, Loose | Hold*, Skirmish |
| Engineers | Line*, Column, Loose | Hold*, Advance, Protect, Reserve |
| Support | Line*, Column, Loose | Protect*, Advance, Hold, Bodyguard, Reserve |
| Royal guard | Square*, Line, Column, Wedge, Shield wall | Bodyguard*, Advance, Hold, Protect, Intercept, Charge, Reserve, Countercharge |
| Elite infantry | Line*, Column, Wedge, Loose, Crescent | Advance*, Hold, Flank, Protect, Bodyguard, Intercept, Charge, Reserve, Hunt ranged, Focus commander, Countercharge |
| Siege units | Line*, Column, Loose | Advance*, Hold, Charge, Reserve |

#### Age I: Ancient Legends (stages 1–11)

| Troop | Class | Rar | n | HP | ATK | Every | Range | Speed | Armour F/S/R | Ability (in battle) | Synergy | Upgrades from → to | Look |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Club Band** `club_band` | Light infantry | C | 14 | 10 | 3.0 | 0.9s | 1 | 2.9 | ×1 / ×1.2 / ×1.4 | Rush: for the first 3 s after contact it attacks 30% faster. | Dynamic: Pack: +10% ATK for each other friendly light infantry or skirmisher battalion within 2 plots (max +30%). | – → Gallic Warband | Hide-clad clubmen with stone-headed clubs and bone necklaces |
| **Bronze Spear Band** `spear_band` | Spearmen | C | 14 | 11 | 3.0 | 1.1s | 2 | 2.5 | ×0.8 / ×1.3 / ×1.6 | Brace: on Hold, a cavalry or beast charge into its front is Stopped and the chargers' front rank takes a ×2.5 strike. | Deployment: Pike Formation: side by side with another Spearmen battalion, both brace at ×3. | – → Hoplite or Han Ji Halberdier | Bronze-tipped spears, wicker shields, linen kilts |
| **Slingers** `slingers` | Skirmishers | C | 8 | 8 | 3.0 | 1.2s | 6 | 3.1 | ×1.1 / ×1.2 / ×1.4 | Stone rain: its shots ignore half of a Shield wall's frontal ranged protection. | Dynamic: Screened: +25% ATK while a friendly melee battalion stands between it and its target. | – → Peltast | Barefoot slingers with stone pouches and leather slings |
| **Bronze Shield-Bearers** `shield_bearers` | Shield infantry | U | 12 | 15 | 2.7 | 1s | 1 | 2.3 | ×0.5 / ×1.2 / ×1.6 | Interlock: next to another Shield battalion its front arc widens to ±90°, so the seam between them has no weak corner. | Deployment: Shield Wall: +10% HP for each adjacent Shield battalion (max +20%). | – → Legionary | Tall ox-hide tower shields, crested bronze helmets |
| **Composite Bowmen** `composite_bowmen` | Archers | U | 10 | 8 | 3.2 | 1.4s | 8 | 2.5 | ×1 / ×1.3 / ×1.6 | Massed volley: every 3rd volley the whole battalion looses together at one battalion for +50% damage. | Dynamic: Protected Archers: with a friendly melee battalion within 2 plots in front, it takes ×0.5 ranged damage. | – → Qin Crossbowman or Cretan Archers | Egyptian archers with recurved bows and striped headcloths |
| **Temple Drummers** `temple_drummers` | Support | U | 4 | 10 | 1.1 | 1.2s | 1 | 2.5 | ×1.2 / ×1.4 / ×1.8 | War beat: friendly battalions within 3 plots attack 15% faster. | Deployment: In Support: directly behind a battalion, that battalion's rear ranks step up in half the time. | – → Roman Medicus | Shaven priests beating goatskin drums |
| **War Chariot** `war_chariot` | Heavy cavalry | R | 3 | 31 | 7.8 | 1.3s | 1 | 4.3 | ×0.7 / ×1.1 / ×1.4 | Drive-by: on Flank it does not stop at contact; it runs along the enemy's side, each chariot striking up to 6 soldiers, then wheels for another pass (3 passes). | Dynamic: Hammer and Anvil: +40% damage to a battalion already fighting your infantry. | – → Companion Cavalry or Parthian Cataphract | Two-horse chariot, driver and archer, bronze fittings |
| **Spartiate Hoplites** `spartiate` | Elite infantry | E | 6 | 22 | 7.2 | 0.9s | 2 | 2.8 | ×0.8 / ×1.1 / ×1.4 | Othismos: every 6 s in contact it shoves: 3 enemy front-rank soldiers are knocked back a step and their rear ranks must step up again. | Deployment: Phalanx: next to a Spearmen or Shield battalion, both block 10% more from the front. | – → Sacred Band of Carthage | Red cloaks, Corinthian helmets, lambda shields |
| **Khopesh Warriors** `khopesh_warriors` | Light infantry | C | 12 | 10 | 3.0 | 0.9s | 1 | 2.9 | ×1 / ×1.2 / ×1.4 | Hook: each hit strips 20% of the target's block for 4 s, so the next blow lands. | Dynamic: Hammer and Anvil: +20% against a battalion already in contact with your spears or shields. | – → Gallic Warband | Egyptian infantry with sickle-swords, linen kilts and wicker shields |
| **Assyrian Archer Pair** `assyrian_archers` | Archers | C | 10 | 8 | 3.0 | 1.4s | 7 | 2.5 | ×1 / ×1.3 / ×1.6 | Pavise pair: each archer has a shield-bearer, so it takes ×0.6 ranged damage from the front while it shoots. | Deployment: Protected Archers. | – → Qin Crossbowman or Cretan Archers | Bearded archer with a tall reed shield held by a spearman |
| **Battering Ram** `siege_ram` | Siege units | U | 1 | 95 | 8.9 | 2s | 1 | 1.2 | ×0.8 / ×1 / ×1.3 | Ram: ×5 damage to walls and gates; its covered shed takes ×0.3 ranged damage. | Deployment: Siege Escort. | – → War Elephant | Wheeled wooden shed with a bronze-headed ram |
| **Chariot Archers** `chariot_archers` | Light cavalry | R | 4 | 16 | 4.5 | 1s | 7 | 4.5 | ×1 / ×1.2 / ×1.5 | Shoot and wheel: shoots on the move and turns away when an enemy closes to 2 plots. | Dynamic: Crossfire. | – → Numidian Javelin Rider | Light two-horse Egyptian chariot with a driver and an archer |
| **Persian Immortals** `immortals` | Royal guard | R | 6 | 25 | 5.6 | 1s | 5 | 2.7 | ×0.6 / ×0.8 / ×1.1 | Ten thousand: once a battle, when it falls below half, 20% of its starting soldiers rejoin from the rear over 8 s. | Dynamic: Royal Guard. | – → Praetorian Guard | Scale coats, wicker shields, spears and bows, embroidered robes |
| **Myrmidons** `myrmidons` | Elite infantry | E | 6 | 22 | 7.2 | 0.9s | 1 | 2.8 | ×0.8 / ×1.1 / ×1.4 | Wrath: every duel it wins heals that soldier 10%; +15% ATK while the king is within 4 plots. | Dynamic: Duellist: +20% ATK while not flanked. | – → Sacred Band of Carthage | Bronze-masked warriors with ant-crest helmets and long spears |
| **Pharaoh's Golden Chariots** `golden_chariots` | Heavy cavalry | L | 3 | 40 | 9.1 | 1.3s | 1 | 4.6 | ×0.7 / ×1.1 / ×1.4 | Glittering charge: its first charge Shatters any battalion that is not braced, and every pass it runs along a flank strikes 8 soldiers. | Dynamic: Hammer and Anvil. | – → Companion Cavalry or Parthian Cataphract | Gilded chariots with plumed horses and the royal blue crown |

#### Age II: Classical Empires (stages 12–22)

| Troop | Class | Rar | n | HP | ATK | Every | Range | Speed | Armour F/S/R | Ability (in battle) | Synergy | Upgrades from → to | Look |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Hoplite** `hoplite` | Spearmen | C | 14 | 13 | 3.4 | 1.1s | 2 | 2.5 | ×0.8 / ×1.3 / ×1.6 | Doru: its second rank also fights over the first rank's shoulders (two ranks duel at once). | Deployment: Pike Formation (as Bronze Spear Band). | Bronze Spear Band → Fyrd Spearmen | Bronze cuirass, round hoplon, long doru |
| **Legionary** `legionary` | Shield infantry | C | 12 | 16 | 2.8 | 1s | 1 | 2.3 | ×0.5 / ×1.2 / ×1.6 | Pila: just before contact each soldier throws one pilum (range 3, ×2 ATK) and the target's block is halved for 5 s. Testudo: in Shield wall, arrows from any side do ×0.4. | Deployment: Shield Wall (as Bronze Shield-Bearers). | Bronze Shield-Bearers → Shieldmaiden | Lorica segmentata, curved red scutum, gladius |
| **Peltast** `peltast` | Skirmishers | C | 8 | 9 | 3.4 | 1.2s | 4 | 3.1 | ×1.1 / ×1.2 / ×1.4 | Javelins: three throws per soldier, then it fights as light infantry. | Dynamic: Crossfire: +30% when another of your ranged battalions hits the same target from 60° or more apart. | Slingers → Francisca Throwers | Thracian cap, crescent shield, bundle of javelins |
| **Qin Crossbowman** `qin_crossbow` | Archers | U | 10 | 10 | 4.2 | 1.4s | 8 | 2.5 | ×1 / ×1.3 / ×1.6 | Rank volley: in Staggered the ranks fire in turn, so the battalion shoots 40% more often; bolts pass through one soldier. | Dynamic: Concentrated Fire: +10% per other ranged battalion on the same target (max +30%). | Composite Bowmen / Assyrian Archer Pair → Byzantine Toxotai or Tang Crossbowmen | Kneeling crossbowman in lamellar with a topknot |
| **Numidian Javelin Rider** `numidian_rider` | Light cavalry | U | 6 | 17 | 4.8 | 1s | 4 | 4.7 | ×1 / ×1.2 / ×1.5 | Kite: shoots javelins on horseback and turns away whenever an enemy closes to 2 plots; never melees unless trapped. | Dynamic: Lure: an enemy battalion that chases it 6+ plots counts as Overextended for 5 s. | Chariot Archers → Sasanian Horse Archer | Bareback rider, small round shield, javelins |
| **Companion Cavalry** `companion` | Heavy cavalry | R | 4 | 36 | 8.9 | 1.3s | 1 | 4.2 | ×0.7 / ×1.1 / ×1.4 | Wedge charge: its first blow after a charge hits ×2.0 (not ×1.6); after a Break-in it pushes one rank further. | Dynamic: Hammer and Anvil (as War Chariot). | War Chariot / Pharaoh's Golden Chariots → Knight of the Round Table or Frankish Scara | Boeotian helmet, xyston lance, leopard saddlecloth |
| **Scorpion Ballista** `scorpion` | Artillery | R | 2 | 23 | 14.3 | 3s | 12 | 1.4 | ×1.2 / ×1.4 / ×1.8 | Pierce: each bolt hits up to 3 soldiers in a line; no splash. | Deployment: Siege Escort: with an infantry battalion adjacent in front, its crews take ×0.5 melee damage. | – → Greek Fire Siphon | Torsion bolt-thrower on a tripod with a two-man crew |
| **War Elephant** `war_elephant` | Siege units | E | 1 | 123 | 19.2 | 2s | 1 | 1.8 | ×0.8 / ×1 / ×1.3 | Trample: charges with mass 4 (shatters most lines); every blow knocks 2 soldiers back. ×3 damage to walls and gates. | Dynamic: Spearhead: your infantry directly behind it enter the breaches it opens at once. | Battering Ram → Trebuchet | Armoured elephant with a howdah of two javelin men |
| **Gallic Warband** `gallic_warband` | Light infantry | C | 14 | 11 | 3.4 | 0.9s | 1 | 2.9 | ×1 / ×1.2 / ×1.4 | Furor: its first 4 s of contact hit +40%, then −10% until the fight ends. | Dynamic: Pack: +10% ATK per other light infantry battalion within 2 plots (max +30%). | Club Band / Khopesh Warriors → Viking Raiders | Long-haired warriors with oval shields and long iron swords |
| **Cretan Archers** `cretan_archers` | Archers | C | 10 | 9 | 3.4 | 1.4s | 9 | 2.5 | ×1 / ×1.3 / ×1.6 | Long shot: +1 range band, and its arrows ignore a Loose formation's area protection. | Dynamic: Concentrated Fire. | Composite Bowmen / Assyrian Archer Pair → Byzantine Toxotai or Tang Crossbowmen | Greek mercenary archers with small bronze bucklers |
| **Han Ji Halberdier** `han_halberdier` | Spearmen | U | 14 | 13 | 3.6 | 1.1s | 2 | 2.5 | ×0.8 / ×1.3 / ×1.6 | Hook and thrust: braced like spears, and a hit on a cavalry soldier pulls him down (stun 1 s). | Deployment: Pike Formation. | Bronze Spear Band → Fyrd Spearmen | Lacquered armour, ji halberd with a crescent blade |
| **Roman Medicus** `roman_medicus` | Support | U | 4 | 11 | 1.2 | 1.2s | 1 | 2.5 | ×1.2 / ×1.4 / ×1.8 | Field dressing: every 2 s heals the most hurt soldier within 2 plots by 20%; +10% post-battle recovery. | Deployment: In Support. | Temple Drummers → Abbey Monks | Tunic and leather satchel with bronze instruments |
| **Sacred Band of Carthage** `sacred_band` | Elite infantry | R | 6 | 23 | 7.7 | 0.9s | 1 | 2.8 | ×0.8 / ×1.1 / ×1.4 | Oath-bound: pairs of soldiers fight together; while both live each deals +25%. | Dynamic: Layered Defence. | Spartiate Hoplites / Myrmidons → Berserker or The Twelve Peers | Carthaginian nobles in white linen and gilded bronze |
| **Parthian Cataphract** `cataphract` | Heavy cavalry | E | 4 | 38 | 9.6 | 1.3s | 1 | 3.8 | ×0.7 / ×1.1 / ×1.4 | Iron horse: horse and rider armoured; frontal and side hits ×0.6; charge mass 3.4. | Dynamic: Hammer and Anvil. | War Chariot / Pharaoh's Golden Chariots → Knight of the Round Table or Frankish Scara | Rider and horse covered in scale, long kontos lance |
| **Praetorian Guard** `praetorian` | Royal guard | L | 6 | 33 | 7.4 | 1s | 3 | 2.7 | ×0.6 / ×0.8 / ×1.1 | Caesar's shield: in Shield wall on Bodyguard nothing reaches the king through its front; its pila volley halves the block of every soldier it hits. | Dynamic: Royal Guard. | Persian Immortals → Huscarl or Varangian Guard | Scorpion-badged scuta, crested helmets, purple cloaks |

#### Age III: The Age of Legends (stages 23–31)

| Troop | Class | Rar | n | HP | ATK | Every | Range | Speed | Armour F/S/R | Ability (in battle) | Synergy | Upgrades from → to | Look |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Fyrd Spearmen** `fyrd_spear` | Spearmen | C | 14 | 14 | 3.9 | 1.1s | 2 | 2.5 | ×0.8 / ×1.3 / ×1.6 | Hold the hill: on Hold on high ground it braces at ×3. | Deployment: Pike Formation. | Hoplite / Han Ji Halberdier → Flemish Pikemen or Swiss Halberdiers | Saxon levy with leaf-bladed spears and round shields |
| **Shieldmaiden** `shieldmaiden` | Shield infantry | C | 12 | 18 | 3.2 | 1s | 1 | 2.3 | ×0.5 / ×1.2 / ×1.6 | Skjaldborg: one Shield neighbour is enough for the full Shield Wall bonus. | Deployment: Shield Wall. | Legionary → Men-at-Arms or Pavisiers | Braided warrior with a painted round shield and spear |
| **Byzantine Toxotai** `toxotai` | Archers | U | 10 | 11 | 4.1 | 1.4s | 9 | 2.5 | ×1 / ×1.3 / ×1.6 | Fire over: shoots over two friendly battalions (other archers over one), so it can stand in a third line. | Deployment: Layered Defence: a second friendly line within 3 plots behind your front line gives the front line +10% HP. | Qin Crossbowman / Cretan Archers → Longbowman or Genoese Crossbowman | Lamellar archer with a felt cap and composite bow |
| **Berserker** `berserker` | Elite infantry | U | 6 | 25 | 8.3 | 0.8s | 1 | 2.8 | ×0.8 / ×1.1 / ×1.4 | Fury: +2% ATK for every 1% of its soldiers lost (max +80%). | Dynamic: Breach runner: it may enter a gap only 1 file wide (others need 2). | Sacred Band of Carthage → Keshig Guard | Bear-pelt cloak, bare chest, two axes |
| **Sasanian Horse Archer** `sasanian_horse_archer` | Light cavalry | U | 6 | 19 | 5.5 | 1s | 6 | 4.7 | ×1 / ×1.2 / ×1.5 | Parthian shot: keeps shooting while it falls back. | Dynamic: Crossfire. | Numidian Javelin Rider → Mongol Horse Archer | Persian horse archer in a mail coif with a composite bow |
| **Huscarl** `huscarl` | Royal guard | R | 6 | 32 | 7.3 | 1s | 1 | 2.7 | ×0.6 / ×0.8 / ×1.1 | Shield the lord: on Bodyguard, attacks on the king that pass within 1 plot of it are halved; it reacts from 50% further away. | Dynamic: Royal Guard: while within 3 plots of the king, the king takes −20% damage. | Praetorian Guard → Knights Hospitaller | Mailed guard with a Dane axe and kite shield |
| **Greek Fire Siphon** `greek_fire` | Artillery | R | 2 | 26 | 20.4 | 3s | 4 | 1.4 | ×1.2 / ×1.4 / ×1.8 | Fire cone: a 2-plot cone that burns for 3 s (20% ATK a second) and leaves fire on the ground for 4 s that blocks movement. ×3 against structures. | Deployment: Siege Escort. | Scorpion Ballista → Bombard Battery or Fire Arrow Cart | Bronze siphon on a cart worked by a bellows crew |
| **Knight of the Round Table** `round_table_knight` | Heavy cavalry | E | 4 | 44 | 10.9 | 1.3s | 1 | 4.2 | ×0.7 / ×1.1 / ×1.4 | Oath: never counts as Isolated or Overextended; its countercharge impact is ×1.5. | Dynamic: Countercharge: +25% impact when it hits a charging enemy in the side. | Companion Cavalry / Parthian Cataphract → Templar Knight or Mamluk Heavy Cavalry | Mail-and-plate knight, heraldic surcoat, white destrier |
| **Viking Raiders** `viking_raiders` | Light infantry | C | 12 | 13 | 3.9 | 0.9s | 1 | 3.2 | ×1 / ×1.2 / ×1.4 | Shore landing: on river and beach maps it starts 2 plots further forward. | Dynamic: Breach runner: it may enter a gap only 1 file wide. | Gallic Warband → Feudal Levy | Bearded raiders with axes, round shields and spangenhelms |
| **Francisca Throwers** `francisca_throwers` | Skirmishers | C | 8 | 10 | 3.9 | 1.2s | 3 | 3.1 | ×1.1 / ×1.2 / ×1.4 | Axe volley: one throw just before contact breaks 2 shields per throw (target block −30% for 5 s). | Dynamic: Crossfire. | Peltast → Sherwood Outlaw | Frankish warriors with throwing axes in their belts |
| **Tang Crossbowmen** `tang_crossbow` | Archers | C | 10 | 10 | 4.3 | 1.4s | 9 | 2.5 | ×1 / ×1.3 / ×1.6 | Rotating ranks: in Staggered it fires 30% more often. | Dynamic: Concentrated Fire. | Qin Crossbowman / Cretan Archers → Longbowman or Genoese Crossbowman | Tang soldiers in red-lacquered lamellar with crossbows |
| **Abbey Monks** `abbey_monks` | Support | U | 4 | 12 | 1.4 | 1.2s | 1 | 2.5 | ×1.2 / ×1.4 / ×1.8 | Prayer: battalions within 3 plots take −10% damage while the monks stand still. | Deployment: In Support. | Roman Medicus → Ship's Surgeon | Hooded monks carrying a reliquary and lanterns |
| **Frankish Scara** `frankish_scara` | Heavy cavalry | R | 4 | 41 | 10.2 | 1.3s | 1 | 4.2 | ×0.7 / ×1.1 / ×1.4 | Couched lance: its first blow after a charge hits ×1.8 and ignores block. | Dynamic: Countercharge. | Companion Cavalry / Parthian Cataphract → Templar Knight or Mamluk Heavy Cavalry | Carolingian horsemen in mail with long lances and kite shields |
| **Varangian Guard** `varangian` | Royal guard | E | 6 | 34 | 7.8 | 1s | 1 | 2.7 | ×0.6 / ×0.8 / ×1.1 | Dane axe: every blow also hits the soldier beside its target; on Bodyguard it reacts 50% further out. | Dynamic: Royal Guard. | Praetorian Guard → Knights Hospitaller | Norse guard of the emperor with great axes and gilded mail |
| **The Twelve Peers** `twelve_peers` | Elite infantry | L | 4 | 46 | 14.2 | 0.9s | 1 | 2.8 | ×0.8 / ×1.1 / ×1.4 | Paladins: never Isolated; each peer duels up to 3 enemies at once; when one falls the others get +15% for the battle. | Dynamic: Countercharge. | Sacred Band of Carthage → Keshig Guard | Twelve paladins of the emperor in gleaming mail with named swords |

#### Age IV: The Age of Myth (stages 32–41)

| Troop | Class | Rar | n | HP | ATK | Every | Range | Speed | Armour F/S/R | Ability (in battle) | Synergy | Upgrades from → to | Look |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Arcane Apprentice** `apprentice` | Archers | C | 10 | 12 | 4.4 | 1.4s | 7 | 2.5 | ×1 / ×1.3 / ×1.6 | Chain spark: every 3rd bolt jumps to 2 more soldiers within 1 plot at half damage. | Dynamic: Concentrated Fire. | – → Ascends in place (stats of the next age) | Young mage in a blue robe with a short wand |
| **War Wolves** `war_wolves` | Light cavalry | C | 8 | 17 | 5.9 | 1s | 1 | 5 | ×1 / ×1.2 / ×1.5 | Hamstring: a bite slows its target by 20% for 2 s. | Dynamic: Hunt: ×1.4 damage to Isolated battalions; +10% ATK per other beast battalion within 3 plots (max +30%). | – → Ascends in place (stats of the next age) | Lean grey wolves in spiked collars |
| **Rune Warden** `rune_warden` | Shield infantry | C | 12 | 21 | 3.7 | 1s | 1 | 2.3 | ×0.5 / ×1.2 / ×1.6 | Ward: its front arc also stops area attacks; blasts and artillery from the front do ×0.4. | Deployment: Shield Wall. | – → Ascends in place (stats of the next age) | Grey-robed warden behind a glowing rune tower shield |
| **Cave Bear** `cave_bear` | Heavy infantry | U | 3 | 65 | 11.3 | 1.1s | 1 | 2.3 | ×0.8 / ×1.1 / ×1.4 | Maul: each blow also hits 2 soldiers beside the target for half and knocks one back. | Dynamic: Pack (as War Wolves' bonus). | – → Ascends in place (stats of the next age) | Huge cave bear in an iron-studded harness |
| **Enchanter** `enchanter` | Support | R | 4 | 15 | 1.7 | 1.2s | 1 | 2.5 | ×1.2 / ×1.4 / ×1.8 | Arcane shield: every 12 s, your battalion fighting the most enemies within 4 plots gets a shield worth 15% of its health for 6 s. | Deployment: In Support. | – → Ascends in place (stats of the next age) | Violet-robed mage holding a floating rune circle |
| **Fire Mage** `fire_mage` | Artillery | R | 3 | 30 | 16.3 | 3s | 9 | 1.4 | ×1.2 / ×1.4 / ×1.8 | Fireball: area 1 plot, burns 2 s. Ignite: burning battalions take double congestion area damage. | Dynamic: Concentrated Fire. | – → Ascends in place (stats of the next age) | Red-robed mage hurling a fireball |
| **Drake Rider** `drake_rider` | Heavy cavalry | E | 2 | 70 | 12.4 | 1.3s | 1 | 4.2 | ×0.7 / ×1.1 / ×1.4 | Flies over battalions and terrain; its dive (first blow) hits ×2 and knocks 3 soldiers back. Only Spearmen on Hold facing it can brace against it. | Dynamic: Hammer and Anvil. | – → Ascends in place (stats of the next age) | Armoured rider on a green wyvern |
| **Elder Dragon** `elder_dragon` | Siege units | L | 1 | 347 | 37.7 | 2s | 2 | 1.8 | ×0.8 / ×1 / ×1.3 | Flies. Fire breath every 8 s: a 3-plot cone that burns for 3 s; ×3 against structures. Counts as two troops for the Myth age set. | Deployment: Dragonlord: while it lives, your other Myth battalions get +10% ATK. | – → Ascends in place (stats of the next age) | Vast black-and-gold dragon with a horned crown |
| **Scaleguard Spearmen** `scaleguard` | Spearmen | C | 14 | 16 | 4.4 | 1.1s | 2 | 2.5 | ×0.8 / ×1.3 / ×1.6 | Dragonscale: fire and breath attacks do ×0.5 to it; braces against beasts and fliers. | Deployment: Pike Formation. | – → Ascends in place (stats of the next age) | Kobold-like dragonkin with scale shields and long spears |
| **Beastmaster Hunters** `beastmaster` | Skirmishers | C | 8 | 12 | 4.4 | 1.2s | 4 | 3.1 | ×1.1 / ×1.2 / ×1.4 | Loose the hounds: at contact range it releases 4 hounds that harry the target (slows 20%). | Dynamic: Hunt: ×1.3 against Isolated battalions. | – → Ascends in place (stats of the next age) | Fur-clad hunters with javelins and hounds on leashes |
| **Frost Weaver** `frost_weaver` | Archers | U | 10 | 13 | 4.7 | 1.4s | 7 | 2.5 | ×1 / ×1.3 / ×1.6 | Frost bolt: its hits slow the target battalion by 30% for 2 s; slowed chargers lose their charge. | Dynamic: Crossfire. | – → Ascends in place (stats of the next age) | White-robed mage with an ice-blue staff |
| **Earth Shaper** `earth_shaper` | Engineers | U | 6 | 17 | 3.1 | 1.1s | 1 | 2.3 | ×1 / ×1.2 / ×1.5 | Stone wall: at deployment raises 3 plots of stone wall (blocks movement, cover against ranged). | Deployment: Siege Escort. | – → Ascends in place (stats of the next age) | Druid with stone runes orbiting their hands |
| **Giant Eagle Riders** `eagle_riders` | Light cavalry | U | 4 | 22 | 6.3 | 1s | 1 | 5.4 | ×1 / ×1.2 / ×1.5 | Flies over battalions and terrain; dives on shooters (+30% against Archers and Artillery). | Dynamic: Hunt: +20% on Hunt ranged. | – → Ascends in place (stats of the next age) | Riders on great golden eagles |
| **Spellblade** `spellblade` | Elite infantry | R | 6 | 30 | 10.0 | 0.9s | 1 | 2.8 | ×0.8 / ×1.1 / ×1.4 | Blink: once a battle it blinks 3 plots into the flank of the battalion it fights. | Dynamic: Duellist: +20% ATK while not flanked. | – → Ascends in place (stats of the next age) | Armoured mage-knight with a glowing runed sword |
| **War Mammoth** `war_mammoth` | Siege units | E | 1 | 224 | 24.9 | 2s | 1 | 1.8 | ×0.8 / ×1 / ×1.3 | Trample: charges with mass 5; every step knocks soldiers aside; ×3 against walls. | Dynamic: Spearhead: infantry directly behind it enter the breaches it opens at once. | – → Ascends in place (stats of the next age) | Woolly mammoth with a war howdah of archers |

#### Age V: Medieval Warfare (stages 42–51)

| Troop | Class | Rar | n | HP | ATK | Every | Range | Speed | Armour F/S/R | Ability (in battle) | Synergy | Upgrades from → to | Look |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Men-at-Arms** `men_at_arms` | Heavy infantry | C | 10 | 27 | 6.8 | 1.1s | 1 | 2.3 | ×0.8 / ×1.1 / ×1.4 | Plate: hits on its sides do ×1.0 (not ×1.1); hard to break in (stability 2.2). | Deployment: Layered Defence. | Shieldmaiden → Grenadier or Zulu Impi | Mail and coat of plates, kettle hat, poleaxe |
| **Sherwood Outlaw** `sherwood_outlaw` | Skirmishers | C | 8 | 14 | 5.1 | 1.2s | 8 | 3.1 | ×1.1 / ×1.2 / ×1.4 | Ambush: may deploy hidden in a forest; its first volley from hiding does ×2. | Dynamic: Crossfire. | Francisca Throwers → Inca Slingers | Lincoln-green hood, longbow, quarterstaff on the back |
| **Longbowman** `longbowman` | Archers | U | 10 | 14 | 5.4 | 1.4s | 10 | 2.5 | ×1 / ×1.3 / ×1.6 | Stakes: on Hold it plants stakes; a charge into its front loses its charge and every charger takes one hit. | Dynamic: Protected Archers. | Byzantine Toxotai / Tang Crossbowmen → Arquebusier | English yeoman with a yew longbow and arrows stuck in the ground |
| **Flemish Pikemen** `flemish_pike` | Spearmen | U | 14 | 20 | 5.4 | 1.1s | 2 | 2.5 | ×0.8 / ×1.3 / ×1.6 | Goedendag: braces at ×3 against cavalry, and in Square it is braced on all four faces. | Deployment: Pike Formation. | Fyrd Spearmen → Tercio Pikeman or Ashigaru Yari | Flemish militia with long pikes and spiked clubs |
| **Hussite War Wagon** `war_wagon` | Engineers | U | 3 | 39 | 3.6 | 1.1s | 5 | 2.3 | ×1 / ×1.2 / ×1.5 | Wagon fort: on Hold its footprint becomes a wall (blocks movement; friends behind it take ×0.5 ranged damage); handgunners fire from it at range 5. | Deployment: Siege Escort. | – → Sapper | Armoured wagon with chained wheels and gun slits |
| **Mongol Horse Archer** `mongol_horse_archer` | Light cavalry | R | 6 | 26 | 7.6 | 1s | 7 | 4.7 | ×1 / ×1.2 / ×1.5 | Feigned retreat: when it falls back on Skirmish, its pursuer takes +30% damage from your other battalions for 5 s and counts as Overextended. | Dynamic: Crossfire. | Sasanian Horse Archer → Reiter Pistoleers | Steppe rider in a fur hat drawing his bow backwards |
| **Trebuchet** `trebuchet` | Siege units | R | 1 | 170 | 37.1 | 6s | 16 | 0.8 | ×0.8 / ×1 / ×1.3 | Stone: hits a 1.5-plot area, needs a minimum range of 6, ×4 against structures. | Deployment: Siege Escort. | War Elephant → Ottoman Great Bombard | Counterweight trebuchet with a winch crew |
| **Templar Knight** `templar` | Heavy cavalry | E | 4 | 57 | 14.2 | 1.3s | 1 | 4.2 | ×0.7 / ×1.1 / ×1.4 | Disciplined charge: reforms its Wedge 3 s after a charge (others 6 s) and charges again. | Dynamic: Hammer and Anvil. | Knight of the Round Table / Frankish Scara → Conquistador Lancer or Winged Hussars | White mantle with a red cross, great helm, barded horse |
| **Feudal Levy** `feudal_levy` | Light infantry | C | 16 | 15 | 5.1 | 0.9s | 1 | 2.9 | ×1 / ×1.2 / ×1.4 | Numbers: costs 1 Command for 16 troops (others 12). | Dynamic: Pack: +10% per other light infantry within 2 plots (max +30%). | Viking Raiders → Privateer Boarder | Peasants in padded jackets with billhooks and spears |
| **Genoese Crossbowman** `genoese_crossbow` | Archers | C | 10 | 14 | 6.6 | 2s | 9 | 2.5 | ×1 / ×1.3 / ×1.6 | Pavise: on Hold it plants pavises (front ranged ×0.4) and reloads behind them. | Deployment: Protected Archers. | Byzantine Toxotai / Tang Crossbowmen → Arquebusier | Crossbowmen in red-and-white with big painted pavises |
| **Swiss Halberdiers** `swiss_halberd` | Spearmen | C | 14 | 19 | 5.1 | 1.1s | 2 | 2.5 | ×0.8 / ×1.3 / ×1.6 | Push of pike: in a Wedge of pikes it may Charge; braced, it Stops even heavy cavalry with no losses in rank 1. | Deployment: Pike Formation. | Fyrd Spearmen → Tercio Pikeman or Ashigaru Yari | Slashed doublets, halberds and the white cross |
| **Pavisiers** `pavisiers` | Shield infantry | U | 12 | 25 | 4.5 | 1s | 1 | 2.3 | ×0.5 / ×1.2 / ×1.6 | Wall of pavises: in Shield wall it also protects a shooter battalion directly behind it (ranged ×0.5). | Deployment: Shield Wall. | Shieldmaiden → Grenadier or Zulu Impi | Infantry with tall painted pavise shields and short swords |
| **Mamluk Heavy Cavalry** `mamluk` | Heavy cavalry | R | 4 | 53 | 13.2 | 1.3s | 5 | 4.2 | ×0.7 / ×1.1 / ×1.4 | Bow and lance: shoots 2 volleys during its approach, then charges. | Dynamic: Hammer and Anvil. | Knight of the Round Table / Frankish Scara → Conquistador Lancer or Winged Hussars | Mailed riders with bows, lances and silk surcoats |
| **Knights Hospitaller** `hospitallers` | Royal guard | E | 6 | 45 | 10.1 | 1s | 1 | 2.7 | ×0.6 / ×0.8 / ×1.1 | Hospital: on Bodyguard the king heals 1% a second; its soldiers heal 10% when the battalion wins a duel. | Dynamic: Royal Guard. | Huscarl / Varangian Guard → Janissary | Black surcoats with white crosses, great helms |
| **Keshig Guard** `keshig` | Elite infantry | L | 6 | 40 | 13.2 | 0.9s | 6 | 4.2 | ×0.8 / ×1.1 / ×1.4 | Khan's guard: mounted elite that shoots and fights; never counts as Isolated; +30% against battalions it hits in the side. | Dynamic: Hunt: +20% on Focus commander. | Berserker / The Twelve Peers → Samurai or Jaguar Warriors | Mongol imperial guard in lacquered lamellar with bow and sabre |

#### Age VI: Exploration and Gunpowder (stages 52–61)

| Troop | Class | Rar | n | HP | ATK | Every | Range | Speed | Armour F/S/R | Ability (in battle) | Synergy | Upgrades from → to | Look |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Tercio Pikeman** `tercio_pike` | Spearmen | C | 14 | 21 | 5.8 | 1.1s | 2 | 2.5 | ×0.8 / ×1.3 / ×1.6 | Pike and shot: friendly shooters touching it are braced against cavalry as if they stood in its Square. | Deployment: Spear Screen: shooters within 2 plots are covered: cavalry that reach them are intercepted by it first. | Flemish Pikemen / Swiss Halberdiers → Anti-Tank Team | Morion helmet, breastplate, five-metre pike |
| **Arquebusier** `arquebusier` | Archers | C | 10 | 15 | 9.2 | 2.4s | 6 | 2.5 | ×1 / ×1.3 / ×1.6 | Volley by ranks: in Staggered there is no pause in its fire; its shot ignores 30% of armour. | Dynamic: Concentrated Fire. | Longbowman / Genoese Crossbowman → Line Infantry or Gatling Gun | Matchlock, bandolier of powder flasks, slouch hat |
| **Privateer Boarder** `privateer` | Light infantry | C | 12 | 19 | 5.8 | 0.9s | 1 | 2.9 | ×1 / ×1.2 / ×1.4 | Boarding: +30% damage against artillery and siege crews; climbs structures (ignores their cover). | Dynamic: Hunt: +20% while on Hunt ranged. | Feudal Levy → Voltigeurs | Sailor with a cutlass and pistol, bandana |
| **Bombard Battery** `bombard` | Artillery | U | 2 | 37 | 28.6 | 4s | 14 | 1.4 | ×1.2 / ×1.4 / ×1.8 | Round shot: each ball also hits the soldier behind its target. | Deployment: Grand Battery: two or more artillery battalions side by side get +1 range and +15% ATK. | Greek Fire Siphon → Field Battery or Horse Artillery | Bronze cannon on a wooden carriage, gunner with a linstock |
| **Ship's Surgeon** `ships_surgeon` | Support | U | 4 | 18 | 2.0 | 1.2s | 1 | 2.5 | ×1.2 / ×1.4 / ×1.8 | Patch up: every 2 s heals the most hurt soldier in a battalion within 2 plots by 30%; that battalion recovers 10% more of its losses after the battle. | Deployment: In Support. | Abbey Monks → Field Medic | Surgeon in a bloodied apron with a saw |
| **Samurai** `samurai` | Elite infantry | R | 6 | 39 | 12.9 | 0.9s | 1 | 2.8 | ×0.8 / ×1.1 / ×1.4 | First strike: a soldier's first blow in each duel does ×3. | Dynamic: Duellist: +20% ATK while not flanked. | Keshig Guard → Highland Regiment | O-yoroi armour, horned kabuto, katana drawn |
| **Janissary** `janissary` | Royal guard | R | 6 | 47 | 10.8 | 1s | 5 | 2.7 | ×0.6 / ×0.8 / ×1.1 | Guard volley: fires its muskets at range 5, then fights; on Bodyguard it shoots anything approaching the king. | Dynamic: Royal Guard. | Knights Hospitaller → Old Guard | White börk cap, musket and yatagan |
| **Conquistador Lancer** `conquistador` | Heavy cavalry | E | 4 | 65 | 16.2 | 1.3s | 1 | 4.2 | ×0.7 / ×1.1 / ×1.4 | Steel and horse: frontal hits on it do ×0.6; its first charge into a battalion with no Spearmen is a Shatter. | Dynamic: Hammer and Anvil. | Templar Knight / Mamluk Heavy Cavalry → Cuirassier | Morion, breastplate, Spanish horse, lance |
| **Ashigaru Yari** `ashigaru_yari` | Spearmen | C | 14 | 21 | 5.8 | 1.1s | 2 | 2.5 | ×0.8 / ×1.3 / ×1.6 | Long yari: two ranks fight at once; braced, cavalry charges are Stopped. | Deployment: Spear Screen. | Flemish Pikemen / Swiss Halberdiers → Anti-Tank Team | Conical jingasa hats, long spears, clan sashimono |
| **Inca Slingers** `inca_slingers` | Skirmishers | C | 8 | 15 | 5.8 | 1.2s | 6 | 3.1 | ×1.1 / ×1.2 / ×1.4 | Stone storm: area hits on Loose battalions are not halved. | Dynamic: Crossfire. | Sherwood Outlaw → Rifleman or Minutemen | Andean slingers in patterned tunics |
| **Fire Arrow Cart** `fire_arrow_cart` | Artillery | U | 2 | 37 | 14.3 | 8s | 12 | 1.4 | ×1.2 / ×1.4 / ×1.8 | Rocket swarm: 100 fire arrows over a 2-plot area in 2 s, then a long reload. | Deployment: Grand Battery. | Greek Fire Siphon → Field Battery or Horse Artillery | Ming cart with a hive of rocket arrows |
| **Reiter Pistoleers** `reiter` | Light cavalry | U | 6 | 29 | 8.2 | 1s | 2 | 4.7 | ×1 / ×1.2 / ×1.5 | Caracole: rides up, fires pistols at range 2 and wheels away, three times. | Dynamic: Crossfire. | Mongol Horse Archer → Hussar or Cossacks | Black-armoured German horsemen with wheellock pistols |
| **Jaguar Warriors** `jaguar_warriors` | Elite infantry | R | 6 | 39 | 12.9 | 0.9s | 1 | 3.1 | ×0.8 / ×1.1 / ×1.4 | Capture: its kills knock out instead (enemy losses heal back 0% after the battle); +20% against Isolated battalions. | Dynamic: Hunt: +20% on Hunt ranged. | Keshig Guard → Highland Regiment | Aztec warriors in jaguar pelts with macuahuitl |
| **Ottoman Great Bombard** `great_bombard` | Siege units | E | 1 | 208 | 58.2 | 10s | 16 | 0.7 | ×0.8 / ×1 / ×1.3 | Siege ball: one shot every 10 s; ×6 against walls; a 1-plot blast on troops. | Deployment: Siege Escort. | Trebuchet → Titan Walker | Enormous bronze cannon on a timber bed |
| **Winged Hussars** `winged_hussars` | Heavy cavalry | L | 4 | 70 | 17.5 | 1.3s | 1 | 4.5 | ×0.7 / ×1.1 / ×1.4 | Wings of steel: its charge mass is 4; it reforms and charges again in 3 s. | Dynamic: Hammer and Anvil. | Templar Knight / Mamluk Heavy Cavalry → Cuirassier | Polish lancers with feathered wings and leopard pelts |

#### Age VII: Revolution and Empire (stages 62–71)

| Troop | Class | Rar | n | HP | ATK | Every | Range | Speed | Armour F/S/R | Ability (in battle) | Synergy | Upgrades from → to | Look |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Line Infantry** `line_infantry` | Archers | C | 10 | 18 | 9.2 | 2s | 6 | 2.5 | ×1 / ×1.3 / ×1.6 | Form square: can use Square (braced against cavalry), firing from every face at half rate. | Deployment: Battle Line: three or more side by side: +10% ATK each. | Arquebusier → Machine-Gun Team | Redcoat with a musket and shako |
| **Grenadier** `grenadier` | Heavy infantry | C | 10 | 35 | 8.8 | 1.1s | 1 | 2.3 | ×0.8 / ×1.1 / ×1.4 | Grenades: at first contact, an area blast (0.5 plot, ×2 ATK) knocks 2 soldiers back. | Dynamic: Breach runner. | Men-at-Arms / Pavisiers → Flamethrower Team | Bearskin cap, bayonet, grenade pouch |
| **Rifleman** `green_rifle` | Skirmishers | U | 8 | 19 | 7.0 | 1.2s | 11 | 3.1 | ×1.1 / ×1.2 / ×1.4 | Marksman: picks support, artillery crews and commanders first. | Dynamic: Crossfire. | Inca Slingers → Bren Gun Team | Dark green jacket, Baker rifle, crouched |
| **Hussar** `hussar` | Light cavalry | U | 6 | 33 | 9.3 | 1s | 1 | 4.7 | ×1 / ×1.2 / ×1.5 | Pursuit: +50% damage to battalions under half strength. | Dynamic: Hunt ranged bonus: +20% against shooters. | Reiter Pistoleers → Motorcycle Scouts or Dive Bombers | Fur-trimmed pelisse, sabre, busby |
| **Sapper** `sapper` | Engineers | U | 6 | 26 | 4.7 | 1.1s | 1 | 2.3 | ×1 / ×1.2 / ×1.5 | Earthworks: at deployment places 3 abatis plots (impassable until chopped, about 20 s) or one redoubt (cover). | Deployment: Siege Escort. | Hussite War Wagon → Combat Engineers | Leather apron, axe and shovel, gabions |
| **Field Battery** `field_battery` | Artillery | R | 2 | 44 | 34.4 | 4s | 14 | 1.4 | ×1.2 / ×1.4 / ×1.8 | Canister: within 4 plots it fires a cone instead of round shot (no minimum range). | Deployment: Grand Battery. | Bombard Battery / Fire Arrow Cart → Howitzer Battery or Mortar Team | Twelve-pounder with a horse team and crew in shakos |
| **Cuirassier** `cuirassier` | Heavy cavalry | R | 4 | 69 | 17.2 | 1.3s | 1 | 4.2 | ×0.7 / ×1.1 / ×1.4 | Breastplate: frontal hits do ×0.6; charge mass 3.4. | Dynamic: Hammer and Anvil. | Conquistador Lancer / Winged Hussars → Medium Tank or Heavy Tank | Steel cuirass, crested helmet, heavy sword |
| **Old Guard** `old_guard` | Royal guard | E | 6 | 58 | 13.2 | 1s | 1 | 2.7 | ×0.6 / ×0.8 / ×1.1 | Unbroken: its formation does not decay until it is down to 30%; on Bodyguard the king's aura is 50% wider. | Dynamic: Royal Guard. | Janissary → Presidential Guard | Tall bearskins, white crossbelts, veteran moustaches |
| **Voltigeurs** `voltigeurs` | Light infantry | C | 12 | 22 | 6.6 | 0.9s | 6 | 2.9 | ×1 / ×1.2 / ×1.4 | Screen: in Loose in front of your line it takes ×0.7 ranged damage and picks off officers (−10% enemy ATK for 6 s on hit battalions). | Dynamic: Crossfire. | Privateer Boarder → Rifle Squad | French light infantry with yellow collars |
| **Minutemen** `minutemen` | Skirmishers | C | 8 | 18 | 6.6 | 1.2s | 7 | 3.1 | ×1.1 / ×1.2 / ×1.4 | From cover: in forest or behind walls it hits +30%. | Dynamic: Overwatch: +30% against battalions crossing open ground. | Inca Slingers → Bren Gun Team | Colonial militia with muskets and powder horns |
| **Cossacks** `cossacks` | Light cavalry | C | 6 | 31 | 8.8 | 1s | 1 | 4.7 | ×1 / ×1.2 / ×1.5 | Raid: +40% against Artillery, Support and wagons. | Dynamic: Hunt: +20% on Hunt ranged. | Reiter Pistoleers → Motorcycle Scouts or Dive Bombers | Fur hats, lances and curved shashka swords |
| **Zulu Impi** `zulu_impi` | Shield infantry | U | 12 | 33 | 5.8 | 1s | 1 | 3 | ×0.5 / ×1.2 / ×1.6 | Horns of the buffalo: two impi side by side in Crescent count as Encircling a battalion they both touch. | Deployment: Shield Wall. | Men-at-Arms / Pavisiers → Flamethrower Team | Zulu warriors with cowhide shields and iklwa spears |
| **Horse Artillery** `horse_artillery` | Artillery | R | 2 | 44 | 34.4 | 4s | 14 | 2.5 | ×1.2 / ×1.4 / ×1.8 | Galloper guns: limbers and unlimbers in 2 s, so it can move once in battle. | Deployment: Grand Battery. | Bombard Battery / Fire Arrow Cart → Howitzer Battery or Mortar Team | Light guns with mounted crews |
| **Highland Regiment** `highlanders` | Elite infantry | E | 6 | 47 | 15.8 | 0.9s | 6 | 2.8 | ×0.8 / ×1.1 / ×1.4 | Thin red line: two ranks in Line hold as if they were four (stability ×2). | Dynamic: Battle Line. | Samurai / Jaguar Warriors → Stormtroopers or Commandos | Kilted soldiers in red coats with feather bonnets |
| **Gatling Gun** `gatling_gun` | Archers | L | 2 | 23 | 3.4 | 0.2s | 9 | 2.5 | ×1 / ×1.3 / ×1.6 | Crank fire: a sweeping stream; soldiers it hits move 40% slower for 2 s. | Dynamic: Crossfire. | Arquebusier → Machine-Gun Team | Six-barrelled gun on a carriage with a crank |

#### Age VIII: The World Wars (stages 72–81)

| Troop | Class | Rar | n | HP | ATK | Every | Range | Speed | Armour F/S/R | Ability (in battle) | Synergy | Upgrades from → to | Look |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Rifle Squad** `rifle_squad` | Light infantry | C | 12 | 25 | 7.5 | 0.9s | 8 | 2.9 | ×1 / ×1.2 / ×1.4 | Fire and move: shoots at half rate while advancing, then fights with bayonets. | Dynamic: Combined Arms: +10% while 3 different classes of yours are within 4 plots. | Voltigeurs → Guerrilla Fighters | Steel helmet, bolt-action rifle, webbing |
| **Field Medic** `field_medic` | Support | C | 4 | 23 | 2.5 | 1.2s | 1 | 2.5 | ×1.2 / ×1.4 / ×1.8 | Medic: every 1.5 s heals the most hurt soldier within 2 plots by 25%; +10% post-battle recovery. | Deployment: In Support. | Ship's Surgeon → Combat Medics | Red-cross armband and a medical satchel |
| **Machine-Gun Team** `mg_team` | Archers | U | 3 | 21 | 3.2 | 0.25s | 10 | 2.5 | ×1 / ×1.3 / ×1.6 | Suppress: sustained fire in a cone; soldiers it hits move 40% slower for 2 s. | Dynamic: Crossfire: two machine guns crossing fire get ×1.5 (not ×1.3). | Line Infantry / Gatling Gun → Assault Riflemen | Water-cooled machine gun on a tripod, two-man crew |
| **Anti-Tank Team** `at_team` | Spearmen | U | 14 | 29 | 8.0 | 1.1s | 4 | 2.5 | ×0.8 / ×1.3 / ×1.6 | Anti-armour: ×3 damage to armour, heavy cavalry and siege; braced, it stops a tank's charge. | Deployment: Spear Screen. | Tercio Pikeman / Ashigaru Yari → RPG Team | Anti-tank rifle crew in helmet netting |
| **Combat Engineers** `combat_engineers` | Engineers | U | 6 | 29 | 5.3 | 1.1s | 1 | 2.3 | ×1 / ×1.2 / ×1.5 | Wire and sandbags: at deployment lays wire (3 plots, speed ×0.4) or sandbags (cover); in battle cuts enemy wire 3× faster. | Deployment: Siege Escort. | Sapper → Mine Engineers | Wire cutters, shovel and satchel charges |
| **Stormtroopers** `stormtroopers` | Elite infantry | R | 6 | 50 | 16.8 | 0.9s | 1 | 2.8 | ×0.8 / ×1.1 / ×1.4 | Infiltrate: passes through gaps 1 file wide and throws grenades as it enters. | Dynamic: Breach runner. | Highland Regiment → Special Forces | Steel helmet, carbine and stick grenades, no insignia |
| **Howitzer Battery** `howitzer` | Artillery | R | 2 | 50 | 51.0 | 5s | 18 | 1.4 | ×1.2 / ×1.4 / ×1.8 | Indirect fire: ignores screens; 1.5-plot blast after a 0.8 s whistle; minimum range 6. | Deployment: Grand Battery. | Field Battery / Horse Artillery → Rocket Artillery or Cruise Missile Battery | Heavy howitzer in a sandbag ring |
| **Medium Tank** `medium_tank` | Heavy cavalry | E | 1 | 235 | 29.4 | 1.3s | 8 | 2.5 | ×0.3 / ×0.6 / ×1 | Armour: frontal hits do ×0.3 except from anti-armour; mass 5; only anti-tank troops can brace against it. | Dynamic: Combined Arms: your infantry within 2 plots behind it take ×0.6 ranged damage. | Cuirassier → Main Battle Tank | Riveted medium tank with a short turret gun |
| **Bren Gun Team** `bren_gun` | Skirmishers | C | 8 | 20 | 7.5 | 1.2s | 8 | 3.1 | ×1.1 / ×1.2 / ×1.4 | Light machine gun: fires while moving in Loose. | Dynamic: Crossfire. | Rifleman / Minutemen → Sniper Team | Two-man team with a light machine gun and spare magazines |
| **Mortar Team** `mortar_team` | Artillery | C | 3 | 45 | 21.0 | 3s | 10 | 1.4 | ×1.2 / ×1.4 / ×1.8 | Indirect: shoots over screens and walls; minimum range 3. | Deployment: Grand Battery. | Field Battery / Horse Artillery → Rocket Artillery or Cruise Missile Battery | Crew with a tube mortar and bomb crates |
| **Motorcycle Scouts** `motorcycle_scouts` | Light cavalry | C | 6 | 35 | 10.0 | 1s | 5 | 5 | ×1 / ×1.2 / ×1.5 | Recon: reveals hidden enemy battalions within 6 plots. | Dynamic: Hunt: +20% on Hunt ranged. | Hussar / Cossacks → Recon Jeeps or Attack Helicopter | Sidecar motorcycles with a machine gun |
| **Flamethrower Team** `flamethrower` | Heavy infantry | U | 10 | 42 | 10.6 | 1.1s | 2 | 2.3 | ×0.8 / ×1.1 / ×1.4 | Flame: a short cone that burns for 3 s and ignores cover; ×3 against bunkers and trenches. | Dynamic: Breach runner. | Grenadier / Zulu Impi → Mechanised Infantry or Shield Squad | Tank on the back, nozzle and protective hood |
| **Dive Bombers** `dive_bombers` | Light cavalry | R | 1 | 78 | 26.9 | 1s | 8 | 5.8 | ×1 / ×1.2 / ×1.5 | Flies; a screaming dive drops a 1-plot blast every 10 s. Air defence and machine guns hit it ×2. | Dynamic: Combined Arms. | Hussar / Cossacks → Recon Jeeps or Attack Helicopter | Gull-winged dive bomber with a siren |
| **Commandos** `commandos` | Elite infantry | E | 6 | 54 | 18.0 | 0.9s | 6 | 2.8 | ×0.8 / ×1.1 / ×1.4 | Raid: may deploy hidden on a flank; +40% against Artillery and Support. | Dynamic: Hunt: +20% on Hunt ranged. | Highland Regiment → Special Forces | Green berets, blackened faces, Sten guns |
| **Heavy Tank** `heavy_tank` | Heavy cavalry | L | 1 | 310 | 36.4 | 1.3s | 9 | 1.9 | ×0.25 / ×0.5 / ×1 | Heavy armour: frontal hits ×0.25 except anti-armour; its gun pierces 2 soldiers; mass 6. | Dynamic: Combined Arms. | Cuirassier → Main Battle Tank | Massive tank with a long 88 gun |

#### Age IX: Cold War and Modern (stages 82–90)

| Troop | Class | Rar | n | HP | ATK | Every | Range | Speed | Armour F/S/R | Ability (in battle) | Synergy | Upgrades from → to | Look |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Mechanised Infantry** `mech_infantry` | Heavy infantry | C | 10 | 46 | 11.4 | 1.1s | 6 | 2.3 | ×0.8 / ×1.1 / ×1.4 | Mounted: rides at speed 90 until first contact, then dismounts in 1 s. | Dynamic: Combined Arms. | Flamethrower Team → Exo-Trooper or Shield Automata | Infantry with assault rifles beside their carrier |
| **Assault Riflemen** `riflemen` | Archers | C | 10 | 23 | 8.6 | 1.4s | 9 | 2.5 | ×1 / ×1.3 / ×1.6 | Fire team: may use Loose without losing fire rate. | Dynamic: Concentrated Fire. | Machine-Gun Team → Plasma Riflemen | Modern helmet, plate carrier, assault rifle |
| **RPG Team** `rpg_team` | Spearmen | U | 14 | 33 | 9.1 | 1.1s | 5 | 2.5 | ×0.8 / ×1.3 / ×1.6 | Rocket: ×3 against armour, ×2 against helicopters; 0.5-plot blast. | Deployment: Spear Screen. | Anti-Tank Team → Railspear Automaton | Rocket launcher and a loader with spare rockets |
| **Sniper Team** `sniper` | Skirmishers | U | 2 | 24 | 27.2 | 3s | 16 | 3.1 | ×1.1 / ×1.2 / ×1.4 | Hidden until it fires; picks support, crews and commanders first. | Dynamic: Overwatch: +50% against battalions crossing open ground. | Bren Gun Team → Strike Drone Swarm | Ghillie suit and a long scoped rifle |
| **Special Forces** `special_forces` | Elite infantry | R | 6 | 58 | 19.2 | 0.9s | 6 | 2.8 | ×0.8 / ×1.1 / ×1.4 | Insertion: may start in the Reserve row and appear behind the enemy line at 10 s. | Dynamic: Hunt: +20% while on Hunt ranged or Focus commander. | Stormtroopers / Commandos → Jump Troopers or Psi Templar | Night camouflage, goggles, suppressed carbines |
| **Attack Helicopter** `attack_helicopter` | Light cavalry | R | 1 | 134 | 25.6 | 1s | 8 | 5.4 | ×1 / ×1.2 / ×1.5 | Flies; rocket pods hit a 1-plot area. Archers and riflemen hit it at ×0.5; anti-armour at ×2. | Dynamic: Hunt ranged bonus. | Motorcycle Scouts / Dive Bombers → Hover Skimmer | Gunship with stub wings and rocket pods |
| **Rocket Artillery** `mlrs` | Artillery | R | 1 | 58 | 26.8 | 12s | 20 | 1.4 | ×1.2 / ×1.4 / ×1.8 | Salvo: 12 rockets over 3 s across a 2-plot area, then 12 s to reload. | Deployment: Grand Battery. | Howitzer Battery / Mortar Team → Railgun Battery | Truck with a forty-tube launcher |
| **Main Battle Tank** `mbt` | Heavy cavalry | E | 1 | 307 | 38.3 | 1.3s | 10 | 2.9 | ×0.25 / ×0.5 / ×1 | Armour: frontal hits ×0.25 except anti-armour; its gun pierces 2 soldiers; mass 6. | Dynamic: Combined Arms. | Medium Tank / Heavy Tank → Strider Mech | Low modern tank with a long gun and reactive armour |
| **Guerrilla Fighters** `guerrilla` | Light infantry | C | 12 | 29 | 8.6 | 0.9s | 6 | 2.9 | ×1 / ×1.2 / ×1.4 | Vanish: in forest or urban terrain it is hidden until it fires; it can fall back through jungle at full speed. | Dynamic: Crossfire. | Rifle Squad → Clone Infantry | Fighters in pith helmets and sandals with rifles |
| **Shield Squad** `shield_squad` | Shield infantry | C | 12 | 40 | 7.1 | 1s | 4 | 2.3 | ×0.5 / ×1.2 / ×1.6 | Ballistic shields: frontal ranged ×0.3; pistols at range 4. | Deployment: Shield Wall. | Flamethrower Team → Exo-Trooper or Shield Automata | Black ballistic shields and helmets |
| **Combat Medics** `combat_medics` | Support | C | 4 | 26 | 2.9 | 1.2s | 1 | 2.5 | ×1.2 / ×1.4 / ×1.8 | Medevac: every 1.5 s heals 25% within 2 plots; +15% post-battle recovery. | Deployment: In Support. | Field Medic → Repair Drone Swarm | Medics with stretchers and red-cross helmets |
| **Mine Engineers** `mine_engineers` | Engineers | U | 6 | 33 | 6.0 | 1.1s | 1 | 2.3 | ×1 / ×1.2 / ×1.5 | Minefield: at deployment mines 3 plots (the first battalion through loses 10% and stops 2 s). | Deployment: Siege Escort. | Combat Engineers → Nanite Engineers | Engineers with mine detectors and a minelayer |
| **Recon Jeeps** `recon_jeeps` | Light cavalry | U | 6 | 42 | 12.1 | 1s | 7 | 5.4 | ×1 / ×1.2 / ×1.5 | Spot: battalions it sees take +15% from your artillery. | Dynamic: Combined Arms. | Motorcycle Scouts / Dive Bombers → Hover Skimmer | Light four-wheel drives with mounted guns |
| **Presidential Guard** `republican_guard` | Royal guard | E | 6 | 75 | 17.1 | 1s | 7 | 2.7 | ×0.6 / ×0.8 / ×1.1 | Last line: on Bodyguard it cannot be Broken in and its armour vehicles guard the king's flanks. | Dynamic: Royal Guard. | Old Guard → Phase Knights | Red berets, armoured carriers and heavy machine guns |
| **Cruise Missile Battery** `cruise_missile` | Artillery | L | 1 | 67 | 155.8 | 15s | 30 | 1.4 | ×1.2 / ×1.4 / ×1.8 | Precision strike: every 15 s a 1.5-plot blast on the enemy battalion with the most soldiers, wherever it is. | Deployment: Grand Battery. | Howitzer Battery / Mortar Team → Railgun Battery | Truck-mounted launcher with two long missiles |

#### Age X: The Far Future (stages 91–100)

| Troop | Class | Rar | n | HP | ATK | Every | Range | Speed | Armour F/S/R | Ability (in battle) | Synergy | Upgrades from → to | Look |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Shield Automata** `shield_automata` | Shield infantry | C | 12 | 46 | 8.1 | 1s | 1 | 2.3 | ×0.5 / ×1.2 / ×1.6 | Hardlight: in Shield wall its front arc is ±90°; out of contact it repairs 2% HP a second. | Deployment: Shield Wall. | Mechanised Infantry / Shield Squad → – | Brass-and-steel automaton with a hexagonal energy shield |
| **Railspear Automaton** `railspear` | Spearmen | C | 14 | 36 | 9.8 | 1.1s | 3 | 2.5 | ×0.8 / ×1.3 / ×1.6 | Anti-armour: ×3 against armour and mechs; braced, it stops a mech's charge. | Deployment: Pike Formation. | RPG Team → – | Four-legged walker with a long rail lance |
| **Exo-Trooper** `exo_trooper` | Heavy infantry | U | 10 | 55 | 13.8 | 1.1s | 6 | 2.3 | ×0.6 / ×0.9 / ×1.2 | Jump step: once a battle it hops 3 plots over a battalion to land behind a line. | Dynamic: Combined Arms. | Mechanised Infantry / Shield Squad → – | Power-assisted exosuit with a visor and plasma rifle |
| **Hover Skimmer** `hover_skimmer` | Light cavalry | U | 6 | 48 | 13.8 | 1s | 6 | 4.7 | ×1 / ×1.2 / ×1.5 | Hover: crosses rivers, mud and wire at full speed. | Dynamic: Crossfire. | Recon Jeeps / Attack Helicopter → – | Sleek two-seat skimmer with side guns |
| **Repair Drone Swarm** `repair_drones` | Support | U | 4 | 31 | 3.4 | 1.2s | 1 | 2.5 | ×1.2 / ×1.4 / ×1.8 | Repair: the battalion it Protects regains 3% HP a second; 20% of that battalion's fallen machines get back up after 6 s. | Deployment: In Support. | Combat Medics → – | Cloud of small quad drones with welding arms |
| **Jump Troopers** `jump_troopers` | Elite infantry | R | 6 | 66 | 21.9 | 0.9s | 1 | 2.8 | ×0.8 / ×1.1 / ×1.4 | Drop: starts in the Reserve row and at 8 s lands anywhere within 12 plots, knocking 4 soldiers back. | Dynamic: Breach runner. | Special Forces → – | Jump-pack troopers with energy blades |
| **Railgun Battery** `railgun` | Artillery | R | 2 | 66 | 51.0 | 4s | 22 | 1.4 | ×1.2 / ×1.4 / ×1.8 | Rail shot: hits every soldier along a 10-plot line, losing 10% per soldier hit. | Deployment: Grand Battery. | Rocket Artillery / Cruise Missile Battery → – | Long twin-rail gun on a tracked base |
| **Strider Mech** `strider_mech` | Heavy cavalry | E | 1 | 372 | 43.7 | 1.3s | 6 | 2.5 | ×0.3 / ×0.6 / ×1 | Stomp: every blow knocks back everyone within half a plot; steps over obstacles; mass 6. | Dynamic: Hammer and Anvil. | Main Battle Tank → – | Tall two-legged combat mech with arm cannons |
| **Strike Drone Swarm** `strike_drones` | Skirmishers | C | 10 | 26 | 9.8 | 1.2s | 6 | 4.6 | ×1.1 / ×1.2 / ×1.4 | Swarm: flies; ignores terrain; spreads out so area attacks hit it ×0.5. | Dynamic: Crossfire. | Sniper Team → – | A cloud of small quadcopter drones |
| **Plasma Riflemen** `plasma_riflemen` | Archers | C | 10 | 26 | 9.8 | 1.4s | 9 | 2.5 | ×1 / ×1.3 / ×1.6 | Plasma: its shots burn 10% for 2 s and halve energy shields. | Dynamic: Concentrated Fire. | Assault Riflemen → – | Soldiers in sealed armour with glowing plasma rifles |
| **Clone Infantry** `clone_infantry` | Light infantry | C | 16 | 29 | 9.8 | 0.9s | 1 | 2.9 | ×1 / ×1.2 / ×1.4 | Vat-grown: after the battle 25% of its losses are replaced free. | Dynamic: Pack: +10% per other light infantry within 2 plots (max +30%). | Guerrilla Fighters → – | Identical white-armoured clone troopers |
| **Nanite Engineers** `nanite_engineers` | Engineers | U | 6 | 38 | 6.9 | 1.1s | 1 | 2.3 | ×1 / ×1.2 / ×1.5 | Nanite wall: at deployment grows 3 plots of wall; in battle repairs friendly walls and mechs 3% a second. | Deployment: Siege Escort. | Mine Engineers → – | Engineers with silver nanite clouds round their gauntlets |
| **Phase Knights** `phase_knights` | Royal guard | R | 6 | 80 | 18.2 | 1s | 1 | 2.7 | ×0.6 / ×0.8 / ×1.1 | Phase shift: every 10 s each knight ignores the next blow; on Bodyguard it teleports to the king's side when he is hit. | Dynamic: Royal Guard. | Presidential Guard → – | Shimmering armour that flickers between positions |
| **Titan Walker** `titan_walker` | Siege units | E | 1 | 562 | 54.6 | 2s | 10 | 1.8 | ×0.8 / ×1 / ×1.3 | Titan: steps over battalions and walls; its main gun hits a 1-plot area; mass 8. | Dynamic: Spearhead: infantry directly behind it enter the breaches it opens at once. | Ottoman Great Bombard → – | A tower-tall walker with a city-crushing cannon |
| **Psi Templar** `psi_templar` | Elite infantry | L | 6 | 76 | 25.4 | 0.9s | 4 | 2.8 | ×0.8 / ×1.1 / ×1.4 | Psionic storm: every 12 s a 1.5-plot storm on the densest enemy block; its blades ignore armour. | Dynamic: Duellist: +20% ATK while not flanked. | Special Forces → – | Robed warrior-mystics with psionic blades |

### 6.7 Upgrade lines

Retraining moves a battalion one step along its line to the next age that has a troop (– is skipped). Where a cell
holds two troops the line **branches**: you choose either one when you retrain, and either can retrain into every
troop of the next cell. Age IV is blank because Myth troops Ascend in place.

| Line | I | II | III | IV | V | VI | VII | VIII | IX | X |
|---|---|---|---|---|---|---|---|---|---|---|
| Spear → anti-armour | Bronze Spear Band | Hoplite / Han Ji Halberdier | Fyrd Spearmen | – | Flemish Pikemen / Swiss Halberdiers | Tercio Pikeman / Ashigaru Yari | – | Anti-Tank Team | RPG Team | Railspear Automaton |
| Shield → heavy foot | Bronze Shield-Bearers | Legionary | Shieldmaiden | – | Men-at-Arms / Pavisiers | – | Grenadier / Zulu Impi | Flamethrower Team | Mechanised Infantry / Shield Squad | Exo-Trooper / Shield Automata |
| Bows → guns | Composite Bowmen / Assyrian Archer Pair | Qin Crossbowman / Cretan Archers | Byzantine Toxotai / Tang Crossbowmen | – | Longbowman / Genoese Crossbowman | Arquebusier | Line Infantry / Gatling Gun | Machine-Gun Team | Assault Riflemen | Plasma Riflemen |
| Light foot | Club Band / Khopesh Warriors | Gallic Warband | Viking Raiders | – | Feudal Levy | Privateer Boarder | Voltigeurs | Rifle Squad | Guerrilla Fighters | Clone Infantry |
| Skirmishers | Slingers | Peltast | Francisca Throwers | – | Sherwood Outlaw | Inca Slingers | Rifleman / Minutemen | Bren Gun Team | Sniper Team | Strike Drone Swarm |
| Light horse → air | Chariot Archers | Numidian Javelin Rider | Sasanian Horse Archer | – | Mongol Horse Archer | Reiter Pistoleers | Hussar / Cossacks | Motorcycle Scouts / Dive Bombers | Recon Jeeps / Attack Helicopter | Hover Skimmer |
| Heavy horse → armour | War Chariot / Pharaoh's Golden Chariots | Companion Cavalry / Parthian Cataphract | Knight of the Round Table / Frankish Scara | – | Templar Knight / Mamluk Heavy Cavalry | Conquistador Lancer / Winged Hussars | Cuirassier | Medium Tank / Heavy Tank | Main Battle Tank | Strider Mech |
| Elite | Spartiate Hoplites / Myrmidons | Sacred Band of Carthage | Berserker / The Twelve Peers | – | Keshig Guard | Samurai / Jaguar Warriors | Highland Regiment | Stormtroopers / Commandos | Special Forces | Jump Troopers / Psi Templar |
| Guard | Persian Immortals | Praetorian Guard | Huscarl / Varangian Guard | – | Knights Hospitaller | Janissary | Old Guard | – | Presidential Guard | Phase Knights |
| Artillery | – | Scorpion Ballista | Greek Fire Siphon | – | – | Bombard Battery / Fire Arrow Cart | Field Battery / Horse Artillery | Howitzer Battery / Mortar Team | Rocket Artillery / Cruise Missile Battery | Railgun Battery |
| Siege | Battering Ram | War Elephant | – | – | Trebuchet | Ottoman Great Bombard | – | – | – | Titan Walker |
| Engineers | – | – | – | – | Hussite War Wagon | – | Sapper | Combat Engineers | Mine Engineers | Nanite Engineers |
| Support | Temple Drummers | Roman Medicus | Abbey Monks | – | – | Ship's Surgeon | – | Field Medic | Combat Medics | Repair Drone Swarm |


- **Retrain** (camp screen, between waves): costs `4 + 2 × target age + troops ÷ 20` gold. The battalion keeps its
  troops, Level, stored growth, rolled rarity steps and its plot; it takes the new troop's stats, class, ability and
  model. One retrain per battalion per wave. A retrain may change class (e.g. Arquebusier → Line Infantry is still
  Archers; Tercio Pikeman → Anti-Tank Team stays Spearmen; Hussar → Attack Helicopter stays Light cavalry).
- **Myth troops do not retrain:** they **Ascend** in place for the same price: the same troop at the next age's stat
  tier (×1.14 per stat per step), so a Fire Mage can follow you to the Far Future.
- **Outclassed but useful:** a battalion two or more ages behind the current age gets the **Veteran Cadre** bonus
  (+15% HP, a flat bonus) so old favourites stay playable.

### 6.8 Offers by age
| Source | Current age | Previous age | Next age ("ahead of its time") |
|---|---|---|---|
| Shop Recruit, Attack and Age boosters | 80% | 15% | 5% (Rare or better only) |
| Elite and Mythic boosters | 75% | 15% | 10% |
| Army and boss packs | That army's own troops (captured units, below) | – | – |

- All odds in `tactics.json → offers`. "Current age" is the age of the stage you are about to fight.
- **Myth troops** appear at full odds during Age IV, and afterwards as a 2% **Wonder** slot in Elite and Mythic
  boosters (recommended: it keeps dragons and mages rare and exciting without diluting the era theme).
- **Styles are replaced by ages.** The shop's "Style booster" becomes an **Age booster** (choose current or previous).

### 6.9 A pack from every army (captured enemy units)
Today only a boss stage hands you the beaten army's pack (`DeckRun.finish_wave`, about line 1229: the
`pending.append({"kind": "boss", ...})` sits inside `if W["boss"] != ""`). In v2 **every** won stage gives that
army's own booster. **It replaces the generic free booster** (user decision): the army pack is the only free pack per win,
and your own age's roster troops are sold only in the shop, so gold is how you build your own army.

| Stage won | Pack | Contents | Keep |
|---|---|---|---|
| Any army | **Army pack** (new kind `army`) | 3 cards from that army's six units (its faction skin), rolled on the free-booster rarity odds with at least one Uncommon or better | 1 |
| Boss army | **Boss pack** (bigger, as today) | The boss as a mini-leader with a squadron (as today) + `pack_size` cards, Rare or better | 2 |
| Age-climax boss | Boss pack | As above, plus one guaranteed Legend offer (§6.11) | 2 |
| Endless and the 10 cut armies | Army pack | As any army | 1 |

- Code: in `finish_wave`, the non-boss branch appends `{"kind": "army", "skin": wave, "art": pack art}`;
  `open_pack` handles `army` like `boss` without the leader card and with the lower rarity floor; `RUN.pack`
  gets `army_keep` 1 and `boss_keep` 2. The army pack opens automatically (`has_auto_pack`). The old free booster
  after each wave is removed; the opening starter pack stays so stage 1 is playable.
- So each win gives one free pack of the army you just beat, and gold buys troops of your own age in the shop.
- **What gold is for:** your own roster troops (shop boosters and rerolls; the only source), retraining to a later age,
  deployment-grid expansion and camp improvements. Interest on unspent gold stays, so saving is a choice.
  The Binder gets one page per army, so collecting all 100 armies is a goal of its own.

Captured cards sit alongside the 150 roster troops. Each of an army's six unit types becomes a card with:
- the army's **age** (stat tier, and it counts for that age's set);
- a **classification** from the campaign role (`design/campaign/roster.csv` roles, `campaign.json roles`; table below);
- that class's formations, orders and directional profile, and the army's ability (`abilities.json units`) as its
  battle ability, at most one;
- an **upgrade line:** it can be retrained like any troop into the next age's troops of its class line (it then
  loses its army skin), or kept as it is.

| Campaign role | Class | Campaign role | Class |
|---|---|---|---|
| Melee infantry, Naval infantry, Swarm infantry | Light infantry | Firearms infantry, Ranged infantry, Machine-gun team | Archers |
| Shock infantry, Elite infantry | Elite infantry | Skirmisher, Scout | Skirmishers |
| Shield infantry | Shield infantry | Light, Scout, Ranged cavalry; Aircraft; Recon or Combat drone | Light cavalry |
| Spear infantry, Anti-tank team | Spearmen | Heavy cavalry, Chariot, Armoured vehicle | Heavy cavalry |
| Mechanised infantry, Combat robot | Heavy infantry | Artillery, Air defence, Ranged support | Artillery |
| Engineer, Trap specialist | Engineers | War beast, Heavy combat robot | Siege units |
| Signal, Command, Healing, Logistics support; Relay, Support drone; Support vehicle | Support | Any unit named "Guard" or "Royal Guard" | Royal guard |

**Trophies (Dynamic):** two or more battalions captured from the same army fight +10% against that army's era.

### 6.10 Age sets and cross-age synergies (replace style sets)
Counted by **distinct troops** of one age deployed (the Elder Dragon counts twice):

| Age | 3 troops | 5 troops |
|---|---|---|
| I Ancient Legends | Drilled: formation changes and rank step-ups 20% faster | Bronze Wall: Spearmen may use Shield wall |
| II Classical Empires | Drilled | Manipular: Staggered for heavy and shield infantry |
| III The Age of Legends | Drilled | Sworn: your battalions never count as Isolated within 4 plots of the king |
| IV The Age of Myth | Drilled | Ley Lines: ability cooldowns −20% |
| V Medieval Warfare | Drilled | Chivalry: heavy cavalry reforms after a charge in 4 s |
| VI Exploration and Gunpowder | Drilled | Pike and Shot: every Spearmen battalion covers adjacent shooters (as the Tercio Pikeman) |
| VII Revolution and Empire | Drilled | Volley Fire: Archers' first volley at contact range ×1.5 |
| VIII The World Wars | Drilled | Combined Arms needs 2 classes, not 3 |
| IX Cold War and Modern | Drilled | Air Cover: your Light cavalry fliers are hit at ×0.7 |
| X The Far Future | Drilled | Networked: Concentrated Fire counts every battalion in range of the target |

Cross-age (Dynamic): **Veteran Cadre** (§6.7), **Combined Arms** (3 classes within 4 plots: +10%), **Old and New**
(an older-age battalion directly behind a current-age one: the front one steps up its ranks 25% faster).

### 6.11 Legends (War Council: 2 slots, +1 at ages 3, 6 and 9; small numbers, big rules)
| Legend | Age | Rule |
|---|---|---|
| Leonidas, The Hot Gates | I | Spearmen may use Shield wall; your Shield walls on Hold cannot be Broken in (a Break-in becomes Held) |
| Hannibal, Cannae | II | Crescent for all infantry; an enemy battalion in contact with two of yours counts as Encircled |
| Sun Tzu, The Art of War | II | +1 Re-order every battle (recon is free for everyone now) |
| King Arthur, The Round Table | III | Heavy cavalry may take Protect and Bodyguard; the king's aura is 50% wider |
| Merlin, The Sleeping Wizard | IV | The first of your battalions to be destroyed each battle returns once at 40% strength |
| Genghis Khan, The Tumen | V | Light cavalry may Charge; Flank routes go 2 plots wider; feigned retreats mark for +30% (stacking with the Mongol Horse Archer) |
| Oda Nobunaga, Three-Rank Volley | VI | Archers in Staggered shoot with three ranks (fire rate ×1.3) |
| Napoleon, La Grande Batterie | VII | Grand Battery needs only side-by-side artillery of any kind and adds +1 more range; infantry Column impact ×1.5 |
| John Monash, Combined Arms | VIII | Tanks and mechs shield infantry within 3 plots behind them (×0.6 ranged); Combined Arms needs 2 classes |
| Võ Nguyên Giáp, Tunnel War | IX | One battalion may deploy hidden anywhere in your half and appears when an enemy comes within 4 plots |
| The Orbital Command | X | Call Reserves gains +1 charge and reserves land anywhere in your half |

Legends come from Legend boosters (shop, from stage 20), the age-climax boss pack (one guaranteed offer) and 1% of
Mythic boosters. **Manuals** stay as shop consumables, one per class: level 1 a rule (e.g. Manual of the Shield:
front arc +15°), level 2 +5% HP and ATK for that class, level 3 a second rule (Shield walls wheel twice as fast).

### 6.12 Migration of today's 87 recruits and saves
Rules: a recruit maps to the troop of the same role in its style's new age; **cut styles** (Undead, the Warband, and
the Space Marine and Construct player cards that became Far Future troops or enemies) map by role as listed. The
mapped card keeps its troops, merges and growth, and takes `max(its rolled rarity, the new troop's base rarity)`.
**Economy cards** have no troop: in a running save they are sold for 1.5 × their sell value (the Dragon's Hoard also
gives one Legend booster). Their perks (interest, rerolls, extra cards) move to the Town's Treasury upgrades.

| Old style | Old ids → new ids |
|---|---|
| Militia | pitchfork_brawler → club_band; militia_spear → spear_band; militia_archer → assyrian_archers; village_priest → temple_drummers |
| Cadets | cadet_brawler → grenadier; cadet → line_infantry; cadet_marksman → green_rifle; drill_sergeant → old_guard |
| Legion | gladiator → gallic_warband; legionary → legionary; pilum_thrower → peltast; signifer → roman_medicus |
| Terracotta | clay_brawler → legionary; terracotta_spear → hoplite; terracotta_xbow → qin_crossbow; kiln_master → scorpion |
| Knights | mace_brother → men_at_arms; knight → round_table_knight; crossbow_squire → longbowman; herald → hospitallers |
| Vikings | berserker → berserker; shieldmaiden → shieldmaiden; axe_thrower → francisca_throwers; skald → huscarl |
| Samurai | sumo → privateer; samurai → samurai; yumi_archer → arquebusier; taiko_drummer → ships_surgeon |
| Pirates | buccaneer → privateer; cutlass_pirate → privateer; musket_pirate → arquebusier; shanty_singer → ships_surgeon |
| Marines | cqb_marine → shield_squad; bayonet_marine → mech_infantry; marine_sniper → sniper; field_medic → field_medic |
| Space Marines | assault_marine → jump_troopers; space_marine → exo_trooper; heavy_bolter → plasma_riflemen; chaplain → phase_knights |
| Constructs | golem → earth_shaper; clockwork → railspear; ballista_auto → railgun; tinker → repair_drones |
| Arcane | battle_monk → abbey_monks; spellblade → spellblade; fire_mage → fire_mage; enchanter → enchanter |
| Dragons | whelp → scaleguard; drake_rider → drake_rider; fire_drake → fire_mage; dragon_priest → enchanter; elder_dragon → elder_dragon |
| Beasts | wolf_pack → war_wolves; boar_rider → war_mammoth; cave_bear → cave_bear; beast_hunter → beastmaster; beastmaster → beastmaster |
| Undead (cut) | skeleton → rune_warden; ghoul → cave_bear; skeleton_archer → apprentice; necromancer → enchanter |
| Warband (cut) | blade_goblin → club_band; shield_husk → shield_bearers; bog_spear → spear_band; grave_marshal → hoplite; bone_archer → composite_bowmen; ash_hexer → apprentice; storm_harrier → slingers; warhorn_caller, banner_wight, bone_chirurgeon → temple_drummers |
| Economy (all 15) | tax_collector, recruiting_officer, quartermaster, imperial_potter, royal_treasurer, raider_chief, rice_merchant, treasure_hunter, logistics_officer, forge_master, alchemist, grave_robber, dragon_hoard, gear_mint, trapper → sold (refund) |

- **Saves:** `DeckRun` gets a `REC_ALIASES` table (old id → new id) applied on load, like `TownRules.FID_ALIASES`.
- **Binder:** recruit slots are re-keyed by the same table. Slots whose card no longer exists (economy cards, cut
  Undead and Warband art) move to a **Retired** page: shown, counted as collected, never offered again.
- **Stage numbers** shift (§6.5): a `STAGE_REMAP` (old → new) rewrites `journal.stages`, `conquered`, `beaten`, the
  Binder's `boss_fid_stage`, the heroes and the globe; cut stages are kept as Endless territories already won.

### 6.13 How they counter each other
Read across: the row class against the column class. **+** wins clearly, **=** depends on position, **−** loses.

| vs → | Inf (light/heavy) | Shield | Spear | Archers/Skirm | Light cav | Heavy cav | Artillery | Elite/Guard | Siege |
|---|---|---|---|---|---|---|---|---|---|
| Light infantry | = | − | = | + | − | − | + | − | + |
| Heavy infantry | + | = | + | + | = | − | + | = | = |
| Shield infantry | = | = | = | + (front) | + | = | − | = | − |
| Spearmen | − | = | = | − | + | + (braced) | − | − | + (braced) |
| Archers | = (screened) | − | + | = | − | − | = | = | = |
| Skirmishers | + | − | + | = | − | − | + | − | = |
| Light cavalry | + (flank) | − (front) / + (rear) | − | + | = | − | + | − | = |
| Heavy cavalry | + | = (front) / + (side) | − (braced) | + | + | = | + | = | − |
| Artillery | + | + | + | = | − | − | = | = | + (structures) |
| Elite / Royal guard | + | = | + | = | + | = | − | = | − |
| Siege units | + | + | − (braced) | = | − | = | − | = | = |

### 6.14 Art and model workload
150 troops need 150 3D models (with Hero-tier clips) and 150 card pictures, plus 11 Legend cards.

| What exists | Count | Reuse |
|---|---|---|
| Today's recruit models and card art | 87 recruits | The migration table (§6.12) maps most of them onto a roster troop; their models and art carry over directly or with a re-dress (about 50) |
| Enemy army models (`design/models3d/factions/`) | 100 armies × 6 units | Many roster troops have an enemy twin of the same age and role (Immortals, Praetorians, Janissaries, Zulu Impi, Winged Hussars ...); a recolour and new heraldry makes a player version |
| The Blender kit (`design/models3d/kit.py`, `parts/`) | Shared bodies, armour and weapons | New troops are assembled from parts, not modelled from scratch |

**Phasing** (D3 for models, D4 for card art; §15):
1. **Wave 1: Ages I–III and the Age of Myth** (60 troops). These are the troops a new run meets first, and the Myth
   troops reuse today's Dragon, Arcane and Beast parts.
2. **Wave 2: Ages V–VII** (45 troops).
3. **Wave 3: Ages VIII–X** (45 troops). Vehicles (tanks, helicopters, mechs) need the most new work.

Until a troop's model is done it fights as a **stand-in**: the enemy faction model of the same age and role, tinted in
the player's colours, with a placeholder card (the card frame, the class icon and the troop's name). The roster,
stats and abilities can ship before the art.

---

## 7. Synergies and the tally

**In plain words:** synergies are bonuses for putting the right troops in the right places. There are two kinds, and
the game always says which is which. A **deployment synergy** is earned on the grid before the battle and lasts the
whole fight. A **dynamic synergy** switches on and off during the battle, depending on where your battalions actually
are and who they are fighting. The bonuses are small and capped. Most of them change *what a battalion does* rather
than multiplying its numbers.

### 7.1 The two kinds
| | Deployment synergy ("Array") | Dynamic synergy |
|---|---|---|
| Decided | On the deployment grid when you press Fight | Re-checked by the battalion sim at 10 Hz during the battle |
| Lasts | The whole battle, even if the shape later breaks | Only while the condition holds |
| Shown while planning | A solid outline round the battalions, with its name tag ("PIKE FORMATION") | A dashed outline with "if…" ("PROTECTED ARCHERS: while the screen holds") |
| Shown in battle | A small fixed icon on the battalion plates | The icon glows while active and greys out when lost; a toast the first time it switches off |
| In the debrief | Damage it added or prevented | **Uptime** (the % of contact time it was active), plus damage added or prevented |
| In the Might bar | Counted | Counted as if active, with a hatched segment ("if it holds") |

### 7.2 The twelve battlefield synergies (the brief's list)
Plots are grid plots; "adjacent" means sharing an edge. Every number lives in `tactics.json → synergies`.

| # | Synergy | Kind | Condition | Effect | Troop doc source |
|---|---|---|---|---|---|
| 1 | **Shield Wall** | Deployment | ≥ 2 Shield infantry battalions in Shield wall formation, adjacent in one row, facing the same way | The seam between them cannot be breached; each has frontal damage taken ×0.9 (on top of the formation) | F1 Shield Wall, F2 Testudo |
| 2 | **Pike Formation** | Deployment | A Spearmen battalion directly behind another Spearmen battalion | Rank 2 of the front battalion strikes over rank 1; braced stability ×(`brace_mult` + 0.5) against cavalry and beasts | F3 Pike Hedge |
| 3 | **Protected Archers** | Dynamic | An Archer or Skirmisher battalion with a friendly melee footprint crossing the line to every enemy battalion within 300 px | Shoots over the screen; ranged damage taken ×0.7; never Exposed | F5 Screened Fire |
| 4 | **Hammer and Anvil** | Dynamic | A cavalry battalion makes contact with an enemy battalion already in contact with friendly infantry | Charge impact ×1.25; its duellists use the target's side or rear arc even if it hits the front | – |
| 5 | **Royal Guard** | Dynamic | A Royal guard, Shield or Heavy infantry battalion within 3 plots of the king | The king takes ×0.8 damage; the battalion intercepts any enemy battalion that comes within `bg_r` of the king, as if on Bodyguard | – |
| 6 | **Crossfire** | Dynamic | Two ranged battalions hit the same enemy battalion from directions ≥ 60° apart | Both deal ×1.2; the target counts as Flanked against ranged fire (no frontal shield block) | – |
| 7 | **Combined Arms** | Dynamic | 3 different classes within 4 plots of each other, all in contact or in range | +10% damage for each of them (2 classes with the World Wars age set or Monash) | F9 (support part) |
| 8 | **Layered Defence** | Deployment | Two friendly rows of ≥ 2 battalions each, the second 1–3 plots behind the first | The second row reacts to any breach in the first as a Reserve trigger (it steps into the gap); the front row's rank step-up is 25% faster | F4 Battle Line |
| 9 | **Spear Screen** | Deployment | A Spearmen battalion beside (left or right of) an Archer, Skirmisher or Artillery battalion | Free Intercept: it cuts off any cavalry or beast battalion aiming at its ward within 120 px, then returns | – |
| 10 | **Siege Escort** | Deployment | An infantry battalion directly in front of an Artillery or Siege battalion | The escorted battalion is never Isolated or Exposed; enemy melee aiming at it must first pass the escort | F8 Battery (escort part) |
| 11 | **Concentrated Fire** | Dynamic | ≥ 3 ranged battalions on the same enemy battalion | +15% damage, and the target's stability ×0.8 (it Breaks in more easily) | F11 Ley Line (retired) |
| 12 | **Countercharge** | Deployment | A cavalry battalion directly behind a Shield, Spearmen or Heavy infantry battalion | Countercharge order allowed even for heavy cavalry; impact ×1.25 when it hits an enemy that is in contact with the battalion in front | F7 Wings |

Two more **Arrays** from the troop doc stay because they make shapes worth building:

| Array | Kind | Condition | Effect | Source |
|---|---|---|---|---|
| **Battle Line** | Deployment | ≥ 4 infantry battalions contiguous in one row, all in Line | No breach can open at the seams between them; +5% damage each | F4 |
| **Grand Battery** | Deployment | ≥ 2 Artillery battalions side by side in the back two rows | +1 range band (`range_band` 40 px); the first salvo is simultaneous (a single big impact beat) | F8 |

### 7.3 What happens to the troop doc's engine
The troop doc's tally was built for a battle with no positions. Most of it becomes battlefield rules:

| Troop doc | v2 |
|---|---|
| F1 Shield Wall, F2 Testudo | Shield wall is a **formation** (§4); the synergy is #1; Testudo becomes the Legionary's ability (Shield wall that also blocks ranged from above) |
| F3 Pike Hedge | Synergy #2 Pike Formation; bracing is a physical rule (§2.7) |
| F4 Battle Line | The Battle Line Array; Layered Defence (#8) |
| F5 Screened Fire / F5b Exposed | Protected Archers (#3) / the Exposed rule (§2.8), not a synergy |
| F6 Wedge | A **formation** (§4) |
| F7 Wings | The Flank orders (§5) and Countercharge (#12) |
| F8 Battery | The Grand Battery Array and Siege Escort (#10) |
| F9 In Support | Support class aura: a Support battalion directly behind a melee battalion doubles its effect on that battalion |
| F10 Pack | The War Wolves' ability (Myth age): +5% damage per touching Beast battalion, max +15% |
| F11 Ley Line | The Age of Myth set bonus (§6.10) |
| F12 Drill Line | The "Drilled" age-set tier (§6.10) |
| 15 tags and doctrines | **Removed.** The 14 classifications (§6.4) are the only labels; class counts feed Combined Arms and Manuals |
| Style sets | **Age sets** (§6.10) |
| Alliances | **Cross-age synergies** (§6.10: Veteran Cadre, Combined Arms, Old and New) |
| Retriggers, copies, the ×12 soft cap | **Removed.** Rule-benders replace them (§6.11) |
| Growth (Cadets, Unmoved, Saga, Raise) | Kept only as troop abilities that are rules (e.g. the Viking Berserker's fury), never as run-long scaling stacks |

### 7.4 The tally (smaller)
Played on the board after you press Fight, as today (`DeckScreen._draw_tally`, skippable), in four steps:

| Step | What | Colour |
|---|---|---|
| 1 Troops | Troops × per-troop ATK and HP from card, age, rarity and Level | White, blue troop chip |
| 2 Adds | Flat adds: Veteran Cadre, Manual level 2, age sets, Town buildings | Green / cyan |
| 3 Multipliers | Deployment synergies and Arrays, the king's aura preview. **The product per stat is capped at ×2.0** (`tally_cap`) | Gold |
| 4 Behaviours | Chips for rules a battalion gained: "Braced vs cavalry", "Shoots over", "Free Intercept", Legend rules | Purple chips, no numbers |

- Dynamic synergies are not multiplied in; they show as dashed "if it holds" chips.
- **The Might bar** (Army vs Enemy) stays, labelled **"Strength, not a prediction"**: position and orders decide
  more than Might (§14 tests that a 0.7 Might army with a good deployment beats a poorly deployed 1.0 army).

---

## 8. Anti-quantity: Command, cost, space, congestion, reserves

**In plain words:** you can own many more battalions than you can field. How many you field is limited by your
Command, big guns cost double, the field has limited space, packed blobs get in each other's way and get shelled,
and a few battalions can wait in reserve. So the question is never "how many", it is "which ones, where".

### 8.1 The limits
| Limit | Rule | Numbers (`tactics.json → command`) |
|---|---|---|
| **Command** | Total cost of battalions on the field (reserves included) | Start **8**; +1 for each age-climax boss beaten (9 → up to 17); Muster Tents (Town building, 3 levels) +1 each → **20** at most |
| **Battalion cost** | Per class | 1 for most; **2 for Artillery and Siege units**; Legends 0 (War Council) |
| **Owned** | The bench | Unlimited cards; you choose what to field each wave (brief §11: specialised armies per encounter) |
| **Space** | Footprints on the 20 × 10 grid may not overlap (§3.2) | Square 2 × 2, Wedge 3 × 2 … 20 battalions fill about half of your half |
| **Reserve slots** | Battalions placed in the reserve strip enter when triggered (§5 Reserve) or called (§11) | 2, rising to 3 at Age IV and 4 at Age VII (`reserve_slots`) |
| **Soldiers drawn** | `soldier_cap` 600 (Low) / 900 (High) for the whole field | `per` = troops per soldier, as today's `cap_ally`; bigger armies have heavier soldiers, not more |

### 8.2 Why blobs lose
| Mechanism | Rule |
|---|---|
| Congestion | §2.8: over `congest_density` per cell from ≥ 2 battalions → speed ×0.6, attack rate ×0.8, area damage ×1.5; the event is named in the debrief |
| Frontage | Only the front rank duels (§2.5). A deep block of 4 battalions behind one another fights with one battalion's width |
| Area damage | Artillery, boss blasts and grenades hit every soldier in the radius (no target cap), so damage scales with density. Loose halves it |
| Pathing | Friendly footprints are costly ground: a battalion stuck behind a slow one waits or paths round |
| Counters | §6.13: 6 heavy cavalry into braced spears lose to 3 spearmen |
| Formation needs | Square needs 6 soldiers, Wedge 4; under-strength battalions fall back to Line |

### 8.3 Persistent casualties (brief §12; today's systems kept)
- **Kept exactly:** losses persist between waves; the after-wave heal is `heal_k` = `economy.heal` 0.5 × (1 + 0.1 ×
  Recovery rank) of last losses; **Rest** heals a further 25% of last losses and gives the next enemy +10% troops;
  a wiped battalion is removed, as today.
- **New on the field:** a depleted battalion has fewer soldiers, so its **line is narrower** (files shrink first; ranks
  stay at ≥ 3 until `min_soldiers`). Its footprint shrinks with it, which can open gaps in a Battle Line or break an
  Array; the planning board shows that with a red seam before you press Fight.
- **Formation fallback:** under `min_soldiers` a battalion can no longer form Square (6) or Wedge / Crescent (4).
- **Merge** (as today): two copies of the same troop merge at camp; the merged battalion keeps the higher Level.
- **Debrief hint:** "Your left spear battalion is at 40%: the Pike Formation behind it will not hold next wave."

---

## 9. Enemy design: 100 armies and 47 bosses

**In plain words:** every enemy army now has a battle plan, not just bigger numbers: where its battalions stand,
in what formation, with what orders. Early armies just walk at you; later ones hide reserves, feign retreats, guard
their commander and pour into the gaps you leave. Recon shows you the problem; the right deployment solves it.

### 9.1 Doctrine levels (how clever the enemy is)
Enemy battalions use the same orders, formations and rules as yours (§4, §5). The doctrine level limits which ones
the generator may use and how the enemy commander reacts.

| Level | Ages | What the enemy may do |
|---|---|---|
| **L0** | I | Advance and Hold only; target Nearest; one formation for the whole army; no reserves |
| **L1** | II, III | One special order per army (Flank, Skirmish or Charge); braced spears; target Ranged or Weakest |
| **L2** | IV, V, VI | Two special orders; 1 Reserve battalion; uses terrain posts (high ground, bridge ends, walls); Protect for its shooters |
| **L3** | VII, VIII | Reserves held back (in plain view; recon says when they come); feigned retreat (Skirmish then Countercharge); Focus commander; Intercept |
| **L4** | IX, X | Everything; the enemy commander re-orders one battalion every 30 s (§9.2); feeds reserves into breaches; spreads out against your artillery |

Boss stages are one level higher (at most L4). The levels come from `enemy_plans.json → doctrine` and can be tuned
per stage.

### 9.2 The enemy commander
- Every enemy army has a **commander**: the boss on boss stages, otherwise a captain placed in the rearmost Royal
  guard or Heavy battalion (a Hero-tier model, §2.11).
- It projects the same aura as your king (`aura_r` 90 px, +25% damage), holds the reserves and, at L4, spends
  re-orders.
- **Killing it is not an instant win** (a wave is still won only when the enemy army is destroyed, as today): its aura goes out, its hidden reserves
  appear at once with Advance, and every enemy battalion falls back to Advance with target Nearest. That is a strong
  but not decisive reward for Focus commander or a flank ride.
- Recon threat card: "Commander behind a Royal guard (2 battalions on Bodyguard)".

### 9.3 The 100 armies (new numbering; one plan each)
Generated by `tools/build_enemy_plans.py` (new; §9.5). **Layout** is the `formations.json` template, **AI** the
doctrine level, **Problem** the army's tactic line from `roster.csv`, **Enemy plan** the orders it deploys with,
**Counter** the deployment recon suggests (shown on the threat card after the first loss, never before).

| New | Old | Army | Age | Layout | AI | Problem | Enemy plan | Counter | Boss |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | Neanderthal Tribe | I | mob | L0 | Pack hunters exploit isolated targets | All Advance in a mob; the bear and the hunters Flank toward isolated battalions | Shield wall or Line centre on Hold, Staggered archers behind, artillery on the densest block | – |
| 2 | 2 | Bronze Age Tribe | I | line | L0 | Stone slingers outrange primitive melee | Slingers Skirmish behind a thin brawler screen on Hold; the bear Advances | Close fast: Shield wall or Loose advance; light cavalry Hunt ranged round a wing | – |
| 3 | 3 | Trojan Army | I | phalanx | L1 | Chariots emerge through a single breached gate | Shield line Holds the gate; chariots Charge out through it once you are engaged | Siege and artillery on the wall, Column through the gate, Shield wall against the defenders' fire | Hector |
| 4 | 4 | Hittite Empire | I | line | L0 | Heavy chariots sweep the unguarded flank | Infantry Holds a line; heavy chariots Flank left round your open wing | Spearmen on Hold facing the open wing, a Countercharge or Intercept battalion behind them | – |
| 5 | 5 | Achaean Army | I | phalanx | L1 | Myrmidon spear wedge opens a champion duel | Myrmidon wedge Charges your strongest block; archers Skirmish; chariot guard Bodyguards Achilles | Never charge its front: pin it, shoot it, flank it with cavalry; Wedge only into a breach | Achilles |
| 6 | 6 | Egyptian New Kingdom | I | line | L0 | Archers pin troops before chariot drive-bys | Archers Skirmish to pin you; chariots Flank both wings and drive by | Spearmen on Hold facing the open wing, a Countercharge or Intercept battalion behind them | – |
| 7 | 7 | Eastern Zhou Warbands | I | checker | L1 | False retreat reveals hidden archer line | The front line falls back (Skirmish) to draw you in; a hidden archer line on Reserve opens up | Keep your own Reserve; win one wing before their reserves land | Sun Tzu |
| 8 | 8 | Neo-Assyrian Empire | I | line | L0 | Siege engineers target strongest lane | Assault line Advances; siege engineers on Hold target your strongest lane | Loose formations, spread out; light cavalry Hunt ranged on the guns | – |
| 9 | 10 | Spartan Army | I | phalanx | L1 | Narrow front forces shieldwall engagement | Phalanx 8 deep in Shield wall Holds the pass; champions Countercharge any breach | Never charge its front: pin it, shoot it, flank it with cavalry; Wedge only into a breach | Leonidas |
| 10 | 11 | Neo-Babylonian Empire | I | line | L0 | Rotating spear lines preserve shield frontage | Rotating spear lines on Hold keep a fresh shield frontage; archers on the walls Skirmish | Never charge its front: pin it, shoot it, flank it with cavalry; Wedge only into a breach | – |
| 11 | 12 | Achaemenid Persian Empire | I | line | L1 | Immortals enter in disciplined reserves | Line Holds; the Immortals wait on Reserve and enter in two disciplined waves | Keep your own Reserve; win one wing before their reserves land | Xerxes I |
| 12 | 13 | Greek City-State Coalition | II | phalanx | L1 | Hoplites advance in compact blocks | Hoplite blocks Advance in Shield wall; skirmishers Skirmish ahead | Never charge its front: pin it, shoot it, flank it with cavalry; Wedge only into a breach | – |
| 13 | 14 | Macedonian Empire | II | phalanx | L2 | Phalanx pins targets for companion flank | Phalanx Holds and pins; Companion cavalry Flank right into your side (hammer and anvil) | Refuse both wings (Square or Crescent at the ends), keep a Reserve, do not overextend the centre | Alexander the Great |
| 14 | 15 | Qin Dynasty | II | line | L2 | Crossbow volleys synchronise with spear ranks | Crossbow ranks volley (Staggered) behind spear ranks on Hold | Close fast: Shield wall or Loose advance; light cavalry Hunt ranged round a wing | Qin Shi Huang |
| 15 | 16 | Mauryan Empire | II | line | L1 | Elephant charges split a defensive line | War elephants Charge to split your line; infantry Advances into the gaps | Spearmen braced in Line, Layered defence; countercharge their spent cavalry | – |
| 16 | 18 | Carthaginian Army | II | crescent | L2 | Centre yields while cavalry closes both sides | Centre yields (Hold, Crescent); cavalry Flank both wings to close the ring | Refuse both wings (Square or Crescent at the ends), keep a Reserve, do not overextend the centre | Hannibal Barca |
| 17 | 19 | Gallic Confederation | II | wedge | L1 | Charging warriors gain momentum across open ground | Warriors in Wedge Charge across open ground; skirmishers Skirmish | Spearmen braced in Line, Layered defence; countercharge their spent cavalry | – |
| 18 | 20 | Roman Republic | II | checker | L2 | Testudo shifts into pilum volleys | Testudo Advances under fire, then switches to pilum volleys at short range | Never charge its front: pin it, shoot it, flank it with cavalry; Wedge only into a breach | Julius Caesar |
| 19 | 21 | Han Dynasty | II | line | L1 | Crossbow screen protects fast elite horsemen | Crossbow screen Holds; elite horse Flank behind it | Close fast: Shield wall or Loose advance; light cavalry Hunt ranged round a wing | – |
| 20 | 22 | Numidian Kingdom | II | skirmish | L1 | Javelin riders kite spear formations | Javelin riders Skirmish (kite) your spear blocks; heavy horse waits on Reserve | Close fast: Shield wall or Loose advance; light cavalry Hunt ranged round a wing | – |
| 21 | 23 | Ptolemaic Royal Guard | II | phalanx | L1 | Guard lines protect the palace signal posts | Guard lines Hold round the palace signal posts (support); chariots Countercharge | A flank force on Focus commander while the centre Holds and pins the guard | – |
| 22 | 24 | Ptolemaic Egypt | II | line | L2 | River crossings and court guard reserves | River line Holds the crossing; court guard Reserve counterattacks at the quay | Keep your own Reserve; win one wing before their reserves land | Cleopatra |
| 23 | 25 | Northern Wei Army | III | horns | L2 | Cavalry hides among withdrawing infantry | Infantry withdraws (Skirmish); hidden cavalry on Reserve Flanks when you follow | Keep your own Reserve; win one wing before their reserves land | Mulan |
| 24 | 27 | Camelot | III | wedge | L2 | Knights mutually defend an oath banner | Knights Bodyguard Arthur's banner in Square; archers Skirmish | A flank force on Focus commander while the centre Holds and pins the guard | King Arthur |
| 25 | 29 | Knights Errant | III | skirmish | L1 | Independent champions seek your strongest unit | Independent champions each Focus your strongest battalion | Concentrated fire and Crossfire on one block at a time; spearmen screen the shooters | – |
| 26 | 30 | Round Table Champions | III | wedge | L2 | Lancelot isolates a frontline champion | Lancelot Focuses your front champion; knights Charge in Wedge behind him | Concentrated fire and Crossfire on one block at a time; spearmen screen the shooters | Lancelot |
| 27 | 31 | Eastern Roman Empire | III | checker | L1 | Skutatoi hold while bucellarii countercharge | Skutatoi Hold in Shield wall; bucellarii Countercharge your attackers | Never charge its front: pin it, shoot it, flank it with cavalry; Wedge only into a breach | – |
| 28 | 32 | Frankish Marches | III | line | L1 | Frankish cavalry joins after infantry contact | Infantry Advances first; cavalry on Reserve joins after contact on the wing | Spearmen on Hold facing the open wing, a Countercharge or Intercept battalion behind them | – |
| 29 | 33 | Carolingian Empire | III | wedge | L2 | Imperial banners sustain two reinforcing blocks | Two blocks under imperial banners; the second on Reserve reinforces the first | Keep your own Reserve; win one wing before their reserves land | Charlemagne |
| 30 | 34 | Viking Great Heathen Army | III | line | L1 | Berserkers grow stronger as lines collapse | Berserkers Charge and grow stronger as your lines collapse; shield wall follows | Shield wall or Line centre on Hold, Staggered archers behind, artillery on the densest block | – |
| 31 | 35 | Viking Kingsguard | III | wedge | L2 | Axemen land on alternating flanks | Axemen land and Flank on alternating wings; Ragnar Bodyguarded by huscarls | Spearmen on Hold facing the open wing, a Countercharge or Intercept battalion behind them | Ragnar Lothbrok |
| 32 | new | Beast Horde | IV | horde | L2 | War packs probe for isolated battalions and flank | Wolves and hunting cats Flank both wings toward isolated battalions; bears Charge the centre | Spearmen on Hold facing the open wing, a Countercharge or Intercept battalion behind them | – |
| 33 | new | Wyvern Riders | IV | swarm | L2 | Flyers ignore the front line and dive on archers | Wyverns fly over your line on Hunt ranged; crag spearmen Hold the aerie | Archers or air defence on Hold with Protect escorts; Loose to cut dive and strafe damage | – |
| 34 | new | The Fae Court | IV | checker | L3 | Glamoured battalions show only within 150 px | Glamoured thorn knights hidden on Reserve; pipers draw you forward; stag riders Flank | Scout to reveal hidden units; Reserve and Intercept to answer pop-ups; protect the guns | The Thorn Queen |
| 35 | new | Elemental Host | IV | line | L2 | Elementals reform near their binding obelisks | Obelisks (support) Hold; elementals Advance and reform near them until the obelisks fall | Hunt ranged or Focus the relay and support units first; Crossfire | – |
| 36 | new | Wizard Conclave | IV | phalanx | L3 | Battle mages bombard behind barriers and blink away | Rune wardens raise barriers on Hold; mages Skirmish and blink back when engaged | Loose against blasts; fast troops Hunt ranged on the casters; Engineers or siege on the wards | Archmage Morvane |
| 37 | new | Orc Warhost | IV | mob | L2 | Huge numbers on war drums; congestion cuts both ways | Massed grunts Advance in a dense mob; wolf riders Flank; trolls Charge breaches | Shield wall or Line centre on Hold, Staggered archers behind, artillery on the densest block | – |
| 38 | new | Giants of the Peaks | IV | wedge | L3 | Few huge giants shatter shield walls | Giants Charge (Shatter on most walls); boulder slingers Skirmish; goat riders Flank | Spearmen braced in Line, Layered defence; countercharge their spent cavalry | Hrungnir, the Jotun King |
| 39 | new | Necromancer Legion | IV | line | L2 | The fallen rise for the enemy unless the field is held | Skeleton line Holds; necromancers raise your dead; death knights Countercharge | Keep your own Reserve; win one wing before their reserves land | – |
| 40 | new | Dragon Brood | IV | swarm | L3 | Drakes burn dense blocks from the air | Drakes fly and burn the densest block; kobold spears Hold; cultists Protect the brood | Archers or air defence on Hold with Protect escorts; Loose to cut dive and strafe damage | Ashfang the Elder Dragon |
| 41 | new | The Sorcerer King | IV | square | L3 | A living wall; the king teleports reserves into breaches | Obsidian guard Squares Bodyguard the king; reserves teleport to any breach in his line | A flank force on Focus commander while the centre Holds and pins the guard | The Sorcerer King Malakar |
| 42 | 36 | Norman Advance Guard | V | line | L2 | Norman horses attack the open wing | Norman horse Flank the open wing; archers Skirmish ahead of the shield line | Spearmen on Hold facing the open wing, a Countercharge or Intercept battalion behind them | – |
| 43 | 37 | Norman Conquest | V | line | L3 | Feigned cavalry withdrawal pulls troops from cover | Cavalry feigns retreat (Skirmish) to pull you off the ridge; archers Skirmish | Keep your own Reserve; win one wing before their reserves land | William the Conqueror |
| 44 | 38 | Holy Roman Empire | V | column | L2 | Imperial guards defend a narrow crossing | Imperial guards Hold the bridge in Shield wall; crossbows behind | Siege and artillery on the wall, Column through the gate, Shield wall against the defenders' fire | – |
| 45 | 39 | Knights Templar | V | wedge | L2 | Templar cavalry launch a disciplined push | Templar cavalry Charge in Wedge; infantry follows on Advance | Spearmen braced in Line, Layered defence; countercharge their spent cavalry | – |
| 46 | 40 | Crusader Army | V | square | L3 | Heavy cavalry charges through a marked lane | Heavy cavalry Charges down one marked lane; trebuchet on Hold behind | Spearmen braced in Line, Layered defence; countercharge their spent cavalry | Richard the Lionheart |
| 47 | 41 | Ayyubid Sultanate | V | crescent | L2 | Mounted archers keep moving beyond spear range | Mounted archers Skirmish beyond spear reach; spear line Holds | Close fast: Shield wall or Loose advance; light cavalry Hunt ranged round a wing | – |
| 48 | 42 | Sherwood Outlaws | V | skirmish | L3 | Longbowmen attack from disguised tree lines | Longbowmen hidden in trees (ambush) on Hold; outlaws Flank when you advance | Scout to reveal hidden units; Reserve and Intercept to answer pop-ups; protect the guns | Robin Hood |
| 49 | 43 | Mongol Vanguard | V | swarm | L2 | Horse archers orbit beyond reach | Horse archers orbit on Skirmish; spear screen Holds | Close fast: Shield wall or Loose advance; light cavalry Hunt ranged round a wing | – |
| 50 | 44 | Mongol Empire | V | horns | L3 | Horse archers and cavalry execute a mobile encirclement | Tumen: horse archers Skirmish the front while lancers Flank both wings to encircle | Refuse both wings (Square or Crescent at the ends), keep a Reserve, do not overextend the centre | Genghis Khan |
| 51 | 45 | English Medieval Army | V | line | L3 | Stakes and longbow volleys defend a muddy lane | Stakes and longbows on Hold on a muddy lane; men-at-arms Countercharge | Siege and artillery on the wall, Column through the gate, Shield wall against the defenders' fire | Henry V |
| 52 | 47 | Inca Empire | VI | column | L2 | High ground lengthens slinger range | Slingers on the terraces Skirmish from high ground; infantry Holds below | Close fast: Shield wall or Loose advance; light cavalry Hunt ranged round a wing | – |
| 53 | 48 | Tudor England | VI | line | L3 | Powder wagons feed slow devastating cannons | Cannon batteries on Hold fed by powder wagons; pikes Protect them | Loose formations, spread out; light cavalry Hunt ranged on the guns | Henry VIII |
| 54 | 49 | Aztec Empire | VI | wedge | L2 | Jaguar warriors pressure weakened targets | Jaguar warriors Advance on Weakest target; slingers Skirmish | Shield wall or Line centre on Hold, Staggered archers behind, artillery on the densest block | – |
| 55 | 50 | Spanish Conquistadors | VI | tercio | L3 | Conquistador pike-and-shot supported by allied warriors | Pike-and-shot Square Holds; lancers Countercharge; allied warriors Advance | Never charge its front: pin it, shoot it, flank it with cavalry; Wedge only into a breach | Hernán Cortés |
| 56 | 51 | Ottoman Empire | VI | crescent | L2 | Janissary volleys protect heavy guns | Janissary volleys Protect the great guns on Hold | Loose formations, spread out; light cavalry Hunt ranged on the guns | – |
| 57 | 52 | Elizabethan Fleet | VI | line | L3 | Ship-borne fire and royal militia contest the landing | Ship fire sweeps lanes; militia Holds the beach line | Stay out of the broadside lanes; Shield wall at the boarding point | Elizabeth I |
| 58 | 53 | Oda Clan | VI | line | L2 | Matchlock volley fires behind spear wall | Matchlocks volley (Staggered) behind a spear wall on Hold | Close fast: Shield wall or Loose advance; light cavalry Hunt ranged round a wing | – |
| 59 | 55 | Tokugawa Clan | VI | crescent | L3 | Reserve samurai enter when ashigaru standards fall | Ashigaru Advance; reserve samurai enter when the ashigaru standards fall | Keep your own Reserve; win one wing before their reserves land | Tokugawa Ieyasu |
| 60 | 56 | Caribbean Privateers | VI | skirmish | L2 | Smokescreens hide boarding cutlass units | Smokescreens hide cutlass boarders (hidden Reserve) who Charge your guns | Stay out of the broadside lanes; Shield wall at the boarding point | – |
| 61 | 57 | Blackbeard's Fleet | VI | line | L3 | Smoke clouds precede a mass boarding attack | Smoke, then a mass boarding Charge at one point; cannon on Hold | Stay out of the broadside lanes; Shield wall at the boarding point | Blackbeard |
| 62 | 58 | Prussian Army | VII | line | L3 | Line infantry fire in timed ranks | Line infantry Advances in an oblique Line, firing by ranks; cavalry on the strong wing | Close fast: Shield wall or Loose advance; light cavalry Hunt ranged round a wing | – |
| 63 | 59 | Continental Army | VII | skirmish | L4 | Militia retreat then rally behind regulars | Militia Skirmishes then falls back behind regulars on Hold; Washington Bodyguarded | Keep your own Reserve; win one wing before their reserves land | George Washington |
| 64 | 60 | French Grande Armée | VII | column | L4 | Artillery prepares a push by the Imperial Guard | Grand battery on Hold softens; Imperial Guard Advances in Column at the weak point | Loose formations, spread out; light cavalry Hunt ranged on the guns | Napoleon Bonaparte |
| 65 | 61 | Russian Empire | VII | square | L3 | Cossacks harass while grenadiers advance | Cossacks Skirmish and Flank; grenadiers Advance in Column | Spearmen on Hold facing the open wing, a Countercharge or Intercept battalion behind them | – |
| 66 | 62 | French Naval Escort | VII | line | L3 | Frigate guns protect a boarding team | Frigates screen the transports with broadsides on Hold; marines Charge from the boats once you close | Stay out of the broadside lanes; Shield wall at the boarding point | – |
| 67 | 63 | Royal Navy | VII | line | L4 | Crossfire broadsides sweep two sea lanes | Two broadside lanes of crossfire; marines Hold the deck | Stay out of the broadside lanes; Shield wall at the boarding point | Horatio Nelson |
| 68 | 64 | British Army | VII | square | L3 | Redcoats punish frontal approaches | Redcoat squares on Hold punish frontal approaches; light cavalry Intercepts | Never charge its front: pin it, shoot it, flank it with cavalry; Wedge only into a breach | – |
| 69 | 65 | Anglo-Allied Army | VII | line | L4 | Hidden riflemen fire after crest is crossed | Riflemen hidden behind the crest on Hold fire after you cross it | Close fast: Shield wall or Loose advance; light cavalry Hunt ranged round a wing | Duke of Wellington |
| 70 | 66 | Zulu Kingdom | VII | horns | L3 | Fast impi wings envelop a stationary centre | Horns of the buffalo: chest Holds, fast impi wings Flank both sides, loins on Reserve | Refuse both wings (Square or Crescent at the ends), keep a Reserve, do not overextend the centre | – |
| 71 | 68 | Union High Command | VII | line | L4 | Reinforcements arrive unless railway signals fall | Rail reinforcements arrive on Reserve unless the signal posts (support) fall | Keep your own Reserve; win one wing before their reserves land | Abraham Lincoln |
| 72 | 69 | Western Front Trenches | VIII | trench | L3 | Artillery forces movement between cover pockets | Artillery on Hold forces you between cover; machine guns on Hold | Loose formations, spread out; light cavalry Hunt ranged on the guns | – |
| 73 | 70 | Imperial Flying Corps | VIII | swarm | L4 | Biplane strafing runs alternate with ground squadron waves | Biplanes strafe in waves (fly, Flank); infantry Holds the airfield | Archers or air defence on Hold with Protect escorts; Loose to cut dive and strafe damage | The Red Baron |
| 74 | 72 | German Wehrmacht | VIII | trench | L4 | Armour advances according to bunker radio orders | Armour Advances to bunker orders; machine guns Hold the line | Anti-tank spearmen in front on Hold, engineers' obstacles, artillery on the columns | Adolf Hitler |
| 75 | 73 | British Expeditionary Force | VIII | line | L3 | Anti-tank infantry hold behind dug-in riflemen | Anti-tank infantry Hold behind dug-in riflemen; one tank on Reserve | Anti-tank spearmen in front on Hold, engineers' obstacles, artillery on the columns | – |
| 76 | 74 | RAF Air Defence | VIII | skirmish | L3 | Radar-guided aircraft force movement into shelter | Radar-guided aircraft dive on your densest block; air defence and engineers Hold | Archers or air defence on Hold with Protect escorts; Loose to cut dive and strafe damage | – |
| 77 | 75 | British Wartime Command | VIII | trench | L4 | Radar stations summon fighter interceptors | Radar stations call fighter interceptors (Reserve) while bunkers Hold | Archers or air defence on Hold with Protect escorts; Loose to cut dive and strafe damage | Winston Churchill |
| 78 | 76 | Eastern Front Assault | VIII | skirmish | L3 | Tanks move through rubble while snipers cover streets | Tanks Advance through rubble; snipers Skirmish from hidden posts | Scout to reveal hidden units; Reserve and Intercept to answer pop-ups; protect the guns | – |
| 79 | 77 | Soviet Red Army | VIII | armour | L4 | Layered armoured reserves deploy after timed signals | Layered armoured reserves deploy in timed waves behind a rifle line | Keep your own Reserve; win one wing before their reserves land | Joseph Stalin |
| 80 | 78 | Allied Landing Forces | VIII | trench | L3 | Landing craft unload infantry behind naval bombardment | Landing craft unload behind a naval bombardment; bunkers Hold the bluff | Siege and artillery on the wall, Column through the gate, Shield wall against the defenders' fire | – |
| 81 | 79 | Allied Supreme Headquarters | VIII | armour | L4 | Combined-arms reserves converge on designated targets | Combined-arms reserves converge on one designated target | Anti-tank spearmen in front on Hold, engineers' obstacles, artillery on the columns | Dwight D. Eisenhower |
| 82 | 80 | Chinese Revolutionary Army | IX | skirmish | L4 | Mobile columns hide behind ridges and disrupt supplies | Mobile columns hide behind ridges (hidden), Flank your supply of reserves | Scout to reveal hidden units; Reserve and Intercept to answer pop-ups; protect the guns | Mao Zedong |
| 83 | 81 | Korean Border Forces | IX | trench | L4 | High-ground artillery supports dug-in riflemen | Border infantry Hold a ridge line of trenches; mortars Skirmish behind; a reserve Countercharges any breach | Layered defence: two lines, no gaps between battalions, a Reserve behind each wing | – |
| 84 | 83 | Korean People's Army | IX | horns | L4 | Tanks advance under coordinated artillery signals | Human wave Advances under artillery; tanks Charge where it breaks through | Shield wall or Line centre on Hold, Staggered archers behind, artillery on the densest block | Kim Il-sung |
| 85 | 84 | Cuban Revolutionary Front | IX | skirmish | L4 | Rebels use concealed paths to relocate their firing line | Rebels relocate their firing line between concealed paths (hidden, Skirmish) | Scout to reveal hidden units; Reserve and Intercept to answer pop-ups; protect the guns | – |
| 86 | 85 | Cuban Revolutionary Army | IX | line | L4 | Ambushers emerge after supply truck feints | Ambushers emerge on Reserve after a supply-truck feint | Scout to reveal hidden units; Reserve and Intercept to answer pop-ups; protect the guns | Fidel Castro |
| 87 | 86 | Viet Minh Forces | IX | trench | L4 | Camouflaged riflemen guard concealed logistics | Camouflaged riflemen guard concealed logistics on Hold; engineers mine the approach | Scout to reveal hidden units; Reserve and Intercept to answer pop-ups; protect the guns | – |
| 88 | 88 | North Vietnamese Command | IX | armour | L4 | Tunnel network redeploys infantry between lanes | Tunnels redeploy infantry between lanes (hidden Reserve pops up behind you) | Scout to reveal hidden units; Reserve and Intercept to answer pop-ups; protect the guns | Ho Chi Minh |
| 89 | 89 | Iraqi Republican Guard | IX | armour | L4 | Armoured reserves advance through dust and smoke | Armoured reserves Advance through dust and smoke; air defence Holds | Anti-tank spearmen in front on Hold, engineers' obstacles, artillery on the columns | – |
| 90 | 90 | Iraqi High Command | IX | trench | L4 | Defensive artillery follows active command relays | Bunkers and defensive artillery on Hold follow command relays (support) | Siege and artillery on the wall, Column through the gate, Shield wall against the defenders' fire | Saddam Hussein |
| 91 | 91 | Cybernetic Legion | X | swarm | L4 | Recon drones mark targets for augmented infantry | Recon drones mark targets (+damage) for augmented infantry on Advance | Hunt ranged or Focus the relay and support units first; Crossfire | – |
| 92 | 92 | Void Marine Chapter | X | column | L4 | Drop pods deep-strike elite squads behind your line | Void marines Advance in Column; assault squads deep-strike from Reserve behind your shooters; the dreadnought Charges | Concentrated fire and Crossfire on one block at a time; spearmen screen the shooters | – |
| 93 | 93 | Genetic Supremacy | X | horns | L4 | Gene hounds leap over screens into backline | Gene hounds leap screens (fly) to Hunt ranged; shock infantry Advances | Shield wall or Line centre on Hold, Staggered archers behind, artillery on the densest block | – |
| 94 | 94 | Martian Dominion | X | phalanx | L4 | Hover tanks fire while moving over obstacles | Martian phalanx Holds; hover tanks fire while moving on the flanks | Never charge its front: pin it, shoot it, flank it with cavalry; Wedge only into a breach | – |
| 95 | 95 | Solar Empire | X | checker | L4 | Plasma columns rotate around an energy core | Plasma columns rotate round an energy core (support) that Emperor Sol draws on | Hunt ranged or Focus the relay and support units first; Crossfire | Emperor Sol |
| 96 | 96 | Nanite Collective | X | swarm | L4 | Assembler drones replicate unless interrupted | Assembler drones replicate unless their support is killed; swarm Advances | Kill the replicating support first (Hunt ranged); Shield wall and artillery against the swarm | – |
| 97 | 97 | Interstellar Expedition | X | column | L4 | Orbital drones designate artillery strikes | Orbital drones designate targets for artillery strikes; columns Advance behind | Loose formations, spread out; light cavalry Hunt ranged on the guns | – |
| 98 | 98 | Extraterrestrial Hive | X | horns | L4 | Swarm units protect regenerating brood nodes | Swarm Protects regenerating brood nodes (support) on Hold | Kill the replicating support first (Hunt ranged); Shield wall and artillery against the swarm | – |
| 99 | 99 | Chronological Order | X | square | L4 | Temporal units repeat their last attack pattern | Temporal units repeat their last attack pattern; squares Hold | Keep your own Reserve; win one wing before their reserves land | – |
| 100 | 100 | Galactic Machine Empire | X | wedge | L4 | Titan robots protect a self-repairing command core | Titan robots Bodyguard a self-repairing command core; machine spearhead Charges | A flank force on Focus commander while the centre Holds and pins the guard | Omega |

### 9.4 Bosses (42 historical, 5 new in the Age of Myth)
Every boss keeps its two animated abilities and its ultimate from `abilities.json` (art, sound and telegraph
unchanged). In v2 the ultimate also has a **battle rule**: what it does to formations, so it is a tactical problem
rather than a damage spike. Bosses fire the ultimate every `boss_ult_t` (30 s, 22 s at L4), with a 1.5 s telegraph
drawn on the ground. Every boss stands in a Royal guard battalion on Bodyguard (a Square at L3+). The rule families:

| Family | Rule | Answer |
|---|---|---|
| Breakthrough | A telegraphed lane charge, impact ×2 | Braced Spearmen or a Square stop it; anything else is Shattered |
| Bombardment | 3 telegraphed blasts on your densest battalions | Loose formation, spacing, no Square |
| Arrow storm | A volley zone on your ranged or densest block | Shield wall facing it (×0.4), Protected Archers |
| Fortress | The guard closes to Shield wall or Square for 12 s; cannot be Broken in | Wait it out with ranged; flank it |
| Rally | The enemy aura doubles for 10 s; its lines step up at once | Hold the Line (§11); don't charge into it |
| Ambush | A hidden reserve (2 battalions) appears on your weakest flank | Reserve and Intercept, Spear Screen |

| Stage | Boss | Army | Abilities today | Ultimate today | v2 battle rule (the ultimate) |
|---|---|---|---|---|---|
| 3 | Hector | Trojan Army | scythe_run, spear_hurl | troy_chariots | Breakthrough: a telegraphed lane charge with impact ×2; braced Spearmen or a Square stop it, anything else is Shattered |
| 5 | Achilles | Achaean Army | leap_strike, spear_hurl | myrmidon_wrath | Breakthrough: a telegraphed lane charge with impact ×2; braced Spearmen or a Square stop it, anything else is Shattered |
| 7 | Sun Tzu | Eastern Zhou Warbands | arrow_storm, war_drums | hidden_archers | Ambush: a hidden reserve (2 battalions) appears on your weakest flank; Intercept and Reserve answer it |
| 9 | Leonidas | Spartan Army | testudo, spear_hurl | this_is_sparta | Rally: the enemy commander's aura doubles for 10 s and its line steps up ranks at once |
| 11 | Xerxes I | Achaemenid Persian Empire | arrow_storm, war_drums | blot_out_sun | Arrow storm: a 1.5 s telegraphed volley zone on your ranged or densest block (Shield wall facing it ×0.4) |
| 13 | Alexander the Great | Macedonian Empire | phalanx_push, javelin_volley | hammer_anvil | Breakthrough: a telegraphed lane charge with impact ×2; braced Spearmen or a Square stop it, anything else is Shattered |
| 14 | Qin Shi Huang | Qin Dynasty | crossbow_volley, war_drums | terracotta_volley | Arrow storm: a 1.5 s telegraphed volley zone on your ranged or densest block (Shield wall facing it ×0.4) |
| 16 | Hannibal Barca | Carthaginian Army | elephant_trample, javelin_volley | elephant_stampede | Breakthrough: a telegraphed lane charge with impact ×2; braced Spearmen or a Square stop it, anything else is Shattered |
| 18 | Julius Caesar | Roman Republic | pilum_volley, testudo | pila_testudo | Fortress: the guard closes to Shield wall / Square for 12 s (ranged ×0.4, cannot be Broken in) |
| 22 | Cleopatra | Ptolemaic Egypt | greek_fire, holy_light | fire_on_the_nile | Arrow storm: a 1.5 s telegraphed volley zone on your ranged or densest block (Shield wall facing it ×0.4) |
| 23 | Mulan | Northern Wei Army | fire_arrows, horse_feint | fire_arrow_storm | Arrow storm: a 1.5 s telegraphed volley zone on your ranged or densest block (Shield wall facing it ×0.4) |
| 24 | King Arthur | Camelot | lance_charge, holy_banner | excalibur | Breakthrough: a telegraphed lane charge with impact ×2; braced Spearmen or a Square stop it, anything else is Shattered |
| 26 | Lancelot | Round Table Champions | lance_charge, war_cry | knights_charge | Breakthrough: a telegraphed lane charge with impact ×2; braced Spearmen or a Square stop it, anything else is Shattered |
| 29 | Charlemagne | Carolingian Empire | holy_banner, lance_charge | divine_light | Rally: the enemy commander's aura doubles for 10 s and its line steps up ranks at once |
| 31 | Ragnar Lothbrok | Viking Kingsguard | berserker_rage, axe_throw | berserker_fury | Rally: the enemy commander's aura doubles for 10 s and its line steps up ranks at once |
| 34 | **The Thorn Queen** (new) | The Fae Court | glamour_veil, thorn_lash | wild_hunt | Wild Hunt: every Fae battalion turns invisible for 6 s and re-forms on your flank; Scout reveal or a Hold line counters |
| 36 | **Archmage Morvane** (new) | Wizard Conclave | arcane_bolt, blink | meteor_swarm | Meteor Swarm: 5 telegraphed blasts walk down your line from one wing (Loose halves; reserves dodge it) |
| 38 | **Hrungnir, the Jotun King** (new) | Giants of the Peaks | boulder_throw, ground_slam | avalanche | Avalanche: a lane 2 plots wide Shatters anything not braced; spears on Hold reduce it to Break-in |
| 40 | **Ashfang the Elder Dragon** (new) | Dragon Brood | fire_breath, wing_buffet | inferno | Inferno: flies over and burns a 3-plot strip; burning battalions take damage until they move |
| 41 | **The Sorcerer King Malakar** (new) | The Sorcerer King | hex_bolt, dark_ward | shadow_gate | Shadow Gate: teleports his reserve into your deepest breach; kill the Warlocks (support) to close the gates |
| 43 | William the Conqueror | Norman Conquest | lance_charge, arrow_storm | hastings_arrows | Arrow storm: a 1.5 s telegraphed volley zone on your ranged or densest block (Shield wall facing it ×0.4) |
| 46 | Richard the Lionheart | Crusader Army | trebuchet_stone, lance_charge | lionheart_trebuchets | Bombardment: 3 telegraphed blasts on your densest battalions (Loose halves; spread out) |
| 48 | Robin Hood | Sherwood Outlaws | longbow_rain, snare_traps | sherwood_rain | Arrow storm: a 1.5 s telegraphed volley zone on your ranged or densest block (Shield wall facing it ×0.4) |
| 50 | Genghis Khan | Mongol Empire | horse_feint, fire_arrows | steppe_storm | Breakthrough: a telegraphed lane charge with impact ×2; braced Spearmen or a Square stop it, anything else is Shattered |
| 51 | Henry V | English Medieval Army | longbow_rain, holy_banner | agincourt | Arrow storm: a 1.5 s telegraphed volley zone on your ranged or densest block (Shield wall facing it ×0.4) |
| 53 | Henry VIII | Tudor England | cannon_skip, musket_volley | great_guns | Bombardment: 3 telegraphed blasts on your densest battalions (Loose halves; spread out) |
| 55 | Hernán Cortés | Spanish Conquistadors | musket_volley, lance_charge | cannon_and_steel | Breakthrough: a telegraphed lane charge with impact ×2; braced Spearmen or a Square stop it, anything else is Shattered |
| 57 | Elizabeth I | Elizabethan Fleet | cannon_skip, musket_volley | fireships | Ambush: a hidden reserve (2 battalions) appears on your weakest flank; Intercept and Reserve answer it |
| 59 | Tokugawa Ieyasu | Tokugawa Clan | samurai_dash, musket_volley | nagashino | Breakthrough: a telegraphed lane charge with impact ×2; braced Spearmen or a Square stop it, anything else is Shattered |
| 61 | Blackbeard | Blackbeard's Fleet | boarding_hooks, grenadier_lob | broadside | Bombardment: 3 telegraphed blasts on your densest battalions (Loose halves; spread out) |
| 63 | George Washington | Continental Army | musket_volley, rally_banner | continental_volley | Arrow storm: a 1.5 s telegraphed volley zone on your ranged or densest block (Shield wall facing it ×0.4) |
| 64 | Napoleon Bonaparte | French Grande Armée | cannon_skip, grapeshot | grand_battery | Bombardment: 3 telegraphed blasts on your densest battalions (Loose halves; spread out) |
| 67 | Horatio Nelson | Royal Navy | grapeshot, boarding_hooks | trafalgar | Bombardment: 3 telegraphed blasts on your densest battalions (Loose halves; spread out) |
| 69 | Duke of Wellington | Anglo-Allied Army | square_glint, musket_volley | hold_the_square | Fortress: the guard closes to Shield wall / Square for 12 s (ranged ×0.4, cannot be Broken in) |
| 71 | Abraham Lincoln | Union High Command | musket_volley, cannon_skip | union_guns | Bombardment: 3 telegraphed blasts on your densest battalions (Loose halves; spread out) |
| 73 | The Red Baron | Imperial Flying Corps | mg_sweep, flak_barrage | red_baron | Breakthrough: a telegraphed lane charge with impact ×2; braced Spearmen or a Square stop it, anything else is Shattered |
| 74 | Adolf Hitler | German Wehrmacht | tank_shell, mg_sweep | blitzkrieg | Breakthrough: a telegraphed lane charge with impact ×2; braced Spearmen or a Square stop it, anything else is Shattered |
| 77 | Winston Churchill | British Wartime Command | mg_sweep, artillery_barrage | finest_hour | Rally: the enemy commander's aura doubles for 10 s and its line steps up ranks at once |
| 79 | Joseph Stalin | Soviet Red Army | tank_shell, mg_sweep | katyusha_storm | Bombardment: 3 telegraphed blasts on your densest battalions (Loose halves; spread out) |
| 81 | Dwight D. Eisenhower | Allied Supreme Headquarters | paratroopers, tank_shell | d_day | Ambush: a hidden reserve (2 battalions) appears on your weakest flank; Intercept and Reserve answer it |
| 82 | Mao Zedong | Chinese Revolutionary Army | mortar_salvo, mg_sweep | massed_artillery | Bombardment: 3 telegraphed blasts on your densest battalions (Loose halves; spread out) |
| 84 | Kim Il-sung | Korean People's Army | mortar_salvo, rpg | nuke | Bombardment: 3 telegraphed blasts on your densest battalions (Loose halves; spread out) |
| 86 | Fidel Castro | Cuban Revolutionary Army | jungle_traps, rpg | missile_crisis | Bombardment: 3 telegraphed blasts on your densest battalions (Loose halves; spread out) |
| 88 | Ho Chi Minh | North Vietnamese Command | jungle_traps, mortar_salvo | jungle_ambush | Ambush: a hidden reserve (2 battalions) appears on your weakest flank; Intercept and Reserve answer it |
| 90 | Saddam Hussein | Iraqi High Command | tank_shell, guided_missile | scud_storm | Bombardment: 3 telegraphed blasts on your densest battalions (Loose halves; spread out) |
| 95 | Emperor Sol | Solar Empire | solar_beam, hex_shield | solar_lance | Breakthrough: a telegraphed lane charge with impact ×2; braced Spearmen or a Square stop it, anything else is Shattered |
| 100 | Omega | Galactic Machine Empire | railgun, drone_swarm | orbital_strike | Bombardment: 3 telegraphed blasts on your densest battalions (Loose halves; spread out) |

### 9.5 Data: `data/deck/enemy_plans.json`
Built by `tools/build_enemy_plans.py` from `design/campaign/roster.csv` (armies, units, formation, tactic) plus a
plans table in the script (the plan column above); never hand-edited.

```json
{
  "version": 1,
  "stage_remap": {"1": 1, "10": 9, "36": 42, "68": 71, "88": 88},
  "stages": {
    "42": {
      "army": "Norman Advance Guard", "age": 5, "doctrine": 2, "layout": "line",
      "commander": {"kind": "captain", "battalion": 4},
      "battalions": [
        {"unit": "norman_knights", "slot": "left", "formation": "wedge", "order": "flank_left",
         "target": "ranged", "engagement": "press"},
        {"unit": "norman_archers", "slot": "front", "formation": "staggered", "order": "skirmish",
         "target": "nearest", "engagement": "hold"},
        {"unit": "norman_spears", "slot": "centre", "formation": "shield_wall", "order": "hold",
         "target": "nearest", "engagement": "hold", "hidden": false}
      ],
      "threats": ["cavalry_wing_left", "ranged_screen"],
      "boss_rule": null
    }
  }
}
```

- `DeckRun.start_wave` reads the plan instead of today's `tactic` text; `Formations` still turns `layout` into slots.
- **Strength** stays on today's normaliser (troop doc §6.1: per-stage Might target ±15%; bosses +25%, age climax +15%).
  Doctrine, not numbers, makes later armies harder.

---

## 10. Terrain

**In plain words:** today the battlefields only look different. In v2 each kind of ground does one clear thing:
hills help archers, rivers and bridges funnel attacks, forests hide and slow, walls protect. Terrain is shown on the
recon screen so you can plan around it, and it arrives in three steps so each one can be tested.

### 10.1 What exists today
- `data/deck/battlefields.json` (written by `tools/build_battlefields.py`): **10 scenarios** used by the 100 stages:
  fortress 18, river_crossing 16, high_ground 11, valley 9, beach_landing 9, mountain_pass 9, open_plain 8, ridge 8,
  plateau 7, ruined_city 5. Each has a `rise` (enemy-side height 0–3.8) and a title.
- **Forts** on 34 stages: stone 12, palisade 5, earthwork 5, trench 5, energy 4, bunker 3.
- All of it is **visual only**: heights, walls, rivers and props are drawn, and props block the 16 px grid of
  `DeckMap`, but no rule reads them.

### 10.2 The nine terrain types
| Terrain | Rule (numbers in `tactics.json → terrain`) | Recon overlay | Scenarios | Phase |
|---|---|---|---|---|
| **Open plains** | No cost; cavalry speed ×1.1 and charges prime after 40 px instead of 60 | None (the default) | open_plain, most fields | T1 |
| **Narrow passages** | Cliffs impassable; a battalion wider than the passage must take Column or stop; a battalion holding the mouth cannot be flanked | Hatched cliffs, width label ("2 plots") | mountain_pass, valley, plateau ramp | T1 |
| **Rivers** | Impassable except at fords; wading speed ×0.4, no bracing and no charge while in water; damage taken in water ×1.2 | Blue water, ford chevrons | river_crossing, beach_landing (surf) | T1 |
| **Bridges** | A 1-plot passage: contact frontage = bridge width; Hold at the bridge end is braced on the front | Bridge outline, frontage tick | river_crossing | T1 |
| **High ground** | Rise ≥ 1.5: ranged on it +1 range band and ×1.15 damage; uphill charge impact ×0.8; downhill ×1.2 | Contour shading with ▲ | high_ground, ridge, plateau | T2 |
| **Fortifications** | Walls, palisades, trenches and bunkers are footprints with HP (Siege, Artillery and Engineers damage them); defenders behind take ranged ×0.5 and frontal melee ×0.7; gates are passages; energy walls block all ranged until broken | Wall outlines with HP bars | fortress + the 34 fort stages | T2 |
| **Forests** | Move cost 2; cavalry only in Column or Loose; battalions inside are Loose and hidden until an enemy comes within 2 plots; ranged into a forest ×0.7 | Tree clumps, an eye-slash icon | valley sides, high_ground edges | T3 |
| **Mud** | Move cost 3 (speed ×0.5); no charge primes in mud; stability ×0.8 | Brown patches | beach_landing sand, river banks, Western Front trenches | T3 |
| **Urban** | Rubble cells blocked; streets 2 plots wide; Line wider than 3 files becomes Column; ranged range ×0.7 | Street grid | ruined_city | T3 |

- Each stage's terrain layout is generated per stage by `tools/build_battlefields.py` (a seed per stage, features per
  scenario) and written to `battlefields.json → stages[n].features`. The nav grid (§2.9) reads it.
- The Myth age adds 10 arenas (§6.5): crag aerie and obsidian citadel (fortifications), moonlit glade (forest),
  volcanic rift (impassable lava, as cliffs), the others plain or high ground.
- **Rule of the brief:** no terrain only for looks. A stage whose layout gives no rule a job is regenerated.

---

## 11. The commander

**In plain words:** you still play the king exactly as today: you walk him, fight with him, block, parry and dodge,
and your retinue answers Rally, Charge, Hold and Retreat. New: four big battlefield commands with a few charges each
battle, so you can fix one mistake or time one big moment, but you cannot micromanage. The king's aura is the only
morale-like rule left: soldiers near him fight harder.

### 11.1 Kept exactly
| Control | Desktop | Touch |
|---|---|---|
| Move | WASD / arrows | Left stick |
| Attack (3-hit combo) / charged sweep | Left click / hold | Sword / hold |
| Block, parry | Right click (parry: just before a hit) | Block |
| Dodge | Space | Dodge |
| Retinue: Rally, Charge, Hold, Retreat | 1, 2, 3, 4 | Bottom row |
| Gear abilities | Q, E | Gear buttons |
| Town abilities, king classes (Warlord, Marshal, Ranger, Priest …), Pause | as today | as today |

### 11.2 The aura (the only survivor of morale)
- Friendly soldiers within `aura_r` (90 px, from `action.json → morale.aura_r`) deal +25% damage (`aura_dmg`).
  King classes scale it as today (Marshal ×1.6 radius, ×1.3 strength).
- It moves to `tactics.json → commander.aura` when the `morale` block is deleted (§2.13).
- The enemy commander has the same aura (§9.2).

### 11.3 The four commands
Shown as four glass buttons with charge pips in the Slim Tactical HUD; keys **5, 6, 7, 8**; a 15 s shared cooldown
between commands (`cmd_gap`). The Marshal's `cmd_cd` makes it 25% shorter. Charges refill every battle.

| Command | Charges | What it does | Limits |
|---|---|---|---|
| **Re-order** | 2 | Tap a battalion, then pick a new order, formation or target from its order card (§3.3) | The battalion pays the formation change time and, if engaged, the disengage free hit (§5.1) |
| **Call Reserves** | 1 (+1 with The Orbital Command) | Every reserve battalion enters now, at the edge you choose (left, centre, right) | Only battalions in the reserve strip |
| **Hold the Line** | 1 | For 8 s every battalion within 3 plots of the king braces: frontal damage taken ×0.7 and cannot be Broken in | The battalions stop moving for the duration |
| **Rally to the Standard** | 1 | Battalions in the aura close ranks at once: gaps fill, Loose battalions re-form their formation, displaced soldiers recover | Does not heal; no effect on battalions in contact on 3+ arcs (Encircled) |

- **Not a morale system:** nothing here stops fleeing, because nothing flees. Rally is physical reforming.
- **King safety:** the king is a battalion of one for contact and arcs; Royal Guard (#5) and Bodyguard protect him.
  If he falls, the run is lost, as today (`DeckField`: "If the king falls, all is lost").

---

## 12. Post-battle tactical analysis

**In plain words:** after every battle a short report tells you *why* you won or lost, in plain sentences ("Enemy
cavalry broke through your right flank at 0:42 and reached your archers"), with a small map of where it happened and
one or two tips for next time.

### 12.1 What is logged (`scripts/battle/tactical_log.gd`, at 10 Hz with the battalion sim)
| Per battalion | How |
|---|---|
| Damage dealt and taken, split by arc (front / side / rear) and by source (melee, ranged, area, charge) | Summed in `damage()` by the defender's arc |
| Damage prevented | Blocks + arc reductions + formation and synergy reductions, measured as (damage before − after) |
| Casualties and kills | `_kill` events |
| Time in contact, time idle (alive, not in contact, not shooting, no path progress) | Battalion state |
| Distance moved; time Congested, Isolated, Overextended, Exposed | §2.8 flags |
| Synergy uptime and the damage each synergy added or prevented | §7 |
| Charges: impact, outcome, soldiers displaced | §2.7 events |
| King: damage dealt and taken, commands used, time in aura per battalion | Commander events |
| Field snapshots | Every 2 s: centre, facing and strength of every battalion (about 40 × 4 floats), for the mini-map |

### 12.2 Event detection rules
Each rule fires once per battalion per `event_cd` (10 s) and gets an **impact score** (damage involved + 50 per
soldier lost), used to pick the top 3 for the verdict.

| Event | Rule | Sentence |
|---|---|---|
| `flank_penetrated` | An enemy battalion makes contact on a side or rear arc of a friendly battalion in the outer third of your line | "Enemy {class} penetrated your {side} flank at {t}." |
| `line_collapsed` | §2.8 Collapse on a front-row battalion; then count your ranged/support battalions that become Exposed within 10 s | "Your front line collapsed at {t}, exposing {n} ranged battalions." |
| `breach` | §2.8 Breach | "{enemy} broke into {battalion}." |
| `isolated` | Isolated for ≥ 3 s while in contact | "{battalion} was cut off from support." |
| `congestion` | Congested for ≥ 4 s, or a battalion idle ≥ 8 s with blocked path | "{n} battalions could not reach the fight because of congestion." |
| `interception` | A friendly Intercept, Spear Screen, Protect or Bodyguard battalion makes contact with an enemy whose target was another friendly battalion | "{battalion} intercepted {enemy} before it reached {ward}." |
| `guard_saved_king` | As interception, with the king as the ward | "Your royal guard intercepted an attack on the king." |
| `charge_stopped` / `charge_shattered` | §2.7 outcomes | "{battalion} stopped the {enemy} charge." / "{enemy} shattered {battalion}." |
| `encircled` | §2.8 | "{battalion} was surrounded." |
| `overextended` | §2.8, ≥ 3 s | "{battalion} pushed too far ahead of the line." |
| `reserve_saved` | A reserve battalion makes contact within 5 s of a breach and the breach closes | "Your reserve sealed the breach at {t}." |
| `underperformed` | Damage dealt < 40% of its Might share and idle > 50% of the battle | "{battalion} barely fought." |
| `synergy_lost` | A dynamic synergy active at contact goes off for > 10 s | "Protected Archers ended when the screen fell at {t}." |

### 12.3 The debrief screen (War Table skin, after the existing win/lose banner)
1. **Verdict:** one line ("Won: your shield wall held the centre while the cavalry turned their left") built from
   the top 3 events by impact.
2. **Mini-map replay:** the 2 s snapshots as a scrub bar with event pins; tap a pin to jump.
3. **Battalion table:** damage dealt / taken / prevented, casualties, contact time; red for underperformers.
4. **Synergies:** each with uptime and its damage added or prevented.
5. **Tips** (at most 2, from a rule table keyed by event): `flank_penetrated` → "Put a spear battalion on the {side}
   end, or refuse the flank with a Crescent." Tips never suggest buying anything.
6. The numbers also feed the run journal (`journal.stages[n].analysis`, 3 top events only).

---

## 13. Configurable numbers: `data/deck/tactics.json`

**In plain words:** every number in this design lives in one file, so balancing never needs code changes. It is
written by a new `tools/build_tactics.py` (the CLAUDE.md rule: data comes from the scripts in `tools/`).

```json
{
  "version": 1,
  "sim": {"sim_hz": 20, "battalion_hz": 10, "max_steps": 4, "hit_stop_ms": [60, 120],
          "soldier_cap": {"low": 600, "high": 900}},
  "contact": {"duel_slots_per_defender": 2, "duel_slots_flanked": 3, "step_up_t": 0.6, "queue_gap": 0.9,
              "friend_gap_px": 2, "loose_grid_px": 16, "loose_neighbours": 6},
  "arcs": {"front_deg": 60, "rear_deg": 120, "side_mult": 1.3, "rear_mult": 1.6, "side_block": 0.5, "rear_block": 0.0},
  "charge": {"charge_mult": {"cavalry": 1.5, "infantry": 1.25}, "charge_run": 60, "v_ref": 120,
             "arc_factor": {"front": 1.0, "side": 0.6, "rear": 0.4}, "brace_mult": 3.0, "brace_dmg": 2.5,
             "lance_k": 1.6, "stun_t": 0.5, "stopped_stun_t": 1.0, "fling_max": 6, "shatter_loose_t": 4.0,
             "mass": {"light_cav": 1.6, "heavy_cav": 3.0, "beast": 4.0, "armour": 5.0, "elite": 1.3, "heavy_inf": 1.2, "default": 1.0},
             "stability": {"shield": 3.0, "spear": 2.5, "heavy_inf": 2.0, "royal_guard": 2.5, "elite": 1.8,
                           "light_inf": 1.2, "ranged": 0.8, "artillery": 0.6, "support": 0.6}},
  "integrity": {"close_ranks_t": 1.5, "breach_files": 2, "collapse_frac": 0.25, "support_r": 90,
                "congest_density": 14, "congest_speed": 0.6, "congest_rate": 0.8, "congest_aoe": 1.5,
                "overext_r": 160, "overext_mult": 0.2},
  "nav": {"cell_px": 32, "replan_hz": 1, "flow_t": 0.5, "flow_cells_per_frame": 2000,
          "cost": {"open": 1, "forest": 2, "mud": 3, "river": 6, "ford": 1, "friend": 8}},
  "render": {"rank_hz": 15, "far_hz": 7.5, "turn_rate": 9, "walk_deadzone": 6, "dyn_res": [0.67, 0.75]},
  "formations": {"line": {"speed": 1.0, "turn": 40, "dmg": [1.0, 1.3, 1.6], "stability": 1.0, "impact": 1.0, "aoe": 1.0}},
  "formation_rules": {"change_t": 2.5, "min_soldiers": {"square": 6, "wedge": 4, "crescent": 4, "default": 3}},
  "orders": {"retarget_t": 4, "leash_hold": 40, "leash_press": 200, "free_r": 400, "hold_r_extra": 60,
             "flank_lane": 2, "protect_off": 30, "protect_r": 80, "bg_off": 40, "bg_r": 100, "intercept_r": 220,
             "intercept_lead_t": 1.5, "kite_step": 60, "kite_max": 3, "charge_delay": 1.0, "reserve_r": 160,
             "reserve_line": 40, "cc_r": 140, "cc_side_bonus": 1.25},
  "synergies": {"tally_cap": 2.0, "shield_wall_front": 0.9, "pike_brace_bonus": 0.5, "protected_ranged": 0.7,
                "hammer_impact": 1.25, "royal_guard_king": 0.8, "crossfire": 1.2, "combined_arms": 0.1,
                "layered_stepup": 1.25, "spear_screen_r": 120, "concentrated": 0.15, "concentrated_stab": 0.8,
                "countercharge": 1.25, "battle_line": 0.05, "range_band": 40},
  "command": {"start": 8, "per_age": 1, "muster_tents": 3, "max": 20, "cost": {"artillery": 2, "siege": 2, "default": 1},
              "reserve_slots": {"1": 2, "4": 3, "7": 4}},
  "commander": {"aura_r": 90, "aura_dmg": 0.25, "cmd_gap": 15,
                "commands": {"reorder": 2, "call_reserves": 1, "hold_the_line": {"charges": 1, "t": 8, "front": 0.7, "r_plots": 3},
                             "rally": 1}},
  "enemy": {"doctrine_by_age": [0, 1, 1, 2, 2, 2, 3, 3, 4, 4], "boss_bonus": 1, "boss_ult_t": [30, 22],
            "l4_reorder_t": 30},
  "terrain": {"plains_cav_speed": 1.1, "plains_charge_run": 40, "wade_speed": 0.4, "wade_dmg": 1.2,
              "high_rise": 1.5, "high_dmg": 1.15, "uphill_impact": 0.8, "downhill_impact": 1.2,
              "wall_ranged": 0.5, "wall_melee": 0.7, "forest_reveal_plots": 2, "forest_ranged": 0.7,
              "mud_stability": 0.8, "urban_range": 0.7},
  "roster": {"age_k": 1.14, "rarity_k": {"C": 1.0, "U": 1.06, "R": 1.12, "E": 1.2, "L": 1.3},
             "offers": {"current": 0.80, "previous": 0.15, "next": 0.05, "wonder": 0.02},
             "retrain": {"base": 4, "per_age": 2, "per_troops": 20}, "veteran_cadre_hp": 0.15,
             "council_slots": {"1": 2, "3": 3, "6": 4, "9": 5}},
  "analysis": {"snapshot_t": 2, "event_cd": 10, "underperf_dmg": 0.4, "underperf_idle": 0.5, "top_events": 3}
}
```
Only the Line formation is shown; the other seven follow §4.1. Every key above appears in an earlier section.

---

## 14. Acceptance tests and bot balance

**In plain words:** the brief's success test is "if moving troops and changing orders does not change who wins, the
design has failed". So every rule gets a controlled experiment: the same two armies, fought twice with one
deployment change, over 5 seeds. If the outcomes do not differ clearly, the test fails.

### 14.1 Where the tests live (the nine CI suites stay nine)
- **Headless scenarios** go into `tests/action_tests.gd` as `tactical_*` cases. They build a `BattleSim` from a
  small scenario dictionary (battalions, formations, orders, positions, seed) through `battle_setup.gd` and step
  it at the fixed `DT`, so each case runs in well under a second.
- The old `DeckSim` test in `tests/deck_tests.gd` (line 157) moves to the same harness (§2.13).
- **Flow tests** (`tests/action_flow.tscn`, `tests/deck_flow.tscn`): recon screen, order card, overlays, command
  buttons and debrief screen open and respond.
- **Bot balance** runs in `tests/deck_battle.tscn` (already a bot run) with `BOT` and `BOT_START` env vars; CI runs
  one short configuration, the long sweeps are run by hand per phase checkpoint.
- **Perf gate:** `tests/perf_bench.tscn` (from the profiling branch) joins `action_tests` as a soft check: at
  wave-95 size, mean `sim.step` ≤ 6 ms and `units.write` ≤ 4 ms headless native (logged, fails only at 2× that).

### 14.2 The brief's §18 as scenarios
Each runs 5 seeds; "wins" means the side in question destroys the other within 180 s.

| # | Brief §18 | Setup (both variants have identical armies) | Variant A | Variant B | Pass |
|---|---|---|---|---|---|
| 1 | Protected beats exposed ranged | 2 Archers + 2 Shield infantry vs 3 Light cavalry (Hunt ranged) + 2 Light infantry | Archers 1 plot behind the shields (Protected Archers) | Archers in front of the shields | A wins ≥ 4/5, B ≤ 1/5; A's archers keep ≥ 60% |
| 2 | Spears intercept cavalry | 2 Spearmen + 2 Archers vs 2 Heavy cavalry (Charge) | Spears on Hold, facing the charge (braced) | Spears on Advance | A: ≥ 80% of charges Stopped; B: ≥ 80% Break-in or Shatter |
| 3 | Exposed flanks matter | 4 Line infantry vs 3 Line infantry + 2 Light cavalry (Flank left) | Spearmen on the left end, refused 45° | Left end open | B takes ≥ 1.5× A's side/rear damage; `flank_penetrated` in B only; A's win rate ≥ B's + 60 points |
| 4 | Concentration breaches a weak line | 3 Heavy infantry + 1 Heavy cavalry attacking 5 Light infantry in one Line | Attackers in Wedge + Column at one point | Attackers spread evenly | A: `breach` within 25 s and wins ≥ 4/5; B wins ≤ 2/5 |
| 5 | Reserves stop a breakthrough | Defender 6 battalions vs a Wedge assault | 2 of the 6 on Reserve behind the centre | All 6 in the line | A: `reserve_saved` fires, no `line_collapsed`; A wins ≥ 3/5 more than B |
| 6 | Badly placed cavalry is isolated | 2 Heavy cavalry + 3 infantry vs 4 infantry | Cavalry Countercharge behind the infantry (Hammer and Anvil) | Cavalry Charge alone from far ahead | B: `isolated` and cavalry loses ≥ 80%; A's cavalry loses ≤ 40% |
| 7 | Over-concentration hurts | 10 battalions vs 2 Artillery + 4 Shield infantry | Spread over the grid | Packed in 4 plots | B: `congestion` fires, area damage taken ≥ 2× A's; A wins ≥ 3/5 more |
| 8 | Formations differ | 1 Heavy infantry battalion vs each of: Heavy cavalry charge, 2 Archers, Artillery, 2 Light infantry | Each of its 4 allowed formations | – | For each opponent the best and worst formation differ by ≥ 30% in casualties |
| 9 | Small and smart beats big and careless | Player Might 0.7 vs 1.0 of the same classes | Small army: textbook deployment (Protected Archers, braced flanks, a reserve) | Large army: everything on Advance in one Line | Small wins ≥ 4/5 |
| 10 | Casualties force adaptation | A two-wave `DeckRun`: wave 1 leaves the left Spearmen at 40% | Bot re-deploys (moves a full battalion to the left) | Same deployment as wave 1 | A wins wave 2 ≥ 4/5, B ≤ 2/5 |
| 11 | The player can see why | Tests 1–9, variant B | – | – | The debrief's top 3 events include the scenario's cause (e.g. #3 → `flank_penetrated`, #7 → `congestion`) |

**Look and feel checks** (from the bench, at waves 9 and 72): cross-team footprint overlap 0; same-team overlapping
pairs < 5 (today 280–318); soldiers with an enemy behind them < 5% outside breaches (today 73%); engaged soldiers
playing Walk < 5% (today 76%); yaw change per frame < 0.03 rad (today 0.17–0.27). Determinism: the same seed gives
the same result twice.

### 14.3 Bot balance (early, mid, late)
Three bots, all with today's shop logic for buying:
- **pile:** today's greedy bot; everything on default orders in the front rows.
- **tactician:** reads the recon threats and applies the counter table (§9.3), the synergies (§7) and reserves.
- **shuffle:** the tactician's army with a random legal deployment (tests that position matters).

| Phase | Stages | Target |
|---|---|---|
| Early | 1–31 | pile clears ≥ 11 (Age I) and dies by 22–31; tactician clears all of 1–31 in ≥ 4 of 5 runs |
| Mid | 32–71 (Myth to Revolution) | tactician from a fresh start reaches 55–75; with `BOT_START` 42 and 62 it wins ≥ 3 of 5 waves; pile with a late start loses within 2 waves |
| Late | 72–100 | tactician with `BOT_START` 82 wins ≥ 3 of 5; a full tactician run ends between 80 and 100 (the last stages stay hard) |
| All | – | shuffle with the tactician's armies dies ≥ 15 stages earlier than the tactician (position decides); Might ratio < 0.7 never wins more than 30% even for the tactician |

---

## 15. Implementation plan

**In plain words:** first make the battle smooth (phase 0), because every later rule needs the new soldier model to
look right. Then add the brief's systems one at a time in its priority order, each with its own tests and a playable
checkpoint. The new roster, the Age of Myth and the art run in parallel lanes that do not touch the same files.

Every commit follows CLAUDE.md: work on `develop`, run `python3 tools/bump_version.py` once per pushed commit, the
message starts with the version, all nine suites green, generated data only through `tools/`, `godot --headless
--import` after new images.

### 15.1 Phases
| Phase | Brief priority | Scope | Main files | Tests | Checkpoint (playable) |
|---|---|---|---|---|---|
| **0 Perf rebuild** | (performance) | Fixed 20 Hz step + interpolation; render tiers; static corpses; animation state in the shader; ground viewport on change; no unit sun shadows; FX in packed arrays; HUD from events; dynamic resolution (§2.10–2.12, fixes A–J) | `sim.gd`, `deck_field.gd` (`_process`), `unit_render_3d.gd`, FX and HUD scripts | perf gate (§14.1); all suites unchanged | Wave 95 at ≥ 45 fps desktop web, ≥ 20 on a mid phone; battles look the same |
| **1 Recon** | 1 | No fog; free recon of their intentions, inspector sheet | `scripts/deck/recon.gd` (new), `deck_screen.gd`, `deck_field.gd` | deck_flow: the enemy in plain view; deck_tests: the cards match the army | Every stage shows its whole enemy, its plan and 0–4 threats |
| **2 Battalions and orders** | 2 | `battalion.gd`, `orders.gd`, `tactics.json` (+ `tools/build_tactics.py`); the order card; 13 orders, targeting, engagement on today's soldier movement | `scripts/battle/*`, `deck_board.gd`, `tactics.gd` (→ defaults) | action_tests: each order's path and trigger | Orders visibly change what battalions do |
| **3 Contact and engagement** | 3 | Contact edges, duels, queued ranks, same-team spacing; `_separation`, `_line_tick` and **all morale** removed | `contact.gd` (new), `sim.gd` | Look checks (§14.2), determinism | The clash looks like formed lines |
| **4 Directional defence** | 4 | Arcs and class profiles; `_facing_mult` replaced | `sim.gd` (`damage`), `tactics.json` | Scenario 3 | Flank hits visibly hurt |
| **5 Flanking and interception** | 5 | `nav.gd` (AStarGrid2D, flow fields), flank routes, Intercept, Countercharge, Protect, Bodyguard | `nav.gd`, `orders.gd`, `deck_map.gd` | Scenarios 2, 6 | Cavalry rides round; spears cut it off |
| **6 Formations** | 6 | The 8 formations, availability, change time, fallback | `formations.gd`, `battalion.gd`, order card | Scenario 8 | Square vs cavalry, Loose vs artillery work |
| **7 Integrity and charges** | 7 | Charges (Stopped / Held / Break-in / Shatter), displacement, breach, collapse, encircle, isolate, congest, overextend, expose; feel hooks | `contact.gd`, `battalion.gd`, camera and FX | Scenarios 4, 5, 7 | Charges send soldiers flying; gaps open and get filled |
| **8 Synergies** | 8 | §7: 12 synergies + 2 Arrays, kinds, the smaller tally, Might label | `scripts/deck/synergy.gd` (new), `deck_run.gd` (`resolve`), `deck_screen.gd` (tally) | deck_tests: each synergy's detection; Scenario 1 | Outlines and chips on the board |
| **9 Deployment capacity** | 9 | Command 8 → 20, costs, reserve strip, Muster Tents | `deck_run.gd`, `deck_board.gd`, `town_rules.gd` | deck_tests, town_tests | Bench larger than the field |
| **10 Persistent casualties** | 10 | Narrower battalions, formation fallback, debrief hints | `battalion.gd`, `deck_run.gd` | Scenario 10 | A wounded army changes the plan |
| **11 Terrain** | 11 | T1 (plains, passages, rivers, bridges) → T2 (high ground, forts) → T3 (forest, mud, urban), three commits | `tools/build_battlefields.py`, `battlefields.json`, `nav.gd`, `deck_field.gd` (terrain) | action_tests per terrain rule | Each scenario has a rule you can use |
| **12 Commander** | 12 | Four commands, aura moved to `tactics.json` | `general.gd`, `deck_field.gd` (HUD), `tactics.json` | action_flow: buttons, charges | Re-order and reserves in play |
| **13 Analysis** | 13 | `tactical_log.gd`, events, debrief screen, journal | `tactical_log.gd`, `deck_screen.gd` | Scenario 11; deck_flow | The debrief explains the battle |
| **R Era roster (D2)** | – | §6: 150 troops, an army pack from every won stage (`finish_wave`, `open_pack` kind `army`), classes, age stats, Legends, Manuals, offers, retrain and Ascend, captured-unit classes, age sets, `REC_ALIASES`, Binder Retired page, coin cards refunded | `tools/build_recruits.py`, `recruits.json`, `deck_run.gd`, `deck_shop`, `binder` scripts | deck_tests (migration of a v0.0.70 save), bot balance | A new run offers age troops |
| **E Age of Myth and timeline** | – | §6.5: 10 Myth armies + Void Marine Chapter at 92, 10 cuts to Endless and raids, `AGE_END` = `[11, 22, 31, 41, 51, 61, 71, 81, 90, 100]`, `STAGE_REMAP` | see 15.2 | deck_tests and town_tests (remapped saves), deck_battle | Stage 32 is the Beast Horde |
| **D3 3D player models** | – | 150 troop models in three waves (§6.14): Ages I–III and Myth (60), then V–VII (45), then VIII–X (45); assembled from the Blender kit and recoloured enemy faction models; stand-ins until done; Hero-tier clips (Block, Hit, Brace, Volley) | `design/models3d/`, `tools/import_units3d.py`, `gen_units_3d.py` | action_tests: every troop has a model | Your army looks like its age |
| **D4 Card art** | – | Card pictures for the 150 troops (same three waves) and 11 Legends; placeholder cards until done | `tools/gen_deck_art.py`, `card_art_list.py` | deck_flow: no missing art | Binder complete |
| **Bal Balance** | – | Bot sweeps (§14.3), tuning only in `tactics.json` and the generators | – | deck_battle | Targets met |

D3 and D4 can start their first wave as soon as R fixes the Age I–III and Myth troops.

Order: 0 → 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 → 10 → 11 → 12 → 13, with R from phase 2, E from phase 1, D3 and D4
any time after R fixes the troop list, and Bal after 9 and again at the end.

### 15.2 Phase E in detail (the Age of Myth and the timeline)
| Item | Change |
|---|---|
| `design/campaign/roster.csv` | 10 Myth rows (§6.5) + stage 92 Void Marine Chapter; cut rows move to an `endless` section; `wave` renumbered; `legacy_source_wave` keeps the old number |
| `tools/build_roster.py`, `build_campaign.py` | New age list (10 names), `AGE_END`, the Myth arenas; writes `campaign.json` |
| `design/models3d/factions/` | 10 new faction files (`l32_beast_horde.py` …) and `l92_void_marine_chapter.py` reusing the Space Marine kit; files are renamed to the army slug with a stage map so cuts and shifts never rename models again |
| `tools/build_formations.py` | Layouts for the Myth armies (`horde`, `swarm`, `checker`, …); new `swarm` and `horde` templates |
| `tools/build_battlefields.py` | 10 Myth arenas and their terrain features (§10) |
| `tools/build_abilities.py` | 5 Myth bosses and the Void Marine abilities; `boss_age` for 10 ages |
| `tools/gen_leaders.py`, `gen_portraits.py` | 5 Myth boss portraits + the Void Marine Chaplain |
| `tools/gen_globe.py` | 10 Myth territories (a "Mythic Isles" region) and the stage numbers |
| Town (`town.json`, `town_rules.gd`) | Raids include the cut armies; town folk for Myth stages reuse the Camelot era folk |
| `scripts/deck/deck_run.gd` | `AGE_END`, `STAGE_REMAP` (old → new) applied on load to `journal.stages`, `conquered`, `beaten`, the Binder's `boss_fid_stage`, heroes and the globe; a save mid-age resumes at the remapped stage; cut stages already won stay won (Endless territories) |
| Endless | Its rotation adds the 10 cut armies at L4 doctrine |

**Town eras → ages** (the Town keeps its 13 eras; each maps to an age for offers, sets and Retired cards):

| Town era | Age | Town era | Age |
|---|---|---|---|
| campfire | I | tudor | V |
| troy | I | japan | VI |
| qin | II | napoleon | VII |
| rome | II | industrial | VIII |
| egypt | II | artdeco | VIII |
| camelot | III (and IV for folk) | coldwar | IX |
| | | future | X |

The Town guard counts as a Royal guard battalion on Bodyguard when the Town fights in a raid.

### 15.3 Parallel lanes (agents that never edit the same files)
| Lane | Owns | Phases |
|---|---|---|
| **A Engine** | `scripts/action/sim.gd`, `scripts/battle/*` (except `tactical_log.gd`), `unit_render_3d.gd`, `tactics.json` + `build_tactics.py` | 0, 2 (sim side), 3, 4, 5, 6, 7, 10, 12 (sim side) |
| **B Planning UI** | `scripts/deck/recon.gd`, `deploy_overlay.gd`, `deck_board.gd`, `deck_screen.gd`, the order card and HUD scenes | 1, 2 (UI), 6 (UI), 8 (tally UI), 12 (buttons), 13 (debrief) |
| **C Roster and run** | `tools/build_recruits.py`, `recruits.json`, `deck_run.gd`, `synergy.gd`, shop and Binder | R, 8 (rules), 9, 10 (run side) |
| **D Campaign content** | `roster.csv`, `build_roster.py`, `build_campaign.py`, `build_formations.py`, `build_battlefields.py`, `build_abilities.py`, `tools/build_enemy_plans.py`, globe, Town data | E, 9 (enemy plans), 11 (terrain data) |
| **E Art** | `design/models3d/`, `gen_units_3d.py`, `import_units3d.py`, `gen_deck_art.py`, `gen_leaders.py` | D3, D4, E art |
| **F Analysis and tests** | `tactical_log.gd`, `tests/*` scenario cases, bots | 13, 14, Bal |

- `deck_field.gd` (3,916 lines) is shared ground: **lane A owns it**; other lanes ask A for hooks (signals or a
  small function), never edit it directly.
- `deck_run.gd` belongs to lane C; lane D's `AGE_END` and `STAGE_REMAP` changes go through C.
- One integration merge per phase; the phase's tests must pass on `develop` before the next phase starts in lane A.

---

## 16. Open questions (with recommendations)

| # | Question | Recommendation |
|---|---|---|
| 1 | Soldier sim at 20 Hz (the perf report) or 30 Hz (crisper duels)? | **20 Hz**, with duel timing driven by the duel clock and interpolated; try 30 Hz on desktop only if playtests find hits late |
| 2 | Should killing the enemy commander win the battle? | **No.** It removes its aura, releases its reserves and turns its army to Advance (§9.2) |
| 3 | A wiped battalion: removed as today, or keep the card with a cadre? | **Removed, as today.** The loss is what makes position matter; the Binder keeps the card |
| 4 | Does the Age of Myth get a Town era? | **Not now.** Myth stages use Camelot folk; a Myth Town era can come later with its own art |
| 5 | Command 20 on phones: too many soldiers? | Keep 20; `soldier_cap` 600 on Low makes battalions lighter, not the field busier |
| 6 | Dynamic synergies in the Might bar? | **Yes, hatched** ("if it holds"), so the bar never hides them and never promises them |
| 7 | A tenth CI suite for tactical scenarios? | **No:** extend `action_tests.gd` and `deck_battle.tscn`, so CI stays at nine (CLAUDE.md) |
| 8 | Do captured Myth enemy units (Orc Grunts, Giants) count for the Myth age set? | **Yes**, by the age of the army they came from, with their class from the role map (§6.9) |
| 9 | Enemy re-orders at L4 every 30 s: fair? | Yes, but telegraphed: a banner flag over the battalion 2 s before it changes |
| 10 | Should Rally to the Standard heal? | **No.** It only re-forms ranks; healing stays with Support troops and the camp |
| 11 | Keep the Endless mode's cut armies at their old stage numbers in the journal? | Keep the old army names with an "Endless" tag; no numbers, so `STAGE_REMAP` never touches Endless |
| 12 | Replay viewer beyond the mini-map? | Later. The 2 s snapshots (§12.1) are enough for a full 2D replay if wanted |
| 13 | Do the 10 cut armies keep their army packs in the shop? | **Yes**, as Endless packs, so captured units from them remain collectable |
| 14 | Two packs per win (free booster + army pack): too many cards? | **Decided:** the army pack is the only free pack; the free booster is dropped and your own roster is bought with gold. Bots tune shop prices and wave gold so a careful player can buy about one booster per wave |
| 15 | 150 troops before their art exists? | Ship the roster with stand-in models (the enemy faction model of the same age and role) and placeholder cards, wave by wave (§6.14) |

---

## 17. Addendum (user decision): build your battalions one box at a time, then draw their routes
The user's direction: units form squads, squads form battalions, and battalions form the army. You build **one
battalion at a time**. A battalion is a **box** of 10–15 cards that fight together. Once a box is done you seal it and
build the next. With one box you just work inside it. From two boxes on, you also plan the attack (routes, triggers),
and you keep designing the boxes. A poorly built box can lose even with a great attack plan, and the reverse.

This replaces the one-card-one-battalion deployment in §3, the rank slots of the first §17 draft (Front 2 / Second 2 /
Support 1), and the order list in §5 where they differ.

### 17.0 Build checklist (battle side; kept up to date)
- [x] Boxes: data and rules in `DeckRun` + `scripts/deck/battalions.gd`; older saves migrate into boxes.
- [x] The box editor: the box bar (a tab per box, Seal), the box panel, the 5 × 3 grid drawn on the field.
- [x] The field spawns each box as one block laid out from its grid; one box fights as before.
- [x] Routes, triggers, the top-down planner and Re-order, switched on from two boxes.
- [x] Bots re-tuned (both play through 15 waves); lag benchmarks at waves 9, 72 and 95.
- [x] No fog of war: the enemy army in plain view while planning; the paid scout removed. Recon is free intel on their
  intentions (§3.1).
- [x] Open battlefields: a wider field, line / column / wedge formations, woods, hills, hedges and roads that matter,
  prop zones, and lighter planning overlays (§17.6).
- [x] Contact and engagement rules at box level (footprints, no pass-through, flank detection; §2.5, §5; §17.7).
- [x] Ten-slot boxes with six formations (Shield Wall, Wedge, Horns, Column, Square, Skirmish) and a line-up picker
  (§17.9).
- [x] Hold the Line and Rally to the Standard as §11.3 has them (§17.10). Other commander items (§11) are not yet
  covered.
- [x] The post-battle debrief (§12), fed by the battle's tactical log (`BattalionCtl.events`, snapshots and stats;
  §17.8).
- [x] Terrain that matters: woods, hedges, rocks, hills and roads change speed and damage for whole boxes (a box's
  anchor slows with its men), recon names the ground and the debrief reports cover and rough going (§17.6).
- [x] Early-game difficulty: a careless army starts losing by mid-game; a well-built one still wins (§17.11).

### 17.1 The box
- **A card is a squad. A box is a battalion:** its own small grid of **3 rows × 5 slots** (front, middle, rear), one
  card per slot, so 10–15 cards.
- **One box is open at a time: the box being built.**
  - New cards (packs, the shop, captures) go straight into it, in the row their role wants.
    - Fighters take the front row.
    - Spears and shooters take the middle row.
    - Shooters and supports take the rear row.
  - When it is full, new cards wait on the bench.
- **Sealing:**
  - You can seal the open box once it holds **10 or more** cards; the next box then opens beside it.
  - Sealed boxes stay **editable**: you can rearrange, swap and upgrade their cards.
  - A sealed box never drops below 10. A card leaves it only by swapping with another.
- **Boxes per army:** 3 to start, plus one more as your troops reach Ages III, VI and IX, up to 6
  (`tactics.json` → `slots`).
- **Synergies are scoped to the box.**
  - **Row roles:**
    - a fighter in the front row gets +8% HP;
    - a spear or shooter in the middle row gets +6% ATK;
    - a shooter or support in the rear row gets +8% ATK.
  - **Row combos:**
    - Shield and Bow;
    - Pike and Shot;
    - second-row spears;
    - Shield Wall;
    - Field Medic;
    - Sappers;
    - Covered Battery.
  - **Adjacency:** a support's buff range counts plots on the box's grid, and **never reaches into another box**.
  - Age sets (§6.10) still count the whole army.
- **What a box takes from its cards:** it marches at its slowest card's speed; its size is the sum of its squads.
- **On the deployment board,** each box is a 5 × 3 block of plots.
  - Boxes stand on the front line, then on a second line behind it.
  - From two boxes on, you can drag a box's name plate to move it, and its cards move with it.
  - A card outside every box doesn't fight. The one exception is the king's retinue, which stands by the king.
- **Data:** `tactics.json` → `block` (the size, `min` 10, `max` 15, the box lines), `rows` (the row roles) and
  `combos`, all written by `tools/build_tactics.py`.

### 17.2 Routes and triggers (from two boxes)
- **With a single box,** there are no routes. The box advances as the army always has: each squad keeps its own
  manoeuvre (charge, flank, skirmish, guard).
- **From two boxes on,** each box gets a **route**: drag from the gold knob in front of the box to draw a path, and up to
  3 waypoints are kept.
  - Routes are shown as arrows over the whole enemy army (no fog).
  - A box with no route marches straight at the enemy line; shooter-heavy boxes stop at bow range.
- Each box gets a **trigger** for when it moves:
  - **At once**;
  - **After N seconds** (1–20);
  - **When attacked**;
  - **When box X engages**, for timed hammer-and-anvil;
  - **On signal**: the king's horn releases every box set to "On signal".
- **At the end of its route** a box does one of four things:
  - **Hold** its ground.
  - **Engage**: its squads break out of the box and fight their own way, each with its own manoeuvre.
  - **Pursue**: anything on the field.
  - **Return** to its start.
- No stalemates: a box at an Engage end with nothing in reach goes looking after 2 s of quiet. After 75 s, every box
  still standing goes.

### 17.3 In battle
- **The king is played exactly as today.** Boxes follow their routes on their own.
- **On the march, a box holds its shape.**
  - Every squad keeps its place in the box, and they all move at the box's pace.
  - The box halts at contact and marches on once it is clear.
- **The commander's commands (§11.3) work on boxes:**
  - **Re-order** redraws one box's route mid-battle (2 charges).
  - **Call Reserves** brings every reserve box in on a drawn route.
  - **Hold the Line** braces the boxes near the king.
  - **Rally** closes their ranks.
  - Re-order and Call Reserves open the tactical map; the battle pauses while you draw.
- No morale and no routing: the commander's aura (fight harder near the General) is all that is left (§11.2).
- **Lag:** the controller keeps per-box state only, at 10 Hz.
  - No soldier paths on his own; each squad is a sim company as before.
  - It costs about 20–30 µs a tick for two boxes.

### 17.4 Implementation (as built)
- **`DeckRun`** (`scripts/deck/deck_run.gd`) holds the stacks, the board and the boxes.
  - Box records: `{id, name, at, sealed, route, trigger, end, reserve}`.
  - Membership is where a card stands on the board, so saves, the tally and the field all read the same thing.
  - Its functions: `place` and `bench` (with the box rules), `seal`, `battalion_sids`, `battalion_of`, routes,
    triggers and ends.
  - Saves are `v 2`. Older saves (rank slots, or no battalions at all) are boxed for you, strongest cards first.
- **`Battalions`** (`scripts/deck/battalions.gd`) holds:
  - the rules (`can_put`, `can_bench`);
  - auto-placing new cards and sealing;
  - the Auto layout (`organize`);
  - the box geometry and the default routes;
  - the row roles and combos in the tally;
  - box-scoped reach.
- **`BattlePlanner`** (`scripts/deck/battle_planner.gd`) is the box editor and the top-down planner:
  - the box bar and the box panel;
  - the 5 × 3 grids, routes, knobs and trigger chips drawn over the field.
  - Taps on plots fall through to the planning screen's own card drag and drop.
- **`BattalionCtl`** (`scripts/deck/battalion_ctl.gd`) runs the battle from two boxes.
  - Other files that support it: `battle_commands.gd`, `tactical_map.gd`.
  - The hook in `deck_field.gd` is one call in `_deploy_lines` and one in `_battle_tick`.
- **Tests:**
  - `deck_tests` covers the box rules, sealing, migration, row roles and combos, and scoped reach.
  - `action_tests` covers routes, triggers, hammer and anvil, contact, the horn, Re-order and the tick cost.
  - `deck_battle`: both bots box their army with Auto.

### 17.5 Top-down planning view (user request)
- The deployment screen shows the field **top-down** by default (an orthographic camera straight down).
  - A toggle switches back to the angled 3D view.
  - The camera frames the boxes.
- **In top-down:**
  - Each box draws as its 5 × 3 grid with row names and a role icon on each filled slot.
  - Its name plate shows its number, name, how full it is (n/15) and whether it is sealed or being built.
- **From two boxes, also drawn:**
  - the facing arrow, the routes, the waypoints, the trigger and end chips;
  - the reserve strip;
  - the enemy's companies in red (all of them: no fog).
- **Touch and mouse:**
  - Pinch or the scroll wheel zooms.
  - Two fingers or the middle mouse button pan.
  - Every handle is at least 44 px on a phone (844 px landscape).
- **The start of battle** swings down from top-down into the battle camera.
- **In battle,** the tactical map (top-down, paused) is where Re-order and Call Reserves draw their routes.

### 17.6 Open battlefields (user request: "more like open battlefields than boxes")
- **A wider field** (`run.json` "battle", from `tools/build_roster.py`):
  - plots are 30 × 24 px (were 24 × 20), so companies stand as separate blocks. At 36 × 28, tried first, a lone box
    stood so thin that the enemy flowed through its gaps: the careful bot's king fell to the wave 3 boss;
  - 400 px of open ground on each flank (was 210) to ride round;
  - a 340 px no-man's-land (was 260).
  - The enemy's order of battle takes its frontage from the same numbers, so it spreads out with it.
  - The camera fit, the king's clamp and the sim's bounds all follow the map size.
- **Formations.** From two boxes, each box stands and marches as a **line**, a **column** or a **wedge**
  (`tactics.json` "forms", `tools/build_tactics.py`). The default is a line.
  - The 5 × 3 grid is opened out round the box's centre:
    - a line stands on the grid itself (30 px plots: already a broad front);
    - a column is 0.45 × as wide and 1.7 × as deep;
    - in a wedge the wings trail back behind the point.
  - The units stand there while you plan (`DeckField.stand_post`), and that is where the battle starts them.
  - Each company keeps that offset on the march (`BattalionCtl` "off").
  - The box panel has a FORMATION row.
- **The ground matters** (`battlefields.json` per scenario "features" and top-level "effects";
  `scripts/deck/field_features.gd`). Round the armies stand woods, rolling hills, hedgerows, crop fields, rock outcrops
  and a road down one flank. Each scenario sets how many of each.
  - The biome thins or swaps them:
    - a dry biome has half the woods, rocks for hedges and no crop fields;
    - frost has no hedges and no crop fields.
  - None are placed on the armies' own ground or in the open lane between them.
  - In battle, per sim tile (`BattleSim.ground_k` / `ground_def`; empty means no change):

    | Ground | Speed | Damage taken |
    |---|---|---|
    | Wood | × 0.65 | × 0.85 |
    | Hedge | × 0.6 | × 0.85 |
    | Rocks | × 0.75 | × 0.88 |
    | Hill top | | × 0.88 |
    | Road | × 1.15 | |

  - Flyers ignore the speed factor. A marching company's anchor slows with its men, so a whole box takes longer
    through a wood.
  - Recon names the ground before the battle (`Recon.ground`): "The ground: woods on your left (35% slower, 15%
    less damage taken in them); a road down your right (15% quicker)".
  - The debrief reports a box that fought from cover or lost time on rough ground. The tip for rough ground is to
    route round it, or down the road.
  - The hills are part of the terrain mesh (`Terrain3D.shape`), so units climb them, and the land runs on to the
    horizon past both flanks.
  - The battlefield-variety rules (v0.1.3: scenario, rise, ford, pass, walls) stand as before.
- **Prop zones** for ruined villages and farms: `battlefields.json` scenarios[*].zones is {kind: [[u0, v0, u1, v1]]},
  clipped off the fighting lanes.
  - `DeckField.prop_zones(kind)` returns them as sim px Rect2s; divide by `WorldScale.U` for world units.
  - No wood or hedge is placed inside a zone.
- **Lighter planning overlays:**
  - The enemy's real soldiers stand on the field. The planner adds only a faint outline round each company (the hull
    of its soldiers) and its flank route.
  - The name and strength show only for the company under the pointer, or the last one tapped.
  - A box's grid shows only while you edit it (selected) or drag a card. Otherwise it is a soft footprint in the shape
    of its formation, with its name plate and trigger chip.
  - From two boxes the 3D plinths go: the boxes stand on open ground.
  - Routes stay as they were.
- **Placed soldiers stand still** (user complaint: "they rotate on the spot loads").
  - While planning, every man faces the enemy and never turns on the spot (`UnitRender3D.plan_still`). A neighbour's
    nudge is not a step, so there is no walk clip either: he only idles.
  - When a card is placed, a box is moved or its formation changes, the men take their new slots at once, still facing
    the front. The king alone turns as you steer him.
- **Lag:**
  - Trees, bushes and rocks are batched (one MultiMesh per prop kind), and the lite preset thins them.
  - The crop fields and the road are painted once into the static ground texture.
  - The sim's lookups are one array read per unit per step.


### 17.7 Box contact (as built)
`BattalionCtl._contact_pass`, ten times a second, with the numbers in `tactics.json` "contact":
- **Footprints.** Each box, and each enemy company, is a circle round its living men.
  - It is centred on their bounds, with a radius of half the bounds' longer side (about a block's edge), plus `pad`
    (6 px).
  - It is never wider than `max_r` (70 px), so stragglers don't stretch it.
- **Contact.** Two footprints within `touch` (4 px) are in contact.
  - The contact counts as engaged: a marching box **halts at the line** and fights.
  - It does not have to wait for a man to have a target in reach.
- **No pass-through** (`no_pass`). An enemy company riding a route (a flank ride) stops where its footprint meets a
  box, and fights it instead of riding through.
- **Arcs.** A contact is on the box's front, left, right or rear, measured against the way the box faces.
  - A box faces up the field at the start, then the way it last marched, and it keeps that front when it halts.
  - Front means within 60° (`side_dot` 0.5); rear means more than 120°.
- **Flanked.** A new contact off the front is logged as a "flanked" event and counted in the box's stats (the
  debrief reads both).
  - The player gets a call-out ("Vanguard is hit on the left flank!"), at most once per box every `event_cd`.
- `BattalionCtl.arcs_of(bid)` gives a box's arcs in contact now. Three or more means encircled (used by Rally, §11.3).
- **Cost:** one pass over the living men of each box and company, and boxes × companies circle tests. The battalion
  tick stays under 0.1 ms.


### 17.8 The debrief (as built)
After every battle fought with two boxes or more, the wave report has a **BATTLE REPORT** section. It is built by
`scripts/deck/debrief.gd` (`Debrief.build`) from `BattalionCtl.debrief_data()`: the boxes, their stats, the log's
events and the 2 s snapshots, plus each card's damage from the wave report.
- **The verdict:** "Won: …" or "Lost: …" and the biggest thing that happened.
- **The top 3 events,** by impact score, told in the order they happened and numbered:

  | Event | Sentence |
  |---|---|
  | Flanked | "The enemy struck Vanguard on its left flank at 0:42." |
  | Box wiped out | "Main was wiped out at 1:05." |
  | Cut off | "Vanguard fought on its own, cut off from support, from 0:20." Read from the snapshots: in contact, with no friendly box within `isolated_r`, for `isolated_t`. |
  | Barely fought | Under `dmg_share` of a fair share of the damage, and idle more than half the battle. |
  | Waited for a horn | Set On signal, and the horn never sounded. |
  | King hurt | The king fell below half health. |
  | Cover (§17.6) | The box fought from cover. |
  | Rough ground (§17.6) | The box lost time crossing rough ground. |
  | First contact | Who met their line first. |
  | Most work | Which box did the most work. |

  - A rule fires once per box per `event_cd`.
- **A small map** (`DebriefMap`):
  - each box's path from the snapshots, with its number where it ended;
  - the king's path in gold;
  - a numbered pin where each event happened (red when it went badly).
- **One or two tips** from `tactics.json` "debrief" "tips", keyed by the worst events. They never suggest buying
  anything.


### 17.9 Formations: ten slots in a line-up (user request)
The user's direction: "I think a battalion should be 10 squares, with a few formations available like football but war
themed".
- **A box is exactly 10 slots,** one card (a squad) per slot. This replaces the 3 × 5 block with seal-at-10.
  - When a box is full it seals itself and the next box opens.
  - A sealed box stays full: you swap cards in and out, and you don't remove them.
- **Each box picks a formation.** It is written like a football line-up, front-middle-rear (`tactics.json` "forms",
  `tools/build_tactics.py`).
  - The formation is the shape of the box's slots on the board and on the field.
  - Its first row is the front rank and its last row is the rear rank. Any rows between them are the middle, so the
    row roles and combos (§17.1) read the formation's own rows.

  | Formation | Line-up | Strength | Weakness |
  |---|---|---|---|
  | Shield Wall (default) | 5-5 | Blows from the front −20% | Marches 15% slower |
  | Wedge | 1-2-3-4 | The tip (front rank) +30% ATK: breakthrough | Flank and rear blows taken +25% |
  | Horns (Zulu, the wings reach forward) | 3-4-3 | Its own flank and rear blows +30%: envelops | Thin centre: front rank −12% HP |
  | Column | 2-2-2-2-2 | Marches 25% faster | Hit side-on: +30% taken |
  | Square (a hollow ring, the schiltron) | 3-4-3 | No flank or rear weakness | Deals 15% less |
  | Skirmish (loose) | 4-2-4 | Shots and splash −35% | Hand-to-hand +15% taken |

- **How it is built:**
  - Battle effects: the sim gets per-unit `form_fx` from `BattalionCtl.deploy`; `BattleSim._form_facing` handles the
    front, flank and rear effects. A box's march speed is scaled by its formation's.
  - ATK and HP steps go into the tally as combos (`form_<id>`).
  - On the field, each formation's grid is opened out (`sx`, `sy`) and its wings trail back or reach forward (`trail`),
    as the old line, column and wedge were.
- **The picker:** the box editor shows one tab per formation, drawn as a line-up of shields with the enemy edge at the
  top (`FormationCard`). Under the tabs it shows the chosen one's strength and weakness.
  - Changing the formation re-lays the box. Its cards keep their order, front rank first. If the new shape doesn't fit
    where the box stands, the box moves to the nearest free spot.
- **Older saves (v2):** each 3 × 5 box keeps its first 10 cards, front row first and centre out, and the rest go to the
  bench. A line becomes a Shield Wall.
- **Bots:**
  - Careful reads the recon. Against a mostly shooting army (over 40% ranged) it uses Skirmish. Against a riding one
    (over 30% flankers) it uses a Square. Otherwise its first box takes a Shield Wall and the rest take the Horns.
  - Greedy keeps the default.


### 17.10 Hold the Line and Rally to the Standard (as built, §11.3)
Both are `BattalionCtl` commands (`hold_line()`, `rally()`), with their numbers in `tactics.json` "commander"
"commands" (`tools/build_tactics.py`).
- **Hold the Line** (1 charge): every box within 3 plots of the king stops and braces for 8 s.
  - Blows from its front are cut by 30%. The front is within `front_dot` of the way the box faces. Blows from the
    flanks and rear are not cut (`BattleSim.brace`).
  - A charge into the braced front breaks on it, so the enemy can't break in: the charge does ×0.3 damage and the
    charger is stunned for 1.5 s.
  - The box doesn't move while braced, then carries on with its orders.
- **Rally to the Standard** (1 charge): every box in the king's aura closes its ranks. The living take the front
  slots, the gaps fill, and stunned men stand up.
  - It doesn't heal.
  - A box in contact on 3 arcs or more (Encircled) can't re-form. The toast says how many were cut off.
- Both are logged (`hold`, `rally`) with the battle's other events.


### 17.11 Difficulty from mid-game: the enemy's guns and a light climb (user pick B + C)
With uniform enemy scaling, numbers beat quality, so it hit the well-built army first. The user's pick:
- **B, the enemy's guns** (`run.json` "bombard", `tools/build_roster.py`; `BattleSim._bombard`):
  - From wave 6 a battery behind the enemy line fires. It lobs fire pots, and cannon shells from stage 35, through the
    projectile system.
  - Each shell goes at the densest crowd of your men, counted in troops (sampled). Its landing is marked on the ground.
  - A salvo comes every 6 s, 0.2 s sooner each wave and never under 2.5 s. One more shell joins the salvo every 5 waves.
  - Each soldier caught loses up to 60% of his troops, scaled by (d / one troop's health)². Here d is 12 × the
    enemy's average blow per troop. Cheap troops die, while tough ones mostly stand.
  - Crowds of cheap troops therefore lose most. Skirmish (shots −35%, spread out) and the hollow Square are the
    counters.
- **C, a light climb** ("enemy_ramp"): from wave 5 the enemy's ATK and HP rise 2% a wave, up to wave 20, then hold.
  Waves 1–4 are untouched.
- **The careful bot** was re-tuned to play like a well-built army:
  - its sell cap grows with the enemy (0.6 × their troops);
  - it keeps supports to about 1 card in 5;
  - its picks weigh troop count (n^1.5).
- **Results** (BOT_QUICK, to wave 20, with develop's deal-5-pick-3 start; single runs, so noisy):
  - before: careful fell at wave 16, and greedy cleared all 20;
  - after: greedy (mass, the default formation) falls at wave 17, and careful (formations from recon) clears waves
    1–19 and falls at the 1,085-strong wave 20.


## 18. Addendum (user request): physics & elemental attacks
The user's direction: "physics based attacks, catapults knock people over, dragons set people on fire and the ground".
Shots fly in real arcs and can miss, heavy things plough, roll and knock men down, fire burns men and ground, and a
few other elements (frost, poison, smoke) work where the roster implies them. It all lives in the simulation
(`scripts/action/sim.gd`) as pooled arrays and per-unit timers: no physics engine, no per-unit bodies. The visuals
are in `deck_field.gd`, `fx_layer.gd` and `ability_fx.gd`; the feel ties into the hit-stop, shake, slow-motion and
sound work (v0.1.1).

### 18.1 Effects table
| Effect | What happens in the sim | What you see and hear |
|---|---|---|
| **Ballistic shot** | A lobbed or siege shot flies on a parabola: ground position at constant speed, height `h(t) = 4·apex·u(1-u)` (u = flight fraction). Aim scatter grows with range: `σ = scatter_k · range` across, `σ·long_k` along (short or over). It lands where it lands and hits whoever is there, of any team. | The shot climbs and falls (height drawn); its shadow runs along the ground; a whistle on long ones. |
| **Plough** (cannonball) | After landing it keeps going along its line, skipping: each man within `plough_r` of its path takes the remaining energy as damage and a knockdown, and the ball loses `plough_loss` of its energy per man (and `skip_loss` per bounce). It stops when the energy drops below `plough_min` or after `plough_len`. | A dust puff at each skip, men flung aside down the file, a thud per man. |
| **Roll** (catapult and trebuchet boulders) | Like a plough, slower and shorter: the boulder rolls `roll_len` on from where it lands, hitting everything in `roll_r`, losing `roll_loss` per man. | A tumbling boulder; men bowled over. |
| **Blast knockdown** | Every man within the blast takes an impulse away from the centre (`kb = blast_kb · (1 - d/r)`, divided by his mass), flies along it with ground friction, lands, lies down for `down_t`, and takes `getup_t` to stand. Down or getting up, he can't attack, block or move. Mass and stability (§13 `charge.mass` and `charge.stability`) cut the impulse; big beasts and armour are never knocked down by small blasts. | A tumble (the death topple clip played partway, then the get-up reversed), dust, a shake scaled by size and distance from the camera. |
| **Trample** (big chargers) | A charging unit with `trample` above a man's stability pushes him aside along its sideways axis (a smaller knockdown), at `trample_dmg` per man, `trample_max` men per charge; beyond that it is stopped like any charge (§4). Braced pikes still stop it. | Men thrown aside from an elephant's or a mammoth's path; grunts. |
| **Ignite (men)** | A burning man takes `burn_dps` for `burn_t` (refreshed, not stacked). For `panic_t` of it he runs away from the source, not fighting. Each second a burning man sets each neighbour within `spread_r` alight at `spread_p`. Water, rain and snow cut `burn_t`. | Small flames on the man, smoke, a scream (grunt pitched up) the first time. |
| **Ignite (ground)** | A burning patch (centre, radius, time left, damage, team = -1). It hurts anything standing in it at `patch_dps`, and pathing treats it as a soft obstacle: the battalion's waypoints route around a burning patch, and a man in one wants out. Burnt out, it leaves a scorch stain. At most `patch_cap` patches; a new one merges into an old one within `patch_merge`, and if the pool is full the oldest burns out early. | Flames and embers over the patch (one pooled particle system), a crackle loop while any patch burns near the camera, a scorch stain painted once. |
| **Frost / slow** | A slowed man moves and attacks at `slow_k` for `slow_t` (refreshed). Frost patches (ice mages, blizzard abilities) work like ground fire with slow instead of damage. | A blue tint, frost breath; a crunch on the hit. |
| **Poison cloud** | A drifting patch: damage over time to anyone inside, no pathing cost, `cloud_t` long, drifts with the wind. | A green haze billboard. |
| **Smoke** | A patch that blocks line of sight: shooters can't target through it (a segment-against-circle test, only for patches marked `los`), and men inside are harder to hit by shooters (`smoke_miss`). | A grey billboard cloud. |
| **Friendly fire** | Scattered shots, blasts, ploughs, rolls, burning men and patches hit any team (`ff_k` scales damage to your own: 1.0 by default, the Easy setting uses 0.5). The aim never picks a target with friends in the blast's centre (a shooter holds fire when the predicted landing point is within `ff_hold_r` of a friend), but scatter can still bring it down on them. | The same hit feedback; a "Friendly fire!" dispatch (§12, the messengers) when it costs you men. |

### 18.2 Who gets what
The effects are data: fields on each troop and enemy unit, filled in by the generators from an archetype table
(`tools/build_physics.py` writes `data/deck/physics.json`; `tools/build_roster.py` and `tools/build_recruits.py` stamp
the fields onto each unit, so a unit can override its archetype). No unit name appears in code.

| Archetype / ability | Shot | Impact | Element |
|---|---|---|---|
| archer, crossbow, horse_archer, slinger, hunter | straight (cheap, unchanged) | — | — |
| fire-arrow abilities (`fire_arrows`, `fire_arrow_storm`, fire-arrow carts) | ballistic (volley) | — | ignite men 25%, ground patch on 1 in 4 |
| siege (catapult, onager, trebuchet) | ballistic, high arc, big scatter | blast knockdown + **roll** | — |
| cannon, naval guns | ballistic, low arc, small scatter | **plough** | — |
| gunner (musket) | straight | — | — |
| mortar, artillery, tank (shell) | ballistic, high arc | blast knockdown | ground fire 15% (shell) |
| `greek_fire`, flamethrower, `fire_breath` (dragons) | cone, no projectile | — | ignite men in the cone; **ground patches** along it |
| `fire_brand`, `burn` keyword (style sets) | melee | — | ignite the target (low chance) |
| elephant, mammoth, heavy_cav, chariot, rhino, trike, sauropod, trex | — | **trample** | — |
| cyclops, bear, beastman brute, giants (bosses) | — | blast knockdown on their slam (small radius) | — |
| ice mages, frost bosses, blizzard abilities | ballistic orb or cone | — | frost slow, frost patch |
| shaman, plague bosses, gas abilities (`abil_gas`) | lobbed | — | poison cloud |
| `smoke_screen` | lobbed | — | smoke (blocks sight) |
| laser, plasma, railgun (future) | straight, instant | — | ignite men (low), no ground fire |

### 18.3 Balance knobs (`data/deck/physics.json`)
```json
{
  "ballistic": {"apex_k": 0.35, "scatter_k": 0.06, "long_k": 1.6, "min_scatter": 6, "ff_hold_r": 28},
  "plough": {"r": 9, "loss": 0.22, "skip_loss": 0.15, "min": 6, "len": 140},
  "roll": {"r": 12, "loss": 0.3, "len": 70, "speed": 90},
  "knock": {"blast_kb": 220, "friction": 6.0, "down_t": 0.8, "getup_t": 0.7, "min_kb": 40, "max_fly": 60},
  "trample": {"k": 1.0, "dmg": 6, "max": 5, "aside_kb": 120},
  "fire": {"burn_dps": 4, "burn_t": 4.0, "panic_t": 1.2, "spread_r": 14, "spread_p": 0.08,
           "patch_dps": 6, "patch_t": 6.0, "patch_r": 26, "patch_cap": 24, "patch_merge": 18,
           "wet_k": {"rain": 0.5, "snow": 0.6, "storm": 0.4, "blizzard": 0.5}},
  "frost": {"slow_k": 0.55, "slow_t": 2.5},
  "poison": {"dps": 3, "cloud_t": 6.0, "cloud_r": 30},
  "smoke": {"t": 8.0, "r": 40, "miss": 0.5},
  "friendly_fire": {"k": 1.0, "easy_k": 0.5},
  "feel": {"knock_hitstop": 0.05, "plough_shake": 3.0, "blast_shake_per_r": 0.08, "fire_slowmo": 0.0}
}
```

### 18.4 Cost (phones)
- **Projectiles:** the existing pooled arrays (`ppos`, `pvel`, `plife`, ...) gain `ph0` (apex), `pdist` and `pt`
  (flight fraction): three floats per slot. Arrows keep the straight path and skip the extra maths.
- **Ploughs and rolls** are projectiles too: a landed shot switches mode and keeps its slot until it stops.
- **Knockdown** is three floats per unit (`kv` impulse, `down_t`), integrated in the existing move step; nothing runs
  for a man who isn't flying or down.
- **Burning men:** one float per unit (`burn_t`). Spread checks run once a second against the existing grid.
- **Patches:** one pool of at most `patch_cap` (24) entries (pos, r, t, kind, dps, team). Units check the patches
  through the grid's cells (each patch marks its cells), so a man away from every patch pays nothing.
- **Drawing:** patches are one MultiMesh of flame or cloud quads; burning men share one particle system (emission
  points updated every few frames); scorch stains go into the existing stain layer.
- **Budget:** under 1 ms per frame at wave 72 on the bench, on top of today's sim.

### 18.5 Feel (ties into the impact work)
- Hit-stops: a blast knockdown near the camera (0.05 s), a cannonball's first skip (0.04 s).
- Shake scales with blast size and falls off with distance from the camera.
- Sounds: whistle (long shots), boom, thud per ploughed man, boulder rumble, fire whoosh and crackle loop, frost crunch,
  grunts on knockdowns, a scream on catching fire. Rate-limited through `Sound.LIMITS`.
- Slow motion: optional on a dragon's breath setting a battalion alight (off by default).
- Messengers (§12 reuse): "They're burning our left!", "Friendly fire!", "The guns are ploughing our ranks!".

### 18.6 Tests and bots
- **Unit tests (`deck_tests.gd`):**
  - a lobbed shot's height peaks mid-flight and its landing spread grows with range;
  - a cannonball hits several men in a file with falling damage;
  - a blast knocks a light man down (he can't attack until he stands) but not an elephant;
  - fire spreads at the configured rate and dies faster in rain;
  - a burning patch hurts both teams, re-routes a battalion and is capped at `patch_cap`;
  - a shot scattered onto your own men hurts them.
- **Bots (`deck_battle.tscn`):** careful and greedy still win every wave they won before; the changes in fight time
  and losses are reported; knobs are tuned until they hold.
- **Bench:** wave 72 sim time is within 1 ms of before.

### 18.7 Build order
1. Ballistic shots (arc, scatter, friendly fire, height drawn): siege, cannon, mortar.
2. Knockdown and trample (sim state, the tumble and get-up drawn).
3. Plough and roll.
4. Fire on men, then burning ground (patch pool, pathing cost, scorch).
5. Frost, poison and smoke.
6. Feel pass, bots, GIFs: a catapult volley knocking men over, a cannonball ploughing a file, a dragon setting men
   and the ground alight.

### 18.8 Both sides
Every effect works the same for the enemy against you: enemy chariots, elephants and cavalry trample your men, their
siege lobs and ploughs, their dragons and fire troops burn your men and your ground. Nothing checks the team: the
effect fields sit on each unit's data, and the enemy's are stamped onto `factions.json` by `tools/build_roster.py`
from the same archetype table (§18.2), across all 100 armies and their bosses (a boss's kit in `abilities.json` gets
the same fields: `fire_breath` ignites, a giant's slam knocks down). The acceptance tests (§18.6) run each effect
both ways.

### 18.9 A slower, readable pace
The knockdowns, tumbles, fires and charges have to be seen, so the battle slows down on top of the damage scale
already in (×0.5 since v0.0.99, chosen over ×0.7 because ×0.7 only added 3–16% fight time):
- **March:** every unit's move speed ×`pace.move` (0.75).
- **Charge:** the charge build-up (the run-up and the speed ramp, `charge.charge_run` and the rush) ×`pace.charge`
  (0.8 of today's speed, so the build-up takes about 25% longer and can be watched).
- **Projectiles:** flight speeds ×`pace.shot` (0.6 for lobbed and siege shots, 0.8 for arrows; bullets unchanged),
  so a boulder hangs in the air for about a second and can be followed.
- **Attack cadence** stays as it is (the damage scale already lengthens fights); the fixed 20 Hz tick is unchanged.
- The knobs live in `physics.json` under `"pace": {"move": 0.75, "charge": 0.8, "shot": 0.6, "arrow": 0.8}`.
- **Checks:** the bots re-run every wave (careful and greedy must still win what they won); boss timings (their cast
  cooldowns, the lane charge's warning) are checked against the slower march so a telegraph still lands where the men
  are; the new average battle length (contact to the end, and wave start to the end) is reported next to today's.

### 18.10 Lag comes first
- **No physics bodies:** everything is pooled arrays (§18.4); a unit that isn't flying, down, burning or slowed costs
  nothing extra.
- **Fixed caps:** fire and cloud patches 24; men knocked down or flying at once 64 (beyond that a blast only damages
  and staggers); burning men drawn with flames 40 (the rest still burn in the sim); shots in the air drawn with a
  height trail 48; dust and debris puffs 32.
- **LOD for effects:** effects far from the camera (beyond `fx_far` world units, or smaller than a few pixels) draw
  as a cheaper form or not at all: no flames on distant burning men (a red tint instead), no tumble animation for a
  distant knockdown (the man is simply drawn lying, then standing), patches as a flat decal without embers. Phones use
  half the caps.
- **Measure:** the bench (`tests/perf_bench.tscn`) at phone size (2400×1080 and 1200×540) at waves 9, 72 and 95,
  before and after each step; the frame times and sim times go in the report.
- **If anything regresses, cut effects before units:** lower the fx caps and LOD distances first; the soldier count
  never drops to pay for an effect.
