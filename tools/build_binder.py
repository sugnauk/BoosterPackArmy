#!/usr/bin/env python3
"""The Binder: the card collection that carries over between runs. Writes data/deck/binder.json (read by
scripts/deck/binder_rules.gd).

  pages           one page of troops per roster age, one page per campaign army (its bosses, then its five unit types
                  as captured from its army packs), then the Retired page (the cut recruits and the Warband):
                  [{id, name, kind ("troops" | "army" | "retired"), slots [slot ids], stages (army pages)}]
                  Boss slots name the army's art id ("commander:<fid>@<art id>": tools/campaign_stages.py), so a stage
                  moved in the timeline keeps its collected cards.
  boss_fid_stage  army id -> the art id of its first boss (a boss card without a stage still finds its slot)
  army_fids       every campaign army id
  rec_aliases     old recruit id -> the troop that took it over (data/deck/recruits.json aliases)
Usage: python3 tools/build_binder.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "deck", "binder.json")


def load(path):
    with open(os.path.join(ROOT, path)) as f:
        return json.load(f)


def main():
    camp = load("data/deck/campaign.json")
    rec = load("data/deck/recruits.json")
    recruits = rec["units"]
    monsters = load("data/deck/monsters.json")
    waves = camp["waves"]
    bosses = {int(k) for k in camp["bosses"]}

    pages = []
    for a, A in enumerate(rec["ages"], 1):
        ids = [r for r in sorted(recruits) if not recruits[r].get("retired") and int(recruits[r].get("age", 0)) == a]
        pages.append({"id": "age%d" % a, "name": "Age %s: %s" % (A["numeral"], A["name"]), "kind": "troops",
                      "slots": ["recruit:%s" % r for r in ids]})
    boss_fid_stage = {}
    army_stages = {}
    for s in sorted(int(k) for k in waves):
        army_stages.setdefault(waves[str(s)]["fid"], []).append(s)
    for fid, stages in sorted(army_stages.items(), key=lambda kv: kv[1][0]):
        slots = []
        for s in stages:
            if s in bosses:
                art = int(waves[str(s)]["skin"])  # the army's art id: the boss keeps its slot wherever it stands
                boss_fid_stage.setdefault(fid, art)
                slots.append("commander:%s@%d" % (fid, art))
        slots += ["faction:%s:%d" % (fid, u) for u in range(5)]
        pages.append({"id": "army_" + fid, "name": waves[str(stages[0])]["army"], "kind": "army", "stages": stages,
                      "slots": slots})
    retired = [r for r in sorted(recruits) if recruits[r].get("retired")]
    pages.append({"id": "retired", "name": "Retired", "kind": "retired",
                  "slots": ["recruit:%s" % r for r in retired] + ["monster:%s" % m for m in sorted(monsters)]})

    out = {"pages": pages, "boss_fid_stage": boss_fid_stage, "army_fids": sorted(army_stages),
           "rec_aliases": rec["aliases"]}
    with open(OUT, "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write("\n")
    print("wrote %s: %d pages (%d slots)" % (os.path.relpath(OUT, ROOT), len(pages), sum(len(p["slots"]) for p in pages)))


if __name__ == "__main__":
    main()
