#!/usr/bin/env python3
"""The player's soldiers: a pool separate from the 100 enemy armies. Writes data/deck/recruits.json.

Every soldier has a style (a set: Cadets, Terracotta, Dragons, Space Marines...), a category (brawler, reach, ranged,
support, economy), per-troop stats, a base rarity (packs only offer it at that rarity or above) and effects that resolve
BEFORE the battle into final Attack and Health (scripts/deck/deck_run.gd resolve()), Balatro-style:
  buff   {stat: atk|hp, op: add|mult, v, r: plots (0 = adjacent ring 1), to: all|style|cat:<c>|style:<s>}
  grow   {on: wave, stat: atk|hp|troops, v}        (kept on the stack for the run; troops in %)
  feed   {v}                                     (adjacent stacks gain v% troops each wave)
  gold_wave {v}, gold_kill {v} (per 10 kills), interest {v} (raises the interest cap), pack_extra {v},
  reroll_free {v}, rarity_up {v}
Battle keywords (reassemble, rise, regen, burn, charge, splash, range) are passed to the real-time battle.
Usage: python3 tools/build_recruits.py
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "deck")

# per-category base stats (per troop): hp, dmg, attack interval, range in tiles (0 = fists), troops per card
CAT = {
 "brawler": dict(hp=13, dmg=3, iv=0.8, rng=0, n=10),
 "reach":   dict(hp=11, dmg=3, iv=1.0, rng=2, n=9),
 "ranged":  dict(hp=7,  dmg=3, iv=1.3, rng=4, n=8),
 "support": dict(hp=9,  dmg=1, iv=1.2, rng=1, n=5),
 "economy": dict(hp=7,  dmg=1, iv=1.3, rng=1, n=4),
}

# style: name, description, palette (main, dark, light), set bonuses at 2/4/6 distinct units (the top tier capped at the style size)
STYLES = {
 "cadets": ("Cadets", "Raw recruits who get better every wave.", [[60, 80, 120], [30, 40, 60], [200, 190, 150]],
            [[{"stat": "atk", "op": "add", "v": 1}], [{"k": "grow_all", "stat": "atk", "v": 1}], [{"stat": "atk", "op": "mult", "v": 1.5}]]),
 "militia": ("Militia", "Cheap, many, and paid for by the village.", [[140, 100, 60], [70, 50, 30], [220, 200, 160]],
             [[{"stat": "hp", "op": "add", "v": 3}], [{"k": "troops_pct", "v": 0.2}], [{"stat": "hp", "op": "mult", "v": 1.4}]]),
 "knights": ("Knights", "Heavy horse and the heralds who drive them.", [[150, 160, 180], [60, 70, 90], [230, 210, 120]],
             [[{"k": "charge", "dmg": 2.0}], [{"stat": "hp", "op": "mult", "v": 1.3}], [{"stat": "atk", "op": "mult", "v": 1.5}]]),
 "samurai": ("Samurai", "Disciplined blades and drums.", [[170, 40, 40], [70, 20, 20], [230, 220, 200]],
             [[{"stat": "atk", "op": "add", "v": 2}], [{"k": "haste", "v": 0.2}], [{"stat": "atk", "op": "mult", "v": 1.6}]]),
 "vikings": ("Vikings", "The more they lose, the harder they hit.", [[110, 80, 60], [50, 40, 30], [200, 190, 170]],
             [[{"k": "fury", "v": 1.0}], [{"stat": "atk", "op": "mult", "v": 1.3}], [{"stat": "atk", "op": "mult", "v": 1.6}]]),
 "terracotta": ("Terracotta", "Clay soldiers that reassemble.", [[190, 110, 70], [110, 60, 40], [230, 190, 150]],
                [[{"k": "reassemble", "v": 0.2}], [{"stat": "hp", "op": "mult", "v": 1.3}], [{"k": "reassemble", "v": 0.5}]]),
 "legion": ("Legion", "Shields, javelins and standards.", [[170, 50, 50], [90, 30, 30], [230, 200, 120]],
            [[{"stat": "hp", "op": "add", "v": 4}], [{"k": "formation", "v": 2}], [{"stat": "hp", "op": "mult", "v": 1.6}]]),
 "marines": ("Marines", "Modern riflemen, medics and logistics.", [[80, 100, 60], [40, 50, 30], [200, 200, 170]],
             [[{"k": "range", "v": 1}], [{"stat": "atk", "op": "mult", "v": 1.3}], [{"k": "range", "v": 2}]]),
 "spacemarines": ("Space Marines", "Power armour from the far future.", [[50, 70, 150], [20, 30, 70], [220, 200, 90]],
                  [[{"stat": "hp", "op": "mult", "v": 1.25}], [{"stat": "atk", "op": "mult", "v": 1.3}], [{"stat": "hp", "op": "mult", "v": 1.6}]]),
 "pirates": ("Pirates", "Every kill pays.", [[60, 60, 70], [25, 25, 30], [220, 190, 80]],
             [[{"k": "gold_kill", "v": 1}], [{"stat": "atk", "op": "add", "v": 3}], [{"k": "gold_kill", "v": 3}]]),
 "arcane": ("Arcane", "Spellcasters and their enchantments.", [[100, 60, 170], [50, 30, 90], [220, 200, 255]],
            [[{"stat": "atk", "op": "add", "v": 2}], [{"k": "chain", "every": 3, "n": 2}], [{"stat": "atk", "op": "mult", "v": 1.7}]]),
 "undead": ("Undead", "The fallen rise again.", [[150, 160, 140], [60, 70, 60], [200, 230, 200]],
            [[{"k": "rise", "v": 0.2}], [{"stat": "hp", "op": "add", "v": 5}], [{"k": "rise", "v": 0.5}]]),
 "dragons": ("Dragons", "Few, huge, and on fire.", [[180, 60, 40], [90, 30, 20], [250, 200, 80]],
             [[{"k": "burn", "v": 0.3}], [{"stat": "hp", "op": "mult", "v": 1.4}], [{"stat": "atk", "op": "mult", "v": 1.8}]]),
 "constructs": ("Constructs", "Golems and clockwork that repair themselves.", [[150, 130, 100], [80, 70, 50], [220, 210, 170]],
                [[{"k": "regen", "v": 0.03}], [{"stat": "hp", "op": "mult", "v": 1.4}], [{"k": "regen", "v": 0.08}]]),
 "beasts": ("Beasts", "Packs, bears and their masters.", [[120, 100, 70], [60, 50, 35], [210, 190, 150]],
            [[{"k": "flank", "v": 0.3}], [{"stat": "atk", "op": "mult", "v": 1.3}], [{"k": "haste", "v": 0.3}]]),
 "warband": ("Warband", "The old monster recruits: goblins, wights and hexers.", [[90, 120, 80], [40, 60, 40], [200, 220, 180]],
             [[{"stat": "atk", "op": "add", "v": 1}], [{"stat": "hp", "op": "mult", "v": 1.2}], [{"stat": "atk", "op": "mult", "v": 1.4}]]),
}

# (id, name, style, category, base rarity, body, look, stat overrides, effects, description)
U = []


def u(id_, name, style, cat, r, body="soldier", look=None, fx=None, desc="", **st):
    U.append(dict(id=id_, name=name, style=style, cat=cat, r=r, body=body, look=look or {}, fx=fx or [], desc=desc, st=st))


B = lambda stat, op, v, r=1, to="all": {"k": "buff", "stat": stat, "op": op, "v": v, "r": r, "to": to}

# --- Cadets
u("cadet_brawler", "Boot-Camp Brawler", "cadets", "brawler", "common", look={"weapon": "fist", "helm": "cap"})
u("cadet", "Cadet", "cadets", "reach", "common", look={"weapon": "spear", "helm": "cap"}, fx=[{"k": "grow", "on": "wave", "stat": "atk", "v": 0.5}],
  desc="+0.5 ATK every wave it survives.")
u("cadet_marksman", "Cadet Marksman", "cadets", "ranged", "common", look={"weapon": "gun", "helm": "cap"})
u("drill_sergeant", "Drill Sergeant", "cadets", "support", "uncommon", look={"weapon": "fist", "helm": "cap"}, fx=[B("atk", "mult", 1.5, 3, "style:cadets")],
  desc="Cadets within 3 plots: x1.5 ATK.")
u("recruiting_officer", "Recruiting Officer", "cadets", "economy", "uncommon", look={"weapon": "none", "helm": "cap"}, fx=[{"k": "feed", "v": 10}],
  desc="Adjacent stacks gain 10% troops every wave.")
# --- Militia
u("pitchfork_brawler", "Pitchfork Brawler", "militia", "brawler", "common", look={"weapon": "club"})
u("militia_spear", "Militia Spears", "militia", "reach", "common", look={"weapon": "spear"}, n=12)
u("militia_archer", "Militia Archers", "militia", "ranged", "common", look={"weapon": "bow"})
u("village_priest", "Village Priest", "militia", "support", "common", look={"weapon": "staff", "helm": "hood"}, fx=[B("hp", "mult", 1.2, 1)],
  desc="Adjacent stacks: x1.2 HP.")
u("tax_collector", "Tax Collector", "militia", "economy", "common", look={"weapon": "none", "helm": "cap"}, fx=[{"k": "gold_wave", "v": 2}],
  desc="+2 gold after each wave.")
# --- Knights
u("mace_brother", "Mace Brother", "knights", "brawler", "uncommon", look={"weapon": "club", "helm": "bucket"}, hp=16)
u("knight", "Knight", "knights", "reach", "rare", body="mounted", look={"weapon": "spear", "shield": True, "mount": True, "helm": "bucket"},
  fx=[{"k": "charge", "dmg": 3.0}], hp=22, dmg=5, n=5, desc="Charges into the first enemy it meets.")
u("crossbow_squire", "Crossbow Squire", "knights", "ranged", "uncommon", look={"weapon": "bow", "helm": "bucket"}, dmg=4, iv=1.8)
u("herald", "Herald", "knights", "support", "rare", look={"weapon": "banner", "helm": "bucket"}, fx=[B("atk", "add", 3, 3, "style:knights")],
  desc="Knights within 3 plots: +3 ATK.")
u("royal_treasurer", "Royal Treasurer", "knights", "economy", "rare", look={"weapon": "none", "helm": "crown"}, fx=[{"k": "interest", "v": 2}],
  desc="Interest cap +2.")
# --- Samurai
u("sumo", "Sumo Wrestler", "samurai", "brawler", "uncommon", look={"weapon": "fist"}, hp=20, n=6)
u("samurai", "Samurai", "samurai", "reach", "rare", look={"weapon": "sword", "helm": "full"}, dmg=5)
u("yumi_archer", "Yumi Archer", "samurai", "ranged", "uncommon", look={"weapon": "bow", "helm": "full"})
u("taiko_drummer", "Taiko Drummer", "samurai", "support", "rare", look={"weapon": "drum"}, fx=[B("atk", "mult", 1.25, 2)],
  desc="All stacks within 2 plots: x1.25 ATK.")
u("rice_merchant", "Rice Merchant", "samurai", "economy", "uncommon", look={"weapon": "none", "helm": "hood"}, fx=[{"k": "gold_wave", "v": 1}, {"k": "interest", "v": 1}],
  desc="+1 gold per wave; interest cap +1.")
# --- Vikings
u("berserker", "Berserker", "vikings", "brawler", "uncommon", look={"weapon": "axe", "helm": "horn"}, fx=[{"k": "fury", "v": 1.0}], dmg=5)
u("shieldmaiden", "Shieldmaiden", "vikings", "reach", "common", look={"weapon": "spear", "shield": True, "helm": "horn"}, hp=14)
u("axe_thrower", "Axe Thrower", "vikings", "ranged", "uncommon", look={"weapon": "axe", "helm": "horn"}, rng=3, dmg=4)
u("skald", "Skald", "vikings", "support", "rare", look={"weapon": "drum", "helm": "fur"}, fx=[B("atk", "mult", 1.3, 2, "style:vikings")],
  desc="Vikings within 2 plots: x1.3 ATK.")
u("raider_chief", "Raider Chief", "vikings", "economy", "rare", look={"weapon": "axe", "helm": "horn"}, fx=[{"k": "gold_kill", "v": 2}],
  desc="+2 gold per 10 kills by your army.")
# --- Terracotta
u("clay_brawler", "Clay Brawler", "terracotta", "brawler", "common", look={"weapon": "fist", "helm": "topknot"}, fx=[{"k": "reassemble", "v": 0.15}])
u("terracotta_spear", "Terracotta Spearman", "terracotta", "reach", "uncommon", look={"weapon": "spear", "helm": "topknot"}, fx=[{"k": "reassemble", "v": 0.25}])
u("terracotta_xbow", "Terracotta Crossbowman", "terracotta", "ranged", "uncommon", look={"weapon": "bow", "helm": "topknot"}, fx=[{"k": "reassemble", "v": 0.2}], dmg=4, iv=1.7)
u("kiln_master", "Kiln Master", "terracotta", "support", "rare", look={"weapon": "staff", "helm": "topknot"}, fx=[B("hp", "mult", 1.4, 3, "style:terracotta")],
  desc="Terracotta within 3 plots: x1.4 HP.")
u("imperial_potter", "Imperial Potter", "terracotta", "economy", "rare", look={"weapon": "none", "helm": "topknot"}, fx=[{"k": "grow_style", "v": 5}],
  desc="Every Terracotta stack gains 5% troops each wave.")
# --- Legion
u("gladiator", "Gladiator", "legion", "brawler", "uncommon", look={"weapon": "sword", "helm": "full"}, dmg=5, n=6)
u("legionary", "Legionary", "legion", "reach", "common", look={"weapon": "sword", "shield": True, "helm": "full"}, hp=14)
u("pilum_thrower", "Pilum Thrower", "legion", "ranged", "common", look={"weapon": "spear", "helm": "full"}, rng=3, dmg=4)
u("signifer", "Signifer", "legion", "support", "uncommon", look={"weapon": "banner", "helm": "fur"}, fx=[B("atk", "add", 2, 1), B("hp", "add", 4, 1)],
  desc="Adjacent stacks: +2 ATK, +4 HP.")
u("quartermaster", "Quartermaster", "legion", "economy", "rare", look={"weapon": "none", "helm": "full"}, fx=[{"k": "pack_extra", "v": 1}],
  desc="Every booster shows one extra card.")
# --- Marines
u("cqb_marine", "CQB Marine", "marines", "brawler", "uncommon", look={"weapon": "fist", "helm": "combat"}, hp=15)
u("bayonet_marine", "Bayonet Marine", "marines", "reach", "uncommon", look={"weapon": "spear", "helm": "combat"})
u("marine_sniper", "Marine Sniper", "marines", "ranged", "rare", look={"weapon": "gun", "helm": "combat"}, rng=6, dmg=8, iv=2.5, n=4)
u("field_medic", "Field Medic", "marines", "support", "rare", look={"weapon": "none", "helm": "combat"}, fx=[B("hp", "mult", 1.4, 2)],
  desc="All stacks within 2 plots: x1.4 HP.")
u("logistics_officer", "Logistics Officer", "marines", "economy", "uncommon", look={"weapon": "none", "helm": "combat"}, fx=[{"k": "reroll_free", "v": 1}],
  desc="One free shop reroll every wave.")
# --- Space Marines
u("assault_marine", "Assault Marine", "spacemarines", "brawler", "epic", body="armour", look={"weapon": "fist"}, hp=30, dmg=7, n=4)
u("space_marine", "Space Marine", "spacemarines", "reach", "epic", body="armour", look={"weapon": "sword"}, hp=32, dmg=6, n=4)
u("heavy_bolter", "Heavy Gunner", "spacemarines", "ranged", "epic", body="armour", look={"weapon": "gun"}, hp=26, dmg=8, iv=1.0, n=3)
u("chaplain", "Chaplain", "spacemarines", "support", "legendary", body="armour", look={"weapon": "staff"}, fx=[B("atk", "mult", 1.5, 3, "style:spacemarines")], n=2,
  desc="Space Marines within 3 plots: x1.5 ATK.")
u("forge_master", "Forge Master", "spacemarines", "economy", "epic", body="armour", look={"weapon": "none"}, fx=[{"k": "rarity_up", "v": 1}], n=2,
  desc="Boosters roll one rarity step better more often.")
# --- Pirates
u("buccaneer", "Buccaneer", "pirates", "brawler", "common", look={"weapon": "fist", "helm": "bandana"})
u("cutlass_pirate", "Cutlass Pirate", "pirates", "reach", "common", look={"weapon": "sword", "helm": "tricorn"})
u("musket_pirate", "Musket Pirate", "pirates", "ranged", "uncommon", look={"weapon": "gun", "helm": "tricorn"}, dmg=5, iv=2.2)
u("shanty_singer", "Shanty Singer", "pirates", "support", "uncommon", look={"weapon": "drum", "helm": "bandana"}, fx=[B("atk", "mult", 1.15, 2)],
  desc="All stacks within 2 plots: x1.15 ATK.")
u("treasure_hunter", "Treasure Hunter", "pirates", "economy", "rare", look={"weapon": "none", "helm": "tricorn"}, fx=[{"k": "gold_kill", "v": 1}, {"k": "gold_wave", "v": 1}],
  desc="+1 gold per wave and +1 per 10 kills.")
# --- Arcane
u("battle_monk", "Battle Monk", "arcane", "brawler", "uncommon", look={"weapon": "fist", "helm": "hood"}, iv=0.6)
u("spellblade", "Spellblade", "arcane", "reach", "rare", look={"weapon": "sword", "helm": "hood"}, dmg=5, fx=[{"k": "burn", "v": 0.2}])
u("fire_mage", "Fire Mage", "arcane", "ranged", "rare", look={"weapon": "staff", "helm": "hood"}, dmg=6, iv=2.0, n=4, fx=[{"k": "splash", "r": 1}])
u("enchanter", "Enchanter", "arcane", "support", "epic", look={"weapon": "staff", "helm": "hood"}, fx=[B("atk", "mult", 1.35, 2)], n=3,
  desc="All stacks within 2 plots: x1.35 ATK.")
u("alchemist", "Alchemist", "arcane", "economy", "rare", look={"weapon": "staff", "helm": "hood"}, fx=[{"k": "gold_wave", "v": 1}, {"k": "interest", "v": 1}],
  desc="+1 gold per wave; interest cap +1.")
# --- Undead
u("ghoul", "Ghoul", "undead", "brawler", "common", look={"weapon": "fist", "helm": "skull"}, fx=[{"k": "rise", "v": 0.15}])
u("skeleton", "Skeleton Warrior", "undead", "reach", "common", look={"weapon": "sword", "helm": "skull"}, fx=[{"k": "rise", "v": 0.2}], n=12, hp=8)
u("skeleton_archer", "Skeleton Archer", "undead", "ranged", "uncommon", look={"weapon": "bow", "helm": "skull"}, fx=[{"k": "rise", "v": 0.15}])
u("necromancer", "Necromancer", "undead", "support", "epic", look={"weapon": "staff", "helm": "hood"}, fx=[B("hp", "add", 6, 3, "style:undead"), B("atk", "add", 2, 3, "style:undead")], n=3,
  desc="Undead within 3 plots: +2 ATK, +6 HP.")
u("grave_robber", "Grave Robber", "undead", "economy", "uncommon", look={"weapon": "none", "helm": "hood"}, fx=[{"k": "gold_wave", "v": 3}], hp=5,
  desc="+3 gold after each wave.")
# --- Dragons
u("whelp", "Dragon Whelp", "dragons", "brawler", "rare", body="dragon", look={"size": 0}, fx=[{"k": "burn", "v": 0.2}], hp=24, dmg=6, n=4)
u("drake_rider", "Drake Rider", "dragons", "reach", "epic", body="dragon", look={"size": 1}, hp=45, dmg=9, n=2, fx=[{"k": "charge", "dmg": 3.0}])
u("fire_drake", "Fire Drake", "dragons", "ranged", "epic", body="dragon", look={"size": 1}, hp=40, dmg=10, iv=2.0, rng=4, n=2, fx=[{"k": "splash", "r": 1}, {"k": "burn", "v": 0.3}])
u("dragon_priest", "Dragon Priest", "dragons", "support", "epic", look={"weapon": "staff", "helm": "horn"}, fx=[B("hp", "mult", 1.5, 3, "style:dragons"), B("atk", "mult", 1.2, 3, "style:dragons")], n=3,
  desc="Dragons within 3 plots: x1.5 HP, x1.2 ATK.")
u("dragon_hoard", "Dragon's Hoard", "dragons", "economy", "legendary", body="dragon", look={"size": 0}, fx=[{"k": "interest", "v": 3}], n=1, hp=30,
  desc="Interest cap +3: a hoard that grows.")
u("elder_dragon", "Elder Dragon", "dragons", "reach", "legendary", body="dragon", look={"size": 2}, hp=160, dmg=22, iv=1.8, n=1, fx=[{"k": "burn", "v": 0.4}, {"k": "splash", "r": 1}])
# --- Constructs
u("golem", "Stone Golem", "constructs", "brawler", "rare", body="golem", hp=60, dmg=8, iv=1.4, n=2, fx=[{"k": "regen", "v": 0.02}])
u("clockwork", "Clockwork Soldier", "constructs", "reach", "uncommon", body="robot", look={"weapon": "spear"}, fx=[{"k": "regen", "v": 0.03}])
u("ballista_auto", "Ballista Automaton", "constructs", "ranged", "rare", body="mech", dmg=9, iv=2.4, rng=5, n=2, hp=30)
u("tinker", "Tinker", "constructs", "support", "rare", look={"weapon": "staff", "helm": "cap"}, fx=[B("hp", "mult", 1.35, 2, "style:constructs"), B("atk", "add", 2, 2, "style:constructs")],
  desc="Constructs within 2 plots: x1.35 HP, +2 ATK.")
u("gear_mint", "Gear Mint", "constructs", "economy", "rare", body="mech", fx=[{"k": "gold_wave", "v": 2}, {"k": "grow", "on": "wave", "stat": "hp", "v": 2}], n=1, hp=40,
  desc="+2 gold per wave; gains 2 HP every wave.")
# --- Beasts
u("wolf_pack", "Wolf Pack", "beasts", "brawler", "common", body="hound", look={"size": 0}, n=8, hp=10, dmg=4, iv=0.7)
u("boar_rider", "Boar Rider", "beasts", "reach", "uncommon", body="mounted", look={"weapon": "spear", "mount": True}, fx=[{"k": "charge", "dmg": 2.0}], hp=16)
u("beast_hunter", "Beast Hunter", "beasts", "ranged", "common", look={"weapon": "bow", "helm": "fur"})
u("beastmaster", "Beastmaster", "beasts", "support", "rare", look={"weapon": "drum", "helm": "fur"}, fx=[B("atk", "mult", 1.4, 3, "style:beasts")],
  desc="Beasts within 3 plots: x1.4 ATK.")
u("trapper", "Trapper", "beasts", "economy", "uncommon", look={"weapon": "none", "helm": "fur"}, fx=[{"k": "gold_kill", "v": 1}, {"k": "pack_extra", "v": 1}],
  desc="+1 gold per 10 kills; boosters show one extra card.")
u("cave_bear", "Cave Bear", "beasts", "brawler", "rare", body="bear", hp=45, dmg=8, n=2)

# --- Warband: the old Monster recruits (data/deck/monsters.json keeps their stats and art); here they get a style,
# a category and resolve effects.
WARBAND = {
 "blade_goblin": ("brawler", []), "shield_husk": ("reach", []), "bog_spear": ("reach", []), "grave_marshal": ("reach", []),
 "bone_archer": ("ranged", []), "ash_hexer": ("ranged", []), "storm_harrier": ("ranged", []),
 "warhorn_caller": ("support", [B("atk", "mult", 1.25, 2)]),
 "banner_wight": ("support", [B("hp", "add", 4, 1)]),
 "bone_chirurgeon": ("support", [B("hp", "mult", 1.2, 1)]),
}


# effects that count once per unit: a second copy of the card (a split half, another rarity) adds nothing
STACKING = ("buff", "feed", "grow_style", "gold_wave", "gold_kill", "interest", "pack_extra", "reroll_free", "rarity_up")


def main():
    units = {}
    for e in U:
        base = dict(CAT[e["cat"]])
        base.update(e["st"])
        units[e["id"]] = {"name": e["name"], "style": e["style"], "cat": e["cat"], "r": e["r"], "body": e["body"], "look": e["look"],
                          "hp": base["hp"], "dmg": base["dmg"], "iv": base["iv"], "rng": base["rng"], "n": base["n"], "fx": e["fx"],
                          "desc": e["desc"], "src": "recruit"}
        if e["desc"] and any(f["k"] in STACKING for f in e["fx"]):
            units[e["id"]]["desc"] += " Copies don't stack."
    for mid, (cat, fx) in WARBAND.items():
        units[mid] = {"style": "warband", "cat": cat, "fx": fx, "src": "monster"}
    # set tiers count DISTINCT units of a style (split halves and other rarities of one soldier count once), so the
    # top tier asks for at most as many units as the style has
    size = {}
    for v in units.values():
        size[v["style"]] = size.get(v["style"], 0) + 1
    styles = {k: {"name": v[0], "desc": v[1], "colors": v[2],
                  "tiers": [{"n": min(n, size[k]), "fx": fx} for n, fx in zip((2, 4, 6), v[3])]}
              for k, v in STYLES.items()}
    out = {"units": units, "styles": styles,
           "starter": ["cadet", "militia_spear", "militia_archer"],
           "cats": ["brawler", "reach", "ranged", "support", "economy"],
           # the shop sells boosters only; three on offer after every wave (price = base + wave // per_wave)
           "shop": {"slots": 3, "per_wave": 10, "reroll": 2,
                    "kinds": {"attack": {"name": "Attack Booster", "desc": "Brawlers, reach and ranged soldiers.", "price": 4, "w": 3, "from": 1, "wrap": "shop_attack"},
                              "support": {"name": "Support Booster", "desc": "Drummers, medics, priests: cards that buff the stacks around them.", "price": 5, "w": 2, "from": 1, "wrap": "shop_support"},
                              "economy": {"name": "Economy Booster", "desc": "Tax collectors, treasurers, quartermasters: gold, interest and pack perks.", "price": 5, "w": 2, "from": 1, "wrap": "shop_economy"},
                              "style": {"name": "Style Booster", "desc": "Every card from one style: build toward its set bonus.", "price": 6, "w": 2, "from": 2, "wrap": "shop_style"},
                              "elite": {"name": "Elite Booster", "desc": "Rare or better, any style.", "price": 9, "w": 1, "from": 8, "wrap": "shop_elite"},
                              "mythic": {"name": "Mythic Booster", "desc": "Epic or better: dragons, space marines, the legendary few.", "price": 16, "w": 1, "from": 30, "wrap": "shop_mythic"}}},
           # gold: interest is +1 per `per` gold held at the end of a wave, up to `cap` (economy cards raise the cap)
           "interest": {"per": 10, "cap": 3},
           # what a stack sells back for: by rarity, plus 1 per `per_troops` troops
           "sell": {"rarity": [1, 2, 3, 5, 8, 12, 20], "per_troops": 10},
           # a recruit's stats rise by this factor for each rarity step above its base rarity
           "rarity_step": 1.2,
           "cat_names": {"brawler": "Brawler", "reach": "Reach", "ranged": "Ranged", "support": "Support", "economy": "Economy"}}
    json.dump(out, open(os.path.join(OUT, "recruits.json"), "w"), indent=1)
    by = {}
    for k, v in units.items():
        by.setdefault(v["style"], []).append(v["cat"])
    print("recruits:", len(units), "units in", len(styles), "styles")


if __name__ == "__main__":
    main()
