# gameframe-art

Pixel art for the [LEDSEQ Game Frame](https://ledseq.com), the 16×16 LED
panel that plays BMP files from an SD card. The set has Swiss trains, wine,
beer and some Christmas. `gfart` comes with it: it puts the art on a card and
keeps the card in step with this repository. Anyone can add a picture, and
everyone gets it with their next sync.

## The art

| Railway | | | | |
| --- | --- | --- | --- | --- |
| ![zug](docs/preview/zug.gif) | ![wiezug](docs/preview/wiezug.gif) | ![signal](docs/preview/signal.gif) | ![viadukt](docs/preview/viadukt.gif) | ![zugfront](docs/preview/zugfront.gif) |
| `zug` through the Alps | `wiezug` at night in the snow | `signal` stop, clear, slow | `viadukt` over a stone viaduct | `zugfront` coming at you |

| Wine | | | Beer | | |
| --- | --- | --- | --- | --- | --- |
| ![wyglas](docs/preview/wyglas.gif) | ![truube](docs/preview/truube.gif) | ![wyprost](docs/preview/wyprost.gif) | ![bier](docs/preview/bier.gif) | ![prost](docs/preview/prost.gif) | ![flasche](docs/preview/flasche.gif) |
| `wyglas` a glass poured | `truube` grapes | `wyprost` a toast | `bier` bubbles | `prost` cheers | `flasche` a bottle pops |

| Christmas | | | |
| --- | --- | --- | --- |
| ![baum](docs/preview/baum.gif) | ![cherze](docs/preview/cherze.gif) | ![schnee](docs/preview/schnee.gif) | ![gluehwy](docs/preview/gluehwy.gif) |
| `baum` fairy lights | `cherze` Advent candles, one by one | `schnee` snowy night | `gluehwy` mulled wine |

The folder names are Bernese German, and they are also the folder names on the
card.

## Put it on a card

You need Python 3.10 or later. [uv](https://docs.astral.sh/uv/) is the easy way
to get one; `python3 -m gfart` works the same as `uv run gfart` from a checkout,
because building and syncing use nothing outside the standard library.

```sh
git clone https://github.com/sapn95/gameframe-art
cd gameframe-art
```

**A new card first needs FAT32.** The firmware reads FAT16 and FAT32 only, and
cards over 32 GB come formatted as exFAT. On a Mac:

```sh
uv run gfart format /Volumes/Untitled                    # shows what it would erase
uv run gfart format /Volumes/Untitled --confirm disk4    # erases it, as GAMEFRAME
```

It refuses any disk that is not removable, and it erases only when `--confirm`
repeats the disk it named. On Linux, use `mkfs.vfat -F 32` on the card's
partition.

**The first sync brings the stock card along.** Game Frame needs the
`00system` folder (menus, digits, the boot logo) from LEDSEQ's own card.
`--stock` downloads it from the firmware repository, checks it against a pinned
checksum and copies it together with the stock animations. Use `v2` for the
current Game Frame and `v1` for the original Kickstarter one.

```sh
uv run gfart sync /Volumes/GAMEFRAME --stock v2 --eject
```

**After that, a sync is all it takes.** Pull, sync, eject:

```sh
git pull
uv run gfart sync /Volumes/GAMEFRAME --eject
```

What a sync does:

- It copies every folder in `art/` to the card and replaces only the files that
  changed.
- It removes frames that no longer exist, so a shortened animation does not
  keep its old tail.
- It writes the folders it owns to `GFART.TXT` on the card. A folder deleted
  from the repository is deleted from the card on the next sync. Folders it did
  not put there, such as the stock art or your own, are left alone.
- If the card already has a folder of yours with the same name as one in
  `art/`, it stops and names it, because a sync would overwrite it. Rename or
  back up that folder, or pass `--adopt` to let the sync take it over.
- It removes what macOS leaves on FAT cards (`.fseventsd`, `.Spotlight-V100`,
  `._*` files). The firmware treats every directory in the root as an
  animation, so those would otherwise show up as blank slots.
- It refuses a folder that breaks the firmware's rules, and an exFAT card.

`--dry-run` shows the changes without making them.

## Add your own

Pull requests with new art are welcome. There are three ways in.

**Draw it in a pixel editor.** Aseprite, Piskel and LibreSprite all work. Draw
at 16×16, or at an exact multiple such as 160×160, and export a PNG or an
animated GIF. Then:

```sh
uv run gfart import my-drawing.gif fondue    # art/fondue/0.bmp, 1.bmp, ... and config.ini
uv run gfart check
uv run gfart preview                         # docs/preview/fondue.gif for the README
```

Transparent pixels turn black, which on the panel means off. Game Frame has one
frame time per folder, so an imported GIF plays every frame at the delay of
its first frame; `--hold 120` sets another.

**Drop in a folder.** A folder of BMPs made some other way goes straight into
`art/`. Add a `credits.txt` if you want your name on it, or a licence other
than CC BY 4.0.

**Write it as code.** The pieces above are drawn as text in
`gfart/pieces/*.py`, one character per pixel, and `uv run gfart build` turns
them into `art/`. CI fails if `art/` and the code disagree.

### The firmware's rules

`gfart check` tests these. They come from the
[Game Frame firmware](https://github.com/Jerware/GameFrameV2):

| Rule | Why |
| --- | --- |
| Folder names have 1 to 8 characters: `a-z`, `0-9`, `_` | The firmware reads 8.3 names. |
| No `0` as the first or second character | Such folders are skipped as system folders. |
| Not the name of a stock folder (`heart`, `rain`, ...) | It would overwrite the stock art. |
| Frames are `0.bmp`, `1.bmp`, ... without gaps | Playback stops at the first missing number. |
| BMPs are uncompressed, 24- or 32-bit, at least 16×16 | Anything else is refused. Larger images pan. |
| `config.ini` lines have at most 48 characters | A longer line makes the firmware ignore the file. |
| Only `config.ini` and `*.txt` besides the frames | This project's rule; the firmware ignores other files. |

A `config.ini` is optional:

```ini
[animation]
# milliseconds per frame
hold = 100
# loop while the folder is on screen
loop = true
# play to the last frame before moving on
finish = false

# for images larger than 16x16
[translate]
# pixels per frame
moveX = 1
moveY = 0
loop = true
# start and end off screen
panoff = true
nextFolder = zug
```

Comments go on their own line. The firmware would read a comment after a
value as part of the value. No line may be longer than 48 characters, comments
included: the firmware reads lines into a 50-byte buffer and ignores the whole
file when one does not fit.

### Drawing for LEDs

Colours look different on the panel than on a screen. Saturated colours work
well. Very dark shades either disappear or come out brighter than you expect,
and black is simply off. Large white areas are dazzling and draw a lot of
current, so keep them small. The palette in `gfart/canvas.py` follows these
rules.

## Development

```sh
uv run pytest                # tests, with a coverage floor of 90 %
uv run ruff check .
uv run ruff format --check .
uv run gfart check           # every folder in art/, and the generator in step
uv run gfart preview         # after changing art
```

CI runs the same commands.

## Licence and credits

The code is under the [MIT License](LICENSE). The art is under
[CC BY 4.0](LICENSE-ART).

Game Frame is a product of LEDSEQ, and this project has no connection to it.
The stock card that `--stock` downloads comes from LEDSEQ's firmware
repositories and is not part of this one. The railway pieces show generic
trains and carry no railway company's logo or trademark.
