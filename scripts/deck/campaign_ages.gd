class_name CampaignAges
extends RefCounted
## The campaign's timeline: ten ages over 100 stages (the Age of Myth is the fourth, stages 32-41), each army's
## permanent art id, and the remap that moves a save from the first timeline (nine ages, no Myth) onto this one.
##
## Stage = the army's place in the campaign (1-100; Endless past it). Art id ("skin" on a card) = the army's look: its
## old stage number for the armies of the first timeline, 101+ for those added since. Cards, binder slots, models and
## card art key on the art id, so cutting or moving a stage never renames them (tools/campaign_stages.py,
## data/deck/campaign.json: waves[stage].skin, skins[art id], endless, stage_remap).

## The last stage of each age (I Ancient Legends .. X The Far Future).
const AGE_END := [11, 22, 31, 41, 51, 61, 71, 81, 90, 100]
const MYTH_AGE := 4
## The art ids of the Age of Myth's ten armies and of the Void Marine Chapter (stage 92).
const MYTH_FIRST := 101
const MYTH_LAST := 110
const VOID_MARINES := 111
## Old stage -> new stage for every army of the first timeline still in the campaign (tools/campaign_stages.py).
## The ten cut armies (old 9, 17, 26, 28, 46, 54, 67, 71, 82, 87) and the replaced Autonomous Republic (old 92) are
## missing: they fight on in Endless and as Town raiders, under their old number as art id.
const STAGE_REMAP := {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 8, 10: 9, 11: 10, 12: 11, 13: 12, 14: 13, 15: 14,
	16: 15, 18: 16, 19: 17, 20: 18, 21: 19, 22: 20, 23: 21, 24: 22, 25: 23, 27: 24, 29: 25, 30: 26, 31: 27, 32: 28,
	33: 29, 34: 30, 35: 31, 36: 42, 37: 43, 38: 44, 39: 45, 40: 46, 41: 47, 42: 48, 43: 49, 44: 50, 45: 51, 47: 52,
	48: 53, 49: 54, 50: 55, 51: 56, 52: 57, 53: 58, 55: 59, 56: 60, 57: 61, 58: 62, 59: 63, 60: 64, 61: 65, 62: 66,
	63: 67, 64: 68, 65: 69, 66: 70, 68: 71, 69: 72, 70: 73, 72: 74, 73: 75, 74: 76, 75: 77, 76: 78, 77: 79, 78: 80,
	79: 81, 80: 82, 81: 83, 83: 84, 84: 85, 85: 86, 86: 87, 88: 88, 89: 89, 90: 90, 91: 91, 93: 93, 94: 94, 95: 95,
	96: 96, 97: 97, 98: 98, 99: 99, 100: 100}
## The profile's timeline once remapped (bpa.timeline).
const TIMELINE := 2

static var _camp: Dictionary = {}
static var _art_stage: Dictionary = {}


## The age (1-10) of a campaign stage; AGE_END.size() + 1 past the campaign (Endless).
static func age_of(stage: int) -> int:
	for a in AGE_END.size():
		if stage <= int(AGE_END[a]):
			return a + 1
	return AGE_END.size() + 1


## The stages of age a (1-based).
static func age_stages(a: int) -> Array:
	if a < 1 or a > AGE_END.size():
		return []
	return range(1 if a == 1 else int(AGE_END[a - 2]) + 1, int(AGE_END[a - 1]) + 1)


static func campaign() -> Dictionary:
	if _camp.is_empty():
		var j: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://data/deck/campaign.json")) \
			if FileAccess.file_exists("res://data/deck/campaign.json") else null
		_camp = j if j is Dictionary else {"waves": {}}
	return _camp


## The art id of a campaign stage's army (its own number past the campaign).
static func skin_of(stage: int) -> int:
	var W: Dictionary = (campaign().get("waves", {}) as Dictionary).get(str(stage), {})
	return int(W.get("skin", stage))


## The campaign stage an army (by art id) stands on, 0 for the cut armies of Endless and raids.
static func stage_of_skin(art: int) -> int:
	if _art_stage.is_empty():
		var W: Dictionary = campaign().get("waves", {})
		for s in W:
			_art_stage[int((W[s] as Dictionary).get("skin", int(s)))] = int(s)
	return int(_art_stage.get(art, 0))


## An army's look by art id (data/deck/campaign.json skins), {} if unknown.
static func skin_def(art: int) -> Dictionary:
	return (campaign().get("skins", {}) as Dictionary).get(str(art), {})


## The age an army belongs to, by art id: its stage's age, or for a cut army the age of the stage it stood next to.
static func age_of_skin(art: int) -> int:
	var s := stage_of_skin(art)
	if s > 0:
		return age_of(s)
	for d in range(1, 101):
		for o in [art - d, art + d]:
			if STAGE_REMAP.has(o):
				return age_of(int(STAGE_REMAP[o]))
	return 1


## The art ids of the armies cut from the campaign (Endless rotation, Town raids).
static func endless_skins() -> Array:
	return (campaign().get("endless", []) as Array).map(func(a): return int(a))


## An old (first timeline) stage on the new timeline: its new stage, or 0 when its army left the campaign.
static func remap_stage(old: int) -> int:
	return int(STAGE_REMAP.get(old, 0))


## Moves a profile (profile["bpa"]) from the first timeline onto this one, once (bpa.timeline): the journal's
## conquered stages (a cut stage already won stays won, as an Endless territory in journal.endless, by art id) and a
## raid waiting at the gates, and the heroes' card ages (the age a card was won in: old ages IV-IX are V-X now). Cards'
## art, the binder, the heroes' armies and the folk key on art ids and need nothing. A fresh profile (no journal yet)
## just starts on this timeline. Returns true if anything was moved.
static func remap_profile(b: Dictionary) -> bool:
	if int(b.get("timeline", 0)) >= TIMELINE:
		return false
	b["timeline"] = TIMELINE
	if not (b.get("journal", null) is Dictionary):
		return false
	var J: Dictionary = b["journal"]
	var moved := false
	if J.get("stages", null) is Dictionary:
		var out := {}
		var gone: Dictionary = J.get("endless", {}) if J.get("endless", null) is Dictionary else {}
		for k in J["stages"]:
			var n := remap_stage(int(k))
			if n > 0:
				out[str(n)] = int(out.get(str(n), 0)) + int(J["stages"][k])
			else:
				gone[str(int(k))] = int(gone.get(str(int(k)), 0)) + int(J["stages"][k])
			moved = moved or n != int(k)
		J["stages"] = out
		if not gone.is_empty():
			J["endless"] = gone
	if b.get("heroes_v2", null) is Array:
		for h in b["heroes_v2"]:
			if h is Dictionary and h.get("card", null) is Dictionary and int(h["card"].get("age", 0)) >= MYTH_AGE:
				h["card"]["age"] = int(h["card"]["age"]) + 1
				moved = true
	var T: Variant = b.get("town", null)
	if T is Dictionary and T.get("raid", null) is Dictionary and not (T["raid"] as Dictionary).is_empty():
		var R: Dictionary = T["raid"]
		var n2 := remap_stage(int(R.get("stage", 0)))
		if n2 > 0:
			R["stage"] = n2
		else:
			R["skin"] = int(R.get("stage", 0))  # its army left the campaign: it raids as itself
		moved = true
	return moved
