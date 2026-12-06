// Forge gallery: Rooms. #/rooms[/<guest>[/<room>]]
//
// You are the inn's room designer, and the guest is the game. Pick a guest and a room, furnish it from the
// catalogue, set out the things they brought, and watch them live their stay in it: where they go, what they
// notice, how each part of it feels and why, and the review they leave.
//
// This file is only the page: the plan you drag things about on, the catalogue, the clock, the moodlets.
// The judging is gallery/rooms-engine.js (no page in it, tested by scripts/rooms/test_rooms.mjs) and the
// things, rooms and guests are gallery/rooms-data.js.
//
// Two promises the page keeps:
//   Nothing you do to a thing is refused. Put it down, drag it, turn it: it goes where you say. If it then
//   overlaps something or sticks out of the room it is drawn in red with the reason on it, the stay notes that
//   it can't be used, and you put it right when you like.
//   Every moodlet can be asked why. Tap it and the plan shows what it was judged on (the hour, the sun patch,
//   the path walked, the lamps that counted, the line of sight), with the rule in plain words and a button to
//   say you disagree. Disagreements are kept in rooms/feedback.json for tuning the rules.
//
// The game's modes are named the way The Sims and Animal Crossing name theirs. Two exist so far:
//   Furnish   furniture and decor, and the guest's own things (here)
//   Live      the simulated stay (here)
//   Build     walls, doors, windows, stairs (later; rooms are fixed for now)
//   Landscape the garden (later; the patio is the only outdoors so far)
import { simulate, momentAt, review, sunPatch, sunAt, opening, boxOf, clock, SOCKETS } from "./rooms-engine.js";
import { CATALOGUE, KITS, ROOMS, GUESTS, ANSWERS, MOTIF } from "./rooms-data.js";

const SVG = "http://www.w3.org/2000/svg";
const SNAP = 0.125;
const PAD = 0.55;         // metres of margin round the plan, for the labels outside the walls
const GROUP_COLOURS = { "Their things": "#f2b8a2", "Beds": "#e1cfb6", "Light": "#f1dc94", "Sit and work": "#cbd6c1", "Luggage and clothes": "#cdbba6", "Windows and walls": "#bcc8da", "Comforts": "#dcc4d2", "Patio": "#bfd3b6" };
const STORE = "forge-rooms-v2";
const SUN_HOURS = [8, 10, 12, 14, 16, 18];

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
const cap = (text) => text[0].toUpperCase() + text.slice(1);
const whose = (name) => (name.endsWith("s") ? `${name}'` : `${name}'s`);

function saved() { try { return JSON.parse(localStorage.getItem(STORE)) || {}; } catch { return {}; } }
function save(all) { try { localStorage.setItem(STORE, JSON.stringify(all)); } catch { /* a private window: nothing is kept */ } }

export function roomsPage({ h, wantedGuest, wantedRoom }) {
  const state = {
    guest: GUESTS.find((g) => g.id === wantedGuest) || GUESTS[0],
    room: ROOMS.find((r) => r.id === wantedRoom) || ROOMS[3],
    items: [], selected: -1, mode: "furnish", group: "Their things",
    t: 0, playing: null, result: null, note: null, reviewed: false,
    shown: null,          // the moodlet or delight whose evidence is on the plan
    sunToday: false,      // draw the sun's patches through the day
    disagreeing: null,    // the id of the line a note is being written for
    said: new Set(),      // lines already disagreed with
  };
  const layouts = saved();
  const key = () => `${state.guest.id}@${state.room.id}`;
  const zones = () => ({ indoors: { x0: 0, y0: 0, x1: state.room.w, y1: state.room.d }, patio: state.room.patio || null });
  const things = () => ({ ...state.guest.belongings, ...CATALOGUE }); // what can be in this guest's room
  const kindOf = (it) => things()[it.kind];

  // ---------- the layout: adding, moving, turning. Nothing here is ever refused. ----------

  const boxAt = (it) => boxOf(it, kindOf(it));
  const solid = (it) => mountOf(kindOf(it)) === "floor" && !kindOf(it).flat;

  /** Would this thing be in order where it is? Only used to choose a good spot for a new thing. */
  function fits(it) {
    const kind = kindOf(it), mount = mountOf(kind);
    if (mount === "fitted" || mount === "window") return true;
    const box = boxAt(it), { indoors, patio } = zones();
    const where = kind.outdoor === "only" ? [patio] : kind.outdoor === "both" || mount === "top" ? [indoors, patio] : [indoors];
    if (!where.some((z) => z && inside(box, z))) return false;
    if (!solid(it)) return true;
    return !state.items.some((other) => other !== it && other.x !== undefined && solid(other) && overlap(box, boxAt(other)));
  }
  const takes = (surface, kind) => solid(surface) && (kind.tops === "soft" ? kindOf(surface).soft : kindOf(surface).surface);
  const riders = (it) => (kindOf(it).surface || kindOf(it).soft) && solid(it)
    ? state.items.filter((top) => top.x !== undefined && mountOf(kindOf(top)) === "top" && top.x >= boxAt(it).x0 && top.x <= boxAt(it).x1 && top.y >= boxAt(it).y0 && top.y <= boxAt(it).y1) : [];

  /** A wall thing goes flat against a wall: the nearest, or the one named. */
  function toWall(it, wall) {
    const { w, d } = state.room, depth = kindOf(it).d / 2, half = kindOf(it).w / 2;
    wall = wall || [["N", it.y], ["S", d - it.y], ["W", it.x], ["E", w - it.x]].sort((a, b) => a[1] - b[1])[0][0];
    const along = (v, max) => Math.max(half, Math.min(max - half, snap(v)));
    if (wall === "N") Object.assign(it, { rot: 0, y: depth, x: along(it.x, w) });
    if (wall === "S") Object.assign(it, { rot: 180, y: d - depth, x: along(it.x, w) });
    if (wall === "W") Object.assign(it, { rot: 270, x: depth, y: along(it.y, d) });
    if (wall === "E") Object.assign(it, { rot: 90, x: w - depth, y: along(it.y, d) });
  }
  const wallOf = (it) => ({ 0: "N", 90: "E", 180: "S", 270: "W" })[((it.rot || 0) % 360 + 360) % 360];

  /** Somewhere free to set a new thing down, nearest to a point. Null when there is nowhere free. */
  function freeSpot(kindId, aim, zone) {
    const kind = things()[kindId];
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

  /** A free place on a surface for a small thing, or null. */
  function spotOn(surface, kindId, skip) {
    const kind = things()[kindId], box = boxAt(surface), on = riders(surface).filter((it) => it !== skip);
    for (let y = box.y0 + kind.d / 2; y <= box.y1 - kind.d / 2 + 1e-6; y += SNAP) {
      for (let x = box.x0 + kind.w / 2; x <= box.x1 - kind.w / 2 + 1e-6; x += SNAP) {
        const it = { kind: kindId, x, y, rot: 0 };
        if (!on.some((other) => overlap(boxAt(it), boxAt(other)))) return it;
      }
    }
    return null;
  }

  /** Where a new thing goes. Always somewhere: a good free spot if there is one, the middle of the room if not. */
  function place(kindId) {
    const kind = things()[kindId], mount = mountOf(kind), { indoors, patio } = zones();
    if (mount === "fitted") return { kind: kindId };
    if (mount === "window") {
      const free = state.room.windows.findIndex((win, n) => !state.items.some((it) => it.kind === kindId && it.window === n));
      return { kind: kindId, window: Math.max(0, free) };
    }
    const zone = kind.outdoor === "only" && patio ? patio : indoors;
    const middle = [(zone.x0 + zone.x1) / 2, (zone.y0 + zone.y1) / 2];
    if (mount === "top") {
      // Small things go on the surface you have selected, or the first one with room, or the floor.
      const picked = state.items[state.selected];
      for (const surface of [picked, ...state.items].filter((it) => it && it.x !== undefined && takes(it, kind))) {
        const spot = spotOn(surface, kindId);
        if (spot) return spot;
      }
      say(kind.tops === "soft" ? `The ${kind.name.toLowerCase()} wants a bed or a soft chair to lie on. It is on the floor for now.` : `Nothing to stand the ${(kind.plain || kind.name).toLowerCase()} on yet. It is on the floor for now.`);
      return { kind: kindId, x: snap(middle[0]), y: snap(middle[1]), rot: 0 };
    }
    if (mount === "wall") {
      const taken = state.items.filter((it) => it.x !== undefined && mountOf(kindOf(it)) === "wall").map(boxAt);
      const gaps = [state.room.door, state.room.bath, ...state.room.windows].map((o) => { const g = opening(state.room, o); return { x0: Math.min(g.a[0], g.b[0]) - 0.15, y0: Math.min(g.a[1], g.b[1]) - 0.15, x1: Math.max(g.a[0], g.b[0]) + 0.15, y1: Math.max(g.a[1], g.b[1]) + 0.15 }; });
      const tries = [];
      for (let v = 0.375; v < Math.max(state.room.w, state.room.d); v += 0.25) tries.push([v, 0, "N"], [state.room.w, v, "E"], [v, state.room.d, "S"], [0, v, "W"]);
      let first = null;
      for (const [x, y, wall] of tries) {
        const it = { kind: kindId, x, y, rot: 0 };
        toWall(it, wall);
        first = first || it;
        if (inside(boxAt(it), indoors) && ![...taken, ...gaps].some((b) => overlap(boxAt(it), b))) return it;
      }
      return first;
    }
    return freeSpot(kindId, middle, zone) || { kind: kindId, x: snap(middle[0]), y: snap(middle[1]), rot: 0 };
  }

  function add(kindId) {
    const kind = things()[kindId];
    // Things there is only one of (a guest's own, the fitted ones): a second tap finds the first.
    const once = kind.own || mountOf(kind) === "fitted";
    const have = state.items.findIndex((it) => it.kind === kindId);
    if (once && have >= 0) { state.selected = have; say(kind.own ? `${kind.name} is already out. It is selected: drag it, or take it out.` : `The ${kind.name.toLowerCase()} are already fitted.`); return render(); }
    state.items.push(place(kindId));
    state.selected = state.items.length - 1;
    changed();
  }

  function addKit(kit) {
    const { indoors, patio } = zones();
    const zone = kit.outdoor && patio ? patio : indoors;
    // Look for a middle where every floor piece of the kit fits; failing that, the middle of the room.
    const before = state.items.length;
    const middle = [(zone.x0 + zone.x1) / 2, (zone.y0 + zone.y1) / 2];
    const spots = [];
    for (let y = zone.y0; y <= zone.y1; y += SNAP * 2) for (let x = zone.x0; x <= zone.x1; x += SNAP * 2) spots.push([x, y]);
    spots.sort((a, b) => Math.hypot(a[0] - middle[0], a[1] - middle[1]) - Math.hypot(b[0] - middle[0], b[1] - middle[1]));
    const make = ([x, y]) => kit.pieces.map(([kind, dx, dy, rot]) => { const it = { kind, x: x + dx, y: y + dy, rot }; if (mountOf(CATALOGUE[kind]) === "wall") toWall(it); return it; });
    let made = null;
    for (const spot of spots) {
      const tried = make(spot);
      state.items.push(...tried);
      const ok = tried.every((it) => fits(it));
      state.items.length = before;
      if (ok) { made = tried; break; }
    }
    state.items.push(...(made || make(middle)));
    state.selected = before;
    changed();
  }

  /** Turn a thing a quarter, about its own middle. Whatever stands on it turns with it. */
  function turn() {
    const it = state.items[state.selected];
    if (!it) return;
    const kind = kindOf(it), mount = mountOf(kind);
    if (mount === "fitted") return;
    if (mount === "window") { it.window = (it.window + 1) % state.room.windows.length; return changed(); }
    if (mount === "wall") { // a thing on a wall turns to the next wall round
      const next = { N: "E", E: "S", S: "W", W: "N" }[wallOf(it)];
      const share = wallOf(it) === "N" || wallOf(it) === "S" ? it.x / state.room.w : it.y / state.room.d;
      if (next === "N" || next === "S") it.x = share * state.room.w; else it.y = share * state.room.d;
      toWall(it, next);
      return changed();
    }
    const on = riders(it);
    it.rot = ((it.rot || 0) + 90) % 360;
    for (const top of on) { const dx = top.x - it.x, dy = top.y - it.y; top.x = it.x - dy; top.y = it.y + dx; }
    changed();
  }

  /** Move a small thing to the next surface that has room for it. */
  function nextSurface() {
    const it = state.items[state.selected];
    if (!it) return;
    const kind = kindOf(it);
    const surfaces = state.items.filter((x) => x.x !== undefined && takes(x, kind));
    const now = surfaces.findIndex((surface) => riders(surface).includes(it));
    for (let step = 1; step <= surfaces.length; step++) {
      const spot = spotOn(surfaces[(now + step + surfaces.length) % surfaces.length], it.kind, it);
      if (spot) { it.x = spot.x; it.y = spot.y; return changed(); }
    }
    say("There is no other surface with room for it yet.");
    render();
  }

  function remove() {
    if (!state.items[state.selected]) return;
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
    state.shown = null;
    if (before) {
      const titles = (res, tone) => new Map(res.checks.filter((c) => c.tone === tone).map((c) => [c.id, c]));
      const gripesWere = titles(before, "gripe"), gripesAre = titles(after, "gripe"), gladWere = titles(before, "glad"), gladAre = titles(after, "glad");
      const fixed = [...gripesWere.keys()].filter((id) => !gripesAre.has(id)).map((id) => gripesWere.get(id).title);
      const fresh = [...gripesAre.keys()].filter((id) => !gripesWere.has(id)).map((id) => gripesAre.get(id).title);
      const won = [...gladAre.keys()].filter((id) => !gladWere.has(id)).map((id) => gladAre.get(id).title);
      const wasFound = new Set(before.delights.filter((d) => d.found).map((d) => d.id));
      const delighted = after.delights.filter((d) => d.found && !wasFound.has(d.id));
      const lost = before.delights.filter((d) => d.found && !after.delights.find((x) => x.id === d.id)?.found);
      const delta = after.stars - before.stars;
      const bits = [];
      if (delighted.length) bits.push(`${cap(state.guest.short)} will love that: ${delighted.map((d) => d.title).join(", ")}.`);
      if (lost.length) bits.push(`No longer: ${lost.map((d) => d.title).join(", ")}.`);
      if (won.length) bits.push(`New: ${won.slice(0, 2).join(", ")}.`);
      if (fixed.length) bits.push(`Gone: ${fixed.slice(0, 2).join(", ")}.`);
      if (fresh.length) bits.push(`Now a problem: ${fresh.slice(0, 2).join(", ")}.`);
      if (bits.length || delta) state.note = { text: bits.join(" ") || (delta > 0 ? "A little better." : "A little worse."), delta, delight: delighted.length > 0 };
    }
    render();
  }
  function say(text) { state.note = { text, delta: 0 }; }

  function load(guest, room, items) {
    stop();
    state.guest = guest; state.room = room;
    const all = { ...guest.belongings, ...CATALOGUE };
    state.items = (items || layouts[key()] || []).filter((it) => all[it.kind]).map((it) => ({ ...it }));
    state.selected = -1; state.note = null; state.reviewed = false; state.shown = null; state.disagreeing = null;
    state.group = "Their things";
    state.result = null;
    run();
    if (items) { layouts[key()] = state.items; save(layouts); }
    state.t = state.result.t0;
    history.replaceState(null, "", `#/rooms/${guest.id}/${room.id}`);
    render();
  }

  function stop() { if (state.playing) clearInterval(state.playing); state.playing = null; }
  function play() {
    if (state.playing) { stop(); return render(); }
    state.shown = null;
    if (state.t >= state.result.t1 - 0.01) state.t = state.result.t0;
    state.playing = setInterval(() => {
      state.t = Math.min(state.result.t1, state.t + 0.125);
      if (state.t >= state.result.t1) stop();
      render();
    }, 110);
    render();
  }

  /** Show on the plan what a moodlet or a delight was judged on, at its hour. Tap again to put it away. */
  function show(what) {
    stop();
    if (state.shown && state.shown.id === what.id) { state.shown = null; return render(); }
    state.shown = what;
    const t = what.ev ? what.ev.t : what.t;
    if (typeof t === "number") state.t = Math.max(state.result.t0, Math.min(state.result.t1, t));
    render();
    plan.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }

  async function disagree(kind, line, note) {
    const body = {
      guest: state.guest.id, room: state.room.id, kind, id: line.id, title: line.title || "", text: line.text, rule: line.rule || "", note,
      score: line.score, stars: state.result.stars, hour: line.hour, items: state.items,
    };
    state.said.add(line.id);
    state.disagreeing = null;
    render();
    try {
      const answer = await fetch("api/rooms/disagree", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      if (!answer.ok) throw new Error(String(answer.status));
    } catch {
      state.said.delete(line.id);
      say("That disagreement could not be saved. The gallery may not be running.");
      render();
    }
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
    const was = state.selected === n;
    state.selected = n;
    if (it.x === undefined) return render();
    event.preventDefault();
    const [x, y] = toMetres(event);
    const on = riders(it);
    drag = { n, it, was, at: [x, y], dx: it.x - x, dy: it.y - y, tops: on.map((top) => ({ top, dx: top.x - it.x, dy: top.y - it.y })), moved: false, pointer: event.pointerId };
    plan.setPointerCapture(event.pointerId);
    render();
  }
  plan.addEventListener("pointermove", (event) => {
    if (!drag || event.pointerId !== drag.pointer) return;
    const [x, y] = toMetres(event);
    const kind = kindOf(drag.it), box = boxAt(drag.it);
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
    if (d.moved) return changed(); // it stays where it was put, in order or not
    if (d.was) {
      // A second tap on the same spot picks the next thing in the pile: the table under the lamp, the clock beside it.
      const pile = state.items.map((it, n) => [it, n]).filter(([it]) => it.x !== undefined && (() => { const b = boxAt(it); return d.at[0] >= Math.min(b.x0, it.x - 0.16) && d.at[0] <= Math.max(b.x1, it.x + 0.16) && d.at[1] >= Math.min(b.y0, it.y - 0.16) && d.at[1] <= Math.max(b.y1, it.y + 0.16); })()).map(([, n]) => n);
      if (pile.length > 1) state.selected = pile[(pile.indexOf(d.n) + 1) % pile.length];
    }
    render();
  };
  plan.addEventListener("pointerup", endDrag);
  plan.addEventListener("pointercancel", endDrag);
  plan.addEventListener("pointerdown", (event) => { if (event.target === plan || event.target.dataset.floor) { state.selected = -1; state.shown = null; render(); } });

  function itemShape(it, n, info) {
    const kind = kindOf(it), box = boxAt(it), mount = mountOf(kind);
    const w = box.x1 - box.x0, d = box.y1 - box.y0;
    const bad = info && info.trouble;
    const g = s("g", { class: `rooms-item${n === state.selected ? " selected" : ""}${kind.flat ? " flat" : ""}${mount === "top" ? " top" : ""}${kind.own ? " own" : ""}${bad ? " invalid" : ""}`, "data-n": n, "data-kind": it.kind });
    const fill = GROUP_COLOURS[kind.group];
    const round = kind.lamp || kind.touch === "plant" || kind.fan || kind.clock || it.kind === "own:mic" || it.kind === "own:teacup";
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
    if (Math.min(w, d) >= 0.45 && Math.max(w, d) >= 0.7 && (!kind.flat || kind.own)) {
      const words = kind.label || (kind.plain ? cap(kind.plain) : kind.name).replace("End-of-bed ", "").replace("Chest of drawers", "Drawers").replace("Long sturdy bed", "Long bed").replace("Luggage rack", "Rack").replace("Garden ", "").replace("Bedside table", "Table").replace("Folding screen", "Screen").replace("Practice board", "Board");
      const tall = d > w * 1.2;
      g.append(s("text", { x: it.x, y: it.y + (kind.bed ? 0.25 : 0), class: "label", transform: tall && !kind.bed ? `rotate(90 ${it.x} ${it.y})` : null }, words));
    }
    if (kind.own) g.append(s("text", { x: box.x1 - 0.02, y: box.y0 + 0.1, class: "heart" }, "♥"));
    // Why it isn't doing anything.
    const idle = info && !bad && ((info.needsPower && !info.outlet) || (mount === "top" && info.on === null) || info.reachable === false);
    if (idle) g.append(s("circle", { cx: box.x1, cy: box.y0, r: 0.09, class: "trouble" }), s("text", { x: box.x1, y: box.y0 + 0.055, class: "trouble-mark" }, "!"));
    // A bigger target for a thumb, except for small things standing on something: those must not hide what they stand on.
    const reach = mount === "top" ? 0.16 : 0.22;
    g.append(s("rect", { x: Math.min(box.x0, it.x - reach), y: Math.min(box.y0, it.y - reach), width: Math.max(w, reach * 2), height: Math.max(d, reach * 2), class: "grab" }));
    g.addEventListener("pointerdown", (event) => { event.stopPropagation(); startDrag(event, n); });
    g.addEventListener("touchstart", (event) => event.preventDefault(), { passive: false });
    return g;
  }

  /** The reason an out-of-order thing is out of order, written on it. */
  function troubleTag(it, info) {
    const box = boxAt(it), text = info.trouble;
    const wide = text.length * 0.085 + 0.16, x = Math.max(-PAD + 0.05, Math.min(state.room.w + PAD - wide - 0.05, it.x - wide / 2));
    return s("g", { class: "trouble-tag" }, s("rect", { x, y: box.y0 - 0.27, width: wide, height: 0.24, rx: 0.06 }), s("text", { x: x + wide / 2, y: box.y0 - 0.1 }, text));
  }

  /** A speech bubble over the guest. */
  function bubbleShape(at, text, room) {
    const words = text.split(" "), lines = [""];
    for (const word of words) { if ((lines[lines.length - 1] + " " + word).length > 26 && lines[lines.length - 1]) lines.push(word); else lines[lines.length - 1] = (lines[lines.length - 1] + " " + word).trim(); }
    const wide = Math.min(room.w + PAD, Math.max(...lines.map((l) => l.length)) * 0.092 + 0.3), high = lines.length * 0.23 + 0.16;
    const x = Math.max(-PAD + 0.05, Math.min(room.w + PAD - wide - 0.05, at[0] - wide / 2));
    const y = at[1] - 0.45 - high < -PAD + 0.05 ? at[1] + 0.4 : at[1] - 0.45 - high;
    return s("g", { class: "bubble" }, s("rect", { x, y, width: wide, height: high, rx: 0.12 }),
      lines.map((l, i) => s("text", { x: x + wide / 2, y: y + 0.24 + i * 0.23 }, l)));
  }

  function drawPlan() {
    const { room, guest, result } = state;
    const tall = room.patio ? room.patio.y1 : room.d;
    plan.setAttribute("viewBox", `${-PAD} ${-PAD} ${room.w + PAD * 2} ${tall + PAD * 2}`);
    const kids = [];
    const moment = result ? momentAt(result, state.t) : null;
    const ev = state.shown ? state.shown.ev || { items: state.shown.items } : null;
    const picked = state.items[state.selected];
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
      const blackout = state.items.some((it) => it.kind === "blackout" && it.window === n), sheer = state.items.some((it) => it.kind === "sheer" && it.window === n);
      // While a thing is being dragged, or when asked: where the sun will fall through today, hour by hour.
      if ((drag?.moved || state.sunToday) && !sheer) for (const hour of SUN_HOURS) {
        const quad = sunPatch(room, win, hour);
        if (!quad) continue;
        suns.append(s("polygon", { points: quad.map((p) => p.join(",")).join(" "), class: "sun ghost" }));
        const mid = [(quad[2][0] + quad[3][0]) / 2, (quad[2][1] + quad[3][1]) / 2], near = [(quad[0][0] + quad[1][0]) / 2, (quad[0][1] + quad[1][1]) / 2];
        const along = Math.min(1, 1.2 / (Math.hypot(mid[0] - near[0], mid[1] - near[1]) || 1));
        suns.append(s("text", { x: near[0] + (mid[0] - near[0]) * along, y: near[1] + (mid[1] - near[1]) * along, class: "sun-hour" }, clock(hour)));
      }
      const quad = sunPatch(room, win, state.t);
      if (quad && !(blackout && drawn)) suns.append(s("polygon", { points: quad.map((p) => p.join(",")).join(" "), class: `sun${sheer ? " soft" : ""}` }));
    });
    kids.push(suns);
    state.items.forEach((it, n) => { if (it.x !== undefined && kindOf(it).flat) kids.push(itemShape(it, n, result?.items[n])); });
    // Cords, so a plug across a walkway can be seen.
    if (result) for (const info of result.items) {
      const it = state.items[info.n];
      if (info.outlet && it && it.x !== undefined && mountOf(kindOf(it)) !== "wall") kids.push(s("line", { x1: it.x, y1: it.y, x2: info.outlet[0], y2: info.outlet[1], class: "cord" }));
    }
    // Walls with their openings.
    const gaps = { N: [], E: [], S: [], W: [] };
    for (const o of [room.door, room.bath, ...room.windows]) gaps[o.wall].push([o.at, o.at + o.width]);
    const ends = { N: [[0, 0], [room.w, 0]], E: [[room.w, 0], [room.w, room.d]], S: [[0, room.d], [room.w, room.d]], W: [[0, 0], [0, room.d]] };
    for (const [wall, [a]] of Object.entries(ends)) {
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
      kids.push(s("line", { x1: g.a[0], y1: g.a[1], x2: g.b[0], y2: g.b[1], class: `window${win.door ? " glass-door" : ""}${ev?.windows?.includes(n) ? " shown" : ""}` }));
      const out = [g.mid[0] - g.normal[0] * 0.3, g.mid[1] - g.normal[1] * 0.3];
      const side = win.wall === "W" || win.wall === "E";
      if (!win.door) kids.push(s("text", { x: out[0], y: out[1], class: "outside-label", transform: side ? `rotate(${win.wall === "W" ? -90 : 90} ${out[0]} ${out[1]})` : null }, win.looksAt));
      // Curtains hang just inside the glass.
      state.items.forEach((it, i) => {
        const kind = kindOf(it);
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
      const loud = (moment && src.hours.some(([a, b]) => { const hod = ((state.t % 24) + 24) % 24; return hod >= a && hod < b; })) || ev?.noise === src.name;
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
    const order = state.items.map((it, n) => [it, n]).filter(([it]) => it.x !== undefined && !kindOf(it).flat).sort((a, b) => (mountOf(kindOf(a[0])) === "top") - (mountOf(kindOf(b[0])) === "top"));
    for (const [it, n] of order) kids.push(itemShape(it, n, result?.items[n]));
    if (result) for (const piece of result.luggage) if (piece.where === "floor") kids.push(s("rect", { x: piece.box.x0, y: piece.box.y0, width: piece.box.x1 - piece.box.x0, height: piece.box.y1 - piece.box.y0, rx: 0.05, class: "stray" }), s("text", { x: (piece.box.x0 + piece.box.x1) / 2, y: (piece.box.y0 + piece.box.y1) / 2 + 0.04, class: "label small" }, piece.kind === "trunk" ? "trunk" : "case"));
    // A lamp's reach, while it is the thing in hand.
    if (picked && picked.x !== undefined && kindOf(picked).lamp) kids.push(s("circle", { cx: picked.x, cy: picked.y, r: kindOf(picked).lamp.range, class: "reach" }));
    // Night, lamplight, and the guest.
    const dark = sun ? (drawn ? 0.3 : Math.max(0, 0.25 - sun.height / 100)) : 0.42;
    if (dark > 0.01 && !drag) kids.push(s("rect", { x: 0, y: 0, width: room.w, height: room.d, class: "night", opacity: ev ? dark * 0.5 : dark }));
    const glows = s("g", { "clip-path": "url(#rooms-inside)" });
    for (const n of lit) { const it = state.items[n]; if (it && it.x !== undefined && kindOf(it).lamp) glows.append(s("circle", { cx: it.x, cy: it.y, r: kindOf(it).lamp.night ? 0.8 : kindOf(it).lamp.range * 0.8, fill: "url(#rooms-glow)", class: "glow" })); }
    kids.push(glows);
    // What a tapped moodlet was judged on.
    if (ev) {
      const shown = s("g", { class: "evidence" });
      for (const box of ev.boxes || []) shown.append(s("rect", { x: box.x0, y: box.y0, width: box.x1 - box.x0, height: box.y1 - box.y0, rx: 0.05, class: "ev-box" }));
      for (const n of ev.lamps || []) { const it = state.items[n]; if (it && it.x !== undefined && kindOf(it).lamp) shown.append(s("circle", { cx: it.x, cy: it.y, r: kindOf(it).lamp.range, class: "ev-reach" })); }
      for (const n of [...(ev.items || []), ...(ev.lamps || [])]) { const it = state.items[n]; if (it && it.x !== undefined) { const b = boxAt(it); shown.append(s("rect", { x: b.x0 - 0.06, y: b.y0 - 0.06, width: b.x1 - b.x0 + 0.12, height: b.y1 - b.y0 + 0.12, rx: 0.1, class: "ev-item" })); } }
      for (const [a, b] of ev.rays || []) shown.append(s("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], class: "ev-line" }), s("circle", { cx: b[0], cy: b[1], r: 0.07, class: "ev-dot" }));
      if (ev.line) shown.append(s("line", { x1: ev.line[0][0], y1: ev.line[0][1], x2: ev.line[1][0], y2: ev.line[1][1], class: "ev-line" }), s("circle", { cx: ev.line[1][0], cy: ev.line[1][1], r: 0.07, class: "ev-dot" }));
      if (ev.path && ev.path.length > 1) shown.append(s("polyline", { points: ev.path.map((p) => p.join(",")).join(" "), class: "ev-path" }));
      if (ev.at) shown.append(s("circle", { cx: ev.at[0], cy: ev.at[1], r: 0.2, class: "ev-at" }), s("circle", { cx: ev.at[0], cy: ev.at[1], r: 0.04, class: "ev-dot" }));
      kids.push(shown);
    }
    if (result) state.items.forEach((it, n) => { if (it.x !== undefined && result.items[n]?.trouble) kids.push(troubleTag(it, result.items[n])); });
    if (moment && !moment.away && !ev) {
      if (moment.part.path.length > 1) kids.push(s("polyline", { points: moment.part.path.map((p) => p.join(",")).join(" "), class: "path" }));
      kids.push(s("circle", { cx: moment.at[0], cy: moment.at[1], r: Math.max(0.2, guest.radius * 0.8), fill: guest.colour, class: "guest" }), s("text", { x: moment.at[0], y: moment.at[1] + 0.06, class: "guest-letter" }, guest.short.replace(/^the /, "")[0].toUpperCase()));
      if (moment.bubble && !drag) kids.push(bubbleShape(moment.at, moment.bubble.bubble, room));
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
  const slider = h("input", { type: "range", step: 0.125, "aria-label": "Time of the stay", oninput: (e) => { stop(); state.shown = null; state.t = Number(e.target.value); render(); } });
  const timeNow = h("span", { class: "rooms-time" });
  const doing = h("p", { class: "rooms-doing" });
  const marks = h("div", { class: "rooms-marks", "aria-hidden": "true" });
  const stage = h("div", { class: "rooms-stage clay-surface" }, plan, marks, h("div", { class: "rooms-clock" }, playButton, slider, timeNow), doing);

  /** "I disagree", with room for a word about why. */
  function disagreeBox(kind, line) {
    if (state.said.has(line.id)) return h("p", { class: "rooms-said" }, "Noted. Thank you: this is how the rules get better.");
    if (state.disagreeing !== line.id) return h("button", { class: "rooms-disagree", "data-disagree": line.id, onclick: (e) => { e.stopPropagation(); state.disagreeing = line.id; render(); } }, "I disagree");
    const note = h("textarea", { class: "rooms-disagree-note", rows: 2, placeholder: "Why? (you can leave this empty)", "aria-label": "Why you disagree" });
    return h("div", { class: "rooms-disagree-form" }, note,
      h("div", { class: "toggles" },
        h("button", { class: "clay-button clay-button--soft toggle", "data-send": line.id, onclick: () => disagree(kind, line, note.value) }, "Send"),
        h("button", { class: "clay-button clay-button--soft toggle", onclick: () => { state.disagreeing = null; render(); } }, "Never mind")));
  }

  /** A moodlet. Tap it to see on the plan what it was judged on, and the rule. */
  function moodlet(c, { withScore = false } = {}) {
    const open = state.shown && state.shown.id === c.id;
    return h("li", { class: `rooms-moodlet ${c.tone}${open ? " open" : ""}`, "data-check": c.id },
      h("button", { class: "rooms-moodlet-face", "aria-expanded": String(!!open), onclick: () => show(c) },
        h("span", { class: "rooms-moodlet-title" }, withScore ? `${c.title} · ${Math.round(c.score * 100)}` : c.title),
        h("span", { class: "rooms-moodlet-cause" }, c.cause),
        h("span", { class: "rooms-why-link" }, open ? "Shown on the plan above" : "Why?")),
      open ? h("div", { class: "rooms-rule" },
        h("p", {}, h("strong", {}, "The rule. "), c.rule || ""),
        disagreeBox("moodlet", { id: c.id, title: c.title, text: c.cause, rule: c.rule, score: c.score, hour: c.ev.t })) : null);
  }

  function delightRow(d) {
    const open = state.shown && state.shown.id === d.id;
    return h("li", { class: `rooms-delight${d.found ? " found" : ""}${open ? " open" : ""}`, "data-delight": d.id },
      h("button", { class: "rooms-moodlet-face", onclick: () => (d.found ? show(d) : null) },
        h("span", { class: "rooms-moodlet-title" }, d.found ? `♥ ${d.title}` : "♡ Something they would love"),
        h("span", { class: "rooms-moodlet-cause" }, d.found ? d.bubble : d.hint)),
      open ? h("div", { class: "rooms-rule" }, disagreeBox("delight", { id: d.id, title: d.title, text: d.bubble, hour: d.t })) : null);
  }

  function render() {
    const { guest, room, result } = state;
    drawPlan();
    const all = things();
    const picked = state.items[state.selected], kind = picked && all[picked.kind];
    const info = picked && result?.items[state.selected];
    const moment = momentAt(result, state.t);
    const weightOf = Object.fromEntries(result.needs.map((n) => [n.id, n.weight]));
    const pull = (c) => (weightOf[c.need] || 0) * c.weight * (1 - c.score);
    const lift = (c) => (weightOf[c.need] || 0) * c.weight * c.score;
    const gripes = result.checks.filter((c) => c.tone === "gripe" && weightOf[c.need]).sort((a, b) => pull(b) - pull(a));
    const glads = result.checks.filter((c) => c.tone === "glad" && weightOf[c.need]);
    const lowest = result.needs.slice().sort((a, b) => a.score - b.score)[0];
    const left = guest.budget - result.cost;
    const found = result.delights.filter((d) => d.found);

    const why = !info ? null
      : info.trouble ? `It ${info.trouble}, so it can't be used where it is. Move it, or move what is in its way.`
      : info.needsPower && !info.outlet ? "Not plugged in: no free socket within reach of its cord."
      : mountOf(kind) === "top" && info.on === null ? (kind.tops === "soft" ? "Lying on the floor: it wants to be on a bed or a soft chair." : "Standing on the floor: it wants a table, a desk or a chest of drawers under it.")
      : info.reachable === false ? `${cap(guest.short)} can't get to it.` : null;

    playButton.textContent = state.playing ? "Pause" : "Play";
    slider.min = result.t0; slider.max = result.t1;
    if (Number(slider.value) !== state.t) slider.value = state.t;
    timeNow.textContent = clock(state.t);
    doing.replaceChildren(h("strong", {}, moment.part.label), moment.away ? " (not in the room)" : "");
    marks.replaceChildren(...found.map((d) => h("span", { class: `rooms-mark${d.t <= state.t ? " past" : ""}`, style: `left:${((d.t - result.t0) / (result.t1 - result.t0)) * 100}%`, title: d.title }, "♥")));

    const fitted = state.items.map((it, n) => [it, n]).filter(([it]) => mountOf(all[it.kind]) === "fitted");
    const groups = ["Their things", ...new Set(Object.values(CATALOGUE).map((k) => k.group))];
    const shelf = state.group === "Their things" ? Object.entries(guest.belongings) : Object.entries(CATALOGUE).filter(([, k]) => k.group === state.group);
    const top = moment.felt.slice().sort((a, b) => (b.tone === "gripe" ? pull(b) : 0) - (a.tone === "gripe" ? pull(a) : 0));
    const topGripes = top.filter((c) => c.tone === "gripe").slice(0, 3);
    const topGlads = moment.felt.filter((c) => c.tone === "glad").sort((a, b) => lift(b) - lift(a)).slice(0, 3);
    const rev = state.reviewed ? review(result, guest) : null;

    root.replaceChildren(...[
      h("a", { class: "back", href: "#/" }, "← Everything"),
      h("h1", {}, "Rooms"),
      h("p", { class: "lede" }, "You are the inn's room designer. Pick a guest, get to know them, and make them a room: furnish it, set out the things they brought, and watch them live their stay in it, hour by hour. There is more than one good answer for everybody."),

      h("div", { class: "versions rooms-pick", role: "group", "aria-label": "Guest" }, GUESTS.map((g) =>
        h("button", { class: "chip clay-chip", "aria-pressed": String(g === guest), "data-guest": g.id, onclick: () => load(g, state.room) }, g.name.replace(/, the lamplighters| and little Pip/, "")))),
      h("section", { class: "rooms-brief clay-surface" },
        h("div", { class: "rooms-brief-head" },
          h("span", { class: "rooms-face", style: `background:${guest.colour}` }, guest.short.replace(/^the /, "")[0].toUpperCase()),
          h("div", {}, h("h2", {}, guest.name), h("p", {}, guest.story))),
        h("p", { class: "rooms-goal" }, h("strong", {}, `Your job: make ${guest.short} happy. `), "A sound room is about three and a half stars. The rest come from what they would love and did not ask for."),
        h("h3", {}, "What they want"),
        h("ul", {}, guest.wants.map((line) => h("li", {}, line))),
        h("h3", {}, "The wrinkle"),
        h("p", { class: "rooms-wrinkle" }, guest.wrinkle),
        h("p", { class: "hint" }, guest.like)),

      h("div", { class: "versions rooms-pick", role: "group", "aria-label": "Room" }, ROOMS.map((r) =>
        h("button", { class: "chip clay-chip", "aria-pressed": String(r === room), "data-room": r.id, onclick: () => load(state.guest, r) }, r.name))),
      h("details", { class: "rooms-about-room" },
        h("summary", {}, `${room.name}: ${room.where}`),
        h("ul", {}, room.traits.map((t) => h("li", {}, t)))),

      h("div", { class: "rooms-status clay-surface" },
        h("div", { class: "rooms-stars", title: `mood ${result.mood.toFixed(2)}` }, h("span", { class: "rooms-stars-row" }, stars(result.stars)), h("span", { class: "hint" }, `${whose(guest.short)} stay`)),
        h("div", { class: "rooms-hearts", title: "Delights found" }, h("span", { class: "rooms-hearts-row" }, result.delights.map((d) => (d.found ? "♥" : "♡")).join(" ")), h("span", { class: "hint" }, `${found.length} of ${result.delights.length} delights`)),
        h("div", { class: `rooms-money${left < 0 ? " over" : ""}` }, h("strong", {}, `${result.cost}`), ` of ${guest.budget}`, h("span", { class: "hint" }, left < 0 ? `${-left} credits over` : `${left} credits left`))),
      state.note ? h("p", { class: `rooms-note${state.note.delight ? " delight" : state.note.delta > 0 ? " up" : state.note.delta < 0 ? " down" : ""}`, role: "status" }, state.note.delta ? h("strong", {}, `${state.note.delta > 0 ? "+" : "−"}${Math.abs(state.note.delta)} ★  `) : null, state.note.text) : null,

      stage,

      h("div", { class: "rooms-tools clay-surface" },
        picked ? h("div", { class: "rooms-tools-name" }, h("strong", {}, kind.name), h("span", { class: "hint" }, kind.own ? ` ${kind.means}` : ` ${kind.price} credits`)) : h("div", { class: "rooms-tools-name hint" }, "Tap a thing to pick it up. Drag it to move it. Tap again for what is under it."),
        why ? h("p", { class: "rooms-why" }, why) : null,
        h("div", { class: "toggles" },
          picked && mountOf(kind) !== "fitted" ? h("button", { class: "clay-button clay-button--soft toggle", "data-do": "turn", onclick: turn }, mountOf(kind) === "window" ? "Next window" : mountOf(kind) === "wall" ? "Next wall" : "Turn") : null,
          picked && mountOf(kind) === "top" ? h("button", { class: "clay-button clay-button--soft toggle", "data-do": "surface", onclick: nextSurface }, "Next surface") : null,
          picked && kind.motifable ? h("button", { class: "clay-button clay-button--soft toggle", "aria-pressed": String(!!picked.motif), title: MOTIF.about, onclick: () => { picked.motif = !picked.motif; changed(); } }, picked.motif ? "House pattern: on" : "House pattern: off") : null,
          picked ? h("button", { class: "clay-button clay-button--soft toggle", "data-do": "remove", onclick: remove }, kind.own ? "Back in the case" : "Take out") : null,
          h("button", { class: "clay-button clay-button--soft toggle", "aria-pressed": String(state.sunToday), "data-do": "sun", onclick: () => { state.sunToday = !state.sunToday; render(); } }, "Today's sun"))),
      fitted.length ? h("p", { class: "rooms-fitted" }, "Fitted: ", fitted.map(([it, n]) => h("button", { class: "chip clay-chip", onclick: () => { state.selected = n; remove(); } }, `${all[it.kind].name} ×`))) : null,

      h("div", { class: "versions rooms-modes", role: "tablist", "aria-label": "Mode" },
        h("button", { class: "chip clay-chip", role: "tab", "aria-pressed": String(state.mode === "furnish"), "data-mode": "furnish", onclick: () => { state.mode = "furnish"; render(); } }, "Furnish"),
        h("button", { class: "chip clay-chip", role: "tab", "aria-pressed": String(state.mode === "live"), "data-mode": "live", onclick: () => { state.mode = "live"; render(); } }, "Live"),
        h("span", { class: "hint" }, "Build and Landscape come later")),

      state.mode === "furnish" ? h("section", { class: "rooms-furnish" },
        h("div", { class: "versions", role: "group", "aria-label": "Catalogue" }, groups.map((group) =>
          h("button", { class: "chip clay-chip", "aria-pressed": String(group === state.group), "data-group": group, onclick: () => { state.group = group; render(); } }, group))),
        h("div", { class: "rooms-shelf" }, shelf.map(([id, k]) => {
          const out = k.own && state.items.some((it) => it.kind === id);
          return h("button", { class: `rooms-thing clay-surface${k.own ? " own" : ""}${out ? " out" : ""}${!k.own && k.price > left ? " dear" : ""}`, "data-kind": id, onclick: () => add(id) },
            h("span", { class: "rooms-thing-name" }, k.name),
            h("span", { class: "rooms-thing-size" }, k.own ? k.means : k.w ? `${k.w} × ${k.d} m` : mountOf(k) === "window" ? "per window" : "fitted"),
            k.own ? h("span", { class: "rooms-thing-own" }, out ? "♥ set out" : "still in the case") : h("span", { class: "rooms-thing-price" }, `${k.price}`));
        })),
        h("h3", {}, "Zone kits"),
        h("div", { class: "rooms-shelf" }, KITS.map((kit) => {
          const price = kit.pieces.reduce((sum, [id]) => sum + CATALOGUE[id].price, 0);
          return h("button", { class: `rooms-thing clay-surface${price > left ? " dear" : ""}`, "data-kit": kit.id, onclick: () => addKit(kit) },
            h("span", { class: "rooms-thing-name" }, kit.name), h("span", { class: "rooms-thing-size" }, kit.about), h("span", { class: "rooms-thing-price" }, `${price}`));
        })),
        h("h3", {}, `What ${guest.short} would love`),
        h("ul", { class: "rooms-moodlets" }, result.delights.map(delightRow)),
        h("h3", {}, gripes.length ? `What would bother ${guest.short}` : `Nothing would bother ${guest.short}`),
        h("ul", { class: "rooms-moodlets" }, gripes.slice(0, 5).map((c) => moodlet(c))),
        h("p", { class: "hint" }, `${gripes.length > 5 ? `And ${gripes.length - 5} smaller things; the Live tab has them hour by hour. ` : ""}${glads.length} things are going well. Tap any of these to see why on the plan.`),
        h("h3", {}, "Stuck?"),
        h("p", { class: "hint" }, "Here are two rooms that work for them, quite unlike each other. There are others."),
        h("div", { class: "toggles rooms-ends" },
          (ANSWERS[guest.id] || []).map((a, i) => h("button", { class: "clay-button clay-button--soft toggle", "data-answer": i, onclick: () => load(guest, ROOMS.find((r) => r.id === a.room), a.items) }, `See one way: ${a.name}`)),
          state.items.length ? h("button", { class: "clay-button clay-button--soft toggle", "data-do": "clear", onclick: () => { state.items = []; state.selected = -1; changed(); } }, "Clear the room") : null))
      : h("section", { class: "rooms-live" },
        found.filter((d) => d.t <= state.t).length ? h("h3", {}, "Noticed") : null,
        found.filter((d) => d.t <= state.t).length ? h("ul", { class: "rooms-moodlets" }, found.filter((d) => d.t <= state.t).map(delightRow)) : null,
        h("h3", {}, `New this hour (${clock(state.t)})`),
        moment.fresh.length ? h("ul", { class: "rooms-moodlets", "data-list": "fresh" }, moment.fresh.slice().sort((a, b) => b.t0 - a.t0).map((c) => moodlet(c))) : h("p", { class: "hint" }, moment.felt.length ? "Nothing new this hour." : "Nothing yet. Press Play, or drag the clock."),
        topGripes.length + topGlads.length ? h("h3", {}, `${cap(whose(guest.short))} strongest feelings so far`) : null,
        topGripes.length + topGlads.length ? h("ul", { class: "rooms-moodlets", "data-list": "top" }, [...topGripes, ...topGlads].map((c) => moodlet(c))) : null,
        moment.felt.length > 6 ? h("details", { class: "rooms-all" }, h("summary", {}, `Everything so far (${moment.felt.length})`), h("ul", { class: "rooms-moodlets" }, moment.felt.slice().sort((a, b) => b.t0 - a.t0).map((c) => moodlet(c)))) : null,
        h("h3", {}, "Needs"),
        h("p", { class: "hint" }, "The weakest need weighs the most. Inside a need, one bad moment dents it and does not sink it."),
        h("div", { class: "rooms-needs" }, result.needs.map((need) =>
          h("details", { class: `rooms-need${need === lowest ? " lowest" : ""}` },
            h("summary", {},
              h("span", { class: "rooms-need-name" }, need.name, h("span", { class: "hint" }, need.weight >= 2.5 ? " · matters most" : need.weight <= 1 ? " · matters a little" : "")),
              h("span", { class: "rooms-bar" }, h("span", { style: `width:${Math.round(need.score * 100)}%`, class: need.score < 0.45 ? "low" : need.score < 0.75 ? "mid" : "" })),
              h("span", { class: "rooms-need-score" }, `${Math.round(need.score * 100)}`)),
            need === lowest && need.score < 0.8 ? h("p", { class: "rooms-holding" }, "This is what is holding the stay back.") : null,
            h("ul", { class: "rooms-moodlets" }, need.checks.slice().sort((a, b) => a.score - b.score).map((c) => moodlet(c, { withScore: true })))))),
        h("h3", {}, "Checkout"),
        result.canCheckOut
          ? (rev ? h("figure", { class: "rooms-review clay-surface" },
              h("div", { class: "rooms-stars-row big" }, stars(rev.stars)),
              h("blockquote", {}, rev.lines.map((line, i) => h("div", { class: "rooms-review-line" }, h("p", {}, line), disagreeBox("review", { id: `review:${i}`, title: `review line ${i + 1}`, text: line })))),
              h("figcaption", {}, `${rev.by}, ${room.name}`))
            : h("button", { class: "clay-button rooms-checkout", onclick: () => { state.reviewed = true; stop(); state.shown = null; state.t = result.t1; render(); } }, "Check out and read the review"))
          : h("p", { class: "rooms-note down" }, `The room is ${result.overBudget} credits over what this booking pays for. Take something out before ${guest.short} arrives.`)),
    ].filter(Boolean));
  }

  // What the page test steers by.
  window.forgeRooms = {
    state: () => ({
      guest: state.guest.id, room: state.room.id, items: state.items, selected: state.selected, t: state.t, mode: state.mode,
      stars: state.result.stars, mood: state.result.mood, cost: state.result.cost, valid: state.result.valid, canCheckOut: state.result.canCheckOut,
      gripes: state.result.checks.filter((c) => c.tone === "gripe").map((c) => c.title), delights: state.result.delights.filter((d) => d.found).map((d) => d.id),
      troubles: state.result.items.filter((it) => it.trouble).map((it) => it.trouble), note: state.note?.text || null, shown: state.shown?.id || null,
    }),
    set: (items) => { state.items = items; state.selected = -1; changed(); },
    at: (t) => { state.shown = null; state.t = t; render(); },
    kinds: () => Object.keys(things()),
  };

  load(state.guest, state.room);
  root.dispose = () => { stop(); delete window.forgeRooms; };
  return root;
}
