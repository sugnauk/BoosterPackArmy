"""Backdrop recipes: one per troop. Each says WHERE (landmark/set pieces, terrain), WHEN (sky, time of day, weather),
WHAT ELSE (foreground props, battalion mates) and HOW IT LOOKS (palette grade). recipes.job() turns one into a render
job for render_scene.py; post.py applies weather and the palette grade.
python3 recipes.py [id ...]  renders them (card = full-bleed 360x504; wide = the premium extra-wide scene)."""
import json, os, subprocess, sys

M = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "design", "models3d", "out") + "/"


def U(glb, x=0, y=0, rot=0, action="Idle", frame=0, hero=True, **kw):
    d = {"glb": M + glb, "x": x, "y": y, "rot": rot, "action": action, "frame": frame, "hero": hero}
    d.update(kw)
    return d


def line_of(glb, n, x0, y0, dx, dy, rot, action="Idle", frames=(0, 7, 14, 21, 3, 10)):
    return [U(glb, x0 + i * dx, y0 + i * dy, rot, action, frames[i % len(frames)], hero=False) for i in range(n)]


R = {
    "hoplite": {
        "troop": "hoplite", "where": "Rocky Greek hillside: olive grove, a Doric temple on the ridge",
        "when": "Midday, clear, Aegean blue", "weather": "heat haze", "palette": "marble white, olive, ochre, sea blue",
        "units": [U("greek_city_state_coalition/hoplites.glb", 0, 0, -20, "Idle", 0)]
                 + line_of("greek_city_state_coalition/hoplites.glb", 4, -2.2, 2.2, 1.1, 0.3, -20, "Idle"),
        "pieces": [{"kind": "temple", "x": 14, "y": 60, "z": 9.5, "s": 1.0, "nx": 6, "ny": 3, "c": [0.93, 0.9, 0.82], "roof": [0.75, 0.42, 0.3]},
                   {"kind": "trees", "kind_": 0, "kind": "trees", "n": 0, "x": 0, "y": 0, "w": 0, "kind_list": []}],
        "props": [{"name": "rock_l", "x": 2.6, "y": -1.2, "rot": 30, "s": 1.2}, {"name": "rock_m", "x": -2.3, "y": -1.6},
                  {"name": "oak_b", "x": -4, "y": 10, "s": 1.1}, {"name": "oak_b", "x": 4.5, "y": 14}, {"name": "oak_a", "x": -6, "y": 22, "s": 1.2},
                  {"name": "cypress", "x": 6.5, "y": 8, "s": 1.2}, {"name": "cypress", "x": 7.5, "y": 10}, {"name": "oak_b", "x": 1, "y": 30, "s": 1.3}, {"name": "bush", "x": 3, "y": 6},
                  {"name": "bush_dry", "x": -4, "y": 4}, {"name": "spear_stuck", "x": 1.8, "y": -2.2}],
        "hills": [{"x": 14, "y": 64, "r": 40, "h": 9.5, "c": [0.58, 0.55, 0.38]}, {"x": -40, "y": 90, "r": 45, "h": 18, "c": [0.5, 0.56, 0.62]}],
        "ground": {"c": [0.62, 0.56, 0.36], "c2": [0.5, 0.48, 0.3], "scale": 0.3},
        "sky": {"top": [0.16, 0.42, 0.85], "horizon": [0.72, 0.84, 0.95], "hi": 0.4},
        "suns": [{"az": -40, "el": 58, "energy": 4.5, "color": [1.0, 0.96, 0.88]}], "ambient": [0.6, 0.7, 0.9, 0.9],
        "post": {"fog": [0.75, 0.84, 0.95], "fog_d": 0.9, "grade": [1.04, 1.0, 0.94], "vignette": 0.25},
        "cam": {"az": -18, "el": 7, "lens": 30, "fit": 0.34, "target_z": 0.5, "shift_y": -0.14},
    },
    "legionary": {
        "troop": "legionary", "where": "Rhine frontier: a snowy pine forest, the fort's timber wall behind",
        "when": "Winter afternoon, overcast", "weather": "snowfall", "palette": "snow blue-white, pine green, legion red",
        "units": [U("roman_republic/legionaries.glb", 0, 0, -15, "Idle", 0)]
                 + line_of("roman_republic/legionaries.glb", 5, -2.6, 1.6, 1.05, 0.0, -15),
        "pieces": [],
        "props": [{"name": "pine_snow_a", "x": -6, "y": 8, "s": 1.3}, {"name": "pine_snow_b", "x": 7, "y": 10, "s": 1.4},
                  {"name": "pine_snow_a", "x": -11, "y": 16, "s": 1.6}, {"name": "pine_snow_b", "x": 13, "y": 20, "s": 1.6},
                  {"name": "pine_snow_b", "x": -2, "y": 26, "s": 1.8}, {"name": "pine_snow_a", "x": 4, "y": 30, "s": 1.7},
                  {"name": "palisade", "x": -14, "y": 14, "s": 1.5, "rot": 10}, {"name": "palisade", "x": -10, "y": 14, "s": 1.5, "rot": 10},
                  {"name": "fortwall@rome", "x": 18, "y": 28, "s": 2.0}, {"name": "boulder_snow", "x": 2.8, "y": -1, "s": 1.0},
                  {"name": "snow_patch", "x": -2, "y": -1.5}, {"name": "brazier@rome", "x": -3.2, "y": 0.6}],
        "points": [{"x": -3.2, "y": 0.6, "z": 1.9, "energy": 120, "flame": True}],
        "hills": [{"x": 0, "y": 80, "r": 60, "h": 14, "c": [0.82, 0.86, 0.92]}],
        "ground": {"c": [0.9, 0.92, 0.96], "c2": [0.72, 0.76, 0.82], "scale": 0.3, "rough": 0.7},
        "sky": {"top": [0.45, 0.52, 0.62], "horizon": [0.78, 0.82, 0.88], "hi": 0.4},
        "suns": [{"az": 30, "el": 25, "energy": 1.6, "color": [0.9, 0.93, 1.0], "soft": 20}], "ambient": [0.75, 0.8, 0.9, 1.2],
        "post": {"fog": [0.82, 0.86, 0.92], "fog_d": 2.2, "snow": 260, "grade": [0.95, 0.99, 1.06], "vignette": 0.25},
        "cam": {"az": 12, "el": 8, "lens": 30, "fit": 0.34, "target_z": 0.5, "shift_y": -0.14},
    },
    "qin_crossbow": {
        "troop": "qin_crossbow", "where": "Terraced loess slopes; the Great Wall riding the ridges",
        "when": "Early morning", "weather": "valley mist", "palette": "jade, loess yellow, slate, lacquer red",
        "units": [U("qin_dynasty/crossbowmen.glb", 0, 0, -40, "Attack", 13)]
                 + [U("qin_dynasty/crossbowmen.glb", 1.4, 1.8, -40, "Attack", 6, hero=False),
                    U("qin_dynasty/crossbowmen.glb", -1.5, 2.4, -40, "Attack", 2, hero=False)],
        "pieces": [{"kind": "great_wall", "pts": [[-60, 70, 12], [-25, 55, 17], [5, 75, 24], [35, 60, 15], [70, 80, 22]], "h": 3, "c": [0.6, 0.56, 0.5]},
                   {"kind": "terraces", "x": 18, "y": 18, "n": 5, "w": 30, "step": 4, "rise": 1.2, "c": [0.55, 0.62, 0.32]}],
        "props": [{"name": "banner@qin", "x": -2.6, "y": 1.2, "s": 1.0}, {"name": "rock_m", "x": 2.4, "y": -1.0},
                  {"name": "pine_a", "x": -9, "y": 12, "s": 1.2}, {"name": "stakes@qin", "x": -3, "y": -2.2, "rot": 10}],
        "hills": [{"x": -25, "y": 60, "r": 30, "h": 17, "c": [0.46, 0.5, 0.38]}, {"x": 5, "y": 80, "r": 32, "h": 24, "c": [0.42, 0.48, 0.4]},
                  {"x": 40, "y": 65, "r": 28, "h": 15, "c": [0.46, 0.5, 0.36]}, {"x": 70, "y": 90, "r": 34, "h": 22, "c": [0.42, 0.46, 0.42]}],
        "ground": {"c": [0.72, 0.62, 0.42], "c2": [0.56, 0.58, 0.34], "scale": 0.3},
        "sky": {"top": [0.55, 0.66, 0.68], "horizon": [0.92, 0.9, 0.82], "hi": 0.4},
        "suns": [{"az": 120, "el": 14, "energy": 3.2, "color": [1.0, 0.88, 0.7], "disc": 9, "disc_e": 4}], "ambient": [0.7, 0.75, 0.75, 0.9],
        "post": {"fog": [0.9, 0.9, 0.84], "fog_d": 3.2, "mist_band": [0.45, 0.62], "grade": [1.0, 1.02, 0.98], "vignette": 0.2},
        "cam": {"az": -26, "el": 6, "lens": 30, "fit": 0.33, "target_z": 0.5, "shift_y": -0.14},
    },
    "war_chariot": {
        "troop": "war_chariot", "where": "Nile floodplain: palms and reeds, the pyramids across the river",
        "when": "Noon", "weather": "hard sun, shimmer", "palette": "lapis blue, gold sand, palm green",
        "units": [U("egyptian_new_kingdom/chariots.glb", 0, 0, -55, "Attack", 9),
                  U("egyptian_new_kingdom/chariots.glb", 3.2, 3.5, -55, "Walk", 5, hero=False)],
        "pieces": [{"kind": "pyramid", "x": -30, "y": 120, "size": 22}, {"kind": "pyramid", "x": 15, "y": 150, "size": 30},
                   {"kind": "pyramid", "x": 50, "y": 140, "size": 14},
                   {"kind": "water", "x": 0, "y": 45, "sx": 400, "sy": 22, "c": [0.05, 0.25, 0.4]},
                   {"kind": "obelisk", "x": -7, "y": 18, "h": 9}],
        "props": [{"name": "palm_a", "x": -6, "y": 8, "s": 1.3}, {"name": "palm_b", "x": 9, "y": 12, "s": 1.4}, {"name": "palm_a", "x": 16, "y": 30, "s": 1.5},
                  {"name": "palm_b", "x": -16, "y": 30, "s": 1.5}, {"name": "reeds", "x": -3, "y": 30}, {"name": "reeds", "x": 4, "y": 31},
                  {"name": "reeds", "x": 2.5, "y": -1.8}, {"name": "reeds", "x": -2.8, "y": -1.2}, {"name": "banner@egypt", "x": 4.5, "y": 5}],
        "hills": [], "ground": {"c": [0.86, 0.72, 0.46], "c2": [0.56, 0.6, 0.3], "scale": 0.25},
        "sky": {"top": [0.12, 0.32, 0.8], "horizon": [0.7, 0.82, 0.92], "hi": 0.35},
        "suns": [{"az": -20, "el": 72, "energy": 5.5, "color": [1.0, 0.97, 0.9]}], "ambient": [0.6, 0.7, 0.95, 0.9],
        "post": {"fog": [0.86, 0.86, 0.82], "fog_d": 0.8, "grade": [1.06, 1.02, 0.92], "vignette": 0.2},
        "cam": {"az": -15, "el": 7, "lens": 30, "fit": 0.32, "target_z": 0.5, "shift_y": -0.14},
    },
    "companion": {
        "troop": "companion", "where": "A dusty Persian plain; a far palace terrace on the horizon",
        "when": "Sunset", "weather": "dust", "palette": "burnt orange, violet dusk, bronze",
        "units": [U("macedonian_empire/companion_cavalry.glb", 0, 0, -35, "Attack", 10)]
                 + [U("macedonian_empire/companion_cavalry.glb", 2.0, 2.6, -35, "Walk", 4, hero=False),
                    U("macedonian_empire/companion_cavalry.glb", -1.8, 3.2, -35, "Walk", 13, hero=False)],
        "pieces": [{"kind": "ziggurat", "x": 40, "y": 160, "s": 1.6, "c": [0.5, 0.36, 0.38]},
                   {"kind": "columns", "x": -40, "y": 150, "n": 9, "sp": 4, "h": 12, "r": 0.8, "cap": True, "c": [0.5, 0.36, 0.4]}],
        "props": [{"name": "bush_dry", "x": 3.5, "y": 1}, {"name": "rock_m", "x": -2.6, "y": -1.2}, {"name": "dead_a", "x": -9, "y": 14},
                  {"name": "bones", "x": 2.2, "y": -1.6}],
        "hills": [{"x": -60, "y": 200, "r": 70, "h": 18, "c": [0.42, 0.3, 0.42]}, {"x": 60, "y": 220, "r": 80, "h": 24, "c": [0.38, 0.28, 0.42]}],
        "ground": {"c": [0.66, 0.46, 0.28], "c2": [0.52, 0.36, 0.24], "scale": 0.25},
        "sky": {"top": [0.22, 0.2, 0.48], "horizon": [1.0, 0.55, 0.25], "mid": [0.9, 0.42, 0.4], "mid_at": 0.12, "hi": 0.42},
        "suns": [{"az": 165, "el": 6, "energy": 5.5, "color": [1.0, 0.58, 0.28], "disc": 14, "disc_c": [1.0, 0.7, 0.35], "disc_e": 6}],
        "ambient": [0.55, 0.42, 0.55, 0.8],
        "post": {"fog": [0.95, 0.6, 0.38], "fog_d": 1.6, "dust": 1, "grade": [1.06, 0.98, 0.94], "vignette": 0.3},
        "cam": {"az": -18, "el": 5, "lens": 30, "fit": 0.33, "target_z": 0.5, "shift_y": -0.14},
        "wide": {"extra": [U("macedonian_empire/companion_cavalry.glb", 2.6, 2.0, -35, "Walk", 9, hero=False),
                           U("macedonian_empire/companion_cavalry.glb", -2.4, 2.2, -35, "Walk", 2, hero=False),
                           U("macedonian_empire/companion_cavalry.glb", 3.4, 5.0, -35, "Walk", 16, hero=False),
                           U("macedonian_empire/companion_cavalry.glb", -3.2, 5.4, -35, "Walk", 6, hero=False),
                           U("macedonian_empire/companion_cavalry.glb", 0.6, 6.4, -35, "Walk", 12, hero=False),
                           U("macedonian_empire/companion_cavalry.glb", -1.0, 8.6, -35, "Walk", 3, hero=False),
                           U("macedonian_empire/alexander_the_great.glb", 1.8, 9.0, -35, "Walk", 11, hero=False)],
                 "cam": {"az": -14, "el": 4, "lens": 20, "fit": 0.5, "fitx": 1.2, "target_z": 0.5, "shift_y": -0.07}},
    },
    "war_elephant": {
        "troop": "war_elephant", "where": "Indian jungle edge, a river crossing",
        "when": "Monsoon afternoon", "weather": "rain, storm clouds", "palette": "deep green, slate storm, wet ochre",
        "units": [U("mauryan_empire/armoured_war_elephants.glb", 0, 0, -50, "Attack", 10),
                  U("mauryan_empire/mauryan_spearmen.glb", -2.2, 2.0, -50, "Walk", 4, hero=False),
                  U("mauryan_empire/mauryan_spearmen.glb", 2.4, 2.2, -50, "Walk", 12, hero=False)],
        "pieces": [{"kind": "clouds", "x": 0, "y": 160, "z": 55, "spread": 120, "n": 9, "r": 22, "c": [0.3, 0.32, 0.36]},
                   {"kind": "water", "x": 0, "y": 12, "sx": 400, "sy": 6, "c": [0.2, 0.26, 0.22]}],
        "props": [{"name": "jungle_a", "x": -8, "y": 20, "s": 1.6}, {"name": "jungle_a", "x": 10, "y": 24, "s": 1.8},
                  {"name": "palm_b", "x": -14, "y": 26, "s": 1.6}, {"name": "palm_a", "x": 18, "y": 32, "s": 1.7},
                  {"name": "jungle_b", "x": 4, "y": 18, "s": 1.5}, {"name": "jungle_a", "x": -22, "y": 38, "s": 2.2},
                  {"name": "jungle_a", "x": 26, "y": 44, "s": 2.4}, {"name": "fern", "x": 3, "y": -1.5, "s": 1.3}, {"name": "fern", "x": -3.4, "y": -1},
                  {"name": "puddle", "x": 1, "y": -2.5}, {"name": "mud", "x": -1, "y": 1}],
        "hills": [{"x": 0, "y": 120, "r": 90, "h": 26, "c": [0.2, 0.3, 0.2]}],
        "ground": {"c": [0.36, 0.34, 0.22], "c2": [0.24, 0.3, 0.18], "scale": 0.3, "rough": 0.4},
        "sky": {"top": [0.22, 0.24, 0.28], "horizon": [0.56, 0.6, 0.6], "hi": 0.35},
        "suns": [{"az": -60, "el": 40, "energy": 1.8, "color": [0.85, 0.92, 1.0], "soft": 15}], "ambient": [0.55, 0.62, 0.62, 1.0],
        "post": {"fog": [0.5, 0.56, 0.56], "fog_d": 2.4, "rain": 420, "grade": [0.94, 1.02, 0.98], "vignette": 0.35},
        "cam": {"az": -20, "el": 6, "lens": 30, "fit": 0.36, "target_z": 0.5, "shift_y": -0.13}, "cam_fix": {"fit": 0.4, "az": -35},
    },
    "praetorian": {
        "troop": "praetorian", "where": "The Roman forum: colonnades, a temple front, braziers on the steps",
        "when": "Night", "weather": "clear, torch smoke", "palette": "midnight blue, torch orange, marble, imperial purple",
        "units": [U("roman_republic/centurions.glb", 0, 0, -10, "Idle", 0)]
                 + [U("roman_republic/centurions.glb", 1.0, 0.6, -10, "Idle", 20, hero=False),
                    U("roman_republic/centurions.glb", -1.0, 0.6, -10, "Idle", 33, hero=False),
                    U("roman_republic/roman_standard_bearer.glb", 0.4, 2.0, -10, "Idle", 0, hero=False)],
        "pieces": [{"kind": "columns", "x": -14, "y": 16, "n": 6, "sp": 3, "h": 8, "r": 0.5, "cap": True, "lintel": True, "rot": 70},
                   {"kind": "columns", "x": 14, "y": 16, "n": 6, "sp": 3, "h": 8, "r": 0.5, "cap": True, "lintel": True, "rot": -70},
                   {"kind": "temple", "x": 0, "y": 40, "s": 1.1, "nx": 6, "ny": 2, "c": [0.86, 0.84, 0.8], "roof": [0.5, 0.3, 0.25]},
                   {"kind": "building", "x": -26, "y": 46, "sx": 14, "sy": 10, "h": 10, "roof": [0.5, 0.28, 0.22], "c": [0.75, 0.68, 0.6]},
                   {"kind": "building", "x": 26, "y": 46, "sx": 14, "sy": 10, "h": 12, "roof": [0.5, 0.28, 0.22], "c": [0.75, 0.68, 0.6]}],
        "props": [{"name": "torch_post@rome", "x": -3.2, "y": 0.8}, {"name": "torch_post@rome", "x": 3.4, "y": 1.2},
                  {"name": "brazier@rome", "x": -6, "y": 10}, {"name": "brazier@rome", "x": 6, "y": 10}, {"name": "banner@rome", "x": -2, "y": 4}],
        "points": [{"x": -3.2, "y": 0.8, "z": 2.4, "energy": 260, "flame": True}, {"x": 3.4, "y": 1.2, "z": 2.4, "energy": 260, "flame": True},
                   {"x": -6, "y": 10, "z": 1.9, "energy": 500, "flame": True}, {"x": 6, "y": 10, "z": 1.9, "energy": 500, "flame": True},
                   {"x": 0, "y": 30, "z": 3, "energy": 1500, "color": [1.0, 0.55, 0.25]}],
        "hills": [], "ground": {"c": [0.42, 0.4, 0.38], "c2": [0.34, 0.32, 0.3], "scale": 1.2},
        "sky": {"top": [0.02, 0.03, 0.09], "horizon": [0.1, 0.1, 0.2], "hi": 0.35},
        "suns": [{"az": 160, "el": 40, "energy": 0.6, "color": [0.55, 0.65, 1.0]}], "ambient": [0.12, 0.14, 0.26, 0.8],
        "post": {"fog": [0.1, 0.1, 0.18], "fog_d": 1.0, "embers": 60, "bloom": 0.6, "grade": [1.0, 0.98, 1.02], "vignette": 0.4},
        "cam": {"az": -8, "el": 8, "lens": 30, "fit": 0.32, "target_z": 0.5, "shift_y": -0.14},
    },
    "myrmidons": {
        "troop": "myrmidons", "where": "The beach before Troy: beached black ships, the city wall on its hill",
        "when": "Stormy dawn", "weather": "wind, sea spray", "palette": "storm violet, dawn pink, bronze, dark sea",
        "units": [U("achaean_army/myrmidon_spearmen.glb", 0, 0, -25, "Attack", 10)]
                 + line_of("achaean_army/myrmidon_spearmen.glb", 3, -1.8, 1.8, 1.4, 0.4, -25, "Walk", (3, 11, 17)),
        "pieces": [{"kind": "water", "x": 0, "y": 60, "sx": 500, "sy": 70, "z": 0.05, "c": [0.16, 0.18, 0.28]},
                   {"kind": "ship", "x": -12, "y": 26, "s": 1.4, "rot": 20, "c": [0.12, 0.1, 0.1]},
                   {"kind": "ship", "x": 8, "y": 30, "s": 1.5, "rot": -15, "c": [0.12, 0.1, 0.1]},
                   {"kind": "ship", "x": 22, "y": 40, "s": 1.6, "rot": 10, "c": [0.12, 0.1, 0.1]},
                   {"kind": "clouds", "x": 0, "y": 170, "z": 45, "spread": 120, "n": 7, "r": 20, "c": [0.42, 0.36, 0.5]}],
        "props": [{"name": "fortwall@troy", "x": -40, "y": 120, "s": 6, "z": 10}, {"name": "tower@troy", "x": -26, "y": 122, "s": 6, "z": 10},
                  {"name": "rock_l", "x": 3, "y": -1}, {"name": "shield_down", "x": -2.2, "y": -1.6}, {"name": "spear_stuck", "x": 2.4, "y": 1.2},
                  {"name": "grass_b", "x": -3, "y": 1}],
        "hills": [{"x": -40, "y": 125, "r": 30, "h": 10, "c": [0.36, 0.32, 0.36]}],
        "ground": {"c": [0.74, 0.66, 0.52], "c2": [0.6, 0.54, 0.44], "scale": 0.3},
        "sky": {"top": [0.24, 0.2, 0.38], "horizon": [0.98, 0.66, 0.62], "mid": [0.6, 0.42, 0.56], "mid_at": 0.1, "hi": 0.35},
        "suns": [{"az": 140, "el": 10, "energy": 3.5, "color": [1.0, 0.7, 0.6]}], "ambient": [0.5, 0.45, 0.6, 0.9],
        "post": {"fog": [0.8, 0.62, 0.66], "fog_d": 1.4, "spray": 1, "grade": [1.02, 0.98, 1.04], "vignette": 0.3},
        "cam": {"az": -22, "el": 6, "lens": 30, "fit": 0.34, "target_z": 0.5, "shift_y": -0.14},
    },
    "immortals": {
        "troop": "immortals", "where": "Persepolis: the Apadana's columns and the grand stair",
        "when": "Golden dusk", "weather": "still, incense haze", "palette": "gold, lapis, cedar brown, cream stone",
        "units": [U("achaemenid_persian_empire/persian_immortals.glb", 0, 0, -20, "Idle", 0)]
                 + line_of("achaemenid_persian_empire/persian_immortals.glb", 4, -2.1, 1.4, 1.4, 0.0, -20),
        "pieces": [{"kind": "columns", "x": 0, "y": 24, "n": 7, "sp": 4.2, "h": 14, "r": 0.6, "cap": True, "capc": [0.55, 0.42, 0.3], "z": 3,
                    "c": [0.88, 0.8, 0.66]},
                   {"kind": "columns", "x": 0, "y": 34, "n": 7, "sp": 4.2, "h": 14, "r": 0.6, "cap": True, "z": 3, "c": [0.85, 0.76, 0.62]},
                   {"kind": "building", "x": 0, "y": 30, "sx": 34, "sy": 22, "h": 3, "c": [0.82, 0.74, 0.6]},
                   {"kind": "building", "x": 0, "y": 17, "sx": 14, "sy": 4, "h": 1.5, "c": [0.82, 0.74, 0.6]}],
        "props": [{"name": "brazier", "x": -4, "y": 3}, {"name": "brazier", "x": 4.2, "y": 3}, {"name": "banner", "x": 2.8, "y": 1.4},
                  {"name": "cypress", "x": -14, "y": 14, "s": 1.5}, {"name": "cypress", "x": 15, "y": 14, "s": 1.5}],
        "points": [{"x": -4, "y": 3, "z": 1.9, "energy": 200, "flame": True}, {"x": 4.2, "y": 3, "z": 1.9, "energy": 200, "flame": True}],
        "hills": [{"x": 0, "y": 140, "r": 120, "h": 30, "c": [0.5, 0.36, 0.3]}],
        "ground": {"c": [0.8, 0.7, 0.54], "c2": [0.7, 0.6, 0.46], "scale": 0.8},
        "sky": {"top": [0.3, 0.36, 0.6], "horizon": [1.0, 0.78, 0.45], "hi": 0.4},
        "suns": [{"az": -120, "el": 12, "energy": 4.5, "color": [1.0, 0.75, 0.4]}], "ambient": [0.6, 0.55, 0.6, 0.8],
        "post": {"fog": [0.98, 0.8, 0.55], "fog_d": 1.1, "grade": [1.06, 1.0, 0.9], "vignette": 0.3},
        "cam": {"az": -12, "el": 6, "lens": 30, "fit": 0.33, "target_z": 0.5, "shift_y": -0.14},
    },
    "han_halberdier": {
        "troop": "han_halberdier", "where": "A bamboo grove below a hill pagoda",
        "when": "Late afternoon", "weather": "steady rain, low mist", "palette": "bamboo green, grey mist, vermilion lacquer",
        "units": [U("han_dynasty/han_spearmen.glb", 0, 0, -30, "Attack", 10)]
                 + line_of("han_dynasty/han_spearmen.glb", 3, -1.9, 1.6, 1.3, 0.4, -30, "Idle", (5, 20, 35)),
        "pieces": [{"kind": "bamboo", "x": -9, "y": 8, "w": 4, "d": 3, "n": 22}, {"kind": "bamboo", "x": 10, "y": 10, "w": 4, "d": 3, "n": 22},
                   {"kind": "bamboo", "x": 0, "y": 22, "w": 20, "d": 4, "n": 40},
                   {"kind": "pagoda", "x": 18, "y": 80, "s": 1.6}],
        "props": [{"name": "banner@qin", "x": 2.4, "y": 1.0}, {"name": "rock_m", "x": -2.2, "y": -1.4}, {"name": "puddle", "x": 1, "y": -2},
                  {"name": "fern", "x": 3, "y": -1.2}],
        "hills": [{"x": 18, "y": 84, "r": 30, "h": 12, "c": [0.3, 0.4, 0.32]}, {"x": -40, "y": 110, "r": 50, "h": 22, "c": [0.34, 0.42, 0.38]}],
        "ground": {"c": [0.4, 0.44, 0.3], "c2": [0.32, 0.36, 0.26], "scale": 0.3, "rough": 0.45},
        "sky": {"top": [0.48, 0.54, 0.54], "horizon": [0.78, 0.82, 0.78], "hi": 0.4},
        "suns": [{"az": 60, "el": 30, "energy": 1.6, "color": [0.95, 1.0, 0.95], "soft": 15}], "ambient": [0.65, 0.72, 0.68, 1.0],
        "post": {"fog": [0.75, 0.8, 0.76], "fog_d": 3.0, "rain": 300, "grade": [0.96, 1.03, 0.98], "vignette": 0.25},
        "cam": {"az": -18, "el": 6, "lens": 30, "fit": 0.34, "target_z": 0.5, "shift_y": -0.14},
    },
}
R["hoplite"]["pieces"] = R["hoplite"]["pieces"][:1]


def job(rid, shot="card"):
    r = R[rid]
    j = {k: r[k] for k in ["units", "pieces", "props", "hills", "ground", "sky", "suns", "ambient"] if k in r}
    j["points"] = r.get("points", [])
    j["cam"] = dict(r["cam"])
    j["cam"].update({"lens": 24, "el": 3, "fit": 0.3, "shift_y": -0.12})
    j["cam"].update(r.get("cam_fix", {}))
    j["suns"] = [dict(s, energy=s["energy"] * 0.6) for s in r["suns"]]
    j["ambient"] = r["ambient"][:3] + [r["ambient"][3] * 0.6]
    j["w"], j["h"], j["samples"] = 360, 504, 24
    j["out"] = "s/%s_%s" % (rid, shot)
    if shot == "wide":
        j["units"] = r["units"] + r["wide"]["extra"]
        j["cam"] = dict(r["wide"]["cam"])
    return j


if __name__ == "__main__":
    todo = []
    for a in sys.argv[1:] or list(R):
        rid, _, shot = a.partition(":")
        todo.append((rid, shot or "card"))
    for rid, shot in todo:
        p = "s/%s_%s.json" % (rid, shot)
        json.dump(job(rid, shot), open(p, "w"))
        r = subprocess.run(["python3", "render_scene.py", p], capture_output=True, text=True)
        print(rid, shot, "ok" if "DONE" in r.stdout else "FAIL " + (r.stdout + r.stderr)[-1500:], flush=True)
