"""UI lane: logo, nine-slice shell, buttons, card, icons, crest, fx, cursor.

Gambit's interface is carved violet-black stone with warm gold trim, lit from
the upper left, one 1px ink keyline. Nine-slice corners are self-contained: no
ornament crosses the declared slice, so the middle band stretches clean.

The logo is the only baked lettering in the project.
"""

from __future__ import annotations

import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from artkit import Art, Asset, Tag, alpha, mix, ramp, rgba
from palette import (
    FX_DUST, FX_EMBER, FX_GOLD, FX_WHITE, INK, INK_SOFT, IVORY_CRIMSON,
    IVORY_GOLD, IVORY_PLATE, IVORY_PLATE_DARK, OBS_EMBER, OBS_PLATE,
    OBS_PLATE_DARK, OBS_SILVER, OBS_VIOLET, PARCHMENT, PARCHMENT_DARK, UI_BG,
    UI_DANGER, UI_GOOD, UI_PANEL, UI_PANEL_LIGHT,
)
from registry import asset

# --- ramps derived from the shared palette (palette.py is read-only) --------
G = IVORY_GOLD
STONE = ramp(UI_PANEL, 5)
PARCH = ramp(PARCHMENT, 5)
DANGER = ramp(UI_DANGER, 5)
GOOD = ramp(UI_GOOD, 5)
DUST = ramp(FX_DUST, 4)
SCUFF = mix(UI_PANEL, PARCHMENT_DARK, 0.22)
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def _despeckle(a, rounds: int = 2) -> None:
    """Grow any isolated 1px speck into a 2px mark (no 4-neighbour orphans)."""
    for name in a.layer_names:
        for f in range(1, a.frames + 1):
            img = a[name, f].image
            px = img.load()
            w, h = img.size
            for _ in range(rounds):
                add = []
                for y in range(h):
                    for x in range(w):
                        if px[x, y][3] == 0:
                            continue
                        lone = True
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            nx, ny = x + dx, y + dy
                            if 0 <= nx < w and 0 <= ny < h and px[nx, ny][3]:
                                lone = False
                                break
                        if lone:
                            add.append((x, y))
                if not add:
                    break
                for x, y in add:
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < w and 0 <= ny < h:
                            px[nx, ny] = px[x, y]
                            break


# --- helpers ---------------------------------------------------------------
def _stamp(b, mask, origin, color):
    """Composite a flat colour through an L mask onto a brush."""
    full = Image.new("L", (b.art.w, b.art.h), 0)
    full.paste(mask, (int(origin[0]), int(origin[1])))
    over = Image.new("RGBA", (b.art.w, b.art.h), rgba(color))
    b.image.paste(over, (0, 0), full)


def _shift(mask, dx, dy):
    out = Image.new("L", mask.size, 0)
    out.paste(mask, (dx, dy))
    return out


def _grow(mask, weight=1):
    for _ in range(max(1, weight)):
        mask = mask.filter(ImageFilter.MaxFilter(3))
    return mask


def _carve(b, mask, origin, base, light, dark, ink=INK, inset=3):
    """Carved block: ink keyline, base fill, lit upper-left, shaded lower-right."""
    hi_hi = ImageChops.subtract(mask, _shift(mask, 1, 1))
    hi_lo = ImageChops.subtract(mask, _shift(mask, inset, inset))
    lo_hi = ImageChops.subtract(mask, _shift(mask, -1, -1))
    lo_lo = ImageChops.subtract(mask, _shift(mask, -inset, -inset))
    _stamp(b, ImageChops.subtract(_grow(mask, 1), mask), origin, ink)
    _stamp(b, mask, origin, base)
    _stamp(b, hi_lo, origin, light[1])
    _stamp(b, hi_hi, origin, light[0])
    _stamp(b, lo_lo, origin, dark[1])
    _stamp(b, lo_hi, origin, dark[0])


def _ring(b, cx, cy, r_out, r_in, color):
    for y in range(int(cy - r_out) - 1, int(cy + r_out) + 2):
        for x in range(int(cx - r_out) - 1, int(cx + r_out) + 2):
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            if r_in * r_in <= d2 <= r_out * r_out:
                b.pixel(x, y, color)


def _band(b, cx, cy, rx, ry, band, color):
    """Elliptical ring of roughly constant pixel thickness."""
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            e = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if abs(e - 1.0) <= band:
                b.pixel(x, y, color)


def _arc(b, cx, cy, r_out, r_in, a0, a1, color):
    """Annular arc. Angles in screen degrees: 0 east, 90 south, 270 north."""
    a0 %= 360
    while a1 <= a0:
        a1 += 360
    for y in range(int(cy - r_out) - 1, int(cy + r_out) + 2):
        for x in range(int(cx - r_out) - 1, int(cx + r_out) + 2):
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            if not r_in * r_in <= d2 <= r_out * r_out:
                continue
            ang = math.degrees(math.atan2(y - cy, x - cx)) % 360
            if ang < a0:
                ang += 360
            if ang <= a1:
                b.pixel(x, y, color)


def _dither_disc(b, cx, cy, rx, ry, color, density, block=1):
    if density <= 0:
        return
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 > 1:
                continue
            if BAYER[(int(y) // block) % 4][(int(x) // block) % 4] < density * 16:
                b.pixel(x, y, color)


def _diamond(b, cx, cy, r, color):
    b.poly([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], color)


def _star(b, cx, cy, r, color, diag=0, gap=2):
    for d in range(gap, r + 1):
        b.pixel(cx + d, cy, color)
        b.pixel(cx - d, cy, color)
        b.pixel(cx, cy + d, color)
        b.pixel(cx, cy - d, color)
    for d in range(gap, diag + 1):
        b.pixel(cx + d, cy + d, color)
        b.pixel(cx - d, cy + d, color)
        b.pixel(cx + d, cy - d, color)
        b.pixel(cx - d, cy - d, color)


def _glyph_mask(glyph, scale):
    gw, gh = len(glyph[0]), len(glyph)
    mask = Image.new("L", (gw * scale, gh * scale), 0)
    px = mask.load()
    for gy, row in enumerate(glyph):
        for gx, ch in enumerate(row):
            if ch == "#":
                for y in range(gy * scale, (gy + 1) * scale):
                    for x in range(gx * scale, (gx + 1) * scale):
                        px[x, y] = 255
    return mask


def _rect_mask(w, h, x, y, rw, rh):
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rectangle([x, y, x + rw - 1, y + rh - 1], fill=255)
    return mask


# ---------------------------------------------------------------------------
# logo - carved gold GAMBIT, crown above, rule below

FONT = {
    "G": (".#####.", "##...##", "##.....", "##..###", "##...##", "##...##", ".#####."),
    "A": ("..###..", ".##.##.", "##...##", "##...##", "#######", "##...##", "##...##"),
    "M": ("##...##", "###.###", "##.#.##", "##...##", "##...##", "##...##", "##...##"),
    "B": ("######.", "##...##", "##...##", "######.", "##...##", "##...##", "######."),
    "I": ("#######", "..###..", "..###..", "..###..", "..###..", "..###..", "#######"),
    "T": ("#######", "..###..", "..###..", "..###..", "..###..", "..###..", "..###.."),
}
WORD = "GAMBIT"
LOGO_LIGHT = (G[4], G[3])
LOGO_DARK = (G[0], G[1])


@asset("ui/logo")
def logo() -> Asset:
    a = Art(480, 160, layers=("bg", "border", "content"))
    c = a["content"]
    scale, gap = 8, 10
    gw = len(FONT["G"][0]) * scale
    word_w = len(WORD) * gw + (len(WORD) - 1) * gap
    x0 = (480 - word_w) // 2
    y0 = 72
    for i, ch in enumerate(WORD):
        mask = _glyph_mask(FONT[ch], scale)
        _carve(c, mask, (x0 + i * (gw + gap), y0), G[2], LOGO_LIGHT, LOGO_DARK, inset=3)

    # crown: five points, flared band
    crown = Image.new("L", (480, 160), 0)
    cd = ImageDraw.Draw(crown)
    cd.polygon([(204, 64), (204, 44), (208, 22), (215, 36), (223, 10), (231, 36),
                (240, 4), (249, 36), (257, 10), (265, 36), (272, 22), (276, 44),
                (276, 64)], fill=255)
    cd.rectangle([206, 46, 274, 63], fill=255)
    _carve(c, crown, (0, 0), G[2], LOGO_LIGHT, LOGO_DARK, inset=3)

    # crown band + jewels
    c.rect(207, 47, 66, 1, G[1])
    c.rect(207, 46, 66, 1, G[4])
    for j, gx in enumerate((212, 226, 240, 254, 268)):
        jewel = IVORY_CRIMSON[3] if j == 2 else G[3]
        _diamond(c, gx, 57, 3, G[0])
        _diamond(c, gx, 57, 2, jewel)
        c.pixel(gx - 1, 56, G[4])
    for tx, ty in ((208, 22), (223, 10), (240, 4), (257, 10), (272, 22)):
        c.circle(tx, ty, 2, G[0])
        c.circle(tx, ty, 1, G[4])
        c.pixel(tx - 1, ty - 1, PARCH[4])

    # rule + lockup diamond
    c.rect(158, 146, 164, 1, G[1])
    c.rect(158, 145, 164, 1, G[2])
    c.rect(196, 147, 88, 1, G[0])
    _diamond(c, 240, 145, 4, G[0])
    _diamond(c, 240, 145, 3, G[2])
    c.pixel(239, 144, G[4])

    return Asset(a, "logo", anchor=(240, 80), scale_class="ui")


# ---------------------------------------------------------------------------
# nine-slice shell - panel

PANEL_META = {"nine_slice": {"left": 12, "top": 12, "right": 12, "bottom": 12}}
BUTTON_META = {"nine_slice": {"left": 8, "top": 8, "right": 8, "bottom": 8}}


@asset("ui/panel")
def panel() -> Asset:
    a = Art(48, 48, layers=("bg", "border", "content"))
    bg = a["bg"]
    bg.rrect(0, 0, 48, 48, 5, INK)
    bg.rrect(1, 1, 46, 46, 4, STONE[2])
    bg.rect(4, 1, 40, 2, STONE[3])
    bg.rect(4, 45, 40, 2, STONE[1])

    bd = a["border"]
    bd.rrect(2, 2, 44, 44, 3, INK)
    bd.rrect(3, 3, 42, 42, 2, G[1])
    bd.rrect(3, 3, 42, 41, 2, G[2])
    bd.line(6, 3, 41, 3, G[4])
    bd.line(3, 6, 3, 41, G[4])
    bd.rrect(5, 5, 38, 38, 2, INK)
    bd.rrect(6, 6, 36, 36, 2, STONE[2])

    ct = a["content"]
    ct.rect(9, 6, 30, 1, mix(STONE[2], STONE[3], 0.55))
    ct.rect(9, 41, 30, 1, STONE[1])
    # sparse stone grain, corner-only so the stretched bands stay clean
    for x, y, w in ((6, 36, 3), (37, 10, 2), (12, 6, 2), (34, 38, 3)):
        ct.rect(x, y, w, 1, SCUFF)
    ct.pixel(9, 38, SCUFF)
    ct.pixel(38, 13, SCUFF)
    for cx, cy in ((7, 7), (40, 7), (7, 40), (40, 40)):
        _diamond(ct, cx, cy, 4, INK)
        _diamond(ct, cx, cy, 3, G[1])
        _diamond(ct, cx, cy, 2, G[2])
        ct.pixel(cx - 1, cy - 1, G[4])

    return Asset(a, "panel", anchor=(24, 24), scale_class="ui", meta=PANEL_META)


# ---------------------------------------------------------------------------
# nine-slice buttons - clearly different normal / hover / pressed

BUTTON_SPEC = {
    "normal": {"body": STONE[2], "top": mix(STONE[2], STONE[3], 0.55),
               "low": STONE[1], "gold": G[2], "hi": G[4], "lo": G[1],
               "rivet": G[3]},
    "hover": {"body": mix(STONE[3], STONE[2], 0.25),
              "top": mix(STONE[3], PARCHMENT, 0.10),
              "low": STONE[2], "gold": G[3], "hi": PARCH[4], "lo": G[1],
              "rivet": PARCH[3]},
    "pressed": {"body": STONE[1], "top": STONE[1], "low": STONE[0],
                "gold": G[1], "hi": G[2], "lo": G[0], "rivet": G[1]},
}


def _button(state: str) -> Asset:
    s = BUTTON_SPEC[state]
    a = Art(32, 32, layers=("bg", "border", "content"))
    bg = a["bg"]
    bg.rrect(0, 0, 32, 32, 5, INK)
    bg.rrect(1, 1, 30, 30, 4, s["body"])
    bg.rrect(2, 2, 28, 9, 3, s["top"])
    bg.rrect(2, 22, 28, 8, 3, s["low"])

    bd = a["border"]
    bd.rrect(2, 2, 28, 28, 3, INK)
    bd.rrect(3, 3, 26, 26, 2, s["lo"])
    bd.rrect(3, 3, 26, 25, 2, s["gold"])
    bd.line(6, 3, 25, 3, s["hi"])
    bd.line(3, 6, 3, 23, s["hi"])
    bd.rrect(4, 4, 24, 24, 2, s["body"])

    ct = a["content"]
    if state == "hover":
        ct.rrect(4, 4, 24, 24, 2, PARCH[4])
        ct.rrect(5, 5, 22, 22, 2, s["body"])
    elif state == "pressed":
        ct.rect(6, 4, 20, 3, INK_SOFT)
        ct.rect(4, 6, 3, 20, INK_SOFT)
        ct.rect(6, 26, 20, 1, G[2])
    for cx, cy in ((6, 6), (25, 6), (6, 25), (25, 25)):
        if state == "hover":
            ct.rect(cx - 1, cy - 1, 2, 2, s["rivet"])
            ct.pixel(cx - 1, cy - 1, PARCH[4])
        else:
            ct.pixel(cx, cy, s["rivet"])

    name = "button" if state == "normal" else f"button_{state}"
    return Asset(a, name, anchor=(16, 16), scale_class="ui", meta=BUTTON_META)


@asset("ui/button")
def button() -> Asset:
    return _button("normal")


@asset("ui/button_hover")
def button_hover() -> Asset:
    return _button("hover")


@asset("ui/button_pressed")
def button_pressed() -> Asset:
    return _button("pressed")


# ---------------------------------------------------------------------------
# promotion card - empty centre, double gold frame, corner flourishes

@asset("ui/card_promotion")
def card_promotion() -> Asset:
    a = Art(96, 120, layers=("bg", "border", "content"))
    bg = a["bg"]
    bg.rrect(0, 0, 96, 120, 7, INK)
    bg.rrect(1, 1, 94, 118, 6, G[1])
    bg.rrect(1, 1, 94, 117, 6, G[2])
    bg.line(14, 1, 81, 1, G[4])
    bg.line(1, 14, 1, 105, G[4])
    bg.line(14, 118, 81, 118, G[0])
    bg.line(94, 14, 94, 105, G[0])
    bg.rrect(4, 4, 88, 112, 5, INK)
    bg.rrect(5, 5, 86, 110, 4, STONE[2])
    bg.rrect(6, 6, 84, 10, 3, mix(STONE[2], STONE[3], 0.4))
    bg.rrect(6, 106, 84, 9, 3, STONE[1])
    bg.rect(12, 21, 72, 1, INK_SOFT)
    bg.rect(12, 22, 72, 1, G[1])
    bg.rect(16, 104, 64, 1, G[1])
    # stone grain, away from the centre
    for x, y, w in ((8, 28, 3), (84, 40, 2), (9, 88, 2), (80, 96, 3), (12, 20, 2)):
        bg.rect(x, y, w, 1, SCUFF)

    bd = a["border"]
    bd.line(10, 10, 85, 10, G[1])
    bd.line(10, 109, 85, 109, G[1])
    bd.line(10, 10, 10, 109, G[1])
    bd.line(85, 10, 85, 109, G[1])
    for x, y in ((10, 10), (85, 10), (10, 109), (85, 109)):
        bd.pixel(x, y, G[4])

    ct = a["content"]
    for cx, cy, sx, sy in ((14, 14, 1, 1), (81, 14, -1, 1),
                           (14, 105, 1, -1), (81, 105, -1, -1)):
        ct.line(cx, cy, cx + sx * 7, cy, G[2])
        ct.line(cx, cy, cx, cy + sy * 7, G[2])
        ct.pixel(cx, cy, G[4])
        ct.pixel(cx + sx * 7, cy, G[1])
    return Asset(a, "card_promotion", anchor=(48, 60), scale_class="ui")


# ---------------------------------------------------------------------------
# 24x24 icons - one silhouette, one 1px ink keyline

def _icon(name: str, painter) -> Asset:
    a = Art(24, 24, layers=("bg", "border", "content"))
    painter(a["content"])
    a.outline("content", INK, target="border")
    return Asset(a, name, anchor=(12, 12), scale_class="ui")


def _undo_paint(b, flip: bool) -> None:
    if not flip:
        _arc(b, 12, 13, 8, 5, 295, 245, G[2])
        b.poly([(2, 4), (9, 2), (10, 9)], G[2])
        b.pixel(3, 4, G[4])
        b.pixel(8, 3, G[3])
    else:
        _arc(b, 12, 13, 8, 5, 245, 655, G[2])
        b.poly([(21, 4), (14, 2), (13, 9)], G[2])
        b.pixel(20, 4, G[4])
        b.pixel(15, 3, G[3])


def _home_paint(b) -> None:
    b.poly([(12, 3), (21, 12), (3, 12)], G[2])
    b.poly([(12, 5), (18, 11), (6, 11)], G[3])
    b.rect(5, 12, 14, 9, PARCH[2])
    b.rect(5, 12, 7, 9, PARCH[3])
    b.rect(18, 12, 1, 9, PARCH[1])
    b.rect(10, 15, 5, 6, INK_SOFT)
    b.rect(11, 16, 3, 5, STONE[0])
    b.pixel(12, 18, G[3])
    b.rect(16, 6, 3, 6, G[1])
    b.rect(16, 6, 1, 6, G[3])


def _speaker(b) -> None:
    b.poly([(3, 9), (6, 9), (11, 5), (11, 19), (6, 15), (3, 15)], PARCH[2])
    b.poly([(3, 9), (6, 9), (8, 9), (8, 15), (6, 15), (3, 15)], PARCH[3])
    b.pixel(10, 7, PARCH[4])


def _sound_on_paint(b) -> None:
    _speaker(b)
    _arc(b, 11, 12, 4, 3, 305, 415, G[2])
    _arc(b, 11, 12, 7, 6, 305, 415, G[2])


def _sound_off_paint(b) -> None:
    _speaker(b)
    b.line(14, 8, 20, 15, DANGER[1], 3)
    b.line(14, 9, 19, 15, DANGER[3], 1)
    b.line(20, 8, 14, 15, DANGER[1], 3)
    b.line(20, 9, 15, 15, DANGER[3], 1)


@asset("ui/icon_undo")
def icon_undo() -> Asset:
    return _icon("icon_undo", lambda b: _undo_paint(b, False))


@asset("ui/icon_restart")
def icon_restart() -> Asset:
    return _icon("icon_restart", lambda b: _undo_paint(b, True))


@asset("ui/icon_home")
def icon_home() -> Asset:
    return _icon("icon_home", _home_paint)


@asset("ui/icon_sound_on")
def icon_sound_on() -> Asset:
    return _icon("icon_sound_on", _sound_on_paint)


@asset("ui/icon_sound_off")
def icon_sound_off() -> Asset:
    return _icon("icon_sound_off", _sound_off_paint)


def _crown_paint(b, plate, shade, trim, gem) -> None:
    b.poly([(4, 16), (4, 7), (8, 12), (12, 4), (16, 12), (20, 7), (20, 16)], plate[2])
    b.rect(4, 14, 17, 4, plate[2])
    b.rect(4, 17, 17, 1, shade)
    b.rect(4, 14, 17, 1, trim[2])
    b.rect(5, 13, 15, 1, trim[1])
    for tx, ty in ((4, 7), (12, 4), (20, 7)):
        b.pixel(tx, ty - 1, trim[3])
        b.pixel(tx - 1, ty, trim[2])
        b.pixel(tx, ty, gem)
    for gx in (8, 12, 16):
        b.pixel(gx, 15, trim[3])


def _crown_w_paint(b) -> None:
    _crown_paint(b, IVORY_PLATE, IVORY_PLATE_DARK[2], IVORY_GOLD, IVORY_CRIMSON[3])


def _crown_b_paint(b) -> None:
    _crown_paint(b, OBS_PLATE, OBS_PLATE_DARK[2], OBS_VIOLET, OBS_EMBER)


def _swords_paint(b) -> None:
    # far sword: tip upper-left, hilt lower-right
    b.line(19, 19, 5, 5, INK, 5)
    b.line(16, 16, 6, 6, OBS_SILVER[1], 2)
    b.line(16, 15, 6, 6, OBS_SILVER[4], 1)
    b.line(13, 19, 19, 13, INK, 3)
    b.line(14, 19, 19, 14, G[2], 1)
    b.circle(19, 19, 2, INK)
    b.circle(19, 19, 1, G[3])
    _diamond(b, 5, 5, 2, INK)
    _diamond(b, 5, 5, 1, OBS_SILVER[4])
    # near sword: tip upper-right, hilt lower-left
    b.line(5, 19, 19, 5, INK, 5)
    b.line(8, 16, 18, 6, OBS_SILVER[1], 2)
    b.line(8, 15, 18, 5, OBS_SILVER[4], 1)
    b.line(5, 13, 11, 19, INK, 3)
    b.line(5, 14, 10, 19, G[2], 1)
    b.circle(5, 19, 2, INK)
    b.circle(5, 19, 1, G[3])
    _diamond(b, 19, 5, 2, INK)
    _diamond(b, 19, 5, 1, OBS_SILVER[4])


def _check_paint(b) -> None:
    b.line(4, 12, 9, 17, GOOD[2], 4)
    b.line(9, 17, 20, 5, GOOD[2], 4)
    b.circle(9, 17, 2, GOOD[2])
    b.line(4, 11, 8, 15, GOOD[3], 1)
    b.line(10, 15, 19, 5, GOOD[4], 1)
    b.pixel(3, 11, GOOD[3])


def _clock_paint(b) -> None:
    b.circle(12, 13, 8, PARCH[2])
    _ring(b, 12, 13, 8, 7, G[2])
    b.circle(12, 13, 6, PARCH[1])
    b.circle(12, 13, 5, PARCH[2])
    _arc(b, 12, 13, 8, 7, 200, 330, G[4])
    for tx, ty in ((12, 6), (12, 20), (5, 13), (19, 13)):
        b.pixel(tx, ty, G[1])
    b.line(12, 13, 12, 8, INK, 2)
    b.line(11, 12, 16, 15, INK, 2)
    b.pixel(12, 13, G[2])
    b.rect(10, 2, 4, 2, G[2])
    b.rect(10, 2, 2, 1, G[3])


@asset("ui/icon_crown_w")
def icon_crown_w() -> Asset:
    return _icon("icon_crown_w", _crown_w_paint)


@asset("ui/icon_crown_b")
def icon_crown_b() -> Asset:
    return _icon("icon_crown_b", _crown_b_paint)


@asset("ui/icon_swords")
def icon_swords() -> Asset:
    return _icon("icon_swords", _swords_paint)


@asset("ui/icon_check")
def icon_check() -> Asset:
    return _icon("icon_check", _check_paint)


@asset("ui/icon_clock")
def icon_clock() -> Asset:
    return _icon("icon_clock", _clock_paint)


# ---------------------------------------------------------------------------
# crest - crown over crossed swords and a violet shield

@asset("ui/crest")
def crest() -> Asset:
    a = Art(96, 96, layers=("bg", "border", "swords", "shield", "crown", "fx"))
    sw = a["swords"]

    # far sword: tip upper-left, hilt lower-right
    sw.line(84, 86, 14, 16, INK, 6)
    sw.line(80, 82, 17, 20, OBS_SILVER[1], 3)
    sw.line(80, 81, 16, 21, OBS_SILVER[4], 1)
    sw.line(70, 84, 82, 72, INK, 5)
    sw.line(72, 83, 81, 74, G[2], 2)
    sw.circle(84, 86, 4, INK)
    sw.circle(84, 86, 3, G[1])
    sw.circle(83, 85, 1, G[4])
    _diamond(sw, 14, 16, 4, INK)
    _diamond(sw, 14, 16, 2, OBS_SILVER[4])

    # near sword: tip upper-right, hilt lower-left
    sw.line(12, 86, 82, 16, INK, 6)
    sw.line(16, 82, 79, 20, OBS_SILVER[1], 3)
    sw.line(17, 82, 80, 19, OBS_SILVER[4], 1)
    sw.line(14, 72, 26, 84, INK, 5)
    sw.line(15, 73, 24, 82, G[2], 2)
    sw.circle(12, 86, 4, INK)
    sw.circle(12, 86, 3, G[1])
    sw.circle(11, 85, 1, G[4])
    _diamond(sw, 82, 16, 4, INK)
    _diamond(sw, 82, 16, 2, OBS_SILVER[4])

    sh = a["shield"]
    sh.poly([(20, 30), (76, 30), (76, 60), (48, 94), (20, 60)], INK)
    sh.poly([(22, 32), (74, 32), (74, 60), (48, 91), (22, 60)], G[1])
    sh.poly([(23, 33), (73, 33), (73, 59), (48, 89), (23, 59)], G[2])
    sh.line(23, 35, 23, 57, G[4])
    sh.line(26, 33, 71, 33, G[4])
    sh.line(73, 35, 73, 57, G[0])
    sh.poly([(26, 36), (48, 36), (48, 84), (26, 56)], OBS_PLATE[3])
    sh.poly([(48, 36), (70, 36), (70, 56), (48, 84)], OBS_PLATE[1])
    sh.poly([(31, 70), (48, 52), (65, 70), (65, 77), (48, 59), (31, 77)], G[2])
    sh.line(32, 69, 48, 53, G[4])
    _diamond(sh, 48, 44, 5, INK)
    _diamond(sh, 48, 44, 4, OBS_EMBER)
    sh.pixel(47, 43, FX_WHITE)

    crown = Image.new("L", (96, 96), 0)
    cd = ImageDraw.Draw(crown)
    cd.polygon([(26, 38), (26, 25), (30, 14), (36, 25), (41, 8), (44, 17),
                (48, 3), (52, 17), (55, 8), (60, 25), (66, 14), (70, 25),
                (70, 38)], fill=255)
    cd.rectangle([27, 30, 69, 37], fill=255)
    _carve(a["crown"], crown, (0, 0), G[2], LOGO_LIGHT, LOGO_DARK, inset=3)
    cr = a["crown"]
    cr.rect(28, 31, 41, 1, G[1])
    cr.rect(28, 30, 41, 1, G[4])
    for gx in (33, 41, 48, 55, 63):
        _diamond(cr, gx, 34, 2, G[0])
        _diamond(cr, gx, 34, 1, IVORY_CRIMSON[3] if gx == 48 else G[4])
    for tx, ty in ((30, 14), (41, 8), (48, 3), (55, 8), (66, 14)):
        cr.circle(tx, ty, 2, G[0])
        cr.circle(tx, ty, 1, G[4])

    fx = a["fx"]
    fx.pixel(82, 78, G[3])
    fx.pixel(81, 78, G[3])
    fx.pixel(82, 77, G[3])
    fx.pixel(16, 74, G[2])
    fx.pixel(15, 74, G[2])
    fx.pixel(16, 73, G[2])

    return Asset(a, "crest", anchor=(48, 48), scale_class="ui")


# ---------------------------------------------------------------------------
# FX - capture burst, spark, check ring, dust, glow

@asset("ui/fx/fx_capture")
def fx_capture() -> Asset:
    a = Art(48, 48, layers=("glow", "core", "fx"), frames=8)
    c = 24
    rings = {2: (9, 2, 3), 3: (14, 3, 3), 4: (19, 3, 2),
             5: (22, 2, 2), 6: (23, 1, 1), 7: (23, 1, 0)}
    cores = {1: 5, 2: 4, 3: 3, 4: 1}
    rays = {1: 9, 2: 13, 3: 17}
    for f in range(1, 9):
        g, core, fx = a["glow", f], a["core", f], a["fx", f]
        if f in rings:
            r, t, ci = rings[f]
            _band(g, c, c, r, r, t / r, G[ci])
            if f <= 4:
                _band(g, c, c, r - 1, r - 1, 1.2 / max(1, r - 1), G[4])
        if f in cores:
            cr = cores[f]
            if cr > 1:
                core.circle(c, c, cr, FX_WHITE)
                core.circle(c, c, cr - 1, G[4])
            else:
                core.pixel(c, c, FX_WHITE)
            for k in range(8):
                if f not in rays:
                    break
                ang = math.radians(k * 45 + 22)
                ln = rays[f]
                fx.line(c, c, round(c + math.cos(ang) * ln),
                        round(c + math.sin(ang) * ln),
                        FX_WHITE if f == 1 else G[3], 1)
        if 3 <= f <= 5:
            rad = min(22, rings[f][0] + 3)
            for k in range(4):
                ang = math.radians(45 + k * 90 + f * 7)
                px = round(c + math.cos(ang) * rad)
                py = round(c + math.sin(ang) * rad)
                _diamond(fx, px, py, 2, G[3] if f < 5 else G[2])
        if f == 6:
            for k in range(4):
                ang = math.radians(45 + k * 90)
                fx.rect(round(c + math.cos(ang) * 18),
                        round(c + math.sin(ang) * 18), 2, 2, G[2])
        if f == 7:
            for px, py in ((11, 38), (36, 11)):
                fx.rect(px, py, 2, 2, G[1])
        if f == 8:
            for px, py in ((8, 40), (38, 8)):
                fx.rect(px, py, 2, 2, G[1])
    _despeckle(a)
    return Asset(a, "fx_capture", anchor=(24, 24), cols=8, scale_class="ui",
                 tags=[Tag("capture", 1, 8, 55, "once")])


@asset("ui/fx/fx_spark")
def fx_spark() -> Asset:
    a = Art(16, 16, layers=("core", "fx"), frames=6)
    c = 8
    for f in range(1, 7):
        core, fx = a["core", f], a["fx", f]
        if f == 1:
            core.rect(7, 7, 2, 2, FX_WHITE)
        elif f == 2:
            core.rect(7, 7, 2, 2, FX_WHITE)
            _star(fx, c, c, 3, G[4], diag=0, gap=2)
        elif f == 3:
            core.rect(6, 6, 3, 3, FX_WHITE)
            _star(fx, c, c, 5, G[3], diag=3, gap=2)
            _star(fx, c, c, 3, G[3], diag=0, gap=2)
        elif f == 4:
            core.rect(6, 6, 3, 3, G[4])
            _star(fx, c, c, 7, G[3], diag=4, gap=2)
        elif f == 5:
            core.rect(7, 7, 2, 2, G[4])
            _star(fx, c, c, 7, G[2], diag=3, gap=3)
        else:
            for x, y in ((3, 3), (11, 3), (3, 11), (11, 11)):
                fx.rect(x, y, 2, 2, G[2])
            fx.rect(7, 7, 2, 2, G[1])
    _despeckle(a)
    return Asset(a, "fx_spark", anchor=(8, 8), cols=6, scale_class="ui",
                 tags=[Tag("spark", 1, 6, 45, "once")])


@asset("ui/fx/fx_check")
def fx_check() -> Asset:
    a = Art(96, 96, layers=("ring", "ticks"), frames=6)
    radii = (38, 41, 43, 45, 43, 41)
    haze = alpha(UI_DANGER, 0.45)
    for f in range(1, 7):
        ring, tk = a["ring", f], a["ticks", f]
        r = radii[f - 1]
        _band(ring, 48, 48, r, r, 3.0 / r, haze)
        _band(ring, 48, 48, r - 10, r - 10, 2.0 / (r - 10), haze)
        _band(tk, 48, 48, r - 3, r - 3, 1.2 / (r - 3), DANGER[3])
        for a0 in (28, 118, 208, 298):
            _arc(tk, 48, 48, r + 3, r - 1, a0, a0 + 34, FX_EMBER)
        for ang in (0, 90, 180, 270):
            px = round(48 + math.cos(math.radians(ang)) * r)
            py = round(48 + math.sin(math.radians(ang)) * r)
            _diamond(tk, px, py, 2, DANGER[3])
    _despeckle(a)
    return Asset(a, "fx_check", anchor=(48, 48), cols=6, scale_class="ui",
                 tags=[Tag("pulse", 1, 6, 110)])


@asset("ui/fx/fx_dust")
def fx_dust() -> Asset:
    a = Art(32, 16, layers=("dust", "fx"), frames=8)
    cfg = ((4, 2, 1.0), (5, 3, 1.0), (6, 3, 1.0), (7, 4, 1.0),
           (8, 4, 0.7), (9, 4, 0.5), (10, 3.5, 0.35), (10.5, 3, 0.25))
    for f in range(1, 9):
        dust = a["dust", f]
        s, r, dens = cfg[f - 1]
        for side in (-1, 1):
            cx = round(16 + side * s)
            cy = 11 - f // 3
            rx = r
            ry = max(2, round(r * 0.7))
            if dens >= 1:
                dust.ellipse(cx - rx, cy - ry, rx * 2 + 1, ry * 2 + 1, DUST[2])
                dust.ellipse(cx - rx, cy - ry, max(1, rx), max(1, ry), DUST[3])
                if rx > 2:
                    dust.ellipse(cx - 1, cy + ry - 1, max(1, rx - 1),
                                 max(1, ry - 1), DUST[1])
            else:
                _dither_disc(dust, cx, cy, rx, ry, DUST[2], dens, block=2)
                _dither_disc(dust, cx - 1, cy - 1, max(1, rx - 1),
                             max(1, ry - 1), DUST[3], dens, block=2)
        if f >= 5:
            fx = a["fx", f]
            fx.rect(14, 3, 2, 2, DUST[1])
            fx.rect(round(16 - s), 6, 2, 2, DUST[2])
    _despeckle(a)
    return Asset(a, "fx_dust", anchor=(16, 12), cols=8, scale_class="ui",
                 tags=[Tag("dust", 1, 8, 70, "once")])


@asset("ui/fx/fx_glow")
def fx_glow() -> Asset:
    a = Art(64, 64, layers=("glow",))
    b = a["glow"]
    c = 31.5
    for y in range(64):
        for x in range(64):
            d = math.hypot(x - c, y - c) / 31.5
            if d >= 1:
                continue
            steps = (1 - d) ** 1.35 * 15
            lo = int(steps)
            th = (BAYER[y % 4][x % 4] + 0.5) / 16
            lvl = lo + (1 if steps - lo > th else 0)
            if lvl <= 0:
                continue
            col = mix(FX_WHITE, FX_GOLD, min(1.0, d * 2.1))
            if d > 0.55:
                col = mix(col, G[1], min(1.0, (d - 0.55) / 0.45))
            b.pixel(x, y, alpha(col, min(0.95, lvl / 15 * 0.95)))
    _despeckle(a)
    return Asset(a, "fx_glow", anchor=(32, 32), scale_class="ui")


@asset("ui/cursor")
def cursor() -> Asset:
    a = Art(16, 16, layers=("bg", "border", "content"))
    c = a["content"]
    c.poly([(2, 2), (2, 12), (5, 9), (7, 13), (9, 12), (7, 8), (12, 8)], G[2])
    c.line(3, 3, 3, 10, G[4])
    c.pixel(3, 3, PARCH[4])
    c.line(5, 10, 10, 8, G[1])
    a.outline("content", INK, target="border")
    return Asset(a, "cursor", anchor=(2, 2), scale_class="ui")

