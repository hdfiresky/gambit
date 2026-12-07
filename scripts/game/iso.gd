class_name IsoBoard
extends RefCounted
## Isometric projection for the 8x8 board.
## Tile top diamonds are 72x36. The play diamond's top corner sits at (320,16)
## inside the board frame, which the game places at y=86.

const TILE_W := 72.0
const TILE_H := 36.0
const ORIGIN := Vector2(320.0, 16.0)
const HALF := Vector2(36.0, 18.0)


static func tile_center(file: int, rank: int) -> Vector2:
	# The board is drawn rotated 180 degrees so the player's court is in front.
	var f := 7 - file
	var r := 7 - rank
	return ORIGIN + Vector2((f - r) * 36.0, (f + r) * 18.0 + 18.0)


static func square_center(sq: int) -> Vector2:
	return tile_center(sq & 7, sq >> 3)


## Local point on the board to square, or (-1,-1) when outside.
static func point_to_square(p: Vector2) -> Vector2i:
	var dx := p.x - ORIGIN.x
	var dy := p.y - ORIGIN.y - 18.0
	var u := dx / 36.0
	var v := dy / 18.0
	var fd := roundi((u + v) * 0.5)
	var rd := roundi((v - u) * 0.5)
	if fd < 0 or fd > 7 or rd < 0 or rd > 7:
		return Vector2i(-1, -1)
	var c := ORIGIN + Vector2((fd - rd) * 36.0, (fd + rd) * 18.0 + 18.0)
	if absf(p.x - c.x) / 36.0 + absf(p.y - c.y) / 18.0 > 1.02:
		return Vector2i(-1, -1)
	return Vector2i(7 - fd, 7 - rd)


static func square_of(f: int, r: int) -> int:
	return r * 8 + f


const DIR_NAMES := ["n", "ne", "e", "se", "s", "sw", "w", "nw"]
const DIR_ANGLES := [0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0]


## Nearest of 8 screen directions for an attack from->to.
static func dir_between(from_pos: Vector2, to_pos: Vector2) -> String:
	var v := to_pos - from_pos
	if v.length_squared() < 0.001:
		return "s"
	# convert screen angle to a compass with 0 = north, clockwise
	var ang := rad_to_deg(atan2(v.y, v.x))
	var idx := roundi((ang + 90.0) / 45.0)
	idx = ((idx % 8) + 8) % 8
	return DIR_NAMES[idx]
