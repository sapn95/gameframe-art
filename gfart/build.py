"""Write the generated pieces into art/, or check that art/ matches them.

Only the folders of generated pieces are touched. Every other folder in art/
was added by hand and is left alone.
"""

from __future__ import annotations

from pathlib import Path

from . import bmp
from .pieces import Piece, all_pieces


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
    for piece in pieces:  # all of them before anything is written
        if piece.folder in seen:
            raise ValueError(f"two pieces share the folder name {piece.folder!r}; rename one")
        seen.add(piece.folder)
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
