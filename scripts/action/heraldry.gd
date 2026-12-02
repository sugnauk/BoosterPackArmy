class_name Heraldry
extends RefCounted
## The king's coat of arms: a 16x20 pixel shield with a division of two colours and a charge in a tincture.
## arms = {division, field, field2, charge, tincture}; colours index data/action.json king.colors / heraldry.tinctures.

## 8x8 charges ('#' = tincture).
const CHARGES := {
	"crown": ["........", "#..#..#.", "#.###.#.", "#######.", "#######.", ".#####..", "........", "........"],
	"lion": ["..##....", ".####...", ".##.#...", "..####..", ".######.", "#.####.#", ".#.##.#.", "...#.#.."],
	"eagle": ["...##...", "#..##..#", "##.##.##", "########", ".######.", "...##...", "..#..#..", "........"],
	"tower": ["#.#.#.#.", "#######.", ".#####..", ".##.##..", ".#####..", ".##.##..", ".#####..", "#######."],
	"sword": ["...#....", "...#....", "...#....", "...#....", "...#....", ".#####..", "...#....", "...#...."],
	"star": ["...#....", "...#....", "#######.", ".#####..", "..###...", ".##.##..", ".#...#..", "........"],
	"wolf": ["#...#...", "##.##...", "#####...", "#.#.##..", "######..", ".#####..", ".##..##.", "........"],
	"dragon": ["....##..", "...###.#", "..#####.", "#######.", ".#####..", "..##.#..", ".##...#.", "#......."],
	"cross": ["...##...", "...##...", "########", "########", "...##...", "...##...", "...##...", "...##..."],
	"tree": ["..###...", ".#####..", "#######.", ".#####..", "..###...", "...#....", "...#....", "..###..."],
	"sun": ["#..#..#.", ".#.#.#..", "..###...", "#######.", "..###...", ".#.#.#..", "#..#..#.", "........"],
}


static func _col(db: DataDB, idx: int) -> Color:
	var c: Array = db.act["king"]["colors"][idx % db.act["king"]["colors"].size()]
	return Color8(int(c[0]), int(c[1]), int(c[2]))


static func _tinc(db: DataDB, idx: int) -> Color:
	var T: Array = db.act["king"]["heraldry"]["tinctures"]
	var c: Array = T[idx % T.size()]
	return Color8(int(c[0]), int(c[1]), int(c[2]))


static func _inside(x: int, y: int) -> bool:
	# a heater shield: straight top and sides, curving to a point at the bottom
	if y < 12:
		return x >= 1 and x <= 14
	var inset := int((y - 11) * 0.85)
	return x >= 1 + inset and x <= 14 - inset and y <= 19


static func image(db: DataDB, arms: Dictionary) -> Image:
	var img := Image.create(16, 20, false, Image.FORMAT_RGBA8)
	var a := _col(db, int(arms.get("field", 0)))
	var b := _col(db, int(arms.get("field2", 1)))
	var div := str(arms.get("division", "plain"))
	for y in 20:
		for x in 16:
			if not _inside(x, y):
				continue
			var second := false
			match div:
				"pale":
					second = x >= 8
				"fess":
					second = y >= 9
				"quarterly":
					second = (x >= 8) != (y >= 9)
				"chevron":
					second = y >= 13 - absi(x - 8)
				"saltire":
					second = absi(x - 8) == absi(y - 9) or absi(x - 7) == absi(y - 9)
				"bend":
					second = absi(x - y + 2) <= 2
			img.set_pixel(x, y, b if second else a)
	var ch := str(arms.get("charge", "none"))
	if CHARGES.has(ch):
		var t := _tinc(db, int(arms.get("tincture", 0)))
		var rows: Array = CHARGES[ch]
		for yy in 8:
			for xx in 8:
				if str(rows[yy])[xx] == "#":
					img.set_pixel(4 + xx, 5 + yy, t)
	# rim
	var rim := Color8(20, 15, 25)
	for y in 20:
		for x in 16:
			if _inside(x, y):
				var edge := not _inside(x - 1, y) or not _inside(x + 1, y) or not _inside(x, y - 1) or not _inside(x, y + 1)
				if edge:
					img.set_pixel(x, y, rim)
	return img


static func texture(db: DataDB, arms: Dictionary) -> Texture2D:
	var k := "arms://" + JSON.stringify(arms)
	if not UIKit._tex_cache.has(k):
		UIKit._tex_cache[k] = ImageTexture.create_from_image(image(db, arms))
	return UIKit._tex_cache[k]
