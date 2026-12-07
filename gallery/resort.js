// The resort: a place you walk around, on a phone. #/resort
//
// You arrive at the pavilion, ride the tram out to the Forge District, run up the road, and walk into the Forge
// building to watch it work. One place is drawn at a time (resort-places.js, resort-forge.js), each inside the budget
// of a mid-range phone (resort-engine.js BUDGET, the same numbers as cottage.js `verdict`). Nothing on the page is
// written down: there is the picture, a stick, a jump button and a play button that walks the whole way for you.
//
//   #/resort            the pavilion, yours to walk; left alone for a while, it starts the walk for you
//   #/resort/tour       the whole way, walked for you
//   #/resort/ride       … /district, /forge: straight to that part
import { Stage, Rig, Assets, clamp, RUN, WALK } from "./resort-engine.js";
import { Pavilion } from "./resort-places.js";
import { Ride, District } from "./resort-road.js";
import { Forge } from "./resort-forge.js";

const BEATS = { pavilion: Pavilion, ride: Ride, district: District, forge: Forge };
const LEFT_ALONE = 9;   // seconds at the pavilion before the walk starts by itself

class Game {
  constructor(page, ui) {
    this.page = page; this.ui = ui;
    this.stage = new Stage(ui.canvas);
    this.rig = new Rig(this.stage.camera);
    this.assets = new Assets("");
    this.keys = new Set(); this.stick = { x: 0, y: 0, id: null }; this.look = { id: null, x: 0, y: 0 };
    this.jumpNow = false; this.held = false; this.auto = null; this.idle = 0; this.touched = false;
    this.ready = {}; this.place = null; this.beat = null; this.going = false; this.alive = true; this.measuring = false;
    this.listen();
  }

  async start(wanted) {
    this.manifest = (await this.assets.json("resort/manifest.json")) || { meshes: {}, cards: [], rough: [], postcards: [], figures: {} };
    this.then = performance.now();
    requestAnimationFrame((t) => this.frame(t));
    if (wanted === "tour") this.auto = { i: 0, wait: 0, stuck: 0 };
    await this.go(BEATS[wanted] ? wanted : "pavilion", true);
    this.wanted = wanted;
  }

  make(beat) { const place = new BEATS[beat](this); return place.build().then(() => place); }

  /** Get a place ready before it is needed (the ride gets the district ready). */
  prepare(beat) { return (this.ready[beat] ??= this.make(beat)); }

  /** Go to a place: the paper curtain closes, the old place is put away, the new one is shown. */
  async go(beat, first = false) {
    if (this.going || !this.alive) return;
    this.going = true;
    this.ui.curtain.classList.add("shut");
    if (!first) await new Promise((r) => setTimeout(r, 300));
    try {
      const place = await this.prepare(beat);
      delete this.ready[beat];
      if (!this.alive) { place.dispose(); return; }
      const old = this.place;
      this.place = place; this.beat = beat; this.held = false;
      old?.dispose();
      this.rig.set(place.eye);
      if (this.auto) this.auto = { i: 0, wait: 0.6, stuck: 0 };
      this.idle = 0;
      this.page.dataset.beat = beat;
      this.ui.curtain.classList.remove("shut");
    } catch (error) {
      console.error("resort:", error);
      this.error = String(error.stack || error);
    }
    this.going = false;
  }

  /** The place takes the visitor in hand (boarding the tram, going in at a door). */
  hold(on) { this.held = on; }

  tour(on = true) { this.auto = on ? { i: 0, wait: 0, stuck: 0 } : null; this.ui.play.classList.toggle("on", !!this.auto); }

  // ---- what the visitor asks for ----

  listen() {
    const on = (target, name, fn, o) => { target.addEventListener(name, fn, o); (this.off ||= []).push(() => target.removeEventListener(name, fn, o)); };
    const mine = () => { this.idle = 0; this.touched = true; if (this.auto) this.tour(false); };
    on(window, "keydown", (e) => {
      if (e.target.closest?.("input, textarea, select")) return;
      const k = e.key.toLowerCase();
      if (["w", "a", "s", "d", "arrowup", "arrowdown", "arrowleft", "arrowright", " "].includes(k)) { e.preventDefault(); mine(); this.keys.add(k); if (k === " " && !e.repeat) this.jumpNow = true; }
    });
    on(window, "keyup", (e) => this.keys.delete(e.key.toLowerCase()));
    on(window, "blur", () => this.keys.clear());
    const c = this.ui.canvas;
    on(c, "pointerdown", (e) => {
      mine();
      c.setPointerCapture?.(e.pointerId);
      const box = c.getBoundingClientRect(), x = e.clientX - box.left, y = e.clientY - box.top;
      // a finger low on the left is the stick; anywhere else it turns the eye
      if (e.pointerType !== "mouse" && this.stick.id === null && x < box.width * 0.55 && y > box.height * 0.42) {
        this.stick = { id: e.pointerId, ox: x, oy: y, x: 0, y: 0 };
        this.ui.stick.style.left = x + "px"; this.ui.stick.style.top = y + "px"; this.ui.stick.classList.add("on");
      } else if (this.look.id === null) this.look = { id: e.pointerId, x: e.clientX, y: e.clientY };
    });
    on(c, "pointermove", (e) => {
      if (e.pointerId === this.stick.id) {
        const box = c.getBoundingClientRect(), dx = e.clientX - box.left - this.stick.ox, dy = e.clientY - box.top - this.stick.oy, len = Math.hypot(dx, dy), far = 46;
        const k = len > far ? far / len : 1;
        this.stick.x = (dx * k) / far; this.stick.y = (-dy * k) / far;
        this.ui.nub.style.transform = `translate(${dx * k}px, ${dy * k}px)`;
      } else if (e.pointerId === this.look.id) {
        this.rig.drag(e.clientX - this.look.x, e.clientY - this.look.y);
        this.look.x = e.clientX; this.look.y = e.clientY;
      }
    });
    const up = (e) => {
      if (e.pointerId === this.stick.id) { this.stick = { x: 0, y: 0, id: null }; this.ui.stick.classList.remove("on"); this.ui.nub.style.transform = ""; }
      if (e.pointerId === this.look.id) this.look.id = null;
    };
    on(c, "pointerup", up); on(c, "pointercancel", up);
    on(this.ui.jump, "pointerdown", (e) => { e.preventDefault(); mine(); this.jumpNow = true; });
    on(this.ui.play, "click", () => { this.tour(!this.auto); this.idle = 0; this.touched = true; });
  }

  /** Where the visitor wants to go this step, on the ground: from the keys, the stick, or the walk being done for them. */
  wish(dt) {
    const place = this.place, you = place.you;
    if (this.auto && place.route?.length) return this.walkFor(dt, place, you);
    const k = this.keys;
    let x = (k.has("d") || k.has("arrowright") ? 1 : 0) - (k.has("a") || k.has("arrowleft") ? 1 : 0) + this.stick.x;
    let y = (k.has("w") || k.has("arrowup") ? 1 : 0) - (k.has("s") || k.has("arrowdown") ? 1 : 0) + this.stick.y;
    // two gaits, not every speed between: a gentle push on the stick walks, a full one (or a key) runs, so the
    // legs can always keep pace with the ground
    const len = Math.hypot(x, y);
    if (len > 0.08) { const to = len < 0.55 ? WALK / RUN : 0.8 + 0.2 * Math.min(1, (len - 0.55) / 0.45); x *= to / len; y *= to / len; }
    const jump = this.jumpNow;
    this.jumpNow = false;
    return { ...this.rig.onGround(x, y), jump };
  }

  /** The walk done for the visitor: along the place's own way through, a jump where it says, a pause where there is something to see. */
  walkFor(dt, place, you) {
    const a = this.auto, route = place.route, p = you.mover.pos;
    if (a.wait > 0) { a.wait -= dt; return { x: 0, z: 0, jump: false }; }
    if (a.i >= route.length) { if (place.loop) a.i = 0; else return { x: 0, z: 0, jump: false }; }
    const to = route[a.i], dx = to.x - p.x, dz = to.z - p.z, far = Math.hypot(dx, dz);
    if (to.yaw !== undefined) this.rig.yaw += clamp(Math.atan2(Math.sin(to.yaw - this.rig.yaw), Math.cos(to.yaw - this.rig.yaw)), -dt * 1.2, dt * 1.2);
    if (far < (to.near || 0.35)) { a.i++; a.wait = to.wait || 0; a.stuck = 0; return { x: 0, z: 0, jump: !!to.jump }; }
    a.stuck = you.mover.speed < 0.4 ? a.stuck + dt : 0;
    const jump = !!to.hop && you.mover.onGround && far < to.hop || a.stuck > 0.8;
    if (a.stuck > 0.8) a.stuck = 0.3;
    const pace = to.pace || 1;
    return { x: (dx / far) * pace, z: (dz / far) * pace, jump };
  }

  frame(now) {
    if (!this.alive) return;
    requestAnimationFrame((t) => this.frame(t));
    const dt = Math.min(0.05, Math.max(0.001, (now - this.then) / 1000));
    this.then = now;
    if (this.measuring) return;
    this.stage.fit(this.page.clientWidth || innerWidth, this.page.clientHeight || innerHeight);
    if (!this.place) return;
    this.advance(dt);
    this.stage.draw(this.place.scene);
  }

  /** One step of everything, and the picture's parts placed for the eye. */
  advance(dt) {
    const place = this.place, you = place.you, m = you.mover;
    // left alone at the start, the walk begins by itself
    if (!this.auto && !this.touched && this.beat === "pavilion" && !this.wanted && (this.idle += dt) > LEFT_ALONE) this.tour(true);
    const wish = this.held || this.going ? { x: 0, z: 0, jump: false } : this.wish(dt);
    m.step(dt, wish, wish.jump, place.ground);
    place.step(dt);
    const card = you.card;
    if (!m.locked) {
      card.anim = !m.onGround ? "jump" : m.speed > 0.3 ? (m.speed < 2 ? "walk" : "run") : "idle";
      card.frameOverride = !m.onGround ? (m.vel.y > 0 ? 0 : 1) : null;
      // the legs go at the pace the ground does: cycles a second = speed over the ground / what one cycle covers
      const gait = card.sheet.meta.anims[card.anim];
      card.rate = gait?.stride && m.onGround ? clamp(m.speed / (gait.stride * card.scale), 0.8, 2.1) * gait.seconds : 1;
    }
    card.pos.copy(m.pos); card.facing = m.facing;
    card.floor = place.ground.top(m.pos.x, m.pos.z, m.pos.y + 0.05, 0.18);
    this.rig.update(dt, place.focus(), m.facing, !m.locked && m.speed > 0.6);
    place.frame(dt, this.stage.camera);
  }

  // ---- for the tests (scripts/resort/test_resort.py): what a picture costs. Never shown on the page. ----

  reading() {
    const place = this.place;
    return {
      ready: !!place && !this.going, beat: this.beat, calls: this.stage.last.calls, triangles: this.stage.last.triangles,
      memory: { total: place ? (place.memory + this.stage.memory) / 1048576 : 0 }, measured: this.measured || null,
      picture: this.stage.size, zoom: this.stage.zoom, cards: place?.cards.count || 0, sheets: place?.cards.layers.length || 0,
    };
  }

  /** Draw `count` pictures one after another, each waited for, and time them (as cottage.js `measure` does). */
  async measure(count = 40) {
    this.measuring = true;
    const gl = this.stage.renderer.getContext(), pixel = new Uint8Array(4), took = [];
    for (let k = 0; k < count + 5; k++) {
      const began = performance.now();
      this.advance(1 / 30);
      this.stage.draw(this.place.scene);
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
      if (k >= 5) took.push(performance.now() - began);
      if (k % 8 === 7) await new Promise((r) => setTimeout(r, 0));
    }
    this.measuring = false;
    took.sort((a, b) => a - b);
    this.measured = { median: took[Math.floor(took.length / 2)], slow: took[Math.floor(took.length * 0.95)], count };
    return this.reading();
  }

  state() {
    const you = this.place?.you;
    return { beat: this.beat, going: this.going, auto: !!this.auto, held: this.held, at: you ? [you.mover.pos.x, you.mover.pos.y, you.mover.pos.z].map((v) => +v.toFixed(2)) : null,
      jumps: you?.mover.jumps || 0, anim: you?.card.anim, state: this.place?.state, error: this.error || null, eye: [this.rig.yaw, this.rig.pitch].map((v) => +v.toFixed(2)) };
  }

  dispose() {
    this.alive = false;
    for (const off of this.off || []) off();
    this.place?.dispose();
    for (const p of Object.values(this.ready)) p.then((place) => place.dispose()).catch(() => {});
    this.stage.dispose();
    document.documentElement.classList.remove("resort-full");
    delete window.forgeResort;
  }
}

export function resortPage({ h, wanted }) {
  const canvas = h("canvas", { class: "resort-view" });
  const nub = h("i");
  const stick = h("div", { class: "resort-stick" }, nub);
  const jump = h("button", { class: "resort-jump", type: "button", "aria-label": "Jump" });
  const play = h("button", { class: "resort-play", type: "button", "aria-label": "Walk it for me" });
  const back = h("a", { class: "resort-back", href: "#/", "aria-label": "Back to the gallery" });
  const curtain = h("div", { class: "resort-curtain shut" });
  const page = h("section", { class: "resort-page" }, canvas, stick, jump, play, back, curtain);
  document.documentElement.classList.add("resort-full");
  const game = new Game(page, { canvas, stick, nub, jump, play, curtain });
  window.forgeResort = {
    get ready() { return !!game.place && !game.going; },
    get beat() { return game.beat; },
    reading: () => game.reading(), measure: (n) => game.measure(n), state: () => game.state(),
    go: (beat) => game.go(beat), tour: (on) => game.tour(on), game,
  };
  game.start(wanted).then(() => { if (game.auto) play.classList.add("on"); });
  page.dispose = () => game.dispose();
  return page;
}
