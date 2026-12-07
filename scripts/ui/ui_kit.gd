class_name UiKit
extends RefCounted
## Small factory for the pixel UI: labels, panels, buttons, icons.

const GOLD := Color("#e0ac4a")
const PARCHMENT := Color("#efe2c4")
const MUTED := Color("#9a8b76")
const EMBER := Color("#ff7a4d")
const DANGER := Color("#c4483f")
const GOOD := Color("#6fb87a")
const INK := Color("#160f1d")

const PANEL_TEX := "res://assets/ui/panel.png"
const BTN_TEX := "res://assets/ui/button.png"
const BTN_HOVER := "res://assets/ui/button_hover.png"
const BTN_DOWN := "res://assets/ui/button_pressed.png"


static func label(text: String, scale: int = 2, color: Color = PARCHMENT, align: int = 0, box: int = 0) -> PixelLabel:
	var l := PixelLabel.new()
	l.text = text
	l.pixel_scale = scale
	l.color = color
	l.align = align
	l.box_width = box
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


static func place(c: Control, pos: Vector2, size: Vector2 = Vector2.ZERO) -> Control:
	c.position = pos
	if size != Vector2.ZERO:
		c.size = size
	return c


static func panel(pos: Vector2, size: Vector2, patch: int = 12) -> Control:
	if ResourceLoader.exists(PANEL_TEX):
		var p := NinePatchRect.new()
		p.texture = load(PANEL_TEX)
		p.patch_margin_left = patch
		p.patch_margin_top = patch
		p.patch_margin_right = patch
		p.patch_margin_bottom = patch
		p.position = pos
		p.size = size
		p.mouse_filter = Control.MOUSE_FILTER_STOP
		return p
	var holder := Panel.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color("#221829")
	sb.border_color = Color("#6b5230")
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(6)
	holder.add_theme_stylebox_override("panel", sb)
	holder.position = pos
	holder.size = size
	holder.mouse_filter = Control.MOUSE_FILTER_STOP
	return holder


static func button(text: String, size: Vector2, cb: Callable, scale: int = 2, accent: Color = GOLD) -> Button:
	var b := Button.new()
	b.custom_minimum_size = size
	b.size = size
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.add_theme_stylebox_override("normal", _btn_box(BTN_TEX, accent))
	b.add_theme_stylebox_override("hover", _btn_box(BTN_HOVER if ResourceLoader.exists(BTN_HOVER) else BTN_TEX, accent))
	b.add_theme_stylebox_override("pressed", _btn_box(BTN_DOWN if ResourceLoader.exists(BTN_DOWN) else BTN_TEX, accent))
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	var l := label(text, scale, PARCHMENT, 1, int(size.x))
	l.position = Vector2(0, (size.y - 7 * scale) * 0.5)
	l.size = Vector2(size.x, 7 * scale)
	b.add_child(l)
	b.pressed.connect(cb)
	return b


static func _btn_box(path: String, accent: Color) -> StyleBox:
	if ResourceLoader.exists(path):
		var sb := StyleBoxTexture.new()
		sb.texture = load(path)
		sb.texture_margin_left = 8
		sb.texture_margin_right = 8
		sb.texture_margin_top = 8
		sb.texture_margin_bottom = 8
		sb.content_margin_left = 10
		sb.content_margin_right = 10
		sb.content_margin_top = 6
		sb.content_margin_bottom = 6
		return sb
	var flat := StyleBoxFlat.new()
	flat.bg_color = Color("#2c2134")
	flat.border_color = accent
	flat.set_border_width_all(2)
	flat.set_corner_radius_all(4)
	return flat


static func icon(path: String, pos: Vector2, size: Vector2) -> TextureRect:
	var t := TextureRect.new()
	if ResourceLoader.exists(path):
		t.texture = load(path)
	t.position = pos
	t.size = size
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	t.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	return t
