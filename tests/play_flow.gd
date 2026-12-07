extends SceneTree
## Scripted gameplay flow: selection, move, capture, undo, promotion, mate.

var fails := 0


func _init() -> void:
	call_deferred("_go")


func check(cond: bool, label: String) -> void:
	if not cond:
		fails += 1
		print("FAIL ", label)
	else:
		print("ok   ", label)


func _go() -> void:
	var game = Game.new()
	game.mode = "local"
	game.level = 1
	root.add_child(game)
	await create_timer(0.9).timeout

	# isometric mapping round-trip
	for sq in 64:
		var c: Vector2 = IsoBoard.square_center(sq)
		var fr := IsoBoard.point_to_square(c)
		if fr.x < 0 or IsoBoard.square_of(fr.x, fr.y) != sq:
			check(false, "iso roundtrip %d" % sq)
			break
	check(true, "iso roundtrip all squares")
	var pv = game.board.piece_at(12)
	check(pv != null, "e2 piece exists")
	if pv:
		# a2 is the front-most file, so nothing can overlap its silhouette
		var head: Vector2 = IsoBoard.square_center(8) + Vector2(0, -46)
		check(game.board.pick_piece(head) == 8, "tap on pawn head picks a2")

	game._on_tile_pressed(12, -1)
	await process_frame
	check(game.selected == 12, "select e2")
	check(game.selected_moves.size() == 2, "two pawn moves")

	game._on_tile_pressed(28, -1)
	await create_timer(0.9).timeout
	check(game.rules.piece_at(28) == ChessRules.PAWN, "e4 played")
	check(game.rules.history.size() == 1, "history 1")
	check(game.board.piece_at(28) != null, "e4 node exists")

	game._on_undo()
	await process_frame
	check(game.rules.history.is_empty(), "undo history empty")
	check(game.rules.piece_at(12) == ChessRules.PAWN, "undo e2 pawn")
	check(game.board.piece_at(12) != null, "undo node e2")

	# capture flow
	game.rules.from_fen("4k3/8/8/3p4/4P3/8/8/4K3 w - - 0 1")
	game.rules.track_repetition = true
	game.board.sync(game.rules)
	game._update_hud()
	game._on_tile_pressed(28, -1)  # e4
	game._on_tile_pressed(35, -1)  # d5
	await create_timer(1.2).timeout
	check(game.rules.piece_at(35) == ChessRules.PAWN, "capture lands")
	check(game.board.piece_at(35) != null, "capture node moved")
	check(game.board.piece_at(28) == null, "capture origin empty")

	# promotion flow
	game.rules.from_fen("4k3/P7/8/8/8/8/8/4K3 w - - 0 1")
	game.rules.track_repetition = true
	game.board.sync(game.rules)
	game._update_hud()
	game._on_tile_pressed(48, -1)
	game._on_tile_pressed(56, -1)
	await process_frame
	check(game.promotion_box != null, "promotion dialog opens")
	var q := -1
	for m in game._promo_options:
		if ChessRules.m_promo(m) == ChessRules.QUEEN:
			q = m
	check(q != -1, "queen option exists")
	game._on_promotion_choice(q)
	await create_timer(1.0).timeout
	check(game.rules.piece_at(56) == ChessRules.QUEEN, "promoted queen on a8")
	check(game.board.piece_at(56) != null, "promotion node exists")

	# castling flow
	game.finished = false
	game.busy = false
	game.rules.from_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
	game.rules.track_repetition = true
	game.move_texts.clear()
	game.board.sync(game.rules)
	game._update_hud()
	game._on_tile_pressed(4, -1)
	game._on_tile_pressed(6, -1)
	await create_timer(1.0).timeout
	check(game.rules.piece_at(6) == ChessRules.KING, "castle king g1")
	check(game.rules.piece_at(5) == ChessRules.ROOK, "castle rook f1")
	check(game.board.piece_at(6) != null and game.board.piece_at(5) != null, "castle nodes exist")

	# en passant flow
	game.finished = false
	game.busy = false
	game.rules.from_fen("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1")
	game.rules.track_repetition = true
	game.board.sync(game.rules)
	game._update_hud()
	game._on_tile_pressed(36, -1)
	game._on_tile_pressed(43, -1)
	await create_timer(1.1).timeout
	check(game.rules.piece_at(43) == ChessRules.PAWN, "ep pawn on d6")
	check(game.rules.piece_at(35) == 0, "ep victim removed")
	check(game.board.piece_at(43) != null, "ep node on d6")

	# mate flow
	game.finished = false
	game.busy = false
	game.rules.from_fen("6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1")
	game.rules.track_repetition = true
	game.board.sync(game.rules)
	game._update_hud()
	game._on_tile_pressed(0, -1)
	game._on_tile_pressed(56, -1)
	await create_timer(1.3).timeout
	check(game.finished, "mate ends match")
	check(game.overlay != null, "result overlay shown")

	print("FLOW: ", "PASS" if fails == 0 else "FAIL (%d)" % fails)
	quit(0 if fails == 0 else 1)
