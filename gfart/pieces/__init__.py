"""Every generated piece, by theme.

A piece is one folder on the card: its frames, and the playback settings that
go into its config.ini. To add a generated piece, write a function returning a
Piece in one of the theme modules and list it in that module's PIECES.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..canvas import Frame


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
            "# Generated; edit gfart/pieces, not this file.",
            "[animation]",
            f"hold = {self.hold}",
            f"loop = {'true' if self.loop else 'false'}",
            f"finish = {'true' if self.finish else 'false'}",
        ]
        return "\n".join(lines) + "\n"


def all_pieces() -> list[Piece]:
    from . import bahn, bier, wienacht, wy

    pieces: list[Piece] = []
    for module in (bahn, wy, bier, wienacht):
        theme = module.__name__.rsplit(".", 1)[-1]
        for make in module.PIECES:
            piece = make()
            piece.theme = theme
            pieces.append(piece)
    return pieces
