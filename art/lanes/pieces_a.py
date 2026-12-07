"""Pieces lane A: pawn (reference), rook, knight - both courts.

Reference piece: the pawn below is the style anchor. Match its proportions,
light source (upper left), two-step shading and single ink keyline.

Contract:
  * 72x104 canvas, feet at y=96, anchor (36, 98), 8 columns.
  * Layers: shadow, line, cape, body, armor, weapon, head, fx.
  * build_piece() supplies idle/move/spawn/attack_<8 dirs>/die tags.
  * Pose carries bob/dx/dy/lean/swing/sink/crouch/flash/alpha; honour them.
  * Silhouette must read at 1x: each kind gets one unmistakable prop or crest.
"""

from __future__ import annotations

import math

from artkit import Art, Asset, Tag

from palette import DIR_VECTORS, FX_GOLD, FX_WHITE, INK, SHADOW, side_of
from piecekit import Pose, build_piece, dust, ground_shadow, impact, keyline, shards, slash
from registry import asset


# ---------------------------------------------------------------------------
# pawn - the reference squire


def _pawn_draw(side: str):
    S = side_of(side)
    P, P2 = S["plate"], S["plate2"]
    G, C, L, ST = S["gold"], S["cloth"], S["leather"], S["steel"]
    EYE, FX = S["eye"], S["fx"]

    def draw(a: Art, pose: Pose) -> None:
        ox, oy = pose.dx, pose.bob + pose.dy + pose.sink
        if pose.crouch > 0.5:
            oy += 1
        X = lambda x: x + ox  # noqa: E731
        Y = lambda y: y + oy  # noqa: E731

        # -- shadow --------------------------------------------------------
        spread = 34 + (3 if pose.bob < -2 else 0)
        a["shadow"].ellipse(36 - spread // 2, 90, spread, 8, SHADOW)

        # -- cape / plume (behind the body) --------------------------------
        plume = a["cape"]
        if pose.anim == "idle":
            sway = (0, 1, 1, 0)[pose.index % 4]
        elif pose.anim == "move":
            sway = -2
        else:
            sway = 0
        plume.poly(
            [(X(35), Y(30)), (X(35), Y(24)), (X(32 + sway), Y(17)), (X(26 + sway), Y(11)),
             (X(22 + sway), Y(13)), (X(28 + sway), Y(19)), (X(31), Y(25)), (X(32), Y(30))],
            C[1],
        )
        plume.poly(
            [(X(34), Y(28)), (X(33), Y(22)), (X(30 + sway), Y(16)), (X(26 + sway), Y(13)),
             (X(25 + sway), Y(14)), (X(29 + sway), Y(19)), (X(32), Y(25))],
            C[2],
        )
        plume.poly([(X(28 + sway), Y(19)), (X(26 + sway), Y(17)), (X(25 + sway), Y(19)),
                    (X(29), Y(23))], C[3])

        # -- body: legs, tabard, arms -------------------------------------
        body = a["body"]
        # legs
        body.rect(X(26), Y(74), 8, 13, L[2])
        body.rect(X(39), Y(74), 8, 13, L[2])
        body.rect(X(26), Y(74), 3, 13, L[1])
        body.rect(X(39), Y(74), 3, 13, L[1])
        # boots
        body.poly([(X(23), Y(85)), (X(34), Y(85)), (X(35), Y(94)), (X(21), Y(94))], L[1])
        body.poly([(X(38), Y(85)), (X(49), Y(85)), (X(51), Y(94)), (X(37), Y(94))], L[1])
        body.poly([(X(23), Y(85)), (X(34), Y(85)), (X(34), Y(87)), (X(22), Y(87))], L[3])
        body.poly([(X(38), Y(85)), (X(49), Y(85)), (X(49), Y(87)), (X(38), Y(87))], L[3])
        body.rect(X(21), Y(93), 14, 2, INK)
        body.rect(X(37), Y(93), 15, 2, INK)

        # under-tunic
        body.rrect(X(26), Y(52), 20, 19, 3, C[2])
        # tabard skirt
        body.poly([(X(25), Y(66)), (X(47), Y(66)), (X(53), Y(83)), (X(19), Y(83))], C[1])
        body.poly([(X(25), Y(66)), (X(36), Y(66)), (X(36), Y(83)), (X(19), Y(83))], C[2])
        body.rect(X(22), Y(67), 3, 14, C[3])
        body.line(X(27), Y(68), X(24), Y(80), C[0])
        body.line(X(45), Y(68), X(48), Y(80), C[0])
        body.rect(X(34), Y(67), 3, 16, C[0])
        body.rect(X(19), Y(81), 34, 2, G[1])
        body.pixel(X(22), Y(78), G[3])
        body.pixel(X(47), Y(76), G[3])

        # arms
        body.rect(X(23), Y(53), 7, 13, P2[1])
        body.rect(X(44), Y(53), 7, 13, P2[2])
        body.rect(X(23), Y(53), 3, 13, P2[0])

        # -- armour -------------------------------------------------------
        armor = a["armor"]
        # cuirass
        armor.poly([(X(27), Y(50)), (X(45), Y(50)), (X(45), Y(57)), (X(43), Y(68)),
                    (X(29), Y(68)), (X(27), Y(57))], P[2])
        armor.rect(X(29), Y(51), 14, 3, P[3])
        armor.rect(X(43), Y(52), 2, 15, P[1])
        armor.rect(X(29), Y(62), 14, 1, P[1])
        armor.rect(X(28), Y(56), 2, 8, P[1])
        armor.rect(X(29), Y(49), 14, 1, G[2])
        # gorget + shoulders
        armor.rect(X(32), Y(48), 8, 3, G[1])
        armor.ellipse(X(20), Y(48), 13, 8, P[2])
        armor.ellipse(X(39), Y(48), 13, 8, P[2])
        armor.ellipse(X(21), Y(48), 11, 5, P[3])
        armor.ellipse(X(40), Y(48), 11, 5, P[3])
        armor.rect(X(21), Y(52), 10, 1, P[1])
        armor.rect(X(41), Y(52), 10, 1, P[1])
        # belt
        armor.rect(X(26), Y(64), 20, 4, L[1])
        armor.rect(X(33), Y(63), 6, 6, G[2])
        armor.rect(X(34), Y(64), 4, 4, G[0])
        armor.pixel(X(35), Y(65), G[4])
        armor.poly([(X(33), Y(73)), (X(36), Y(70)), (X(39), Y(73)), (X(36), Y(76))], G[2])
        armor.pixel(X(36), Y(73), G[4])
        armor.pixel(X(35), Y(72), G[4])
        # helm
        armor.ellipse(X(24), Y(31), 24, 19, P[2])
        armor.rect(X(24), Y(39), 24, 6, P[2])
        armor.ellipse(X(25), Y(31), 19, 6, P[3])
        armor.rect(X(45), Y(35), 3, 8, P[1])
        armor.rect(X(24), Y(42), 3, 4, P[1])
        armor.rect(X(25), Y(37), 22, 1, P[0])
        armor.rect(X(25), Y(28), 22, 2, G[2])
        armor.rect(X(26), Y(30), 20, 1, G[1])
        # shield arm
        armor.rect(X(20), Y(55), 6, 11, P2[2])
        armor.ellipse(X(11), Y(59), 18, 20, G[1])
        armor.ellipse(X(12), Y(60), 16, 18, P[1])
        armor.ellipse(X(13), Y(61), 13, 15, P[2])
        armor.circle(X(19), Y(69), 3, G[2])
        armor.pixel(X(19), Y(68), G[4])
        armor.rect(X(15), Y(64), 9, 1, G[1])

        # -- face ---------------------------------------------------------
        head = a["head"]
        head.rect(X(30), Y(40), 12, 5, "#121018")
        head.rect(X(30), Y(39), 12, 1, "#4a3846")
        head.rect(X(35), Y(37), 2, 10, P2[2])
        head.pixel(X(35), Y(38), P[4])
        head.rect(X(31), Y(41), 2, 2, EYE)
        head.rect(X(39), Y(41), 2, 2, EYE)
        head.pixel(X(31), Y(41), FX_WHITE)
        head.pixel(X(39), Y(41), FX_WHITE)
        head.rect(X(31), Y(44), 10, 1, INK)
        head.rect(X(43), Y(40), 1, 6, P[1])

        # -- weapon -------------------------------------------------------
        weapon = a["weapon"]
        hand_x, hand_y = X(48), Y(64)
        vx, vy = pose.dir
        if pose.swing > 0.15:
            # thrust toward the target direction
            cxp, cyp = X(36), Y(62)
            reach = 24 if (vx and vy) else 27
            tip_x = round(cxp + vx * reach)
            tip_y = round(cyp + vy * reach * 0.8)
            limb = None
            for x0, y0 in [(hand_x, hand_y), (tip_x, tip_y)]:
                limb = (x0, y0)
            weapon.line(hand_x, hand_y, tip_x, tip_y, ST[2], 3)
            weapon.line(hand_x, hand_y, tip_x, tip_y, ST[4], 1)
            weapon.line(tip_x, tip_y, tip_x - vx * 4, tip_y - vy * 3, ST[4], 1)
            # crossguard near the hand
            weapon.line(hand_x - 3, hand_y + 2, hand_x + 3, hand_y - 2, G[2], 1)
            head.pixel(hand_x, hand_y, P2[3])
            if pose.swing > 0.45:
                slash(a["fx"], X(36), Y(62), pose.dirname or "s", 26, FX, 2)
        else:
            # resting: blade up beside the body
            weapon.line(X(49), Y(63), X(53), Y(40), ST[2], 3)
            weapon.line(X(49), Y(63), X(53), Y(40), ST[4], 1)
            weapon.poly([(X(52), Y(42)), (X(53), Y(36)), (X(54), Y(42))], ST[4])
            weapon.line(X(46), Y(64), X(52), Y(61), G[2], 1)
            head.pixel(X(48), Y(63), P2[3])

        # -- effects ------------------------------------------------------
        fx = a["fx"]
        if pose.anim == "move" and pose.index in (1, 4):
            dust(fx, X(36), Y(94), 14, FX_GOLD if side == "w" else S["glow"], 6)
        if pose.anim == "spawn":
            fx.ellipse(X(18), Y(90), 36, 7, f"{FX}55")
            for k in range(pose.index + 2):
                fx.pixel(X(30 + k * 3), Y(88 - k * 3), f"{FX}cc")
        if pose.anim == "die":
            if pose.index == 0:
                impact(fx, X(36), Y(60), 12, FX_WHITE)
            if pose.index >= 2:
                shards(fx, X(36), Y(60), 8 + pose.index * 3, FX, pose.index)
            if pose.index >= 3:
                dust(fx, X(36), Y(92), 16, S["glow"], 5)

    return draw


def _pawn(side: str) -> Asset:
    return build_piece(f"pawn_{side}", _pawn_draw(side), side=side)


@asset("pieces/pawn_white")
def pawn_white() -> Asset:
    return _pawn("w")


@asset("pieces/pawn_black")
def pawn_black() -> Asset:
    return _pawn("b")


# ---------------------------------------------------------------------------
# shared attack aim


def _aim(rest_deg: float, dirname: str | None, swing: float) -> float:
    """Shortest-arc rotate a weapon from its resting angle toward the attack dir."""
    vx, vy = DIR_VECTORS.get(dirname or "s", (0, 1))
    target = math.degrees(math.atan2(vy, vx))
    delta = (target - rest_deg + 180.0) % 360.0 - 180.0
    return math.radians(rest_deg + delta * swing)


# ---------------------------------------------------------------------------
# rook - squat tower guardian: crenellated helm, tower shield, warhammer


def _rook_draw(side: str):
    S = side_of(side)
    P, P2 = S["plate"], S["plate2"]
    G, C, L, ST = S["gold"], S["cloth"], S["leather"], S["steel"]
    EYE, FX, GLOW = S["eye"], S["fx"], S["glow"]

    def draw(a: Art, pose: Pose) -> None:
        ox = pose.dx
        oy = pose.bob + pose.dy + pose.sink + (1 if pose.crouch > 0.5 else 0)
        lx = round(pose.lean * 3)

        def X(x: int) -> int:
            return x + ox

        def Y(y: int) -> int:
            return y + oy

        def U(x: int) -> int:  # upper body follows the lean
            return x + ox + lx

        # -- shadow --------------------------------------------------------
        spread = 44 + (3 if pose.bob < -2 else 0)
        a["shadow"].ellipse(36 - spread // 2, 86, spread, 10, SHADOW)

        # -- cape: tabard tail behind the legs ------------------------------
        cape = a["cape"]
        cape.rect(X(30), Y(70), 13, 20, C[1])
        cape.rect(X(30), Y(70), 4, 20, C[2])
        cape.rect(X(30), Y(87), 13, 2, G[1])

        # -- body: legs, boots, skirt --------------------------------------
        body = a["body"]
        body.rect(X(23), Y(66), 10, 17, L[1])
        body.rect(X(39), Y(66), 10, 17, L[1])
        body.rect(X(23), Y(66), 3, 17, L[2])
        body.rect(X(39), Y(66), 3, 17, L[2])
        body.rect(X(30), Y(66), 2, 17, L[0])
        body.rect(X(46), Y(66), 2, 17, L[0])

        # heavy boots, toes turned out
        body.poly([(X(13), Y(81)), (X(32), Y(81)), (X(34), Y(94)), (X(11), Y(94))], L[1])
        body.poly([(X(40), Y(81)), (X(58), Y(81)), (X(60), Y(94)), (X(38), Y(94))], L[1])
        body.poly([(X(13), Y(81)), (X(32), Y(81)), (X(32), Y(83)), (X(13), Y(83))], L[2])
        body.poly([(X(40), Y(81)), (X(58), Y(81)), (X(58), Y(83)), (X(40), Y(83))], L[2])
        # steel toe caps
        body.poly([(X(12), Y(86)), (X(23), Y(86)), (X(24), Y(92)), (X(11), Y(92))], ST[2])
        body.poly([(X(49), Y(86)), (X(59), Y(86)), (X(60), Y(92)), (X(48), Y(92))], ST[2])
        body.rect(X(12), Y(86), 11, 1, ST[3])
        body.rect(X(49), Y(86), 10, 1, ST[3])
        body.rect(X(15), Y(90), 6, 1, ST[1])
        body.rect(X(52), Y(90), 6, 1, ST[1])
        # gold ankle straps
        body.rect(X(13), Y(84), 19, 1, G[1])
        body.rect(X(40), Y(84), 18, 1, G[1])
        body.rect(X(11), Y(92), 23, 2, INK)
        body.rect(X(38), Y(92), 23, 2, INK)

        # skirt / tabard
        body.poly([(X(21), Y(59)), (X(51), Y(59)), (X(56), Y(80)), (X(16), Y(80))], C[1])
        body.poly([(X(21), Y(59)), (X(36), Y(59)), (X(36), Y(80)), (X(16), Y(80))], C[2])
        body.rect(X(18), Y(78), 37, 2, G[1])
        body.rect(X(19), Y(79), 35, 1, G[0])
        body.line(X(24), Y(60), X(21), Y(77), C[0])
        body.line(X(48), Y(60), X(51), Y(77), C[0])
        body.rect(X(35), Y(60), 2, 18, C[0])

        # -- armour --------------------------------------------------------
        armor = a["armor"]
        # cuirass
        armor.poly([(U(20), Y(42)), (U(52), Y(42)), (U(51), Y(60)), (U(46), Y(67)),
                    (U(26), Y(67)), (U(21), Y(60))], P[2])
        armor.poly([(U(22), Y(44)), (U(35), Y(44)), (U(34), Y(57)), (U(23), Y(57))], P[3])
        armor.poly([(U(45), Y(44)), (U(51), Y(44)), (U(50), Y(60)), (U(47), Y(64)),
                    (U(45), Y(58))], P[1])
        armor.rect(U(30), Y(40), 12, 3, G[2])
        # crimson livery stripe down the cuirass
        armor.rect(U(33), Y(43), 7, 18, C[1])
        armor.rect(U(33), Y(43), 2, 18, C[2])
        armor.rect(U(31), Y(43), 1, 18, G[1])
        armor.rect(U(41), Y(43), 1, 18, G[1])
        armor.rect(U(34), Y(44), 5, 1, G[2])
        # pauldrons
        armor.ellipse(U(11), Y(40), 21, 13, P[2])
        armor.ellipse(U(40), Y(40), 21, 13, P[2])
        armor.ellipse(U(12), Y(40), 18, 8, P[3])
        armor.ellipse(U(41), Y(40), 18, 8, P[3])
        armor.rect(U(12), Y(50), 18, 2, P[1])
        armor.rect(U(41), Y(50), 18, 2, P[1])
        armor.rect(U(11), Y(45), 2, 6, G[2])
        armor.rect(U(59), Y(45), 2, 6, G[2])
        # arms
        armor.rect(U(19), Y(51), 8, 11, P2[1])
        armor.rect(U(49), Y(51), 8, 14, P2[2])
        armor.rect(U(49), Y(51), 3, 14, P2[3])
        # belt
        armor.rect(U(21), Y(61), 30, 4, L[1])
        armor.rect(U(32), Y(60), 8, 7, G[2])
        armor.rect(U(33), Y(61), 6, 5, G[0])
        armor.pixel(U(34), Y(62), G[4])

        # -- tower shield (held on the left) -------------------------------
        shield = [(X(8), Y(42)), (X(12), Y(42)), (X(12), Y(46)), (X(15), Y(46)),
                  (X(15), Y(42)), (X(19), Y(42)), (X(19), Y(46)), (X(22), Y(46)),
                  (X(22), Y(42)), (X(26), Y(42)), (X(26), Y(74)), (X(17), Y(84)),
                  (X(8), Y(74))]
        armor.poly(shield, G[1])
        armor.rect(X(8), Y(43), 4, 4, P[2])
        armor.rect(X(15), Y(43), 4, 4, P[2])
        armor.rect(X(22), Y(43), 4, 4, P[2])
        armor.rect(X(8), Y(43), 4, 1, P[3])
        armor.rect(X(15), Y(43), 4, 1, P[3])
        armor.rect(X(22), Y(43), 4, 1, P[3])
        armor.poly([(X(10), Y(47)), (X(24), Y(47)), (X(24), Y(73)), (X(17), Y(81)),
                    (X(10), Y(73))], P[2])
        armor.rect(X(10), Y(47), 2, 28, P[3])
        armor.rect(X(22), Y(47), 2, 28, P[1])
        armor.rect(X(10), Y(47), 14, 2, G[2])
        armor.line(X(17), Y(50), X(17), Y(77), P[1], 1)
        # chevron
        armor.line(X(11), Y(57), X(17), Y(51), G[2], 2)
        armor.line(X(17), Y(51), X(23), Y(57), G[2], 2)
        # boss
        armor.circle(X(17), Y(63), 3, G[2])
        armor.circle(X(17), Y(63), 2, G[0])
        armor.pixel(X(16), Y(62), G[4])
        armor.pixel(X(11), Y(50), G[3])
        armor.pixel(X(23), Y(70), G[1])
        armor.pixel(X(12), Y(73), G[3])

        # -- tower helm ----------------------------------------------------
        armor.poly([(U(26), Y(26)), (U(46), Y(26)), (U(47), Y(31)), (U(47), Y(43)),
                    (U(44), Y(47)), (U(28), Y(47)), (U(25), Y(43)), (U(25), Y(31))], P[2])
        armor.poly([(U(27), Y(27)), (U(38), Y(27)), (U(38), Y(33)), (U(27), Y(33))], P[3])
        armor.rect(U(44), Y(28), 3, 15, P[1])
        # crenellations
        armor.rect(U(25), Y(17), 6, 8, P[2])
        armor.rect(U(33), Y(17), 6, 8, P[2])
        armor.rect(U(41), Y(17), 6, 8, P[2])
        armor.rect(U(25), Y(17), 6, 1, P[3])
        armor.rect(U(33), Y(17), 6, 1, P[3])
        armor.rect(U(41), Y(17), 6, 1, P[3])
        armor.rect(U(30), Y(17), 1, 7, P[1])
        armor.rect(U(38), Y(17), 1, 7, P[1])
        armor.rect(U(24), Y(24), 24, 3, G[2])
        armor.rect(U(24), Y(24), 24, 1, G[3])
        armor.rect(U(29), Y(33), 14, 7, "#121018")
        armor.rect(U(29), Y(42), 14, 2, G[1])
        armor.rect(U(44), Y(32), 2, 12, P[1])

        # -- face ----------------------------------------------------------
        head = a["head"]
        head.rect(U(31), Y(35), 2, 3, EYE)
        head.rect(U(38), Y(35), 2, 3, EYE)
        head.pixel(U(31), Y(35), FX_WHITE)
        head.pixel(U(38), Y(35), FX_WHITE)
        head.rect(U(35), Y(32), 2, 9, P[2])
        head.rect(U(35), Y(32), 1, 9, P[3])

        # -- warhammer -----------------------------------------------------
        weapon = a["weapon"]
        hand_x, hand_y = U(55), Y(64)
        if pose.swing > 0.15:
            ang = _aim(-67.0, pose.dirname, pose.swing)
            ux, uy = math.cos(ang), math.sin(ang)
            hx = max(12, min(60, hand_x + round(ux * 29)))
            hy = max(16, min(82, hand_y + round(uy * 29)))
            weapon.line(hand_x, hand_y, hx, hy, L[2], 3)
            weapon.line(hand_x - 1, hand_y - 1, hx - 1, hy - 1, L[3], 1)
            weapon.rect(hx - 6, hy - 5, 13, 11, ST[2])
            weapon.rect(hx - 6, hy - 5, 13, 2, ST[3])
            weapon.rect(hx - 6, hy + 4, 13, 2, ST[1])
            weapon.rect(hx + 3, hy - 5, 4, 11, ST[1])
            weapon.rect(hx - 4, hy - 6, 9, 2, ST[4])
            weapon.rect(hx - 1, hy + 4, 4, 2, G[2])
            if pose.swing > 0.45:
                slash(a["fx"], X(36), Y(60), pose.dirname or "s", 24, FX, 2)
            if pose.swing > 0.7:
                a["fx"].rect(hx + 1, hy - 8, 2, 1, FX_WHITE)
                a["fx"].rect(hx - 4, hy - 7, 2, 1, FX)
        else:
            weapon.line(X(53), Y(81), X(58), Y(47), L[2], 4)
            weapon.line(X(52), Y(81), X(57), Y(47), L[3], 1)
            weapon.rect(X(50), Y(34), 17, 13, ST[2])
            weapon.rect(X(50), Y(34), 17, 2, ST[3])
            weapon.rect(X(50), Y(44), 17, 3, ST[1])
            weapon.rect(X(64), Y(34), 3, 13, ST[1])
            weapon.rect(X(52), Y(31), 13, 3, ST[3])
            weapon.rect(X(60), Y(31), 5, 3, ST[2])
            weapon.rect(X(55), Y(47), 6, 3, G[2])
            weapon.rect(X(52), Y(58), 5, 2, G[2])
            weapon.rect(X(52), Y(79), 5, 3, G[1])
        # gauntlet over the grip
        weapon.rect(hand_x - 3, hand_y - 2, 5, 6, P2[2])
        weapon.rect(hand_x - 3, hand_y - 2, 5, 2, P2[3])
        weapon.pixel(hand_x, hand_y + 3, L[1])

        # -- effects -------------------------------------------------------
        fx = a["fx"]
        if pose.anim == "move" and pose.index in (1, 4):
            dust(fx, X(36), Y(94), 16, GLOW, 6)
        if pose.anim == "spawn":
            fx.ellipse(X(15), Y(88), 42, 7, f"{FX}55")
            for k in range(pose.index + 2):
                fx.pixel(X(28 + k * 4), Y(88 - k * 3), f"{FX}cc")
        if pose.anim == "die":
            if pose.index == 0:
                impact(fx, X(36), Y(56), 13, FX_WHITE)
            if pose.index in (1, 2):
                fx.line(X(36), Y(50), X(30), Y(62), INK, 1)
                fx.line(X(36), Y(50), X(43), Y(58), INK, 1)
                fx.line(X(30), Y(62), X(26), Y(70), INK, 1)
                fx.line(X(43), Y(58), X(46), Y(66), INK, 1)
                fx.line(X(36), Y(50), X(34), Y(72), FX_WHITE, 1)
            if pose.index >= 2:
                shards(fx, X(36), Y(58), 8 + pose.index * 3, FX, pose.index)
            if pose.index >= 3:
                dust(fx, X(36), Y(92), 18, GLOW, 5)

    return draw


def _rook(side: str) -> Asset:
    return build_piece(f"rook_{side}", _rook_draw(side), side=side)


@asset("pieces/rook_white")
def rook_white() -> Asset:
    return _rook("w")


@asset("pieces/rook_black")
def rook_black() -> Asset:
    return _rook("b")


# ---------------------------------------------------------------------------
# knight - mounted warrior: armoured rider, barded horse, lance


def _knight_draw(side: str):
    S = side_of(side)
    P, P2 = S["plate"], S["plate2"]
    G, C, L, ST = S["gold"], S["cloth"], S["leather"], S["steel"]
    EYE, FX, GLOW = S["eye"], S["fx"], S["glow"]

    def draw(a: Art, pose: Pose) -> None:
        ox = pose.dx
        oy = pose.bob + pose.dy + pose.sink + (1 if pose.crouch > 0.5 else 0)
        lx = round(pose.lean * 3)
        if pose.anim == "idle":
            sway = (0, 1, 1, 0)[pose.index % 4]
        elif pose.anim == "move":
            sway = -2
        else:
            sway = 0

        def X(x: int) -> int:
            return x + ox

        def Y(y: int) -> int:
            return y + oy

        def U(x: int) -> int:
            return x + ox + lx

        # -- shadow --------------------------------------------------------
        spread = 48 + (3 if pose.bob < -2 else 0)
        a["shadow"].ellipse(14, 84, spread - 4, 11, SHADOW)

        # -- cape layer: tail + plume --------------------------------------
        cape = a["cape"]
        cape.poly([(X(54), Y(56)), (X(61), Y(58)), (X(63 + sway), Y(70)),
                   (X(61 + sway), Y(80)), (X(56 + sway), Y(85)),
                   (X(57), Y(74)), (X(54), Y(64))], C[1])
        cape.poly([(X(56), Y(58)), (X(60), Y(61)), (X(61 + sway), Y(70)),
                   (X(59 + sway), Y(78)), (X(57 + sway), Y(81)), (X(58), Y(72))], C[2])
        cape.line(X(56), Y(60), X(58), Y(80), C[0], 1)
        cape.line(X(55), Y(59), X(57), Y(78), C[3], 1)
        # plume
        cape.poly([(X(34), Y(17)), (X(38), Y(16)), (X(41), Y(12)),
                   (X(39), Y(9)), (X(35), Y(12)), (X(32), Y(16))], C[1])
        cape.poly([(X(35), Y(16)), (X(38), Y(15)), (X(39), Y(12)),
                   (X(37), Y(11)), (X(35), Y(14))], C[2])

        # -- horse ---------------------------------------------------------
        body = a["body"]
        # far legs
        body.rect(X(17), Y(70), 6, 20, L[0])
        body.rect(X(39), Y(70), 6, 20, L[0])
        # near legs
        body.rect(X(25), Y(68), 7, 23, L[1])
        body.rect(X(47), Y(68), 7, 23, L[1])
        body.rect(X(25), Y(68), 1, 23, L[3])
        body.rect(X(47), Y(68), 1, 23, L[3])
        # hooves
        body.rect(X(17), Y(89), 6, 4, INK)
        body.rect(X(25), Y(90), 7, 4, INK)
        body.rect(X(39), Y(89), 6, 4, INK)
        body.rect(X(47), Y(90), 7, 4, INK)
        body.rect(X(25), Y(90), 7, 1, ST[1])
        body.rect(X(47), Y(90), 7, 1, ST[1])
        # barrel + rump + chest
        body.ellipse(X(14), Y(50), 42, 26, L[1])
        body.ellipse(X(34), Y(48), 22, 24, L[1])
        body.ellipse(X(15), Y(52), 20, 22, L[1])
        body.ellipse(X(17), Y(50), 26, 9, L[2])
        body.rect(X(18), Y(72), 38, 3, L[0])
        # neck
        body.poly([(X(12), Y(40)), (X(22), Y(38)), (X(31), Y(52)), (X(33), Y(62)),
                   (X(24), Y(63)), (X(14), Y(51))], L[1])
        body.poly([(X(12), Y(40)), (X(18), Y(39)), (X(27), Y(52)), (X(29), Y(60)),
                   (X(24), Y(60)), (X(14), Y(49))], L[2])
        # head: long muzzle, high ears
        body.poly([(X(8), Y(38)), (X(9), Y(32)), (X(16), Y(26)), (X(22), Y(24)),
                   (X(28), Y(26)), (X(28), Y(32)), (X(26), Y(38)), (X(20), Y(44)),
                   (X(12), Y(44)), (X(9), Y(42))], L[1])
        body.poly([(X(9), Y(37)), (X(11), Y(31)), (X(17), Y(27)), (X(22), Y(26)),
                   (X(22), Y(34)), (X(16), Y(41))], L[2])
        # ears
        body.poly([(X(20), Y(25)), (X(20), Y(16)), (X(23), Y(24))], L[1])
        body.poly([(X(23), Y(24)), (X(25), Y(17)), (X(27), Y(26))], L[1])
        body.pixel(X(21), Y(24), L[2])
        body.pixel(X(24), Y(25), L[2])
        # rim light so the dark court still reads the head
        body.line(X(10), Y(32), X(17), Y(27), L[3], 1)
        body.line(X(17), Y(27), X(22), Y(25), L[3], 1)
        body.line(X(13), Y(42), X(15), Y(52), L[3], 1)
        # steel chanfron + boss
        body.poly([(X(12), Y(29)), (X(18), Y(26)), (X(22), Y(27)), (X(22), Y(31)),
                   (X(17), Y(33)), (X(13), Y(32))], ST[2])
        body.poly([(X(13), Y(30)), (X(18), Y(27)), (X(21), Y(28)), (X(18), Y(31)),
                   (X(14), Y(31))], ST[3])
        body.rect(X(11), Y(32), 2, 2, G[2])
        # muzzle
        body.line(X(9), Y(43), X(13), Y(44), INK, 1)
        # mane
        body.poly([(X(22), Y(24)), (X(29), Y(27)), (X(34), Y(42)), (X(35), Y(56)),
                   (X(30), Y(52)), (X(26), Y(36))], C[1])
        body.poly([(X(23), Y(26)), (X(28), Y(29)), (X(31), Y(44)), (X(32), Y(52)),
                   (X(29), Y(48)), (X(25), Y(35))], C[2])

        # -- armour: barding, saddle, rider --------------------------------
        armor = a["armor"]
        # caparison
        armor.poly([(X(15), Y(60)), (X(53), Y(60)), (X(58), Y(72)), (X(54), Y(79)),
                    (X(40), Y(82)), (X(22), Y(82)), (X(12), Y(76)), (X(10), Y(66))], C[1])
        armor.poly([(X(15), Y(60)), (X(36), Y(60)), (X(34), Y(82)), (X(22), Y(82)),
                    (X(12), Y(76)), (X(10), Y(66))], C[2])
        armor.line(X(12), Y(77), X(26), Y(81), G[1], 2)
        armor.line(X(26), Y(81), X(40), Y(82), G[1], 2)
        armor.line(X(40), Y(82), X(55), Y(78), G[1], 2)
        armor.line(X(18), Y(62), X(16), Y(77), C[0], 1)
        armor.line(X(48), Y(62), X(50), Y(78), C[0], 1)
        # lit trim so the mass reads on the dark court
        armor.line(X(13), Y(66), X(15), Y(60), C[3], 1)
        armor.line(X(15), Y(60), X(30), Y(60), C[3], 1)
        # barding straps + boss
        armor.rect(X(19), Y(61), 2, 19, L[1])
        armor.rect(X(27), Y(61), 2, 19, L[1])
        armor.rect(X(19), Y(69), 2, 3, G[2])
        armor.rect(X(27), Y(69), 2, 3, G[2])
        armor.circle(X(23), Y(74), 3, ST[1])
        armor.circle(X(23), Y(74), 2, ST[2])
        armor.pixel(X(22), Y(73), ST[4])
        # caparison device
        armor.rect(X(32), Y(66), 9, 2, G[1])
        armor.rect(X(35), Y(62), 3, 10, G[1])
        armor.pixel(X(36), Y(63), G[3])
        # saddle
        armor.poly([(X(24), Y(46)), (X(46), Y(46)), (X(44), Y(58)), (X(26), Y(58))], L[1])
        armor.rect(X(26), Y(45), 18, 2, G[2])
        armor.rect(X(25), Y(48), 2, 8, G[1])
        armor.rect(X(43), Y(48), 2, 8, G[1])
        # rider seat and leg down the flank
        armor.poly([(X(30), Y(46)), (X(43), Y(46)), (X(45), Y(54)), (X(31), Y(55))], P2[2])
        armor.poly([(X(35), Y(49)), (X(44), Y(49)), (X(47), Y(58)), (X(40), Y(60))], P2[2])
        armor.rect(X(44), Y(57), 5, 9, ST[2])
        armor.rect(X(44), Y(57), 2, 9, ST[3])
        # stirrup then boot
        armor.line(X(48), Y(58), X(49), Y(65), G[1], 1)
        armor.rect(X(47), Y(65), 3, 3, G[2])
        armor.poly([(X(43), Y(66)), (X(50), Y(66)), (X(51), Y(71)), (X(42), Y(71))], P2[2])
        armor.rect(X(42), Y(70), 9, 2, INK)
        # cuirass
        armor.poly([(X(30), Y(26)), (X(43), Y(26)), (X(44), Y(38)), (X(42), Y(48)),
                    (X(31), Y(48)), (X(29), Y(38))], P[2])
        armor.poly([(X(31), Y(27)), (X(37), Y(27)), (X(36), Y(44)), (X(31), Y(43))], P[3])
        armor.rect(X(41), Y(28), 3, 16, P[1])
        armor.rect(X(33), Y(27), 7, 21, C[1])
        armor.rect(X(33), Y(27), 2, 21, C[2])
        armor.rect(X(31), Y(27), 1, 21, G[1])
        armor.rect(X(41), Y(27), 1, 21, G[1])
        armor.rect(X(29), Y(42), 14, 2, G[1])
        armor.rect(X(33), Y(24), 8, 3, G[2])
        # pauldrons
        armor.poly([(X(26), Y(26)), (X(34), Y(26)), (X(35), Y(34)), (X(28), Y(36))], P[2])
        armor.poly([(X(44), Y(26)), (X(53), Y(26)), (X(51), Y(36)), (X(43), Y(34))], P[2])
        armor.poly([(X(27), Y(27)), (X(33), Y(27)), (X(33), Y(30)), (X(27), Y(31))], P[3])
        armor.poly([(X(45), Y(27)), (X(52), Y(27)), (X(51), Y(30)), (X(45), Y(30))], P[3])
        # arms
        armor.rect(X(25), Y(31), 5, 11, P2[1])
        armor.rect(X(47), Y(31), 6, 5, P2[2])
        armor.rect(X(51), Y(35), 5, 5, P2[2])
        armor.rect(X(47), Y(31), 6, 2, P2[3])
        # reins
        armor.line(X(27), Y(40), X(19), Y(41), L[1], 1)
        # helm
        armor.poly([(X(31), Y(12)), (X(43), Y(12)), (X(44), Y(20)), (X(42), Y(27)),
                    (X(32), Y(27)), (X(30), Y(20))], P[2])
        armor.poly([(X(32), Y(13)), (X(38), Y(13)), (X(38), Y(22)), (X(32), Y(22))], P[3])
        armor.rect(X(42), Y(14), 2, 11, P[1])
        armor.rect(X(29), Y(24), 16, 2, G[1])
        armor.rect(X(36), Y(16), 2, 11, P[1])

        # -- face ----------------------------------------------------------
        head = a["head"]
        head.rect(U(32), Y(18), 10, 4, "#121018")
        head.rect(U(33), Y(19), 2, 2, EYE)
        head.rect(U(40), Y(19), 2, 2, EYE)
        head.pixel(U(33), Y(19), FX_WHITE)
        head.pixel(U(40), Y(19), FX_WHITE)
        # horse eye in a dark socket
        head.rect(X(16), Y(35), 3, 2, INK)
        head.rect(X(17), Y(35), 2, 1, EYE)
        head.pixel(X(17), Y(35), FX_WHITE)

        # -- lance ---------------------------------------------------------
        weapon = a["weapon"]
        hand_x, hand_y = U(53), Y(38)
        if pose.swing > 0.15:
            ang = _aim(-80.0, pose.dirname, pose.swing)
            ux, uy = math.cos(ang), math.sin(ang)
            reach = 34 if abs(uy) > 0.8 else (22 if abs(ux) > 0.8 else 27)
            tx = max(6, min(63, hand_x + round(ux * reach)))
            ty = max(9, min(92, hand_y + round(uy * reach)))
            bx = max(6, min(66, hand_x - round(ux * 24)))
            by = max(9, min(93, hand_y - round(uy * 24)))
            weapon.line(bx, by, tx, ty, ST[2], 3)
            weapon.line(bx - 1, by - 1, tx - 1, ty - 1, ST[4], 1)
            weapon.poly([(tx, ty - 2), (tx - 2, ty + 4), (tx + 2, ty + 4)], ST[4])
            # streaming pennant behind the tip
            px, py = -uy, ux
            if tx + px * 7 > 66:
                px, py = -px, -py
            weapon.poly([(round(tx - ux * 10), round(ty - uy * 10)),
                         (round(tx - ux * 10 + px * 7), round(ty - uy * 10 + py * 7)),
                         (round(tx - ux * 18 + px * 5), round(ty - uy * 18 + py * 5)),
                         (round(tx - ux * 17), round(ty - uy * 17))], C[2])
            if pose.swing > 0.45:
                slash(a["fx"], X(36), Y(52), pose.dirname or "s", 25, FX, 2)
            if pose.swing > 0.7:
                a["fx"].rect(tx, ty - 2, 2, 1, FX_WHITE)
                a["fx"].rect(tx + 2, ty + 3, 2, 1, FX)
        else:
            weapon.line(X(44), Y(80), X(59), Y(12), ST[2], 3)
            weapon.line(X(43), Y(80), X(58), Y(12), ST[4], 1)
            weapon.poly([(X(59), Y(9)), (X(57), Y(17)), (X(61), Y(17))], ST[4])
            weapon.rect(X(57), Y(17), 4, 3, G[2])
            # pennant
            weapon.poly([(X(60), Y(20)), (X(66), Y(23)), (X(63), Y(27)),
                         (X(66), Y(32)), (X(60), Y(33))], C[2])
            weapon.poly([(X(60), Y(26)), (X(64), Y(27)), (X(66), Y(32)), (X(60), Y(33))], C[1])
            weapon.line(X(60), Y(20), X(65), Y(23), G[2], 1)
            weapon.pixel(X(61), Y(22), G[3])
            # vamplate + grip + butt cap
            weapon.ellipse(X(49), Y(31), 7, 5, ST[2])
            weapon.ellipse(X(50), Y(31), 5, 3, ST[3])
            weapon.rect(X(49), Y(36), 5, 7, L[2])
            weapon.rect(X(42), Y(78), 5, 3, G[1])
        # gauntlet over the grip
        weapon.rect(hand_x - 3, hand_y - 2, 6, 5, P2[2])
        weapon.rect(hand_x - 3, hand_y - 2, 6, 2, P2[3])
        weapon.pixel(hand_x, hand_y + 3, L[1])

        # -- effects -------------------------------------------------------
        fx = a["fx"]
        if pose.anim == "move" and pose.index in (1, 4):
            dust(fx, X(36), Y(94), 18, GLOW, 6)
        if pose.anim == "spawn":
            fx.ellipse(X(14), Y(88), 44, 7, f"{FX}55")
            for k in range(pose.index + 2):
                fx.pixel(X(28 + k * 4), Y(88 - k * 3), f"{FX}cc")
        if pose.anim == "die":
            if pose.index == 0:
                impact(fx, X(36), Y(52), 13, FX_WHITE)
            if pose.index in (1, 2):
                fx.line(X(36), Y(48), X(30), Y(60), INK, 1)
                fx.line(X(36), Y(48), X(43), Y(57), INK, 1)
                fx.line(X(30), Y(60), X(26), Y(70), INK, 1)
                fx.line(X(43), Y(57), X(46), Y(66), INK, 1)
                fx.line(X(36), Y(48), X(34), Y(74), FX_WHITE, 1)
            if pose.index >= 2:
                shards(fx, X(36), Y(56), 9 + pose.index * 3, FX, pose.index)
            if pose.index >= 3:
                dust(fx, X(36), Y(92), 18, GLOW, 5)

    return draw


def _knight(side: str) -> Asset:
    return build_piece(f"knight_{side}", _knight_draw(side), side=side)


@asset("pieces/knight_white")
def knight_white() -> Asset:
    return _knight("w")


@asset("pieces/knight_black")
def knight_black() -> Asset:
    return _knight("b")
