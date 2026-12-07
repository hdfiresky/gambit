class_name ChessRules
extends RefCounted
## Complete chess rules: legal moves, castling, en passant, promotion,
## check/checkmate/stalemate, threefold repetition, fifty-move rule.
##
## Board is 64 ints, index = rank * 8 + file (a1 = 0). White pieces are
## positive (1 pawn .. 6 king), black negative. A move is packed into one int:
##   bits 0-5 from, 6-11 to, 12-14 promotion piece, 15+ flags.
## Flags: 1 en passant, 2 castle, 4 double pawn push.

const PAWN := 1
const KNIGHT := 2
const BISHOP := 3
const ROOK := 4
const QUEEN := 5
const KING := 6

const WHITE := 1
const BLACK := -1

const CASTLE_WK := 1
const CASTLE_WQ := 2
const CASTLE_BK := 4
const CASTLE_BQ := 8

const FLAG_EP := 1
const FLAG_CASTLE := 2
const FLAG_DOUBLE := 4

const KN_DF: Array[int] = [1, 2, 2, 1, -1, -2, -2, -1]
const KN_DR: Array[int] = [2, 1, -1, -2, -2, -1, 1, 2]
const K_DF: Array[int] = [1, 1, 0, -1, -1, -1, 0, 1]
const K_DR: Array[int] = [0, 1, 1, 1, 0, -1, -1, -1]
const B_DF: Array[int] = [1, 1, -1, -1]
const B_DR: Array[int] = [1, -1, 1, -1]
const R_DF: Array[int] = [1, -1, 0, 0]
const R_DR: Array[int] = [0, 0, 1, -1]

var board := PackedInt32Array()
var turn := WHITE
var castling := 0
var ep_square := -1
var halfmove := 0
var fullmove := 1
var king_sq := [-1, -1]
var history: Array[Dictionary] = []
var keys: Array[String] = []
var track_repetition := true


func _init() -> void:
	board.resize(64)
	setup_initial()


func setup_initial() -> void:
	board.fill(0)
	var back := [ROOK, KNIGHT, BISHOP, QUEEN, KING, BISHOP, KNIGHT, ROOK]
	for f in 8:
		board[f] = back[f]
		board[8 + f] = PAWN
		board[48 + f] = -PAWN
		board[56 + f] = -back[f]
	turn = WHITE
	castling = CASTLE_WK | CASTLE_WQ | CASTLE_BK | CASTLE_BQ
	ep_square = -1
	halfmove = 0
	fullmove = 1
	king_sq = [4, 60]
	history.clear()
	keys.clear()
	keys.append(position_key())


func clone() -> ChessRules:
	var r = get_script().new()
	r.board = board.duplicate()
	r.turn = turn
	r.castling = castling
	r.ep_square = ep_square
	r.halfmove = halfmove
	r.fullmove = fullmove
	r.king_sq = king_sq.duplicate()
	r.track_repetition = false
	return r


# ---------------------------------------------------------------------------
# move encoding


static func enc(from_sq: int, to_sq: int, promo: int = 0, flags: int = 0) -> int:
	return from_sq | (to_sq << 6) | (promo << 12) | (flags << 15)


static func m_from(m: int) -> int:
	return m & 63


static func m_to(m: int) -> int:
	return (m >> 6) & 63


static func m_promo(m: int) -> int:
	return (m >> 12) & 7


static func m_flags(m: int) -> int:
	return m >> 15


static func side_of_piece(p: int) -> int:
	return 1 if p > 0 else (-1 if p < 0 else 0)


# ---------------------------------------------------------------------------
# queries


func piece_at(sq: int) -> int:
	return board[sq]


func side_to_move() -> int:
	return turn


func in_check(side: int) -> bool:
	var k: int = king_sq[0 if side == WHITE else 1]
	return k >= 0 and is_square_attacked(k, -side)


func is_square_attacked(sq: int, by_side: int) -> bool:
	var f := sq & 7
	var r := sq >> 3

	# pawns
	var pr := r - by_side
	if pr >= 0 and pr < 8:
		for df in [-1, 1]:
			var pf: int = f + df
			if pf >= 0 and pf < 8 and board[pr * 8 + pf] == PAWN * by_side:
				return true

	# knights
	for i in 8:
		var nf := f + KN_DF[i]
		var nr := r + KN_DR[i]
		if nf >= 0 and nf < 8 and nr >= 0 and nr < 8:
			if board[nr * 8 + nf] == KNIGHT * by_side:
				return true

	# king
	for i in 8:
		var kf := f + K_DF[i]
		var kr := r + K_DR[i]
		if kf >= 0 and kf < 8 and kr >= 0 and kr < 8:
			if board[kr * 8 + kf] == KING * by_side:
				return true

	# bishops / queens
	for i in 4:
		var bf := f + B_DF[i]
		var br := r + B_DR[i]
		while bf >= 0 and bf < 8 and br >= 0 and br < 8:
			var p := board[br * 8 + bf]
			if p != 0:
				if p == BISHOP * by_side or p == QUEEN * by_side:
					return true
				break
			bf += B_DF[i]
			br += B_DR[i]

	# rooks / queens
	for i in 4:
		var rf := f + R_DF[i]
		var rr := r + R_DR[i]
		while rf >= 0 and rf < 8 and rr >= 0 and rr < 8:
			var p := board[rr * 8 + rf]
			if p != 0:
				if p == ROOK * by_side or p == QUEEN * by_side:
					return true
				break
			rf += R_DF[i]
			rr += R_DR[i]
	return false


# ---------------------------------------------------------------------------
# generation


func _add_pawn_moves(out: Array, from_sq: int, to_sq: int, promo_rank: int, flags: int = 0) -> void:
	var nr := to_sq >> 3
	if nr == promo_rank:
		out.append(enc(from_sq, to_sq, QUEEN, flags))
		out.append(enc(from_sq, to_sq, ROOK, flags))
		out.append(enc(from_sq, to_sq, BISHOP, flags))
		out.append(enc(from_sq, to_sq, KNIGHT, flags))
	else:
		out.append(enc(from_sq, to_sq, 0, flags))


func generate_pseudo(for_side: int = 0) -> Array:
	var side := turn if for_side == 0 else for_side
	var out: Array = []
	var dir := 8 * side
	var start_rank := 1 if side == WHITE else 6
	var promo_rank := 7 if side == WHITE else 0

	for sq in 64:
		var p: int = board[sq]
		if p == 0 or (p > 0) != (side > 0):
			continue
		var t := absi(p)
		var f := sq & 7
		var r := sq >> 3

		if t == PAWN:
			var nr := r + side
			if nr >= 0 and nr < 8:
				var one := nr * 8 + f
				if board[one] == 0:
					_add_pawn_moves(out, sq, one, promo_rank)
					if r == start_rank:
						var two := (r + 2 * side) * 8 + f
						if board[two] == 0:
							out.append(enc(sq, two, 0, FLAG_DOUBLE))
				for df in [-1, 1]:
					var nf: int = f + df
					if nf < 0 or nf > 7:
						continue
					var tgt: int = nr * 8 + nf
					var q: int = board[tgt]
					if q != 0 and (q > 0) != (side > 0):
						_add_pawn_moves(out, sq, tgt, promo_rank)
					elif tgt == ep_square:
						out.append(enc(sq, tgt, 0, FLAG_EP))
		elif t == KNIGHT:
			for i in 8:
				var nf := f + KN_DF[i]
				var nr2 := r + KN_DR[i]
				if nf < 0 or nf > 7 or nr2 < 0 or nr2 > 7:
					continue
				var q := board[nr2 * 8 + nf]
				if q == 0 or (q > 0) != (side > 0):
					out.append(enc(sq, nr2 * 8 + nf))
		elif t == BISHOP or t == ROOK or t == QUEEN:
			var dirs: Array = []
			if t == BISHOP or t == QUEEN:
				for i in 4:
					dirs.append(Vector2i(B_DF[i], B_DR[i]))
			if t == ROOK or t == QUEEN:
				for i in 4:
					dirs.append(Vector2i(R_DF[i], R_DR[i]))
			for d in dirs:
				var nf2: int = f + d.x
				var nr3: int = r + d.y
				while nf2 >= 0 and nf2 < 8 and nr3 >= 0 and nr3 < 8:
					var q2 := board[nr3 * 8 + nf2]
					if q2 == 0:
						out.append(enc(sq, nr3 * 8 + nf2))
					else:
						if (q2 > 0) != (side > 0):
							out.append(enc(sq, nr3 * 8 + nf2))
						break
					nf2 += d.x
					nr3 += d.y
		elif t == KING:
			for i in 8:
				var nf3 := f + K_DF[i]
				var nr4 := r + K_DR[i]
				if nf3 < 0 or nf3 > 7 or nr4 < 0 or nr4 > 7:
					continue
				var q3 := board[nr4 * 8 + nf3]
				if q3 == 0 or (q3 > 0) != (side > 0):
					out.append(enc(sq, nr4 * 8 + nf3))
			# castling
			if side == WHITE and r == 0 and f == 4:
				if (castling & CASTLE_WK) and board[5] == 0 and board[6] == 0 \
						and board[7] == ROOK and not is_square_attacked(4, BLACK) \
						and not is_square_attacked(5, BLACK) and not is_square_attacked(6, BLACK):
					out.append(enc(4, 6, 0, FLAG_CASTLE))
				if (castling & CASTLE_WQ) and board[3] == 0 and board[2] == 0 and board[1] == 0 \
						and board[0] == ROOK and not is_square_attacked(4, BLACK) \
						and not is_square_attacked(3, BLACK) and not is_square_attacked(2, BLACK):
					out.append(enc(4, 2, 0, FLAG_CASTLE))
			elif side == BLACK and r == 7 and f == 4:
				if (castling & CASTLE_BK) and board[61] == 0 and board[62] == 0 \
						and board[63] == -ROOK and not is_square_attacked(60, WHITE) \
						and not is_square_attacked(61, WHITE) and not is_square_attacked(62, WHITE):
					out.append(enc(60, 62, 0, FLAG_CASTLE))
				if (castling & CASTLE_BQ) and board[59] == 0 and board[58] == 0 and board[57] == 0 \
						and board[56] == -ROOK and not is_square_attacked(60, WHITE) \
						and not is_square_attacked(59, WHITE) and not is_square_attacked(58, WHITE):
					out.append(enc(60, 58, 0, FLAG_CASTLE))
	return out


func legal_moves() -> Array:
	var out: Array = []
	for m in generate_pseudo():
		var u := _apply(m)
		if not in_check(-turn):
			# after _apply, turn has flipped: the mover is -turn
			out.append(m)
		_revert(u)
	return out


func has_legal_moves() -> bool:
	for m in generate_pseudo():
		var u := _apply(m)
		var legal := not in_check(-turn)
		_revert(u)
		if legal:
			return true
	return false


# ---------------------------------------------------------------------------
# apply / revert


func _apply(m: int) -> Dictionary:
	var from_sq := m_from(m)
	var to_sq := m_to(m)
	var promo := m_promo(m)
	var flags := m_flags(m)
	var piece: int = board[from_sq]
	var captured: int = board[to_sq]
	var side := 1 if piece > 0 else -1

	var u := {
		"from": from_sq, "to": to_sq, "piece": piece, "captured": captured,
		"promo": promo, "flags": flags, "castling": castling, "ep": ep_square,
		"half": halfmove, "full": fullmove, "turn": turn,
		"kw": king_sq[0], "kb": king_sq[1],
	}

	board[to_sq] = piece
	board[from_sq] = 0

	if flags & FLAG_EP:
		var cap_sq := to_sq - 8 * side
		captured = board[cap_sq]
		u["captured"] = captured
		u["ep_cap_sq"] = cap_sq
		board[cap_sq] = 0

	if flags & FLAG_CASTLE:
		if to_sq > from_sq:
			board[from_sq + 1] = board[from_sq + 3]
			board[from_sq + 3] = 0
		else:
			board[from_sq - 1] = board[from_sq - 4]
			board[from_sq - 4] = 0

	if promo != 0:
		board[to_sq] = promo * side

	if absi(piece) == KING:
		king_sq[0 if side == WHITE else 1] = to_sq
		if side == WHITE:
			castling &= ~(CASTLE_WK | CASTLE_WQ)
		else:
			castling &= ~(CASTLE_BK | CASTLE_BQ)

	# rook/king moves and rook captures clear rights
	if from_sq == 0 or to_sq == 0:
		castling &= ~CASTLE_WQ
	if from_sq == 7 or to_sq == 7:
		castling &= ~CASTLE_WK
	if from_sq == 56 or to_sq == 56:
		castling &= ~CASTLE_BQ
	if from_sq == 63 or to_sq == 63:
		castling &= ~CASTLE_BK

	if (flags & FLAG_DOUBLE) and absi(piece) == PAWN:
		ep_square = from_sq + 8 * side
	else:
		ep_square = -1

	if absi(piece) == PAWN or captured != 0:
		halfmove = 0
	else:
		halfmove += 1
	if side == BLACK:
		fullmove += 1
	turn = -turn
	return u


func _revert(u: Dictionary) -> void:
	turn = u["turn"]
	castling = u["castling"]
	ep_square = u["ep"]
	halfmove = u["half"]
	fullmove = u["full"]
	king_sq[0] = u["kw"]
	king_sq[1] = u["kb"]

	var from_sq: int = u["from"]
	var to_sq: int = u["to"]
	var piece: int = u["piece"]
	var promo: int = u["promo"]
	var flags: int = u["flags"]

	board[from_sq] = piece
	board[to_sq] = u["captured"]

	if flags & FLAG_EP:
		board[to_sq] = 0
		board[u["ep_cap_sq"]] = u["captured"]

	if flags & FLAG_CASTLE:
		if to_sq > from_sq:
			board[from_sq + 3] = board[from_sq + 1]
			board[from_sq + 1] = 0
		else:
			board[from_sq - 4] = board[from_sq - 1]
			board[from_sq - 1] = 0


func make_move(m: int) -> Dictionary:
	var u := _apply(m)
	history.append(u)
	if track_repetition:
		keys.append(position_key())
	return u


func undo_move() -> void:
	if history.is_empty():
		return
	var u: Dictionary = history.pop_back()
	if track_repetition and not keys.is_empty():
		keys.pop_back()
	_revert(u)


func apply(m: int) -> Dictionary:
	return make_move(m)


# ---------------------------------------------------------------------------
# status


func insufficient_material() -> bool:
	var white_minors := 0
	var black_minors := 0
	var white_bishops := 0
	var black_bishops := 0
	for sq in 64:
		var p: int = board[sq]
		var t := absi(p)
		if t == PAWN or t == ROOK or t == QUEEN:
			return false
		if t == BISHOP:
			if p > 0:
				white_minors += 1
				white_bishops += 1
			else:
				black_minors += 1
				black_bishops += 1
		elif t == KNIGHT:
			if p > 0:
				white_minors += 1
			else:
				black_minors += 1
	if white_minors == 0 and black_minors == 0:
		return true
	if white_minors == 0 and black_minors == 1:
		return true
	if black_minors == 0 and white_minors == 1:
		return true
	if white_minors == 1 and black_minors == 1 and white_bishops == 1 and black_bishops == 1:
		# opposite-coloured bishops cannot force mate; same-coloured bishops cannot mate.
		return true
	return false


func is_threefold() -> bool:
	if keys.is_empty():
		return false
	var key := position_key()
	var count := 0
	for k in keys:
		if k == key:
			count += 1
			if count >= 3:
				return true
	return false


func status() -> Dictionary:
	var moves := legal_moves()
	var check := in_check(turn)
	if moves.is_empty():
		if check:
			return {"over": true, "reason": "checkmate", "winner": -turn, "check": true}
		return {"over": true, "reason": "stalemate", "winner": 0, "check": false}
	if halfmove >= 100:
		return {"over": true, "reason": "fifty", "winner": 0, "check": check}
	if track_repetition and is_threefold():
		return {"over": true, "reason": "repetition", "winner": 0, "check": check}
	if insufficient_material():
		return {"over": true, "reason": "material", "winner": 0, "check": check}
	return {"over": false, "reason": "", "winner": 0, "check": check}


func position_key() -> String:
	var parts := PackedStringArray()
	for p in board:
		parts.append(str(p))
	parts.append("|%d|%d|%d" % [turn, castling, ep_square])
	return " ".join(parts)


# ---------------------------------------------------------------------------
# notation


func file_char(f: int) -> String:
	return String.chr(97 + f)


func square_name(sq: int) -> String:
	return file_char(sq & 7) + str((sq >> 3) + 1)


func move_san(m: int) -> String:
	if m < 0:
		return ""
	var from_sq := m_from(m)
	var to_sq := m_to(m)
	var promo := m_promo(m)
	var flags := m_flags(m)
	var piece: int = board[from_sq]
	var t := absi(piece)
	if t == 0:
		return ""

	if flags & FLAG_CASTLE:
		var base := "O-O" if to_sq > from_sq else "O-O-O"
		return base + _san_suffix(m)

	var capture := board[to_sq] != 0 or (flags & FLAG_EP) != 0
	var text := ""
	if t == PAWN:
		if capture:
			text = file_char(from_sq & 7) + "x"
	else:
		text = ["", "P", "N", "B", "R", "Q", "K"][t]
		if capture:
			# disambiguation only when another same-type piece can capture here
			var others := _disambiguate(m, t, to_sq)
			if others != "":
				text += others
			text += "x"
		elif _disambiguate(m, t, to_sq) != "":
			text += _disambiguate(m, t, to_sq)
	text += square_name(to_sq)
	if promo != 0:
		text += "=" + ["", "P", "N", "B", "R", "Q", "K"][promo]
	text += _san_suffix(m)
	return text


func _disambiguate(m: int, t: int, to_sq: int) -> String:
	var from_sq := m_from(m)
	var same_file := false
	var same_rank := false
	var needed := false
	for other in legal_moves():
		if other == m:
			continue
		if m_to(other) != to_sq:
			continue
		var op: int = board[m_from(other)]
		if absi(op) != t:
			continue
		if (op > 0) != (board[from_sq] > 0):
			continue
		needed = true
		if (m_from(other) & 7) == (from_sq & 7):
			same_file = true
		if (m_from(other) >> 3) == (from_sq >> 3):
			same_rank = true
	if not needed:
		return ""
	if not same_file:
		return file_char(from_sq & 7)
	if not same_rank:
		return str((from_sq >> 3) + 1)
	return square_name(from_sq)


func _san_suffix(m: int) -> String:
	var u := _apply(m)
	var opp := turn
	var check := in_check(opp)
	var mate := check and not has_legal_moves()
	_revert(u)
	if mate:
		return "#"
	if check:
		return "+"
	return ""


# ---------------------------------------------------------------------------
# move description for the UI


func describe(m: int) -> Dictionary:
	var from_sq := m_from(m)
	var to_sq := m_to(m)
	var flags := m_flags(m)
	var p: int = board[from_sq]
	var cap: int = board[to_sq]
	if flags & FLAG_EP:
		cap = PAWN * (1 if p > 0 else -1)
	return {
		"from": from_sq,
		"to": to_sq,
		"piece": p,
		"captured": cap,
		"promo": m_promo(m),
		"castle": (flags & FLAG_CASTLE) != 0,
		"ep": (flags & FLAG_EP) != 0,
		"double": (flags & FLAG_DOUBLE) != 0,
	}


func find_legal(from_sq: int, to_sq: int, promo: int = 0) -> int:
	for m in legal_moves():
		if m_from(m) == from_sq and m_to(m) == to_sq:
			if promo == 0 or m_promo(m) == promo:
				return m
	return -1


func moves_from(sq: int) -> Array:
	var out: Array = []
	for m in legal_moves():
		if m_from(m) == sq:
			out.append(m)
	return out


# ---------------------------------------------------------------------------
# FEN (tests, debug)


func from_fen(fen: String) -> void:
	board.fill(0)
	king_sq = [-1, -1]
	var parts := fen.strip_edges().split(" ", false)
	var rows := parts[0].split("/")
	for i in 8:
		var r := 7 - i
		var f := 0
		for ch in rows[i]:
			if ch.is_valid_int():
				f += ch.to_int()
				continue
			var side := 1 if ch == ch.to_upper() else -1
			var t := "PNBRQK".find(ch.to_upper()) + 1
			var sq := r * 8 + f
			board[sq] = t * side
			if t == KING:
				king_sq[0 if side == WHITE else 1] = sq
			f += 1
	turn = WHITE if parts.size() < 2 or parts[1] == "w" else BLACK
	castling = 0
	if parts.size() > 2:
		if "K" in parts[2]: castling |= CASTLE_WK
		if "Q" in parts[2]: castling |= CASTLE_WQ
		if "k" in parts[2]: castling |= CASTLE_BK
		if "q" in parts[2]: castling |= CASTLE_BQ
	ep_square = -1
	if parts.size() > 3 and parts[3] != "-":
		ep_square = (parts[3].substr(1, 1).to_int() - 1) * 8 + (parts[3].unicode_at(0) - 97)
	halfmove = parts[4].to_int() if parts.size() > 4 else 0
	fullmove = parts[5].to_int() if parts.size() > 5 else 1
	history.clear()
	keys.clear()
	keys.append(position_key())


func to_fen() -> String:
	var rows := PackedStringArray()
	for r in range(7, -1, -1):
		var s := ""
		var empty := 0
		for f in 8:
			var p: int = board[r * 8 + f]
			if p == 0:
				empty += 1
				continue
			if empty > 0:
				s += str(empty)
				empty = 0
			s += "PNBRQK"[absi(p) - 1] if p > 0 else "pnbrqk"[absi(p) - 1]
		if empty > 0:
			s += str(empty)
		rows.append(s)
	var castle := ""
	if castling & CASTLE_WK: castle += "K"
	if castling & CASTLE_WQ: castle += "Q"
	if castling & CASTLE_BK: castle += "k"
	if castling & CASTLE_BQ: castle += "q"
	if castle == "": castle = "-"
	var ep := "-" if ep_square < 0 else square_name(ep_square)
	return "/".join(rows) + " %s %s %s %d %d" % [
		"w" if turn == WHITE else "b", castle, ep, halfmove, fullmove]


func perft(depth: int) -> int:
	if depth == 0:
		return 1
	var n := 0
	for m in generate_pseudo():
		var u := _apply(m)
		if not in_check(-turn):
			n += perft(depth - 1)
		_revert(u)
	return n
