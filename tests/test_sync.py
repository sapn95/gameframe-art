"""Syncing to a card, the stock download, formatting, import and the CLI."""

from __future__ import annotations

import hashlib
import io
import plistlib
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

from gfart import bmp, build, cli, importer, sync
from gfart.canvas import PALETTE, Frame

PALETTE_RED = PALETTE["R"]


@pytest.fixture
def art(tmp_path):
    root = tmp_path / "art"
    root.mkdir()
    build.build(root)
    return root


@pytest.fixture
def card(tmp_path):
    root = tmp_path / "card"
    (root / "00system").mkdir(parents=True)
    return root


def test_first_sync_copies_everything_and_cleans_mac_litter(art, card):
    (card / ".fseventsd").mkdir()
    (card / "00system" / "._logo.bmp").write_bytes(b"x")
    (card / "mine").mkdir()
    log = sync.sync(art, card, force=True)
    assert (card / "train" / "0.bmp").read_bytes() == (art / "train" / "0.bmp").read_bytes()
    assert not (card / ".fseventsd").exists()
    assert not (card / "00system" / "._logo.bmp").exists()
    assert (card / sync.NO_INDEX).exists()
    assert (card / "mine").is_dir()
    assert "train" in (card / sync.MANIFEST).read_text().split()
    assert any(line.startswith("copy") for line in log)


def test_second_sync_is_a_no_op(art, card):
    sync.sync(art, card, force=True)
    assert sync.sync(art, card, force=True) == []


def test_sync_updates_prunes_and_removes_deleted_folders(art, card):
    sync.sync(art, card, force=True)
    (card / "train" / "0.bmp").write_bytes(b"old")
    (card / "train" / "99.bmp").write_bytes(b"stale")
    (card / "train" / "sub").mkdir()
    import shutil

    shutil.rmtree(art / "tree")
    log = sync.sync(art, card, force=True)
    assert "copy   train/0.bmp" in log
    assert "remove train/99.bmp" in log
    assert "remove train/sub" in log
    assert not (card / "tree").exists()
    assert "tree" not in (card / sync.MANIFEST).read_text()


def test_manifest_cannot_point_the_delete_elsewhere(art, card):
    (card / "keep").mkdir()
    (card / sync.MANIFEST).write_text("../keep\nkeep_it_safe_please\n")
    sync.sync(art, card, force=True)
    assert (card / "keep").is_dir()


def test_dry_run_changes_nothing(art, card):
    log = sync.sync(art, card, force=True, dry_run=True)
    assert log
    assert not (card / "train").exists()
    assert not (card / sync.MANIFEST).exists()


def test_preflight_refusals(art, card, tmp_path):
    with pytest.raises(sync.SyncError, match="not a directory"):
        sync.sync(art, tmp_path / "missing", force=True)
    with pytest.raises(sync.SyncError, match="not the root"):
        sync.sync(art, card)
    with pytest.raises(sync.SyncError, match="00system"):
        sync.sync(art, tmp_path / "art", force=True)
    with pytest.raises(sync.SyncError, match="stock card"):
        sync.sync(art, card, force=True, stock={"train": tmp_path})
    (art / "bad").mkdir()
    with pytest.raises(sync.SyncError, match="bad"):
        sync.sync(art, card, force=True)


def test_preflight_refuses_exfat(art, card, monkeypatch):
    monkeypatch.setattr(sync.os.path, "ismount", lambda _p: True)
    monkeypatch.setattr(sync, "filesystem", lambda _p: "exfat")
    with pytest.raises(sync.SyncError, match="FAT16/FAT32"):
        sync.sync(art, card)
    monkeypatch.setattr(sync, "filesystem", lambda _p: "msdos")
    assert sync.sync(art, card)


def _stock_zip(extra: str | None = None) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        zf.writestr("00system/logo.bmp", bmp.encode(Frame()))
        zf.writestr("heart/0.bmp", bmp.encode(Frame()))
        zf.writestr("__MACOSX/heart/._0.bmp", b"x")
        if extra:
            zf.writestr(extra, b"x")
    return buffer.getvalue()


def test_stock_download_is_checked_and_cached(tmp_path, monkeypatch):
    data = _stock_zip()
    calls = []
    monkeypatch.setitem(sync.STOCK, "v9", ("https://example.invalid/s.zip", hashlib.sha256(data).hexdigest()))
    monkeypatch.setattr(sync, "_download", lambda url: calls.append(url) or data)
    archive = sync.fetch_stock("v9", tmp_path)
    assert sync.fetch_stock("v9", tmp_path) == archive
    assert len(calls) == 1
    folders = sync.extract_stock(archive, tmp_path / "x")
    assert sorted(folders) == ["00system", "heart"]
    monkeypatch.setitem(sync.STOCK, "v8", ("https://example.invalid/t.zip", "0" * 64))
    with pytest.raises(sync.SyncError, match="checksum"):
        sync.fetch_stock("v8", tmp_path)


def test_stock_zip_cannot_escape(tmp_path):
    archive = tmp_path / "evil.zip"
    archive.write_bytes(_stock_zip(extra="../evil.bmp"))
    with pytest.raises(sync.SyncError, match="outside"):
        sync.extract_stock(archive, tmp_path / "x")


def test_download_wants_https():
    with pytest.raises(sync.SyncError, match="non-https"):
        sync._download("http://example.invalid/x")


def test_sync_with_stock_installs_00system(art, tmp_path):
    archive = tmp_path / "s.zip"
    archive.write_bytes(_stock_zip())
    stock = sync.extract_stock(archive, tmp_path / "stock")
    card = tmp_path / "blank"
    card.mkdir()
    sync.sync(art, card, stock=stock, force=True)
    assert (card / "00system" / "logo.bmp").exists()
    assert (card / "heart" / "0.bmp").exists()
    assert "heart" not in (card / sync.MANIFEST).read_text()


def _diskutil(monkeypatch, infos: dict[str, dict]):
    monkeypatch.setattr(sync.platform, "system", lambda: "Darwin")
    runs = []

    def fake_run(argv, **_kw):
        runs.append(argv)
        if argv[1] == "info":
            info = infos.get(argv[3])
            out = plistlib.dumps(info) if info is not None else b""
            return subprocess.CompletedProcess(argv, 0 if info is not None else 1, out, b"")
        return subprocess.CompletedProcess(argv, 0, b"", b"")

    monkeypatch.setattr(sync.subprocess, "run", fake_run)
    return runs


CARD_INFO = {
    "ParentWholeDisk": "disk4",
    "RemovableMediaOrExternalDevice": True,
    "TotalSize": 64e9,
    "MediaName": "SD Card Reader",
    "FilesystemType": "exfat",
}


def test_format_asks_for_confirmation_then_erases(monkeypatch):
    runs = _diskutil(monkeypatch, {"disk4": CARD_INFO, "/": {"ParentWholeDisk": "disk3"}})
    with pytest.raises(sync.SyncError, match="--confirm disk4"):
        sync.format_card("disk4", "GAMEFRAME", None)
    assert "erase disk4 (64.0 GB" in sync.format_card("disk4", "GAMEFRAME", "disk4")
    assert runs[-1] == ["/usr/sbin/diskutil", "eraseDisk", "FAT32", "GAMEFRAME", "MBRFormat", "/dev/disk4"]


def test_format_refuses_the_boot_disk_and_unknown_disks(monkeypatch):
    _diskutil(
        monkeypatch, {"disk3": {"ParentWholeDisk": "disk3", "Ejectable": True}, "/": {"ParentWholeDisk": "disk3"}}
    )
    with pytest.raises(sync.SyncError, match="refusing"):
        sync.format_card("disk3", "GAMEFRAME", "disk3")
    with pytest.raises(sync.SyncError, match="does not know"):
        sync.format_card("disk9", "GAMEFRAME", "disk9")


def test_macos_only_commands_elsewhere(monkeypatch, tmp_path):
    monkeypatch.setattr(sync.platform, "system", lambda: "Linux")
    with pytest.raises(sync.SyncError, match="macOS only"):
        sync.format_card("disk4", "X", "disk4")
    with pytest.raises(sync.SyncError, match="macOS only"):
        sync.eject(tmp_path)


def test_filesystem_on_macos(monkeypatch, tmp_path):
    _diskutil(monkeypatch, {str(tmp_path): CARD_INFO})
    assert sync.filesystem(tmp_path) == "exfat"
    assert sync.filesystem(tmp_path / "nope") is None


def test_eject_calls_diskutil(monkeypatch, tmp_path):
    runs = _diskutil(monkeypatch, {})
    sync.eject(tmp_path)
    assert runs == [["/usr/sbin/diskutil", "eject", str(tmp_path)]]


def test_import_png_and_gif(tmp_path):
    from PIL import Image

    png = tmp_path / "a.png"
    image = Image.new("RGBA", (160, 160), (255, 0, 0, 255))
    image.paste((0, 0, 0, 0), (0, 0, 10, 10))
    image.save(png)
    frames, hold = importer.load(png)
    assert hold is None
    assert frames[0].get(0, 0) == (0, 0, 0)
    assert frames[0].get(1, 0) == (255, 0, 0)

    gif = tmp_path / "b.gif"
    first = Image.new("RGB", (16, 16), (0, 0, 255))
    first.save(gif, save_all=True, append_images=[Image.new("RGB", (16, 16), (0, 255, 0))], duration=120)
    frames, hold = importer.load(gif)
    assert (len(frames), hold) == (2, 120)

    folder = tmp_path / "art" / "x"
    importer.write_folder(frames, hold, folder)
    assert (folder / "config.ini").read_text().startswith("[animation]\nhold = 120")
    with pytest.raises(importer.ImageError, match="overwrite"):
        importer.write_folder(frames, hold, folder)
    importer.write_folder(frames[:1], None, folder, overwrite=True)
    assert not (folder / "config.ini").exists()
    assert not (folder / "1.bmp").exists()

    odd = tmp_path / "odd.png"
    Image.new("RGB", (20, 16)).save(odd)
    with pytest.raises(importer.ImageError, match="20x16"):
        importer.load(odd)


def test_cli_end_to_end(tmp_path, art, card):
    from PIL import Image

    assert cli.main(["--art", str(art), "build", "--check"]) == 0
    assert cli.main(["--art", str(art), "build"]) == 0
    assert cli.main(["--art", str(art), "check"]) == 0

    image = tmp_path / "pic.png"
    Image.new("RGB", (16, 16), (1, 2, 3)).save(image)
    assert cli.main(["--art", str(art), "import", str(image), "mine"]) == 0
    assert cli.main(["--art", str(art), "import", str(image), "train"]) == 1
    assert cli.main(["--art", str(art), "import", str(image), "far_too_long"]) == 1

    assert cli.main(["--art", str(art), "sync", str(card), "--force", "--dry-run"]) == 0
    assert cli.main(["--art", str(art), "sync", str(card), "--force"]) == 0
    assert (card / "mine" / "0.bmp").exists()
    assert cli.main(["--art", str(art), "sync", str(card)]) == 1  # not a mount point

    out = tmp_path / "preview"
    assert cli.main(["--art", str(art), "preview", "--out", str(out)]) == 0
    assert (out / "train.gif").exists()

    (art / "train" / "0.bmp").write_bytes(b"x")
    assert cli.main(["--art", str(art), "check"]) == 1
    assert cli.main(["--art", str(art), "build", "--check"]) == 1


def test_cli_sync_with_stock_and_eject(art, tmp_path, monkeypatch):
    archive = tmp_path / "s.zip"
    archive.write_bytes(_stock_zip())
    monkeypatch.setattr(sync, "fetch_stock", lambda version, cache: archive)
    ejected = []
    monkeypatch.setattr(sync, "eject", ejected.append)
    card = tmp_path / "blank"
    card.mkdir()
    assert cli.main(["--art", str(art), "sync", str(card), "--force", "--stock", "v2", "--eject"]) == 0
    assert (card / "00system" / "logo.bmp").exists()
    assert ejected == [card]


def test_cli_format(monkeypatch, capsys):
    _diskutil(monkeypatch, {"disk4": CARD_INFO, "/": {"ParentWholeDisk": "disk3"}})
    assert cli.main(["format", "disk4"]) == 1
    assert "--confirm disk4" in capsys.readouterr().err
    assert cli.main(["format", "disk4", "--confirm", "disk4"]) == 0
    assert "gfart sync /Volumes/GAMEFRAME" in capsys.readouterr().out


def test_cache_follows_xdg(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    assert cli._cache() == Path(tmp_path) / "gameframe-art"


def test_sync_refuses_foreign_folder_with_our_name_unless_adopted(art, card):
    (card / "train").mkdir()
    (card / "train" / "0.bmp").write_bytes(b"my own drawing")
    with pytest.raises(sync.SyncError, match="did not create: train"):
        sync.sync(art, card, force=True)
    assert (card / "train" / "0.bmp").read_bytes() == b"my own drawing"
    sync.sync(art, card, force=True, adopt=True)
    assert (card / "train" / "0.bmp").read_bytes() == (art / "train" / "0.bmp").read_bytes()


def test_sync_compares_names_like_fat_does(art, card):
    sync.sync(art, card, force=True)
    upper = card / "train" / "0.BMP"
    (card / "train" / "0.bmp").rename(upper)
    sync.sync(art, card, force=True)
    names = {p.name.casefold() for p in (card / "train").iterdir()}
    assert "0.bmp" in names


def test_manifest_cannot_delete_system_or_stock_folders(art, card):
    (card / "heart").mkdir()
    (card / sync.MANIFEST).write_text("00system\nheart\n")
    sync.sync(art, card, force=True)
    assert (card / "00system").is_dir()
    assert (card / "heart").is_dir()


def test_filesystem_on_linux_reads_escaped_mount_points(monkeypatch, tmp_path):
    mounts = tmp_path / "mounts"
    card = tmp_path / "my card"
    card.mkdir()
    escaped = str(card).replace(" ", "\\040")
    mounts.write_text(f"/dev/root / ext4 rw 0 0\n/dev/sdb1 {escaped} vfat rw 0 0\n")
    monkeypatch.setattr(sync.platform, "system", lambda: "Linux")
    monkeypatch.setattr(sync, "PROC_MOUNTS", mounts)
    assert sync.filesystem(card) == "vfat"
    assert sync.filesystem(tmp_path) == "ext4"
    monkeypatch.setattr(sync, "PROC_MOUNTS", tmp_path / "missing")
    assert sync.filesystem(card) is None


def test_interrupted_sync_can_be_repeated(art, card, monkeypatch):
    calls = []
    real = sync._copy_tree

    def flaky(src, dst, dry_run, log, label):
        calls.append(label)
        if label == "cheers":
            raise OSError("card pulled")
        real(src, dst, dry_run, log, label)

    monkeypatch.setattr(sync, "_copy_tree", flaky)
    with pytest.raises(OSError):
        sync.sync(art, card, force=True)
    monkeypatch.setattr(sync, "_copy_tree", real)
    sync.sync(art, card, force=True)
    assert (card / "cheers" / "0.bmp").exists()


def test_case_variants_are_replaced_on_case_sensitive_folders(art, card, monkeypatch):
    sync.sync(art, card, force=True)
    folder = card / "train"
    data = (folder / "0.bmp").read_bytes()
    (folder / "0.bmp").unlink()
    (folder / "0.BMP").write_bytes(data)
    log = sync.sync(art, card, force=True)
    assert "remove train/0.BMP" in log
    assert [p.name for p in folder.iterdir() if p.name.casefold() == "0.bmp"] == ["0.bmp"]


def test_format_fails_closed_without_a_boot_disk(monkeypatch):
    _diskutil(monkeypatch, {"disk4": CARD_INFO})
    with pytest.raises(sync.SyncError, match="refusing"):
        sync.format_card("disk4", "GAMEFRAME", "disk4")


def test_cli_wants_an_art_folder_and_keeps_previews_out_of_it(tmp_path, art, capsys):
    assert cli.main(["--art", str(tmp_path / "none"), "check"]) == 1
    assert "from a checkout" in capsys.readouterr().err
    assert cli.main(["--art", str(art), "preview", "--out", str(art / "previews")]) == 1
    (art / "empty").mkdir()
    assert cli.main(["--art", str(art), "preview", "--out", str(tmp_path / "p")]) == 0


def test_import_overwrite_keeps_credits(tmp_path):
    folder = tmp_path / "art" / "x"
    importer.write_folder([Frame(), Frame()], 90, folder)
    (folder / "credits.txt").write_text("me")
    importer.write_folder([Frame()], None, folder, overwrite=True)
    assert sorted(p.name for p in folder.iterdir()) == ["0.bmp", "credits.txt"]
    assert not any(p.name.startswith(".x-") for p in folder.parent.iterdir())


def test_sync_replaces_entries_of_the_wrong_type(art, card):
    sync.sync(art, card, force=True)
    (card / "train" / "0.bmp").unlink()
    (card / "train" / "0.bmp").mkdir()
    sync.sync(art, card, force=True)
    assert (card / "train" / "0.bmp").is_file()


def test_stock_zip_needs_00system(tmp_path):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        zf.writestr("wrapper/00system/logo.bmp", b"x")
    archive = tmp_path / "wrapped.zip"
    archive.write_bytes(buffer.getvalue())
    with pytest.raises(sync.SyncError, match="no 00system"):
        sync.extract_stock(archive, tmp_path / "x")


def test_import_hold_zero_is_kept(tmp_path):
    folder = tmp_path / "art" / "z"
    importer.write_folder([Frame(), Frame()], 0, folder)
    assert "hold = 0" in (folder / "config.ini").read_text()


def test_import_restores_the_old_frames_when_the_swap_fails(tmp_path, monkeypatch):
    folder = tmp_path / "art" / "r"
    importer.write_folder([Frame()], None, folder)
    old = (folder / "0.bmp").read_bytes()
    real = Path.replace
    calls = {"n": 0}

    def fail_second(self, target):
        if Path(target).parent == folder and ".old" not in str(self):
            calls["n"] += 1
            if calls["n"] == 2:
                raise OSError("disk full")
        return real(self, target)

    monkeypatch.setattr(Path, "replace", fail_second)
    red = Frame(PALETTE_RED)
    with pytest.raises(OSError):
        importer.write_folder([red, red, red], 50, folder, overwrite=True)
    monkeypatch.setattr(Path, "replace", real)
    assert sorted(p.name for p in folder.iterdir()) == ["0.bmp"]
    assert (folder / "0.bmp").read_bytes() == old


def test_only_syncs_the_chosen_collections_and_the_card_remembers(art, card, capsys):
    sync.sync(art, card, force=True, only=["newyear", "cafe"])
    on_card = {p.name for p in card.iterdir() if p.is_dir()} - {"00system"}
    assert on_card == {"rockets", "cafe"}
    assert sync.selection(card) == ["newyear", "cafe"]
    assert (card / sync.MANIFEST).read_text().startswith("# only: newyear cafe\n")

    # The next plain sync keeps to the choice; a new choice prunes the rest.
    assert sync.sync(art, card, force=True) == []
    log = sync.sync(art, card, force=True, only=["alps"])
    assert "remove rockets/ (not in the chosen collections)" in log
    assert {p.name for p in card.iterdir() if p.is_dir()} - {"00system"} == {"cow", "alpglow"}

    # --all forgets the choice.
    sync.sync(art, card, force=True, everything=True)
    assert sync.selection(card) is None
    assert (card / "train").is_dir() and (card / "cow").is_dir()

    assert cli.main(["--art", str(art), "sync", str(card), "--force", "--only", "winter, railway"]) == 0
    assert "on the card: winter railway" in capsys.readouterr().out
    assert cli.main(["--art", str(art), "sync", str(card), "--force", "--all"]) == 0
    assert "on the card: all of art/" in capsys.readouterr().out


def test_only_refuses_unknown_names(art, card):
    with pytest.raises(ValueError, match="'nope' is neither a collection nor a folder"):
        sync.sync(art, card, force=True, only=["nope"])


def test_old_manifests_without_a_selection_still_read(art, card):
    (card / sync.MANIFEST).write_text("train\ncafe\n")
    assert sync._owned(card) == {"train", "cafe"}
    assert sync.selection(card) is None
    (card / sync.MANIFEST).write_text("# only:\ntrain\n")
    assert sync.selection(card) is None


def test_a_remembered_piece_deleted_from_the_repository_leaves_the_card(art, card):
    sync.sync(art, card, force=True, only=["cafe", "newyear"])
    shutil.rmtree(art / "cafe")
    log = sync.sync(art, card, force=True)
    assert "remove cafe/ (no longer in the repository)" in log
    assert {p.name for p in card.iterdir() if p.is_dir()} - {"00system"} == {"rockets"}
    assert sync.selection(card) == ["cafe", "newyear"]
    with pytest.raises(ValueError, match="'cafe' is neither"):
        sync.sync(art, card, force=True, only=["cafe"])


def test_system_only_takes_just_00system_from_the_stock_card(art, card, tmp_path, monkeypatch, capsys):
    stock = tmp_path / "stock"
    for name in ("00system", "mario"):
        (stock / name).mkdir(parents=True)
        (stock / name / "0.bmp").write_bytes(b"x")
    monkeypatch.setattr(sync, "fetch_stock", lambda version, cache: Path("unused.zip"))
    monkeypatch.setattr(sync, "extract_stock", lambda archive, dest: {p.name: p for p in sorted(stock.iterdir())})
    shutil.rmtree(card / "00system")
    argv = ["--art", str(art), "sync", str(card), "--force", "--stock", "v2", "--system-only", "--only", "railway"]
    assert cli.main(argv) == 0
    assert (card / "00system" / "0.bmp").exists()
    assert not (card / "mario").exists()
    assert (card / "tunnels").is_dir() and not (card / "nicholas").exists()
    assert cli.main(["--art", str(art), "sync", str(card), "--force", "--system-only"]) == 1
    assert "--system-only picks from the stock card" in capsys.readouterr().err


def test_a_remembered_choice_that_no_longer_exists_does_not_clear_the_card(art, card):
    sync.sync(art, card, force=True, only=["cafe"])
    (card / sync.MANIFEST).write_text("# only: bahn wienacht\ncafe\n")  # names from before the rename
    with pytest.raises(sync.SyncError, match="none of that exists any more"):
        sync.sync(art, card, force=True)
    assert (card / "cafe").is_dir()
    sync.sync(art, card, force=True, only=["railway"])
    assert (card / "train").is_dir() and not (card / "cafe").exists()


def test_only_and_all_exclude_each_other_and_only_needs_a_name(art, card, capsys):
    with pytest.raises(SystemExit):
        cli.main(["--art", str(art), "sync", str(card), "--force", "--only", "pint", "--all"])
    assert "not allowed with argument" in capsys.readouterr().err
    assert cli.main(["--art", str(art), "sync", str(card), "--force", "--only", ","]) == 1
    assert "--only needs at least one" in capsys.readouterr().err
    assert not (card / "train").exists()


def test_deselecting_removes_a_folder_whose_case_changed(art, card):
    sync.sync(art, card, force=True, only=["train", "cafe"])
    (card / "train").rename(card / "TRAIN-tmp")
    (card / "TRAIN-tmp").rename(card / "TRAIN")
    log = sync.sync(art, card, force=True, only=["cafe"])
    assert "remove TRAIN/ (not in the chosen collections)" in log
    assert not any(p.name.casefold() == "train" for p in card.iterdir())
    sync.sync(art, card, force=True, only=["train"])  # no --adopt needed
    assert (card / "train").is_dir()
