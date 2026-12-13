"""Christmas: a tree with fairy lights, an Advent wreath, a snowy night and a
mug of mulled wine."""

from __future__ import annotations

from ..canvas import PALETTE, SIZE, Frame, Sprite
from . import Piece
from .railway import flakes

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
    return Piece("tree", "Christmas tree", [tree(t) for t in range(6)], hold=350)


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
    return Piece("wreath", "Advent wreath", frames, hold=220, finish=True)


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
    return Piece("snow", "Snowy night", frames, hold=200)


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
    return Piece("mulled", "Mulled wine", [mulled(t) for t in range(4)], hold=250)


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
    return Piece("snowman", "Snowman", [snowman(t) for t in range(16)], hold=200)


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
    return Piece("nicholas", "Samichlaus and his donkey", walk + rest, hold=150)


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
    return Piece("breadman", "Grittibänz", frames, hold=220)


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
    return Piece("present", "A present", frames, hold=140)


def comet_frame(t: int, head: int | None, glow: int) -> Frame:
    f = Frame(PALETTE["b"])
    for i, (x, y) in enumerate(((1, 1), (5, 3), (9, 1), (13, 4), (3, 6), (14, 8), (7, 7))):
        if (t + i * 2) % 5:
            f.set(x, y, "w" if (t + i) % 3 else "W")
    if head is not None:  # the comet flies down to the left, its tail behind
        for k, colour in enumerate(("W", "Y", "Y", "O", "O", "r", "r")):
            f.set(head + k, 1 + (SIZE - head) // 2 - k // 2, colour)
    if glow:
        cx, cy = 8, 5
        f.set(cx, cy, "W")
        for d in range(1, glow + 1):
            colour = "Y" if d < 3 else "O"
            for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d)):
                f.set(cx + dx, cy + dy, colour)
        if glow > 2:
            for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                f.set(cx + dx, cy + dy, "Y")
    # A stable on the hill below the star.
    f.fill_rect(0, 14, SIZE, 2, "n")
    f.fill_rect(6, 11, 5, 3, "m")
    f.set(8, 12, "Z")
    for x in range(5, 12):
        f.set(x, 10 + abs(x - 8) // 2, "M")
    return f


def comet() -> Piece:
    """A comet crosses the sky and becomes the star over the stable."""
    frames = [comet_frame(t, h, 0) for t, h in enumerate(range(SIZE, 7, -1))]
    frames += [comet_frame(9 + t, None, g) for t, g in enumerate((1, 2, 3, 4, 3, 4, 3, 4, 3, 2, 1))]
    frames += [comet_frame(20 + t, None, 0) for t in range(4)]
    return Piece("comet", "A comet becomes the Christmas star", frames, hold=140)


COOKIES = [
    (
        Sprite("""
        ..M..
        .MWM.
        MWWWM
        .MWM.
        .M.M.
    """),
        1,
        2,
    ),
    (
        Sprite("""
        .A.A.
        AAAAA
        AAAAA
        .AAA.
        ..A..
    """),
        10,
        2,
    ),
    (
        Sprite("""
        .mmm.
        mMMMm
        mMMMm
        mMMMm
        .mmm.
    """),
        1,
        9,
    ),
    (
        Sprite("""
        .AAA.
        AAAAA
        AARAA
        AAAAA
        .AAA.
    """),
        10,
        9,
    ),
]

BITES = [(3, 0), (4, 1), (4, 2), (3, 3), (4, 3), (4, 4)]


def cookie_frame(shown: int, falling: int | None, bitten: int, sugar: int) -> Frame:
    f = Frame(PALETTE["g"])
    f.fill_rect(0, 0, SIZE, 1, "G")
    f.fill_rect(0, 15, SIZE, 1, "G")
    for i, (sprite, x, y) in enumerate(COOKIES):
        if i < shown:
            f.blit(sprite, x, y)
            if i < bitten:  # bites from the right
                for bx, by in BITES:
                    f.set(x + bx, y + by, "g")
        elif i == shown and falling is not None:
            f.blit(sprite, x, y - falling)
    for k in range(sugar):
        x, y = (4, 1, 13, 7, 7, 14, 2, 11)[k % 8], (1, 7, 1, 8, 14, 14, 14, 7)[k % 8]
        f.set(x, y, ("W", "Y", "R", "W")[(k + sugar) % 4])
    return f


def cookies() -> Piece:
    """Christmas biscuits land on the tray, sparkle, and get eaten."""
    frames = []
    for i in range(len(COOKIES)):
        frames += [cookie_frame(i, fall, 0, 0) for fall in (6, 3, 1)]
        frames.append(cookie_frame(i + 1, None, 0, 0))
    frames += [cookie_frame(4, None, 0, s) for s in (2, 4, 6, 8, 6, 8)]
    frames += [cookie_frame(4, None, b, 0) for b in (1, 1, 2, 2, 3, 3, 4, 4)]
    frames += [cookie_frame(0, None, 0, 0) for _ in range(3)]
    return Piece("cookies", "Christmas biscuits", frames, hold=180)


SLED = [
    Sprite("""
        .R...
        .F...
        BBB..
        MMMMM
        G...G
    """),
    Sprite("""
        R....
        .F...
        BBB..
        MMMMM
        G...G
    """),
]


def slope_y(x: int) -> int:
    return 3 + round(x * 10 / 15)


def sled_frame(t: int, x: int | None) -> Frame:
    f = Frame(PALETTE["c"])
    for col in range(SIZE):
        f.fill_rect(col, slope_y(col), 1, SIZE - slope_y(col), "S")
    for tx in (3, 11):  # firs on the slope
        top = slope_y(tx) - 4
        f.set(tx, top, "n")
        f.fill_rect(tx - 1, top + 1, 3, 1, "n")
        f.fill_rect(tx - 1, top + 2, 3, 1, "N")
        f.set(tx, top + 3, "M")
    if x is not None:
        f.blit(SLED[t % 2], x, slope_y(x + 2) - 4)
        for k in range(1, 4):  # snow thrown up behind
            if (t + k) % 2:
                f.set(x - k, slope_y(x - k) - 1 - (k % 2), "W")
    return f


def sledding() -> Piece:
    """Down the hill on a sledge, with the snow flying."""
    frames = [sled_frame(t, x) for t, x in enumerate(range(-5, SIZE + 1))]
    frames += [sled_frame(t, None) for t in range(4)]
    return Piece("sledding", "Sledging down the hill", frames, hold=110)


DOORS = [(2 + 2 * c, 2 + 3 * r) for r in range(4) for c in range(6)]
ORDER = [5, 17, 0, 11, 22, 8, 14, 2, 19, 6, 23, 12, 3, 16, 9, 20, 1, 13, 7, 18, 4, 21, 10, 15]
TREATS = ["Y", "R", "Z", "W", "A", "P", "B", "N"]


def calendar_frame(opened: int, twinkle: int) -> Frame:
    f = Frame(PALETTE["r"])
    f.fill_rect(1, 1, 14, 14, "m")
    for i, (x, y) in enumerate(DOORS):
        f.fill_rect(x, y, 2, 3, "R" if (i + i // 6) % 2 else "N")
        f.set(x + 1, y, "Y")  # the door number
    for k in range(opened):
        x, y = DOORS[ORDER[k]]
        f.fill_rect(x, y, 2, 3, "K")
        treat = TREATS[ORDER[k] % len(TREATS)]
        f.set(x + (k + twinkle) % 2, y + 1, treat)
    return f


def calendar() -> Piece:
    """An Advent calendar opens one door a day, then all of them glitter."""
    frames = [calendar_frame(k, 0) for k in range(25)]
    frames += [calendar_frame(24, t) for t in range(6)]
    return Piece("calendar", "Advent calendar", frames, hold=300)


def raclette_frame(t: int, melt: int, scrape: int | None, plate: int) -> Frame:
    """melt 0..2 browns the top; scrape is the scraper's x; plate 0..2 fills it."""
    f = Frame(PALETTE["m"])
    f.fill_rect(1, 1, 12, 2, "G")  # the heater
    for x in range(2, 12):
        f.set(x, 3, "O" if (x + t) % 3 else "R")
    f.fill_rect(2, 6, 10, 4, "F")  # the cut face of the half wheel
    f.fill_rect(2, 9, 10, 1, "a")  # its rind
    f.fill_rect(1, 6, 1, 4, "a")
    top = ("F", "A", "Y")[melt]
    f.fill_rect(2, 6, 10, 1, top)
    if melt == 2:
        for x in range(3, 11, 3):
            f.set(x + t % 2, 6, "W")  # bubbles
    f.fill_rect(0, 10, 13, 1, "g")  # the machine's tray
    f.fill_rect(9, 14, 7, 1, "w")  # the plate
    f.fill_rect(10, 15, 5, 1, "G")
    for x in (10, 13):  # two potatoes
        f.fill_rect(x, 12, 2, 2, "T")
    if scrape is not None:
        f.fill_rect(2, 6, max(0, scrape - 2), 1, "F")  # scraped clean behind the blade
        f.fill_rect(scrape, 5, 1, 2, "w")
        if scrape >= 10:
            f.fill_rect(12, 6, 1, 3 + (scrape - 10), "Y")  # it runs down
    for i in range(plate):  # cheese over the potatoes, then more of it
        f.fill_rect(10, 13 - i, 5, 1, "Y")
    return f


def raclette() -> Piece:
    """The heater melts the cheese, it is scraped onto the potatoes."""
    frames = [raclette_frame(t, 0, None, 0) for t in range(3)]
    frames += [raclette_frame(t, 1, None, 0) for t in range(3, 6)]
    frames += [raclette_frame(t, 2, None, 0) for t in range(6, 10)]
    frames += [raclette_frame(10 + i, 2, x, 0) for i, x in enumerate(range(2, 14, 2))]
    frames += [raclette_frame(16, 0, None, 1), raclette_frame(17, 0, None, 2)]
    frames += [raclette_frame(18 + t, 0, None, 2) for t in range(4)]
    return Piece("raclette", "Raclette", frames, hold=200)


ANGEL_BODY = """
    ......YYYY......
    .......AA.......
    ......AFFA......
    .......FF.......
    ......SSSS......
    .....SSSSSS.....
    .....SSFFSS.....
    .....SSSSSS.....
    ....SSSSSSSS....
    ....SSSSSSSS....
    ...SSSSSSSSSS...
"""

WINGS = [
    Sprite("""
        .W............W.
        WWw..........wWW
        .WWw........wWW.
        ..WWw......wWW..
        ...ww......ww...
    """),
    Sprite("""
        ................
        WWWw........wWWW
        .WWWw......wWWW.
        ...ww......ww...
        ................
    """),
    Sprite("""
        ................
        ................
        ..wWw......wWw..
        .WWWw......wWWW.
        WWw..........wWW
    """),
]


def angel_frame(t: int, wing: int, bob: int) -> Frame:
    f = Frame(PALETTE["b"])
    for i, (x, y) in enumerate(((1, 2), (14, 1), (2, 12), (13, 13), (0, 7), (15, 9))):
        if (t + i) % 3:
            f.set(x, y, "W" if (t + i) % 2 else "w")
    f.blit(WINGS[wing], 0, 4 + bob)
    f.blit(Sprite(ANGEL_BODY), 0, 1 + bob)
    if t % 2:
        f.set(6 + t % 4, 1 + bob, "W")  # the halo glints
    return f


def angel() -> Piece:
    """A Christmas angel beats its wings, its halo glinting."""
    wings = [0, 1, 2, 1]
    frames = [angel_frame(t, wings[t % 4], (0, 0, 1, 1)[t % 4]) for t in range(16)]
    return Piece("angel", "Christmas angel", frames, hold=160)


PIECES = [
    baum,
    cherze,
    schnee,
    gluehwy,
    fondue,
    raclette,
    schneema,
    chlaus,
    angel,
    gritti,
    gschenk,
    comet,
    cookies,
    sledding,
    calendar,
]
