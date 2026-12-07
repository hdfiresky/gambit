extends Node2D
class_name BoardView
## The isometric board surface, highlights and piece nodes.
## Emits tile_pressed(square) for taps that land on a board diamond.

signal board_pressed(tile_sq: int, piece_sq: int)

const TILE_LIGHT := "res://assets/board/tile_light.png"
const TILE_DARK := "res://assets/board/tile_dark.png"
const FRAME_TEX := "res://assets/board/board_frame.png"
const SEL_TEX := "res://assets/board/sel.png"
const MOVE_TEX := "res://assets/board/move.png"
const CAPTURE_TEX := "res://assets/board/capture.png"
const LAST_TEX := "res://assets/board/last_move.png"
const CHECK_TEX := "res://assets/board/check.png"

const TILE_LIGHT_FALLBACK := Color("#8b7c63")
const TILE_DARK_FALLBACK := Color("#3d4552")
const MARK_GOLD := Color("#ffd77a")
const MARK_EMBER := Color("#ff7a4d")

var rules: ChessRules
var piece_nodes := {}
var hint_nodes: Array[Node2D] = []
var last_nodes: Array[Node2D] = []
var sel_node: Node2D
var check_node: Node2D
var hover_node: Node2D
var hover_sq := -1
var _sel_crown: Sprite2D
var _sel_base := Vector2.ZERO
var _sel_halo: Sprite2D
var _check_crown: Sprite2D

var _frame: Sprite2D
var _tiles_root: Node2D
var _marks_root: Node2D
var _pieces_root: Node2D
var _fx_root: Node2D
var _interactive := true
var _masks := {}


func _ready() -> void:
	position = Vector2(0, 86)
	_tiles_root = Node2D.new()
	_tiles_root.name = "Tiles"
	add_child(_tiles_root)
	_marks_root = Node2D.new()
	_marks_root.name = "Marks"
	add_child(_marks_root)
	_pieces_root = Node2D.new()
	_pieces_root.name = "Pieces"
	_pieces_root.y_sort_enabled = true
	add_child(_pieces_root)
	_fx_root = Node2D.new()
	_fx_root.name = "Fx"
	add_child(_fx_root)
	_build_frame()
	_build_tiles()
	_build_props()
	_build_markers()
	queue_redraw()


func _build_crest_corners() -> void:
	var crest := "res://assets/ui/crest.png"
	if not ResourceLoader.exists(crest):
		return
	for p in [Vector2(320, 4), Vector2(630, 160), Vector2(320, 316), Vector2(10, 160)]:
		var s := Sprite2D.new()
		s.texture = load(crest)
		s.centered = true
		s.position = p
		s.scale = Vector2(0.34, 0.34)
		s.modulate = Color(1.0, 0.9, 0.72, 0.5)
		s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		_tiles_root.add_child(s)


func _build_props() -> void:
	var candle := "res://assets/board/prop_candle.png"
	if not ResourceLoader.exists(candle):
		return
	var glow := "res://assets/ui/fx/fx_glow.png"
	for foot in [Vector2(70, 300), Vector2(570, 300)]:
		if ResourceLoader.exists(glow):
			var g := Sprite2D.new()
			g.texture = load(glow)
			g.centered = true
			g.position = foot + Vector2(0, -34)
			g.modulate = Color(1.0, 0.75, 0.4, 0.35)
			g.scale = Vector2(0.9, 0.9)
			_tiles_root.add_child(g)
		var s := Sprite2D.new()
		s.texture = load(candle)
		s.centered = false
		s.position = foot - Vector2(12, 44)
		_tiles_root.add_child(s)


func _build_frame() -> void:
	if ResourceLoader.exists(FRAME_TEX):
		_frame = Sprite2D.new()
		_frame.texture = load(FRAME_TEX)
		_frame.centered = false
		_frame.position = Vector2.ZERO
		add_child(_frame)
		move_child(_frame, 0)
	else:
		queue_redraw()


func _build_tiles() -> void:
	_build_crest_corners()
	var light: Texture2D = load(TILE_LIGHT) if ResourceLoader.exists(TILE_LIGHT) else null
	var dark: Texture2D = load(TILE_DARK) if ResourceLoader.exists(TILE_DARK) else null
	for total in 15:
		for f in 8:
			var r := total - f
			if r < 0 or r > 7:
				continue
			var sq := IsoBoard.square_of(f, r)
			var c := IsoBoard.square_center(sq)
			var even := (f + r) % 2 == 0
			var tex: Texture2D = dark if even else light
			if tex:
				var s := Sprite2D.new()
				s.texture = tex
				s.centered = false
				s.position = c - Vector2(36, 18)
				_tiles_root.add_child(s)
			else:
				var m := TileMarker.new()
				var col := TILE_DARK_FALLBACK if even else TILE_LIGHT_FALLBACK
				m.setup("", "fill", col)
				m.position = c
				_tiles_root.add_child(m)
				# subtle inner highlight line for depth
				var e := TileMarker.new()
				e.setup("", "outline", Color(0, 0, 0, 0.16))
				e.position = c
				_tiles_root.add_child(e)


func _build_markers() -> void:
	hover_node = _marker("", "outline", Color(1, 1, 1, 0.22), 1, 0)
	hover_node.visible = false
	sel_node = _marker(SEL_TEX, "outline", MARK_GOLD, 1, 2)
	sel_node.visible = false
	check_node = _marker(CHECK_TEX, "outline", MARK_EMBER, 4, 2)
	check_node.visible = false
	_sel_crown = Sprite2D.new()
	_sel_crown.centered = true
	_sel_crown.z_index = 80
	_sel_crown.visible = false
	_sel_crown.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(_sel_crown)
	if ResourceLoader.exists(SEL_TEX):
		_sel_halo = Sprite2D.new()
		_sel_halo.texture = load(SEL_TEX)
		_sel_halo.centered = true
		_sel_halo.z_index = 57
		_sel_halo.modulate = Color(1.0, 0.86, 0.45, 0.55)
		_sel_halo.scale = Vector2(1.16, 1.16)
		_sel_halo.visible = false
		_sel_halo.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		add_child(_sel_halo)
		var tw := _sel_halo.create_tween().set_loops()
		tw.tween_property(_sel_halo, "scale", Vector2(1.3, 1.3), 0.8).set_trans(Tween.TRANS_SINE)
		tw.tween_property(_sel_halo, "scale", Vector2(1.12, 1.12), 0.8).set_trans(Tween.TRANS_SINE)
	_check_crown = Sprite2D.new()
	_check_crown.centered = true
	_check_crown.z_index = 82
	_check_crown.visible = false
	_check_crown.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	if ResourceLoader.exists("res://assets/ui/icon_check.png"):
		_check_crown.texture = load("res://assets/ui/icon_check.png")
	add_child(_check_crown)


func _marker(path: String, kind: String, color: Color, frames: int = 1, z: int = 0) -> Node2D:
	var m := TileMarker.new()
	m.setup(path, kind, color, frames)
	m.z_index = z
	m.visible = false
	_marks_root.add_child(m)
	return m


func _process(_delta: float) -> void:
	if _sel_crown and _sel_crown.visible:
		_sel_crown.position.y = _sel_base.y + sin(Time.get_ticks_msec() / 190.0) * 2.0


func _draw() -> void:
	if _frame:
		return
	# fallback carved dais
	var rim := PackedVector2Array([
		Vector2(320, 0), Vector2(624, 144), Vector2(320, 312), Vector2(16, 144)
	])
	draw_colored_polygon(rim, Color("#2e2130"))
	draw_polyline(PackedVector2Array([rim[0], rim[1], rim[2], rim[3], rim[0]]), Color("#6b5230"), 2.0)
	var thick := PackedVector2Array([
		Vector2(16, 144), Vector2(320, 312), Vector2(624, 144), Vector2(624, 160),
		Vector2(320, 330), Vector2(16, 160)
	])
	draw_colored_polygon(thick, Color("#1a1220"))
	var play := PackedVector2Array([
		Vector2(320, 16), Vector2(608, 160), Vector2(320, 304), Vector2(32, 160)
	])
	draw_polyline(PackedVector2Array([play[0], play[1], play[2], play[3], play[0]]), Color("#8f7444"), 1.0)


# ---------------------------------------------------------------------------
# pieces


func sync(p_rules: ChessRules, spawn: bool = false) -> void:
	rules = p_rules
	for n in piece_nodes.values():
		if is_instance_valid(n):
			n.queue_free()
	piece_nodes.clear()
	for sq in 64:
		var p: int = rules.board[sq]
		if p != 0:
			_make_piece(sq, p, spawn)


func _make_piece(sq: int, p: int, spawn: bool = false) -> PieceView:
	var pv := PieceView.new()
	pv.setup(1 if p > 0 else -1, absi(p), sq)
	pv.position = IsoBoard.square_center(sq) + Vector2(0, 2)
	_pieces_root.add_child(pv)
	piece_nodes[sq] = pv
	if spawn:
		pv.play("spawn")
		get_tree().create_timer(0.48).timeout.connect(func():
			if is_instance_valid(pv) and pv.square == sq:
				pv.play("idle"))
	return pv


func piece_at(sq: int) -> PieceView:
	return piece_nodes.get(sq)


## Dim every piece except the one on ``sq`` so a selection reads at a glance.
func dim_except(sq: int) -> void:
	for s in piece_nodes:
		var pv: PieceView = piece_nodes[s]
		if is_instance_valid(pv):
			pv.set_dim(s != sq)


func clear_dim() -> void:
	for s in piece_nodes:
		var pv: PieceView = piece_nodes[s]
		if is_instance_valid(pv):
			pv.set_dim(false)


func move_node(from_sq: int, to_sq: int) -> PieceView:
	var pv: PieceView = piece_nodes.get(from_sq)
	if pv == null:
		return null
	piece_nodes.erase(from_sq)
	pv.square = to_sq
	piece_nodes[to_sq] = pv
	return pv


func remove_node(sq: int) -> void:
	var pv: PieceView = piece_nodes.get(sq)
	if pv:
		piece_nodes.erase(sq)


func add_piece_at(sq: int, p: int) -> PieceView:
	var old: PieceView = piece_nodes.get(sq)
	if old:
		old.queue_free()
	return _make_piece(sq, p, true)


func all_pieces() -> Array:
	return piece_nodes.values()


# ---------------------------------------------------------------------------
# markers


func clear_hints() -> void:
	for n in hint_nodes:
		if is_instance_valid(n):
			n.queue_free()
	hint_nodes.clear()


func show_hints(moves: Array) -> void:
	clear_hints()
	for m in moves:
		var to_sq := ChessRules.m_to(m)
		var cap := rules.piece_at(to_sq) != 0 or (ChessRules.m_flags(m) & ChessRules.FLAG_EP) != 0
		var mnode: Node2D
		if cap:
			mnode = _marker(CAPTURE_TEX, "brackets", MARK_EMBER, 1, 60)
		else:
			mnode = _marker(MOVE_TEX, "dot", MARK_GOLD, 1, 60)
		mnode.position = IsoBoard.square_center(to_sq)
		mnode.visible = true
		hint_nodes.append(mnode)
		var glow := "res://assets/ui/fx/fx_glow.png"
		if ResourceLoader.exists(glow):
			var g := Sprite2D.new()
			g.texture = load(glow)
			g.position = IsoBoard.square_center(to_sq)
			g.scale = Vector2(0.62, 0.4)
			g.modulate = Color(1, 0.75, 0.35, 0.32) if not cap else Color(1, 0.42, 0.28, 0.3)
			g.z_index = 59
			_marks_root.add_child(g)
			hint_nodes.append(g)
		var tw := mnode.create_tween().set_loops()
		var hi := 1.3 if not cap else 1.08
		tw.tween_property(mnode, "scale", Vector2(hi, hi), 0.65).set_trans(Tween.TRANS_SINE)
		tw.tween_property(mnode, "scale", Vector2(1.0, 1.0), 0.65).set_trans(Tween.TRANS_SINE)


func show_selection(sq: int, side: int = 1) -> void:
	if sq < 0:
		sel_node.visible = false
		_sel_crown.visible = false
		if _sel_halo:
			_sel_halo.visible = false
		return
	sel_node.position = IsoBoard.square_center(sq)
	sel_node.visible = true
	if _sel_halo:
		_sel_halo.position = sel_node.position
		_sel_halo.visible = true
	var crown := "res://assets/ui/icon_crown_w.png" if side > 0 else "res://assets/ui/icon_crown_b.png"
	if ResourceLoader.exists(crown):
		_sel_crown.texture = load(crown)
	_sel_base = IsoBoard.square_center(sq) + Vector2(0, -108)
	_sel_crown.position = _sel_base
	_sel_crown.visible = true
	_sel_crown.z_index = 80


func show_last(from_sq: int, to_sq: int) -> void:
	for n in last_nodes:
		if is_instance_valid(n):
			n.queue_free()
	last_nodes.clear()
	for sq in [from_sq, to_sq]:
		if sq < 0:
			continue
		var n := _marker(LAST_TEX, "fill", Color(1, 1, 1, 0.10))
		n.position = IsoBoard.square_center(sq)
		n.visible = true
		last_nodes.append(n)


func show_check(sq: int) -> void:
	if sq < 0:
		check_node.visible = false
		_check_crown.visible = false
		return
	var c := IsoBoard.square_center(sq)
	check_node.position = c
	check_node.visible = true
	_check_crown.position = c + Vector2(0, -108)
	_check_crown.visible = true


func clear_check() -> void:
	check_node.visible = false
	_check_crown.visible = false


func set_hover(sq: int) -> void:
	hover_sq = sq
	if sq < 0:
		hover_node.visible = false
	else:
		hover_node.position = IsoBoard.square_center(sq)
		hover_node.visible = true


func set_interactive(value: bool) -> void:
	_interactive = value
	if not value:
		set_hover(-1)


func fx_layer() -> Node2D:
	return _fx_root


func _unhandled_input(event: InputEvent) -> void:
	if not _interactive:
		return
	if event is InputEventMouseMotion:
		var fr := IsoBoard.point_to_square(make_input_local(event).position)
		set_hover(IsoBoard.square_of(fr.x, fr.y) if fr.x >= 0 else -1)
		return
	var pos: Vector2
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		pos = make_input_local(event).position
	else:
		return
	var sqv := IsoBoard.point_to_square(pos)
	var tile_sq := IsoBoard.square_of(sqv.x, sqv.y) if sqv.x >= 0 else -1
	var piece_sq := pick_piece(pos)
	board_pressed.emit(tile_sq, piece_sq)


## Piece under the point: among opaque silhouettes, the one whose feet are
## nearest the tap (so a tap on a square picks the piece standing on it, and a
## tap on an exposed head still picks the piece it belongs to).
func pick_piece(local_point: Vector2) -> int:
	var best := -1
	var best_d := INF
	for pv in piece_nodes.values():
		if not is_instance_valid(pv) or pv.missing:
			continue
		var px := int(local_point.x - pv.position.x + 36.0)
		var py := int(local_point.y - pv.position.y + 98.0)
		if px < 0 or px >= 72 or py < 0 or py >= 104:
			continue
		var mask = _mask(pv.side, pv.kind)
		if mask and mask.get_pixel(px, py).a > 0.12:
			var d := local_point.distance_squared_to(pv.position)
			if d < best_d:
				best_d = d
				best = pv.square
	return best


func _mask(side: int, kind: int):
	var key := "%d_%d" % [side, kind]
	if _masks.has(key):
		return _masks[key]
	var name := "%s_%s" % [PieceView.KINDS[kind], "w" if side > 0 else "b"]
	var path := "res://assets/pieces/%s.png" % name
	var img = null
	if ResourceLoader.exists(path):
		var tex = load(path)
		if tex:
			img = tex.get_image()
			if img:
				img = img.duplicate()
				img.decompress()
	_masks[key] = img
	return img
