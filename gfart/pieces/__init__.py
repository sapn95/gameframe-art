"""Every generated piece, by theme.

A piece is one folder on the card: its frames, and the playback settings that
go into its config.ini. There are two kinds of source:

- Code: a function returning a Piece in one of the theme modules here, listed
  in that module's PIECES. Good for motion that follows a rule.
- Text: pieces/<name>.txt at the top of the repository, in the format of
  gfart.textart. That is what the simulator and the AI prompt produce.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from ..canvas import Frame

TEXT_PIECES = Path(__file__).resolve().parents[2] / "pieces"

# Theme slugs and the headings they get in the README and the simulator.
THEMES = {
    "railway": "Railway",
    "alps": "Alps",
    "wine": "Wine",
    "beer": "Beer",
    "christmas": "Christmas",
    "newyear": "New Year",
    "more": "More",
}


@dataclass
class Piece:
    folder: str  # the folder name on the card; gfart.layout has the rules
    title: str
    frames: list[Frame]
    hold: int | None = None  # milliseconds per frame; None for a still image
    loop: bool = True
    # Play the animation to its last frame before moving to the next folder.
    finish: bool = False
    theme: str = field(default="", compare=False)

    def config_ini(self) -> str | None:
        """The folder's config.ini, or None when the defaults are right."""
        if len(self.frames) == 1:
            return None
        lines = [
            "# Made with gameframe-art",
            "[animation]",
            f"hold = {self.hold}",
            f"loop = {'true' if self.loop else 'false'}",
            f"finish = {'true' if self.finish else 'false'}",
        ]
        return "\n".join(lines) + "\n"


def text_pieces(folder: Path = TEXT_PIECES) -> list[Piece]:
    from .. import textart
    from ..layout import check_name

    pieces = []
    for path in sorted(folder.glob("*.txt")) if folder.is_dir() else []:
        problems = check_name(path.stem)
        if problems:
            raise ValueError(f"{path.name}: the file name is the folder name, and {'; '.join(problems)}")
        try:
            parsed = textart.parse(path.read_text(encoding="utf-8"))
        except textart.TextArtError as exc:
            raise ValueError(f"{path.name}: {exc}") from None
        if parsed.name and parsed.name != path.stem:
            raise ValueError(f"{path.name}: name says {parsed.name!r}; rename the file or the name")
        theme = parsed.theme if parsed.theme in THEMES else "more"
        hold = None if len(parsed.frames) == 1 else (parsed.hold if parsed.hold is not None else 100)
        pieces.append(
            Piece(path.stem, parsed.title or path.stem, parsed.frames, hold, parsed.loop, parsed.finish, theme)
        )
    return pieces


def all_pieces(text: Path = TEXT_PIECES) -> list[Piece]:
    from . import alps, beer, christmas, more, newyear, railway, wine

    pieces: list[Piece] = []
    for module in (railway, alps, wine, beer, christmas, newyear, more):
        theme = module.__name__.rsplit(".", 1)[-1]
        for make in module.PIECES:
            piece = make()
            piece.theme = theme
            pieces.append(piece)
    return pieces + text_pieces(text)
