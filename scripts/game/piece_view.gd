extends Node2D
class_name PieceView
## One animated piece. Node position is the feet; the sprite's anchor is (36,98).

const ANCHOR := Vector2(36, 98)
const KINDS := ["", "pawn", "knight", "bishop", "rook", "queen", "king"]

var side := 1
var kind := 1
var square := -1
var anim: AnimatedSprite2D
var missing := false
var _selected := false

const IVORY := [Color("#efe3c4"), Color("#c9a24a"), Color("#9e3d4a")]
const OBSIDIAN := [Color("#5a5378"), Color("#8f7bd6"), Color("#33265c")]


func setup(p_side: int, p_kind: int, p_square: int) -> void:
	side = p_side
	kind = p_kind
	square = p_square
	var suffix := "w" if side > 0 else "b"
	var path := "res://assets/pieces/%s_%s.tres" % [KINDS[kind], suffix]
	if ResourceLoader.exists(path):
		var frames := load(path)
		if frames is SpriteFrames:
			anim = AnimatedSprite2D.new()
			anim.sprite_frames = frames
			anim.centered = false
			anim.offset = -ANCHOR
			anim.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
			add_child(anim)
			if anim.sprite_frames.has_animation("idle"):
				anim.play("idle")
			return
	missing = true
	z_as_relative = true
	queue_redraw()


func _draw() -> void:
	if not missing:
		return
	var col: Color = IVORY[0] if side > 0 else OBSIDIAN[0]
	var trim: Color = IVORY[1] if side > 0 else OBSIDIAN[1]
	var dark := Color("#160f1d")
	draw_rect(Rect2(-16, -8, 32, 8), Color(0, 0, 0, 0.35))
	match kind:
		1:
			draw_circle(Vector2(0, -26), 9, col)
			draw_rect(Rect2(-11, -24, 22, 18), col)
			draw_circle(Vector2(0, -44), 7, col)
		2:
			draw_colored_polygon(PackedVector2Array([Vector2(-12, -8), Vector2(12, -8), Vector2(8, -40), Vector2(-8, -56), Vector2(-16, -46), Vector2(-8, -34)]), col)
		3:
			draw_rect(Rect2(-10, -40, 20, 32), col)
			draw_colored_polygon(PackedVector2Array([Vector2(-10, -40), Vector2(10, -40), Vector2(0, -62)]), col)
		4:
			draw_rect(Rect2(-12, -44, 24, 36), col)
			draw_rect(Rect2(-14, -52, 8, 10), col)
			draw_rect(Rect2(-3, -52, 8, 10), col)
			draw_rect(Rect2(8, -52, 8, 10), col)
		5:
			draw_rect(Rect2(-11, -44, 22, 36), col)
			draw_colored_polygon(PackedVector2Array([Vector2(-13, -44), Vector2(-9, -60), Vector2(-4, -48), Vector2(0, -64), Vector2(4, -48), Vector2(9, -60), Vector2(13, -44)]), trim)
		6:
			draw_rect(Rect2(-12, -44, 24, 36), col)
			draw_rect(Rect2(-14, -50, 28, 7), trim)
			draw_rect(Rect2(-2, -60, 4, 10), trim)
			draw_rect(Rect2(-6, -56, 12, 4), trim)
	draw_rect(Rect2(-12, -8, 24, 3), dark)
	draw_circle(Vector2(0, -44 if kind == 1 else -38), 2, dark)


func play(tag: String) -> void:
	if anim and anim.sprite_frames and anim.sprite_frames.has_animation(tag):
		anim.play(tag)
		anim.frame = 0


func set_selected(value: bool) -> void:
	_selected = value
	if anim:
		anim.modulate = Color(1.18, 1.14, 1.0) if value else Color.WHITE
	else:
		queue_redraw()


func set_dim(value: bool) -> void:
	if anim:
		anim.modulate = Color(0.62, 0.6, 0.7) if value else Color.WHITE


func face_flash() -> void:
	if anim:
		var tw := create_tween()
		tw.tween_property(anim, "modulate", Color(2.0, 1.2, 1.1), 0.06)
		tw.tween_property(anim, "modulate", Color.WHITE, 0.22)
