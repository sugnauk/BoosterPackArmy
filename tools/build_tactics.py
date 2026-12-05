#!/usr/bin/env python3
"""The battle side of design v2 sections 11, 12 and 17 (docs/tactical_design_v2.md): the numbers for mixed battalions,
boxes (3 x 5 grids of cards), their routes and triggers, contact, the commander's commands, recon threat cards and the post-battle debrief.
Writes data/deck/tactics.json. Every number the battalion code reads lives here, so balancing never needs a code change.

The trigger and end-behaviour names stay in recruits.json "battalion" (tools/build_recruits.py); the box itself (its
grid, sealing, row roles and combos) and what the planner and the battle need live here.

Usage: python3 tools/build_tactics.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "deck", "tactics.json")

# ---- a battalion is a box (section 17, the box model): exactly 10 slots, one card (a squad) per slot, in the shape
# of its formation (FORMS: a line-up like a football team's, front-middle-rear). Its first grid row faces the enemy
# (the front rank), its last is the rear rank, any between are the middle. On the deployment board a box is its
# formation's plots; the field spawns it as one block laid out from them.
BLOCK = {
    "cols": 5,                       # the widest formation
    "rows": 5,                       # the deepest formation (a column)
    "row_names": ["front", "middle", "rear"],
    "gap": 1,                        # free plots kept between two boxes
    "min": 10,                       # a full box seals (and stays full while you edit it: swap, don't remove)
    "max": 10,                       # every formation has 10 slots
    "lines": [0, 4],                 # board rows where boxes stand: the front line, then a second line behind it
    "multi": 2,                      # routes, triggers, the top-down planner and Re-order switch on from this many boxes
}

# ---- row roles (section 17.1): a card's row in its box. "cats": card roles that earn it (DeckCards.cat).
ROWS = {
    "front": {"name": "Front rank", "cats": ["brawler", "elite", "reach"], "stat": "hp", "op": "mult", "v": 1.08,
              "desc": "Fighters in the front row: +8% HP."},
    "middle": {"name": "Second rank", "cats": ["reach", "ranged"], "stat": "atk", "op": "mult", "v": 1.06,
               "desc": "Spears and shooters in the middle row strike over the front: +6% ATK."},
    "rear": {"name": "Rear rank", "cats": ["ranged", "support", "economy"], "stat": "atk", "op": "mult", "v": 1.08,
             "desc": "Shooters and supports in the rear row, out of reach: +8% ATK."},
}

# ---- how many battalions you field: 3 at the start, one more as your troops reach ages III, VI and IX (the War
# Council's growth, section 6.11), never more than 6
SLOTS = {"base": 3, "max": 6, "age_steps": [3, 6, 9]}

# ---- routes and triggers in battle (section 17.2). All per battalion: the soldiers keep their slot relative to the
# battalion's anchor, nobody paths on his own.
ROUTE = {
    "tick_hz": 10,                   # the battalion controller's rate (the soldier sim runs at 20 Hz)
    "arrive_r": 10.0,                # sim px: a waypoint counts as reached
    "march_r": 34.0,                 # sim px: while marching a battalion only fights what blocks its way
    "hold_r": 70.0,                  # a battalion holding (waiting, or at the end of a Hold route) fights what comes this near
    "engage_r": 220.0,               # "Engage": the nearest foe this far away
    "pursue_r": 900.0,               # "Pursue": anything on the field
    "resume_t": 1.5,                 # seconds out of contact before a halted battalion marches on
    "attacked_hp": 0.02,             # "When attacked": the battalion lost this share of its health (or a man)
    "hunt_t": 75.0,                  # seconds after which every battalion still holding engages (no stalemates)
    "stall_t": 2.0,                  # seconds with no battalion in contact before those at an Engage end go looking
    "default_trigger": "now",
    "default_end": "engage",
    "horn_auto_t": 6.0,              # the autopilot sounds the horn this many seconds into the fight
    "horn_late_t": 25.0,             # a player who never sounds it: it sounds by itself (no box waits for ever)
}

# ---- contact and engagement (sections 2.5 and 5): battalion footprints, worked out per battalion at tick_hz
CONTACT = {
    "pad": 6.0,                      # sim px added round a battalion's soldiers for its footprint
    "touch": 4.0,                    # footprints this close (or overlapping) are in contact
    "max_r": 70.0,                   # a footprint never counts as wider than this (stragglers don't stretch it)
    "no_pass": True,                 # opposing anchors never pass through each other: the marching one stops at the line
    "side_dot": 0.5,                 # contact more than 60 degrees off a battalion's front is on its flank
}

# ---- the commander (section 11): the aura, the four commands and the horn
COMMANDER = {
    "aura": {"r": 90.0, "dmg": 0.25},  # friendly soldiers this close to the king deal +25% (the only morale-like rule left)
    "no_rout": True,                   # nothing panics, routs or flees (section 1, pillar 4)
    "gap": 15.0,                       # seconds between two commands
    "commands": [
        {"id": "reorder", "name": "Re-order", "key": "5", "charges": 2, "icon": "scroll",
         "desc": "Redraw one battalion's route on the tactical map."},
        {"id": "reserves", "name": "Call Reserves", "key": "6", "charges": 1, "icon": "camp",
         "desc": "Every reserve battalion marches in on the route you draw."},
        # Hold the Line (section 11.3): the cut is to blows from the front (within front_dot of the way the box faces);
        # a charge into a braced front breaks on it (its damage x charge_k, the charger stunned stun s): no breaking in
        {"id": "hold", "name": "Hold the Line", "key": "7", "charges": 1, "icon": "shield", "t": 8.0, "dr": 0.3, "plots": 3,
         "front_dot": 0.35, "charge_k": 0.3, "stun": 1.5,
         "desc": "Battalions within 3 plots of the king stop and brace for 8 s: 30% less damage from the front, and charges break on them."},
        # Rally to the Standard: no effect on a box in contact on encircled+ arcs (Encircled); it does not heal
        {"id": "rally", "name": "Rally", "key": "8", "charges": 1, "icon": "rally", "encircled": 3,
         "desc": "Battalions in the king's aura close their ranks: gaps fill and the stunned stand up. Not a box Encircled (in contact on 3 sides)."},
    ],
    "horn": {"name": "Horn", "key": "H", "desc": "Releases every battalion set to move On signal."},
    "reserve": {"behind": 46.0, "enter_speed": 1.2},
}

# ---- row combos (section 17.1, section 7): checked inside one box, resolved before the battle like every other
# synergy (DeckRun.resolve's tally). "need": classes by row (one of the list; a class listed twice needs two).
COMBOS = [
    {"id": "shield_bow", "name": "Shield and Bow", "kind": "rank", "need": {"front": ["SH", "RG"], "middle": ["AR", "SK"]},
     "to": "middle", "stat": "atk", "op": "mult", "v": 1.15,
     "desc": "Shields in the front row, shooters in the middle: the shooters +15% ATK."},
    {"id": "pike_shot", "name": "Pike and Shot", "kind": "rank", "need": {"front": ["SP"], "middle": ["AR", "SK"]},
     "to": "front", "stat": "hp", "op": "mult", "v": 1.15,
     "desc": "Spears in front, shot in the middle: the spears +15% HP."},
    {"id": "spear_over", "name": "Second-rank spears", "kind": "rank", "need": {"front": ["LI", "HI", "SH", "EL", "RG"], "middle": ["SP"]},
     "to": "middle", "stat": "atk", "op": "mult", "v": 1.15,
     "desc": "Spears in the middle row strike over the front: +15% ATK."},
    {"id": "shield_wall", "name": "Shield Wall", "kind": "rank", "need": {"front": ["SH", "SH"]},
     "to": "front", "stat": "hp", "op": "mult", "v": 1.2,
     "desc": "Two shield cards in the front row: both +20% HP."},
    {"id": "field_medic", "name": "Field Medic", "kind": "rank", "need": {"rear": ["SU"]},
     "to": "all", "stat": "hp", "op": "mult", "v": 1.08,
     "desc": "A Support card in the rear row: the whole box +8% HP."},
    {"id": "sappers", "name": "Sappers", "kind": "rank", "need": {"rear": ["EN"]},
     "to": "front", "stat": "hp", "op": "mult", "v": 1.1,
     "desc": "Engineers in the rear row dig in the front row: +10% HP."},
    {"id": "battery", "name": "Covered Battery", "kind": "rank", "need": {"front": ["LI", "HI", "SH", "SP", "EL", "RG"], "rear": ["AT", "SG"]},
     "to": "rear", "stat": "atk", "op": "mult", "v": 1.15,
     "desc": "Guns in the rear row behind front-row infantry: +15% ATK."},
]

# ---- the top-down planner (section 17.5)
PLANNER = {
    "default_view": "top",           # top (orthographic, straight down) or 3d
    "min_target_px": 44,             # the smallest touch target (phones at 844 px wide)
    "waypoint_r": 12,                # px: a waypoint handle's drawn radius
    "zoom": [0.45, 2.6],             # the top view's zoom range (1 = the whole field fits)
}

# ---- recon (section 3.1): no fog of war, so recon is free intel on the enemy's intentions, auto-written from their
# order of battle: how their line advances, who rides round which wing, when the boss strikes, and the counters.
RECON = {
    "max_cards": 5,                  # their plan, then the threats (a boss wave's card comes first)
    "boss_first": 3.0,               # s: the boss's first strike (sim.gd spawn_deck_boss "pt")
    "boss_every": [3.0, 4.2],        # s: then between strikes (sim.gd boss patterns)
    "wing": 0.34,                  # the outer third of the enemy line is a wing
    "ranged_share": 0.4,             # this share of their troops shoots: "close fast"
    "cav_min": 1,                    # this many riding companies on one wing is a threat
    "big_min": 1,                    # war beasts and machines
    "big": ["elephant", "tank", "giant", "cannon", "siege", "mammoth", "trex", "stego", "sauropod", "ankylo",
            "trike", "rhino", "titan", "wagon"],
    "elite_min": 1,                  # the commander's guard
    "brawler_min": 3,                # brawler companies in their front line
    "support_bonus": 0.12,           # their supports' buff at least this much: "reach their rear"
}

# ---- formations (section 17.9, user request: "a battalion should be 10 squares, with a few formations available
# like football but war themed"). Each is a line-up of 10 slots in front-middle-rear notation. "grid": its plots,
# front row first (X a slot). On the field the grid is opened out across (sx) and in depth (sy) round its centre, and
# the wings trail back (trail > 0) or reach forward (trail < 0): px back per px out from the centre.
# Each has one clear strength and one weakness ("fx"):
#   speed: march speed x;  front_dr: blows from the front cut by this;  side_k: flank and rear blows taken x (on top of
#   the usual side and rear hits);  no_flank: no flank or rear weakness at all;  flank_k: its own flank and rear blows
#   x;  ranged_k / melee_k: shot and splash / hand-to-hand damage taken x.
# "mods": tally steps on its cards ({to: front / middle / rear / all, stat, op, v}), shown with the row roles.
# Older boxes: line -> shield_wall (legacy).
FORMS = {
    "order": ["shield_wall", "wedge", "horns", "column", "square", "skirmish"],
    "default": "shield_wall",
    "legacy": {"line": "shield_wall"},
    "shield_wall": {"name": "Shield Wall", "notation": "5-5", "grid": ["XXXXX", "XXXXX"],
                    "sx": 1.0, "sy": 1.0, "trail": 0.0, "fx": {"front_dr": 0.2, "speed": 0.85}, "mods": [],
                    "good": "Blows from the front -20%", "bad": "Marches 15% slower",
                    "about": "Two ranks of five, shields locked: hard to break from the front, slow to move."},
    "wedge": {"name": "Wedge", "notation": "1-2-3-4", "grid": ["..X..", ".X.X.", "X.X.X", "XX.XX"],
              "sx": 1.0, "sy": 1.0, "trail": 0.0, "fx": {"side_k": 1.25},
              "mods": [{"to": "front", "stat": "atk", "op": "mult", "v": 1.3}],
              "good": "The tip strikes +30% (breakthrough)", "bad": "Flanks take 25% more",
              "about": "A point that drives into the enemy line; its long sides are easy to hit."},
    "horns": {"name": "Horns", "notation": "3-4-3", "grid": ["X.X.X", "XX.XX", ".XXX."],
              "sx": 1.15, "sy": 1.0, "trail": -0.45, "fx": {"flank_k": 1.3},
              "mods": [{"to": "front", "stat": "hp", "op": "mult", "v": 0.88}],
              "good": "Its flank and rear blows +30% (envelops)", "bad": "Thin centre: front rank -12% HP",
              "about": "The Zulu horns: the wings reach forward to wrap the enemy, the chest holds a thin centre."},
    "column": {"name": "Column", "notation": "2-2-2-2-2", "grid": ["XX", "XX", "XX", "XX", "XX"],
               "sx": 1.0, "sy": 1.0, "trail": 0.0, "fx": {"speed": 1.25, "side_k": 1.3}, "mods": [],
               "good": "Marches 25% faster", "bad": "Hit side-on: +30% taken",
               "about": "Two files deep: quick to a gap or a flank, caught badly if struck from the side."},
    "square": {"name": "Square", "notation": "3-4-3", "grid": [".XXX.", "XX.XX", ".XXX."],
               "sx": 1.0, "sy": 1.0, "trail": 0.0, "fx": {"no_flank": True},
               "mods": [{"to": "all", "stat": "atk", "op": "mult", "v": 0.85}],
               "good": "No flank or rear weakness", "bad": "Deals 15% less",
               "about": "A hollow ring facing out (the schiltron): nothing gets behind it, but few strike at once."},
    "skirmish": {"name": "Skirmish", "notation": "4-2-4", "grid": ["XX.XX", ".X.X.", "XX.XX"],
                 "sx": 1.3, "sy": 1.3, "trail": 0.0, "fx": {"ranged_k": 0.65, "melee_k": 1.15}, "mods": [],
                 "good": "Shots and splash -35%", "bad": "Hand-to-hand +15% taken",
                 "about": "Loose order: guns, arrows and blasts find little to hit, but it can't hold a melee."},
}

# ---- the tactical log and the debrief (section 12)
DEBRIEF = {
    "tick_hz": 2,                    # the log's rate
    "snap_s": 2.0,                   # the mini-map's snapshots
    "event_cd": 10.0,                # a rule fires at most once per battalion per this many seconds
    "loss_score": 50,                # impact score per soldier lost
    "isolated_r": 90.0,              # sim px edge to edge: no friend this near
    "isolated_t": 3.0,
    "underperformed": {"dmg_share": 0.4, "idle": 0.5},
    "top": 3,
    "tips": {
        "flanked": "Put a spear or shield battalion on that end, or keep a reserve behind it.",
        "isolated": "Draw routes that arrive together: use When X engages to time the second battalion.",
        "underperformed": "Give idle battalions a route, or set them to Engage at the end of it.",
        "king_hurt": "Keep a battalion near the king: Hold the Line braces everyone within 3 plots.",
        "late": "Battalions set On signal wait for your horn (H): sound it once the lines have met.",
        "lost_bat": "A box that fights alone is lost: time it with When X engages, or give it a spear or shield front row.",
        "slowed": "Rough ground slows a box: draw its route round the woods and hedges, or down the road.",
    },
}


def main():
    data = {
        "version": 1,
        "block": BLOCK,
        "slots": SLOTS,
        "route": ROUTE,
        "contact": CONTACT,
        "commander": COMMANDER,
        "combos": COMBOS,
        "rows": ROWS,
        "planner": PLANNER,
        "recon": RECON,
        "forms": FORMS,
        "debrief": DEBRIEF,
    }
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
        f.write("\n")
    print("wrote", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
