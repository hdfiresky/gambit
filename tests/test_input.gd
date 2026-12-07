extends SceneTree
## Pointer routing: real clicks must land on the piece the player sees under
## the finger, not on a taller sprite that merely overlaps the pixel.
## Run: godot --path . --script res://tests/test_input.gd --resolution 960x540

var fails := 0
var scene
var g


func _init() -> void:
	call_deferred("_go")


func check(cond: bool, label: String) -> void:
	if not cond:
		fails += 1
		print("FAIL ", label)
	else:
		print("ok   ", label)


func _go() -> void:
	scene = load("res://scenes/main.tscn").instantiate()
	root.add_child(scene)
	for i in 6:
		await process_frame
	await create_timer(0.5).timeout
	scene._start_game("local")
	for i in 6:
		await process_frame
	await create_timer(1.0).timeout
	g = scene.game

	# canvas->square round trip over the whole board
	var bad := 0
	for sq in 64:
		var c: Vector2 = IsoBoard.square_center(sq)
		var got: Vector2i = IsoBoard.point_to_square(c)
		if IsoBoard.square_of(got.x, got.y) != sq:
			bad += 1
	check(bad == 0, "square centres map back to themselves")

	# tapping e2's feet picks the e2 pawn even though the d1 queen's sprite
	# overlaps that pixel
	await _click(_screen(Vector2(212, 270)))
	check(g.selected == 12, "click on e2 body selects the pawn")
	check(g.selected_moves.size() == 2, "pawn offers two moves")
	await create_timer(0.3).timeout

	await _click(_screen(Vector2(284, 246)))
	await create_timer(1.2).timeout
	check(g.rules.piece_at(28) == ChessRules.PAWN, "click on e4 plays the pawn")
	check(g.rules.history.size() == 1, "one move in history")

	# tapping a piece right on its feet selects it, behind or in front
	g._deselect()
	g.rules.from_fen("4k3/8/8/8/8/8/8/3QK3 w - - 0 1")
	g.rules.track_repetition = true
	g.board.sync(g.rules)
	await process_frame
	await _click(_screen(Vector2(212, 312)))
	check(g.selected == 3, "click on the queen's feet selects the queen")

	# Esc opens the pause card, Esc again resumes
	var esc := InputEventKey.new()
	esc.keycode = KEY_ESCAPE
	esc.physical_keycode = KEY_ESCAPE
	esc.pressed = true
	root.push_input(esc)
	await process_frame
	check(g.overlay != null, "escape opens the pause card")
	g.handle_back()
	await process_frame
	check(g.overlay == null, "escape again resumes")

	print("INPUT: %s (%d failures)" % ["PASS" if fails == 0 else "FAIL", fails])
	quit()


func _screen(p: Vector2) -> Vector2:
	# canvas point -> window point (stretch transform + centred stage)
	return root.get_screen_transform() * (scene.stage.position + p)


func _click(p: Vector2) -> void:
	for pressed in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = pressed
		e.position = p
		e.global_position = p
		root.push_input(e)
	await process_frame
