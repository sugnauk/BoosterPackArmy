# Campaign art: the standard

One folder per stage: `design/art/wNNN/` (w001 ... w100). Each holds the stage's six enemy units, and its boss
when the stage has one. `tools/cut_sprites.py` cuts a whole sheet into units; `tools/halve_sprites.py` halves
oversized art.

## Size: classic (about 24 px soldiers)

| Unit | Frame | Figure |
|---|---|---|
| Soldier (infantry, archers, support) | 16 x 24 or 24 x 32 | about 20-24 px tall |
| Elite / guard | 24 x 32 | about 26-30 px tall |
| Boss | 32 x 32 to 48 x 48 | about 32-46 px tall |
| Cavalry, chariot, war beast | 48 x 48 to 64 x 64 | about 32-40 px tall |
| Big beast, vehicle, siege engine | 64 x 64 to 96 x 64 | up to 48 px tall |

Every pixel is a true pixel: one colour, fully opaque or fully transparent, no soft edges. Sprites face right,
feet on the bottom row, transparent background (PNG). A dark outline, light from the upper left.

All soldiers in a stage share one scale, and every stage shares the same scale, so a soldier is the same height
in every army.

## Directions

Only the side view (facing right) is needed. tools/animate_sprites.py turns it into every direction, each one animated
with the same 8 frames:

- side (E; the game mirrors it for W)
- three-quarter toward the camera (SE / SW) and away from it (NE / NW)
- front (S, coming toward the camera) and back (N, going away)

Nothing is mirrored into a front view: mirroring doubled shields, crests and heads. Instead, humanoids turn almost to
face the camera, or almost to show their back with the face in hair colour. Beasts are foreshortened: the far end is
squeezed, the head kept. Chariots keep the car and driver and squeeze the horses.

The game picks the view from the way the unit moves (or faces its foe), with gaps between the bands so units don't
flicker. A hand-drawn view always wins over a turned one: put `<unit>_se.png`, `_ne.png`, `_front.png` or `_back.png`
next to the side view (`units/` in a stage zip).

## Naming

`wNNN/<unit>.png` in the roster's order (front, reach, ranged, support, elite, sixth), and `boss_<name>.png`.
For example, wave 3:
`shieldbearers.png`, `spearmen.png`, `archers.png`, `signalers.png`, `chariots.png`, `royal_guard.png`,
`boss_hector.png`.

## What's in

| Wave | Army | State |
|---|---|---|
| 1 | Neanderthal Tribe | Supplied at classic size (soldiers 13-22 px, cave bear 64 x 64). The earlier HD originals are kept in `w001/hd/`. |
| 2 | Bronze Age Tribe | Supplied at classic size (soldiers 14-24 px, cave bear 64 x 64). |
| 3 | Trojan Army + Hector | Supplied at classic size. The spearman is drawn smaller (14 px) than the others (16-21 px). |
| 4 | Hittite Empire | Supplied at classic size (soldiers 19-24 px, heavy chariot 64 x 64). |
| 5 | Achaean Army + Achilles | Supplied at classic size (soldiers 16-20 px, champions 28, Achilles 48 x 48, chariot 64 x 64). |
| 6 | Egyptian New Kingdom | Supplied at classic size (soldiers 15-24 px, chariot 64 x 64). |
| 7 | Eastern Zhou Warbands + Sun Tzu | Imported from c9a53a91-Eastern_Zhou_Warbands_Level_07.zip (soldiers 14-24 px). |
| 8 | Neo-Assyrian Empire | Imported from 12b0bc32-Neo_Assyrian_Empire_Level_08.zip (soldiers 16-32 px). |
| 9 | Kingdom of Kush | Imported from 088cc448-Kingdom_of_Kush_Level_09.zip (soldiers 16-23 px). |
| 10 | Spartan Army + Leonidas | Imported from 593b9834-Spartan_Army_Level_10.zip (soldiers 16-32 px). |
| 11 | Neo-Babylonian Empire | Imported from b5cfa688-Neo_Babylonian_Empire_Level_11.zip (soldiers 15-32 px). |
