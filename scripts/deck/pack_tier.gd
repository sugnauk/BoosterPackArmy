class_name PackTier
extends RefCounted
## The pack ladder: every booster has a tier, named by its rank and coloured by the rarity of the lowest card it is
## built to hold (its rarity floor), on the same ladder as the cards (data/world.json rarity_colors). One table: the
## names, rank words and colours all come from TIERS and the ladder. The wrapper is tinted in the tier's colour
## (PackArt.foil), and the shop label, the pack-opening banner and the hand-out carry it too.
##   0 grey         Conscript Squad        any rarity
##   1 green        Sergeant's Company     Uncommon or better
##   2 blue         Veteran Battalion      Rare or better
##   3 purple       Captain's Regiment     Epic or better
##   4 orange-gold  General's Legion       Legendary or better
##   5 red          Warlord's Grand Army   Mythic or better
## Themed packs keep the tier's rank word and colour with their theme in front ("Attack Squad", "War Council Legion",
## "<Style> Squad"); army and boss packs keep their own names ("<Army> Pack") and take their floor's colour.

const TIERS := [
	{"name": "Conscript Squad", "rank": "Squad"},
	{"name": "Sergeant's Company", "rank": "Company"},
	{"name": "Veteran Battalion", "rank": "Battalion"},
	{"name": "Captain's Regiment", "rank": "Regiment"},
	{"name": "General's Legion", "rank": "Legion"},
	{"name": "Warlord's Grand Army", "rank": "Grand Army"},
]
## The themed packs' word in front of the rank.
const THEME := {"attack": "Attack", "support": "Support", "economy": "Supply", "legend": "War Council", "wild": "Wildcard"}
## The rarity odds of the kinds that set their own (DeckRun.odds_for): Elite and Boss Premium share run.json's premium.
const ODDS := {"mythic": [0, 0, 0, 60, 30, 8, 2], "general": [0, 0, 0, 0, 80, 16, 4], "warlord": [0, 0, 0, 0, 0, 85, 15]}


## The lowest rarity index in an odds table that can come up.
static func odds_floor(odds: Array) -> int:
	for i in odds.size():
		if float(odds[i]) > 0.0:
			return i
	return 0


## A pack's rarity floor (a DeckCards.RAR index): from its odds, raised by its own guarantee (an army pack's first card
## Uncommon+, a boss pack's troops Rare+, a Legend pack's hero Legendary).
static func floor_of(db: DataDB, p: Dictionary) -> int:
	var kind := str(p.get("kind", "free"))
	var PK: Dictionary = db.deck_rec.get("packs", {})
	if bool(p.get("premium", false)) or bool(p.get("lean", false)) or kind in ["premium", "elite"]:
		return odds_floor(db.deck_run["tier_odds"]["premium"])
	if ODDS.has(kind):
		return odds_floor(ODDS[kind])
	match kind:
		"army":
			return DeckCards.rar_i(str(PK.get("army", {}).get("floor", "uncommon")))
		"boss":
			return DeckCards.rar_i(str(PK.get("boss", {}).get("floor", "rare")))
		"legend":
			return DeckCards.rar_i("legendary")
	return odds_floor(db.deck_run["tier_odds"]["wave"])


## A pack's tier (0-5): its floor, capped at the top rank.
static func tier_of(db: DataDB, p: Dictionary) -> int:
	return clampi(floor_of(db, p), 0, TIERS.size() - 1)


## A tier's colour: the rarity ladder's.
static func colour(db: DataDB, t: int) -> Color:
	return db.rarity_color(DeckCards.RAR[clampi(t, 0, TIERS.size() - 1)])


## A booster's name by the ladder: the tier's name, or a theme with the tier's rank word. Army and boss packs: "".
static func pack_name(db: DataDB, p: Dictionary) -> String:
	var kind := str(p.get("kind", "free"))
	if kind in ["army", "boss"]:
		return ""
	var T: Dictionary = TIERS[tier_of(db, p)]
	var style := str(p.get("style", ""))
	if kind in ["age", "style"] and db.deck_rec["styles"].has(style):
		return "%s %s" % [str(db.deck_rec["styles"][style]["name"]), str(T["rank"])]
	if bool(p.get("wild", false)):
		return "%s %s" % [str(THEME["wild"]), str(T["rank"])]
	if THEME.has(kind):
		return "%s %s" % [str(THEME[kind]), str(T["rank"])]
	return str(T["name"])
