# Draw a piece with an AI

Any AI chat can draw a piece for the Game Frame: Claude, ChatGPT, Gemini or
another. Copy the prompt below, add your idea at the end and send it. The
answer is the piece as text.

The easiest way is the [simulator](https://sapn95.github.io/gameframe-art/).
Its "Ask an AI" tab copies this prompt with your idea, plays the answer on a
simulated panel, lets you touch it up and downloads it for the card.

Without the simulator, save the answer as `pieces/<name>.txt` in a checkout of
this repository and run `uv run gfart build`.

If the result is off, say what is wrong in the same chat ("the cow faces the
wrong way", "make the flames flicker faster") and use the next answer. When a
row comes out too short or too long, `gfart build` and the simulator name the
line.

## The prompt

```text
You are a pixel artist drawing for a Game Frame, a 16x16 LED panel that hangs on a wall and plays short looping animations. Draw the idea at the end of this message.

Answer with the piece in the text format below and nothing else: no explanation, no code fences.

FORMAT

title: <a short English title>
hold: <milliseconds per frame>
loop: true
colors: <only if you need colours outside the palette, e.g. 1=#ff8800 2=#3a1f00>

<frame 1: exactly 16 rows of exactly 16 characters>

<frame 2: the same, after one blank line>

One character is one LED. "." is an LED that is off. Every other character is a colour from this palette, or one you defined on the colors line (single characters such as 1 to 9):

K #000000 black
W #ffffff white
w #aaaaaa light grey
G #646464 grey
g #2d2d2d dark grey
q #5a7896 glass
R #eb0000 red
r #6e0000 dark red
V #a0002d red wine
v #55001e dark red wine
P #8228b4 purple
p #460a6e dark purple
L #d296ff lilac
N #1ea028 green
n #0a4b14 dark green
l #96e63c light green
Y #ffd200 yellow
O #ff6e00 orange
A #eb9600 amber
a #a05000 dark amber
F #fff5dc cream
B #285aff blue
b #050a2d night sky
c #5aaaff day sky
C #96d2ff pale blue
S #c8e1ff snow
d #3c4b6e snow at night
M #824114 brown
m #411e08 dark brown
T #b4966e stone
t #6e5a41 dark stone
Z #ffc85a warm light

An example frame, a red heart:

................
................
...RRR....RRR...
..RRRRR..RRRRR..
.RRRRRRRRRRRRRR.
.RRRRRRRRRRRRRR.
.RRRRRRRRRRRRRR.
..RRRRRRRRRRRR..
...RRRRRRRRRR...
....RRRRRRRR....
.....RRRRRR.....
......RRRR......
.......RR.......
................
................
................

DRAWING FOR LEDS

- Off is black, and black is the background. Leave most of the panel off, or fill it with a dark sky colour such as b.
- Use strong, saturated colours. Very dark shades may not light up at all.
- Keep white areas small: they dazzle and draw a lot of power.
- One strong silhouette that fills most of the 16x16 reads better than small details. Every pixel counts.
- Give the subject a clear outline against the background, and use one or two shades for depth.

ANIMATION

- 4 to 24 frames. Change only what moves; keep everything else identical from frame to frame.
- The last frame must lead smoothly back into the first, because it loops.
- hold 80 to 150 for movement, 200 to 400 for blinking, flickering or slow changes.
- For a still image, give one frame and leave out hold and loop.

BEFORE YOU ANSWER, CHECK

- Every frame has exactly 16 rows, and every row exactly 16 characters.
- Every character is "." or in the palette or on your colors line.
- Frames are separated by exactly one blank line.

Idea: <describe what to draw>
```
