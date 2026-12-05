#!/usr/bin/env python3
"""The player's troops: the v2 era roster (docs/tactical_design_v2.md section 6). Writes data/deck/recruits.json.

Source data: design/roster/player_roster.py (150 troops, 15 per age in 10 ages, their classes, branching upgrade lines,
Legends, Manuals, age sets, the migration of the old recruits) and design/roster/legacy_recruits.py (the 87 recruits of
v0.0.77, for the Retired binder page and refunds).

Every troop keeps the fields today's battle reads (scripts/deck/deck_cards.gd): hp, dmg, iv, rng (in the old range
tiles), n, body, look, cat and fx, worked out from its class, so the roster fights in the current sim while the new
battalion engine (lane A) reads the v2 fields: cls, age, plots, speed, arcs, block, ability, synergy, forms and orders.
A troop's "style" is its age ("age1".."age10"): age sets replace the old styles (section 6.10).

  buff   {stat: atk|hp, op: add|mult, v, r: plots, to: all|style|cat:<c>|cls:<c>}   (resolved before the battle)
  charge, splash, burn, regen, fury, wall, anti_charge, reassemble ...                 (battle keywords for today's sim)
Usage: python3 tools/build_recruits.py
"""
import json
import os
import sys

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "design", "roster"))
import player_roster as R  # noqa: E402
import legacy_recruits as L  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ability_short import short_of  # noqa: E402

OUT = os.path.join(ROOT, "data", "deck")
RARITY = {"C": "common", "U": "uncommon", "R": "rare", "E": "epic", "L": "legendary"}
RAR_ORDER = ["common", "uncommon", "rare", "epic", "legendary", "mythic", "secret"]

# ---- how a class fights in today's sim: the old category (deck_cards.gd cat: brawler, reach, ranged, support) and
# the weapon its projectiles follow
CLASS_CAT = {"LI": "brawler", "HI": "brawler", "SH": "brawler", "SP": "reach", "AR": "ranged", "SK": "ranged",
             "LC": "brawler", "HC": "reach", "AT": "ranged", "EN": "support", "SU": "support", "RG": "brawler",
             "EL": "brawler", "SG": "brawler"}
CLASS_LOOK = {"LI": {"weapon": "sword"}, "HI": {"weapon": "sword", "helm": "full"}, "SH": {"weapon": "sword", "shield": True},
              "SP": {"weapon": "spear", "shield": True}, "AR": {"weapon": "bow"}, "SK": {"weapon": "spear"},
              "LC": {"weapon": "sword", "mount": True}, "HC": {"weapon": "spear", "mount": True, "shield": True},
              "AT": {"weapon": "none"}, "EN": {"weapon": "none"}, "SU": {"weapon": "drum"},
              "RG": {"weapon": "spear", "shield": True, "helm": "full"}, "EL": {"weapon": "sword", "helm": "full"}, "SG": {"weapon": "none"}}
CLASS_BODY = {"LC": "mounted", "HC": "mounted", "AT": "siege", "SG": "siege"}
# bodies that differ from the class's (speed and size in today's sim)
BODY = {"war_chariot": "chariot", "golden_chariots": "chariot", "chariot_archers": "chariot", "war_elephant": "elephant",
        "war_mammoth": "mammoth", "drake_rider": "dragon", "elder_dragon": "dragon", "war_wolves": "hound", "cave_bear": "bear",
        "eagle_riders": "flyer", "dive_bombers": "flyer", "attack_helicopter": "flyer", "strike_drones": "drone",
        "repair_drones": "drone", "medium_tank": "tank", "heavy_tank": "tank", "mbt": "tank", "strider_mech": "mech",
        "titan_walker": "titan", "war_wagon": "wagon", "shield_automata": "robot", "railspear": "robot",
        "exo_trooper": "armour", "jump_troopers": "armour", "phase_knights": "armour", "psi_templar": "armour",
        "earth_shaper": "soldier", "siege_ram": "siege", "motorcycle_scouts": "mounted", "recon_jeeps": "mounted",
        "hover_skimmer": "mounted", "mech_infantry": "soldier"}
# battle keywords for today's sim, by troop (its ability in a word the sim knows)
KEYWORDS = {"greek_fire": [{"k": "burn", "v": 0.3}], "fire_mage": [{"k": "burn", "v": 0.3}], "elder_dragon": [{"k": "burn", "v": 0.4}],
            "flamethrower": [{"k": "burn", "v": 0.3}], "berserker": [{"k": "fury", "v": 1.0}],
            "immortals": [{"k": "reassemble", "v": 0.2}], "clone_infantry": [{"k": "reassemble", "v": 0.25}],
            "shield_automata": [{"k": "regen", "v": 0.02}], "repair_drones": [{"k": "regen", "v": 0.03}],
            "war_elephant": [{"k": "charge", "dmg": 2.0}], "war_mammoth": [{"k": "charge", "dmg": 2.5}],
            "apprentice": [{"k": "chain", "every": 3, "n": 2}], "mg_team": [{"k": "volley"}], "gatling_gun": [{"k": "volley"}],
            "arquebusier": [{"k": "volley"}], "line_infantry": [{"k": "volley"}], "qin_crossbow": [{"k": "volley"}],
            "tang_crossbow": [{"k": "volley"}], "samurai": [{"k": "cleave"}], "varangian": [{"k": "cleave"}]}
# support troops that heal (x HP to battalions within 2 plots) rather than drive (x ATK)
HEALERS = ("heal", "Patch", "Medic", "Medevac", "Repair", "Prayer", "Arcane shield", "Field dressing")

# card art and sprites: a troop that takes over an old recruit wears its picture (data/deck: rec_<id>.png and its card
# art) until its own art is drawn (lane D4); the rest wear their class's placeholder sprite and their 3D stand-in.
ART = {"club_band": "pitchfork_brawler", "spear_band": "militia_spear", "assyrian_archers": "militia_archer",
       "temple_drummers": "village_priest", "grenadier": "cadet_brawler", "line_infantry": "cadet", "green_rifle": "cadet_marksman",
       "old_guard": "drill_sergeant", "gallic_warband": "gladiator", "legionary": "legionary", "peltast": "pilum_thrower",
       "roman_medicus": "signifer", "hoplite": "terracotta_spear", "qin_crossbow": "terracotta_xbow", "scorpion": "kiln_master",
       "men_at_arms": "mace_brother", "round_table_knight": "knight", "longbowman": "crossbow_squire", "hospitallers": "herald",
       "berserker": "berserker", "shieldmaiden": "shieldmaiden", "francisca_throwers": "axe_thrower", "huscarl": "skald",
       "samurai": "samurai", "arquebusier": "musket_pirate", "ships_surgeon": "taiko_drummer", "privateer": "cutlass_pirate",
       "shield_squad": "cqb_marine", "mech_infantry": "bayonet_marine", "sniper": "marine_sniper", "field_medic": "field_medic",
       "jump_troopers": "assault_marine", "exo_trooper": "space_marine", "plasma_riflemen": "heavy_bolter", "phase_knights": "chaplain",
       "earth_shaper": "golem", "railspear": "clockwork", "railgun": "ballista_auto", "repair_drones": "tinker",
       "abbey_monks": "battle_monk", "spellblade": "spellblade", "fire_mage": "fire_mage", "enchanter": "enchanter",
       "scaleguard": "whelp", "drake_rider": "drake_rider", "elder_dragon": "elder_dragon", "war_wolves": "wolf_pack",
       "war_mammoth": "boar_rider", "cave_bear": "cave_bear", "beastmaster": "beastmaster"}
# the placeholder sprite of each class (an old recruit's), early ages (I-VI) and late (VII-X)
PLACEHOLDER = {"LI": ("pitchfork_brawler", "cadet_brawler"), "HI": ("mace_brother", "bayonet_marine"),
               "SH": ("legionary", "cqb_marine"), "SP": ("militia_spear", "bayonet_marine"), "AR": ("militia_archer", "cadet_marksman"),
               "SK": ("pilum_thrower", "marine_sniper"), "LC": ("boar_rider", "boar_rider"), "HC": ("knight", "knight"),
               "AT": ("kiln_master", "ballista_auto"), "EN": ("tinker", "tinker"), "SU": ("village_priest", "field_medic"),
               "RG": ("herald", "chaplain"), "EL": ("gladiator", "assault_marine"), "SG": ("golem", "golem")}

# ---- campaign roles -> class (section 6.9): captured enemy units take the class of their campaign role
ROLE_CLASS = {
    "Melee infantry": "LI", "Naval infantry": "LI", "Swarm infantry": "LI", "Shock infantry": "EL", "Elite infantry": "EL",
    "Shield infantry": "SH", "Spear infantry": "SP", "Anti-tank team": "SP", "Mechanised infantry": "HI", "Combat robot": "HI",
    "Engineer": "EN", "Trap specialist": "EN", "Signal support": "SU", "Command support": "SU", "Healing support": "SU",
    "Logistics support": "SU", "Relay drone": "SU", "Support drone": "SU", "Support vehicle": "SU",
    "Firearms infantry": "AR", "Ranged infantry": "AR", "Machine-gun team": "AR", "Skirmisher": "SK", "Scout": "SK",
    "Light cavalry": "LC", "Scout cavalry": "LC", "Ranged cavalry": "LC", "Aircraft": "LC", "Recon drone": "LC", "Combat drone": "LC",
    "Heavy cavalry": "HC", "Chariot": "HC", "Armoured vehicle": "HC", "Artillery": "AT", "Air defence": "AT", "Ranged support": "AT",
    "War beast": "SG", "Heavy combat robot": "SG",
}

# ---- the shop: one buy = one booster that waits unopened (DeckRun.buy). price = base + wave // per_wave, plus `rise`
# for every booster already bought this round (it resets when the next round starts). Tuned so a round's pay buys one
# booster, two with interest, selling or saving; the beaten army's own pack is the free one.
SHOP_KINDS = {
    "recruit": {"name": "Recruit Booster", "desc": "Troops of your age (and a few from the ages either side).", "price": 5, "w": 3, "from": 1, "wrap": "shop_recruit"},
    "attack": {"name": "Attack Booster", "desc": "Fighting troops of your age: infantry, cavalry, shooters.", "price": 5, "w": 2, "from": 1, "wrap": "shop_attack"},
    "support": {"name": "Support Booster", "desc": "Drummers, medics and engineers of your age: they lift the battalions around them.", "price": 6, "w": 1, "from": 3, "wrap": "shop_support"},
    "age": {"name": "Age Booster", "desc": "Every card from one age: build toward its age set.", "price": 7, "w": 2, "from": 2, "wrap": "shop_style"},
    "elite": {"name": "Elite Booster", "desc": "Rare or better, from your age.", "price": 10, "w": 1, "from": 8, "wrap": "shop_elite"},
    "mythic": {"name": "Mythic Booster", "desc": "Epic or better: the legendary few, now and then a Wonder of the Age of Myth.", "price": 18, "w": 1, "from": 30, "wrap": "shop_mythic"},
    "legend": {"name": "Legend Booster", "desc": "A Legend for your War Council: small numbers, big rules.", "price": 15, "w": 1, "from": 20, "wrap": "shop_mythic"},
    # the top of the pack ladder (scripts/deck/pack_tier.gd): late-campaign shop slots, rare and dear
    "general": {"name": "General's Legion", "desc": "Legendary or better: a commander's own picked troops.", "price": 30, "w": 0.5, "from": 40, "wrap": "legend"},
    "warlord": {"name": "Warlord's Grand Army", "desc": "Mythic or better: the finest soldiers of any age.", "price": 45, "w": 0.3, "from": 60, "wrap": "legend"},
}


def soldiers(n):
    """Authored troops -> soldiers on the card: about half, at least one (16 -> 8, 3 -> 2, 1 -> 1)."""
    return max(1, int(n / 2.0 + 0.5))


def troop_stats(t):
    tid, name, age, c, r, o = t[:6]
    k = R.CL[c]
    ak = R.AGE_K ** (age - 1)
    rk = R.RAR[r][1]
    n = o.get("n", k[1])
    hp = k[2] * ak * rk * o.get("hp", 1)
    atk = k[3] * ak * rk * o.get("atk", 1)
    # single-digit cards: about half the authored troops, each soldier worth k of them (as tools/build_roster.py)
    s = soldiers(n)
    return dict(n=s, k=round(n / float(s), 4), hp=round(hp, 1), dmg=round(atk, 2), iv=o.get("iv", k[4]), plots=o.get("rng", k[5]),
                speed=round(o.get("spd", k[6]) / 24.0, 2), arcs=list(o.get("arcs", k[7])), block=k[8])


def legacy_rng(c, plots):
    """The old range tiles today's sim reads (reach table: 0 fists .. 6 long guns)."""
    if c in ("AR", "SK", "AT") or (plots >= 4 and c not in ("SP",)):
        return 3 if plots <= 4 else 4 if plots <= 7 else 5 if plots <= 10 else 6
    return min(plots, 2)


def lines():
    succ, pred = {}, {}
    for _, cells in R.LINES:
        seq = [c.split(" / ") for c in cells if c is not None]
        for a, b in zip(seq, seq[1:]):
            for x in a:
                for y in b:
                    if y not in succ.setdefault(x, []):
                        succ[x].append(y)
                    if x not in pred.setdefault(y, []):
                        pred[y].append(x)
    return succ, pred


def class_fx(tid, c, ability, age):
    fx = [dict(e) for e in KEYWORDS.get(tid, [])]
    keys = {e["k"] for e in fx}
    if c == "HC" and "charge" not in keys:
        fx.append({"k": "charge", "dmg": 2.0})
    if c == "AT":
        fx.append({"k": "splash", "r": 1})
    if c == "SH":
        fx.append({"k": "wall"})
    if c == "SP":
        fx.append({"k": "anti_charge", "mult": 2.0})
    if c == "SU":
        if any(h in ability for h in HEALERS):
            fx.append({"k": "buff", "stat": "hp", "op": "mult", "v": 1.2, "r": 2, "to": "all"})
        else:
            fx.append({"k": "buff", "stat": "atk", "op": "mult", "v": 1.15, "r": 3, "to": "all"})
    if c == "EN":
        fx.append({"k": "buff", "stat": "hp", "op": "mult", "v": 1.1, "r": 1, "to": "all"})
    if c == "RG":
        fx.append({"k": "formation", "v": 2})
    return fx


def buff_desc(fx):
    for e in fx:
        if e["k"] == "buff":
            return " Battalions within %d plots: x%g %s." % (e["r"], e["v"], "HP" if e["stat"] == "hp" else "ATK")
    return ""


def card_texts(tid, ability, syn_kind, syn):
    """The card's ability box (name, rules text of at most about 140 characters) and its one-line synergy."""
    if tid in R.ABILITY_CARD:
        an, at = R.ABILITY_CARD[tid]
    else:
        an, at = ability.split(": ", 1)
    at = at.replace("×", "x")
    sn = syn.split(":")[0].split(" (")[0].rstrip(".").strip()
    st = syn.split(": ", 1)[1].strip() if ": " in syn else R.SYNERGY_TEXT.get(sn, "")
    if sn == "Hunt" and ": " in syn:
        st = syn.split(": ", 1)[1].strip()
    at, st = at[:1].upper() + at[1:], st[:1].upper() + st[1:]
    assert an and at and len(at) <= 145 and st and len(st) <= 120, (tid, len(at), sn, st)
    return an, at, sn, st.replace("×", "x"), "Deployment" if syn_kind == "D" else "Dynamic"


def main():
    succ, pred = lines()
    by_id = {t[0]: t for t in R.T}
    assert len(by_id) == 150, len(by_id)
    for a in range(1, 11):
        rs = sorted(t[4] for t in R.T if t[2] == a)
        assert len(rs) == 15 and rs.count("C") == 5 and rs.count("U") == 4 and rs.count("R") == 3 and rs.count("E") == 2 and rs.count("L") == 1, (a, rs)
    units = {}
    for t in R.T:
        tid, name, age, c, r, o, ability, syn_kind, syn, look_text = t
        S = troop_stats(t)
        texts = card_texts(tid, ability, syn_kind, syn)
        fx = class_fx(tid, c, ability, age)
        body = BODY.get(tid, CLASS_BODY.get(c, "soldier"))
        look = dict(CLASS_LOOK[c])
        if c in ("AR", "SK") and age >= 6 and tid not in ("inca_slingers", "sherwood_outlaw"):
            look["weapon"] = "gun"
        if c in ("SK",) and age < 6:
            look["weapon"] = "bow" if "bow" in ability.lower() else "spear"
        myth = age == 4
        ph = PLACEHOLDER[c][0 if age <= 6 else 1]
        units[tid] = {
            "name": name, "age": age, "cls": c, "cls_name": R.CL[c][0], "r": RARITY[r], "style": "age%d" % age,
            "n": S["n"], "k": S["k"], "hp": S["hp"], "dmg": S["dmg"], "iv": S["iv"], "rng": legacy_rng(c, S["plots"]),
            "plots": S["plots"], "speed": S["speed"], "arcs": S["arcs"], "block": S["block"],
            "cat": CLASS_CAT[c] if legacy_rng(c, S["plots"]) < 3 or c in ("SU", "EN") else "ranged",
            "body": body, "look": look, "fx": fx,
            "ability": ability, "syn_kind": "deployment" if syn_kind == "D" else "dynamic", "syn": syn, "look_text": look_text,
            # what the card and the inspector show: the ability box (name + rules text) and the one-line synergy
            "ability_name": texts[0], "ability_text": texts[1], "syn_name": texts[2], "syn_text": texts[3],
            # the one-line version for the art-first honours face (tools/ability_short.py)
            "ability_short": short_of(tid, texts[1]),
            "syn_line": "%s (%s): %s" % (texts[2], texts[4], texts[3]),
            "forms": [f.strip().rstrip("*") for f in R.FORM[c].split(",")], "orders": [x.strip().rstrip("*") for x in R.ORD[c].split(",")],
            "next": [] if myth else succ.get(tid, []), "prev": [] if myth else pred.get(tid, []), "ascend": myth,
            "set_w": R.SET_WEIGHT.get(tid, 1),
            "desc": texts[0] + ": " + texts[1] + buff_desc(fx),
            "src": "recruit", "art": ART.get(tid, ""), "sprite": ART.get(tid, ph),
        }
    # every line step points forward in age
    for tid, U in units.items():
        for nx in U["next"]:
            assert units[nx]["age"] > U["age"], (tid, nx)
    # ---- the retired cards: the 15 economy cards and the cut Undead keep their old picture for the binder's
    # Retired page; nothing offers them, and a run turns them into gold (economy) or their new troop (aliases)
    legacy = {e["id"]: e for e in L.U}
    retired = list(R.ECONOMY) + [e["id"] for e in L.U if e["style"] in R.RETIRED_STYLES and e["id"] not in R.ECONOMY]
    for oid in retired:
        e = legacy[oid]
        base = dict(L.CAT[e["cat"]])
        base.update(e["st"])
        units[oid] = {"name": e["name"], "age": 0, "cls": "", "r": e["r"], "style": "retired", "n": soldiers(base["n"]),
                      "k": round(base["n"] / float(soldiers(base["n"])), 4), "hp": base["hp"],
                      "dmg": base["dmg"], "iv": base["iv"], "rng": base["rng"], "cat": e["cat"], "body": e["body"], "look": e["look"],
                      "fx": [], "desc": "Retired: " + (e["desc"] or "a card of the old %s style." % L.STYLES[e["style"]][0]),
                      "src": "recruit", "retired": True, "old_style": e["style"], "art": oid, "sprite": oid,
                      "refund": e["cat"] == "economy"}
    aliases = dict(R.ALIASES)
    for oid in aliases:
        assert aliases[oid] in units and not units[aliases[oid]].get("retired"), oid
    # ---- age sets (section 6.10): tier 1 at 3 distinct troops of an age, tier 2 at 5. The rule is a keyword for the
    # battalion engine; until it reads them, each tier also carries a small stand-in (x1.1 HP, then x1.1 ATK).
    styles = {}
    for a in range(1, 11):
        rid, rname, rtext = R.AGE_SET[a]
        styles["age%d" % a] = {
            "name": R.AGES[a - 1][1], "numeral": R.AGES[a - 1][0], "age": a, "colors": R.AGE_COLORS[a],
            "desc": "Troops of %s (stages %s)." % (R.AGES[a - 1][1], R.AGES[a - 1][2]),
            "tiers": [{"n": 3, "name": R.DRILLED[1], "rule": R.DRILLED[2], "fx": [{"k": R.DRILLED[0]}, {"stat": "hp", "op": "mult", "v": 1.1}]},
                      {"n": 5, "name": rname, "rule": rtext, "fx": [{"k": rid}, {"stat": "atk", "op": "mult", "v": 1.1}]}]}
    styles["retired"] = {"name": "Retired", "numeral": "", "age": 0, "colors": [[120, 116, 110], [56, 54, 50], [210, 204, 196]],
                         "desc": "Cards of the old styles, kept in the Binder.", "tiers": []}
    classes = {c: {"name": v[0], "n": soldiers(v[1]), "plots": v[5], "speed": round(v[6] / 24.0, 2), "arcs": list(v[7]), "block": v[8],
                   "forms": [f.strip().rstrip("*") for f in R.FORM[c].split(",")], "form": R.FORM[c].split(",")[0].strip().rstrip("*"),
                   "orders": [x.strip().rstrip("*") for x in R.ORD[c].split(",")], "order": R.ORD[c].split(",")[0].strip().rstrip("*"),
                   "manual": {"name": R.MANUALS[c][0], "rules": [R.MANUALS[c][1], "+5%% HP and ATK for %s." % v[0].lower(), R.MANUALS[c][2]]},
                   "cat": CLASS_CAT[c], "cmd": 2 if c in ("AT", "SG") else 1}
               for c, v in R.CL.items()}
    legends = {lid: {"name": nm, "title": ti, "age": a, "rule": rule} for lid, nm, ti, a, rule in R.LEGENDS}
    sell_r = [1, 2, 3, 5, 8, 12, 20]
    out = {
        "units": units, "styles": styles, "classes": classes, "legends": legends, "council": R.COUNCIL,
        "ages": [{"numeral": A[0], "name": A[1], "stages": A[2]} for A in R.AGES],
        "aliases": aliases,
        "retired": retired,
        "retired_monsters": sorted(L.WARBAND),
        "refund": R.REFUND,
        "role_class": ROLE_CLASS,
        # mixed battalions (docs/tactical_design_v2.md section 17): rank slots, which classes a Support slot takes, how
        # many battalions you field, routes and triggers. DeckRun keeps the data; the planning UI and the sim build on it.
        "battalion": {"ranks": {"front": 2, "second": 2, "support": 1}, "rank_order": ["front", "second", "support"],
                      "support_classes": ["SU", "AT", "SG", "EN"], "slots": {"base": 3, "max": 6},
                      "max_waypoints": 3, "triggers": ["now", "after", "attacked", "engages", "signal"],
                      "after_s": [1, 20], "ends": ["hold", "engage", "pursue", "return"]},
        "starter": ["spear_band", "club_band", "slingers"],
        "cats": ["brawler", "reach", "ranged", "support"],
        # offers by age (section 6.8): [current, previous, next]; a next-age card is Rare or better. Myth troops are
        # offered at full odds in the Age of Myth, else only as the Wonder slot of Elite and Mythic boosters.
        "offers": {"shop": [80, 15, 5], "elite": [75, 15, 10], "next_min": "rare", "wonder": 0.02, "legend_mythic": 0.01},
        # the packs a win hands out (section 6.9): the beaten army's own pack (the only free pack), a boss's bigger one
        # the start of a run: a hand of `deal` different packs, the player picks `pick` of them; they open one after
        # another (each keeps the usual 2). "slots" fills a pack card by card from those kinds (the rest from its own
        # kind); "lean" rolls with the premium odds without the guarantee; with Merchant Princes the wildcard is premium
        "start": {"deal": 5, "pick": 3, "hand": [
            {"kind": "attack", "pitch": "Fighters to hold the line: infantry, cavalry, shooters."},
            {"kind": "support", "slots": ["support", "recruit", "recruit"],
             "pitch": "A drummer or medic, plus two recruits."},
            {"kind": "age", "pitch": "Cards of your age only: a head start on its age set."},
            {"kind": "recruit", "pitch": "All comers: your age and the ages either side."},
            {"kind": "recruit", "wild": True, "lean": True, "name": "Wildcard Booster", "wrap": "shop_elite",
             "pitch": "Anything at all, better odds of Rare+.",
             "merchant": "Merchant Princes: Rare or better guaranteed."}]},
        "packs": {"army": {"open": 3, "keep": 1, "floor": "uncommon"}, "boss": {"keep": 2, "floor": "rare"},
                  "climax_legend": True, "legend": {"open": 3, "keep": 1}},
        # retraining (section 6.7): 4 + 2 x target age + troops / 20 gold, once per battalion per wave; Myth troops
        # Ascend in place for the same price (x1.14 per stat per step). Veteran Cadre: +15% HP two or more ages behind.
        "retrain": {"base": 4, "per_age": 2, "per_troops": 20, "ascend_k": R.AGE_K, "veteran_hp": 0.15, "veteran_gap": 2},
        "age_k": R.AGE_K,
        "shop": {"slots": 3, "per_wave": 10, "reroll": 2, "rise": 3, "kinds": SHOP_KINDS, "manual": {"price": 6, "step": 4, "from": 10, "max": 3}},
        # gold: interest is +1 per `per` gold held at the end of a wave, up to `cap`
        "interest": {"per": 10, "cap": 3},
        # gold a wave pays, overriding data/deck/run.json (lane C tunes the economy here; the bots set these numbers)
        "gold": {"clear": 5, "per_10": 1, "boss": 5},
        # what a stack sells back for: by rarity, plus 1 per `per_troops` troops
        "sell": {"rarity": sell_r, "per_troops": 10},
        # a troop's stats rise by this factor for each rarity step above its base rarity
        "rarity_step": 1.2,
        "cat_names": {"brawler": "Melee", "reach": "Reach", "ranged": "Ranged", "support": "Support", "economy": "Economy"},
    }
    with open(os.path.join(OUT, "recruits.json"), "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    live = [u for u in units.values() if not u.get("retired")]
    print("recruits: %d troops in %d ages, %d retired cards, %d aliases, %d legends" % (
        len(live), 10, len(retired), len(aliases), len(legends)))


if __name__ == "__main__":
    main()
