#!/usr/bin/env python3
"""Which 3D model each of your troops wears (battle and UI portraits) until it has its own.

Usage: python3 tools/build_recruit_models.py
Writes data/deck/recruit_models.json: {"units": {troop id: "faction/unit"}}.

The 150 roster troops (data/deck/recruits.json, tools/build_recruits.py) have no models of their own yet (phase D3).
Each borrows, in order:
  1. its own model: every unit of the player's own factions (design/models3d/player/, marked "player" in
     data/deck/units3d.json; unit id = troop id) is picked up by itself once built and imported, and
     design/roster/troop_models.json ({troop id: "faction/unit"}) can name or override one by hand;
  2. the model of the old recruit it took over (OLD_STAND_IN, via the card it inherits: recruits.json "art"), when
     that model is of the troop's own age and class;
  3. a campaign unit of the same age and role (data/deck/units3d.json): the class's campaign roles, the closest name.
Troops without a match (the dragons) keep their sprite in the portrait frame.
"""
import json
import os
import re
import sys
import zlib

ROOT = os.path.join(os.path.dirname(__file__), "..")
OWN = os.path.join(ROOT, "design", "roster", "troop_models.json")

# the old recruits' stand-ins (v0.0.77): a troop that takes over an old recruit keeps its model
OLD_STAND_IN = {
    # cadets: modern drill
    "cadet_brawler": "union_army/union_bayonet_line",
    "cadet": "anglo_allied_army/highland_pikemen",
    "cadet_marksman": "british_army/riflemen",
    "drill_sergeant": "prussian_army/prussian_officer",
    "recruiting_officer": "continental_army/drum_major",
    # militia: village levies
    "pitchfork_brawler": "sherwood_outlaws/outlaw_brawlers",
    "militia_spear": "frankish_marches/spear_levies",
    "militia_archer": "sherwood_outlaws/sherwood_longbowmen",
    "village_priest": "crusader_army/crusader_chaplain",
    "tax_collector": "tudor_england/armoury_sergeant",
    # knights
    "mace_brother": "knights_templar/sergeants",
    "knight": "knights_errant/errant_knights",
    "crossbow_squire": "round_table_champions/crossbow_squires",
    "herald": "round_table_champions/herald",
    "royal_treasurer": "camelot/royal_herald",
    # samurai
    "sumo": "oda_clan/oda_brawlers",
    "samurai": "tokugawa_clan/samurai",
    "yumi_archer": "oda_clan/levy_archer",
    "taiko_drummer": "tokugawa_clan/tokugawa_war_drummers",
    "rice_merchant": "tokugawa_clan/tokugawa_banner_guard",
    # vikings
    "berserker": "viking_kingsguard/berserkers",
    "shieldmaiden": "viking_great_heathen_army/shieldmaiden",
    "axe_thrower": "viking_kingsguard/axe_throwers",
    "skald": "viking_kingsguard/norse_skald",
    "raider_chief": "viking_kingsguard/norse_axemen",
    # terracotta: the Qin
    "clay_brawler": "qin_dynasty/qin_brawlers",
    "terracotta_spear": "qin_dynasty/qin_spearmen",
    "terracotta_xbow": "qin_dynasty/crossbowmen",
    "kiln_master": "qin_dynasty/qin_war_drummers",
    "imperial_potter": "qin_dynasty/qin_banner_guard",
    # legion
    "gladiator": "roman_republic/roman_brawlers",
    "legionary": "roman_republic/legionaries",
    "pilum_thrower": "roman_republic/roman_skirmishers",
    "signifer": "roman_republic/roman_standard_bearer",
    "quartermaster": "roman_republic/centurions",
    # marines
    "cqb_marine": "korean_peoples_army/assault_infantry",
    "bayonet_marine": "allied_landing_forces/landing_infantry",
    "marine_sniper": "eastern_front_assault/snipers",
    "field_medic": "allied_landing_forces/combat_medics",
    "logistics_officer": "allied_supreme_headquarters/signal_officers",
    # space marines
    "assault_marine": "interstellar_expedition/interstellar_expedition_shock_troops",
    "space_marine": "interstellar_expedition/space_marines",
    "heavy_bolter": "genetic_supremacy/genetic_supremacy_riflemen",
    "chaplain": "solar_empire/sun_priests",
    "forge_master": "galactic_machine_empire/autonomous_legions",
    # pirates
    "buccaneer": "blackbeards_fleet/buccaneers",
    "cutlass_pirate": "caribbean_privateers/cutlass_captains",
    "musket_pirate": "blackbeards_fleet/flintlock_pistoleers",
    "shanty_singer": "caribbean_privateers/shanty_drummer",
    "treasure_hunter": "blackbeards_fleet/boatswain",
    # arcane
    "battle_monk": "han_dynasty/han_brawlers",
    "spellblade": "solar_empire/plasma_knights",
    "fire_mage": "bronze_age_tribe/bronze_age_shaman",
    "enchanter": "neanderthal_tribe/neanderthal_shaman",
    "alchemist": "ptolemaic_egypt/court_healer",
    # dragons: only the priest is a man
    "dragon_priest": "neanderthal_tribe/tribal_drummer",
    # constructs
    "golem": "nanite_collective/self_replicating_machines",
    "clockwork": "galactic_machine_empire/galactic_machine_shock_troops",
    "ballista_auto": "autonomous_republic/combat_robots",
    "tinker": "allied_landing_forces/combat_engineers",
    "gear_mint": "nanite_collective/assembler_drones",
    # beasts
    "wolf_pack": "genetic_supremacy/gene_hounds",
    "boar_rider": "mongol_vanguard/light_lancers",
    "beast_hunter": "neanderthal_tribe/hunters",
    "beastmaster": "bronze_age_tribe/tribesman",
    "trapper": "sherwood_outlaws/forest_trapper",
    "cave_bear": "neanderthal_tribe/neanderthal_cave_bear",
}



# the campaign roles a class can borrow a model from (the inverse of recruits.json "role_class"), best first
CLASS_ROLES = {
    "LI": ["Melee infantry", "Naval infantry", "Swarm infantry", "Shock infantry"],
    "HI": ["Mechanised infantry", "Combat robot", "Shock infantry", "Elite infantry", "Melee infantry"],
    "SH": ["Shield infantry", "Melee infantry", "Spear infantry"],
    "SP": ["Spear infantry", "Anti-tank team", "Shield infantry"],
    "AR": ["Ranged infantry", "Firearms infantry", "Machine-gun team"],
    "SK": ["Skirmisher", "Scout", "Ranged infantry", "Firearms infantry"],
    "LC": ["Light cavalry", "Scout cavalry", "Ranged cavalry", "Aircraft", "Combat drone", "Recon drone"],
    "HC": ["Heavy cavalry", "Chariot", "Armoured vehicle"],
    "AT": ["Artillery", "Air defence", "Ranged support"],
    "EN": ["Engineer", "Trap specialist", "Support vehicle"],
    "SU": ["Healing support", "Signal support", "Command support", "Logistics support", "Support drone"],
    "RG": ["Elite infantry", "Shield infantry", "Spear infantry"],
    "EL": ["Elite infantry", "Shock infantry", "Melee infantry"],
    "SG": ["War beast", "Heavy combat robot", "Artillery", "Armoured vehicle"],
}
# the campaign (units3d) age of each roster age: the Age of Myth borrows from the Age of Legends until its armies exist
ROSTER_TO_MODEL_AGE = {1: 1, 2: 2, 3: 3, 4: 3, 5: 4, 6: 5, 7: 6, 8: 7, 9: 8, 10: 9}


# nothing in the campaign looks like these: they keep their sprite
KEEP_SPRITE = {"elder_dragon", "drake_rider"}


def words(s):
    return {w for w in re.findall(r"[a-z]+", s.lower()) if len(w) > 2}


def player_models(idx):
    """Troop id -> its own model: the units of the player's factions (one per age; a later age wins a clash)."""
    own = {}
    for fid, F in sorted(idx["factions"].items(), key=lambda kv: (int(kv[1].get("age", 0)), kv[0])):
        if F.get("player"):
            for un in F["units"]:
                own[un] = "%s/%s" % (fid, un)
    return own


def main():
    idx = json.load(open(os.path.join(ROOT, "data/deck/units3d.json")))
    rec = json.load(open(os.path.join(ROOT, "data/deck/recruits.json")))
    own = {**player_models(idx), **(json.load(open(OWN)) if os.path.exists(OWN) else {})}
    bad = [f"{r} -> {k}" for r, k in list(OLD_STAND_IN.items()) + list(own.items()) if k not in idx["units"]]
    bad += [f"{r}: not a troop" for r in own if r not in rec["units"]]
    if bad:
        print("unknown:", *bad, sep="\n  ")
        sys.exit(1)
    # campaign units by (age, role), bosses left out
    pool = {}
    for fid, F in idx["factions"].items():
        if F.get("player"):
            continue  # a troop's own model is never another troop's stand-in
        for un in F["units"]:
            key = "%s/%s" % (fid, un)
            U = idx["units"].get(key)
            if U is None or U.get("boss"):
                continue
            pool.setdefault((int(F["age"]), U.get("role", "")), []).append((key, U["name"]))
    out, used, how = {}, set(), {"own": 0, "old": 0, "age": 0, "none": 0}
    troops = {k: u for k, u in rec["units"].items() if not u.get("retired")}
    for tid in sorted(troops, key=lambda k: (troops[k]["age"], k)):
        U = troops[tid]
        if tid in own:
            out[tid] = own[tid]
            how["own"] += 1
            continue
        if tid in KEEP_SPRITE:
            continue
        old = U.get("art", "")
        F_old = idx["factions"].get(OLD_STAND_IN.get(old, "/").split("/")[0], {})
        if old in OLD_STAND_IN and (old == tid or (int(F_old.get("age", 0)) == ROSTER_TO_MODEL_AGE[U["age"]]
                                     and idx["units"][OLD_STAND_IN[old]].get("role", "") in CLASS_ROLES[U["cls"]])):
            out[tid] = OLD_STAND_IN[old]
            used.add(out[tid])
            how["old"] += 1
            continue
        want = words(U["name"] + " " + U.get("look_text", ""))
        best = None
        a0 = ROSTER_TO_MODEL_AGE[U["age"]]
        # the troop's own age first, then the nearest ages
        for gap, age in sorted((abs(a - a0), a) for a in range(1, 10)):
            for ri, role in enumerate(CLASS_ROLES[U["cls"]]):
                for key, name in pool.get((age, role), []):
                    score = (-gap * 10 + len(want & words(name)) * 3 - ri - (5 if key in used else 0), zlib.crc32((tid + key).encode()) % 997)
                    if best is None or score > best[0]:
                        best = (score, key)
            if best is not None and gap >= 1:
                break
        if best is None:
            how["none"] += 1
            continue
        out[tid] = best[1]
        used.add(best[1])
        how["age"] += 1
    # the retired cards keep the stand-ins they had
    for rid, R in rec["units"].items():
        if R.get("retired") and rid in OLD_STAND_IN:
            out[rid] = OLD_STAND_IN[rid]
    path = os.path.join(ROOT, "data/deck/recruit_models.json")
    with open(path, "w") as f:
        json.dump({"units": dict(sorted(out.items()))}, f, indent=1)
        f.write("\n")
    left = sorted(set(troops) - set(out))
    print("troop models: %d own, %d from the old recruits, %d by age and role; %d keep their sprite: %s" % (
        how["own"], how["old"], how["age"], len(left), ", ".join(left)))


if __name__ == "__main__":
    main()
