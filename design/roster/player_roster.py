"""The v2 player roster (docs/tactical_design_v2.md section 6): 150 troops, 15 per age across 10 ages, their classes,
branching upgrade lines, the 11 Legends, the class Manuals, the age sets and the migration of the old recruits.

Pure data, read by tools/build_recruits.py (which writes data/deck/recruits.json). Edit here, then regenerate:
    python3 tools/build_recruits.py
"""
AGES = [("I","Ancient Legends","1–11"),("II","Classical Empires","12–22"),("III","The Age of Legends","23–31"),
        ("IV","The Age of Myth","32–41"),("V","Medieval Warfare","42–51"),("VI","Exploration and Gunpowder","52–61"),
        ("VII","Revolution and Empire","62–71"),("VIII","The World Wars","72–81"),("IX","Cold War and Modern","82–90"),
        ("X","The Far Future","91–100")]
AGE_K = 1.14          # per-stat multiplier per age
RAR = {"C":("Common",1.0),"U":("Uncommon",1.06),"R":("Rare",1.12),"E":("Epic",1.2),"L":("Legendary",1.3)}
# class: name, n, hp, atk, iv, rng(plots), speed(px/s), front/side/rear damage taken, front block %
CL = {
"LI":("Light infantry",12,10,3,0.9,1,70,(1.0,1.2,1.4),10),
"HI":("Heavy infantry",10,16,4,1.1,1,56,(0.8,1.1,1.4),20),
"SH":("Shield infantry",12,14,2.5,1.0,1,56,(0.5,1.2,1.6),40),
"SP":("Spearmen",14,11,3,1.1,2,60,(0.8,1.3,1.6),20),
"AR":("Archers",10,8,3,1.4,8,60,(1.0,1.3,1.6),0),
"SK":("Skirmishers",8,8,3,1.2,5,74,(1.1,1.2,1.4),5),
"LC":("Light cavalry",6,14,4,1.0,1,112,(1.0,1.2,1.5),10),
"HC":("Heavy cavalry",4,28,7,1.3,1,100,(0.7,1.1,1.4),20),
"AT":("Artillery",2,18,14,4.0,14,34,(1.2,1.4,1.8),0),
"EN":("Engineers",6,11,2,1.1,1,56,(1.0,1.2,1.5),10),
"SU":("Support",4,9,1,1.2,1,60,(1.2,1.4,1.8),0),
"RG":("Royal guard",6,22,5,1.0,1,64,(0.6,0.8,1.1),35),
"EL":("Elite infantry",6,18,6,0.9,1,66,(0.8,1.1,1.4),25),
"SG":("Siege units",1,90,14,2.0,1,44,(0.8,1.0,1.3),0),
}
FORM = {"LI":"Line*, Column, Wedge, Loose, Crescent, Staggered","HI":"Line*, Column, Square, Wedge, Crescent",
"SH":"Shield wall*, Line, Column, Square, Crescent","SP":"Line*, Column, Square, Shield wall, Crescent",
"AR":"Staggered*, Line, Column, Loose","SK":"Loose*, Line, Column, Staggered","LC":"Loose*, Line, Column, Wedge, Crescent",
"HC":"Wedge*, Line, Column","AT":"Line*, Column, Loose","EN":"Line*, Column, Loose","SU":"Line*, Column, Loose",
"RG":"Square*, Line, Column, Wedge, Shield wall","EL":"Line*, Column, Wedge, Loose, Crescent","SG":"Line*, Column, Loose"}
ORD = {"LI":"Advance*, Hold, Flank, Protect, Bodyguard, Intercept, Charge, Reserve, Hunt ranged, Countercharge",
"HI":"Advance*, Hold, Protect, Bodyguard, Charge, Reserve","SH":"Hold*, Advance, Protect, Bodyguard, Intercept, Reserve",
"SP":"Hold*, Advance, Protect, Bodyguard, Intercept, Reserve","AR":"Skirmish*, Advance, Hold, Reserve",
"SK":"Skirmish*, Advance, Hold, Flank, Reserve, Hunt ranged",
"LC":"Flank*, Advance, Hold, Protect, Intercept, Skirmish, Charge, Reserve, Hunt ranged, Focus commander, Countercharge",
"HC":"Charge*, Advance, Hold, Flank, Bodyguard, Reserve, Focus commander, Countercharge","AT":"Hold*, Skirmish",
"EN":"Hold*, Advance, Protect, Reserve","SU":"Protect*, Advance, Hold, Bodyguard, Reserve",
"RG":"Bodyguard*, Advance, Hold, Protect, Intercept, Charge, Reserve, Countercharge",
"EL":"Advance*, Hold, Flank, Protect, Bodyguard, Intercept, Charge, Reserve, Hunt ranged, Focus commander, Countercharge",
"SG":"Advance*, Hold, Charge, Reserve"}
# id, name, age(1-10), class, rarity, overrides {n,hp,atk,iv,rng,spd,arcs,blk}, ability, synergy (D|B, text), look
T = [
# I
("club_band","Club Band",1,"LI","C",{"n":14},"Rush: for the first 3 s after contact it attacks 30% faster.","B","Pack: +10% ATK for each other friendly light infantry or skirmisher battalion within 2 plots (max +30%).","Hide-clad clubmen with stone-headed clubs and bone necklaces"),
("spear_band","Bronze Spear Band",1,"SP","C",{},"Brace: on Hold, a cavalry or beast charge into its front is Stopped and the chargers' front rank takes a ×2.5 strike.","D","Pike Formation: side by side with another Spearmen battalion, both brace at ×3.","Bronze-tipped spears, wicker shields, linen kilts"),
("slingers","Slingers",1,"SK","C",{"rng":6},"Stone rain: its shots ignore half of a Shield wall's frontal ranged protection.","B","Screened: +25% ATK while a friendly melee battalion stands between it and its target.","Barefoot slingers with stone pouches and leather slings"),
("shield_bearers","Bronze Shield-Bearers",1,"SH","U",{},"Interlock: next to another Shield battalion its front arc widens to ±90°, so the seam between them has no weak corner.","D","Shield Wall: +10% HP for each adjacent Shield battalion (max +20%).","Tall ox-hide tower shields, crested bronze helmets"),
("composite_bowmen","Composite Bowmen",1,"AR","U",{},"Massed volley: every 3rd volley the whole battalion looses together at one battalion for +50% damage.","B","Protected Archers: with a friendly melee battalion within 2 plots in front, it takes ×0.5 ranged damage.","Egyptian archers with recurved bows and striped headcloths"),
("temple_drummers","Temple Drummers",1,"SU","U",{},"War beat: friendly battalions within 3 plots attack 15% faster.","D","In Support: directly behind a battalion, that battalion's rear ranks step up in half the time.","Shaven priests beating goatskin drums"),
("war_chariot","War Chariot",1,"HC","R",{"n":3,"spd":104},"Drive-by: on Flank it does not stop at contact; it runs along the enemy's side, each chariot striking up to 6 soldiers, then wheels for another pass (3 passes).","B","Hammer and Anvil: +40% damage to a battalion already fighting your infantry.","Two-horse chariot, driver and archer, bronze fittings"),
("spartiate","Spartiate Hoplites",1,"EL","E",{"rng":2},"Othismos: every 6 s in contact it shoves: 3 enemy front-rank soldiers are knocked back a step and their rear ranks must step up again.","D","Phalanx: next to a Spearmen or Shield battalion, both block 10% more from the front.","Red cloaks, Corinthian helmets, lambda shields"),
# II
("hoplite","Hoplite",2,"SP","C",{},"Doru: its second rank also fights over the first rank's shoulders (two ranks duel at once).","D","Pike Formation (as Bronze Spear Band).","Bronze cuirass, round hoplon, long doru"),
("legionary","Legionary",2,"SH","C",{},"Pila: just before contact each soldier throws one pilum (range 3, ×2 ATK) and the target's block is halved for 5 s. Testudo: in Shield wall, arrows from any side do ×0.4.","D","Shield Wall (as Bronze Shield-Bearers).","Lorica segmentata, curved red scutum, gladius"),
("peltast","Peltast",2,"SK","C",{"rng":4},"Javelins: three throws per soldier, then it fights as light infantry.","B","Crossfire: +30% when another of your ranged battalions hits the same target from 60° or more apart.","Thracian cap, crescent shield, bundle of javelins"),
("qin_crossbow","Qin Crossbowman",2,"AR","U",{"atk":1.15},"Rank volley: in Staggered the ranks fire in turn, so the battalion shoots 40% more often; bolts pass through one soldier.","B","Concentrated Fire: +10% per other ranged battalion on the same target (max +30%).","Kneeling crossbowman in lamellar with a topknot"),
("numidian_rider","Numidian Javelin Rider",2,"LC","U",{"rng":4},"Kite: shoots javelins on horseback and turns away whenever an enemy closes to 2 plots; never melees unless trapped.","B","Lure: an enemy battalion that chases it 6+ plots counts as Overextended for 5 s.","Bareback rider, small round shield, javelins"),
("companion","Companion Cavalry",2,"HC","R",{},"Wedge charge: its first blow after a charge hits ×2.0 (not ×1.6); after a Break-in it pushes one rank further.","B","Hammer and Anvil (as War Chariot).","Boeotian helmet, xyston lance, leopard saddlecloth"),
("scorpion","Scorpion Ballista",2,"AT","R",{"rng":12,"atk":0.8,"iv":3.0},"Pierce: each bolt hits up to 3 soldiers in a line; no splash.","D","Siege Escort: with an infantry battalion adjacent in front, its crews take ×0.5 melee damage.","Torsion bolt-thrower on a tripod with a two-man crew"),
("war_elephant","War Elephant",2,"SG","E",{},"Trample: charges with mass 4 (shatters most lines); every blow knocks 2 soldiers back. ×3 damage to walls and gates.","B","Spearhead: your infantry directly behind it enter the breaches it opens at once.","Armoured elephant with a howdah of two javelin men"),
# III
("fyrd_spear","Fyrd Spearmen",3,"SP","C",{},"Hold the hill: on Hold on high ground it braces at ×3.","D","Pike Formation.","Saxon levy with leaf-bladed spears and round shields"),
("shieldmaiden","Shieldmaiden",3,"SH","C",{},"Skjaldborg: one Shield neighbour is enough for the full Shield Wall bonus.","D","Shield Wall.","Braided warrior with a painted round shield and spear"),
("toxotai","Byzantine Toxotai",3,"AR","U",{"rng":9},"Fire over: shoots over two friendly battalions (other archers over one), so it can stand in a third line.","D","Layered Defence: a second friendly line within 3 plots behind your front line gives the front line +10% HP.","Lamellar archer with a felt cap and composite bow"),
("berserker","Berserker",3,"EL","U",{"iv":0.8},"Fury: +2% ATK for every 1% of its soldiers lost (max +80%).","B","Breach runner: it may enter a gap only 1 file wide (others need 2).","Bear-pelt cloak, bare chest, two axes"),
("sasanian_horse_archer","Sasanian Horse Archer",3,"LC","U",{"rng":6},"Parthian shot: keeps shooting while it falls back.","B","Crossfire.","Persian horse archer in a mail coif with a composite bow"),
("huscarl","Huscarl",3,"RG","R",{},"Shield the lord: on Bodyguard, attacks on the king that pass within 1 plot of it are halved; it reacts from 50% further away.","B","Royal Guard: while within 3 plots of the king, the king takes −20% damage.","Mailed guard with a Dane axe and kite shield"),
("greek_fire","Greek Fire Siphon",3,"AT","R",{"rng":4,"iv":3.0},"Fire cone: a 2-plot cone that burns for 3 s (20% ATK a second) and leaves fire on the ground for 4 s that blocks movement. ×3 against structures.","D","Siege Escort.","Bronze siphon on a cart worked by a bellows crew"),
("round_table_knight","Knight of the Round Table",3,"HC","E",{},"Oath: never counts as Isolated or Overextended; its countercharge impact is ×1.5.","B","Countercharge: +25% impact when it hits a charging enemy in the side.","Mail-and-plate knight, heraldic surcoat, white destrier"),
# IV Myth (the player's Arcane, Beasts and Dragons)
("apprentice","Arcane Apprentice",4,"AR","C",{"rng":7},"Chain spark: every 3rd bolt jumps to 2 more soldiers within 1 plot at half damage.","B","Concentrated Fire.","Young mage in a blue robe with a short wand"),
("war_wolves","War Wolves",4,"LC","C",{"n":8,"spd":120,"hp":0.8},"Hamstring: a bite slows its target by 20% for 2 s.","B","Hunt: ×1.4 damage to Isolated battalions; +10% ATK per other beast battalion within 3 plots (max +30%).","Lean grey wolves in spiked collars"),
("rune_warden","Rune Warden",4,"SH","C",{},"Ward: its front arc also stops area attacks; blasts and artillery from the front do ×0.4.","D","Shield Wall.","Grey-robed warden behind a glowing rune tower shield"),
("cave_bear","Cave Bear",4,"HI","U",{"n":3,"hp":2.6,"atk":1.8},"Maul: each blow also hits 2 soldiers beside the target for half and knocks one back.","B","Pack (as War Wolves' bonus).","Huge cave bear in an iron-studded harness"),
("enchanter","Enchanter",4,"SU","R",{},"Arcane shield: every 12 s, your battalion fighting the most enemies within 4 plots gets a shield worth 15% of its health for 6 s.","D","In Support.","Violet-robed mage holding a floating rune circle"),
("fire_mage","Fire Mage",4,"AT","R",{"n":3,"rng":9,"iv":3.0,"atk":0.7},"Fireball: area 1 plot, burns 2 s. Ignite: burning battalions take double congestion area damage.","B","Concentrated Fire.","Red-robed mage hurling a fireball"),
("drake_rider","Drake Rider",4,"HC","E",{"n":2,"hp":1.4},"Flies over battalions and terrain; its dive (first blow) hits ×2 and knocks 3 soldiers back. Only Spearmen on Hold facing it can brace against it.","B","Hammer and Anvil.","Armoured rider on a green wyvern"),
("elder_dragon","Elder Dragon",4,"SG","L",{"hp":2.0,"atk":1.4,"rng":2},"Flies. Fire breath every 8 s: a 3-plot cone that burns for 3 s; ×3 against structures. Counts as two troops for the Myth age set.","D","Dragonlord: while it lives, your other Myth battalions get +10% ATK.","Vast black-and-gold dragon with a horned crown"),
# V
("men_at_arms","Men-at-Arms",5,"HI","C",{},"Plate: hits on its sides do ×1.0 (not ×1.1); hard to break in (stability 2.2).","D","Layered Defence.","Mail and coat of plates, kettle hat, poleaxe"),
("sherwood_outlaw","Sherwood Outlaw",5,"SK","C",{"rng":8},"Ambush: may deploy hidden in a forest; its first volley from hiding does ×2.","B","Crossfire.","Lincoln-green hood, longbow, quarterstaff on the back"),
("longbowman","Longbowman",5,"AR","U",{"rng":10},"Stakes: on Hold it plants stakes; a charge into its front loses its charge and every charger takes one hit.","B","Protected Archers.","English yeoman with a yew longbow and arrows stuck in the ground"),
("flemish_pike","Flemish Pikemen",5,"SP","U",{},"Goedendag: braces at ×3 against cavalry, and in Square it is braced on all four faces.","D","Pike Formation.","Flemish militia with long pikes and spiked clubs"),
("war_wagon","Hussite War Wagon",5,"EN","U",{"n":3,"hp":2.0,"rng":5},"Wagon fort: on Hold its footprint becomes a wall (blocks movement; friends behind it take ×0.5 ranged damage); handgunners fire from it at range 5.","D","Siege Escort.","Armoured wagon with chained wheels and gun slits"),
("mongol_horse_archer","Mongol Horse Archer",5,"LC","R",{"rng":7},"Feigned retreat: when it falls back on Skirmish, its pursuer takes +30% damage from your other battalions for 5 s and counts as Overextended.","B","Crossfire.","Steppe rider in a fur hat drawing his bow backwards"),
("trebuchet","Trebuchet",5,"SG","R",{"rng":16,"iv":6.0,"spd":20,"atk":1.4},"Stone: hits a 1.5-plot area, needs a minimum range of 6, ×4 against structures.","D","Siege Escort.","Counterweight trebuchet with a winch crew"),
("templar","Templar Knight",5,"HC","E",{},"Disciplined charge: reforms its Wedge 3 s after a charge (others 6 s) and charges again.","B","Hammer and Anvil.","White mantle with a red cross, great helm, barded horse"),
# VI
("tercio_pike","Tercio Pikeman",6,"SP","C",{},"Pike and shot: friendly shooters touching it are braced against cavalry as if they stood in its Square.","D","Spear Screen: shooters within 2 plots are covered: cavalry that reach them are intercepted by it first.","Morion helmet, breastplate, five-metre pike"),
("arquebusier","Arquebusier",6,"AR","C",{"rng":6,"atk":1.6,"iv":2.4},"Volley by ranks: in Staggered there is no pause in its fire; its shot ignores 30% of armour.","B","Concentrated Fire.","Matchlock, bandolier of powder flasks, slouch hat"),
("privateer","Privateer Boarder",6,"LI","C",{},"Boarding: +30% damage against artillery and siege crews; climbs structures (ignores their cover).","B","Hunt: +20% while on Hunt ranged.","Sailor with a cutlass and pistol, bandana"),
("bombard","Bombard Battery",6,"AT","U",{},"Round shot: each ball also hits the soldier behind its target.","D","Grand Battery: two or more artillery battalions side by side get +1 range and +15% ATK.","Bronze cannon on a wooden carriage, gunner with a linstock"),
("ships_surgeon","Ship's Surgeon",6,"SU","U",{},"Patch up: every 2 s heals the most hurt soldier in a battalion within 2 plots by 30%; that battalion recovers 10% more of its losses after the battle.","D","In Support.","Surgeon in a bloodied apron with a saw"),
("samurai","Samurai",6,"EL","R",{},"First strike: a soldier's first blow in each duel does ×3.","B","Duellist: +20% ATK while not flanked.","O-yoroi armour, horned kabuto, katana drawn"),
("janissary","Janissary",6,"RG","R",{"rng":5},"Guard volley: fires its muskets at range 5, then fights; on Bodyguard it shoots anything approaching the king.","B","Royal Guard.","White börk cap, musket and yatagan"),
("conquistador","Conquistador Lancer",6,"HC","E",{},"Steel and horse: frontal hits on it do ×0.6; its first charge into a battalion with no Spearmen is a Shatter.","B","Hammer and Anvil.","Morion, breastplate, Spanish horse, lance"),
# VII
("line_infantry","Line Infantry",7,"AR","C",{"rng":6,"atk":1.4,"iv":2.0},"Form square: can use Square (braced against cavalry), firing from every face at half rate.","D","Battle Line: three or more side by side: +10% ATK each.","Redcoat with a musket and shako"),
("grenadier","Grenadier",7,"HI","C",{},"Grenades: at first contact, an area blast (0.5 plot, ×2 ATK) knocks 2 soldiers back.","B","Breach runner.","Bearskin cap, bayonet, grenade pouch"),
("green_rifle","Rifleman",7,"SK","U",{"rng":11},"Marksman: picks support, artillery crews and commanders first.","B","Crossfire.","Dark green jacket, Baker rifle, crouched"),
("hussar","Hussar",7,"LC","U",{},"Pursuit: +50% damage to battalions under half strength.","B","Hunt ranged bonus: +20% against shooters.","Fur-trimmed pelisse, sabre, busby"),
("sapper","Sapper",7,"EN","U",{},"Earthworks: at deployment places 3 abatis plots (impassable until chopped, about 20 s) or one redoubt (cover).","D","Siege Escort.","Leather apron, axe and shovel, gabions"),
("field_battery","Field Battery",7,"AT","R",{},"Canister: within 4 plots it fires a cone instead of round shot (no minimum range).","D","Grand Battery.","Twelve-pounder with a horse team and crew in shakos"),
("cuirassier","Cuirassier",7,"HC","R",{},"Breastplate: frontal hits do ×0.6; charge mass 3.4.","B","Hammer and Anvil.","Steel cuirass, crested helmet, heavy sword"),
("old_guard","Old Guard",7,"RG","E",{},"Unbroken: its formation does not decay until it is down to 30%; on Bodyguard the king's aura is 50% wider.","B","Royal Guard.","Tall bearskins, white crossbelts, veteran moustaches"),
# VIII
("rifle_squad","Rifle Squad",8,"LI","C",{"rng":8},"Fire and move: shoots at half rate while advancing, then fights with bayonets.","B","Combined Arms: +10% while 3 different classes of yours are within 4 plots.","Steel helmet, bolt-action rifle, webbing"),
("field_medic","Field Medic",8,"SU","C",{},"Medic: every 1.5 s heals the most hurt soldier within 2 plots by 25%; +10% post-battle recovery.","D","In Support.","Red-cross armband and a medical satchel"),
("mg_team","Machine-Gun Team",8,"AR","U",{"n":3,"rng":10,"iv":0.25,"atk":0.4},"Suppress: sustained fire in a cone; soldiers it hits move 40% slower for 2 s.","B","Crossfire: two machine guns crossing fire get ×1.5 (not ×1.3).","Water-cooled machine gun on a tripod, two-man crew"),
("at_team","Anti-Tank Team",8,"SP","U",{"rng":4},"Anti-armour: ×3 damage to armour, heavy cavalry and siege; braced, it stops a tank's charge.","D","Spear Screen.","Anti-tank rifle crew in helmet netting"),
("combat_engineers","Combat Engineers",8,"EN","U",{},"Wire and sandbags: at deployment lays wire (3 plots, speed ×0.4) or sandbags (cover); in battle cuts enemy wire 3× faster.","D","Siege Escort.","Wire cutters, shovel and satchel charges"),
("stormtroopers","Stormtroopers",8,"EL","R",{},"Infiltrate: passes through gaps 1 file wide and throws grenades as it enters.","B","Breach runner.","Steel helmet, carbine and stick grenades, no insignia"),
("howitzer","Howitzer Battery",8,"AT","R",{"rng":18,"iv":5.0,"atk":1.3},"Indirect fire: ignores screens; 1.5-plot blast after a 0.8 s whistle; minimum range 6.","D","Grand Battery.","Heavy howitzer in a sandbag ring"),
("medium_tank","Medium Tank",8,"HC","E",{"n":1,"hp":2.8,"atk":1.4,"rng":8,"spd":60,"arcs":(0.3,0.6,1.0)},"Armour: frontal hits do ×0.3 except from anti-armour; mass 5; only anti-tank troops can brace against it.","B","Combined Arms: your infantry within 2 plots behind it take ×0.6 ranged damage.","Riveted medium tank with a short turret gun"),
# IX
("mech_infantry","Mechanised Infantry",9,"HI","C",{"rng":6},"Mounted: rides at speed 90 until first contact, then dismounts in 1 s.","B","Combined Arms.","Infantry with assault rifles beside their carrier"),
("riflemen","Assault Riflemen",9,"AR","C",{"rng":9},"Fire team: may use Loose without losing fire rate.","B","Concentrated Fire.","Modern helmet, plate carrier, assault rifle"),
("rpg_team","RPG Team",9,"SP","U",{"rng":5},"Rocket: ×3 against armour, ×2 against helicopters; 0.5-plot blast.","D","Spear Screen.","Rocket launcher and a loader with spare rockets"),
("sniper","Sniper Team",9,"SK","U",{"n":2,"rng":16,"iv":3.0,"atk":3.0},"Hidden until it fires; picks support, crews and commanders first.","B","Overwatch: +50% against battalions crossing open ground.","Ghillie suit and a long scoped rifle"),
("special_forces","Special Forces",9,"EL","R",{"rng":6},"Insertion: may start in the Reserve row and appear behind the enemy line at 10 s.","B","Hunt: +20% while on Hunt ranged or Focus commander.","Night camouflage, goggles, suppressed carbines"),
("attack_helicopter","Attack Helicopter",9,"LC","R",{"n":1,"hp":3.0,"atk":2.0,"rng":8,"spd":130},"Flies; rocket pods hit a 1-plot area. Archers and riflemen hit it at ×0.5; anti-armour at ×2.","B","Hunt ranged bonus.","Gunship with stub wings and rocket pods"),
("mlrs","Rocket Artillery",9,"AT","R",{"n":1,"rng":20,"iv":12,"atk":0.6},"Salvo: 12 rockets over 3 s across a 2-plot area, then 12 s to reload.","D","Grand Battery.","Truck with a forty-tube launcher"),
("mbt","Main Battle Tank",9,"HC","E",{"n":1,"hp":3.2,"atk":1.6,"rng":10,"spd":70,"arcs":(0.25,0.5,1.0)},"Armour: frontal hits ×0.25 except anti-armour; its gun pierces 2 soldiers; mass 6.","B","Combined Arms.","Low modern tank with a long gun and reactive armour"),
# X
("shield_automata","Shield Automata",10,"SH","C",{},"Hardlight: in Shield wall its front arc is ±90°; out of contact it repairs 2% HP a second.","D","Shield Wall.","Brass-and-steel automaton with a hexagonal energy shield"),
("railspear","Railspear Automaton",10,"SP","C",{"rng":3},"Anti-armour: ×3 against armour and mechs; braced, it stops a mech's charge.","D","Pike Formation.","Four-legged walker with a long rail lance"),
("exo_trooper","Exo-Trooper",10,"HI","U",{"rng":6,"arcs":(0.6,0.9,1.2)},"Jump step: once a battle it hops 3 plots over a battalion to land behind a line.","B","Combined Arms.","Power-assisted exosuit with a visor and plasma rifle"),
("hover_skimmer","Hover Skimmer",10,"LC","U",{"rng":6},"Hover: crosses rivers, mud and wire at full speed.","B","Crossfire.","Sleek two-seat skimmer with side guns"),
("repair_drones","Repair Drone Swarm",10,"SU","U",{},"Repair: the battalion it Protects regains 3% HP a second; 20% of that battalion's fallen machines get back up after 6 s.","D","In Support.","Cloud of small quad drones with welding arms"),
("jump_troopers","Jump Troopers",10,"EL","R",{},"Drop: starts in the Reserve row and at 8 s lands anywhere within 12 plots, knocking 4 soldiers back.","B","Breach runner.","Jump-pack troopers with energy blades"),
("railgun","Railgun Battery",10,"AT","R",{"rng":22},"Rail shot: hits every soldier along a 10-plot line, losing 10% per soldier hit.","D","Grand Battery.","Long twin-rail gun on a tracked base"),
("strider_mech","Strider Mech",10,"HC","E",{"n":1,"hp":3.4,"atk":1.6,"rng":6,"spd":60,"arcs":(0.3,0.6,1.0)},"Stomp: every blow knocks back everyone within half a plot; steps over obstacles; mass 6.","B","Hammer and Anvil.","Tall two-legged combat mech with arm cannons"),
# ---- expansion: 7 more per age (regional variants), 150 in all
# I (Egypt, Assyria, Troy, Persia)
("khopesh_warriors","Khopesh Warriors",1,"LI","C",{},"Hook: each hit strips 20% of the target's block for 4 s, so the next blow lands.","B","Hammer and Anvil: +20% against a battalion already in contact with your spears or shields.","Egyptian infantry with sickle-swords, linen kilts and wicker shields"),
("assyrian_archers","Assyrian Pavise Archers",1,"AR","C",{"rng":7},"Pavise pair: each archer has a shield-bearer, so it takes ×0.6 ranged damage from the front while it shoots.","D","Protected Archers.","Bearded archer with a tall reed shield held by a spearman"),
("siege_ram","Battering Ram",1,"SG","U",{"rng":1,"atk":0.6,"spd":30},"Ram: ×5 damage to walls and gates; its covered shed takes ×0.3 ranged damage.","D","Siege Escort.","Wheeled wooden shed with a bronze-headed ram"),
("chariot_archers","Chariot Archers",1,"LC","R",{"n":4,"rng":7,"spd":108},"Shoot and wheel: shoots on the move and turns away when an enemy closes to 2 plots.","B","Crossfire.","Light two-horse Egyptian chariot with a driver and an archer"),
("immortals","Persian Immortals",1,"RG","R",{"rng":5},"Ten thousand: once a battle, when it falls below half, 20% of its starting soldiers rejoin from the rear over 8 s.","B","Royal Guard.","Scale coats, wicker shields, spears and bows, embroidered robes"),
("myrmidons","Myrmidons",1,"EL","E",{},"Wrath: every duel it wins heals that soldier 10%; +15% ATK while the king is within 4 plots.","B","Duellist: +20% ATK while not flanked.","Bronze-masked warriors with ant-crest helmets and long spears"),
("golden_chariots","Pharaoh's Golden Chariots",1,"HC","L",{"n":3,"spd":110,"hp":1.1},"Glittering charge: its first charge Shatters any battalion that is not braced, and every pass it runs along a flank strikes 8 soldiers.","B","Hammer and Anvil.","Gilded chariots with plumed horses and the royal blue crown"),
# II (Gaul, Greece, Han, Rome, Carthage, Parthia)
("gallic_warband","Gallic Warband",2,"LI","C",{"n":14},"Furor: its first 4 s of contact hit +40%, then −10% until the fight ends.","B","Pack: +10% ATK per other light infantry battalion within 2 plots (max +30%).","Long-haired warriors with oval shields and long iron swords"),
("cretan_archers","Cretan Archers",2,"AR","C",{"rng":9},"Long shot: +1 range band, and its arrows ignore a Loose formation's area protection.","B","Concentrated Fire.","Greek mercenary archers with small bronze bucklers"),
("han_halberdier","Han Ji Halberdier",2,"SP","U",{},"Hook and thrust: braced like spears, and a hit on a cavalry soldier pulls him down (stun 1 s).","D","Pike Formation.","Lacquered armour, ji halberd with a crescent blade"),
("roman_medicus","Roman Medicus",2,"SU","U",{},"Field dressing: every 2 s heals the most hurt soldier within 2 plots by 20%; +10% post-battle recovery.","D","In Support.","Tunic and leather satchel with bronze instruments"),
("sacred_band","Sacred Band of Carthage",2,"EL","R",{},"Oath-bound: pairs of soldiers fight together; while both live each deals +25%.","B","Layered Defence.","Carthaginian nobles in white linen and gilded bronze"),
("cataphract","Parthian Cataphract",2,"HC","E",{"spd":90},"Iron horse: horse and rider armoured; frontal and side hits ×0.6; charge mass 3.4.","B","Hammer and Anvil.","Rider and horse covered in scale, long kontos lance"),
("praetorian","Praetorian Guard",2,"RG","L",{"rng":3},"Caesar's shield: in Shield wall on Bodyguard nothing reaches the king through its front; its pila volley halves the block of every soldier it hits.","B","Royal Guard.","Scorpion-badged scuta, crested helmets, purple cloaks"),
# III (Vikings, Franks, Tang, Byzantium, Camelot)
("viking_raiders","Viking Raiders",3,"LI","C",{"spd":76},"Shore landing: on river and beach maps it starts 2 plots further forward.","B","Breach runner: it may enter a gap only 1 file wide.","Bearded raiders with axes, round shields and spangenhelms"),
("francisca_throwers","Francisca Throwers",3,"SK","C",{"rng":3},"Axe volley: one throw just before contact breaks 2 shields per throw (target block −30% for 5 s).","B","Crossfire.","Frankish warriors with throwing axes in their belts"),
("tang_crossbow","Tang Crossbowmen",3,"AR","C",{"rng":9,"atk":1.1},"Rotating ranks: in Staggered it fires 30% more often.","B","Concentrated Fire.","Tang soldiers in red-lacquered lamellar with crossbows"),
("abbey_monks","Abbey Monks",3,"SU","U",{},"Prayer: battalions within 3 plots take −10% damage while the monks stand still.","D","In Support.","Hooded monks carrying a reliquary and lanterns"),
("frankish_scara","Frankish Scara",3,"HC","R",{},"Couched lance: its first blow after a charge hits ×1.8 and ignores block.","B","Countercharge.","Carolingian horsemen in mail with long lances and kite shields"),
("varangian","Varangian Guard",3,"RG","E",{},"Dane axe: every blow also hits the soldier beside its target; on Bodyguard it reacts 50% further out.","B","Royal Guard.","Norse guard of the emperor with great axes and gilded mail"),
("twelve_peers","The Twelve Peers",3,"EL","L",{"n":4,"hp":1.5,"atk":1.4},"Paladins: never Isolated; each peer duels up to 3 enemies at once; when one falls the others get +15% for the battle.","B","Countercharge.","Twelve paladins of the emperor in gleaming mail with named swords"),
# IV Myth (Dragons, Arcane, Beasts)
("scaleguard","Scaleguard Spearmen",4,"SP","C",{},"Dragonscale: fire and breath attacks do ×0.5 to it; braces against beasts and fliers.","D","Pike Formation.","Kobold-like dragonkin with scale shields and long spears"),
("beastmaster","Beastmaster Hunters",4,"SK","C",{"rng":4},"Loose the hounds: at contact range it releases 4 hounds that harry the target (slows 20%).","B","Hunt: ×1.3 against Isolated battalions.","Fur-clad hunters with javelins and hounds on leashes"),
("frost_weaver","Frost Weaver",4,"AR","U",{"rng":7},"Frost bolt: its hits slow the target battalion by 30% for 2 s; slowed chargers lose their charge.","B","Crossfire.","White-robed mage with an ice-blue staff"),
("earth_shaper","Earth Shaper",4,"EN","U",{},"Stone wall: at deployment raises 3 plots of stone wall (blocks movement, cover against ranged).","D","Siege Escort.","Druid with stone runes orbiting their hands"),
("eagle_riders","Giant Eagle Riders",4,"LC","U",{"n":4,"spd":130},"Flies over battalions and terrain; dives on shooters (+30% against Archers and Artillery).","B","Hunt: +20% on Hunt ranged.","Riders on great golden eagles"),
("spellblade","Spellblade",4,"EL","R",{},"Blink: once a battle it blinks 3 plots into the flank of the battalion it fights.","B","Duellist: +20% ATK while not flanked.","Armoured mage-knight with a glowing runed sword"),
("war_mammoth","War Mammoth",4,"SG","E",{"hp":1.4},"Trample: charges with mass 5; every step knocks soldiers aside; ×3 against walls.","B","Spearhead: infantry directly behind it enter the breaches it opens at once.","Woolly mammoth with a war howdah of archers"),
# V (England, Genoa, Switzerland, Mamluks, Hospitallers, Mongols)
("feudal_levy","Feudal Levy",5,"LI","C",{"n":16,"hp":0.9},"Numbers: costs 1 Command for 16 troops (others 12).","B","Pack: +10% per other light infantry within 2 plots (max +30%).","Peasants in padded jackets with billhooks and spears"),
("genoese_crossbow","Genoese Crossbowman",5,"AR","C",{"rng":9,"atk":1.3,"iv":2.0},"Pavise: on Hold it plants pavises (front ranged ×0.4) and reloads behind them.","D","Protected Archers.","Crossbowmen in red-and-white with big painted pavises"),
("swiss_halberd","Swiss Halberdiers",5,"SP","C",{},"Push of pike: in a Wedge of pikes it may Charge; braced, it Stops even heavy cavalry with no losses in rank 1.","D","Pike Formation.","Slashed doublets, halberds and the white cross"),
("pavisiers","Pavisiers",5,"SH","U",{},"Wall of pavises: in Shield wall it also protects a shooter battalion directly behind it (ranged ×0.5).","D","Shield Wall.","Infantry with tall painted pavise shields and short swords"),
("mamluk","Mamluk Heavy Cavalry",5,"HC","R",{"rng":5},"Bow and lance: shoots 2 volleys during its approach, then charges.","B","Hammer and Anvil.","Mailed riders with bows, lances and silk surcoats"),
("hospitallers","Knights Hospitaller",5,"RG","E",{},"Hospital: on Bodyguard the king heals 1% a second; its soldiers heal 10% when the battalion wins a duel.","B","Royal Guard.","Black surcoats with white crosses, great helms"),
("keshig","Keshig Guard",5,"EL","L",{"rng":6,"spd":100},"Khan's guard: mounted elite that shoots and fights; never counts as Isolated; +30% against battalions it hits in the side.","B","Hunt: +20% on Focus commander.","Mongol imperial guard in lacquered lamellar with bow and sabre"),
# VI (Japan, Inca, Ming, Germany, Aztec, Ottoman, Poland)
("ashigaru_yari","Ashigaru Yari",6,"SP","C",{"rng":2},"Long yari: two ranks fight at once; braced, cavalry charges are Stopped.","D","Spear Screen.","Conical jingasa hats, long spears, clan sashimono"),
("inca_slingers","Inca Slingers",6,"SK","C",{"rng":6},"Stone storm: area hits on Loose battalions are not halved.","B","Crossfire.","Andean slingers in patterned tunics"),
("fire_arrow_cart","Fire Arrow Cart",6,"AT","U",{"n":2,"rng":12,"iv":8.0,"atk":0.5},"Rocket swarm: 100 fire arrows over a 2-plot area in 2 s, then a long reload.","D","Grand Battery.","Ming cart with a hive of rocket arrows"),
("reiter","Reiter Pistoleers",6,"LC","U",{"rng":2},"Caracole: rides up, fires pistols at range 2 and wheels away, three times.","B","Crossfire.","Black-armoured German horsemen with wheellock pistols"),
("jaguar_warriors","Jaguar Warriors",6,"EL","R",{"spd":74},"Capture: its kills knock out instead (enemy losses heal back 0% after the battle); +20% against Isolated battalions.","B","Hunt: +20% on Hunt ranged.","Aztec warriors in jaguar pelts with macuahuitl"),
("great_bombard","Ottoman Great Bombard",6,"SG","E",{"rng":16,"iv":10.0,"atk":1.8,"spd":16},"Siege ball: one shot every 10 s; ×6 against walls; a 1-plot blast on troops.","D","Siege Escort.","Enormous bronze cannon on a timber bed"),
("winged_hussars","Winged Hussars",6,"HC","L",{"spd":108},"Wings of steel: its charge mass is 4; it reforms and charges again in 3 s.","B","Hammer and Anvil.","Polish lancers with feathered wings and leopard pelts"),
# VII (France, America, Russia, Zulu, Britain, Highlands)
("voltigeurs","Voltigeurs",7,"LI","C",{"rng":6},"Screen: in Loose in front of your line it takes ×0.7 ranged damage and picks off officers (−10% enemy ATK for 6 s on hit battalions).","B","Crossfire.","French light infantry with yellow collars"),
("minutemen","Minutemen",7,"SK","C",{"rng":7},"From cover: in forest or behind walls it hits +30%.","B","Overwatch: +30% against battalions crossing open ground.","Colonial militia with muskets and powder horns"),
("cossacks","Cossacks",7,"LC","C",{},"Raid: +40% against Artillery, Support and wagons.","B","Hunt: +20% on Hunt ranged.","Fur hats, lances and curved shashka swords"),
("zulu_impi","Zulu Impi",7,"SH","U",{"spd":72},"Horns of the buffalo: two impi side by side in Crescent count as Encircling a battalion they both touch.","D","Shield Wall.","Zulu warriors with cowhide shields and iklwa spears"),
("horse_artillery","Horse Artillery",7,"AT","R",{"spd":60},"Galloper guns: limbers and unlimbers in 2 s, so it can move once in battle.","D","Grand Battery.","Light guns with mounted crews"),
("highlanders","Highland Regiment",7,"EL","E",{"rng":6},"Thin red line: two ranks in Line hold as if they were four (stability ×2).","B","Battle Line.","Kilted soldiers in red coats with feather bonnets"),
("gatling_gun","Gatling Gun",7,"AR","L",{"n":2,"rng":9,"iv":0.2,"atk":0.4},"Crank fire: a sweeping stream; soldiers it hits move 40% slower for 2 s.","B","Crossfire.","Six-barrelled gun on a carriage with a crank"),
# VIII
("bren_gun","Bren Gun Team",8,"SK","C",{"rng":8},"Light machine gun: fires while moving in Loose.","B","Crossfire.","Two-man team with a light machine gun and spare magazines"),
("mortar_team","Mortar Team",8,"AT","C",{"n":3,"rng":10,"iv":3.0,"atk":0.6},"Indirect: shoots over screens and walls; minimum range 3.","D","Grand Battery.","Crew with a tube mortar and bomb crates"),
("motorcycle_scouts","Motorcycle Scouts",8,"LC","C",{"rng":5,"spd":120},"Recon: reveals hidden enemy battalions within 6 plots.","B","Hunt: +20% on Hunt ranged.","Sidecar motorcycles with a machine gun"),
("flamethrower","Flamethrower Team",8,"HI","U",{"rng":2},"Flame: a short cone that burns for 3 s and ignores cover; ×3 against bunkers and trenches.","B","Breach runner.","Tank on the back, nozzle and protective hood"),
("dive_bombers","Dive Bombers",8,"LC","R",{"n":1,"hp":2.0,"atk":2.4,"rng":8,"spd":140},"Flies; a screaming dive drops a 1-plot blast every 10 s. Air defence and machine guns hit it ×2.","B","Combined Arms.","Gull-winged dive bomber with a siren"),
("commandos","Commandos",8,"EL","E",{"rng":6},"Raid: may deploy hidden on a flank; +40% against Artillery and Support.","B","Hunt: +20% on Hunt ranged.","Green berets, blackened faces, Sten guns"),
("heavy_tank","Heavy Tank",8,"HC","L",{"n":1,"hp":3.4,"atk":1.6,"rng":9,"spd":46,"arcs":(0.25,0.5,1.0)},"Heavy armour: frontal hits ×0.25 except anti-armour; its gun pierces 2 soldiers; mass 6.","B","Combined Arms.","Massive tank with a long 88 gun"),
# IX
("guerrilla","Guerrilla Fighters",9,"LI","C",{"rng":6},"Vanish: in forest or urban terrain it is hidden until it fires; it can fall back through jungle at full speed.","B","Crossfire.","Fighters in pith helmets and sandals with rifles"),
("shield_squad","Shield Squad",9,"SH","C",{"rng":4},"Ballistic shields: frontal ranged ×0.3; pistols at range 4.","D","Shield Wall.","Black ballistic shields and helmets"),
("combat_medics","Combat Medics",9,"SU","C",{},"Medevac: every 1.5 s heals 25% within 2 plots; +15% post-battle recovery.","D","In Support.","Medics with stretchers and red-cross helmets"),
("mine_engineers","Mine Engineers",9,"EN","U",{},"Minefield: at deployment mines 3 plots (the first battalion through loses 10% and stops 2 s).","D","Siege Escort.","Engineers with mine detectors and a minelayer"),
("recon_jeeps","Recon Jeeps",9,"LC","U",{"rng":7,"spd":130},"Spot: battalions it sees take +15% from your artillery.","B","Combined Arms.","Light four-wheel drives with mounted guns"),
("republican_guard","Presidential Guard",9,"RG","E",{"rng":7},"Last line: on Bodyguard it cannot be Broken in and its armour vehicles guard the king's flanks.","B","Royal Guard.","Red berets, armoured carriers and heavy machine guns"),
("cruise_missile","Cruise Missile Battery",9,"AT","L",{"n":1,"rng":30,"iv":15.0,"atk":3.0},"Precision strike: every 15 s a 1.5-plot blast on the enemy battalion with the most soldiers, wherever it is.","D","Grand Battery.","Truck-mounted launcher with two long missiles"),
# X
("strike_drones","Strike Drone Swarm",10,"SK","C",{"n":10,"rng":6,"spd":110},"Swarm: flies; ignores terrain; spreads out so area attacks hit it ×0.5.","B","Crossfire.","A cloud of small quadcopter drones"),
("plasma_riflemen","Plasma Riflemen",10,"AR","C",{"rng":9},"Plasma: its shots burn 10% for 2 s and halve energy shields.","B","Concentrated Fire.","Soldiers in sealed armour with glowing plasma rifles"),
("clone_infantry","Clone Infantry",10,"LI","C",{"n":16,"hp":0.9},"Vat-grown: after the battle 25% of its losses are replaced free.","B","Pack: +10% per other light infantry within 2 plots (max +30%).","Identical white-armoured clone troopers"),
("nanite_engineers","Nanite Engineers",10,"EN","U",{},"Nanite wall: at deployment grows 3 plots of wall; in battle repairs friendly walls and mechs 3% a second.","D","Siege Escort.","Engineers with silver nanite clouds round their gauntlets"),
("phase_knights","Phase Knights",10,"RG","R",{},"Phase shift: every 10 s each knight ignores the next blow; on Bodyguard it teleports to the king's side when he is hit.","B","Royal Guard.","Shimmering armour that flickers between positions"),
("titan_walker","Titan Walker",10,"SG","E",{"hp":1.6,"rng":10},"Titan: steps over battalions and walls; its main gun hits a 1-plot area; mass 8.","B","Spearhead: infantry directly behind it enter the breaches it opens at once.","A tower-tall walker with a city-crushing cannon"),
("psi_templar","Psi Templar",10,"EL","L",{"rng":4},"Psionic storm: every 12 s a 1.5-plot storm on the densest enemy block; its blades ignore armour.","B","Duellist: +20% ATK while not flanked.","Robed warrior-mystics with psionic blades"),
]
LINES = [
("Spear → anti-armour",["spear_band","hoplite / han_halberdier","fyrd_spear",None,"flemish_pike / swiss_halberd","tercio_pike / ashigaru_yari",None,"at_team","rpg_team","railspear"]),
("Shield → heavy foot",["shield_bearers","legionary","shieldmaiden",None,"men_at_arms / pavisiers",None,"grenadier / zulu_impi","flamethrower","mech_infantry / shield_squad","exo_trooper / shield_automata"]),
("Bows → guns",["composite_bowmen / assyrian_archers","qin_crossbow / cretan_archers","toxotai / tang_crossbow",None,"longbowman / genoese_crossbow","arquebusier","line_infantry / gatling_gun","mg_team","riflemen","plasma_riflemen"]),
("Light foot",["club_band / khopesh_warriors","gallic_warband","viking_raiders",None,"feudal_levy","privateer","voltigeurs","rifle_squad","guerrilla","clone_infantry"]),
("Skirmishers",["slingers","peltast","francisca_throwers",None,"sherwood_outlaw","inca_slingers","green_rifle / minutemen","bren_gun","sniper","strike_drones"]),
("Light horse → air",["chariot_archers","numidian_rider","sasanian_horse_archer",None,"mongol_horse_archer","reiter","hussar / cossacks","motorcycle_scouts / dive_bombers","recon_jeeps / attack_helicopter","hover_skimmer"]),
("Heavy horse → armour",["war_chariot / golden_chariots","companion / cataphract","round_table_knight / frankish_scara",None,"templar / mamluk","conquistador / winged_hussars","cuirassier","medium_tank / heavy_tank","mbt","strider_mech"]),
("Elite",["spartiate / myrmidons","sacred_band","berserker / twelve_peers",None,"keshig","samurai / jaguar_warriors","highlanders","stormtroopers / commandos","special_forces","jump_troopers / psi_templar"]),
("Guard",["immortals","praetorian","huscarl / varangian",None,"hospitallers","janissary","old_guard",None,"republican_guard","phase_knights"]),
("Artillery",[None,"scorpion","greek_fire",None,None,"bombard / fire_arrow_cart","field_battery / horse_artillery","howitzer / mortar_team","mlrs / cruise_missile","railgun"]),
("Siege",["siege_ram","war_elephant",None,None,"trebuchet","great_bombard",None,None,None,"titan_walker"]),
("Engineers",[None,None,None,None,"war_wagon",None,"sapper","combat_engineers","mine_engineers","nanite_engineers"]),
("Support",["temple_drummers","roman_medicus","abbey_monks",None,None,"ships_surgeon",None,"field_medic","combat_medics","repair_drones"]),
]

# ---- the card's ability box: a short name and a rules text of at most about 140 characters. Most abilities above are
# written "Name: rule"; these are named here, or shortened to fit the card.
ABILITY_CARD = {
"war_chariot": ("Drive-by", "On Flank it runs along the enemy's side, each chariot striking up to 6 soldiers, then wheels for another pass (3 passes)."),
"legionary": ("Pila and Testudo", "Before contact each soldier throws a pilum (x2 ATK) that halves the target's block for 5 s. In Shield wall, arrows do x0.4."),
"drake_rider": ("Wyvern Dive", "Flies over battalions and terrain; its first blow hits x2 and knocks 3 back. Only braced Spearmen facing it stop it."),
"elder_dragon": ("Fire Breath", "Flies. Every 8 s a 3-plot cone burns for 3 s; x3 against structures. Counts as two troops for the Myth age set."),
"sniper": ("Hidden Marksman", "Hidden until it fires; picks support, crews and commanders first."),
"attack_helicopter": ("Gunship", "Flies; rocket pods hit a 1-plot area. Archers and riflemen hit it at x0.5; anti-armour at x2."),
"eagle_riders": ("Eagle Dive", "Flies over battalions and terrain; dives on shooters (+30% against Archers and Artillery)."),
"dive_bombers": ("Screaming Dive", "Flies; a dive drops a 1-plot blast every 10 s. Air defence and machine guns hit it x2."),
}

# ---- the shared synergies, for the card's one-line synergy text (a troop's own text wins when it gives one)
SYNERGY_TEXT = {
"Crossfire": "+30% when another of your ranged battalions hits the same target from 60 degrees or more apart.",
"Hammer and Anvil": "+40% damage to a battalion already fighting your infantry.",
"Siege Escort": "With an infantry battalion adjacent in front, its crew takes x0.5 melee damage.",
"Hunt": "+20% on Hunt ranged or Focus commander; more against Isolated battalions.",
"Royal Guard": "While within 3 plots of the king, the king takes -20% damage.",
"Grand Battery": "Two or more artillery battalions side by side: +1 range and +15% ATK.",
"Pike Formation": "Side by side with another Spearmen battalion, both brace at x3.",
"Shield Wall": "+10% HP for each adjacent Shield battalion (max +20%).",
"In Support": "Directly behind a battalion, that battalion's rear ranks step up in half the time.",
"Concentrated Fire": "+10% per other ranged battalion on the same target (max +30%).",
"Combined Arms": "+10% while 3 different classes of yours are within 4 plots.",
"Breach runner": "It may enter a gap only 1 file wide (others need 2).",
"Pack": "+10% ATK for each other friendly light infantry battalion within 2 plots (max +30%).",
"Protected Archers": "With a friendly melee battalion within 2 plots in front, it takes x0.5 ranged damage.",
"Spear Screen": "Shooters within 2 plots are covered: cavalry that reach them are intercepted by it first.",
"Duellist": "+20% ATK while not flanked.",
"Spearhead": "Your infantry directly behind it enter the breaches it opens at once.",
"Layered Defence": "A second friendly line within 3 plots behind your front line gives the front line +10% HP.",
"Countercharge": "+25% impact when it hits a charging enemy in the side.",
"Battle Line": "Three or more side by side: +10% ATK each.",
"Hunt ranged bonus": "+20% against shooters.",
"Overwatch": "+30% against battalions crossing open ground.",
}

# ---- the 11 Legends (section 6.11): War Council cards, small numbers, big rules. id, name, title, age, rule
LEGENDS = [
("leonidas", "Leonidas", "The Hot Gates", 1, "Spearmen may use Shield wall; your Shield walls on Hold cannot be Broken in (a Break-in becomes Held)."),
("hannibal", "Hannibal", "Cannae", 2, "Crescent for all infantry; an enemy battalion in contact with two of yours counts as Encircled."),
("sun_tzu", "Sun Tzu", "The Art of War", 2, "+1 Re-order every battle: change the plan once the enemy shows his."),
("king_arthur", "King Arthur", "The Round Table", 3, "Heavy cavalry may take Protect and Bodyguard; the king's aura is 50% wider."),
("merlin", "Merlin", "The Sleeping Wizard", 4, "The first of your battalions to be destroyed each battle returns once at 40% strength."),
("genghis_khan", "Genghis Khan", "The Tumen", 5, "Light cavalry may Charge; Flank routes go 2 plots wider; feigned retreats mark for +30% (stacking with the Mongol Horse Archer)."),
("oda_nobunaga", "Oda Nobunaga", "Three-Rank Volley", 6, "Archers in Staggered shoot with three ranks (fire rate x1.3)."),
("napoleon", "Napoleon", "La Grande Batterie", 7, "Grand Battery needs only side-by-side artillery of any kind and adds +1 more range; infantry Column impact x1.5."),
("john_monash", "John Monash", "Combined Arms", 8, "Tanks and mechs shield infantry within 3 plots behind them (x0.6 ranged); Combined Arms needs 2 classes."),
("vo_nguyen_giap", "Vo Nguyen Giap", "Tunnel War", 9, "One battalion may deploy hidden anywhere in your half and appears when an enemy comes within 4 plots."),
("orbital_command", "The Orbital Command", "Orbital Command", 10, "Call Reserves gains +1 charge and reserves land anywhere in your half."),
]
# War Council slots: 2, +1 at ages 3, 6 and 9
COUNCIL = {"base": 2, "plus_at": [3, 6, 9]}

# ---- Manuals (section 6.11): shop consumables, one per class. Level 1 a rule, level 2 +5% HP and ATK for the class,
# level 3 a second rule.
MANUALS = {
"LI": ("Manual of the Skirmish Line", "Light infantry wheel and change formation 25% faster.", "Light infantry on Flank may cross one friendly battalion."),
"HI": ("Manual of the Heavy Foot", "Hits on heavy infantry's sides do x1.0 at most.", "Heavy infantry in Square loses no speed."),
"SH": ("Manual of the Shield", "Shield infantry front arc +15 degrees.", "Shield walls wheel twice as fast."),
"SP": ("Manual of the Pike", "Spearmen brace 1 s sooner against a charge.", "Braced Spearmen strike chargers x3 (not x2.5)."),
"AR": ("Manual of the Bow", "Archers fire over one more friendly battalion.", "Archers on Hold get +1 range."),
"SK": ("Manual of the Skirmisher", "Skirmishers fall back 20% faster.", "Skirmishers in Loose take x0.4 area damage."),
"LC": ("Manual of the Light Horse", "Light cavalry Flank routes go 1 plot wider.", "Light cavalry reform 2 s after a pass."),
"HC": ("Manual of the Lance", "Heavy cavalry charge mass +0.3.", "Heavy cavalry reform their Wedge 2 s sooner."),
"AT": ("Manual of the Gun", "Artillery minimum range -1 plot.", "Artillery side by side reload 15% faster."),
"EN": ("Manual of the Sapper", "Engineers build their works 30% bigger.", "Engineers repair friendly works 2% a second."),
"SU": ("Manual of the Surgeon", "Support range +1 plot.", "Support heals 25% more."),
"RG": ("Manual of the Guard", "Royal guard on Bodyguard react from 1 plot further.", "Royal guard cannot be Shattered within 3 plots of the king."),
"EL": ("Manual of the Champion", "Elite infantry may enter gaps 1 file wide.", "Elite infantry win ties in duels."),
"SG": ("Manual of the Siege", "Siege units x1.5 against structures.", "Siege units take x0.7 ranged damage."),
}

# ---- age sets (section 6.10): counted by distinct troops of one age deployed. Tier 1 at 3 troops (Drilled, every
# age), tier 2 at 5 troops (the age's own rule).
AGE_SET = {
1: ("bronze_wall", "Bronze Wall", "Spearmen may use Shield wall."),
2: ("manipular", "Manipular", "Staggered for heavy and shield infantry."),
3: ("sworn", "Sworn", "Your battalions never count as Isolated within 4 plots of the king."),
4: ("ley_lines", "Ley Lines", "Ability cooldowns -20%."),
5: ("chivalry", "Chivalry", "Heavy cavalry reforms after a charge in 4 s."),
6: ("pike_and_shot", "Pike and Shot", "Every Spearmen battalion covers adjacent shooters (as the Tercio Pikeman)."),
7: ("volley_fire", "Volley Fire", "Archers' first volley at contact range x1.5."),
8: ("combined_arms", "Combined Arms", "Combined Arms needs 2 classes, not 3."),
9: ("air_cover", "Air Cover", "Your Light cavalry fliers are hit at x0.7."),
10: ("networked", "Networked", "Concentrated Fire counts every battalion in range of the target."),
}
DRILLED = ("drilled", "Drilled", "Formation changes and rank step-ups 20% faster.")
# troops that count twice for their age set
SET_WEIGHT = {"elder_dragon": 2}

# ---- the age colours (card window and set tags): main, dark, light
AGE_COLORS = {
1: [[176, 132, 72], [88, 62, 32], [232, 210, 160]], 2: [[170, 50, 50], [90, 30, 30], [230, 200, 120]],
3: [[60, 90, 150], [30, 44, 80], [210, 214, 230]], 4: [[110, 60, 170], [52, 30, 90], [222, 200, 255]],
5: [[150, 160, 180], [60, 70, 90], [230, 210, 120]], 6: [[170, 40, 40], [70, 20, 20], [230, 220, 200]],
7: [[40, 60, 130], [20, 28, 64], [230, 220, 190]], 8: [[96, 104, 70], [46, 50, 32], [210, 204, 170]],
9: [[70, 80, 90], [32, 36, 42], [200, 210, 220]], 10: [[50, 70, 150], [20, 30, 70], [140, 220, 255]],
}

# ---- migration of the 87 old recruits (section 6.12). Old id -> new troop id. The 15 economy cards have no troop:
# they are refunded (REFUND) and kept only as Retired binder cards. The Undead and Warband cards map to troops in a
# run, but their binder slots move to the Retired page (their art is cut).
ALIASES = {
"pitchfork_brawler": "club_band", "militia_spear": "spear_band", "militia_archer": "assyrian_archers", "village_priest": "temple_drummers",
"cadet_brawler": "grenadier", "cadet": "line_infantry", "cadet_marksman": "green_rifle", "drill_sergeant": "old_guard",
"gladiator": "gallic_warband", "legionary": "legionary", "pilum_thrower": "peltast", "signifer": "roman_medicus",
"clay_brawler": "legionary", "terracotta_spear": "hoplite", "terracotta_xbow": "qin_crossbow", "kiln_master": "scorpion",
"mace_brother": "men_at_arms", "knight": "round_table_knight", "crossbow_squire": "longbowman", "herald": "hospitallers",
"berserker": "berserker", "shieldmaiden": "shieldmaiden", "axe_thrower": "francisca_throwers", "skald": "huscarl",
"sumo": "privateer", "samurai": "samurai", "yumi_archer": "arquebusier", "taiko_drummer": "ships_surgeon",
"buccaneer": "privateer", "cutlass_pirate": "privateer", "musket_pirate": "arquebusier", "shanty_singer": "ships_surgeon",
"cqb_marine": "shield_squad", "bayonet_marine": "mech_infantry", "marine_sniper": "sniper", "field_medic": "field_medic",
"assault_marine": "jump_troopers", "space_marine": "exo_trooper", "heavy_bolter": "plasma_riflemen", "chaplain": "phase_knights",
"golem": "earth_shaper", "clockwork": "railspear", "ballista_auto": "railgun", "tinker": "repair_drones",
"battle_monk": "abbey_monks", "spellblade": "spellblade", "fire_mage": "fire_mage", "enchanter": "enchanter",
"whelp": "scaleguard", "drake_rider": "drake_rider", "fire_drake": "fire_mage", "dragon_priest": "enchanter", "elder_dragon": "elder_dragon",
"wolf_pack": "war_wolves", "boar_rider": "war_mammoth", "cave_bear": "cave_bear", "beast_hunter": "beastmaster", "beastmaster": "beastmaster",
"skeleton": "rune_warden", "ghoul": "cave_bear", "skeleton_archer": "apprentice", "necromancer": "enchanter",
"blade_goblin": "club_band", "shield_husk": "shield_bearers", "bog_spear": "spear_band", "grave_marshal": "hoplite",
"bone_archer": "composite_bowmen", "ash_hexer": "apprentice", "storm_harrier": "slingers",
"warhorn_caller": "temple_drummers", "banner_wight": "temple_drummers", "bone_chirurgeon": "temple_drummers",
}
ECONOMY = ["tax_collector", "recruiting_officer", "quartermaster", "imperial_potter", "royal_treasurer", "raider_chief",
           "rice_merchant", "treasure_hunter", "logistics_officer", "forge_master", "alchemist", "grave_robber", "dragon_hoard",
           "gear_mint", "trapper"]
# cut styles whose binder slots retire (the cards still map to troops in a run)
RETIRED_STYLES = ["undead", "warband"]
# a refunded card pays this many times its sell value; the Dragon's Hoard also gives a Legend booster
REFUND = {"mult": 1.5, "legend_booster": ["dragon_hoard"]}
