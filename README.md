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
| ![train](docs/preview/train.gif) | ![wintrain](docs/preview/wintrain.gif) | ![signal](docs/preview/signal.gif) | ![viaduct](docs/preview/viaduct.gif) | ![oncoming](docs/preview/oncoming.gif) | ![gondola](docs/preview/gondola.gif) |
| `train` through the Alps | `wintrain` at night in the snow | `signal` stop, clear, slow | `viaduct` over a stone viaduct | `oncoming` coming at you | `gondola` a cable car |
| ![tunnels](docs/preview/tunnels.gif) | ![freight](docs/preview/freight.gif) | ![crossing](docs/preview/crossing.gif) | ![steam](docs/preview/steam.gif) | ![snowplow](docs/preview/snowplow.gif) | ![station](docs/preview/station.gif) |
| `tunnels` from tunnel to tunnel | `freight` a freight train by the lake | `crossing` a level crossing | `steam` a steam train in the hills | `snowplow` a rotary plough clears the line | `station` a night train stops |
| ![sbb](docs/preview/sbb.gif) | | | | | |
| `sbb` the SBB logo (see Trademarks) | | | | | |

| Alps | | New Year | More | | |
| --- | --- | --- | --- | --- | --- |
| ![cow](docs/preview/cow.gif) | ![alpglow](docs/preview/alpglow.gif) | ![rockets](docs/preview/rockets.gif) | ![cafe](docs/preview/cafe.gif) | ![sigma](docs/preview/sigma.gif) | |
| `cow` a cow and her bell | `alpglow` a day and a night on the peak | `rockets` fireworks over the town | `cafe` coffee, written as text | `sigma` the letter, written | |

| Wine | | | Beer | | |
| --- | --- | --- | --- | --- | --- |
| ![wineglas](docs/preview/wineglas.gif) | ![grapes](docs/preview/grapes.gif) | ![toast](docs/preview/toast.gif) | ![pint](docs/preview/pint.gif) | ![cheers](docs/preview/cheers.gif) | ![bottle](docs/preview/bottle.gif) |
| `wineglas` a glass poured | `grapes` grapes | `toast` a toast | `pint` bubbles | `cheers` cheers | `bottle` a bottle pops |

| Christmas | | | | | |
| --- | --- | --- | --- | --- | --- |
| ![tree](docs/preview/tree.gif) | ![wreath](docs/preview/wreath.gif) | ![snow](docs/preview/snow.gif) | ![mulled](docs/preview/mulled.gif) | ![fondue](docs/preview/fondue.gif) | ![raclette](docs/preview/raclette.gif) |
| `tree` fairy lights | `wreath` Advent candles, one by one | `snow` snowy night | `mulled` mulled wine | `fondue` bread in, cheese out | `raclette` melted and scraped |
| ![snowman](docs/preview/snowman.gif) | ![nicholas](docs/preview/nicholas.gif) | ![angel](docs/preview/angel.gif) | ![breadman](docs/preview/breadman.gif) | ![present](docs/preview/present.gif) | ![comet](docs/preview/comet.gif) |
| `snowman` a snowman waves | `nicholas` Samichlaus and his donkey | `angel` an angel beats its wings | `breadman` a Grittibänz bakes and waves | `present` a present pops open | `comet` the Christmas star |
| ![cookies](docs/preview/cookies.gif) | ![sledding](docs/preview/sledding.gif) | ![calendar](docs/preview/calendar.gif) | | | |
| `cookies` Christmas biscuits | `sledding` down the hill | `calendar` an Advent calendar | | | |

Each name is also the piece's folder on the card. On a card synced before
the pieces had English names (`zug`, `chlaus`, ...), the next sync removes the
old folders and writes the new ones. A card synced with `--only` needs its
choice once more in the new names, such as `--only railway,christmas`.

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

It refuses the disk macOS started from and any disk that macOS reports as
neither removable, ejectable nor external, and it erases only when `--confirm`
repeats the disk it named. An external hard disk or SSD passes that test just
as a card reader does, so read the size and the media name in the first line
before you confirm. On Linux, use `mkfs.vfat -F 32` on the card's partition.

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
uv run gfart sync /Volumes/GAMEFRAME --stock v2 --system-only --only railway,christmas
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

Every theme is a collection: `railway`, `alps`, `wine`, `beer`, `christmas`,
`newyear` and `more`. [collections.ini](collections.ini) adds sets that mix
themes, such as `winter`, `advent`, `apero` and `swiss`. `uv run gfart list`
shows them all with their pieces.

```sh
uv run gfart sync /Volumes/GAMEFRAME --only winter,newyear
uv run gfart sync /Volumes/GAMEFRAME                # keeps to winter and newyear
uv run gfart sync /Volumes/GAMEFRAME --all          # everything again
```

`--only` also takes single folder names (`--only alps,cafe`). The card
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
character is a colour from the palette. [pieces/cafe.txt](pieces/cafe.txt) is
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
`theme: alps` (or another theme) files it under that heading.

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
nextFolder = train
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

## Trademarks

The SBB logo in `sbb` is a registered trademark of SBB AG (Swiss Federal
Railways). The CC BY 4.0 licence of the other art does not cover it, and SBB's
own rules for its logo apply. No other company's logo or design is drawn.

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
repositories and is not part of this one. Apart from `sbb` (see Trademarks),
the railway pieces show generic trains and carry no railway company's logo.
