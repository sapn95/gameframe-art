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


POT = """
    ................
    ................
    ................
    ................
    ................
    ................
    ....RRRRRRRR....
    ...RYYYYYYYYR...
    MMRRYYYYYYYYRR..
    MMRRRRRRRRRRRR..
    ..RRFRRRRFRRRr..
    ...RRRRFRRRRr...
    ....rrrrrrrr....
    ...g........g...
    ...g........g...
    ......GGG.......
"""

FORK = [(16 - i, i - 2) for i in range(10)]  # handle off screen, tip last
# How far the tip has come along FORK, and whether the bread is coated yet.
DIP = [(d, False) for d in range(10)] + [(9, False)] + [(d, True) for d in range(9, -1, -1)]
BUBBLES = [(5, 7), (8, 8), (10, 7), (6, 8), (9, 7)]


def fondue_frame(t: int) -> Frame:
    f = Frame.from_art(POT)
    depth, coated = DIP[t]
    for x, y in FORK[:depth]:
        f.set(x, y, "G")
    tx, ty = FORK[depth]
    if depth > 0 and ty <= 5:  # in the pot, the bread is under the cheese
        bread = "Y" if coated else "Z"
        f.fill_rect(tx - 1, ty, 2, 2, bread)
        f.set(tx - 1, ty + 1, "A" if coated else "M")
        if coated and ty >= 2:  # a thread of cheese, until it snaps
            for y in range(ty + 2, 7):
                f.set(tx - 1 - (y - ty - 2) // 2, y, "Y")
    for i, (x, y) in enumerate(BUBBLES):
        if (t + i * 3) % 5 == 0:
            f.set(x, y, "F")
        elif (t + i * 3) % 5 == 1:
            f.set(x, y, "A")
    flame = ("Y", "O", "Y", "O")[t % 4]
    f.set(7, 14, flame)
    f.set(8, 14, "O" if flame == "Y" else "Y")
    f.set(7 + t % 2, 13, "O")
    return f


def fondue() -> Piece:
    return Piece("fondue", "Cheese fondue", [fondue_frame(t) for t in range(len(DIP))], hold=170)


SNOWMAN = """
    ................
    ......GGG.......
    ......GGG.......
    .....RRRRR......
    ......SSS.......
    .....SKSKS......
    .....SSOOO......
    ......SSS.......
    .....RRRRRR.....
    ....SSSKSSSS....
    ....SSSSSSSS....
    ...SSSSKSSSSS...
    ...SSSSSSSSSS...
    ...SSSSKSSSSS...
    ....SSSSSSSS....
    SSSSSSSSSSSSSSSS
"""


def snowman(t: int) -> Frame:
    base = Frame.from_art(SNOWMAN.replace(".", "b"))
    f = base.copy()
    sky = PALETTE["b"]
    for x, y in flakes(t, 9, seed=3):
        if f.get(x, y) == sky:
            f.set(x, y, "w")
    f.set(10, 9, "R")  # the scarf's loose end
    f.set(10, 10, "R" if t % 4 < 2 else "r")
    # Left arm still, right arm waving.
    for x, y in ((3, 9), (2, 8), (1, 7)):
        f.set(x, y, "M")
    f.set(1, 6, "m")
    up = t % 4 < 2
    arm = ((12, 9), (13, 8), (14, 7), (14, 6)) if up else ((12, 9), (13, 9), (14, 8), (15, 8))
    for x, y in arm:
        f.set(x, y, "M")
    return f


def schneema() -> Piece:
    return Piece("schneema", "Snowman", [snowman(t) for t in range(16)], hold=200)


PIECES = [baum, cherze, schnee, gluehwy, fondue, schneema]
