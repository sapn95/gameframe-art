"""Christmas: a tree with fairy lights, an Advent wreath, a snowy night and a
mug of mulled wine."""

from __future__ import annotations

from ..canvas import PALETTE, Frame, Sprite
from . import Piece
from .bahn import flakes

TREE = """
    .......YY.......
    ......YYYY......
    .......YY.......
    .......NN.......
    ......NNNn......
    .....NNNNNn.....
    ......NNNn......
    .....NNNNNn.....
    ....NNNNNNNn....
    ...NNNNNNNNNn...
    .....NNNNNn.....
    ....NNNNNNNn....
    ...NNNNNNNNNn...
    ..NNNNNNNNNNNn..
    .......MM.......
    ......rRRr......
"""

LIGHTS = [
    (7, 4),
    (6, 5),
    (9, 5),
    (8, 7),
    (5, 8),
    (10, 8),
    (4, 9),
    (7, 9),
    (11, 9),
    (6, 11),
    (9, 11),
    (4, 12),
    (8, 12),
    (11, 12),
    (3, 13),
    (6, 13),
    (10, 13),
    (12, 13),
]
LIGHT_COLOURS = ["R", "Y", "B", "O", "W", "P"]


def tree(t: int) -> Frame:
    f = Frame.from_art(TREE)
    for i, (x, y) in enumerate(LIGHTS):
        if (2 * i + t) % 3:
            f.set(x, y, LIGHT_COLOURS[(i + t) % len(LIGHT_COLOURS)])
    f.set(7, 1, "W" if t % 2 else "Y")
    f.set(8, 1, "Y" if t % 2 else "W")
    return f


def baum() -> Piece:
    return Piece("baum", "Christmas tree", [tree(t) for t in range(6)], hold=350)


WREATH = """
    .nNNnNNNNnNNnNN.
    nNRNNnNNRNNnNRNn
    .nnNnnNnnNnnNnn.
"""

CANDLES = [1, 5, 9, 13]  # left column of each candle
FLAMES = [
    Sprite(".Y\nYW\nOY"),
    Sprite("Y.\nWY\nYO"),
    Sprite("..\nYY\nOO"),
]


def wreath(lit: int, t: int) -> Frame:
    f = Frame()
    f.blit(Sprite(WREATH), 0, 12)
    for i, x in enumerate(CANDLES):
        f.fill_rect(x, 7, 1, 5, "R")
        f.fill_rect(x + 1, 7, 1, 5, "r")
        if i < lit:
            f.blit(FLAMES[(t * 2 + i * 5 + t // 3) % len(FLAMES)], x, 4)
        else:
            f.set(x, 6, "g")
    return f


def cherze() -> Piece:
    """The four Advent candles, lit one after the other, then all together."""
    frames = [wreath(0, t) for t in range(4)]
    for lit in (1, 2, 3):
        frames += [wreath(lit, t) for t in range(5)]
    frames += [wreath(4, t) for t in range(12)]
    return Piece("cherze", "Advent wreath", frames, hold=220, finish=True)


NIGHT = """
    bbbbbbbbbbbbbbbb
    bbZYbbbbbbbbbbbb
    bbYYbbbbbbbbbbbb
    bbbbbbbbbbbbbbbb
    bbbbbbbbbbbbgbbb
    bbbbbbbbbbbbgbbb
    bbbSbbbbbbbSSSbb
    bbnNnbbbbbSSSSSb
    bbbSbbbbbSSSSSSS
    bbnSNnbbbbMMMMMb
    bnNNNnnbbbMZMMMb
    bbnSNnbbbbMMMmMb
    nNNNSNNnbbMMMmMb
    SSSSmSSSSSSSSSSS
    SSSSSSSSSSSSSSSS
    SSSSSSSSSSSSSSSS
"""


def schnee() -> Piece:
    base = Frame.from_art(NIGHT)
    sky = PALETTE["b"]
    frames = []
    for t in range(16):
        f = base.copy()
        for x, y in flakes(t, 10, seed=5):
            if base.get(x, y) == sky:
                f.set(x, y, "W")
        # Chimney smoke, drifting up and away.
        for i, (sx, sy) in enumerate(((12, 3), (13, 2), (13, 1), (14, 0))):
            if (t + i) % 4 != 0:
                f.set(sx, sy, "G")
        frames.append(f)
    return Piece("schnee", "Snowy night", frames, hold=200)


MULLED = """
    ................
    ................
    ................
    ................
    ................
    ..........OO....
    ...RVVVVVVOOR...
    ...RRRRRRRRR....
    ...RRWRRRWRRRR..
    ...RRRRRRRRR.R..
    ...RWRRRWRRR.R..
    ...RRRRRRRRRRR..
    ...RRRWRRRWRR...
    ....RRRRRRRR....
    .....rrrrrr.....
    ................
"""

STEAM = [5, 8, 10]  # x of each wisp
SWAY = [0, 1, 1, 0]


def mulled(t: int) -> Frame:
    f = Frame.from_art(MULLED)
    for i, x in enumerate(STEAM):
        for y in range(5 - (i % 2), -1, -1):
            if (y + t + i) % 4 == 3:
                continue
            f.set(x + SWAY[(y + t + i) % 4], y, "w" if y >= 3 else "G")
    return f


def gluehwy() -> Piece:
    return Piece("gluehwy", "Mulled wine", [mulled(t) for t in range(4)], hold=250)


PIECES = [baum, cherze, schnee, gluehwy]
