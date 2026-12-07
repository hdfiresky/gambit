extends SceneTree
## Renders the boot scene, a live match, promotion and overlays to PNG.
## Run: godot --path . --script res://tests/shot.gd --resolution 1600x900

const OUT_DIR := "C:/Users/hdhyd/opencode/Chess/art/preview/"


func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://scenes/main.tscn").instantiate()
	root.add_child(scene)
	for i in 6:
		await process_frame
	await create_timer(0.6).timeout
	await _save("shot_menu.png")

	scene._start_game("local")
	for i in 6:
		await process_frame
	await create_timer(1.1).timeout
	await _save("shot_game_start.png")

	var g = scene.game
	await _move(g, 12, 28)  # e4
	await _move(g, 52, 36)  # e5
	await _move(g, 6, 21)   # Nf3
	await _move(g, 57, 42)  # Nc6
	g._on_tile_pressed(5, -1)  # select f1 bishop
	await create_timer(0.5).timeout
	await _save("shot_game_hints.png")
	g._on_tile_pressed(26, -1)  # Bb5
	await create_timer(1.0).timeout
	await _save("shot_game_move.png")

	# promotion view
	g.rules.from_fen("4k3/P7/8/8/8/8/8/4K3 w - - 0 1")
	g.rules.track_repetition = true
	g.move_texts.clear()
	g.board.sync(g.rules)
	g._update_hud()
	g._on_tile_pressed(48, -1)
	g._on_tile_pressed(56, -1)
	await create_timer(0.5).timeout
	await _save("shot_promotion.png")
	if g.promotion_box:
		g._close_overlay(g.promotion_box)
		g.promotion_box = null
		g._deselect()

	# pause overlay
	g.busy = false
	g._on_pause()
	await create_timer(0.4).timeout
	await _save("shot_pause.png")
	g._on_resume()

	# result overlay
	g.rules.from_fen("6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1")
	g.rules.track_repetition = true
	g.finished = false
	g.board.sync(g.rules)
	g._update_hud()
	g._on_tile_pressed(0, -1)
	g._on_tile_pressed(56, -1)
	await create_timer(1.4).timeout
	await _save("shot_result.png")

	quit()


func _move(g, from_sq: int, to_sq: int) -> void:
	g._on_tile_pressed(from_sq, -1)
	await process_frame
	g._on_tile_pressed(to_sq, -1)
	await create_timer(0.8).timeout


func _save(name: String) -> void:
	for i in 2:
		await process_frame
	var img: Image = root.get_texture().get_image()
	img.save_png(OUT_DIR + name)
	print("saved ", name, " ", img.get_width(), "x", img.get_height())
