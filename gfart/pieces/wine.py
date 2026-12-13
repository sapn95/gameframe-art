"""Wine: a glass being poured, a bunch of grapes, and a toast."""

from __future__ import annotations

from ..canvas import Frame, Sprite
from . import Piece

GLASS = """
    ................
    ................
    ................
    ....q......q....
    ....q......q....
    ....q......q....
    ....q......q....
    .....q....q.....
    ......qqqq......
    .......qq.......
    .......qq.......
    .......qq.......
    .......qq.......
    .....qqqqqq.....
    ................
    ................
"""

# The inside of the bowl, bottom row first: (y, first x, last x).
BOWL = [(7, 6, 9), (6, 5, 10), (5, 5, 10), (4, 5, 10)]


def poured(level: int, stream: tuple[int, int] | None = None, sparkle: bool = False) -> Frame:
    f = Frame.from_art(GLASS)
    for i, (y, x0, x1) in enumerate(BOWL[:level]):
        top = i == level - 1
        for x in range(x0, x1 + 1):
            f.set(x, y, "V" if top else "v")
    if stream:
        for y in range(stream[0], stream[1] + 1):
            f.set(8, y, "V")
    if sparkle:
        f.set(5, 3, "W")
        f.set(11, 2, "W")
    return f


def wyglas() -> Piece:
    surface = {0: 7, 1: 6, 2: 5, 3: 4, 4: 3}  # the stream stops above the wine
    frames = [poured(0), poured(0), poured(0, (0, 1)), poured(0, (0, 7))]
    for level in range(1, 5):
        frames += [poured(level, (0, surface[level]))] * 2
    frames += [poured(4, (2, 3)), poured(4)]
    frames += [poured(4, sparkle=t % 2 == 0) for t in range(8)]
    return Piece("wineglas", "A glass of red wine", [f.copy() for f in frames], hold=180, finish=True)


GRAPE_ROWS = [(4, 3, 5), (6, 4, 4), (8, 5, 3), (10, 6, 2), (12, 7, 1)]  # y, first x, count

STEM_AND_LEAF = Sprite("""
    ..........n...
    ........MnNNn.
    ........MNNlNN
    .......M..nNNn
""")

GLINTS = [(3, 4), (9, 6), (5, 8), (7, 10), (11, 4), (6, 6)]


def grapes(glint: int) -> Frame:
    f = Frame()
    f.blit(STEM_AND_LEAF, 0, 0)
    for y, x0, count in GRAPE_ROWS:
        for i in range(count):
            x = x0 + i * 2
            f.fill_rect(x, y, 2, 2, "P")
            f.set(x + 1, y + 1, "p")
            f.set(x, y, "L")
    gx, gy = GLINTS[glint % len(GLINTS)]
    f.set(gx, gy, "W")
    return f


def truube() -> Piece:
    return Piece("grapes", "Grapes", [grapes(i) for i in range(len(GLINTS))], hold=450)


WINE_GLASS = Sprite("""
    q...q
    qVVVq
    qvvvq
    .qvq.
    ..q..
    ..q..
    .qqq.
""")

SPARKS = [
    [],
    [(7, 3, "Y"), (8, 3, "Y"), (7, 4, "W"), (8, 4, "W")],
    [(6, 2, "Y"), (9, 2, "Y"), (7, 3, "W"), (8, 3, "W"), (7, 4, "W"), (8, 4, "W"), (5, 5, "Y"), (10, 5, "Y")],
    [(5, 1, "Y"), (10, 1, "Y"), (7, 2, "Y"), (8, 2, "Y"), (4, 4, "Y"), (11, 4, "Y")],
    [(4, 0, "O"), (11, 0, "O"), (3, 4, "O"), (12, 4, "O")],
]


def clink(
    left: Sprite, right: Sprite, bursts: list[list[tuple[int, int, str]]], rest_y: int, contact: int = 0
) -> list[Frame]:
    """Two drinks meet in the middle, something flies, and they part again.

    At contact the left sprite ends at x=7 and the right one starts at x=8,
    plus `contact` pixels of air on each side for drinks that would otherwise
    merge into one shape. They start two pixels further apart and lift by two
    at the moment of contact.
    """
    touch_left = 8 - left.width - contact
    moves = [(2, 0)] * 4 + [(1, 0), (0, 1), (0, 2)]
    frames = []

    def place(gap: int, lift: int, burst: list[tuple[int, int, str]]) -> Frame:
        f = Frame()
        f.blit(left, touch_left - gap, rest_y - lift)
        f.blit(right, 8 + contact + gap, rest_y - lift)
        for x, y, colour in burst:
            f.set(x, y, colour)
        return f

    for gap, lift in moves:
        frames.append(place(gap, lift, []))
    for burst in bursts[1:]:
        frames.append(place(0, 2, burst))
    frames += [place(0, 2, [])] * 2
    for gap, lift in reversed(moves):
        frames.append(place(gap, lift, []))
    return [f.copy() for f in frames]


def wyprost() -> Piece:
    frames = clink(WINE_GLASS, WINE_GLASS, SPARKS, rest_y=8)
    return Piece("toast", "A toast with wine", frames, hold=160, finish=True)


PIECES = [wyglas, truube, wyprost]
