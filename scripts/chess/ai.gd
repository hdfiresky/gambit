class_name ChessAI
extends RefCounted
## Negamax + alpha-beta with quiescence, MVV-LVA ordering and iterative
## deepening under a time budget. Three levels map to depth and search time.

const Rules = preload("res://scripts/chess/rules.gd")

const INF := 1000000
const MATE := 900000

const VALUE: Array[int] = [0, 100, 320, 330, 500, 900, 20000]

# Piece-square tables, written with a1 at index 0 (rank 1 first).
const PST_PAWN: Array[int] = [
	0, 0, 0, 0, 0, 0, 0, 0,
	5, 10, 10, -20, -20, 10, 10, 5,
	5, -5, -10, 0, 0, -10, -5, 5,
	0, 0, 0, 20, 20, 0, 0, 0,
	5, 5, 10, 25, 25, 10, 5, 5,
	10, 10, 20, 30, 30, 20, 10, 10,
	50, 50, 50, 50, 50, 50, 50, 50,
	0, 0, 0, 0, 0, 0, 0, 0,
]
const PST_KNIGHT: Array[int] = [
	-50, -40, -30, -30, -30, -30, -40, -50,
	-40, -20, 0, 5, 5, 0, -20, -40,
	-30, 5, 10, 15, 15, 10, 5, -30,
	-30, 0, 15, 20, 20, 15, 0, -30,
	-30, 5, 15, 20, 20, 15, 5, -30,
	-30, 0, 10, 15, 15, 10, 0, -30,
	-40, -20, 0, 0, 0, 0, -20, -40,
	-50, -40, -30, -30, -30, -30, -40, -50,
]
const PST_BISHOP: Array[int] = [
	-20, -10, -10, -10, -10, -10, -10, -20,
	-10, 5, 0, 0, 0, 0, 5, -10,
	-10, 10, 10, 10, 10, 10, 10, -10,
	-10, 0, 10, 10, 10, 10, 0, -10,
	-10, 5, 5, 10, 10, 5, 5, -10,
	-10, 0, 5, 10, 10, 5, 0, -10,
	-10, 0, 0, 0, 0, 0, 0, -10,
	-20, -10, -10, -10, -10, -10, -10, -20,
]
const PST_ROOK: Array[int] = [
	0, 0, 0, 5, 5, 0, 0, 0,
	-5, 0, 0, 0, 0, 0, 0, -5,
	-5, 0, 0, 0, 0, 0, 0, -5,
	-5, 0, 0, 0, 0, 0, 0, -5,
	-5, 0, 0, 0, 0, 0, 0, -5,
	-5, 0, 0, 0, 0, 0, 0, -5,
	5, 10, 10, 10, 10, 10, 10, 5,
	0, 0, 0, 5, 5, 0, 0, 0,
]
const PST_QUEEN: Array[int] = [
	-20, -10, -10, -5, -5, -10, -10, -20,
	-10, 0, 5, 0, 0, 0, 0, -10,
	-10, 5, 5, 5, 5, 5, 0, -10,
	0, 0, 5, 5, 5, 5, 0, -5,
	-5, 0, 5, 5, 5, 5, 0, -5,
	-10, 0, 5, 5, 5, 5, 0, -10,
	-10, 0, 0, 0, 0, 0, 0, -10,
	-20, -10, -10, -5, -5, -10, -10, -20,
]
const PST_KING: Array[int] = [
	20, 30, 10, 0, 0, 10, 30, 20,
	20, 20, 0, 0, 0, 0, 20, 20,
	-10, -20, -20, -20, -20, -20, -20, -10,
	-20, -30, -30, -40, -40, -30, -30, -20,
	-30, -40, -40, -50, -50, -40, -40, -30,
	-30, -40, -40, -50, -50, -40, -40, -30,
	-30, -40, -40, -50, -50, -40, -40, -30,
	-30, -40, -40, -50, -50, -40, -40, -30,
]

var rules: ChessRules
var nodes := 0
var _deadline := 0
var _aborted := false


func choose_move(state: ChessRules, level: int = 2) -> int:
	rules = state.clone()
	rules.track_repetition = false
	var max_depth: int = [0, 1, 3, 4][clampi(level, 1, 3)]
	var budget_ms: int = [0, 260, 850, 1900][clampi(level, 1, 3)]
	_deadline = Time.get_ticks_msec() + budget_ms
	_aborted = false
	nodes = 0

	var root_moves := rules.legal_moves()
	if root_moves.is_empty():
		return -1
	_order(root_moves)

	var best_move: int = root_moves[0]
	var best_score := -INF
	var completed: Array = []

	for depth in range(1, max_depth + 1):
		var alpha := -INF
		var beta := INF
		var local_best: int = -1
		var local_score := -INF
		var scores: Array = []
		for m in root_moves:
			var u := rules._apply(m)
			var score := -_negamax(depth - 1, -beta, -alpha, 1)
			rules._revert(u)
			if _aborted:
				break
			scores.append({"move": m, "score": score})
			if OS.get_environment("GAMBIT_DEBUG") == "1":
				print("d", depth, " root ", rules.move_san(m), " = ", score)
			if score > local_score:
				local_score = score
				local_best = m
			if score > alpha:
				alpha = score
		if _aborted:
			break
		if local_best != -1:
			best_move = local_best
			best_score = local_score
			completed = scores
		if OS.get_environment("GAMBIT_DEBUG") == "1":
			print("depth ", depth, " best ", rules.move_san(best_move), " = ", best_score, " aborted=", _aborted)

	if completed.is_empty():
		return best_move

	var slack: int = [0, 45, 18, 0][clampi(level, 1, 3)]
	var pool: Array = []
	for entry in completed:
		if entry["score"] >= best_score - slack:
			pool.append(entry["move"])
	if pool.is_empty():
		pool.append(best_move)
	return pool[randi() % pool.size()]


func _negamax(depth: int, alpha: int, beta: int, ply: int) -> int:
	nodes += 1
	if (nodes & 1023) == 0 and Time.get_ticks_msec() > _deadline:
		_aborted = true
		return 0
	if _aborted:
		return 0

	if rules.halfmove >= 100:
		return 0
	if depth <= 0:
		return _quiesce(alpha, beta, ply, 0)

	var in_check := rules.in_check(rules.turn)
	if in_check and ply < 6:
		depth += 1

	var moves := rules.generate_pseudo()
	_order(moves)
	var best := -INF
	var legal := 0
	for m in moves:
		var u := rules._apply(m)
		if rules.in_check(-rules.turn):
			rules._revert(u)
			continue
		legal += 1
		var score := -_negamax(depth - 1, -beta, -alpha, ply + 1)
		rules._revert(u)
		if _aborted:
			return 0
		if score > best:
			best = score
		if score > alpha:
			alpha = score
		if alpha >= beta:
			break
	if legal == 0:
		if in_check:
			return -MATE + ply
		return 0
	return best


func _quiesce(alpha: int, beta: int, ply: int, qdepth: int) -> int:
	nodes += 1
	if (nodes & 1023) == 0 and Time.get_ticks_msec() > _deadline:
		_aborted = true
		return 0
	if _aborted:
		return 0
	var in_check := rules.in_check(rules.turn)
	var best := -INF
	if not in_check:
		best = _evaluate()
		if best >= beta:
			return best
		if best > alpha:
			alpha = best
	if qdepth >= 5:
		return best

	var moves := rules.generate_pseudo()
	var tactical: Array = []
	for m in moves:
		if in_check or rules.piece_at(ChessRules.m_to(m)) != 0 or (ChessRules.m_flags(m) & ChessRules.FLAG_EP) != 0 or ChessRules.m_promo(m) != 0:
			tactical.append(m)
	_order(tactical)
	var legal := 0
	for m in tactical:
		var u := rules._apply(m)
		if rules.in_check(-rules.turn):
			rules._revert(u)
			continue
		legal += 1
		var score := -_quiesce(-beta, -alpha, ply + 1, qdepth + 1)
		rules._revert(u)
		if _aborted:
			return best
		if score > best:
			best = score
		if score > alpha:
			alpha = score
		if alpha >= beta:
			break
	if in_check and legal == 0:
		return -MATE + ply
	return best


func _evaluate() -> int:
	# positive is good for the side to move
	var white := 0
	var black := 0
	var wp := rules.board
	var bishops_w := 0
	var bishops_b := 0
	for sq in 64:
		var p: int = wp[sq]
		if p == 0:
			continue
		var t: int = absi(p)
		var idx: int = sq if p > 0 else (sq ^ 56)
		var pst := 0
		match t:
			ChessRules.PAWN: pst = PST_PAWN[idx]
			ChessRules.KNIGHT: pst = PST_KNIGHT[idx]
			ChessRules.BISHOP: pst = PST_BISHOP[idx]
			ChessRules.ROOK: pst = PST_ROOK[idx]
			ChessRules.QUEEN: pst = PST_QUEEN[idx]
			ChessRules.KING: pst = PST_KING[idx]
		var v := VALUE[t] + pst
		if p > 0:
			white += v
			if t == ChessRules.BISHOP:
				bishops_w += 1
		else:
			black += v
			if t == ChessRules.BISHOP:
				bishops_b += 1
	if bishops_w >= 2:
		white += 28
	if bishops_b >= 2:
		black += 28
	var score := white - black
	return score if rules.turn == ChessRules.WHITE else -score


func _order(moves: Array) -> void:
	var scored: Array = []
	for m in moves:
		var s := 0
		var to_sq := ChessRules.m_to(m)
		var cap := rules.piece_at(to_sq)
		if cap != 0:
			s += 10 * VALUE[absi(cap)] - VALUE[absi(rules.piece_at(ChessRules.m_from(m)))]
		if ChessRules.m_promo(m) != 0:
			s += VALUE[ChessRules.m_promo(m)] + 400
		if ChessRules.m_flags(m) & ChessRules.FLAG_EP:
			s += 150
		scored.append([s, m])
	scored.sort_custom(func(a, b): return a[0] > b[0])
	moves.clear()
	for entry in scored:
		moves.append(entry[1])
