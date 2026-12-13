"""Animated GIF previews and a contact sheet, drawn to look like the LED panel.

This is the only part that needs Pillow; building and syncing the card do not.
"""

from __future__ import annotations

from pathlib import Path

from .canvas import SIZE, Frame

CELL = 12  # screen pixels per LED
GAP = 2


def render(frame: Frame, cell: int = CELL):  # -> PIL.Image.Image
    from PIL import Image, ImageDraw

    side = SIZE * cell
    image = Image.new("RGB", (side, side), (12, 12, 12))
    draw = ImageDraw.Draw(image)
    for y, row in enumerate(frame.px):
        for x, colour in enumerate(row):
            box = (
                x * cell + GAP // 2,
                y * cell + GAP // 2,
                (x + 1) * cell - GAP // 2 - 1,
                (y + 1) * cell - GAP // 2 - 1,
            )
            draw.rounded_rectangle(box, radius=cell // 4, fill=colour if colour != (0, 0, 0) else (24, 24, 24))
    return image


def gif(frames: list[Frame], hold: int | None, path: Path) -> None:
    images = [render(f) for f in frames]
    duration = hold or 1000
    images[0].save(path, save_all=True, append_images=images[1:], duration=duration, loop=0, optimize=False)
