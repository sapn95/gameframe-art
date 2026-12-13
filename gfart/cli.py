"""gfart: build the art, check it, and sync it onto a Game Frame card."""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

from . import bmp, build, layout, sync
from .pieces import all_pieces

REPO = Path(__file__).resolve().parent.parent


def _cache() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "gameframe-art"


def cmd_build(args: argparse.Namespace) -> int:
    changes = build.build(args.art, check=args.check)
    for line in changes:
        print(("out of date: " if args.check else "wrote ") + line)
    if args.check and changes:
        print("run `gfart build` and commit the result", file=sys.stderr)
        return 1
    if not changes:
        print("generated art is up to date")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    failed = 0
    for folder in layout.art_folders(args.art):
        report = layout.check_folder(folder)
        status = "ok" if not report.errors else "FAIL"
        print(f"{status:4} {report.folder:9} {report.frames} frame(s)")
        for error in report.errors:
            print(f"     - {error}")
        failed += bool(report.errors)
    stale = build.build(args.art, check=True)
    for line in stale:
        print(f"FAIL generated file out of date: {line}")
    from . import collections

    sets = collections.check(args.art)
    for line in sets:
        print(f"FAIL {line}")
    if failed or stale or sets:
        return 1
    return 0


def cmd_sync(args: argparse.Namespace) -> int:
    if args.system_only and not args.stock:
        raise sync.SyncError("--system-only picks from the stock card: add --stock v1 or --stock v2")
    with tempfile.TemporaryDirectory() as tmp:
        stock = None
        if args.stock:
            archive = sync.fetch_stock(args.stock, _cache())
            stock = sync.extract_stock(archive, Path(tmp))
            if args.system_only:
                stock = {"00system": stock["00system"]}
        only = [name for name in (args.only or "").replace(",", " ").split() if name]
        if args.only is not None and not only:
            raise sync.SyncError("--only needs at least one collection or folder name (gfart list shows them)")
        log = sync.sync(
            args.art,
            args.card,
            stock=stock,
            dry_run=args.dry_run,
            force=args.force,
            adopt=args.adopt,
            only=only or None,
            everything=args.all,
        )
    for line in log:
        print(line)
    print(("would change" if args.dry_run else "changed") + f" {len(log)} item(s) on {args.card}")
    if not args.dry_run:
        chosen = sync.selection(args.card)
        print(
            f"on the card: {' '.join(chosen)} (gfart sync --all for everything)"
            if chosen
            else "on the card: all of art/"
        )
    if args.eject and not args.dry_run:
        sync.eject(args.card)
        print("ejected; the card can go into the frame")
    return 0


def cmd_format(args: argparse.Namespace) -> int:
    print(sync.format_card(args.disk, args.name, args.confirm) + ": done")
    print(f"next: gfart sync /Volumes/{args.name} --stock v2    (v1 for the Kickstarter frame)")
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    from . import importer

    errors = layout.check_name(args.name)
    if args.name in {piece.folder for piece in all_pieces()}:
        errors.append("the name belongs to a generated piece")
    if errors:
        print(f"{args.name}: " + "; ".join(errors), file=sys.stderr)
        return 1
    frames, hold = importer.load(args.image)
    importer.write_folder(
        frames, hold if args.hold is None else args.hold, args.art / args.name, overwrite=args.overwrite
    )
    print(f"wrote {len(frames)} frame(s) to {args.art / args.name}")
    return 0


def cmd_preview(args: argparse.Namespace) -> int:
    from . import preview

    out, art = args.out.resolve(), args.art.resolve()
    if out == art or art in out.parents:
        raise ValueError(f"{args.out} is inside the art folder; previews go elsewhere")
    args.out.mkdir(parents=True, exist_ok=True)
    for folder in layout.art_folders(args.art):
        if not any(folder.glob("*.bmp")):
            continue
        frames = [bmp.top_left(p.read_bytes()) for p in sorted(folder.glob("*.bmp"), key=lambda p: int(p.stem))]
        hold = layout.animation(folder).get("hold")
        preview.gif(frames, int(hold) if hold is not None else None, args.out / f"{folder.name}.gif")
        print(f"wrote {args.out / folder.name}.gif")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    from . import collections

    for c in collections.load(args.art).values():
        kind = "theme" if c.theme else "set"
        print(f"{c.name:10} {kind:5} {c.title}")
        print(f"{'':16} {' '.join(c.pieces)}")
    return 0


def cmd_site(args: argparse.Namespace) -> int:
    from . import site

    out = site.write(args.art, args.out)
    print(f"wrote {out}; open it in a browser")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="gfart", description=__doc__)
    p.add_argument("--art", type=Path, default=REPO / "art", help="the art folder (default: the repository's)")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("build", help="write the generated pieces into the art folder")
    s.add_argument("--check", action="store_true", help="only report what is out of date")
    s.set_defaults(func=cmd_build)

    s = sub.add_parser("check", help="check every folder against the firmware's rules")
    s.set_defaults(func=cmd_check)

    s = sub.add_parser("sync", help="copy the art onto a mounted card and keep it in step")
    s.add_argument("card", type=Path, help="the card's mount point, e.g. /Volumes/GAMEFRAME")
    s.add_argument(
        "--stock", choices=sorted(sync.STOCK), help="also put the LEDSEQ stock card on it (00system included)"
    )
    s.add_argument(
        "--system-only", action="store_true", help="with --stock: only its 00system folder, none of its animations"
    )
    s.add_argument("--dry-run", action="store_true", help="show what would change and change nothing")
    s.add_argument("--force", action="store_true", help="skip the mount point and file system checks")
    s.add_argument("--eject", action="store_true", help="eject the card afterwards (macOS)")
    s.add_argument("--adopt", action="store_true", help="take over card folders with the same name as ours")
    choice = s.add_mutually_exclusive_group()
    choice.add_argument(
        "--only", metavar="NAMES", help="only these collections or folders, e.g. winter,railway (the card remembers)"
    )
    choice.add_argument("--all", action="store_true", help="forget an earlier --only and sync everything")
    s.set_defaults(func=cmd_sync)

    s = sub.add_parser("format", help="erase a card to FAT32 (macOS; asks for --confirm)")
    s.add_argument("disk", help="disk identifier or mounted volume, e.g. disk4 or /Volumes/Untitled")
    s.add_argument("--name", default="GAMEFRAME", help="volume name (default: GAMEFRAME)")
    s.add_argument("--confirm", help="repeat the whole-disk identifier to really erase it")
    s.set_defaults(func=cmd_format)

    s = sub.add_parser("import", help="turn a PNG or animated GIF into a folder (needs Pillow)")
    s.add_argument("image", type=Path)
    s.add_argument("name", help="folder name on the card, 1-8 characters")
    s.add_argument("--hold", type=int, help="milliseconds per frame (default: from the GIF)")
    s.add_argument("--overwrite", action="store_true")
    s.set_defaults(func=cmd_import)

    s = sub.add_parser("list", help="show the collections (themes and sets) and their pieces")
    s.set_defaults(func=cmd_list)

    s = sub.add_parser("site", help="build the simulator, one HTML page with every piece in it")
    s.add_argument("--out", type=Path, default=REPO / "_site")
    s.set_defaults(func=cmd_site)

    s = sub.add_parser("preview", help="write an animated GIF per folder (needs Pillow)")
    s.add_argument("--out", type=Path, default=REPO / "docs" / "preview")
    s.set_defaults(func=cmd_preview)
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.command != "format" and not args.art.is_dir():
        # The art lives in the repository, not in an installed package.
        print(f"gfart: no art folder at {args.art}; run gfart from a checkout or pass --art", file=sys.stderr)
        return 1
    try:
        return args.func(args)
    except (sync.SyncError, bmp.BmpError, ValueError) as exc:
        print(f"gfart: {exc}", file=sys.stderr)
        return 1
