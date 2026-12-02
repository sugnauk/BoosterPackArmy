#!/usr/bin/env python3
"""The 100-stage campaign for the game: data/deck/campaign.json, from the blueprint (design/campaign/blueprint.json)
and the supplied, animated art (assets/gen/campaign/wNNN/units.json, from tools/animate_sprites.py).

  bosses   wave -> featured boss name, for all 100 stages (the blueprint's boss waves)
  waves    wave -> the stage's skin, for every stage with art:
             army    the blueprint army's name
             fid     the existing army whose rules and stats it fights with (the blueprint's legacy source army;
                     a new army borrows the nearest earlier stage's)
             units   the six enemy types in roster order: name, sprite (side), se, ne (three-quarter views)
             boss    the featured boss (name, sprite, se, ne), when the stage has one and its art
             pack    the boss pack's art id (tools/gen_packs.py), when there is one

Waves without art keep the existing armies until theirs arrives.
Usage: python3 tools/build_campaign.py
"""
import json
import os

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
    bosses = {}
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
            continue
        M = json.load(open(mp))

        def entry(u):
            base = "res://assets/gen/campaign/w%03d/%s" % (w, u["name"])
            e = {"name": u["unit"].replace("BOSS: ", ""), "sprite": base + ".png"}
            for v in ("se", "ne"):
                if v in u.get("views", []):
                    e[v] = "%s_%s.png" % (base, v)
            return e

        units = [entry(u) for u in M["units"] if not u["name"].startswith("boss_")]
        boss = next((entry(u) for u in M["units"] if u["name"].startswith("boss_")), None)
        waves[str(w)] = {"army": st["army"], "fid": fid, "units": units, "boss": boss,
                         "pack": "boss_%d" % w if ("boss_%d" % w) in packs else ""}
    out = {"bosses": bosses, "waves": waves}
    with open(os.path.join(ROOT, "data", "deck", "campaign.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("campaign: %d boss stages, %d stages with art: %s" % (len(bosses), len(waves), ", ".join(sorted(waves, key=int))))


if __name__ == "__main__":
    main()
