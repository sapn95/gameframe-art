"""The piece text format, text pieces, the AI prompt and the simulator page."""

from __future__ import annotations

import json
import re
import shutil

import pytest

from gfart import build, cli, layout, site, textart
from gfart.canvas import NAMES, PALETTE, Frame
from gfart.pieces import THEMES, all_pieces, text_pieces

ROW = "." * 16


def frame_text(*rows: str) -> str:
    return "\n".join([*rows, *[ROW] * (16 - len(rows))])


def test_parse_reads_settings_colours_and_frames():
    text = "\n".join(
        [
            "title: Test",
            "theme: alps",
            "hold: 150",
            "loop: no",
            "finish: yes",
            "colors: 1=#112233, 2 = #ABCDEF",
            "",
            frame_text("R" * 16),
            "",
            frame_text(ROW, "12" * 8),
        ]
    )
    piece = textart.parse(text)
    assert (piece.title, piece.theme, piece.hold, piece.loop, piece.finish) == ("Test", "alps", 150, False, True)
    assert piece.colours == {"1": (0x11, 0x22, 0x33), "2": (0xAB, 0xCD, 0xEF)}
    assert piece.frames[0].get(15, 0) == PALETTE["R"]
    assert piece.frames[1].get(1, 1) == (0xAB, 0xCD, 0xEF)
    assert piece.frames[1].get(0, 0) == (0, 0, 0)


def test_parse_forgives_what_chat_answers_add():
    text = "\n".join(
        [
            "Here is your animation:",
            "```",
            "Title: Star",
            "Speed: 90",
            "Frame 1:",
            frame_text(" ".join("Y" * 16)),
            "# the second frame",
            "frame 2",
            frame_text(ROW, "Y" * 16),
            "```",
            "Enjoy!  It loops forever.",
        ]
    )
    piece = textart.parse(text)
    assert piece.title == "Star"
    assert piece.hold == 90
    assert len(piece.frames) == 2
    assert piece.frames[0].get(3, 0) == PALETTE["Y"]


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("hold: soon\n" + frame_text(), "line 1: hold must be a number"),
        ("hold: 99999\n" + frame_text(), "up to 60000"),
        ("loop: maybe\n" + frame_text(), "line 1: loop must be true or false"),
        ("mood: happy\n" + frame_text(), "line 1: unknown setting 'mood'"),
        ("colors: none\n" + frame_text(), "colors needs entries"),
        ("colors: .=#000000\n" + frame_text(), "cannot name a colour"),
        (frame_text("RRR"), "line 1: 3 pixels; a row needs 16"),
        (frame_text("X" * 16), "line 1: 'X' is neither in the palette"),
        (ROW + "\n" + ROW, "line 1: this frame has 2 rows"),
        ("title: nothing", "no frames"),
    ],
)
def test_parse_errors_name_the_line(text, message):
    with pytest.raises(textart.TextArtError, match=re.escape(message)):
        textart.parse(text)


def test_parse_limits_the_frame_count(monkeypatch):
    monkeypatch.setattr(textart, "MAX_FRAMES", 1)
    with pytest.raises(textart.TextArtError, match="more than 1 frames; 1 at most"):
        textart.parse(frame_text() + "\n\n" + frame_text())


def test_dump_round_trips_every_piece_that_fits():
    fitted = 0
    for piece in all_pieces():
        source = textart.TextPiece(
            piece.frames, title=piece.title, hold=piece.hold, loop=piece.loop, finish=piece.finish
        )
        try:
            text = textart.dump(source)
        except ValueError as exc:
            assert "colours outside the palette" in str(exc)
            continue
        back = textart.parse(text)
        assert back.frames == piece.frames, piece.folder
        assert (back.title, back.finish) == (piece.title, piece.finish)
        fitted += 1
    assert fitted > len(all_pieces()) / 2


def test_dump_names_extra_colours_and_writes_still_images_plainly():
    f = Frame()
    f.set(0, 0, (1, 2, 3))
    text = textart.dump(textart.TextPiece([f], name="x", theme="more"))
    assert text.startswith("name: x\ntheme: more\ncolors: 1=#010203\n\n1...")
    assert "hold" not in text


def test_dump_runs_out_of_spare_characters():
    f = Frame()
    for i in range(len(textart.FREE) + 1):
        f.set(i % 16, i // 16, (i + 1, 0, 1))
    with pytest.raises(ValueError, match="outside the palette"):
        textart.dump(textart.TextPiece([f]))


def test_text_pieces_load_and_check(tmp_path):
    (tmp_path / "glow.txt").write_text(
        "title: Glow\ntheme: nowhere\nhold: 50\n\n" + frame_text("R" * 16) + "\n\n" + frame_text()
    )
    (tmp_path / "dot.txt").write_text(frame_text("Y" + "." * 15))
    pieces = {p.folder: p for p in text_pieces(tmp_path)}
    assert pieces["glow"].theme == "more"
    assert (pieces["glow"].hold, pieces["glow"].title) == (50, "Glow")
    assert (pieces["dot"].hold, pieces["dot"].title, pieces["dot"].config_ini()) == (None, "dot", None)
    assert text_pieces(tmp_path / "missing") == []

    (tmp_path / "bad.txt").write_text("name: other\n" + frame_text())
    with pytest.raises(ValueError, match=re.escape("bad.txt: name says 'other'")):
        text_pieces(tmp_path)
    (tmp_path / "bad.txt").write_text(frame_text("RR"))
    with pytest.raises(ValueError, match=re.escape("bad.txt: line 1")):
        text_pieces(tmp_path)


def test_build_includes_text_pieces(tmp_path, monkeypatch):
    source = tmp_path / "pieces"
    source.mkdir()
    (source / "dot.txt").write_text(frame_text("Y" + "." * 15))
    monkeypatch.setattr("gfart.pieces.TEXT_PIECES", source)
    monkeypatch.setattr("gfart.build.all_pieces", lambda: all_pieces(source))
    art = tmp_path / "art"
    build.build(art)
    assert (art / "dot" / "0.bmp").exists()


def test_every_theme_has_a_heading_and_every_piece_a_theme():
    assert {p.theme for p in all_pieces()} <= set(THEMES)


def test_prompt_lists_the_palette_exactly():
    prompt = site.prompt_text()
    listed = re.findall(r"^(\S) #([0-9a-f]{6}) (.+)$", prompt, re.MULTILINE)
    assert listed == [(c, f"{r:02x}{g:02x}{b:02x}", NAMES[c]) for c, (r, g, b) in PALETTE.items()], (
        "docs/ai-prompt.md is out of step with the palette; paste textart.palette_lines()"
    )
    assert set(NAMES) == set(PALETTE)
    assert "Idea:" not in prompt
    heart = re.search(r"An example frame, a red heart:\n\n(.*?)\n\n", prompt, re.DOTALL)
    assert heart and len(textart.parse(heart.group(1)).frames) == 1


def test_prompt_needs_its_block(tmp_path):
    (tmp_path / "p.md").write_text("no block")
    with pytest.raises(ValueError, match="no ```text block"):
        site.prompt_text(tmp_path / "p.md")


def test_site_carries_every_folder(tmp_path):
    art = tmp_path / "art"
    build.build(art)
    (art / "mine").mkdir()
    (art / "mine" / "0.bmp").write_bytes((art / "train" / "0.bmp").read_bytes())
    (art / "empty").mkdir()
    html = site.page(art)
    assert "/*" + "DATA*/" not in html
    raw = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.DOTALL).group(1)
    data = json.loads(raw)
    names = [p["name"] for p in data["pieces"]]
    assert names[0] == "train" and "mine" in names and "empty" not in names
    mine = next(p for p in data["pieces"] if p["name"] == "mine")
    assert (mine["theme"], mine["title"], mine["hold"]) == ("more", "mine", None)
    train = next(p for p in data["pieces"] if p["name"] == "train")
    assert (train["hold"], train["finish"], len(train["frames"]), train["width"]) == (70, True, 64, 1)
    assert "heart" in data["stock"] and data["themes"] == THEMES


def test_site_keeps_script_tags_out_of_the_data(tmp_path, monkeypatch):
    art = tmp_path / "art"
    art.mkdir()
    monkeypatch.setattr(site, "prompt_text", lambda: "</script><script>alert(1)</script>")
    html = site.page(art)
    assert html.count("</script>") == 3  # the three real ones


def test_site_loads_nothing_from_elsewhere(tmp_path):
    art = tmp_path / "art"
    art.mkdir()
    html = site.page(art)
    assert not re.search(r"""(src|href)=["']?(https?:)?//""", html.replace('href="https://github.com', ""))
    assert "default-src 'none'" in html


def test_site_encodes_many_colours_with_two_characters():
    f = Frame()
    for i in range(70):
        f.set(i % 16, i // 16, (i + 1, 0, 0))
    encoded = site.encode([f])
    assert encoded["width"] == 2 and len(encoded["frames"][0]) == 512


def test_site_template_markers(tmp_path, monkeypatch):
    web = tmp_path / "web"
    web.mkdir()
    for name in ("style.css", "piece-format.js", "app.js"):
        (web / name).write_text("")
    (web / "index.html").write_text("/*STYLE*/ only")
    monkeypatch.setattr(site, "WEB", web)
    art = tmp_path / "art"
    art.mkdir()
    with pytest.raises(ValueError, match="exactly one"):
        site.page(art)


def test_cli_site_and_animation_settings(tmp_path, capsys):
    art = tmp_path / "art"
    build.build(art)
    assert cli.main(["--art", str(art), "site", "--out", str(tmp_path / "out")]) == 0
    assert (tmp_path / "out" / "index.html").stat().st_size > 10000
    assert "open it in a browser" in capsys.readouterr().out
    assert layout.animation(art / "train") == {"hold": 70, "loop": True, "finish": True}
    assert layout.animation(art / "tree" / "nothing") == {}
    (art / "train" / "config.ini").write_text("[translate]\nmovex = 1\n")
    assert layout.animation(art / "train") == {}


def test_collections_themes_sets_and_checks(tmp_path, capsys):
    from gfart import collections

    art = tmp_path / "art"
    build.build(art)
    (art / "mine").mkdir()
    found = collections.load(art)
    assert found["railway"].theme and found["railway"].pieces[0] == "train"
    assert "mine" in found["more"].pieces
    assert not found["winter"].theme and "fondue" in found["winter"].pieces
    assert collections.check(art) == []
    assert collections.resolve(["apero", "train"], art) >= {"wineglas", "fondue", "train"}

    bad = tmp_path / "c.ini"
    bad.write_text("[railway]\npieces = train\n[Bad-Name]\npieces = nothing\n[empty]\ntitle = Empty\n")
    errors = collections.check(art, bad)
    assert "collections.ini: [railway] is already a theme" in errors
    assert "collections.ini: [Bad-Name] must be a-z, 0-9 or _" in errors
    assert "collections.ini: [Bad-Name] names 'nothing', which art/ does not have" in errors
    assert "collections.ini: [empty] lists no pieces" in errors
    assert collections.load(art, bad)["railway"].theme  # a theme wins over a set of the same name
    bad.write_text("pieces = no section\n")
    assert collections.check(art, bad)[0].startswith("c.ini does not parse")
    assert collections.load(art, tmp_path / "missing.ini").keys() == collections.themes(art).keys()

    assert cli.main(["--art", str(art), "list"]) == 0
    out = capsys.readouterr().out
    assert "winter     set   Winter" in out and "railway    theme Railway" in out


def test_check_reports_collection_problems(tmp_path, monkeypatch, capsys):
    from gfart import collections

    art = tmp_path / "art"
    build.build(art)
    bad = tmp_path / "c.ini"
    bad.write_text("[x]\npieces = nothing\n")
    monkeypatch.setattr(collections, "COLLECTIONS", bad)
    monkeypatch.setattr(collections.check, "__defaults__", (bad,))
    assert cli.main(["--art", str(art), "check"]) == 1
    assert "FAIL collections.ini: [x] names 'nothing'" in capsys.readouterr().out


def test_site_lists_the_collections(tmp_path):
    art = tmp_path / "art"
    build.build(art)
    data = site.data(art)
    names = [c["name"] for c in data["collections"]]
    assert names[:2] == ["railway", "alps"] and "winter" in names


def test_a_full_row_that_reads_like_a_label_stays_a_row():
    piece = textart.parse("colors: f=#ff0000 1=#00ff00\n" + frame_text("f" + "1" * 15))
    assert piece.frames[0].get(0, 0) == (255, 0, 0)


def test_build_refuses_duplicates_before_writing(tmp_path, monkeypatch):
    twin = all_pieces()[0]
    monkeypatch.setattr("gfart.build.all_pieces", lambda: [twin, twin])
    with pytest.raises(ValueError, match="two pieces share the folder name"):
        build.build(tmp_path / "art")
    assert not (tmp_path / "art").exists()


def test_site_needs_the_prompt_file(tmp_path):
    with pytest.raises(ValueError, match="run gfart site from a checkout"):
        site.prompt_text(tmp_path / "missing.md")


def test_site_encodes_any_number_of_colours():
    frames = []
    for n in range(17):
        f = Frame()
        for i in range(256):
            f.px[i // 16][i % 16] = (n, i, 1)
        frames.append(f)
    encoded = site.encode(frames)
    assert encoded["width"] == 3 and len(encoded["frames"][0]) == 768
    assert encoded["frames"][0][:3] == "AAA" and encoded["frames"][16][-3:] == "BD/"  # 4351 = 1, 3, 63


def test_site_keeps_the_files_of_images_that_pan(tmp_path):
    import base64
    import struct

    art = tmp_path / "art"
    (art / "wide").mkdir(parents=True)
    row = bytes(32 * 3)
    data = struct.pack("<2sIHHI", b"BM", 54 + 16 * len(row), 0, 0, 54)
    data += struct.pack("<IiiHHIIiiII", 40, 32, 16, 1, 24, 0, 16 * len(row), 2835, 2835, 0, 0) + row * 16
    (art / "wide" / "0.bmp").write_bytes(data)
    (art / "wide" / "config.ini").write_text("[translate]\nmoveX = 1\n")
    wide = next(p for p in site.data(art)["pieces"] if p["name"] == "wide")
    assert base64.b64decode(wide["raw"]["0.bmp"]) == data
    assert set(wide["raw"]) == {"0.bmp", "config.ini"}
    build.build(art)
    train = next(p for p in site.data(art)["pieces"] if p["name"] == "train")
    assert "raw" not in train


def test_text_piece_file_names_follow_the_folder_rules(tmp_path):
    (tmp_path / "longpiece.txt").write_text(frame_text())
    with pytest.raises(ValueError, match=r"longpiece\.txt: the file name is the folder name"):
        text_pieces(tmp_path)


def test_settings_of_a_still_image_survive_dump():
    still = textart.TextPiece([Frame()], hold=2000, loop=False, finish=True)
    back = textart.parse(textart.dump(still))
    assert (back.hold, back.loop, back.finish) == (2000, False, True)
    plain = textart.dump(textart.TextPiece([Frame()]))
    assert "hold" not in plain and "loop" not in plain


def test_prose_around_a_fenced_answer_is_ignored():
    text = "Sure! Here it is:\n```\ntitle: X\n" + frame_text() + "\n```\nEnjoy!\nThanks"
    assert len(textart.parse(text).frames) == 1


def test_dump_keeps_to_the_frame_limit(monkeypatch):
    monkeypatch.setattr(textart, "MAX_FRAMES", 1)
    with pytest.raises(ValueError, match="takes 1 at most"):
        textart.dump(textart.TextPiece([Frame(), Frame()]))


def test_a_backtick_cannot_name_a_colour():
    with pytest.raises(textart.TextArtError, match="cannot name a colour"):
        textart.parse("colors: `=#ff0000\n" + frame_text())


def test_site_keeps_credits_and_the_settings_of_a_still(tmp_path):
    art = tmp_path / "art"
    build.build(art)
    for name in ("train", "cafe"):
        (art / name / "credits.txt").write_text("Drawn by someone\n")
    still = art / "stern"
    still.mkdir()
    shutil.copy(art / "train" / "0.bmp", still / "0.bmp")
    (still / "config.ini").write_text("[animation]\nhold = 2000\n")
    pieces = {p["name"]: p for p in site.data(art)["pieces"]}
    assert "credits.txt" in pieces["train"]["raw"] and len(pieces["train"]["raw"]) == 66
    assert set(pieces["stern"]["raw"]) == {"0.bmp", "config.ini"}
    assert "raw" not in pieces["cow"]


def test_site_keeps_the_files_of_animations_that_pan(tmp_path):
    art = tmp_path / "art"
    build.build(art)
    (art / "train" / "config.ini").write_text("[animation]\nhold = 70\n[translate]\nmoveX = 1\n")
    (art / "cafe" / "config.ini").write_text("[animation]\nhold = 260\nloop = true\n")
    pieces = {p["name"]: p for p in site.data(art)["pieces"]}
    assert "config.ini" in pieces["train"]["raw"]
    assert "raw" not in pieces["cafe"]


def test_parser_review_cases():
    with pytest.raises(textart.TextArtError, match="colors needs entries like 1=#ff8800, and nothing else"):
        textart.parse("colors: 1=#112233 2=#abcdeg\n" + frame_text())
    assert textart.parse("colors: 1 = #112233, 2=#445566\n" + frame_text("1" * 16)).frames
    with pytest.raises(textart.TextArtError, match="line 1: hold must be"):
        textart.parse("hold: " + "9" * 5000 + "\n" + frame_text())
    assert len(textart.parse("Sure!\n" + frame_text()).frames) == 1
    with pytest.raises(textart.TextArtError, match="15 pixels"):
        textart.parse("R" * 15 + "\n" + "\n".join(frame_text().splitlines()[1:]))


def test_collections_refuse_a_set_with_missing_pieces(tmp_path):
    from gfart import collections

    art = tmp_path / "art"
    build.build(art)
    sets = tmp_path / "c.ini"
    sets.write_text("[typo]\npieces = train, snowmann\n")
    with pytest.raises(ValueError, match="collection 'typo' names snowmann"):
        collections.resolve(["typo"], art, sets)
    assert collections.resolve(["typo"], art, sets, strict=False) == {"train"}


def test_site_leaves_no_less_than_sign_in_the_data(tmp_path, monkeypatch):
    from gfart import collections

    art = tmp_path / "art"
    build.build(art)
    sets = tmp_path / "c.ini"
    sets.write_text("[odd]\ntitle = <!-- <script>\npieces = train\n")
    monkeypatch.setattr(collections, "COLLECTIONS", sets)
    monkeypatch.setattr(collections.load, "__defaults__", (sets,))
    html = site.page(art)
    start = html.index('<script id="data" type="application/json">') + len('<script id="data" type="application/json">')
    data = html[start : html.index("</script>", start)]
    assert "<" not in data and "\\u003c!-- \\u003cscript>" in data
    assert json.loads(data)["collections"][-1]["title"] == "<!-- <script>"


def test_a_text_piece_does_not_take_over_a_folder_added_by_hand(tmp_path, monkeypatch):
    source = tmp_path / "pieces"
    source.mkdir()
    (source / "mine.txt").write_text(frame_text("Y" + "." * 15))
    monkeypatch.setattr("gfart.build.all_pieces", lambda: all_pieces(source))
    monkeypatch.setattr("gfart.build.text_pieces", lambda: text_pieces(source))
    art = tmp_path / "art"
    (art / "mine").mkdir(parents=True)
    (art / "mine" / "0.bmp").write_bytes(b"hand made")
    (art / "mine" / "credits.txt").write_text("by a friend\n")
    with pytest.raises(ValueError, match=r"would replace art/mine/, which holds credits.txt"):
        build.build(art)
    assert (art / "mine" / "0.bmp").read_bytes() == b"hand made"
    (art / "mine" / "credits.txt").unlink()  # the owner gives it up
    build.build(art)
    assert (art / "mine" / "0.bmp").read_bytes() != b"hand made"


def test_a_label_in_prose_is_no_setting():
    assert len(textart.parse("Note: I used warm colours.\n" + frame_text()).frames) == 1
    with pytest.raises(textart.TextArtError, match="unknown setting 'hodl'"):
        textart.parse("hodl: 200\n" + frame_text())


def test_collections_review_round_seven(tmp_path, capsys):
    from gfart import collections

    art = tmp_path / "art"
    build.build(art)
    sets = tmp_path / "c.ini"
    sets.write_text("[pint]\npieces = cheers\n[cold]\npieces = snow,\n")
    assert "collections.ini: [pint] is also a folder in art/; give the set another name" in collections.check(art, sets)
    with pytest.raises(ValueError, match="'pint' is both a folder and a set"):
        collections.resolve(["pint"], art, sets)
    assert collections.load(art, sets)["cold"].pieces == ["snow"]
    assert collections.resolve(["cold"], art, sets) == {"snow"}

    sets.write_text("pieces = train\n")
    with pytest.raises(ValueError, match=r"c\.ini does not parse"):
        collections.load(art, sets)
    assert collections.check(art, sets)[0].startswith("c.ini does not parse")


def test_animation_settings_name_the_file_and_want_lower_case(tmp_path):
    folder = tmp_path / "odd"
    folder.mkdir()
    (folder / "config.ini").write_text("hold = 250\n")
    with pytest.raises(ValueError, match=r"odd/config.ini does not parse"):
        layout.animation(folder)
    assert "config.ini: write [Animation] in lower case, as [animation]" in layout.check_ini(
        "[Animation]\nhold = 250\n"
    )
    assert not layout.check_ini("[animation]\nhold = 250\n")


def test_review_round_eight_parser_and_empty_sets(tmp_path):
    from gfart import collections

    assert textart.parse("\ufefftitle: Coffee\n" + frame_text()).title == "Coffee"
    with pytest.raises(textart.TextArtError, match="hold must be"):
        textart.parse("hold: \u0661\u0665\u0660\n" + frame_text())
    art = tmp_path / "art"
    build.build(art)
    sets = tmp_path / "c.ini"
    sets.write_text("[empty]\ntitle = Nothing yet\n")
    with pytest.raises(ValueError, match="'empty' lists no pieces"):
        collections.resolve(["empty"], art, sets)


def test_review_round_nine(tmp_path):
    from gfart import collections

    assert len(textart.parse(frame_text() + "\nThanks!\n").frames) == 1
    with pytest.raises(textart.TextArtError, match="line 16: 23 pixels"):
        textart.parse(frame_text() + "Thanks!\n")  # glued to the last row: a broken row
    art = tmp_path / "art"
    build.build(art)
    (art / "beer").mkdir()
    shutil.copy(art / "pint" / "0.bmp", art / "beer" / "0.bmp")
    assert "art/beer: the folder has a theme's name; rename it" in collections.check(art)
    with pytest.raises(ValueError, match="'beer' is both a folder and a theme"):
        collections.resolve(["beer"], art)


def test_review_round_ten():
    with pytest.raises(textart.TextArtError, match="line 1: this frame has 17 rows"):
        textart.parse("................X\n" + frame_text())
    for remark in ("Sure!", "Thanks!", "Enjoy..."):
        assert len(textart.parse(remark + "\n" + frame_text() + "\n" + remark + "\n").frames) == 1
    piece = textart.parse("hold: 200\n" + frame_text() + "\n\n" + frame_text())
    piece.hold = 60001
    with pytest.raises(ValueError, match="hold 60001 is more than the text format takes"):
        textart.dump(piece)
