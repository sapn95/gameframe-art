"""Beer: a mug with rising bubbles, two mugs clinking, and a hop cone."""

from __future__ import annotations

from ..canvas import Frame, Sprite
from . import Piece
from .wine import clink

MUG = """
    ................
    ................
    ................
    ...FF.FFFF.F....
    ..qFFFFFFFFq....
    ..qFFFFFFFFq....
    ..qAAAAAAAAqqq..
    ..qAAAAAAAAq.q..
    ..qAAAAAAAAq.q..
    ..qAAAAAAAAq.q..
    ..qAAAAAAAAq.q..
    ..qAAAAAAAAqqq..
    ..qAAAAAAAAq....
    ..qaaaaaaaaq....
    ..qqqqqqqqqq....
    ................
"""

FOAM_TOPS = [
    (3, "...FF.FFFF.F...."),
    (3, "....FFF.FFFF...."),
]

BUBBLES = [(4, 0), (7, 3), (9, 5), (5, 4)]  # x, phase
BEER_ROWS = range(6, 13)


def mug(t: int) -> Frame:
    f = Frame.from_art(MUG)
    y, top = FOAM_TOPS[t % 2]
    for x, char in enumerate(top):
        f.set(x, y, "F" if char == "F" else (0, 0, 0))
    if t % 2:
        f.set(7, 2, "F")
    height = len(BEER_ROWS)
    for x, phase in BUBBLES:
        f.set(x, BEER_ROWS[-1] - (t + phase) % height, "Y")
    return f


def bier() -> Piece:
    # 14 frames: the bubbles repeat every 7 and the foam every 2.
    return Piece("pint", "A beer with bubbles", [mug(t) for t in range(14)], hold=150)


SMALL_MUG = Sprite("""
    .FF...
    FFFF..
    AAAAqq
    AYAA.q
    AAAA.q
    AAAAqq
    aaaa..
""")

SPLASH = [
    [],
    [(7, 4, "F"), (8, 4, "F")],
    [(6, 3, "F"), (9, 3, "F"), (7, 2, "F")],
    [(5, 2, "F"), (10, 2, "F"), (8, 1, "F"), (6, 0, "F")],
    [(4, 2, "F"), (11, 3, "F"), (9, 0, "F")],
]


def prost() -> Piece:
    frames = clink(SMALL_MUG.mirrored(), SMALL_MUG, SPLASH, rest_y=8, contact=1)
    return Piece("cheers", "Cheers with beer", frames, hold=160, finish=True)


BOTTLE = """
    ................
    ................
    ................
    .......mm.......
    .......mm.......
    .......mm.......
    ......mMMm......
    .....mMMMMm.....
    .....MAMMMM.....
    .....FFFFFF.....
    .....FRRRRF.....
    .....FFFFFF.....
    .....MAMMMM.....
    .....MAMMMM.....
    .....mmmmmm.....
    ................
"""

# Cap and foam, frame by frame, after the bottle has stood still a while.
POP = [
    [(7, 2, "Y"), (8, 2, "Y")],
    [(7, 0, "Y"), (8, 1, "Y"), (7, 2, "F")],
    [(9, 0, "Y"), (7, 2, "F"), (8, 2, "F"), (7, 1, "F")],
    [(7, 0, "F"), (7, 1, "F"), (8, 1, "F"), (7, 2, "F"), (8, 2, "F")],
    [(7, 0, "F"), (8, 0, "F"), (6, 1, "F"), (7, 1, "F"), (8, 1, "F"), (9, 1, "F"), (6, 2, "F"), (9, 2, "F")],
    [(7, 1, "F"), (8, 1, "F"), (6, 2, "F"), (7, 2, "F"), (8, 2, "F"), (9, 2, "F"), (6, 3, "F"), (9, 4, "F")],
    [(7, 2, "F"), (8, 2, "F"), (6, 3, "F"), (6, 4, "F"), (9, 4, "F"), (9, 5, "F")],
    [(7, 2, "F"), (6, 4, "F"), (6, 5, "F"), (9, 5, "F")],
    [(6, 5, "F"), (9, 6, "F")],
]


def flasche() -> Piece:
    """A beer bottle that pops its cap and foams over."""
    base = Frame.from_art(BOTTLE)
    frames = []
    for _ in range(6):
        frames.append(base.copy().blit(Sprite("YY"), 7, 2))
    for pixels in POP:
        f = base.copy()
        for x, y, colour in pixels:
            f.set(x, y, colour)
        frames.append(f)
    frames += [base.copy() for _ in range(4)]
    return Piece("bottle", "A beer bottle popping open", frames, hold=150, finish=True)


PIECES = [bier, prost, flasche]
