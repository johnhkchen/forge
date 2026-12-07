// The resort's places out of doors: the pavilion and its station, the tram ride, the Forge District.
// (The Forge building's inside is resort-forge.js.) Each place is its own instance: its own sheet of pictures, its
// own one draw of everything solid, its own cards, and it is put away when the visitor leaves.
//
// A place is authored here as numbers, in metres: x east, y up, z south. What is built by hand is simple geometry
// with painted colours (floors, posts, beams, roofs, rails); everything with a shape of its own is a small painted
// mesh from the pipeline (resort/meshes/, cottage/meshes/), listed in resort/manifest.json. A mesh that has not been
// made yet is drawn as a plain block, so a place stands at every stage of the making.
import * as THREE from "three";
import { Atlas, WorldBuilder, CardBatch, Quads, Ground, Mover, fit, rgb, clamp, lerp, ease, turnTo } from "./resort-engine.js";

// The house colours (the resort's sage, cream and copper-brown, and the Forge crew's teal, tomato and sun yellow).
export const C = {
  cream: 0xf3ead8, paper: 0xfff6e6, sage: 0xa9c4a0, sageDeep: 0x7fa37a, copper: 0xa5673f, copperDark: 0x7d4a2c, teal: 0x1f6f6b, tealLight: 0x3d8f8a,
  tomato: 0xd9442e, sun: 0xf2b632, grass: 0x97c77f, grassDark: 0x7fb46c, path: 0xeadfc6, stone: 0xd3cbbd, stoneDark: 0xb6ad9f, ink: 0x3a2f3f,
  sky: 0x7cc3ea, haze: 0xe4f3f4, rail: 0x6b6470, wood: 0x8a5a3a, gravel: 0xbdb3a2, water: 0x8fd0e6, snow: 0xf4f7fa, night: 0x2a2440, glow: 0xffd98a,
};
const mix = (a, b, t) => { const p = rgb(a), q = rgb(b); return [lerp(p[0], q[0], t), lerp(p[1], q[1], t), lerp(p[2], q[2], t)]; };
const M4 = () => new THREE.Matrix4();

// The open tram (res-tram-built): its deck and its bench top as shares of its height, how far across from the middle the
// bench is (a share of its width), how far along (a share of its length), and which way the visitor faces sitting on it.
// The ride's eye looks forward and to the left (north, -z), where the past places stand: so the visitor sits on the
// south bench (+z) and looks north across the car, the way the eye does.
// long: its length in metres (shorter than the first tram: it is taller for its length); turn: turned end for end, so
// its lamp leads; front: where the conductor stands, a share of its length ahead of the middle.
const OPEN_TRAM = { long: 6.4, turn: 0, deck: 0.36, bench: 0.55, across: 0.27, along: -0.12, faces: Math.PI, front: 0.3 };

export class Place {
  constructor(game, o = {}) {
    this.game = game; this.assets = game.assets; this.manifest = game.manifest;
    this.scene = new THREE.Scene();
    this.atlas = new Atlas(...(o.atlas || [1024, 1024]));
    this.b = new WorldBuilder(this.atlas);
    this.cards = new CardBatch(o.cards || 48);
    this.shadows = new Quads(o.shadows || 64, { soft: true });
    this.glass = new Quads(o.panes || 48);
    this.ground = new Ground();
    this.m = {}; this.sheets = {};
    this.light = { sun: [0.38, 0.72, 0.58], sunColour: 0x858070, sky: 0x808a99, ground: 0x66605a, fog: C.haze, fogRange: [70, 320] };
    this.blobs = [];          // moving things that cast a round shadow: () => [x, y, z, r]
    this.route = [];          // the tour's way through: [{ x, z, jump, wait, yaw }]
    this.eye = { yaw: 0, pitch: 0.3, dist: 7.5, height: 1.15 };
    this.clock = 0;
  }

  /** Fetch what the place needs: small meshes by name, and people's sheets of cards. */
  async load({ meshes = [], cards = [], rough = [] } = {}) {
    await Promise.all([
      // a style on trial (game.style, e.g. "built"): a piece that has been made again in it stands in for the first one
      ...meshes.map(async (n) => {
        const again = this.game.style && this.manifest.meshes[`${n}-${this.game.style}`] ? `${n}-${this.game.style}` : n, url = this.manifest.meshes[again];
        this.m[n] = url ? await this.assets.mesh(url) : null;
        if (again !== n) (this.again ??= {})[n] = again;
      }),
      ...rough.map(async (n) => { this.m["rough:" + n] = this.manifest.rough.includes(n) ? await this.assets.mesh(`resort/rough/${n}.glb`) : null; }),
      ...cards.map(async (n) => { const again = this.game.style && this.manifest.cards.includes(`${n}-${this.game.style}`) ? `${n}-${this.game.style}` : n; this.sheets[n] = this.manifest.cards.includes(again) ? await this.assets.sheet(again) : null; }),
    ]);
  }

  /** Stand a small mesh in the place. o: x, y, z, ry, h (how tall) or w (how long), slot (it moves), solid (false, "box", or a radius), proxy colour. */
  put(name, o = {}) {
    const a = this.m[name], x = o.x || 0, y = o.y || 0, z = o.z || 0;
    let w, h, d;
    if (a) {
      const s = o.h ? o.h / a.size.y : o.w ? o.w / Math.max(a.size.x, a.size.z) : o.scale || 1, quarter = Math.abs(Math.sin(o.ry || 0)) > 0.7;
      w = (quarter ? a.size.z : a.size.x) * s; d = (quarter ? a.size.x : a.size.z) * s; h = a.size.y * s;
      this.b.mesh(a, fit(a, o.slot ? { ...o, x: 0, y: 0, z: 0 } : o), { slot: o.slot, tint: o.tint, glow: o.glow });
    } else {
      w = o.gw || o.w || (o.h || 1) * 0.8; d = o.gd || w; h = o.h || w;
      this.b.box(o.slot ? 0 : x, o.slot ? 0 : y, o.slot ? 0 : z, w, h, d, o.proxy || 0xc9c1b4, { ry: o.ry, slot: o.slot, top: 0xd9d2c6 });
    }
    if (o.solid !== false && !o.slot) {
      if (o.solid === "box") this.ground.block(x, z, w, d, y + h * (o.stand ?? 1));
      else this.ground.post(x, z, typeof o.solid === "number" ? o.solid : Math.max(w, d) * 0.36, y + h * (o.stand ?? 1));
    }
    return { w, h, d };
  }

  /** A person: a card. who: the sheet's name. */
  person(who, o = {}) {
    const sheet = this.cards.addSheet(this.sheets[who], o.swap ? { swap: o.swap } : {});
    return this.cards.add(sheet, o);
  }

  /** The visitor comes in here. */
  arrive(x, z, facing = Math.PI, y = 0) {
    const mover = new Mover(x, z);
    mover.pos.y = y; mover.facing = facing;
    const card = this.person("visitor", { x, y, z, facing });
    this.you = { mover, card };
    return this.you;
  }

  // ---- authoring helpers ----

  /** The sky: a dome that goes with the eye, the colour of haze at the rim and of sky overhead; and a few clouds. */
  sky(top = C.sky, rim = C.haze, clouds = 7) {
    const b = this.b, slot = this.skySlot = b.slot(), R = 420, seg = 14, rings = [[-0.12, rim], [0.03, rim], [0.16, mix(rim, top, 0.45)], [0.42, mix(rim, top, 0.85)], [1.1, rgb(top)], [1.57, rgb(top)]];
    for (let r = 0; r < rings.length - 1; r++) for (let k = 0; k < seg; k++) {
      const a0 = (k / seg) * Math.PI * 2, a1 = ((k + 1) / seg) * Math.PI * 2, [e0, c0] = rings[r], [e1, c1] = rings[r + 1];
      const P = (a, e) => [Math.cos(a) * Math.cos(e) * R, Math.sin(e) * R, Math.sin(a) * Math.cos(e) * R];
      const lo = typeof c0 === "number" ? rgb(c0) : c0, hi = typeof c1 === "number" ? rgb(c1) : c1;
      b.quad(P(a0, e0), P(a1, e0), P(a1, e1), P(a0, e1), lo, { slot, glow: 2, colours: [lo, lo, hi, hi], both: true });
    }
    let seed = 7;
    const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    for (let i = 0; i < clouds; i++) {
      const a = rnd() * Math.PI * 2, e = 0.2 + rnd() * 0.34, w = 26 + rnd() * 30, h = 6 + rnd() * 4, d = 330;
      const cx = Math.cos(a) * d, cz = Math.sin(a) * d, cy = Math.sin(e) * d, tx = -Math.sin(a), tz = Math.cos(a);
      for (const [dx, dy, s] of [[0, 0, 1], [-0.34, -0.25, 0.62], [0.36, -0.2, 0.7]]) {
        const ox = cx + tx * dx * w, oz = cz + tz * dx * w, oy = cy + dy * h, hw = (w * s) / 2, hh = (h * s) / 2;
        b.quad([ox - tx * hw, oy - hh, oz - tz * hw], [ox + tx * hw, oy - hh, oz + tz * hw], [ox + tx * hw, oy + hh, oz + tz * hw], [ox - tx * hw, oy + hh, oz - tz * hw], 0xffffff, { slot, glow: 2, both: true });
      }
    }
  }

  /** A rounded hill, far off. */
  hill(x, z, rx, rz, h, colour, y = 0) {
    const b = this.b, seg = 10, rings = 4, col = rgb(colour), top = mix(colour, 0xffffff, 0.14);
    for (let r = 0; r < rings; r++) for (let k = 0; k < seg; k++) {
      const P = (ri, ki) => { const t = ri / rings, a = (ki / seg) * Math.PI * 2, f = Math.cos(t * Math.PI / 2); return [x + Math.cos(a) * rx * f, y + h * Math.sin(t * Math.PI / 2), z + Math.sin(a) * rz * f]; };
      const c0 = [0, 1, 2].map((i) => lerp(col[i], top[i], r / rings)), c1 = [0, 1, 2].map((i) => lerp(col[i], top[i], (r + 1) / rings));
      b.quad(P(r, k + 1), P(r, k), P(r + 1, k), P(r + 1, k + 1), c0, { colours: [c0, c0, c1, c1] });
    }
  }

  /** A flat board between two points (a rafter, a cable, a rail on a slope): `wide` across, seen from both sides. */
  plank(a, b, wide, colour, o = {}) {
    const up = o.flat ? [0, 0, 0] : [0, wide / 2, 0];
    let side = [0, 0, 0];
    if (o.flat) { const dx = b[0] - a[0], dz = b[2] - a[2], len = Math.hypot(dx, dz) || 1; side = [(-dz / len) * wide / 2, 0, (dx / len) * wide / 2]; }
    const off = (p, s) => [p[0] + s * (up[0] + side[0]), p[1] + s * (up[1] + side[1]), p[2] + s * (up[2] + side[2])];
    this.b.quad(off(a, -1), off(b, -1), off(b, 1), off(a, 1), colour, { ...o, both: true });
  }

  /** A string of little flags between two points, dipping in the middle. */
  bunting(a, b, n, colours, drop = 0.5, size = 0.34) {
    const at = (t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t) - drop * 4 * t * (1 - t), lerp(a[2], b[2], t)];
    for (let i = 0; i < n; i++) {
      const p = at(i / n), q = at((i + 0.72) / n), mid = at((i + 0.36) / n);
      this.b.quad(p, q, [mid[0], mid[1] - size, mid[2]], [mid[0], mid[1] - size, mid[2]], colours[i % colours.length], { both: true });
    }
    for (let i = 0; i < 8; i++) this.plank(at(i / 8), at((i + 1) / 8), 0.03, C.ink);
  }

  /** A stretch of track along x at z, from x0 to x1: gravel, sleepers, two rails. */
  track(x0, x1, z, y = 0) {
    const b = this.b, len = x1 - x0, mid = (x0 + x1) / 2;
    b.quad([x0, y + 0.02, z + 1.9], [x1, y + 0.02, z + 1.9], [x1, y + 0.02, z - 1.9], [x0, y + 0.02, z - 1.9], C.gravel);
    for (let x = x0 + 0.6; x < x1; x += 1.5) b.box(x, y + 0.02, z, 0.34, 0.1, 2.5, C.wood, { skip: "b" });
    for (const dz of [-0.75, 0.75]) b.box(mid, y + 0.12, z + dz, len, 0.1, 0.13, C.rail, { skip: "b", top: 0x8d8794 });
  }

  /** A square post with a stone foot and a cap. */
  post(x, y, z, tall, o = {}) {
    const t = o.thick || 0.36;
    this.b.box(x, y, z, t + 0.3, 0.42, t + 0.3, o.foot ?? C.stone);
    this.b.box(x, y + 0.42, z, t, tall - 0.42, t, o.colour ?? C.cream, { side: o.side ?? 0xe6dcc8 });
    this.b.box(x, y + tall - 0.16, z, t + 0.26, 0.2, t + 0.26, o.cap ?? C.copper);
    if (o.solid !== false) this.ground.post(x, z, t * 0.62, y + tall);
  }

  /** A flat piece of ground or floor. */
  floor(x0, x1, z0, z1, y, colour, o = {}) { this.b.quad([x0, y, z1], [x1, y, z1], [x1, y, z0], [x0, y, z0], colour, o); }

  /** The tram: a moving piece 7.4 m long, lying along the track (x). Returns what the place needs to drive it. */
  // (OPEN_TRAM, at the top of this file: where the visitor sits in the open tram, as shares of its height, width and length)
  tramAt(x, z, y = 0.2) {
    const a = this.m["res-tram"], long = a ? Math.max(a.size.x, a.size.z) : 1, slot = this.b.slot(), open = !!this.again?.["res-tram"], L = open ? OPEN_TRAM.long : 7.4;
    this.put("res-tram", { slot, w: L, ry: (a && a.size.z > a.size.x ? Math.PI / 2 : 0) + (open ? OPEN_TRAM.turn : 0), gw: L, gd: 2.3, h: a ? undefined : 2.9, proxy: C.cream });
    const tram = { slot, x, z, y, deck: y + (a ? (L / long) * a.size.y * 0.2 : 0.55), top: y + (a ? (L / long) * a.size.y : 2.9) - 0.1, speed: 0, front: 2.3 };
    tram.seat = tram.top - 0.12;   // sitting on the roof: the card's knees are at the roof, the shins behind it
    tram.back = -0.6; tram.side = 0; tram.faces = Math.PI / 2;
    if (open) {
      // the open tram: no roof, so the visitor rides inside, on a bench along the wall, turned to look across the car
      const s = L / long;
      tram.inside = true;
      tram.deck = y + a.size.y * s * OPEN_TRAM.deck;
      tram.seat = y + a.size.y * s * OPEN_TRAM.bench;
      tram.side = Math.min(a.size.x, a.size.z) * s * OPEN_TRAM.across;
      tram.back = OPEN_TRAM.along * L; tram.faces = OPEN_TRAM.faces; tram.front = OPEN_TRAM.front * L;
    }
    for (const dx of [-2.2, 0, 2.2]) this.blobs.push(() => [tram.x + dx, 0.06, tram.z, 1.7, 0.22]);
    return tram;
  }

  moveTram(tram, t = 0) { this.world.place(tram.slot, M4().makeTranslation(tram.x, tram.y + Math.sin(t * 9) * 0.008 * Math.min(1, tram.speed), tram.z)); }

  /** A tunnel the track goes into, under a hill: its mouth at x, the hill beyond it to the east (dir 1) or west (-1). */
  tunnel(x, z, dir, colour = 0x86b97a) {
    const b = this.b;
    this.hill(x + dir * 31, z, 30, 44, 17, colour);
    for (const s of [-1, 1]) b.box(x - dir * 0.3, 0, z + s * 2.9, 1.2, 5.2, 1.3, C.stone, { side: C.stoneDark });
    b.box(x - dir * 0.3, 4.6, z, 1.3, 1.1, 7.6, C.cream, { top: C.stone });
    b.box(x - dir * 0.3, 5.7, z, 1.5, 0.3, 8.2, C.copper);
    b.box(x + dir * 9.4, 0.03, z, 18, 4.7, 4.6, 0x241f33, { glow: 2, skip: "b" });   // the dark inside
  }

  /** People who walk a round of their own: { card, pts: [[x, z, wait, anim]], speed }. */
  stroll(card, pts, speed = 1.1, y = 0) {
    if (!card) return null;
    const s = { card, pts, i: 0, wait: 0, speed, y, walk: "walk" };
    card.pos.set(pts[0][0], y, pts[0][1]);
    (this.strolls ||= []).push(s);
    return s;
  }

  strollAll(dt) {
    for (const s of this.strolls || []) {
      const c = s.card, to = s.pts[s.i], dx = to[0] - c.pos.x, dz = to[1] - c.pos.z, far = Math.hypot(dx, dz);
      if (s.wait > 0) { s.wait -= dt; c.anim = s.rest || "idle"; c.rate = 1; continue; }
      if (far < 0.08) { s.wait = to[2] || 0; s.rest = to[3] || "idle"; if (to[4]) s.walk = to[4]; s.i = (s.i + 1) % s.pts.length; continue; }
      const step = Math.min(far, s.speed * dt);
      c.pos.x += (dx / far) * step; c.pos.z += (dz / far) * step;
      c.facing += turnTo(c.facing, Math.atan2(dx, dz)) * Math.min(1, dt * 10);
      c.anim = s.walk;
      c.rate = clamp(s.speed / ((c.sheet.meta.walk?.speed || 1) * c.scale), 0.6, 1.5);
    }
  }

  /** Close the building: everything solid becomes one draw. */
  finish() {
    this.world = this.b.build(this.light);
    this.scene.add(this.world.mesh, this.shadows.mesh, this.cards.mesh, this.glass.mesh);
    this.cards.uniforms.fogColor.value.set(...rgb(this.light.fog ?? C.haze));
    this.cards.uniforms.fogRange.value.set(...(this.light.fogRange || [70, 320]));
    if (this.light.wash) this.cards.uniforms.wash.value.set(...rgb(this.light.wash).map((v) => v * 1.0));
    this.glass.done();
  }

  /** One step of the place: what it does on its own, and what it does to the visitor. */
  step(dt) { this.clock += dt; this.update?.(dt, this.clock); }

  /** Where the eye looks: the visitor, unless the place says otherwise. */
  focus() { return this.you.mover.pos; }

  /** Everything that moves is placed for this eye. */
  frame(dt, camera) {
    const s = this.shadows;
    s.clear();
    for (const c of this.cards.cards) {
      if (!c.show || !c.shadow || c.flat) continue;
      const floor = c.floor ?? c.pos.y, up = clamp((c.pos.y - floor) / 2.5, 0, 0.7);
      s.blob(c.pos.x, floor + 0.035, c.pos.z, 0.36 * c.scale * (1 - up * 0.5), 0.28 * (1 - up));
    }
    for (const blob of this.blobs) { const [x, y, z, r, a] = blob(); if (r > 0) s.blob(x, y + 0.03, z, r, a ?? 0.24); }
    s.done();
    if (this.skySlot) this.world.place(this.skySlot, M4().makeTranslation(camera.position.x, 0, camera.position.z));
    this.cards.update(camera, dt);
  }

  get memory() { return this.world.memory + this.cards.memory + this.shadows.memory + this.glass.memory; }

  dispose() { this.world?.dispose(); this.cards.dispose(); this.shadows.dispose(); this.glass.dispose(); }
}

// ---------------------------------------------------------------- the pavilion and its station

const TREES = [["oak", 5.6], ["tree-broadleaf", 5.2], ["tree-birch", 5.4], ["tree-apple", 3.6]];

export class Pavilion extends Place {
  constructor(game) { super(game, { atlas: [1024, 1024] }); this.name = "pavilion"; }

  async build() {
    await this.load({
      meshes: ["res-sapling", "res-tram", "res-kiosk", "res-clock", "oak", "tree-broadleaf", "tree-birch", "tree-apple", "shrub-round", "shrub-flowering", "flower-bed", "planter-tall",
        "lantern", "rose-arch", "way-post", "bench", "pot-vase-painted", "carp-figurehead", "fig-haniwa-ninja", "bird-bath"],
      cards: ["visitor", "conductor"],
    });
    const b = this.b, g = this.ground;
    this.sky();
    // the land: grass, the way in, far hills
    b.quad([-160, 0, 160], [160, 0, 160], [160, 0, -160], [-160, 0, -160], C.grass);
    for (const [x, z, rx, rz, h, c] of [[-120, -150, 90, 60, 34, 0x86b97a], [40, -190, 120, 70, 46, 0x7fb07c], [170, -90, 80, 80, 30, 0x8cbd80], [-190, 10, 70, 110, 38, 0x82b47c], [150, 120, 100, 70, 28, 0x8fbf82], [-60, 190, 130, 60, 32, 0x88b97e]]) this.hill(x, z, rx, rz, h, c);
    b.quad([-2.4, 0.012, 26], [2.4, 0.012, 26], [2.4, 0.012, 8.9], [-2.4, 0.012, 8.9], C.path);
    b.quad([-2.6, 0.012, -8.9], [2.6, 0.012, -8.9], [2.6, 0.012, -12.2], [-2.6, 0.012, -12.2], C.path);

    // ---- the pavilion: a frame with room to grow ----
    const F = 0.3;   // its floor
    b.box(0, 0, 0, 24.4, F, 17.2, C.stone, { top: C.cream });
    g.block(0, 0, 24.4, 17.2, F);
    for (const z of [8.9, -8.9]) { b.box(0, 0, z, 7, 0.15, 0.7, C.stoneDark, { top: C.stone }); g.block(0, z, 7, 0.7, 0.15); }
    // the floor's pattern: a sage band round it and a ring at the middle
    for (const [x, z, w, d] of [[0, 7.9, 22.8, 0.35], [0, -7.9, 22.8, 0.35], [11.2, 0, 0.35, 15.5], [-11.2, 0, 0.35, 15.5]]) b.quad([x - w / 2, F + 0.012, z + d / 2], [x + w / 2, F + 0.012, z + d / 2], [x + w / 2, F + 0.012, z - d / 2], [x - w / 2, F + 0.012, z - d / 2], C.sage);
    b.cyl(0, F, 0, 3.7, 0.014, C.sage, { seg: 20 });
    b.cyl(0, F, 0, 3.3, 0.02, C.cream, { seg: 20 });
    // posts: a low row down each side, a tall row each side of the middle
    const cols = [-10.5, -5.25, 0, 5.25, 10.5], LOW = 5.0, HIGH = 7.5;
    for (const x of cols) for (const z of [-7, 7]) this.post(x, F, z, LOW);
    for (const x of cols) if (x) for (const z of [-2.7, 2.7]) this.post(x, F, z, HIGH, { thick: 0.42 });
    // beams along and across
    for (const z of [-7, 7]) b.box(0, F + LOW, z, 21.9, 0.32, 0.3, C.copper, { top: C.copperDark });
    for (const z of [-2.7, 2.7]) b.box(0, F + HIGH, z, 21.9, 0.36, 0.34, C.copper, { top: C.copperDark });
    for (const x of cols) b.box(x, F + HIGH, 0, 0.3, 0.3, 5.4, C.copper);
    // the side aisles: open rafters, a pergola that lets the sky in
    for (let x = -10.5; x <= 10.51; x += 1.3125) for (const s of [-1, 1]) this.plank([x, F + LOW + 0.34, s * 7.5], [x, F + HIGH - 0.5, s * 2.7], 0.22, C.copperDark);
    for (const s of [-1, 1]) for (const t of [0.34, 0.67]) b.box(0, F + lerp(LOW + 0.34, HIGH - 0.5, t), s * lerp(7.5, 2.7, t), 21.6, 0.1, 0.12, C.copper);
    // the middle: a roof of its own, and a small lantern on the ridge
    b.roof(0, F + HIGH + 0.36, 0, 23, 6.6, 2.0, C.teal, { gable: C.cream });
    b.box(0, F + HIGH + 1.9, 0, 4.2, 0.9, 1.5, C.cream, { glow: 0.25 });
    for (const x of [-1.4, 0, 1.4]) for (const s of [-1, 1]) b.quad([x - 0.45, F + HIGH + 2.05, s * 0.76], [x + 0.45, F + HIGH + 2.05, s * 0.76], [x + 0.45, F + HIGH + 2.65, s * 0.76], [x - 0.45, F + HIGH + 2.65, s * 0.76], C.glow, { glow: 1, both: true });
    b.roof(0, F + HIGH + 2.8, 0, 4.8, 2.1, 0.7, C.teal, { gable: C.cream });
    // flags between the posts
    const FLAGS = [C.tomato, C.sun, C.cream, C.sage, C.teal];
    for (let i = 0; i < cols.length - 1; i++) for (const z of [-7, 7]) this.bunting([cols[i], F + LOW - 0.5, z], [cols[i + 1], F + LOW - 0.5, z], 9, FLAGS);
    // the middle of it all: a young tree, with a seat round it
    this.put("res-sapling", { x: 0, y: F, z: 0, h: 3.5, solid: 1.25, proxy: 0x9ccf8a });
    for (const [x, z, w, d] of [[2.75, 0, 0.55, 2.4], [-2.75, 0, 0.55, 2.4], [0, 2.75, 2.4, 0.55], [0, -2.75, 2.4, 0.55]]) { b.box(x, F, z, w, 0.46, d, C.copper, { top: 0xba7b4f }); g.block(x, z, w, d, F + 0.46); }
    // stands down each side: three hold a made thing, the rest wait for theirs
    const stands = [[-7.9, -4.8, "pot-vase-painted", 1.25], [-2.6, -4.8], [2.6, -4.8], [7.9, -4.8, "carp-figurehead", 1.6], [-7.9, 4.8], [-2.6, 4.8, "fig-haniwa-ninja", 1.3], [2.6, 4.8], [7.9, 4.8]];
    for (const [x, z, piece, tall] of stands) {
      b.box(x, F, z, 1.5, 0.75, 1.5, C.cream, { top: C.sage, side: 0xe6dcc8 });
      b.box(x, F + 0.75, z, 1.1, 0.06, 1.1, C.copper);
      g.block(x, z, 1.5, 1.5, F + (piece ? 2.6 : 0.81));
      if (piece) this.put(piece, { x, y: F + 0.81, z, h: tall, solid: false });
    }
    for (const [x, z] of [[-4.6, 8.3], [4.6, 8.3], [-4.6, -8.3], [4.6, -8.3]]) this.put("lantern", { x, y: 0, z, h: 1.05, solid: 0.3 });
    for (const x of [-13.4, 13.4]) for (const z of [-5, 0, 5]) this.put("planter-tall", { x, z, w: 3.4, ry: Math.PI / 2, solid: "box" });
    // the way in
    for (const x of [-3.3, 3.3]) this.put("lantern", { x, z: 15.5, h: 1.05, solid: 0.3 });
    this.put("way-post", { x: 3.3, z: 12.2, h: 2.3, solid: 0.25 });
    this.put("bird-bath", { x: -6.4, z: 12.6, h: 1.15, solid: 0.5 });
    for (const [x, z] of [[-3.6, 19], [3.6, 19], [-3.4, 11.2], [6.3, 10.4], [-9.2, 10.2]]) this.put("flower-bed", { x, z, w: 2.4, solid: false });
    let seed = 11;
    const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    for (const [x, z] of [[-17, 14], [-22, 4], [-19, -7], [17.5, 13], [22, 2], [19.5, -8.5], [-9, 21], [10, 22], [-27, -14], [27, 16], [-30, 20], [14, -27], [-13, -27], [31, -6]]) {
      const [name, tall] = TREES[Math.floor(rnd() * TREES.length)];
      this.put(name, { x, z, h: tall * (0.85 + rnd() * 0.4), ry: rnd() * 6.28, solid: 0.45 });
    }
    for (const [x, z] of [[-15, 9.5], [15.2, 9.2], [-16.5, -3], [16.8, -3.4], [8, 15], [-7.5, 16.5]]) this.put(rnd() > 0.5 ? "shrub-round" : "shrub-flowering", { x, z, h: 1.1 + rnd() * 0.5, ry: rnd() * 6.28, solid: 0.6 });

    // ---- the station ----
    const P = 0.45;   // the platform's top
    b.box(0, 0, -15.5, 21, P, 4.8, C.stone, { top: C.cream });
    b.quad([-10.5, P + 0.012, -17.45], [10.5, P + 0.012, -17.45], [10.5, P + 0.012, -17.85], [-10.5, P + 0.012, -17.85], C.sun);   // the edge to mind
    g.block(0, -15.5, 21, 4.8, P);
    b.box(0, 0, -12.9, 6, 0.3, 0.4, C.stoneDark, { top: C.stone }); g.block(0, -12.9, 6, 0.4, 0.3);
    b.box(0, 0, -12.5, 6, 0.15, 0.4, C.stoneDark, { top: C.stone }); g.block(0, -12.5, 6, 0.4, 0.15);
    for (const x of [-8.4, -2.8, 2.8, 8.4]) this.post(x, P, -13.6, 4.3, { thick: 0.28, cap: C.teal });
    b.box(0, P + 4.3, -13.6, 18.4, 0.24, 0.24, C.copper);   // an open frame, like the pavilion: nothing between the eye and the tram
    for (const [x0, x1] of [[-8.4, -2.8], [-2.8, 2.8], [2.8, 8.4]]) this.bunting([x0, P + 4.0, -13.6], [x1, P + 4.0, -13.6], 9, [C.tomato, C.sun, C.cream, C.sage, C.teal]);
    this.put("res-kiosk", { x: -6.2, y: P, z: -14.5, h: 2.9, solid: 0.95, proxy: C.cream });
    this.put("res-clock", { x: 6.4, y: P, z: -14.0, h: 3.0, solid: 0.45, proxy: C.teal });
    for (const x of [-4.2, 4.4]) this.put("bench", { x, y: P, z: -13.75, w: 1.8, ry: Math.PI, solid: "box", stand: 0.55 });
    this.track(-90, 110, -19.6);
    // the tram, waiting with its doorway at the middle of the platform
    this.tram = this.tramAt(0, -19.6);
    g.box(-3.7, 3.7, -20.9, -18.05, 3.2);
    g.bounds = [-40, 40, -17.92, 30];

    this.finish();
    this.moveTram(this.tram);
    this.conductor = this.person("conductor", { x: 2.6, y: P, z: -16.6, facing: 0.5, anim: "wave" });
    if (this.conductor) this.conductor.toward = true;
    this.arrive(0, 21.5, Math.PI);
    this.eye = { yaw: 0, pitch: 0.2, dist: 8.2, height: 1.5, follow: 1.6, fov: 50, shiftY: 1.0 };
    this.route = [{ x: 0, z: 13 }, { x: 0, z: 9.6 }, { x: 0.4, z: 4.6, wait: 1.4 }, { x: 4.3, z: 2.2 }, { x: 4.3, z: -2.6 }, { x: 0.6, z: -5.2, wait: 0.8 }, { x: 0, z: -11 }, { x: 0, z: -14.6 }, { x: 0, z: -17.7 }];
    this.state = "free";
  }

  update(dt, t) {
    const you = this.you, tram = this.tram;
    this.conductor.facing = Math.atan2(you.mover.pos.x - this.conductor.pos.x, you.mover.pos.z - this.conductor.pos.z);
    if (this.state === "free") {
      const p = you.mover.pos;
      if (p.z < -17.25 && Math.abs(p.x) < 1.5 && p.y > 0.3) { this.state = "boarding"; this.since = 0; this.from = p.clone(); you.mover.locked = true; this.game.hold(true); }
    } else if (this.state === "boarding") {
      // a hop from the platform onto the tram's deck
      this.since += dt;
      const k = clamp(this.since / 0.7, 0, 1);
      you.mover.pos.set(lerp(this.from.x, tram.x + tram.back, k), lerp(this.from.y, tram.seat, k) + Math.sin(k * Math.PI) * (tram.inside ? 0.5 : 1.1), lerp(this.from.z, tram.z + tram.side, k));   // up onto the roof, where the view is (or in at the doorway, if the tram is the open one)
      you.mover.facing = tram.faces;
      you.card.anim = k < 1 ? "jump" : "sit"; you.card.frameOverride = k < 1 ? (k < 0.5 ? 0 : 1) : null;
      if (this.since > 1.3) { this.state = "leaving"; this.since = 0; }
    } else if (this.state === "leaving") {
      this.since += dt;
      tram.speed = Math.min(9, tram.speed + dt * 2.6);
      tram.x += tram.speed * dt;
      this.moveTram(tram, t);
      you.mover.pos.set(tram.x + tram.back, tram.seat, tram.z + tram.side);
      you.card.anim = "sit";
      if (this.since > 2.6 && !this.left) { this.left = true; this.game.go("ride"); }
    }
  }
}
