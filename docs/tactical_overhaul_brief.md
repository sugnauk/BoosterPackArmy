# Booster Pack Armies — Tactical Warfare and Positional Gameplay Overhaul

## 1. Core design objective

Develop the existing game into a genuinely strategic, positional army warfare roguelike rather than a simulator where purchasing and deploying the largest possible army guarantees victory.

The player should be rewarded for understanding enemy compositions, exploiting weaknesses, constructing effective formations and positioning battalions intelligently.

Take gameplay inspiration from Total War, Mechabellum, Totally Accurate Battle Simulator, Teamfight Tactics and Balatro, whilst maintaining the game's own identity.

The fundamental gameplay pillars should be:

- Tactical positioning.
- Army composition.
- Battalion formations.
- Directional combat.
- Configurable troop behaviours.
- Positional synergies.
- Persistent casualties.
- Adaptation between encounters.
- Booster pack progression.

Do not introduce morale, fear, panic, routing or involuntary retreat mechanics. Battlefield outcomes should be determined by tangible combat mechanics and tactical decisions.

## 2. Three-stage battle system

### Stage 1 — Reconnaissance

Before deployment, reveal the enemy army on the opposing battlefield.

Allow the player to inspect:

- Enemy troop types and quantities.
- Battalion formations.
- Starting positions.
- Attack, health, range and movement speed.
- Special abilities.
- Troop classifications.
- Battlefield terrain and obstacles.
- Enemy strengths and weaknesses.

The player should have sufficient information to construct an effective counter-formation.

For example, if the enemy has several cavalry battalions positioned on its left flank, the player should recognise the threat and reposition defensive troops accordingly.

Exact enemy movement orders and targeting intentions do not necessarily need to be revealed.

Reconnaissance should encourage deliberate tactical preparation rather than blind deckbuilding.

### Stage 2 — Deployment

Allow the player to freely arrange their existing battalions across the deployment grid.

Each battalion should have configurable:

- Starting position.
- Facing direction.
- Formation.
- Movement behaviour.
- Targeting priority.
- Engagement orders.

When selecting a battalion, display relevant information through battlefield overlays:

- Attack range.
- Defensive coverage.
- Intended movement direction.
- Potential flanking routes.
- Adjacency synergies.
- Protected friendly battalions.

The deployment phase should be the primary strategic component of the game.

Players should regularly reconsider their existing formations rather than simply adding newly acquired troops to empty grid spaces.

### Stage 3 — Battle

Once the player presses Start, battalions leave their deployment positions and execute their assigned behaviours autonomously.

The player controls their customised king, general or commander, whose death results in defeat.

The commander should primarily observe the battle whilst possessing a limited number of tactical abilities.

Avoid turning the game into a conventional micromanagement-heavy RTS. The majority of tactical decisions should occur before combat begins.

## 3. Directional combat and protection

Defensive capabilities should depend on the direction from which attacks originate.

Examples:

- Shield infantry resist frontal attacks but are vulnerable from behind.
- Spearmen brace against incoming cavalry charges.
- Archers benefit from infantry positioned between them and enemies.
- Defensive battalions intercept enemies attempting to reach vulnerable units.
- Heavy infantry can physically prevent enemies from advancing.
- Cavalry become more effective when attacking exposed sides.

Facing direction should be a meaningful deployment decision.

A defensive battalion facing the wrong direction should be noticeably less effective than an identical battalion positioned correctly.

## 4. Physical obstruction and engagement

Troops must physically interact with one another rather than simply passing through opposing formations.

Implement mechanics whereby:

- Infantry lines obstruct enemy movement.
- Gaps in formations create opportunities for penetration.
- Engaged battalions cannot immediately disengage without consequences.
- Narrow passages favour defensive formations.
- Excessively concentrated armies suffer from congestion.
- Fast-moving units can become trapped behind slower friendly troops.
- Defensive troops can intercept advancing enemies.
- Heavy charges can physically disrupt defensive formations.

Ensure pathfinding supports intelligent movement around obstacles and formations without causing excessive computational overhead.

The battlefield should behave like a physical environment rather than a collection of independent NPCs attacking their nearest targets.

## 5. Flanking and encirclement

Flanking should be a fundamental battlefield mechanic rather than a superficial damage multiplier.

Fast-moving battalions should be capable of moving around enemy formations and attacking vulnerable ranged units, support units or commanders.

Successful flanking attacks should be capable of:

- Bypassing frontal protection.
- Physically disrupting defensive formations.
- Interrupting ranged attacks.
- Exposing vulnerable troops.
- Forcing defenders to divide their attention.
- Creating opportunities for friendly troops to advance.

Players should actively respond to visible enemy flankers by:

- Reinforcing exposed sides.
- Deploying anti-cavalry battalions.
- Positioning defensive reserves.
- Protecting vulnerable ranged troops.
- Preparing counter-flanking manoeuvres.
- Adjusting the position of their commander.

A strong central formation should not automatically protect an army from attacks originating elsewhere.

## 6. Physical formation integrity

Formation integrity should emerge from physical positioning and troop interactions, not an abstract morale statistic.

A continuous line of spearmen should be considerably more effective at stopping cavalry than the same number of isolated spearmen.

Implement the following mechanics:

### Formation breaches

Casualties create physical gaps that enemy troops can exploit.

### Encirclement

Surrounded battalions struggle to defend effectively against attacks from multiple directions.

### Isolation

Battalions separated from supporting troops lose relevant dynamic positional synergies.

### Congestion

Excessively concentrated troops obstruct one another and become vulnerable to area attacks.

### Physical disruption

Heavy charges and powerful attacks can displace soldiers and create openings in defensive lines.

### Exposure

Destroyed frontline battalions leave ranged troops, support units and commanders vulnerable.

### Overextension

Fast-moving troops risk advancing beyond their supporting battalions, leaving themselves exposed.

All these consequences should be visually apparent and mechanically consistent.

Do not implement morale, panic, fear, routing or automatic retreats caused by casualties.

## 7. Battalion formations

Allow battalions to adopt formations that meaningfully affect their battlefield performance.

| Formation | Tactical purpose | Primary weakness |
|---|---|---|
| Line | Maximum frontal coverage | Vulnerable to flank attacks |
| Column | Efficient movement through narrow spaces | Limited frontal engagement |
| Square | Protection from multiple directions | Reduced mobility |
| Wedge | Concentrated offensive breakthrough | Exposed sides |
| Loose | Reduced vulnerability to area attacks | Weak defensive cohesion |
| Shield wall | Strong frontal protection | Slow movement |
| Crescent | Partial encirclement | Vulnerable centre if stretched |
| Staggered | Flexible engagement and ranged coverage | Less concentrated defence |

Not every troop type should have access to every formation.

Formation availability should depend on troop classification, equipment and battlefield role.

Formations should remain functional during movement where appropriate, but naturally deteriorate as soldiers are killed or physically displaced.

## 8. Configurable battalion behaviours

Introduce tactical orders that players assign before combat.

| Order | Behaviour |
|---|---|
| Advance | Move towards and engage opposing troops. |
| Hold | Maintain position and engage approaching enemies. |
| Flank left | Attempt to bypass the enemy's left side. |
| Flank right | Attempt to bypass the enemy's right side. |
| Protect | Defend an assigned friendly battalion. |
| Bodyguard | Remain close to the player's commander. |
| Intercept | Prioritise approaching enemy flankers. |
| Skirmish | Attack whilst maintaining distance. |
| Charge | Rapidly close distance and disrupt enemy formations. |
| Reserve | Remain behind the frontline until reinforcement is required. |
| Hunt ranged | Prioritise vulnerable enemy ranged units. |
| Focus commander | Attempt to reach the opposing commander. |
| Countercharge | Engage approaching offensive troops before they reach friendly formations. |

Each behaviour must interact meaningfully with starting position, movement speed, attack range, formation and surrounding troops.

Not every battalion should have access to every order.

Ensure troop behaviours are predictable enough that players can construct deliberate strategies.

## 9. Troop classifications and battlefield roles

Expand the distinction between troop classifications beyond statistical differences.

| Classification | Primary battlefield purpose |
|---|---|
| Light infantry | Flexible engagement and rapid movement |
| Heavy infantry | Sustained frontline combat |
| Shield infantry | Physical obstruction and directional protection |
| Spearmen | Anti-cavalry defence and formation control |
| Archers | Sustained ranged damage |
| Skirmishers | Mobile ranged harassment |
| Light cavalry | Flanking and hunting vulnerable units |
| Heavy cavalry | Charges and formation disruption |
| Artillery | Long-range and area damage |
| Engineers | Battlefield obstacles and fortifications |
| Support | Healing, ammunition or combat enhancements |
| Royal guard | Commander protection |
| Elite infantry | Specialised high-value combat roles |
| Siege units | Destruction of defensive structures |

Each classification should have identifiable strengths, weaknesses and tactical counters.

Higher-rarity troops should introduce interesting abilities and strategic opportunities rather than simply possessing superior statistics.

## 10. Balatro-style positional synergies

Preserve the existing adjacency-based synergy system, but ensure bonuses have meaningful battlefield applications.

Examples include:

- **Shield Wall:** Adjacent shield battalions increase frontal defensive coverage.
- **Pike Formation:** Connected spearmen become more effective against cavalry.
- **Protected Archers:** Archers positioned behind defensive infantry receive protection.
- **Hammer and Anvil:** Cavalry gain bonuses when attacking enemies already engaged by friendly infantry.
- **Royal Guard:** Defensive battalions near the commander improve commander survivability.
- **Crossfire:** Ranged battalions attacking the same enemy from different directions gain effectiveness.
- **Combined Arms:** Complementary troop classifications improve one another's battlefield performance.
- **Layered Defence:** Multiple defensive lines provide successive layers of protection.
- **Spear Screen:** Spearmen positioned near ranged troops intercept approaching cavalry.
- **Siege Escort:** Infantry protect artillery from close-range attackers.
- **Concentrated Fire:** Multiple ranged battalions targeting the same enemy improve their effectiveness.
- **Countercharge:** Cavalry positioned behind defensive infantry gain benefits when intercepting engaged enemies.

Distinguish between two types of synergy.

### Deployment synergies

Bonuses determined by starting positions that persist throughout the encounter.

These preserve the roguelike buildcrafting element and allow players to construct powerful combinations.

### Dynamic battlefield synergies

Bonuses that activate or deactivate depending on actual battlefield positions and engagements.

These reward effective formations and troop behaviours during combat.

Clearly communicate which category each synergy belongs to.

## 11. Prevent quantity-based gameplay

Purchasing more troops must not automatically be the optimal strategy.

Introduce meaningful limitations and trade-offs through:

- Commander leadership capacity.
- Battalion deployment costs.
- Limited battlefield space.
- Physical congestion.
- Vulnerability to area-of-effect attacks.
- Reserve battalions.
- Troop classification counters.
- Formation requirements.

Players should be able to own more battalions than they can deploy, allowing them to construct specialised armies for different encounters.

Avoid imposing unnecessarily restrictive limits that undermine the spectacle of commanding enormous armies.

A smaller, intelligently positioned army should be capable of defeating a larger, poorly positioned army.

However, numerical superiority should remain valuable when used effectively.

## 12. Persistent casualties and adaptation

Preserve troop casualties between encounters.

A successful formation in one battle may become ineffective in the next because a critical supporting battalion has suffered losses or been destroyed.

The player must continually adapt by:

- Repositioning surviving battalions.
- Replacing destroyed troops.
- Reconstructing synergies.
- Purchasing booster packs.
- Incorporating newly acquired enemy troops.
- Changing formations to counter upcoming encounters.

Partially depleted battalions should remain usable, with their reduced physical size affecting their battlefield coverage and combat effectiveness.

Maintain the existing booster pack acquisition system as the primary army-building mechanic.

After defeating an enemy army, the player should have an opportunity to acquire troops from that army's booster pack.

Preserve the excitement of opening booster packs, discovering rare troops and constructing increasingly powerful army combinations.

## 13. Enemy encounter design

Each of the 100 historical and fictional armies should present a distinct tactical problem.

Examples include:

- Heavy cavalry concentrated on one flank.
- Defensive spear walls.
- Ranged-heavy armies requiring aggressive engagement.
- Fast-moving encirclement armies.
- Heavily fortified positions.
- Large infantry hordes.
- Elite armies with limited numbers.
- Reinforcement-based armies.
- Artillery-heavy armies.
- Armies built around protecting a powerful commander.
- Armies that deliberately exploit gaps in opposing formations.

Boss encounters should introduce distinctive formations, abilities, reinforcement patterns or battlefield conditions.

Avoid making historical progression purely statistical.

Enemy armies should become more tactically sophisticated as the player progresses through the ages.

## 14. Battlefield terrain

Introduce terrain gradually to create additional positional considerations.

| Terrain | Gameplay effect |
|---|---|
| Narrow passages | Restrict movement and favour defensive formations |
| High ground | Improve relevant ranged capabilities |
| Forests | Obstruct visibility and movement |
| Mud | Reduce movement speed |
| Rivers | Restrict crossing opportunities |
| Fortifications | Provide physical protection |
| Open plains | Favour mobile troops and cavalry |
| Urban environments | Restrict large formations |
| Bridges | Create concentrated engagement points |

Terrain should be visible during reconnaissance and influence deployment decisions.

Do not introduce terrain solely for visual variety. Each terrain type should create an identifiable tactical opportunity or disadvantage.

## 15. Commander gameplay

The player-controlled commander should function similarly to a chess king: strategically important, vulnerable and worth protecting.

The commander should possess a limited selection of abilities, potentially including:

- Repositioning a selected battalion.
- Activating a defensive ability.
- Calling reserve troops into combat.
- Temporarily enhancing nearby troops.
- Ordering a concentrated attack.
- Emergency movement or escape abilities.

Commander abilities should be limited by cooldowns, charges or another clearly communicated resource.

The commander must not become so powerful that intelligent army deployment becomes irrelevant.

Commander positioning should remain a significant tactical consideration throughout combat.

## 16. Tactical feedback and post-battle analysis

After each battle, provide an informative breakdown explaining why the player won or lost.

Include:

- Damage dealt and received per battalion.
- Casualties.
- Successful flanking attacks.
- Formation breaches.
- Defensive interceptions.
- Synergy effectiveness.
- Commander damage.
- Time spent engaging enemies.
- Damage prevented.
- Underperforming battalions.
- Overextended battalions.
- Surviving army strength.

Where possible, identify major tactical events.

For example:

- Enemy cavalry penetrated the right flank.
- The frontline collapsed, exposing three ranged battalions.
- Friendly cavalry became isolated from supporting infantry.
- Two battalions failed to engage due to congestion.
- Royal guards intercepted an attack against the commander.

Players should understand their mistakes and be able to improve their deployment in subsequent encounters.

## 17. Implementation priorities

Inspect the existing game engine and codebase before making changes.

Preserve existing assets, historical armies, booster packs, character models and functional systems wherever possible.

Prioritise implementation in the following order:

1. Enemy reconnaissance and inspection.
2. Battalion targeting and configurable orders.
3. Physical collision and engagement.
4. Directional defence.
5. Flanking and interception.
6. Battalion formations.
7. Physical formation integrity.
8. Dynamic positional synergies.
9. Deployment capacity.
10. Persistent casualty integration.
11. Battlefield terrain.
12. Commander abilities.
13. Post-battle tactical analysis.

Build and test each major system independently before introducing additional complexity.

All numerical values should be configurable for balancing.

Prioritise performance, particularly when simulating large numbers of individual soldiers.

## 18. Testing and acceptance criteria

Create controlled test encounters using identical army compositions but different starting formations and tactical orders.

Test whether:

- A protected ranged formation defeats an exposed ranged formation.
- Spearmen positioned correctly intercept enemy cavalry.
- Exposed flanks create meaningful vulnerabilities.
- A concentrated offensive formation can breach a weak defensive line.
- Defensive reserves can prevent an enemy breakthrough.
- Poorly positioned cavalry become isolated.
- Excessive troop concentration creates disadvantages.
- Different formations produce substantially different outcomes.
- A smaller, intelligently positioned army can defeat a larger, poorly positioned army.
- Persistent casualties encourage adaptation between encounters.
- The player can understand why a formation succeeded or failed.

If changing troop positions and orders does not substantially affect battle outcomes, the tactical system has failed its primary design objective.

Do not compensate for weak positional gameplay by introducing additional statistical progression systems.

## Final design philosophy

The game should combine the excitement of opening booster packs and discovering powerful synergies with the satisfaction of commanding a strategically organised army.

The player should not simply ask:

"How can I make my army stronger?"

They should also ask:

"How can I use the army I already possess to defeat this specific opponent?"

Booster packs determine the resources available to the player. Tactical intelligence determines how effectively those resources are used.

Positioning must be a fundamental determinant of victory, not merely a method of activating statistical bonuses.
