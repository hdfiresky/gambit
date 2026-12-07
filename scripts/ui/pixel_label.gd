@tool
class_name PixelLabel
extends Control
## Draws text with the 5x7 pixel font atlas built by tools/gen_font.py.
## Glyph order must match ORDER there.

const ORDER := "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,:!?+-/'%=#[]·"
const COLS := 8
const CELL := Vector2(6, 8)
const GLYPH := Vector2(5, 7)
const ATLAS: Texture2D = preload("res://assets/font/font_atlas.png")
const SPACE_ADVANCE := 4

@export_multiline var text: String = "":
	set(value):
		text = value
		_refresh()
@export_range(1, 8) var pixel_scale: int = 2:
	set(value):
		pixel_scale = maxi(1, value)
		_refresh()
@export var color: Color = Color("#efe2c4"):
	set(value):
		color = value
		queue_redraw()
@export var shadow_color: Color = Color("#160f1d"):
	set(value):
		shadow_color = value
		queue_redraw()
@export var shadow_px: int = 1
@export var spacing: int = 1
@export_enum("Left", "Center", "Right") var align: int = 0:
	set(value):
		align = value
		queue_redraw()
@export var box_width: int = 0:
	set(value):
		box_width = value
		_refresh()
@export var glow: bool = false:
	set(value):
		glow = value
		queue_redraw()


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_refresh()


func _refresh() -> void:
	if not is_inside_tree():
		queue_redraw()
		return
	var w := text_width(text)
	var h := GLYPH.y * pixel_scale
	custom_minimum_size = Vector2(maxi(w, box_width), h)
	size = custom_minimum_size
	queue_redraw()


func text_width(value: String) -> int:
	var total := 0
	for ch in value.to_upper():
		if ch == " ":
			total += SPACE_ADVANCE + spacing
		else:
			total += int(GLYPH.x) + spacing
	if total > 0:
		total -= spacing
	return total * pixel_scale


func _draw() -> void:
	var upper := text.to_upper()
	var total := text_width(text)
	var x := 0
	if align == 1:
		x = int((maxi(box_width, total) - total) * 0.5)
	elif align == 2:
		x = maxi(box_width, total) - total
	var step := (int(GLYPH.x) + spacing) * pixel_scale
	var y := 0

	for ch in upper:
		if ch == " ":
			x += (SPACE_ADVANCE + spacing) * pixel_scale
			continue
		var idx := ORDER.find(ch)
		if idx < 0:
			idx = ORDER.find("?")
		var src := Rect2(
			float(idx % COLS) * CELL.x, floorf(float(idx) / COLS) * CELL.y,
			GLYPH.x, GLYPH.y)
		var dst := Rect2(x, y, GLYPH.x * pixel_scale, GLYPH.y * pixel_scale)
		if glow:
			var g := Rect2(dst.position - Vector2(pixel_scale, pixel_scale), dst.size + Vector2(pixel_scale, pixel_scale) * 2.0)
			draw_texture_rect_region(ATLAS, g, src, Color(color.r, color.g, color.b, 0.18))
		if shadow_px > 0:
			var shadow_rect := Rect2(
				dst.position + Vector2(shadow_px, shadow_px) * pixel_scale,
				dst.size)
			draw_texture_rect_region(ATLAS, shadow_rect, src, shadow_color)
		draw_texture_rect_region(ATLAS, dst, src, color)
		x += step
