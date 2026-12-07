extends Node2D
class_name TileMarker
## A board overlay: diamond tint, move rune, capture brackets, selection.
## Uses the generated texture when present, otherwise draws a fallback diamond.

var texture_path := ""
var diamond := Vector2(72, 36)
var color := Color(1, 1, 1, 0.6)
var frames := 1
var fps := 8.0
var kind := "fill"  # fill | outline | dot | brackets
var _tex: Texture2D
var _sprite: Sprite2D
var _anim: AnimatedSprite2D


func setup(p_path: String, p_kind: String, p_color: Color, p_frames: int = 1) -> void:
	texture_path = p_path
	kind = p_kind
	color = p_color
	frames = p_frames
	if ResourceLoader.exists(p_path):
		_tex = load(p_path)
	if _tex and frames > 1:
		_anim = AnimatedSprite2D.new()
		_anim.sprite_frames = SpriteFrames.new()
		var region := _tex.get_size().x / frames
		_anim.sprite_frames.add_animation("f")
		_anim.sprite_frames.set_animation_speed("f", fps)
		_anim.sprite_frames.set_animation_loop("f", true)
		for i in frames:
			var at := AtlasTexture.new()
			at.atlas = _tex
			at.region = Rect2(i * region, 0, region, _tex.get_size().y)
			_anim.sprite_frames.add_frame("f", at)
		_anim.centered = true
		add_child(_anim)
		_anim.play("f")
	elif _tex:
		_sprite = Sprite2D.new()
		_sprite.texture = _tex
		_sprite.centered = true
		add_child(_sprite)
	else:
		queue_redraw()


func set_color(c: Color) -> void:
	color = c
	if _sprite:
		_sprite.modulate = c
	if _anim:
		_anim.modulate = c
	queue_redraw()


func _draw() -> void:
	if _tex:
		return
	var hw := diamond.x * 0.5
	var hh := diamond.y * 0.5
	var pts := PackedVector2Array([Vector2(0, -hh), Vector2(hw, 0), Vector2(0, hh), Vector2(-hw, 0)])
	match kind:
		"dot":
			draw_circle(Vector2.ZERO, 5.0, color)
			draw_circle(Vector2.ZERO, 2.0, Color(color.r, color.g, color.b, 0.95))
		"outline":
			draw_colored_polygon(pts, Color(color.r, color.g, color.b, color.a * 0.16))
			draw_polyline(PackedVector2Array([pts[0], pts[1], pts[2], pts[3], pts[0]]), color, 2.0)
		"brackets":
			for p in pts:
				draw_line(p * 0.95, p * 0.55, color, 2.0)
			for p in pts:
				draw_line(p * 0.95, p * 0.72 + Vector2(4, 0), color, 1.0)
		_:
			draw_colored_polygon(pts, color)
