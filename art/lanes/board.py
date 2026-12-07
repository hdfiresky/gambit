"""Board lane: isometric board tiles, carved dais, hall background, highlights,
props.

Projection: 2:1 diamonds (72x44 tile, top face 72x36, 6px slab side).
Light comes from the upper left; the NW edge is the brightest, the SE the
darkest. Outlines are warm ink, never pure black.

Tiles are self contained: no border ring, no 2x2 pattern. The light sandstone
and the deep slate-teal alternate by value, with the detail kept at low
contrast so an 8x8 field reads as calm stone, not a busy checker.

Outputs land in assets/board/ (board lane only).
"""

from __future__ import annotations

import math

from PIL import Image

from artkit import Art, Asset, Tag, mix, rgba

from palette import (
    BOARD_GOLD,
    BOARD_WOOD,
    CANDLE,
    FX_ARCANE,
    FX_EMBER,
    FX_GOLD,
    FX_WHITE,
    INK,
    OBS_EMBER,
    OBS_VIOLET,
    ROOM_DARK,
    ROOM_LIGHT,
    ROOM_MID,
    TILE_ACCENT,
    TILE_DARK,
    TILE_LIGHT,
    UI_DANGER,
)
from registry import asset

TW, TH = 72, 44          # tile canvas
TCX, TCY = 36, 18        # top-face diamond centre
THW, THH = 36, 18        # top-face half diagonals
SIDE = 6                 # slab side height


# ---------------------------------------------------------------------------
# geometry helpers


def _hex(color) -> str:
    r, g, b, a = rgba(color)
    return f"#{r:02x}{g:02x}{b:02x}{a:02x}"


def _diamond(cx: int, cy: int, hw: int, hh: int):
    return [(cx, cy - hh), (cx + hw, cy), (cx, cy + hh), (cx - hw, cy)]


def _span(y: int, cx: int, cy: int, hw: int, hh: int):
    """Inclusive x range of a 2:1 diamond scanline, or None."""
    dy = y - cy
    if abs(dy) > hh:
        return None
    half = hw - 2 * abs(dy)
    if half <= 0:
        return (cx, cx)
    return (cx - half, cx + half - 1)


def _fill_diamond(brush, cx: int, cy: int, hw: int, hh: int, color) -> None:
    for y in range(cy - hh, cy + hh + 1):
        s = _span(y, cx, cy, hw, hh)
        if s:
            brush.rect(s[0], y, s[1] - s[0] + 1, 1, color)


def _ring(brush, cx: int, cy: int, hw_o: int, hh_o: int, cx_i: int, cy_i: int,
          hw_i: int, hh_i: int, colors) -> None:
    """Annulus between two diamonds, split into NW/NE/SE/SW facets.

    ``colors`` is either one colour or a 4-tuple (nw, ne, se, sw).
    """
    if (isinstance(colors, (tuple, list)) and len(colors) == 4
            and isinstance(colors[0], (tuple, list, str))):
        nw, ne, se, sw = colors
    else:
        nw = ne = se = sw = colors
    for y in range(cy - hh_o, cy + hh_o + 1):
        so = _span(y, cx, cy, hw_o, hh_o)
        if not so:
            continue
        si = _span(y, cx_i, cy_i, hw_i, hh_i)
        if si is None:
            # outside the inner diamond: split on the vertical axis
            si = (cx_i, cx_i - 1)      # empty inner -> full row, split at cx
        lx1 = min(si[0] - 1, so[1])
        if lx1 >= so[0]:
            brush.rect(so[0], y, lx1 - so[0] + 1, 1, nw if y <= cy else sw)
        rx0 = max(si[1] + 1, so[0])
        if rx0 <= so[1]:
            brush.rect(rx0, y, so[1] - rx0 + 1, 1, ne if y <= cy else se)


def _outline_diamond(brush, cx: int, cy: int, hw: int, hh: int, color) -> None:
    brush.polyline(_diamond(cx, cy, hw, hh) + [(cx, cy - hh)], color, 1)


def _bayer(x: int, y: int) -> float:
    m = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
    return m[y % 4][x % 4] / 16.0


# ---------------------------------------------------------------------------
# tiles


def _tile(light: bool) -> Asset:
    art = Art(TW, TH, layers=("base", "detail", "overlay"))
    base, det, over = art["base"], art["detail"], art["overlay"]

    if light:
        top = mix(TILE_LIGHT[2], TILE_LIGHT[3], 0.62)      # warm sandstone
        top = mix(top, "#b08a58", 0.10)                    # keep it warm
        hi = mix(TILE_LIGHT[3], "#f7f0df", 0.30)
        lo = mix(TILE_LIGHT[2], TILE_LIGHT[1], 0.55)
        deep = mix(TILE_LIGHT[1], INK, 0.20)
        side_l = mix(TILE_LIGHT[1], TILE_LIGHT[2], 0.40)
        side_r = mix(TILE_LIGHT[1], INK, 0.10)
        ink = mix(INK, TILE_LIGHT[1], 0.30)
        vein = mix(top, lo, 0.55)
        fleck = mix(top, hi, 0.4)
    else:
        top = mix(TILE_DARK[2], TILE_DARK[3], 0.30)        # slate teal
        hi = mix(TILE_DARK[3], TILE_ACCENT[3], 0.30)
        lo = mix(TILE_DARK[1], TILE_DARK[2], 0.55)
        deep = mix(TILE_DARK[0], INK, 0.25)
        side_l = mix(TILE_DARK[1], TILE_ACCENT[1], 0.30)
        side_r = mix(TILE_DARK[0], INK, 0.15)
        ink = mix(INK, "#2a3a42", 0.25)
        vein = mix(top, lo, 0.55)
        fleck = mix(top, hi, 0.40)

    # -- slab sides (under the two lower edges) --------------------------
    base.poly([(TCX, 36), (0, 18), (0, 18 + SIDE), (TCX, 36 + SIDE)], side_l)
    base.poly([(TCX, 36), (72, 18), (72, 18 + SIDE), (TCX, 36 + SIDE)], side_r)

    # side strata: a lighter lip where the top face breaks over the edge,
    # one shadow course, and an ink base.
    det.line(0, 19, TCX, 37, mix(side_l, hi, 0.22), 1)
    det.line(TCX, 37, 72, 19, mix(side_r, top, 0.30), 1)
    det.line(0, 21, TCX, 39, mix(side_l, ink, 0.35), 1)
    det.line(TCX, 39, 72, 21, mix(side_r, ink, 0.35), 1)
    det.line(0, 24, TCX, 42, ink, 1)
    det.line(TCX, 42, 72, 24, ink, 1)

    # -- top face --------------------------------------------------------
    _fill_diamond(base, TCX, TCY, THW, THH, top)

    # -- marble / stone detail ------------------------------------------
    if light:
        # worn blotches and two quiet veins; no facet gradients, no dither
        for x, y, w in ((16, 12, 5), (24, 13, 4), (44, 25, 6), (51, 26, 4)):
            det.rect(x, y, w, 1, mix(top, hi, 0.22))
        det.rect(17, 13, 3, 1, mix(top, hi, 0.30))
        for pts, col in (
            ([(9, 24), (17, 21), (26, 22), (34, 26)], vein),
            ([(42, 28), (50, 25), (58, 24), (63, 21)], mix(top, lo, 0.35)),
        ):
            for i in range(len(pts) - 1):
                det.line(*pts[i], *pts[i + 1], col, 1)
        over.pixel(21, 29, fleck)
        over.pixel(52, 12, fleck)
        det.pixel(10, 17, mix(top, lo, 0.5))
        det.pixel(59, 32, mix(top, lo, 0.5))
        # a chipped corner on the near edge
        over.pixel(46, 34, hi)
        det.pixel(47, 34, lo)
    else:
        # gold hairline inlay: one thin diamond near the edge, dim enough to
        # stay quiet across 32 dark squares
        gold = mix(BOARD_GOLD[2], top, 0.55)
        gold_hi = mix(BOARD_GOLD[3], top, 0.45)
        gold_lo = mix(BOARD_GOLD[2], lo, 0.45)
        _outline_diamond(det, TCX, TCY, 32, 16, gold)
        det.line(4, 18, TCX, 2, gold_hi, 1)          # lit NW run
        det.line(TCX, 34, 68, 18, gold_lo, 1)        # shaded SE run
        # faint cool sheen on the upper shoulder
        for y in range(6, 14):
            s = _span(y, TCX, TCY, THW, THH)
            if not s:
                continue
            det.rect(s[0] + 3, y, 5, 1, mix(top, hi, 0.16))

    # -- bevelled rim ----------------------------------------------------
    # NW edge lit, NE edge halved, SW dark, SE darkest. Drawn on the shared
    # boundary so the stone keeps a crisp break without a border ring.
    edges = (
        ((0, 18), (TCX, 0), mix(top, hi, 0.95)),        # NW
        ((TCX, 0), (72, 18), mix(top, hi, 0.45)),       # NE
        ((0, 18), (TCX, 36), mix(top, lo, 0.55)),       # SW
        ((TCX, 36), (72, 18), mix(top, lo, 0.95)),      # SE
    )
    for (x0, y0), (x1, y1), col in edges:
        det.line(x0, y0, x1, y1, col, 1)

    return Asset(
        art,
        "tile_light" if light else "tile_dark",
        anchor=(TCX, TCY),
        scale_class="world",
    )


@asset("board/tile_light")
def tile_light() -> Asset:
    return _tile(True)


@asset("board/tile_dark")
def tile_dark() -> Asset:
    return _tile(False)


# ---------------------------------------------------------------------------
# carved dais


FW, FH = 640, 352
FCX, FCY = 320, 160
OHH = 158          # outer half height: outer diamond y 2..318


def _fring(brush, a: int, b: int, colors) -> None:
    """Fill the rim annulus between two vertical insets from the outer edge."""
    hh0, hh1 = OHH - a, OHH - b
    _ring(brush, FCX, FCY, 2 * hh0, hh0, FCX, FCY, 2 * hh1, hh1, colors)


def _stud(brush, x: int, y: int, hi, dim) -> None:
    brush.pixel(x, y, hi)
    brush.pixels([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], dim)
@asset("board/board_frame")
def board_frame() -> Asset:
    art = Art(FW, FH, layers=("shadow", "base", "detail", "glow"))
    sh, base, det, glow = art["shadow"], art["base"], art["detail"], art["glow"]

    field = mix(BOARD_WOOD[2], ROOM_MID, 0.30)
    field2 = mix(field, INK, 0.16)
    bev_hi = mix(field, "#b08a68", 0.62)
    bev_md = mix(field, "#7d5c46", 0.50)
    bev_lo = mix(field, INK, 0.32)
    ink = mix(INK, "#2a1a1c", 0.25)
    lip = mix(field, BOARD_WOOD[3], 0.36)
    gold = mix(BOARD_GOLD[2], field, 0.25)
    gold_hi = BOARD_GOLD[3]
    gold_lo = mix(BOARD_GOLD[2], field, 0.55)
    side_l = mix(field, INK, 0.30)
    side_r = mix(field, INK, 0.55)
    grout = mix(ROOM_DARK, INK, 0.45)

    # -- cast shadow -----------------------------------------------------
    _fill_diamond(sh, FCX, FCY + 28, 316, 158, "#0000004d")

    # -- slab sides (thickness under the lower edges) --------------------
    base.poly([(4, 160), (FCX, 318), (FCX, 338), (4, 180)], side_l)
    base.poly([(FCX, 318), (636, 160), (636, 180), (FCX, 338)], side_r)

    # -- top face + play grout ------------------------------------------
    _fill_diamond(base, FCX, FCY, 316, OHH, field)
    _fill_diamond(base, FCX, FCY, 288, 144, grout)

    # -- rim rings, outer to inner --------------------------------------
    _fring(det, 0, 1, ink)
    _fring(det, 1, 3, (bev_hi, bev_md, bev_lo, mix(bev_lo, ink, 0.45)))
    _fring(det, 3, 6, (field, field, field2, field2))
    _fring(det, 6, 7, (gold_hi, gold, gold_lo, gold_lo))
    _fring(det, 7, 9, (field2, field2, field2, field2))
    _fring(det, 9, 10, ink)
    _fring(det, 10, 11, (lip, mix(lip, field, 0.45), bev_lo, bev_lo))
    _fring(det, 11, 13, (lip, mix(lip, field, 0.50),
                         mix(field, ink, 0.22), mix(field, ink, 0.22)))
    _fring(det, 13, 14, ink)

    # -- rim grain: a few quiet tool marks -------------------------------
    for off, x0, x1, col in (
        (4, 120, 190, mix(field, bev_hi, 0.25)),
        (5, 470, 540, mix(field, field2, 0.55)),
        (8, 210, 260, mix(field, field2, 0.55)),
        (8, 390, 440, mix(field, bev_hi, 0.18)),
    ):
        hh = OHH - off
        # run parallel to the NW edge
        for x in range(x0, x1):
            y = FCY - (x - (FCX - 2 * hh)) // 2
            det.pixel(x, y, col)

    # -- inlay studs at the four points --------------------------------
    hh = 152
    for x, y in (
        (FCX, FCY - hh + 1), (FCX + 2 * hh - 1, FCY),
        (FCX, FCY + hh - 1), (FCX - 2 * hh + 1, FCY),
    ):
        det.pixels([(x, y - 1), (x - 1, y), (x, y), (x + 1, y), (x, y + 1)], gold)
        det.pixel(x, y, gold_hi)
        det.pixel(x, y + 1, gold_lo)

    # -- side courses ----------------------------------------------------
    for (x0, y0, x1, y1) in ((4, 160, FCX, 318), (FCX, 318, 636, 160)):
        # light lip, gold moulding, shadow course, ink base
        det.line(x0, y0 + 1, x1, y1 + 1, mix(side_l, lip, 0.45), 1)
        det.line(x0, y0 + 3, x1, y1 + 3, gold_lo, 1)
        det.line(x0, y0 + 5, x1, y1 + 5, ink, 1)

    for x in range(60, 320, 56):
        y = 160 + (x - 4) // 2
        det.rect(x, y + 5, 1, 14, ink if x < FCX else ink)
        det.pixel(x, y + 4, gold_lo)
    for x in range(376, 636, 56):
        y = 318 - (x - FCX) // 2
        det.rect(x, y + 5, 1, 14, ink)
        det.pixel(x, y + 4, gold_lo)

    for (x0, y0, x1, y1) in ((4, 160, FCX, 318), (FCX, 318, 636, 160)):
        det.line(x0, y0 + 18, x1, y1 + 18, mix(side_l, ink, 0.55), 1)
        det.line(x0, y0 + 19, x1, y1 + 19, ink, 1)

    return Asset(art, "board_frame", anchor=(FCX, FCY), scale_class="world")


# ---------------------------------------------------------------------------
# highlights (72x36 diamonds)


HIGHLIGHT_LAYERS = ("base", "detail", "glow")


def _hi_art(frames: int = 1) -> Art:
    return Art(72, 36, layers=HIGHLIGHT_LAYERS, frames=frames)


@asset("board/sel")
def sel() -> Asset:
    a = _hi_art()
    b, d = a["base"], a["detail"]
    _fill_diamond(b, 36, 18, 31, 15, "#ffd77a1c")
    _outline_diamond(d, 36, 18, 33, 16, "#f0c25e")
    # corner ticks pull the eye to the four points of the square
    d.pixels([(36, 0), (36, 1), (2, 18), (1, 18), (70, 18), (71, 18), (36, 35)],
             "#ffe6a8")
    return Asset(a, "sel", anchor=(36, 18), scale_class="world")


@asset("board/move")
def move() -> Asset:
    a = _hi_art()
    b, d, g = a["base"], a["detail"], a["glow"]
    dark = "#211a2a"
    arc = mix(FX_ARCANE, "#000000", 0.10)
    arc_hi = mix(FX_ARCANE, FX_WHITE, 0.35)
    # shadowed keyline of the sigil so it reads on sandstone
    for pts in (
        [(36, 13), (30, 18), (36, 23), (42, 18)],
    ):
        b.poly(pts, dark)
    # outer rune diamond, four spokes and a hot core
    d.line(33, 18, 36, 15, arc, 1)
    d.line(36, 15, 39, 18, arc, 1)
    d.line(39, 18, 36, 21, arc, 1)
    d.line(36, 21, 33, 18, arc, 1)
    d.pixels([(36, 11), (36, 10), (36, 25), (36, 26),
              (29, 18), (28, 18), (43, 18), (44, 18)], arc)
    d.pixels([(36, 12), (36, 24), (30, 18), (42, 18)], mix(arc, dark, 0.4))
    g.pixels([(36, 17), (36, 18), (35, 18), (37, 18)], arc_hi)
    g.pixel(36, 17, FX_WHITE)
    return Asset(a, "move", anchor=(36, 18), scale_class="world")


@asset("board/capture")
def capture() -> Asset:
    a = _hi_art()
    b, d = a["base"], a["detail"]
    ember = mix(FX_EMBER, "#000000", 0.05)
    hot = mix(FX_EMBER, FX_WHITE, 0.30)
    dark = "#5a1d1a"
    # four corner brackets on an inset diamond
    corners = (
        ((4, 18), (18, 11), (18, 25)),
        ((68, 18), (54, 11), (54, 25)),
        ((36, 2), (29, 9), (43, 9)),
        ((36, 34), (29, 27), (43, 27)),
    )
    for tip, a1, a2 in corners:
        d.line(*tip, *a1, dark, 3)
        d.line(*tip, *a2, dark, 3)
        d.line(*tip, *a1, ember, 1)
        d.line(*tip, *a2, ember, 1)
    # centre ring
    _outline_diamond(d, 36, 18, 9, 5, ember)
    _outline_diamond(d, 36, 18, 7, 4, dark)
    b.pixel(36, 18, hot)
    return Asset(a, "capture", anchor=(36, 18), scale_class="world")


@asset("board/last_move")
def last_move() -> Asset:
    a = _hi_art()
    b, d = a["base"], a["detail"]
    _fill_diamond(b, 36, 18, 31, 15, "#e9dcc016")
    # soft rim just outside the fill, same alpha so the tint stays even
    for y in range(2, 35):
        s = _span(y, 36, 18, 33, 16)
        if s:
            d.rect(s[0], y, 1, 1, "#f1e6cd16")
            d.rect(s[1], y, 1, 1, "#f1e6cd16")
    return Asset(a, "last_move", anchor=(36, 18), scale_class="world")


@asset("board/check")
def check() -> Asset:
    frames = 4
    a = _hi_art(frames)
    rings = (
        ("#8a3324", "#a33f2a", "#b8482e"),
        ("#ff6a3c", "#ff7a4d", "#ff8a55"),
        ("#ffb15e", "#ffc06a", "#ffd77a"),
        ("#c4502f", "#d85a34", "#e06438"),
    )
    for f in range(1, frames + 1):
        b, d, g = a["base", f], a["detail", f], a["glow", f]
        dim, mid, bright = rings[f - 1]
        _fill_diamond(b, 36, 18, 31, 15, "#ff4a2a22")
        _outline_diamond(d, 36, 18, 34, 17, dim)
        if f in (2, 3):
            _outline_diamond(d, 36, 18, 33, 16, mid)
        if f == 3:
            _outline_diamond(d, 36, 18, 32, 16, bright)
            # four ember sparks at the points
            for x, y in ((36, 0), (36, 1), (0, 18), (1, 18),
                         (71, 18), (70, 18), (36, 35), (36, 34)):
                g.pixel(x, y, bright)
        if f == 4:
            _outline_diamond(d, 36, 18, 31, 16, mid)
        if f in (2, 3):
            g.pixels([(36, 16), (36, 17), (36, 19), (36, 20)], "#ffe0b0")
    return Asset(
        a,
        "check",
        anchor=(36, 18),
        cols=frames,
        tags=[Tag("check", 1, frames, 120, "forward")],
        scale_class="world",
    )


# ---------------------------------------------------------------------------
# candlelit hall


ROOM_W, ROOM_H = 960, 540
HORIZON = 372
ARCH_CX, ARCH_HW, ARCH_YS, ARCH_APEX = 320, 210, 300, 70


def _hash01(x: int, y: int, seed: int = 0) -> float:
    n = (x * 374761393 + y * 668265263 + seed * 2246822519) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def _vgrad(brush, x0: int, y0: int, x1: int, y1: int, stops: list) -> None:
    """Vertical gradient with a 1px Bayer dither between stops."""
    span = max(1, y1 - y0)
    for y in range(y0, y1 + 1):
        t = (y - y0) / span
        c0, c1, u = stops[0][1], stops[-1][1], 0.0
        for i in range(len(stops) - 1):
            t0, a = stops[i]
            t1, bb = stops[i + 1]
            if t <= t1 or i == len(stops) - 2:
                c0, c1 = a, bb
                u = (t - t0) / max(1e-6, t1 - t0)
                break
        u = max(0.0, min(1.0, u))
        for x in range(x0, x1 + 1):
            brush.pixel(x, y, c0 if u <= _bayer(x, y) else c1)


def _tint(img: Image.Image, cx: int, cy: int, rx: int, ry: int, color, strength: float,
          power: float = 1.8) -> None:
    """Blend existing pixels toward a light colour inside an ellipse."""
    px = img.load()
    w, h = img.size
    for y in range(max(0, cy - ry), min(h, cy + ry + 1)):
        for x in range(max(0, cx - rx), min(w, cx + rx + 1)):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if d >= 1.0:
                continue
            k = (1.0 - d) ** power * strength
            r, g, bb, a = px[x, y]
            nr, ng, nb, _ = mix((r, g, bb, 255), color, k)
            px[x, y] = (nr, ng, nb, a)


def _arch_span(y: int, cx: int, hw: int, ys: int, apex: int):
    """Inclusive x range of a pointed arch at row y."""
    if y >= ys:
        return cx - hw, cx + hw
    h = ys - apex
    c = (h * h - hw * hw) / (2 * hw)
    r = hw + c
    s = math.sqrt(max(0.0, r * r - (ys - y) ** 2))
    return int(round(cx + c - s)), int(round(cx - c + s))


def _arch_moulding(brush, cx: int, hw: int, ys: int, apex: int, band: int,
                   base, hi, lo, ink) -> None:
    """Carved stone band around a pointed arch, with voussoir joints."""
    h = ys - apex
    c = (h * h - hw * hw) / (2 * hw)
    r = hw + c
    # shadow cast by the moulding onto the wall
    for y in range(apex, ys + 1):
        x0, x1 = _arch_span(y, cx, hw, ys, apex)
        brush.rect(x0 - band - 2, y, 2, 1, ink)
        brush.rect(x1 + band, y, 2, 1, ink)
    for y in range(ys, HORIZON):
        brush.rect(cx - hw - band - 2, y, 2, 1, ink)
        brush.rect(cx + hw + band, y, 2, 1, ink)
    # band
    for y in range(apex, HORIZON):
        x0, x1 = _arch_span(y, cx, hw, ys, apex)
        # lit NW side
        brush.rect(x0 - band, y, band, 1, base)
        brush.rect(x0 - band, y, 1, 1, lo)
        brush.rect(x0 - 2, y, 2, 1, hi)
        # shaded SE side
        brush.rect(x1 + 1, y, band, 1,
                   mix(base, ink, 0.30) if y < ys else mix(base, ink, 0.30))
        brush.rect(x1 + 1, y, 1, 1, mix(hi, ink, 0.35))
        brush.rect(x1 + band - 1, y, 1, 1, lo)
    # voussoir joints across the curved band
    for side in (-1, 1):
        ccx = cx + c * side          # arc centre x for this side
        step = 0
        for y in range(apex + 7, ys, 11):
            x0, x1 = _arch_span(y, cx, hw, ys, apex)
            px = x0 if side < 0 else x1
            dx = px - ccx
            dy = y - ys
            ln = math.hypot(dx, dy) or 1.0
            ox = int(round(px + dx / ln * (band + 1)))
            oy = int(round(y + dy / ln * (band + 1)))
            brush.line(px, y, ox, oy, ink, 1)
            step += 1
    # vertical jamb joints below the spring
    for side in (-1, 1):
        x_edge = cx - hw if side < 0 else cx + hw
        for y in range(ys + 16, HORIZON, 34):
            brush.rect(x_edge - (band if side < 0 else -1), y, band, 1, ink)


def _keystone(brush, cx: int, y: int, base, hi, lo, ink) -> None:
    brush.poly([(cx - 10, y + 20), (cx - 7, y - 10), (cx + 7, y - 10),
                (cx + 10, y + 20)], base)
    brush.poly([(cx - 10, y + 20), (cx - 7, y - 10), (cx - 2, y - 10),
                (cx - 4, y + 20)], hi)
    brush.line(cx - 10, y + 20, cx - 7, y - 10, lo, 1)
    brush.line(cx + 10, y + 20, cx + 7, y - 10, ink, 1)
    brush.rect(cx - 3, y + 4, 6, 1, ink)



def _banner(brush, x0: int, y0: int, w: int, h: int, cloth, cloth_hi, cloth_lo,
            trim, band, emblem, emblem_hi, rod, kind: str = "crown") -> None:
    """Hanging banner with a rod, swallowtail and an emblem.

    ``x0, y0, w, h`` bound the cloth; the rod sits just above it.
    """
    cx = x0 + w // 2
    top = y0
    bot = y0 + h
    notch = bot - max(10, h // 7)

    # rod
    brush.rect(x0 - 3, y0 - 3, w + 6, 2, rod)
    brush.line(x0 - 3, y0 - 3, x0 + w + 2, y0 - 3, mix(rod, "#ffffff", 0.30), 1)
    brush.rect(x0 - 5, y0 - 5, 3, 6, rod)
    brush.rect(x0 + w + 2, y0 - 5, 3, 6, rod)

    def shape(ins: int):
        i = ins
        return [
            (x0 + i, y0 + i), (x0 + w - 1 - i, y0 + i),
            (x0 + w - 1 - i, y0 + 6 + i),
            (x0 + w - 1 - i, bot - 6 - i),
            (x0 + w - 5 - i, bot - i), (cx, notch), (x0 + 4 + i, bot - i),
            (x0 + i, bot - 6 - i), (x0 + i, y0 + 6 + i),
        ]

    # drop shadow on the wall
    brush.poly([(x + 3, y + 2) for x, y in shape(0)], "#08060d")
    brush.poly(shape(0), trim)
    brush.poly(shape(2), cloth)

    # folds: light catches the left, shadow gathers on the right
    ew = max(1, w // 5)
    brush.rect(x0 + 2, y0 + 2, ew, h - 9, mix(cloth, cloth_hi, 0.34))
    brush.rect(x0 + 2 + ew, y0 + 2, 1, h - 10, mix(cloth, cloth_lo, 0.35))
    brush.rect(x0 + w - 2 - max(1, w // 4), y0 + 3, max(1, w // 4), h - 10,
               mix(cloth, cloth_lo, 0.55))
    brush.rect(cx + 2, y0 + 3, 1, h - 14, mix(cloth, cloth_lo, 0.42))
    brush.rect(cx + 6, y0 + 3, 1, h - 16, mix(cloth, cloth_hi, 0.14))
    # the cloth darkens slightly under the rod
    brush.rect(x0 + 2, y0 + 2, w - 4, 2, mix(cloth, cloth_lo, 0.45))
    # top band
    brush.rect(x0 + 3, y0 + 5, w - 6, 3, band)
    brush.line(x0 + 3, y0 + 5, x0 + w - 4, y0 + 5, mix(band, "#ffffff", 0.20), 1)
    # emblem
    ey = y0 + h // 3
    if kind == "crown":
        brush.rect(cx - 5, ey + 4, 11, 2, emblem)
        brush.pixels([(cx - 5, ey), (cx - 5, ey + 1), (cx - 5, ey + 2),
                      (cx - 5, ey + 3),
                      (cx - 2, ey + 1), (cx - 2, ey + 2), (cx - 2, ey + 3),
                      (cx + 1, ey), (cx + 1, ey + 1), (cx + 1, ey + 2),
                      (cx + 1, ey + 3),
                      (cx + 4, ey + 1), (cx + 4, ey + 2), (cx + 4, ey + 3)], emblem)
        brush.pixels([(cx - 5, ey), (cx + 1, ey), (cx - 5, ey + 4),
                      (cx + 5, ey + 4), (cx - 3, ey + 2)], emblem_hi)
    else:
        brush.pixels([(cx - 4, ey + 2), (cx - 3, ey + 1), (cx - 2, ey),
                      (cx, ey), (cx + 2, ey), (cx + 3, ey + 1), (cx + 4, ey + 2),
                      (cx + 3, ey + 3), (cx + 2, ey + 4), (cx, ey + 4),
                      (cx - 2, ey + 4), (cx - 3, ey + 3)], emblem)
        brush.pixels([(cx, ey + 2), (cx - 1, ey + 2), (cx + 1, ey + 2),
                      (cx, ey + 1), (cx, ey + 3)], emblem_hi)
    # gold studs along the rod line
    for sx in (x0 + 4, cx, x0 + w - 5):
        brush.pixel(sx, y0 - 2, trim)


def _candelabra(brush, cx: int, base_y: int) -> None:
    """Three-candle floor stand, roughly 60px tall."""
    brass = mix(BOARD_GOLD[2], "#3a2410", 0.42)
    brass_hi = mix(BOARD_GOLD[3], "#ffffff", 0.10)
    brass_dk = mix(BOARD_GOLD[1], INK, 0.40)
    wax = mix("#e6d7b4", "#ffcf90", 0.25)
    wax_lo = "#b7a482"
    brush.ellipse(cx - 12, base_y - 5, 25, 6, brass_dk)
    brush.ellipse(cx - 10, base_y - 6, 21, 4, brass)
    brush.rect(cx - 2, base_y - 34, 4, 30, brass_dk)
    brush.rect(cx - 2, base_y - 34, 1, 30, brass_hi)
    brush.rect(cx - 13, base_y - 37, 27, 3, brass)
    brush.rect(cx - 13, base_y - 37, 27, 1, brass_hi)
    for ox, ch in ((-12, 10), (0, 14), (12, 9)):
        cup = base_y - 41
        brush.rect(cx + ox - 3, cup, 7, 4, brass)
        brush.rect(cx + ox - 3, cup, 7, 1, brass_hi)
        top = cup - ch
        brush.rect(cx + ox - 2, top, 5, ch, wax)
        brush.rect(cx + ox - 2, top, 1, ch, wax_lo)
        brush.rect(cx + ox + 2, top, 1, ch, mix(wax, wax_lo, 0.5))
        brush.pixel(cx + ox, top - 1, "#5a4020")
        # flame
        brush.pixel(cx + ox, top - 6, "#fff3cd")
        brush.rect(cx + ox - 1, top - 5, 3, 1, "#ffd77a")
        brush.rect(cx + ox - 1, top - 4, 3, 2, "#ffb75e")
        brush.pixel(cx + ox, top - 3, "#fff3cd")
        brush.rect(cx + ox - 1, top - 2, 3, 1, "#ff7a2a")
        brush.pixel(cx + ox, top - 1, "#ff7a2a")


@asset("board/bg_room")
def bg_room() -> Asset:
    a = Art(ROOM_W, ROOM_H, layers=("base", "detail", "glow"))
    b, d, g = a["base"], a["detail"], a["glow"]

    # -- shell -----------------------------------------------------------
    _vgrad(b, 0, 0, ROOM_W - 1, HORIZON - 1,
           [(0.0, "#08060d"), (0.28, "#0f0b16"), (0.62, "#171222"), (1.0, "#1c1629")])
    _vgrad(b, 0, HORIZON, ROOM_W - 1, ROOM_H - 1,
           [(0.0, "#191324"), (0.50, "#151020"), (1.0, "#0f0b17")])

    # -- ashlar wall -----------------------------------------------------
    for row, y in enumerate(range(44, 352, 40)):
        off = 30 if row % 2 else 0
        for x in range(-70 + off, ROOM_W + 70, 68):
            h = _hash01(x // 2, y // 2, 3)
            if h < 0.55:
                col = "#151121"
            elif h < 0.85:
                col = "#171322"
            else:
                col = "#131020"
            b.rect(x, y, 66, 38, col)
            if h > 0.68 and -8 < x < ROOM_W:
                b.line(max(0, x + 1), y, min(ROOM_W - 1, x + 64), y, "#1e1830", 1)
            b.line(max(0, x), y, max(0, x), y, "#0b0813", 1)

    # -- ceiling and cornice ---------------------------------------------
    b.rect(0, 0, ROOM_W, 40, "#07050c")
    b.rect(0, 40, ROOM_W, 6, "#141020")
    b.line(0, 40, ROOM_W - 1, 40, "#241d34", 1)
    b.line(0, 45, ROOM_W - 1, 45, "#07050c", 1)
    for x in range(24, ROOM_W, 96):
        b.rect(x, 46, 4, 6, "#100c1b")
        b.line(x, 46, x, 51, "#191426", 1)

    # -- main arch -------------------------------------------------------
    band = 8
    for y in range(ARCH_APEX, HORIZON):
        x0, x1 = _arch_span(y, ARCH_CX, ARCH_HW, ARCH_YS, ARCH_APEX)
        t = min(1.0, (y - ARCH_APEX) / max(1, ARCH_YS - ARCH_APEX))
        col = mix("#05040a", "#1e1729", round(t * 7) / 7)
        b.rect(x0, y, x1 - x0 + 1, 1, col)
    # inner shadow arch 16px inside the opening
    for y in range(ARCH_APEX + 16, ARCH_YS):
        x0, x1 = _arch_span(y, ARCH_CX, ARCH_HW - 16, ARCH_YS, ARCH_APEX + 16)
        d.rect(x0, y, 1, 1, "#211a30")
        d.rect(x1, y, 1, 1, "#0a0712")
    _arch_moulding(d, ARCH_CX, ARCH_HW, ARCH_YS, ARCH_APEX, band,
                   "#2c2440", "#40365c", "#1a1428", "#06040b")
    _keystone(d, ARCH_CX, ARCH_APEX + 4, "#2a2340", "#3a3154", "#171122", "#08060d")

    # -- quiet side bay --------------------------------------------------
    SX, SHW, SYS, SAP = 770, 150, 330, 150
    for y in range(SAP, HORIZON):
        x0, x1 = _arch_span(y, SX, SHW, SYS, SAP)
        t = min(1.0, (y - SAP) / max(1, HORIZON - SAP))
        b.rect(x0, y, x1 - x0 + 1, 1, mix("#06040b", "#120e1e", round(t * 5) / 5))
    _arch_moulding(d, SX, SHW, SYS, SAP, 5,
                   "#1b1628", "#252035", "#100c1b", "#07050c")

    # -- string course above the floor ----------------------------------
    b.rect(0, 356, ROOM_W, 5, "#1b1529")
    b.line(0, 356, ROOM_W - 1, 356, "#2b2339", 1)
    b.line(0, 360, ROOM_W - 1, 360, "#0c0915", 1)

    # -- floor in one point perspective ---------------------------------
    fys = [372, 382, 394, 408, 425, 446, 472, 504, 540]
    for i in range(len(fys) - 1):
        y0, y1 = fys[i], fys[i + 1]
        col = "#171122" if i % 2 == 0 else "#151020"
        b.rect(0, y0, ROOM_W, y1 - y0, col)
        b.line(0, y0, ROOM_W - 1, y0, "#0b0813", 1)
        if i < 4:
            b.line(0, y0 + 1, ROOM_W - 1, y0 + 1, "#1d1729", 1)
    vpx, vpy = 320, 300
    for xb in range(-320, 1340, 104):
        x_top = int(vpx + (xb - vpx) * (HORIZON - vpy) / (ROOM_H - vpy))
        b.line(x_top, HORIZON, xb, ROOM_H - 1, "#0b0813", 1)

    # -- skirting --------------------------------------------------------
    b.rect(0, HORIZON - 4, ROOM_W, 5, "#0c0915")
    b.line(0, HORIZON - 4, ROOM_W - 1, HORIZON - 4, "#241d34", 1)

    # -- floor grain -----------------------------------------------------
    for i in range(100):
        x = int(_hash01(i, 7, 1) * ROOM_W)
        y = HORIZON + int(_hash01(i, 9, 2) * (ROOM_H - HORIZON))
        d.pixel(x, y, "#211a30" if _hash01(i, 11, 3) < 0.5 else "#0c0915")

    # -- keep the HUD half quieter --------------------------------------
    _tint(b.image, 930, 250, 380, 380, "#05040a", 0.34, 1.1)

    # -- light pools -----------------------------------------------------
    for cx, base_y, strength in ((86, 516, 1.0), (566, 516, 0.95), (896, 504, 0.40)):
        _tint(b.image, cx, base_y, 178, 34, "#a95f1e", 0.50 * strength, 1.9)
        _tint(b.image, cx, base_y - 52, 96, 130, "#ffb75e", 0.12 * strength, 2.6)

    # -- banners ---------------------------------------------------------
    _banner(d, 52, 62, 30, 150, "#968b73", "#b3a78c", "#6f6656",
            "#9a7635", "#5f2b33", "#c99a3e", "#ffe6a8", "#6d5324", "crown")
    _banner(d, 548, 62, 30, 150, "#2c2440", "#3b3155", "#1c1729",
            "#6d6196", "#2b2050", "#ff7a4d", "#ffc48f", "#3f3360", "eye")
    _banner(d, 866, 86, 26, 118, "#221e32", "#302a45", "#151122",
            "#4a4363", "#1e1934", "#6d6196", "#a397cc", "#2c2645", "eye")

    # -- candelabra ------------------------------------------------------
    for cx, base_y in ((86, 516), (566, 516), (896, 504)):
        _candelabra(d, cx, base_y)

    # -- hot cores -------------------------------------------------------
    g.pixels([(86, 464), (566, 464), (896, 452)], "#fff3cd")
    g.pixels([(86, 465), (566, 465)], "#ffd77a")

    return Asset(a, "bg_room", anchor=(ROOM_W // 2, ROOM_H // 2), scale_class="world")


# ---------------------------------------------------------------------------
# vignette


@asset("board/vignette")
def vignette() -> Asset:
    a = Art(ROOM_W, ROOM_H, layers=("shade",))
    img = a["shade"].image
    px = img.load()
    for y in range(ROOM_H):
        for x in range(ROOM_W):
            dx = (x - ROOM_W / 2) / (ROOM_W / 2)
            dy = (y - ROOM_H / 2) / (ROOM_H / 2)
            dist = math.sqrt(dx * dx + dy * dy)
            t = max(0.0, (dist - 0.52) / 0.62)
            alpha = min(0.66, (t ** 1.8) * 0.78)
            step = round(alpha * 255 / 14) * 14
            if step <= 0:
                continue
            px[x, y] = (5, 3, 11, min(168, step))
    return Asset(a, "vignette", anchor=(ROOM_W // 2, ROOM_H // 2), scale_class="world")


# ---------------------------------------------------------------------------
# props


@asset("board/prop_candle")
def prop_candle() -> Asset:
    a = Art(24, 48, layers=("shadow", "base", "detail", "glow"))
    sh, b, d, g = a["shadow"], a["base"], a["detail"], a["glow"]
    sh.ellipse(4, 42, 16, 4, "#00000044")
    # stand
    b.ellipse(4, 39, 16, 5, "#7a5418")
    b.ellipse(5, 40, 14, 3, "#ac7a1d")
    b.rect(10, 41, 4, 5, "#6b4a15")
    b.rect(11, 41, 1, 4, "#c99a3e")
    # wax
    b.rect(9, 14, 6, 27, "#e6d7b4")
    b.rect(9, 14, 2, 27, "#c2b18d")
    b.ellipse(8, 13, 8, 3, "#efe3c4")
    b.ellipse(9, 14, 6, 2, "#f7efd9")
    d.pixel(12, 13, "#f7efd9")
    d.pixel(9, 17, "#f7efd9")
    # drips
    d.rect(9, 20, 1, 5, "#c2b18d")
    d.rect(14, 24, 1, 4, "#c2b18d")
    d.pixel(14, 28, "#e6d7b4")
    # wick and flame
    b.pixel(12, 12, "#3a2410")
    g.ellipse(2, 2, 20, 16, "#ffb75e44")
    b.pixel(12, 10, "#ff7a2a")
    b.rect(11, 7, 3, 4, "#ffb75e")
    b.pixel(12, 8, "#fff3cd")
    b.pixel(12, 11, "#fff3cd")
    d.pixel(11, 9, "#ffd77a")
    return Asset(a, "prop_candle", anchor=(12, 44), scale_class="world")


@asset("board/prop_banner_w")
def prop_banner_w() -> Asset:
    a = Art(32, 96, layers=("base", "detail"))
    b, d = a["base"], a["detail"]
    _banner(d, 4, 6, 24, 88, "#b0a489", "#cbbd9f", "#7c7058",
            "#b08a3a", "#6f2f38", "#e0ac4a", "#ffe6a8", "#8a6326", "crown")
    return Asset(a, "prop_banner_w", anchor=(16, 4), scale_class="world")


@asset("board/prop_banner_b")
def prop_banner_b() -> Asset:
    a = Art(32, 96, layers=("base", "detail"))
    b, d = a["base"], a["detail"]
    _banner(d, 4, 6, 24, 88, "#332b4a", "#463a63", "#201a33",
            "#7d70ac", "#2b2050", "#ff7a4d", "#ffc48f", "#453870", "eye")
    return Asset(a, "prop_banner_b", anchor=(16, 4), scale_class="world")


