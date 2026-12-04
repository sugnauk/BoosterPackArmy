#!/usr/bin/env python3
"""The army's economy: the campaign's legs, the wounded's recovery, the spoils a run brings home and the King's
leadership. Writes data/economy.json (read by scripts/deck/supply.gd and scripts/deck/deck_run.gd).

Nothing restricts the army: there is no support cap, and no food, tents, horses or supply route a run can run short
of. The spoils are gold for the King's Armoury (Progress.finish_deck_run banks them, in victory or defeat).
Usage: python3 tools/build_economy.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ECON = {
    # the front moves across the world: 10 legs of 10 waves (the settlement moves with it)
    "legs": [
        {"name": "the Ice Age steppe"}, {"name": "the Fertile Crescent"}, {"name": "the Chinese heartland"},
        {"name": "Southeast Asia"}, {"name": "the Indies and Africa"}, {"name": "Europe"},
        {"name": "Japan and the Ming"}, {"name": "the colonial frontiers"}, {"name": "the mythic lands"},
        {"name": "the stars"}],
    "leg_waves": 10,
    "heal": 0.5,  # every company recovers this share of a wave's losses
    "rest": {"heal": 0.25},  # and this further share comes back by itself between waves (no camp break)
    # the spoils a run brings home: gold for the King's Armoury (all of it banked at the end, in victory or defeat)
    "haul": {"gold": 15, "gold_boss": 60},
    # leadership: deeds earn XP; each level is a point to spend on a branch (5 ranks each)
    "leadership": {
        "xp_level": 100, "xp_growth": 1.25,
        "large_army": 250,  # the logistics deed: a wave cleared with at least this many soldiers
        "deeds": {"logistics": 30, "tactics": 40, "recovery": 25, "fieldcraft": 15},
        "branches": {
            "logistics": {"name": "Logistics", "desc": "-10% food per rank; +1 delivery at ranks 3 and 5."},
            "tactics": {"name": "Tactics", "desc": "Command penalties start 10% later per rank; +5% ATK per rank when outnumbered."},
            "recovery": {"name": "Recovery", "desc": "+10% healing per rank; morale losses halved from rank 3."},
            "fieldcraft": {"name": "Fieldcraft", "desc": "+100 camp space per rank; +1 forage per rank; fatigue max -1 at rank 5."},
        },
        "max_rank": 5,
    },
}


def main():
    path = os.path.join(ROOT, "data", "economy.json")
    json.dump(ECON, open(path, "w"), indent=1)
    print("economy:", len(ECON["legs"]), "legs")


if __name__ == "__main__":
    main()
