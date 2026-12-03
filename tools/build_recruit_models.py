#!/usr/bin/env python3
"""Which low-poly 3D model stands in for each of your recruits in the UI portraits.

Usage: python3 tools/build_recruit_models.py
Writes data/deck/recruit_models.json: {"units": {recruit id: "faction/unit"}}.

The campaign's armies all have 3D models (design/models3d -> data/deck/units3d.json); your own recruits
(data/deck/recruits.json) don't have their own yet. Each recruit borrows the closest campaign unit (same era, weapon
and role) for its portrait on the army tray, the unit inspector and the booster reveal (scripts/deck/unit_portrait.gd).
Recruits left out (the undead, the dragons, the warband's monsters: nothing in the campaign looks like them) keep their
sprite in the portrait frame.
"""
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")

STAND_IN = {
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


def main():
    idx = json.load(open(os.path.join(ROOT, "data/deck/units3d.json")))
    rec = json.load(open(os.path.join(ROOT, "data/deck/recruits.json")))
    bad = [f"{r} -> {k}" for r, k in STAND_IN.items() if k not in idx["units"]]
    bad += [f"{r}: not a recruit" for r in STAND_IN if r not in rec["units"]]
    if bad:
        print("unknown:", *bad, sep="\n  ")
        sys.exit(1)
    out = {"units": dict(sorted(STAND_IN.items()))}
    path = os.path.join(ROOT, "data/deck/recruit_models.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    left = sorted(set(rec["units"]) - set(STAND_IN))
    print(f"{len(STAND_IN)} recruits wear a stand-in model; {len(left)} keep their sprite: {', '.join(left)}")


if __name__ == "__main__":
    main()
