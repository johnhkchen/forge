// The cottage's viewer: its screen and resolution (`viewerConfig`), its camera controls (`CameraRig`) and its
// buttons (`viewerChrome`). gallery/cottage.js draws the level; this moves the camera and lays out the handheld.
//
//   touch      one finger drags the place about (inside the site); two fingers pinch to zoom and twist, or swipe
//              sideways together, to turn it; a double tap zooms in on that spot (and right out again from the
//              closest); a tap on the toon follows them
//   mouse      drag to move it, the wheel or a trackpad pinch to zoom (a sideways scroll turns it), double click as a
//              double tap, a click on the toon follows them
//   keys       Q E or ← → turn, + − zoom, W A S D move, F follows the toon, 0 puts the view back
//   buttons    a phone held upright is a Game Boy Color: the screen across the top, a pad on the left (turn at its
//              top corners, move with its arrows, the compass in the middle puts the view back), A and B on the
//              right (zoom in, zoom out) with follow and the cutaway, and select/start chips for the time, the day,
//              the season and the rest. On its side the screen is in the middle and the controls go to the edges.
//              Wider screens (a tablet, a desktop) keep a big picture with the same buttons in a bar along its foot.
//
// The camera always comes to rest on what keeps the pixels honest: one of the four corners (the toon's sprites and
// the layering are made for those), and one of the named zoom presets below, each a whole number of picture pixels to
// the metre (on a level with a toon, only sizes their sprite sheet was pictured at, so one sprite pixel is one picture
// pixel). In between it moves freely for a few frames: short eased moves with a little overshoot and settle, never a drift.
//
// The last view of each level is remembered in this browser (localStorage, when it may be used).
import * as THREE from "three";

/**
 * Everything about the viewer's resolution, zoom and layout, in one place.
 *
 * Resolution. The level is drawn small and shown big: each picture pixel is a whole number of the device's own pixels,
 * `px` = round(the CSS size below × devicePixelRatio), never under `least`. So on a 390 px wide phone at DPR 3, medium
 * pixels are 3 device pixels (one CSS pixel) each and the picture is 390 pixels across; at DPR 2.6, 3 device pixels
 * (1.15 CSS px). Nothing is ever scaled by a fraction: the screen is sized to a whole number of picture pixels.
 *
 * Zoom. A preset is a number of picture pixels to the metre (`ppm`); on the device that is ppm × px device pixels to the
 * metre (Plan on the 390 × 844 DPR 3 phone: 16 × 3 = 48). The same preset frames about the same metres on any phone,
 * since px follows the DPR. Board is worked out per level and screen: as close as still takes in the whole site.
 * A preset may list sizes, closest first: a level with a toon takes the first their sprite sheet was pictured at.
 */
export const viewerConfig = {
  pixel: {
    phone: { chunky: 1.34, medium: 1, fine: 0.67 },    // CSS pixels to a picture pixel, held in the hand
    wide: { chunky: 2.5, medium: 1.75, fine: 1.25 },   // and on a tablet or a desktop, seen from further off
    least: 2,                                         // never under 2 device pixels a picture pixel: the fill stays a quarter of the screen's
  },
  presets: [
    { id: "board", label: "Board", frames: "the whole level", ppm: "fit" },
    { id: "plan", label: "Plan", frames: "the toon's outdoor room: about 24 m across a phone", ppm: [16] },
    { id: "room", label: "Room", frames: "a single room and the yard at its door: about 16 m across", ppm: [24] },
    { id: "close", label: "Close", frames: "the toon up close: 8 to 12 m across, their face reads", ppm: [48, 32] },
    { id: "detail", label: "Detail", frames: "the toon and what is in their hands: about 6 m across", ppm: [64] },
    { id: "macro", label: "Macro", frames: "a face, a teacup, a pot on its plinth: about 4 m across", ppm: [96] },
  ],
  ladder: [3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96],   // whole pixels to the metre a level without a toon may use for a preset
  open: "close",                              // a level with a toon opens following them, at this preset
  layout: {
    wide: 700,                                // CSS px: from this width on, the larger layout (unless it is a phone on its side)
    portrait: { aspect: 1.12, controls: 300 },   // upright: the screen at most this tall for its width; the controls at least this tall
    landscape: { maxHeight: 500, side: 156 },    // on its side (no taller than this): the screen in the middle, the controls this wide each side
  },
};

/** "portrait" (a phone upright), "landscape" (a phone on its side) or "wide" (a tablet, a desktop). */
export function layoutMode(w = window.innerWidth, h = window.innerHeight) {
  const L = viewerConfig.layout;
  if (h <= L.landscape.maxHeight && w > h) return "landscape";
  return w < L.wide ? "portrait" : "wide";
}

/** Device pixels to a picture pixel, for a pixel size (chunky, medium, fine): always a whole number. */
export function pixelScale(choice = "medium", mode = layoutMode()) {
  const P = viewerConfig.pixel, sizes = mode === "wide" ? P.wide : P.phone;
  return Math.max(P.least, Math.round((sizes[choice] ?? sizes.medium) * (window.devicePixelRatio || 1)));
}

const ELEVATION = 30 * Math.PI / 180;
const TURN_MS = 320, ZOOM_MS = 220, GLIDE_MS = 340;
// out, and back a little: the toy's "settle". s is how far past it goes (1.1: about 4 per cent)
const backOut = (s) => (t) => { const u = t - 1; return 1 + (s + 1) * u * u * u + s * u * u; };
const TURN_EASE = backOut(1.1), ZOOM_EASE = backOut(0.8), GLIDE_EASE = (t) => 1 - (1 - t) ** 3;
const TAP_MS = 320, TAP_PX = 10, DOUBLE_MS = 330, DOUBLE_PX = 34;
const TWIST_DEAD = 12, PINCH_DEAD = 0.05, SWIPE_DEAD = 26;   // a pinch twists a little and a twist pinches a little: neither counts until it is meant

const mod4 = (v) => (((Math.round(v) % 4) + 4) % 4);
const nearestTurn = (from, view) => from + ((((view - from) % 4) + 6) % 4) - 2;   // the unwrapped angle nearest `from` that rests at `view`

export class CameraRig {
  /** `surface`: the element the gestures land on (the picture's pane). `persist`: the localStorage key, or null. */
  constructor(cottage, { surface, persist = null, onChange = () => {}, defaultFocus = null }) {
    Object.assign(this, { c: cottage, surface, persist, onChange, defaultFocus: defaultFocus ?? cottage.state.focus });
    this.pointers = new Map();
    this.gesture = null; this.anim = null; this.lastTap = null; this.wheelTimer = null; this.turnAcc = 0; this.turnedAt = 0;
    this.tick = this.tick.bind(this);
    this.on = [];
    const listen = (target, type, fn, opts) => { target.addEventListener(type, fn, opts); this.on.push(() => target.removeEventListener(type, fn, opts)); };
    listen(surface, "pointerdown", (e) => this.down(e));
    listen(surface, "pointermove", (e) => this.move(e));
    listen(surface, "pointerup", (e) => this.up(e));
    listen(surface, "pointercancel", (e) => this.up(e, true));
    listen(surface, "lostpointercapture", (e) => { if (this.pointers.has(e.pointerId)) this.up(e, true); });
    listen(surface, "wheel", (e) => this.wheel(e), { passive: false });
    listen(surface, "contextmenu", (e) => { if (this.gesture) e.preventDefault(); });
    for (const type of ["gesturestart", "gesturechange"]) listen(surface, type, (e) => e.preventDefault(), { passive: false });   // Safari's own pinch: never the page's
    listen(document, "keydown", (e) => this.key(e));
  }

  dispose() { this.on.forEach((off) => off()); cancelAnimationFrame(this.raf); clearTimeout(this.wheelTimer); }

  // ---------- where the camera is ----------

  get following() { return !!this.c.walkers?.some((x) => x.who.id === this.c.state.focus); }

  /** The presets this level and screen rest at, furthest first: [{ id, label, ppm }]. Board takes in the whole site. */
  presets() {
    const c = this.c, sizes = c.walkers?.length ? c.walkers[0].walker.sizes : null;
    const key = `${c.size}|${sizes}`;
    if (this.cached?.key === key) return this.cached.list;
    const keep = { focus: c.state.focus, pan: c.state.pan, zoom: c.state.zoom }, cam = c.cam;
    c.cam = { angle: c.state.view };
    c.state.focus = "all"; c.state.zoom = null;
    const board = c.fitPpm();
    Object.assign(c.state, keep); c.cam = cam;
    const list = [];
    for (const p of viewerConfig.presets) {
      // past a toon's largest sprite size, a size the sheet goes into a whole number of times (each sprite pixel drawn as a block)
      const fits = (s) => sizes.includes(s) || (s > Math.max(...sizes) && sizes.some((z) => s % z === 0 && s / z <= 4));
      const ppm = p.ppm === "fit" ? board : (sizes ? (p.ppm.find((s) => sizes.includes(s)) ?? p.ppm.find(fits)) : p.ppm.find((s) => viewerConfig.ladder.includes(s)));   // a size he was pictured at first
      if (!ppm || (list.length && ppm <= list[list.length - 1].ppm)) continue;
      list.push({ id: p.id, label: p.label, ppm });
    }
    this.cached = { key, list };
    return list;
  }

  /** The pixels-to-the-metre it may rest at, closest last. */
  steps() { return this.presets().map((p) => p.ppm); }

  /** The preset a zoom is at (or nearest), for the label. */
  presetAt(ppm) {
    const list = this.presets();
    return list.reduce((b, p) => (Math.abs(Math.log(p.ppm / ppm)) < Math.abs(Math.log(b.ppm / ppm)) ? p : b), list[0]);
  }


  /** Now, between rests included: the turn (in quarters, not wrapped), the zoom and the point looked at. */
  now() {
    const c = this.c;
    return { angle: c.cam.angle ?? nearestTurn(this.anim?.a1 ?? c.state.view, c.state.view), ppm: c.cam.ppm ?? c.ppm ?? c.restingPpm(), target: (c.target || c.targetNow()).clone() };
  }

  /** A step on the screen (picture pixels, x right, y down) as metres along the ground, at `ppm`. */
  ground(dx, dy, ppm, view = this.c.view) {
    const fwd = new THREE.Vector3(-view.from.x, 0, -view.from.z).normalize(), r = dx / ppm, u = -dy / ppm / Math.sin(ELEVATION);
    return [view.right.x * r + fwd.x * u, view.right.z * r + fwd.z * u];
  }

  /** Screen (CSS) pixels to picture pixels, and a point's offset from the middle of the picture. */
  picturePx() { return (window.devicePixelRatio || 1) / this.c.zoom; }
  offset(x, y) {
    const box = this.c.canvas.getBoundingClientRect(), k = this.picturePx();
    return [(x - (box.left + box.width / 2)) * k, (y - (box.top + box.height / 2)) * k];
  }

  /** The pan, kept so the point looked at stays on the site. */
  clampPan([px, pz]) {
    const c = this.c, base = c.base || c.targetNow(), site = c.level.site;
    return [Math.max(0, Math.min(site.w, base.x + px)) - base.x, Math.max(0, Math.min(site.d, base.z + pz)) - base.z];
  }

  /** Stop following (or looking at a thing): look at where the camera is looking now, from here on. */
  loosen() {
    const c = this.c;
    if (!this.following) return;
    const t = this.now().target;
    Object.assign(c.state, { focus: "free", free: [t.x, t.y, t.z], pan: [0, 0], zoom: c.state.zoom ?? c.restingPpm() });
    if (c.cam.glide) delete c.cam.glide;
    c.base = new THREE.Vector3(t.x, t.y, t.z);
    this.onChange();
  }

  // ---------- moves: one short tween to a rest ----------

  /**
   * To a rest: `angle` (unwrapped quarters), `zoom` (ppm, or null for as close as fits), `focus`, `pan`.
   * `about`: a point on the screen (picture pixels from the middle) that stays put while it zooms.
   */
  moveTo({ angle, zoom, focus, pan, about = null, ms, ease } = {}) {
    const c = this.c, from = this.now();
    cancelAnimationFrame(this.raf);
    c.cam = {};
    if (focus !== undefined && focus !== c.state.focus) c.set({ focus, keepClock: true });
    if (zoom !== undefined) c.state.zoom = zoom;
    if (pan) c.state.pan = pan;
    const a1 = angle ?? from.angle;
    c.state.view = mod4(a1);
    c.cam.angle = Math.round(a1);   // (the fit is worked out at the corner it will rest at)
    const ppm1 = c.restingPpm();
    c.cam = {};
    const glide = focus !== undefined || !!pan;
    const anim = { t0: performance.now(), ms: ms ?? (angle !== undefined && Math.abs(a1 - from.angle) > 0.01 ? TURN_MS : glide ? GLIDE_MS : ZOOM_MS),
      ease: ease ?? (angle !== undefined && Math.abs(a1 - from.angle) > 0.01 ? TURN_EASE : ZOOM_EASE),
      a0: from.angle, a1, l0: Math.log(from.ppm), l1: Math.log(ppm1), from: from.target, glide, about: null };
    if (about && !this.following) {
      // the world point under `about` stays under it: the pan moves with 1/ppm
      const g = this.ground(about[0], about[1], 1);
      anim.about = { g, pan0: [...c.state.pan], inv0: 1 / from.ppm };
    }
    this.anim = anim;
    this.raf = requestAnimationFrame(this.tick);
  }

  tick(now) {
    const c = this.c, a = this.anim;
    if (!a || c.gone) return;
    const t = Math.min(1, (now - a.t0) / a.ms), f = a.ease(t);
    c.cam.angle = a.a0 + (a.a1 - a.a0) * f;
    c.cam.ppm = Math.exp(a.l0 + (a.l1 - a.l0) * f + (a.lean ? a.lean * Math.sin(Math.PI * t) : 0));
    c.cam.moving = true;
    if (a.glide) c.cam.glide = { from: a.from, k: GLIDE_EASE(t) };
    if (a.about) { const k = a.about.inv0 - 1 / c.cam.ppm; c.state.pan = this.clampPan([a.about.pan0[0] + a.about.g[0] * k, a.about.pan0[1] + a.about.g[1] * k]); }
    c.invalidate();
    if (t < 1) { this.raf = requestAnimationFrame(this.tick); return; }
    this.anim = null;
    c.cam = {};
    c.invalidate();
    this.save();
    this.onChange();
  }

  turn(by) {
    const c = this.c, rest = this.anim ? this.anim.a1 : nearestTurn(this.now().angle, c.state.view);
    this.moveTo({ angle: rest + by });
  }

  turnTo(view) { this.moveTo({ angle: nearestTurn(this.now().angle, view) }); }

  /** One step closer (+1) or further (−1), about a point on the screen. */
  zoomStep(by, about = null) {
    const steps = this.steps(), ppm = this.anim ? Math.exp(this.anim.l1) : this.now().ppm;
    let next;
    if (by > 0) next = steps.find((s) => s > ppm * 1.02); else next = [...steps].reverse().find((s) => s < ppm / 1.02);
    if (!next) { this.nudge(by); return false; }
    this.moveTo({ zoom: next, about });
    return true;
  }

  /** At the end of the ladder: a small lean that comes back, so the end is felt. */
  nudge(by) {
    const c = this.c;
    this.moveTo({ zoom: c.state.zoom ?? this.now().ppm, ms: 200, ease: (t) => t });
    if (this.anim) this.anim.lean = 0.07 * by;
  }

  /** The preset a level opens at (and Follow and the compass go back to): Close, or the closest there is. */
  openPpm() {
    const list = this.presets();
    return (list.find((p) => p.id === viewerConfig.open) || list[list.length - 1]).ppm;
  }

  /** The rest nearest a zoom the fingers left it at, in the direction they were going if they meant it. */
  snapZoom(ppm, ppm0) {
    const steps = this.steps();
    let best = steps.reduce((b, s) => (Math.abs(Math.log(s / ppm)) < Math.abs(Math.log(b / ppm)) ? s : b), steps[0]);
    const start = steps.reduce((b, s) => (Math.abs(Math.log(s / ppm0)) < Math.abs(Math.log(b / ppm0)) ? s : b), steps[0]);
    if (best === start && Math.abs(Math.log(ppm / ppm0)) > 0.12) {
      const i = steps.indexOf(start) + (ppm > ppm0 ? 1 : -1);
      if (steps[i]) best = steps[i];
    }
    return best;
  }

  /** Follow a toon: the camera glides to them and keeps them in the middle, no further out than the Room preset. */
  follow(id = this.c.walkers?.[0]?.who.id) {
    if (!id) return;
    const list = this.presets(), room = (list.find((p) => p.id === "room") || list[list.length - 1]).ppm;
    const rest = this.anim ? Math.exp(this.anim.l1) : this.now().ppm;
    this.moveTo({ focus: id, zoom: rest >= room / 1.02 ? this.snapZoom(rest, rest) : room, pan: [0, 0] });
  }

  toggleFollow() { if (this.following) { this.loosen(); this.save(); this.c.invalidate(); } else this.follow(); }

  /** Back to where the level opens: from the south-east, on the toon (or the first building) at the opening zoom. */
  reset() {
    const toon = this.c.walkers?.length;
    this.moveTo({ angle: nearestTurn(this.now().angle, 0), focus: this.defaultFocus, zoom: toon ? this.openPpm() : null, pan: [0, 0], ms: GLIDE_MS + 40, ease: TURN_EASE });
  }

  /** The pad: a quarter of the screen towards one of its edges, gliding there. */
  step(dx, dy) {
    const c = this.c;
    this.loosen();
    const [w, h] = c.size, ppm = this.anim ? Math.exp(this.anim.l1) : c.ppm;
    const g = this.ground(dx * w * 0.25, dy * h * 0.25, ppm), pan = this.anim?.pan1 || c.state.pan;
    const pan1 = this.clampPan([pan[0] + g[0], pan[1] + g[1]]);
    this.moveTo({ pan: pan1, ms: 200, ease: GLIDE_EASE });
    if (this.anim) this.anim.pan1 = pan1;
  }

  panBy(dx, dy) {
    const c = this.c, k = this.picturePx();
    this.loosen();
    if (this.anim) this.anim.about = null;
    const g = this.ground(dx * k, dy * k, c.cam.ppm ?? c.ppm);
    c.state.pan = this.clampPan([c.state.pan[0] - g[0], c.state.pan[1] - g[1]]);
    c.invalidate();
  }

  /** Which toon (if any) is under a point on the screen: generous, so a finger finds a small sprite. */
  toonAt(x, y) {
    const c = this.c, box = c.canvas.getBoundingClientRect(), css = 1 / this.picturePx();
    for (const { who, walker, sim } of c.walkers || []) {
      if (!walker.mesh.visible) continue;
      const st = sim.state();
      const feet = new THREE.Vector3(...st.pos).project(c.camera), head = new THREE.Vector3(st.pos[0], st.pos[1] + walker.meta.height_m, st.pos[2]).project(c.camera);
      const fx = box.left + (feet.x * 0.5 + 0.5) * box.width, fy = box.top + (0.5 - feet.y * 0.5) * box.height, hy = box.top + (0.5 - head.y * 0.5) * box.height;
      const half = Math.max(24, 0.4 * c.ppm * css);
      if (Math.abs(x - fx) <= half && y >= hy - 18 && y <= fy + 14) return who.id;
    }
    return null;
  }

  // ---------- fingers and the mouse ----------

  down(e) {
    if (e.pointerType === "mouse" && e.button !== 0) return;
    try { this.surface.setPointerCapture(e.pointerId); } catch { /* a synthetic pointer: nothing to capture */ }
    this.pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (this.pointers.size === 1) {
      this.gesture = { kind: "one", x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY, t0: performance.now(), moved: false };
    } else if (this.pointers.size === 2) {
      const [p, q] = [...this.pointers.values()], now = this.now();
      if (this.anim) { const a = this.anim; cancelAnimationFrame(this.raf); this.anim = null; this.c.cam = {}; if (a.about) this.c.state.pan = this.c.state.pan; }   // caught mid-move: it stays where it is
      this.gesture = { kind: "two", d0: Math.hypot(q.x - p.x, q.y - p.y) || 1, a0: Math.atan2(q.y - p.y, q.x - p.x), c0: [(p.x + q.x) / 2, (p.y + q.y) / 2],
        ppm0: now.ppm, angle0: nearestTurn(now.angle, this.c.state.view), pan0: [...this.c.state.pan], pinch: false, twist: false, swipe: false, view0: this.c.view, unwrap: 0, aPrev: Math.atan2(q.y - p.y, q.x - p.x) };
      this.gesture.about = this.offset(...this.gesture.c0);
    }
    e.preventDefault();
  }

  move(e) {
    const p = this.pointers.get(e.pointerId);
    if (!p) return;
    p.x = e.clientX; p.y = e.clientY;
    const g = this.gesture;
    if (!g) return;
    if (g.kind === "one") {
      if (!g.moved && Math.hypot(e.clientX - g.x0, e.clientY - g.y0) > TAP_PX * (e.pointerType === "mouse" ? 0.4 : 1)) { g.moved = true; this.surface.classList.add("is-dragging"); }
      if (g.moved) this.panBy(e.clientX - g.x, e.clientY - g.y);
      g.x = e.clientX; g.y = e.clientY;
      return;
    }
    if (g.kind !== "two" || this.pointers.size < 2) return;
    const [a, b] = [...this.pointers.values()], c = this.c;
    const d = Math.hypot(b.x - a.x, b.y - a.y), ang = Math.atan2(b.y - a.y, b.x - a.x);
    let step = ang - g.aPrev; if (step > Math.PI) step -= 2 * Math.PI; if (step < -Math.PI) step += 2 * Math.PI;
    g.unwrap += step; g.aPrev = ang;
    const ls = Math.log(d / g.d0), twist = g.unwrap * 180 / Math.PI, cx = (a.x + b.x) / 2 - g.c0[0], cy = (a.y + b.y) / 2 - g.c0[1];
    if (Math.abs(ls) > PINCH_DEAD) g.pinch = true;
    if (Math.abs(twist) > TWIST_DEAD) g.twist = true;
    if (Math.abs(cx) > SWIPE_DEAD && Math.abs(cx) > 1.6 * Math.abs(cy) && !g.pinch) g.swipe = true;
    const steps = this.steps();
    const lo = steps[0] / 1.35, hi = steps[steps.length - 1] * 1.35;
    const ppm = g.pinch ? Math.max(lo, Math.min(hi, g.ppm0 * Math.exp(ls - Math.sign(ls) * PINCH_DEAD))) : g.ppm0;
    // fingers that turn clockwise turn the place clockwise; a sideways swipe pushes its near side along
    let turn = 0;
    if (g.twist) turn += -(twist - Math.sign(twist) * TWIST_DEAD) / 90;
    if (g.swipe) turn += (cx - Math.sign(cx) * SWIPE_DEAD) / Math.max(200, this.surface.clientWidth * 0.55);
    c.cam.angle = g.angle0 + turn;
    c.cam.ppm = ppm;
    c.cam.moving = true;
    if (g.pinch && !g.twist && !g.swipe && !this.following) {
      const gr = this.ground(g.about[0], g.about[1], 1, g.view0), k = 1 / g.ppm0 - 1 / ppm;
      c.state.pan = this.clampPan([g.pan0[0] + gr[0] * k, g.pan0[1] + gr[1] * k]);
    }
    c.invalidate();
  }

  up(e, cancelled = false) {
    if (!this.pointers.has(e.pointerId)) return;
    this.pointers.delete(e.pointerId);
    const g = this.gesture;
    this.surface.classList.remove("is-dragging");
    if (!g) return;
    if (g.kind === "one") {
      this.gesture = null;
      if (!g.moved && !cancelled && performance.now() - g.t0 < TAP_MS + 200) this.tap(e.clientX, e.clientY);
      else if (g.moved) { this.save(); this.onChange(); }
      return;
    }
    if (g.kind === "two") {
      // the fingers are off: come to rest at the nearest corner and step, the way they were going
      const c = this.c, angle = c.cam.angle ?? g.angle0, ppm = c.cam.ppm ?? g.ppm0, d = angle - g.angle0;
      const restAngle = Math.abs(d) >= 0.2 ? g.angle0 + Math.sign(d) * Math.max(1, Math.round(Math.abs(d))) : g.angle0;
      const zoom = g.pinch ? this.snapZoom(ppm, g.ppm0) : c.state.zoom;
      this.gesture = { kind: "done" };   // the finger still down does nothing more
      this.moveTo({ angle: restAngle, zoom, ms: Math.abs(restAngle - angle) > 0.01 ? TURN_MS : ZOOM_MS });
      return;
    }
    if (!this.pointers.size) this.gesture = null;
  }

  tap(x, y) {
    const now = performance.now(), last = this.lastTap;
    if (last && now - last.t < DOUBLE_MS && Math.hypot(x - last.x, y - last.y) < DOUBLE_PX) { this.lastTap = null; this.doubleTap(x, y); return; }
    this.lastTap = { t: now, x, y };
    const who = this.toonAt(x, y);
    if (who) this.follow(who);
  }

  /** Closer on that spot, one step; from the closest, right out again. */
  doubleTap(x, y) {
    const about = this.offset(x, y), steps = this.steps(), ppm = this.now().ppm;
    if (ppm >= steps[steps.length - 1] / 1.02) this.moveTo({ zoom: steps[0], about });
    else this.zoomStep(1, about);
  }

  wheel(e) {
    e.preventDefault();
    const c = this.c;
    if (!c.ready) return;
    if (Math.abs(e.deltaX) > Math.abs(e.deltaY) && !e.ctrlKey) {   // a sideways scroll turns it, a quarter at a time
      this.turnAcc += e.deltaX;
      if (Math.abs(this.turnAcc) > 90 && performance.now() - this.turnedAt > 380) { this.turn(Math.sign(this.turnAcc)); this.turnAcc = 0; this.turnedAt = performance.now(); }
      return;
    }
    const about = this.offset(e.clientX, e.clientY);
    const notch = e.deltaMode !== 0 || (!e.ctrlKey && Math.abs(e.deltaY) >= 50 && Number.isInteger(e.deltaY));
    if (notch) { if (performance.now() - (this.notchAt || 0) > 90) { this.zoomStep(-Math.sign(e.deltaY), about); this.notchAt = performance.now(); } return; }
    // a trackpad: the zoom follows the fingers, and settles on a step once they stop
    if (this.anim) { cancelAnimationFrame(this.raf); this.anim = null; c.cam = { angle: c.cam.angle, ppm: c.cam.ppm }; }
    const steps = this.steps(), before = c.cam.ppm ?? c.ppm;
    if (!this.wheelFrom) this.wheelFrom = before;
    const ppm = Math.max(steps[0] / 1.35, Math.min(steps[steps.length - 1] * 1.35, before * Math.exp(-e.deltaY * (e.ctrlKey ? 0.012 : 0.003))));
    if (!this.following) {
      const g = this.ground(about[0], about[1], 1), k = 1 / before - 1 / ppm;
      c.state.pan = this.clampPan([c.state.pan[0] + g[0] * k, c.state.pan[1] + g[1] * k]);
    }
    c.cam.ppm = ppm; c.cam.moving = true;
    c.invalidate();
    clearTimeout(this.wheelTimer);
    this.wheelTimer = setTimeout(() => {
      const from = this.wheelFrom; this.wheelFrom = null;
      this.moveTo({ zoom: this.snapZoom(c.cam.ppm ?? c.ppm, from), about });
    }, 150);
  }

  key(e) {
    const c = this.c;
    if (!c.ready || c.gone || e.metaKey || e.ctrlKey || e.altKey || !this.surface.isConnected) return;
    const t = e.target;
    if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
    if (t?.closest?.(".variants")) return;
    const k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
    const pan = (dx, dy) => this.step(dx, dy);
    const act = { q: () => this.turn(-1), ArrowLeft: () => this.turn(-1), e: () => this.turn(1), ArrowRight: () => this.turn(1),
      "+": () => this.zoomStep(1), "=": () => this.zoomStep(1), "-": () => this.zoomStep(-1), _: () => this.zoomStep(-1),
      w: () => pan(0, -1), s: () => pan(0, 1), a: () => pan(-1, 0), d: () => pan(1, 0), f: () => this.toggleFollow(), 0: () => this.reset() }[k];
    if (!act) return;
    e.preventDefault();
    act();
  }

  // ---------- remembered per level ----------

  save() {
    if (!this.persist) return;
    const s = this.c.state;
    try { localStorage.setItem(this.persist, JSON.stringify({ view: s.view, zoom: s.zoom, focus: s.focus, pan: s.pan, free: s.free, peel: s.peel })); } catch { /* no storage: it is only forgotten */ }
  }

  /** The view this level was last left at, if it still makes sense. */
  restore() {
    if (!this.persist) return false;
    let kept = null;
    try { kept = JSON.parse(localStorage.getItem(this.persist) || "null"); } catch { kept = null; }
    if (!kept || typeof kept !== "object") return false;
    const c = this.c, level = c.level;
    const known = new Set(["all", ...level.buildings.map((b) => b.id), ...(level.spots || []).map((s) => s.id), ...(c.walkers || []).map((x) => x.who.id)]);
    const free = Array.isArray(kept.free) && kept.free.length === 3 && kept.free.every(Number.isFinite) ? kept.free : null;
    const focus = known.has(kept.focus) ? kept.focus : kept.focus === "free" && free ? "free" : null;
    if (!focus) return false;
    const view = Number.isInteger(kept.view) ? mod4(kept.view) : 0;
    const steps = this.steps();
    const zoom = Number.isFinite(kept.zoom) && steps.includes(kept.zoom) ? kept.zoom : null;
    const pan = Array.isArray(kept.pan) && kept.pan.length === 2 && kept.pan.every(Number.isFinite) ? kept.pan : [0, 0];
    c.set({ focus, keepClock: true });
    Object.assign(c.state, { view, zoom, pan, free });
    if (["roof", "loft", "ground"].includes(kept.peel)) c.state.peel = kept.peel;
    c.invalidate();
    return true;
  }
}

// ---------- the handheld: its buttons and its layout ----------

const svg = (body, size = 24) => `<svg viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;
export const ICONS = {
  // a turntable seen from the front, its near edge going the way it will turn
  turnLeft: svg('<ellipse cx="12" cy="11" rx="8" ry="3.2"/><path d="M12 11V4.5"/><path d="M16 18H7.2"/><path d="M9.6 15.6 7.2 18l2.4 2.4"/>'),
  turnRight: svg('<ellipse cx="12" cy="11" rx="8" ry="3.2"/><path d="M12 11V4.5"/><path d="M8 18h8.8"/><path d="m14.4 15.6 2.4 2.4-2.4 2.4"/>'),
  up: svg('<path d="M12 6 6.5 14h11z" fill="currentColor" stroke="none"/>'),
  down: svg('<path d="M12 18 6.5 10h11z" fill="currentColor" stroke="none"/>'),
  left: svg('<path d="M6 12 14 6.5v11z" fill="currentColor" stroke="none"/>'),
  right: svg('<path d="M18 12 10 6.5v11z" fill="currentColor" stroke="none"/>'),
  zoomIn: svg('<path d="M12 5v14M5 12h14" stroke-width="3"/>', 26),
  zoomOut: svg('<path d="M5 12h14" stroke-width="3"/>', 26),
  follow: svg('<circle cx="12" cy="12" r="7.5"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3"/><circle cx="12" cy="10" r="1.8" fill="currentColor" stroke="none"/><path d="M9.2 15.4c.6-1.6 1.6-2.4 2.8-2.4s2.2.8 2.8 2.4" stroke-width="1.8"/>'),
  more: svg('<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>', 20),
  play: svg('<path d="M8 5.5v13l10-6.5z" fill="currentColor" stroke="none"/>', 18),
  pause: svg('<path d="M8.5 5.5v13M15.5 5.5v13" stroke-width="3"/>', 18),
  sun: svg('<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/>', 18),
  moon: svg('<path d="M19 14.5A7.5 7.5 0 0 1 9.5 5a7.5 7.5 0 1 0 9.5 9.5z"/>', 18),
  leaf: svg('<path d="M5 19c0-8 5-13 14-14-1 9-6 14-14 14z"/><path d="M5 19 13 11"/>', 18),
  roof: svg('<path d="M3.5 11 12 4.5l8.5 6.5"/><path d="M6 9.5V19h12V9.5"/>'),
  loft: svg('<path d="M3.5 7.5 12 2.5l8.5 5" stroke-dasharray="2 2.4"/><path d="M6 11h12M6 11v8h12v-8"/><path d="M6 15h12" stroke-width="1.4"/>'),
  ground: svg('<path d="M3 15.5 12 20l9-4.5L12 11z"/><path d="M8.5 15.2 12 17l3.5-1.8" stroke-width="1.4"/>'),
  close: svg('<path d="M6 6l12 12M18 6 6 18"/>', 20),
};
export const PEEL_NAMES = { roof: "Roofs on", loft: "Loft", ground: "Ground floor" };

/**
 * The handheld around a stage: a strip (back, the level's name), the pad, the face buttons, the select chips and a sheet
 * for everything else. `stage` is the picture's stage; `title` the page's heading. The page fills the sheet's
 * sections and wires the scene's buttons; `wireCamera` wires the camera's once the level is drawn.
 */
export function viewerChrome(h, { stage, title, back = "#/", embedded = false }) {
  const button = (cls, label, icon, extra = {}) => {
    const b = h("button", { class: `cottage-btn clay-chip ${cls}`, type: "button", "aria-label": label, title: label, ...extra });
    b.innerHTML = icon;
    return b;
  };
  const needle = h("span", { class: "cottage-needle", "aria-hidden": "true" });
  const b = {
    turnLeft: button("cottage-turn", "Turn left", ICONS.turnLeft, { title: "Turn left (Q or ←)", disabled: true }),
    panUp: button("cottage-arrow", "Move up", ICONS.up, { title: "Move (W)", disabled: true }),
    turnRight: button("cottage-turn", "Turn right", ICONS.turnRight, { title: "Turn right (E or →)", disabled: true }),
    panLeft: button("cottage-arrow", "Move left", ICONS.left, { title: "Move (A)", disabled: true }),
    compass: h("button", { class: "cottage-btn clay-chip cottage-compass", type: "button", "aria-label": "Put the view back", title: "Put the view back (0)", disabled: true },
      h("span", { class: "cottage-dial", "aria-hidden": "true" }, needle, h("span", { class: "cottage-n" }, "N"))),
    panRight: button("cottage-arrow", "Move right", ICONS.right, { title: "Move (D)", disabled: true }),
    panDown: button("cottage-arrow", "Move down", ICONS.down, { title: "Move (S)", disabled: true }),
    zoomOut: button("cottage-ab cottage-b", "Zoom out", ICONS.zoomOut, { title: "Zoom out (−)", disabled: true }),
    zoomIn: button("cottage-ab cottage-a", "Zoom in", ICONS.zoomIn, { title: "Zoom in (+)", disabled: true }),
    follow: button("cottage-face-btn cottage-follow", "Follow", ICONS.follow, { "aria-pressed": "false", title: "Follow (F)", disabled: true }),
    cutaway: button("cottage-face-btn cottage-cut", "Cutaway: Ground floor", ICONS.ground, { title: "Cutaway: roofs, loft, ground floor" }),
  };
  const preset = h("span", { class: "cottage-preset", "aria-live": "polite" }, "");
  const chip = (cls, label, icon, text) => { const c = h("button", { class: `cottage-select-chip clay-chip ${cls}`, type: "button", "aria-label": label, title: label }); c.innerHTML = icon; c.append(h("span", {}, text)); return c; };
  const s = {
    time: chip("cottage-time-chip", "Time of day and the day", ICONS.sun, "…"),
    day: chip("cottage-day-chip", "Play the day", ICONS.play, "Day"),
    season: chip("cottage-season-chip", "Season", ICONS.leaf, "Season"),
    menu: chip("cottage-menu-chip", "More controls", ICONS.more, "More"),
  };
  s.season.hidden = true; s.day.hidden = true;
  s.menu.setAttribute("aria-expanded", "false"); s.menu.setAttribute("aria-controls", "cottage-sheet");
  const sheetBody = h("div", { class: "cottage-sheet-body" });
  const shut = button("cottage-sheet-close", "Close", ICONS.close);
  const sheet = h("div", { class: "cottage-sheet clay-surface", id: "cottage-sheet", role: "dialog", "aria-label": "More controls", hidden: true },
    h("div", { class: "cottage-sheet-head" }, h("strong", {}, "Controls"), shut), sheetBody);
  const strip = h("div", { class: "cottage-strip" }, embedded ? null : h("a", { href: back, class: "cottage-back clay-chip", "aria-label": "Everything", title: "Everything" }, "←"), title, h("span", { class: "cottage-tabslot", "aria-hidden": "true" }));
  const pad = h("div", { class: "cottage-pad", role: "group", "aria-label": "Turn and move" }, b.turnLeft, b.panUp, b.turnRight, b.panLeft, b.compass, b.panRight, h("span", { class: "cottage-pad-gap" }), b.panDown, h("span", { class: "cottage-pad-gap" }));
  const face = h("div", { class: "cottage-face", role: "group", "aria-label": "Zoom, follow and cutaway" }, b.follow, b.cutaway, b.zoomOut, b.zoomIn, preset);
  const select = h("div", { class: "cottage-select", role: "group", "aria-label": "Time, day, season and more" }, s.time, s.day, s.season, s.menu);
  const controls = h("div", { class: "cottage-controls" }, strip, pad, face, select, sheet);
  const consoleEl = h("div", { class: `cottage-console${embedded ? " cottage-console--embedded" : ""}`, "data-layout": embedded ? "embedded" : layoutMode() }, stage, controls);
  const sections = {};
  const section = (id, label, ...kids) => { const el = h("section", { class: "cottage-sheet-section", "data-section": id, "aria-label": label }, h("h3", {}, label), h("div", { class: "cottage-sheet-row" }, ...kids)); sections[id] = el; sheetBody.append(el); return el; };
  const open = (id = null, yes = true) => {
    sheet.hidden = !yes;
    s.menu.setAttribute("aria-expanded", String(yes)); s.menu.classList.toggle("is-on", yes);
    if (yes && id && sections[id]) sections[id].scrollIntoView?.({ block: "start" });
    if (yes && !id) sheetBody.scrollTop = 0;
  };
  s.menu.onclick = () => open(null, sheet.hidden);
  s.time.onclick = () => open("time", sheet.hidden);
  s.season.onclick = () => open("season");
  shut.onclick = () => open(null, false);
  return { console: consoleEl, controls, strip, pad, face, select, sheet, sheetBody, buttons: b, chips: s, preset, needle, section, open };
}

/** Wire the camera's buttons to the rig, and keep them showing where the camera is (call the result after each picture). */
export function wireCamera(ui, rig, { followName = null } = {}) {
  const b = ui.buttons, c = rig.c;
  b.turnLeft.onclick = () => rig.turn(-1);
  b.turnRight.onclick = () => rig.turn(1);
  b.zoomIn.onclick = () => rig.zoomStep(1);
  b.zoomOut.onclick = () => rig.zoomStep(-1);
  b.compass.onclick = () => rig.reset();
  b.follow.onclick = () => rig.toggleFollow();
  // the pad's arrows move a quarter of the screen a press, and keep going while held
  for (const [key, dx, dy] of [["panUp", 0, -1], ["panDown", 0, 1], ["panLeft", -1, 0], ["panRight", 1, 0]]) {
    const el = b[key];
    let timer = null, held = false;
    const stop = () => { clearInterval(timer); timer = null; };
    el.addEventListener("pointerdown", (e) => { e.preventDefault(); held = true; rig.step(dx, dy); stop(); timer = setInterval(() => rig.step(dx, dy), 280); });
    for (const type of ["pointerup", "pointerleave", "pointercancel"]) el.addEventListener(type, stop);
    el.addEventListener("click", () => { if (held) { held = false; return; } rig.step(dx, dy); });   // (a key's press: Enter or Space)
  }
  for (const k of ["turnLeft", "turnRight", "zoomIn", "zoomOut", "compass", "follow", "panUp", "panDown", "panLeft", "panRight"]) b[k].disabled = false;
  if (!c.walkers?.length) b.follow.hidden = true;
  else if (followName) { b.follow.setAttribute("aria-label", `Follow ${followName}`); b.follow.title = `Follow ${followName} (F)`; }
  let shown = "";
  return () => {
    const v = c.view;
    if (!v) return;
    // the compass: where north (−z) is on the screen, turning with the camera
    const fx = -v.from.x, fz = -v.from.z, n = Math.hypot(fx, fz);
    const north = Math.atan2(-v.right.z, -fz / n);
    const steps = rig.steps(), rest = rig.anim ? Math.exp(rig.anim.l1) : c.state.zoom ?? c.ppm, at = rig.presetAt(c.cam.ppm ?? rest);
    const key = `${north.toFixed(3)}|${rig.following}|${rest}|${at.id}|${steps.join()}`;
    if (key === shown) return;
    shown = key;
    ui.needle.style.transform = `rotate(${(north * 180 / Math.PI).toFixed(1)}deg)`;
    b.follow.setAttribute("aria-pressed", String(rig.following));
    b.follow.classList.toggle("is-on", rig.following);
    b.zoomIn.classList.toggle("is-end", rest >= steps[steps.length - 1] / 1.02);
    b.zoomOut.classList.toggle("is-end", rest <= steps[0] * 1.02);
    const exact = Math.abs(Math.log(at.ppm / rest)) < 0.02;
    ui.preset.textContent = at.label;
    ui.preset.classList.toggle("is-between", !exact);
    ui.preset.title = `${at.label}: ${at.ppm} pixels to the metre, ${at.ppm * c.zoom} on this screen's own pixels`;
  };
}

// The phone's safe-area insets, read once from a probe that pads itself by them.
let probe = null;
function insets() {
  if (!probe) {
    probe = document.createElement("div");
    probe.style.cssText = "position:fixed;left:0;top:0;visibility:hidden;pointer-events:none;padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)";
    document.body.append(probe);
  }
  const s = getComputedStyle(probe);
  return { t: parseFloat(s.paddingTop) || 0, r: parseFloat(s.paddingRight) || 0, b: parseFloat(s.paddingBottom) || 0, l: parseFloat(s.paddingLeft) || 0 };
}

/**
 * Size the handheld to the phone: the screen a whole number of picture pixels each way (`px` device pixels to each),
 * as big as leaves the controls room, and the controls the rest, so the two fill the phone exactly. Sets the layout
 * (portrait, landscape, wide) and its sizes as CSS variables. Call it on every resize.
 */
export function layoutConsole(ui, px) {
  const el = ui.console;
  if (el.dataset.layout === "embedded") return;
  const W = window.innerWidth, H = window.innerHeight, dpr = window.devicePixelRatio || 1, mode = layoutMode(W, H), L = viewerConfig.layout, inset = insets();
  const snap = (css) => (Math.floor((css * dpr) / px + 1e-6) * px) / dpr;   // down to a whole number of picture pixels
  el.dataset.layout = mode;
  document.body.dataset.cottageLayout = mode;
  const root = document.documentElement.style;
  if (mode === "portrait") {
    const room = H - inset.t - inset.b;
    const screenH = snap(Math.min(W * L.portrait.aspect, room - L.portrait.controls));
    const controlsH = H - inset.t - screenH;   // (the bottom inset is padding inside the controls)
    root.setProperty("--cottage-screen-w", `${snap(W)}px`);
    root.setProperty("--cottage-screen-h", `${screenH}px`);
    root.setProperty("--cottage-console-h", `${H}px`);
    // the pad's and the face's buttons grow into the room there is: 44 px at the least, 66 at the most
    // (and fit across: the pad's three, the face's two at 1.22, the gaps and the margins)
    const across = Math.floor((W - inset.l - inset.r - 24 - 8 - 6 - 16 - 8) / (3 + 2 * 1.22));
    const cell = Math.max(44, Math.min(66, across, Math.floor((controlsH - inset.b - 44 - 52 - 48) / 3)));
    root.setProperty("--cottage-cell", `${cell}px`);
  } else if (mode === "landscape") {
    const side = L.landscape.side;
    const screenW = snap(W - 2 * side - inset.l - inset.r), screenH = snap(H - inset.t - inset.b);
    root.setProperty("--cottage-screen-w", `${screenW}px`);
    root.setProperty("--cottage-screen-h", `${screenH}px`);
    root.setProperty("--cottage-console-h", `${H}px`);
    root.setProperty("--cottage-side", `${(W - screenW) / 2}px`);
    root.setProperty("--cottage-cell", `${Math.max(44, Math.min(54, Math.floor((side - 14) / 3), Math.floor((H - inset.t - inset.b - 40) / 6)))}px`);
  } else {
    for (const k of ["--cottage-screen-w", "--cottage-screen-h", "--cottage-side"]) root.removeProperty(k);
    root.setProperty("--cottage-console-h", `${H}px`);
    root.setProperty("--cottage-cell", "46px");
  }
  return mode;
}
