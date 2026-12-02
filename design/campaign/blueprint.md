# Booster Pack Armies — 100-Level Campaign Blueprint
**Version 1.0 · 2 December 2026 · Game-design and implementation specification**

## Design decision
Build one **100-level chronological main campaign**: eight historical or legendary ages (waves 1–90) plus the original ten-level future endgame (91–100). All **40 supplied iconic leaders** receive their own featured boss battle; **Emperor Sol (95)** and **Omega (100)** remain as future bosses. The rule that every fifth wave features a boss is retained. This gives 42 boss-bearing levels, including nine grand-boss finales, without lengthening the numbered campaign.

The uploaded inventory already has **100 five-unit factions and 100 commander sprite files**, four era-basic enemy sets, 77 recruit cards, 10 monster cards and extensive King/village/UI art. We keep all original files. The proposed new campaign directly references existing army asset IDs for **51 level placements (50 distinct source factions)**. Another **49 stage factions** are new concepts that should reuse or adapt existing art where possible. Displaced source armies go into optional Rift battles, regions, gauntlets and Endless: they are *not deleted*. This is a re-sequencing proposal, not a claim that the currently shipped build already contains these units.

**Five to six enemies per army** refers to *enemy archetypes*, not five to six individual soldiers. Each stage has five native types plus an optional sixth reinforcement type; its named featured boss is separate. Any replacement in the roster below with **Source #N** and a reworked label means its existing artwork is a starting point that requires modification.

## Nine-age progression and 42 main encounters
| Age | Waves | Theme | Major leaders |
|---|---:|---|---|
| I · Ancient Legends | 1–12 | Prehistory to Persia | Hector, Achilles, Sun Tzu, Leonidas, Xerxes I |
| II · Classical Empires | 13–24 | Macedon to Ptolemaic Egypt | Alexander the Great, Qin Shi Huang, Hannibal Barca, Julius Caesar, Cleopatra |
| III · Age of Legends | 25–35 | Mulan, Camelot, Franks and Vikings | Mulan, King Arthur, Lancelot, Charlemagne, Ragnar Lothbrok |
| IV · Medieval Warfare | 36–46 | Normans, Crusaders, Mongols and England | William the Conqueror, Richard the Lionheart, Robin Hood, Genghis Khan, Henry V |
| V · Exploration and Gunpowder | 47–57 | Conquistadors, early guns, navy and pirates | Henry VIII, Hernán Cortés, Elizabeth I, Tokugawa Ieyasu, Blackbeard |
| VI · Revolution and Empire | 58–68 | Continental, Napoleonic, naval and Civil War | George Washington, Napoleon Bonaparte, Horatio Nelson, Duke of Wellington, Abraham Lincoln |
| VII · The World Wars | 69–79 | Trenches, aircraft, armour and amphibious war | The Red Baron, Adolf Hitler, Winston Churchill, Joseph Stalin, Dwight D. Eisenhower |
| VIII · Cold War and Modern | 80–90 | China, Korea, Cuba, Vietnam and Iraq | Mao Zedong, Kim Il-sung, Fidel Castro, Ho Chi Minh, Saddam Hussein |
| IX · The Far Future | 91–100 | Cybernetics, extraterrestrials and machines | Emperor Sol, Omega |

**Boss production tiers:** Tier 1 iconic encounter: 32 named leaders, approximately two phases; Tier 2 age grand boss: Xerxes I (12), Cleopatra (24), Ragnar (35), Henry V (45), Blackbeard (57), Lincoln (68), Eisenhower (79), Saddam Hussein (90), with an additional third-phase arena escalation; Tier 3 future end boss: Omega (100) with three phases. Emperor Sol (95) is an extra future iconic boss. Boss levels near one another must vary format: duel, formation puzzle, siege objective and hazard survival rather than repeating HP bars.

## Army anatomy, layouts and counterplay
Every army should cover **five functional roles**: **Front** (holds contact), **Reach** (counter-charge or second rank), **Ranged** (area or focused ranged pressure), **Support** (healing, rally, signals, engineers or economy), **Elite** (era-defining unit). A **sixth** optionally enters as specialist or reserve. Unit titles in the roster are an art/AI specification; legacy unit labels can be adapted without changing existing asset IDs.

**Recommended deployment grid:** 9 columns × 5 enemy depth rows, row 1 facing the player, row 5 at the rear. This is a proposed encounter-local data structure, not a statement about the game's current map. A battle contains an opening detachment, the faction's main formation, and its commander/captain finale. A shieldwall, ambush and coastal fight should feel different even with equal enemy power.

| Template | Formation plan | Intended player counter |
|---|---|---|
| `horde` — Dispersed rush | Light units come from both sides, weak centre draws attention. | Area damage and reserve protection |
| `screen` — Ranged screen | Light frontline, spears behind, ranged troops on rear high ground. | Disrupt ranged firing line |
| `fort` — Fortified hold | Obstacles front; shields at gate; ranged units and commander behind cover. | Open one flank or breach gate |
| `cavalry` — Mounted sweep | Infantry holds centre while riders attack the outer columns. | Brace reach units on flanks |
| `chariot` — Chariot corridor | Light infantry pins the centre while chariots run side corridors. | Avoid marked wheel tracks |
| `wedge` — Shock wedge | Elite tip first, shield ranks diagonal behind, support on rear. | Break edge of wedge |
| `ambush` — False centre | Small visible screen conceals delayed flank entrants. | Keep rear reserve |
| `siege` — Siege battery | Shield screen protects rear engines and forward spotters. | Disable spotter or engine |
| `wall` — Shieldwall | Contiguous shields and spears; rear archers in corners. | Flank and prevent reformation |
| `reserve` — Rotating ranks | Initial central ranks plus signalling-triggered rear reserves. | Eliminate signalling units |
| `flank` — Double envelopment | Centre holds while fast elites attack both outer lanes. | Guard both wings |
| `skirmish` — Harassing ring | Mobile ranged spread around weak central anchor. | Pin kiting units against terrain |
| `river` — River crossing | Two shallow fords, rear ranged support across water. | Own one ford |
| `forest` — Concealed archery | Hidden archers behind forest and brush cover. | Scout or destroy cover |
| `beach` — Amphibious pressure | Landing parties on shore, offboard guns mark shore tiles. | Stop boarding captain and move between salvos |
| `ship` — Deck battle | Boarding troops on deck with cannon strips from offboard vessels. | Disable mast signal during cannon cooldown |
| `trench` — Entrenched lines | Rifle cells, machine-gun nests, covered rows and artillery markers. | Use cover and disable spotters |
| `air` — Airfield defence | Ground crews defend AA/radar; planes create telegraphed attack strips. | Disable support objective and dodge passes |
| `mechanized` — Armoured combined arms | Vehicles in wide lanes, infantry screen, signal staff in back. | Isolate armour from radio support |
| `guerrilla` — Concealed mobility | Thin visible line; squads enter trees, side trails or tunnel mouths. | Control entry points |
| `relay` — Network defence | Robots link shields and repairs to rear power nodes. | Break relays before attacking core |
| `swarm` — Swarm pressure | Numerous small entrants protect producer/repairer at rear. | Suppress the producer |
| `titan` — Final core | Large boss behind screen, cyclical flank nodes and repair units. | Remove nodes during exposed phase |

### Three example army arrangements
One letter represents a *slot/group*, not one individual soldier. `F` frontline, `P` spears, `R` ranged, `S` support, `E` elite, `B` boss, `#` solid obstruction, `.` open cell.

**Spartan pass (wave 10):** frontal defence
```text
R1 ###FFF###
R2 ###PPP###
R3 ###EEE###
R4 ##R...R##
R5 ###SBS###
```
**Carthage (wave 18):** double envelopment
```text
R1 E..FFF..E
R2 E...P...E
R3 ..P...P..
R4 ...RRR...
R5 ....BS...
```
**1940s mechanised bunker (wave 72):** armoured flanks
```text
R1 ..F###F..
R2 .E..P..E.
R3 ..R...R..
R4 ...SSS...
R5 ...#B#...
```
**Naval/air solution:** Keep ground combat on beach, fort, dock, deck or airfield. Naval broadside and aircraft attack as offboard hazards, with visible 1.5–2.5 second warning and destructible signal/radar/gunner objectives. Do not require converting the player's existing army into boats or introducing aerial pathfinding for every unit.

## All 100 enemy armies, unit types, formation layouts and tactics
**Source #N** = reuse original faction wave N as an art/logic base; **NEW** = new/recombined stage. Lists contain exactly **five standard unit archetypes + one sixth optional reinforcement**, while commander sprites and boss AI are separate. Reworked sprite sources are marked `†`. Each stage's terrain and tactic change how its units fight.

### I · Ancient Legends (levels 1–12)
| Wave | Army / commander | Source | Enemy types (5 + optional 6th) | Formation and arena | Signature tactic |
|---:|---|:---:|---|---|---|
| 1 | Neanderthal Tribe | #1 | Club Warriors, Neanderthal Spear Band, Hunters, Neanderthal Shaman, Neanderthal Cave Bear; **6th:** Tribal Drummer | `horde` · rocky pass | Pack hunters exploit isolated targets |
| 2 | Bronze Age Tribe | #3 | Bronze Age Bruisers, Primitive Spearmen, Slingers, Bronze Age Shaman, Bronze Age Cave Bear; **6th:** Tribesman | `screen` · muddy ford | Stone slingers outrange primitive melee |
| 3 | Trojan Army — **BOSS: Hector** | #81† | Trojan Shieldbearers, Trojan Spearmen, Trojan Archers, Trojan Signalers, Trojan Chariots; **6th:** Trojan Royal Guard | `fort` · Trojan gate | Chariots emerge through a single breached gate |
| 4 | Hittite Empire | #6 | Hittite Brawlers, Hittite Spearmen, Hittite Skirmishers, Hittite War Drummers, Heavy Chariots; **6th:** Levy Archer | `cavalry` · dry plain | Heavy chariots sweep the unguarded flank |
| 5 | Achaean Army — **BOSS: Achilles** | #82† | Achaean Swordsmen, Myrmidon Spearmen, Achaean Archers, War Standard Bearer, Myrmidon Champions; **6th:** Greek Chariot Guard | `wedge` · beachhead | Myrmidon spear wedge opens a champion duel |
| 6 | Egyptian New Kingdom | #5 | Egyptian Brawlers, Egyptian Spearmen, Archers, Egyptian War Drummers, Chariots; **6th:** Levy Spearman | `chariot` · Nile delta | Archers pin troops before chariot drive-bys |
| 7 | Eastern Zhou Warbands — **BOSS: Sun Tzu** | NEW | Shield Infantry, Long-Spear Line, Composite Bowmen, Signal Drummers, Chariot Scouts; **6th:** War Banner | `ambush` · bamboo ravine | False retreat reveals hidden archer line |
| 8 | Neo-Assyrian Empire | #9 | Neo-Assyrian Brawlers, Heavy Infantry, Neo-Assyrian Skirmishers, Neo-Assyrian War Drummers, Siege Engineers; **6th:** Levy Spearman | `siege` · walled camp | Siege engineers target strongest lane |
| 9 | Kingdom of Kush | #7 | Kush Brawlers, Kush Spearmen, Nubian Archers, Kush War Drummers, Chariots; **6th:** Levy Brawler | `screen` · desert ridge | Nubian longbows punish stationary groups |
| 10 | Spartan Army — **BOSS: Leonidas** | #15 | Spartan Brawlers, Spartan Hoplites, Helot Skirmishers, Spartan War Drummers, Spartan Champions; **6th:** Spartan Shield Captain | `fort` · Thermopylae pass | Narrow front forces shieldwall engagement |
| 11 | Neo-Babylonian Empire | #10 | Neo-Babylonian Brawlers, Spearmen, Archers, Neo-Babylonian War Drummers, Neo-Babylonian Champions; **6th:** Levy Archer | `wall` · city walls | Rotating spear lines preserve shield frontage |
| 12 | Achaemenid Persian Empire — **BOSS: Xerxes I** | #11 | Achaemenid Persian Brawlers, Persian Immortals, Persian Archers, Achaemenid Persian War Drummers, Achaemenid Persian Champions; **6th:** Persian Standard Bearer | `reserve` · imperial encampment | Immortals enter in disciplined reserves |

### II · Classical Empires (levels 13–24)
| Wave | Army / commander | Source | Enemy types (5 + optional 6th) | Formation and arena | Signature tactic |
|---:|---|:---:|---|---|---|
| 13 | Greek City-State Coalition | NEW | Hoplites, Spear Militia, Slingers, Flute Caller, Heavy Cavalry; **6th:** Greek Peltast | `wall` · rocky olive fields | Hoplites advance in compact blocks |
| 14 | Macedonian Empire — **BOSS: Alexander the Great** | #20 | Macedonian Brawlers, Phalangites, Macedonian Skirmishers, Macedonian War Drummers, Companion Cavalry; **6th:** Companion Scout | `wedge` · wide plain | Phalanx pins targets for companion flank |
| 15 | Qin Dynasty — **BOSS: Qin Shi Huang** | #25 | Qin Brawlers, Qin Spearmen, Crossbowmen, Qin War Drummers, Qin Chariots; **6th:** Qin Banner Guard | `wall` · imperial drill square | Crossbow volleys synchronise with spear ranks |
| 16 | Mauryan Empire | #13 | Mauryan Brawlers, Mauryan Spearmen, Mauryan Archers, Mauryan War Drummers, Armoured War Elephants; **6th:** Levy Spearman | `cavalry` · river floodplain | Elephant charges split a defensive line |
| 17 | Seleucid Empire | #16 | Seleucid Brawlers, Phalangites, Seleucid Skirmishers, Seleucid War Drummers, Cataphracts; **6th:** Levy Archer | `wedge` · steppe highway | Phalangites screen cataphract charge |
| 18 | Carthaginian Army — **BOSS: Hannibal Barca** | #30 | Carthaginian Brawlers, Carthaginian Spearmen, Numidian Cavalry, Carthaginian War Drummers, War Elephants; **6th:** Carthaginian Veteran | `flank` · Italian valley | Centre yields while cavalry closes both sides |
| 19 | Gallic Confederation | #18 | Celtic Warriors, Gallic Spearmen, Gallic Skirmishers, Gallic War Drummers, Gallic Cavalry; **6th:** Levy Archer | `horde` · wooded hill | Charging warriors gain momentum across open ground |
| 20 | Roman Republic — **BOSS: Julius Caesar** | #35 | Roman Brawlers, Legionaries, Roman Skirmishers, Roman War Drummers, Centurions; **6th:** Roman Standard Bearer | `wall` · fortified Roman camp | Testudo shifts into pilum volleys |
| 21 | Han Dynasty | #17 | Han Brawlers, Han Spearmen, Han Crossbowmen, Han War Drummers, Elite Cavalry; **6th:** Levy Spearman | `screen` · walled frontier | Crossbow screen protects fast elite horsemen |
| 22 | Numidian Kingdom | NEW | Tribal Spearmen, Javelin Cavalry, Desert Slingers, Horn Caller, Royal Horse Guard; **6th:** Light Horse Archer | `skirmish` · North African plain | Javelin riders kite spear formations |
| 23 | Ptolemaic Royal Guard | NEW | Palace Shieldguard, Sarissa Guard, Cretan Archer, Court Standard Bearer, Royal Companion; **6th:** Royal Chariot | `fort` · Alexandrian palace | Guard lines protect the palace signal posts |
| 24 | Ptolemaic Egypt — **BOSS: Cleopatra** | NEW | Egyptian Guards, Royal Pikemen, Nubian Archers, Court Healer, Ptolemaic Cataphracts; **6th:** Royal Barge Guard | `river` · Nile palace quay | River crossings and court guard reserves |

### III · Age of Legends (levels 25–35)
| Wave | Army / commander | Source | Enemy types (5 + optional 6th) | Formation and arena | Signature tactic |
|---:|---|:---:|---|---|---|
| 25 | Northern Wei Army — **BOSS: Mulan** | NEW | Northern Wei Swordsmen, Border Spearmen, Mounted Bowmen, Field Drummer, Armoured Horse Guard; **6th:** Mounted Scout | `ambush` · windy grassland | Cavalry hides among withdrawing infantry |
| 26 | Sasanian Frontier | NEW | Shield Infantry, Long Spearmen, Composite Bowmen, Zoroastrian Standard Bearer, Cataphracts; **6th:** Sasanian Scout | `cavalry` · Persian border | Horse archers soften targets for armoured riders |
| 27 | Camelot — **BOSS: King Arthur** | #83† | Camelot Men-at-Arms, Round Table Squires, Crossbowmen, Royal Herald, Legendary Knights; **6th:** Grail Standard Bearer | `fort` · round table courtyard | Knights mutually defend an oath banner |
| 28 | Goguryeo Kingdom | #22 | Goguryeo Brawlers, Goguryeo Spearmen, Archers, Goguryeo War Drummers, Armoured Cavalry; **6th:** Levy Archer | `cavalry` · mountain valley | Armoured cavalry advances through a pass |
| 29 | Knights Errant | NEW | Squires, Foot Sergeants, Crossbowmen, Page Healer, Errant Knights; **6th:** Knight Herald | `wedge` · tournament field | Independent champions seek your strongest unit |
| 30 | Round Table Champions — **BOSS: Lancelot** | #83† | Knight Errants, Lance Guard, Crossbow Squires, Herald, Champion Knights; **6th:** Champion Squire | `wedge` · stone causeway | Lancelot isolates a frontline champion |
| 31 | Eastern Roman Empire | #24 | Eastern Roman Brawlers, Skutatoi, Eastern Roman Skirmishers, Eastern Roman War Drummers, Bucellarii; **6th:** Levy Archer | `wall` · Byzantine walls | Skutatoi hold while bucellarii countercharge |
| 32 | Frankish Marches | NEW | Frankish Axemen, Spear Levies, Javelinmen, Royal Chaplain, Mounted Retainers; **6th:** Frankish Bowman | `cavalry` · forest border | Frankish cavalry joins after infantry contact |
| 33 | Carolingian Empire — **BOSS: Charlemagne** | NEW | Frankish Infantry, Mail Spearmen, Frankish Archers, Imperial Chaplain, Frankish Heavy Cavalry; **6th:** Imperial Herald | `reserve` · imperial court | Imperial banners sustain two reinforcing blocks |
| 34 | Viking Great Heathen Army | #28 | Viking Brawlers, Norse Axemen, Viking Skirmishers, Viking War Drummers, Shield Warriors; **6th:** Shieldmaiden | `horde` · raided village | Berserkers grow stronger as lines collapse |
| 35 | Viking Kingsguard — **BOSS: Ragnar Lothbrok** | NEW | Norse Axemen, Shieldwall Warriors, Axe Throwers, War Drummers, Berserkers; **6th:** Norse Skald | `flank` · longship landing | Axemen land on alternating flanks |

### IV · Medieval Warfare (levels 36–46)
| Wave | Army / commander | Source | Enemy types (5 + optional 6th) | Formation and arena | Signature tactic |
|---:|---|:---:|---|---|---|
| 36 | Norman Advance Guard | NEW | Norman Infantry, Kite-Shield Spearmen, Crossbowmen, Horn Blower, Norman Knights; **6th:** Norman Bowman | `cavalry` · English pasture | Norman horses attack the open wing |
| 37 | Norman Conquest — **BOSS: William the Conqueror** | NEW | Norman Swordsmen, Norman Spearmen, Norman Archers, Bishop's Banner, Norman Heavy Knights; **6th:** Norman Standard Bearer | `flank` · Hastings ridge | Feigned cavalry withdrawal pulls troops from cover |
| 38 | Holy Roman Empire | #32† | Imperial Footmen, Mail Spearmen, German Crossbowmen, Imperial Drummer, Imperial Knights; **6th:** Imperial Footman | `wall` · stone bridge | Imperial guards defend a narrow crossing |
| 39 | Knights Templar | #34 | Knights Templar Brawlers, Sergeants, Knights Templar Skirmishers, Knights Templar War Drummers, Templar Knights; **6th:** Levy Archer | `wedge` · crusader redoubt | Templar cavalry launch a disciplined push |
| 40 | Crusader Army — **BOSS: Richard the Lionheart** | NEW | Crusader Footmen, Sergeant Spearmen, Crossbowmen, Crusader Chaplain, Crusader Knights; **6th:** Crusader Crossbowman | `wedge` · desert fortress | Heavy cavalry charges through a marked lane |
| 41 | Ayyubid Sultanate | #33 | Ayyubid Brawlers, Ayyubid Spearmen, Mounted Archers, Ayyubid War Drummers, Heavy Cavalry; **6th:** Levy Spearman | `skirmish` · desert dunes | Mounted archers keep moving beyond spear range |
| 42 | Sherwood Outlaws — **BOSS: Robin Hood** | NEW | Outlaw Brawlers, Staff Fighters, Sherwood Longbowmen, Forest Trapper, Outlaw Champion; **6th:** Merry Men Scout | `forest` · Sherwood grove | Longbowmen attack from disguised tree lines |
| 43 | Mongol Vanguard | NEW | Steppe Spearmen, Horse Archers, Light Lancers, War Standard Bearer, Kheshig Riders; **6th:** Mongol Scout | `skirmish` · Eurasian steppe | Horse archers orbit beyond reach |
| 44 | Mongol Empire — **BOSS: Genghis Khan** | #40 | Mongol Brawlers, Mongol Spearmen, Horse Archers, Mongol War Drummers, Kheshig; **6th:** Mongol Scout | `flank` · open steppe | Horse archers and cavalry execute a mobile encirclement |
| 45 | English Medieval Army — **BOSS: Henry V** | #45 | English Medieval Brawlers, English Medieval Spearmen, English Longbowmen, English Medieval War Drummers, Men-at-Arms; **6th:** English Shieldman | `fort` · Agincourt field | Stakes and longbow volleys defend a muddy lane |
| 46 | Hussite Army | #44 | Hussite Brawlers, Flail Infantry, Hussite Skirmishers, Hussite War Drummers, War Wagons; **6th:** Levy Archer | `fort` · wagon-fort | War wagons become destructible cover |

### V · Exploration and Gunpowder (levels 47–57)
| Wave | Army / commander | Source | Enemy types (5 + optional 6th) | Formation and arena | Signature tactic |
|---:|---|:---:|---|---|---|
| 47 | Inca Empire | #49 | Inca Brawlers, Mace Warriors, Slingers, Inca War Drummers, Inca Champions; **6th:** Levy Spearman | `ambush` · Andean terraces | High ground lengthens slinger range |
| 48 | Tudor England — **BOSS: Henry VIII** | NEW | Billmen, Tudor Pikemen, Longbowmen, Armoury Sergeant, Demi-Lancers; **6th:** Tudor Bombardier | `siege` · royal arsenal | Powder wagons feed slow devastating cannons |
| 49 | Aztec Empire | #53 | Eagle Warriors, Aztec Spearmen, Aztec Skirmishers, Aztec War Drummers, Jaguar Warriors; **6th:** Aztec Slingers | `horde` · temple causeway | Jaguar warriors pressure weakened targets |
| 50 | Spanish Conquistadors — **BOSS: Hernán Cortés** | NEW | Sword-and-Buckler Men, Spanish Pikemen, Arquebusiers, Field Chaplain, Mounted Conquistadors; **6th:** Tlaxcalan Allied Spearmen | `wedge` · stone causeway | Conquistador pike-and-shot supported by allied warriors |
| 51 | Ottoman Empire | #50 | Ottoman Brawlers, Ottoman Spearmen, Janissaries, Ottoman War Drummers, Siege Artillery; **6th:** Levy Spearman | `siege` · fortress approach | Janissary volleys protect heavy guns |
| 52 | Elizabethan Fleet — **BOSS: Elizabeth I** | NEW | Royal Marines, Billmen, English Longbowmen, Signal Officers, Ship Gunners; **6th:** Sea Dog Musketeers | `beach` · English coast | Ship-borne fire and royal militia contest the landing |
| 53 | Oda Clan | #55 | Oda Brawlers, Oda Spearmen, Matchlock Ashigaru, Oda War Drummers, Samurai; **6th:** Levy Archer | `screen` · Japanese castle plain | Matchlock volley fires behind spear wall |
| 54 | Joseon Korea | #59 | Joseon Korea Brawlers, Naval Marines, Archers, Joseon Korea War Drummers, Joseon Korea Champions; **6th:** Joseon Cannon Crew | `beach` · rocky shore | Archers and coastal cannon protect landing points |
| 55 | Tokugawa Clan — **BOSS: Tokugawa Ieyasu** | #60 | Tokugawa Brawlers, Tokugawa Spearmen, Matchlock Infantry, Tokugawa War Drummers, Samurai; **6th:** Tokugawa Banner Guard | `reserve` · Sekigahara field | Reserve samurai enter when ashigaru standards fall |
| 56 | Caribbean Privateers | NEW | Deckhands, Pike Boarders, Musketeers, Shanty Drummer, Cutlass Captains; **6th:** Privateer Gunner | `beach` · island harbour | Smokescreens hide boarding cutlass units |
| 57 | Blackbeard's Fleet — **BOSS: Blackbeard** | NEW | Buccaneers, Pike Boarders, Flintlock Pistoleers, Boatswain, Elite Corsairs; **6th:** Cannon Gunner | `ship` · pirate flagship | Smoke clouds precede a mass boarding attack |

### VI · Revolution and Empire (levels 58–68)
| Wave | Army / commander | Source | Enemy types (5 + optional 6th) | Formation and arena | Signature tactic |
|---:|---|:---:|---|---|---|
| 58 | Prussian Army | #67† | Prussian Fusiliers, Line Infantry, Grenadiers, Military Drummers, Veteran Grenadiers; **6th:** Prussian Officer | `wall` · Prussian parade ground | Line infantry fire in timed ranks |
| 59 | Continental Army — **BOSS: George Washington** | NEW | Continental Militia, Continental Regulars, Riflemen, Drum Major, Light Dragoons; **6th:** Continental Artillerist | `reserve` · winter encampment | Militia retreat then rally behind regulars |
| 60 | French Grande Armée — **BOSS: Napoleon Bonaparte** | #70† | Cuirassiers, Voltigeurs, Imperial Guard, Artillery Drummers, Grand Battery; **6th:** Imperial Guard Grenadier | `siege` · Napoleonic battlefield | Artillery prepares a push by the Imperial Guard |
| 61 | Russian Empire | #68 | Russian Brawlers, Russian Spearmen, Grenadiers, Russian War Drummers, Cossacks; **6th:** Levy Archer | `flank` · snowbound plain | Cossacks harass while grenadiers advance |
| 62 | French Naval Escort | NEW | French Marines, Pike Marines, Deck Musketeers, Naval Signalman, Boarding Grenadiers; **6th:** Marine Sharpshooter | `ship` · Atlantic shipping lane | Frigate guns protect a boarding team |
| 63 | Royal Navy — **BOSS: Horatio Nelson** | NEW | Royal Marines, Boarding Pikemen, Ship Riflemen, Signal Midshipman, Royal Navy Gun Crew; **6th:** Royal Marine Gunner | `ship` · fleet battle | Crossfire broadsides sweep two sea lanes |
| 64 | British Army | #72† | British Redcoats, Highland Infantry, Riflemen, Military Drummers, Light Dragoons; **6th:** British Light Cavalry | `wall` · continental ridge | Redcoats punish frontal approaches |
| 65 | Anglo-Allied Army — **BOSS: Duke of Wellington** | NEW | British Redcoats, Highland Pikemen, Riflemen, Artillery Officers, British Dragoons; **6th:** Highland Infantry | `fort` · reverse-slope hill | Hidden riflemen fire after crest is crossed |
| 66 | Zulu Kingdom | #71 | Young Regiments, Impi Warriors, Zulu Skirmishers, Zulu War Drummers, Zulu Champions; **6th:** Zulu Scout | `horde` · African grassland | Fast impi wings envelop a stationary centre |
| 67 | Union Army | NEW | Union Infantry, Union Bayonet Line, Union Sharpshooters, Field Surgeons, Union Artillery; **6th:** Union Cavalry | `trench` · American farmland | Rifle volleys and fixed artillery protect trenches |
| 68 | Union High Command — **BOSS: Abraham Lincoln** | NEW | Union Infantry, Union Guards, Sharpshooters, Field Medics, Union Cavalry; **6th:** Telegraph Operator | `reserve` · railway supply depot | Reinforcements arrive unless railway signals fall |

### VII · The World Wars (levels 69–79)
| Wave | Army / commander | Source | Enemy types (5 + optional 6th) | Formation and arena | Signature tactic |
|---:|---|:---:|---|---|---|
| 69 | Western Front Trenches | NEW | Trench Infantry, Bayonet Assault Troops, Machine-Gun Teams, Field Medics, Mortar Crew; **6th:** Trench Runner | `trench` · No Man's Land | Artillery forces movement between cover pockets |
| 70 | Imperial Flying Corps — **BOSS: The Red Baron** | NEW | German Field Guards, Trench Riflemen, Airfield Machine Gunners, Ground Signalmen, Fighter Pilots; **6th:** Anti-Aircraft Crew | `air` · airfield | Biplane strafing runs alternate with ground squadron waves |
| 71 | Interwar Armoured Corps | NEW | Armoured Infantry, Anti-Tank Riflemen, Mobile Machine Gunners, Radio Crew, Early Light Tanks; **6th:** Scout Car | `mechanized` · motor pool | Light tanks breach barricades |
| 72 | Nazi German Army — **BOSS: Adolf Hitler** | NEW | Regular Infantry, Panzergrenadiers, Machine-Gun Teams, Radio Operators, Medium Tanks; **6th:** Armoured Halftrack | `mechanized` · command bunker | Armour advances according to bunker radio orders |
| 73 | British Expeditionary Force | NEW | Rifle Sections, Bayonet Infantry, Bren Gun Teams, Field Medics, Anti-Tank Crews; **6th:** Universal Carrier | `trench` · continental hedgerow | Anti-tank infantry hold behind dug-in riflemen |
| 74 | RAF Air Defence | NEW | Home Guard, Airfield Defenders, Anti-Aircraft Guns, Radar Operators, Fighter Squadrons; **6th:** RAF Ground Crew | `air` · airfield radar station | Radar-guided aircraft force movement into shelter |
| 75 | British Wartime Command — **BOSS: Winston Churchill** | NEW | Home Guard, Royal Marines, Bren Gun Teams, Radar Technicians, RAF Fighter Squadron; **6th:** Royal Engineers | `fort` · coastal command centre | Radar stations summon fighter interceptors |
| 76 | Eastern Front Assault | NEW | Rifle Squads, Sappers, Snipers, Field Medics, Medium Tanks; **6th:** Rocket Artillery | `mechanized` · ruined city | Tanks move through rubble while snipers cover streets |
| 77 | Soviet Red Army — **BOSS: Joseph Stalin** | NEW | Red Army Infantry, Anti-Tank Riflemen, Machine-Gun Teams, Signals Officers, T-34 Tanks; **6th:** Katyusha Rocket Team | `reserve` · Eastern Front command post | Layered armoured reserves deploy after timed signals |
| 78 | Allied Landing Forces | NEW | Landing Infantry, Combat Engineers, Machine-Gun Teams, Combat Medics, Sherman Tanks; **6th:** Armoured Engineer | `beach` · Normandy beach | Landing craft unload infantry behind naval bombardment |
| 79 | Allied Supreme Headquarters — **BOSS: Dwight D. Eisenhower** | NEW | Allied Riflemen, Combat Engineers, Tank Destroyers, Signal Officers, Sherman Tanks; **6th:** Artillery Forward Observer | `mechanized` · Allied forward HQ | Combined-arms reserves converge on designated targets |

### VIII · Cold War and Modern (levels 80–90)
| Wave | Army / commander | Source | Enemy types (5 + optional 6th) | Formation and arena | Signature tactic |
|---:|---|:---:|---|---|---|
| 80 | Chinese Revolutionary Army — **BOSS: Mao Zedong** | NEW | Revolutionary Infantry, Light Machine Gunners, Rifle Scouts, Field Organisers, Mobile Artillery; **6th:** Political Commissar | `guerrilla` · Chinese countryside | Mobile columns hide behind ridges and disrupt supplies |
| 81 | Korean Border Forces | NEW | Border Infantry, Mountain Rifles, Mortar Teams, Field Medics, Light Artillery; **6th:** Supply Truck | `trench` · Korean mountains | High-ground artillery supports dug-in riflemen |
| 82 | North Korean Armoured Corps | NEW | Korean Infantry, Anti-Tank Teams, Machine-Gun Teams, Radio Operators, T-34 Tanks; **6th:** Heavy Mortar | `mechanized` · valley road | Armoured columns force anti-tank positioning |
| 83 | Korean People's Army — **BOSS: Kim Il-sung** | NEW | Korean Riflemen, Assault Infantry, Heavy Machine Gunners, Forward Observers, Armoured Tanks; **6th:** Recon Squad | `mechanized` · Korean War battlefront | Tanks advance under coordinated artillery signals |
| 84 | Cuban Revolutionary Front | NEW | Guerrilla Infantry, Rifle Militia, Light Machine Gunners, Field Medics, Mobile Rifle Teams; **6th:** Rebel Scout | `guerrilla` · mountain foothills | Rebels use concealed paths to relocate their firing line |
| 85 | Cuban Revolutionary Army — **BOSS: Fidel Castro** | NEW | Guerrilla Fighters, Rifle Militia, Marksmen, Radio Organisers, Mobile Assault Teams; **6th:** Ambush Rifleman | `guerrilla` · Sierra Maestra | Ambushers emerge after supply truck feints |
| 86 | Viet Minh Forces | NEW | Rifle Infantry, Sapper Teams, Rifle Scouts, Field Medics, Mortar Squads; **6th:** Bicycle Supply Team | `guerrilla` · forest approach | Camouflaged riflemen guard concealed logistics |
| 87 | Vietnamese Jungle Army | NEW | Infantry Squads, Bamboo Trap Teams, Snipers, Signal Scouts, Mortar Teams; **6th:** Tunnel Runner | `guerrilla` · jungle ridge | Tunnel entries allow concealed reinforcement flanks |
| 88 | North Vietnamese Command — **BOSS: Ho Chi Minh** | NEW | Infantry Squads, Sapper Units, Rifle Snipers, Communications Teams, Rocket Teams; **6th:** Tunnel Engineer | `guerrilla` · jungle headquarters | Tunnel network redeploys infantry between lanes |
| 89 | Iraqi Republican Guard | NEW | Infantry Sections, Anti-Tank Teams, Heavy Machine Gunners, Radio Crews, Main Battle Tanks; **6th:** Air Defence Truck | `mechanized` · desert highway | Armoured reserves advance through dust and smoke |
| 90 | Iraqi High Command — **BOSS: Saddam Hussein** | NEW | Republican Guard Infantry, Anti-Tank Teams, Heavy Machine Gunners, Bunker Signalmen, Armoured Tanks; **6th:** Air Defence Missile Crew | `fort` · desert bunker | Defensive artillery follows active command relays |

### IX · The Far Future (levels 91–100)
| Wave | Army / commander | Source | Enemy types (5 + optional 6th) | Formation and arena | Signature tactic |
|---:|---|:---:|---|---|---|
| 91 | Cybernetic Legion | #91 | Cybernetic Legion Shock Troops, Augmented Infantry, Recon Drones, Cybernetic Legion Relay Drone, Cybernetic Legion Battle Tank; **6th:** Security Bot | `mechanized` · neon ruin | Recon drones mark targets for augmented infantry |
| 92 | Autonomous Republic | #92 | Autonomous Shock Troops, Combat Robots, Drones, Autonomous Relay Drone, Autonomous Battle Tank; **6th:** Patrol Bot | `relay` · robot assembly floor | Battle robots repair near an active relay drone |
| 93 | Genetic Supremacy | #93 | Genetic Supremacy Shock Troops, Engineered Super-Soldiers, Genetic Supremacy Riflemen, Genetic Supremacy Relay Drone, Gene Hounds; **6th:** Gun Drone | `horde` · bio-lab perimeter | Gene hounds leap over screens into backline |
| 94 | Martian Dominion | #94 | Martian Dominion Shock Troops, Martian Infantry, Martian Dominion Riflemen, Martian Dominion Relay Drone, Hover Tanks; **6th:** Relay Drone | `mechanized` · red desert | Hover tanks fire while moving over obstacles |
| 95 | Solar Empire — **BOSS: Emperor Sol** | #95 | Solar Shock Troops, Plasma Knights, Sun Priests, Solar Relay Drone, Solar Battle Tank; **6th:** Security Bot | `relay` · solar citadel | Plasma columns rotate around an energy core |
| 96 | Nanite Collective | #96 | Self-Replicating Machines, Nanite Collective Enforcers, Assembler Drones, Nanite Collective Relay Drone, Nanite Collective Battle Tank; **6th:** Gun Drone | `swarm` · nanite foundry | Assembler drones replicate unless interrupted |
| 97 | Interstellar Expedition | #97 | Interstellar Expedition Shock Troops, Space Marines, Orbital Drones, Interstellar Expedition Relay Drone, Interstellar Expedition Battle Tank; **6th:** Security Bot | `siege` · orbital landing pad | Orbital drones designate artillery strikes |
| 98 | Extraterrestrial Hive | #98 | Alien Swarm, Extraterrestrial Hive Enforcers, Extraterrestrial Hive Riflemen, Extraterrestrial Hive Relay Drone, Brood Warriors; **6th:** Patrol Bot | `swarm` · alien hive | Swarm units protect regenerating brood nodes |
| 99 | Chronological Order | #99 | Chronological Shock Troops, Temporal Warriors, Paradox Drones, Chronological Relay Drone, Chronological Battle Tank; **6th:** Security Bot | `ambush` · time fractured arena | Temporal units repeat their last attack pattern |
| 100 | Galactic Machine Empire — **BOSS: Omega** | #100 | Galactic Machine Shock Troops, Autonomous Legions, Galactic Machine Riflemen, Galactic Machine Relay Drone, Titan Robots; **6th:** Relay Drone | `titan` · galactic foundry | Titan robots protect a self-repairing command core |

## Every featured leader: two-phase boss design and answer
**Phase 1** teaches a recognisable strategic doctrine. **Phase 2** stresses that doctrine without negating player control. **Counter** is a concrete answer using formation placement, orders, targeting, cover, scouting or destructible objectives. `★` marks grand bosses needing a third-phase arena escalation. The first 40 entries are exactly the supplied iconic leaders; the last two preserve the current futuristic bosses.
| Level | Boss | Phase 1 | Phase 2 | Counterplay |
|---:|---|---|---|---|
| 3 | **Hector** | Lock Trojan shields across the gate | Chariot countercharge through centre | Flank shieldwall and brace on charge marker |
| 5 | **Achilles** | Myrmidon duel challenges strongest melee unit | Fury dash down telegraphed lane | Redeploy duel target and strike during recovery |
| 7 | **Sun Tzu** | False retreat opens hidden archer volley | Decoy banners lure attacks while flank appears | Keep reserve and destroy real signal banner |
| 10 | **Leonidas** | Shieldwall blocks narrow pass | Spearwall advances after taking repeated hits | Attack an exposed flank rather than shield front |
| 12 ★ | **Xerxes I** | Immortal reserves reinforce frontline | Royal standard revives fallen guards once | Destroy signal standard before second wave |
| 14 | **Alexander the Great** | Phalanx pins enemy front | Companion cavalry charges exposed wing | Disrupt spear wall and brace against riders |
| 15 | **Qin Shi Huang** | Crossbows and spears rotate rows | War drums call simultaneous arrow volleys | Disable drums and leave marked firing strip |
| 18 | **Hannibal Barca** | Centrefold feigned retreat | Elephants breach line while cavalry surrounds | Hold reserve and do not chase retreating centre |
| 20 | **Julius Caesar** | Testudo advance shields legionaries | Pilum volley precedes formation break | Use flanking damage while shields face forwards |
| 24 ★ | **Cleopatra** | Nile guard holds crossings | Royal barge relocates backline support | Control ford and interrupt barge signal |
| 25 | **Mulan** | Captain disguises herself in cavalry line | Decoy patrols split into three squads | Use scouting to reveal command banner |
| 27 | **King Arthur** | Round Table oath protects adjacent knights | Excalibur sweep hits flagged front zone | Isolate knights and remove oath standard |
| 30 | **Lancelot** | Champion challenge singles out best fighter | Three-column lance charge | Withdraw marked target and strike during recovery |
| 33 | **Charlemagne** | Imperial banners grant linked armour | Frankish heavy cavalry reinforces weak flank | Sever linked standard posts |
| 35 ★ | **Ragnar Lothbrok** | Fallen raiders empower surviving berserkers | Longship flank landings alternate | Eliminate skald and keep both wings guarded |
| 37 | **William the Conqueror** | Norman riders stage false withdrawal | Knights return from opposite flank | Stay in formation; do not over-pursue |
| 40 | **Richard the Lionheart** | Heavy knights mark straight charge lane | Follow-up charge targets crowded row | Brace pikes and relocate archers |
| 42 | **Robin Hood** | Longbows concealed in Sherwood trees | Merry Men redirect volleys towards support units | Scout forest spotters and remove cover |
| 44 | **Genghis Khan** | Horse archers circle at maximum range | Kheshig outflank weakest side | Pin cavalry against terrain and keep reach reserves |
| 45 ★ | **Henry V** | Agincourt stakes obstruct cavalry | Concentrated arrow rain attacks static units | Move around palings between volley warnings |
| 48 | **Henry VIII** | Powder wagons feed artillery battery | Royal guard protects final heavy bombard | Destroy powder supply before cannon salvo |
| 50 | **Hernán Cortés** | Pike-and-shot alternate attack ranks | Mounted men and Tlaxcalan allies attack wing | Disrupt firearm reload cycle; protect flanks |
| 52 | **Elizabeth I** | Shore guns mark landing sectors | Royal signal tower orders two-part broadside | Disable signal tower and reposition |
| 55 | **Tokugawa Ieyasu** | Ashigaru matchlock and spear ranks rotate | Samurai reserves enter when standards fall | Exploit reload windows and prepare anti-charge |
| 57 ★ | **Blackbeard** | Smoke cloud conceals gunners | Cutlass boarding boats arrive in waves | Disable ship gun and break out of smoke |
| 59 | **George Washington** | Militia retreat towards Continental regulars | Rally drum reconstitutes volley line | Interrupt drummer and refuse to overextend |
| 60 | **Napoleon Bonaparte** | Artillery salvos target marked tiles | Imperial Guard advances under rolling fire | Disable observer and move between impacts |
| 63 | **Horatio Nelson** | Broadside strips cross the deck | Elite boarding party enters cannon cover | Use deck cover and destroy signal mast |
| 65 | **Duke of Wellington** | Riflemen concealed on reverse slope | Redcoats fire as players crest hill | Scout crest and maneuver to hill flank |
| 68 ★ | **Abraham Lincoln** | Union telegraph calls reinforcements | Rail supply restores an exhausted line | Disable relays and rail wagons; HQ objective not fistfight |
| 70 | **The Red Baron** | Biplane strafes telegraphed air corridor | Faster repeated passes defend airfield | Use anti-air objective and leave dive lanes |
| 72 | **Adolf Hitler** | Bunker radio directs mechanised formations | Final reserve moves when relay activates | Cut radio network and breach bunker; no superhuman duel |
| 75 | **Winston Churchill** | Radar stations coordinate defensive fighters | Coastal garrison rallies around command post | Disable radar and exploit fighter cooldown |
| 77 | **Joseph Stalin** | Layered tanks and infantry counterattack | Rocket artillery opens defensive barrage | Eliminate spotters and split armour from support |
| 79 ★ | **Dwight D. Eisenhower** | Combined artillery and armour mark priority target | Landing forces reinforce forward HQ | Disable forward observers and isolate vehicles |
| 80 | **Mao Zedong** | Mobile columns redeploy behind hills | Interdiction slows friendly reinforcements | Secure routes and remove relay squads |
| 83 | **Kim Il-sung** | Tanks advance through narrow road | Artillery coordinates with tank spearhead | Block tank lane and remove forward spotters |
| 85 | **Fidel Castro** | Concealed mountain rifle cells ambush | Guerrillas feint retreat then switch flanks | Reveal cover and guard valley sides |
| 88 | **Ho Chi Minh** | Tunnel exits spawn relocated squads | Mortar barrage screens second tunnel push | Block tunnels and target communications post |
| 90 ★ | **Saddam Hussein** | Republican Guard tanks protect bunker | Artillery shifts towards active command stations | Disable HQ relays and anti-air emplacements |
| 95 | **Emperor Sol** | Plasma lanes connect solar pylons | Overheated core sends rotating pulse ring | Break pylons to expose safe attack window |
| 100 ★ | **Omega** | Self-repair nodes shield machine core | Titan robots emerge on core transformation | Destroy repair relays and attack downtime window |

## How a typical level plays — fully specified examples
### Wave 10: Leonidas and the Spartan pass
**Roster:** Spartan Brawlers / Hoplites / Helot Skirmishers / War Drummers / Spartan Champions / sixth Spartan Shield Captain. **Arena:** narrow, blocked front columns, visible side approach. **Opening (0–15 s):** light skirmishers shoot across the pass while the shieldwall holds. **Main (15–35 s):** hoplites form contiguous spear protection and drummers increase poise; one champion moves to any breached cell. **Boss:** Leonidas moves with the front instead of standing at the back. Every third blocked melee hit advances the shieldwall one row; spear lunge highlights 3 cells before striking. **Counter:** ranged attacks from the side, support disruption, refusing to send the whole army into a choke point. **Reward idea:** Spartan defensive-formation blueprint plus standard era booster.

### Wave 18: Hannibal and the Carthaginian trap
**Roster:** source Carthaginian five types plus veteran reinforcement. **Arena:** wide Italian valley with two flank entry lanes. **Opening:** the Carthaginian centre seems unusually weak, encouraging pursuit. **Main:** Numidian cavalry circles each flank. **Boss phase 1:** Hannibal signals the weak centre to move backward. **Boss phase 2:** elephants strike whichever player wing has fewer reach defenders, while cavalry arrives from the opposite side. **Counter:** prevent your army splitting itself through pursuit; keep pikes on flank guard; intercept the war-drum signal. **Reward idea:** a tactical formation, not a free elephant unit at this stage.

### Wave 72: Bunker command and mechanised columns
**Roster:** rifle infantry / panzergrenadiers / machine-gun teams / radio operators / medium tanks / halftrack reinforcement. **Arena:** destroyed urban perimeter, bunker at rear, two marked vehicle corridors. **Opening:** infantry and machine guns cover radio staff. **Main:** tanks follow visible road arrows; radio link directs target priority. **Boss:** the command post is the objective; it calls reserves and can alter their orders. There is no fantasy personal duel. **Counter:** suppress communications, isolate tanks from escorts and breach the bunker. **Reward idea:** generic armoured-warfare module or resource, without personalised extremist iconography.

### Wave 100: Omega, the machine empire
**Roster:** original five Galactic Machine Empire units plus relay drone. **Arena:** foundry with two regenerating repair conduits. **Phase 1:** autonomous legions defend the core. **Phase 2:** the core changes shape and summons titan robots; one conduit becomes vulnerable at a time. **Phase 3:** both conduits enter cooldown, opening a timed final attack window. **Counter:** stagger damage and coordinate the king with recruits while preserving enough fielded units for the final phase. **Reward:** final campaign completion plus unlocks for future Endless modifiers.

## Difficulty curve and player agency
Use power **budgets** rather than just HP multipliers: enemy damage, mobility, support uptime, number of active lanes and special-event intensity. A reasonable initial deployment target is 8–14 total enemy bodies over a first-age battle, 12–22 in classical battles, 16–28 in medieval/gunpowder, and 18–34 in modern/future battles; numbers are test targets, **not** a derived balance model. Reserve performance headroom for the largest booter-pack armies.

To make bosses fair in a predominantly automated battle, expose at least **three simple player orders**: **Hold/Brace**, **Focus Target** and **Rally/Regroup**, possibly via the existing playable King. Enemy bosses telegraph changes in formation in a distinct colour/pattern and leave ≥1 response window. Even without new orders, the level preview and troop placement must provide an actionable counter to the boss's mechanic. No unavoidable offboard damage. Ensure AI checks against empty or blocked lanes before selecting a charge.

Each age should teach mechanics before testing them: bronze infantry → shieldwall → phalanx → chariot/horse flank → disguised/forest ambush → naval/offboard strike → artillery → tanks/aircraft → drones/repair. Do not surprise the player with several new counters in the same first encounter.

## Village, boosters and longer-term progression
Keep the supplied **77 recruit cards**, **10 Monster booster cards**, King customisation, card rarity frames, and village structures as the player-side backbone. The new plan concerns *enemy campaigns*; avoid rewriting recruitment, pack weights or persistent economy without first measuring their current implementation. Introduce stage-to-village hooks as optional incremental improvements:
- **Food and upkeep:** Granary/Farm limit sustained army size rather than single-wave card possession. A food deficit causes a proportionate morale/recovery penalty, not instant loss of the army.
- **Housing and camp capacity:** Muster Yard, homes and camp slots set effective deployment strength. An oversized army can still fight, but receives fatigue and supply inefficiency between levels.
- **Stables, forge and workshop:** Advance anti-cavalry/anti-armour readiness and change what the next booster offers; they should not make one faction the only viable answer to a boss.
- **Logistics and infirmary:** Wagon/waystation support carries reserves; infirmary recovers wounded units. Losses should consume resources visibly and scale with difficulty.
- **Rewards:** Ordinary levels grant era-matched resources and booster choices. Named bosses grant a one-time tactical banner/formation pattern plus a standard high-value pack. Grand bosses grant a persistent progression unlock; repeat clears yield capped resources/cosmetic fragments, not mandatory best-in-slot upgrades.
- **Side modes:** The original unused prehistoric, dinosaur, mythological and regional historical armies populate optional **Rift Challenges** and **Endless**. All original sprites remain usable after migration.

## Art and implementation checklist
1. **Data migration.** Create immutable `campaign_stage_id` distinct from original `legacy_army_id`. `legacy_source_wave` is an asset pointer, not the new historical chronology; new factions receive stable slugs. Use a stage record containing army, five native unit IDs, optional sixth reinforcement ID, formation, terrain, boss ID, boss script and reward table.
2. **Preserve art.** The existing source identifies `assets/gen/deck/<id>_cmd.png`, `tools/gen_deck_art.py`, `tools/gen_leaders.py`, 8-frame unit strips and four era basic sets. Use these as generators, not overwrite originals. Rework only labels/art explicitly marked with `†` and reserve a separate `art_ready` flag in implementation.
3. **Art economy.** Building 49 completely new art families times five archetypes would entail up to **245** units, so use shared role skeletons, faction palettes and equipment overlays. Start with 10–15 new modern silhouettes (rifleman, MG, medic, radio, tank, artillery, aircraft, naval gun, support truck, commander) plus faction variants. Create unique leader portraits and attack cues where existing commander art is unavailable.
4. **Reusable boss ability modules.** Implement `ChargeLane`, `VolleyCone`, `SpawnReserve`, `FlankSpawn`, `RepairLink`, `SignalObjective`, `OffboardStrike`, `AmbushReveal`, `FormationSwap`, `TerrainControl`, `CommanderMorale`. The table above combines these modules, allowing distinct encounters without forty bespoke combat engines.
5. **State machine.** Use `INTRO → PHASE_1 → TELEGRAPH → PHASE_2 → VICTORY` for most bosses; add `PHASE_3` for grand bosses. Leaders that were rulers or political figures may be noncombat HQ objectives. Place the playable King and allied commanders under the same interrupt/telegraph safety rules as AI.
6. **Build order.** Prototype wave 3 (Hector, chariot/gate), wave 10 (Leonidas, shieldwall), wave 18 (Hannibal, flank), wave 57 (Blackbeard, naval telegraph), wave 72 (WWII combined arms), wave 100 (Omega, relays). Then fill waves chronologically via data and sprite generation.
7. **Automated tests.** Assert: exactly 100 unique level IDs; 40 requested iconic leader names each appear once; wave numbers divisible by five carry bosses; 5+1 enemy types on every stage; every boss has phases and counterplay; no missing original asset IDs; new art flagged; Endless still reads the original content registry; stage rewards and food consumption cannot produce negative balances.
8. **Performance.** Batch pixel-art animation; cap active missiles/explosions; spawn squads over time; ensure offboard attacks do not simulate hundreds of invisible units. Prioritise frame-time profiling with modern automatic fire and robot swarms, rather than premature global engine rewrites.

## Historical and ratings caveats
The proposed campaign is **historically inspired, not a documentary reconstruction**. Achilles, Hector, Arthur, Lancelot, Robin Hood, Ragnar and Mulan are drawn from epic, folklore or uncertain legendary traditions and should display a `Legendary` label. Sun Tzu is best handled as a strategist; Qin Shi Huang's terracotta figures were funerary sculptures, not literally a combat unit. Naval rulers, presidents and dictators should command formations or HQs rather than engage in implausible hand-to-hand battles.

Treat highly contentious political leaders, including figures associated with genocidal or repressive regimes, without glorification. Their inclusion as adversarial historical command posts does not require propaganda symbology, recruitment as heroic characters or celebratory collectible portraits. Age ratings, country-specific restrictions and store policies need separate review before release; no rating can be guaranteed from this design alone.

## Production phases
**P1** (vertical slice): first 12 levels + 5 leaders + progression preview + working formation counterplay. **P2**: waves 13–46 and cavalry, legend and medieval modules. **P3**: waves 47–68 and coastal/naval, gunpowder, artillery and logistical bosses. **P4**: waves 69–90 and shared modern combat art kit. **P5**: preserve the existing waves 91–100, balance Emperor Sol/Omega and expand Rift/Endless. The attached JSON and CSV are intended as source-of-truth content specifications for implementation, not executable game modifications.

---
**Input basis:** user-supplied `Pasted markdown.md`, especially its 100-wave inventory, 5-unit army rosters, existing fifth-wave commander rule, era basics and player/village asset inventories.