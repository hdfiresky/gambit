"""Pieces lane B: bishop, queen, king - both courts.

Style anchor is the pawn in ``lanes/pieces_a.py``: 72x104, feet at y=96, anchor
(36, 98), upper-left light, two-step shading (ramp base + one light band + one
shadow band) and a single ink keyline. These are the court pieces, so they are
taller and read by crest and weapon:

    bishop  tall pointed mitre with a slit, long robe, orb-topped staff
    queen   tall multi-point crown, long hair, flowing gown, star sceptre
    king    broad cross-crown, heavy cape, great sword point-down, beard

Both courts share the same construction; only the palette and accents differ.
Rest-pose content stays inside x 8..63 and y 7..94 so no pose (lunge, swing,
bob, sink) can touch the canvas edge.
"""

from __future__ import annotations

from artkit import Art, Asset

from palette import FX_WHITE, INK, SHADOW, side_of
from piecekit import Pose, build_piece, dust, impact, limb, shards, slash
from registry import asset


# ---------------------------------------------------------------------------
# rig + shared bits


class _Rig:
    """Pose offsets: lunge, breathing, sink and a small lean shear."""

    __slots__ = ("ox", "oy", "lean")

    def __init__(self, pose: Pose) -> None:
        self.ox = pose.dx
        self.oy = pose.bob + pose.dy + pose.sink + (2 if pose.crouch > 0.5 else 0)
        self.lean = pose.lean

    def X(self, x: float, k: float = 0.0) -> int:
        return int(round(x + self.ox + self.lean * k))

    def Y(self, y: float) -> int:
        return int(round(y + self.oy))


def _sway(pose: Pose, amp: int = 1) -> int:
    """Cloth flutter for idle breathing and the move glide."""
    if pose.anim == "idle":
        return (0, amp, amp, 0)[pose.index % 4]
    if pose.anim == "move":
        return -2 * amp
    return 0


def _orb(brush, cx: int, cy: int, rr: int, G, FX) -> None:
    """Gold orb with a lit upper-left and a bright core."""
    brush.circle(cx, cy, rr, G[1])
    brush.circle(cx, cy, rr - 1, G[2])
    brush.pixel(cx - 1, cy - rr + 1, G[4])
    brush.pixel(cx - rr + 2, cy - 1, G[3])
    brush.rect(cx - 1, cy - 1, 2, 2, FX)


def _star(brush, cx: int, cy: int, rr: int, G, FX) -> None:
    """Four-point star gem for the queen's sceptre."""
    brush.poly(
        [
            (cx, cy - rr), (cx + 2, cy - 2), (cx + rr, cy), (cx + 2, cy + 2),
            (cx, cy + rr), (cx - 2, cy + 2), (cx - rr, cy), (cx - 2, cy - 2),
        ],
        G[2],
    )
    brush.poly([(cx, cy - rr), (cx + 1, cy - 1), (cx, cy + 1), (cx - 1, cy - 1)], G[3])
    brush.pixel(cx, cy, FX)
    brush.pixel(cx - 1, cy - 1, G[4])


def _rod(brush, bx: int, by: int, tx: int, ty: int, L, G) -> None:
    """Wood/staff shaft with a lit left edge and a gold ferrule."""
    brush.line(bx, by, tx, ty, L[1], 2)
    brush.line(bx - 1, by, tx - 1, ty, L[3], 1)
    brush.rect(bx - 1, round(by * 0.55 + ty * 0.45), 3, 2, G[2])


def _bolt(brush, x: int, y: int, vx: int, vy: int, color, length: int = 12) -> None:
    """Caster's energy bolt: a solid 2px core plus a bright head."""
    for k in range(length):
        px = x + round(vx * k)
        py = y + round(vy * k * 0.9)
        brush.pixel(px, py, color)
        brush.pixel(px + 1, py, color)
        brush.pixel(px, py + 1, color)
    tx = x + round(vx * (length - 1))
    ty = y + round(vy * (length - 1) * 0.9)
    impact(brush, tx, ty, 4, color)
    brush.rect(tx - 1, ty - 1, 2, 2, FX_WHITE)


def _death(a, r: _Rig, pose: Pose, color, cracks) -> None:
    """Flash, crack, shatter, fade - shared by all three pieces."""
    X, Y = r.X, r.Y
    fx = a["fx"]
    i = pose.index
    if i == 0:
        impact(fx, X(36), Y(58), 13, FX_WHITE)
    if i >= 1:
        for x0, y0, x1, y1, x2, y2 in cracks[: 1 + min(3, i)]:
            fx.polyline([(X(x0), Y(y0)), (X(x1), Y(y1)), (X(x2), Y(y2))], color, 1)
        fx.pixel(X(cracks[0][0]), Y(cracks[0][1]), FX_WHITE)
    if i >= 2:
        shards(fx, X(36), Y(60), 8 + i * 3, color, i)
    if i >= 3:
        dust(fx, X(36), Y(92), 18, color, 5)


def _strike(a, r: _Rig, pose: Pose, color, bolt: bool) -> None:
    """Attack crescent plus, for casters, a bolt out of the weapon head."""
    if pose.swing <= 0.45:
        return
    X, Y = r.X, r.Y
    fx = a["fx"]
    d = pose.dirname or "s"
    slash(fx, X(36), Y(57), d, 25, color, 2)
    if bolt:
        vx, vy = pose.dir
        _bolt(fx, X(36) + vx * 10, Y(50) + vy * 8, vx, vy, color, 11)


def _aura(a, r: _Rig, pose: Pose, color) -> None:
    """Move dust and the spawn ring."""
    X, Y = r.X, r.Y
    fx = a["fx"]
    if pose.anim == "move" and pose.index in (1, 4):
        dust(fx, X(36), Y(93), 16, color, 6)
    if pose.anim == "spawn":
        fx.ellipse(X(16), Y(90), 40, 8, f"{color}55")
        for k in range(pose.index + 2):
            fx.pixel(X(30 + k * 4), Y(88 - k * 4), color)


# ---------------------------------------------------------------------------
# bishop - tall mitre, long robe, orb staff, no shield


def _bishop_draw(side: str):
    S = side_of(side)
    P, P2 = S["plate"], S["plate2"]
    G, C, L, ST = S["gold"], S["cloth"], S["leather"], S["steel"]
    EYE, FX = S["eye"], S["fx"]

    def draw(a: Art, pose: Pose) -> None:
        r = _Rig(pose)
        X, Y = r.X, r.Y
        vx, vy = pose.dir
        sway = _sway(pose)

        # -- ground shadow -------------------------------------------------
        a["shadow"].ellipse(17, 89, 38, 9, SHADOW)

        # -- cape: mitre lappets framing the face ---------------------------
        cape = a["cape"]
        for m in (0, 1):
            mx = (lambda x: x) if m == 0 else (lambda x: 72 - x)
            cape.rect(X(mx(26), 2), Y(33), 4, 14, C[1])
            cape.rect(X(mx(26), 2), Y(33), 2, 14, C[2])
            cape.rect(X(mx(26), 2), Y(45), 4, 2, G[1])

        # -- body: boots, long robe, stole, cincture ------------------------
        body = a["body"]
        body.rect(X(23), Y(86), 11, 8, L[1])
        body.rect(X(38), Y(86), 11, 8, L[1])
        body.rect(X(23), Y(86), 4, 8, L[2])
        body.rect(X(38), Y(86), 4, 8, L[2])
        body.rect(X(21), Y(93), 15, 2, INK)
        body.rect(X(37), Y(93), 16, 2, INK)

        body.poly(
            [(X(27, 1), Y(46)), (X(45, 1), Y(46)), (X(49, 1), Y(58)),
             (X(54, 1), Y(78)), (X(55, 1), Y(88)), (X(17, 1), Y(88)),
             (X(18, 1), Y(78)), (X(23, 1), Y(58))], C[1]
        )
        body.poly(
            [(X(27, 1), Y(46)), (X(33, 1), Y(46)), (X(31, 1), Y(66)),
             (X(26, 1), Y(88)), (X(17, 1), Y(88)), (X(18, 1), Y(78)),
             (X(23, 1), Y(58))], C[2]
        )
        body.poly(
            [(X(42, 1), Y(46)), (X(45, 1), Y(46)), (X(49, 1), Y(58)),
             (X(54, 1), Y(78)), (X(55, 1), Y(88)), (X(47, 1), Y(88))], C[0]
        )
        for fx0, fy0, fx1, fy1, col in (
            (24, 62, 20, 86, C[0]), (29, 62, 27, 86, C[2]),
            (45, 62, 48, 86, C[0]), (39, 62, 38, 86, C[1]),
        ):
            body.line(X(fx0, 1), Y(fy0), X(fx1, 1), Y(fy1), col)
        body.rect(X(17, 1), Y(86), 39, 2, G[1])
        body.rect(X(18, 1), Y(86), 18, 1, G[3])
        # stole with two gold crosses
        body.rect(X(33, 1), Y(46), 6, 40, C[0])
        body.rect(X(32, 1), Y(46), 1, 40, G[1])
        body.rect(X(39, 1), Y(46), 1, 40, G[1])
        for cy in (68, 78):
            body.rect(X(34, 1), Y(cy), 4, 1, G[2])
            body.rect(X(35, 1), Y(cy - 2), 2, 5, G[2])
            body.pixel(X(35, 1), Y(cy - 2), G[3])

        # -- armour: chest, gorget, pauldrons, arms ------------------------
        armor = a["armor"]
        armor.rect(X(18), Y(52), 7, 12, P2[2])
        armor.rect(X(18), Y(52), 2, 12, P2[3])
        armor.rect(X(18), Y(61), 8, 3, P2[1])
        armor.poly(
            [(X(26, 2), Y(46)), (X(46, 2), Y(46)), (X(48, 2), Y(53)),
             (X(46, 2), Y(58)), (X(26, 2), Y(58)), (X(24, 2), Y(53))], P[2]
        )
        armor.poly(
            [(X(42, 2), Y(46)), (X(46, 2), Y(46)), (X(48, 2), Y(53)),
             (X(46, 2), Y(58)), (X(42, 2), Y(58))], P[1]
        )
        armor.rect(X(27, 2), Y(47), 13, 2, P[3])
        armor.rect(X(25, 2), Y(46), 20, 1, G[1])
        armor.rect(X(27, 2), Y(57), 15, 1, P[1])
        # pectoral cross
        armor.rect(X(35, 2), Y(49), 2, 7, G[2])
        armor.rect(X(32, 2), Y(51), 8, 2, G[2])
        armor.rect(X(35, 2), Y(49), 1, 7, G[3])
        armor.rect(X(32, 2), Y(51), 8, 1, G[3])
        armor.pixel(X(35, 2), Y(50), G[4])
        armor.rect(X(32, 2), Y(43), 8, 4, P[1])
        armor.rect(X(32, 2), Y(43), 8, 1, G[1])
        armor.pixel(X(34, 2), Y(45), G[0])
        armor.pixel(X(37, 2), Y(45), G[0])
        # pauldrons
        for px in (19, 40):
            armor.ellipse(X(px, 2), Y(45), 13, 9, P[2])
            armor.ellipse(X(px + 1, 2), Y(45), 10, 4, P[3])
            armor.rect(X(px, 2), Y(52), 12, 2, P[1])
            armor.rect(X(px + 1, 2), Y(53), 10, 1, G[1])
        # right arm out to the staff hand
        limb(armor, X(47, 2), Y(49), X(56, 2), Y(57), P2[2], 5)
        limb(armor, X(47, 2), Y(48), X(56, 2), Y(56), P2[3], 2)
        armor.rect(X(55, 2), Y(56), 4, 4, P2[3])
        armor.pixel(X(56, 2), Y(55), G[2])

        # -- head: masked face under a tall pointed mitre ------------------
        head = a["head"]
        head.rect(X(30, 3), Y(35), 12, 8, "#121018")
        head.rect(X(30, 3), Y(35), 12, 1, "#4a3846")
        head.rect(X(30, 3), Y(42), 12, 1, "#0c0a10")
        head.rect(X(35, 3), Y(36), 2, 6, P2[2])
        head.rect(X(32, 3), Y(37), 2, 2, EYE)
        head.rect(X(40, 3), Y(37), 2, 2, EYE)
        head.pixel(X(32, 3), Y(37), FX_WHITE)
        head.pixel(X(40, 3), Y(37), FX_WHITE)
        # mitre shell
        head.poly(
            [(X(36, 3), Y(9)), (X(41, 3), Y(14)), (X(45, 3), Y(21)),
             (X(48, 3), Y(27)), (X(48, 3), Y(31)), (X(24, 3), Y(31)),
             (X(24, 3), Y(27)), (X(27, 3), Y(21)), (X(31, 3), Y(14))], P[2]
        )
        head.poly(
            [(X(36, 3), Y(9)), (X(31, 3), Y(14)), (X(27, 3), Y(21)),
             (X(24, 3), Y(27)), (X(24, 3), Y(31)), (X(31, 3), Y(31)),
             (X(31, 3), Y(27)), (X(33, 3), Y(21)), (X(36, 3), Y(15))], P[3]
        )
        head.poly(
            [(X(41, 3), Y(15)), (X(45, 3), Y(22)), (X(48, 3), Y(28)),
             (X(48, 3), Y(31)), (X(42, 3), Y(31)), (X(41, 3), Y(26)),
             (X(39, 3), Y(19))], P[1]
        )
        head.polyline(
            [(X(35, 3), Y(11)), (X(31, 3), Y(16)), (X(27, 3), Y(22)),
             (X(25, 3), Y(29))], P[4], 1
        )
        head.line(X(36, 3), Y(12), X(36, 3), Y(30), P[0], 1)
        head.line(X(40, 3), Y(18), X(34, 3), Y(25), INK, 1)
        head.line(X(40, 3), Y(19), X(34, 3), Y(26), G[1], 1)
        head.pixel(X(40, 3), Y(17), G[3])
        # gold brim with gems
        head.rect(X(21, 3), Y(29), 31, 6, G[1])
        head.rect(X(21, 3), Y(29), 31, 1, G[3])
        head.rect(X(21, 3), Y(34), 31, 1, G[0])
        for gx in (24, 35, 46):
            head.rect(X(gx, 3), Y(31), 2, 2, C[3])
            head.pixel(X(gx, 3), Y(31), G[4])

        # -- weapon: orb-topped staff --------------------------------------
        weapon = a["weapon"]
        if pose.swing > 0.15:
            gx, gy = X(54, 2) + round(vx * 3), Y(56) + round(vy * 3)
            tipx = max(14, min(56, gx + round(vx * 26)))
            tipy = max(14, min(80, gy + round(vy * 26)))
            _rod(weapon, max(10, min(64, gx - round(vx * 12))), Y(88), tipx, tipy, L, G)
            _orb(weapon, tipx, tipy, 4, G, FX)
        else:
            _rod(weapon, X(58), Y(88), X(59), Y(31), L, G)
            weapon.rect(X(57), Y(84), 4, 3, G[2])
            _orb(weapon, X(59), Y(26), 5, G, FX)

        # -- effects -------------------------------------------------------
        _aura(a, r, pose, FX)
        _strike(a, r, pose, FX, bolt=True)
        if pose.anim == "die":
            _death(a, r, pose, FX, ((29, 42, 33, 52, 28, 62), (44, 38, 41, 50, 46, 60),
                                    (31, 62, 36, 74, 32, 84)))

    return draw


def _bishop(side: str) -> Asset:
    return build_piece(f"bishop_{side}", _bishop_draw(side), side=side)


@asset("pieces/bishop_white")
def bishop_white() -> Asset:
    return _bishop("w")


@asset("pieces/bishop_black")
def bishop_black() -> Asset:
    return _bishop("b")


# ---------------------------------------------------------------------------
# queen - tall crown, long hair, flowing gown, star sceptre


def _queen_draw(side: str):
    S = side_of(side)
    P, P2 = S["plate"], S["plate2"]
    G, C, L, ST = S["gold"], S["cloth"], S["leather"], S["steel"]
    EYE, FX = S["eye"], S["fx"]

    def draw(a: Art, pose: Pose) -> None:
        r = _Rig(pose)
        X, Y = r.X, r.Y
        vx, vy = pose.dir
        sway = _sway(pose)

        # -- ground shadow -------------------------------------------------
        a["shadow"].ellipse(16, 90, 40, 9, SHADOW)

        # -- cape: long hair falling behind the shoulders -------------------
        cape = a["cape"]
        for m in (0, 1):
            mx = (lambda x: x) if m == 0 else (lambda x: 72 - x)
            cape.poly(
                [(X(mx(25), 2), Y(26)), (X(mx(30), 2), Y(25)),
                 (X(mx(29), 2), Y(38)), (X(mx(32 + sway), 2), Y(46)),
                 (X(mx(28 + sway), 2), Y(56)), (X(mx(23 + sway), 2), Y(60)),
                 (X(mx(19 + sway), 2), Y(54)), (X(mx(21), 2), Y(44)),
                 (X(mx(19), 2), Y(33))], G[1]
            )
            cape.poly(
                [(X(mx(25), 2), Y(26)), (X(mx(28), 2), Y(26)),
                 (X(mx(27), 2), Y(38)), (X(mx(29 + sway), 2), Y(46)),
                 (X(mx(25 + sway), 2), Y(55)), (X(mx(21 + sway), 2), Y(53)),
                 (X(mx(22), 2), Y(44)), (X(mx(21), 2), Y(33))], G[2]
            )
            cape.line(X(mx(25), 2), Y(30), X(mx(26 + sway), 2), Y(52), G[0], 1)

        # -- body: gown, bodice, sleeves -----------------------------------
        body = a["body"]
        body.poly(
            [(X(28, 1), Y(52)), (X(44, 1), Y(52)), (X(50, 1), Y(70)),
             (X(55, 1), Y(88)), (X(54, 1), Y(92)), (X(16, 1), Y(92)),
             (X(15, 1), Y(88)), (X(21, 1), Y(70))], C[1]
        )
        body.poly(
            [(X(28, 1), Y(52)), (X(34, 1), Y(52)), (X(31, 1), Y(70)),
             (X(29, 1), Y(92)), (X(16, 1), Y(92)), (X(15, 1), Y(88)),
             (X(21, 1), Y(70))], C[2]
        )
        body.poly(
            [(X(42, 1), Y(52)), (X(44, 1), Y(52)), (X(50, 1), Y(70)),
             (X(55, 1), Y(88)), (X(54, 1), Y(92)), (X(47, 1), Y(92))], C[0]
        )
        for fx0, fy0, fx1, fy1, col in (
            (24, 62, 19, 90, C[0]), (31, 62, 28, 90, C[2]),
            (45, 62, 48, 90, C[0]), (40, 62, 39, 90, C[1]),
        ):
            body.line(X(fx0, 1), Y(fy0), X(fx1, 1), Y(fy1), col)
        # front panel with gem buttons
        body.poly(
            [(X(32, 1), Y(55)), (X(40, 1), Y(55)), (X(38, 1), Y(90)),
             (X(34, 1), Y(90))], C[0]
        )
        body.line(X(32, 1), Y(56), X(34, 1), Y(89), G[1])
        body.line(X(40, 1), Y(56), X(38, 1), Y(89), G[1])
        body.rect(X(15, 1), Y(89), 40, 3, G[1])
        body.rect(X(16, 1), Y(89), 20, 1, G[3])
        # bodice
        body.poly(
            [(X(27, 2), Y(38)), (X(45, 2), Y(38)), (X(46, 2), Y(48)),
             (X(43, 2), Y(54)), (X(29, 2), Y(54)), (X(26, 2), Y(48))], C[1]
        )
        body.poly(
            [(X(27, 2), Y(38)), (X(35, 2), Y(38)), (X(34, 2), Y(54)),
             (X(29, 2), Y(54)), (X(26, 2), Y(48))], C[2]
        )
        body.poly(
            [(X(42, 2), Y(38)), (X(45, 2), Y(38)), (X(46, 2), Y(48)),
             (X(43, 2), Y(54)), (X(41, 2), Y(54))], C[0]
        )
        body.rect(X(27, 2), Y(53), 18, 3, G[1])
        body.rect(X(28, 2), Y(53), 16, 1, G[3])
        # shoulder puffs + sleeves
        for px in (22, 41):
            body.ellipse(X(px, 2), Y(37), 10, 8, C[1])
            body.ellipse(X(px + 1, 2), Y(37), 8, 3, C[2])
        limb(body, X(24, 2), Y(43), X(23, 2), Y(52), C[1], 5)
        limb(body, X(24, 2), Y(43), X(23, 2), Y(51), C[2], 2)
        limb(body, X(46, 2), Y(43), X(54, 2), Y(56), C[1], 5)
        limb(body, X(46, 2), Y(43), X(54, 2), Y(55), C[2], 2)
        body.rect(X(23, 2), Y(52), 4, 4, P2[3])
        body.rect(X(54, 2), Y(55), 4, 4, P2[3])

        # -- armour: collar, stomacher, cuffs ------------------------------
        armor = a["armor"]
        armor.rect(X(32, 2), Y(33), 8, 5, G[1])
        armor.rect(X(32, 2), Y(33), 8, 2, G[3])
        armor.polyline(
            [(X(31, 2), Y(38)), (X(36, 2), Y(42)), (X(41, 2), Y(38))], G[1], 1
        )
        armor.poly(
            [(X(31, 2), Y(42)), (X(41, 2), Y(42)), (X(40, 2), Y(49)),
             (X(36, 2), Y(52)), (X(32, 2), Y(49))], P[2]
        )
        armor.poly(
            [(X(31, 2), Y(42)), (X(35, 2), Y(42)), (X(36, 2), Y(48)),
             (X(32, 2), Y(46))], P[3]
        )
        armor.line(X(31, 2), Y(42), X(36, 2), Y(52), G[1])
        armor.line(X(41, 2), Y(42), X(36, 2), Y(52), G[1])
        armor.rect(X(34, 2), Y(44), 4, 3, C[2])
        armor.pixel(X(35, 2), Y(44), G[4])
        armor.rect(X(22, 2), Y(51), 5, 1, G[2])
        armor.rect(X(54, 2), Y(54), 5, 1, G[2])

        # -- head: masked face under a tall pointed crown ------------------
        head = a["head"]
        head.rect(X(33, 3), Y(31), 6, 2, P2[2])
        head.rect(X(30, 3), Y(24), 12, 8, "#121018")
        head.rect(X(30, 3), Y(24), 12, 1, "#4a3846")
        head.rect(X(30, 3), Y(31), 12, 1, "#0c0a10")
        head.rect(X(35, 3), Y(25), 2, 6, P2[2])
        head.rect(X(32, 3), Y(26), 2, 2, EYE)
        head.rect(X(39, 3), Y(26), 2, 2, EYE)
        head.pixel(X(32, 3), Y(26), FX_WHITE)
        head.pixel(X(39, 3), Y(26), FX_WHITE)
        # crown: band plus five slender points
        for cx, tip in ((23, 10), (30, 13), (36, 8), (42, 13), (49, 10)):
            head.poly([(X(cx - 3, 3), Y(20)), (X(cx, 3), Y(tip)),
                       (X(cx + 3, 3), Y(20))], G[2])
            head.poly([(X(cx - 3, 3), Y(20)), (X(cx, 3), Y(tip)),
                       (X(cx - 1, 3), Y(20))], G[3])
            head.pixel(X(cx, 3), Y(tip + 1), C[3])
            head.pixel(X(cx, 3), Y(tip), G[4])
        head.rect(X(20, 3), Y(18), 33, 7, G[1])
        head.rect(X(20, 3), Y(18), 33, 1, G[3])
        head.rect(X(20, 3), Y(24), 33, 1, G[0])
        for gx in (26, 36, 46):
            head.rect(X(gx, 3), Y(20), 2, 3, C[2])
            head.pixel(X(gx, 3), Y(20), G[4])

        # -- weapon: star sceptre ------------------------------------------
        weapon = a["weapon"]
        if pose.swing > 0.15:
            gx, gy = X(54, 2) + round(vx * 3), Y(56) + round(vy * 3)
            tipx = max(14, min(56, gx + round(vx * 26)))
            tipy = max(14, min(80, gy + round(vy * 26)))
            _rod(weapon, max(10, min(64, gx - round(vx * 12))), Y(88), tipx, tipy, L, G)
            _star(weapon, tipx, tipy, 4, G, FX)
        else:
            _rod(weapon, X(59), Y(88), X(59), Y(24), L, G)
            weapon.rect(X(58), Y(84), 3, 3, G[2])
            _star(weapon, X(59), Y(17), 4, G, FX)

        # -- effects -------------------------------------------------------
        _aura(a, r, pose, FX)
        _strike(a, r, pose, FX, bolt=True)
        if pose.anim == "die":
            _death(a, r, pose, FX, ((30, 40, 33, 50, 29, 60), (42, 38, 40, 48, 44, 58),
                                    (30, 62, 35, 72, 31, 82)))

    return draw


def _queen(side: str) -> Asset:
    return build_piece(f"queen_{side}", _queen_draw(side), side=side)


@asset("pieces/queen_white")
def queen_white() -> Asset:
    return _queen("w")


@asset("pieces/queen_black")
def queen_black() -> Asset:
    return _queen("b")


# ---------------------------------------------------------------------------
# king - broad cross-crown, heavy cape, great sword point-down, beard


def _king_draw(side: str):
    S = side_of(side)
    P, P2 = S["plate"], S["plate2"]
    G, C, L, ST = S["gold"], S["cloth"], S["leather"], S["steel"]
    EYE, FX = S["eye"], S["fx"]

    def draw(a: Art, pose: Pose) -> None:
        r = _Rig(pose)
        X, Y = r.X, r.Y
        vx, vy = pose.dir
        sway = _sway(pose, 2)

        # -- ground shadow -------------------------------------------------
        a["shadow"].ellipse(12, 90, 47, 10, SHADOW)

        # -- cape: heavy, flared, gold hem ---------------------------------
        cape = a["cape"]
        for m in (0, 1):
            mx = (lambda x: x) if m == 0 else (lambda x: 72 - x)
            cape.poly(
                [(X(mx(32), 2), Y(40)), (X(mx(20 + sway), 2), Y(42)),
                 (X(mx(15 + sway), 2), Y(54)), (X(mx(11 + sway), 2), Y(68)),
                 (X(mx(9 + sway), 2), Y(82)), (X(mx(12 + sway), 2), Y(88)),
                 (X(mx(24), 2), Y(87)), (X(mx(29), 2), Y(84)),
                 (X(mx(30), 2), Y(50))], C[1]
            )
            cape.poly(
                [(X(mx(31), 2), Y(41)), (X(mx(22 + sway), 2), Y(43)),
                 (X(mx(17 + sway), 2), Y(55)), (X(mx(13 + sway), 2), Y(68)),
                 (X(mx(11 + sway), 2), Y(81)), (X(mx(14 + sway), 2), Y(85)),
                 (X(mx(23), 2), Y(84)), (X(mx(27), 2), Y(81))], C[2]
            )
            cape.polyline(
                [(X(mx(12 + sway), 2), Y(88)), (X(mx(24), 2), Y(87)),
                 (X(mx(29), 2), Y(84))], G[1], 1
            )
            cape.line(X(mx(21 + sway), 2), Y(48), X(mx(16 + sway), 2), Y(66), C[0], 1)

        # -- body: greaves, boots, tasset ----------------------------------
        body = a["body"]
        body.rect(X(21), Y(85), 12, 9, L[1])
        body.rect(X(39), Y(85), 12, 9, L[1])
        body.rect(X(21), Y(85), 4, 9, L[2])
        body.rect(X(39), Y(85), 4, 9, L[2])
        body.rect(X(19), Y(93), 16, 2, INK)
        body.rect(X(37), Y(93), 16, 2, INK)
        body.rect(X(23), Y(75), 9, 11, P2[2])
        body.rect(X(40), Y(75), 9, 11, P2[2])
        body.rect(X(23), Y(75), 3, 11, P2[3])
        body.rect(X(40), Y(75), 3, 11, P2[3])
        body.rect(X(22), Y(75), 10, 1, G[1])
        body.rect(X(39), Y(75), 10, 1, G[1])
        body.poly(
            [(X(25, 1), Y(63)), (X(47, 1), Y(63)), (X(50, 1), Y(76)),
             (X(47, 1), Y(78)), (X(25, 1), Y(78)), (X(22, 1), Y(76))], C[1]
        )
        body.poly(
            [(X(25, 1), Y(63)), (X(33, 1), Y(63)), (X(32, 1), Y(78)),
             (X(25, 1), Y(78)), (X(22, 1), Y(76))], C[2]
        )
        body.poly(
            [(X(43, 1), Y(63)), (X(47, 1), Y(63)), (X(50, 1), Y(76)),
             (X(47, 1), Y(78)), (X(43, 1), Y(78))], C[0]
        )
        body.rect(X(35, 1), Y(66), 2, 12, INK)
        body.rect(X(24, 1), Y(76), 25, 2, G[1])
        body.rect(X(24, 1), Y(76), 12, 1, G[3])

        # -- armour: chest, pauldrons, belt, arms --------------------------
        armor = a["armor"]
        armor.poly(
            [(X(26, 2), Y(41)), (X(46, 2), Y(41)), (X(48, 2), Y(52)),
             (X(46, 2), Y(61)), (X(26, 2), Y(61)), (X(24, 2), Y(52))], P[2]
        )
        armor.poly(
            [(X(41, 2), Y(41)), (X(46, 2), Y(41)), (X(48, 2), Y(52)),
             (X(46, 2), Y(61)), (X(41, 2), Y(61))], P[1]
        )
        armor.rect(X(27, 2), Y(42), 14, 2, P[3])
        armor.rect(X(25, 2), Y(41), 20, 1, G[1])
        armor.rect(X(35, 2), Y(43), 2, 17, P[3])
        armor.rect(X(37, 2), Y(45), 1, 14, P[1])
        armor.rect(X(26, 2), Y(60), 20, 1, P[1])
        for px in (17, 39):
            armor.ellipse(X(px, 2), Y(37), 16, 11, P[1])
            armor.ellipse(X(px + 1, 2), Y(38), 14, 9, P[2])
            armor.ellipse(X(px + 2, 2), Y(37), 11, 4, P[3])
            armor.rect(X(px, 2), Y(46), 14, 2, P[0])
            armor.rect(X(px + 1, 2), Y(47), 12, 1, G[1])
        armor.rect(X(18, 2), Y(47), 8, 13, P2[2])
        armor.rect(X(18, 2), Y(47), 3, 13, P2[3])
        armor.rect(X(18, 2), Y(58), 9, 3, G[1])
        limb(armor, X(50, 2), Y(44), X(55, 2), Y(51), P2[2], 5)
        limb(armor, X(50, 2), Y(43), X(55, 2), Y(50), P2[3], 2)
        armor.rect(X(53, 2), Y(50), 5, 5, P2[3])
        armor.rect(X(30, 2), Y(39), 12, 3, G[1])
        armor.rect(X(30, 2), Y(39), 12, 1, G[3])
        # belt
        armor.rect(X(23), Y(59), 26, 6, L[1])
        armor.rect(X(23), Y(59), 26, 1, L[3])
        armor.rect(X(32), Y(58), 8, 8, G[2])
        armor.rect(X(33), Y(58), 6, 6, G[0])
        armor.rect(X(34), Y(59), 4, 4, C[2])
        armor.pixel(X(35), Y(59), G[4])

        # -- head: crowned face and beard ----------------------------------
        head = a["head"]
        head.rect(X(29, 3), Y(24), 14, 8, "#121018")
        head.rect(X(29, 3), Y(24), 14, 1, "#4a3846")
        head.rect(X(29, 3), Y(31), 14, 1, "#0c0a10")
        head.rect(X(35, 3), Y(25), 2, 6, P2[2])
        head.rect(X(32, 3), Y(26), 2, 2, EYE)
        head.rect(X(39, 3), Y(26), 2, 2, EYE)
        head.pixel(X(32, 3), Y(26), FX_WHITE)
        head.pixel(X(39, 3), Y(26), FX_WHITE)
        # beard: broad at the jaw, pointed tip
        head.poly(
            [(X(31, 3), Y(31)), (X(41, 3), Y(31)), (X(41, 3), Y(38)),
             (X(38, 3), Y(44)), (X(36, 3), Y(48)), (X(34, 3), Y(44)),
             (X(31, 3), Y(38))], ST[2]
        )
        head.poly(
            [(X(31, 3), Y(31)), (X(35, 3), Y(31)), (X(35, 3), Y(44)),
             (X(33, 3), Y(41)), (X(31, 3), Y(38))], ST[3]
        )
        head.polyline([(X(32, 3), Y(34)), (X(34, 3), Y(40)), (X(36, 3), Y(46))], ST[1], 1)
        head.polyline([(X(40, 3), Y(34)), (X(38, 3), Y(40)), (X(36, 3), Y(46))], ST[1], 1)
        head.rect(X(31, 3), Y(32), 10, 1, ST[1])
        # crown: broad band, five points, cross on top
        for cx, tip in ((22, 13), (29, 14), (36, 12), (43, 14), (50, 13)):
            head.poly([(X(cx - 3, 3), Y(20)), (X(cx, 3), Y(tip)),
                       (X(cx + 3, 3), Y(20))], G[2])
            head.poly([(X(cx - 3, 3), Y(20)), (X(cx, 3), Y(tip)),
                       (X(cx - 1, 3), Y(20))], G[3])
            head.pixel(X(cx, 3), Y(tip + 1), C[3])
            head.pixel(X(cx, 3), Y(tip), G[4])
        head.rect(X(20, 3), Y(18), 33, 7, G[1])
        head.rect(X(20, 3), Y(18), 33, 1, G[3])
        head.rect(X(20, 3), Y(24), 33, 1, G[0])
        for gx in (26, 47):
            head.rect(X(gx, 3), Y(20), 2, 3, C[2])
            head.pixel(X(gx, 3), Y(20), G[4])
        head.rect(X(34, 3), Y(7), 5, 11, G[2])
        head.rect(X(34, 3), Y(7), 2, 11, G[3])
        head.rect(X(30, 3), Y(9), 13, 4, G[2])
        head.rect(X(30, 3), Y(9), 13, 1, G[3])
        head.rect(X(35, 3), Y(10), 2, 2, C[2])
        head.pixel(X(35, 3), Y(10), G[4])

        # -- weapon: great sword, point down at rest -----------------------
        weapon = a["weapon"]
        if pose.swing > 0.15:
            gx, gy = X(56, 2) + round(vx * 3), Y(51) + round(vy * 3)
            tipx = max(14, min(58, gx + round(vx * 26)))
            tipy = max(14, min(82, gy + round(vy * 26)))
            weapon.line(gx, gy, tipx, tipy, ST[1], 5)
            weapon.line(gx, gy, tipx, tipy, ST[2], 3)
            weapon.line(gx, gy, tipx, tipy, ST[4], 1)
            px, py = -vy, vx
            weapon.line(gx + px * 4, gy + py * 4, gx - px * 4, gy - py * 4, G[2], 2)
            weapon.circle(gx - round(vx * 3), gy - round(vy * 3), 2, G[2])
            weapon.pixel(gx - round(vx * 3) - 1, gy - round(vy * 3) - 1, G[4])
        else:
            weapon.circle(X(56, 1), Y(44), 2, G[2])
            weapon.pixel(X(55, 1), Y(43), G[4])
            weapon.rect(X(55, 1), Y(46), 4, 6, L[1])
            weapon.rect(X(55, 1), Y(46), 1, 6, L[3])
            weapon.rect(X(49, 1), Y(52), 15, 3, G[2])
            weapon.rect(X(49, 1), Y(52), 15, 1, G[3])
            weapon.rect(X(49, 1), Y(54), 15, 1, G[1])
            weapon.rect(X(55, 1), Y(55), 4, 31, ST[2])
            weapon.rect(X(55, 1), Y(55), 2, 31, ST[3])
            weapon.pixel(X(55, 1), Y(56), ST[4])
            weapon.rect(X(58, 1), Y(55), 1, 31, ST[1])
            weapon.poly(
                [(X(55, 1), Y(86)), (X(58, 1), Y(86)), (X(57, 1), Y(92))], ST[2]
            )
            weapon.line(X(56, 1), Y(86), X(57, 1), Y(91), ST[4], 1)

        # -- effects -------------------------------------------------------
        _aura(a, r, pose, FX)
        _strike(a, r, pose, FX, bolt=False)
        if pose.anim == "die":
            _death(a, r, pose, FX, ((28, 42, 32, 52, 28, 60), (45, 42, 42, 52, 46, 62),
                                    (34, 66, 39, 72, 35, 82)))

    return draw


def _king(side: str) -> Asset:
    return build_piece(f"king_{side}", _king_draw(side), side=side)


@asset("pieces/king_white")
def king_white() -> Asset:
    return _king("w")


@asset("pieces/king_black")
def king_black() -> Asset:
    return _king("b")



