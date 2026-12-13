"""Christmas: a tree with fairy lights, an Advent wreath, a snowy night and a
mug of mulled wine."""

from __future__ import annotations

from ..canvas import PALETTE, SIZE, Frame, Sprite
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


CHLAUS_BODY = """
    .YY...R...
    Y.Y..RYR..
    ..Y..RYR..
    ..Y..FKF..
    ..Y.WWFWW.
    ..YWWWWWWR
    ..WWWWWWRm
    ..YRWWWRRm
    ..YRRWRRmm
    ..YRRRRRmm
    ..YRRRRRRm
    ..YRRRRRR.
"""

# Samichlaus with his staff and sack, facing left, in two walking steps.
CHLAUS = [Sprite(CHLAUS_BODY + feet) for feet in ("..YKK..KK.", "..Y.KKKK..")]

ESEL = [
    Sprite("""
        ..G......
        ..GG.....
        GGGG.....
        wGGGMMMMg
        ..GGMMMMG
        ..GGGGGG.
        ..G.G.G.G
        ..K.K.K.K
    """),
    Sprite("""
        ..G......
        ..GG.....
        GGGG.....
        wGGGMMMMg
        ..GGMMMMG
        ..GGGGGG.
        ...GG..GG
        ...KK..KK
    """),
]

VILLAGE = Sprite("""
    .r.........r....
    rrr...n...rrr...
    mZm..nnn..mZm...
    mmm..nnn..mmm...
""")


def chlaus_frame(t: int, x: int | None) -> Frame:
    f = Frame(PALETTE["b"])
    for sx, sy in ((2, 1), (9, 0), (14, 2), (6, 3)):
        f.set(sx, sy, "w" if (t + sx) % 5 else "W")
    f.blit(VILLAGE, 0, 9)
    f.fill_rect(0, 13, 16, 3, "d")
    f.fill_rect(0, 13, 16, 1, "S")
    if x is not None:
        step = t % 2
        f.blit(ESEL[step], x + 11, 5)
        f.blit(CHLAUS[step], x, 0)
    for fx, fy in flakes(t, 6, seed=5):
        if fy < 13:
            f.set(fx, fy, "W")
    return f


def chlaus() -> Piece:
    """Samichlaus walks through the village with his donkey."""
    walk = [chlaus_frame(t, SIZE - t) for t in range(37)]
    rest = [chlaus_frame(t, None) for t in range(37, 48)]
    return Piece("chlaus", "Samichlaus and his donkey", walk + rest, hold=150)


BAENZ = """
    ....XXXX....
    ...XXXXXX...
    ...XKXXKX...
    ...XXXXXXWW.
    ....XXXX....
    ..XXXXXXXX..
    .XXXXXXXXXX.
    XX.XXWXXX.XX
    ...XXXXXX...
    ...XXWXXX...
    ...XXXXXX...
    ...XXX.XXX..
    ..XXX...XXX.
    ..XXX...XXX.
"""

WAVE = """
    ..........X.
    ..........XX
    .........XX.
    ........XX..
"""


def baenz(body: str, oven: bool, t: int, wave: bool = False, blink: bool = False) -> Frame:
    f = Frame(PALETTE["b"] if not oven else PALETTE["K"])
    if oven:
        for x in range(SIZE):
            glow = "O" if (x + t) % 3 else "r"
            f.set(x, 0, glow)
            f.set(x, 15, glow)
    else:
        f.fill_rect(0, 15, SIZE, 1, "g")
    art = BAENZ
    if wave:  # the right arm goes up: drop it from the side, draw it raised
        rows = art.strip("\n").splitlines()
        rows[6] = rows[6][:-3] + "..."
        rows[7] = rows[7][:-2] + ".."
        art = "\n".join(rows)
    sprite = Sprite(art.replace("X", body))
    f.blit(sprite, 2, 1)
    if wave:
        f.blit(Sprite(WAVE.replace("X", body)), 2, 3)
    if blink:
        f.set(6, 3, body)
        f.set(9, 3, body)
    return f


def gritti() -> Piece:
    """A Grittibänz bakes golden in the oven, then comes out and waves."""
    frames = []
    for i, body in enumerate(["F", "F", "T", "T", "A", "A", "a"]):
        frames += [baenz(body, True, 3 * i + k) for k in range(2)]
    for k in range(4):
        frames.append(baenz("a", False, k, wave=k % 2 == 1))
    frames.append(baenz("a", False, 0, blink=True))
    frames += [baenz("a", False, 0, wave=k % 2 == 0) for k in range(4)]
    frames.append(baenz("a", False, 0))
    return Piece("gritti", "Grittibänz", frames, hold=220)


BOX = Sprite("""
    RRRRYYRRRR
    RRRRYYRRRR
    YYYYYYYYYY
    RRRRYYRRRR
    RRRRYYRRRR
    rrrrYYrrrr
""")

LID = Sprite("""
    ...YY..YY...
    ....YYYY....
    RRRRRYYRRRRR
    rrrrrYYrrrrr
""")

STAR = Sprite("""
    ..Y..
    .YYY.
    YYWYY
    .YYY.
    .Y.Y.
""")


def present(box_dx: int, lid_y: int | None, star_y: int | None, sparks: int, t: int) -> Frame:
    f = Frame(PALETTE["b"])
    for sx, sy in ((1, 2), (13, 1), (4, 6), (15, 7)):
        f.set(sx, sy, "w" if (t + sx) % 4 else "W")
    f.fill_rect(0, 15, SIZE, 1, "d")
    if star_y is not None:
        f.blit(STAR, 5 + box_dx + 1, star_y)
    for i in range(sparks):
        dx = (-4, 4, -3, 3, -5, 5)[i % 6]
        dy = (0, 1, 3, 4, 2, 5)[i % 6]
        f.set(8 + dx, 3 + dy + sparks // 3, ("O", "W", "Y")[i % 3])
    f.blit(BOX, 3 + box_dx, 9)
    if lid_y is not None:
        f.blit(LID, 2 + box_dx, lid_y)
    return f


def gschenk() -> Piece:
    """A present shakes, the lid pops off, a star rises, the lid comes back."""
    frames = [present(0, 6, None, 0, t) for t in range(4)]
    frames += [present((0, -1, 0, 1)[t % 4], 6 - t % 2, None, 0, t) for t in range(8)]
    frames += [present(0, y, 8, 0, 12) for y in (3, 0, -3)]
    frames += [
        present(0, None, y, n, 15 + i) for i, (y, n) in enumerate(((5, 2), (3, 4), (2, 6), (1, 6), (1, 6), (1, 4)))
    ]
    frames += [present(0, y, None, 0, 21 + i) for i, y in enumerate((-3, 0, 3, 6))]
    frames += [present(0, 6, None, 0, 25 + t) for t in range(3)]
    return Piece("gschenk", "A present", frames, hold=140)


PIECES = [baum, cherze, schnee, gluehwy, fondue, schneema, chlaus, gritti, gschenk]
