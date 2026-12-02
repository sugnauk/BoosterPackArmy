#!/usr/bin/env python3
"""The 100-stage campaign for the game: data/deck/campaign.json, from the blueprint (design/campaign/blueprint.json)
and the supplied, animated art (assets/gen/campaign/wNNN/units.json, from tools/animate_sprites.py).

  bosses   wave -> featured boss name, for all 100 stages (the blueprint's boss waves)
  waves    wave -> the stage, for all 100 (units and boss stay empty until the stage's art arrives):
             army    the blueprint army's name
             fid     the existing army whose rules and stats it fights with (the blueprint's legacy source army;
                     a new army borrows the nearest earlier stage's)
             units   the six enemy types in roster order: name, sprite (side), se, ne (three-quarter views), front, back
             boss    the featured boss (name, sprite, se, ne), when the stage has one and its art
             pack    the boss pack's art id (tools/gen_packs.py), when there is one

Waves without art keep the existing armies until theirs arrives.

The user's level roster (design/campaign/level_roster_13_100.csv: level, age, army, legacy source, rework, boss, boss kind,
formation, arena, tactic, then six unit/role pairs) is the authority for levels 13-100: the build stops if the blueprint
disagrees with it, and its unit roles and boss kinds go into campaign.json ("roles" per wave, "boss_kinds").
Usage: python3 tools/build_campaign.py
"""
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "assets", "gen", "campaign")


def main():
    B = json.load(open(os.path.join(ROOT, "design", "campaign", "blueprint.json")))
    RUN = json.load(open(os.path.join(ROOT, "data", "deck", "run.json")))
    order = RUN["wave_order"]
    packs = {}
    pj = os.path.join(ROOT, "assets", "gen", "packs", "packs.json")
    if os.path.exists(pj):
        packs = json.load(open(pj)).get("packs", {})
    # the user's level roster: the structure of levels 13-100 must match it exactly
    roster = {}
    rp = os.path.join(ROOT, "design", "campaign", "level_roster_13_100.csv")
    if os.path.exists(rp):
        for r in csv.reader(open(rp, encoding="utf-8-sig")):
            if r and r[0].strip().isdigit():
                roster[int(r[0])] = {"army": r[2], "legacy": r[3], "boss": r[5] or None, "boss_kind": r[6], "formation": r[7],
                                     "units": r[10::2], "roles": r[11::2]}
    bad = []
    for st in B["stages"]:
        R = roster.get(int(st["wave"]))
        if R is None:
            continue
        for k, a, b in (("army", st["army"], R["army"]), ("boss", st.get("featured_boss"), R["boss"]),
                        ("units", st["enemy_types"], R["units"]), ("formation", st["formation"], R["formation"]),
                        ("legacy source", str(st.get("legacy_source_wave") or ""), R["legacy"])):
            if a != b:
                bad.append("level %d %s: blueprint %r, roster %r" % (st["wave"], k, a, b))
    if bad:
        sys.exit("the blueprint disagrees with the level roster:\n" + "\n".join(bad))
    bosses = {}
    boss_kinds = {}
    roles = {}
    for w, R in roster.items():
        roles[str(w)] = R["roles"]
        if R["boss"]:
            boss_kinds[str(w)] = R["boss_kind"]
    waves = {}
    last_fid = order[0]
    for st in B["stages"]:
        w = int(st["wave"])
        if st.get("featured_boss"):
            bosses[str(w)] = st["featured_boss"]
        lw = st.get("legacy_source_wave")
        fid = order[int(lw) - 1] if lw else last_fid
        last_fid = fid
        mp = os.path.join(GEN, "w%03d" % w, "units.json")
        if not os.path.exists(mp):
            # no art yet: the stage still fights under its own name and boss, in its source army's old look
            waves[str(w)] = {"army": st["army"], "fid": fid, "units": [], "boss": None, "pack": ""}
            continue
        M = json.load(open(mp))

        def entry(u):
            base = "res://assets/gen/campaign/w%03d/%s" % (w, u["name"])
            e = {"name": u["unit"].replace("BOSS: ", ""), "sprite": base + ".png"}
            for v in ("se", "ne", "front", "back"):
                if v in u.get("views", []):
                    e[v] = "%s_%s.png" % (base, v)
            return e

        units = [entry(u) for u in M["units"] if not u["name"].startswith("boss_")]
        boss = next((entry(u) for u in M["units"] if u["name"].startswith("boss_")), None)
        waves[str(w)] = {"army": st["army"], "fid": fid, "units": units, "boss": boss,
                         "pack": "boss_%d" % w if ("boss_%d" % w) in packs else ""}
    out = {"bosses": bosses, "boss_kinds": boss_kinds, "roles": roles, "waves": waves}
    with open(os.path.join(ROOT, "data", "deck", "campaign.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("level roster: %d levels checked against the blueprint" % len(roster))
    art = [w for w in sorted(waves, key=int) if waves[w]["units"]]
    print("campaign: %d stages, %d boss stages, %d with art: %s" % (len(waves), len(bosses), len(art), ", ".join(art)))


if __name__ == "__main__":
    main()
