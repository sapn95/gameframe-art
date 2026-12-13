"""Railway: a red train in the Alps, at night in the snow, on a viaduct, a
main signal, a train coming at you in the dark, a cable car, a train between
two tunnels, a freight train along a lake, a level crossing, a steam train,
a rotary snow plough and a night train at a station."""

from __future__ import annotations

import math

from ..canvas import PALETTE, SIZE, Frame, Sprite
from . import Piece

LOCO = Sprite("""
    ...GGG.......
    .RRRRRRRRRRRR
    RCCRRRRRRRCRR
    RRRRRRRRRRRRR
    WWWWWWWWWWWWW
    .gKKg...gKKg.
""")

COACH = Sprite("""
    .............
    RRRRRRRRRRRRR
    RCCRCCRCCRCCR
    RRRRRRRRRRRRR
    WWWWWWWWWWWWW
    .gKKg...gKKg.
""")

COUPLING = Sprite("""
    .
    .
    .
    g
""")


def train(lit: bool) -> Sprite:
    """Loco and two coaches, nose on the left, as one sprite."""
    loco, coach = LOCO, COACH
    if lit:
        loco = loco.recoloured({"C": "Z"})
        coach = coach.recoloured({"C": "Z"})
    width = loco.width + 1 + coach.width + 1 + coach.width
    whole = Sprite.__new__(Sprite)
    whole.rows = [[None] * width for _ in range(loco.height)]
    x = 0
    for part in (loco, COUPLING, coach, COUPLING, coach):
        for dy, row in enumerate(part.rows):
            for dx, colour in enumerate(row):
                if colour is not None:
                    whole.rows[dy][x + dx] = colour
        x += part.width
    if lit:
        whole.rows[4][0] = PALETTE["Y"]  # headlight
    return whole


def mountains(frame: Frame, snow: str, rock: str) -> None:
    """Two peaks, each a simple slope of one pixel per row."""
    for peak_x, peak_y in ((4, 2), (11, 3)):
        for y in range(peak_y, 8):
            spread = y - peak_y
            for x in range(peak_x - spread, peak_x + spread + 1):
                frame.set(x, y, snow if y - peak_y < 2 else rock)


def flakes(t: int, count: int, seed: int) -> list[tuple[int, int]]:
    """Snowflakes that fall one pixel per frame and loop every 16 frames."""
    out = []
    for i in range(count):
        x0 = (seed * 7 + i * 5) % SIZE
        y0 = (seed * 3 + i * 11) % SIZE
        sway = (0, 0, 1, 1)[(t + i) % 4]
        out.append(((x0 + sway) % SIZE, (y0 + t) % SIZE))
    return out


def passing_train(night: bool) -> list[Frame]:
    sprite = train(lit=night)
    frames = []
    # 64 frames: the train crosses in 57, and 64 is a multiple of the 16-frame
    # snowfall loop, so the night version loops without a jump.
    for t in range(64):
        f = Frame(PALETTE["b" if night else "c"])
        if night:
            for x, y in ((1, 1), (8, 0), (14, 1), (6, 3)):
                f.set(x, y, "w")
            mountains(f, snow="S", rock="g")
            f.fill_rect(0, 8, SIZE, 5, "d")
        else:
            mountains(f, snow="W", rock="G")
            f.fill_rect(0, 8, SIZE, 5, "N")
        f.fill_rect(0, 13, SIZE, 1, "w")
        for x in range(SIZE):
            f.set(x, 14, "M" if x % 2 == 0 else "g")
        f.fill_rect(0, 15, SIZE, 1, "g")
        f.blit(sprite, SIZE - t, 7)
        if night:
            for x, y in flakes(t, 9, seed=3):
                f.set(x, y, "W")
        frames.append(f)
    return frames


def zug() -> Piece:
    return Piece("train", "Red train through the Alps", passing_train(night=False), hold=70, finish=True)


def wiezug() -> Piece:
    return Piece("wintrain", "Christmas train in the snow", passing_train(night=True), hold=70, finish=True)


SIGNAL_SCENE = """
    bbbbbbbbbbbbbbbb
    bbbbbbbwwwwwwbbb
    bbbbbbbwggggwbbb
    bbbbbbbwggggwbbb
    bbbbbbbwggggwbbb
    bbbbbbbwggggwbbb
    bbbbbbbwggggwbbb
    bbbbbbbwggggwbbb
    bbbbbbbwggggwbbb
    bbbbbbbwggggwbbb
    bbbbbbbwwwwwwbbb
    nnnnnnnnnGGnnnnn
    nnnnnnnnnGGnnnnn
    wwwwwwwwwwwwwwww
    MgMgMgMgMgMgMgMg
    gggggggggggggggg
"""

LAMPS = {"red": (9, 2, "R"), "green": (9, 5, "N"), "orange": (9, 8, "O")}


def signal() -> Piece:
    """A main signal: stop, then clear, then clear at reduced speed."""
    base = Frame.from_art(SIGNAL_SCENE)

    def aspect(*lit: str) -> Frame:
        f = base.copy()
        for name in lit:
            x, y, colour = LAMPS[name]
            f.fill_rect(x, y, 2, 2, colour)
        return f

    frames = [aspect("red")] * 10 + [aspect()] + [aspect("green")] * 10 + [aspect("green", "orange")] * 6 + [aspect()]
    return Piece("signal", "Main signal", [f.copy() for f in frames], hold=400)


VIADUCT_SCENE = """
    cccccccccccccccc
    ccccccWccccccccc
    cccccWWWccccWccc
    ccccWGGGWccWWWcc
    cccGGGGGGGWGGGGc
    ccGGGGGGGGGGGGGG
    nnnnnnnnnnnnnnnn
    nNnnnNnnnnNnnnNn
    TTTTTTTTTTTTTTTT
    tTTTTtTTTTtTTTTt
    TTTNtTTTNtTTTNtT
    TTNNNtTNNNtTNNNt
    TTNNNtTNNNtTNNNt
    TTNNNtTNNNtTNNNt
    TTBBBtTBBBtTBBBt
    TTBBBtTBBBtTBBBt
"""

SMALL_TRAIN = Sprite("""
    ..G.....................
    .RRRRR.RRRRRR.RRRRRR.RRR
    RCRRRRgRCRCRCgRCRCRCgRCR
    .K..K..K...K..K...K..K..
""")


def viadukt() -> Piece:
    base = Frame.from_art(VIADUCT_SCENE)
    frames = []
    for t in range(SIZE + SMALL_TRAIN.width + 4):
        frames.append(base.copy().blit(SMALL_TRAIN, SIZE - t, 4))
    return Piece("viaduct", "Train on a stone viaduct", frames, hold=110, finish=True)


def front(frame: Frame, width: int, height: int, bottom: int) -> None:
    """The front of a loco, centred, with the Swiss triangle of headlights."""
    left = 8 - width // 2
    top = bottom - height + 1
    if width >= 6:
        frame.fill_rect(left, top, width, height, "R")
        screen = max(1, height // 3)
        frame.fill_rect(left + 1, top + 1 + (height >= 9), width - 2, screen, "g")
    lamp = 2 if width >= 12 else 1
    frame.fill_rect(8 - lamp, top, lamp * 2 if width >= 6 else 1, lamp, "W")
    frame.fill_rect(left + (width >= 6), bottom - lamp + 1, lamp, lamp, "W")
    frame.fill_rect(left + width - lamp - (width >= 6), bottom - lamp + 1, lamp, lamp, "W")


def zugfront() -> Piece:
    scene = Frame(PALETTE["b"])
    scene.fill_rect(0, 7, SIZE, 9, "g")
    for y in range(7, SIZE):
        spread = (y - 7) * 7 // 8
        scene.set(7 - spread, y, "G")
        scene.set(8 + spread, y, "G")
    frames = [scene.copy() for _ in range(6)]
    approach = [
        (2, 2, 7, 4),
        (4, 3, 8, 3),
        (6, 5, 9, 2),
        (8, 7, 10, 2),
        (10, 9, 12, 1),
        (12, 11, 13, 1),
        (14, 13, 14, 1),
        (16, 15, 15, 1),
    ]
    for width, height, bottom, repeat in approach:
        f = scene.copy()
        front(f, width, height, bottom)
        frames += [f.copy() for _ in range(repeat)]
    # A flash as it passes; light grey, not white, so the panel is never
    # asked for all 256 LEDs at full power.
    frames.append(Frame(PALETTE["w"]))
    frames.append(Frame(PALETTE["G"]))
    frames += [scene.copy() for _ in range(4)]
    return Piece("oncoming", "Train approaching at night", frames, hold=160, finish=True)


CABIN = Sprite("""
    ..g..
    .gGg.
    RRRRR
    RCRCR
    RRRRR
    .rrr.
""")


def cable_y(x: int) -> int:
    """The haul rope runs from the valley station (2, 12) to the top (14, 3)."""
    return round(12 - (x - 2) * 9 / 12)


def gondola(hx: int) -> Frame:
    f = Frame(PALETTE["c"])
    for x in range(5, SIZE):  # the mountain the rope climbs
        top = max(3, 18 - x)
        f.fill_rect(x, top, 1, SIZE - top, "G")
        if top < 7:  # snow only high up
            f.fill_rect(x, top, 1, 7 - top, "S")
    f.fill_rect(0, 13, SIZE, 3, "N")
    f.fill_rect(13, 1, 3, 3, "T")  # top station
    f.fill_rect(13, 1, 3, 1, "t")
    f.fill_rect(0, 11, 3, 5, "T")  # valley station
    f.fill_rect(0, 11, 3, 1, "t")
    f.set(1, 13, "Z")
    for x in range(2, 14):
        f.set(x, cable_y(x), "K")
    f.blit(CABIN, hx - 2, cable_y(hx))
    return f


def gondle() -> Piece:
    """A cabin rides up, waits at the top, and the next one sets off below."""
    stops = [2, 2, *range(2, 15), 14, 14]
    return Piece("gondola", "Cable car", [gondola(x) for x in stops], hold=160)


def tunnel_scene() -> Frame:
    """Two mountains with a tunnel portal each and a stone bridge between."""
    f = Frame(PALETTE["c"])
    for x in range(SIZE):
        top = min(x, 15 - x) + 1  # peaks at both edges, the valley in the middle
        if top < 8:
            f.fill_rect(x, top, 1, SIZE - top, "G")
            f.fill_rect(x, top, 1, max(0, 4 - top), "S")
    for x, y in ((5, 9), (10, 9), (4, 8), (11, 8)):  # firs on the slopes
        f.set(x, y, "n")
    f.fill_rect(3, 13, 10, 3, "B")  # the river
    f.fill_rect(3, 12, 10, 1, "T")  # the bridge deck
    for x in (5, 10):
        f.fill_rect(x, 13, 1, 3, "t")  # its piers
    for side in (0, 13):  # portals: a dark opening in a stone frame
        f.fill_rect(side, 7, 3, 1, "T")
        f.fill_rect(side + (2 if side == 0 else 0), 7, 1, 5, "T")
        f.fill_rect(side + (0 if side == 0 else 1), 8, 2, 4, "K")
    return f


TUNNEL_TRAIN = SMALL_TRAIN.mirrored()


def tunnel_frame(nose: int) -> Frame:
    """The train runs right; nose is the x of its front pixel."""
    scene = tunnel_scene()
    f = scene.copy()
    tail = nose - TUNNEL_TRAIN.width + 1
    f.blit(TUNNEL_TRAIN, tail, 8)
    f.set(nose, 10, "Y")  # headlight
    for y in range(8, 12):  # inside the mountains the train is hidden
        for x in (*range(0, 3), *range(13, SIZE)):
            f.set(x, y, scene.get(x, y))
    if -3 <= nose <= 1:  # its light in the left tunnel before it comes out
        f.set(1, 10, "O" if nose < 0 else "Y")
    if 13 <= tail <= 15:  # and the tail lamp going into the right one
        f.set(14, 10, "r")
    return f


def gotthard() -> Piece:
    noses = range(-3, 15 + TUNNEL_TRAIN.width)  # until the tail lamp is in the tunnel
    frames = [tunnel_frame(n) for n in noses] + [tunnel_scene() for _ in range(8)]
    return Piece("tunnels", "Train between two tunnels", frames, hold=90)


FREIGHT_LOCO = Sprite("""
    ...G....G..
    .RRRRRRRRRR
    RqRRRRRRRqR
    RRRRRRRRRRR
    gKKggggKKgg
""")


def freight_wagon(colour: str) -> Sprite:
    return Sprite(f"""
        {colour * 7}.
        {colour * 7}.
        ggggggg.
        .K...K..
    """)


CONTAINERS = ["B", "O", "N", "Y", "w", "P", "R"]


def freight_train() -> Sprite:
    parts = [FREIGHT_LOCO.recoloured({})] + [freight_wagon(c) for c in CONTAINERS]
    width = sum(part.width for part in parts) + 1
    whole = Sprite.__new__(Sprite)
    whole.rows = [[None] * width for _ in range(5)]
    x = 1
    for part in parts:
        top = 5 - part.height
        for dy, row in enumerate(part.rows):
            for dx, colour in enumerate(row):
                if colour is not None:
                    whole.rows[top + dy][x + dx] = colour
        x += part.width
    return whole


def lake(t: int) -> Frame:
    f = Frame(PALETTE["c"])
    for peak_x, peak_y in ((3, 1), (10, 2), (15, 1)):
        for y in range(peak_y, 6):
            spread = y - peak_y
            for x in range(peak_x - spread, peak_x + spread + 1):
                f.set(x, y, "S" if y - peak_y < 2 else "G")
    f.fill_rect(0, 5, SIZE, 4, "B")
    for i, (x, y) in enumerate(((2, 6), (7, 7), (12, 6), (5, 8), (14, 8))):
        if (t + i * 3) % 6 < 2:
            f.set(x, y, "C")
    f.fill_rect(0, 12, SIZE, 1, "w")
    for x in range(SIZE):
        f.set(x, 13, "M" if x % 2 == 0 else "g")
    f.fill_rect(0, 14, SIZE, 2, "N")
    return f


def gueter() -> Piece:
    """A long freight train with coloured containers along a lake."""
    train = freight_train()
    frames = []
    for t in range(SIZE + train.width + 2):
        frames.append(lake(t).blit(train, SIZE - t, 7))
    return Piece("freight", "Freight train along a lake", frames, hold=60, finish=True)


def line(frame: Frame, x0: int, y0: int, x1: int, y1: int, colours: list[str]) -> None:
    """A straight line from (x0, y0), its colours repeating along it."""
    steps = max(abs(x1 - x0), abs(y1 - y0))
    for i in range(steps + 1):
        x = x0 + round((x1 - x0) * i / steps) if steps else x0
        y = y0 + round((y1 - y0) * i / steps) if steps else y0
        frame.set(x, y, colours[(i // 2) % len(colours)])


def crossing(angle: int, lamps: int, train_x: int | None) -> Frame:
    """A level crossing: barrier at angle (90 up, 0 down), lamps 0, 1 or 2."""
    f = Frame(PALETTE["c"])
    f.fill_rect(0, 6, SIZE, 7, "N")
    for x, y in ((1, 5), (2, 4), (3, 5), (6, 5)):  # a hedge on the horizon
        f.set(x, y, "n")
    f.fill_rect(0, 13, SIZE, 1, "w")
    for x in range(SIZE):
        f.set(x, 14, "M" if x % 2 == 0 else "g")
    f.fill_rect(0, 15, SIZE, 1, "g")
    if train_x is not None:
        f.blit(train(lit=False), train_x, 7)
    f.fill_rect(12, 5, 1, 11, "G")  # the post
    f.fill_rect(12, 2, 3, 3, "K")  # the lamp box on top of it
    f.set(12, 3, "R" if lamps == 1 else "r")
    f.set(14, 3, "R" if lamps == 2 else "r")
    # The arm pivots low on the post, in front of the wheels, where both its
    # red and its white show against the train.
    radians = math.radians(angle)
    end_x = 11 - round(10 * math.cos(radians))
    end_y = 12 - round(10 * math.sin(radians))
    line(f, 11, 12, end_x, end_y, ["W", "R"])
    return f


def barriere() -> Piece:
    """The lights start, the barrier comes down, a train passes, it goes up."""
    frames = [crossing(90, 0, None) for _ in range(6)]
    blink = 0

    def lamps() -> int:
        nonlocal blink
        blink += 1
        return 1 + (blink // 6) % 2

    frames += [crossing(90, lamps(), None) for _ in range(6)]
    frames += [crossing(a, lamps(), None) for a in (75, 60, 45, 30, 15)]
    frames += [crossing(0, lamps(), None) for _ in range(6)]
    width = train(lit=False).width
    frames += [crossing(0, lamps(), x) for x in range(SIZE, -width - 1, -1)]
    frames += [crossing(0, lamps(), None) for _ in range(4)]
    frames += [crossing(a, lamps(), None) for a in (15, 30, 45, 60, 75)]
    frames += [crossing(90, 0, None) for _ in range(4)]
    return Piece("crossing", "Level crossing", frames, hold=70)


def join(parts: list[Sprite], gap: int = 0) -> Sprite:
    """Sprites side by side, bottoms aligned, gap columns between them."""
    height = max(part.height for part in parts)
    width = sum(part.width for part in parts) + gap * (len(parts) - 1)
    whole = Sprite.__new__(Sprite)
    whole.rows = [[None] * width for _ in range(height)]
    x = 0
    for part in parts:
        top = height - part.height
        for dy, row in enumerate(part.rows):
            for dx, colour in enumerate(row):
                if colour is not None:
                    whole.rows[top + dy][x + dx] = colour
        x += part.width + gap
    return whole


STEAM_LOCO = Sprite("""
    ..GG.........
    ..gg.....gggg
    .gggggggggqqg
    Ygggggggggggg
    RRRRRRRRRRRRR
    .gRg.gRg.gRg.
""")

OLD_COACH = Sprite("""
    mmmmmmmmmm
    MCCMCCMCCM
    MMMMMMMMMM
    gggggggggg
    .K.K..K.K.
""")


def hills(frame: Frame) -> None:
    for x in range(SIZE):
        top = 7 + round(1.5 * math.sin(x / 2.5))
        frame.fill_rect(x, top, 1, 13 - top, "N")
    for x, y in ((2, 7), (9, 6), (13, 8)):
        frame.fill_rect(x, y - 1, 1, 2, "n")
    frame.fill_rect(0, 13, SIZE, 1, "w")
    for x in range(SIZE):
        frame.set(x, 14, "M" if x % 2 == 0 else "g")
    frame.fill_rect(0, 15, SIZE, 1, "g")


def dampf() -> Piece:
    """A steam train in the hills; its puffs stay where it left them."""
    train = join([STEAM_LOCO, OLD_COACH, OLD_COACH], gap=1)
    frames = []
    puffs: list[tuple[int, int]] = []  # (x, frame it was made)
    for t in range(SIZE + train.width + 8):
        x = SIZE - t
        if t % 3 == 0 and -2 <= x + 2 < SIZE:
            puffs.append((x + 2, t))
        f = Frame(PALETTE["c"])
        hills(f)
        f.blit(train, x, 7)
        for px, born in puffs:
            age = t - born
            if age < 7:
                colour = "W" if age < 2 else "w" if age < 5 else "G"
                size = 1 if age < 1 else 2
                f.fill_rect(px + age // 3, 5 - age, size, size, colour)
        frames.append(f)
    return Piece("steam", "Steam train in the hills", frames, hold=80, finish=True)


PLOUGH = [
    Sprite(f"""
        ....RRRRRRRRR
        GG..RqqRRRRRR
        {a}G.RRRRRRRRR
        {b}GRRRRRRRRRR
        GGGgggggggggg
        ...K.K...K.K.
    """)
    for a, b in (("wG", "Gw"), ("Gw", "wG"))
]


def fraese_frame(t: int, x: int | None) -> Frame:
    f = Frame(PALETTE["c"])
    for peak_x, peak_y in ((3, 1), (12, 2)):
        for y in range(peak_y, 8):
            spread = y - peak_y
            for xx in range(peak_x - spread, peak_x + spread + 1):
                f.set(xx, y, "S" if y - peak_y < 3 else "G")
    f.fill_rect(0, 8, SIZE, 5, "S")
    f.fill_rect(0, 13, SIZE, 1, "w")
    for xx in range(SIZE):
        f.set(xx, 14, "M" if xx % 2 == 0 else "g")
    f.fill_rect(0, 15, SIZE, 1, "g")
    front = SIZE if x is None else x
    # Ahead of the plough the line is buried; behind it the rails show.
    f.fill_rect(0, 11, max(0, front), 3, "S")
    if x is not None:
        f.blit(PLOUGH[t % 2], x, 7)
        for i, (dx, dy) in enumerate(((0, 6), (-1, 5), (-2, 4), (-3, 4), (-4, 5), (-5, 6), (-6, 8))):
            if (i + t) % 3:
                f.set(x + dx, dy, "W" if (i + t) % 2 else "S")
    return f


def fraese() -> Piece:
    """A rotary snow plough clears the line and throws the snow high."""
    plough = PLOUGH[0]
    frames = [fraese_frame(t, SIZE - t) for t in range(SIZE + plough.width + 7)]
    frames += [fraese_frame(t, None) for t in range(4)]
    return Piece("snowplow", "Rotary snow plough", frames, hold=90)


def station(t: int) -> Frame:
    f = Frame(PALETTE["b"])
    for x, y in ((3, 1), (10, 0), (14, 2)):
        f.set(x, y, "w")
    f.fill_rect(0, 2, SIZE, 1, "G")  # the platform roof
    for x in (2, 13):
        f.fill_rect(x, 3, 1, 9, "G")  # its posts
        f.set(x - 1, 3, "Z")  # lamps
        f.set(x + 1, 3, "Z")
    f.fill_rect(0, 13, SIZE, 1, "w")  # the platform edge
    for x in range(SIZE):
        f.set(x, 14, "M" if (x + t * 0) % 2 == 0 else "g")
    f.fill_rect(0, 15, SIZE, 1, "g")
    return f


PERSON = Sprite("""
    F
    B
    g
""")


def bahnhof() -> Piece:
    """At night a train pulls in, a passenger gets on, it leaves."""
    lit = train(lit=True)
    stop = -15  # the first coach's door then stands at the middle
    arrive = [SIZE, 12, 7, 2, -3, -7, -10, -12, -13, -14, -15]
    leave = [-15, -16, -17, -19, -22, -26, -31, -37, -44]
    frames = []
    for x in arrive:
        frames.append(station(0).blit(lit, x, 6))
    door = 8  # where the passenger goes in
    for step in range(12):
        f = station(0).blit(lit, stop, 6)
        f.fill_rect(door, 8, 1, 4, "Z" if 1 <= step <= 10 else "R")  # the door
        walker = 1 + step if step < door - 1 else None
        if walker is not None:
            f.blit(PERSON, walker, 10)
        frames.append(f)
    for x in leave:
        frames.append(station(0).blit(lit, x, 6))
    frames += [station(0) for _ in range(4)]
    return Piece("station", "Night train at a station", frames, hold=150)


# The SBB logo, white on red. It is a trademark of SBB AG and not covered by
# the art licence; see the README.
SBB_LOGO = [
    "...WW..WW..WW...",
    "..WW...WW...WW..",
    ".WW....WW....WW.",
    "WWWWWWWWWWWWWWWW",
    "WWWWWWWWWWWWWWWW",
    ".WW....WW....WW.",
    "..WW...WW...WW..",
    "...WW..WW..WW...",
]


def sbb_frame(reach: int) -> Frame:
    """The logo drawn out from its centre to reach columns either side."""
    f = Frame(PALETTE["R"])
    for dy, row in enumerate(SBB_LOGO):
        for x, char in enumerate(row):
            if char == "W" and abs(x * 2 - 15) <= reach * 2 + 1:
                f.set(x, 4 + dy, "W")
    return f


def sbb() -> Piece:
    """The SBB logo grows out from its cross, then stays."""
    frames = [sbb_frame(r) for r in range(-1, 9)]
    frames += [sbb_frame(8) for _ in range(40)]
    return Piece("sbb", "SBB logo", frames, hold=100)


PIECES = [zug, wiezug, signal, viadukt, zugfront, gondle, gotthard, gueter, barriere, dampf, fraese, bahnhof, sbb]
