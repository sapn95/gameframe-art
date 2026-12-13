# gameframe-art

Pixel art for the [LEDSEQ Game Frame](https://ledseq.com), the 16×16 LED
panel that plays BMP files from an SD card. The set has Swiss trains, the Alps,
wine, beer, Christmas and New Year. `gfart` comes with it: it puts the art on a
card and keeps the card in step with this repository. Anyone can add a picture,
and everyone gets it with their next sync.

**[Open the simulator](https://sapn95.github.io/gameframe-art/)** to watch
every piece on a simulated panel, draw your own or have an AI draw one, and
download it for your card. It runs in the browser and sends nothing anywhere.

## The art

| Railway | | | | | |
| --- | --- | --- | --- | --- | --- |
| ![zug](docs/preview/zug.gif) | ![wiezug](docs/preview/wiezug.gif) | ![signal](docs/preview/signal.gif) | ![viadukt](docs/preview/viadukt.gif) | ![zugfront](docs/preview/zugfront.gif) | ![gondle](docs/preview/gondle.gif) |
| `zug` through the Alps | `wiezug` at night in the snow | `signal` stop, clear, slow | `viadukt` over a stone viaduct | `zugfront` coming at you | `gondle` a cable car |
| ![gotthard](docs/preview/gotthard.gif) | ![gueter](docs/preview/gueter.gif) | ![barriere](docs/preview/barriere.gif) | | | |
| `gotthard` from tunnel to tunnel | `gueter` a freight train by the lake | `barriere` a level crossing | | | |

| Alps | | New Year | More |
| --- | --- | --- | --- |
| ![chue](docs/preview/chue.gif) | ![alpeglue](docs/preview/alpeglue.gif) | ![fuerwerk](docs/preview/fuerwerk.gif) | ![kafi](docs/preview/kafi.gif) |
| `chue` a cow and her bell | `alpeglue` a day and a night on the peak | `fuerwerk` fireworks over the town | `kafi` coffee, written as text |

| Wine | | | Beer | | |
| --- | --- | --- | --- | --- | --- |
| ![wyglas](docs/preview/wyglas.gif) | ![truube](docs/preview/truube.gif) | ![wyprost](docs/preview/wyprost.gif) | ![bier](docs/preview/bier.gif) | ![prost](docs/preview/prost.gif) | ![flasche](docs/preview/flasche.gif) |
| `wyglas` a glass poured | `truube` grapes | `wyprost` a toast | `bier` bubbles | `prost` cheers | `flasche` a bottle pops |

| Christmas | | | | | |
| --- | --- | --- | --- | --- | --- |
| ![baum](docs/preview/baum.gif) | ![cherze](docs/preview/cherze.gif) | ![schnee](docs/preview/schnee.gif) | ![gluehwy](docs/preview/gluehwy.gif) | ![fondue](docs/preview/fondue.gif) | ![schneema](docs/preview/schneema.gif) |
| `baum` fairy lights | `cherze` Advent candles, one by one | `schnee` snowy night | `gluehwy` mulled wine | `fondue` bread in, cheese out | `schneema` a snowman waves |
| ![chlaus](docs/preview/chlaus.gif) | ![gritti](docs/preview/gritti.gif) | ![gschenk](docs/preview/gschenk.gif) | | | |
| `chlaus` Samichlaus and his donkey | `gritti` a Grittibänz bakes and waves | `gschenk` a present pops open | | | |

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

To leave out LEDSEQ's animations and keep only `00system`, add
`--system-only`. With `--only` (see below) the card then plays nothing but the
collections you chose:

```sh
uv run gfart sync /Volumes/GAMEFRAME --stock v2 --system-only --only bahn,wienacht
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

### Choose what goes on the card

Every theme is a collection: `bahn`, `alp`, `wy`, `bier`, `wienacht`,
`silvester` and `more`. [collections.ini](collections.ini) adds sets that mix
themes, such as `winter`, `advent`, `apero` and `schwiiz`. `uv run gfart list`
shows them all with their pieces.

```sh
uv run gfart sync /Volumes/GAMEFRAME --only winter,silvester
uv run gfart sync /Volumes/GAMEFRAME                # keeps to winter and silvester
uv run gfart sync /Volumes/GAMEFRAME --all          # everything again
```

`--only` also takes single folder names (`--only alp,kafi`). The card
remembers the choice in `GFART.TXT`, so a plain sync after `git pull` brings
new pieces of those collections and nothing else. Pieces outside the choice
are removed from the card; the stock art and your own folders stay.

In the simulator, the gallery's "Put together a card" box does the same
without gfart: tick collections and download them as one zip.

## Add your own

New art is welcome, and you do not need git or Python for it.

**In the simulator.** [The simulator](https://sapn95.github.io/gameframe-art/)
has a pixel editor with frames, onion skin and undo. Start from scratch or from
any piece in the gallery. "Download for the SD card" gives you a zip with the
folder for your card. "Add it to gameframe-art" copies the piece as text and
opens a GitHub form to send it in.

**With an AI.** Any AI chat can draw a piece. The simulator's "Ask an AI" tab
copies a prompt with your idea, and plays whatever comes back. The prompt is
also in [docs/ai-prompt.md](docs/ai-prompt.md), for use without the simulator.

**As text.** A piece is a plain text file: a few settings, then each frame as
16 rows of 16 characters, one character per LED. `.` is off, and every other
character is a colour from the palette. [pieces/kafi.txt](pieces/kafi.txt) is
an example:

```text
title: Coffee
hold: 260
loop: true
colors: 1=#c08040

.....G...G..G...
......G..G......
(16 rows per frame, a blank line between frames)
```

Save it as `pieces/<name>.txt`, then `uv run gfart build` turns it into
`art/<name>/`. `colors` adds colours that are not in the palette, and
`theme: alp` (or another theme) files it under that heading.

**A collection.** A new set is a section in
[collections.ini](collections.ini): a name, a title and the folders in it.
`gfart check` makes sure every folder exists.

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

**Write it as code.** Most pieces above are drawn in `gfart/pieces/*.py`,
where a little code moves the trains and the snow. `uv run gfart build` turns
them into `art/` together with `pieces/*.txt`. CI fails if `art/` and the
sources disagree.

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
uv run gfart site            # the simulator, in _site/index.html
node --test tests/js/*.test.js   # the simulator's parser against Python's
```

CI runs the same commands. Every push to `main` publishes the simulator to
GitHub Pages.

## Licence and credits

The code is under the [MIT License](LICENSE). The art is under
[CC BY 4.0](LICENSE-ART).

Game Frame is a product of LEDSEQ, and this project has no connection to it.
The stock card that `--stock` downloads comes from LEDSEQ's firmware
repositories and is not part of this one. The railway pieces show generic
trains and carry no railway company's logo or trademark.
