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
    "laser": {"ignite": 0.05},
    "plasma": {"ignite": 0.07},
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
              "cap": 64, "cap_phone": 32, "trample_kb": 120.0, "trample_dmg": 0.5, "trample_max": 3,
              "trample_cd": 4.0, "grace_t": 2.5},
    "mass": {"soldier": 1.0, "caveman": 1.0, "robot": 1.6, "mounted": 2.0, "chariot": 3.0, "elephant": 6.0, "mammoth": 6.0,
             "rhino": 4.0, "bear": 2.5, "giant": 6.0, "titan": 8.0, "golem": 6.0, "mech": 6.0, "tank": 10.0, "dragon": 6.0,
             "trex": 5.0, "sauropod": 8.0, "stego": 4.0, "trike": 4.0, "ankylo": 5.0, "armour": 4.0, "siege": 3.0,
             "cannon": 3.0, "wagon": 3.0, "default": 1.0},
    "fire": {"burn_dps": 0.05, "burn_t": 4.0, "panic_t": 1.2, "spread_r": 14.0, "spread_p": 0.08, "patch_dps": 0.08,
             "patch_t": 6.0, "patch_r": 26.0, "step_t": 0.5, "patch_cap": 24, "patch_cap_phone": 12, "patch_merge": 18.0,
             "wet_k": {"rain": 0.5, "snow": 0.6, "storm": 0.4, "blizzard": 0.5}},
    "frost": {"slow_k": 0.55, "slow_t": 2.5},
    "poison": {"dps": 0.04, "cloud_t": 6.0, "cloud_r": 30.0},
    "smoke": {"t": 8.0, "r": 40.0, "miss": 0.6},
    "friendly_fire": {"k": 1.0},
    "pace": {"move": 0.75, "charge": 0.8, "shot": 0.6, "arrow": 0.8},
    "fx": {"far": 45.0, "burn_drawn": 40, "trails": 48},
}


def main():
    doc = {"version": 1, "_doc": "Written by tools/build_physics.py (design v2 §18); edit the script, not this file.",
           "bodies": BODIES, "arch": ARCH, "abilities": ABILITIES}
    doc.update(KNOBS)
    with open(OUT, "w") as f:
        json.dump(doc, f, indent=1, sort_keys=True)
        f.write("\n")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
