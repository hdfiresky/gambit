extends SceneTree
## AI smoke test: run `godot --headless --path . --script res://tests/test_ai.gd`

const Rules = preload("res://scripts/chess/rules.gd")
const AI = preload("res://scripts/chess/ai.gd")


func _init() -> void:
	var failures := 0

	var mate = Rules.new()
	mate.from_fen("6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1")
	var ai = AI.new()
	var t0 := Time.get_ticks_msec()
	var m: int = ai.choose_move(mate, 2)
	var dt := Time.get_ticks_msec() - t0
	print("mate choice: ", mate.move_san(m), " in ", dt, "ms nodes=", ai.nodes)
	if m == -1 or mate.move_san(m) != "Ra8#":
		failures += 1
		print("FAIL mate-in-one not found")

	var game = Rules.new()
	var total := 0
	var moves := 0
	for i in 24:
		var s: Dictionary = game.status()
		if s["over"]:
			print("game ended early: ", s["reason"])
			break
		var a = AI.new()
		var t1 := Time.get_ticks_msec()
		var mv: int = a.choose_move(game, 2)
		var el := Time.get_ticks_msec() - t1
		total += el
		moves += 1
		if mv == -1 or game.find_legal(ChessRules.m_from(mv), ChessRules.m_to(mv), ChessRules.m_promo(mv)) == -1:
			failures += 1
			print("FAIL illegal ai move at ply ", i)
			break
		game.make_move(mv)
		print(i + 1, ". ", game.history[-1]["piece"], " ", game.square_name(ChessRules.m_from(mv)), "-", game.square_name(ChessRules.m_to(mv)), "  ", el, "ms")
	print("AI avg ms: ", total / maxi(1, moves), " over ", moves, " moves")
	print("AI TEST: ", "PASS" if failures == 0 else "FAIL")
	quit(0 if failures == 0 else 1)
