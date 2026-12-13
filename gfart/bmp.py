"""Read and write the BMP files Game Frame plays.

The firmware accepts uncompressed 24- or 32-bit BMPs. This writes 24-bit,
bottom-up, with a plain BITMAPINFOHEADER, which is what every image editor
produces and what the stock art on the LEDSEQ card uses.
"""

from __future__ import annotations

import struct

from .canvas import RGB, SIZE, Frame

FILE_HEADER = struct.Struct("<2sIHHI")
INFO_HEADER = struct.Struct("<IiiHHIIiiII")


def encode(frame: Frame) -> bytes:
    """A 16x16 frame as a 24-bit BMP."""
    row_size = (SIZE * 3 + 3) & ~3
    pixels = bytearray()
    for y in range(SIZE - 1, -1, -1):  # BMP rows run bottom to top
        row = bytearray()
        for r, g, b in frame.px[y]:
            row += bytes((b, g, r))
        row += b"\0" * (row_size - len(row))
        pixels += row
    offset = FILE_HEADER.size + INFO_HEADER.size
    header = FILE_HEADER.pack(b"BM", offset + len(pixels), 0, 0, offset)
    info = INFO_HEADER.pack(INFO_HEADER.size, SIZE, SIZE, 1, 24, 0, len(pixels), 2835, 2835, 0, 0)
    return header + info + bytes(pixels)


class BmpError(ValueError):
    """A file Game Frame would refuse or show wrongly."""


def decode(data: bytes) -> tuple[int, int, list[list[RGB]]]:
    """Width, height and pixel rows (top first) of an uncompressed 24/32-bit BMP."""
    if len(data) < FILE_HEADER.size + INFO_HEADER.size:
        raise BmpError("file too short for a BMP header")
    magic, _size, _r1, _r2, offset = FILE_HEADER.unpack_from(data, 0)
    if magic != b"BM":
        raise BmpError("not a BMP file")
    hsize, width, height, planes, depth, compression = struct.unpack_from("<IiiHHI", data, FILE_HEADER.size)
    if hsize < INFO_HEADER.size or offset < FILE_HEADER.size + hsize:
        raise BmpError("pixel data overlaps the headers")
    if planes != 1:
        raise BmpError(f"{planes} colour planes, expected 1")
    if depth not in (24, 32):
        raise BmpError(f"{depth}-bit colour; Game Frame plays 24- or 32-bit only")
    # 0 = BI_RGB; 3 = BI_BITFIELDS, which 32-bit exports often use but the
    # firmware rejects because it checks for 0.
    if compression != 0:
        raise BmpError(f"compression type {compression}; Game Frame needs uncompressed")
    if not 0 < width <= 4096 or not 0 < abs(height) <= 4096:
        raise BmpError(f"implausible size {width}x{height}")
    bottom_up = height > 0
    height = abs(height)
    step = depth // 8
    row_size = (width * step + 3) & ~3
    if offset + row_size * height > len(data):
        raise BmpError("pixel data is cut short")
    rows: list[list[RGB]] = []
    for y in range(height):
        start = offset + y * row_size
        row = []
        for x in range(width):
            b, g, r = data[start + x * step : start + x * step + 3]
            row.append((r, g, b))
        rows.append(row)
    if bottom_up:
        rows.reverse()
    return width, height, rows


def to_frame(data: bytes) -> Frame:
    width, height, rows = decode(data)
    if (width, height) != (SIZE, SIZE):
        raise BmpError(f"{width}x{height}; every frame must be {SIZE}x{SIZE}")
    frame = Frame()
    frame.px = [list(row) for row in rows]
    return frame


def top_left(data: bytes) -> Frame:
    """The 16x16 the panel shows first, for images larger than the panel."""
    width, height, rows = decode(data)
    if width < SIZE or height < SIZE:
        raise BmpError(f"{width}x{height} is smaller than {SIZE}x{SIZE}")
    frame = Frame()
    frame.px = [list(row[:SIZE]) for row in rows[:SIZE]]
    return frame
