"""More: pieces that fit no other theme, such as the letter sigma."""

from __future__ import annotations

from ..canvas import PALETTE, Frame
from . import Piece

# The pixels of a capital sigma in the order a pen draws them.
SIGMA_PATH = [
    (13, 3),
    *[(x, 2) for x in range(13, 2, -1)],
    (3, 3),
    (4, 3),
    *[(4 + d, 4 + d) for d in range(4)],
    *[(5 + d, 4 + d) for d in range(4)],
    *[(7 - d, 8 + d) for d in range(4)],
    *[(8 - d, 8 + d) for d in range(4)],
    *[(x, 12) for x in range(3, 14)],
    (13, 11),
]


def sigma_frame(drawn: int, shine: int | None) -> Frame:
    f = Frame(PALETTE["b"])
    for i, (x, y) in enumerate(SIGMA_PATH[:drawn]):
        colour = "Y" if i >= drawn - 2 and drawn < len(SIGMA_PATH) else "W"
        if shine is not None and x + y in (shine, shine + 1):
            colour = "C"
        f.set(x, y, colour)
    return f


def sigma() -> Piece:
    """A capital sigma is written stroke by stroke, then catches the light."""
    frames = [sigma_frame(n, None) for n in range(0, len(SIGMA_PATH) + 1, 3)]
    frames += [sigma_frame(len(SIGMA_PATH), None) for _ in range(6)]
    frames += [sigma_frame(len(SIGMA_PATH), s) for s in range(4, 28, 2)]
    frames += [sigma_frame(len(SIGMA_PATH), None) for _ in range(10)]
    return Piece("sigma", "The letter sigma", frames, hold=90)


PIECES = [sigma]
