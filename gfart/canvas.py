"""A tiny drawing kit for 16x16 frames.

Art is written as text: one character per pixel, looked up in PALETTE. That
keeps every picture reviewable in a diff, and it is the reason the generator
needs nothing outside the standard library.
"""

from __future__ import annotations

SIZE = 16

RGB = tuple[int, int, int]
BLACK: RGB = (0, 0, 0)

# One palette for the whole set. LEDs show colour very differently from a
# screen: saturated colours read well, and the darkest shades either vanish or
# come out brighter than expected, so the dark entries here are kept sparing.
PALETTE: dict[str, RGB] = {
    "K": (0, 0, 0),  # black (an explicit "off" inside a sprite)
    "W": (255, 255, 255),  # white
    "w": (170, 170, 170),  # light grey
    "G": (100, 100, 100),  # grey
    "g": (45, 45, 45),  # dark grey
    "q": (90, 120, 150),  # glass
    "R": (235, 0, 0),  # railway red
    "r": (110, 0, 0),  # dark red
    "V": (160, 0, 45),  # red wine
    "v": (85, 0, 30),  # dark red wine
    "P": (130, 40, 180),  # grape
    "p": (70, 10, 110),  # dark grape
    "L": (210, 150, 255),  # grape highlight
    "N": (30, 160, 40),  # green
    "n": (10, 75, 20),  # dark green
    "l": (150, 230, 60),  # light green
    "Y": (255, 210, 0),  # yellow
    "O": (255, 110, 0),  # orange
    "A": (235, 150, 0),  # beer
    "a": (160, 80, 0),  # dark beer
    "F": (255, 245, 220),  # foam
    "B": (40, 90, 255),  # blue
    "b": (5, 10, 45),  # night sky
    "c": (90, 170, 255),  # day sky
    "C": (150, 210, 255),  # window reflection
    "S": (200, 225, 255),  # snow
    "d": (60, 75, 110),  # snow at night
    "M": (130, 65, 20),  # brown
    "m": (65, 30, 8),  # dark brown
    "T": (180, 150, 110),  # stone
    "t": (110, 90, 65),  # dark stone
    "Z": (255, 200, 90),  # warm window light
}

# What each palette letter is called, for the simulator's tooltips and the AI
# prompt in docs/ai-prompt.md (a test keeps that prompt in step).
NAMES: dict[str, str] = {
    "K": "black",
    "W": "white",
    "w": "light grey",
    "G": "grey",
    "g": "dark grey",
    "q": "glass",
    "R": "red",
    "r": "dark red",
    "V": "red wine",
    "v": "dark red wine",
    "P": "purple",
    "p": "dark purple",
    "L": "lilac",
    "N": "green",
    "n": "dark green",
    "l": "light green",
    "Y": "yellow",
    "O": "orange",
    "A": "amber",
    "a": "dark amber",
    "F": "cream",
    "B": "blue",
    "b": "night sky",
    "c": "day sky",
    "C": "pale blue",
    "S": "snow",
    "d": "snow at night",
    "M": "brown",
    "m": "dark brown",
    "T": "stone",
    "t": "dark stone",
    "Z": "warm light",
}

TRANSPARENT = "."


class Frame:
    """One 16x16 picture; pixels outside the grid are silently clipped."""

    def __init__(self, fill: RGB = BLACK) -> None:
        self.px: list[list[RGB]] = [[fill] * SIZE for _ in range(SIZE)]

    @classmethod
    def from_art(cls, art: str, palette: dict[str, RGB] | None = None) -> Frame:
        """A full frame from 16 lines of 16 characters; "." is black."""
        lines = [line.strip() for line in art.strip("\n").splitlines() if line.strip()]
        if len(lines) != SIZE or any(len(line) != SIZE for line in lines):
            raise ValueError("a full frame needs exactly 16 rows of 16 pixels")
        return cls().blit(Sprite(art, palette), 0, 0)

    def copy(self) -> Frame:
        clone = Frame()
        clone.px = [row[:] for row in self.px]
        return clone

    def set(self, x: int, y: int, colour: RGB | str) -> None:
        if 0 <= x < SIZE and 0 <= y < SIZE:
            self.px[y][x] = PALETTE[colour] if isinstance(colour, str) else colour

    def get(self, x: int, y: int) -> RGB:
        return self.px[y][x]

    def blit(self, sprite: Sprite, x: int, y: int) -> Frame:
        for dy, row in enumerate(sprite.rows):
            for dx, colour in enumerate(row):
                if colour is not None:
                    self.set(x + dx, y + dy, colour)
        return self

    def fill_rect(self, x: int, y: int, w: int, h: int, colour: RGB | str) -> Frame:
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, colour)
        return self

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Frame) and self.px == other.px

    def __hash__(self) -> int:  # frames are mutable; hash by identity is wrong
        raise TypeError("Frame is mutable and not hashable")


class Sprite:
    """A picture of any size with transparent pixels, drawn onto frames."""

    def __init__(self, art: str, palette: dict[str, RGB] | None = None) -> None:
        pal = PALETTE if palette is None else palette
        lines = [line.strip() for line in art.strip("\n").splitlines()]
        lines = [line for line in lines if line]
        width = max(len(line) for line in lines)
        self.rows: list[list[RGB | None]] = []
        for line in lines:
            row: list[RGB | None] = []
            for char in line.ljust(width, TRANSPARENT):
                if char == TRANSPARENT:
                    row.append(None)
                elif char in pal:
                    row.append(pal[char])
                else:
                    raise ValueError(f"unknown palette character {char!r}")
            self.rows.append(row)

    @property
    def width(self) -> int:
        return len(self.rows[0])

    @property
    def height(self) -> int:
        return len(self.rows)

    def mirrored(self) -> Sprite:
        clone = Sprite.__new__(Sprite)
        clone.rows = [row[::-1] for row in self.rows]
        return clone

    def recoloured(self, mapping: dict[str, str]) -> Sprite:
        """The same sprite with palette colours swapped, e.g. lit windows."""
        swap = {PALETTE[old]: PALETTE[new] for old, new in mapping.items()}
        clone = Sprite.__new__(Sprite)
        clone.rows = [[swap.get(c, c) if c else c for c in row] for row in self.rows]
        return clone
