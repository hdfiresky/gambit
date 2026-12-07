extends SceneTree
## Headless rules tests: run `godot --headless --path . --script res://tests/run_tests.gd`

const Rules = preload("res://scripts/chess/rules.gd")

var failures := 0
var checks := 0


func ok(cond: bool, label: String) -> void:
	checks += 1
	if not cond:
		failures += 1
		print("FAIL ", label)


func eq(a, b, label: String) -> void:
	checks += 1
	if a != b:
		failures += 1
		print("FAIL ", label, "  got=", a, " want=", b)


func _init() -> void:
	test_perft()
	test_castling()
	test_en_passant()
	test_promotion()
	test_status()
	test_san()
	test_undo()
	print("TESTS: %d checks, %d failures" % [checks, failures])
	quit(0 if failures == 0 else 1)


func test_perft() -> void:
	var r = Rules.new()
	eq(r.perft(1), 20, "perft start 1")
	eq(r.perft(2), 400, "perft start 2")
	eq(r.perft(3), 8902, "perft start 3")

	r.from_fen("r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1")
	eq(r.perft(1), 48, "perft kiwipete 1")
	eq(r.perft(2), 2039, "perft kiwipete 2")

	r.from_fen("8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1")
	eq(r.perft(1), 14, "perft pos3 1")
	eq(r.perft(2), 191, "perft pos3 2")


func test_castling() -> void:
	var r = Rules.new()
	r.from_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
	var m: int = r.find_legal(4, 6)
	ok(m != -1, "white king side castle exists")
	r.make_move(m)
	eq(r.piece_at(6), Rules.KING, "king on g1")
	eq(r.piece_at(5), Rules.ROOK, "rook on f1")
	eq(r.piece_at(7), 0, "h1 empty")
	r.undo_move()
	eq(r.to_fen(), "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1", "undo castle restores fen")

	var block = Rules.new()
	block.from_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
	block.board[5] = Rules.KNIGHT
	eq(block.find_legal(4, 6), -1, "castle blocked")
	block.board[5] = 0
	block.board[6] = -Rules.ROOK
	eq(block.find_legal(4, 6), -1, "castle through attacked square")


func test_en_passant() -> void:
	var r = Rules.new()
	r.from_fen("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1")
	var m: int = r.find_legal(36, 43)
	ok(m != -1, "ep move exists")
	r.make_move(m)
	eq(r.piece_at(43), Rules.PAWN, "pawn landed on d6")
	eq(r.piece_at(35), 0, "captured pawn removed")
	r.undo_move()
	eq(r.to_fen(), "4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1", "undo ep restores position")


func test_promotion() -> void:
	var r = Rules.new()
	r.from_fen("4k3/P7/8/8/8/8/8/4K3 w - - 0 1")
	var m: int = r.find_legal(48, 56, Rules.QUEEN)
	ok(m != -1, "promotion move exists")
	r.make_move(m)
	eq(r.piece_at(56), Rules.QUEEN, "promoted to queen")
	r.undo_move()
	eq(r.piece_at(48), Rules.PAWN, "undo promotion restores pawn")
	eq(r.piece_at(56), 0, "promotion square cleared")


func test_status() -> void:
	var r = Rules.new()
	# Fool's mate, white to move and mated
	r.from_fen("rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3")
	var s: Dictionary = r.status()
	ok(s["over"], "checkmate ends game")
	eq(s["reason"], "checkmate", "checkmate reason")
	eq(s["winner"], Rules.BLACK, "black wins")

	var stale = Rules.new()
	stale.from_fen("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")
	var st: Dictionary = stale.status()
	ok(st["over"], "stalemate ends game")
	eq(st["reason"], "stalemate", "stalemate reason")
	eq(st["winner"], 0, "stalemate draw")

	var mate_in_one = Rules.new()
	mate_in_one.from_fen("6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1")
	var m: int = mate_in_one.find_legal(0, 56) # a1-a8
	ok(m != -1, "back rank mate move exists")
	eq(mate_in_one.move_san(m), "Ra8#", "san includes mate")


func test_san() -> void:
	var r = Rules.new()
	var m: int = r.find_legal(12, 28) # e2-e4
	eq(r.move_san(m), "e4", "san e4")
	r.make_move(m)
	var n: int = r.find_legal(62, 45) # g8-f6
	eq(r.move_san(n), "Nf6", "san Nf6")

	var castle = Rules.new()
	castle.from_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
	eq(castle.move_san(castle.find_legal(4, 6)), "O-O", "san castle")
	eq(castle.move_san(castle.find_legal(4, 2)), "O-O-O", "san queenside castle")

	var promo = Rules.new()
	promo.from_fen("4k3/P7/8/8/8/8/8/4K3 w - - 0 1")
	eq(promo.move_san(promo.find_legal(48, 56, Rules.QUEEN)), "a8=Q+", "san promotion with check")


func test_undo() -> void:
	var r = Rules.new()
	var start := r.to_fen()
	for i in 20:
		var moves := r.legal_moves()
		if moves.is_empty():
			break
		r.make_move(moves[(i * 7) % moves.size()])
	while not r.history.is_empty():
		r.undo_move()
	eq(r.to_fen(), start, "undo all restores start")
	eq(r.board, Rules.new().board, "undo all restores board")
