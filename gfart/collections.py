"""Collections: named sets of pieces that go on a card together.

Every theme is a collection (railway, alps, ...). collections.ini at the top of
the repository adds sets that mix themes, such as winter. `gfart sync --only`
and the simulator take either kind, and single folder names too.
"""

from __future__ import annotations

import configparser
import re
from dataclasses import dataclass
from pathlib import Path

from .layout import art_folders
from .pieces import THEMES, all_pieces

COLLECTIONS = Path(__file__).resolve().parents[1] / "collections.ini"
NAME = re.compile(r"^[a-z0-9_]+$")


@dataclass
class Collection:
    name: str
    title: str
    pieces: list[str]
    theme: bool  # one of the themes, rather than a set from collections.ini


def themes(art: Path) -> dict[str, list[str]]:
    """Each theme's folders in art/; folders no piece generates are "more"."""
    generated = {piece.folder: piece.theme for piece in all_pieces()}
    order = {piece.folder: i for i, piece in enumerate(all_pieces())}
    found: dict[str, list[str]] = {theme: [] for theme in THEMES}
    for folder in sorted(art_folders(art), key=lambda p: (order.get(p.name, len(order)), p.name)):
        found[generated.get(folder.name, "more")].append(folder.name)
    return {theme: folders for theme, folders in found.items() if folders}


def _read(path: Path) -> configparser.ConfigParser:
    parser = configparser.ConfigParser(interpolation=None)
    if path.exists():
        try:
            parser.read_string(path.read_text(encoding="utf-8"))
        except configparser.Error as exc:
            raise ValueError(f"{path.name} does not parse: {exc}") from None
    return parser


def members(text: str) -> list[str]:
    """The folder names of a pieces = line, split at commas and spaces."""
    return [p for p in re.split(r"[\s,]+", text.strip()) if p]


def load(art: Path, path: Path = COLLECTIONS) -> dict[str, Collection]:
    """The themes, then the sets of collections.ini, by name."""
    found = {theme: Collection(theme, THEMES[theme], folders, theme=True) for theme, folders in themes(art).items()}
    parser = _read(path)  # one read: the file may change while we look
    for section in parser.sections():
        entry = parser[section]
        found.setdefault(
            section, Collection(section, entry.get("title", section), members(entry.get("pieces", "")), False)
        )
    return found


def check(art: Path, path: Path = COLLECTIONS) -> list[str]:
    """What is wrong with collections.ini, one line per problem."""
    try:
        parser = _read(path)
    except ValueError as exc:
        return [str(exc)]
    folders = {p.name for p in art_folders(art)}
    errors = [f"art/{name}: the folder has a theme's name; rename it" for name in sorted(folders & set(THEMES))]
    for section in parser.sections():
        if not NAME.match(section):
            errors.append(f"collections.ini: [{section}] must be a-z, 0-9 or _")
        if section in THEMES:
            errors.append(f"collections.ini: [{section}] is already a theme")
        if section in folders:
            # --only pint must keep meaning the folder on cards that chose it.
            errors.append(f"collections.ini: [{section}] is also a folder in art/; give the set another name")
        pieces = members(parser[section].get("pieces", ""))
        if not pieces:
            errors.append(f"collections.ini: [{section}] lists no pieces")
        errors += [
            f"collections.ini: [{section}] names {p!r}, which art/ does not have" for p in pieces if p not in folders
        ]
    return errors


def resolve(names: list[str], art: Path, path: Path = COLLECTIONS, *, strict: bool = True) -> set[str]:
    """The folders a selection covers: collections and single folder names.

    strict=False skips names that no longer exist, for a selection the card
    remembers: a piece deleted from the repository must still leave the card.
    """
    known = load(art, path)
    folders = {p.name for p in art_folders(art)}
    selected: set[str] = set()
    for name in names:
        if name in known and name in folders:
            kind = "theme" if known[name].theme else "set in collections.ini"
            raise ValueError(f"{name!r} is both a folder and a {kind}; rename one")
        if name in known:
            if strict and not known[name].pieces:
                raise ValueError(f"collection {name!r} lists no pieces; gfart check shows what is wrong")
            missing = [p for p in known[name].pieces if p not in folders]
            if strict and missing:
                # An empty or short selection would remove folders from the card.
                raise ValueError(f"collection {name!r} names {', '.join(missing)}, which art/ does not have")
            selected.update(known[name].pieces)
        elif name in folders:
            selected.add(name)
        elif strict:
            raise ValueError(f"{name!r} is neither a collection nor a folder in art/; `gfart list` shows them")
    return selected & folders
