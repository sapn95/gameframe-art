"""The piece text format: a whole animation as plain text.

It is the format the simulator copies and downloads, the one the AI prompt in
docs/ai-prompt.md asks for, and the one pieces/*.txt are written in::

    title: Coffee
    hold: 200
    loop: true
    colors: 1=#3a1f00 2=#c08040

    ................
    ...  (16 rows of 16 characters: one frame)

    ................
    ...  (the next frame, after a blank line)

"." is an LED that is off. Every other character is a colour from the palette
in gfart.canvas, or one defined on the colors line. The parser forgives what
chat answers tend to add: code fences, "Frame 2" labels, "#" comments, lines
of prose and pixels separated by spaces. gfart/web/piece-format.js is the same parser for
the browser; tests/js checks that both read every piece alike.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .canvas import BLACK, NAMES, PALETTE, RGB, SIZE, Frame

MAX_FRAMES = 1000
MAX_HOLD = 60000
SETTINGS = ("name", "title", "theme", "hold", "loop", "finish", "colors")
ALIASES = {"colours": "colors", "palette": "colors", "speed": "hold"}
# Characters for colours outside the palette, in the order dump() hands them
# out. Neither "=" nor ":" is among them: a row must never look like a setting.
SPARE = "123456789DEHIJQUXefhijkosuxyz*+@%&$!?~^<>/"
FREE = "".join(c for c in SPARE if c not in PALETTE)

_SETTING = re.compile(r"^([A-Za-z]+)\s*[:=]\s*(.*)$")
_LABEL = re.compile(r"^(frame|f)\s*\d*\s*[:.)]?$", re.IGNORECASE)
# One printable ASCII character per colour, so that Python and the browser
# count the pixels of a row alike.
_COLOUR = re.compile(r"([!-~])\s*=\s*#?([0-9a-fA-F]{6})\b")
_TRUE = {"true": True, "yes": True, "1": True, "false": False, "no": False, "0": False}


class TextArtError(ValueError):
    """The text is not a piece; .errors lists every problem with its line."""

    def __init__(self, errors: list[str]) -> None:
        super().__init__("; ".join(errors))
        self.errors = errors


@dataclass
class TextPiece:
    frames: list[Frame]
    name: str = ""
    title: str = ""
    theme: str = ""
    hold: int | None = None
    loop: bool = True
    finish: bool = False
    colours: dict[str, RGB] = field(default_factory=dict)


def _hex(value: str) -> RGB:
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def _row(line: str) -> str | None:
    """A row as written, with spaces between its pixels taken out, or None
    for a line of prose ("Here is your piece:") that a chat answer added."""
    parts = line.split()
    if len(parts) == 1:
        return line
    if all(len(p) == 1 for p in parts):
        return "".join(parts)
    return None


class _Reader:
    def __init__(self) -> None:
        self.piece = TextPiece(frames=[])
        self.errors: list[str] = []
        self.block: list[tuple[int, str]] = []
        self.blocks: list[list[tuple[int, str]]] = []
        self.too_many = False

    def setting(self, n: int, key: str, value: str) -> None:
        value = value.strip()
        if key in ("name", "title", "theme"):
            setattr(self.piece, key, value)
        elif key == "hold":
            if not re.fullmatch(r"[0-9]{1,6}", value) or int(value) > MAX_HOLD:
                self.errors.append(f"line {n}: hold must be a number of milliseconds up to {MAX_HOLD}")
            else:
                self.piece.hold = int(value)
        elif key in ("loop", "finish"):
            if value.lower() not in _TRUE:
                self.errors.append(f"line {n}: {key} must be true or false")
            else:
                setattr(self.piece, key, _TRUE[value.lower()])
        else:  # colors
            found = _COLOUR.findall(value)
            if not found or re.sub(r"[\s,;]", "", _COLOUR.sub("", value)):
                self.errors.append(f"line {n}: colors needs entries like 1=#ff8800, and nothing else")
            for char, code in found:
                if char in ".#:=`":
                    self.errors.append(f"line {n}: {char!r} cannot name a colour")
                else:
                    self.piece.colours[char] = _hex(code)

    def end_block(self) -> None:
        if self.block:
            # Past the limit the frames are not even kept: a huge paste must
            # not build them all before it is refused.
            if len(self.blocks) < MAX_FRAMES:
                self.blocks.append(self.block)
            else:
                self.too_many = True
            self.block = []

    def line(self, n: int, raw: str, outside: bool) -> None:
        line = raw.strip()
        if outside and not line.startswith("```"):
            return  # prose around a fenced answer
        if not line or line.startswith("```") or (len(line) != SIZE and _LABEL.match(line)):
            self.end_block()
            return
        if line.startswith("#"):
            return
        match = _SETTING.match(line)
        if match:
            key = match.group(1).lower()
            key = ALIASES.get(key, key)
            if key in SETTINGS:
                self.end_block()
                self.setting(n, key, match.group(2))
            elif " " not in match.group(2).strip():
                self.errors.append(f"line {n}: unknown setting {match.group(1)!r}")
            # else prose with a label, such as "Note: I used warm colours."
            return
        row = _row(line)
        known = {*PALETTE, *self.piece.colours, "."}
        # A short remark before or after a frame, such as "Sure!", is prose; a
        # row that is mostly pixels, such as "................X", is a row of the
        # wrong width and gets its error.
        if (
            row is not None
            and len(self.block) in (0, SIZE)
            and len(row) != SIZE
            and sum(c in known for c in row) * 4 < len(row) * 3
        ):
            row = None
        if row is not None:
            self.block.append((n, row))

    def frames(self) -> None:
        palette = {**PALETTE, **self.piece.colours}
        for block in self.blocks:
            first = block[0][0]
            if len(block) != SIZE:
                self.errors.append(f"line {first}: this frame has {len(block)} rows; a frame needs {SIZE}")
                continue
            frame = Frame()
            ok = True
            for y, (n, row) in enumerate(block):
                if len(row) != SIZE:
                    self.errors.append(f"line {n}: {len(row)} pixels; a row needs {SIZE}")
                    ok = False
                    continue
                for x, char in enumerate(row):
                    if char == ".":
                        continue
                    if char not in palette:
                        self.errors.append(f"line {n}: {char!r} is neither in the palette nor on the colors line")
                        ok = False
                        break
                    frame.px[y][x] = palette[char]
            if ok:
                self.piece.frames.append(frame)


def parse(text: str) -> TextPiece:
    reader = _Reader()
    lines = text.removeprefix("\ufeff").splitlines()
    # When the answer has code fences, only what is inside them counts.
    fenced = any(line.strip().startswith("```") for line in lines)
    inside = False
    for n, raw in enumerate(lines, 1):
        if raw.strip().startswith("```"):
            inside = not inside
        reader.line(n, raw, outside=fenced and not inside and not raw.strip().startswith("```"))
    reader.end_block()
    reader.frames()
    if not reader.blocks and not reader.errors:
        reader.errors.append("no frames: a frame is 16 rows of 16 characters")
    if reader.too_many:
        reader.errors.append(f"more than {MAX_FRAMES} frames; {MAX_FRAMES} at most")
    if reader.errors:
        raise TextArtError(reader.errors)
    return reader.piece


def _settings(piece: TextPiece) -> list[str]:
    """The header lines; a still image only lists what differs from the default."""
    head = [f"{key}: {getattr(piece, key)}" for key in ("name", "title", "theme") if getattr(piece, key)]
    many = len(piece.frames) > 1
    if many or piece.hold is not None:
        head.append(f"hold: {piece.hold if piece.hold is not None else 100}")
    if many or not piece.loop:
        head.append(f"loop: {'true' if piece.loop else 'false'}")
    if piece.finish:
        head.append("finish: true")
    return head


def dump(piece: TextPiece) -> str:
    """The text of a piece; colours outside the palette go on a colors line."""
    if len(piece.frames) > MAX_FRAMES:
        raise ValueError(f"{len(piece.frames)} frames; the text format takes {MAX_FRAMES} at most")
    names = {BLACK: "."}
    for char, rgb in PALETTE.items():
        names.setdefault(rgb, char)
    extra: dict[RGB, str] = {}
    spare = iter(FREE)
    body = []
    for frame in piece.frames:
        rows = []
        for row in frame.px:
            chars = []
            for rgb in row:
                if rgb not in names and rgb not in extra:
                    try:
                        extra[rgb] = next(spare)
                    except StopIteration:
                        raise ValueError(f"more than {len(FREE)} colours outside the palette") from None
                chars.append(names.get(rgb) or extra[rgb])
            rows.append("".join(chars))
        body.append("\n".join(rows))
    if piece.hold is not None and piece.hold > MAX_HOLD:
        raise ValueError(f"hold {piece.hold} is more than the text format takes ({MAX_HOLD} ms)")
    head = _settings(piece)
    if extra:
        head.append("colors: " + " ".join(f"{c}=#{r:02x}{g:02x}{b:02x}" for (r, g, b), c in extra.items()))
    return "\n".join(head) + "\n\n" + "\n\n".join(body) + "\n"


def palette_lines() -> list[str]:
    """The palette as the AI prompt lists it."""
    return [f"{char} #{r:02x}{g:02x}{b:02x} {NAMES[char]}" for char, (r, g, b) in PALETTE.items()]
