"""The drawing kit, the BMP codec, the generated pieces and the folder rules."""

from __future__ import annotations

import struct

import pytest

from gfart import bmp, build, layout
from gfart.canvas import PALETTE, SIZE, Frame, Sprite
from gfart.pieces import THEMES, all_pieces


def test_frame_from_art_needs_a_full_grid():
    with pytest.raises(ValueError, match="16 rows"):
        Frame.from_art("RR\nRR")


def test_sprite_rejects_unknown_characters():
    with pytest.raises(ValueError, match="unknown palette"):
        Sprite("R?")


def test_blit_clips_and_keeps_transparency():
    f = Frame(PALETTE["b"])
    f.blit(Sprite("R.\n.R"), 15, 15)
    assert f.get(15, 15) == PALETTE["R"]
    assert f.get(14, 14) == PALETTE["b"]


def test_sprite_mirror_and_recolour():
    s = Sprite("RC")
    assert s.mirrored().rows[0] == [PALETTE["C"], PALETTE["R"]]
    assert s.recoloured({"C": "Z"}).rows[0] == [PALETTE["R"], PALETTE["Z"]]
    assert (s.width, s.height) == (2, 1)


def test_frames_are_not_hashable_but_compare_by_pixels():
    a, b = Frame(), Frame()
    assert a == b
    b.set(0, 0, "W")
    assert a != b
    assert a != "frame"
    with pytest.raises(TypeError):
        hash(a)


def test_bmp_round_trip():
    f = Frame()
    f.set(0, 0, "R")
    f.set(15, 15, "B")
    data = bmp.encode(f)
    assert len(data) == 54 + 16 * 16 * 3
    assert bmp.to_frame(data) == f


def _bmp(width=16, height=16, depth=24, compression=0, planes=1, magic=b"BM", cut=0):
    step = depth // 8
    row = (width * step + 3) & ~3
    pixels = b"\0" * (row * abs(height) - cut)
    info = struct.pack("<IiiHHIIiiII", 40, width, height, planes, depth, compression, len(pixels), 0, 0, 0, 0)
    return struct.pack("<2sIHHI", magic, 54 + len(pixels), 0, 0, 54) + info + pixels


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b"BM", "too short"),
        (_bmp(magic=b"XX"), "not a BMP"),
        (_bmp(planes=2), "planes"),
        (_bmp(depth=8), "8-bit"),
        (_bmp(depth=32, compression=3), "compression"),
        (_bmp(cut=10), "cut short"),
    ],
)
def test_bmp_decode_refuses_what_the_firmware_refuses(data, message):
    with pytest.raises(bmp.BmpError, match=message):
        bmp.decode(data)


def test_bmp_decode_accepts_32_bit_and_top_down():
    width, height, rows = bmp.decode(_bmp(depth=32, height=-16))
    assert (width, height, len(rows)) == (16, 16, 16)


def test_to_frame_wants_16x16():
    with pytest.raises(bmp.BmpError, match="16x16"):
        bmp.to_frame(_bmp(width=32))


def test_every_piece_is_valid():
    pieces = all_pieces()
    assert len({p.folder for p in pieces}) == len(pieces)
    for piece in pieces:
        assert layout.check_name(piece.folder) == [], piece.folder
        assert piece.frames, piece.folder
        assert all(len(f.px) == SIZE and all(len(r) == SIZE for r in f.px) for f in piece.frames)
        ini = piece.config_ini()
        assert (ini is None) == (len(piece.frames) == 1)
        if ini:
            assert layout.check_ini(ini) == []
        assert piece.theme in THEMES


def test_the_committed_art_matches_the_generator(tmp_path):
    from gfart.cli import REPO

    assert build.build(REPO / "art", check=True) == []


def test_build_writes_and_prunes(tmp_path):
    first = build.build(tmp_path)
    assert first
    (tmp_path / "train" / "999.bmp").write_bytes(b"x")
    (tmp_path / "mine").mkdir()
    assert build.build(tmp_path, check=True) == ["train/999.bmp (stale)"]
    assert build.build(tmp_path) == ["train/999.bmp (stale)"]
    assert build.build(tmp_path) == []
    assert (tmp_path / "mine").is_dir()  # hand-made folders are not touched


@pytest.mark.parametrize(
    ("name", "ok"),
    [
        ("train", True),
        ("a_b9", True),
        ("toolongname", False),
        ("Zug", False),
        ("a0", False),
        ("0a", False),
        ("heart", False),
        ("", False),
    ],
)
def test_folder_names(name, ok):
    assert (layout.check_name(name) == []) is ok


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("[animation]\nhold = fast\n", "whole number"),
        ("[animation]\nloop = yes\n", "true or false"),
        ("[animation]\nspeed = 1\n", "unknown key"),
        ("[sound]\n", "unknown section"),
        ("hold = 1\n", "does not parse"),
    ],
)
def test_ini_errors(text, message):
    errors = layout.check_ini(text)
    assert errors
    assert message in errors[0]


def test_ini_accepts_the_stock_keys():
    text = "# comment\n[animation]\nhold = 50\nloop = true\nfinish = false\n[translate]\nmoveX = -1\n"
    text += "moveY = 0\nloop = true\npanoff = true\nnextFolder = train\n"
    assert layout.check_ini(text) == []


def test_check_folder_reports_each_problem(tmp_path):
    folder = tmp_path / "bad"
    folder.mkdir()
    (folder / "0.bmp").write_bytes(_bmp(width=8))
    (folder / "2.bmp").write_bytes(b"junk")
    (folder / "notes.md").write_text("x")
    (folder / "config.ini").write_text("[animation]\nhold = x\n")
    errors = layout.check_folder(folder).errors
    assert any("without gaps" in e for e in errors)
    assert any("smaller than 16x16" in e for e in errors)
    assert any("2.bmp" in e for e in errors)
    assert any("notes.md" in e for e in errors)
    assert any("whole number" in e for e in errors)


def test_check_folder_wants_frames(tmp_path):
    (tmp_path / "empty").mkdir()
    assert "no frames" in layout.check_folder(tmp_path / "empty").errors[0]


def test_bmp_refuses_implausible_sizes():
    with pytest.raises(bmp.BmpError, match="implausible"):
        bmp.decode(_bmp(width=0))


def test_top_left_crops_larger_images():
    assert bmp.top_left(_bmp(width=32, height=48)) == Frame()
    with pytest.raises(bmp.BmpError, match="smaller"):
        bmp.top_left(_bmp(width=8))


def test_ini_values_are_literal():
    assert layout.check_ini("[translate]\nnextFolder = 100%\n") == []


def test_folder_name_must_match_completely():
    assert layout.check_name("abcdefgh\n")


def test_bmp_offset_must_follow_the_headers():
    data = bytearray(_bmp())
    data[10:14] = (0).to_bytes(4, "little")
    with pytest.raises(bmp.BmpError, match="overlaps"):
        bmp.decode(bytes(data))


def test_ini_lines_must_fit_the_firmware_buffer():
    errors = layout.check_ini("# " + "x" * 47 + "\n[animation]\nhold = 70\n")
    assert "at most 48" in errors[0]
    assert layout.check_ini("# " + "x" * 46 + "\n[animation]\nhold = 70\n") == []
    for piece in all_pieces():
        ini = piece.config_ini()
        assert ini is None or all(len(line) <= layout.INI_LINE_MAX for line in ini.splitlines())


def test_ini_lines_are_measured_in_bytes():
    # 48 characters and 53 bytes: the frame's buffer counts the bytes.
    line = "# " + "ü" * 5 + "x" * 41
    assert len(line) == layout.INI_LINE_MAX
    errors = layout.check_ini(line + "\n[animation]\nhold = 70\n")
    assert "line 1 has 53 bytes" in errors[0]
    # An umlaut is no fault by itself: 46 characters that are 48 bytes fit.
    assert layout.check_ini("# " + "üü" + "x" * 42 + "\n[animation]\nhold = 70\n") == []


@pytest.mark.parametrize("inside", ["\x0c", "\x1c", "\u2028"])
def test_ini_lines_end_only_where_a_file_reader_ends_them(inside):
    # str.splitlines() breaks at each of these; a reader of the file does not,
    # so this is one line of more than 60 bytes and not two short ones.
    errors = layout.check_ini("# " + "x" * 30 + inside + "x" * 30 + "\n[animation]\nhold = 70\n")
    assert "at most 48" in errors[0]


@pytest.mark.parametrize("end", ["\n", "\r\n", "\r"])
def test_check_folder_reads_config_ini_with_any_line_end(tmp_path, end):
    folder = tmp_path / "handmade"
    folder.mkdir()
    (folder / "0.bmp").write_bytes(_bmp())
    lines = ["# made by hand", "[animation]", "hold = fast", "speed = 9", ""]
    (folder / "config.ini").write_bytes(end.join(lines).encode("utf-8"))
    # The same two faults whichever way the lines end, and no stray "\r" in them.
    assert layout.check_folder(folder).errors == [
        "config.ini: hold must be a whole number, not 'fast'",
        "config.ini: unknown key 'speed' in [animation]",
    ]


def test_check_folder_measures_config_ini_as_it_is_stored(tmp_path):
    folder = tmp_path / "umlaut"
    folder.mkdir()
    (folder / "0.bmp").write_bytes(_bmp())
    text = "# " + "ü" * 5 + "x" * 41 + "\n[animation]\nhold = 70\n"
    (folder / "config.ini").write_bytes(text.encode("utf-8"))
    assert layout.check_folder(folder).errors == [
        "config.ini line 1 has 53 bytes; the firmware reads at most 48",
    ]
    # Another encoding is one more broken rule of this folder, not the end of
    # the run for every folder after it.
    (folder / "config.ini").write_bytes("# Zürich\n[animation]\nhold = 70\n".encode("latin-1"))
    assert layout.check_folder(folder).errors == ["config.ini is not UTF-8 text"]
