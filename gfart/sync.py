"""Put the art onto a Game Frame card, and keep it in step afterwards.

A sync copies every folder in art/ to the card root, replaces files that
changed, and removes frames that no longer exist. It remembers which folders
it put there in GFART.TXT on the card, so a folder deleted from the repository
is deleted from the card on the next sync, while folders it did not create
(the stock art, your own) are never touched.
"""

from __future__ import annotations

import hashlib
import http.client
import os
import platform
import plistlib
import re
import shutil
import subprocess
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

from .layout import art_folders, check_folder, check_name

MANIFEST = "GFART.TXT"
PROC_MOUNTS = Path("/proc/mounts")
DISKUTIL = "/usr/sbin/diskutil"

# macOS writes these onto every FAT card it mounts. The firmware counts any
# directory in the root as an animation, so the litter directories show up as
# empty slots in the rotation, and ._ files sit next to the frames.
LITTER_DIRS = (".Spotlight-V100", ".fseventsd", ".Trashes", ".TemporaryItems")
NO_INDEX = ".metadata_never_index"

FAT_TYPES = {"msdos", "vfat", "fat", "fat16", "fat32", "msdosfs"}

# The stock cards LEDSEQ publishes in its firmware repositories, pinned to a
# commit and a checksum so a changed upstream file is noticed, not copied.
STOCK = {
    "v1": (
        "https://raw.githubusercontent.com/Jerware/GameFrame/"
        "64544adc5d16797eabe9c2ac05c14e534c9b6ed9/sd/sd_master_kickstarter.zip",
        "a055c7ab68ab9f22a66e42fda133a1580c8ed4bc2fc1f9a20de99f33f6c09201",
    ),
    "v2": (
        "https://raw.githubusercontent.com/Jerware/GameFrameV2/"
        "132ad7b1cd6007e3c5e6413aca5a55cce8b16840/sd/sd_master_v2.zip",
        "0bb20ba66d0cb8405f2918537ff0b728608bf0efd365abd40857b168369435e1",
    ),
}


class SyncError(RuntimeError):
    pass


def _diskutil_info(target: str) -> dict | None:
    out = subprocess.run([DISKUTIL, "info", "-plist", target], capture_output=True, check=False)
    return plistlib.loads(out.stdout) if out.returncode == 0 else None


def filesystem(card: Path) -> str | None:
    """The card's file system type, or None where it cannot be found out."""
    if platform.system() == "Darwin":
        info = _diskutil_info(str(card)) or {}
        return str(info.get("FilesystemType", "")).lower() or None
    mounts = PROC_MOUNTS
    if not mounts.exists():
        return None
    best, fstype = "", None
    target = str(card.resolve()).rstrip("/") + "/"
    for line in mounts.read_text().splitlines():
        # /proc/mounts writes a space in a path as \040, a tab as \011.
        parts = [re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), p) for p in line.split()]
        if len(parts) >= 3 and target.startswith(parts[1].rstrip("/") + "/") and len(parts[1]) > len(best):
            best, fstype = parts[1], parts[2].lower()
    return fstype


def _download(url: str) -> bytes:
    """GET over HTTPS with certificate checks; nothing but https is accepted."""
    parts = urlsplit(url)
    if parts.scheme != "https":
        raise SyncError(f"refusing a non-https download: {url}")
    conn = http.client.HTTPSConnection(parts.netloc, timeout=60)
    try:
        conn.request("GET", parts.path)
        response = conn.getresponse()
        if response.status != 200:
            raise SyncError(f"{url} answered {response.status}")
        return response.read()
    finally:
        conn.close()


def fetch_stock(version: str, cache: Path) -> Path:
    """The stock card zip, downloaded once and checked against its pinned hash."""
    url, digest = STOCK[version]
    target = cache / f"gameframe-stock-{version}.zip"
    if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
        return target
    data = _download(url)
    if hashlib.sha256(data).hexdigest() != digest:
        raise SyncError(f"the stock {version} download does not match its pinned checksum")
    cache.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return target


def extract_stock(archive: Path, dest: Path) -> dict[str, Path]:
    """Unpack the stock zip and return its top-level folders by name."""
    with zipfile.ZipFile(archive) as zf:
        for member in zf.namelist():
            parts = Path(member).parts
            if not parts or member.startswith("/") or ".." in parts:
                raise SyncError(f"refusing a zip member outside the archive: {member!r}")
            if parts[0] == "__MACOSX" or parts[-1].startswith("._") or parts[-1] == ".DS_Store":
                continue
            zf.extract(member, dest)
    folders = {p.name: p for p in sorted(dest.iterdir()) if p.is_dir()}
    if "00system" not in folders:
        raise SyncError(f"{archive.name} has no 00system folder at its top level")
    return folders


def _remove(path: Path, dry_run: bool, log: list[str], label: str) -> None:
    log.append(f"remove {label}")
    if dry_run:
        return
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


def _make_room(
    dst: Path, name: str, source: Path, variant: str | None, dry_run: bool, log: list[str], label: str
) -> None:
    """Clear what would stop dst/name from becoming a copy of source."""
    if variant is not None and variant != name and (dst / variant).is_file():
        # 0.BMP where 0.bmp belongs: on a case-sensitive folder both would
        # stay, on FAT the write would keep the old spelling.
        _remove(dst / variant, dry_run, log, f"{label}/{variant}")
    target = dst / name
    if target.exists() and source.is_dir() != target.is_dir():
        # A folder where a file belongs, or the other way round.
        _remove(target, dry_run, log, f"{label}/{name}")


def _copy_tree(src: Path, dst: Path, dry_run: bool, log: list[str], label: str) -> None:
    """Make dst hold exactly the files of src; nested folders (00system) too.

    Files are written byte for byte rather than copied with their metadata, so
    macOS has no extended attributes to turn into ._ files on the card.
    """
    if not dry_run:
        dst.mkdir(parents=True, exist_ok=True)
    wanted = {p.name: p for p in src.iterdir()}
    present = {p.name: p for p in dst.iterdir()} if dst.is_dir() else {}
    # FAT does not tell 0.BMP from 0.bmp: compare names the way the card does.
    by_fold = {name.casefold(): name for name in present}
    for name, path in sorted(wanted.items()):
        _make_room(dst, name, path, by_fold.get(name.casefold()), dry_run, log, label)
        target = dst / name
        if path.is_dir():
            _copy_tree(path, target, dry_run, log, f"{label}/{name}")
        elif not target.is_file() or target.read_bytes() != path.read_bytes():
            log.append(f"copy   {label}/{name}")
            if not dry_run:
                target.write_bytes(path.read_bytes())
    wanted_folded = {name.casefold() for name in wanted}
    for name, path in sorted(present.items()):
        if name.casefold() not in wanted_folded:
            _remove(path, dry_run, log, f"{label}/{name}")


def clean_litter(card: Path, dry_run: bool, log: list[str]) -> None:
    # The marker goes first: macOS gives every file it creates on FAT a ._
    # twin, and this one would otherwise appear after the sweep below.
    if not (card / NO_INDEX).exists():
        log.append(f"create {NO_INDEX}")
        if not dry_run:
            (card / NO_INDEX).write_bytes(b"")
    for name in LITTER_DIRS:
        path = card / name
        if path.is_dir():
            log.append(f"remove {name}/ (macOS)")
            if not dry_run:
                shutil.rmtree(path, ignore_errors=True)
    for root, dirs, files in os.walk(card):
        dirs[:] = [d for d in dirs if d not in LITTER_DIRS]
        for name in files:
            if name.startswith("._") or name == ".DS_Store":
                path = Path(root) / name
                log.append(f"remove {path.relative_to(card)} (macOS)")
                if not dry_run:
                    path.unlink()


SELECTION = "# only: "


def _write_manifest(card: Path, names: set[str], only: list[str] | None) -> None:
    """Replace GFART.TXT in one step, so a pulled card keeps the old record.

    One owned folder per line. A first line "# only: winter railway" remembers
    the collections the card was synced with.
    """
    head = f"{SELECTION}{' '.join(only)}\n" if only else ""
    temporary = card / (MANIFEST + ".NEW")
    temporary.write_text(head + "".join(f"{name}\n" for name in sorted(names)))
    os.replace(temporary, card / MANIFEST)


def _manifest_lines(card: Path) -> list[str]:
    manifest = card / MANIFEST
    return [line.strip() for line in manifest.read_text().splitlines()] if manifest.exists() else []


def _owned(card: Path) -> set[str]:
    return {line for line in _manifest_lines(card) if line and not line.startswith("#")}


def selection(card: Path) -> list[str] | None:
    """The collections the card was last synced with, or None for everything."""
    for line in _manifest_lines(card):
        if line.startswith(SELECTION.strip()):
            return line[len(SELECTION.strip()) :].split() or None
    return None


def _preflight(
    art: Path, card: Path, stock: dict[str, Path], force: bool, adopt: bool, wanted: set[str] | None
) -> dict[str, Path]:
    if not card.is_dir():
        raise SyncError(f"{card} is not a directory; is the card mounted?")
    if not force:
        if not os.path.ismount(card):
            raise SyncError(f"{card} is not the root of a mounted volume (use --force for a plain folder)")
        fs = filesystem(card)
        if fs is not None and fs not in FAT_TYPES:
            raise SyncError(f"{card} is {fs}; Game Frame reads FAT16/FAT32 only (see `gfart format`)")
    ours = {p.name: p for p in art_folders(art) if wanted is None or p.name in wanted}
    broken = [r.folder for r in (check_folder(p) for p in ours.values()) if r.errors]
    if broken:
        raise SyncError("fix these folders first (gfart check): " + ", ".join(broken))
    clash = sorted(set(ours) & {n.lower() for n in stock})
    if clash:
        raise SyncError(f"folders also on the stock card: {', '.join(clash)}")
    if not stock and not (card / "00system").is_dir():
        raise SyncError("the card has no 00system folder; sync once with --stock v1 or --stock v2")
    on_card = {p.name.casefold() for p in card.iterdir() if p.is_dir()}
    foreign = sorted(n for n in ours if n.casefold() in on_card and n not in _owned(card))
    if foreign and not adopt:
        raise SyncError(
            f"the card already has folders this tool did not create: {', '.join(foreign)}. "
            "A sync would overwrite them: back them up or rename them, or pass --adopt to let it."
        )
    return ours


def sync(
    art: Path,
    card: Path,
    *,
    stock: dict[str, Path] | None = None,
    dry_run: bool = False,
    force: bool = False,
    adopt: bool = False,
    only: list[str] | None = None,
    everything: bool = False,
) -> list[str]:
    """Copy art (and optionally the stock card) to card; returns what it did.

    only picks collections or folders (see gfart.collections); the card
    remembers them, so the next sync without only keeps to the same choice.
    everything forgets the choice and syncs all of art/.
    """
    from . import collections

    stock = stock or {}
    chosen = None if everything else (only if only else selection(card) if card.is_dir() else None)
    wanted = collections.resolve(chosen, art, strict=bool(only)) if chosen else None
    if chosen and not wanted:
        # An empty choice would clear the card: say so instead.
        if only:
            raise SyncError(f"--only {','.join(chosen)} covers no folder in art/; gfart list shows what there is")
        # Every remembered name is gone, after a rename say.
        raise SyncError(
            f"the card was synced with --only {','.join(chosen)}, and none of that exists any more; "
            "pass --only with a new choice (gfart list shows them) or --all"
        )
    ours = _preflight(art, card, stock, force, adopt, wanted)
    before = _owned(card)
    if not dry_run:
        # Claim the folders before writing them, so a sync that stops half way
        # can be repeated without its own folders looking foreign.
        _write_manifest(card, before | set(ours), chosen)
    log: list[str] = []
    on_card = {p.name.casefold(): p for p in card.iterdir() if p.is_dir()}
    for name, path in {**stock, **ours}.items():
        existing = on_card.get(name.casefold())
        if existing is not None and existing.name != name:
            # TRAIN where train belongs; on a case-sensitive folder both would stay.
            log.append(f"rename {existing.name}/ to {name}/")
            if not dry_run:
                existing.rename(card / name)
        _copy_tree(path, card / name, dry_run, log, name)

    present = {p.name.casefold(): p for p in card.iterdir() if p.is_dir()}
    for name in sorted(before - set(ours)):
        # Only names this tool could have written: a hand-edited manifest must
        # not be able to point the delete at 00system, a stock folder or a path.
        # The folder may be spelled TRAIN on the card, as copying allows.
        target = present.get(name.casefold())
        if not check_name(name) and target is not None:
            reason = (
                "not in the chosen collections"
                if wanted is not None and name in art_names(art)
                else "no longer in the repository"
            )
            log.append(f"remove {target.name}/ ({reason})")
            if not dry_run:
                shutil.rmtree(target)
    if not dry_run and (_owned(card) != set(ours) or selection(card) != chosen):
        _write_manifest(card, set(ours), chosen)
    clean_litter(card, dry_run, log)
    return log


def art_names(art: Path) -> set[str]:
    return {p.name for p in art_folders(art)}


def eject(card: Path) -> None:
    if platform.system() != "Darwin":
        raise SyncError("--eject is macOS only; unmount the card with your system's tools")
    subprocess.run([DISKUTIL, "eject", str(card)], check=True)


def format_card(disk: str, name: str, confirm: str | None) -> str:
    """Erase a removable disk to one FAT32 partition (macOS only).

    `disk` may be a disk identifier (disk4) or a mounted volume path. The erase
    only runs when `confirm` repeats the whole-disk identifier, and only for a
    removable, ejectable or external disk that is not the one macOS booted
    from. An external hard disk passes that test as a card does: what protects
    it is the plan line with its size and media name, and the repeat in
    `confirm`.
    """
    if platform.system() != "Darwin":
        raise SyncError("format is macOS only; on Linux use mkfs.vfat -F 32 on the card's partition")
    info = _diskutil_info(disk)
    if info is None:
        raise SyncError(f"diskutil does not know {disk!r}")
    whole = info.get("ParentWholeDisk") or info.get("DeviceIdentifier")
    boot = (_diskutil_info("/") or {}).get("ParentWholeDisk")
    removable = info.get("RemovableMediaOrExternalDevice") or info.get("Removable") or info.get("Ejectable")
    # Fail closed: without a known boot disk there is nothing to compare with.
    if not removable or not boot or not whole or whole == boot:
        raise SyncError(f"{whole} is not a removable card; refusing to erase it")
    size_gb = info.get("TotalSize", info.get("Size", 0)) / 1e9
    plan = f"erase {whole} ({size_gb:.1f} GB, {info.get('MediaName') or 'unknown media'}) as FAT32 {name!r}"
    if confirm != whole:
        raise SyncError(f"{plan}: everything on it is lost. Run again with --confirm {whole} to do it.")
    subprocess.run([DISKUTIL, "eraseDisk", "FAT32", name, "MBRFormat", f"/dev/{whole}"], check=True)
    return plan
