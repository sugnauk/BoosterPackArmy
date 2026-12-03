#!/usr/bin/env python3
"""The 100-stage campaign for the game: data/deck/campaign.json, from design/campaign/roster.csv (the timeline: ten
ages, the armies' stages and permanent art ids; tools/campaign_stages.py reads it) and the supplied, animated art
(assets/gen/campaign/wNNN/units.json, from tools/animate_sprites.py).

  ages     [{name, first, last}]: the ten ages and their stages (AGE_END)
  bosses   stage -> featured boss name
  boss_kinds  stage -> "Featured boss" | "Age climax boss" | ...
  skins    art id -> an army's look (every army, the campaign's and the cut ones that fight on in Endless and raids):
             army    the army's name
             fid     the existing army whose rules and stats it fights with (the roster's legacy source army; one
                     without borrows the nearest earlier stage's)
             units   the six enemy types in roster order: name, sprite (side), se, ne (three-quarter views), front, back
                     (empty until the army's art arrives: it then fights in its source army's look)
             boss    the featured boss (name, sprite, se, ne), when the army has one and its art
             boss_name  the featured boss's name (even before its art)
             pack    the boss pack's art id (tools/gen_packs.py), when there is one
             subtitle  the army's era and years under its name ("Wehrmacht, 1939–45"), from design/campaign/eras.csv;
                     left out where unknown (legends, myth, the far future)
             boss_art  a stage leader's own strip (tools/gen_leaders.py STAGE_LEADERS, keyed by army id:
                     assets/gen/deck/boss_<army id>_cmd.png), for a featured boss whose army art hasn't arrived
             leader_art, leader_name  the same for an army without a featured boss whose commander has a strip
  waves    stage -> the stage's army: its skin entry plus "skin" (the art id)
  roles    art id -> the six units' roster roles
  endless  the art ids of the cut armies (Endless mode and Town raids)
  stage_remap  old stage -> new stage, for saves from before the Age of Myth

Art ids: an army of the first timeline keeps its old stage number as its art id (so its art, card keys, binder slots
and saved cards never change); armies added later count on from 101 (tools/campaign_stages.py).

The user's level roster (design/campaign/level_roster_13_100.csv, old levels 13-100: level, age, army, legacy source,
rework, boss, boss kind, formation, arena, tactic, then six unit/role pairs) and the blueprint
(design/campaign/blueprint.json) keep the first timeline's numbering: the build stops if roster.csv disagrees with them
for an army that kept its art id, and their unit roles and boss kinds go into campaign.json.
Usage: python3 tools/build_campaign.py
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import campaign_stages as CS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from gen_leaders import COMMANDERS, army_id, stage_leader_file  # noqa: E402
GEN = os.path.join(ROOT, "assets", "gen", "campaign")


def main():
    CS.check()
    B = json.load(open(os.path.join(ROOT, "design", "campaign", "blueprint.json")))
    RUN = json.load(open(os.path.join(ROOT, "data", "deck", "run.json")))
    order = RUN["wave_order"]
    packs = {}
    pj = os.path.join(ROOT, "assets", "gen", "packs", "packs.json")
    if os.path.exists(pj):
        packs = json.load(open(pj)).get("packs", {})
    # the user's level roster (old numbering): the structure of old levels 13-100 must match the blueprint exactly
    roster = {}
    rp = os.path.join(ROOT, "design", "campaign", "level_roster_13_100.csv")
    if os.path.exists(rp):
        for r in csv.reader(open(rp, encoding="utf-8-sig")):
            if r and r[0].strip().isdigit():
                roster[int(r[0])] = {"army": r[2], "legacy": r[3], "boss": r[5] or None, "boss_kind": r[6], "formation": r[7],
                                     "units": r[10::2], "roles": r[11::2]}
    bad = []
    blue = {int(st["wave"]): st for st in B["stages"]}
    for w, st in blue.items():
        R = roster.get(w)
        if R is None:
            continue
        for k, a, b in (("army", st["army"], R["army"]), ("boss", st.get("featured_boss"), R["boss"]),
                        ("units", st["enemy_types"], R["units"]), ("formation", st["formation"], R["formation"]),
                        ("legacy source", str(st.get("legacy_source_wave") or ""), R["legacy"])):
            if a != b:
                bad.append("level %d %s: blueprint %r, roster %r" % (w, k, a, b))
    # roster.csv keeps every first-timeline army as the blueprint has it (under its art id, its old stage)
    for art, row in CS.by_art().items():
        st = blue.get(art) if art <= 100 else None
        if st is None:
            continue
        for k, a, b in (("army", st["army"], row["army"]), ("boss", st.get("featured_boss") or "", row["boss"]),
                        ("units", st["enemy_types"], row["units"]), ("legacy source", st.get("legacy_source_wave"), row["legacy"])):
            if a != b:
                bad.append("art id %d %s: blueprint %r, roster.csv %r" % (art, k, a, b))
    if bad:
        sys.exit("the blueprint disagrees with the level roster:\n" + "\n".join(bad))
    # the era subtitles: one row per old stage, the army's name must match the blueprint's
    eras = {}
    ep = os.path.join(ROOT, "design", "campaign", "eras.csv")
    if os.path.exists(ep):
        for r in csv.DictReader(open(ep, encoding="utf-8-sig")):
            eras[int(r["wave"])] = (r["army"], (r.get("subtitle") or "").strip())
    bad_eras = ["level %s eras.csv %r, blueprint %r" % (w, eras[w][0], st["army"])
                for w, st in blue.items() if w in eras and eras[w][0] != st["army"]]
    if bad_eras:
        sys.exit("design/campaign/eras.csv disagrees with the blueprint:\n" + "\n".join(bad_eras))

    # every army's look, by art id (the first timeline's in its old order, so "the nearest earlier source" holds)
    skins = {}
    roles = {}
    last_fid = order[0]
    for art in sorted(CS.by_art()):
        row = CS.by_art()[art]
        lw = row["legacy"]
        fid = order[int(lw) - 1] if lw else last_fid
        if art <= 100:
            last_fid = fid
        R = roster.get(art) if art <= 100 else None
        rl = row["roles"] or (R["roles"] if R else [])
        if rl:
            roles[str(art)] = rl
        sub = eras.get(art, ("", ""))[1] if art <= 100 else ""
        boss = row["boss"] or None
        S = {"army": row["army"], "fid": fid, "units": [], "boss": None, "pack": "", "skin": art}
        if boss:
            S["boss_name"] = boss
        if sub:
            S["subtitle"] = sub
        mp = os.path.join(GEN, "w%03d" % art, "units.json")
        if not os.path.exists(mp):
            # no art yet: the army still fights under its own name and boss, in its source army's old look; the
            # leader's own strip is keyed by the army (not the stage number), so a renumbered stage keeps it
            bf = stage_leader_file(army_id(row["army"]))
            if os.path.exists(os.path.join(ROOT, "assets", "gen", "deck", bf)):
                # a featured boss's strip, else the army's commander's (the Void Marines' Chaplain: COMMANDERS)
                S["boss_art" if boss else "leader_art"] = "res://assets/gen/deck/" + bf
                if not boss and army_id(row["army"]) in COMMANDERS:
                    S["leader_name"] = COMMANDERS[army_id(row["army"])]
            skins[str(art)] = S
            continue
        M = json.load(open(mp))

        def entry(u):
            base = "res://assets/gen/campaign/w%03d/%s" % (art, u["name"])
            e = {"name": u["unit"].replace("BOSS: ", ""), "sprite": base + ".png"}
            for v in ("se", "ne", "front", "back"):
                if v in u.get("views", []):
                    e[v] = "%s_%s.png" % (base, v)
            return e

        S["units"] = [entry(u) for u in M["units"] if not u["name"].startswith("boss_")]
        S["boss"] = next((entry(u) for u in M["units"] if u["name"].startswith("boss_")), None)
        S["pack"] = "boss_%d" % art if ("boss_%d" % art) in packs else ""
        skins[str(art)] = S

    waves = {}
    bosses = {}
    boss_kinds = {}
    for row in CS.campaign():
        w, art = row["wave"], row["art_id"]
        waves[str(w)] = dict(skins[str(art)], skin=art)
        if row["boss"]:
            bosses[str(w)] = row["boss"]
            R = roster.get(art) if art <= 100 else None
            if R and R["boss_kind"]:
                boss_kinds[str(w)] = R["boss_kind"]
            elif art > 100:
                boss_kinds[str(w)] = "Age climax boss" if w == CS.AGE_END[CS.age_of(w) - 1] else "Featured boss"
    ages = [{"name": CS.age_label(a), "first": CS.age_range(a)[0], "last": CS.age_range(a)[1]} for a in range(1, len(CS.AGE_END) + 1)]
    remap = CS.stage_remap()
    out = {"ages": ages, "bosses": bosses, "boss_kinds": boss_kinds, "roles": roles, "waves": waves, "skins": skins,
           "endless": [r["art_id"] for r in CS.endless()],
           "stage_remap": {str(o): remap[o] for o in sorted(remap)}}
    with open(os.path.join(ROOT, "data", "deck", "campaign.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("level roster: %d levels checked against the blueprint" % len(roster))
    art = [w for w in sorted(waves, key=int) if waves[w]["units"]]
    print("era subtitles: %d of %d stages" % (sum(1 for w in waves.values() if w.get("subtitle")), len(waves)))
    print("campaign: %d stages in %d ages, %d boss stages, %d Endless armies, %d with art: %s" % (
        len(waves), len(ages), len(bosses), len(out["endless"]), len(art), ", ".join(art)))


if __name__ == "__main__":
    main()
