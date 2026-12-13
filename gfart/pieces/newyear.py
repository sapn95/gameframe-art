"""New Year: rockets over a sleeping town."""

from __future__ import annotations

import math

from ..canvas import PALETTE, SIZE, Frame
from . import Piece

TOWN = [13, 12, 12, 14, 11, 11, 13, 13, 12, 14, 14, 11, 12, 12, 13, 14]  # roof row per column
WINDOWS = [(1, 14), (5, 12), (5, 14), (9, 15), (12, 13), (14, 15)]  # each below its column's roof

# Launch x, burst height, start frame, colour, faded colour.
ROCKETS = [
    (4, 4, 0, "Y", "O"),
    (11, 3, 7, "R", "r"),
    (7, 5, 15, "P", "p"),
    (12, 6, 22, "N", "n"),
]
LENGTH = 32
RISE_FROM = 11


def _burst(f: Frame, cx: int, cy: int, r: int, colour: str, fade: str, age: int) -> None:
    spokes = 12 if r > 2 else 8
    for k in range(spokes):
        a = 2 * math.pi * k / spokes
        x = cx + round(math.cos(a) * r)
        y = cy + round(math.sin(a) * r) + max(0, age - 4)
        f.set(x, y, colour if age < 4 else fade)
        if r > 1 and age < 3:
            f.set(cx + round(math.cos(a) * (r - 1)), cy + round(math.sin(a) * (r - 1)), fade)


def night(t: int) -> Frame:
    f = Frame(PALETTE["b"])
    for x, top in enumerate(TOWN):
        f.fill_rect(x, top, 1, SIZE - top, "g")
    for i, (x, y) in enumerate(WINDOWS):
        if (t // 8 + i) % 5:
            f.set(x, y, "Z")
    for x0, height, start, colour, fade in ROCKETS:
        age = (t - start) % LENGTH
        rise = RISE_FROM - height
        if age < rise:
            y = RISE_FROM - age
            f.set(x0, y, "Y")
            f.set(x0, y + 1, "O")
        elif age < rise + 8:
            burst = age - rise
            _burst(f, x0, height, min(burst + 1, 4), colour, fade, burst)
            if burst == 0:
                f.set(x0, height, "W")
    return f


def fuerwerk() -> Piece:
    return Piece("rockets", "Fireworks", [night(t) for t in range(LENGTH)], hold=90)


PIECES = [fuerwerk]
