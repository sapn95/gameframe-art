"""Turn a PNG or an animated GIF into a Game Frame folder (needs Pillow).

Draw in any pixel editor at 16x16, or at an exact multiple such as 160x160,
export PNG or GIF, and import it. Transparent pixels become black, which the
panel shows as off.
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from . import bmp
from .canvas import SIZE, Frame


class ImageError(ValueError):
    pass


def load(path: Path) -> tuple[list[Frame], int | None]:
    """The frames of an image and the hold time of its first frame (GIF only)."""
    from PIL import Image, ImageSequence

    frames = []
    hold = None
    with Image.open(path) as image:
        width, height = image.size
        if width != height or width % SIZE:
            raise ImageError(f"{width}x{height}: draw at 16x16 or an exact multiple of it")
        scale = width // SIZE
        for i, raw in enumerate(ImageSequence.Iterator(image)):
            if i == 0 and getattr(image, "is_animated", False):
                hold = int(raw.info.get("duration") or 100)
            rgba = raw.convert("RGBA")
            if scale > 1:
                # Sample the middle of each block: exact for scaled-up pixel art.
                rgba = rgba.resize((SIZE, SIZE), Image.Resampling.NEAREST, reducing_gap=None)
            frame = Frame()
            for y in range(SIZE):
                for x in range(SIZE):
                    r, g, b, a = rgba.getpixel((x, y))
                    frame.px[y][x] = (r, g, b) if a >= 128 else (0, 0, 0)
            frames.append(frame)
    return frames, hold


def write_folder(frames: list[Frame], hold: int | None, folder: Path, *, overwrite: bool = False) -> None:
    if folder.exists() and any(folder.iterdir()) and not overwrite:
        raise ImageError(f"{folder} already has files; pass --overwrite to replace them")
    folder.mkdir(parents=True, exist_ok=True)
    # Write the new frames next to the folder first; the old ones are only
    # removed once every new file exists. Other files (credits.txt) stay.
    staging = Path(tempfile.mkdtemp(prefix=f".{folder.name}-", dir=folder.parent))
    try:
        for i, frame in enumerate(frames):
            (staging / f"{i}.bmp").write_bytes(bmp.encode(frame))
        if len(frames) > 1:
            (staging / "config.ini").write_text(f"[animation]\nhold = {100 if hold is None else hold}\nloop = true\n")
        backup = staging / ".old"
        backup.mkdir()
        old = [*folder.glob("*.bmp"), *folder.glob("config.ini")]
        for path in old:
            path.replace(backup / path.name)
        moved: list[Path] = []
        try:
            for new in staging.iterdir():
                if new.is_file():
                    new.replace(folder / new.name)
                    moved.append(folder / new.name)
        except OSError:
            # Take out what already arrived, then put the old frames back.
            for path in moved:
                path.unlink(missing_ok=True)
            for path in backup.iterdir():
                path.replace(folder / path.name)
            raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)
