# Card art brief

This brief is for generating the trading-card pictures.
- **The list of every picture needed:** `design/cards/card_art_list.csv` (729 rows), rebuilt by
  `python3 tools/card_art_list.py`.
- **Where the picture sits on each card design:** `design/cards/card_art_template.png`.
- **A canvas guide at the recommended size:** `design/cards/card_art_canvas_1024x896.png`.

## How the cards are drawn (the detail level)
- **Card size:** 60 × 84 "card units". The frames are pixel art at **120 × 168 px** (2 px per unit).
  - They use about 40 colours, 1-px dark outlines and hard colour bands, with no soft gradients or blur.
  - The game scales them up with nearest-neighbour (crisp pixels). Text, numbers and stat bars are drawn by the game
    on top.
- **The four designs, by the age a card was won in:**

  | Design | Ages | Reference |
  |---|---|---|
  | Vintage | 1–3 | worn cream card stock, script name banner |
  | Royal | 4–5 | gold trim, laurels and crest |
  | Neon | 6–8 | chamfered tech frame with a glow |
  | Crystal | 9 | faceted crystal frame and hex plate |

- **Every design shows the same stats in the same place:**
  - four rows (attack, health, range, speed), each an icon, a 5-segment bar and a number;
  - the troop count in a medallion on the right.
- **Rarity** changes the frame material:
  - common: silver or steel;
  - uncommon: green;
  - rare: blue;
  - epic: purple;
  - legendary: gold with laurels;
  - mythic: ruby and gold;
  - secret: diamond or prism.
- **The picture** fills an art window of about 52 × 45 units, shown in-game at **128 × 112 px**.

## What to deliver per picture
- **Size and format:** 1024 × 896 px (8:7) or larger, PNG, no text, no frame, no border.
  - The game crops slightly differently per design: the window's aspect is 1.11 on Vintage and Neon, 1.20 on Royal
    and Crystal.
  - It downsizes to 128 × 112 and reduces to a pixel-art palette (about 48 colours, light dither).
  - So big shapes and strong lighting read better than fine texture.
- **Safe area:** keep the face and shoulders inside the yellow box (8% in from the sides, top 80% of the height).
  - On Vintage and Neon, the name banner or strip covers the bottom ~15%.
- **The look:** a heroic head-and-shoulders bust, low camera angle, three-quarter view, chin up, looking up and off to
  one side, as in the references.
  - **Light:** a warm key light from the upper left and a coloured rim light from behind.
  - **Backdrop:** a glowing backdrop of god rays or atmosphere, tinted by age:
    - ages 1–3: warm sunlit, dusty;
    - ages 4–5: fire-red and gold;
    - ages 6–8: smoky, with neon accents;
    - age 9: cold blue-violet sci-fi.
- **Creatures and machines:** a head-and-neck bust, or a low-angle "hero shot" of the machine.
- **Live cards** (the `live loop` column says **yes**): optionally a short seamless loop, delivered as **12 frames**
  (the same size, named `<key>_live_01.png` … `_12.png`) or a 1.5-second looping video.
  - Use gentle motion: breathing, hair and cape sway, a blink, a slow light sweep, drifting embers.
  - Legendary and better cards are always live; any card can drop as live.

## Naming
Name each file by the `key` column, for example `w3_hector.png` or `rec_cadet_brawler.png`.

Drop them in `assets/gen/cardart/`; the game picks them up by name. Until a key has a picture, the card shows the
unit's sprite or the generated bust.

## The list (`card_art_list.csv`)
| priority | what | count |
|---|---|---|
| 1 | campaign bosses (army leaders) | 42 |
| 2 | enemy troops of the 100 stages (6 per army) and your recruits | 600 + 77 |
| 3 | Warband creatures | 10 |

The columns are:
- `key`, `file`;
- `card name`, `type`;
- `stage`, `age`, `card design`;
- `army / style`, `role / category`;
- `live loop`;
- `scene notes`, which hold the stage's arena and tactic, handy as prompt context.

**Note:** the recruit pool will be reworked to 100 age-specific soldiers (11 per age). Hold off on the 77 recruits
until that lands; the bosses and stage armies are stable.
