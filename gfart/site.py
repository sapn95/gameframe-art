"""The simulator: one self-contained HTML page with every piece in it.

The page needs no server and loads nothing from elsewhere. Everything it
shows comes from art/, the palette and docs/ai-prompt.md, inlined at build
time; GitHub Pages serves the result.
"""

from __future__ import annotations

import base64
import configparser
import json
import re
from pathlib import Path

from . import bmp, layout
from .canvas import NAMES, PALETTE, RGB, Frame
from .pieces import THEMES, all_pieces

WEB = Path(__file__).resolve().parent / "web"
PROMPT = Path(__file__).resolve().parents[1] / "docs" / "ai-prompt.md"
REPOSITORY = "https://github.com/sapn95/gameframe-art"
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"


def prompt_text(path: Path = PROMPT) -> str:
    """The prompt itself: the ```text block of docs/ai-prompt.md."""
    if not path.exists():
        raise ValueError(f"{path} is missing; run gfart site from a checkout of the repository")
    match = re.search(r"^```text\n(.*?)^```", path.read_text(encoding="utf-8"), re.DOTALL | re.MULTILINE)
    if not match:
        raise ValueError(f"{path} has no ```text block")
    # The block ends with a placeholder idea; the simulator adds the real one.
    return re.sub(r"\nIdea:[^\n]*\n?$", "\n", match.group(1))


def _more_than_animation(config: Path) -> bool:
    """Whether config.ini holds settings the browser would not write again."""
    if not config.exists():
        return False
    parser = configparser.ConfigParser()
    parser.read_string(config.read_text(encoding="utf-8", errors="replace"))
    return any(
        section != "animation" or set(parser[section]) - {"hold", "loop", "finish"} for section in parser.sections()
    )


def encode(frames: list[Frame]) -> dict[str, object]:
    """Frames as indices into a colour list: a fraction of the size of hex."""
    colours: list[RGB] = []
    index: dict[RGB, int] = {}
    for frame in frames:
        for row in frame.px:
            for rgb in row:
                if rgb not in index:
                    index[rgb] = len(colours)
                    colours.append(rgb)
    width = 1
    while len(colours) > len(ALPHABET) ** width:
        width += 1

    def code(i: int) -> str:
        digits = []
        for _ in range(width):
            i, digit = divmod(i, len(ALPHABET))
            digits.append(ALPHABET[digit])
        return "".join(reversed(digits))

    return {
        "colors": [f"{r:02x}{g:02x}{b:02x}" for r, g, b in colours],
        "width": width,
        "frames": ["".join(code(index[rgb]) for row in f.px for rgb in row) for f in frames],
    }


def data(art: Path) -> dict[str, object]:
    generated = all_pieces()
    meta = {piece.folder: piece for piece in generated}
    position = {piece.folder: i for i, piece in enumerate(generated)}
    order = {theme: i for i, theme in enumerate(THEMES)}
    pieces = []
    for folder in layout.art_folders(art):
        paths = sorted(folder.glob("*.bmp"), key=lambda p: int(p.stem))
        if not paths:
            continue
        piece = meta.get(folder.name)
        settings = layout.animation(folder)
        sizes = {bmp.decode(p.read_bytes())[:2] for p in paths}
        # The panel shows the top left 16x16 of a larger image; downloads
        # need the files themselves, or the folder would no longer pan.
        # The same for credits and for a still image with settings, which the
        # browser would not write again.
        extras = sorted(p for p in folder.iterdir() if p.is_file() and layout.EXTRA_FILES.match(p.name))
        raw = None
        if (
            sizes != {(16, 16)}
            or any(p.suffix == ".txt" for p in extras)
            or (len(paths) == 1 and extras)
            or _more_than_animation(folder / "config.ini")
        ):
            files = [*paths, *extras]
            raw = {p.name: base64.b64encode(p.read_bytes()).decode() for p in files}
        pieces.append(
            {
                "name": folder.name,
                "title": piece.title if piece else folder.name,
                "theme": piece.theme if piece else "more",
                "hold": settings.get("hold"),
                "loop": settings.get("loop", True),
                "finish": settings.get("finish", False),
                **encode([bmp.top_left(p.read_bytes()) for p in paths]),
                **({"raw": raw} if raw else {}),
            }
        )
    # By theme, and within a theme in the order the theme module lists them.
    pieces.sort(key=lambda p: (order.get(str(p["theme"]), len(order)), position.get(str(p["name"]), len(position))))
    from . import collections

    return {
        "repository": REPOSITORY,
        "collections": [
            {"name": c.name, "title": c.title, "pieces": c.pieces, "theme": c.theme}
            for c in collections.load(art).values()
            # Only sets the gallery has every piece of: a zip must hold what it says.
            if set(c.pieces) <= {str(p["name"]) for p in pieces}
        ],
        "palette": [{"char": c, "hex": f"{r:02x}{g:02x}{b:02x}", "name": NAMES[c]} for c, (r, g, b) in PALETTE.items()],
        "themes": THEMES,
        "stock": sorted(layout.STOCK_FOLDERS),
        "prompt": prompt_text(),
        "pieces": pieces,
    }


def page(art: Path) -> str:
    template = (WEB / "index.html").read_text(encoding="utf-8")
    payload = json.dumps(data(art), separators=(",", ":"), ensure_ascii=False)
    # Inside <script>, "</" or "<!--" would change how HTML reads the element;
    # "\u003c" is the same JSON and no "<" is left.
    payload = payload.replace("<", "\\u003c")
    parts = {
        "/*STYLE*/": (WEB / "style.css").read_text(encoding="utf-8"),
        "/*FORMAT*/": (WEB / "piece-format.js").read_text(encoding="utf-8"),
        "/*APP*/": (WEB / "app.js").read_text(encoding="utf-8"),
        "/*DATA*/": payload,
    }
    for marker, text in parts.items():
        if template.count(marker) != 1:
            raise ValueError(f"index.html needs exactly one {marker}")
        template = template.replace(marker, text)
    return template


def write(art: Path, out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    target = out / "index.html"
    target.write_text(page(art), encoding="utf-8")
    return target
