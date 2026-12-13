"""Alps: a brown cow with her bell, and a peak in the alpenglow."""

from __future__ import annotations

from ..canvas import PALETTE, RGB, SIZE, Frame, Sprite
from . import Piece
from .railway import mountains

BODY = Sprite("""
    MMMMMMMMMm
    MMMMMMMMMM
    MMMMMMMMMm
    .MMMMMMMM.
    .M.M..M.M.
    .t.t..t.t.
""")

HEAD = Sprite("""
    F..F
    MMMM
    MKMM
    TTMM
    TT..
""")

TAILS = [
    Sprite("m.\n.m\n.m\n.F"),
    Sprite("m\nm\nm\nF"),
    Sprite("m.\nm.\nm.\nF."),
    Sprite("m\nm\nm\nF"),
]


def meadow() -> Frame:
    f = Frame(PALETTE["c"])
    mountains(f, "S", "G")
    f.fill_rect(0, 8, SIZE, 8, "N")
    for x, y in ((1, 15), (6, 15), (12, 14), (15, 10), (9, 15)):
        f.set(x, y, "l")
    for x, y in ((14, 14), (2, 9)):
        f.set(x, y, "Y")
    return f


def cow(t: int) -> Frame:
    f = meadow()
    f.blit(BODY, 4, 8)
    f.blit(TAILS[t % len(TAILS)], 14, 8)
    graze = 6 <= t <= 9
    hy = 8 if graze else 6
    f.blit(HEAD, 1, hy)
    if t % 6 == 2 and not graze:
        f.set(2, hy + 2, "M")  # a blink
    # The bell hangs under the neck and swings; it rings at both ends.
    if not graze:
        swing = (0, 1, 0, -1)[t % 4]
        f.set(4, 12, "m")
        f.set(4 + min(swing, 0), 13, "Y")
        if swing:
            f.set(2 if swing < 0 else 6, 12, "Y")
    return f


def chue() -> Piece:
    return Piece("cow", "Cow with her bell", [cow(t) for t in range(12)], hold=220)


# Sky (top, bottom), snow, rock and forest through a day; each a keyframe the
# animation blends between.
KEYS: list[tuple[RGB, RGB, RGB, RGB, RGB]] = [
    ((40, 110, 230), (120, 190, 255), (220, 235, 255), (110, 90, 65), (10, 75, 20)),  # day
    ((50, 70, 170), (255, 160, 50), (255, 205, 120), (120, 80, 45), (10, 50, 15)),  # evening
    ((30, 25, 90), (200, 50, 80), (255, 80, 100), (90, 35, 40), (5, 30, 10)),  # alpenglow
    ((5, 10, 45), (15, 20, 60), (60, 75, 110), (30, 30, 40), (0, 12, 4)),  # night
    ((5, 10, 45), (15, 20, 60), (60, 75, 110), (30, 30, 40), (0, 12, 4)),  # night, stars
    ((40, 40, 120), (240, 120, 140), (255, 170, 170), (100, 60, 60), (5, 35, 12)),  # dawn
]
STEPS = [6, 4, 4, 6, 4, 4]  # frames from each keyframe to the next

PEAK = """
    .......s........
    .......ss.......
    ......sss.......
    ......ssss......
    .....sssrss.....
    ....ssrsrrss....
    ....srrrrrrs....
    ...rrrrrrrrrr...
    ..rrrrrrrrrrrr..
    .rrrrrrrrrrrrrr.
    rrrrrrrrrrrrrrrr
"""

STARS = [(1, 1), (4, 3), (12, 1), (14, 4), (2, 6), (10, 2), (15, 0)]


def _mix(a: RGB, b: RGB, k: float) -> RGB:
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b, strict=True))  # type: ignore[return-value]


def glow(t: int) -> Frame:
    seg, k = 0, 0.0
    left = t
    for i, steps in enumerate(STEPS):
        if left < steps:
            seg, k = i, left / steps
            break
        left -= steps
    now = [_mix(a, b, k) for a, b in zip(KEYS[seg], KEYS[(seg + 1) % len(KEYS)], strict=True)]
    top, bottom, snow, rock, forest = now
    f = Frame()
    for y in range(13):
        f.fill_rect(0, y, SIZE, 1, _mix(top, bottom, y / 12))
    night = max(0.0, 1 - abs(sum(STEPS[:3]) + STEPS[3] - t) / 5)
    if night > 0.3:
        for i, (x, y) in enumerate(STARS):
            if (t + i) % 3:
                f.set(x, y, _mix(top, (230, 230, 255), night))
    peak = Sprite(PEAK, {"s": snow, "r": rock})
    f.blit(peak, 0, 3)
    f.fill_rect(0, 13, SIZE, 3, forest)
    for x in range(0, SIZE, 3):
        f.set(x + 1, 12, forest)
    return f


def alpeglue() -> Piece:
    return Piece("alpglow", "Alpenglow", [glow(t) for t in range(sum(STEPS))], hold=260)


PIECES = [chue, alpeglue]
