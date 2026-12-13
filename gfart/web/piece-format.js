/*
 * The piece text format, and the card files, in the browser.
 *
 * gfart/textart.py reads and writes the same format in Python, and
 * gfart/bmp.py writes the same BMPs. tests/js/format.test.js checks that both
 * sides agree on every piece in pieces/.
 */
(function (root) {
  "use strict";

  const SIZE = 16;
  const PIXELS = SIZE * SIZE;
  const MAX_FRAMES = 1000;
  const MAX_HOLD = 60000;
  const SETTINGS = ["name", "title", "theme", "hold", "loop", "finish", "colors"];
  const ALIASES = { colours: "colors", palette: "colors", speed: "hold" };
  // Neither "=" nor ":" is here: a row must never look like a setting.
  const SPARE = "123456789DEHIJQUXefhijkosuxyz*+@%&$!?~^<>/";
  const SETTING = /^([A-Za-z]+)\s*[:=]\s*(.*)$/;
  const LABEL = /^(frame|f)\s*\p{Nd}*\s*[:.)]?$/iu; // \p{Nd}: any digit, as Python's \d
  // One printable ASCII character per colour, so that Python and the browser
  // count the pixels of a row alike.
  const COLOUR = /([!-~])\s*=\s*#?([0-9a-fA-F]{6})\b/g;
  const TRUE = { true: true, yes: true, 1: true, false: false, no: false, 0: false };
  const INI_COMMENT = "# Made with gameframe-art";

  const has = (object, key) => Object.prototype.hasOwnProperty.call(object, key);

  // A row as written, with spaces between its pixels taken out, or null for
  // a line of prose ("Here is your piece:") that a chat answer added.
  function row(line) {
    const parts = line.split(/\s+/);
    if (parts.length === 1) return line;
    if (parts.every((p) => p.length === 1)) return parts.join("");
    return null;
  }

  class TextArtError extends Error {
    constructor(errors) {
      super(errors.join("; "));
      this.errors = errors;
    }
  }

  /** Read a piece; palette maps a character to 0xRRGGBB. */
  function parse(text, palette) {
    const piece = { name: "", title: "", theme: "", hold: null, loop: true, finish: false, colours: {}, frames: [] };
    const errors = [];
    const blocks = [];
    let block = [];
    let tooMany = false;
    const endBlock = () => {
      // Past the limit the frames are not even kept: a huge paste must not
      // build them all before it is refused.
      if (block.length && blocks.length < MAX_FRAMES) blocks.push(block);
      else if (block.length) tooMany = true;
      block = [];
    };
    const setting = (n, key, raw) => {
      const value = raw.trim();
      if (key === "name" || key === "title" || key === "theme") {
        piece[key] = value;
      } else if (key === "hold") {
        if (!/^\d{1,6}$/.test(value) || Number(value) > MAX_HOLD) {
          errors.push(`line ${n}: hold must be a number of milliseconds up to ${MAX_HOLD}`);
        } else {
          piece.hold = Number(value);
        }
      } else if (key === "loop" || key === "finish") {
        if (!has(TRUE, value.toLowerCase())) errors.push(`line ${n}: ${key} must be true or false`);
        else piece[key] = TRUE[value.toLowerCase()];
      } else {
        const found = [...value.matchAll(COLOUR)];
        const rest = value.replace(COLOUR, "").replace(/[\s,;]/g, "");
        if (!found.length || rest) errors.push(`line ${n}: colors needs entries like 1=#ff8800, and nothing else`);
        for (const [, char, code] of found) {
          if (".#:=`".includes(char)) errors.push(`line ${n}: '${char}' cannot name a colour`);
          else piece.colours[char] = parseInt(code, 16);
        }
      }
    };

    const lines = text.split(/\r\n|[\n\v\f\r\x1c-\x1e\x85\u2028\u2029]/); // as Python's splitlines()
    // When the answer has code fences, only what is inside them counts.
    const fenced = lines.some((l) => l.trim().startsWith("```"));
    let inside = false;
    lines.forEach((raw, i) => {
      const n = i + 1;
      const line = raw.trim();
      if (line.startsWith("```")) inside = !inside;
      else if (fenced && !inside) return undefined; // prose around a fenced answer
      // A 16-character line is a row even if it reads like "f111...".
      if (!line || line.startsWith("```") || (line.length !== SIZE && LABEL.test(line))) return endBlock();
      if (line.startsWith("#")) return undefined;
      const match = SETTING.exec(line);
      if (match) {
        let key = match[1].toLowerCase();
        key = ALIASES[key] || key;
        if (SETTINGS.includes(key)) {
          endBlock();
          setting(n, key, match[2]);
        } else {
          // Prose with a label, such as "Note: I used warm colours.", is no setting.
          if (!match[2].trim().includes(" ")) errors.push(`line ${n}: unknown setting '${match[1]}'`);
        }
        return undefined;
      }
      let pixels = row(line);
      if (pixels !== null && (block.length === 0 || block.length === SIZE) && pixels.length !== SIZE) {
        // A short remark before or after a frame, such as "Sure!", is prose;
        // a row that is mostly pixels, such as "................X", is a row
        // of the wrong width and gets its error.
        const known = (c) => c === "." || has(palette, c) || has(piece.colours, c);
        if ([...pixels].filter(known).length * 4 < pixels.length * 3) pixels = null;
      }
      if (pixels !== null) block.push([n, pixels]);
      return undefined;
    });
    endBlock();

    const colours = { ...palette, ...piece.colours };
    for (const rows of blocks) {
      if (rows.length !== SIZE) {
        errors.push(`line ${rows[0][0]}: this frame has ${rows.length} rows; a frame needs ${SIZE}`);
        continue;
      }
      const frame = new Array(PIXELS).fill(0);
      let ok = true;
      rows.forEach(([n, line], y) => {
        if (line.length !== SIZE) {
          errors.push(`line ${n}: ${line.length} pixels; a row needs ${SIZE}`);
          ok = false;
          return;
        }
        for (let x = 0; x < SIZE; x++) {
          const char = line[x];
          if (char === ".") continue;
          if (!has(colours, char)) {
            errors.push(`line ${n}: '${char}' is neither in the palette nor on the colors line`);
            ok = false;
            break;
          }
          frame[y * SIZE + x] = colours[char];
        }
      });
      if (ok) piece.frames.push(frame);
    }
    if (!blocks.length && !errors.length) errors.push(`no frames: a frame is ${SIZE} rows of ${SIZE} characters`);
    if (tooMany) errors.push(`more than ${MAX_FRAMES} frames; ${MAX_FRAMES} at most`);
    if (errors.length) throw new TextArtError(errors);
    return piece;
  }

  const hex = (c) => c.toString(16).padStart(6, "0");

  /** The text of a piece; colours outside the palette go on a colors line. */
  function dump(piece, palette) {
    if (piece.frames.length > MAX_FRAMES) {
      throw new Error(`${piece.frames.length} frames; the text format takes ${MAX_FRAMES} at most`);
    }
    const names = new Map([[0, "."]]);
    for (const [char, c] of Object.entries(palette)) if (!names.has(c)) names.set(c, char);
    const spare = [...SPARE].filter((c) => !has(palette, c));
    const extra = new Map();
    const body = piece.frames.map((frame) => {
      const rows = [];
      for (let y = 0; y < SIZE; y++) {
        let line = "";
        for (let x = 0; x < SIZE; x++) {
          const c = frame[y * SIZE + x];
          if (!names.has(c) && !extra.has(c)) {
            if (extra.size >= spare.length) throw new Error(`more than ${spare.length} colours outside the palette`);
            extra.set(c, spare[extra.size]);
          }
          line += names.get(c) || extra.get(c);
        }
        rows.push(line);
      }
      return rows.join("\n");
    });
    const head = [];
    for (const key of ["name", "title", "theme"]) if (piece[key]) head.push(`${key}: ${piece[key]}`);
    const many = piece.frames.length > 1;
    const hold = piece.hold === null || piece.hold === undefined ? null : piece.hold;
    if (hold !== null && hold > MAX_HOLD) throw new Error(`hold ${hold} is more than the text format takes (${MAX_HOLD} ms)`);
    if (many || hold !== null) head.push(`hold: ${hold === null ? 100 : hold}`);
    if (many || !piece.loop) head.push(`loop: ${piece.loop ? "true" : "false"}`);
    if (piece.finish) head.push("finish: true");
    if (extra.size) head.push("colors: " + [...extra].map(([c, char]) => `${char}=#${hex(c)}`).join(" "));
    return head.join("\n") + "\n\n" + body.join("\n\n") + "\n";
  }

  /** A frame as the 24-bit BMP gfart/bmp.py writes, byte for byte. */
  function bmp(frame) {
    const rowSize = SIZE * 3;
    const size = 54 + rowSize * SIZE;
    const view = new DataView(new ArrayBuffer(size));
    view.setUint8(0, 0x42);
    view.setUint8(1, 0x4d);
    view.setUint32(2, size, true);
    view.setUint32(10, 54, true);
    view.setUint32(14, 40, true);
    view.setInt32(18, SIZE, true);
    view.setInt32(22, SIZE, true);
    view.setUint16(26, 1, true);
    view.setUint16(28, 24, true);
    view.setUint32(34, rowSize * SIZE, true);
    view.setInt32(38, 2835, true);
    view.setInt32(42, 2835, true);
    let o = 54;
    for (let y = SIZE - 1; y >= 0; y--) {
      for (let x = 0; x < SIZE; x++) {
        const c = frame[y * SIZE + x];
        view.setUint8(o++, c & 255);
        view.setUint8(o++, (c >> 8) & 255);
        view.setUint8(o++, (c >> 16) & 255);
      }
    }
    return new Uint8Array(view.buffer);
  }

  /** The folder's config.ini, as gfart writes it; null for a still image. */
  function configIni(piece) {
    if (piece.frames.length === 1) return null;
    const hold = piece.hold === null || piece.hold === undefined ? 100 : piece.hold;
    return [
      INI_COMMENT,
      "[animation]",
      `hold = ${hold}`,
      `loop = ${piece.loop ? "true" : "false"}`,
      `finish = ${piece.finish ? "true" : "false"}`,
      "",
    ].join("\n");
  }

  const CRC = (() => {
    const table = new Uint32Array(256);
    for (let n = 0; n < 256; n++) {
      let c = n;
      for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
      table[n] = c >>> 0;
    }
    return table;
  })();

  function crc32(bytes) {
    let c = 0xffffffff;
    for (const b of bytes) c = CRC[(c ^ b) & 0xff] ^ (c >>> 8);
    return (c ^ 0xffffffff) >>> 0;
  }

  /** A stored (uncompressed) ZIP of [{name, data: Uint8Array}], as bytes. */
  function zip(files) {
    const encoder = new TextEncoder();
    const parts = [];
    const central = [];
    let offset = 0;
    const DOS_DATE = 0x21; // 1980-01-01: the files carry no meaningful date
    for (const file of files) {
      const name = encoder.encode(file.name);
      const crc = crc32(file.data);
      const local = new DataView(new ArrayBuffer(30));
      local.setUint32(0, 0x04034b50, true);
      local.setUint16(4, 20, true);
      local.setUint16(12, DOS_DATE, true);
      local.setUint32(14, crc, true);
      local.setUint32(18, file.data.length, true);
      local.setUint32(22, file.data.length, true);
      local.setUint16(26, name.length, true);
      parts.push(new Uint8Array(local.buffer), name, file.data);
      const entry = new DataView(new ArrayBuffer(46));
      entry.setUint32(0, 0x02014b50, true);
      entry.setUint16(4, 20, true);
      entry.setUint16(6, 20, true);
      entry.setUint16(14, DOS_DATE, true);
      entry.setUint32(16, crc, true);
      entry.setUint32(20, file.data.length, true);
      entry.setUint32(24, file.data.length, true);
      entry.setUint16(28, name.length, true);
      entry.setUint32(42, offset, true);
      central.push(new Uint8Array(entry.buffer), name);
      offset += 30 + name.length + file.data.length;
    }
    const size = central.reduce((sum, part) => sum + part.length, 0);
    const end = new DataView(new ArrayBuffer(22));
    end.setUint32(0, 0x06054b50, true);
    end.setUint16(8, files.length, true);
    end.setUint16(10, files.length, true);
    end.setUint32(12, size, true);
    end.setUint32(16, offset, true);
    const all = [...parts, ...central, new Uint8Array(end.buffer)];
    const out = new Uint8Array(all.reduce((sum, part) => sum + part.length, 0));
    let at = 0;
    for (const part of all) {
      out.set(part, at);
      at += part.length;
    }
    return out;
  }

  /** What is wrong with a folder name; rules as in gfart/layout.py. */
  function checkName(name, stock) {
    const errors = [];
    if (!/^[a-z0-9_]{1,8}$/.test(name)) errors.push("1 to 8 characters: a-z, 0-9 or _");
    else if (name.slice(0, 2).includes("0")) errors.push("no 0 as the first or second character (the frame skips those)");
    if (stock.includes(name)) errors.push("taken by a folder on the stock LEDSEQ card");
    return errors;
  }

  /**
   * A config.ini with new [animation] values, every other line kept: the
   * original file of a panning piece, after a change of hold, loop or finish.
   */
  function patchIni(text, changes) {
    const eol = text && text.includes("\r\n") ? "\r\n" : "\n";
    const lines = text ? text.replace(/(\r?\n)+$/, "").split(/\r?\n/) : [];
    let start = lines.findIndex((l) => /^\s*\[animation\]\s*([#;].*)?$/.test(l));
    if (start < 0) {
      if (lines.length) lines.push("");
      lines.push("[animation]");
      start = lines.length - 1;
    }
    let end = start + 1;
    while (end < lines.length && !/^\s*\[/.test(lines[end])) end++;
    while (end > start + 1 && !lines[end - 1].trim()) end--; // before the blank lines
    // Keep the indentation the section's options have.
    const first = lines.slice(start + 1, end).find((l) => l.trim());
    const indent = first ? /^\s*/.exec(first)[0] : "";
    for (const [key, value] of Object.entries(changes)) {
      const at = lines.findIndex((l, i) => i > start && i < end && new RegExp(`^\\s*${key}\\s*[=:]`, "i").test(l));
      if (at >= 0) lines[at] = /^\s*/.exec(lines[at])[0] + `${key} = ${value}`;
      else lines.splice(end++, 0, `${indent}${key} = ${value}`);
    }
    return lines.join(eol) + eol;
  }

  /** The files of a card folder: name/0.bmp ... and config.ini. */
  function cardFiles(piece, name) {
    const files = piece.frames.map((frame, i) => ({ name: `${name}/${i}.bmp`, data: bmp(frame) }));
    const ini = configIni(piece);
    if (ini !== null) files.push({ name: `${name}/config.ini`, data: new TextEncoder().encode(ini) });
    return files;
  }

  const api = { SIZE, MAX_FRAMES, TextArtError, parse, dump, bmp, configIni, crc32, zip, checkName, cardFiles, patchIni };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.PieceFormat = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
