/*
 * The simulator: the LED panel, the gallery, the editor and the downloads.
 *
 * Plain JavaScript without a build step or a library, so the page is one
 * file that works offline. Frames are arrays of 256 numbers, 0xRRGGBB, row by
 * row from the top left; 0 is an LED that is off.
 */
(function () {
  "use strict";

  const DATA = JSON.parse(document.getElementById("data").textContent);
  const PF = window.PieceFormat;
  const SIZE = PF.SIZE;
  const PIXELS = SIZE * SIZE;
  const STORE = "gameframe-art:work";
  const SET_STORE = "gameframe-art:collections";
  const ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  const CODE = Object.fromEntries([...ALPHABET].map((c, i) => [c, i]));
  const PALETTE = Object.fromEntries(DATA.palette.map((p) => [p.char, parseInt(p.hex, 16)]));
  const REDUCED = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const $ = (id) => document.getElementById(id);
  const blank = () => new Array(PIXELS).fill(0);
  const rgb = (c) => [(c >> 16) & 255, (c >> 8) & 255, c & 255];
  const css = (c) => "#" + c.toString(16).padStart(6, "0");

  function decode(p) {
    const colours = p.colors.map((h) => parseInt(h, 16));
    const frames = p.frames.map((s) => {
      const f = new Array(PIXELS);
      for (let i = 0; i < PIXELS; i++) {
        let k = 0;
        for (let d = 0; d < p.width; d++) k = k * ALPHABET.length + CODE[s[i * p.width + d]];
        f[i] = colours[k];
      }
      return f;
    });
    const piece = { name: p.name, title: p.title, theme: p.theme, hold: p.hold, loop: p.loop, finish: p.finish, frames };
    if (p.raw) piece.raw = p.raw;
    return piece;
  }
  const LIBRARY = DATA.pieces.map(decode);
  const TAKEN = new Set(LIBRARY.map((p) => p.name));

  // ---- the piece being shown and edited ----------------------------------

  const work = { name: "", title: "", theme: "", hold: null, loop: true, finish: false, frames: [blank()] };
  let current = 0;
  let source = null; // the library piece shown, until the first edit
  // The gallery piece whose original card files still match the drawing:
  // a rename, a new title or new settings keep them, a pixel edit does not.
  let origin = null;
  // The credits.txt (base64) of the gallery piece the drawing started from:
  // unlike origin it stays through edits, since the author is still owed it.
  let credit = null;
  let dirty = false;
  let playing = false;
  let timer = null;
  let tool = "pen";
  let colour = PALETTE.R;
  let onion = false;
  let brightness = 1;
  let hover = null;
  const undoStack = [];
  const redoStack = [];

  // A fingerprint of a gallery piece's original files (FNV-1a), so a saved
  // drawing only gets them back while the site still has the same ones.
  function rawId(piece) {
    if (!piece.rawId) {
      let h = 0x811c9dc5;
      for (const [file, b64] of Object.entries(piece.raw).sort(([a], [b]) => (a < b ? -1 : 1))) {
        const text = file + "\n" + b64 + "\n";
        for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 0x01000193) >>> 0;
      }
      piece.rawId = h.toString(16);
    }
    return piece.rawId;
  }
  function snapshot() {
    return JSON.stringify({ ...work, current, credit, origin: origin ? { name: origin.name, id: rawId(origin) } : null });
  }
  function restore(text) {
    const s = JSON.parse(text);
    Object.assign(work, {
      name: s.name,
      title: s.title,
      theme: s.theme || "",
      hold: s.hold ?? null,
      loop: s.loop,
      finish: s.finish,
      frames: s.frames,
    });
    current = Math.min(s.current, work.frames.length - 1);
    credit = s.credit || null;
    // Only while the gallery piece still has the same files: the site may
    // have changed them since the drawing was saved. Returns the name of a
    // piece whose files changed, for a reload to say so.
    const saved = s.origin && typeof s.origin === "object" ? s.origin : null;
    const candidate = saved && LIBRARY.find((p) => p.raw && p.name === saved.name);
    origin = candidate && rawId(candidate) === saved.id ? candidate : null;
    return candidate && !origin ? candidate.name : null;
  }
  // After undo, redo, a reload or a change of hold, loop or finish: the
  // original files stay (their config.ini gets the new settings).
  function restored() {
    const kept = origin;
    edited();
    origin = kept;
  }
  // At most 200 steps and about 64 MB of text: a 1000-frame piece is big.
  const UNDO_BUDGET = 64e6;
  function remember() {
    undoStack.push(snapshot());
    let size = undoStack.reduce((sum, s) => sum + s.length, 0);
    while (undoStack.length > 1 && (undoStack.length > 200 || size > UNDO_BUDGET)) size -= undoStack.shift().length;
    redoStack.length = 0;
  }
  // oneFrame: only the current frame changed, so the strip keeps its other
  // thumbnails (a 1000-frame piece would otherwise redraw them all per click).
  function edited(oneFrame) {
    dirty = true;
    source = null;
    origin = null;
    unlink();
    save();
    render(false, oneFrame);
  }
  // Once edited, the drawing is no longer the gallery piece in the URL; a
  // reload must bring back the drawing, not the original.
  function unlink() {
    if (location.hash) history.replaceState(null, "", location.pathname + location.search);
  }
  // A cheaper edited() for the middle of a stroke: the panel and one thumbnail.
  function touched() {
    dirty = true;
    source = null;
    origin = null;
    unlink();
    save();
    drawPanel();
    refreshThumb();
  }
  function refreshThumb() {
    const strip = $("strip");
    if (strip.children.length !== work.frames.length) return renderStrip();
    thumb(strip.children[current].querySelector("canvas"), work.frames[current]);
    return highlightStrip();
  }
  function undo() {
    if (!undoStack.length) return;
    if (playing) stop();
    redoStack.push(snapshot());
    restore(undoStack.pop());
    restored();
  }
  function redo() {
    if (!redoStack.length) return;
    if (playing) stop();
    undoStack.push(snapshot());
    restore(redoStack.pop());
    restored();
  }

  let saveTimer = null;
  function write() {
    saveTimer = null;
    let kept = true;
    try {
      localStorage.setItem(STORE, snapshot());
    } catch {
      kept = false; // private mode or full
    }
    $("store-warning").hidden = kept;
  }
  function save() {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(write, 300);
  }
  // A reload right after an edit must not lose it.
  function flush() {
    if (saveTimer === null) return;
    clearTimeout(saveTimer);
    write();
  }
  function cancelSave() {
    clearTimeout(saveTimer);
    saveTimer = null;
  }

  function load(piece, from) {
    stop();
    stroke = null;
    cancelSave(); // a pending save belongs to the drawing being replaced
    work.name = piece.name || "";
    work.title = piece.title || "";
    work.theme = piece.theme || "";
    work.hold = piece.hold ?? (piece.frames.length > 1 ? 100 : null);
    work.loop = piece.loop !== false;
    work.finish = !!piece.finish;
    work.frames = piece.frames.map((f) => f.slice());
    current = 0;
    source = from || null;
    origin = from && from.raw ? from : null;
    credit = (from && from.raw && from.raw["credits.txt"]) || null;
    dirty = false;
    undoStack.length = 0;
    redoStack.length = 0;
    $("mine").checked = false; // a new drawing is not in the set until chosen
    render();
    if (work.frames.length > 1 && !REDUCED) play(); // Play still starts it
  }

  function confirmReplace() {
    if (!dirty) return true;
    if (!window.confirm("Replace your drawing? It is not saved anywhere else. (Undo cannot bring it back.)")) return false;
    cancelSave();
    try {
      localStorage.removeItem(STORE);
    } catch {
      /* nothing was kept */
    }
    return true;
  }

  // ---- the LED panel ------------------------------------------------------

  const panel = $("panel");
  const ctx = panel.getContext("2d");

  function lit(c) {
    const [r, g, b] = rgb(c);
    return `rgb(${Math.round(r * brightness)},${Math.round(g * brightness)},${Math.round(b * brightness)})`;
  }

  function drawPanel() {
    const cell = panel.width / SIZE;
    const frame = work.frames[current];
    const under = onion && !playing && current > 0 ? work.frames[current - 1] : null;
    ctx.fillStyle = "#0a0a0b";
    ctx.fillRect(0, 0, panel.width, panel.height);
    for (let y = 0; y < SIZE; y++) {
      for (let x = 0; x < SIZE; x++) {
        const c = frame[y * SIZE + x];
        const cx = x * cell + cell / 2;
        const cy = y * cell + cell / 2;
        ctx.beginPath();
        ctx.arc(cx, cy, cell * 0.4, 0, Math.PI * 2);
        if (c) {
          ctx.shadowColor = lit(c);
          ctx.shadowBlur = cell * 0.45;
          ctx.fillStyle = lit(c);
        } else {
          ctx.shadowBlur = 0;
          ctx.fillStyle = under && under[y * SIZE + x] ? css(under[y * SIZE + x]) + "44" : "#1a1b1e";
        }
        ctx.fill();
      }
    }
    ctx.shadowBlur = 0;
    if (hover && !playing) {
      ctx.strokeStyle = "rgba(255,255,255,.85)";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(hover[0] * cell + cell / 2, hover[1] * cell + cell / 2, cell * 0.47, 0, Math.PI * 2);
      ctx.stroke();
    }
  }

  function thumb(canvas, frame) {
    const c2 = canvas.getContext("2d");
    const image = c2.createImageData(SIZE, SIZE);
    for (let i = 0; i < PIXELS; i++) {
      const [r, g, b] = rgb(frame[i]);
      image.data.set([r, g, b, 255], i * 4);
    }
    c2.putImageData(image, 0, 0);
  }

  function tiny() {
    const canvas = document.createElement("canvas");
    canvas.width = SIZE;
    canvas.height = SIZE;
    return canvas;
  }

  // ---- playback -----------------------------------------------------------

  function tick() {
    if (current < work.frames.length - 1) current++;
    else if (work.loop) current = 0;
    else return stop();
    render(true);
    timer = setTimeout(tick, Math.max(20, work.hold ?? 100));
    return undefined;
  }
  function play() {
    if (playing || work.frames.length < 2) return;
    playing = true;
    if (!work.loop && current === work.frames.length - 1) current = 0;
    timer = setTimeout(tick, Math.max(20, work.hold ?? 100));
    render(true);
  }
  function stop() {
    playing = false;
    clearTimeout(timer);
    render(true);
  }

  // ---- drawing ------------------------------------------------------------

  function cellAt(event) {
    const box = panel.getBoundingClientRect();
    const x = Math.floor(((event.clientX - box.left) / box.width) * SIZE);
    const y = Math.floor(((event.clientY - box.top) / box.height) * SIZE);
    return x >= 0 && y >= 0 && x < SIZE && y < SIZE ? [x, y] : null;
  }

  // Returns whether a pixel changed: a fill with the same colour is no edit.
  function fill(frame, x, y, to) {
    const from = frame[y * SIZE + x];
    if (from === to) return false;
    const todo = [[x, y]];
    while (todo.length) {
      const [px, py] = todo.pop();
      if (px < 0 || py < 0 || px >= SIZE || py >= SIZE || frame[py * SIZE + px] !== from) continue;
      frame[py * SIZE + px] = to;
      todo.push([px + 1, py], [px - 1, py], [px, py + 1], [px, py - 1]);
    }
    return true;
  }

  function line(a, b, each) {
    let [x0, y0] = a;
    const [x1, y1] = b;
    const dx = Math.abs(x1 - x0);
    const dy = -Math.abs(y1 - y0);
    const sx = x0 < x1 ? 1 : -1;
    const sy = y0 < y1 ? 1 : -1;
    let err = dx + dy;
    for (;;) {
      each(x0, y0);
      if (x0 === x1 && y0 === y1) return;
      const e2 = 2 * err;
      if (e2 >= dy) {
        err += dy;
        x0 += sx;
      }
      if (e2 <= dx) {
        err += dx;
        y0 += sy;
      }
    }
  }

  let stroke = null;
  panel.addEventListener("contextmenu", (e) => e.preventDefault());
  panel.addEventListener("pointerdown", (e) => {
    if (stroke) return; // a second finger while the first one draws
    const at = cellAt(e);
    if (!at) return;
    if (playing) stop();
    if (activeTab !== "draw") showTab("draw");
    const erase = e.button === 2 || tool === "eraser";
    const frame = work.frames[current];
    if (tool === "pick" && !erase) {
      setColour(frame[at[1] * SIZE + at[0]]);
      setTool("pen");
      return;
    }
    if (tool === "fill" && !erase) {
      if (frame[at[1] * SIZE + at[0]] === colour) return;
      remember();
      fill(frame, at[0], at[1], colour);
      edited(true);
      return;
    }
    stroke = { last: at, value: erase ? 0 : colour, frame, pointer: e.pointerId, changed: false };
    try {
      panel.setPointerCapture(e.pointerId);
    } catch {
      /* the pointer is already gone; the stroke still paints this pixel */
    }
    if (paint(at[0], at[1])) edited(true);
    else drawPanel();
  });
  // One pixel of the stroke; the first one that changes makes it an edit
  // (undo step, original files dropped), so a click on the same colour is none.
  function paint(x, y) {
    const i = y * SIZE + x;
    if (stroke.frame[i] === stroke.value) return false;
    if (!stroke.changed) remember();
    stroke.changed = true;
    stroke.frame[i] = stroke.value;
    return true;
  }
  panel.addEventListener("pointermove", (e) => {
    if (stroke && e.pointerId !== stroke.pointer) return;
    const at = cellAt(e);
    const moved = String(at) !== String(hover);
    hover = at;
    if (stroke && stroke.frame !== work.frames[current]) stroke = null; // the frame changed under the pointer
    if (stroke && at) {
      let changed = false;
      line(stroke.last, at, (x, y) => {
        changed = paint(x, y) || changed;
      });
      stroke.last = at;
      if (changed) touched();
      else if (moved) drawPanel();
    } else if (moved) {
      drawPanel();
    }
  });
  const endStroke = (e) => {
    if (!stroke || e.pointerId !== stroke.pointer) return;
    stroke = null;
    render(false, true);
  };
  panel.addEventListener("pointerup", endStroke);
  panel.addEventListener("pointercancel", endStroke);
  panel.addEventListener("pointerleave", () => {
    if (document.activeElement === panel) return; // the keyboard cursor stays
    hover = null;
    drawPanel();
  });

  // Keyboard drawing: with the panel focused, arrows move a cursor and Enter
  // or Space applies the current tool there.
  panel.addEventListener("keydown", (e) => {
    const moves = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (moves[e.key]) {
      const [dx, dy] = moves[e.key];
      const [x, y] = hover || [7, 7];
      hover = [Math.min(SIZE - 1, Math.max(0, x + dx)), Math.min(SIZE - 1, Math.max(0, y + dy))];
      if (playing) stop();
      drawPanel();
    } else if ((e.key === "Enter" || e.key === " ") && hover) {
      if (playing) stop();
      if (activeTab !== "draw") showTab("draw");
      const frame = work.frames[current];
      const [x, y] = hover;
      if (tool === "pick") {
        setColour(frame[y * SIZE + x]);
        setTool("pen");
      } else {
        const value = tool === "eraser" ? 0 : colour;
        if (frame[y * SIZE + x] !== value) {
          remember(); // a pixel that already has the colour is no edit
          if (tool === "fill") fill(frame, x, y, value);
          else frame[y * SIZE + x] = value;
          edited(true);
        }
      }
    } else {
      return;
    }
    e.preventDefault();
    e.stopPropagation();
  });
  panel.addEventListener("focus", () => {
    hover = hover || [7, 7];
    drawPanel();
  });

  function setTool(name) {
    tool = name;
    document.querySelectorAll("[data-tool]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.tool === name)));
  }
  function setColour(c) {
    colour = c;
    $("swatch").style.background = css(c);
    document.querySelectorAll("#palette button").forEach((b) => b.setAttribute("aria-pressed", String(Number(b.dataset.c) === c)));
    if (c) $("custom").value = css(c);
  }

  // ---- frame operations ---------------------------------------------------

  function change(fn) {
    if (playing) stop();
    stroke = null;
    remember();
    fn();
    edited();
  }
  function room() {
    if (work.frames.length < PF.MAX_FRAMES) return true;
    flash(`${PF.MAX_FRAMES} frames is the most a piece can have.`);
    return false;
  }
  const ops = {
    add: () => room() && change(() => work.frames.splice(++current, 0, blank())),
    dup: () => room() && change(() => work.frames.splice(current + 1, 0, work.frames[current++].slice())),
    del: () =>
      change(() => {
        if (work.frames.length === 1) work.frames[0] = blank();
        else work.frames.splice(current, 1);
        current = Math.min(current, work.frames.length - 1);
      }),
    left: () =>
      current > 0 &&
      change(() => {
        const f = work.frames.splice(current, 1)[0];
        work.frames.splice(--current, 0, f);
      }),
    right: () =>
      current < work.frames.length - 1 &&
      change(() => {
        const f = work.frames.splice(current, 1)[0];
        work.frames.splice(++current, 0, f);
      }),
    mirror: () =>
      change(() => {
        const f = work.frames[current];
        work.frames[current] = f.map((_, i) => f[Math.floor(i / SIZE) * SIZE + (SIZE - 1 - (i % SIZE))]);
      }),
    clear: () => change(() => (work.frames[current] = blank())),
  };
  function shift(dx, dy) {
    change(() => {
      const f = work.frames[current];
      work.frames[current] = f.map((_, i) => {
        const x = (i % SIZE) - dx;
        const y = Math.floor(i / SIZE) - dy;
        return x >= 0 && y >= 0 && x < SIZE && y < SIZE ? f[y * SIZE + x] : 0;
      });
    });
  }
  function go(step) {
    if (playing) stop();
    stroke = null;
    current = (current + step + work.frames.length) % work.frames.length;
    render(true);
  }

  // ---- checks -------------------------------------------------------------

  function nameErrors() {
    if (!work.name) return ["Give it a folder name: it becomes the folder on the card."];
    return PF.checkName(work.name, DATA.stock);
  }

  function warnings() {
    const out = [];
    if (TAKEN.has(work.name) && !(source && source.name === work.name)) {
      out.push(`gameframe-art has a piece called ${work.name}; on the card yours would replace it.`);
    }
    work.frames.forEach((f, i) => {
      const white = f.filter((c) => rgb(c).every((v) => v >= 230)).length;
      if (white > 64) out.push(`Frame ${i + 1} has ${white} bright white LEDs. Large white areas dazzle and draw a lot of current.`);
    });
    const dim = new Set();
    work.frames.forEach((f, i) => f.forEach((c) => c && Math.max(...rgb(c)) < 24 && dim.add(i + 1)));
    if (dim.size) out.push(`Some colours are so dark the LEDs may stay off (frame ${[...dim].slice(0, 5).join(", ")}).`);
    if (work.frames.every((f) => f.every((c) => !c))) out.push("Every LED is off: there is nothing to see yet.");
    return out;
  }

  function list(element, items, cls) {
    element.replaceChildren(
      ...items.map((text) => {
        const li = document.createElement("li");
        li.textContent = text;
        if (cls) li.className = cls;
        return li;
      }),
    );
  }

  // ---- rendering the controls ---------------------------------------------

  function render(light, oneFrame) {
    drawPanel();
    $("counter").textContent = `${current + 1} / ${work.frames.length}`;
    const playButton = $("play");
    playButton.innerHTML = playing ? "&#10074;&#10074;" : "&#9654;";
    playButton.setAttribute("aria-label", playing ? "Pause" : "Play");
    const label = source ? `${source.name}: ${source.title}` : work.name ? `${work.name}${work.title ? ": " + work.title : ""}` : "Your piece";
    if (Date.now() >= flashUntil) {
      $("status").textContent = `${label} · ${work.frames.length} frame${work.frames.length === 1 ? "" : "s"}${source ? " · from the gallery" : ""}`;
    }
    document.querySelectorAll(".tile").forEach((t) => t.setAttribute("aria-current", String(!!source && t.dataset.name === source.name)));
    if (light) return highlightStrip();
    if (document.activeElement !== $("hold")) $("hold").value = work.hold ?? 100;
    $("loop").checked = work.loop;
    $("finish").checked = work.finish;
    if (document.activeElement !== $("name")) $("name").value = work.name;
    if (document.activeElement !== $("title")) $("title").value = work.title;
    const errors = nameErrors();
    list($("name-errors"), errors.length ? errors : ["Good name."], errors.length ? "" : "ok");
    renderSet();
    list($("warnings"), warnings());
    if (oneFrame) refreshThumb();
    else renderStrip();
    return undefined;
  }

  function renderStrip() {
    const strip = $("strip");
    strip.replaceChildren(
      ...work.frames.map((f, i) => {
        const b = document.createElement("button");
        b.type = "button";
        b.setAttribute("role", "option");
        b.title = `Frame ${i + 1}`;
        const canvas = tiny();
        thumb(canvas, f);
        const n = document.createElement("span");
        n.textContent = i + 1;
        b.append(canvas, n);
        b.addEventListener("click", () => {
          if (playing) stop();
          stroke = null; // as go() does: the stroke belongs to the other frame
          current = i;
          render(true);
        });
        return b;
      }),
    );
    highlightStrip();
  }
  function highlightStrip() {
    const buttons = $("strip").children;
    for (let i = 0; i < buttons.length; i++) buttons[i].setAttribute("aria-selected", String(i === current));
    const active = buttons[current];
    if (active && !playing) {
      // Sideways in the strip only: scrolling the page would move the panel
      // under a finger that is drawing.
      const strip = $("strip");
      const left = active.offsetLeft - strip.offsetLeft;
      if (left < strip.scrollLeft) strip.scrollLeft = left;
      else if (left + active.offsetWidth > strip.scrollLeft + strip.clientWidth) strip.scrollLeft = left + active.offsetWidth - strip.clientWidth;
    }
  }

  // ---- gallery ------------------------------------------------------------

  const tiles = [];
  function renderGallery() {
    const root = $("gallery");
    for (const [theme, heading] of Object.entries(DATA.themes)) {
      const pieces = LIBRARY.filter((p) => p.theme === theme);
      if (!pieces.length) continue;
      const section = document.createElement("section");
      section.className = "theme";
      const h = document.createElement("h3");
      h.textContent = heading;
      const grid = document.createElement("div");
      grid.className = "tiles";
      for (const piece of pieces) {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "tile";
        b.dataset.name = piece.name;
        const canvas = tiny();
        thumb(canvas, piece.frames[0]);
        const name = document.createElement("b");
        name.textContent = piece.name;
        const title = document.createElement("small");
        title.textContent = piece.title;
        b.append(canvas, name, title);
        b.addEventListener("click", () => {
          if (source === piece) return;
          if (!confirmReplace()) return;
          load(piece, piece);
          history.replaceState(null, "", "#" + piece.name);
        });
        grid.append(b);
        tiles.push({ canvas, piece, frame: 0, next: 0 });
      }
      section.append(h, grid);
      root.append(section);
    }
  }
  function animateTiles(now) {
    for (const t of tiles) {
      if (t.piece.frames.length < 2 || now < t.next) continue;
      t.frame = (t.frame + 1) % t.piece.frames.length;
      thumb(t.canvas, t.piece.frames[t.frame]);
      t.next = now + Math.max(40, t.piece.hold || 100);
    }
    requestAnimationFrame(animateTiles);
  }

  // ---- collections: choosing what goes on a card ----------------------------

  const chosen = new Set();

  function chosenPieces() {
    const names = new Set();
    for (const c of DATA.collections) if (chosen.has(c.name)) c.pieces.forEach((p) => names.add(p));
    return LIBRARY.filter((p) => names.has(p.name));
  }

  function renderSet() {
    const pieces = chosenPieces();
    const ownOk = !nameErrors().length && !TAKEN.has(work.name);
    $("mine-row").hidden = !ownOk;
    $("mine-name").textContent = work.name;
    const own = ownOk && $("mine").checked ? 1 : 0;
    const count = pieces.length + own;
    $("dl-set").disabled = count === 0;
    $("dl-set").textContent = count ? `Download ${count} piece${count === 1 ? "" : "s"} for the SD card` : "Download for the SD card";
    const names = [...chosen];
    // Without a collection the command would sync the card's earlier choice
    // or all of art/, not what the zip holds.
    $("set-cmd").parentElement.hidden = !names.length;
    $("set-cmd").textContent = "uv run gfart sync /Volumes/GAMEFRAME --only " + names.join(",");
    $("set-note").textContent = own ? `(gallery pieces only: ${work.name} is in the zip, not in gfart)` : "";
    const inSet = new Set(pieces.map((p) => p.name));
    document.querySelectorAll(".tile").forEach((t) => t.classList.toggle("out", chosen.size > 0 && !inSet.has(t.dataset.name)));
    try {
      localStorage.setItem(SET_STORE, JSON.stringify(names));
    } catch {
      /* the choice just is not kept */
    }
  }

  function renderCollections() {
    const root = $("collections");
    for (const c of DATA.collections) {
      const label = document.createElement("label");
      if (!c.theme) label.className = "set";
      label.title = c.pieces.join(", ");
      const box = document.createElement("input");
      box.type = "checkbox";
      box.value = c.name;
      box.checked = chosen.has(c.name);
      box.addEventListener("change", () => {
        if (box.checked) chosen.add(c.name);
        else chosen.delete(c.name);
        renderSet();
      });
      const count = document.createElement("small");
      count.textContent = c.pieces.length;
      label.append(box, document.createTextNode(c.title + " "), count);
      root.append(label);
    }
  }

  // The card files of a piece: as drawn, or for a gallery piece larger than
  // the panel (one that pans) the original files, which the panel only crops.
  // settings: the drawing's hold, loop and finish, which may differ from the
  // original's; config.ini then gets them and keeps everything else.
  function filesFor(piece, name, settings) {
    if (!piece.raw) return PF.cardFiles(piece, name);
    const bytes = (b64) => Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
    const files = Object.entries(piece.raw).map(([file, b64]) => ({ name: `${name}/${file}`, data: bytes(b64) }));
    const before = { hold: piece.hold ?? (piece.frames.length > 1 ? 100 : null), loop: piece.loop !== false, finish: !!piece.finish };
    const changes = {};
    for (const key of ["hold", "loop", "finish"]) {
      if (settings && settings[key] !== null && settings[key] !== before[key]) changes[key] = String(settings[key]);
    }
    if (Object.keys(changes).length) {
      const ini = files.find((f) => f.name === `${name}/config.ini`);
      const text = PF.patchIni(ini ? new TextDecoder().decode(ini.data) : "", changes);
      if (ini) ini.data = new TextEncoder().encode(text);
      else files.push({ name: `${name}/config.ini`, data: new TextEncoder().encode(text) });
    }
    return files;
  }

  // The drawing's card files. An edited gallery piece keeps its credits.txt,
  // with a line saying it was changed, as CC BY asks.
  function ownFiles() {
    if (origin) return filesFor(origin, work.name, work);
    const files = PF.cardFiles(work, work.name);
    if (credit) {
      const text = new TextDecoder().decode(Uint8Array.from(atob(credit), (c) => c.charCodeAt(0)));
      const note = text.replace(/\s*$/, "\n") + "Changed in the gameframe-art simulator.\n";
      files.push({ name: `${work.name}/credits.txt`, data: new TextEncoder().encode(note) });
    }
    return files;
  }

  function downloadSet() {
    const pieces = chosenPieces();
    const files = pieces.flatMap((p) => filesFor(p, p.name));
    if (!$("mine-row").hidden && $("mine").checked) files.push(...ownFiles());
    const label = [...chosen].join("-") || work.name;
    download(`gameframe-art-${label}.zip`, PF.zip(files), "application/zip");
    flash(`Downloaded ${files.filter((f) => f.name.endsWith("/0.bmp")).length} folders: unzip and copy them onto the card.`);
  }

  // ---- tabs ---------------------------------------------------------------

  let activeTab = "gallery";
  function showTab(name) {
    activeTab = name;
    document.querySelectorAll('[role="tab"]').forEach((t) => {
      t.setAttribute("aria-selected", String(t.id === "t-" + name));
      t.tabIndex = t.id === "t-" + name ? 0 : -1;
    });
    document.querySelectorAll('[role="tabpanel"]').forEach((p) => (p.hidden = p.id !== "tab-" + name));
  }

  // ---- text, AI and downloads ---------------------------------------------

  async function copy(text, done) {
    try {
      await navigator.clipboard.writeText(text);
      flash(done);
    } catch {
      window.prompt("Copy this text:", text);
    }
  }
  let flashUntil = 0;
  let flashTimer = null;
  function flash(text) {
    flashUntil = Date.now() + 5000; // playback must not overwrite it at once
    $("status").textContent = text;
    clearTimeout(flashTimer); // a newer message restarts the wait
    flashTimer = setTimeout(() => render(false, true), 5000);
  }

  // The piece as text, or null (with a note on the panel) when it has more
  // colours than the text format can name, as photo-like pieces do.
  function pieceText() {
    try {
      return PF.dump(work, PALETTE);
    } catch (error) {
      flash(`${error.message}: this piece does not fit the text format. "Download for the SD card" still works.`);
      return null;
    }
  }

  function download(name, bytes, type) {
    const url = URL.createObjectURL(new Blob([bytes], { type }));
    const a = document.createElement("a");
    a.href = url;
    a.download = name;
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function needName() {
    const errors = nameErrors();
    if (!errors.length) return true;
    showTab("save");
    $("name").focus();
    flash("Pick a folder name first: " + errors[0]);
    return false;
  }

  function loadText() {
    const text = $("answer").value;
    try {
      const piece = PF.parse(text, PALETTE);
      if (!confirmReplace()) return;
      // Pasted text revises the drawing, whatever name the AI gave it, so the
      // credits it came with stay; "Start a new piece" drops them.
      const kept = credit;
      const from = source || origin;
      load(piece, null);
      credit = kept;
      dirty = true;
      unlink();
      save();
      list($("text-errors"), []);
      flash(
        `Loaded ${piece.frames.length} frame${piece.frames.length === 1 ? "" : "s"} from the text.` +
          (credit ? ` It keeps the credits of ${from ? from.name : "the piece it revises"}; start a new piece for an unrelated one.` : ""),
      );
    } catch (error) {
      list($("text-errors"), error.errors || [String(error.message || error)]);
    }
  }

  // ---- wiring -------------------------------------------------------------

  function wire() {
    document.querySelectorAll('[role="tab"]').forEach((t) => t.addEventListener("click", () => showTab(t.id.slice(2))));
    const tablist = document.querySelector('[role="tablist"]');
    tablist.addEventListener("keydown", (e) => {
      const tabs = [...tablist.querySelectorAll('[role="tab"]')];
      const i = tabs.indexOf(document.activeElement);
      const next = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[e.key];
      if (i < 0 || next === undefined) return;
      e.preventDefault();
      e.stopPropagation(); // not the frame keys
      const tab = tabs[(next + tabs.length) % tabs.length];
      tab.focus();
      showTab(tab.id.slice(2));
    });
    window.addEventListener("pagehide", flush);
    $("play").addEventListener("click", () => (playing ? stop() : play()));
    $("prev").addEventListener("click", () => go(-1));
    $("next").addEventListener("click", () => go(1));
    $("hold").addEventListener("change", () => {
      const v = Math.max(20, Math.min(60000, Math.round(Number($("hold").value)) || 100));
      remember();
      work.hold = v;
      $("hold").value = v;
      restored();
      if (playing) {
        stop(); // the pending tick still has the old time
        play();
      }
    });
    $("brightness").addEventListener("input", () => {
      brightness = Number($("brightness").value) / 100;
      drawPanel();
    });
    document.querySelectorAll("[data-tool]").forEach((b) => b.addEventListener("click", () => setTool(b.dataset.tool)));
    for (const [id, fn] of Object.entries(ops)) $(id).addEventListener("click", fn);
    document.querySelectorAll("[data-shift]").forEach((b) =>
      b.addEventListener("click", () => {
        const [dx, dy] = b.dataset.shift.split(",").map(Number);
        shift(dx, dy);
      }),
    );
    $("onion").addEventListener("change", () => {
      onion = $("onion").checked;
      drawPanel();
    });
    $("undo").addEventListener("click", undo);
    $("redo").addEventListener("click", redo);
    $("restart").addEventListener("click", () => {
      if (!confirmReplace()) return;
      load({ frames: [blank()] }, null);
      unlink(); // a reload must not bring the gallery piece back
      save();
      showTab("draw");
    });
    $("custom").addEventListener("input", () => {
      setColour(parseInt($("custom").value.slice(1), 16));
      if (tool === "eraser" || tool === "pick") setTool("pen");
    });

    const palette = $("palette");
    for (const p of DATA.palette) {
      const c = parseInt(p.hex, 16);
      if (!c) continue; // black is the eraser
      const b = document.createElement("button");
      b.type = "button";
      b.dataset.c = c;
      b.textContent = p.char;
      b.title = `${p.name} (${p.char}, #${p.hex})`;
      b.style.background = css(c);
      const [r, g, bl] = rgb(c);
      if (r * 0.3 + g * 0.59 + bl * 0.11 < 110) b.classList.add("dark");
      b.addEventListener("click", () => {
        setColour(c);
        if (tool === "eraser" || tool === "pick") setTool("pen");
      });
      palette.append(b);
    }

    $("prompt").textContent = DATA.prompt;
    $("copy-prompt").addEventListener("click", () => {
      const idea = $("idea").value.trim() || "(describe what to draw here)";
      copy(DATA.prompt.trimEnd() + "\n\nIdea: " + idea + "\n", "Prompt copied. Paste it into your AI chat, then paste the answer in step 2.");
    });
    $("load-text").addEventListener("click", loadText);
    $("dl-set").addEventListener("click", downloadSet);
    $("mine").addEventListener("change", renderSet);
    $("clear-set").addEventListener("click", () => {
      chosen.clear();
      document.querySelectorAll("#collections input").forEach((b) => (b.checked = false));
      renderSet();
    });
    $("copy-text").addEventListener("click", () => {
      const text = pieceText();
      if (text !== null) copy(text, "Copied the piece as text.");
    });

    for (const key of ["name", "title"]) {
      let fresh = true;
      $(key).addEventListener("focus", () => (fresh = true));
      $(key).addEventListener("input", () => {
        if (fresh) remember(); // one undo step for the whole edit of the field
        fresh = false;
        work[key] = key === "name" ? $(key).value.trim().toLowerCase() : $(key).value;
        dirty = true;
        source = null; // origin stays: the card files hold neither name nor title
        unlink();
        save();
        render(false, true);
      });
      if (key === "name") $(key).addEventListener("blur", () => ($(key).value = work.name)); // as the zip spells it
    }
    for (const key of ["loop", "finish"]) {
      $(key).addEventListener("change", () => {
        remember();
        work[key] = $(key).checked;
        restored();
      });
    }
    $("dl-zip").addEventListener("click", () => {
      if (!needName()) return;
      download(`${work.name}.zip`, PF.zip(ownFiles()), "application/zip");
      flash(`Downloaded ${work.name}.zip: unzip it and copy the folder onto the card.`);
    });
    $("dl-txt").addEventListener("click", () => {
      const text = needName() && pieceText();
      if (text) download(`${work.name}.txt`, new TextEncoder().encode(text), "text/plain");
    });
    $("share").addEventListener("click", () => {
      const text = needName() && pieceText();
      if (!text) return;
      const url = `${DATA.repository}/issues/new?template=new-art.yml&title=${encodeURIComponent("New art: " + work.name)}`;
      // Both inside the click: browsers allow the clipboard and a new tab only there.
      copy(text, "Copied. Paste the text into the form that just opened.");
      window.open(url, "_blank", "noopener");
    });

    document.addEventListener("keydown", (e) => {
      const target = e.target;
      if (target instanceof HTMLInputElement || target instanceof HTMLTextAreaElement) return;
      const mod = e.ctrlKey || e.metaKey;
      if (mod && e.key.toLowerCase() === "z") {
        e.preventDefault();
        return e.shiftKey ? redo() : undo();
      }
      if (mod && e.key.toLowerCase() === "y") {
        e.preventDefault();
        return redo();
      }
      if (mod || e.altKey) return undefined;
      if (activeTab !== "draw" && e.key.length === 1 && e.key !== " ") return undefined; // letters edit: Draw only
      const keys = {
        " ": () => (playing ? stop() : play()),
        ArrowLeft: () => go(-1),
        ArrowRight: () => go(1),
        p: () => setTool("pen"),
        e: () => setTool("eraser"),
        f: () => setTool("fill"),
        i: () => setTool("pick"),
        n: ops.add,
        d: ops.dup,
        o: () => {
          onion = !onion;
          $("onion").checked = onion;
          drawPanel();
        },
      };
      const action = keys[e.key];
      if (!action) return undefined;
      if (e.key === " " && target instanceof HTMLButtonElement) return undefined;
      e.preventDefault();
      action();
      return undefined;
    });
  }

  function start() {
    try {
      JSON.parse(localStorage.getItem(SET_STORE) || "[]").forEach((n) => {
        if (DATA.collections.some((c) => c.name === n)) chosen.add(n);
      });
    } catch {
      /* nothing chosen yet */
    }
    wire();
    showTab(activeTab); // only the selected tab is in the tab order
    renderCollections();
    renderGallery();
    setTool("pen");
    setColour(PALETTE.R);
    let wanted = LIBRARY.find((p) => "#" + p.name === location.hash);
    let saved = null;
    try {
      saved = localStorage.getItem(STORE);
    } catch {
      saved = null;
    }
    // A link to a gallery piece must not silently replace last time's drawing.
    if (wanted && saved) {
      if (window.confirm(`Open ${wanted.name}? It replaces the drawing you were working on.`)) {
        try {
          localStorage.removeItem(STORE);
        } catch {
          /* nothing was kept */
        }
        saved = null;
      } else {
        wanted = null;
        unlink();
      }
    }
    if (wanted) {
      load(wanted, wanted);
    } else if (saved) {
      try {
        const changed = restore(saved);
        dirty = true;
        render();
        flash(
          "Welcome back: this is the piece you were working on." +
            (changed ? ` The site's ${changed} has new files since, so a download is your drawing as shown.` : ""),
        );
      } catch {
        if (LIBRARY.length) load(LIBRARY[0], LIBRARY[0]);
        else load({ frames: [blank()] }, null);
      }
    } else if (LIBRARY.length) {
      load(LIBRARY[0], LIBRARY[0]);
    } else {
      render();
    }
    if (!REDUCED) requestAnimationFrame(animateTiles);
    // A link such as .../#fondue opens that piece, also from a link on this page.
    window.addEventListener("hashchange", () => {
      const piece = LIBRARY.find((p) => "#" + p.name === location.hash);
      if (!piece || piece === source) return;
      if (confirmReplace()) load(piece, piece);
      else unlink(); // keep the drawing, and a reload must bring it back
    });
  }

  start();
})();
