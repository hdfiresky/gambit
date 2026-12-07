"""Shared piece-animation kit.

Every piece is 72x104, anchored at the feet. The builder emits the same tag set
for all twelve pieces so the game can drive any of them the same way:

    idle            4 frames   breathing loop
    move            6 frames   hover-glide with dust
    spawn           5 frames   rise + fade in (once)
    attack_<dir>    4 frames   lunge + swing toward one of 8 directions (once)
    die             7 frames   flash, collapse, fade out (once)

Piece artists write one ``draw(a, pose)`` function per kind and call
``build_piece``; they never touch tags, sheet layout or anchors.

Layer order (bottom to top) is fixed so the keyline sits under the character:
    shadow, line, cape, body, armor, weapon, head, fx
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

from PIL import Image, ImageChops, ImageFilter

from artkit import Art, Asset, Tag, rgba

from palette import DIRECTIONS, DIR_VECTORS, FX_GOLD, FX_WHITE, INK, SHADOW, SIDES, side_of

W, H = 72, 104
ANCHOR = (36, 98)
COLS = 8
LAYERS = ("shadow", "line", "cape", "body", "armor", "weapon", "head", "fx")

IDLE_FRAMES = 4
MOVE_FRAMES = 6
SPAWN_FRAMES = 5
ATTACK_FRAMES = 4
DIE_FRAMES = 7


@dataclass
class Pose:
    """Everything a piece's draw function needs to know about this frame."""

    anim: str
    index: int            # 0-based frame inside the animation
    count: int
    dirname: str | None = None
    t: float = 0.0        # 0..1 progress through the animation
    bob: int = 0          # vertical breathing / hover offset (negative = up)
    dx: int = 0           # whole-body lunge offset
    dy: int = 0
    lean: float = 0.0     # -1..1 body lean, positive = toward attack
    swing: float = 0.0    # 0..1 weapon extension
    sink: int = 0         # extra downward offset (death)
    crouch: int = 0       # 0..1 squash for impact frames
    flash: float = 0.0    # 0..1 white hit flash
    alpha: float = 1.0    # 0..1 opacity

    @property
    def dir(self) -> tuple[int, int]:
        return DIR_VECTORS.get(self.dirname or "s", (0, 1))


def _make_pose(anim: str, i: int, n: int, dirname: str | None) -> Pose:
    p = Pose(anim=anim, index=i, count=n, dirname=dirname)
    p.t = i / max(1, n - 1)
    if anim == "idle":
        p.bob = (0, -1, -1, 0)[i % 4]
    elif anim == "move":
        s = math.sin(math.pi * (i + 0.5) / n)
        p.bob = -round(s * 5)
        p.crouch = 0.0
    elif anim == "spawn":
        p.alpha = 0.15 + 0.85 * p.t
        p.sink = round((1.0 - p.t) * 8)
        p.bob = -round((1.0 - p.t) * 2)
    elif anim == "attack":
        # 0 windup, 1 strike, 2 follow-through, 3 settle
        s = (0.0, 1.0, 0.75, 0.25)[min(i, 3)]
        vx, vy = DIR_VECTORS[dirname or "s"]
        reach = 3 if (vx and vy) else 4
        p.dx = round(vx * reach * s)
        p.dy = round(vy * reach * s)
        p.lean = s * (1 if vx == 0 else (0.75 if vx > 0 else -0.75))
        p.swing = s
        p.crouch = 0.6 if i == 0 else (0.0 if i == 2 else 0.3)
        if i == 1:
            p.flash = 0.0
    elif anim == "die":
        p.t = i / (n - 1)
        p.flash = 1.0 if i == 0 else 0.0
        if i >= 2:
            p.alpha = max(0.0, 1.0 - (i - 1) / (n - 1))
        p.sink = round(p.t * 5)
        p.lean = -0.4 * p.t
    return p


# ---------------------------------------------------------------------------
# post


def _sprite_alpha(img: Image.Image) -> Image.Image:
    return img.getchannel("A")


def apply_flash(img: Image.Image, amount: float, color: str = FX_WHITE) -> Image.Image:
    if amount <= 0:
        return img
    out = img.copy()
    tint = Image.new("RGBA", out.size, rgba(color))
    mask = _sprite_alpha(out).point(lambda v: int(v * max(0.0, min(1.0, amount))))
    tint.putalpha(mask)
    out.alpha_composite(tint)
    return out


def apply_fade(img: Image.Image, alpha: float) -> Image.Image:
    if alpha >= 0.999:
        return img
    out = img.copy()
    out.putalpha(_sprite_alpha(out).point(lambda v: int(v * max(0.0, min(1.0, alpha)))))
    return out


def keyline(a: Art, f: int = 1, color: str = INK, layers: tuple[str, ...] | None = None) -> None:
    """One-pixel keyline around the union of the character layers."""
    names = layers or ("cape", "body", "armor", "weapon", "head")
    union = Image.new("RGBA", (a.w, a.h), (0, 0, 0, 0))
    for name in names:
        union.alpha_composite(a[name, f].image)
    alpha = union.getchannel("A")
    if not alpha.getbbox():
        return
    ring = ImageChops.subtract(alpha.filter(ImageFilter.MaxFilter(3)), alpha)
    ink = Image.new("RGBA", (a.w, a.h), (0, 0, 0, 0))
    ink.paste(rgba(color), (0, 0, a.w, a.h), ring)
    a["line", f].image.alpha_composite(ink)


# ---------------------------------------------------------------------------
# drawing helpers


def seg(x0: int, y0: int, x1: int, y1: int):
    """Integer Bresenham points, inclusive."""
    pts = []
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        pts.append((x0, y0))
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy
    return pts


def limb(brush, x0: int, y0: int, x1: int, y1: int, color, w: int = 2) -> None:
    for x, y in seg(x0, y0, x1, y1):
        brush.rect(x - w // 2, y, w, 1, color)


def ground_shadow(a: Art, cx: int, cy: int, w: int, h: int, alpha: int = 0x66) -> None:
    a["shadow"].ellipse(cx - w // 2, cy - h // 2, w, h, f"#000000{alpha:02x}")


def dust(brush, cx: int, cy: int, spread: int, color: str = FX_GOLD, count: int = 6) -> None:
    """Soft dust ring with a couple of bright grains."""
    brush.ellipse(cx - spread, cy - 2, spread * 2, 4, f"{color}44")
    for k in range(count):
        ang = (k / count) * math.tau
        x = round(cx + math.cos(ang) * spread * 0.8)
        y = round(cy + math.sin(ang) * 2)
        brush.pixel(x, y, f"{color}99")


def slash(brush, cx: int, cy: int, dirname: str, radius: float, color: str,
          thickness: int = 2, span: float = 0.9) -> None:
    """A crescent sweeping across the attack direction."""
    vx, vy = DIR_VECTORS[dirname]
    base = math.atan2(vy, vx)
    for k in range(7):
        u = (k / 6 - 0.5) * span
        ang = base + u
        r = radius * (0.75 + 0.25 * math.cos(u * math.pi))
        x = round(cx + math.cos(ang) * r)
        y = round(cy + math.sin(ang) * r)
        if thickness <= 1:
            brush.pixel(x, y, color)
        else:
            brush.rect(x - thickness // 2, y - thickness // 2, thickness, thickness, color)


def impact(brush, cx: int, cy: int, radius: int, color: str = FX_GOLD) -> None:
    for k in range(8):
        ang = k * math.tau / 8
        for r in range(1, radius + 1):
            if r == radius or r == 1:
                brush.pixel(round(cx + math.cos(ang) * r), round(cy + math.sin(ang) * r), color)


def shards(brush, cx: int, cy: int, spread: int, color: str = FX_GOLD, seed: int = 0) -> None:
    """Deterministic debris for death frames."""
    pts = ((0, -1), (1, 0), (0, 1), (-1, 0), (1, -1), (-1, 1), (1, 1), (-1, -1))
    for k, (dx, dy) in enumerate(pts):
        r = spread * (0.45 + ((k * 7 + seed * 3) % 10) / 12)
        brush.pixel(round(cx + dx * r), round(cy + dy * r * 0.5), color)


# ---------------------------------------------------------------------------
# builder


def build_piece(
    name: str,
    draw: Callable[[Art, Pose], None],
    *,
    side: str,
    w: int = W,
    h: int = H,
    anchor: tuple[int, int] = ANCHOR,
    cols: int = COLS,
    idle_frames: int = IDLE_FRAMES,
    move_frames: int = MOVE_FRAMES,
    spawn_frames: int = SPAWN_FRAMES,
    attack_frames: int = ATTACK_FRAMES,
    die_frames: int = DIE_FRAMES,
    extra_tags: list[Tag] | None = None,
) -> Asset:
    """Run ``draw`` for every frame of the canonical tag set and pack a sheet."""
    frames: list[Image.Image] = []
    tags: list[Tag] = []

    def add(tag_name: str, count: int, duration: int, direction: str, dirname: str | None = None) -> None:
        start = len(frames) + 1
        for i in range(count):
            pose = _make_pose(tag_name if dirname is None else "attack", i, count, dirname)
            a = Art(w, h, layers=LAYERS)
            draw(a, pose)
            keyline(a)
            img = a.compose()
            img = apply_flash(img, pose.flash)
            img = apply_fade(img, pose.alpha)
            frames.append(img)
        tags.append(Tag(tag_name, start, len(frames), duration, direction))

    add("idle", idle_frames, 170, "forward")
    add("move", move_frames, 70, "forward")
    add("spawn", spawn_frames, 85, "once")
    for d in DIRECTIONS:
        add(f"attack_{d}", attack_frames, 65, "once", d)
    add("die", die_frames, 85, "once")
    if extra_tags:
        tags.extend(extra_tags)

    sheet = Art(w, h, layers=("frame",), frames=len(frames))
    for i, img in enumerate(frames):
        sheet["frame", i + 1].paste(img)
    return Asset(
        sheet,
        name,
        anchor=anchor,
        cols=cols,
        tags=tags,
        scale_class="world",
        palette=[f"#{r:02x}{g:02x}{b:02x}" for r, g, b, _ in SIDES[side]["plate"]],
    )


def save_piece(asset: Asset, folder: str = "assets/pieces") -> dict[str, str]:
    return asset.save(folder, sprite_frames=True, res_prefix=f"res://{folder}")
