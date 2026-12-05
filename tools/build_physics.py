#!/usr/bin/env python3
"""Physics & elemental attacks (design v2 §18): writes data/deck/physics.json.

Usage: python3 tools/build_physics.py

Who gets what is data, never code: every soldier's effects come from its body type ("bodies": the same body types the
battle already uses for speed and size, data/deck/run.json battle.speed), overridden by its archetype ("arch"), then
by a "phys" field on the unit's own data if it has one. Both sides read the same tables, so the enemy's chariots,
siege and dragons do to you exactly what yours do to them. Abilities (data/deck/abilities.json) that burn, freeze,
poison or smoke get their effect from "abilities". The rest are the balance knobs (§18.3).
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "deck", "physics.json")

# shot: how its missiles fly. "lob" (a high arc, scatter, hits any team where it lands), "siege" (a lob whose boulder
# rolls on), "cannon" (a low arc whose ball ploughs on), "" (straight, the default: arrows, bullets, bolts).
# blast: knockdown impulse of its shot's burst (0 = none). trample: how hard it bowls infantry aside when it charges.
# ignite: the chance its blow or shot sets a man alight; patch: the chance its shot sets the ground alight.
# slow: frost (the chance its blow slows); cloud: poison cloud on landing.
BODIES = {
    "siege": {"shot": "siege", "blast": 1.0},
    "cannon": {"shot": "cannon", "blast": 0.6},
    "tank": {"shot": "lob", "blast": 1.0, "patch": 0.15, "trample": 0.8},
    "wagon": {"trample": 0.3},
    "mounted": {"trample": 0.3},
    "chariot": {"trample": 0.9},
    "elephant": {"trample": 1.4},
    "mammoth": {"trample": 1.5},
    "rhino": {"trample": 1.2},
    "trike": {"trample": 1.2},
    "ankylo": {"trample": 1.0},
    "stego": {"trample": 1.0},
    "trex": {"trample": 1.3},
    "sauropod": {"trample": 1.6},
    "giant": {"trample": 1.2},
    "titan": {"trample": 1.6},
    "golem": {"trample": 1.2},
    "mech": {"trample": 1.2},
    "dragon": {"ignite": 0.35, "patch": 0.25, "trample": 1.0},
}
ARCH = {
    "mage": {"ignite": 0.12},
    "laser": {"ignite": 0.02},
    "plasma": {"ignite": 0.03},
    "shaman": {"slow": 0.15},
    "oracle": {"slow": 0.1},
    "cyclops": {"trample": 1.2},
    "heavy_cav": {"trample": 0.8},
    "knight": {"trample": 0.7},
}
ABILITIES = {
    "fire_breath": {"ignite": 0.6, "patch": 1.0},
    "greek_fire": {"ignite": 0.5, "patch": 1.0},
    "fire_arrows": {"ignite": 0.25, "patch": 0.25},
    "fire_arrow_storm": {"ignite": 0.25, "patch": 0.3},
    "fire_brand": {"ignite": 0.2},
    "fire_on_the_nile": {"ignite": 0.4, "patch": 0.6},
    "fireships": {"ignite": 0.4, "patch": 0.5},
    "fireship": {"ignite": 0.4, "patch": 0.5},
    "smoke_screen": {"smoke": 1.0},
    "gas": {"cloud": 1.0},
    "frost_nova": {"slow": 1.0},
    "blizzard": {"slow": 1.0},
}
KNOBS = {
    "ballistic": {"apex_k": 0.35, "apex_cannon": 0.12, "scatter_k": 0.06, "long_k": 1.6, "min_scatter": 6.0,
                  "ff_hold_r": 28.0},
    "plough": {"r": 9.0, "loss": 0.22, "skip_loss": 0.15, "min": 0.15, "len": 140.0, "speed": 260.0},
    "roll": {"r": 12.0, "loss": 0.3, "len": 70.0, "speed": 90.0},
    "knock": {"blast_kb": 220.0, "friction": 6.0, "down_t": 0.8, "getup_t": 0.7, "min_kb": 40.0, "max_fly": 60.0,
              "cap": 64, "trample_kb": 120.0, "trample_dmg": 0.5, "trample_max": 3,
              "trample_cd": 4.0, "grace_t": 2.5},
    "mass": {"soldier": 1.0, "caveman": 1.0, "robot": 1.6, "mounted": 2.0, "chariot": 3.0, "elephant": 6.0, "mammoth": 6.0,
             "rhino": 4.0, "bear": 2.5, "giant": 6.0, "titan": 8.0, "golem": 6.0, "mech": 6.0, "tank": 10.0, "dragon": 6.0,
             "trex": 5.0, "sauropod": 8.0, "stego": 4.0, "trike": 4.0, "ankylo": 5.0, "armour": 4.0, "siege": 3.0,
             "cannon": 3.0, "wagon": 3.0, "default": 1.0},
    "fire": {"burn_dps": 0.05, "burn_t": 4.0, "panic_t": 1.2, "spread_r": 14.0, "spread_p": 0.08, "patch_dps": 0.08,
             "ground_p": 0.5,
             "patch_t": 6.0, "patch_r": 26.0, "step_t": 0.5, "patch_cap": 24, "patch_merge": 18.0,
             "wet_k": {"rain": 0.5, "snow": 0.6, "storm": 0.4, "blizzard": 0.5}},
    "frost": {"slow_k": 0.55, "slow_t": 2.5},
    "poison": {"dps": 0.04, "cloud_t": 6.0, "cloud_r": 30.0},
    "smoke": {"t": 8.0, "r": 40.0, "miss": 0.6},
    # friends under a falling shell or a burst take this much of it (they see it coming and go flat): it still costs a
    # careless gunner, but stays a share of the fight (about a tenth of what the shells deal, waves 62/72) and not most
    "friendly_fire": {"k": 0.4},
    "pace": {"move": 0.75, "charge": 0.8, "shot": 0.6, "arrow": 0.8},
    "fx": {"far": 45.0, "burn_drawn": 40, "trails": 48},
    # projectiles: drawn in full up to "drawn" at once (the rest, and the far ones, as a plain streak); stuck arrows and
    # javelins at most "stuck" (both halved on phones); "far_k": below this size on screen a shot is a streak
    "shots_fx": {"drawn": 500, "stuck": 96, "far_k": 0.55, "bounce_len": 26.0, "bounce_k": 0.35, "fuse_roll": 30.0,
                 "wobble_hz": 9.0},
}


# ---------------------------------------------------------------- projectiles: what each shot looks like, and does
# Every ranged or thrown attack, on both sides, flies a projectile that looks like its weapon. A look is drawn from
# "parts" in the shot's own frame (x along its flight, forward +; y across; overlay px at normal size):
#   ["q", x0, x1, w, col]  a bar from x0 to x1, w wide (shafts, tracers, beams)
#   ["t", x0, x1, w, col]  a head: base w wide at x0, tip at x1
#   ["f", x0, x1, w, col]  fletching: two vanes from x0 back to x1, w apart
#   ["d", x, r, col]       a round blob (balls, bolts of energy)
#   ["p", x, r, col, seed] a faceted lump (stones, rocks, pots): an irregular low-poly polygon, each facet lit on its own
# and how it behaves (the physics comes before the polish):
#   arc: how high it flies (x its range); stick: seconds it stays stuck in the ground or a shield where it lands;
#   bounce: a stone skips on and may hit one more man; mode "direct": flies flat whatever shoots it (a beam, a rocket);
#   mode "lob" + blast: a lobbed shell that bursts and knocks men
#   down; fuse: a grenade rolls a moment, then bursts; wobble: a rocket's weave; shatter: a fire pot breaks into
#   burning ground; trail: [length, colour] a streak behind it (exhaust, embers, a beam's tail); spin: tumbles;
#   imp: what its hit throws up (spark on armour, dust, scorch, splash, flash); imp_p: how often (lag first).
# and how it feels ("fx": drawn only, never part of the battle; FxLayer reads it, its graphics preset thins it):
#   hit: its impact (by family: "arrow", "bolt", "heavy", "pebble", "bullet", "plough", "crater", "clay", "shell",
#        "shrapnel", "blast", "fire", "scorch", "beam", "plasma", "rail", "zap", "magic", "psi", "goo", "frost",
#        "splash"; landing in water anything solid splashes instead); trail: [kind, motes a second] (smoke, ember,
#   spark, frost, goo, drip, fuse, dust: on the ground only); muzzle: [kind, size] at the shot (smoke, flash, blast);
#   flex: an arrow's shaft flexing off the string, and quivering where it sticks; heavy: a javelin's weight (noses up,
#   plunges, sways); glance: how often it glances off a man and tumbles away; beam: a beam's length (it draws out from
#   the muzzle to this); flicker: a fireball's or a bolt of energy's pulse; squash: a blob stretched by its speed;
#   orbit: motes circling a spell; jag: lightning re-forking every frame; hop: a skipping stone's or a bouncing ball's
#   hop (px); spin: how fast it tumbles (rad/s).
WOOD = [0.55, 0.38, 0.2, 1.0]
DARK_WOOD = [0.36, 0.25, 0.14, 1.0]
IRON = [0.5, 0.52, 0.56, 1.0]
STEEL = [0.7, 0.72, 0.76, 1.0]
FEATHER = [0.9, 0.86, 0.78, 1.0]
STONE = [0.55, 0.52, 0.48, 1.0]
SHOTS = {
    # a long shaft, a nock, a broadhead and two vanes: it flexes off the string and quivers where it sticks
    "arrow": {"parts": [["q", -8, 0, 0.6, WOOD], ["q", -8.7, -8, 0.9, DARK_WOOD], ["t", 0, 2.4, 1.8, IRON],
                        ["f", -7.6, -5.0, 1.7, FEATHER]],
              "arc": 0.12, "stick": 2.5, "imp": "dust", "imp_p": 0.12,
              "fx": {"hit": "arrow", "flex": 1.0, "glance": 0.15}},
    "fire_arrow": {"parts": [["q", -8, 0, 0.6, WOOD], ["f", -7.6, -5.0, 1.7, FEATHER], ["d", 0.5, 1.7, [1.0, 0.5, 0.12, 0.85]],
                             ["d", 0.6, 0.8, [1.0, 0.95, 0.6, 1.0]]],
                   "arc": 0.12, "stick": 1.5, "trail": [5, [1.0, 0.45, 0.1, 0.4]], "imp": "scorch", "imp_p": 0.2,
                   "ignite": 0.15, "fx": {"hit": "scorch", "flex": 0.8, "trail": ["ember", 26], "flicker": 0.12}},
    # short, thick and flat: a quarrel with a heavy head and a pale speed streak behind
    "bolt": {"parts": [["q", -5, 0, 1.1, DARK_WOOD], ["t", 0, 1.8, 2.3, STEEL], ["f", -5, -3.6, 1.3, [0.6, 0.6, 0.6, 1.0]]],
             "arc": 0.03, "stick": 2.5, "trail": [9, [1.0, 1.0, 0.95, 0.14]], "imp": "spark", "imp_p": 0.15,
             "fx": {"hit": "bolt", "glance": 0.1}},
    # heavy: they nose up, sway and plunge, and glance off shields end over end
    "javelin": {"parts": [["q", -12, 0, 0.9, WOOD], ["q", -6.5, -5.3, 1.3, DARK_WOOD], ["t", 0, 3.2, 1.6, IRON]],
                "arc": 0.18, "stick": 3.0, "imp": "dust", "imp_p": 0.2, "fx": {"hit": "heavy", "heavy": 1.0, "glance": 0.3}},
    "pilum": {"parts": [["q", -12, -4, 1.1, WOOD], ["q", -4.6, -3.8, 1.7, IRON], ["q", -4, 0, 0.5, IRON], ["t", 0, 1.4, 1.2, STEEL]],
              "arc": 0.18, "stick": 3.0, "imp": "spark", "imp_p": 0.25, "fx": {"hit": "heavy", "heavy": 1.3, "glance": 0.35}},
    "spear": {"parts": [["q", -12, 0, 1.0, [0.5, 0.36, 0.2, 1.0]], ["t", 0, 3.0, 1.8, STONE]], "arc": 0.17, "stick": 3.0,
              "imp": "dust", "imp_p": 0.2, "fx": {"hit": "heavy", "heavy": 0.9, "glance": 0.2}},
    # a pebble with a faint blur: it skips on in low hops
    "sling": {"parts": [["p", 0, 1.3, STONE, 1]], "trail": [4, [0.8, 0.78, 0.7, 0.18]], "spin": True,
              "arc": 0.1, "bounce": True, "imp": "dust", "imp_p": 0.2, "fx": {"hit": "pebble", "hop": 5.0, "spin": 18.0}},
    # the Stone Age's shot: a fist-sized rock hurled overarm, tumbling on a high arc
    "rock": {"parts": [["p", 0, 2.0, [0.52, 0.49, 0.44, 1.0], 2]], "arc": 0.16, "spin": True, "imp": "dust", "imp_p": 0.3,
             "fx": {"hit": "pebble", "spin": 11.0}},
    # a shaman's burning brand: a stick with a ragged flame at one end, turning end over end
    "brand": {"parts": [["q", -3.2, 1.6, 0.7, DARK_WOOD], ["t", 1.2, 3.6, 1.9, [0.95, 0.42, 0.1, 1.0]],
                        ["t", 1.4, 2.9, 1.0, [1.0, 0.8, 0.35, 1.0]]],
              "arc": 0.15, "spin": True, "imp": "scorch", "imp_p": 0.3, "ignite": 0.08,
              "fx": {"hit": "scorch", "spin": 9.0, "trail": ["ember", 14]}},
    "axe": {"parts": [["q", -2.6, 2.0, 0.8, WOOD], ["t", 1.2, 3.6, 2.6, IRON]], "arc": 0.1, "stick": 2.0, "spin": True,
            "imp": "spark", "imp_p": 0.25, "fx": {"hit": "heavy", "spin": 16.0, "glance": 0.25}},
    "dart": {"parts": [["q", -3.5, 0, 0.5, [0.45, 0.4, 0.3, 1.0]], ["t", 0, 1.0, 0.8, [0.3, 0.3, 0.3, 1.0]]], "arc": 0.06,
             "stick": 1.5, "imp": "dust", "imp_p": 0.1, "fx": {"hit": "arrow", "flex": 0.4}},
    # the ball is all but invisible; the shot is the smoke at the muzzle and the kick where it lands
    "musket": {"parts": [["d", 0, 0.55, [0.22, 0.22, 0.24, 1.0]], ["q", -4, 0, 0.35, [1.0, 1.0, 0.9, 0.16]]], "imp": "spark",
               "imp_p": 0.25, "fx": {"hit": "bullet", "muzzle": ["smoke", 1.0]}},
    "rifle": {"parts": [["q", -5, 0, 0.4, [1.0, 0.95, 0.7, 0.3]]], "imp": "spark", "imp_p": 0.2,
              "fx": {"hit": "bullet", "muzzle": ["smoke", 0.55]}},
    "mg": {"parts": [["q", -8, 0, 0.6, [1.0, 0.75, 0.35, 0.8]]], "imp": "spark", "imp_p": 0.12,
           "fx": {"hit": "bullet", "muzzle": ["flash", 0.6]}},
    # a cannonball: a great cloud at the gun, then it bounces and ploughs a furrow
    "cannonball": {"parts": [["d", 0, 2.4, [0.14, 0.14, 0.15, 1.0]], ["d", -0.7, 0.8, [0.5, 0.5, 0.52, 1.0]]],
                   "imp": "dust", "imp_p": 1.0, "fx": {"hit": "plough", "muzzle": ["smoke", 2.4], "hop": 7.0}},
    "shell": {"parts": [["q", -3, 1, 2.0, [0.35, 0.37, 0.3, 1.0]], ["t", 1, 2.6, 2.0, [0.6, 0.5, 0.25, 1.0]]],
              "trail": [5, [0.8, 0.8, 0.8, 0.25]], "imp": "dust", "imp_p": 1.0,
              "fx": {"hit": "shell", "muzzle": ["smoke", 1.8]}},
    "mortar": {"parts": [["d", 0, 1.9, [0.2, 0.22, 0.2, 1.0]], ["q", -3, -1, 1.2, [0.3, 0.3, 0.28, 1.0]]], "mode": "lob",
               "blast": 0.8, "imp": "dust", "imp_p": 1.0, "fx": {"hit": "shell", "muzzle": ["smoke", 1.4]}},
    # it arcs, rolls with its fuse fizzing, then a flash and a ring of shrapnel
    "grenade": {"parts": [["d", 0, 1.3, [0.32, 0.38, 0.22, 1.0]], ["q", 0.6, 1.6, 0.6, [0.6, 0.6, 0.6, 1.0]]], "mode": "lob",
                "blast": 0.6, "fuse": 0.7, "spin": True, "imp": "dust", "imp_p": 1.0,
                "fx": {"hit": "shrapnel", "spin": 10.0, "trail": ["fuse", 16]}},
    # fins and a flame: it weaves on a trail of smoke
    "rocket": {"parts": [["q", -5, 0, 1.3, [0.55, 0.58, 0.55, 1.0]], ["f", -5, -3, 2.8, [0.3, 0.32, 0.3, 1.0]],
                         ["t", 0, 2.0, 1.3, [0.75, 0.2, 0.15, 1.0]]],
               "trail": [6, [1.0, 0.65, 0.2, 0.8]], "wobble": 0.9, "blast": 0.5, "mode": "direct", "imp": "scorch", "imp_p": 1.0,
               "fx": {"hit": "blast", "trail": ["smoke", 46], "muzzle": ["blast", 1.0]}},
    "missile": {"parts": [["q", -7, 0, 1.8, [0.85, 0.87, 0.88, 1.0]], ["f", -7, -5, 3.0, [0.4, 0.42, 0.45, 1.0]],
                          ["t", 0, 2.6, 1.8, [0.3, 0.32, 0.35, 1.0]]],
                "trail": [7, [1.0, 0.8, 0.45, 0.8]], "wobble": 0.25, "blast": 0.8, "mode": "direct", "imp": "scorch", "imp_p": 1.0,
                "fx": {"hit": "blast", "trail": ["smoke", 38], "muzzle": ["blast", 1.2]}},
    "fire_pot": {"parts": [["p", 0, 2.0, [0.6, 0.38, 0.22, 1.0], 3], ["t", 1.2, 2.8, 1.0, [1.0, 0.6, 0.15, 1.0]]], "mode": "lob",
                 "shatter": True, "spin": True, "trail": [5, [1.0, 0.5, 0.1, 0.4]], "imp": "scorch", "imp_p": 1.0,
                 "fx": {"hit": "fire", "spin": 6.0, "trail": ["ember", 18]}},
    # siege stones tumble slowly and land in a burst of dust and clods
    "boulder": {"parts": [["p", 0, 3.4, [0.48, 0.45, 0.4, 1.0], 4]], "spin": True,
                "imp": "dust", "imp_p": 1.0, "fx": {"hit": "crater", "spin": 4.0, "trail": ["dust", 12]}},
    "stone": {"parts": [["p", 0, 4.4, [0.5, 0.47, 0.42, 1.0], 5]], "spin": True,
              "imp": "dust", "imp_p": 1.0, "fx": {"hit": "crater", "spin": 3.0, "trail": ["dust", 12]}},
    "siege_bolt": {"parts": [["q", -12, 0, 1.4, WOOD], ["t", 0, 3.0, 2.6, IRON], ["f", -12, -9, 2.2, FEATHER]],
                   "arc": 0.04, "stick": 3.0, "imp": "spark", "imp_p": 1.0, "fx": {"hit": "heavy", "glance": 0.2}},
    # energy: a beam drawn out from the muzzle, a bolt pulsing, a slug's long streak; each leaves a scorch
    "laser": {"parts": [["q", -12, 0, 2.6, "$a"], ["q", -12, 0, 0.9, "$l"]], "mode": "direct", "imp": "scorch", "imp_p": 0.2,
              "fx": {"hit": "beam", "beam": 46.0, "muzzle": ["flash", 0.8]}},
    "plasma": {"parts": [["q", -6, 0, 1.6, "$a"], ["d", 0, 3.0, "$a"], ["d", 0, 1.4, "$l"]], "mode": "direct", "imp": "scorch",
               "imp_p": 0.3, "fx": {"hit": "plasma", "flicker": 0.18, "trail": ["spark", 16], "muzzle": ["flash", 1.0]}},
    "rail": {"parts": [["q", -26, 0, 2.2, "$a"], ["q", -26, 0, 0.7, "$l"]], "mode": "direct", "imp": "spark", "imp_p": 0.4,
             "fx": {"hit": "rail", "beam": 90.0, "muzzle": ["flash", 1.2]}},
    # magic and myth: each its own shape and burst
    "psi": {"parts": [["d", 0, 3.0, "$a"], ["d", 0, 1.6, "$l"]], "trail": [8, "$a"], "imp": "flash", "imp_p": 0.4,
            "fx": {"hit": "psi", "flicker": 0.3, "trail": ["spark", 12]}},
    "spell": {"parts": [["d", 0, 2.2, "$a"], ["d", 0, 1.0, "$l"]], "trail": [7, "$a"], "imp": "flash", "imp_p": 0.3,
              "fx": {"hit": "magic", "orbit": 2, "trail": ["spark", 20]}},
    "fireball": {"parts": [["d", 0, 3.4, [1.0, 0.45, 0.1, 0.7]], ["d", 0.4, 2.0, [1.0, 0.85, 0.3, 1.0]]],
                 "trail": [12, [1.0, 0.4, 0.1, 0.5]], "shatter": True, "imp": "scorch", "imp_p": 1.0,
                 "fx": {"hit": "fire", "flicker": 0.2, "trail": ["ember", 40]}},
    "spit": {"parts": [["d", 0, 2.0, [0.6, 0.9, 0.3, 0.85]], ["d", 0.4, 0.9, [0.85, 1.0, 0.6, 1.0]]], "arc": 0.08,
             "imp": "splash", "imp_p": 0.4, "fx": {"hit": "goo", "squash": 0.6, "trail": ["goo", 14]}},
    "ice": {"parts": [["t", -3, 2.5, 2.2, [0.7, 0.9, 1.0, 0.9]], ["q", -3, 0, 0.6, [1.0, 1.0, 1.0, 0.9]]],
            "trail": [6, [0.7, 0.9, 1.0, 0.35]], "imp": "flash", "imp_p": 0.3, "fx": {"hit": "frost", "trail": ["frost", 20]}},
    "lightning": {"parts": [["q", -10, -5, 0.8, [0.75, 0.85, 1.0, 0.8]], ["q", -5, 0, 0.8, [0.9, 0.95, 1.0, 1.0]],
                            ["d", 0, 1.8, [0.6, 0.75, 1.0, 0.6]]], "mode": "direct", "wobble": 1.2, "imp": "flash",
                  "imp_p": 0.6, "fx": {"hit": "zap", "jag": 1, "muzzle": ["flash", 0.8]}},
    "water": {"parts": [["d", 0, 2.6, [0.35, 0.6, 0.95, 0.8]], ["d", 0.5, 1.2, [0.8, 0.92, 1.0, 1.0]]],
              "trail": [7, [0.4, 0.65, 1.0, 0.35]], "arc": 0.1, "imp": "splash", "imp_p": 0.6,
              "fx": {"hit": "splash", "squash": 0.3, "trail": ["drip", 18]}},
    "clay": {"parts": [["p", 0, 3.6, [0.62, 0.42, 0.28, 1.0], 6]], "spin": True,
             "imp": "dust", "imp_p": 1.0, "fx": {"hit": "clay", "spin": 5.0}},
}
# energy colours: by the player's age (the modern ages red, the Far Future cyan) and by each enemy army's own colour
AGE_BEAM = {8: [1.0, 0.3, 0.2], 9: [1.0, 0.25, 0.25], 10: [0.3, 0.95, 1.0]}
# a shot fired by something with no look of its own (the General, monsters, a boss's patterns): by its kind
KIND_DEFAULT = {"arrow": "arrow", "bullet": "musket", "bolt": "spell", "spit": "spit", "fire": "fireball", "axe": "axe",
                "pilum": "pilum", "bomb": "boulder"}

# words in a unit's name and look (then, failing those, its attack text) -> its shot. A word matches from its start
# ("archer" finds "archers"); one ending in "$" matches only whole ("ice$" is not "device"). First match wins: the
# specific before the general.
WORDS = [
    (("greek fire", "siphon", "naphtha", "fire pot", "firepot"), "fire_pot"),
    (("fire arrow", "flaming arrow", "rocket arrow"), "fire_arrow"),
    (("fireball", "fire mage", "flame", "phoenix", "ember"), "fireball"),
    (("frost", "ice$"), "ice"),
    (("grenad",), "grenade"),
    (("mortar",), "mortar"),
    (("missile",), "missile"),
    (("rocket", "bazooka", "rpg$", "salvo", "launcher"), "rocket"),
    (("rail$", "railgun", "rails$"), "rail"),
    (("plasma",), "plasma"),
    (("laser", "beam", "blaster", "drone"), "laser"),
    (("psionic", "psi$"), "psi"),
    (("trebuchet",), "stone"),
    (("catapult", "onager", "mangonel"), "boulder"),
    (("scorpion", "ballista", "bolt-thrower", "bolt thrower"), "siege_bolt"),
    (("machine gun", "gatling", "sten$", "bren$", "crank fire"), "mg"),
    (("musket", "arquebus", "matchlock", "flintlock", "wheellock", "pistol", "handgonne"), "musket"),
    (("rifle", "carbine", "sniper", "marksman"), "rifle"),
    (("howitzer", "field gun", "artillery", "anti-tank"), "shell"),
    (("cannon", "bombard", "twelve-pounder", "round shot", "galloper"), "cannonball"),
    (("javelin",), "javelin"),
    (("pilum", "pila$"), "pilum"),
    (("crossbow", "arbalest"), "bolt"),
    (("sling",), "sling"),
    (("throwing axe", "francisca", "tomahawk"), "axe"),
    (("blowgun", "blowpipe", "dart$", "darts$"), "dart"),
    (("bow$", "bows$", "longbow", "archer", "arrow"), "arrow"),
    (("wand", "staff", "mage$", "mages$", "wizard", "sorcer", "spell"), "spell"),
    # (monsters: after the weapons, so a "Water-cooled machine gun" stays a machine gun)
    (("lightning", "thunder", "harrier"), "lightning"),
    (("leviathan", "kraken"), "water"),
    (("toad", "venom", "acid", "bile"), "spit"),
    (("clay$", "golem"), "clay"),
    (("hexer", "hex$", "curse", "witch", "warlock"), "spell"),
]
_RX = [(re.compile("|".join(r"\b" + re.escape(w.rstrip("$")) + (r"\b" if w.endswith("$") else "") for w in ws)), sh)
       for ws, sh in WORDS]


def _words(text):
    t = text.lower()
    for rx, shot in _RX:
        if rx.search(t):
            return shot
    return None


# a ranged unit's shot when its words say nothing: by its body, its archetype, then its age
ARCH_SHOT = {"slinger": "sling", "archer": "arrow", "horse_archer": "arrow", "crossbow": "bolt", "hunter": "spear",
             "shaman": "spell", "oracle": "spell", "mage": "spell", "laser": "laser", "drone": "laser", "valkyrie": "javelin",
             "siege": "boulder", "cannon": "cannonball", "gunner": "musket"}
AGE_SHOT = {1: "sling", 2: "arrow", 3: "arrow", 4: "arrow", 5: "arrow", 6: "musket", 7: "musket", 8: "rifle", 9: "rifle",
            10: "plasma"}
BODY_SHOT = {"siege": {1: "boulder", 2: "siege_bolt", 3: "boulder", 4: "boulder", 5: "stone", 6: "cannonball", 7: "cannonball",
                       8: "shell", 9: "rocket", 10: "rail"},
             "cannon": "cannonball", "dragon": "fireball", "drone": "laser",
             "tank": {5: "cannonball", 8: "shell", 9: "shell", 10: "plasma"}}
SPELL_COL = {"shaman": [0.55, 1.0, 0.45], "oracle": [1.0, 0.85, 0.4]}
ENERGY = ("laser", "plasma", "rail", "psi", "spell")
# magic belongs to the age of myth (and its dragons and monsters): anyone else who would cast it throws what his own age
# throws instead (a Stone Age shaman a burning brand, a Far Future priest a plasma bolt)
MAGIC = ("spell", "fireball", "ice", "lightning", "water", "spit")


def era_fit(sh, age, arch=""):
    if sh not in MAGIC:
        return sh
    if age <= 3:
        return "brand" if arch in ("shaman", "oracle", "mage") or sh == "fireball" else "rock"
    if age >= 10:
        return "plasma"
    return AGE_SHOT.get(age, "arrow")


def pick_shot(text, arch, body, age, weapon, more="", magic=True, era_age=None):
    sh = _words(text) or _words(more) or _pick_default(arch, body, age, weapon)
    if not magic:
        sh = era_fit(sh, era_age or age, arch)
    if arch == "hunter":
        sh = "spear"  # (a hunter throws his spear, whatever his tribe is called)
    if age >= 10 and sh in ("musket", "rifle", "mg"):
        sh = "laser"
    # the same weapon in its own time: a musket of the modern age is a rifle; a cannon is a shell after 1900 and an energy
    # gun in the Far Future
    if sh == "musket" and age >= 8:
        sh = "rifle"
    if sh == "rifle" and age <= 6:
        sh = "musket"
    if sh == "cannonball" and age >= 8:
        sh = "shell" if age < 10 else "plasma"
    if sh == "shell" and age <= 7:
        sh = "cannonball"
    if sh == "shell" and age >= 10:
        sh = "plasma"
    return sh


def _pick_default(arch, body, age, weapon):
    b = BODY_SHOT.get(body)
    if isinstance(b, dict):
        b = b[min(b, key=lambda a: (abs(a - age), a))]
    if b:
        return b
    if arch in ARCH_SHOT:
        sh = ARCH_SHOT[arch]
        if sh == "musket" and age >= 8:
            sh = "rifle" if age < 10 else "laser"
        return sh
    if weapon == "gun":
        return AGE_SHOT.get(age, "musket") if age >= 6 else "musket"
    if weapon == "bow":
        return "arrow"
    return AGE_SHOT.get(age, "arrow")


def colour_of(shot, arch, age, army_col):
    """The colour an energy shot glows: a spell by its caster's kind, else the enemy army's colour or the player's age."""
    if shot not in ENERGY:
        return None
    if shot == "spell" and arch in SPELL_COL:
        return SPELL_COL[arch]
    if army_col is not None:
        return [min(1.0, x / 255.0 * 0.7 + 0.35) for x in army_col]
    if shot == "psi":
        return [0.85, 0.45, 1.0]
    if shot == "spell":
        return [0.55, 0.7, 1.0]
    return AGE_BEAM.get(age, [1.0, 0.3, 0.25])


def shot_variant(shots, shot, col):
    """The look with its energy colour filled in ("$a": see-through glow, "$l": its bright core): a variant of its own,
    shared by every unit with the same colour."""
    if col is None:
        return shot
    q = [round(round(c * 8) / 8, 3) for c in col]
    name = "%s@%d%d%d" % (shot, int(q[0] * 8), int(q[1] * 8), int(q[2] * 8))
    if name not in shots:
        L = json.loads(json.dumps(SHOTS[shot]))
        a = q + [0.45]
        lt = [round(min(1.0, c * 0.4 + 0.6), 3) for c in q] + [1.0]

        def fill(v):
            return a if v == "$a" else (lt if v == "$l" else v)
        L["parts"] = [[fill(x) for x in part] for part in L["parts"]]
        if "trail" in L:
            L["trail"] = [L["trail"][0], fill(L["trail"][1])]
        shots[name] = L
    return name


def unit_shots(shots):
    """Every ranged unit's shot, both sides: the player's troops (recruits.json), every enemy army (factions.json, its
    age from the campaign's waves) and the run's basic armies (run.json). Keyed as the cards are: recruit:<id>,
    faction:<army>:<n>, basic:<era>:<n>."""
    D = os.path.join(ROOT, "data", "deck")
    out = {}
    R = json.load(open(os.path.join(D, "recruits.json")))["units"]
    for uid, u in R.items():
        if int(u.get("rng", 1)) < 3 and u.get("body") not in ("siege", "cannon", "dragon"):
            continue
        text = " ".join(str(u.get(k, "")) for k in ("name", "look_text"))
        more = " ".join(str(u.get(k, "")) for k in ("ability_name", "ability_text"))
        age = int(u.get("age", 1))
        sh = pick_shot(text, str(u.get("cat", "")), u.get("body", ""), age, u.get("look", {}).get("weapon", ""), more,
                       age in (0, 4) or u.get("body") in ("dragon", "monster"))
        out["recruit:" + uid] = shot_variant(shots, sh, colour_of(sh, "", age, None))
    # the enemy armies' ages: the first wave each fights in
    C = json.load(open(os.path.join(D, "campaign.json")))
    ages = []
    for k, a in enumerate(C["ages"]):
        ages.append((int(a["first"]), k + 1))
    first = {}
    for w, W in sorted(C["waves"].items(), key=lambda kv: int(kv[0])):
        first.setdefault(W.get("fid", ""), int(w))

    def age_at(w):
        a = 1
        for lo, k in ages:
            if w >= lo:
                a = k
        return a
    era_age = {"prehistoric": 1, "myth": 4, "historical": 5, "future": 10}
    ranged = set(ARCH_SHOT) | {"tank"}
    F = json.load(open(os.path.join(D, "factions.json")))
    for fid, f in F.items():
        age = 10 if f.get("era") == "future" else (age_at(first[fid]) if fid in first else era_age.get(f.get("era"), 5))
        for n, u in enumerate(f["units"]):
            arch = u.get("arch", "")
            if arch not in ranged and u.get("body") not in BODY_SHOT:
                continue
            sh = pick_shot(str(u.get("name", "")), arch, u.get("body", ""), age, u.get("look", {}).get("weapon", ""), "",
                           f.get("era") == "myth", era_age.get(f.get("era")))
            col = f.get("colors", [[200, 80, 80]])[0] if arch not in SPELL_COL else None
            out["faction:%s:%d" % (fid, n)] = shot_variant(shots, sh, colour_of(sh, arch, age, col))
    # monsters (the deck's monster cards; the old action mode's monsters and bosses): the same words, from their name and
    # what they do; a boss by each pattern that throws something (its fireball, its spit, its rocks)
    for mid, m in json.load(open(os.path.join(D, "monsters.json"))).items():
        if int(m.get("rng", 1)) >= 3:
            sh = pick_shot(str(m.get("name", "")), "", "monster", 4, "", str(m.get("desc", "")))
            out["monster:" + mid] = shot_variant(shots, sh, colour_of(sh, "", 4, None))
    A = json.load(open(os.path.join(ROOT, "data", "action.json")))
    for mid, m in A["monsters"].items():
        if m.get("role") in ("ranged", "caster"):
            sh = _words(str(m.get("name", ""))) or ("fireball" if m["role"] == "caster" else "spit")
            out["mon:" + mid] = shot_variant(shots, sh, colour_of(sh, "", 4, None))
    PAT_KIND = {"fireball": "fire", "spit_fan": "spit", "rock_throw": "bomb"}
    for bid, b in A["bosses"].items():
        base = str(A["monsters"].get(b.get("base", ""), {}).get("name", ""))
        for pat in b.get("patterns", []):
            if pat in PAT_KIND:
                sh = _words(" ".join([str(b.get("name", "")), base])) or KIND_DEFAULT[PAT_KIND[pat]]
                out["boss:%s:%s" % (bid, PAT_KIND[pat])] = shot_variant(shots, sh, colour_of(sh, "", 4, None))
    B = json.load(open(os.path.join(D, "run.json")))["basics"]
    for era, units in B.items():
        age = era_age.get(era, 5)
        for n, u in enumerate(units):
            arch = u.get("arch", "")
            if arch not in ranged and u.get("body") not in BODY_SHOT:
                continue
            sh = pick_shot(str(u.get("name", "")), arch, u.get("body", ""), age, u.get("look", {}).get("weapon", ""), "",
                           era == "myth")
            out["basic:%s:%d" % (era, n)] = shot_variant(shots, sh, colour_of(sh, arch, age, None))
    return out


def main():
    doc = {"version": 1, "_doc": "Written by tools/build_physics.py (design v2 §18); edit the script, not this file.",
           "bodies": BODIES, "arch": ARCH, "abilities": ABILITIES}
    doc.update(KNOBS)
    shots = json.loads(json.dumps(SHOTS))
    doc["unit_shots"] = unit_shots(shots)
    kinds = dict(KIND_DEFAULT)
    for k, v in kinds.items():
        if v in ENERGY:
            kinds[k] = shot_variant(shots, v, colour_of(v, "", 4, None))
    doc["kind_shots"] = kinds
    doc["shots"] = {k: v for k, v in shots.items() if "$" not in json.dumps(v)}
    with open(OUT, "w") as f:
        json.dump(doc, f, indent=1, sort_keys=True)
        f.write("\n")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
