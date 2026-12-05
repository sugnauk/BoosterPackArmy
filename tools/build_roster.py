#!/usr/bin/env python3
"""Authoring script for the deckbuilder roster: the 100 armies (enemies you fight and recruit), their 7 rarity
variants, signature units and mechanics, plus the neutral Monster pack. Writes data/deck/*.json.

Edit the tables here (or the JSON directly) to rebalance. Historical entries are a preliminary roster, not
verified reconstructions; prehistoric and futuristic commanders are fictional; myth draws on traditional sources.
Usage: python3 tools/build_roster.py
"""
import json, os, hashlib, colorsys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "deck")
RAR = ["common", "uncommon", "rare", "epic", "legendary", "mythic", "secret"]

# ------------------------------------------------------------------ unit archetypes (per-troop stats at quality 1)
# hp, dmg, interval (s), range (tiles), base troops per card, role (front/back), body for art, extra effects
ARCH = {
 "infantry":    dict(hp=10, dmg=3, iv=1.0, rng=1, n=10, role="front", body="soldier", look={"weapon": "sword", "shield": True}),
 "axe":         dict(hp=11, dmg=4, iv=1.1, rng=1, n=9, role="front", body="soldier", look={"weapon": "axe"}),
 "spear":       dict(hp=9, dmg=2, iv=1.0, rng=2, n=10, role="front", body="soldier", look={"weapon": "spear", "shield": True}),
 "pike":        dict(hp=10, dmg=2, iv=1.1, rng=2, n=12, role="front", body="soldier", look={"weapon": "spear"}, fx=[{"k": "anti_charge", "mult": 2.0}]),
 "shield":      dict(hp=16, dmg=1, iv=1.0, rng=1, n=8, role="front", body="soldier", look={"weapon": "sword", "shield": True}, shield=6),
 "archer":      dict(hp=6, dmg=2, iv=1.25, rng=4, n=8, role="back", body="soldier", look={"weapon": "bow"}),
 "crossbow":    dict(hp=7, dmg=4, iv=2.0, rng=4, n=7, role="back", body="soldier", look={"weapon": "bow"}, fx=[{"k": "pierce", "n": 2}]),
 "slinger":     dict(hp=6, dmg=2, iv=1.1, rng=3, n=9, role="back", body="soldier", look={"weapon": "sling"}),
 "gunner":      dict(hp=7, dmg=6, iv=3.0, rng=4, n=7, role="back", body="soldier", look={"weapon": "gun"}, fx=[{"k": "volley"}]),
 "cavalry":     dict(hp=14, dmg=4, iv=1.2, rng=1, n=6, role="front", body="mounted", look={"weapon": "spear", "mount": True}, fx=[{"k": "charge", "dmg": 3.0}]),
 "heavy_cav":   dict(hp=20, dmg=5, iv=1.4, rng=1, n=5, role="front", body="mounted", look={"weapon": "spear", "shield": True, "mount": True}, fx=[{"k": "charge", "dmg": 4.0}]),
 "horse_archer":dict(hp=9, dmg=2, iv=1.0, rng=3, n=6, role="back", body="mounted", look={"weapon": "bow", "mount": True}, fx=[{"k": "mobility"}]),
 "camel":       dict(hp=13, dmg=3, iv=1.1, rng=2, n=6, role="front", body="mounted", look={"weapon": "spear", "mount": True}),
 "elephant":    dict(hp=60, dmg=10, iv=1.8, rng=1, n=2, role="front", body="elephant", fx=[{"k": "sweep"}, {"k": "knockback", "d": 0.8}]),
 "chariot":     dict(hp=25, dmg=5, iv=1.2, rng=1, n=3, role="front", body="chariot", fx=[{"k": "sweep"}, {"k": "charge", "dmg": 2.0}]),
 "siege":       dict(hp=12, dmg=12, iv=4.0, rng=6, n=2, role="back", body="siege", fx=[{"k": "splash", "r": 1}]),
 "cannon":      dict(hp=12, dmg=16, iv=4.5, rng=6, n=2, role="back", body="cannon", fx=[{"k": "splash", "r": 1}]),
 "wagon":       dict(hp=50, dmg=1, iv=1.5, rng=1, n=2, role="front", body="wagon", shield=12, fx=[{"k": "wall"}]),
 "berserker":   dict(hp=10, dmg=5, iv=0.8, rng=1, n=8, role="front", body="soldier", look={"weapon": "axe"}),
 "flail":       dict(hp=10, dmg=4, iv=1.0, rng=1, n=9, role="front", body="soldier", look={"weapon": "axe"}, fx=[{"k": "cleave"}]),
 "knight":      dict(hp=22, dmg=5, iv=1.2, rng=1, n=5, role="front", body="mounted", look={"weapon": "sword", "shield": True, "mount": True, "helm": "bucket"}, fx=[{"k": "charge", "dmg": 3.0}]),
 "elite":       dict(hp=16, dmg=5, iv=1.0, rng=1, n=6, role="front", body="soldier", look={"weapon": "sword", "shield": True}),
 "monk":        dict(hp=8, dmg=4, iv=0.7, rng=1, n=7, role="front", body="soldier", look={"weapon": "staff"}),
 "naval":       dict(hp=9, dmg=3, iv=1.0, rng=2, n=8, role="front", body="soldier", look={"weapon": "spear"}),
 # prehistoric
 "club":        dict(hp=11, dmg=3, iv=1.1, rng=1, n=10, role="front", body="caveman", look={"weapon": "club"}),
 "hunter":      dict(hp=7, dmg=2, iv=1.2, rng=3, n=8, role="back", body="caveman", look={"weapon": "spear"}),
 "mammoth":     dict(hp=70, dmg=10, iv=1.8, rng=1, n=2, role="front", body="mammoth", fx=[{"k": "knockback", "d": 1.0}, {"k": "sweep"}]),
 "sabretooth":  dict(hp=16, dmg=6, iv=0.8, rng=1, n=4, role="front", body="cat"),
 "trex":        dict(hp=90, dmg=16, iv=1.6, rng=1, n=1, role="front", body="trex", fx=[{"k": "knockback", "d": 1.5}]),
 "raptor":      dict(hp=10, dmg=4, iv=0.6, rng=1, n=8, role="front", body="raptor", fx=[{"k": "haste", "v": 0.3}]),
 "sauropod":    dict(hp=140, dmg=8, iv=2.2, rng=1, n=1, role="front", body="sauropod", fx=[{"k": "sweep"}, {"k": "knockback", "d": 1.0}]),
 "stego":       dict(hp=60, dmg=7, iv=1.6, rng=1, n=2, role="front", body="stego", fx=[{"k": "thorns", "v": 0.3}]),
 "trike":       dict(hp=70, dmg=9, iv=1.6, rng=1, n=2, role="front", body="trike", fx=[{"k": "charge", "dmg": 3.0}, {"k": "knockback", "d": 1.2}]),
 "ankylo":      dict(hp=90, dmg=6, iv=1.8, rng=1, n=2, role="front", body="ankylo", shield=20, fx=[{"k": "thorns", "v": 0.5}]),
 "arthropod":   dict(hp=5, dmg=1, iv=0.6, rng=1, n=24, role="front", body="bug"),
 "rhino":       dict(hp=55, dmg=8, iv=1.5, rng=1, n=2, role="front", body="rhino", fx=[{"k": "charge", "dmg": 3.0}]),
 "bear":        dict(hp=40, dmg=8, iv=1.2, rng=1, n=2, role="front", body="bear"),
 # myth
 "divine":      dict(hp=18, dmg=6, iv=1.2, rng=1, n=5, role="front", body="soldier", look={"weapon": "sword", "shield": True, "helm": "halo"}),
 "cyclops":     dict(hp=80, dmg=14, iv=2.0, rng=1, n=1, role="front", body="giant", fx=[{"k": "splash", "r": 1}]),
 "valkyrie":    dict(hp=12, dmg=4, iv=1.0, rng=2, n=6, role="back", body="flyer", fx=[{"k": "raise", "v": 0.15}]),
 "undead":      dict(hp=8, dmg=2, iv=1.0, rng=1, n=12, role="front", body="soldier", look={"weapon": "sword", "helm": "skull"}, fx=[{"k": "reassemble", "v": 0.3}]),
 "jackal":      dict(hp=14, dmg=5, iv=1.0, rng=1, n=6, role="front", body="jackal"),
 "beastman":    dict(hp=14, dmg=5, iv=0.9, rng=1, n=7, role="front", body="soldier", look={"weapon": "axe", "helm": "horn"}),
 "triton":      dict(hp=12, dmg=4, iv=1.0, rng=2, n=7, role="front", body="soldier", look={"weapon": "spear", "helm": "fur"}),
 "hound":       dict(hp=60, dmg=12, iv=1.4, rng=1, n=1, role="front", body="hound", fx=[{"k": "cleave"}]),
 "mage":        dict(hp=8, dmg=5, iv=2.0, rng=4, n=4, role="back", body="soldier", look={"weapon": "staff", "helm": "hood"}, fx=[{"k": "chain", "every": 1, "n": 2}]),
 # future
 "cyborg":      dict(hp=16, dmg=4, iv=1.0, rng=2, n=8, role="front", body="robot", fx=[{"k": "regen", "v": 0.03}]),
 "robot":       dict(hp=20, dmg=4, iv=1.2, rng=2, n=6, role="front", body="robot", fx=[{"k": "regen", "v": 0.05}]),
 "drone":       dict(hp=5, dmg=2, iv=0.8, rng=4, n=10, role="back", body="drone"),
 "tank":        dict(hp=70, dmg=15, iv=3.0, rng=5, n=1, role="back", body="tank", fx=[{"k": "splash", "r": 1}]),
 "plasma":      dict(hp=18, dmg=7, iv=1.1, rng=1, n=5, role="front", body="robot", look={"weapon": "sword"}, fx=[{"k": "burn", "v": 0.3}]),
 "nanite":      dict(hp=6, dmg=2, iv=0.8, rng=1, n=14, role="front", body="robot", fx=[{"k": "replicate", "v": 0.15}]),
 "supersoldier":dict(hp=22, dmg=6, iv=0.9, rng=2, n=5, role="front", body="robot", look={"weapon": "gun"}),
 "alien":       dict(hp=6, dmg=2, iv=0.6, rng=1, n=26, role="front", body="alien"),
 # category templates (brawlers fight with fists, supports drum or chant; see CATS below)
 "brawler":     dict(hp=12, dmg=3, iv=0.8, rng=0, n=10, role="front", body="soldier", look={"weapon": "fist"}),
 "drummer":     dict(hp=9, dmg=1, iv=1.2, rng=1, n=5, role="back", body="soldier", look={"weapon": "drum"}),
 "standard":    dict(hp=10, dmg=1, iv=1.2, rng=1, n=5, role="back", body="soldier", look={"weapon": "banner"}),
 "cave_fist":   dict(hp=12, dmg=3, iv=0.8, rng=0, n=10, role="front", body="caveman", look={"weapon": "fist"}),
 "cave_spear":  dict(hp=9, dmg=3, iv=1.0, rng=2, n=9, role="front", body="caveman", look={"weapon": "spear"}),
 "shaman":      dict(hp=8, dmg=1, iv=1.3, rng=1, n=4, role="back", body="caveman", look={"weapon": "staff"}),
 "oracle":      dict(hp=8, dmg=1, iv=1.3, rng=1, n=4, role="back", body="soldier", look={"weapon": "staff", "helm": "halo"}),
 "bot_fist":    dict(hp=14, dmg=3, iv=0.8, rng=0, n=9, role="front", body="robot", look={"weapon": "fist"}),
 "laser":       dict(hp=8, dmg=3, iv=1.1, rng=4, n=8, role="back", body="robot", look={"weapon": "gun"}),
 "relay_drone": dict(hp=6, dmg=1, iv=1.2, rng=1, n=4, role="back", body="drone"),
 "titan":       dict(hp=160, dmg=20, iv=2.4, rng=2, n=1, role="front", body="titan", fx=[{"k": "splash", "r": 1}, {"k": "regen", "v": 0.02}]),
}


# ------------------------------------------------------------------ soldiers per card (single digits)
# The tables give each card's troops as first authored ("n"). A card now musters about half as many soldiers, each
# worth the rest: it keeps its power as fewer, stronger soldiers. "n" becomes the soldier count and "k" how many of the
# authored troops one soldier stands for (HP, ATK and shield scale by k in battle, DeckCards.stats; the enemy's
# companies shrink by the same k, DeckRun.enemy_groups). The game caps a card at 9 soldiers after its rarity and
# finish (DeckCards.MAX_TROOPS) and folds the rest into the soldiers' strength too.
def soldiers(n):
    """Authored troops -> soldiers: about half, at least one (24 -> 12, 3 -> 2, 2 -> 1, 1 -> 1)."""
    return max(1, int(n / 2.0 + 0.5))


def rescale(d):
    old = d["n"]
    d["n"] = soldiers(old)
    d["k"] = round(old / float(d["n"]), 4)
    return d


for _a in ARCH.values():
    rescale(_a)

# ------------------------------------------------------------------ categories
# brawler (fists, claws, clubs), reach (spears, swords), ranged, support (buffs its own wave before the battle), elite
CATS = ["brawler", "reach", "ranged", "support", "elite"]
CAT_OF = {}
for _c, _l in {
    "brawler": "brawler cave_fist bot_fist club sabretooth raptor arthropod alien nanite monk beastman jackal bear berserker",
    "reach": "infantry axe spear pike shield naval divine undead triton cyborg robot plasma flail supersoldier cave_spear",
    "ranged": "archer crossbow slinger gunner horse_archer hunter mage drone valkyrie laser",
    "support": "drummer standard shaman oracle relay_drone",
    "elite": "elite cavalry heavy_cav knight camel elephant chariot siege cannon wagon mammoth trex sauropod stego trike ankylo rhino cyclops hound tank titan",
}.items():
    for _a in _l.split():
        CAT_OF[_a] = _c
assert all(a in CAT_OF for a in ARCH), [a for a in ARCH if a not in CAT_OF]
# the army's own names for slots its signature units don't fill ({s} = the army's short name)
TEMPLATE = {
 "historical": {"brawler": ("{s} Brawlers", "brawler"), "reach": ("{s} Spearmen", "spear"), "ranged": ("{s} Skirmishers", "slinger"),
                "support": ("{s} War Drummers", "drummer"), "elite": ("{s} Champions", "elite")},
 "prehistoric": {"brawler": ("{s} Bruisers", "cave_fist"), "reach": ("{s} Spear Band", "cave_spear"), "ranged": ("{s} Stone Hunters", "hunter"),
                 "support": ("{s} Shaman", "shaman"), "elite": ("{s} Cave Bear", "bear")},
 "myth": {"brawler": ("{s} Beastmen", "beastman"), "reach": ("{s} Guardians", "divine"), "ranged": ("{s} Sorcerers", "mage"),
          "support": ("{s} Oracle", "oracle"), "elite": ("{s} Giant", "cyclops")},
 "future": {"brawler": ("{s} Shock Troops", "bot_fist"), "reach": ("{s} Enforcers", "cyborg"), "ranged": ("{s} Riflemen", "laser"),
            "support": ("{s} Relay Drone", "relay_drone"), "elite": ("{s} Battle Tank", "tank")},
}
# shared basics per era: the rank and file every army of that era brings (tinted in the army's colours)
BASICS = {
 "historical": [("Levy Brawler", "brawler"), ("Levy Spearman", "spear"), ("Levy Archer", "archer"), ("Levy Drummer", "drummer")],
 "prehistoric": [("Tribesman", "cave_fist"), ("Spear Tribesman", "cave_spear"), ("Stone Thrower", "hunter"), ("Tribal Drummer", "shaman")],
 "myth": [("Thrall", "beastman"), ("Thrall Spearman", "triton"), ("Thrall Archer", "archer"), ("Thrall Chanter", "oracle")],
 "future": [("Patrol Bot", "bot_fist"), ("Security Bot", "robot"), ("Gun Drone", "drone"), ("Relay Drone", "relay_drone")],
}


def five(era, s, units):
    """Exactly one unit per category: the signature units take their own slot (or elite, then brawler); era templates fill the rest."""
    slot = {}
    for (un, arch) in units:
        c = CAT_OF[arch]
        for want in (c, "elite", "brawler", "reach", "ranged"):
            if want not in slot:
                slot[want] = (un, arch, True)
                break
    for c in CATS:
        if c not in slot:
            nm, arch = TEMPLATE[era][c]
            slot[c] = (nm.format(s=s), arch, False)
    return [(c,) + slot[c] for c in CATS]


# ------------------------------------------------------------------ faction mechanics (signature effects)
MECH = {
 "formation":   ("Formation discipline", "Each adjacent stack of the same unit adds 2 shield per troop", [{"k": "formation", "v": 2}]),
 "combined":    ("Combined arms", "+15% damage for each different adjacent unit type", [{"k": "combined", "v": 0.15}]),
 "resilience":  ("Defensive resilience", "The first time this stack would be wiped, 1 troop holds on", [{"k": "hold", "once": True}]),
 "elephants":   ("Elephant charges", "Opens the wave with a crushing charge down its lane", [{"k": "charge", "dmg": 6.0}]),
 "numbers":     ("Overwhelming numbers", "Cards bring double the troops", [{"k": "numbers", "v": 2.0}]),
 "gunpowder":   ("Gunpowder volleys", "Ranged stacks fire together for heavy damage", [{"k": "volley"}]),
 "hussar":      ("Winged charge", "A charge that tears through the whole lane", [{"k": "charge", "dmg": 5.0, "lane": True}]),
 "chariots":    ("Chariot warfare", "Sweeps every adjacent enemy", [{"k": "sweep"}]),
 "artillery":   ("Artillery dominance", "Long-range blasts that splash nearby squads", [{"k": "splash", "r": 1}, {"k": "range", "v": 2}]),
 "mobility":    ("Extreme mobility", "Shoots across lanes as if they were adjacent", [{"k": "mobility"}]),
 "immortals":   ("The reserve", "Fallen troops are replaced from a reserve after the wave", [{"k": "reserve", "v": 0.5}]),
 "siege":       ("Siegecraft", "Damage x2 against shielded and wall enemies", [{"k": "breaker", "v": 2.0}]),
 "discipline":  ("Disciplined ranks", "+1 shield per troop for each friendly stack in the same row", [{"k": "row_shield", "v": 1}]),
 "horsebow":    ("Horse archery", "Fires while the enemy closes; +1 range", [{"k": "range", "v": 1}, {"k": "mobility"}]),
 "terror":      ("Terror", "Hits slow the enemy squad", [{"k": "slow", "v": 0.4}]),
 "fury":        ("Berserk fury", "+10% damage for every 10% of the stack already lost", [{"k": "fury", "v": 1.0}]),
 "longbow":     ("Longbow mass", "More damage the farther away the target", [{"k": "ramp", "v": 0.15}, {"k": "range", "v": 1}]),
 "chivalry":    ("Chivalry", "Charges deal double to the first squad hit", [{"k": "charge", "dmg": 4.0}]),
 "zeal":        ("Holy zeal", "Heals 3% of the stack's HP per second", [{"k": "regen", "v": 0.03}]),
 "schiltron":   ("Schiltron", "Spear stacks gain shield per adjacent spear stack", [{"k": "formation", "v": 3}]),
 "mercenary":   ("Paid in gold", "Each wave cleared adds troops (more gold, more men)", [{"k": "replicate", "v": 0.1}]),
 "guerrilla":   ("Ambush", "The first attack each wave deals triple damage", [{"k": "ambush", "v": 3.0}]),
 "wagons":      ("Wagon fort", "Walls that shield the row behind them", [{"k": "wall"}, {"k": "cover", "v": 3}]),
 "capture":     ("Captives", "Kills add troops to this stack after the wave", [{"k": "capture", "v": 0.2}]),
 "slings":      ("Slingers' reach", "+2 range for slingers", [{"k": "range", "v": 2}]),
 "pikeshot":    ("Pike and shot", "+30% damage when pike and shot stacks are adjacent", [{"k": "combined", "v": 0.3}]),
 "drill":       ("Drill", "Attack speed +20%", [{"k": "haste", "v": 0.2}]),
 "knockback":   ("Earth-shaking", "Hits throw enemies back", [{"k": "knockback", "d": 1.2}]),
 "swarm":       ("The swarm", "+5% damage per 10 troops in the stack", [{"k": "swarm", "v": 0.05}]),
 "packhunt":    ("Pack hunting", "+40% damage to squads already engaged", [{"k": "flank", "v": 0.4}]),
 "selfrepair":  ("Self-repair", "Regenerates 5% HP per second", [{"k": "regen", "v": 0.05}]),
 "replicate":   ("Self-replication", "Grows 15% after every wave", [{"k": "replicate", "v": 0.15}]),
 "supernatural":("Divine power", "Every third attack calls lightning on up to two more squads", [{"k": "chain", "every": 3, "n": 2}]),
 "undying":     ("Undying", "30% of the fallen rise again mid-wave", [{"k": "reassemble", "v": 0.3}]),
 "clones":      ("Magical clones", "Starts the wave with 50% extra temporary troops", [{"k": "clone", "v": 0.5}]),
 "tides":       ("The tides", "Hits push enemies back and slow them", [{"k": "knockback", "d": 0.6}, {"k": "slow", "v": 0.3}]),
 "timewarp":    ("Time warp", "Attack speed +30% and enemies nearby slowed", [{"k": "haste", "v": 0.3}, {"k": "slow", "v": 0.2}]),
 "burn":        ("Plasma", "Hits burn for 30% extra damage over time", [{"k": "burn", "v": 0.3}]),
 "cossacks":    ("Cossack raids", "Mobility plus ambush", [{"k": "mobility"}, {"k": "ambush", "v": 2.0}]),
 "impaler":     ("Impaler", "Thorns: attackers take 40% of their damage back", [{"k": "thorns", "v": 0.4}]),
 "mark":        ("Hunter's mark", "Hits mark targets; marked enemies take +1 damage per troop", [{"k": "mark", "t": 3}, {"k": "bonus_vs_mark", "v": 1}]),
}

# ------------------------------------------------------------------ the 100 armies
# (id, name, era, commander, [(unit name, archetype), ...], mechanic, flagship showcase or "")
R = [
 ("macedon", "Macedonian Empire", "historical", "Alexander the Great", [("Companion Cavalry", "heavy_cav"), ("Phalangites", "pike")], "combined", "Combined arms"),
 ("rome", "Roman Republic", "historical", "Julius Caesar", [("Legionaries", "shield"), ("Centurions", "elite")], "formation", "Formation discipline"),
 ("sparta", "Spartan Army", "historical", "Leonidas I", [("Spartan Hoplites", "shield"), ("Helot Skirmishers", "slinger")], "resilience", "Defensive resilience"),
 ("carthage", "Carthaginian Army", "historical", "Hannibal Barca", [("War Elephants", "elephant"), ("Numidian Cavalry", "horse_archer")], "elephants", "Elephant charges"),
 ("egypt", "Egyptian New Kingdom", "historical", "Ramesses II", [("Chariots", "chariot"), ("Archers", "archer")], "chariots", "Chariot warfare"),
 ("persia", "Achaemenid Persian Empire", "historical", "Xerxes I", [("Persian Immortals", "spear"), ("Persian Archers", "archer")], "immortals", ""),
 ("qin", "Qin Dynasty", "historical", "Qin Shi Huang", [("Crossbowmen", "crossbow"), ("Qin Chariots", "chariot")], "numbers", "Overwhelming numbers"),
 ("assyria", "Neo-Assyrian Empire", "historical", "Ashurbanipal", [("Siege Engineers", "siege"), ("Heavy Infantry", "shield")], "siege", ""),
 ("babylon", "Neo-Babylonian Empire", "historical", "Nebuchadnezzar II", [("Spearmen", "spear"), ("Archers", "archer")], "discipline", ""),
 ("huns", "Hunnic Empire", "historical", "Attila the Hun", [("Mounted Archers", "horse_archer"), ("Hunnic Lancers", "cavalry")], "terror", ""),
 ("maurya", "Mauryan Empire", "historical", "Chandragupta Maurya", [("Armoured War Elephants", "elephant"), ("Mauryan Archers", "archer")], "elephants", ""),
 ("epirus", "Kingdom of Epirus", "historical", "Pyrrhus", [("Pikemen", "pike"), ("War Elephants", "elephant")], "combined", ""),
 ("seleucid", "Seleucid Empire", "historical", "Antiochus III", [("Cataphracts", "heavy_cav"), ("Phalangites", "pike")], "chivalry", ""),
 ("gaul", "Gallic Confederation", "historical", "Vercingetorix", [("Celtic Warriors", "berserker"), ("Gallic Cavalry", "cavalry")], "fury", ""),
 ("byzantium", "Eastern Roman Empire", "historical", "Belisarius", [("Bucellarii", "heavy_cav"), ("Skutatoi", "shield")], "discipline", ""),
 ("mongol", "Mongol Empire", "historical", "Genghis Khan", [("Horse Archers", "horse_archer"), ("Kheshig", "heavy_cav")], "mobility", "Extreme mobility"),
 ("viking", "Viking Great Heathen Army", "historical", "Ivar the Boneless", [("Norse Axemen", "axe"), ("Shield Warriors", "shield")], "fury", ""),
 ("england", "English Medieval Army", "historical", "Henry V", [("English Longbowmen", "archer"), ("Men-at-Arms", "elite")], "longbow", ""),
 ("france", "French Royal Army", "historical", "Joan of Arc", [("Knights", "knight"), ("Men-at-Arms", "elite")], "chivalry", ""),
 ("ayyubid", "Ayyubid Sultanate", "historical", "Saladin", [("Mounted Archers", "horse_archer"), ("Heavy Cavalry", "heavy_cav")], "horsebow", ""),
 ("templar", "Knights Templar", "historical", "Jacques de Molay", [("Templar Knights", "knight"), ("Sergeants", "spear")], "zeal", ""),
 ("hre", "Holy Roman Empire", "historical", "Frederick Barbarossa", [("Imperial Knights", "knight"), ("Landsknechts", "pike")], "chivalry", ""),
 ("teutonic", "Teutonic Order", "historical", "Ulrich von Jungingen", [("Teutonic Knights", "knight"), ("Crossbowmen", "crossbow")], "zeal", ""),
 ("scotland", "Scottish Army", "historical", "Robert the Bruce", [("Schiltron Spearmen", "pike"), ("Highlanders", "berserker")], "schiltron", ""),
 ("timurid", "Timurid Empire", "historical", "Timur", [("Armoured Cavalry", "heavy_cav"), ("Mounted Archers", "horse_archer")], "terror", ""),
 ("mamluk", "Mamluk Sultanate", "historical", "Baybars", [("Elite Mamluk Cavalry", "heavy_cav"), ("Mamluk Archers", "horse_archer")], "horsebow", ""),
 ("blackarmy", "Hungarian Black Army", "historical", "Matthias Corvinus", [("Mercenaries", "elite"), ("Armoured Infantry", "shield")], "mercenary", ""),
 ("khmer", "Khmer Empire", "historical", "Jayavarman VII", [("War Elephants", "elephant"), ("Khmer Infantry", "spear")], "elephants", ""),
 ("mali", "Mali Empire", "historical", "Mansa Musa", [("Mande Cavalry", "cavalry"), ("Archers", "archer")], "mercenary", ""),
 ("ottoman", "Ottoman Empire", "historical", "Mehmed II", [("Janissaries", "gunner"), ("Siege Artillery", "cannon")], "gunpowder", ""),
 ("oda", "Oda Clan", "historical", "Oda Nobunaga", [("Matchlock Ashigaru", "gunner"), ("Samurai", "elite")], "gunpowder", "Gunpowder warfare"),
 ("takeda", "Takeda Clan", "historical", "Takeda Shingen", [("Samurai Cavalry", "cavalry"), ("Ashigaru Spears", "pike")], "chivalry", ""),
 ("tokugawa", "Tokugawa Clan", "historical", "Tokugawa Ieyasu", [("Samurai", "elite"), ("Matchlock Infantry", "gunner")], "discipline", ""),
 ("ming", "Ming Dynasty", "historical", "Qi Jiguang", [("Mandarin Duck Spearmen", "pike"), ("Gunpowder Infantry", "gunner")], "pikeshot", ""),
 ("shuhan", "Shu Han", "historical", "Liu Bei", [("Elite Infantry", "elite"), ("Repeating Crossbowmen", "crossbow")], "drill", ""),
 ("caowei", "Cao Wei", "historical", "Cao Cao", [("Tiger Leopard Cavalry", "heavy_cav"), ("Spearmen", "spear")], "chivalry", ""),
 ("joseon", "Joseon Korea", "historical", "Yi Sun-sin", [("Archers", "archer"), ("Naval Marines", "naval")], "tides", ""),
 ("mughal", "Mughal Empire", "historical", "Akbar the Great", [("War Elephants", "elephant"), ("Mughal Cavalry", "cavalry")], "artillery", ""),
 ("aztec", "Aztec Empire", "historical", "Moctezuma II", [("Jaguar Warriors", "elite"), ("Eagle Warriors", "berserker")], "capture", ""),
 ("inca", "Inca Empire", "historical", "Pachacuti", [("Slingers", "slinger"), ("Mace Warriors", "infantry")], "slings", ""),
 ("burma", "Burmese Empire", "historical", "Bayinnaung", [("War Elephants", "elephant"), ("Royal Infantry", "spear")], "elephants", ""),
 ("siam", "Siamese Kingdom", "historical", "Naresuan", [("Elephant Cavalry", "elephant"), ("Swordsmen", "infantry")], "guerrilla", ""),
 ("poland", "Polish-Lithuanian Commonwealth", "historical", "John III Sobieski", [("Winged Hussars", "knight"), ("Haiduks", "gunner")], "hussar", "Devastating cavalry charges"),
 ("tercios", "Spanish Tercios", "historical", "Duke of Alba", [("Pikemen", "pike"), ("Arquebusiers", "gunner")], "pikeshot", ""),
 ("sweden", "Swedish Empire", "historical", "Gustavus Adolphus", [("Musketeers", "gunner"), ("Mobile Artillery", "cannon")], "drill", ""),
 ("prussia", "Prussian Army", "historical", "Frederick the Great", [("Grenadiers", "gunner"), ("Line Infantry", "infantry")], "drill", ""),
 ("grandearmee", "French Grande Armee", "historical", "Napoleon Bonaparte", [("Imperial Guard", "gunner"), ("Grand Battery", "cannon"), ("Cuirassiers", "heavy_cav")], "artillery", "Artillery dominance"),
 ("britain", "British Army", "historical", "Duke of Wellington", [("Redcoats", "gunner"), ("Riflemen", "archer")], "discipline", ""),
 ("zulu", "Zulu Kingdom", "historical", "Shaka Zulu", [("Impi Warriors", "shield"), ("Young Regiments", "berserker")], "packhunt", ""),
 ("hussite", "Hussite Army", "historical", "Jan Zizka", [("War Wagons", "wagon"), ("Flail Infantry", "flail")], "wagons", ""),
 # prehistoric (fictional commanders)
 ("neanderthal", "Neanderthal Tribe", "prehistoric", "The First Chieftain", [("Club Warriors", "club"), ("Hunters", "hunter")], "packhunt", ""),
 ("mammoth", "Mammoth Dominion", "prehistoric", "The Mammoth King", [("Mammoths", "mammoth"), ("Mammoth Riders", "hunter")], "knockback", ""),
 ("sabretooth", "Sabretooth Clan", "prehistoric", "Longfang", [("Sabretooth Tigers", "sabretooth"), ("Tribal Hunters", "hunter")], "packhunt", ""),
 ("cretaceous", "Cretaceous Empire", "prehistoric", "Tyrannosaurus Rex", [("Tyrannosaurs", "trex"), ("Velociraptors", "raptor")], "knockback", ""),
 ("jurassic", "Jurassic Colossus", "prehistoric", "The Ancient Titan", [("Brachiosaurs", "sauropod"), ("Stegosaurs", "stego")], "knockback", ""),
 ("raptors", "Raptor Swarm", "prehistoric", "The Alpha Raptor", [("Pack Hunters", "raptor"), ("Swift Stalkers", "raptor")], "swarm", ""),
 ("ceratopsian", "Ceratopsian Guard", "prehistoric", "Ironhorn", [("Triceratops", "trike"), ("Ankylosaurs", "ankylo")], "knockback", ""),
 ("primordial", "Primordial Swarm", "prehistoric", "The Hive Mother", [("Giant Arthropods", "arthropod"), ("Chitin Stalkers", "arthropod")], "swarm", ""),
 ("iceage", "Ice Age Horde", "prehistoric", "The Frost Chieftain", [("Woolly Rhinoceroses", "rhino"), ("Cave Bears", "bear")], "terror", ""),
 ("bronzeage", "Bronze Age Tribe", "prehistoric", "The Copper King", [("Primitive Spearmen", "spear"), ("Slingers", "slinger")], "slings", ""),
 # more historical
 ("kush", "Kingdom of Kush", "historical", "Piye", [("Nubian Archers", "archer"), ("Chariots", "chariot")], "longbow", ""),
 ("sumer", "Sumerian Empire", "historical", "Sargon of Akkad", [("Spear Formations", "spear"), ("War Carts", "chariot")], "formation", ""),
 ("hittite", "Hittite Empire", "historical", "Muwatalli II", [("Heavy Chariots", "chariot"), ("Hittite Spearmen", "spear")], "chariots", ""),
 ("tibet", "Tibetan Empire", "historical", "Songtsen Gampo", [("Mountain Infantry", "infantry"), ("Tibetan Cavalry", "cavalry")], "guerrilla", ""),
 ("han", "Han Dynasty", "historical", "Huo Qubing", [("Elite Cavalry", "heavy_cav"), ("Han Crossbowmen", "crossbow")], "mobility", ""),
 ("tang", "Tang Dynasty", "historical", "Emperor Taizong", [("Mounted Archers", "horse_archer"), ("Heavy Infantry", "shield")], "horsebow", ""),
 ("goguryeo", "Kingdom of Goguryeo", "historical", "Gwanggaeto the Great", [("Armoured Cavalry", "heavy_cav"), ("Archers", "archer")], "chivalry", ""),
 ("chola", "Chola Empire", "historical", "Rajendra Chola I", [("Elephant Corps", "elephant"), ("Swordsmen", "infantry")], "elephants", ""),
 ("maratha", "Maratha Empire", "historical", "Shivaji", [("Light Cavalry", "cavalry"), ("Guerrilla Infantry", "infantry")], "guerrilla", ""),
 ("sikh", "Sikh Empire", "historical", "Ranjit Singh", [("Khalsa Infantry", "elite"), ("Artillery", "cannon")], "zeal", ""),
 ("gurkha", "Gurkha Army", "historical", "Amar Singh Thapa", [("Kukri Warriors", "berserker"), ("Mountain Infantry", "infantry")], "packhunt", ""),
 ("daiviet", "Vietnamese Dai Viet", "historical", "Tran Hung Dao", [("Spearmen", "spear"), ("Ambush Infantry", "infantry")], "guerrilla", ""),
 ("majapahit", "Majapahit Empire", "historical", "Gajah Mada", [("Javanese Infantry", "spear"), ("Naval Warriors", "naval")], "tides", ""),
 ("ethiopia", "Ethiopian Empire", "historical", "Menelik II", [("Riflemen", "gunner"), ("Cavalry", "cavalry")], "discipline", ""),
 ("songhai", "Songhai Empire", "historical", "Sunni Ali", [("Cavalry", "cavalry"), ("River Warriors", "naval")], "mobility", ""),
 ("comanche", "Comanche Nation", "historical", "Quanah Parker", [("Mounted Warriors", "horse_archer"), ("Lancers", "cavalry")], "mobility", ""),
 ("mapuche", "Mapuche Confederation", "historical", "Lautaro", [("Spearmen", "pike"), ("Cavalry", "cavalry")], "guerrilla", ""),
 ("russia", "Russian Empire", "historical", "Alexander Suvorov", [("Grenadiers", "gunner"), ("Cossacks", "horse_archer")], "cossacks", ""),
 ("wallachia", "Romanian Wallachia", "historical", "Vlad the Impaler", [("Heavy Cavalry", "heavy_cav"), ("Ambush Infantry", "infantry")], "impaler", ""),
 ("swiss", "Swiss Confederacy", "historical", "Hans Waldmann", [("Pikemen", "pike"), ("Halberdiers", "flail")], "schiltron", ""),
 # mythological (traditional sources, original art)
 ("olympian", "Olympian Army", "myth", "Zeus", [("Cyclopes", "cyclops"), ("Divine Warriors", "divine")], "supernatural", ""),
 ("asgard", "Army of Asgard", "myth", "Odin", [("Valkyries", "valkyrie"), ("Einherjar", "berserker")], "fury", ""),
 ("duat", "Egyptian Underworld", "myth", "Anubis", [("Jackal Guardians", "jackal"), ("Mummies", "undead")], "undying", ""),
 ("troy", "Trojan Army", "myth", "Hector", [("Trojan Champions", "elite"), ("Chariots", "chariot")], "resilience", ""),
 ("achaea", "Achaean Army", "myth", "Achilles", [("Myrmidons", "shield"), ("Achaean Archers", "archer")], "formation", ""),
 ("camelot", "Knights of the Round Table", "myth", "King Arthur", [("Legendary Knights", "knight"), ("Squires", "spear")], "zeal", ""),
 ("monkey", "Celestial Monkey Army", "myth", "Sun Wukong", [("Monkey Warriors", "monk"), ("Magical Clones", "monk")], "clones", ""),
 ("lanka", "Army of Lanka", "myth", "Ravana", [("Rakshasa Warriors", "beastman"), ("Rakshasa Mages", "mage")], "supernatural", ""),
 ("atlantis", "Atlantean Empire", "myth", "Poseidon", [("Tritons", "triton"), ("Sea Creatures", "hound")], "tides", ""),
 ("underworld", "Army of the Underworld", "myth", "Hades", [("Skeleton Warriors", "undead"), ("Cerberus", "hound")], "undying", ""),
 # futuristic (fictional)
 ("cyberlegion", "Cybernetic Legion", "future", "Commander Zero", [("Augmented Infantry", "cyborg"), ("Recon Drones", "drone")], "selfrepair", ""),
 ("autonomous", "Autonomous Republic", "future", "Prime Directive", [("Combat Robots", "robot"), ("Drones", "drone")], "selfrepair", ""),
 ("martian", "Martian Dominion", "future", "The Red Marshal", [("Martian Infantry", "supersoldier"), ("Hover Tanks", "tank")], "artillery", ""),
 ("solar", "Solar Empire", "future", "Emperor Sol", [("Plasma Knights", "plasma"), ("Sun Priests", "mage")], "burn", ""),
 ("nanite", "Nanite Collective", "future", "The Architect", [("Self-Replicating Machines", "nanite"), ("Assembler Drones", "drone")], "replicate", ""),
 ("genetic", "Genetic Supremacy", "future", "The Progenitor", [("Engineered Super-Soldiers", "supersoldier"), ("Gene Hounds", "hound")], "fury", ""),
 ("interstellar", "Interstellar Expedition", "future", "Admiral Orion", [("Space Marines", "supersoldier"), ("Orbital Drones", "drone")], "artillery", ""),
 ("hive", "Extraterrestrial Hive", "future", "The Brood Queen", [("Alien Swarm", "alien"), ("Brood Warriors", "alien")], "swarm", ""),
 ("chrono", "Chronological Order", "future", "The Timekeeper", [("Temporal Warriors", "plasma"), ("Paradox Drones", "drone")], "timewarp", ""),
 ("machine", "Galactic Machine Empire", "future", "Omega", [("Titan Robots", "titan"), ("Autonomous Legions", "robot")], "selfrepair", ""),
]
assert len(R) == 100, len(R)

# explicit variant names the user gave; the rest follow a pattern per era
VARIANTS = {
 "rome": ["Roman Militia", "Auxiliary Cohort", "Legionary Cohort", "Praetorian Guard", "Caesar's Legion", "Eternal Roman Legion", "Holographic Caesar's Legion"],
 "cretaceous": ["Tribal Hunters", "Mammoth Hunters", "Raptor Pack", "Armoured Triceratops", "Tyrannosaur Dominion", "Primordial Titans", "Holographic Tyrannosaur Dominion"],
}
PATTERN = {
 "historical": ["{s} Levy", "{s} Regulars", "{u} Company", "{s} Guard", "{c}'s Host", "Eternal {s} Host", "Holographic {c}'s Host"],
 "prehistoric": ["{s} Foragers", "{s} Hunters", "{u} Pack", "Armoured {u}", "{c}'s Dominion", "Primordial {s}", "Holographic {c}'s Dominion"],
 "myth": ["{s} Followers", "{s} Initiates", "{u} Band", "Chosen of {c}", "{c}'s Host", "Immortal {s}", "Holographic {c}'s Host"],
 "future": ["{s} Prototypes", "{s} Units", "{u} Squadron", "{s} Elite", "{c}'s Fleet", "Ascended {s}", "Holographic {c}'s Fleet"],
}
WAVE_ORDER = ["neanderthal", "sabretooth", "bronzeage", "sumer", "egypt", "hittite", "kush", "mammoth", "assyria", "babylon", "persia", "iceage", "maurya", "epirus", "sparta", "seleucid", "han", "gaul", "shuhan", "macedon", "caowei", "goguryeo", "huns", "byzantium", "qin", "tibet", "tang", "viking", "chola", "carthage", "khmer", "hre", "ayyubid", "templar", "rome", "daiviet", "mamluk", "scotland", "mali", "mongol", "majapahit", "timurid", "teutonic", "hussite", "england", "france", "wallachia", "songhai", "inca", "ottoman", "swiss", "blackarmy", "aztec", "tercios", "oda", "mughal", "burma", "takeda", "joseon", "tokugawa", "ming", "siam", "mapuche", "sweden", "poland", "maratha", "prussia", "russia", "gurkha", "grandearmee", "zulu", "britain", "sikh", "comanche", "ethiopia", "raptors", "primordial", "ceratopsian", "jurassic", "cretaceous", "troy", "achaea", "camelot", "monkey", "olympian", "atlantis", "lanka", "asgard", "duat", "underworld", "cyberlegion", "autonomous", "genetic", "martian", "solar", "nanite", "interstellar", "hive", "chrono", "machine"]

QUAL = {"common": (1.3, 0.85), "uncommon": (1.15, 1.0), "rare": (1.0, 1.2), "epic": (0.9, 1.45), "legendary": (0.8, 1.8), "mythic": (0.75, 2.2), "secret": (0.75, 2.6)}
# (troop count multiplier, per-troop quality) per variant rarity: commons bring many weak troops


def short(name):
    for pre in ["Kingdom of ", "Army of ", "Army of the ", "Knights of the "]:
        if name.startswith(pre):
            name = name[len(pre):]
    words = [w for w in name.split() if w not in ("Empire", "Army", "Dynasty", "Clan", "Sultanate", "Confederation", "Confederacy", "Order", "Nation", "Tribe", "Republic", "the", "of", "Kingdom", "New")]
    if len(words) > 2:
        words = words[:1]
    return " ".join(words[:2]) if words else name


CSHORT = {"Julius Caesar": "Caesar", "Napoleon Bonaparte": "Napoleon", "Hannibal Barca": "Hannibal", "Oda Nobunaga": "Nobunaga",
          "Takeda Shingen": "Shingen", "Tokugawa Ieyasu": "Ieyasu", "Duke of Alba": "Alba", "Duke of Wellington": "Wellington",
          "Frederick Barbarossa": "Barbarossa", "Robert the Bruce": "the Bruce", "Vlad the Impaler": "Vlad"}
ROMAN = {"I", "II", "III", "IV", "V", "VI", "VII", "VIII"}


def cshort(cmd):
    """How a commander is named in a variant ("Caesar's Legion", "Sobieski's Host")."""
    if cmd in CSHORT:
        return CSHORT[cmd]
    if " the " in cmd and not cmd.startswith("The "):
        return cmd.split(" the ")[0]
    w = cmd.split()
    for i, x in enumerate(w):
        if x in ROMAN:
            return w[i + 1] if i + 1 < len(w) else " ".join(w[:i])
    return cmd


def color(fid):
    h = int(hashlib.md5(fid.encode()).hexdigest()[:6], 16) / 0xFFFFFF
    r, g, b = colorsys.hsv_to_rgb(h, 0.55, 0.78)
    d = colorsys.hsv_to_rgb(h, 0.6, 0.35)
    l = colorsys.hsv_to_rgb(h, 0.25, 0.97)
    return [[int(x * 255) for x in c] for c in ((r, g, b), d, l)]


factions = {}
for (fid, name, era, cmd, units, mech, flag) in R:
    s = short(name)
    u0 = units[0][0]
    names = VARIANTS.get(fid) or [p.format(s=s, u=u0, c=cshort(cmd)) for p in PATTERN[era]]
    us = []
    for (cat, un, arch, sig) in five(era, s, units):
        A = ARCH[arch]
        us.append({"name": un, "arch": arch, "cat": cat, "sig": sig, "body": A["body"], "look": A.get("look", {}), "role": A["role"]})
    M = MECH[mech]
    factions[fid] = {"name": name, "era": era, "commander": cmd, "units": us, "mechanic": mech, "mech_name": M[0], "mech_desc": M[1],
                     "flagship": flag, "variants": names, "colors": color(fid), "story": ""}

monsters = {
 # the spec's ten recruits (exact numbers); "n" troops per card
 "blade_goblin": {"name": "Blade Goblin", "r": "common", "hp": 12, "dmg": 3, "iv": 1.0, "rng": 1, "n": 6, "role": "front", "sprite": "pine_axe", "tint": [0.6, 0.9, 0.5], "desc": "Deals 3 damage to an adjacent enemy every second.", "fx": []},
 "bone_archer": {"name": "Bone Archer", "r": "common", "hp": 8, "dmg": 2, "iv": 1.25, "rng": 4, "n": 6, "role": "back", "sprite": "rain_bow", "tint": [0.85, 0.9, 0.8], "desc": "Deals 2 damage every 1.25 seconds at up to four tiles.", "fx": []},
 "shield_husk": {"name": "Shield Husk", "r": "common", "hp": 16, "dmg": 1, "iv": 1.0, "rng": 1, "n": 5, "role": "front", "shield": 6, "sprite": "clay_golem", "desc": "Begins each wave with 6 shield and deals 1 adjacent damage per second.", "fx": []},
 "ash_hexer": {"name": "Ash Hexer", "r": "common", "hp": 8, "dmg": 1, "iv": 1.5, "rng": 3, "n": 4, "role": "back", "sprite": "lantern_toad", "desc": "Deals 1 damage at range three every 1.5 seconds. Each hit applies Mark for three seconds.", "fx": [{"k": "mark", "t": 3}]},
 "bog_spear": {"name": "Bog Spear", "r": "common", "hp": 11, "dmg": 2, "iv": 1.0, "rng": 2, "n": 6, "role": "front", "sprite": "reed_shield", "tint": [0.7, 0.9, 0.7], "desc": "Deals 2 damage every second at range two. Gains 1 damage against Marked enemies.", "fx": [{"k": "bonus_vs_mark", "v": 1}]},
 "warhorn_caller": {"name": "Warhorn Caller", "r": "rare", "hp": 12, "dmg": 1, "iv": 1.5, "rng": 1, "n": 1, "role": "back", "sprite": "drummer", "desc": "Blows its horn at the start of the wave and every six seconds. Other living allies within five tiles gain 25% attack speed for three seconds. Additional horns refresh the duration without adding another speed bonus.", "fx": [{"k": "horn", "r": 5, "haste": 0.25, "dur": 3, "every": 6}]},
 "bone_chirurgeon": {"name": "Bone Chirurgeon", "r": "rare", "hp": 10, "dmg": 0, "iv": 4.0, "rng": 0, "n": 1, "role": "back", "sprite": "bell_guard", "desc": "Every four seconds, heals the adjacent ally with the most missing HP by 3.", "fx": [{"k": "heal_adjacent", "v": 3, "every": 4}]},
 "banner_wight": {"name": "Banner Wight", "r": "rare", "hp": 14, "dmg": 1, "iv": 1.5, "rng": 1, "n": 1, "role": "front", "sprite": "banner_guard", "desc": "Adjacent allies in the same row begin the wave with 3 extra shield.", "fx": [{"k": "banner", "v": 3}]},
 "grave_marshal": {"name": "Grave Marshal", "r": "legendary", "hp": 22, "dmg": 3, "iv": 1.2, "rng": 1, "n": 1, "role": "front", "sprite": "frost_troll", "desc": "Once per wave, the first ally within two tiles that would fall stays alive at 1 HP and gains 4 shield.", "fx": [{"k": "last_stand", "r": 2, "shield": 4}]},
 "storm_harrier": {"name": "Storm Harrier", "r": "legendary", "hp": 14, "dmg": 3, "iv": 1.0, "rng": 3, "n": 1, "role": "back", "sprite": "sky_hawk", "desc": "Every third attack chains to up to two other enemies within two tiles of the first target, dealing half damage per chain hit.", "fx": [{"k": "chain", "every": 3, "n": 2, "r": 2, "frac": 0.5}]},
}

for _m in monsters.values():
    rescale(_m)

run = {
 "waves": 100, "boss_every": 5, "camp_hp": 10, "camp_repair": {"every": 5, "hp": 2}, "gold_clear": 5, "gold_per_10": 1, "gold_boss": 5, "start_gold": 0,
 # a wide battle line: start 20 wide x 10 deep, buy 4 columns or 2 rows at a time; 60x30 by the end game, no cap in Endless
 "board": {"cols": 20, "rows": 10}, "expand": {"cols": 4, "rows": 2, "base": 5, "step": 3}, "plot_scale": 2,
 "pack": {"open": 4, "keep": 2},
 "lanes": {"base": 3, "every": 4, "max": 15},
 "boss_escort": 0.6,
 "camp_dmg_per": 10,
 # stand-off armies, tuned with the careful/greedy battle bots (tests/deck_battle.gd) so choices matter. Their strength,
 # in troops as authored (a unit's "n" x "k"): ~60 at wave 1, ~300 at 6, ~620 at 12, ~3,000 at 50
 "enemy_troops": {"base": 60, "lin": 0.6, "pow": 1.15},
 # ...and how many soldiers bring it: more than your single-digit cards field (about 1.5x your head count early, 2x
 # later), each one weaker than yours; a soldier is worth enemy_troops / enemy_soldiers of those troops (DeckRun "worth").
 # ~72 at wave 1, ~290 at 10, ~520 at 19, ~1,340 at 50 (beyond battle.cap_enemy one soldier stands for several)
 "enemy_soldiers": {"base": 72, "lin": 0.31, "pow": 1.05},
 "recruit_growth": 0.06,
 "enemy_speed": 0.7, "wave_timeout": 120,
 # one wave per army, in the roster order (the user's list 1-100); rarity climbs in bands of waves
 "rarity_bands": [15, 30, 45, 60, 75, 90],
 # the campaign order: roughly chronological, weak early peoples first; the dinosaurs come late as a strong "primeval"
 # block (76-80), then myth (81-90) and the far future (91-100). The ten legendary commanders all lead boss waves.
 "wave_order": WAVE_ORDER,
 # bosses whose army fights at range drop a barrage on your plots; the rest charge down a lane
 "boss_area_mechs": ["artillery", "gunpowder", "longbow", "slings", "numbers", "pikeshot", "drill", "supernatural", "burn",
                     "selfrepair", "siege", "timewarp", "horsebow", "undying"],
 "basics": {era: [{"name": n, "arch": a, "cat": CAT_OF[a], "body": ARCH[a]["body"], "look": ARCH[a].get("look", {}), "role": ARCH[a]["role"]}
                   for (n, a) in L] for era, L in BASICS.items()},
 "cats": CATS,
 # enemy supports: each support group in a wave adds this to the whole wave's ATK and HP (resolved before the battle)
 "enemy_support": {"atk": 0.08, "hp": 0.08, "cap": 0.4},
 # how often an enemy group is one of the army's signature units rather than the era's shared basics, by wave rarity
 "sig_share": [0.3, 0.45, 0.6, 0.7, 0.8, 0.9, 0.95],
 "sig_w": {"brawler": 1.0, "reach": 1.2, "ranged": 1.0, "support": 0.6, "elite": 0.5}, "basic_w": {"brawler": 1.0, "reach": 1.2, "ranged": 1.0, "support": 0.4},
 "tier_bands": {"recruit": 20, "veteran": 50, "elite": 80},
 # after wave 100 (the win) the run goes on forever: each wave mixes random armies and keeps getting harder
 "endless": {"mix": [2, 3], "stat_step": 0.03, "troop_step": 0.03},
 "enemy_stat": 1.0, "charge_cap": 2.5,
 # the early-game climb (docs/tactical_design_v2.md section 17.9): from wave `from` each wave's enemy is `per` stronger
 # (ATK and HP) than the last, up to wave `to`, then it holds. Waves 1-4 stay gentle; a careless army starts losing by
 # mid-game while a well-built one still wins (tuned with the careful/greedy bots, tests/deck_battle.gd).
 "enemy_ramp": {"from": 5, "to": 20, "per": 0.02},
 # the enemy's guns (section 17.11, user pick B): from wave `from` a battery behind their line lobs a shell every
 # `every` s (down by `every_step` a wave, at least `every_min`; one more shell a salvo every `volley_step` waves) at the densest crowd of your men: fire pots, then from
 # stage `bomb_from` cannon shells. A shell kills up to `catch` of each soldier's troops in its `r` px: each troop takes
 # `dmg_k` x their army's average blow, so cheap troops die where tough ones stand. Crowds lose most; a Skirmish line
 # (shots -35%, spread out) and a hollow Square lose least.
 "bombard": {"from": 6, "every": 6.0, "every_step": 0.2, "every_min": 2.5, "volley_step": 5, "r": 30.0, "dmg_k": 12.0,
             "catch": 0.6, "start_t": 4.0, "bomb_from": 35},
 "tier_odds": {"wave": [55, 28, 12, 4, 0.9, 0.09, 0.01], "premium": [0, 0, 55, 30, 12, 2.5, 0.5]},
 "monster_share": 0.35,
 "village_pay": {"per_wave": 15, "per_boss": 60, "win": 150},
 "qual": QUAL, "arch": ARCH, "mechanics": {k: {"name": v[0], "desc": v[1], "fx": v[2]} for k, v in MECH.items()},
 "bosses": {
  "lane": {"name": "Lane Charge", "desc": "The commander charges down the telegraphed lane, crushing the first stacks it meets.", "commanders": ["carthage", "poland", "egypt", "france", "seleucid"]},
  "area": {"name": "Barrage", "desc": "Every few seconds the telegraphed tiles are blasted.", "commanders": ["grandearmee", "olympian", "machine", "ottoman", "sweden"]}},
 "boss_stats": {"hp": 900, "dmg": 30, "area_every": 5.0, "area_dmg": 4, "area_tiles": 4},
 # real-time battles on the survival engine (scripts/deck/deck_field.gd): how a card becomes soldiers
 "battle": {
  "hp_k": 6.0, "dmg_k": 2.7, "enemy_k": 1.0,
  "reach": [10, 14, 28, 120, 150, 165, 180],
  "speed": {"soldier": 62, "caveman": 64, "robot": 58, "mounted": 112, "cat": 104, "raptor": 108, "chariot": 98,
            "elephant": 52, "mammoth": 50, "trex": 60, "sauropod": 40, "stego": 46, "trike": 58, "ankylo": 40,
            "bug": 72, "rhino": 66, "bear": 66, "giant": 46, "flyer": 84, "jackal": 90, "hound": 92, "drone": 86,
            "tank": 40, "alien": 74, "titan": 42, "dragon": 88, "golem": 44, "mech": 46, "armour": 56, "siege": 34, "cannon": 34, "wagon": 36, "monster": 62},
  "big": ["dragon", "golem", "mech", "elephant", "mammoth", "trex", "sauropod", "stego", "trike", "ankylo", "rhino", "giant", "titan", "tank", "wagon", "hound"],
  "dmg_fx": {"combined": 0.15, "fury": 0.15, "ramp": 0.15, "swarm": 0.15, "flank": 0.2, "breaker": 0.15, "bonus_vs_mark": 0.2,
             "mark": 0.1, "ambush": 0.2, "anti_charge": 0.15, "volley": 0.25, "numbers": 0.0, "pierce": 0.2, "burn": 0.15,
             "slow": 0.1, "horn": 0.1, "knockback": 0.1, "sweep": 0.1, "cleave": 0.15},
  "armor_fx": {"formation": 0.1, "row_shield": 0.1, "wall": 0.15, "cover": 0.1, "hold": 0.08, "thorns": 0.1},
  # most soldiers a side puts on the field (beyond it one soldier stands for several): the enemy outnumbers you ~2:1
  "cap_ally": 200, "cap_enemy": 400,
  "spawn_time": 26.0, "groups": 6, "timeout": 150.0,
  # an open battlefield, not a board: plots far enough apart that companies stand as separate blocks, open ground on
  # both flanks to ride round, and a wide no-man's-land (docs/tactical_design_v2.md section 17.6). Plots 30 x 24: at
  # 36 x 28 a lone box stood so thin that the enemy flowed through its gaps (the wave 3 boss reached the king).
  "lane_w": 30, "row_h": 24, "field_px": 520, "margin_cols": 6,
  "boss_hp": 1400, "boss_dmg": 34, "boss_speed": 34, "boss_leak": 3, "king_hp": 1.0,
  # the king on the deck battlefield is a chess king: slow, a short sidestep instead of a dash, steady melee without
  # burst (no crits, a modest charged blow); he decides the last few fights and the early waves, not the whole battle
  "king": {"dmg": 0.5, "charged": 0.4, "crit": 0.0, "swing": 1.3, "speed": 0.72,
           "dodge_speed": 0.5, "dodge_time": 0.8, "dodge_cd": 2.6, "reach": 0.9, "arc": 0.85,
           # his aura: a small circle (px) where soldiers hit harder and take less, so it pays to push with them
           "aura_r": 90, "aura_dmg": 0.3, "aura_def": 0.1},
  # the stand-off: two lines face each other (yours at the bottom); fast units on the outer quarter of a line flank
  # round its end and hit from the side or rear; everyone is aggressive, and after hunt_t everything hunts everything
  "flankers": ["mounted", "chariot", "camel", "cat", "raptor", "jackal", "hound", "flyer", "dragon", "drone"],
  "facing": {"side": 1.4, "rear": 1.8, "front_dot": 0.35, "rear_morale": 0.06},
  "flank_px": 400, "gap_px": 340, "line_engage": 160, "hunt_t": 45.0, "line_timeout": 240.0
 },
}
os.makedirs(OUT, exist_ok=True)
json.dump(factions, open(os.path.join(OUT, "factions.json"), "w"), indent=1)
json.dump(monsters, open(os.path.join(OUT, "monsters.json"), "w"), indent=1)
json.dump(run, open(os.path.join(OUT, "run.json"), "w"), indent=1)
print(len(factions), "factions,", sum(len(f["units"]) for f in factions.values()), "unit types,", len(factions) * 7, "variants")
