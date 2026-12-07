extends SceneTree
## Close-up of selection states used to judge marker readability.
## Run: godot --path . --script res://tests/shot_sel.gd --resolution 1600x900

const OUT_DIR := "C:/Users/hdhyd/opencode/Chess/art/preview/"


func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	var scene = load("res://scenes/main.tscn").instantiate()
	root.add_child(scene)
	for i in 6:
		await process_frame
	await create_timer(0.6).timeout

	scene._start_game("local")
	for i in 6:
		await process_frame
	await create_timer(1.2).timeout
	var g = scene.game
	await _move(g, 12, 28)   # e4
	await _move(g, 52, 36)   # e5
	await _move(g, 6, 21)    # Nf3
	await _move(g, 57, 42)   # Nc6

	g._on_tile_pressed(3, -1)  # white queen d1
	await create_timer(0.5).timeout
	await _save("sel_queen.png")
	g._deselect()

	g._on_tile_pressed(21, -1)  # white knight f3
	await create_timer(0.5).timeout
	await _save("sel_knight.png")
	g._deselect()

	g._on_tile_pressed(4, -1)  # white king e1
	await create_timer(0.5).timeout
	await _save("sel_king.png")
	g._deselect()

	await _save("sel_none.png")
	quit()


func _move(g, from_sq: int, to_sq: int) -> void:
	g._on_tile_pressed(from_sq, -1)
	await process_frame
	g._on_tile_pressed(to_sq, -1)
	await create_timer(0.85).timeout


func _save(name: String) -> void:
	for i in 2:
		await process_frame
	var img: Image = root.get_texture().get_image()
	img.save_png(OUT_DIR + name)
	print("saved ", name, " ", img.get_width(), "x", img.get_height())
