#!/usr/bin/env python3
"""The list of card pictures the game needs (for supplied or generated card art): every card the player can hold or
meet, with the file the game looks for (assets/gen/cardart/<key>.png, and <key>_live.png for a live card's loop), what
the card is, its age and card design, and hints for the picture.

Out: design/cards/card_art_list.csv. Usage: python3 tools/card_art_list.py
"""
import csv
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10}
RAR = ["common", "uncommon", "rare", "epic", "legendary", "mythic", "secret"]
# Real 20th-century leaders tied to mass atrocities or repression get a sober, historical portrait (no heroic pose).
HISTORICAL = {"Adolf Hitler", "Joseph Stalin", "Mao Zedong", "Kim Il-sung", "Fidel Castro", "Ho Chi Minh", "Saddam Hussein"}


def key(group):
    return re.sub(r"[^a-z0-9]", "_", group.lower())


def design(age):
    return "" if not age else ("Vintage" if age <= 3 else "Royal" if age <= 6 else "Neon" if age <= 9 else "Crystal")


def main():
    rec = json.load(open(os.path.join(ROOT, "data/deck/recruits.json")))
    mon = json.load(open(os.path.join(ROOT, "data/deck/monsters.json")))
    roles = {}
    with open(os.path.join(ROOT, "design/campaign/level_roster_13_100.csv"), encoding="utf-8-sig") as f:
        for row in csv.reader(f):
            if row and row[0].isdigit():
                for j in range(10, len(row) - 1, 2):
                    roles[(int(row[0]), row[j])] = row[j + 1]
    out = []
    # 1. bosses and their armies: the enemies of the 100 stages (and the cards their boss packs give you)
    with open(os.path.join(ROOT, "design/campaign/roster.csv"), encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            w = int(row["art_id"])  # the army's art id (tools/campaign_stages.py): card art keys on it
            age = ROMAN.get(row["age"].split(" ")[0], 0)
            scene = "%s; %s" % (row["arena"], row["tactic"])
            if row["boss"]:
                out.append([1, key("w%d_%s" % (w, row["boss"])), row["boss"], "boss (leader card)", w, age, design(age), row["army"],
                            "army leader", "yes", ("Historical leader portrait. " if row["boss"] in HISTORICAL else "Heroic leader portrait. ") + scene])
            for u in ["unit1", "unit2", "unit3", "unit4", "unit5", "unit6_optional"]:
                n = row[u].strip()
                if n:
                    out.append([2, key("w%d_%s" % (w, n)), n, "enemy troop", w, age, design(age), row["army"],
                                roles.get((w, n), ""), "if Legendary+", scene])
    # 2. your recruits (the pool you buy and pull from packs; any age, so any design)
    for rid, U in rec["units"].items():
        if U.get("src") == "monster" or "name" not in U:
            continue  # the warband creatures, listed below
        look = ", ".join("%s: %s" % (k, v) for k, v in U.get("look", {}).items())
        st = rec["styles"].get(U["style"], {}).get("name", U["style"])
        out.append([2, key("rec_" + rid), U["name"], "your recruit (%s)" % U["r"], "", "", "any (by age won)", st + " style",
                    "%s; body %s%s" % (U["cat"], U["body"], "; " + look if look else ""), "yes" if RAR.index(U["r"]) >= 4 else "if Legendary+",
                    U.get("desc", "")])
    # 3. the warband (monster) recruits
    for mid, M in mon.items():
        out.append([3, key(mid), M["name"], "warband creature (%s)" % M["r"], "", "", "any (by age won)", "Warband", M["role"],
                    "yes" if RAR.index(M["r"]) >= 4 else "if Legendary+", M.get("desc", "")])
    out.sort(key=lambda r: (r[0], r[4] if r[4] != "" else 999, r[2]))
    with open(os.path.join(ROOT, "design/cards/card_art_list.csv"), "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["priority", "key", "file", "card name", "type", "stage", "age", "card design", "army / style",
                     "role / category", "live loop", "scene notes"])
        for r in out:
            wr.writerow(r[:2] + ["assets/gen/cardart/%s.png" % r[1]] + r[2:])
    print("card art list: %d pictures (%d bosses, %d enemy troops, %d recruits, %d creatures)" % (
        len(out), sum(1 for r in out if r[3].startswith("boss")), sum(1 for r in out if r[3] == "enemy troop"),
        sum(1 for r in out if r[3].startswith("your")), sum(1 for r in out if r[3].startswith("warband"))))


if __name__ == "__main__":
    main()
