class_name Pathing
extends RefCounted
## A* over the world's tiles, for standing orders like "Go home".

var grid := AStarGrid2D.new()


func build(world: Dictionary) -> void:
	grid.region = Rect2i(0, 0, WorldGen.W, WorldGen.H)
	grid.cell_size = Vector2(WorldGen.TILE, WorldGen.TILE)
	grid.offset = Vector2(WorldGen.TILE / 2.0, WorldGen.TILE / 2.0)
	grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	grid.update()
	var tiles: PackedByteArray = world["tiles"]
	for y in WorldGen.H:
		for x in WorldGen.W:
			if tiles[y * WorldGen.W + x] == WorldGen.T_WATER:
				grid.set_point_solid(Vector2i(x, y), true)


func path(from: Vector2, to: Vector2) -> PackedVector2Array:
	var a := Vector2i(clampi(int(from.x) / WorldGen.TILE, 0, WorldGen.W - 1), clampi(int(from.y) / WorldGen.TILE, 0, WorldGen.H - 1))
	var b := Vector2i(clampi(int(to.x) / WorldGen.TILE, 0, WorldGen.W - 1), clampi(int(to.y) / WorldGen.TILE, 0, WorldGen.H - 1))
	if grid.is_point_solid(a) or grid.is_point_solid(b):
		return PackedVector2Array()
	return grid.get_point_path(a, b)
