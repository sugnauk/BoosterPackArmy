"""Battle-shot recipes: the art for finish cards (Bronze Honour and up). Same pipeline as recipes.py, but each troop is
caught mid-battle against an enemy of its own age: a clash line, many soldiers, projectiles in the air, fires and
smoke, and a detailed backdrop (a city, fortress, fleet or camp). Rendered as shot "battle".
python3 battles.py [id ...]"""
import json, os, random, subprocess, sys
from recipes import M, U



def host(glbs, n, x0, x1, y0, y1, rot, actions=("Attack", "Attack", "Walk"), seed=1, jitter=20, sp=1.15):
    """n soldiers on a jittered grid filling a box (no overlaps), cycling through glbs and actions."""
    r = random.Random(seed)
    cells = [(x0 + (i + 0.5) * sp, y0 + (j + 0.5) * sp) for i in range(max(1, int((x1 - x0) / sp))) for j in range(max(1, int((y1 - y0) / sp)))]
    r.shuffle(cells)
    cells.sort(key=lambda c: c[1] + r.uniform(0, 4))       # fill the front rows first
    out = []
    for i, (x, y) in enumerate(cells[:n]):
        x += r.uniform(-0.25, 0.25) * sp
        y += r.uniform(-0.25, 0.25) * sp
        out.append(U(glbs[i % len(glbs)], round(x, 2), round(y, 2), rot + r.uniform(-jitter, jitter), actions[i % len(actions)],
                     r.randint(0, 24), hero=False))
    return out


B = {
    "hoplite": {
        "title": "Marathon: the phalanx crashes into the Persian line",
        "where": "The plain of Marathon, the Persian camp burning, their ships in the bay beyond",
        "when": "Late afternoon", "weather": "arrow storm, dust, smoke from the camp",
        "enemy": "Persian Immortals and archers",
        "units": [U("greek_city_state_coalition/hoplites.glb", -0.7, 0, 75, "Attack", 12)]
                 + host(["greek_city_state_coalition/hoplites.glb"], 18, -6, -0.5, 0.6, 15, 80, seed=2)
                 + host(["achaemenid_persian_empire/persian_immortals.glb", "achaemenid_persian_empire/persian_archers.glb",
                         "achaemenid_persian_empire/achaemenid_persian_champions.glb"], 18, 0.5, 6.5, -0.3, 15, -100, seed=3),
        "pieces": [{"kind": "volley", "x": -2, "y": 6, "z": 6.5, "w": 7, "d": 5, "h": 2.5, "n": 70, "dir": [-1, -0.2, -0.55]},
                   {"kind": "field", "x": 10, "y": 22, "w": 16, "d": 5, "n": 140, "c": [0.35, 0.28, 0.3], "banners": [0.6, 0.15, 0.2]},
                   {"kind": "field", "x": -14, "y": 18, "w": 10, "d": 5, "n": 90, "c": [0.5, 0.38, 0.25], "banners": [0.2, 0.3, 0.6]},
                   {"kind": "fire", "x": 16, "y": 38, "s": 2.4}, {"kind": "fire", "x": 6, "y": 44, "s": 2.0}, {"kind": "fire", "x": 26, "y": 34, "s": 1.8},
                   {"kind": "water", "x": 0, "y": 120, "sx": 600, "sy": 90, "c": [0.25, 0.38, 0.5]},
                   {"kind": "ship", "x": -10, "y": 86, "s": 2.2, "rot": 80}, {"kind": "ship", "x": 6, "y": 92, "s": 2.2, "rot": 70},
                   {"kind": "ship", "x": 22, "y": 96, "s": 2.2, "rot": 85}, {"kind": "ship", "x": 36, "y": 90, "s": 2.0, "rot": 75},],
        "props": [{"name": "tent@campfire", "x": 14, "y": 36, "s": 2}, {"name": "tent_ruin", "x": 8, "y": 42, "s": 2},
                  {"name": "tent_round@troy", "x": 22, "y": 40, "s": 2}, {"name": "fire_big", "x": 16, "y": 38, "s": 1.5},
                  {"name": "shield_down", "x": -1.4, "y": -1.6}, {"name": "spear_stuck", "x": 1.6, "y": -1.2, "rot": 20},
                  {"name": "arrows", "x": 0.6, "y": -2.0}, {"name": "banner_torn", "x": 3.5, "y": 6, "s": 1.3},
                  {"name": "banner@troy", "x": -4, "y": 5, "s": 1.3}, {"name": "helmet", "x": 0.9, "y": -2.4}],
        "hills": [{"x": -90, "y": 200, "r": 60, "h": 20, "c": [0.62, 0.55, 0.52]}, {"x": 90, "y": 220, "r": 70, "h": 24, "c": [0.6, 0.52, 0.5]}],
        "ground": {"c": [0.62, 0.52, 0.34], "c2": [0.45, 0.38, 0.26], "scale": 0.35},
        "sky": {"top": [0.28, 0.32, 0.5], "mid": [0.9, 0.58, 0.36], "mid_at": 0.08, "horizon": [1.0, 0.78, 0.5], "hi": 0.45},
        "suns": [{"az": 40, "el": 16, "energy": 3.2, "color": [1.0, 0.8, 0.55]}], "ambient": [0.6, 0.55, 0.6, 0.6],
        "smoke": [{"x": 16, "y": 38, "r": 5, "c": [0.22, 0.18, 0.17]}, {"x": 6, "y": 44, "r": 4}, {"x": 26, "y": 34, "r": 4}],
        "post": {"fog": [0.95, 0.75, 0.55], "fog_d": 1.2, "dust": 1, "embers": 40, "grade": [1.05, 0.98, 0.9], "vignette": 0.35, "bloom": 0.6},
        "cam": {"az": -8, "el": 3, "lens": 20, "fit": 0.3, "target_z": 0.55, "shift_x": 0.1, "shift_y": -0.04, "roll": -3, "fstop": 2.8},
    },
    "legionary": {
        "title": "Alesia: the legion holds the rampart against the Gaulish storm",
        "where": "The siege works at Alesia: palisade, towers, the hill-fort burning above",
        "when": "Dusk", "weather": "pila in the air, sleet, smoke",
        "enemy": "Gallic warriors and spearmen",
        "units": [U("roman_republic/legionaries.glb", -0.7, 0, 75, "Attack", 9)]
                 + host(["roman_republic/legionaries.glb", "roman_republic/legionaries.glb", "roman_republic/centurions.glb"], 17, -6, -0.5, 0.6, 15, 80, seed=4)
                 + [U("roman_republic/roman_standard_bearer.glb", -2.4, 2.6, 75, "Idle", 4, hero=False)]
                 + host(["gallic_confederation/celtic_warriors.glb", "gallic_confederation/gallic_spearmen.glb", "gallic_confederation/gallic_skirmishers.glb"],
                        18, 0.5, 6.5, -0.3, 15, -100, seed=5),
        "pieces": [{"kind": "volley", "x": 3, "y": 6, "z": 5, "w": 5, "d": 4, "h": 2, "n": 28, "len": 1.6, "t": 0.04, "dir": [1, 0.3, -0.35], "c": [0.35, 0.3, 0.25]},
                   {"kind": "city", "x": 18, "y": 70, "z": 14, "s": 1.0, "w": 50, "towers": 6, "c": [0.5, 0.42, 0.33], "houses": 30, "roof": [0.35, 0.25, 0.18]},
                   {"kind": "fire", "x": 12, "y": 74, "z": 14, "s": 3.0}, {"kind": "fire", "x": 28, "y": 78, "z": 14, "s": 2.6},
                   {"kind": "fire", "x": 5, "y": 18, "s": 1.4},
                   {"kind": "field", "x": 12, "y": 26, "w": 14, "d": 5, "n": 140, "c": [0.38, 0.32, 0.25], "banners": [0.2, 0.45, 0.3]},],
        "props": [{"name": "palisade", "x": -6, "y": 10, "s": 1.6, "rot": 5}, {"name": "palisade", "x": -1.5, "y": 11, "s": 1.6, "rot": 5},
                  {"name": "tower@rome", "x": -10, "y": 12, "s": 1.6}, {"name": "siege@rome", "x": -14, "y": 20, "s": 1.6},
                  {"name": "stakes@rome", "x": 2.5, "y": -1.6, "rot": 20}, {"name": "banner@rome", "x": -3.5, "y": 6, "s": 1.3},
                  {"name": "shield_down", "x": 1.0, "y": -2.0}, {"name": "sword_stuck", "x": -1.4, "y": -1.8},
                  {"name": "burnt_tree", "x": 8, "y": 16, "s": 1.5}, {"name": "dead_b", "x": -8, "y": 30, "s": 1.6}],
        "hills": [{"x": 18, "y": 78, "r": 44, "h": 14, "c": [0.35, 0.36, 0.32]}, {"x": -60, "y": 120, "r": 60, "h": 24, "c": [0.38, 0.4, 0.44]}],
        "ground": {"c": [0.42, 0.4, 0.32], "c2": [0.3, 0.28, 0.24], "scale": 0.35, "rough": 0.7},
        "sky": {"top": [0.12, 0.13, 0.22], "mid": [0.45, 0.32, 0.36], "mid_at": 0.1, "horizon": [0.9, 0.5, 0.32], "hi": 0.42},
        "suns": [{"az": 70, "el": 6, "energy": 2.0, "color": [1.0, 0.6, 0.35]}], "ambient": [0.45, 0.48, 0.65, 0.6],
        "smoke": [{"x": 12, "y": 74, "z": 14, "r": 7}, {"x": 28, "y": 78, "z": 14, "r": 6}, {"x": 5, "y": 18, "r": 3}],
        "post": {"fog": [0.55, 0.45, 0.48], "fog_d": 1.4, "embers": 45, "snow": 40, "grade": [1.02, 0.97, 1.0], "vignette": 0.4, "bloom": 0.8},
        "cam": {"az": -8, "el": 3.5, "lens": 20, "fit": 0.3, "target_z": 0.55, "shift_x": 0.1, "shift_y": -0.04, "roll": 3, "fstop": 2.8},
    },
    "qin_crossbow": {
        "title": "The crossbow storm at the Great Wall",
        "where": "A Great Wall gate under assault; signal towers smoking along the ridges",
        "when": "Dawn", "weather": "bolt volleys, mist, beacon smoke",
        "enemy": "Eastern Zhou warbands",
        "units": [U("qin_dynasty/crossbowmen.glb", -0.7, 0, 80, "Attack", 13)]
                 + host(["qin_dynasty/crossbowmen.glb", "qin_dynasty/crossbowmen.glb", "qin_dynasty/qin_spearmen.glb"], 18, -6.5, -0.5, 0.6, 15, 85, seed=6)
                 + [U("qin_dynasty/qin_banner_guard.glb", -2.6, 2.8, 80, "Idle", 3, hero=False)]
                 + host(["eastern_zhou_warbands/shield_infantry.glb", "eastern_zhou_warbands/long_spear_line.glb", "eastern_zhou_warbands/chariot_scouts.glb"],
                        16, 3.0, 9, 2, 18, -100, actions=("Walk", "Attack"), seed=7),
        "pieces": [{"kind": "volley", "x": 5, "y": 6, "z": 3.5, "w": 6, "d": 4, "h": 1.5, "n": 60, "len": 0.7, "dir": [1, 0.5, 0.05], "c": [0.22, 0.18, 0.12]},
                   {"kind": "great_wall", "pts": [[-60, 80, 12], [-25, 70, 10], [5, 76, 13], [34, 92, 20], [70, 104, 28]], "h": 4.0, "floor": 0},
                   {"kind": "terraces", "x": 30, "y": 90, "n": 6, "w": 120, "c": [0.45, 0.52, 0.32]},
                   {"kind": "field", "x": 14, "y": 22, "w": 12, "d": 6, "n": 120, "c": [0.3, 0.3, 0.28], "banners": [0.3, 0.3, 0.6]},
                   {"kind": "fire", "x": 5, "y": 76, "z": 17, "s": 2.0}, {"kind": "fire", "x": 34, "y": 92, "z": 24, "s": 2.0},],
        "props": [{"name": "banner@qin", "x": -2.0, "y": 1.5, "s": 1.3}, {"name": "banner@qin", "x": -5, "y": 5, "s": 1.3},
                  {"name": "stakes@qin", "x": 2.6, "y": 9, "rot": 70},
                  {"name": "arrows", "x": 0.8, "y": -1.8}, {"name": "pine_a", "x": -10, "y": 16, "s": 1.6}, {"name": "pine_b", "x": 18, "y": 14, "s": 1.5},
                  {"name": "rock_l", "x": -3, "y": -1.4}],
        "hills": [{"x": -20, "y": 95, "r": 70, "h": 14, "c": [0.5, 0.55, 0.45]}, {"x": 60, "y": 120, "r": 60, "h": 30, "c": [0.5, 0.55, 0.5]}],
        "ground": {"c": [0.6, 0.52, 0.35], "c2": [0.45, 0.42, 0.3], "scale": 0.35},
        "sky": {"top": [0.35, 0.45, 0.6], "mid": [0.95, 0.72, 0.55], "mid_at": 0.06, "horizon": [1.0, 0.86, 0.66], "hi": 0.45},
        "suns": [{"az": 60, "el": 10, "energy": 3.0, "color": [1.0, 0.82, 0.6], "disc": 8, "disc_e": 6}], "ambient": [0.6, 0.62, 0.7, 0.6],
        "smoke": [{"x": 5, "y": 76, "z": 17, "r": 4}, {"x": 34, "y": 92, "z": 24, "r": 4}, {"x": 7, "y": 14, "r": 3}],
        "post": {"fog": [0.92, 0.85, 0.72], "fog_d": 1.6, "mist_band": [0.45, 0.62], "dust": 1, "grade": [1.02, 1.0, 0.95], "vignette": 0.35, "bloom": 0.6},
        "cam": {"az": -12, "el": 3, "lens": 20, "fit": 0.3, "target_z": 0.55, "shift_x": 0.12, "shift_y": -0.04, "roll": -4, "fstop": 2.8},
    },
    "war_chariot": {
        "title": "Kadesh: the chariot wing wheels into the Hittite flank",
        "where": "The Orontes plain below the fortress of Kadesh",
        "when": "Noon", "weather": "dust storm of wheels, arrows, a burning siege tower",
        "enemy": "Hittite heavy chariots and spearmen",
        "units": [U("egyptian_new_kingdom/chariots.glb", -1.6, 0, 85, "Attack", 9)]
                 + host(["egyptian_new_kingdom/chariots.glb", "egyptian_new_kingdom/archers.glb", "egyptian_new_kingdom/egyptian_spearmen.glb"], 12, -10, -1.2, 2.5, 20, 85, seed=8, sp=2.0)
                 + host(["hittite_empire/heavy_chariots.glb", "hittite_empire/hittite_spearmen.glb", "hittite_empire/hittite_skirmishers.glb"], 16, 0.8, 9, -0.5, 20, -100, seed=9, sp=1.7),
        "pieces": [{"kind": "volley", "x": 2, "y": 4, "z": 4.5, "w": 6, "d": 4, "h": 1.5, "n": 50, "dir": [1, 0.2, -0.25]},
                   {"kind": "city", "x": 20, "y": 64, "z": 6, "s": 1.0, "w": 46, "towers": 5, "c": [0.82, 0.7, 0.52], "houses": 24},
                   {"kind": "water", "x": 0, "y": 44, "sx": 300, "sy": 8, "c": [0.3, 0.45, 0.5]},
                   {"kind": "field", "x": 14, "y": 26, "w": 16, "d": 5, "n": 140, "c": [0.45, 0.35, 0.25], "banners": [0.6, 0.3, 0.15]},
                   {"kind": "fire", "x": 6, "y": 22, "s": 2.0},
                   {"kind": "obelisk", "x": -18, "y": 30, "h": 9}],
        "props": [{"name": "siege@egypt", "x": 6, "y": 22, "s": 1.8}, {"name": "cart_wreck@egypt", "x": 1.5, "y": 7.0, "rot": 30},
                  {"name": "banner@egypt", "x": -4, "y": 3, "s": 1.3}, {"name": "palm_a", "x": -12, "y": 18, "s": 1.5}, {"name": "palm_b", "x": -16, "y": 22, "s": 1.6},
                  {"name": "arrows", "x": -1, "y": -1.6}, {"name": "shield_down", "x": 1.4, "y": -2.2}],
        "hills": [{"x": 20, "y": 70, "r": 40, "h": 6.5, "c": [0.75, 0.62, 0.45]}, {"x": -60, "y": 120, "r": 60, "h": 18, "c": [0.7, 0.6, 0.5]}],
        "ground": {"c": [0.85, 0.7, 0.48], "c2": [0.7, 0.56, 0.38], "scale": 0.35},
        "sky": {"top": [0.2, 0.42, 0.78], "horizon": [0.9, 0.85, 0.72], "hi": 0.4},
        "suns": [{"az": -30, "el": 55, "energy": 4.5, "color": [1.0, 0.95, 0.85]}], "ambient": [0.65, 0.68, 0.8, 0.7],
        "smoke": [{"x": 6, "y": 22, "r": 4, "c": [0.3, 0.26, 0.22]}],
        "post": {"fog": [0.95, 0.84, 0.66], "fog_d": 1.8, "dust": 1, "grade": [1.05, 1.0, 0.9], "vignette": 0.3, "bloom": 0.4},
        "cam": {"az": -10, "el": 2.5, "lens": 18, "fit": 0.3, "target_z": 0.5, "shift_x": 0.1, "shift_y": -0.04, "roll": 4, "fstop": 3.5},
    },
    "companion": {
        "title": "Gaugamela: the wedge drives at the Great King",
        "where": "The levelled plain of Gaugamela; Darius' chariot line and war camp beyond",
        "when": "Sunset", "weather": "thick dust, javelins, burning scythed chariots",
        "enemy": "Persian guard, archers and champions",
        "units": [U("macedonian_empire/companion_cavalry.glb", -1.0, 0, 80, "Attack", 10)]
                 + host(["macedonian_empire/companion_cavalry.glb"], 12, -8, -1.0, 1.6, 18, 80, seed=10, sp=1.7)
                 + [U("macedonian_empire/alexander_the_great.glb", -3.2, 2.6, 75, "Attack", 6, hero=False)]
                 + host(["achaemenid_persian_empire/persian_immortals.glb", "achaemenid_persian_empire/persian_archers.glb",
                         "achaemenid_persian_empire/achaemenid_persian_champions.glb"], 18, 0.6, 7, -0.3, 16, -100, seed=11),
        "pieces": [{"kind": "volley", "x": 0, "y": 5, "z": 5, "w": 6, "d": 4, "h": 2, "n": 50, "dir": [-1, -0.3, -0.5]},
                   {"kind": "ziggurat", "x": 30, "y": 120, "s": 1.6},
                   {"kind": "field", "x": 14, "y": 24, "w": 18, "d": 6, "n": 170, "c": [0.4, 0.3, 0.32], "banners": [0.7, 0.55, 0.2]},
                   {"kind": "fire", "x": 8, "y": 16, "s": 1.6}, {"kind": "fire", "x": 20, "y": 30, "s": 2.0},],
        "props": [{"name": "cart_wreck@troy", "x": 8, "y": 16, "s": 1.5, "rot": 40}, {"name": "command_tent@egypt", "x": 26, "y": 44, "s": 2.4},
                  {"name": "banner_torn", "x": 4, "y": 5, "s": 1.4}, {"name": "spear_stuck", "x": -1.5, "y": -1.5}, {"name": "bones", "x": 1.5, "y": -2}],
        "hills": [{"x": -60, "y": 130, "r": 60, "h": 18, "c": [0.55, 0.42, 0.4]}],
        "ground": {"c": [0.72, 0.55, 0.38], "c2": [0.55, 0.42, 0.3], "scale": 0.35},
        "sky": {"top": [0.28, 0.26, 0.5], "mid": [0.95, 0.5, 0.32], "mid_at": 0.08, "horizon": [1.0, 0.72, 0.4], "hi": 0.42},
        "suns": [{"az": -110, "el": 8, "energy": 3.5, "color": [1.0, 0.65, 0.35], "disc": 10, "disc_e": 8}], "ambient": [0.6, 0.5, 0.6, 0.6],
        "smoke": [{"x": 8, "y": 16, "r": 3}, {"x": 20, "y": 30, "r": 4}],
        "post": {"fog": [0.98, 0.72, 0.5], "fog_d": 1.5, "dust": 1, "embers": 50, "grade": [1.06, 0.98, 0.9], "vignette": 0.35, "bloom": 0.8},
        "cam": {"az": -10, "el": 3, "lens": 20, "fit": 0.32, "target_z": 0.55, "shift_x": 0.1, "shift_y": -0.04, "roll": -4, "fstop": 2.8},
    },
    "war_elephant": {
        "title": "The Hydaspes: war elephants break the phalanx in the monsoon",
        "where": "The flooded bank of the Hydaspes, a riverside fort on the far shore",
        "when": "Storm, late afternoon", "weather": "monsoon rain, lightning glow, javelins",
        "enemy": "Macedonian phalangites and Seleucid cataphracts",
        "units": [U("mauryan_empire/armoured_war_elephants.glb", -1.6, 0, 80, "Attack", 10)]
                 + host(["mauryan_empire/mauryan_spearmen.glb", "mauryan_empire/mauryan_archers.glb", "mauryan_empire/armoured_war_elephants.glb"],
                        14, -9, -1.2, 2.5, 18, 80, seed=12, sp=1.6)
                 + host(["macedonian_empire/phalangites.glb", "seleucid_empire/phalangites.glb", "seleucid_empire/cataphracts.glb"], 20, 0.6, 7, -0.5, 18, -100, seed=13, sp=1.3),
        "pieces": [{"kind": "volley", "x": 1, "y": 5, "z": 5, "w": 6, "d": 4, "h": 2, "n": 40, "len": 1.2, "dir": [-1, -0.2, -0.45]},
                   {"kind": "water", "x": 0, "y": 34, "sx": 400, "sy": 14, "c": [0.25, 0.32, 0.3]},
                   {"kind": "city", "x": 10, "y": 60, "z": 0, "s": 0.9, "w": 40, "towers": 5, "c": [0.6, 0.5, 0.4], "houses": 20, "roof": [0.4, 0.25, 0.2]},
                   {"kind": "field", "x": 14, "y": 22, "w": 14, "d": 5, "n": 130, "c": [0.35, 0.33, 0.32], "banners": [0.6, 0.2, 0.2]},
                   {"kind": "fire", "x": 18, "y": 62, "s": 2.4}],
        "props": [{"name": "jungle_a", "x": -12, "y": 16, "s": 1.6}, {"name": "jungle_b", "x": -18, "y": 24, "s": 1.6}, {"name": "palm_b", "x": -8, "y": 26, "s": 1.6},
                  {"name": "spear_stuck", "x": 2, "y": -0.5},
                  {"name": "shield_down", "x": 1, "y": -2.2}, {"name": "banner_torn", "x": 5, "y": 4, "s": 1.3}],
        "hills": [{"x": -40, "y": 110, "r": 50, "h": 20, "c": [0.25, 0.32, 0.27]}, {"x": 60, "y": 120, "r": 50, "h": 22, "c": [0.27, 0.33, 0.3]}],
        "ground": {"c": [0.4, 0.38, 0.27], "c2": [0.3, 0.3, 0.22], "scale": 0.35, "rough": 0.5},
        "sky": {"top": [0.2, 0.23, 0.27], "horizon": [0.6, 0.64, 0.62], "hi": 0.45},
        "suns": [{"az": -50, "el": 25, "energy": 1.8, "color": [0.85, 0.92, 1.0], "soft": 15}], "ambient": [0.5, 0.58, 0.6, 0.8],
        "smoke": [{"x": 18, "y": 62, "r": 6}],
        "post": {"fog": [0.5, 0.56, 0.56], "fog_d": 2.0, "rain": 420, "grade": [0.97, 1.02, 1.0], "vignette": 0.4, "bloom": 0.5},
        "cam": {"az": -12, "el": 2.5, "lens": 18, "fit": 0.36, "target_z": 0.5, "shift_x": 0.1, "shift_y": -0.03, "roll": 3, "fstop": 3.5},
    },
}

B.update({
    "praetorian": {
        "title": "Night assault on the Rhine fort: the Guard closes around the emperor's standard",
        "where": "A Roman frontier fort at night, its gate tower burning, the forest beyond",
        "when": "Night", "weather": "torchlight, sparks, smoke",
        "enemy": "Gallic and Germanic warriors",
        "units": [U("roman_republic/centurions.glb", -0.7, 0, 75, "Attack", 8)]
                 + host(["roman_republic/centurions.glb", "roman_republic/legionaries.glb"], 16, -6, -0.5, 0.6, 15, 80, seed=21)
                 + [U("roman_republic/roman_standard_bearer.glb", -2.2, 2.4, 75, "Idle", 2, hero=False),
                    U("roman_republic/julius_caesar.glb", -3.6, 4.2, 75, "Idle", 5, hero=False)]
                 + host(["gallic_confederation/celtic_warriors.glb", "gallic_confederation/gallic_spearmen.glb", "gallic_confederation/gallic_cavalry.glb"],
                        18, 0.5, 6.5, -0.3, 15, -100, seed=22),
        "pieces": [{"kind": "volley", "x": 2, "y": 6, "z": 5, "w": 5, "d": 4, "h": 2, "n": 40, "dir": [-1, -0.2, -0.4], "glow": [1.0, 0.6, 0.2]},
                   {"kind": "fire", "x": 6, "y": 30, "s": 2.6}, {"kind": "fire", "x": -10, "y": 24, "s": 2.0}, {"kind": "fire", "x": 3, "y": 10, "s": 1.2},
                   {"kind": "field", "x": 10, "y": 24, "w": 12, "d": 5, "n": 110, "c": [0.3, 0.26, 0.22]}],
        "props": [{"name": "fortwall@rome", "x": -12, "y": 26, "s": 2.4}, {"name": "tower@rome", "x": 6, "y": 30, "s": 2.4},
                  {"name": "fortwall@rome", "x": 18, "y": 32, "s": 2.4}, {"name": "pine_a", "x": -20, "y": 44, "s": 2.2}, {"name": "pine_b", "x": 26, "y": 50, "s": 2.4},
                  {"name": "pine_a", "x": 0, "y": 60, "s": 2.6}, {"name": "torch_post@rome", "x": -2.0, "y": 1.2}, {"name": "torch_post@rome", "x": -4.5, "y": 6},
                  {"name": "banner@rome", "x": -1.6, "y": 3.5, "s": 1.3}],
        "points": [{"x": 0.6, "y": -1.6, "z": 2.2, "energy": 260}, {"x": -2.0, "y": 1.2, "z": 2.0, "energy": 200, "flame": True}, {"x": -4.5, "y": 6, "z": 2.0, "energy": 150, "flame": True}],
        "hills": [{"x": 0, "y": 120, "r": 80, "h": 16, "c": [0.12, 0.14, 0.16]}],
        "ground": {"c": [0.28, 0.26, 0.24], "c2": [0.2, 0.19, 0.18], "scale": 0.35, "rough": 0.7},
        "sky": {"top": [0.03, 0.04, 0.1], "mid": [0.12, 0.1, 0.2], "mid_at": 0.12, "horizon": [0.45, 0.22, 0.14], "hi": 0.45},
        "suns": [{"az": 60, "el": 30, "energy": 1.3, "color": [0.55, 0.65, 1.0], "soft": 6}], "ambient": [0.3, 0.32, 0.5, 0.8],
        "smoke": [{"x": 6, "y": 30, "r": 6, "c": [0.16, 0.13, 0.13]}, {"x": -10, "y": 24, "r": 4, "c": [0.16, 0.13, 0.13]}],
        "post": {"fog": [0.25, 0.16, 0.16], "fog_d": 1.0, "embers": 140, "grade": [1.05, 0.96, 1.02], "vignette": 0.45, "bloom": 1.0},
        "cam": {"az": -8, "el": 3, "lens": 20, "fit": 0.3, "target_z": 0.55, "shift_x": 0.1, "shift_y": -0.04, "roll": -3},
    },
    "myrmidons": {
        "title": "The ships burn: Achilles' Myrmidons storm up the beach at Troy",
        "where": "The beach below Troy: beached ships ablaze, the city's great wall on its hill",
        "when": "Stormy dusk", "weather": "burning ships, sea spray, javelins",
        "enemy": "Trojan spearmen, shieldbearers and chariots",
        "units": [U("achaean_army/myrmidon_spearmen.glb", -0.7, 0, 75, "Attack", 10)]
                 + host(["achaean_army/myrmidon_spearmen.glb", "achaean_army/myrmidon_champions.glb", "achaean_army/achaean_swordsmen.glb"], 16, -6, -0.5, 0.6, 15, 80, seed=23)
                 + [U("achaean_army/achilles.glb", -2.6, 2.6, 75, "Attack", 4, hero=False)]
                 + host(["trojan_army/trojan_spearmen.glb", "trojan_army/trojan_shieldbearers.glb", "trojan_army/trojan_royal_guard.glb", "trojan_army/trojan_chariots.glb"],
                        18, 0.5, 7, -0.3, 16, -100, seed=24),
        "pieces": [{"kind": "volley", "x": 1, "y": 6, "z": 5, "w": 6, "d": 4, "h": 2, "n": 50, "len": 1.2, "dir": [-1, -0.3, -0.45]},
                   {"kind": "water", "x": -55, "y": 40, "sx": 90, "sy": 300, "c": [0.2, 0.22, 0.3]},
                   {"kind": "ship", "x": -7, "y": 22, "s": 1.8, "rot": 20}, {"kind": "ship", "x": -10, "y": 34, "s": 1.8, "rot": 15},
                   {"kind": "fire", "x": -7, "y": 22, "z": 1.5, "s": 2.4}, {"kind": "fire", "x": -10, "y": 34, "z": 1.5, "s": 2.0},
                   {"kind": "city", "x": 20, "y": 80, "z": 12, "s": 1.1, "w": 54, "towers": 7, "c": [0.72, 0.62, 0.5], "houses": 34, "roof": [0.5, 0.3, 0.2]},
                   {"kind": "field", "x": 12, "y": 26, "w": 14, "d": 6, "n": 140, "c": [0.4, 0.3, 0.26], "banners": [0.6, 0.15, 0.15]}],
        "props": [{"name": "fortwall@troy", "x": 12, "y": 44, "s": 2.2}, {"name": "tower@troy", "x": 22, "y": 46, "s": 2.2},
                  {"name": "banner@troy", "x": 4, "y": 6, "s": 1.3}, {"name": "rock_l", "x": -8, "y": 8, "s": 1.4}],
        "hills": [{"x": 20, "y": 88, "r": 46, "h": 13, "c": [0.38, 0.33, 0.3]}],
        "ground": {"c": [0.66, 0.58, 0.44], "c2": [0.52, 0.45, 0.35], "scale": 0.35},
        "sky": {"top": [0.16, 0.14, 0.26], "mid": [0.55, 0.3, 0.4], "mid_at": 0.1, "horizon": [0.95, 0.55, 0.4], "hi": 0.42},
        "suns": [{"az": -70, "el": 8, "energy": 2.2, "color": [1.0, 0.6, 0.45]}], "ambient": [0.45, 0.42, 0.6, 0.6],
        "smoke": [{"x": -7, "y": 22, "z": 2, "r": 5}, {"x": -10, "y": 34, "z": 2, "r": 5}, {"x": 20, "y": 80, "z": 14, "r": 6}],
        "post": {"fog": [0.6, 0.42, 0.45], "fog_d": 1.3, "embers": 90, "spray": 1, "grade": [1.04, 0.96, 1.0], "vignette": 0.4, "bloom": 0.9},
        "cam": {"az": -8, "el": 3, "lens": 20, "fit": 0.3, "target_z": 0.55, "shift_x": 0.1, "shift_y": -0.04, "roll": 4},
    },
    "immortals": {
        "title": "Thermopylae: the Immortals force the Hot Gates",
        "where": "The narrow pass between cliff and sea; the Phocian wall, Greek fires on the heights",
        "when": "Morning", "weather": "dust, arrow storm, sea haze",
        "enemy": "Spartan hoplites and Leonidas",
        "units": [U("achaemenid_persian_empire/persian_immortals.glb", -0.7, 0, 75, "Attack", 10)]
                 + host(["achaemenid_persian_empire/persian_immortals.glb", "achaemenid_persian_empire/persian_archers.glb"], 16, -6, -0.5, 0.6, 15, 80, seed=25)
                 + [U("achaemenid_persian_empire/persian_standard_bearer.glb", -2.4, 2.8, 75, "Idle", 3, hero=False)]
                 + host(["spartan_army/spartan_hoplites.glb", "spartan_army/spartan_champions.glb", "spartan_army/spartan_hoplites.glb"], 16, 0.5, 6, -0.3, 14, -100, seed=26)
                 + [U("spartan_army/leonidas.glb", 1.4, 3.0, -100, "Attack", 7, hero=False)],
        "pieces": [{"kind": "volley", "x": 1, "y": 7, "z": 6, "w": 6, "d": 5, "h": 2, "n": 80, "dir": [1, 0.4, -0.4]},
                   {"kind": "water", "x": -70, "y": 40, "sx": 110, "sy": 300, "c": [0.3, 0.45, 0.55]},
                   {"kind": "fire", "x": 24, "y": 40, "z": 14, "s": 1.8}],
        "props": [{"name": "cliff_a", "x": 14, "y": 16, "s": 4.0, "rot": 80}, {"name": "cliff_b", "x": 18, "y": 34, "s": 5.0, "rot": 100},
                  {"name": "cliff_a", "x": 16, "y": 56, "s": 6.0}, {"name": "wall_stone", "x": 3, "y": 22, "s": 2.0}, {"name": "wall_stone", "x": -2, "y": 22, "s": 2.0},
                  {"name": "ruin_wall", "x": 7, "y": 20, "s": 2.0}, {"name": "banner@troy", "x": 3, "y": 8, "s": 1.3}, {"name": "rock_l", "x": -9, "y": 10, "s": 1.5},
                  {"name": "cypress", "x": 12, "y": 10, "s": 1.4}],
        "hills": [{"x": 30, "y": 60, "r": 30, "h": 30, "c": [0.55, 0.48, 0.4]}, {"x": -40, "y": 160, "r": 60, "h": 24, "c": [0.6, 0.62, 0.68]}],
        "ground": {"c": [0.68, 0.6, 0.45], "c2": [0.55, 0.48, 0.36], "scale": 0.35},
        "sky": {"top": [0.25, 0.45, 0.72], "horizon": [0.9, 0.86, 0.78], "hi": 0.4},
        "suns": [{"az": -60, "el": 30, "energy": 4.0, "color": [1.0, 0.92, 0.8]}], "ambient": [0.6, 0.66, 0.8, 0.7],
        "smoke": [{"x": 24, "y": 40, "z": 14, "r": 4}],
        "post": {"fog": [0.86, 0.84, 0.8], "fog_d": 1.5, "dust": 1, "grade": [1.04, 1.0, 0.94], "vignette": 0.3, "bloom": 0.4},
        "cam": {"az": -10, "el": 3, "lens": 20, "fit": 0.3, "target_z": 0.55, "shift_x": 0.1, "shift_y": -0.04, "roll": -4},
    },
    "han_halberdier": {
        "title": "Winter campaign: Han halberds hook the Goguryeo cavalry below the mountain fortress",
        "where": "A snowy valley under a Goguryeo mountain fortress, pines and a frozen stream",
        "when": "Winter afternoon", "weather": "driving snow, arrows",
        "enemy": "Goguryeo armoured cavalry and spearmen",
        "units": [U("han_dynasty/han_spearmen.glb", -0.7, 0, 75, "Attack", 10)]
                 + host(["han_dynasty/han_spearmen.glb", "han_dynasty/han_crossbowmen.glb", "han_dynasty/levy_spearman.glb"], 16, -6, -0.5, 0.6, 15, 80, seed=27)
                 + host(["goguryeo_kingdom/armoured_cavalry.glb", "goguryeo_kingdom/goguryeo_spearmen.glb", "goguryeo_kingdom/archers.glb"], 15, 0.7, 8, -0.3, 16, -100, seed=28, sp=1.5),
        "pieces": [{"kind": "volley", "x": 1, "y": 6, "z": 5, "w": 6, "d": 4, "h": 2, "n": 50, "dir": [1, 0.3, -0.3]},
                   {"kind": "great_wall", "pts": [[-10, 90, 20], [10, 86, 24], [30, 94, 28]], "h": 4.0, "floor": 0, "c": [0.5, 0.48, 0.46]},
                   {"kind": "pagoda", "x": 12, "y": 96, "s": 1.6},
                   {"kind": "field", "x": 12, "y": 26, "w": 14, "d": 6, "n": 120, "c": [0.3, 0.28, 0.3], "banners": [0.75, 0.2, 0.15]}],
        "props": [{"name": "pine_snow_a", "x": -12, "y": 14, "s": 1.6}, {"name": "pine_snow_b", "x": -16, "y": 22, "s": 1.8}, {"name": "pine_snow_a", "x": 22, "y": 30, "s": 2.0},
                  {"name": "banner@qin", "x": -2.2, "y": 2.2, "s": 1.3}, {"name": "banner@qin", "x": -4.8, "y": 6, "s": 1.3}, {"name": "boulder_snow", "x": 8, "y": 10, "s": 1.3}],
        "hills": [{"x": 10, "y": 100, "r": 50, "h": 22, "c": [0.82, 0.85, 0.9]}, {"x": -60, "y": 130, "r": 60, "h": 30, "c": [0.78, 0.82, 0.88]}],
        "ground": {"c": [0.9, 0.92, 0.96], "c2": [0.72, 0.75, 0.8], "scale": 0.35, "rough": 0.7},
        "sky": {"top": [0.45, 0.5, 0.6], "horizon": [0.82, 0.84, 0.88], "hi": 0.4},
        "suns": [{"az": 40, "el": 20, "energy": 1.6, "color": [0.92, 0.95, 1.0], "soft": 15}], "ambient": [0.72, 0.78, 0.9, 1.0],
        "smoke": [],
        "post": {"fog": [0.84, 0.86, 0.9], "fog_d": 2.0, "snow": 320, "grade": [0.96, 1.0, 1.06], "vignette": 0.3},
        "cam": {"az": -10, "el": 3, "lens": 20, "fit": 0.3, "target_z": 0.55, "shift_x": 0.1, "shift_y": -0.04, "roll": 3},
    },
})

# every other troop gets a recipe put together from its age's theatres and its kind (auto_battles.py)
import auto_battles
for _k, _v in auto_battles.all_recipes(skip=B).items():
    B.setdefault(_k, _v)
# and the army and boss packs' cards, by model key ("<army>/<unit>": a slash keeps them apart from the troop ids)
ARMY = auto_battles.army_recipes()
for _k, _v in ARMY.items():
    B.setdefault(_k, _v)


def job(rid):
    r = B[rid]
    j = {k: r[k] for k in ["units", "pieces", "props", "hills", "ground", "sky", "suns", "ambient", "smoke"] if k in r}
    j["points"] = r.get("points", [])
    j["props"] = [p for p in j.get("props", []) if p["y"] > 0.5]      # nothing between the camera and the hero
    j["cam"] = dict(r["cam"])
    j["cam"]["shift_y"] = j["cam"].get("shift_y", 0) + 0.17
    j["cam"]["fit"] = j["cam"]["fit"] + 0.16
    j["cam"]["fstop"] = 2.0
    for p in j["pieces"]:
        if p["kind"] == "volley":
            p.update(n=int(p.get("n", 30) * 0.45), len=p.get("len", 0.9) * 0.75, t=0.022)
    # battlefield litter in the foreground
    j["pieces"] = j["pieces"] + [{"kind": "trees", "n": 12, "x": 0.4, "y": 6, "w": 1.0, "d": 3.5, "s": 0.8,
                                  "names": r.get("litter", ["shield_down", "spear_stuck", "helmet"])}]
    j["suns"] = [dict(s, energy=s["energy"] * 0.6) for s in r["suns"]]
    j["ambient"] = r["ambient"][:3] + [r["ambient"][3] * 0.6]
    j["w"], j["h"], j["samples"] = 360, 504, 28
    j["out"] = "s/%s_battle" % rid
    return j


if __name__ == "__main__":
    import time
    for rid in sys.argv[1:] or list(B):
        p = "s/%s_battle.json" % rid
        json.dump(job(rid), open(p, "w"))
        t = time.time()
        r = subprocess.run(["python3", "render_scene.py", p], capture_output=True, text=True)
        print(rid, "battle", "ok %.0fs" % (time.time() - t) if "DONE" in r.stdout else "FAIL " + (r.stdout + r.stderr)[-1500:], flush=True)
