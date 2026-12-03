class_name Tactics
extends RefCounted
## How every soldier fights on the deckbuilder's battlefield, on two separate axes. Both armies use the same rules.
##
## MOVEMENT PATTERN: where the company goes (a company is one card's troops; all of them share it)
##   charge    The default, and nearly everyone's. The company marches straight at the nearest enemy from the first
##             second and its soldiers break ranks for any foe within 220 px. Never waits, never falls back.
##   flank     Fast troops on the outer columns: ride out past the end of the lines, round behind the enemy's rear
##             rank, then charge in from behind (rear hits hurt more). They ignore fights on the way round.
##   skirmish  Shooters: advance until the nearest enemy is in range, then stop and shoot; when it moves, they follow.
##   escort    Healers, drummers and quartermasters: stay just behind the nearest charging company and fight only what
##             reaches it.
##   guard     Defends on purpose. Holds its post and fights only enemies that come within its guard radius, then
##             returns to the post. Braced on its post, it takes less damage. Shield walls, pike blocks, spear walls,
##             artillery, machine guns, anti-tank and air-defence teams, engineers and trap-setters guard.
##             When the battle drags on (the hunt), guards leave their posts too.
##
## ATTACK PATTERN: whom a soldier picks and how its blow lands
##   strike    Melee: the nearest enemy, one target.
##   cleave    Melee: the nearest enemy, and the blow also catches up to two more beside it (half damage).
##   lance     Melee, mounted or charging: the first blow after a run hits much harder.
##   volley    Ranged: fire spread over the enemies in range.
##   snipe     Ranged, long reach: picks the most hurt enemy, or a shooter or healer, over the nearest.
##   barrage   Ranged area fire (siege, guns, tanks, splash): aims at the thickest knot of enemies.
##   mend      Heals the most hurt ally in reach instead of fighting.

enum { MV_CHARGE, MV_FLANK, MV_SKIRMISH, MV_ESCORT, MV_GUARD }
enum { A_STRIKE, A_CLEAVE, A_LANCE, A_VOLLEY, A_SNIPE, A_BARRAGE, A_MEND }

const MOVES := ["charge", "flank", "skirmish", "escort", "guard"]
const ATTACKS := ["strike", "cleave", "lance", "volley", "snipe", "barrage", "mend"]

const MOVE_NAMES := {"charge": "Charge", "flank": "Flank", "skirmish": "Skirmish", "escort": "Escort", "guard": "Guard"}
const MOVE_DESC := {
	"charge": "Charges the nearest enemy at once and never falls back.",
	"flank": "Rides round the end of the line and hits the enemy from behind.",
	"skirmish": "Advances until the enemy is in range, then shoots.",
	"escort": "Follows behind the nearest charging company.",
	"guard": "Holds its post on purpose: fights only what comes close, and takes less damage there.",
}
const ATTACK_NAMES := {"strike": "Strike", "cleave": "Cleave", "lance": "Lance", "volley": "Volley", "snipe": "Snipe",
	"barrage": "Barrage", "mend": "Mend"}
const ATTACK_DESC := {
	"strike": "Hits the nearest enemy.",
	"cleave": "Each blow also catches up to two enemies beside the target.",
	"lance": "The first blow after a run hits much harder.",
	"volley": "Spreads its fire over the enemies in range.",
	"snipe": "Picks off the wounded, shooters and healers first.",
	"barrage": "Area fire at the thickest knot of enemies.",
	"mend": "Heals the most hurt ally nearby.",
}

## How far (sim px) a soldier looks for a fight, by movement pattern.
const CHARGE_R := 220.0     # chargers march at once and break ranks for anything this close (the company stays together)
const SKIRMISH_PAD := 60.0   # a shooter engages from its reach plus this
const ESCORT_R := 90.0
const GUARD_PAD := 70.0      # a guard's radius around its post: its reach plus this
const GUARD_DR := 0.25       # damage cut for a guard standing on its post
const GUARD_POST := 40.0     # how close to the post counts as "on it"
const FLANK_RIDE_R := 30.0   # while riding round, only fight what blocks the way
const CLEAVE_R := 16.0
const CLEAVE_K := 0.5
const LANCE_K := 1.6
const LANCE_RUN := 1.2       # seconds of running that prime a lance

## Enemy roster roles (design/campaign/level_roster_13_100.csv) that hold their ground on purpose.
const GUARD_ROLES := ["Shield infantry", "Artillery", "Machine-gun team", "Air defence", "Anti-tank team", "Engineer",
	"Trap specialist"]
## Unit archetypes (data/deck/run.json "arch") that hold their ground on purpose.
const GUARD_ARCH := ["shield", "pike", "wagon", "siege", "cannon"]
## Bodies that make a soldier lance rather than strike, or cleave through a crowd.
const LANCE_BODY := ["mounted", "chariot", "camel", "cat", "raptor"]
const CLEAVE_BODY := ["bear", "dragon", "golem", "mammoth", "elephant", "trex", "titan"]


static func move_id(name: String) -> int:
	return maxi(0, MOVES.find(name.trim_suffix("_l").trim_suffix("_r")))


static func attack_id(name: String) -> int:
	return maxi(0, ATTACKS.find(name))


## The raw data behind a card (a recruit, an enemy faction unit, an era basic), for explicit "move"/"attack" fields.
static func _unit_data(db: DataDB, c: Dictionary) -> Dictionary:
	match str(c["src"]):
		"recruit":
			return db.deck_rec["units"].get(c["id"], {})
		"basic":
			return db.deck_run["basics"][c["id"]][int(c["u"])]
		"faction":
			return db.deck_f[c["id"]]["units"][int(c["u"])]
	return {}


## The campaign roster role a card stands for (a skinned enemy card), or "".
static func roster_role(db: DataDB, c: Dictionary) -> String:
	if not c.has("skin"):
		return ""
	var R: Array = (db.campaign.get("roles", {}) as Dictionary).get(str(int(c["skin"])), [])
	var u := 5 if str(c["src"]) == "basic" else int(c.get("u", 0))
	return str(R[u]) if u < R.size() else ""


## Does this card hold its ground on purpose?
static func guards(db: DataDB, c: Dictionary) -> bool:
	var U := _unit_data(db, c)
	if U.has("move"):
		return str(U["move"]) == "guard"
	if GUARD_ROLES.has(roster_role(db, c)):
		return true
	if U.has("arch") and GUARD_ARCH.has(str(U["arch"])):
		return true
	# your own recruits charge unless their data says "move": "guard" (golems excepted: they hold the line)
	return str(c["src"]) == "recruit" and str(U.get("body", "")) == "golem"


## The card's movement pattern: "charge", "flank", "skirmish", "escort" or "guard". Flank is the card's nature; whether
## it actually rides round depends on where it stands (see DeckField.plan_of: only on the outer columns).
static func move_of(db: DataDB, c: Dictionary) -> String:
	var U := _unit_data(db, c)
	if U.has("move"):
		return str(U["move"])
	if guards(db, c):
		return "guard"
	if (db.deck_run["battle"]["flankers"] as Array).has(DeckCards.body(db, c)):
		return "flank"
	if DeckCards.cat(db, c) in ["support", "economy"]:
		return "escort"
	if int(DeckCards.stats(db, c)["rng"]) >= 3:
		return "skirmish"
	return "charge"


## The attack pattern of a soldier, from its card and its battle numbers (DeckCards.sim_squad).
static func attack_of(db: DataDB, c: Dictionary, fx: Dictionary, ranged: bool, aoe: float, heals: bool) -> String:
	var U := _unit_data(db, c)
	if U.has("attack"):
		return str(U["attack"])
	var bd := DeckCards.body(db, c)
	if heals:
		return "mend"
	if ranged:
		if aoe > 0.0:
			return "barrage"
		if fx.has("pierce") or int(DeckCards.stats(db, c)["rng"]) >= 5:
			return "snipe"
		return "volley"
	if fx.has("charge") or LANCE_BODY.has(bd):
		return "lance"
	if fx.has("cleave") or fx.has("sweep") or CLEAVE_BODY.has(bd) or (db.deck_run["battle"]["big"] as Array).has(bd):
		return "cleave"
	return "strike"


## "Charge · Cleave": the two patterns, for card text.
static func label(db: DataDB, c: Dictionary) -> String:
	var s := DeckCards.sim_squad(db, c)
	return "%s · %s" % [MOVE_NAMES[move_of(db, c)], ATTACK_NAMES[str(s.get("attack", "strike"))]]
