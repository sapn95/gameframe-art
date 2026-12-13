"""Write the generated pieces into art/, or check that art/ matches them.

Only the folders of generated pieces are touched. Every other folder in art/
was added by hand and is left alone.
"""

from __future__ import annotations

import re
from pathlib import Path

from . import bmp
from .pieces import Piece, all_pieces, text_pieces

# What a build writes into a folder; anything else was put there by hand.
BUILT = re.compile(r"^(\d+\.bmp|config\.ini)$")


def files_of(piece: Piece) -> dict[str, bytes]:
    files = {f"{i}.bmp": bmp.encode(frame) for i, frame in enumerate(piece.frames)}
    ini = piece.config_ini()
    if ini is not None:
        files["config.ini"] = ini.encode()
    return files


def build(art: Path, check: bool = False) -> list[str]:
    """Write (or with check=True, compare) every generated folder.

    Returns the differences found: the files written, or in check mode the
    files that are out of date.
    """
    changes = []
    pieces = all_pieces()
    seen: set[str] = set()
    from_text = {piece.folder for piece in text_pieces()}
    for piece in pieces:  # all of them before anything is written
        if piece.folder in seen:
            raise ValueError(f"two pieces share the folder name {piece.folder!r}; rename one")
        seen.add(piece.folder)
        folder = art / piece.folder
        hand = sorted(p.name for p in folder.iterdir() if not BUILT.match(p.name)) if folder.is_dir() else []
        if piece.folder in from_text and hand:
            # A new pieces/<name>.txt must not take over a folder added by hand.
            raise ValueError(
                f"pieces/{piece.folder}.txt would replace art/{piece.folder}/, which holds {', '.join(hand)}; "
                "rename the text piece, or delete the folder to let the text piece own it"
            )
    for piece in pieces:
        folder = art / piece.folder
        wanted = files_of(piece)
        present = {p.name for p in folder.iterdir()} if folder.is_dir() else set()
        for name, data in wanted.items():
            target = folder / name
            if not target.exists() or target.read_bytes() != data:
                changes.append(f"{piece.folder}/{name}")
                if not check:
                    folder.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
        for name in sorted(present - wanted.keys()):
            changes.append(f"{piece.folder}/{name} (stale)")
            if not check:
                (folder / name).unlink()
    return changes
