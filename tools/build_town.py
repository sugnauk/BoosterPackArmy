#!/usr/bin/env python3
"""The Town: the incremental city-builder hub. Writes data/town/town.json (read by scripts/town/town_rules.gd).

The town starts at a campfire and grows through twelve eras, one per gating boss of the campaign. One currency, the
Treasury coin, comes from run score (Progress.finish_deck_run) and from the buildings' idle income (offline time is
capped). An era unlocks when its gate boss has been beaten in a run AND its milestone is paid; advancing renovates every
building into the new era's style (type and level are kept) and enlarges the land.

  eras        [{id, idx, name, gate [stages: any one of them opens the era], boss, milestone (coin), grid (tiles a
                side), unlocks [new building types], names {type: this era's name for it}, guard {...}, ability {...},
                king {hp, dmg}}]
              guard    the era's elite guard squad: 3D model keys (data/deck/units3d.json) from the gate boss's army
                       and FLAT stats (not scaled by stage: strong early, out-scaled late)
              ability  a king ability: cooldown, flat damage per hit (card units) and a cap (one cast deals at most
                       this share of the enemy army's full health), drawn with an enemy ability's FX (fx_ability: an
                       id in data/deck/abilities.json)
  types       building type -> {name, foot [w, h], cost [lv1, lv2, lv3] (era-0 coin; x era_mult^era and
              x count_growth^owned for a new one), coin_h [per level], pop [per level], jobs [per level], unlock (era),
              max (per town, 0 = no limit), run_bonus / appeal / king_hp [per level]}
  economy     score -> coin, era multiplier, offline cap, selling refund, bonus caps
  raids       defence raids: from era `min_era`, every interval_h on the real clock, an enemy wave of the current
              era's army, or every other raid one of the armies cut from the campaign (cut: art id -> the era it
              raids in, by where it stood in the first timeline); a win pays, a loss damages a building (repair fee)
  heroes      the hero offer after a decent run
  binder      pages of card slots (every collectible card: troops by age, each army's units and bosses, the Retired),
              with a coin reward per completed page. Boss slots name the army's art id ("commander:<fid>@<art id>":
              tools/campaign_stages.py), so a stage moved in the timeline keeps its collected cards
  folk_alias  art id -> the art id whose town folk stand in for it (the Age of Myth's armies walk as Camelot's folk
              until their own arrive)
  legacy      what old saves need to work out which bosses they already beat (the journal records armies, not stages);
              age_end is the campaign's (CampaignAges.AGE_END)
  art         sprite naming shared with the art pipeline: assets/gen/town/<era_id>/<type>_<level>.png
Pacing: tools/town_pacing.py simulates a player against this file (era 1 within the first session, era 12 ~100 h).
Usage: python3 tools/build_town.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import campaign_stages as CS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "town", "town.json")

# ------------------------------------------------------------------ tuning (see tools/town_pacing.py)
ERA_MULT = 1.32          # building costs grow by this per era
INCOME_MULT = 1.3        # idle income of every building grows by this per era (renovation pays)
COUNT_GROWTH = 1.07      # each extra building of a type costs this much more than the last
COIN_PER_SCORE = 0.05    # run score -> coin (before the market/wonder bonus)
MILESTONES = [0, 60, 1100, 2800, 5500, 9500, 19000, 30000, 42000, 56000, 72000, 88000, 115000]
OFFLINE_CAP_H = 10
INCOME_SCALE = 0.75       # scales every building's coin_h below (idle income vs run income)

# ------------------------------------------------------------------ building types
TYPES = {
    "homes": {"name": "Homes", "foot": [1, 1], "cost": [12, 40, 130], "coin_h": [0.3, 0.7, 1.5], "pop": [4, 9, 16], "jobs": [0, 0, 0],
              "unlock": 0, "max": 0, "desc": "Houses residents. Workplaces need people to staff them."},
    "food": {"name": "Food", "foot": [2, 2], "cost": [40, 130, 420], "coin_h": [1.5, 3.5, 7.5], "pop": [0, 0, 0], "jobs": [4, 8, 14],
             "unlock": 0, "max": 0, "desc": "Fields and stores: steady coin."},
    "workshop": {"name": "Workshop", "foot": [2, 2], "cost": [90, 290, 900], "coin_h": [3.0, 7.0, 15.0], "pop": [0, 0, 0], "jobs": [8, 15, 26],
                 "unlock": 1, "max": 0, "desc": "Crafts and trades: good coin, needs many workers."},
    "market": {"name": "Market", "foot": [2, 2], "cost": [150, 480, 1500], "coin_h": [1.5, 3.5, 7.0], "pop": [0, 0, 0], "jobs": [5, 9, 15],
               "unlock": 2, "max": 0, "run_bonus": [0.05, 0.1, 0.16], "desc": "Trade: more coin from every run."},
    "barracks": {"name": "Barracks", "foot": [2, 2], "cost": [120, 400, 1300], "coin_h": [0.0, 0.0, 0.0], "pop": [0, 0, 0], "jobs": [3, 6, 9],
                 "unlock": 1, "max": 2, "king_hp": [0.005, 0.01, 0.02], "desc": "Musters your elite guard, and toughens the king a little."},
    "decor": {"name": "Decoration", "foot": [1, 1], "cost": [20, 70, 220], "coin_h": [0.0, 0.0, 0.0], "pop": [0, 0, 0], "jobs": [0, 0, 0],
              "unlock": 0, "max": 0, "appeal": [0.01, 0.02, 0.035], "desc": "Makes the town pleasant: more idle income."},
    "wonder": {"name": "Wonder", "foot": [3, 3], "cost": [0, 600, 2400], "coin_h": [0.5, 2.0, 5.0], "pop": [2, 4, 8], "jobs": [0, 0, 0],
               "unlock": 0, "max": 1, "run_bonus": [0.0, 0.06, 0.12], "fixed": True,
               "desc": "The heart of the town. Its era's king ability is studied here."},
    "road": {"name": "Road", "foot": [1, 1], "cost": [2, 2, 2], "coin_h": [0.0, 0.0, 0.0], "pop": [0, 0, 0], "jobs": [0, 0, 0],
             "unlock": 0, "max": 0, "levels": 1, "flat": True, "desc": "Roads join up by themselves."},
    "hero_monument": {"name": "Hero Monument", "foot": [1, 1], "cost": [0, 0, 0], "coin_h": [0.0, 0.0, 0.0], "pop": [0, 0, 0], "jobs": [0, 0, 0],
                      "unlock": 0, "max": 0, "levels": 1, "item": True, "desc": "A statue of one of your heroes. For pride, not power."},
}
TYPE_ORDER = ["homes", "food", "workshop", "market", "barracks", "decor", "wonder", "road", "hero_monument"]

# ------------------------------------------------------------------ the era ladder
# guard stats are per soldier, in card units (like data/deck/run.json "arch" x quality): hp, dmg, iv, rng
ERAS = [
    {"id": "campfire", "name": "Campfire", "gate": [], "grid": 8,
     "names": {"homes": "Hide tent", "food": "Food cache", "decor": "Standing stone", "wonder": "Stone circle", "road": "Dirt path",
               "hero_monument": "Cairn"},
     "guard": None, "ability": None},
    {"id": "troy", "name": "Bronze Age Troy", "gate": [3], "grid": 10,
     "names": {"homes": "Mud-brick house", "food": "Granary", "workshop": "Bronze smithy", "barracks": "Wall tower",
               "decor": "Cypress and urns", "wonder": "Trojan citadel", "road": "Packed-earth road", "hero_monument": "Kouros statue"},
     "guard": {"name": "Trojan Spear Guard", "models": ["trojan_army/trojan_spearmen", "trojan_army/trojan_royal_guard"],
               "hp": 18, "dmg": 4.5, "iv": 1.0, "rng": 2, "n": 10, "role": "front"},
     "ability": {"id": "shield_wall", "name": "Shield Wall", "fx_ability": "testudo", "kind": "aura", "cd": 30, "dur": 5.0,
                 "dmg_cut": 0.35, "dmg": 0, "cap": 0.0, "desc": "Your army takes 35% less damage for 5 s."}},
    {"id": "qin", "name": "Qin China", "gate": [14], "grid": 12,
     "names": {"homes": "Courtyard house", "food": "Rice terrace", "workshop": "Dragon kiln", "market": "Silk market",
               "barracks": "Rammed-earth fort", "decor": "Stone lion", "wonder": "Pagoda", "road": "Flagstone road", "hero_monument": "Terracotta statue"},
     "guard": {"name": "Terracotta Guard", "models": ["qin_dynasty/qin_spearmen", "qin_dynasty/qin_banner_guard"],
               "hp": 20, "dmg": 5.0, "iv": 1.0, "rng": 2, "n": 11, "role": "front"},
     "ability": {"id": "crossbow_volley", "name": "Crossbow Volley", "fx_ability": "crossbow_volley", "kind": "volley", "cd": 26,
                 "dmg": 6, "cap": 0.08, "n": 30, "desc": "A rain of bolts on the thickest enemy pack."}},
    {"id": "rome", "name": "Imperial Rome", "gate": [18], "grid": 14,
     "names": {"homes": "Insula", "food": "Villa farm", "workshop": "Fabrica", "market": "Macellum", "barracks": "Castra",
               "decor": "Aqueduct arch", "wonder": "Colosseum", "road": "Roman road", "hero_monument": "Marble statue"},
     "guard": {"name": "Praetorians", "models": ["roman_republic/legionaries", "roman_republic/centurions"],
               "hp": 22, "dmg": 5.5, "iv": 1.0, "rng": 1, "n": 12, "role": "front"},
     "ability": {"id": "pilum_barrage", "name": "Pilum Barrage", "fx_ability": "pilum_volley", "kind": "volley", "cd": 24,
                 "dmg": 8, "cap": 0.09, "n": 30, "desc": "Javelins that break the enemy front."}},
    {"id": "egypt", "name": "Pharaoh's Egypt", "gate": [22], "grid": 16,
     "names": {"homes": "Mud-brick villa", "food": "Papyrus field", "workshop": "Mason's yard", "market": "Bazaar",
               "barracks": "Pylon fort", "decor": "Obelisk", "wonder": "Pyramid", "road": "Sand road", "hero_monument": "Sphinx statue"},
     "guard": {"name": "Medjay", "models": ["ptolemaic_egypt/egyptian_guards", "ptolemaic_egypt/nubian_archers"],
               "hp": 22, "dmg": 6.0, "iv": 1.1, "rng": 3, "n": 12, "role": "back"},
     "ability": {"id": "sun_blessing", "name": "Sun Blessing", "fx_ability": "holy_light", "kind": "aura", "cd": 32, "heal": 0.15,
                 "dmg": 0, "cap": 0.0, "desc": "Heals your army for 15% of its health."}},
    {"id": "camelot", "name": "Camelot", "gate": [24, 46], "grid": 18,
     "names": {"homes": "Thatched cottage", "food": "Watermill", "workshop": "Blacksmith", "market": "Market cross",
               "barracks": "Tiltyard", "decor": "Well", "wonder": "Castle", "road": "Cobbled lane", "hero_monument": "Knight's effigy"},
     "guard": {"name": "Knights of the Round Table", "models": ["camelot/legendary_knights", "camelot/camelot_men_at_arms"],
               "hp": 30, "dmg": 7.0, "iv": 1.1, "rng": 1, "n": 8, "role": "front", "mounted": True},
     "ability": {"id": "cavalry_charge", "name": "Cavalry Charge", "fx_ability": "lance_charge", "kind": "charge", "cd": 28,
                 "dmg": 12, "cap": 0.1, "desc": "Phantom lances ride down one lane."}},
    {"id": "tudor", "name": "Tudor Renaissance", "gate": [53, 57], "grid": 20,
     "names": {"homes": "Timber-framed house", "food": "Orchard", "workshop": "Printing shop", "market": "Timber hall",
               "barracks": "Gatehouse barracks", "decor": "Maypole", "wonder": "Globe theatre", "road": "Cobbled street",
               "hero_monument": "Bronze bust"},
     "guard": {"name": "Yeoman Guard", "models": ["tudor_england/billmen", "tudor_england/longbowmen"],
               "hp": 26, "dmg": 7.0, "iv": 1.0, "rng": 2, "n": 12, "role": "front"},
     "ability": {"id": "cannon_salvo", "name": "Cannon Salvo", "fx_ability": "cannon_skip", "kind": "skip", "cd": 26,
                 "dmg": 14, "cap": 0.1, "desc": "Roundshot skips through the enemy ranks."}},
    {"id": "japan", "name": "Feudal Japan", "gate": [59], "grid": 24,
     "names": {"homes": "Machiya", "food": "Rice paddy", "workshop": "Sake brewery", "market": "Tea house", "barracks": "Dojo",
               "decor": "Torii", "wonder": "Castle tenshu", "road": "Gravel road", "hero_monument": "Stone lantern statue"},
     "guard": {"name": "Samurai", "models": ["tokugawa_clan/samurai", "tokugawa_clan/tokugawa_spearmen"],
               "hp": 28, "dmg": 8.0, "iv": 1.0, "rng": 1, "n": 12, "role": "front"},
     "ability": {"id": "arrow_storm", "name": "Arrow Storm", "fx_ability": "arrow_storm", "kind": "volley", "cd": 24,
                 "dmg": 10, "cap": 0.1, "n": 40, "desc": "The sky darkens with arrows."}},
    {"id": "napoleon", "name": "Napoleonic Empire", "gate": [64], "grid": 26,
     "names": {"homes": "Townhouse", "food": "Boulangerie", "workshop": "Cannon foundry", "market": "Boulevard cafe",
               "barracks": "Caserne", "decor": "Fountain", "wonder": "Triumphal arch", "road": "Boulevard", "hero_monument": "Equestrian statue"},
     "guard": {"name": "Old Guard Grenadiers", "models": ["french_grande_armee/imperial_guard_grenadier", "french_grande_armee/imperial_guard"],
               "hp": 28, "dmg": 9.0, "iv": 1.2, "rng": 3, "n": 12, "role": "back"},
     "ability": {"id": "musket_volley", "name": "Musket Volley", "fx_ability": "musket_volley", "kind": "volley", "cd": 22,
                 "dmg": 12, "cap": 0.1, "n": 40, "desc": "A rolling volley from a phantom line."}},
    {"id": "industrial", "name": "1900s Industrial", "gate": [71, 73], "grid": 30,
     "names": {"homes": "Brick terrace", "food": "Cannery", "workshop": "Factory", "market": "Department store",
               "barracks": "Armoury", "decor": "Bandstand", "wonder": "Railway terminus", "road": "Paved road", "hero_monument": "Bronze statue"},
     "guard": {"name": "Riflemen", "models": ["union_high_command/union_infantry", "union_high_command/sharpshooters"],
               "hp": 30, "dmg": 10.0, "iv": 1.2, "rng": 4, "n": 12, "role": "back"},
     "ability": {"id": "artillery_barrage", "name": "Artillery Barrage", "fx_ability": "artillery_barrage", "kind": "walk", "cd": 28,
                 "dmg": 18, "cap": 0.11, "desc": "A walking barrage across the field."}},
    {"id": "artdeco", "name": "1940s Art Deco", "gate": [77], "grid": 32,
     "names": {"homes": "Apartment block", "food": "Diner", "workshop": "Assembly plant", "market": "Cinema arcade",
               "barracks": "Airfield hangar", "decor": "Neon sign", "wonder": "Deco skyscraper", "road": "Asphalt road", "hero_monument": "Deco statue"},
     "guard": {"name": "Paratroopers", "models": ["british_wartime_command/royal_marines", "british_wartime_command/bren_gun_teams"],
               "hp": 32, "dmg": 11.0, "iv": 1.1, "rng": 4, "n": 12, "role": "back"},
     "ability": {"id": "strafing_run", "name": "Strafing Run", "fx_ability": "strafing_run", "kind": "flyover", "cd": 26,
                 "dmg": 16, "cap": 0.08, "desc": "A fighter strafes an enemy lane."}},
    {"id": "coldwar", "name": "Cold War Concrete", "gate": [79, 82], "grid": 36,
     "names": {"homes": "Concrete block", "food": "Collective farm", "workshop": "Steel plant", "market": "Shopping centre",
               "barracks": "Bunker", "decor": "Red star monument", "wonder": "TV tower", "road": "Highway", "hero_monument": "Heroic statue"},
     "guard": {"name": "Spetsnaz", "models": ["soviet_red_army/red_army_infantry", "soviet_red_army/machine_gun_teams"],
               "hp": 34, "dmg": 12.0, "iv": 1.0, "rng": 4, "n": 12, "role": "back"},
     "ability": {"id": "rocket_barrage", "name": "Rocket Barrage", "fx_ability": "katyusha", "kind": "strike", "cd": 26,
                 "dmg": 18, "cap": 0.1, "desc": "A ripple of rockets saturates an area."}},
    {"id": "future", "name": "Future Megacity", "gate": [95, 100], "grid": 40,
     "names": {"homes": "Hab tower", "food": "Hydroponic farm", "workshop": "Fabricator", "market": "Sky plaza",
               "barracks": "Armour bay", "decor": "Holo tree", "wonder": "Arcology", "road": "Maglev way", "hero_monument": "Hologram"},
     "guard": {"name": "Power-Armour Troopers", "models": ["solar_empire/solar_shock_troops", "solar_empire/plasma_knights"],
               "hp": 40, "dmg": 14.0, "iv": 1.0, "rng": 3, "n": 12, "role": "front"},
     "ability": {"id": "orbital_strike", "name": "Orbital Strike", "fx_ability": "orbital_strike", "kind": "strike", "cd": 40,
                 "dmg": 30, "cap": 0.12, "desc": "A scaled-down beam from orbit."}},
]
# tuning over the table above: veterans should blitz the early stages (2-3 casts per early battle, a bigger guard) and
# still be out-scaled late (the damage stays flat)
ABILITY_CD_K = 0.5   # cooldowns x this (26 s -> 13 s)
GUARD_N_K = 1.5      # guard soldiers x this
GUARD_HP_K = 1.2     # guard health x this
GUARD_DMG_K = 1.25   # guard damage x this
ABILITY_CAP_K = 2.0  # the per-cast cap (share of the enemy army's health) x this: it only binds early, where the flat
                     # damage still kills
# king stat step per era (small, capped): +hp and +dmg share
KING_STEP = {"hp": 0.02, "dmg": 0.01, "hp_cap": 0.3, "dmg_cap": 0.12}
# second ability slot from this era on
SECOND_SLOT_ERA = 6


## The binder's page ids before the era roster (v0.0.84 and earlier): their claims carry over (TownRules.ensure).
LEGACY_PAGES = ["recruits", "warband", "era_troy", "era_qin", "era_rome", "era_egypt", "era_camelot", "era_tudor", "era_japan",
                "era_napoleon", "era_industrial", "era_artdeco", "era_coldwar", "era_future"]


def load(path):
    with open(os.path.join(ROOT, path)) as f:
        return json.load(f)


def main():
    camp = load("data/deck/campaign.json")
    units3d = load("data/deck/units3d.json")
    abil = load("data/deck/abilities.json")["abilities"]
    recruits = load("data/deck/recruits.json")["units"]
    monsters = load("data/deck/monsters.json")
    waves = camp["waves"]
    bosses = {int(k): v for k, v in camp["bosses"].items()}

    eras = []
    unlocked = set()
    for i, e in enumerate(ERAS):
        E = dict(e)
        E["idx"] = i
        E["milestone"] = MILESTONES[i]
        E["boss"] = " / ".join(bosses[s] for s in e["gate"])
        for s in e["gate"]:
            assert s in bosses, "gate %d is not a boss stage" % s
        new = [t for t in TYPE_ORDER if TYPES[t]["unlock"] == i and t not in unlocked]
        unlocked.update(new)
        E["unlocks"] = new
        E["king"] = {"hp": KING_STEP["hp"] if i > 0 else 0.0, "dmg": KING_STEP["dmg"] if i > 0 else 0.0}
        if E["guard"]:
            E["guard"] = dict(E["guard"])
            E["guard"]["n"] = int(round(E["guard"]["n"] * GUARD_N_K))
            E["guard"]["hp"] = round(E["guard"]["hp"] * GUARD_HP_K, 1)
            E["guard"]["dmg"] = round(E["guard"]["dmg"] * GUARD_DMG_K, 2)
            for m in E["guard"]["models"]:
                assert m in units3d["units"], "guard model %s missing" % m
        if E["ability"]:
            assert E["ability"]["fx_ability"] in abil, E["ability"]["fx_ability"]
            E["ability"] = dict(E["ability"])
            E["ability"]["cd"] = int(round(E["ability"]["cd"] * ABILITY_CD_K))
            src = abil[E["ability"]["fx_ability"]]
            E["ability"]["fx"] = src["fx"]
            # the enemy original's cap (at most), scaled by ABILITY_CAP_K
            E["ability"]["cap"] = round(min(float(E["ability"]["cap"]), float(src.get("cap", 0.1))) * ABILITY_CAP_K, 3)
        eras.append(E)
    types = {}
    for t in TYPES:
        assert TYPES[t]["unlock"] < len(ERAS)
        types[t] = dict(TYPES[t])
        types[t]["coin_h"] = [round(c * INCOME_SCALE, 3) for c in TYPES[t]["coin_h"]]

    # binder (docs/tactical_design_v2.md section 6.13): one page of troops per roster age, one page per campaign army
    # (its five unit types, as captured from its army packs, and each of its bosses), then the Retired page (the cut
    # recruits and the Warband). "legacy" lists the old page ids so old saves keep their claims (TownRules.ensure).
    rec = load("data/deck/recruits.json")
    pages = []
    for a, A in enumerate(rec["ages"], 1):
        ids = [r for r in sorted(recruits) if not recruits[r].get("retired") and int(recruits[r].get("age", 0)) == a]
        pages.append({"id": "age%d" % a, "name": "Age %s: %s" % (A["numeral"], A["name"]), "era": 0, "kind": "troops",
                      "slots": ["recruit:%s" % r for r in ids]})
    stage_era = {}
    prev = 0
    for E in eras[1:]:
        hi = max(E["gate"]) if E["idx"] == len(eras) - 1 else E["gate"][0]
        for s in range(prev + 1, hi + 1):
            stage_era[s] = E["idx"]
        prev = hi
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
        pages.append({"id": "army_" + fid, "name": waves[str(stages[0])]["army"], "era": stage_era.get(stages[0], len(eras) - 1),
                      "kind": "army", "stages": stages, "slots": slots})
    retired = [r for r in sorted(recruits) if recruits[r].get("retired")]
    pages.append({"id": "retired", "name": "Retired", "era": 0, "kind": "retired",
                  "slots": ["recruit:%s" % r for r in retired] + ["monster:%s" % m for m in sorted(monsters)]})
    for P in pages:
        P["reward"] = {"coin": int(round(len(P["slots"]) * 15 * ERA_MULT ** max(P["era"], 1) / 5.0) * 5)}

    # legacy: the journal records beaten armies, not stages. An army's earliest stage proves how far a run got (those
    # saves predate the Age of Myth: only the first timeline's armies count, at their new stages)
    fid_stages = {}
    for s, w in waves.items():
        if int(w["skin"]) <= 100:
            fid_stages.setdefault(w["fid"], []).append(int(s))

    # the cut armies raid the town in the era their old stage fell in (by the next surviving stage)
    remap = CS.stage_remap()
    gates = [max(E["gate"]) if E["gate"] else 0 for E in eras]
    cut = {}
    for art in camp["endless"]:
        nxt = next((remap[o] for o in range(art, 101) if o in remap), 100)
        e = next((i for i, g in enumerate(gates) if g and nxt <= g), len(eras) - 1)
        cut[str(art)] = max(1, e)
    # the Age of Myth's armies walk the town as Camelot's folk (art 27) until their own art arrives
    folk_alias = {str(a): 27 for a in range(101, 111)}
    folk_alias[str(111)] = 97
    legacy = {fid: {"min": min(v), "single": len(v) == 1} for fid, v in fid_stages.items()}

    out = {
        "eras": eras,
        "types": types,
        "type_order": TYPE_ORDER,
        "economy": {"coin_per_score": COIN_PER_SCORE, "era_mult": ERA_MULT, "income_mult": INCOME_MULT, "count_growth": COUNT_GROWTH,
                    "offline_cap_h": OFFLINE_CAP_H, "sell_refund": 0.5, "run_bonus_cap": 0.6, "appeal_cap": 0.3,
                    "unstaffed": 0.25, "start_coin": 40,
                    "king": KING_STEP, "second_slot_era": SECOND_SLOT_ERA,
                    "migration": {"per_resident": 4, "per_hero": 25, "per_building": 30, "cap": 1500}},
        "raids": {"min_era": 1, "interval_h": [8.0, 16.0], "grace_h": 6.0, "troops": [30, 6], "reward": [60, 1.0],
                  "repair": 0.5, "auto_win_needs_barracks": True, "cut": cut, "cut_every": 2,
                  "doc": "troops = troops[0] + troops[1]*era (flat); reward coin = reward[0]*era_mult^era (x reward[1]); repair fee = repair x the building's current-level cost"},
        "heroes": {"min_waves": 5, "min_bosses": 1, "max_offer_age_runs": 1},
        "binder": {"pages": pages, "boss_fid_stage": boss_fid_stage, "army_fids": sorted(army_stages),
                   "legacy_pages": LEGACY_PAGES, "rec_aliases": rec["aliases"]},
        "legacy": {"age_end": CS.AGE_END, "fids": legacy},
        "folk_alias": folk_alias,
        "art": {"building": "res://assets/gen/town/{era}/{type}_{level}.png", "road": "res://assets/gen/town/{era}/road_{mask}.png",
                "road_mask": {"N": 1, "E": 2, "S": 4, "W": 8, "doc": "N = (x, y-1), E = (x+1, y), S = (x, y+1), W = (x-1, y)"}},
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write("\n")
    print("wrote %s: %d eras, %d types, %d binder pages (%d slots)" % (
        os.path.relpath(OUT, ROOT), len(eras), len(TYPES), len(pages), sum(len(p["slots"]) for p in pages)))


if __name__ == "__main__":
    main()
