// Forge gallery: Rooms. #/rooms[/<guest>[/<room>]]
//
// You are the inn's room designer. Pick a guest and a room, furnish it from the catalogue, and watch the
// guest live their stay in it: where they go, how each part of it feels and why, and the review they leave.
//
// This file is only the page: the plan you drag things about on, the catalogue, the clock, the moodlets.
// The judging is gallery/rooms-engine.js (no page in it, tested by scripts/rooms/test_rooms.mjs) and the
// things, rooms and guests are gallery/rooms-data.js.
//
// The game's modes are named the way The Sims and Animal Crossing name theirs. Two exist so far:
//   Furnish   furniture and decor (here)
//   Live      the simulated stay (here)
//   Build     walls, doors, windows, stairs (later; rooms are fixed for now)
//   Landscape the garden (later; the patio is the only outdoors so far)
import { simulate, momentAt, review, sunPatch, sunAt, opening, boxOf, clock, SOCKETS } from "./rooms-engine.js";
import { CATALOGUE, KITS, ROOMS, GUESTS, EXAMPLES, MOTIF } from "./rooms-data.js";

const SVG = "http://www.w3.org/2000/svg";
const SNAP = 0.125;
const PAD = 0.55;         // metres of margin round the plan, for the labels outside the walls
const GROUP_COLOURS = { "Beds": "#e1cfb6", "Light": "#f1dc94", "Sit and work": "#cbd6c1", "Luggage and clothes": "#cdbba6", "Windows and walls": "#bcc8da", "Comforts": "#dcc4d2", "Patio": "#bfd3b6" };
const STORE = "forge-rooms-v1";

const s = (tag, attrs = {}, ...kids) => {
  const el = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) if (v !== null && v !== undefined && v !== false) el.setAttribute(k, v);
  for (const kid of kids.flat()) if (kid) el.append(kid);
  return el;
};
const snap = (v) => Math.round(v / SNAP) * SNAP;
const stars = (n) => "★".repeat(Math.floor(n)) + (n % 1 ? "½" : "") + "☆".repeat(5 - Math.ceil(n));
const overlap = (a, b) => a.x0 < b.x1 - 0.011 && b.x0 < a.x1 - 0.011 && a.y0 < b.y1 - 0.011 && b.y0 < a.y1 - 0.011;
const inside = (a, b) => a.x0 >= b.x0 - 0.011 && a.y0 >= b.y0 - 0.011 && a.x1 <= b.x1 + 0.011 && a.y1 <= b.y1 + 0.011;
const mountOf = (kind) => kind.mount || "floor";

function saved() { try { return JSON.parse(localStorage.getItem(STORE)) || {}; } catch { return {}; } }
function save(all) { try { localStorage.setItem(STORE, JSON.stringify(all)); } catch { /* a private window: nothing is kept */ } }

export function roomsPage({ h, wantedGuest, wantedRoom }) {
  const state = {
    guest: GUESTS.find((g) => g.id === wantedGuest) || GUESTS[0],
    room: ROOMS.find((r) => r.id === wantedRoom) || ROOMS[1],
    items: [], selected: -1, mode: "furnish", group: "Beds",
    t: 0, playing: null, result: null, note: null, reviewed: false,
  };
  const layouts = saved();
  const key = () => `${state.guest.id}@${state.room.id}`;
  const zones = () => ({ indoors: { x0: 0, y0: 0, x1: state.room.w, y1: state.room.d }, patio: state.room.patio || null });

  // ---------- the layout: adding, moving, checking ----------

  const boxAt = (it) => boxOf(it, CATALOGUE[it.kind]);
  const solid = (it) => mountOf(CATALOGUE[it.kind]) === "floor" && !CATALOGUE[it.kind].flat;

  /** May this thing be where it is? Floor things stay in their zone and off each other. */
  function fits(it, skip = []) {
    const kind = CATALOGUE[it.kind], mount = mountOf(kind);
    if (mount === "fitted" || mount === "window") return true;
    const box = boxAt(it), { indoors, patio } = zones();
    const where = kind.outdoor === "only" ? [patio] : kind.outdoor === "both" ? [indoors, patio] : [indoors];
    if (!where.some((z) => z && inside(box, z))) return false;
    if (!solid(it)) return true;
    return !state.items.some((other) => other !== it && !skip.includes(other) && solid(other) && overlap(box, boxAt(other)));
  }
  const riders = (it) => (CATALOGUE[it.kind].surface || CATALOGUE[it.kind].soft) && solid(it)
    ? state.items.filter((top) => mountOf(CATALOGUE[top.kind]) === "top" && top.x >= boxAt(it).x0 && top.x <= boxAt(it).x1 && top.y >= boxAt(it).y0 && top.y <= boxAt(it).y1) : [];

  /** A wall thing goes flat against the nearest wall. */
  function toWall(it) {
    const { w, d } = state.room, depth = CATALOGUE[it.kind].d / 2, half = CATALOGUE[it.kind].w / 2;
    const gaps = [["N", it.y], ["S", d - it.y], ["W", it.x], ["E", w - it.x]].sort((a, b) => a[1] - b[1]);
    const wall = gaps[0][0];
    const along = (v, max) => Math.max(half, Math.min(max - half, snap(v)));
    if (wall === "N") Object.assign(it, { rot: 0, y: depth, x: along(it.x, w) });
    if (wall === "S") Object.assign(it, { rot: 180, y: d - depth, x: along(it.x, w) });
    if (wall === "W") Object.assign(it, { rot: 270, x: depth, y: along(it.y, d) });
    if (wall === "E") Object.assign(it, { rot: 90, x: w - depth, y: along(it.y, d) });
  }

  /** Somewhere free to set a new thing down, nearest to a point. Null when there is nowhere. */
  function freeSpot(kindId, aim, zone) {
    const kind = CATALOGUE[kindId];
    let best = null, bestD = Infinity;
    for (const rot of [0, 90]) {
      const hw = (rot ? kind.d : kind.w) / 2, hd = (rot ? kind.w : kind.d) / 2;
      for (let y = zone.y0 + hd; y <= zone.y1 - hd + 1e-6; y += SNAP) {
        for (let x = zone.x0 + hw; x <= zone.x1 - hw + 1e-6; x += SNAP) {
          const it = { kind: kindId, x, y, rot };
          const far = Math.hypot(x - aim[0], y - aim[1]) + (rot ? 0.01 : 0);
          if (far < bestD && fits(it)) { best = it; bestD = far; }
        }
      }
    }
    return best;
  }

  function place(kindId, aim) {
    const kind = CATALOGUE[kindId], mount = mountOf(kind), { indoors, patio } = zones();
    if (mount === "fitted") {
      if (state.items.some((it) => it.kind === kindId)) return say(`The ${kind.name.toLowerCase()} are already fitted.`), null;
      return { kind: kindId };
    }
    if (mount === "window") {
      const free = state.room.windows.findIndex((win, n) => !state.items.some((it) => it.kind === kindId && it.window === n));
      if (free < 0) return say(`Every window already has ${kind.name.toLowerCase()}.`), null;
      return { kind: kindId, window: free };
    }
    if (kind.outdoor === "only" && !patio) return say("This room has no patio. The bungalows do."), null;
    const zone = kind.outdoor === "only" ? patio : indoors;
    const middle = aim || [(zone.x0 + zone.x1) / 2, (zone.y0 + zone.y1) / 2];
    if (mount === "top") {
      // Small things go on the surface you have selected, or the first one with room, or the floor.
      const picked = state.items[state.selected];
      const soft = kind.tops === "soft";
      const takes = (it) => solid(it) && (soft ? CATALOGUE[it.kind].soft : CATALOGUE[it.kind].surface);
      const surfaces = [picked, ...state.items].filter((it) => it && takes(it));
      for (const surface of surfaces) {
        const box = boxAt(surface), on = riders(surface);
        for (let y = box.y0 + kind.d / 2; y <= box.y1 - kind.d / 2 + 1e-6; y += SNAP) {
          for (let x = box.x0 + kind.w / 2; x <= box.x1 - kind.w / 2 + 1e-6; x += SNAP) {
            const it = { kind: kindId, x, y, rot: 0 };
            if (!on.some((other) => overlap(boxAt(it), boxAt(other)))) return it;
          }
        }
      }
      say(`Nothing to stand the ${kind.name.toLowerCase()} on yet, so it is on the floor.`);
      return { kind: kindId, x: snap(middle[0]), y: snap(middle[1]), rot: 0 };
    }
    if (mount === "wall") {
      const taken = state.items.filter((it) => mountOf(CATALOGUE[it.kind]) === "wall").map(boxAt);
      const gaps = [state.room.door, state.room.bath, ...state.room.windows].map((o) => { const g = opening(state.room, o); return { x0: Math.min(g.a[0], g.b[0]) - 0.15, y0: Math.min(g.a[1], g.b[1]) - 0.15, x1: Math.max(g.a[0], g.b[0]) + 0.15, y1: Math.max(g.a[1], g.b[1]) + 0.15 }; });
      const tries = [];
      for (let v = 0.375; v < Math.max(state.room.w, state.room.d); v += 0.25) tries.push([v, 0], [state.room.w, v], [v, state.room.d], [0, v]);
      for (const [x, y] of tries) {
        const it = { kind: kindId, x, y, rot: 0 };
        toWall(it);
        if (inside(boxAt(it), indoors) && ![...taken, ...gaps].some((b) => overlap(boxAt(it), b))) return it;
      }
      return say("No wall left for that."), null;
    }
    const spot = freeSpot(kindId, middle, zone);
    if (!spot) say(`No floor left for the ${kind.name.toLowerCase()}.`);
    return spot;
  }

  function add(kindId) {
    const it = place(kindId);
    if (!it) return render();
    state.items.push(it);
    state.selected = state.items.length - 1;
    changed();
  }

  function addKit(kit) {
    const { indoors, patio } = zones();
    if (kit.outdoor && !patio) { say("This room has no patio. The bungalows do."); return render(); }
    const zone = kit.outdoor ? patio : indoors;
    // Find a middle where every floor piece of the kit fits, then set the pieces round it.
    const before = state.items.length;
    let done = false;
    const middle = [(zone.x0 + zone.x1) / 2, (zone.y0 + zone.y1) / 2];
    const spots = [];
    for (let y = zone.y0; y <= zone.y1; y += SNAP * 2) for (let x = zone.x0; x <= zone.x1; x += SNAP * 2) spots.push([x, y]);
    spots.sort((a, b) => Math.hypot(a[0] - middle[0], a[1] - middle[1]) - Math.hypot(b[0] - middle[0], b[1] - middle[1]));
    for (const [x, y] of spots) {
      const made = kit.pieces.map(([kind, dx, dy, rot]) => ({ kind, x: x + dx, y: y + dy, rot }));
      for (const it of made) if (mountOf(CATALOGUE[it.kind]) === "wall") toWall(it);
      state.items.push(...made);
      if (made.every((it) => fits(it))) { done = true; break; }
      state.items.length = before;
    }
    if (!done) { say(`No room for the ${kit.name.toLowerCase()} as a set. Try the pieces one at a time.`); return render(); }
    state.selected = before;
    changed();
  }

  function turn() {
    const it = state.items[state.selected];
    if (!it || it.x === undefined || mountOf(CATALOGUE[it.kind]) === "wall") return;
    const on = riders(it), was = { rot: it.rot, tops: on.map((t) => [t.x, t.y]) };
    it.rot = ((it.rot || 0) + 90) % 360;
    for (const top of on) { const dx = top.x - it.x, dy = top.y - it.y; top.x = it.x - dy; top.y = it.y + dx; }
    if (!fits(it)) {
      // Turned on the spot it would not fit: look for the nearest place it does.
      const near = solid(it) ? nudge(it) : null;
      if (near) { for (const top of on) { top.x += near.x - it.x; top.y += near.y - it.y; } it.x = near.x; it.y = near.y; }
      else { it.rot = was.rot; on.forEach((top, i) => { [top.x, top.y] = was.tops[i]; }); say("No room to turn it there."); return render(); }
    }
    changed();
  }
  function nudge(it) {
    let best = null, bestD = 0.8;
    for (let dy = -0.75; dy <= 0.75; dy += SNAP) for (let dx = -0.75; dx <= 0.75; dx += SNAP) {
      const moved = { ...it, x: it.x + dx, y: it.y + dy };
      const far = Math.hypot(dx, dy);
      if (far < bestD && fitsAs(it, moved)) { best = moved; bestD = far; }
    }
    return best;
  }
  const fitsAs = (it, moved) => { const keep = { x: it.x, y: it.y }; Object.assign(it, { x: moved.x, y: moved.y }); const ok = fits(it); Object.assign(it, keep); return ok; };

  function remove() {
    const it = state.items[state.selected];
    if (!it) return;
    state.items.splice(state.selected, 1);
    state.selected = -1;
    changed();
  }

  // ---------- running the stay ----------

  function run() { state.result = simulate(state.room, { items: state.items }, state.guest, CATALOGUE); return state.result; }

  /** After every change: live the stay again, and say what got better and what got worse. */
  function changed() {
    const before = state.result;
    const after = run();
    layouts[key()] = state.items;
    save(layouts);
    state.reviewed = false;
    if (before) {
      const titles = (res, tone) => new Map(res.checks.filter((c) => c.tone === tone).map((c) => [c.id, c]));
      const gripesWere = titles(before, "gripe"), gripesAre = titles(after, "gripe"), gladWere = titles(before, "glad"), gladAre = titles(after, "glad");
      const fixed = [...gripesWere.keys()].filter((id) => !gripesAre.has(id)).map((id) => gripesWere.get(id).title);
      const fresh = [...gripesAre.keys()].filter((id) => !gripesWere.has(id)).map((id) => gripesAre.get(id).title);
      const won = [...gladAre.keys()].filter((id) => !gladWere.has(id)).map((id) => gladAre.get(id).title);
      const delta = after.stars - before.stars;
      const bits = [];
      if (won.length) bits.push(`New: ${won.slice(0, 2).join(", ")}.`);
      if (fixed.length) bits.push(`Gone: ${fixed.slice(0, 2).join(", ")}.`);
      if (fresh.length) bits.push(`Now a problem: ${fresh.slice(0, 2).join(", ")}.`);
      if (bits.length || delta) state.note = { text: bits.join(" ") || (delta > 0 ? "A little better." : "A little worse."), delta };
    }
    render();
  }
  function say(text) { state.note = { text, delta: 0 }; }

  function load(guest, room) {
    stop();
    state.guest = guest; state.room = room;
    state.items = (layouts[key()] || []).filter((it) => CATALOGUE[it.kind]).map((it) => ({ ...it }));
    state.selected = -1; state.note = null; state.reviewed = false;
    run();
    state.t = state.result.t0;
    history.replaceState(null, "", `#/rooms/${guest.id}/${room.id}`);
    render();
  }

  function stop() { if (state.playing) clearInterval(state.playing); state.playing = null; }
  function play() {
    if (state.playing) { stop(); return render(); }
    if (state.t >= state.result.t1 - 0.01) state.t = state.result.t0;
    state.playing = setInterval(() => {
      state.t = Math.min(state.result.t1, state.t + 0.125);
      if (state.t >= state.result.t1) stop();
      render();
    }, 110);
    render();
  }

  // ---------- drawing the plan ----------

  const plan = s("svg", { class: "rooms-plan", role: "img", "aria-label": "The room from above" });
  let drag = null;

  const toMetres = (event) => {
    const pt = plan.createSVGPoint();
    pt.x = event.clientX; pt.y = event.clientY;
    const at = pt.matrixTransform(plan.getScreenCTM().inverse());
    return [at.x, at.y];
  };

  function startDrag(event, n) {
    const it = state.items[n];
    state.selected = n;
    if (it.x === undefined) return render();
    event.preventDefault();
    const [x, y] = toMetres(event);
    const on = riders(it);
    drag = { n, it, dx: it.x - x, dy: it.y - y, from: { x: it.x, y: it.y, rot: it.rot }, tops: on.map((top) => ({ top, dx: top.x - it.x, dy: top.y - it.y, from: [top.x, top.y] })), moved: false, pointer: event.pointerId };
    plan.setPointerCapture(event.pointerId);
    render();
  }
  plan.addEventListener("pointermove", (event) => {
    if (!drag || event.pointerId !== drag.pointer) return;
    const [x, y] = toMetres(event);
    const kind = CATALOGUE[drag.it.kind], box = boxAt(drag.it);
    const hw = (box.x1 - box.x0) / 2, hd = (box.y1 - box.y0) / 2;
    const { indoors, patio } = zones();
    const tall = patio ? patio.y1 : indoors.y1;
    // Snap the thing's corner to the grid, and keep it on the plan.
    let nx = snap(x + drag.dx - hw) + hw, ny = snap(y + drag.dy - hd) + hd;
    nx = Math.max(hw, Math.min(indoors.x1 - hw, nx));
    ny = Math.max(hd, Math.min(tall - hd, ny));
    if (nx === drag.it.x && ny === drag.it.y) return;
    drag.moved = true;
    drag.it.x = nx; drag.it.y = ny;
    if (mountOf(kind) === "wall") toWall(drag.it);
    for (const t of drag.tops) { t.top.x = drag.it.x + t.dx; t.top.y = drag.it.y + t.dy; }
    drawPlan();
  });
  const endDrag = (event) => {
    if (!drag || event.pointerId !== drag.pointer) return;
    const d = drag;
    drag = null;
    if (!d.moved) return render();
    if (!fits(d.it)) {
      const near = solid(d.it) ? nudge(d.it) : null;
      if (near) { d.it.x = near.x; d.it.y = near.y; for (const t of d.tops) { t.top.x = d.it.x + t.dx; t.top.y = d.it.y + t.dy; } }
      else { Object.assign(d.it, d.from); for (const t of d.tops) [t.top.x, t.top.y] = t.from; say("It doesn't fit there."); return render(); }
    }
    changed();
  };
  plan.addEventListener("pointerup", endDrag);
  plan.addEventListener("pointercancel", endDrag);
  plan.addEventListener("pointerdown", (event) => { if (event.target === plan || event.target.dataset.floor) { state.selected = -1; render(); } });

  function itemShape(it, n, info) {
    const kind = CATALOGUE[it.kind], box = boxAt(it), mount = mountOf(kind);
    const w = box.x1 - box.x0, d = box.y1 - box.y0;
    const g = s("g", { class: `rooms-item${n === state.selected ? " selected" : ""}${kind.flat ? " flat" : ""}${mount === "top" ? " top" : ""}`, "data-n": n, "data-kind": it.kind });
    const fill = GROUP_COLOURS[kind.group];
    const round = kind.lamp || kind.touch === "plant" || kind.fan || kind.clock;
    if (round) g.append(s("circle", { cx: it.x, cy: it.y, r: Math.max(w, d) / 2, fill, class: "body" }));
    else g.append(s("rect", { x: box.x0, y: box.y0, width: w, height: d, rx: kind.flat ? 0.04 : Math.min(0.08, w / 4, d / 4), fill, class: "body" }));
    if (it.motif) g.append(round ? s("circle", { cx: it.x, cy: it.y, r: Math.max(w, d) / 2, fill: "url(#rooms-motif)", class: "motif" }) : s("rect", { x: box.x0, y: box.y0, width: w, height: d, rx: 0.05, fill: "url(#rooms-motif)", class: "motif" }));
    // Which way it faces: a pillow on a bed, a back on a chair.
    const rot = ((it.rot || 0) % 360 + 360) % 360;
    const f = { 0: [0, 1], 90: [-1, 0], 180: [0, -1], 270: [1, 0] }[rot], r = [f[1], -f[0]];
    const local = (u0, u1, v0, v1) => { const a = [it.x + r[0] * u0 + f[0] * v0, it.y + r[1] * u0 + f[1] * v0], b = [it.x + r[0] * u1 + f[0] * v1, it.y + r[1] * u1 + f[1] * v1]; return { x: Math.min(a[0], b[0]), y: Math.min(a[1], b[1]), width: Math.abs(a[0] - b[0]), height: Math.abs(a[1] - b[1]) }; };
    if (kind.bed) {
      const pillows = kind.bed.sleeps > 1 ? [[-kind.w / 2 + 0.1, -0.08], [0.08, kind.w / 2 - 0.1]] : [[-kind.w / 2 + 0.12, kind.w / 2 - 0.12]];
      for (const [u0, u1] of pillows) g.append(s("rect", { ...local(u0, u1, -kind.d / 2 + 0.1, -kind.d / 2 + 0.5), rx: 0.06, class: "detail pillow" }));
      g.append(s("rect", { ...local(-kind.w / 2, kind.w / 2, -kind.d / 2 + 0.62, -kind.d / 2 + 0.66), class: "detail line" }));
    } else if (kind.seat && mount === "floor") {
      g.append(s("rect", { ...local(-kind.w / 2 + 0.03, kind.w / 2 - 0.03, -kind.d / 2 + 0.02, -kind.d / 2 + 0.14), rx: 0.04, class: "detail back" }));
    } else if (kind.lamp) {
      g.append(s("circle", { cx: it.x, cy: it.y, r: Math.max(w, d) / 5, class: "detail bulb" }));
    } else if (kind.touch === "plant" || kind.touch === "flowers") {
      for (const a of [0, 2.1, 4.2]) g.append(s("circle", { cx: it.x + Math.cos(a) * w * 0.2, cy: it.y + Math.sin(a) * w * 0.2, r: w * 0.2, class: "detail leaf" }));
    }
    if (kind.label !== false && Math.min(w, d) >= 0.45 && Math.max(w, d) >= 0.7 && !kind.flat) {
      const words = kind.name.replace("End-of-bed ", "").replace("Chest of drawers", "Drawers").replace("Long sturdy bed", "Long bed").replace("Luggage rack", "Rack").replace("Garden ", "").replace("Bedside table", "Table").replace("Folding screen", "Screen");
      const tall = d > w * 1.2;
      g.append(s("text", { x: it.x, y: it.y + (kind.bed ? 0.25 : 0), class: "label", transform: tall && !kind.bed ? `rotate(90 ${it.x} ${it.y})` : null }, words));
    }
    // Why it isn't doing anything.
    const trouble = info && ((info.needsPower && !info.outlet) || (mount === "top" && info.on === null) || info.reachable === false);
    if (trouble) g.append(s("circle", { cx: box.x1, cy: box.y0, r: 0.09, class: "trouble" }), s("text", { x: box.x1, y: box.y0 + 0.055, class: "trouble-mark" }, "!"));
    // A bigger target for a thumb, except for small things standing on something: those must not hide what they stand on.
    const reach = mount === "top" ? 0.16 : 0.22;
    g.append(s("rect", { x: Math.min(box.x0, it.x - reach), y: Math.min(box.y0, it.y - reach), width: Math.max(w, reach * 2), height: Math.max(d, reach * 2), class: "grab" }));
    g.addEventListener("pointerdown", (event) => { event.stopPropagation(); startDrag(event, n); });
    g.addEventListener("touchstart", (event) => event.preventDefault(), { passive: false });
    return g;
  }

  function drawPlan() {
    const { room, guest, result } = state;
    const tall = room.patio ? room.patio.y1 : room.d;
    plan.setAttribute("viewBox", `${-PAD} ${-PAD} ${room.w + PAD * 2} ${tall + PAD * 2}`);
    const kids = [];
    const moment = result ? momentAt(result, state.t) : null;
    kids.push(s("defs", {},
      s("pattern", { id: "rooms-motif", width: 0.2, height: 0.2, patternUnits: "userSpaceOnUse" },
        s("rect", { x: 0, y: 0, width: 0.1, height: 0.2, fill: "#9db58f", opacity: 0.55 }), s("circle", { cx: 0.15, cy: 0.1, r: 0.03, fill: "#b46a3c" })),
      s("clipPath", { id: "rooms-inside" }, s("rect", { x: 0, y: 0, width: room.w, height: room.d })),
      s("radialGradient", { id: "rooms-glow" }, s("stop", { offset: "0%", "stop-color": "#ffd76a", "stop-opacity": 0.75 }), s("stop", { offset: "100%", "stop-color": "#ffd76a", "stop-opacity": 0 }))));
    // Outdoors, then the floor.
    if (room.patio) {
      const p = room.patio;
      kids.push(s("rect", { x: -PAD, y: room.d, width: room.w + PAD * 2, height: tall - room.d + PAD, class: "garden" }));
      kids.push(s("rect", { x: p.x0, y: p.y0, width: p.x1 - p.x0, height: p.y1 - p.y0, rx: 0.08, class: "patio", "data-floor": 1 }));
      kids.push(s("text", { x: p.x1 - 0.12, y: p.y1 - 0.14, class: "outside-label end" }, p.overlooked > 0.3 ? "patio (the path passes this side →)" : "patio"));
    }
    kids.push(s("rect", { x: 0, y: 0, width: room.w, height: room.d, class: "floor", "data-floor": 1 }));
    // The sun on the floor, and the dark.
    const sun = sunAt(state.t), drawn = moment?.drawn;
    const lit = new Set(moment ? moment.part.lit : []);
    const suns = s("g", { "clip-path": "url(#rooms-inside)" });
    room.windows.forEach((win, n) => {
      const quad = sunPatch(room, win, state.t);
      const blackout = state.items.some((it) => it.kind === "blackout" && it.window === n), sheer = state.items.some((it) => it.kind === "sheer" && it.window === n);
      if (quad && !(blackout && drawn)) suns.append(s("polygon", { points: quad.map((p) => p.join(",")).join(" "), class: `sun${sheer ? " soft" : ""}` }));
    });
    kids.push(suns);
    for (const it of state.items) if (CATALOGUE[it.kind].flat) kids.push(itemShape(it, state.items.indexOf(it), result?.items[state.items.indexOf(it)]));
    // Cords, so a plug across a walkway can be seen.
    if (result) for (const info of result.items) {
      const it = state.items[info.n];
      if (info.outlet && it && it.x !== undefined && mountOf(CATALOGUE[it.kind]) !== "wall") kids.push(s("line", { x1: it.x, y1: it.y, x2: info.outlet[0], y2: info.outlet[1], class: "cord" }));
    }
    // Walls with their openings.
    const gaps = { N: [], E: [], S: [], W: [] };
    for (const o of [room.door, room.bath, ...room.windows]) gaps[o.wall].push([o.at, o.at + o.width]);
    const ends = { N: [[0, 0], [room.w, 0]], E: [[room.w, 0], [room.w, room.d]], S: [[0, room.d], [room.w, room.d]], W: [[0, 0], [0, room.d]] };
    for (const [wall, [a, b]] of Object.entries(ends)) {
      const len = wall === "N" || wall === "S" ? room.w : room.d;
      let from = 0;
      const pt = (v) => (wall === "N" || wall === "S" ? [v, a[1]] : [a[0], v]);
      for (const [g0, g1] of [...gaps[wall].sort((x, y) => x[0] - y[0]), [len, len]]) {
        if (g0 > from) kids.push(s("line", { x1: pt(from)[0], y1: pt(from)[1], x2: pt(g0)[0], y2: pt(g0)[1], class: "wall" }));
        from = g1;
      }
    }
    room.windows.forEach((win, n) => {
      const g = opening(room, win);
      kids.push(s("line", { x1: g.a[0], y1: g.a[1], x2: g.b[0], y2: g.b[1], class: `window${win.door ? " glass-door" : ""}` }));
      const out = [g.mid[0] - g.normal[0] * 0.3, g.mid[1] - g.normal[1] * 0.3];
      const side = win.wall === "W" || win.wall === "E";
      if (!win.door) kids.push(s("text", { x: out[0], y: out[1], class: "outside-label", transform: side ? `rotate(${win.wall === "W" ? -90 : 90} ${out[0]} ${out[1]})` : null }, win.looksAt));
      // Curtains hang just inside the glass.
      state.items.forEach((it, i) => {
        const kind = CATALOGUE[it.kind];
        if (mountOf(kind) !== "window" || it.window !== n) return;
        const inset = kind.curtain === "blackout" ? 0.16 : 0.08;
        const shut = kind.curtain === "sheer" || drawn;
        const c = s("g", { class: `rooms-item curtain ${kind.curtain}${i === state.selected ? " selected" : ""}${shut ? "" : " open"}`, "data-n": i, "data-kind": it.kind });
        const a = [g.a[0] + g.normal[0] * inset, g.a[1] + g.normal[1] * inset], b = [g.b[0] + g.normal[0] * inset, g.b[1] + g.normal[1] * inset];
        const part = (p, q) => s("line", { x1: p[0], y1: p[1], x2: q[0], y2: q[1], class: "cloth", stroke: it.motif ? "#7f9a70" : null });
        if (shut) c.append(part(a, b));
        else { const mix = (f) => [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]; c.append(part(a, mix(0.18)), part(mix(0.82), b)); }
        c.append(s("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], class: "grab-line" }));
        c.addEventListener("pointerdown", (event) => { event.stopPropagation(); state.selected = i; render(); });
        kids.push(c);
      });
    });
    // Doors.
    const door = opening(room, room.door), bath = opening(room, room.bath);
    const swing = (g, width) => { const hinge = g.a, tip = [g.a[0] + g.normal[0] * width, g.a[1] + g.normal[1] * width]; return s("path", { d: `M ${hinge[0]} ${hinge[1]} L ${tip[0]} ${tip[1]} A ${width} ${width} 0 0 ${(g.normal[0] === 1 || g.normal[1] === -1) ? 1 : 0} ${g.b[0]} ${g.b[1]}`, class: "door" }); };
    kids.push(swing(door, room.door.width));
    const label = (g, text, by) => { const p = [g.mid[0] - g.normal[0] * by, g.mid[1] - g.normal[1] * by]; const side = g.normal[0] !== 0; return s("text", { x: p[0], y: p[1], class: "outside-label strong", transform: side ? `rotate(${g.normal[0] > 0 ? -90 : 90} ${p[0]} ${p[1]})` : null }, text); };
    kids.push(label(door, room.site.garden ? "door · path" : "door · corridor", 0.3));
    kids.push(s("line", { x1: bath.a[0], y1: bath.a[1], x2: bath.b[0], y2: bath.b[1], class: "bath-door" }), label(bath, "bathroom", 0.3));
    for (const src of room.noise || []) {
      if (!src.wall) continue;
      const mid = ends[src.wall], p = [(mid[0][0] + mid[1][0]) / 2, (mid[0][1] + mid[1][1]) / 2];
      const normal = { N: [0, 1], S: [0, -1], W: [1, 0], E: [-1, 0] }[src.wall], out = [p[0] - normal[0] * 0.3, p[1] - normal[1] * 0.3 + 0.04];
      const loud = moment && src.hours.some(([a, b]) => { const hod = ((state.t % 24) + 24) % 24; return hod >= a && hod < b; });
      kids.push(s("text", { x: out[0] + (src.wall === "N" ? 0.9 : 0), y: out[1], class: `outside-label${loud ? " loud" : ""}` }, `${loud ? "♪ " : ""}${src.name}`));
    }
    // Outlets: two sockets each, filled when taken.
    (result ? result.outlets : room.outlets.map((o) => ({ at: opening(room, o).mid, used: 0 }))).forEach((o, n) => {
      const wall = room.outlets[n].wall, along = wall === "N" || wall === "S";
      for (let k = 0; k < SOCKETS; k++) {
        const off = (k - 0.5) * 0.13;
        kids.push(s("circle", { cx: o.at[0] + (along ? off : 0), cy: o.at[1] + (along ? 0 : off), r: 0.055, class: `socket${k < o.used ? " used" : ""}` }));
      }
    });
    // Things: floor first, then what stands on them.
    const order = state.items.map((it, n) => [it, n]).filter(([it]) => it.x !== undefined && !CATALOGUE[it.kind].flat).sort((a, b) => (mountOf(CATALOGUE[a[0].kind]) === "top") - (mountOf(CATALOGUE[b[0].kind]) === "top"));
    for (const [it, n] of order) kids.push(itemShape(it, n, result?.items[n]));
    if (result) for (const piece of result.luggage) if (piece.where === "floor") kids.push(s("rect", { x: piece.box.x0, y: piece.box.y0, width: piece.box.x1 - piece.box.x0, height: piece.box.y1 - piece.box.y0, rx: 0.05, class: "stray" }), s("text", { x: (piece.box.x0 + piece.box.x1) / 2, y: (piece.box.y0 + piece.box.y1) / 2 + 0.04, class: "label small" }, "case"));
    // Night, lamplight, and the guest.
    const dark = sun ? (drawn ? 0.3 : Math.max(0, 0.25 - sun.height / 100)) : 0.42;
    if (dark > 0.01) kids.push(s("rect", { x: 0, y: 0, width: room.w, height: room.d, class: "night", opacity: dark }));
    const glows = s("g", { "clip-path": "url(#rooms-inside)" });
    for (const n of lit) { const it = state.items[n]; if (it) glows.append(s("circle", { cx: it.x, cy: it.y, r: CATALOGUE[it.kind].lamp.night ? 0.8 : CATALOGUE[it.kind].lamp.range * 0.8, fill: "url(#rooms-glow)", class: "glow" })); }
    kids.push(glows);
    if (moment && !moment.away) {
      if (moment.part.path.length > 1) kids.push(s("polyline", { points: moment.part.path.map((p) => p.join(",")).join(" "), class: "path" }));
      kids.push(s("circle", { cx: moment.at[0], cy: moment.at[1], r: Math.max(0.2, guest.radius * 0.8), fill: guest.colour, class: "guest" }), s("text", { x: moment.at[0], y: moment.at[1] + 0.06, class: "guest-letter" }, guest.short.replace(/^the /, "")[0].toUpperCase()));
    }
    // North, and a metre.
    kids.push(s("text", { x: room.w + PAD - 0.08, y: -PAD + 0.2, class: "outside-label end strong" }, "N ↑"));
    kids.push(s("line", { x1: 0, y1: tall + PAD - 0.14, x2: 1, y2: tall + PAD - 0.14, class: "metre" }), s("text", { x: 0.5, y: tall + PAD - 0.2, class: "outside-label" }, "1 m"));
    plan.replaceChildren(...kids);
  }

  // ---------- the rest of the page ----------

  const root = h("article", { class: "object rooms" });
  // The plan and its clock are made once and kept, so dragging a thing or the clock is never cut short by a redraw.
  const playButton = h("button", { class: "clay-button rooms-play", onclick: () => play() }, "Play");
  const slider = h("input", { type: "range", step: 0.125, "aria-label": "Time of the stay", oninput: (e) => { stop(); state.t = Number(e.target.value); render(); } });
  const timeNow = h("span", { class: "rooms-time" });
  const doing = h("p", { class: "rooms-doing" });
  const stage = h("div", { class: "rooms-stage clay-surface" }, plan, h("div", { class: "rooms-clock" }, playButton, slider, timeNow), doing);

  function moodlet(c) {
    return h("li", { class: `rooms-moodlet ${c.tone}` },
      h("span", { class: "rooms-moodlet-title" }, c.title),
      h("span", { class: "rooms-moodlet-cause" }, c.cause));
  }

  function render() {
    const { guest, room, result } = state;
    drawPlan();
    const picked = state.items[state.selected], kind = picked && CATALOGUE[picked.kind];
    const info = picked && result?.items[state.selected];
    const moment = momentAt(result, state.t);
    const weightOf = Object.fromEntries(result.needs.map((n) => [n.id, n.weight]));
    const pull = (c) => (weightOf[c.need] || 0) * c.weight * (1 - c.score);
    const gripes = result.checks.filter((c) => c.tone === "gripe" && weightOf[c.need]).sort((a, b) => pull(b) - pull(a));
    const glads = result.checks.filter((c) => c.tone === "glad" && weightOf[c.need]);
    const lowest = result.needs.slice().sort((a, b) => a.score - b.score)[0];
    const left = guest.budget - result.cost;

    const why = !info ? null
      : info.needsPower && !info.outlet ? "Not plugged in: no free socket within reach of its cord."
      : mountOf(kind) === "top" && info.on === null ? (kind.tops === "soft" ? "Lying on the floor: it wants to be on a bed or an armchair." : "Standing on the floor: it wants a table, a desk or a chest of drawers under it.")
      : info.reachable === false ? `${guest.short[0].toUpperCase()}${guest.short.slice(1)} can't get to it.` : null;

    playButton.textContent = state.playing ? "Pause" : "Play";
    slider.min = result.t0; slider.max = result.t1;
    if (Number(slider.value) !== state.t) slider.value = state.t;
    timeNow.textContent = clock(state.t);
    doing.replaceChildren(h("strong", {}, moment.part.label), moment.away ? " (not in the room)" : "");

    const fitted = state.items.map((it, n) => [it, n]).filter(([it]) => mountOf(CATALOGUE[it.kind]) === "fitted");
    const groups = [...new Set(Object.values(CATALOGUE).map((k) => k.group))];

    root.replaceChildren(...[
      h("a", { class: "back", href: "#/" }, "← Everything"),
      h("h1", {}, "Rooms"),
      h("p", { class: "lede" }, "You are the inn's room designer. Pick a guest, pick a room, and furnish it for them. Then watch them live their stay in it, hour by hour: the sun comes round, the lounge gets loud, the lights go out. They'll tell you how it went."),

      h("div", { class: "versions rooms-pick", role: "group", "aria-label": "Guest" }, GUESTS.map((g) =>
        h("button", { class: "chip clay-chip", "aria-pressed": String(g === guest), onclick: () => load(g, state.room) }, g.name.replace(/, the lamplighters| and little Pip/, "")))),
      h("section", { class: "rooms-brief clay-surface" },
        h("div", { class: "rooms-brief-head" },
          h("span", { class: "rooms-face", style: `background:${guest.colour}` }, guest.short.replace(/^the /, "")[0].toUpperCase()),
          h("div", {}, h("h2", {}, guest.name), h("p", {}, guest.who))),
        h("ul", {}, guest.brief.map((line) => h("li", {}, line))),
        h("p", { class: "hint" }, `Brings ${guest.luggage.map((l) => l.name).join(", ")}. ${guest.like}`)),

      h("div", { class: "versions rooms-pick", role: "group", "aria-label": "Room" }, ROOMS.map((r) =>
        h("button", { class: "chip clay-chip", "aria-pressed": String(r === room), onclick: () => load(state.guest, r) }, r.name))),
      h("details", { class: "rooms-about-room" },
        h("summary", {}, `${room.name}: ${room.where}`),
        h("ul", {}, room.traits.map((t) => h("li", {}, t)))),

      h("div", { class: "rooms-status clay-surface" },
        h("div", { class: "rooms-stars", title: `mood ${result.mood.toFixed(2)}` }, h("span", { class: "rooms-stars-row" }, stars(result.stars)), h("span", { class: "hint" }, `${guest.short}'s stay`)),
        h("div", { class: `rooms-money${left < 0 ? " over" : ""}` }, h("strong", {}, `${result.cost}`), ` of ${guest.budget} credits`, h("span", { class: "hint" }, left < 0 ? `${-left} over` : `${left} left`))),
      state.note ? h("p", { class: `rooms-note${state.note.delta > 0 ? " up" : state.note.delta < 0 ? " down" : ""}`, role: "status" }, state.note.delta ? h("strong", {}, `${state.note.delta > 0 ? "+" : "−"}${Math.abs(state.note.delta)} ★  `) : null, state.note.text) : null,
      result.problems.length ? h("p", { class: "rooms-note down" }, result.problems[0]) : null,

      stage,

      picked ? h("div", { class: "rooms-tools clay-surface" },
        h("div", { class: "rooms-tools-name" }, h("strong", {}, kind.name), h("span", { class: "hint" }, ` ${kind.price} credits`)),
        why ? h("p", { class: "rooms-why" }, why) : null,
        h("div", { class: "toggles" },
          picked.x !== undefined && mountOf(kind) !== "wall" && kind.w !== kind.d ? h("button", { class: "clay-button clay-button--soft toggle", onclick: turn }, "Turn") : null,
          picked.x !== undefined && mountOf(kind) !== "wall" && kind.w === kind.d && (kind.seat || kind.bed) ? h("button", { class: "clay-button clay-button--soft toggle", onclick: turn }, "Turn") : null,
          mountOf(kind) === "window" && room.windows.length > 1 ? h("button", { class: "clay-button clay-button--soft toggle", onclick: () => {
            for (let step = 1; step <= room.windows.length; step++) { const next = (picked.window + step) % room.windows.length; if (!state.items.some((it) => it.kind === picked.kind && it.window === next)) { picked.window = next; break; } }
            changed();
          } }, "Next window") : null,
          kind.motifable ? h("button", { class: "clay-button clay-button--soft toggle", "aria-pressed": String(!!picked.motif), title: MOTIF.about, onclick: () => { picked.motif = !picked.motif; changed(); } }, picked.motif ? "House pattern: on" : "House pattern: off") : null,
          h("button", { class: "clay-button clay-button--soft toggle", onclick: remove }, "Take out"))) : null,
      fitted.length ? h("p", { class: "rooms-fitted" }, "Fitted: ", fitted.map(([it, n]) => h("button", { class: "chip clay-chip", onclick: () => { state.selected = n; remove(); } }, `${CATALOGUE[it.kind].name} ×`))) : null,

      h("div", { class: "versions rooms-modes", role: "tablist", "aria-label": "Mode" },
        h("button", { class: "chip clay-chip", role: "tab", "aria-pressed": String(state.mode === "furnish"), onclick: () => { state.mode = "furnish"; render(); } }, "Furnish"),
        h("button", { class: "chip clay-chip", role: "tab", "aria-pressed": String(state.mode === "live"), onclick: () => { state.mode = "live"; render(); } }, "Live"),
        h("span", { class: "hint" }, "Build and Landscape come later")),

      state.mode === "furnish" ? h("section", { class: "rooms-furnish" },
        h("div", { class: "versions", role: "group", "aria-label": "Catalogue" }, groups.map((group) =>
          h("button", { class: "chip clay-chip", "aria-pressed": String(group === state.group), onclick: () => { state.group = group; render(); } }, group))),
        h("div", { class: "rooms-shelf" }, Object.entries(CATALOGUE).filter(([, k]) => k.group === state.group).map(([id, k]) =>
          h("button", { class: `rooms-thing clay-surface${k.price > left ? " dear" : ""}`, "data-kind": id, onclick: () => add(id) },
            h("span", { class: "rooms-thing-name" }, k.name),
            h("span", { class: "rooms-thing-size" }, k.w ? `${k.w} × ${k.d} m` : mountOf(k) === "window" ? "per window" : "fitted"),
            h("span", { class: "rooms-thing-price" }, `${k.price}`)))),
        h("h3", {}, "Zone kits"),
        h("div", { class: "rooms-shelf" }, KITS.map((kit) => {
          const price = kit.pieces.reduce((sum, [id]) => sum + CATALOGUE[id].price, 0);
          return h("button", { class: `rooms-thing clay-surface${price > left ? " dear" : ""}`, "data-kit": kit.id, onclick: () => addKit(kit) },
            h("span", { class: "rooms-thing-name" }, kit.name), h("span", { class: "rooms-thing-size" }, kit.about), h("span", { class: "rooms-thing-price" }, `${price}`));
        })),
        h("h3", {}, gripes.length ? `What would bother ${guest.short}` : `Nothing would bother ${guest.short}`),
        h("ul", { class: "rooms-moodlets" }, gripes.slice(0, 6).map(moodlet)),
        gripes.length > 6 ? h("p", { class: "hint" }, `and ${gripes.length - 6} more. The Live tab has them hour by hour.`) : null,
        h("p", { class: "hint" }, `${glads.length} things going well. Tap a thing in the plan to turn it or take it out; drag to move it. Small things go on whatever you have selected.`),
        h("div", { class: "toggles rooms-ends" },
          EXAMPLES[key()]?.length ? h("button", { class: "clay-button clay-button--soft toggle", onclick: () => { state.items = EXAMPLES[key()].map((it) => ({ ...it })); state.selected = -1; changed(); } }, "Show the housekeeper's own layout") : null,
          state.items.length ? h("button", { class: "clay-button clay-button--soft toggle", onclick: () => { state.items = []; state.selected = -1; changed(); } }, "Clear the room") : null))
      : h("section", { class: "rooms-live" },
        h("h3", {}, `How ${guest.short} feels at ${clock(state.t)}`),
        moment.felt.length ? h("ul", { class: "rooms-moodlets" }, moment.felt.slice().sort((a, b) => b.t0 - a.t0).map(moodlet)) : h("p", { class: "hint" }, "Nothing yet. Press Play, or drag the clock."),
        h("h3", {}, "Needs"),
        h("p", { class: "hint" }, "The weakest need weighs the most: one thing done badly is not made up for by another done twice."),
        h("div", { class: "rooms-needs" }, result.needs.map((need) =>
          h("details", { class: `rooms-need${need === lowest ? " lowest" : ""}` },
            h("summary", {},
              h("span", { class: "rooms-need-name" }, need.name, h("span", { class: "hint" }, need.weight >= 2.5 ? " · matters most" : need.weight <= 1 ? " · matters a little" : "")),
              h("span", { class: "rooms-bar" }, h("span", { style: `width:${Math.round(need.score * 100)}%`, class: need.score < 0.45 ? "low" : need.score < 0.75 ? "mid" : "" })),
              h("span", { class: "rooms-need-score" }, `${Math.round(need.score * 100)}`)),
            need === lowest ? h("p", { class: "rooms-holding" }, "This is what is holding the stay back.") : null,
            h("ul", { class: "rooms-moodlets" }, need.checks.slice().sort((a, b) => a.score - b.score).map((c) => h("li", { class: `rooms-moodlet ${c.tone}` }, h("span", { class: "rooms-moodlet-title" }, `${c.title} · ${Math.round(c.score * 100)}`), h("span", { class: "rooms-moodlet-cause" }, c.cause))))))),
        h("h3", {}, "Checkout"),
        result.valid
          ? (state.reviewed ? reviewCard() : h("button", { class: "clay-button rooms-checkout", onclick: () => { state.reviewed = true; stop(); state.t = result.t1; render(); } }, "Check out and read the review"))
          : h("p", { class: "rooms-note down" }, result.overBudget ? `The room is ${result.overBudget} credits over what this booking pays for. Take something out before ${guest.short} arrives.` : result.problems[0])),
    ].filter(Boolean));
  }

  function reviewCard() {
    const r = review(state.result, state.guest);
    return h("figure", { class: "rooms-review clay-surface" },
      h("div", { class: "rooms-stars-row big" }, stars(r.stars)),
      h("blockquote", {}, r.lines.map((line) => h("p", {}, line))),
      h("figcaption", {}, `${r.by}, ${state.room.name}`));
  }

  // What the page test steers by.
  window.forgeRooms = {
    state: () => ({ guest: state.guest.id, room: state.room.id, items: state.items, selected: state.selected, t: state.t, mode: state.mode, stars: state.result.stars, mood: state.result.mood, cost: state.result.cost, valid: state.result.valid, gripes: state.result.checks.filter((c) => c.tone === "gripe").map((c) => c.title), note: state.note?.text || null }),
    set: (items) => { state.items = items; state.selected = -1; changed(); },
    at: (t) => { state.t = t; render(); },
  };

  load(state.guest, state.room);
  root.dispose = () => { stop(); delete window.forgeRooms; };
  return root;
}
