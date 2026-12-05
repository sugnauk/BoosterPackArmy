# Vertical slice benchmark: A vs B vs C (issues #51, #44, #45, #48)

Three ways to fight the same cards, compared on matched seeds. Everything here is behind a flag: without it the
game is unchanged.

| Mode | What it is | Flag |
|---|---|---|
| **A** | The current game: boxes of ten, one box fights as the army always has, the king fights on autopilot or by hand. | `?slice=A` |
| **B** | Small battalions from wave 1 (#44) + live positional bonds (#48). | `?slice=B` |
| **C** | B + the commander mode (#45): overhead camera, the king stays at his post (guarded), orders with a cooldown. | `?slice=C` |

Playtest URL flags (web): `?slice=B` changes a normal run. Add `&enc=front|flank|ranged` to start straight on one of
the slice encounters with the slice's ten cards, and `&deploy=bad` for the counterfactual deployment, for example
`?slice=C&enc=flank&deploy=bad`. The same flags work headless as `SLICE`, `SLICE_ENC` and `SLICE_DEPLOY`.

## What was built

- `scripts/deck/slice.gd`: the flag, the slice's content (ten existing Age I cards, three encounters taken from
  existing campaign stages, a good and a bad deployment for each), B's small battalions (new cards go into up to three
  partial boxes of 2 to 5 cards, never sealed, each with a default route and an order: **move**, **hold** or
  **reinforce**, which waits for its partner to engage and then marches to that fight, re-aimed every second).
- `scripts/deck/live_bonds.gd` (B, C): four live bonds at the battalion controller's 10 Hz, box against box only (never
  soldier against soldier; about 0.8 ms a controller tick for three boxes, measured in the check):
  - **support**: a box with a living Support card gives +12% ATK to other boxes within 150 px (off past 185 px or when
    the support card's men are all dead; back on in range);
  - **screen**: a shooter box with a melee box between it and the nearest enemy, within 150 px, takes 25% less damage;
  - **brace**: a box standing still for 1.5 s takes 25% less from its front (0.5 s of moving breaks it);
  - **coordinated flank**: two boxes on the same enemy company from directions more than about 73 degrees apart get
    +20% ATK (on after 0.3 s, off 1.5 s after the pincer opens).
  The cards' own synergies (adjacency, rows, combos, sets) are untouched: they stay inside each box and travel with it,
  so nothing is counted twice. Persistent deck growth and set bonuses are unchanged.
- `scripts/deck/commander_mode.gd` (C): the overhead tactical camera, the king stays at his post (50% damage taken,
  strikes only what reaches him, his controls are not read), select a battalion (tap or 1-3) and give **Move** (Q, then
  tap the ground), **Hold** (W), **Engage** (E) or **Reserve** (R); one order every 4 s. Built on BattalionCtl's states
  and moves; the existing commands bar (Re-order, Hold the Line, Rally, Horn) is hidden in this mode so there is no
  conflicting shortcut. On autopilot a simple commander answers the enemy: it sends a free battalion at a flanker or at
  whatever comes for the king, and brings a box left out of the fight to it.
- `scripts/deck/slice_hud.gd`: the indicators. A ring under each battalion (green and a line to the source while
  supported, blue while screened, gold while in a pincer, a white front arc while braced), and a list of every
  battalion with its order, what it is doing and each bond that is on, with its reason and effect. C adds the command
  bar (selected battalion, the four orders with keys, the cooldown, the Move target). The quick battle draws the same
  rings and lines on its dots.
- Hooks: `BattleSim.pos_fx` and `gen_guard` (empty and 0 unless the flag is on), one line each in
  `BattalionCtl.tick`, `Battalions.multi` / `auto_place`, `DeckField._deploy_lines` / `_battle_tick` / `results`,
  `DeckScreen._ready`, `BattleCommands` and `QuickBattle`.
- `tests/slice_bench.tscn`: the benchmark below (and, with `SLICE_CHECK=1`, the CI check that `quick_battle.tscn` runs:
  the bonds turn off out of range and when their source dies and come back, small boxes from the first cards survive a
  save, a bad deployment costs more than a good one in B, a C battle runs to its end with no king input, the baseline
  has no bonds or commander). `tests/slice_shots.tscn` takes the stills below.

![B: the bonds on the field and in the list](slice_B_front.png)
![C: the overhead view, the selected battalion and the command bar](slice_C_front.png)

## The fixture

- **Cards** (identical in every fight): Shield Bearers, Spear Band, Club Band, Khopesh Warriors, Slingers, Composite
  Bowmen, Temple Drummers, and three rares as sidegrades: Immortals (they stand back up), War Chariot and Chariot
  Archers (they ride round). 9 troops each, seasoning 2.2.
- **Encounters** (existing stages, their own army, order of battle and field; enemy numbers scaled so the baseline is
  a real fight): **front** = stage 10, Neo-Babylonian Empire (spears and axes charge, x1.35); **flank** = stage 17,
  Gallic Confederation (horsemen ride round both ends, x0.42); **ranged** = stage 12, Greek City-State Coalition (half
  the army shoots, x1.05).
- **Deployments**: A good puts the melee in the front row and the shooters behind; A bad the reverse. B and C good:
  front = a holding shield line, a screened and supporting archer box behind it, chariots reinforcing on the flank;
  flank = two squares on the wings and the centre holding; ranged = an assault box moving in skirmish order, the
  support box reinforcing it, riders swinging round. B and C bad: the boxes split up, march alone in columns or stand
  in the open, the support card away from the fighting. All in `Slice.LAYOUTS`.
- **Seeds**: six (1000, 1037, ... 1185). A seed fixes the enemy's make-up, the field and every roll, so each mode and
  deployment meets exactly the same battle. Every fight is a quick battle (the real ticks, no 3D) with the king on
  autopilot (C: at his post, the autopilot commander). Reproducible: a rerun gives the same numbers.
- **Control**: "C, no orders" is C with the commander switched off (`SLICE_NOCMD=1`): the king held back and nobody
  giving orders, to separate what the orders do from what keeping the king out does.

Run it: `SLICE_SEEDS=6 SLICE_OUT=bench.json godot --headless --path . res://tests/slice_bench.tscn` (about 35 minutes
on one core; `SLICE_ENCS=front` and `SLICE_MODES=B` narrow it; run one encounter per process to go faster).

## Results (6 seeds per row, 144 fights)

| Mode | Deployment | Win % | Troops lost % | Battle s | King's share of damage % | King fell | Orders a battle |
|---|---|---:|---:|---:|---:|---:|---:|
| A | good | 94 | 22 | 26 | 1.6 | 1/18 | 0 |
| A | bad | 94 | 20 | 27 | 1.8 | 1/18 | 0 |
| B | good | 100 | 42 | 43 | 1.0 | 0/18 | 0 |
| B | bad | 28 | 65 | 41 | 1.4 | 13/18 | 0 |
| C | good | 100 | 50 | 44 | 0.0 | 0/18 | 2.4 |
| C | bad | 67 | 64 | 44 | 0.2 | 6/18 | 2.6 |
| C, no orders | good | 94 | 50 | 46 | 0.0 | 1/18 | 0 |
| C, no orders | bad | 28 | 80 | 51 | 0.8 | 13/18 | 0 |

By encounter:

| Encounter | Mode | Deployment | Win % | Troops lost % | Battle s | Enemy left % | King's share % | King fell | Orders | First order s |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| front | A | good | 83 | 21 | 24 | 12 | 1.1 | 1/6 | 0 | - |
| front | A | bad | 100 | 28 | 26 | 0 | 1.2 | 0/6 | 0 | - |
| front | B | good | 100 | 24 | 40 | 0 | 1.0 | 0/6 | 0 | - |
| front | B | bad | 17 | 87 | 48 | 37 | 0.6 | 5/6 | 0 | - |
| front | C | good | 100 | 29 | 36 | 0 | 0.0 | 0/6 | 2.2 | 5 |
| front | C | bad | 67 | 82 | 48 | 16 | 0.2 | 2/6 | 2.2 | 4 |
| front | C, no orders | good | 100 | 31 | 43 | 0 | 0.0 | 0/6 | 0 | - |
| front | C, no orders | bad | 0 | 94 | 55 | 33 | 1.1 | 6/6 | 0 | - |
| flank | A | good | 100 | 20 | 22 | 0 | 1.7 | 0/6 | 0 | - |
| flank | A | bad | 100 | 8 | 20 | 0 | 1.8 | 0/6 | 0 | - |
| flank | B | good | 100 | 59 | 47 | 0 | 0.4 | 0/6 | 0 | - |
| flank | B | bad | 67 | 55 | 43 | 7 | 1.8 | 2/6 | 0 | - |
| flank | C | good | 100 | 65 | 47 | 0 | 0.0 | 0/6 | 2.3 | 33 |
| flank | C | bad | 67 | 52 | 38 | 2 | 0.1 | 2/6 | 3.2 | 4 |
| flank | C, no orders | good | 100 | 67 | 50 | 0 | 0.0 | 0/6 | 0 | - |
| flank | C, no orders | bad | 83 | 66 | 53 | 2 | 0.2 | 1/6 | 0 | - |
| ranged | A | good | 100 | 26 | 32 | 0 | 2.0 | 0/6 | 0 | - |
| ranged | A | bad | 83 | 23 | 34 | 9 | 2.4 | 1/6 | 0 | - |
| ranged | B | good | 100 | 43 | 41 | 0 | 1.3 | 0/6 | 0 | - |
| ranged | B | bad | 0 | 54 | 32 | 65 | 2.2 | 6/6 | 0 | - |
| ranged | C | good | 100 | 55 | 48 | 0 | 0.0 | 0/6 | 2.8 | 4 |
| ranged | C | bad | 67 | 58 | 45 | 15 | 0.4 | 2/6 | 2.5 | 7 |
| ranged | C, no orders | good | 83 | 50 | 45 | 2 | 0.1 | 1/6 | 0 | - |
| ranged | C, no orders | bad | 0 | 81 | 46 | 54 | 1.0 | 6/6 | 0 | - |

Bond time (box-seconds a battle): B good: support 27, screen 13, brace 81, pincer 31; B bad: support 0, screen 0,
brace 62, pincer 3. The good deployments are the ones that keep their bonds; the bad ones lose them at once.

The autopilot commander's 91 orders over 36 C battles: 47 to counter a flank, 40 to bring a box left out of the fight
in, 4 to meet a threat to the king. "Enemy left %" is the share of the enemy still standing when the battle ended
(the king fell or time ran out). Win % with 6 seeds moves in steps of 17 points: read the gaps, not the last digit.

## What it says

1. **In the current game deployment does not matter (A).** The same cards win 94% placed well or badly, and lose about
   the same (22% vs 20%). One box of ten fights as ten free companies; where they stand barely changes the outcome. The
   king's own damage is 1-2% of the army's: he is not the actor, but he still falls (and loses the battle) as often as
   the army does in A's few losses. This confirms #44 and #45's premise in numbers.
2. **B makes deployment decisive.** Good 100% vs bad 28% wins, 42% vs 65% troops lost, on identical cards and seeds,
   in all three encounters (front: 100 vs 17; ranged: 100 vs 0; flank: 100 vs 67). The live bonds are what the good
   deployments keep and the bad ones lose. #44's and #48's acceptance ("materially different results with sensible vs
   poor deployment") is met on all three fixtures.
3. **B's battalions bleed more than A's free companies** (42% vs 22% lost in the good deployments; the flank fixture
   is worst, 59%). Boxes halt at the line and fight as blocks, the ranged and support men stay in the box instead of
   standing off, and the enemy's flankers catch them. This is the existing box controller's attrition, not the bonds
   (the bonds only add bonuses). It must be tuned before B ships.
4. **C's orders rescue bad deployments.** With the commander giving about 2.5 orders a battle, bad deployments win 67%
   instead of 28% (C without orders) and the king falls 6 times in 18 instead of 13; good deployments stay at 100%.
   The orders answer the enemy's moves (half of them counter a flank), and the first comes 4-7 s into the fight
   (33 s in the flank encounter, when the horsemen arrive). The king did 0-0.2% of the damage: a battle is completed
   without attacking or dodging as the king.
5. **Holding the king back costs the army his aura.** C and C-without-orders lose 50% in good deployments against B's
   42% with the king on autopilot near the army (his aura: +25% damage nearby). In an experiment letting the C king
   follow behind the army without fighting (`SLICE_KING=follow`, 2 seeds), good-deployment losses fell to roughly B's level. A commander king needs his
   presence somewhere: an aura carried by the selected battalion or a banner, for example.
6. **Not measured here:** fun, agency, clarity and the intermission. The sim cannot say whether picking orders every
   4 s is fun or busywork, or whether the rings and the list read well at a glance. That needs the manual sessions
   (#51); the flags above make them one URL each.

## Recommendation

Adopt **B as the core loop** (small, editable battalions from wave 1, default orders, live bonds) and carry **C's
orders as a light layer on top**, kept behind its flag until people have played it:

- B is the change that makes the deck's placement a real decision (point 2); C's orders are what let a player recover
  from a bad plan (point 4), at a low rate (2-3 orders a battle, 4 s cooldown), without the king's action controls.
- Before rolling B out across the roster: tune the box controller's attrition (point 3; the flank fixture is the one
  to watch), and give the commander king a stand-in for his aura (point 5).
- Then run the manual sessions on the same three URLs, good and bad (`?slice=A|B|C&enc=...&deploy=...`), recording
  time to first decision, agency and clarity per #51, and check that the debrief names the counter (B's list already
  says why each bond is on).
- Keep the current mode (A) as the default until those sessions agree.
