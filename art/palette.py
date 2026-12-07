"""Gambit palette - shared by every lane. Read-only for artists.

Two courts, one family: warm ink outlines, cool shadows, one light source from
the upper left. Ivory reads as bone-and-gold; Obsidian as violet steel with
ember light.
"""

from artkit import ramp

# Core ink / paper
INK = "#1b1420"
INK_SOFT = "#3a2c3e"
PARCHMENT = "#e9dcc0"
PARCHMENT_DARK = "#c2ad88"
SHADOW = "#00000066"
SHADOW_SOFT = "#00000033"
GLOW_GOLD = "#ffd77a"

# --- Ivory court -----------------------------------------------------------
IVORY_PLATE = ramp("#e2d4b6", 5)     # bone-white armour
IVORY_PLATE_DARK = ramp("#bda985", 5)
IVORY_GOLD = ramp("#e0ac4a", 5)
IVORY_CRIMSON = ramp("#9e3d4a", 5)
IVORY_LEATHER = ramp("#6e4a33", 5)
IVORY_STEEL = ramp("#c3ccd8", 5)
IVORY_EYE = "#fff3cd"

# --- Obsidian court --------------------------------------------------------
OBS_PLATE = ramp("#50496c", 5)       # violet-black armour
OBS_PLATE_DARK = ramp("#38324d", 5)
OBS_SILVER = ramp("#9aa3bd", 5)
OBS_VIOLET = ramp("#7a5cc4", 5)
OBS_INDIGO = ramp("#33265c", 5)
OBS_LEATHER = ramp("#382a3f", 5)
OBS_EMBER = "#ff7a4d"
OBS_EYE = "#ff9a5e"

# --- Board / room ----------------------------------------------------------
TILE_LIGHT = ramp("#a2937a", 5)      # warm sandstone
TILE_DARK = ramp("#3d4552", 5)       # deep slate teal
TILE_ACCENT = ramp("#6b7f86", 5)
BOARD_WOOD = ramp("#4a3228", 5)
BOARD_GOLD = IVORY_GOLD
ROOM_DARK = "#120e18"
ROOM_MID = "#1e1828"
ROOM_LIGHT = "#2e2438"
CANDLE = "#ffb75e"

# --- UI --------------------------------------------------------------------
UI_BG = "#161020"
UI_PANEL = "#2a2030"
UI_PANEL_LIGHT = "#3a2d3f"
UI_GOLD = IVORY_GOLD
UI_TEXT = "#efe2c4"
UI_MUTED = "#9a8b76"
UI_DANGER = "#c4483f"
UI_GOOD = "#6fb87a"

# --- FX --------------------------------------------------------------------
FX_GOLD = "#ffd77a"
FX_WHITE = "#fffbe8"
FX_EMBER = "#ff7a4d"
FX_CYAN = "#7fe6ff"
FX_ARCANE = "#a98cff"
FX_DUST = "#8d7f72"

# --- Sides: piece artists import SIDES[side] -------------------------------
SIDES = {
    "w": {
        "ink": INK,
        "plate": IVORY_PLATE,
        "plate2": IVORY_PLATE_DARK,
        "gold": IVORY_GOLD,
        "cloth": IVORY_CRIMSON,
        "leather": IVORY_LEATHER,
        "steel": IVORY_STEEL,
        "eye": IVORY_EYE,
        "glow": FX_GOLD,
        "fx": FX_GOLD,
    },
    "b": {
        "ink": INK,
        "plate": OBS_PLATE,
        "plate2": OBS_PLATE_DARK,
        "gold": OBS_VIOLET,
        "cloth": OBS_INDIGO,
        "leather": OBS_LEATHER,
        "steel": OBS_SILVER,
        "eye": OBS_EYE,
        "glow": OBS_EMBER,
        "fx": FX_CYAN,
    },
}

# ---------------------------------------------------------------------------
# Direction names in tag order. Vectors are screen space (y grows downward).
DIRECTIONS = ("n", "ne", "e", "se", "s", "sw", "w", "nw")
DIR_VECTORS = {
    "n": (0, -1),
    "ne": (1, -1),
    "e": (1, 0),
    "se": (1, 1),
    "s": (0, 1),
    "sw": (-1, 1),
    "w": (-1, 0),
    "nw": (-1, -1),
}

# Piece kinds in canonical order.
KINDS = ("pawn", "knight", "bishop", "rook", "queen", "king")


def side_of(side: str):
    return SIDES["w" if side.startswith("w") else "b"]
