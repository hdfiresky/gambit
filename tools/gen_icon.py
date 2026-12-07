"""Composes the app icon and Android launcher art from the UI crest.

Run: python tools/gen_icon.py  (after `python art/build.py ui`)
"""

from __future__ import annotations

import os

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
CREST = os.path.join(OUT, "ui", "crest.png")


def rounded_bg(size: int, radius: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i in range(size // 2, 0, -1):
        t = i / (size / 2)
        col = (
            int(26 + 20 * (1 - t)),
            int(18 + 14 * (1 - t)),
            int(34 + 22 * (1 - t)),
            255,
        )
        d.rounded_rectangle([size // 2 - i, size // 2 - i, size // 2 + i, size // 2 + i],
                            radius=max(1, int(radius * i / (size / 2))), fill=col)
    # warm halo behind the crest
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([size * 0.18, size * 0.18, size * 0.82, size * 0.82], fill=(255, 190, 90, 46))
    glow = glow.filter(ImageFilter.GaussianBlur(size * 0.06))
    img.alpha_composite(glow)
    return img


def crest_scaled(size: int) -> Image.Image:
    if not os.path.exists(CREST):
        return Image.new("RGBA", (size, size), (0, 0, 0, 0))
    c = Image.open(CREST).convert("RGBA")
    return c.resize((size, size), Image.NEAREST)


def compose(size: int, margin: float, radius: int) -> Image.Image:
    img = rounded_bg(size, radius)
    inner = int(size * (1 - margin * 2))
    c = crest_scaled(inner)
    img.alpha_composite(c, ((size - inner) // 2, (size - inner) // 2))
    # gold rim
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([2, 2, size - 3, size - 3], radius=radius, outline=(224, 172, 74, 210), width=max(2, size // 128))
    return img


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    compose(512, 0.14, 72).save(os.path.join(OUT, "icon.png"))
    compose(192, 0.12, 28).save(os.path.join(OUT, "icon_192.png"))
    fg = Image.new("RGBA", (432, 432), (0, 0, 0, 0))
    c = crest_scaled(300)
    fg.alpha_composite(c, (66, 66))
    fg.save(os.path.join(OUT, "icon_fg_432.png"))
    rounded_bg(432, 96).save(os.path.join(OUT, "icon_bg_432.png"))
    mono = crest_scaled(300)
    white = Image.new("RGBA", mono.size, (255, 255, 255, 0))
    white.putalpha(mono.getchannel("A"))
    out = Image.new("RGBA", (432, 432), (0, 0, 0, 0))
    out.alpha_composite(white, (66, 66))
    out.save(os.path.join(OUT, "icon_mono_432.png"))
    print("icons written to", OUT)


if __name__ == "__main__":
    main()
