// The browser side of the piece format against the Python side.
//
// Run after `gfart site`: the built page carries the palette and every piece
// as Python wrote it, and art/ has the BMPs. Both must match what
// gfart/web/piece-format.js makes of the same input.
"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const PF = require("../../gfart/web/piece-format.js");

const ROOT = path.resolve(__dirname, "..", "..");
const SITE = process.env.SITE || path.join(ROOT, "_site", "index.html");
const html = fs.readFileSync(SITE, "utf8");
const DATA = JSON.parse(html.match(/<script id="data" type="application\/json">([\s\S]*?)<\/script>/)[1]);
const PALETTE = Object.fromEntries(DATA.palette.map((p) => [p.char, parseInt(p.hex, 16)]));
const ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

function frames(piece) {
  const colours = piece.colors.map((h) => parseInt(h, 16));
  return piece.frames.map((s) =>
    Array.from({ length: 256 }, (_, i) => {
      let k = 0;
      for (let d = 0; d < piece.width; d++) k = k * 64 + ALPHABET.indexOf(s[i * piece.width + d]);
      return colours[k];
    }),
  );
}
const BY_NAME = Object.fromEntries(DATA.pieces.map((p) => [p.name, p]));
const TEXT = fs.readdirSync(path.join(ROOT, "pieces")).filter((f) => f.endsWith(".txt"));

test("there is at least one text piece to compare", () => {
  assert.ok(TEXT.length > 0);
});

for (const file of TEXT) {
  const name = file.slice(0, -4);
  test(`${file}: same frames, BMPs and config.ini as Python`, () => {
    const piece = PF.parse(fs.readFileSync(path.join(ROOT, "pieces", file), "utf8"), PALETTE);
    assert.deepEqual(piece.frames, frames(BY_NAME[name]));
    piece.frames.forEach((f, i) => {
      assert.deepEqual(Buffer.from(PF.bmp(f)), fs.readFileSync(path.join(ROOT, "art", name, `${i}.bmp`)));
    });
    const ini = path.join(ROOT, "art", name, "config.ini");
    assert.equal(PF.configIni(piece), fs.existsSync(ini) ? fs.readFileSync(ini, "utf8") : null);
  });
}

test("every piece survives dump and parse, or says why not", () => {
  let checked = 0;
  for (const p of DATA.pieces) {
    const piece = { ...p, frames: frames(p) };
    let text;
    try {
      text = PF.dump(piece, PALETTE);
    } catch (error) {
      assert.match(error.message, /colours outside the palette/);
      continue;
    }
    const back = PF.parse(text, PALETTE);
    assert.deepEqual(back.frames, piece.frames, p.name);
    assert.equal(back.title, p.title);
    checked++;
  }
  assert.ok(checked > DATA.pieces.length / 2);
});

test("chat answers: fences, labels, prose, comments and spaced pixels", () => {
  const row = (c) => c.repeat(16);
  const frame = (c) => [row("."), row(c), ...Array(14).fill(row("."))].join("\n");
  const text = [
    "Here is your piece:",
    "```",
    "Title: Test",
    "Speed: 150",
    "colours: 1 = #112233",
    "# a comment",
    "Frame 1:",
    frame("R"),
    "",
    "frame 2",
    frame("1").replace(row("1"), "1 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1"),
    "```",
    "Enjoy the animation!",
  ].join("\n");
  const piece = PF.parse(text, PALETTE);
  assert.equal(piece.title, "Test");
  assert.equal(piece.hold, 150);
  assert.equal(piece.frames.length, 2);
  assert.equal(piece.frames[0][16], PALETTE.R);
  assert.equal(piece.frames[1][31], 0x112233);
});

test("a full row that reads like a label stays a row", () => {
  const rows = ["f111111111111111", ...Array(15).fill("................")];
  const piece = PF.parse("colors: f=#ff0000 1=#00ff00\n" + rows.join("\n"), PALETTE);
  assert.equal(piece.frames.length, 1);
  assert.equal(piece.frames[0][0], 0xff0000);
});

test("errors name their line", () => {
  const bad = ["hold: soon", "mood: happy", "colors: none", "................", "...RRR..", "X...............", ...Array(13).fill("................")];
  assert.throws(
    () => PF.parse(bad.join("\n"), PALETTE),
    (error) => {
      assert.deepEqual(error.errors, [
        "line 1: hold must be a number of milliseconds up to 60000",
        "line 2: unknown setting 'mood'",
        "line 3: colors needs entries like 1=#ff8800, and nothing else",
        "line 5: 8 pixels; a row needs 16",
        "line 6: 'X' is neither in the palette nor on the colors line",
      ]);
      return true;
    },
  );
  assert.throws(() => PF.parse("title: empty", PALETTE), /no frames/);
  assert.throws(() => PF.parse("................\n".repeat(3), PALETTE), /line 1: this frame has 3 rows/);
});

test("crc32 and zip", () => {
  assert.equal(PF.crc32(new TextEncoder().encode("123456789")), 0xcbf43926);
  const files = [
    { name: "a/0.bmp", data: new Uint8Array([1, 2, 3]) },
    { name: "a/config.ini", data: new TextEncoder().encode("[animation]\n") },
  ];
  const bytes = Buffer.from(PF.zip(files));
  assert.equal(bytes.readUInt32LE(0), 0x04034b50);
  const end = bytes.length - 22;
  assert.equal(bytes.readUInt32LE(end), 0x06054b50);
  assert.equal(bytes.readUInt16LE(end + 10), 2);
  let at = bytes.readUInt32LE(end + 16);
  for (const file of files) {
    assert.equal(bytes.readUInt32LE(at), 0x02014b50);
    assert.equal(bytes.readUInt32LE(at + 16), PF.crc32(file.data));
    const length = bytes.readUInt16LE(at + 28);
    assert.equal(bytes.toString("utf8", at + 46, at + 46 + length), file.name);
    at += 46 + length;
  }
});

test("folder names follow the firmware's rules", () => {
  assert.deepEqual(PF.checkName("fondue", DATA.stock), []);
  assert.equal(PF.checkName("Fondue", DATA.stock).length, 1);
  assert.equal(PF.checkName("toolongname", DATA.stock).length, 1);
  assert.equal(PF.checkName("a0", DATA.stock).length, 1);
  assert.deepEqual(PF.checkName("heart", DATA.stock), ["taken by a folder on the stock LEDSEQ card"]);
});

test("prose around a fenced answer is ignored, still images keep their settings", () => {
  const frame = Array(16).fill("................").join("\n");
  const piece = PF.parse("Sure:\n```\n" + frame + "\n```\nEnjoy!", PALETTE);
  assert.equal(piece.frames.length, 1);
  const still = { frames: piece.frames, hold: 2000, loop: false, finish: true };
  const back = PF.parse(PF.dump(still, PALETTE), PALETTE);
  assert.deepEqual([back.hold, back.loop, back.finish], [2000, false, true]);
  const many = { frames: Array(PF.MAX_FRAMES + 1).fill(piece.frames[0]) };
  assert.throws(() => PF.dump(many, PALETTE), /at most/);
});

test("a backtick cannot name a colour", () => {
  const frame = Array(16).fill("................").join("\n");
  assert.throws(() => PF.parse("colors: `=#ff0000\n" + frame, PALETTE), /cannot name a colour/);
});

test("review cases: colour lines, long holds, short remarks", () => {
  const frame = Array(16).fill("................").join("\n");
  assert.throws(() => PF.parse("colors: 1=#112233 2=#abcdeg\n" + frame, PALETTE), /and nothing else/);
  assert.throws(() => PF.parse("hold: " + "9".repeat(5000) + "\n" + frame, PALETTE), /hold must be/);
  assert.equal(PF.parse("Sure!\n" + frame, PALETTE).frames.length, 1);
  const short = ["R".repeat(15), ...Array(15).fill(".".repeat(16))].join("\n");
  assert.throws(() => PF.parse(short, PALETTE), /15 pixels/);
});

test("patchIni changes [animation] values and keeps every other line", () => {
  const ini = "# pans\r\n[translate]\r\nmoveX = 16\r\n\r\n[animation]\r\nhold = 90\r\nloop = true\r\n\r\n";
  assert.equal(
    PF.patchIni(ini, { hold: "200", finish: "true" }),
    "# pans\r\n[translate]\r\nmoveX = 16\r\n\r\n[animation]\r\nhold = 200\r\nloop = true\r\nfinish = true\r\n",
  );
  assert.equal(PF.patchIni("[translate]\nmoveX = 16\n", { loop: "false" }), "[translate]\nmoveX = 16\n\n[animation]\nloop = false\n");
  assert.equal(PF.patchIni("", { hold: "120" }), "[animation]\nhold = 120\n");
  assert.equal(PF.patchIni("[animation]\nHold = 90\n[translate]\nhold = 5\n", { hold: "200" }), "[animation]\nhold = 200\n[translate]\nhold = 5\n");
});

test("a label in prose is no setting, a lone unknown key is", () => {
  const frame = Array(16).fill("................").join("\n");
  assert.equal(PF.parse("Note: I used warm colours.\n" + frame, PALETTE).frames.length, 1);
  assert.throws(() => PF.parse("hodl: 200\n" + frame, PALETTE), /unknown setting 'hodl'/);
});

test("a sign-off right after a frame is prose", () => {
  const frame = Array(16).fill("................").join("\n");
  assert.equal(PF.parse(frame + "\nThanks!", PALETTE).frames.length, 1);
});

test("review round ten: CR line ends, pixel-like rows, colon settings, long holds", () => {
  const rows = Array(16).fill("................");
  assert.equal(PF.parse(rows.join("\r"), PALETTE).frames.length, 1);
  assert.throws(() => PF.parse("................X\n" + rows.join("\n"), PALETTE), /line 1: this frame has 17 rows/);
  for (const remark of ["Sure!", "Thanks!", "Enjoy..."]) {
    assert.equal(PF.parse(remark + "\n" + rows.join("\n") + "\n" + remark, PALETTE).frames.length, 1);
  }
  assert.equal(PF.patchIni("[animation]\nhold: 90\n", { hold: "200" }), "[animation]\nhold = 200\n");
  const frame = Array(256).fill(0);
  assert.throws(() => PF.dump({ name: "x", hold: 60001, loop: true, frames: [frame, frame] }, PALETTE), /more than the text format takes/);
});

test("review round eleven: Unicode line ends, a commented section header", () => {
  assert.equal(PF.parse(Array(16).fill("................").join("\u2028"), PALETTE).frames.length, 1);
  assert.equal(PF.patchIni("[animation] # timing\nhold = 80\n", { hold: "120" }), "[animation] # timing\nhold = 120\n");
});

test("review round twelve: indented options, Unicode frame labels", () => {
  assert.equal(PF.patchIni("[animation]\n  hold = 100\n  loop = false\n", { hold: "200", finish: "true" }), "[animation]\n  hold = 200\n  loop = false\n  finish = true\n");
  const rows = Array(16).fill("................").join("\n");
  assert.equal(PF.parse(rows + "\nFrame \u0662\n" + rows, PALETTE).frames.length, 2);
});
