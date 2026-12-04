"""Scene recipes for the booster packs (tools/gen_pack_scenes.py renders them with tools/battle_art/render_scene.py).

One scene per campaign age (age_1 .. age_10), one per shop kind (shop_attack, shop_support, shop_elite, shop_mythic),
the Legend, and the burning boss skyline. Each scene: a lead troop up front (the pack's hero, also cut out on its own
so the game can lift it over the title and enlarge it at thumbnail size), 4-6 troops charging behind, terrain, sky,
light and a landmark. An army pack wears its age's scene as a "plate" (the same shot with every unit hidden) with the
army's own lead troop and flag laid over it; a boss pack wears the boss plate with the boss's own cut-out.
"""
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
M = os.path.join(ROOT, "design", "models3d", "out") + "/"


def U(glb, x=0.0, y=0.0, rot=0.0, action="Attack", frame=10, hero=True, **kw):
    d = {"glb": M + glb, "x": x, "y": y, "rot": rot, "action": action, "frame": frame, "hero": hero}
    d.update(kw)
    return d


def host(glbs, n, x0, x1, y0, y1, rot, seed=1, jitter=14, sp=1.4, actions=("Walk", "Attack", "Walk")):
    """n troops charging on a jittered grid in a box behind the lead, cycling through glbs."""
    r = random.Random(seed)
    cells = [(x0 + (i + 0.5) * sp, y0 + (j + 0.5) * sp) for i in range(max(1, int((x1 - x0) / sp)))
             for j in range(max(1, int((y1 - y0) / sp)))]
    r.shuffle(cells)
    cells.sort(key=lambda c: c[1] + r.uniform(0, 4))
    out = []
    for i, (x, y) in enumerate(cells[:n]):
        out.append(U(glbs[i % len(glbs)], round(x + r.uniform(-0.25, 0.25) * sp, 2), round(y + r.uniform(-0.25, 0.25) * sp, 2),
                     rot + r.uniform(-jitter, jitter), actions[i % len(actions)], r.randint(0, 24), hero=False))
    return out


CAM = {"az": 4, "el": 4, "lens": 22, "fit": 0.46, "target_z": 0.5, "shift_y": 0.05, "roll": -2, "fstop": 2.2}


def cam(**kw):
    c = dict(CAM)
    c.update(kw)
    return c


S = {
    # I · Ancient Legends: a Spartan charge down a pass, a temple on the ridge, a gold sunset
    "age_1": {
        "units": [U("spartan_army/spartan_hoplites.glb", 0, 0, -12)]
                 + host(["spartan_army/spartan_hoplites.glb", "spartan_army/spartan_champions.glb", "spartan_army/spartan_shield_captain.glb"],
                        5, -3.5, 3.5, 1.6, 6.5, -8, seed=3),
        "pieces": [{"kind": "temple", "x": -10, "y": 70, "z": 12, "s": 1.0, "nx": 6, "ny": 3, "c": [0.93, 0.88, 0.78], "roof": [0.7, 0.4, 0.28]},
                   {"kind": "field", "x": 2, "y": 30, "w": 18, "d": 5, "n": 120, "c": [0.45, 0.3, 0.24], "banners": [0.7, 0.2, 0.15]},
                   {"kind": "volley", "x": 0, "y": 12, "z": 7, "w": 10, "d": 6, "h": 3, "n": 30, "dir": [0.2, -1, -0.5]}],
        "props": [{"name": "cliff_a", "x": -12, "y": 16, "s": 2.4, "rot": 20}, {"name": "cliff_b", "x": 12, "y": 18, "s": 2.6, "rot": -30},
                  {"name": "cypress", "x": -7, "y": 10, "s": 1.4}, {"name": "rock_l", "x": 4, "y": 8, "s": 1.6},
                  {"name": "spear_stuck", "x": 2.2, "y": 1.2}, {"name": "shield_down", "x": -2, "y": 1.0}],
        "hills": [{"x": -10, "y": 72, "r": 36, "h": 12, "c": [0.62, 0.5, 0.36]}, {"x": 50, "y": 120, "r": 60, "h": 30, "c": [0.55, 0.45, 0.42]},
                  {"x": -70, "y": 140, "r": 70, "h": 34, "c": [0.5, 0.42, 0.42]}],
        "ground": {"c": [0.66, 0.52, 0.32], "c2": [0.5, 0.38, 0.24], "scale": 0.35},
        "sky": {"top": [0.22, 0.2, 0.36], "mid": [0.95, 0.55, 0.28], "mid_at": 0.06, "horizon": [1.0, 0.8, 0.45], "hi": 0.42},
        "suns": [{"az": 160, "el": 10, "energy": 3.4, "color": [1.0, 0.75, 0.45], "disc": 9, "disc_c": [1.0, 0.85, 0.5], "disc_e": 10},
                 {"az": -40, "el": 30, "energy": 1.2, "color": [0.8, 0.85, 1.0]}],
        "ambient": [0.65, 0.55, 0.55, 0.6],
        "post": {"fog": [0.98, 0.72, 0.45], "fog_d": 0.29, "grade": [1.06, 0.98, 0.88], "vignette": 0.35, "bloom": 0.7},
        "cam": cam(),
    },
    # II · Classical Empires: a centurion leads the legion up to a burning hill-fort under a storm sky, a temple behind
    "age_2": {
        "units": [U("roman_republic/centurions.glb", 0, 0, -14)]
                 + host(["roman_republic/legionaries.glb", "roman_republic/legionaries.glb", "roman_republic/roman_standard_bearer.glb"],
                        6, -4, 4, 1.8, 7, -8, seed=4),
        "pieces": [{"kind": "columns", "x": -12, "y": 50, "n": 7, "sp": 2.6, "h": 8, "c": [0.92, 0.88, 0.8]},
                   {"kind": "city", "x": 14, "y": 80, "z": 8, "s": 1.0, "w": 40, "towers": 5, "c": [0.62, 0.5, 0.4], "houses": 20, "roof": [0.5, 0.28, 0.2]},
                   {"kind": "volley", "x": 2, "y": 10, "z": 6, "w": 8, "d": 5, "h": 2, "n": 24, "len": 1.6, "t": 0.04, "dir": [-0.3, -1, -0.4], "c": [0.35, 0.3, 0.25]},
                   {"kind": "field", "x": 0, "y": 28, "w": 18, "d": 5, "n": 120, "c": [0.5, 0.2, 0.2], "banners": [0.75, 0.15, 0.12]}],
        "props": [{"name": "banner@rome", "x": -4, "y": 5, "s": 1.3}, {"name": "banner@rome", "x": 4.5, "y": 7, "s": 1.3},
                  {"name": "stakes@rome", "x": 3, "y": 1.6, "rot": 20}, {"name": "shield_down", "x": -1.8, "y": 0.8},
                  {"name": "cypress", "x": -8, "y": 12, "s": 1.6}, {"name": "cypress", "x": 9, "y": 16, "s": 1.8}],
        "hills": [{"x": 14, "y": 84, "r": 40, "h": 8, "c": [0.5, 0.46, 0.36]}, {"x": -60, "y": 130, "r": 70, "h": 26, "c": [0.42, 0.42, 0.5]}],
        "ground": {"c": [0.56, 0.5, 0.36], "c2": [0.4, 0.36, 0.26], "scale": 0.35},
        "sky": {"top": [0.16, 0.16, 0.28], "mid": [0.7, 0.36, 0.3], "mid_at": 0.07, "horizon": [1.0, 0.66, 0.42], "hi": 0.42},
        "suns": [{"az": 150, "el": 12, "energy": 3.0, "color": [1.0, 0.7, 0.45]}, {"az": -40, "el": 30, "energy": 1.0, "color": [0.75, 0.8, 1.0]}],
        "ambient": [0.55, 0.5, 0.6, 0.6],
        "post": {"fog": [0.85, 0.55, 0.42], "fog_d": 0.28, "grade": [1.06, 0.96, 0.92], "vignette": 0.38, "bloom": 0.6, "embers": 20},
        "cam": cam(roll=2),
    },
    # III · The Age of Legends: berserkers storm a snowy fjord shore, longships beached, the cliffs behind
    "age_3": {
        "units": [U("viking_kingsguard/berserkers.glb", 0, 0, -14)]
                 + host(["viking_kingsguard/norse_axemen.glb", "viking_kingsguard/shieldwall_warriors.glb", "viking_kingsguard/berserkers.glb"],
                        6, -4, 4, 1.8, 7, -8, seed=6),
        "pieces": [{"kind": "water", "x": 0, "y": 70, "sx": 400, "sy": 60, "c": [0.2, 0.3, 0.4]},
                   {"kind": "ship", "x": -10, "y": 40, "s": 2.0, "rot": 70, "sail": [0.75, 0.2, 0.18]},
                   {"kind": "ship", "x": 8, "y": 46, "s": 2.0, "rot": 100, "sail": [0.9, 0.86, 0.78]},
                   {"kind": "ship", "x": 22, "y": 56, "s": 2.0, "rot": 80, "sail": [0.2, 0.3, 0.6]}],
        "props": [{"name": "pine_snow_a", "x": -8, "y": 10, "s": 1.6}, {"name": "pine_snow_b", "x": 9, "y": 14, "s": 1.8},
                  {"name": "boulder_snow", "x": 3.5, "y": 2, "s": 1.2}, {"name": "snow_patch", "x": -2, "y": 1},
                  {"name": "cliff_a", "x": -30, "y": 90, "s": 6, "rot": 10}, {"name": "cliff_b", "x": 30, "y": 100, "s": 7, "rot": -20}],
        "hills": [{"x": 0, "y": 140, "r": 80, "h": 40, "c": [0.82, 0.86, 0.92]}],
        "ground": {"c": [0.88, 0.9, 0.94], "c2": [0.7, 0.74, 0.8], "scale": 0.3, "rough": 0.7},
        "sky": {"top": [0.2, 0.28, 0.45], "mid": [0.6, 0.6, 0.72], "mid_at": 0.08, "horizon": [0.92, 0.84, 0.8], "hi": 0.42},
        "suns": [{"az": 150, "el": 14, "energy": 2.6, "color": [1.0, 0.85, 0.7]}, {"az": -40, "el": 30, "energy": 1.2, "color": [0.75, 0.85, 1.0]}],
        "ambient": [0.7, 0.76, 0.9, 0.8],
        "post": {"fog": [0.8, 0.84, 0.92], "fog_d": 0.49, "snow": 220, "grade": [0.98, 1.0, 1.06], "vignette": 0.32},
        "cam": cam(),
    },
    # IV · The Age of Myth: a battle mage leads trolls and wolves under a crystal spire, fire drakes in a violet storm
    "age_4": {
        "units": [U("wizard_conclave/battle_mages.glb", 0, 0, -14)]
                 + host(["orc_warhost/troll_brutes.glb", "orc_warhost/orc_grunts.glb", "beast_horde/dire_wolves.glb"], 5, -4, 4, 1.8, 7, -10, seed=5)
                 + [U("dragon_brood/fire_drakes.glb", -2.4, 5, 30, "Attack", 4, hero=False, z=2.0, scale=1.3),
                    U("dragon_brood/drakes.glb", 3, 8, -40, "Walk", 12, hero=False, z=3.4, scale=1.4)],
        "pieces": [],
        "props": [{"name": "spire", "x": -9, "y": 40, "s": 4.0}, {"name": "crystal", "x": 4, "y": 6, "s": 1.6},
                  {"name": "crystal", "x": -3.5, "y": 4, "s": 1.2}, {"name": "crystal_tree", "x": 9, "y": 14, "s": 1.8},
                  {"name": "crystal_tree", "x": -12, "y": 18, "s": 2.0}, {"name": "cliff_b", "x": 16, "y": 40, "s": 3, "rot": -20},
                  {"name": "bones", "x": 1.8, "y": 1.2}, {"name": "skull", "x": -1.6, "y": 1.4}],
        "points": [{"x": 4, "y": 6, "z": 1.2, "energy": 220, "color": [0.7, 0.4, 1.0]}, {"x": -3.5, "y": 4, "z": 1, "energy": 160, "color": [0.4, 0.9, 1.0]}],
        "hills": [{"x": 20, "y": 110, "r": 60, "h": 36, "c": [0.3, 0.24, 0.4]}, {"x": -50, "y": 130, "r": 60, "h": 40, "c": [0.26, 0.22, 0.36]}],
        "ground": {"c": [0.3, 0.26, 0.34], "c2": [0.18, 0.16, 0.22], "scale": 0.4},
        "sky": {"top": [0.08, 0.04, 0.18], "mid": [0.5, 0.2, 0.6], "mid_at": 0.08, "horizon": [0.95, 0.5, 0.7], "hi": 0.42},
        "suns": [{"az": 150, "el": 14, "energy": 2.6, "color": [0.9, 0.55, 1.0]}, {"az": -50, "el": 25, "energy": 1.0, "color": [0.4, 0.8, 1.0]}],
        "ambient": [0.45, 0.4, 0.7, 0.6],
        "post": {"fog": [0.6, 0.38, 0.75], "fog_d": 0.36, "embers": 50, "grade": [1.02, 0.95, 1.1], "vignette": 0.4, "bloom": 0.9},
        "cam": cam(roll=2),
    },
    # V · Medieval Warfare: crusader knights charge across a green valley, a stone castle on the crag, banners flying
    "age_5": {
        "units": [U("crusader_army/crusader_knights.glb", 0, 0, -18)]
                 + host(["crusader_army/crusader_footmen.glb", "crusader_army/sergeant_spearmen.glb", "crusader_army/crusader_knights.glb"],
                        6, -4, 4, 2.0, 7.5, -10, seed=7),
        "pieces": [{"kind": "city", "x": 10, "y": 70, "z": 12, "s": 1.0, "w": 34, "towers": 5, "c": [0.7, 0.68, 0.64], "houses": 10, "roof": [0.3, 0.32, 0.5]},
                   {"kind": "field", "x": 0, "y": 30, "w": 18, "d": 5, "n": 120, "c": [0.6, 0.6, 0.62], "banners": [0.2, 0.3, 0.7]}],
        "props": [{"name": "banner@camelot", "x": -3.6, "y": 4.6, "s": 1.4}, {"name": "banner@camelot", "x": 4.4, "y": 6.4, "s": 1.4},
                  {"name": "oak_a", "x": -9, "y": 14, "s": 1.6}, {"name": "oak_b", "x": 10, "y": 18, "s": 1.8},
                  {"name": "rock_l", "x": 3.5, "y": 1.5, "s": 1.2}, {"name": "sword_stuck", "x": -1.8, "y": 0.8}],
        "hills": [{"x": 10, "y": 74, "r": 36, "h": 12, "c": [0.42, 0.5, 0.36]}, {"x": -60, "y": 130, "r": 70, "h": 26, "c": [0.46, 0.5, 0.6]}],
        "ground": {"c": [0.42, 0.56, 0.3], "c2": [0.32, 0.44, 0.24], "scale": 0.35},
        "sky": {"top": [0.24, 0.34, 0.58], "mid": [0.72, 0.7, 0.72], "mid_at": 0.08, "horizon": [0.95, 0.88, 0.76], "hi": 0.42},
        "suns": [{"az": -150, "el": 20, "energy": 3.4, "color": [1.0, 0.9, 0.75]}, {"az": 40, "el": 30, "energy": 1.0, "color": [0.8, 0.85, 1.0]}],
        "ambient": [0.65, 0.68, 0.75, 0.7],
        "post": {"fog": [0.86, 0.86, 0.84], "fog_d": 0.30, "grade": [1.02, 1.0, 0.98], "vignette": 0.32, "bloom": 0.4},
        "cam": cam(),
    },
    # VI · Exploration and Gunpowder: a samurai leads the matchlocks under a pagoda castle at sunset, smoke in the air
    "age_6": {
        "units": [U("tokugawa_clan/samurai.glb", 0, 0, -14)]
                 + host(["tokugawa_clan/matchlock_infantry.glb", "tokugawa_clan/tokugawa_spearmen.glb", "tokugawa_clan/tokugawa_banner_guard.glb"],
                        6, -4, 4, 1.8, 7, -8, seed=8),
        "pieces": [{"kind": "pagoda", "x": -8, "y": 60, "s": 2.2, "tiers": 4, "c": [0.55, 0.2, 0.15]},
                   {"kind": "field", "x": 2, "y": 28, "w": 18, "d": 5, "n": 120, "c": [0.3, 0.26, 0.3], "banners": [0.85, 0.85, 0.8]}],
        "props": [{"name": "banner@japan", "x": -4, "y": 5, "s": 1.4}, {"name": "banner@japan", "x": 4.6, "y": 6.6, "s": 1.4},
                  {"name": "torch_post@japan", "x": 3.2, "y": 2.4}, {"name": "rock_m", "x": -2.6, "y": 1.2},
                  {"name": "pine_a", "x": -10, "y": 14, "s": 1.6}, {"name": "pine_b", "x": 11, "y": 18, "s": 1.8}],
        "smoke": [{"x": 6, "y": 18, "r": 4, "c": [0.3, 0.28, 0.3]}, {"x": -6, "y": 24, "r": 4, "c": [0.3, 0.28, 0.3]}],
        "hills": [{"x": -8, "y": 64, "r": 30, "h": 6, "c": [0.4, 0.36, 0.3]}, {"x": 40, "y": 130, "r": 70, "h": 36, "c": [0.38, 0.34, 0.46]}],
        "ground": {"c": [0.48, 0.42, 0.32], "c2": [0.34, 0.3, 0.24], "scale": 0.35},
        "sky": {"top": [0.12, 0.18, 0.32], "mid": [0.85, 0.42, 0.3], "mid_at": 0.07, "horizon": [1.0, 0.7, 0.4], "hi": 0.42},
        "suns": [{"az": 160, "el": 9, "energy": 3.2, "color": [1.0, 0.65, 0.4], "disc": 8, "disc_c": [1.0, 0.6, 0.35], "disc_e": 9},
                 {"az": -40, "el": 30, "energy": 1.0, "color": [0.7, 0.8, 1.0]}],
        "ambient": [0.55, 0.5, 0.6, 0.6],
        "post": {"fog": [0.9, 0.55, 0.42], "fog_d": 0.30, "grade": [1.06, 0.96, 0.92], "vignette": 0.38, "bloom": 0.6},
        "cam": cam(roll=2),
    },
    # VII · Revolution and Empire: the Imperial Guard advance through cannon smoke, the grand battery firing behind
    "age_7": {
        "units": [U("french_grande_armee/imperial_guard_grenadier.glb", 0, 0, -12)]
                 + host(["french_grande_armee/imperial_guard.glb", "french_grande_armee/voltigeurs.glb", "french_grande_armee/imperial_guard.glb"],
                        6, -4, 4, 1.8, 7, -8, seed=9)
                 + [U("french_grande_armee/grand_battery.glb", -7, 10, 20, "Attack", 6, hero=False),
                    U("french_grande_armee/grand_battery.glb", 8, 12, -30, "Attack", 14, hero=False)],
        "pieces": [{"kind": "field", "x": 0, "y": 30, "w": 20, "d": 5, "n": 140, "c": [0.2, 0.25, 0.5], "banners": [0.9, 0.9, 0.9]},
                   {"kind": "building", "x": 16, "y": 60, "sx": 8, "sy": 6, "h": 6, "c": [0.86, 0.82, 0.74], "roof": [0.5, 0.3, 0.24]},
                   {"kind": "building", "x": 24, "y": 64, "sx": 6, "sy": 6, "h": 5, "c": [0.82, 0.78, 0.7], "roof": [0.5, 0.3, 0.24]}],
        "props": [{"name": "banner@napoleon", "x": -3.8, "y": 4.6, "s": 1.4}, {"name": "cannonballs", "x": 2.6, "y": 1.2},
                  {"name": "cannon_wreck", "x": -3, "y": 2.4, "rot": 30}, {"name": "oak_autumn", "x": -10, "y": 16, "s": 1.6},
                  {"name": "fence", "x": 6, "y": 6, "rot": 10}],
        "smoke": [{"x": -7, "y": 10, "r": 4, "c": [0.82, 0.82, 0.84]}, {"x": 8, "y": 12, "r": 4, "c": [0.82, 0.82, 0.84]}],
        "hills": [{"x": 20, "y": 64, "r": 30, "h": 4, "c": [0.5, 0.56, 0.38]}, {"x": -60, "y": 130, "r": 70, "h": 22, "c": [0.5, 0.55, 0.62]}],
        "ground": {"c": [0.5, 0.56, 0.34], "c2": [0.38, 0.44, 0.26], "scale": 0.35},
        "sky": {"top": [0.26, 0.42, 0.7], "mid": [0.8, 0.82, 0.86], "mid_at": 0.08, "horizon": [0.98, 0.92, 0.82], "hi": 0.42},
        "suns": [{"az": -150, "el": 24, "energy": 3.4, "color": [1.0, 0.92, 0.8]}, {"az": 40, "el": 30, "energy": 1.0, "color": [0.8, 0.85, 1.0]}],
        "ambient": [0.7, 0.72, 0.8, 0.7],
        "post": {"fog": [0.86, 0.86, 0.88], "fog_d": 0.40, "grade": [1.02, 1.0, 0.98], "vignette": 0.32, "bloom": 0.4},
        "cam": cam(),
    },
    # VIII · The World Wars: over the top through the wire, a biplane low overhead, the sky burning
    "age_8": {
        "units": [U("western_front_trenches/bayonet_assault_troops.glb", 0, 0, -10)]
                 + host(["western_front_trenches/trench_infantry.glb", "western_front_trenches/bayonet_assault_troops.glb",
                         "western_front_trenches/trench_runner.glb"], 5, -4, 4, 1.8, 7, -6, seed=8)
                 + [U("imperial_flying_corps/fighter_pilots.glb", 1.4, 5, -150, "Walk", 4, hero=False, z=2.3, scale=1.2, tx=-8, ty=12)],
        "pieces": [],
        "props": [{"name": "barbed_wire", "x": -1.5, "y": 1.2, "s": 1.2}, {"name": "barbed_wire", "x": 3, "y": 3, "s": 1.2},
                  {"name": "crater", "x": 2.4, "y": 0.4, "s": 1.4}, {"name": "tank_trap", "x": -3.6, "y": 4}, {"name": "sandbags", "x": -4, "y": 1},
                  {"name": "burnt_tree", "x": -7, "y": 12, "s": 1.6}, {"name": "burnt_tree", "x": 8, "y": 16, "s": 1.8},
                  {"name": "ruin_wall", "x": 12, "y": 30, "s": 2.4}, {"name": "ruin_corner", "x": -14, "y": 34, "s": 2.4},
                  {"name": "helmet_modern", "x": 1.2, "y": -0.8}, {"name": "mud", "x": 0, "y": 2, "s": 2}],
        "smoke": [{"x": 7, "y": 18, "r": 4, "c": [0.2, 0.18, 0.18]}, {"x": -9, "y": 26, "r": 5, "c": [0.2, 0.18, 0.18]}],
        "hills": [{"x": 30, "y": 120, "r": 70, "h": 18, "c": [0.36, 0.3, 0.28]}, {"x": -60, "y": 130, "r": 70, "h": 20, "c": [0.34, 0.28, 0.26]}],
        "ground": {"c": [0.36, 0.28, 0.22], "c2": [0.22, 0.17, 0.14], "scale": 0.4},
        "sky": {"top": [0.14, 0.12, 0.14], "mid": [0.6, 0.28, 0.14], "mid_at": 0.07, "horizon": [0.98, 0.55, 0.25], "hi": 0.4},
        "suns": [{"az": 165, "el": 8, "energy": 3.0, "color": [1.0, 0.6, 0.32]}, {"az": -40, "el": 30, "energy": 0.8, "color": [0.7, 0.75, 0.9]}],
        "ambient": [0.5, 0.45, 0.45, 0.6],
        "post": {"fog": [0.75, 0.48, 0.32], "fog_d": 0.41, "embers": 40, "grade": [1.06, 0.96, 0.88], "vignette": 0.42, "bloom": 0.6},
        "cam": cam(az=-4),
    },
    # IX · Cold War and Modern: the Republican Guard advance with armour behind, pylons and a bunker at dusk
    "age_9": {
        "units": [U("iraqi_high_command/republican_guard_infantry.glb", 0, 0, -12)]
                 + host(["iraqi_high_command/republican_guard_infantry.glb", "iraqi_high_command/anti_tank_teams.glb",
                         "iraqi_high_command/heavy_machine_gunners.glb"], 5, -4, 4, 1.8, 7, -8, seed=10)
                 + [U("iraqi_republican_guard/main_battle_tanks.glb", 6, 12, -40, "Walk", 6, hero=False),
                    U("iraqi_republican_guard/main_battle_tanks.glb", -8, 16, 30, "Walk", 12, hero=False)],
        "pieces": [],
        "props": [{"name": "bunker", "x": -10, "y": 24, "s": 2.0}, {"name": "pylon", "x": 14, "y": 40, "s": 2.4},
                  {"name": "pylon", "x": -16, "y": 50, "s": 2.4}, {"name": "sandbags", "x": 3.4, "y": 2},
                  {"name": "barrier", "x": -3.4, "y": 2.4}, {"name": "tank_trap", "x": 5, "y": 6}, {"name": "palm_a", "x": 10, "y": 18, "s": 1.6}],
        "smoke": [{"x": 8, "y": 22, "r": 5, "c": [0.22, 0.2, 0.2]}],
        "hills": [{"x": 30, "y": 120, "r": 70, "h": 16, "c": [0.62, 0.48, 0.36]}, {"x": -60, "y": 130, "r": 70, "h": 18, "c": [0.58, 0.44, 0.36]}],
        "ground": {"c": [0.7, 0.56, 0.4], "c2": [0.56, 0.44, 0.32], "scale": 0.35},
        "sky": {"top": [0.1, 0.12, 0.24], "mid": [0.7, 0.36, 0.3], "mid_at": 0.07, "horizon": [1.0, 0.62, 0.36], "hi": 0.42},
        "suns": [{"az": 165, "el": 8, "energy": 3.0, "color": [1.0, 0.62, 0.36]}, {"az": -40, "el": 30, "energy": 1.0, "color": [0.6, 0.75, 1.0]}],
        "ambient": [0.5, 0.5, 0.62, 0.6],
        "post": {"fog": [0.85, 0.55, 0.4], "fog_d": 0.30, "grade": [1.04, 0.98, 0.96], "vignette": 0.4, "bloom": 0.5},
        "cam": cam(roll=2),
    },
    # X · The Far Future: a titan robot strides out of a neon alien dusk, the machine legions behind, energy walls
    "age_10": {
        "units": [U("galactic_machine_empire/titan_robots.glb", 0, 0, -14)]
                 + host(["galactic_machine_empire/galactic_machine_shock_troops.glb", "galactic_machine_empire/autonomous_legions.glb",
                         "galactic_machine_empire/galactic_machine_riflemen.glb"], 6, -4, 4, 2.0, 7.5, -8, seed=12),
        "pieces": [],
        "props": [{"name": "spire", "x": 12, "y": 40, "s": 4.0}, {"name": "spire", "x": -14, "y": 50, "s": 5.0},
                  {"name": "energy_wall", "x": -6, "y": 14, "s": 1.6, "rot": 10}, {"name": "alien_tree", "x": 8, "y": 12, "s": 1.6},
                  {"name": "alien_tree", "x": -9, "y": 10, "s": 1.4}, {"name": "scifi_crate", "x": 3, "y": 1.6}, {"name": "drone_wreck", "x": -2.6, "y": 1.2}],
        "points": [{"x": -6, "y": 14, "z": 1.5, "energy": 400, "color": [0.2, 0.9, 1.0]}, {"x": 3, "y": 2, "z": 1.0, "energy": 120, "color": [1.0, 0.3, 0.9]}],
        "hills": [{"x": 30, "y": 120, "r": 70, "h": 30, "c": [0.2, 0.18, 0.3]}, {"x": -60, "y": 130, "r": 70, "h": 36, "c": [0.18, 0.16, 0.28]}],
        "ground": {"c": [0.24, 0.22, 0.3], "c2": [0.14, 0.12, 0.2], "scale": 0.4},
        "sky": {"top": [0.04, 0.02, 0.12], "mid": [0.5, 0.1, 0.5], "mid_at": 0.07, "horizon": [0.2, 0.9, 1.0], "hi": 0.42},
        "suns": [{"az": 160, "el": 12, "energy": 2.6, "color": [0.3, 0.9, 1.0], "disc": 7, "disc_c": [0.5, 1.0, 1.0], "disc_e": 8},
                 {"az": -60, "el": 20, "energy": 1.6, "color": [1.0, 0.3, 0.8]}],
        "ambient": [0.4, 0.36, 0.6, 0.6],
        "post": {"fog": [0.4, 0.3, 0.7], "fog_d": 0.30, "grade": [1.0, 0.96, 1.1], "vignette": 0.42, "bloom": 0.9},
        "cam": cam(),
    },
    # shop: Attack: berserkers crash out of a storm into a shield wall, lightning-lit
    "shop_attack": {
        "units": [U("viking_kingsguard/berserkers.glb", 0, 0, -12)]
                 + host(["gallic_confederation/celtic_warriors.glb", "viking_kingsguard/norse_axemen.glb", "orc_warhost/orc_grunts.glb"],
                        6, -4, 4, 1.8, 7, -8, seed=21),
        "pieces": [{"kind": "volley", "x": 0, "y": 10, "z": 6, "w": 10, "d": 5, "h": 2, "n": 30, "dir": [0.3, -1, -0.5]}],
        "props": [{"name": "burnt_tree", "x": -8, "y": 12, "s": 1.6}, {"name": "rock_l", "x": 3.5, "y": 1.5, "s": 1.2},
                  {"name": "shield_down", "x": -2, "y": 0.8}, {"name": "spear_stuck", "x": 2.4, "y": 0.6}, {"name": "dead_b", "x": 9, "y": 16, "s": 1.8}],
        "hills": [{"x": 30, "y": 120, "r": 70, "h": 24, "c": [0.3, 0.26, 0.28]}, {"x": -60, "y": 130, "r": 70, "h": 30, "c": [0.28, 0.24, 0.26]}],
        "ground": {"c": [0.4, 0.3, 0.26], "c2": [0.26, 0.2, 0.18], "scale": 0.4},
        "sky": {"top": [0.08, 0.06, 0.1], "mid": [0.5, 0.14, 0.1], "mid_at": 0.07, "horizon": [0.95, 0.4, 0.2], "hi": 0.42},
        "suns": [{"az": 160, "el": 10, "energy": 3.0, "color": [1.0, 0.5, 0.3]}, {"az": -40, "el": 40, "energy": 1.4, "color": [0.8, 0.85, 1.0]}],
        "ambient": [0.45, 0.4, 0.45, 0.6],
        "post": {"fog": [0.7, 0.3, 0.2], "fog_d": 0.30, "embers": 50, "grade": [1.08, 0.94, 0.9], "vignette": 0.42, "bloom": 0.6},
        "cam": cam(),
    },
    # shop: Recruit (the starting hand's all-comers pack): a muster at sunrise, levies of every kind falling in by the tents
    "shop_recruit": {
        "units": [U("egyptian_new_kingdom/levy_spearman.glb", 0, 0, -12)]
                 + host(["bronze_age_tribe/slingers.glb", "egyptian_new_kingdom/archers.glb", "hittite_empire/hittite_spearmen.glb",
                         "bronze_age_tribe/tribesman.glb"], 7, -4.5, 4.5, 1.8, 8, -8, seed=24, actions=("Walk", "Idle", "Walk")),
        "pieces": [],
        "props": [{"name": "tent@troy", "x": -8, "y": 14, "s": 1.8}, {"name": "tent_round@troy", "x": 9, "y": 17, "s": 1.9},
                  {"name": "banner@troy", "x": -3.6, "y": 4.4, "s": 1.3}, {"name": "spear_stuck", "x": 2.6, "y": 0.8},
                  {"name": "flowers_a", "x": -2.2, "y": 0.6}, {"name": "oak_a", "x": -12, "y": 22, "s": 1.8}, {"name": "oak_b", "x": 13, "y": 26, "s": 2.0}],
        "hills": [{"x": 30, "y": 120, "r": 70, "h": 20, "c": [0.5, 0.52, 0.58]}, {"x": -60, "y": 130, "r": 70, "h": 24, "c": [0.46, 0.48, 0.56]}],
        "ground": {"c": [0.5, 0.52, 0.36], "c2": [0.38, 0.4, 0.28], "scale": 0.35},
        "sky": {"top": [0.14, 0.22, 0.42], "mid": [0.56, 0.66, 0.84], "mid_at": 0.07, "horizon": [1.0, 0.84, 0.66], "hi": 0.42},
        "suns": [{"az": 165, "el": 9, "energy": 3.0, "color": [1.0, 0.86, 0.66], "disc": 7, "disc_c": [1.0, 0.94, 0.8], "disc_e": 8},
                 {"az": -40, "el": 30, "energy": 1.2, "color": [0.72, 0.8, 1.0]}],
        "ambient": [0.6, 0.62, 0.72, 0.6],
        "post": {"fog": [0.86, 0.86, 0.9], "fog_d": 0.30, "grade": [1.0, 1.0, 1.04], "vignette": 0.36, "bloom": 0.6},
        "cam": cam(),
    },
    # shop: Support: drummers and standard bearers rally the line at a war camp, tents and braziers
    "shop_support": {
        "units": [U("achaean_army/war_standard_bearer.glb", 0, 0, -12)]
                 + host(["achaean_army/achaean_swordsmen.glb", "roman_republic/roman_war_drummers.glb", "spartan_army/spartan_war_drummers.glb"],
                        6, -4, 4, 1.8, 7, -8, seed=22, actions=("Idle", "Attack", "Walk")),
        "pieces": [],
        "props": [{"name": "command_tent@troy", "x": -8, "y": 14, "s": 1.8}, {"name": "tent@troy", "x": 8, "y": 16, "s": 1.8},
                  {"name": "tent_round@troy", "x": 14, "y": 26, "s": 2.0}, {"name": "brazier@troy", "x": 3.2, "y": 2.2},
                  {"name": "drum", "x": -2.6, "y": 1.2}, {"name": "banner@troy", "x": -4, "y": 5, "s": 1.4}, {"name": "banner@troy", "x": 4.4, "y": 6.4, "s": 1.4}],
        "points": [{"x": 3.2, "y": 2.2, "z": 1.9, "energy": 160, "flame": True}],
        "hills": [{"x": 30, "y": 120, "r": 70, "h": 20, "c": [0.36, 0.44, 0.4]}, {"x": -60, "y": 130, "r": 70, "h": 24, "c": [0.34, 0.4, 0.42]}],
        "ground": {"c": [0.42, 0.5, 0.32], "c2": [0.32, 0.4, 0.24], "scale": 0.35},
        "sky": {"top": [0.06, 0.12, 0.2], "mid": [0.3, 0.5, 0.45], "mid_at": 0.07, "horizon": [0.9, 0.8, 0.55], "hi": 0.42},
        "suns": [{"az": 160, "el": 10, "energy": 2.6, "color": [1.0, 0.8, 0.5]}, {"az": -40, "el": 30, "energy": 1.0, "color": [0.6, 0.85, 0.8]}],
        "ambient": [0.5, 0.6, 0.6, 0.6],
        "post": {"fog": [0.7, 0.76, 0.6], "fog_d": 0.30, "grade": [1.0, 1.04, 0.98], "vignette": 0.38, "bloom": 0.6, "embers": 20},
        "cam": cam(),
    },
    # shop: Elite: the Companion cavalry charge at dawn, a blue-gold sky, dust behind
    "shop_elite": {
        "units": [U("macedonian_empire/companion_cavalry.glb", 0, 0, -18)]
                 + host(["macedonian_empire/companion_cavalry.glb", "macedonian_empire/companion_scout.glb", "macedonian_empire/phalangites.glb"],
                        5, -4.5, 4.5, 2.2, 8, -10, seed=23),
        "pieces": [{"kind": "field", "x": 0, "y": 30, "w": 20, "d": 5, "n": 140, "c": [0.3, 0.35, 0.55], "banners": [0.9, 0.75, 0.3]}],
        "props": [{"name": "rock_l", "x": 3.5, "y": 1.5, "s": 1.2}, {"name": "cypress", "x": -9, "y": 14, "s": 1.6}, {"name": "cypress", "x": 10, "y": 18, "s": 1.8}],
        "hills": [{"x": 30, "y": 120, "r": 70, "h": 22, "c": [0.46, 0.5, 0.66]}, {"x": -60, "y": 130, "r": 70, "h": 26, "c": [0.42, 0.46, 0.62]}],
        "ground": {"c": [0.62, 0.56, 0.42], "c2": [0.48, 0.42, 0.32], "scale": 0.35},
        "sky": {"top": [0.12, 0.2, 0.5], "mid": [0.5, 0.6, 0.9], "mid_at": 0.07, "horizon": [1.0, 0.86, 0.6], "hi": 0.42},
        "suns": [{"az": 170, "el": 10, "energy": 3.4, "color": [1.0, 0.85, 0.6], "disc": 8, "disc_c": [1.0, 0.92, 0.7], "disc_e": 10},
                 {"az": -40, "el": 30, "energy": 1.2, "color": [0.7, 0.8, 1.0]}],
        "ambient": [0.6, 0.65, 0.8, 0.6],
        "post": {"fog": [0.85, 0.8, 0.75], "fog_d": 0.30, "grade": [1.02, 1.0, 1.04], "vignette": 0.36, "bloom": 0.7},
        "cam": cam(),
    },
    # shop: Mythic: an arcane golem looms under a prism aurora, crystals blazing, mages behind
    "shop_mythic": {
        "units": [U("wizard_conclave/arcane_golem.glb", 0, 0, -14)]
                 + host(["wizard_conclave/battle_mages.glb", "wizard_conclave/rune_wardens.glb", "the_fae_court/thorn_knights.glb"],
                        5, -4, 4, 1.8, 7, -8, seed=24),
        "pieces": [],
        "props": [{"name": "crystal", "x": 4, "y": 4, "s": 2.0}, {"name": "crystal", "x": -4, "y": 5, "s": 1.6},
                  {"name": "crystal_tree", "x": 9, "y": 14, "s": 2.0}, {"name": "crystal_tree", "x": -11, "y": 16, "s": 2.2},
                  {"name": "spire", "x": 0, "y": 50, "s": 5.0}],
        "points": [{"x": 4, "y": 4, "z": 1.4, "energy": 300, "color": [1.0, 0.4, 1.0]}, {"x": -4, "y": 5, "z": 1.2, "energy": 240, "color": [0.4, 1.0, 0.9]}],
        "hills": [{"x": 30, "y": 120, "r": 70, "h": 30, "c": [0.22, 0.16, 0.34]}, {"x": -60, "y": 130, "r": 70, "h": 36, "c": [0.2, 0.14, 0.3]}],
        "ground": {"c": [0.26, 0.2, 0.34], "c2": [0.16, 0.12, 0.22], "scale": 0.4},
        "sky": {"top": [0.06, 0.02, 0.16], "mid": [0.6, 0.2, 0.7], "mid_at": 0.08, "horizon": [0.4, 0.9, 1.0], "hi": 0.42},
        "suns": [{"az": 160, "el": 14, "energy": 2.6, "color": [1.0, 0.5, 1.0]}, {"az": -50, "el": 25, "energy": 1.4, "color": [0.4, 1.0, 0.9]}],
        "ambient": [0.45, 0.36, 0.7, 0.6],
        "post": {"fog": [0.55, 0.35, 0.8], "fog_d": 0.30, "grade": [1.04, 0.96, 1.1], "vignette": 0.4, "bloom": 1.0},
        "cam": cam(),
    },
    # the Legend: King Arthur steps out of a golden dawn, his knights behind him, Camelot on the hill
    "legend": {
        "units": [U("camelot/king_arthur.glb", 0, 0, -10)]
                 + host(["camelot/legendary_knights.glb", "camelot/camelot_men_at_arms.glb", "round_table_champions/champion_knights.glb"],
                        5, -4.5, 4.5, 2.0, 7.5, -8, seed=17),
        "pieces": [{"kind": "city", "x": 6, "y": 70, "z": 10, "s": 1.0, "w": 40, "towers": 5, "c": [0.92, 0.88, 0.8], "houses": 16, "roof": [0.3, 0.36, 0.6]}],
        "props": [{"name": "banner@camelot", "x": -3.6, "y": 4.6, "s": 1.4}, {"name": "banner@camelot", "x": 4, "y": 6, "s": 1.4},
                  {"name": "oak_a", "x": -9, "y": 14, "s": 1.6}, {"name": "oak_b", "x": 10, "y": 18, "s": 1.8},
                  {"name": "flowers_a", "x": 1.6, "y": 1.0}, {"name": "flowers_b", "x": -2, "y": 1.4}, {"name": "sword_stuck", "x": 2.4, "y": 0.4}],
        "hills": [{"x": 6, "y": 74, "r": 40, "h": 10, "c": [0.46, 0.58, 0.36]}, {"x": -60, "y": 130, "r": 70, "h": 24, "c": [0.6, 0.62, 0.7]}],
        "ground": {"c": [0.5, 0.62, 0.32], "c2": [0.38, 0.5, 0.26], "scale": 0.35},
        "sky": {"top": [0.32, 0.42, 0.7], "mid": [1.0, 0.8, 0.5], "mid_at": 0.07, "horizon": [1.0, 0.93, 0.7], "hi": 0.42},
        "suns": [{"az": 175, "el": 14, "energy": 4.0, "color": [1.0, 0.85, 0.55], "disc": 10, "disc_c": [1.0, 0.92, 0.7], "disc_e": 14},
                 {"az": -30, "el": 35, "energy": 1.2, "color": [1.0, 0.95, 0.85]}],
        "ambient": [0.8, 0.75, 0.65, 0.7],
        "post": {"fog": [1.0, 0.88, 0.6], "fog_d": 0.32, "grade": [1.08, 1.02, 0.86], "vignette": 0.3, "bloom": 1.0},
        "cam": cam(az=-4, el=3, fit=0.48),
    },
    # every boss pack: the burning skyline under a red sky (no troops: the boss's own cut-out stands in front)
    "boss": {
        "units": [U("trojan_army/hector.glb", 0, 0, -14, ghost=True)],
        "pieces": [{"kind": "city", "x": 0, "y": 60, "s": 1.0, "w": 60, "towers": 8, "c": [0.07, 0.04, 0.04], "houses": 30, "roof": [0.05, 0.03, 0.03]},
                   {"kind": "flames", "x0": -44, "x1": 44, "y": 84, "n": 34, "h": 26, "r": 4.0, "emit": 1.05, "energy": 9000},
                   {"kind": "flames", "x0": -30, "x1": 30, "y": 66, "n": 14, "h": 12, "r": 2.2, "emit": 0.95, "energy": 0}],
        "props": [{"name": "spear_stuck", "x": 2.4, "y": 1.6}, {"name": "shield_down", "x": -2.2, "y": 1.4},
                  {"name": "skull", "x": 1.4, "y": 0.6}, {"name": "burnt_tree", "x": -8, "y": 12, "s": 1.8}, {"name": "burnt_tree", "x": 9, "y": 16, "s": 2.0},
                  {"name": "fire_big", "x": -6, "y": 10, "s": 1.0}, {"name": "fire_big", "x": 7, "y": 14, "s": 1.0}],
        "points": [{"x": -6, "y": 10, "z": 1.2, "energy": 500, "color": [1.0, 0.4, 0.1], "size": 0.8},
                   {"x": 7, "y": 14, "z": 1.2, "energy": 500, "color": [1.0, 0.4, 0.1], "size": 0.8}],
        "hills": [{"x": 0, "y": 68, "r": 46, "h": 4, "c": [0.2, 0.12, 0.1]}],
        "ground": {"c": [0.26, 0.16, 0.13], "c2": [0.14, 0.08, 0.07], "scale": 0.4},
        "sky": {"top": [0.08, 0.01, 0.02], "mid": [0.62, 0.08, 0.04], "mid_at": 0.1, "horizon": [1.0, 0.42, 0.12], "hi": 0.45},
        "suns": [{"az": 170, "el": 10, "energy": 2.0, "color": [1.0, 0.3, 0.12]}, {"az": -30, "el": 35, "energy": 0.4, "color": [0.6, 0.6, 0.9]}],
        "ambient": [0.4, 0.22, 0.22, 0.5],
        "smoke": [{"x": -14, "y": 70, "r": 10, "c": [0.16, 0.07, 0.06]}, {"x": 12, "y": 72, "r": 10, "c": [0.16, 0.07, 0.06]},
                  {"x": 0, "y": 76, "r": 8, "c": [0.16, 0.07, 0.06]}],
        "post": {"fog": [0.5, 0.12, 0.06], "fog_d": 0.06, "embers": 45, "grade": [1.06, 0.98, 0.94], "vignette": 0.4, "bloom": 0.9},
        "cam": cam(az=2, el=-6, lens=20, fit=0.62, target_z=0.45, shift_y=0.06, roll=-1, fstop=2.0),
    },
}

AGES = ["age_%d" % i for i in range(1, 11)]
SHOP = ["shop_attack", "shop_recruit", "shop_support", "shop_elite", "shop_mythic", "legend"]


def job(sid, out, w, h, samples=28, plate=False):
    """The render job for a scene (plate: the same shot with every unit hidden, for army packs; "lead": only the lead
    hidden, for the back of a fixed pack)."""
    r = S[sid]
    j = {k: r[k] for k in ["units", "pieces", "props", "hills", "ground", "sky", "suns", "ambient", "smoke"] if k in r}
    j["points"] = r.get("points", [])
    j["cam"] = dict(r["cam"])
    j["w"], j["h"], j["samples"] = w, h, samples
    j["out"] = out
    if plate == "lead":   # the scene without its lead troop (the back under a fixed pack's hero layer)
        j["units"] = [dict(r["units"][0], ghost=True)] + r["units"][1:]
        j["cut"] = False
    elif plate:           # the scene with no troops at all (an army pack's battlefield)
        j["units"] = [dict(u, ghost=True) for u in r["units"]]
        j["cut"] = False
    return j


def post_recipe(sid):
    return S[sid].get("post", {})
