#!/usr/bin/env python3
"""The campaign's timeline: ten ages, 100 stages, and the armies' permanent art ids (design/campaign/roster.csv).

Shared by the campaign generators (build_campaign.py, build_formations.py, build_battlefields.py, build_abilities.py,
gen_globe.py, build_town.py, import_units3d.py, gen_packs.py ...). scripts/deck/campaign_ages.gd holds the same
AGE_END and STAGE_REMAP for the game; tests check the two agree.

Stage numbers and art ids:
  wave     the campaign stage (1-100), the army's place in the timeline. Ages end at AGE_END.
  art_id   the army's permanent id for its art, models and cards ("skin" in the game; card art keys w<art_id>_<unit>,
           binder slots ...@<art_id>, 3D models by_skin). For the armies of the first timeline it is their old stage
           number (1-100); armies added later count on from 101. Cuts and shifts in the timeline never change it.
  endless  roster.csv rows whose wave is "endless": armies cut from the campaign. They keep their art id, art, models
           and packs, and fight on in Endless mode and as Town raiders.

STAGE_REMAP (old stage -> new stage) is what an old save needs: every kept army's art id is its old stage.
Usage: python3 tools/campaign_stages.py   (checks roster.csv and prints the remap)
"""
import csv
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROSTER = os.path.join(ROOT, "design", "campaign", "roster.csv")

AGE_END = [11, 22, 31, 41, 51, 61, 71, 81, 90, 100]
AGES = ["Ancient Legends", "Classical Empires", "The Age of Legends", "The Age of Myth", "Medieval Warfare",
        "Exploration and Gunpowder", "Revolution and Empire", "The World Wars", "Cold War and Modern", "The Far Future"]
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
MYTH_AGE = 4
# old stages cut from the campaign (Endless and raids keep them) and the one army replaced in place
CUT = [9, 17, 26, 28, 46, 54, 67, 71, 82, 87]
REPLACED = {92: "Void Marine Chapter"}


def age_label(a):
    """'IV · The Age of Myth' for age 4 (1-based), as roster.csv writes it."""
    return "%s · %s" % (ROMAN[a - 1], AGES[a - 1])


def age_of(stage):
    """The age (1-10) of a campaign stage; 11 past the campaign (Endless)."""
    for a, e in enumerate(AGE_END):
        if stage <= e:
            return a + 1
    return len(AGE_END) + 1


def age_range(a):
    """(first, last) stage of age a (1-based)."""
    return (1 if a == 1 else AGE_END[a - 2] + 1, AGE_END[a - 1])


_rows = None


def rows():
    """Every roster.csv row as a dict (the csv columns; wave is an int, or "endless"; art_id an int; units a list)."""
    global _rows
    if _rows is None:
        out = []
        with open(ROSTER, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                if not r.get("army"):
                    continue
                d = dict(r)
                w = r["wave"].strip()
                d["wave"] = int(w) if w.isdigit() else w
                d["art_id"] = int(r["art_id"])
                d["units"] = [r[k].strip() for k in ("unit1", "unit2", "unit3", "unit4", "unit5", "unit6_optional") if r[k].strip()]
                d["roles"] = [x.strip() for x in (r.get("roles") or "").split("|") if x.strip()]
                d["legacy"] = int(r["legacy_source_wave"]) if r["legacy_source_wave"].strip() else None
                d["age_n"] = ROMAN.index(r["age"].split("·")[0].strip()) + 1
                out.append(d)
        _rows = out
    return _rows


def campaign():
    """The 100 campaign rows in stage order."""
    return sorted([r for r in rows() if isinstance(r["wave"], int)], key=lambda r: r["wave"])


def endless():
    """The cut armies (Endless and raids), in art-id order."""
    return sorted([r for r in rows() if r["wave"] == "endless"], key=lambda r: r["art_id"])


def stage_art():
    """{stage: art_id} for the 100 campaign stages."""
    return {r["wave"]: r["art_id"] for r in campaign()}


def art_stage():
    """{art_id: stage} for the campaign's armies (cut armies have none)."""
    return {r["art_id"]: r["wave"] for r in campaign()}


def by_art():
    """{art_id: row} for every army, campaign and Endless."""
    return {r["art_id"]: r for r in rows()}


def stage_remap():
    """{old stage: new stage} for every army of the first timeline still in the campaign."""
    return {r["art_id"]: r["wave"] for r in campaign() if r["art_id"] <= 100}


def check():
    """Raises AssertionError when roster.csv breaks the timeline's rules."""
    C = campaign()
    assert [r["wave"] for r in C] == list(range(1, 101)), "the campaign needs stages 1-100 once each"
    ids = [r["art_id"] for r in rows()]
    assert len(ids) == len(set(ids)), "art ids must be unique"
    for r in C:
        assert r["age"] == age_label(age_of(r["wave"])), "stage %d is in %r, not %r" % (r["wave"], r["age"], age_label(age_of(r["wave"])))
        assert len(r["units"]) == 6, "stage %d needs six units" % r["wave"]
        assert r["art_id"] <= 100 or r["legacy"], "new army %s needs a source army (legacy_source_wave)" % r["army"]
    E = endless()
    assert sorted(r["art_id"] for r in E if r["art_id"] in CUT) == CUT, "the cut armies are the Endless rows"
    myth = [r for r in C if r["age_n"] == MYTH_AGE]
    assert len(myth) == 10 and all(r["art_id"] > 100 for r in myth), "the Age of Myth is ten new armies"
    kept = sorted(stage_remap())
    assert kept == sorted(set(range(1, 101)) - set(CUT) - set(REPLACED)), "every old stage is kept, cut or replaced"
    for old, new in stage_remap().items():
        assert age_of(new) != MYTH_AGE
    for old, name in REPLACED.items():
        assert any(r["army"] == name and r["wave"] == old for r in C), name
    return True


def main():
    check()
    R = stage_remap()
    print("roster.csv: %d campaign stages in %d ages, %d Endless armies" % (len(campaign()), len(AGE_END), len(endless())))
    print("STAGE_REMAP = {%s}" % ", ".join("%d: %d" % (o, R[o]) for o in sorted(R)))


if __name__ == "__main__":
    sys.exit(main())
