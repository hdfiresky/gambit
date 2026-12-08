extends SceneTree
## Clicks the HUD buttons for real: a played move must leave UNDO enabled and
## pressing it must roll the move back. Run:
##   godot --headless --path . --script res://tests/test_undo_button.gd

var fails := 0
var scene
var g


func check(cond: bool, label: String) -> void:
	if not cond:
		fails += 1
		print("FAIL ", label)
	else:
		print("ok   ", label)


func _init() -> void:
	call_deferred("_go")


func _screen(p: Vector2) -> Vector2:
	return root.get_screen_transform() * (scene.stage.position + p)


func _click(p: Vector2) -> void:
	for pressed in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = pressed
		e.position = _screen(p)
		e.global_position = _screen(p)
		root.push_input(e)
	await process_frame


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

	var undo: Button = g.undo_btn
	check(undo.disabled, "undo starts disabled on an empty history")

	g._on_tile_pressed(12, -1)
	await process_frame
	g._on_tile_pressed(28, -1)
	await create_timer(1.1).timeout
	check(g.rules.history.size() == 1, "e4 is in the history")
	check(not undo.disabled, "undo is enabled after a move")

	# press the real button: UNDO at stage (668, 326) + half of 128x40
	await _click(Vector2(732, 346))
	await create_timer(0.3).timeout
	check(g.rules.history.is_empty(), "undo button rolls the move back")
	check(g.rules.piece_at(12) == ChessRules.PAWN, "pawn is back on e2")
	check(g.board.piece_at(12) != null, "board node is back on e2")
	check(undo.disabled, "undo disables again once history is empty")

	# and it still works after a second move
	g._on_tile_pressed(12, -1)
	await process_frame
	g._on_tile_pressed(28, -1)
	await create_timer(1.1).timeout
	check(not undo.disabled, "undo is enabled again after the next move")
	await _click(Vector2(732, 346))
	await create_timer(0.3).timeout
	check(g.rules.history.is_empty(), "second undo works too")

	# AI mode: one click must take back both plies
	g._restart()
	g.mode = "ai"
	g.level = 1
	await create_timer(0.8).timeout
	g._on_tile_pressed(12, -1)
	await process_frame
	g._on_tile_pressed(28, -1)
	var until := Time.get_ticks_msec() + 20000
	while g.thinking and Time.get_ticks_msec() < until:
		await create_timer(0.2).timeout
	await create_timer(1.0).timeout
	check(g.rules.history.size() == 2, "AI replied (two plies)")
	check(not undo.disabled, "undo is enabled on the player's turn")
	await _click(Vector2(732, 346))
	await create_timer(0.4).timeout
	check(g.rules.history.is_empty(), "AI undo removes the pair")

	print("UNDO: %s (%d failures)" % ["PASS" if fails == 0 else "FAIL", fails])
	quit()
