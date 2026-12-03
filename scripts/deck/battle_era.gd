class_name BattleEra
extends RefCounted
## The battlefield's era set (the Town's 13 eras, data/town/town.json) by campaign stage, picked by the army fought
## there (Nagashino is Japan, not Tudor; the Somme is the industrial age; Stalingrad the art-deco forties), and the
## era-styled props it swaps in: the props library has "<kind>@<era>" variants (design/models3d/props/eras.py) of the
## camp (tents in a lineage of three sizes, banners, racks, stores, wagons, wrecks), the fortification set (fortwall,
## tower), fires and lamps, and obstacles (stakes, siege wrecks).

const ERAS := ["campfire", "troy", "qin", "rome", "egypt", "camelot", "tudor", "japan", "napoleon", "industrial",
	"artdeco", "coldwar", "future"]

## [first art id, era]: each range runs to the next entry's first art id (an army's art id is its first-timeline
## stage, CampaignAges; the Age of Myth is Camelot's, the Void Marines the future's)
const RANGES := [[1, "campfire"], [3, "troy"], [6, "egypt"], [7, "qin"], [8, "egypt"], [10, "troy"], [11, "egypt"],
	[13, "troy"], [15, "qin"], [16, "egypt"], [17, "troy"], [18, "rome"], [19, "campfire"], [20, "rome"], [21, "qin"],
	[22, "egypt"], [25, "qin"], [26, "egypt"], [27, "camelot"], [28, "qin"], [29, "camelot"], [31, "rome"],
	[32, "camelot"], [41, "egypt"], [42, "camelot"], [43, "qin"], [45, "camelot"], [47, "egypt"], [48, "tudor"],
	[49, "egypt"], [50, "tudor"], [53, "japan"], [56, "tudor"], [58, "napoleon"], [66, "campfire"], [67, "industrial"],
	[71, "artdeco"], [80, "coldwar"], [91, "future"]]

## Props that stand in for a plain kind in every era (our camp's tent is the soldier's tent of the lineage)
const ALIAS := {"tent_camp": "tent"}


static func of(stage: int) -> String:
	if stage > 100:
		return ERAS[stage % ERAS.size()]  # endless: every era in turn
	var art := CampaignAges.skin_of(stage)
	if art == CampaignAges.VOID_MARINES:
		return "future"
	if art > 100:
		return "camelot"
	var e: String = RANGES[0][1]
	for r in RANGES:
		if art >= int(r[0]):
			e = r[1]
		else:
			break
	return e


## The era's variant of a prop kind ("tent" -> "tent@troy"), or the kind itself when the era has none.
static func kind(base: String, era: String) -> String:
	if era == "":
		return base
	var k: String = str(ALIAS.get(base, base)) + "@" + era
	return k if Props3D.has(k) else base
