"""Colour palette for the neon arcade look."""
from __future__ import annotations

Color = tuple[int, int, int]

BG_TOP: Color = (8, 14, 30)
BG_BOTTOM: Color = (4, 8, 19)
BG_DOT: Color = (21, 34, 57)

PANEL: Color = (13, 23, 42)
PANEL_ALT: Color = (18, 31, 55)
BOARD_BG: Color = (8, 18, 34)
BORDER: Color = (36, 56, 88)
GRID: Color = (18, 34, 59)

TEXT: Color = (229, 240, 252)
MUTED: Color = (125, 147, 181)
DIM: Color = (73, 94, 128)

MINT: Color = (112, 255, 196)
GREEN: Color = (54, 232, 150)
CYAN: Color = (61, 219, 250)
GOLD: Color = (255, 211, 88)
PINK: Color = (255, 111, 136)
ORANGE: Color = (255, 153, 77)
VIOLET: Color = (172, 148, 255)

DIFFICULTY_ACCENTS: dict[str, Color] = {
    "easy": CYAN,
    "classic": MINT,
    "hard": PINK,
}
