"""Battle-shot recipes for every troop without a hand-written one (battles.py holds those).

A recipe is put together from three parts:
  - a theatre of the troop's age: where and when (backdrop set pieces, ground, sky, sun, weather, grade) and who the
    enemy is (campaign armies of that age, design/models3d/out/<army>/);
  - a layout for the troop's kind (foot, shooters, riders and beasts, engines, fliers): where the hero, its
    battalion mates and the enemy line stand, and what flies through the air;
  - a little per-troop variation (seeded by the troop id): which theatre, camera swing, roll, time-of-day tint.
The hero model is the one the game shows for the troop (data/deck/recruit_models.json). Leaders and bosses never
appear as enemies.

The cards of the army and boss packs get the same shots (pack_cards, army_recipes): every captured unit an army or boss
pack can hold and every campaign boss, keyed by the model the game shows for the card ("<army>/<unit>",
scripts/deck/units3d.gd key_for_card). A captured unit fights beside its own army's troops against another army of its
age; a boss leads a knot of their own soldiers into the clash."""
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT3D = os.path.join(ROOT, "design", "models3d", "out")
M = OUT3D + "/"

_info_cache = {}


def info(folder):
    if folder not in _info_cache:
        p = os.path.join(OUT3D, folder, "_info.json")
        _info_cache[folder] = json.load(open(p)) if os.path.exists(p) else {"units": []}
    return _info_cache[folder]


def unit_type(folder, uid):
    for u in info(folder)["units"]:
        if u["id"] == uid:
            return u.get("type", "humanoid")
    return "humanoid"


def soldiers(folder, kinds=("humanoid",)):
    """The rank-and-file models of an army (no leaders, no bosses), of the given kinds."""
    out = []
    for u in info(folder)["units"]:
        if u.get("boss"):
            continue
        if u.get("type", "humanoid") in kinds and os.path.exists(os.path.join(OUT3D, folder, u["id"] + ".glb")):
            out.append("%s/%s.glb" % (folder, u["id"]))
    return out


def U(glb, x=0, y=0, rot=0, action="Idle", frame=0, hero=True, **kw):
    d = {"glb": M + glb, "x": x, "y": y, "rot": rot, "action": action, "frame": frame, "hero": hero}
    d.update(kw)
    return d


def host(glbs, n, x0, x1, y0, y1, rot, actions=("Attack", "Attack", "Walk"), seed=1, jitter=20, sp=1.15):
    r = random.Random(seed)
    cells = [(x0 + (i + 0.5) * sp, y0 + (j + 0.5) * sp) for i in range(max(1, int((x1 - x0) / sp))) for j in range(max(1, int((y1 - y0) / sp)))]
    r.shuffle(cells)
    cells.sort(key=lambda c: c[1] + r.uniform(0, 4))
    out = []
    for i, (x, y) in enumerate(cells[:n]):
        x += r.uniform(-0.25, 0.25) * sp
        y += r.uniform(-0.25, 0.25) * sp
        out.append(U(glbs[i % len(glbs)], round(x, 2), round(y, 2), rot + r.uniform(-jitter, jitter), actions[i % len(actions)],
                     r.randint(0, 24), hero=False))
    return out


# ------------------------------------------------------------------------------------------------ skies and grades
def sky(kind):
    return {
        "noon": ({"top": [0.32, 0.5, 0.8], "horizon": [0.85, 0.88, 0.92], "hi": 0.4},
                 [{"az": 40, "el": 45, "energy": 4.0, "color": [1.0, 0.96, 0.9]}], [0.6, 0.66, 0.8, 0.7]),
        "gold": ({"top": [0.28, 0.32, 0.5], "mid": [0.9, 0.58, 0.36], "mid_at": 0.08, "horizon": [1.0, 0.78, 0.5], "hi": 0.45},
                 [{"az": 40, "el": 16, "energy": 3.2, "color": [1.0, 0.8, 0.55]}], [0.6, 0.55, 0.6, 0.6]),
        "dusk": ({"top": [0.12, 0.12, 0.25], "mid": [0.7, 0.32, 0.25], "mid_at": 0.06, "horizon": [0.95, 0.55, 0.3], "hi": 0.4},
                 [{"az": 60, "el": 8, "energy": 2.2, "color": [1.0, 0.6, 0.35]}], [0.4, 0.38, 0.5, 0.5]),
        "storm": ({"top": [0.22, 0.24, 0.28], "horizon": [0.55, 0.56, 0.58], "hi": 0.4},
                  [{"az": -40, "el": 30, "energy": 1.6, "color": [0.85, 0.88, 0.95], "soft": 20}], [0.55, 0.58, 0.65, 0.9]),
        "snow": ({"top": [0.45, 0.5, 0.6], "horizon": [0.82, 0.84, 0.88], "hi": 0.4},
                 [{"az": 40, "el": 20, "energy": 1.6, "color": [0.92, 0.95, 1.0], "soft": 15}], [0.72, 0.78, 0.9, 1.0]),
        "night": ({"top": [0.03, 0.04, 0.09], "mid": [0.25, 0.12, 0.12], "mid_at": 0.05, "horizon": [0.45, 0.22, 0.15], "hi": 0.35},
                  [{"az": -60, "el": 25, "energy": 0.8, "color": [0.6, 0.7, 1.0]}], [0.3, 0.32, 0.45, 0.5]),
        "violet": ({"top": [0.12, 0.08, 0.25], "mid": [0.55, 0.3, 0.6], "mid_at": 0.08, "horizon": [0.85, 0.6, 0.75], "hi": 0.42},
                   [{"az": 30, "el": 14, "energy": 2.0, "color": [0.9, 0.75, 1.0]}], [0.45, 0.4, 0.6, 0.7]),
        "mars": ({"top": [0.35, 0.2, 0.15], "horizon": [0.85, 0.6, 0.42], "hi": 0.42},
                 [{"az": 50, "el": 20, "energy": 2.6, "color": [1.0, 0.78, 0.6], "disc": 6, "disc_c": [1.0, 0.85, 0.7]}], [0.6, 0.45, 0.4, 0.6]),
    }[kind]


def T(name, where, sky_kind, ground, enemies, pieces=(), props=(), hills=(), post=None, smoke=(), fires=(), shots=None, litter=None):
    s, suns, amb = sky(sky_kind)
    return {"name": name, "where": where, "sky": s, "suns": suns, "ambient": amb, "ground": ground, "enemies": list(enemies),
            "pieces": list(pieces), "props": list(props), "hills": list(hills), "post": post or {}, "smoke": list(smoke),
            "fires": list(fires), "shots": shots or {"c": [0.25, 0.2, 0.15]}, "litter": litter}


SAND = {"c": [0.86, 0.72, 0.5], "c2": [0.7, 0.56, 0.36], "scale": 0.3}
DRY = {"c": [0.62, 0.52, 0.34], "c2": [0.45, 0.38, 0.26], "scale": 0.35}
GRASS = {"c": [0.42, 0.52, 0.26], "c2": [0.3, 0.38, 0.2], "scale": 0.35}
MUD = {"c": [0.32, 0.27, 0.22], "c2": [0.2, 0.17, 0.14], "scale": 0.4}
SNOW = {"c": [0.9, 0.92, 0.96], "c2": [0.72, 0.75, 0.8], "scale": 0.35, "rough": 0.7}
ASH = {"c": [0.3, 0.27, 0.27], "c2": [0.16, 0.14, 0.15], "scale": 0.4}
RED = {"c": [0.72, 0.38, 0.22], "c2": [0.5, 0.24, 0.14], "scale": 0.3}
PURPLE = {"c": [0.3, 0.22, 0.35], "c2": [0.18, 0.12, 0.22], "scale": 0.4}
STEEL = {"c": [0.36, 0.38, 0.42], "c2": [0.24, 0.25, 0.3], "scale": 0.5}
FAR_FIRES = [(16, 38, 2.2), (6, 44, 1.8), (26, 34, 1.6)]
GUN = {"c": [1.0, 0.8, 0.4], "glow": [1.0, 0.7, 0.3], "len": 1.4}
LASER_R = {"c": [1.0, 0.3, 0.2], "glow": [1.0, 0.25, 0.15], "len": 2.2}
LASER_B = {"c": [0.4, 0.7, 1.0], "glow": [0.3, 0.6, 1.0], "len": 2.2}

# --------------------------------------------------------------------------------------------- theatres by age
THEATRES = {
    1: [T("nile", "The Nile at harvest: pyramids, an obelisk and palms; Hittite chariots across the river", "gold", SAND,
          ["hittite_empire", "kingdom_of_kush"],
          pieces=[{"kind": "pyramid", "x": -30, "y": 150, "size": 26}, {"kind": "pyramid", "x": 20, "y": 180, "size": 18},
                  {"kind": "obelisk", "x": 14, "y": 40, "h": 10}, {"kind": "water", "x": 0, "y": 75, "sx": 600, "sy": 14, "c": [0.25, 0.42, 0.45]}],
          props=[{"name": "palm_a", "x": -12, "y": 18, "s": 1.6}, {"name": "palm_b", "x": 20, "y": 30, "s": 1.8},
                 {"name": "palm_a", "x": 28, "y": 26, "s": 1.5}, {"name": "cart_wreck@egypt", "x": 6, "y": 12, "s": 1.2}],
          post={"fog": [0.95, 0.82, 0.62], "fog_d": 1.2, "dust": 1, "grade": [1.06, 1.0, 0.9], "vignette": 0.32, "bloom": 0.4}),
        T("troy", "Before the walls of a bronze-age citadel, the beached fleet burning", "dusk", DRY, ["trojan_army", "achaean_army"],
          pieces=[{"kind": "city", "x": 6, "y": 80, "z": 4, "w": 50, "s": 1.2, "c": [0.82, 0.72, 0.58]},
                  {"kind": "water", "x": 0, "y": 160, "sx": 600, "sy": 60, "c": [0.2, 0.3, 0.42]},
                  {"kind": "ship", "x": -30, "y": 40, "s": 2.0, "rot": 80}, {"kind": "ship", "x": -22, "y": 48, "s": 2.0, "rot": 70}],
          props=[{"name": "tent_round@troy", "x": 20, "y": 34, "s": 2}, {"name": "tower@troy", "x": 14, "y": 52, "s": 2}],
          hills=[{"x": 6, "y": 84, "r": 40, "h": 6, "c": [0.55, 0.47, 0.35]}],
          post={"fog": [0.6, 0.45, 0.42], "fog_d": 1.3, "embers": 50, "grade": [1.06, 0.95, 0.88], "vignette": 0.36, "bloom": 0.6},
          fires=FAR_FIRES, smoke=[{"x": 16, "y": 38, "r": 5}, {"x": -26, "y": 44, "r": 4}]),
        T("babylon", "The plain of Mesopotamia under a great ziggurat, dust on the wind", "noon", SAND,
          ["neo_babylonian_empire", "neo_assyrian_empire"],
          pieces=[{"kind": "ziggurat", "x": 10, "y": 110, "s": 2.2}, {"kind": "terraces", "x": -40, "y": 90, "w": 30, "n": 3, "c": [0.72, 0.6, 0.42]},
                  {"kind": "columns", "x": -20, "y": 60, "n": 6, "sp": 3, "h": 7, "c": [0.82, 0.7, 0.5], "cap": True}],
          props=[{"name": "palm_b", "x": -14, "y": 20, "s": 1.6}, {"name": "palm_a", "x": 24, "y": 24, "s": 1.6}],
          post={"fog": [0.92, 0.82, 0.66], "fog_d": 1.6, "dust": 1, "grade": [1.05, 1.0, 0.9], "vignette": 0.3})],
    2: [T("acropolis", "Below a hill-top temple, a phalanx war in the olive groves", "gold", DRY,
          ["macedonian_empire", "greek_city_state_coalition", "seleucid_empire"],
          pieces=[{"kind": "temple", "x": 4, "y": 90, "z": 10, "s": 1.5}, {"kind": "columns", "x": -24, "y": 50, "n": 5, "sp": 2.6, "h": 6, "broken": 0.4}],
          props=[{"name": "cypress", "x": -12, "y": 16, "s": 1.6}, {"name": "cypress", "x": 22, "y": 28, "s": 1.8}, {"name": "rock_l", "x": 10, "y": 14}],
          hills=[{"x": 4, "y": 92, "r": 34, "h": 11, "c": [0.6, 0.55, 0.42]}, {"x": -60, "y": 140, "r": 60, "h": 24, "c": [0.55, 0.5, 0.48]}],
          post={"fog": [0.95, 0.8, 0.62], "fog_d": 1.2, "dust": 1, "grade": [1.05, 1.0, 0.92], "vignette": 0.32, "bloom": 0.4}),
        T("carthage", "The harbour of Carthage: walls, war galleys, smoke over the docks", "noon", SAND,
          ["carthaginian_army", "numidian_kingdom"],
          pieces=[{"kind": "city", "x": 10, "y": 85, "w": 46, "s": 1.1, "c": [0.88, 0.8, 0.66]},
                  {"kind": "water", "x": -60, "y": 60, "sx": 100, "sy": 200, "c": [0.2, 0.42, 0.55]},
                  {"kind": "ship", "x": -26, "y": 44, "s": 2.4, "rot": 30}, {"kind": "ship", "x": -36, "y": 60, "s": 2.2, "rot": 20}],
          props=[{"name": "palm_a", "x": 18, "y": 24, "s": 1.6}],
          post={"fog": [0.9, 0.84, 0.74], "fog_d": 1.4, "grade": [1.04, 1.0, 0.94], "vignette": 0.3},
          fires=[(20, 60, 2.0)], smoke=[{"x": 20, "y": 60, "r": 5}]),
        T("gaul", "A Gaulish forest clearing, the oppidum's palisade burning", "storm", GRASS, ["gallic_confederation"],
          pieces=[{"kind": "trees", "n": 26, "x": 0, "y": 60, "w": 50, "d": 12, "s": 2.0, "names": ["pine_a", "pine_b"]}],
          props=[{"name": "palisade", "x": 12, "y": 40, "s": 2}, {"name": "palisade", "x": 20, "y": 42, "s": 2}, {"name": "pine_a", "x": -12, "y": 16, "s": 1.8}],
          post={"fog": [0.7, 0.72, 0.72], "fog_d": 1.6, "rain": 300, "grade": [0.98, 1.0, 1.02], "vignette": 0.36},
          fires=[(14, 40, 2.0)], smoke=[{"x": 14, "y": 40, "r": 5}])],
    3: [T("shore", "A grey northern shore, longships run up on the shingle", "storm", MUD, ["viking_great_heathen_army", "viking_kingsguard"],
          pieces=[{"kind": "water", "x": 0, "y": 110, "sx": 600, "sy": 80, "c": [0.22, 0.28, 0.32]},
                  {"kind": "ship", "x": -12, "y": 34, "s": 2.4, "rot": 100}, {"kind": "ship", "x": 4, "y": 40, "s": 2.4, "rot": 80},
                  {"kind": "ship", "x": 22, "y": 44, "s": 2.2, "rot": 95}],
          props=[{"name": "rock_l", "x": 10, "y": 12}, {"name": "pine_a", "x": -16, "y": 22, "s": 1.6}],
          hills=[{"x": -80, "y": 160, "r": 70, "h": 30, "c": [0.4, 0.44, 0.42]}],
          post={"fog": [0.62, 0.66, 0.68], "fog_d": 1.8, "rain": 260, "grade": [0.96, 1.0, 1.04], "vignette": 0.36}),
        T("byzantium", "Beneath the land walls of a great Roman city, fire-pots in the air", "gold", DRY,
          ["eastern_roman_empire", "sasanian_frontier"],
          pieces=[{"kind": "city", "x": 4, "y": 80, "w": 60, "s": 1.3, "c": [0.76, 0.66, 0.54], "roof": [0.4, 0.45, 0.55]},
                  {"kind": "columns", "x": -26, "y": 46, "n": 4, "sp": 3, "h": 7}],
          post={"fog": [0.9, 0.74, 0.56], "fog_d": 1.3, "embers": 40, "grade": [1.05, 0.98, 0.9], "vignette": 0.34, "bloom": 0.5},
          fires=FAR_FIRES, smoke=[{"x": 16, "y": 38, "r": 5}, {"x": 26, "y": 34, "r": 4}]),
        T("motte", "A misty valley under a timber hill-fort", "storm", GRASS, ["norman_conquest", "frankish_marches", "norman_advance_guard"],
          pieces=[{"kind": "building", "x": 8, "y": 82, "sx": 10, "sy": 10, "h": 8, "c": [0.5, 0.4, 0.3], "roof": [0.3, 0.22, 0.16]},
                  {"kind": "trees", "n": 20, "x": -20, "y": 50, "w": 30, "d": 10, "s": 1.8, "names": ["pine_a", "pine_b"]}],
          props=[{"name": "palisade", "x": 4, "y": 70, "s": 2.4}, {"name": "palisade", "x": 14, "y": 70, "s": 2.4}],
          hills=[{"x": 8, "y": 84, "r": 22, "h": 12, "c": [0.36, 0.44, 0.28]}],
          post={"fog": [0.78, 0.8, 0.8], "fog_d": 2.0, "grade": [0.98, 1.0, 1.0], "vignette": 0.34})],
    4: [T("dragon", "A volcanic pass, dragons over burning crags", "night", ASH, ["dragon_brood", "orc_warhost"],
          props=[{"name": "cliff_a", "x": -20, "y": 40, "s": 3}, {"name": "cliff_b", "x": 26, "y": 46, "s": 3}, {"name": "burnt_tree", "x": 10, "y": 18, "s": 1.6}],
          hills=[{"x": 0, "y": 140, "r": 50, "h": 50, "c": [0.2, 0.17, 0.17]}],
          post={"fog": [0.45, 0.22, 0.15], "fog_d": 1.3, "embers": 90, "grade": [1.1, 0.92, 0.85], "vignette": 0.4, "bloom": 0.8},
          fires=FAR_FIRES + [(0, 120, 4.0)], smoke=[{"x": 16, "y": 38, "r": 5}, {"x": 0, "y": 120, "r": 8}],
          shots={"c": [1.0, 0.5, 0.2], "glow": [1.0, 0.45, 0.15]}),
        T("fae", "An enchanted wood at twilight, will-o'-wisps in the mist", "violet", PURPLE, ["the_fae_court", "beast_horde"],
          pieces=[{"kind": "trees", "n": 30, "x": 0, "y": 55, "w": 50, "d": 14, "s": 2.0, "names": ["jungle_a", "jungle_b", "pine_b"]}],
          props=[{"name": "jungle_a", "x": -14, "y": 16, "s": 1.6}, {"name": "rock_l", "x": 12, "y": 14}],
          post={"fog": [0.6, 0.5, 0.75], "fog_d": 2.0, "grade": [1.0, 0.96, 1.08], "vignette": 0.38, "bloom": 0.7},
          shots={"c": [0.7, 0.9, 1.0], "glow": [0.5, 0.8, 1.0]}),
        T("ruins", "Haunted ruins of a fallen temple, the dead rising from the fog", "storm", ASH, ["necromancer_legion", "giants_of_the_peaks"],
          pieces=[{"kind": "temple", "x": 6, "y": 70, "s": 1.4, "ruined": True, "c": [0.6, 0.6, 0.58]},
                  {"kind": "columns", "x": -22, "y": 40, "n": 5, "sp": 3, "h": 7, "broken": 0.6, "c": [0.6, 0.6, 0.58]}],
          props=[{"name": "bones", "x": 6, "y": 10}, {"name": "dead_b", "x": -10, "y": 18, "s": 1.5}, {"name": "ruin_wall", "x": 18, "y": 26, "s": 1.6}],
          post={"fog": [0.5, 0.6, 0.55], "fog_d": 1.5, "grade": [0.95, 1.02, 0.98], "vignette": 0.4, "bloom": 0.4},
          shots={"c": [0.5, 1.0, 0.6], "glow": [0.4, 1.0, 0.5]})],
    5: [T("castle", "A castle under siege, trebuchet stones in the air", "gold", GRASS, ["holy_roman_empire", "english_medieval_army", "hussite_army"],
          pieces=[{"kind": "city", "x": 6, "y": 78, "z": 3, "w": 44, "s": 1.3, "c": [0.66, 0.64, 0.6], "roof": [0.35, 0.25, 0.3]}],
          props=[{"name": "tent@campfire", "x": -16, "y": 30, "s": 2}, {"name": "siege@rome", "x": -10, "y": 40, "s": 2}],
          hills=[{"x": 6, "y": 82, "r": 40, "h": 6, "c": [0.38, 0.46, 0.28]}],
          post={"fog": [0.9, 0.78, 0.62], "fog_d": 1.3, "grade": [1.04, 1.0, 0.92], "vignette": 0.33, "bloom": 0.4},
          fires=[(10, 70, 2.4)], smoke=[{"x": 10, "y": 70, "r": 6}]),
        T("crusade", "Desert hills before a walled holy city, the sun hammering down", "noon", SAND, ["ayyubid_sultanate", "crusader_army"],
          pieces=[{"kind": "city", "x": 0, "y": 90, "w": 50, "s": 1.2, "c": [0.9, 0.82, 0.66], "roof": [0.85, 0.7, 0.3]}],
          props=[{"name": "palm_a", "x": -14, "y": 20, "s": 1.6}, {"name": "palm_b", "x": 22, "y": 26, "s": 1.6}],
          hills=[{"x": -60, "y": 120, "r": 50, "h": 16, "c": [0.82, 0.68, 0.48]}],
          post={"fog": [0.96, 0.86, 0.68], "fog_d": 1.6, "dust": 1, "grade": [1.06, 1.0, 0.9], "vignette": 0.3}),
        T("steppe", "The open steppe, a horde's tents on the skyline", "dusk", GRASS, ["mongol_empire", "mongol_vanguard"],
          props=[{"name": "tent_round@troy", "x": 14, "y": 44, "s": 2.2}, {"name": "tent_round@troy", "x": 24, "y": 50, "s": 2.2},
                 {"name": "tent_round@troy", "x": -18, "y": 48, "s": 2.2}],
          hills=[{"x": -70, "y": 150, "r": 80, "h": 18, "c": [0.36, 0.4, 0.3]}, {"x": 80, "y": 170, "r": 70, "h": 22, "c": [0.34, 0.36, 0.3]}],
          post={"fog": [0.85, 0.6, 0.45], "fog_d": 1.3, "dust": 1, "grade": [1.05, 0.96, 0.9], "vignette": 0.34, "bloom": 0.4})],
    6: [T("tenochtitlan", "A temple-pyramid city on the lake, jungle on the far shore", "gold", GRASS, ["aztec_empire", "inca_empire", "spanish_conquistadors"],
          pieces=[{"kind": "ziggurat", "x": 6, "y": 100, "s": 2.0, "c": [0.78, 0.7, 0.58]},
                  {"kind": "water", "x": 0, "y": 70, "sx": 600, "sy": 16, "c": [0.25, 0.42, 0.4]},
                  {"kind": "terraces", "x": -40, "y": 110, "w": 30, "n": 4, "c": [0.4, 0.55, 0.3]}],
          props=[{"name": "jungle_a", "x": -14, "y": 18, "s": 1.6}, {"name": "jungle_b", "x": 22, "y": 26, "s": 1.6}],
          post={"fog": [0.9, 0.8, 0.62], "fog_d": 1.3, "grade": [1.04, 1.02, 0.92], "vignette": 0.32, "bloom": 0.4},
          shots=GUN | {"c": [0.35, 0.3, 0.25], "glow": None}),
        T("sengoku", "Rice terraces under a castle keep, gunsmoke drifting over bamboo", "noon", GRASS, ["oda_clan", "tokugawa_clan"],
          pieces=[{"kind": "pagoda", "x": 8, "y": 90, "s": 2.0, "tiers": 4}, {"kind": "bamboo", "x": -18, "y": 30, "w": 10, "n": 30},
                  {"kind": "terraces", "x": 30, "y": 70, "w": 30, "n": 4, "c": [0.45, 0.6, 0.32]}],
          post={"fog": [0.85, 0.86, 0.84], "fog_d": 1.6, "grade": [1.0, 1.02, 0.98], "vignette": 0.3},
          smoke=[{"x": 6, "y": 18, "r": 3, "c": [0.7, 0.7, 0.7]}, {"x": 12, "y": 24, "r": 3, "c": [0.7, 0.7, 0.7]}]),
        T("siege_sea", "A sea-wall fortress under bombardment, galleons offshore", "storm", DRY, ["ottoman_empire", "elizabethan_fleet", "caribbean_privateers"],
          pieces=[{"kind": "city", "x": 10, "y": 80, "w": 50, "s": 1.2, "c": [0.72, 0.68, 0.6], "roof": [0.5, 0.3, 0.2]},
                  {"kind": "water", "x": -70, "y": 60, "sx": 100, "sy": 200, "c": [0.2, 0.3, 0.35]},
                  {"kind": "ship", "x": -30, "y": 50, "s": 3.0, "rot": 20}, {"kind": "ship", "x": -40, "y": 70, "s": 3.0, "rot": 10}],
          post={"fog": [0.7, 0.7, 0.7], "fog_d": 1.6, "grade": [1.0, 1.0, 1.0], "vignette": 0.36},
          fires=[(14, 66, 2.4)], smoke=[{"x": 14, "y": 66, "r": 6}, {"x": -30, "y": 50, "r": 4, "c": [0.7, 0.7, 0.7]}])],
    7: [T("waterloo", "Rolling farmland, a walled farm burning, cannon smoke rolling over the ridge", "storm", GRASS,
          ["french_grande_armee", "prussian_army", "anglo_allied_army"],
          pieces=[{"kind": "building", "x": 12, "y": 60, "sx": 12, "sy": 8, "h": 6, "c": [0.8, 0.76, 0.68], "roof": [0.5, 0.25, 0.2]},
                  {"kind": "building", "x": 24, "y": 64, "sx": 8, "sy": 8, "h": 5, "c": [0.8, 0.76, 0.68], "roof": [0.5, 0.25, 0.2]}],
          hills=[{"x": 0, "y": 140, "r": 90, "h": 14, "c": [0.36, 0.44, 0.26]}],
          post={"fog": [0.78, 0.78, 0.76], "fog_d": 1.6, "grade": [1.0, 1.0, 0.98], "vignette": 0.34},
          fires=[(12, 60, 2.0)], smoke=[{"x": 12, "y": 60, "r": 6}, {"x": -10, "y": 30, "r": 5, "c": [0.75, 0.75, 0.75]}, {"x": 20, "y": 34, "r": 5, "c": [0.75, 0.75, 0.75]}],
          shots=GUN),
        T("veldt", "Golden grassland under a red evening sky, the horns of the buffalo closing", "dusk", DRY, ["zulu_kingdom", "british_army"],
          hills=[{"x": -40, "y": 120, "r": 50, "h": 30, "c": [0.45, 0.38, 0.28]}, {"x": 60, "y": 150, "r": 60, "h": 22, "c": [0.42, 0.36, 0.28]}],
          props=[{"name": "rock_l", "x": 12, "y": 18}, {"name": "dead_b", "x": -14, "y": 22, "s": 1.4}],
          post={"fog": [0.9, 0.6, 0.42], "fog_d": 1.2, "dust": 1, "grade": [1.06, 0.96, 0.88], "vignette": 0.36, "bloom": 0.5},
          shots=GUN),
        T("woods", "Autumn woods and a split-rail field, muskets flashing in the smoke", "gold", GRASS, ["union_army", "continental_army", "russian_empire"],
          pieces=[{"kind": "trees", "n": 26, "x": 0, "y": 50, "w": 50, "d": 12, "s": 1.9, "names": ["pine_a", "pine_b", "dead_b"]}],
          post={"fog": [0.9, 0.78, 0.62], "fog_d": 1.4, "grade": [1.06, 0.98, 0.88], "vignette": 0.33},
          smoke=[{"x": 8, "y": 16, "r": 4, "c": [0.78, 0.78, 0.76]}, {"x": 16, "y": 22, "r": 4, "c": [0.78, 0.78, 0.76]}], shots=GUN)],
    8: [T("trenches", "No man's land: shell craters, wire and shattered trees under a leaden sky", "storm", MUD,
          ["western_front_trenches", "german_wehrmacht"],
          pieces=[{"kind": "rubble", "x": 6, "y": 20, "w": 20, "d": 8, "n": 30}],
          props=[{"name": "burnt_tree", "x": -12, "y": 20, "s": 1.8}, {"name": "burnt_tree", "x": 18, "y": 30, "s": 2.0}, {"name": "stakes@rome", "x": 8, "y": 10, "s": 1.2}],
          post={"fog": [0.55, 0.55, 0.52], "fog_d": 2.0, "rain": 280, "grade": [0.96, 0.98, 1.0], "vignette": 0.4},
          fires=[(20, 40, 1.4)], smoke=[{"x": 20, "y": 40, "r": 6, "c": [0.3, 0.3, 0.3]}], shots=GUN),
        T("ruined_town", "A shelled town, gutted houses burning, tracers in the dusk", "dusk", ASH, ["eastern_front_assault", "soviet_red_army"],
          pieces=[{"kind": "building", "x": 12, "y": 46, "sx": 10, "sy": 8, "h": 9, "c": [0.55, 0.5, 0.46]},
                  {"kind": "building", "x": -16, "y": 52, "sx": 9, "sy": 9, "h": 12, "c": [0.5, 0.46, 0.42]},
                  {"kind": "building", "x": 28, "y": 60, "sx": 12, "sy": 9, "h": 7, "c": [0.58, 0.52, 0.46]},
                  {"kind": "rubble", "x": 4, "y": 22, "w": 16, "d": 6, "n": 30}],
          post={"fog": [0.6, 0.45, 0.4], "fog_d": 1.4, "embers": 60, "grade": [1.04, 0.96, 0.9], "vignette": 0.38, "bloom": 0.6},
          fires=[(12, 46, 2.0), (-16, 52, 2.2)], smoke=[{"x": 12, "y": 46, "r": 6}, {"x": -16, "y": 52, "r": 6}], shots=GUN),
        T("beach", "A landing beach: landing craft in the surf, smoke over the bluffs", "storm", SAND, ["german_wehrmacht", "allied_landing_forces"],
          pieces=[{"kind": "water", "x": 0, "y": -40, "sx": 600, "sy": 60, "c": [0.25, 0.32, 0.35]},
                  {"kind": "ship", "x": -24, "y": 30, "s": 2.4, "rot": 90, "c": [0.3, 0.32, 0.3], "sail": [0.3, 0.32, 0.3]}],
          hills=[{"x": 0, "y": 110, "r": 90, "h": 18, "c": [0.5, 0.5, 0.4]}],
          post={"fog": [0.7, 0.7, 0.68], "fog_d": 1.6, "spray": 1, "grade": [0.98, 1.0, 1.0], "vignette": 0.36},
          smoke=[{"x": 10, "y": 60, "r": 7, "c": [0.3, 0.3, 0.3]}], shots=GUN)],
    9: [T("desert_city", "A desert city of flat roofs under a dust storm", "noon", SAND, ["iraqi_republican_guard", "iraqi_high_command"],
          pieces=[{"kind": "building", "x": x, "y": y, "sx": 8, "sy": 8, "h": h, "c": [0.82, 0.74, 0.6]}
                  for x, y, h in [(10, 50, 8), (-14, 56, 11), (24, 64, 6), (-30, 70, 9), (2, 76, 14)]],
          post={"fog": [0.92, 0.8, 0.62], "fog_d": 2.0, "dust": 1, "grade": [1.06, 1.0, 0.88], "vignette": 0.33},
          smoke=[{"x": 10, "y": 50, "r": 6, "c": [0.25, 0.22, 0.2]}], fires=[(10, 50, 1.6)], shots=GUN),
        T("jungle", "A jungle river, tracers across the water", "storm", GRASS, ["viet_minh_forces", "north_vietnamese_command", "vietnamese_jungle_army"],
          pieces=[{"kind": "water", "x": 0, "y": 34, "sx": 600, "sy": 6, "c": [0.3, 0.34, 0.24]},
                  {"kind": "trees", "n": 34, "x": 0, "y": 55, "w": 60, "d": 14, "s": 2.0, "names": ["jungle_a", "jungle_b", "palm_a"]}],
          props=[{"name": "jungle_a", "x": -14, "y": 16, "s": 1.6}],
          post={"fog": [0.7, 0.76, 0.66], "fog_d": 2.0, "rain": 220, "grade": [0.98, 1.04, 0.96], "vignette": 0.36}, shots=GUN),
        T("ridge", "A frozen ridge line, armour grinding up the valley", "snow", SNOW, ["korean_peoples_army", "north_korean_armoured_corps", "korean_border_forces"],
          props=[{"name": "pine_snow_a", "x": -12, "y": 14, "s": 1.6}, {"name": "pine_snow_b", "x": 22, "y": 30, "s": 2.0}, {"name": "boulder_snow", "x": 8, "y": 10, "s": 1.3}],
          hills=[{"x": 10, "y": 100, "r": 50, "h": 22, "c": [0.82, 0.85, 0.9]}, {"x": -60, "y": 130, "r": 60, "h": 30, "c": [0.78, 0.82, 0.88]}],
          post={"fog": [0.84, 0.86, 0.9], "fog_d": 2.0, "snow": 300, "grade": [0.96, 1.0, 1.06], "vignette": 0.3}, shots=GUN)],
    10: [T("mars", "The red plains of Mars, a domed colony under a small sun", "mars", RED, ["martian_dominion", "solar_empire"],
           pieces=[{"kind": "terraces", "x": 30, "y": 90, "w": 40, "n": 4, "c": [0.6, 0.32, 0.2]},
                   {"kind": "building", "x": -18, "y": 70, "sx": 14, "sy": 14, "h": 6, "c": [0.75, 0.75, 0.78]}],
           hills=[{"x": -40, "y": 140, "r": 60, "h": 26, "c": [0.6, 0.3, 0.18]}],
           post={"fog": [0.85, 0.55, 0.4], "fog_d": 1.6, "dust": 1, "grade": [1.08, 0.95, 0.88], "vignette": 0.36, "bloom": 0.6}, shots=LASER_R),
         T("hive", "An alien hive world, organic spires and glowing pools", "violet", PURPLE, ["extraterrestrial_hive", "genetic_supremacy"],
           hills=[{"x": x, "y": y, "r": r, "h": h, "c": [0.3, 0.2, 0.32]} for x, y, r, h in [(-20, 60, 8, 22), (14, 70, 7, 28), (30, 90, 10, 34), (-40, 100, 12, 30)]],
           pieces=[{"kind": "water", "x": 10, "y": 30, "sx": 10, "sy": 6, "c": [0.3, 0.9, 0.5]}],
           post={"fog": [0.5, 0.4, 0.6], "fog_d": 1.8, "grade": [1.0, 0.96, 1.08], "vignette": 0.4, "bloom": 0.8}, shots=LASER_B),
         T("machine", "A machine city of steel towers, plasma fire in the night", "night", STEEL,
           ["galactic_machine_empire", "cybernetic_legion", "nanite_collective", "void_marine_chapter"],
           pieces=[{"kind": "building", "x": x, "y": y, "sx": 6, "sy": 6, "h": h, "c": [0.32, 0.34, 0.4]}
                   for x, y, h in [(10, 50, 20), (-14, 60, 28), (24, 70, 16), (-30, 80, 34), (2, 90, 40)]],
           post={"fog": [0.25, 0.3, 0.45], "fog_d": 1.6, "embers": 30, "grade": [0.96, 1.0, 1.1], "vignette": 0.42, "bloom": 0.9},
           fires=[(10, 50, 1.6)], shots=LASER_B)],
}

BIG = {"cavalry", "chariot", "elephant", "pb_elephant", "pb_beast", "pb_ram", "pb_war_wagon", "b67_tracked", "b67_wheeled", "b85_tank"}
ENGINE = {"pb_scorpion", "pb_siphon", "pb_trebuchet", "pb_cannon", "pb_rocket_cart", "pb_gatling", "pb_handler", "pb_pair", "pb_house", "b67_gun", "b67_crew", "b85_team"}
FLY = {"pb_flyer", "pb_divebomber", "b67_plane"}


def layout(kind, cls, shooter):
    if kind in FLY:
        return "fly"
    if kind == "humanoid":
        return "shoot" if shooter else "foot"
    if kind in BIG or cls in ("HC", "LC", "HI"):
        return "big"
    return "engine"


def recipe(tid, U_, models, ti=None, own=None, lead=False):
    """One troop's battle shot: a theatre of its age (ti, or picked by the id), layout by the model's kind and class.
    own: the army a pack card belongs to (its mates come from it, and it never fights itself); lead: a boss."""
    rnd = random.Random(tid)
    age = int(U_["age"])
    pool = THEATRES[age]
    if own:
        pool = [t for t in pool if any(e != own for e in t["enemies"])] or pool
    th = pool[ti % len(pool)] if ti is not None else rnd.choice(pool)
    mk = models.get(tid, "")
    folder, uid = mk.split("/") if "/" in mk else ("", "")
    glb = "%s/%s.glb" % (folder, uid)
    kind = unit_type(folder, uid)
    cls = U_.get("cls", "")
    shooter = int(U_.get("rng", 1)) >= 3 or cls in ("AR", "SK")
    # battalion mates: the troop itself, and others of its army of the same kind
    mates = [glb]
    if folder.startswith("player_age"):
        same = [g for g in soldiers(folder, (kind,)) if g != glb]
        rnd.shuffle(same)
        mates += same[:1]
    elif own:
        # a captured unit stands with its own army's troops of its kind; a boss with their foot soldiers
        same = [g for g in soldiers(folder, ("humanoid",) if lead else (kind,)) if g != glb]
        rnd.shuffle(same)
        mates += same[:3 if lead else 1]
    foes = []
    for e in th["enemies"]:
        if e != own:
            foes += soldiers(e, ("humanoid",))[:4]
    big_foes = []
    for e in th["enemies"]:
        if e != own:
            big_foes += soldiers(e, ("cavalry", "chariot"))[:1]
    rnd.shuffle(foes)
    foes = (foes[:4] + big_foes[:1]) or [glb]
    s = rnd.randint(1, 999)
    roll = rnd.choice([-4, -3, 3, 4])
    az = rnd.choice([-12, -10, -8, 8, 10])
    cam = {"az": az, "el": 3, "lens": 20, "fit": 0.3, "target_z": 0.55, "shift_x": 0.1 if az < 0 else -0.1, "shift_y": -0.04, "roll": roll}
    if lead:
        cam.update(fit=0.38, shift_x=cam["shift_x"] * 0.35)   # a boss stands taller, nearer the middle
    units, pieces = [], []
    shots = dict(th["shots"])
    vdir = [-1, -0.2, -0.55]
    lay = layout(kind, cls, shooter)
    if lay == "fly":
        units = [U(glb, -0.6, 0, 75, "Attack", 8, z=3.0)] + host([glb], 4, -8, -1, 2, 14, 80, seed=s, sp=3.0, actions=("Attack",))
        for u in units[1:]:
            u["z"] = 4.0
        units += host(foes, 16, 0.5, 9, 2, 18, -100, seed=s + 1, sp=1.3)
        cam["target_z"] = 0.5
        cam["el"] = 2
    elif lay == "engine":
        units = [U(glb, -1.0, 0, 70, "Attack", 10)] + host(mates, 6, -8, -2, 1.5, 14, 75, seed=s, sp=2.2)
        units += host(foes, 14, 1, 10, 6, 22, -100, seed=s + 1, sp=1.4)
        vdir = [1, 0.4, -0.25]
    elif lay == "big":
        units = [U(glb, -1.6, 0, 80, "Attack", 9)] + host(mates, 10, -10, -1.2, 2.0, 18, 82, seed=s, sp=2.0)
        units += host(foes, 14, 0.8, 9, -0.3, 16, -100, seed=s + 1, sp=1.6)
    elif lay == "shoot":
        units = [U(glb, -0.8, 0, 65, "Attack", 11)] + host(mates, 16, -7, -0.6, 0.6, 14, 70, seed=s)
        units += host(foes, 14, 2, 10, 5, 18, -100, seed=s + 1, sp=1.3)
        vdir = [1, 0.35, -0.2]
    else:
        units = [U(glb, -0.7, 0, 75, "Attack", 10)] + host(mates, 16, -6, -0.5, 0.6, 15, 80, seed=s)
        units += host(foes, 16, 0.5, 6.5, -0.3, 15, -100, seed=s + 1)
    v = {"kind": "volley", "x": 1 if vdir[0] > 0 else -2, "y": 6, "z": 6, "w": 6, "d": 4, "h": 2, "n": 50, "dir": vdir, "c": shots.get("c")}
    if shots.get("glow"):
        v["glow"] = shots["glow"]
    if shots.get("len"):
        v["len"] = shots["len"]
    pieces.append(v)
    pieces.append({"kind": "field", "x": 12, "y": 26, "w": 14, "d": 6, "n": 110, "c": [0.3, 0.27, 0.27], "spears": age <= 6})
    for fx, fy, fs in th["fires"]:
        pieces.append({"kind": "fire", "x": fx, "y": fy, "s": fs})
    pieces += th["pieces"]
    # the middle distance: standards over the clash, the enemy camp behind it, far hills (as the hand-made shots have)
    props = list(th["props"])
    flag = {1: "banner@egypt", 2: "banner@troy", 3: "banner@rome", 5: "banner@rome", 6: "banner@qin", 7: "banner@rome"}.get(age)
    if flag:
        props += [{"name": flag, "x": -4 + rnd.uniform(-1, 1), "y": 5 + rnd.uniform(0, 1.5), "s": 1.3},
                  {"name": "banner_torn", "x": 3.5 + rnd.uniform(-1, 1), "y": 6 + rnd.uniform(0, 1.5), "s": 1.3}]
    if age <= 7:
        props += [{"name": rnd.choice(["tent@campfire", "tent_round@troy"]), "x": 14 + rnd.uniform(-3, 3), "y": 36, "s": 2},
                  {"name": "tent_ruin", "x": 6 + rnd.uniform(-3, 3), "y": 42, "s": 2}]
    else:
        pieces.append({"kind": "rubble", "x": 6, "y": 14, "w": 10, "d": 4, "n": 24, "s": 1.4})
        props += [{"name": "burnt_tree", "x": 12 + rnd.uniform(-3, 3), "y": 30, "s": 1.8}]
    pieces[1]["banners"] = rnd.choice([[0.6, 0.15, 0.2], [0.2, 0.3, 0.6], [0.75, 0.6, 0.2], [0.25, 0.45, 0.25]])
    hills = list(th["hills"]) or [{"x": -90, "y": 200, "r": 60, "h": 20, "c": [v * 0.9 for v in th["ground"]["c"]]},
                                  {"x": 90, "y": 220, "r": 70, "h": 24, "c": [v * 0.85 for v in th["ground"]["c"]]}]
    litter = th["litter"] or (["shield_down", "spear_stuck", "helmet"] if age <= 6 else ["helmet", "rock_l"])
    return {"title": th["where"], "where": th["where"], "theatre": th["name"], "units": units, "pieces": pieces, "props": props,
            "hills": hills, "ground": th["ground"], "sky": th["sky"], "suns": th["suns"], "ambient": th["ambient"],
            "smoke": th["smoke"], "post": th["post"], "cam": cam, "litter": litter}


def all_recipes(skip=()):
    recs = json.load(open(os.path.join(ROOT, "data", "deck", "recruits.json")))["units"]
    models = json.load(open(os.path.join(ROOT, "data", "deck", "recruit_models.json")))["units"]
    out = {}
    for age in THEATRES:
        ids = sorted(t for t, U_ in recs.items() if U_.get("age") == age and "ability_text" in U_ and t in models and t not in skip)
        random.Random(age).shuffle(ids)         # theatres dealt out evenly across the age
        for i, tid in enumerate(ids):
            out[tid] = recipe(tid, recs[tid], models, i)
    return out


# ------------------------------------------------------------------------------------- the army and boss packs' cards
SHOOT_ROLES = ("ranged", "archer", "bow", "sling", "javelin", "musket", "rifle", "gun", "skirmish", "marksm", "sniper",
               "laser", "blaster")


def _alnum(s):
    return "".join(ch for ch in s.lower() if ch.isascii() and ch.isalnum())


def _index():
    return json.load(open(os.path.join(ROOT, "data", "deck", "units3d.json")))


def army_key(X, C, w, src, u=0):
    """The model of an army's unit by the army's art id w: scripts/deck/units3d.gd key_for_skin, line for line."""
    fid = str(X["by_skin"].get(str(w), ""))
    if w <= 0 or fid == "":
        return ""
    F = X["factions"][fid]
    troops, boss = [], ""
    for uid in F["units"]:
        if X["units"].get("%s/%s" % (fid, uid), {}).get("boss", False):
            boss = boss or uid
        else:
            troops.append(uid)
    SK = C.get("skins", {}).get(str(w), {})
    if src == "commander":
        if isinstance(SK.get("boss"), dict):
            bn = _alnum(SK["boss"]["name"])
            for uid in F["units"]:
                if _alnum(uid) == bn:
                    return "%s/%s" % (fid, uid)
        return "%s/%s" % (fid, boss) if boss else ""
    k = 5 if src == "basic" else u
    US = SK.get("units", [])
    if k < len(US):
        want = _alnum(US[k]["name"])
        for uid in troops:
            if _alnum(uid) == want:
                return "%s/%s" % (fid, uid)
    return "%s/%s" % (fid, troops[k]) if 0 <= k < len(troops) else ""


def pack_cards():
    """Every card an army or boss pack can hold, and every campaign boss: {model key: {"boss": bool, "stages": [...]}}.
    As scripts/deck/deck_run.gd deals them: a won stage without a boss gives its army's pack (captured units 0-4 in the
    stage's art), a boss stage whose boss is drawn gives the boss's pack (the boss and those units); an Endless stage's
    cards show the cut army leading it (the armies of campaign.json "endless" in turn, DeckRun.endless_art). Every
    campaign boss is here, whether or not their pack is in the game yet."""
    X = _index()
    C = json.load(open(os.path.join(ROOT, "data", "deck", "campaign.json")))
    R = json.load(open(os.path.join(ROOT, "data", "deck", "run.json")))
    waves, bosses = C["waves"], C.get("bosses", {})
    last = int(R["waves"])
    cut = [int(a) for a in C.get("endless", [])]
    top = last + len(cut) * int(R["boss_every"])  # every cut army in every place of the boss rhythm
    out = {}

    def add(key, w, boss=False):
        if key and os.path.exists(os.path.join(OUT3D, key + ".glb")):
            e = out.setdefault(key, {"boss": boss, "stages": []})
            e["boss"] = e["boss"] or boss
            e["stages"].append(w)

    for w in range(1, top + 1):
        endless = w > last
        is_boss = (w % int(R["boss_every"]) == 0) if endless or not bosses else str(w) in bosses
        SK = waves.get(str(w), {})
        art = int(SK.get("skin", w))
        if endless:
            if not cut:
                continue
            art = cut[(w - last - 1) % len(cut)]
        if is_boss and not endless:
            add(army_key(X, C, art, "commander"), w, True)
        if is_boss and (endless or not isinstance(SK.get("boss"), dict)):
            continue                                  # a premium pack: recruits, no captured cards
        for u in range(5):
            add(army_key(X, C, art, "faction", u), w)
    return out


def army_recipes(only=None):
    """Battle shots for the pack cards (pack_cards), by model key: the theatres of each army's age dealt out evenly."""
    X = _index()
    cards = pack_cards()
    out = {}
    for age in THEATRES:
        keys = sorted(k for k in cards if int(X["factions"][k.split("/")[0]]["age"]) == age and (only is None or k in only))
        random.Random("army%d" % age).shuffle(keys)
        for i, key in enumerate(keys):
            fid = key.split("/")[0]
            role = str(X["units"].get(key, {}).get("role", "")).lower()
            shooter = any(w in role for w in SHOOT_ROLES)
            U_ = {"age": age, "cls": "AR" if shooter else "", "rng": 4 if shooter else 1}
            out[key] = recipe(key, U_, {key: key}, i, own=fid, lead=cards[key]["boss"])
    return out
