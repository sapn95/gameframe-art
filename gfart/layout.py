"""What a Game Frame folder may contain, checked before anything reaches a card.

The rules come from the firmware (github.com/Jerware/GameFrameV2):

- Folder names are read as 8.3 names into a 9-byte buffer, so eight
  characters at most.
- A folder is skipped as a system folder when its first *or* second character
  is "0" (the check is meant for "00system" but tests each byte on its own).
- Frames are 0.bmp, 1.bmp, ... and playback stops at the first missing number.
- BMPs are uncompressed 24- or 32-bit, at least 16x16; larger images pan.
- config.ini has an [animation] and a [translate] section.
"""

from __future__ import annotations

import configparser
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import bmp

NAME = re.compile(r"^[a-z0-9_]{1,8}$")

# Folder names on the stock LEDSEQ cards (Kickstarter and V2). A repository
# folder with one of these names would overwrite the stock art when both are
# synced, so it is refused.
STOCK_FOLDERS = frozenset(
    (
        "bird",
        "bomb",
        "bridge",
        "bridggy",
        "bubbles",
        "bug",
        "buttrfly",
        "candles",
        "car",
        "catrun",
        "catsnake",
        "centiped",
        "city",
        "coffee",
        "dance",
        "dotsnake",
        "dragfly",
        "drop",
        "eiffel",
        "empire",
        "eye",
        "face",
        "face_1",
        "face_2",
        "face_3",
        "face_4",
        "face_5",
        "face_6",
        "face_7",
        "face_8",
        "face_9",
        "ferris",
        "fire",
        "firework",
        "fishtank",
        "flowers",
        "flyer",
        "girl",
        "globe",
        "hand",
        "heart",
        "hypno",
        "light",
        "loop_1",
        "loop_2",
        "loop_3",
        "loop_4",
        "loop_5",
        "moon",
        "mrdirt",
        "newton",
        "orbit",
        "owl",
        "planet",
        "plunger",
        "progress",
        "rain",
        "rgbcrash",
        "rgbjump",
        "runner",
        "salamand",
        "space",
        "spincube",
        "star",
        "sunmoon",
        "tunnel",
        "walker",
        "yinyang",
    )
)

# IniFileLite reads a line into a 50-byte buffer and gives up on the whole
# file when the newline is not within the first 49 bytes, comments included.
INI_LINE_MAX = 48

INI_KEYS = {
    "animation": {"hold": "int", "loop": "bool", "finish": "bool"},
    "translate": {"movex": "int", "movey": "int", "loop": "bool", "panoff": "bool", "nextfolder": "str"},
}

EXTRA_FILES = re.compile(r"^(config\.ini|[a-z0-9_-]+\.txt)$")


@dataclass
class Report:
    folder: str
    errors: list[str] = field(default_factory=list)
    frames: int = 0


def check_name(name: str) -> list[str]:
    errors = []
    if not NAME.fullmatch(name):
        errors.append("folder name must be 1-8 characters of a-z, 0-9 or _")
    elif "0" in name[:2]:
        errors.append("the firmware skips folders with 0 as first or second character")
    if name.lower() in STOCK_FOLDERS:
        errors.append("the name is taken by a stock LEDSEQ folder")
    return errors


def check_ini(text: str | bytes) -> list[str]:
    # The firmware's buffer holds bytes, so a line is measured in the bytes of
    # the file and not in characters: an umlaut is two of them. And the bytes
    # are split the way a file reader splits them, at "\n" and "\r" only.
    # str.splitlines() also breaks at a form feed and at U+2028, which made two
    # short lines out of one that the frame reads as a single long one.
    data = text.encode("utf-8") if isinstance(text, str) else text
    errors = [
        f"config.ini line {n} has {len(line)} bytes; the firmware reads at most {INI_LINE_MAX}"
        for n, line in enumerate(data.splitlines(), 1)
        if len(line) > INI_LINE_MAX
    ]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        # Reported like any other broken rule, for this folder alone. Left to
        # the caller it ended the whole run on the first such file.
        return [*errors, "config.ini is not UTF-8 text"]
    # The parser below ends a line at "\n" alone. Given a file whose lines end in
    # a bare "\r", it would take everything for one line and find no fault in it.
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # No interpolation: the firmware reads values literally, so a "%" is just a
    # character, and no inline comments: the firmware would read them as part
    # of the value.
    parser = configparser.ConfigParser(comment_prefixes=("#", ";"), inline_comment_prefixes=None, interpolation=None)
    try:
        parser.read_string(text)
    except configparser.Error as exc:
        return [*errors, f"config.ini does not parse: {exc}"]
    for section in parser.sections():
        known = INI_KEYS.get(section.lower())
        if known is None:
            errors.append(f"config.ini: unknown section [{section}]")
            continue
        if section != section.lower():
            errors.append(f"config.ini: write [{section}] in lower case, as [{section.lower()}]")
        for key, value in parser.items(section):
            kind = known.get(key.lower())
            if kind is None:
                errors.append(f"config.ini: unknown key {key!r} in [{section}]")
            elif kind == "int" and not re.fullmatch(r"-?\d+", value.strip()):
                errors.append(f"config.ini: {key} must be a whole number, not {value!r}")
            elif kind == "bool" and value.strip().lower() not in ("true", "false"):
                errors.append(f"config.ini: {key} must be true or false, not {value!r}")
    return errors


def check_folder(path: Path) -> Report:
    report = Report(path.name, check_name(path.name))
    names = sorted(p.name for p in path.iterdir())
    frames = sorted((n for n in names if n.endswith(".bmp")), key=lambda n: (len(n), n))
    expected = [f"{i}.bmp" for i in range(len(frames))]
    if not frames:
        report.errors.append("no frames: the first one must be 0.bmp")
    elif frames != expected:
        report.errors.append(f"frames must be numbered 0.bmp to {len(frames) - 1}.bmp without gaps")
    for name in names:
        if name.endswith(".bmp"):
            continue
        if not EXTRA_FILES.match(name):
            report.errors.append(f"unexpected file {name!r}")
    for name in frames:
        try:
            width, height, _rows = bmp.decode((path / name).read_bytes())
        except bmp.BmpError as exc:
            report.errors.append(f"{name}: {exc}")
            continue
        if width < 16 or height < 16:
            report.errors.append(f"{name}: {width}x{height} is smaller than 16x16")
    ini = path / "config.ini"
    if ini.exists():
        report.errors += check_ini(ini.read_bytes())
    report.frames = len(frames)
    return report


def animation(path: Path) -> dict[str, int | bool]:
    """The [animation] settings of a folder's config.ini, where it has them."""
    ini = path / "config.ini"
    if not ini.exists():
        return {}
    parser = configparser.ConfigParser(comment_prefixes=("#", ";"), inline_comment_prefixes=None, interpolation=None)
    try:
        parser.read_string(ini.read_text(encoding="utf-8"))
    except configparser.Error as exc:
        raise ValueError(f"{ini} does not parse: {exc}") from None
    if not parser.has_section("animation"):
        return {}
    section = parser["animation"]
    found: dict[str, int | bool] = {}
    if "hold" in section:
        found["hold"] = section.getint("hold")
    for key in ("loop", "finish"):
        if key in section:
            found[key] = section.getboolean(key)
    return found


def art_folders(art: Path) -> list[Path]:
    return sorted(p for p in art.iterdir() if p.is_dir() and not p.name.startswith("."))
