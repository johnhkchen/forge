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

  /** A railway along x at z, from x0 to x1, made to be looked at close: a ballast bed with sloped shoulders, sleepers,
   *  rails with a foot, a web and a bright head. o.detail: [xa, xb], the stretch that also gets the chairs that hold the
   *  rails and loose stones (a station); o.gap: sleeper spacing. The rail heads are at y + 0.23, as track()'s are. */
  railway(x0, x1, z, y = 0, o = {}) {
    const b = this.b, len = x1 - x0, mid = (x0 + x1) / 2, half = 1.6, foot = 2.15, top = y + 0.05, [da, db] = o.detail || [0, 0];
    // the colours are the ride's (resort-land.js `L`), so the line looks the same on both sides of the journey
    b.quad([x0, top, z + half], [x1, top, z + half], [x1, top, z - half], [x0, top, z - half], 0xb3a995);
    b.quad([x0, y + 0.006, z + foot], [x1, y + 0.006, z + foot], [x1, top, z + half], [x0, top, z + half], 0x9a907f);
    b.quad([x1, y + 0.006, z - foot], [x0, y + 0.006, z - foot], [x0, top, z - half], [x1, top, z - half], 0x9a907f);
    let k = 0;
    for (let x = x0 + 0.35; x < x1 - 0.1; x += o.gap || 0.7, k++) {
      b.box(x, top - 0.03, z, 0.26, 0.1, 2.5, k % 3 ? 0x6e4a33 : 0x7a5440, { skip: "b", top: k % 3 ? 0x7f5a42 : 0x8a634a });
      if (x > da && x < db) for (const dz of [-0.75, 0.75]) for (const s of [-1, 1]) b.box(x, top + 0.07, z + dz + s * 0.12, 0.18, 0.08, 0.07, 0x4a4450, { skip: "b" });
    }
    for (const dz of [-0.75, 0.75]) {
      b.box(mid, top + 0.07, z + dz, len, 0.03, 0.2, 0x5a5460, { skip: "b" });
      b.box(mid, top + 0.1, z + dz, len, 0.04, 0.055, C.rail, { skip: "bt" });
      b.box(mid, top + 0.14, z + dz, len, 0.04, 0.1, C.rail, { skip: "b", top: 0xa39dab });
    }
    // loose stones on the bed, light and dark, where it is seen close
    let seed = 5;
    const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    for (let x = Math.max(x0, da); x < Math.min(x1, db); x += 0.32) for (let i = 0; i < 3; i++) {
      const sx = x + rnd() * 0.3, sz = z + (rnd() * 2 - 1) * 1.9, s = 0.05 + rnd() * 0.06, onBed = Math.abs(sz - z) < half;
      const sy = onBed ? top + 0.004 : y + 0.006 + (top - y) * (foot - Math.abs(sz - z)) / (foot - half) + 0.004;
      this.lay([[sx - s, sz], [sx + s, sz - s * 0.4], [sx + s * 0.6, sz + s], [sx - s * 0.7, sz + s * 0.8]], sy, rnd() > 0.5 ? 0xcdc3b0 : 0x8f8574);
    }
  }

  /** A flat four-cornered shape lying on the ground at height y: corners as [x, z] in any order round it. */
  lay(pts, y, colour, o = {}) {
    const [a, b, c, d] = pts.map(([x, z]) => [x, y, z]);
    const up = (b[2] - a[2]) * (d[0] - a[0]) - (b[0] - a[0]) * (d[2] - a[2]);
    if (up >= 0) this.b.quad(a, b, c, d, colour, o); else this.b.quad(a, d, c, b, colour, o);
  }

  /** A fretted valance: boards hanging side by side under an eave from a to b (each [x, y, z], their tops), `drop` long, pointed at the foot. */
  valance(a, b, drop, colour, o = {}) {
    const len = Math.hypot(b[0] - a[0], b[2] - a[2]), n = Math.max(1, Math.round(len / (o.board || 0.22))), w = (len / n) * 0.82, tip = o.tip ?? 0.16;
    const ux = (b[0] - a[0]) / len, uz = (b[2] - a[2]) / len;
    for (let i = 0; i < n; i++) {
      const t = (i + 0.5) / n, cx = lerp(a[0], b[0], t), cz = lerp(a[2], b[2], t), cy = lerp(a[1], b[1], t), hw = w / 2;
      const L = [cx - ux * hw, cz - uz * hw], R = [cx + ux * hw, cz + uz * hw], low = cy - drop;
      const col = o.colours ? o.colours[i % o.colours.length] : colour;
      this.b.quad([L[0], low + tip, L[1]], [R[0], low + tip, R[1]], [R[0], cy, R[1]], [L[0], cy, L[1]], col, { both: true });
      this.b.quad([L[0], low + tip, L[1]], [cx, low, cz], [R[0], low + tip, R[1]], [R[0], low + tip, R[1]], col, { both: true });
    }
    this.plank([a[0], a[1] - 0.04, a[2]], [b[0], b[1] - 0.04, b[2]], 0.1, o.rail ?? C.copper);
  }

  /** A flat round face standing upright at (x, y, z), its front towards `facing` (0: south, PI/2: east): a clock, a lamp's glass. */
  disc(x, y, z, r, colour, o = {}) {
    const seg = o.seg || 14, f = o.facing || 0, rx = Math.cos(f), rz = -Math.sin(f), nx = Math.sin(f) * (o.out || 0), nz = Math.cos(f) * (o.out || 0);
    const P = (k) => { const a = (k / seg) * Math.PI * 2; return [x + nx + rx * Math.cos(a) * r, y + Math.sin(a) * r, z + nz + rz * Math.cos(a) * r]; };
    const mid = [x + nx, y, z + nz];
    for (let k = 0; k < seg; k++) this.b.quad(mid, P(k), P(k + 1), P(k + 1), colour, o);
  }

  /** A picture (a canvas drawn here, shapes only) on an upright board w by h, its middle at (x, y, z), its front towards `facing`. */
  picture(canvas, x, y, z, w, h, o = {}) {
    const rect = this.atlas.add(canvas, canvas.width, canvas.height), f = o.facing || 0, rx = Math.cos(f) * w / 2, rz = -Math.sin(f) * w / 2;
    this.b.quad([x - rx, y - h / 2, z - rz], [x + rx, y - h / 2, z + rz], [x + rx, y + h / 2, z + rz], [x - rx, y + h / 2, z - rz], 0xffffff, { rect, glow: o.glow ?? 0.35 });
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

const hex = (n) => "#" + n.toString(16).padStart(6, "0");

/** The way, drawn without a word, for the gate over the station's steps: from here (the pavilion, ringed in yellow), the
 *  tram along the line past what has been made (a tent, a snowman, a pot), through the hill, to the Forge's saw-tooth roof. */
function routeMap() {
  const c = document.createElement("canvas"), x = c.getContext("2d"), Y = 56;
  c.width = 352; c.height = 80;
  x.fillStyle = hex(C.paper); x.fillRect(0, 0, 352, 80);
  x.strokeStyle = hex(C.teal); x.lineWidth = 6; x.strokeRect(3, 3, 346, 74);
  x.strokeStyle = hex(C.copper); x.lineWidth = 1.5; x.strokeRect(9.5, 9.5, 333, 61);
  const line = (x0, x1) => {
    x.strokeStyle = hex(C.copper); x.lineWidth = 6; x.lineCap = "butt"; x.beginPath(); x.moveTo(x0, Y); x.lineTo(x1, Y); x.stroke();
    x.strokeStyle = hex(C.paper); x.lineWidth = 2; x.setLineDash([3, 5]); x.beginPath(); x.moveTo(x0, Y); x.lineTo(x1, Y); x.stroke(); x.setLineDash([]);
  };
  const ink = (w = 2) => { x.strokeStyle = hex(C.ink); x.lineWidth = w; x.lineJoin = "round"; };
  const stop = (px, r = 5) => { x.fillStyle = hex(C.paper); ink(2.5); x.beginPath(); x.arc(px, Y, r, 0, 7); x.fill(); x.stroke(); };
  const poly = (pts, fill) => { x.fillStyle = hex(fill); ink(); x.beginPath(); pts.forEach(([a, b], i) => (i ? x.lineTo(a, b) : x.moveTo(a, b))); x.closePath(); x.fill(); x.stroke(); };
  line(26, 326);
  // here: the pavilion, ringed in yellow
  x.fillStyle = hex(C.sun); x.beginPath(); x.arc(26, Y, 11, 0, 7); x.fill();
  stop(26, 6);
  poly([[13, 36], [26, 22], [39, 36]], C.teal);
  x.fillStyle = hex(C.copper); x.fillRect(16, 36, 3, 9); x.fillRect(33, 36, 3, 9);
  // the tram, on its way
  poly([[50, 53], [50, 41], [82, 41], [88, 47], [88, 53]], C.cream);
  x.fillStyle = hex(C.sage); x.fillRect(51, 48, 36, 3);
  poly([[48, 41], [48, 37], [84, 37], [84, 41]], C.copper);
  x.fillStyle = hex(C.teal); for (const wx of [54, 63, 72]) x.fillRect(wx, 43, 6, 4);
  // what has been made, along the way
  for (const px of [112, 148, 184]) stop(px);
  poly([[101, 46], [112, 26], [123, 46]], C.tomato); x.fillStyle = hex(C.ink); x.fillRect(110, 37, 4, 9);
  ink(); x.fillStyle = "#ffffff"; x.beginPath(); x.arc(148, 40, 6.5, 0, 7); x.fill(); x.stroke(); x.beginPath(); x.arc(148, 29, 4.5, 0, 7); x.fill(); x.stroke();
  x.fillStyle = hex(C.tomato); x.fillRect(143, 33, 10, 2);
  poly([[178, 46], [174, 38], [178, 30], [181, 26], [187, 26], [190, 30], [194, 38], [190, 46]], C.copper); x.fillStyle = hex(C.sun); x.fillRect(176, 36, 16, 3);
  // through the hill
  x.fillStyle = hex(0x86b97a); ink(); x.beginPath(); x.arc(232, Y + 4, 27, Math.PI, 0); x.closePath(); x.fill(); x.stroke();
  x.fillStyle = hex(0x241f33); for (const ax of [209, 255]) { x.beginPath(); x.arc(ax, Y + 4, 7, Math.PI, 0); x.closePath(); x.fill(); }
  line(262, 326);
  // the Forge, at the end of the line: its saw-tooth roof, its lit windows, its board
  x.fillStyle = hex(0x9ccf8a); x.beginPath(); x.ellipse(284, Y + 2, 34, 8, 0, Math.PI, 0); x.fill();
  poly([[258, 50], [258, 36], [310, 36], [310, 50]], C.cream);
  for (let i = 0; i < 4; i++) poly([[258 + i * 13, 36], [258 + i * 13, 26], [271 + i * 13, 36]], C.teal);
  x.fillStyle = hex(0xffd98a); for (let i = 0; i < 4; i++) x.fillRect(262 + i * 12.5, 41, 6, 5);
  poly([[262, 24], [262, 16], [278, 16], [278, 24]], C.tomato);
  x.fillStyle = hex(C.sun); x.beginPath(); x.arc(326, Y, 10, 0, 7); x.fill();
  stop(326, 6);
  return c;
}

/** A travel picture on the back of the ticket booth: the tram on its line under a hill, and the Forge on the hill. */
function travelPoster() {
  const c = document.createElement("canvas"), x = c.getContext("2d");
  c.width = 128; c.height = 176;
  const sky = x.createLinearGradient(0, 0, 0, 120); sky.addColorStop(0, hex(C.sky)); sky.addColorStop(1, hex(C.haze));
  x.fillStyle = sky; x.fillRect(0, 0, 128, 176);
  x.fillStyle = hex(C.sun); x.beginPath(); x.arc(98, 34, 14, 0, 7); x.fill();
  x.fillStyle = hex(0x8cbd80); x.beginPath(); x.ellipse(70, 112, 80, 40, 0, Math.PI, 0); x.fill();
  // the Forge on the hill
  x.fillStyle = hex(C.cream); x.fillRect(44, 62, 46, 18);
  x.fillStyle = hex(C.teal); for (let i = 0; i < 4; i++) { x.beginPath(); x.moveTo(44 + i * 11.5, 62); x.lineTo(44 + i * 11.5, 52); x.lineTo(55.5 + i * 11.5, 62); x.fill(); }
  x.fillStyle = hex(0xffd98a); for (let i = 0; i < 4; i++) x.fillRect(48 + i * 11, 67, 6, 6);
  x.fillStyle = hex(C.grassDark); x.beginPath(); x.ellipse(30, 150, 100, 44, 0, Math.PI, 0); x.fill(); x.fillRect(0, 150, 128, 26);
  // the line and the tram on it
  x.fillStyle = hex(C.copper); x.fillRect(0, 140, 128, 4);
  x.fillStyle = hex(C.cream); x.fillRect(14, 118, 62, 22); x.fillStyle = hex(C.copper); x.fillRect(12, 113, 66, 6);
  x.fillStyle = hex(C.sage); x.fillRect(14, 132, 62, 4);
  x.fillStyle = hex(C.teal); for (let i = 0; i < 4; i++) x.fillRect(18 + i * 14, 122, 9, 7);
  x.strokeStyle = hex(C.cream); x.lineWidth = 6; x.strokeRect(3, 3, 122, 170);
  x.strokeStyle = hex(C.teal); x.lineWidth = 2; x.strokeRect(7, 7, 114, 162);
  return c;
}

const TREES = [["oak", 5.6], ["tree-broadleaf", 5.2], ["tree-birch", 5.4], ["tree-apple", 3.6]];

export class Pavilion extends Place {
  constructor(game) { super(game, { atlas: [1024, 1024] }); this.name = "pavilion"; }

  async build() {
    await this.load({
      meshes: ["res-sapling", "res-tram", "res-clock", "res-handcart", "res-mail-sack", "res-crates", "camp-trunk", "luggage-rack", "plant", "tree-fir", "oak", "tree-broadleaf", "tree-birch", "tree-apple", "shrub-round", "shrub-flowering", "flower-bed", "planter-tall",
        "lantern", "rose-arch", "way-post", "bench", "pot-vase-painted", "carp-figurehead", "fig-haniwa-ninja", "bird-bath"],
      cards: ["visitor", "conductor"],
    });
    const b = this.b, g = this.ground;
    this.sky();
    // the land: grass, the way in, far hills
    b.quad([-160, 0, 160], [160, 0, 160], [160, 0, -160], [-160, 0, -160], C.grass);
    for (const [x, z, rx, rz, h, c] of [[-120, -150, 90, 60, 34, 0x86b97a], [40, -190, 120, 70, 46, 0x7fb07c], [170, -90, 80, 80, 30, 0x8cbd80], [-190, 10, 70, 110, 38, 0x82b47c], [150, 120, 100, 70, 28, 0x8fbf82], [-60, 190, 130, 60, 32, 0x88b97e]]) this.hill(x, z, rx, rz, h, c);
    b.quad([-2.4, 0.012, 26], [2.4, 0.012, 26], [2.4, 0.012, 8.9], [-2.4, 0.012, 8.9], C.path);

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
    // the north side opens in the middle, a doorway onto the station's forecourt, so the way to the tram is clear
    const NORTH = [-10.5, -5.25, -2.6, 2.6, 5.25, 10.5];
    for (const x of cols) this.post(x, F, 7, LOW);
    for (const x of NORTH) this.post(x, F, -7, LOW);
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
    for (let i = 0; i < cols.length - 1; i++) this.bunting([cols[i], F + LOW - 0.5, 7], [cols[i + 1], F + LOW - 0.5, 7], 9, FLAGS);
    for (let i = 0; i < NORTH.length - 1; i++) if (NORTH[i] !== -2.6) this.bunting([NORTH[i], F + LOW - 0.5, -7], [NORTH[i + 1], F + LOW - 0.5, -7], 9, FLAGS);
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
    const P = this.station();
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
    this.route = [{ x: 0, z: 13 }, { x: 0, z: 9.6 }, { x: 0.4, z: 4.6, wait: 1.4 }, { x: 4.3, z: 2.2 }, { x: 4.3, z: -2.6 }, { x: 0.6, z: -5.2, wait: 0.8 }, { x: 0, z: -10.6 }, { x: 0, z: -15.4, wait: 1.2 }, { x: 0, z: -17.7 }];
    this.state = "free";
  }

  /** The station, behind the pavilion: a forecourt and a gate with the way drawn on it, steps up, a platform under two
   *  canopies with the middle left open to the sky over the tram's doorway, a ticket booth and a waiting bench, parcels;
   *  and the line, which starts here (buffers at the west end) and runs east past a signal set to go, towards the Forge
   *  on its hill. Returns the platform's height. */
  station() {
    const b = this.b, g = this.ground, P = 0.45, TZ = -19.6, PX = 13, ZB = -13.1, ZF = -17.9;
    const tone = (i, j, list) => { const s = Math.sin(i * 127.1 + j * 311.7) * 43758.5453; return list[Math.floor((s - Math.floor(s)) * list.length)]; };
    const FLAGS = [0xf3ead8, 0xebe1cb, 0xf6eee0, 0xe6dcc5];
    // paving: flags in courses, each course started half a flag on, the joints showing between them
    const courses = (x0, x1, z0, z1, y, deep, long) => {
      for (let r = 0, z = z1; z > z0 + 0.01; r++, z -= deep) {
        const za = Math.max(z0, z - deep);
        for (let x = x0 - (r % 2 ? long / 2 : 0), i = 0; x < x1; x += long, i++) {
          const xa = Math.max(x0, x), xb = Math.min(x1, x + long);
          if (xb - xa > 0.1) this.floor(xa + 0.03, xb - 0.03, za + 0.03, z - 0.03, y, tone(i, r, FLAGS));
        }
      }
    };
    // the carpet down the middle, from the pavilion's doorway to the tram's: copper diamonds on cream, every third one sun yellow
    const runner = (z0, z1, y) => {
      this.floor(-1.05, 1.05, z0, z1, y, 0xf6eedd);
      this.floor(-1.05, -0.9, z0, z1, y + 0.002, C.copperDark); this.floor(0.9, 1.05, z0, z1, y + 0.002, C.copperDark);
      const n = Math.max(1, Math.round((z1 - z0) / 0.9)), step = (z1 - z0) / n;
      for (let i = 0; i < n; i++) {
        const zc = z1 - (i + 0.5) * step, hl = step / 2 - 0.05;
        this.lay([[-0.74, zc], [0, zc + hl], [0.74, zc], [0, zc - hl]], y + 0.004, i % 3 === 2 ? C.sun : C.copper);
        if (i) for (const s of [-1, 1]) { const zz = zc + step / 2; this.lay([[s * 0.66 - 0.09, zz], [s * 0.66, zz + 0.09], [s * 0.66 + 0.09, zz], [s * 0.66, zz - 0.09]], y + 0.004, C.teal); }
      }
    };

    // ---- the forecourt, from the pavilion's north doorway to the steps ----
    const FX = 4.4, FZ0 = -12.3, FZ1 = -9.2;
    this.floor(-FX, FX, FZ0, FZ1, 0.012, 0xcdc2ab);
    courses(-FX, FX, FZ0, FZ1, 0.016, 0.62, 1.1);
    this.floor(-FX, -FX + 0.3, FZ0, FZ1, 0.02, C.sage); this.floor(FX - 0.3, FX, FZ0, FZ1, 0.02, C.sage);
    runner(FZ0, FZ1, 0.022);
    for (const s of [-1, 1]) {
      // a long planter each side, crisp-edged, full of flowers
      b.box(s * 8.1, 0, -11.35, 6.4, 0.6, 1.5, C.cream, { top: 0x6b4a36, side: 0xe6dcc8 });
      b.box(s * 8.1, 0.44, -11.35, 6.52, 0.1, 1.62, C.copper);
      b.box(s * 8.1, 0, -11.35, 6.5, 0.12, 1.6, C.stoneDark);
      g.block(s * 8.1, -11.35, 6.5, 1.6, 0.6);
      for (const dx of [-2.1, 2.1]) this.put("flower-bed", { x: s * 8.1 + dx, y: 0.6, z: -11.35, w: 2.0, solid: false });
      this.put("shrub-round", { x: s * 8.1, y: 0.6, z: -11.35, h: 1.2, solid: false });
    }

    // ---- the gate: two piers and a lintel with the way drawn on it, the clock over it ----
    const GZ = -9.95, GX = 2.6, LY = 5.1;
    for (const s of [-1, 1]) {
      const x = s * GX;
      b.box(x, 0, GZ, 1.05, 0.6, 1.05, C.stone, { top: C.stoneDark });
      b.box(x, 0.6, GZ, 0.74, LY - 0.6, 0.74, C.cream, { side: 0xe6dcc8 });
      for (const y of [0.6, 1.8, LY - 0.75]) b.box(x, y, GZ, 0.84, 0.14, 0.84, C.copper, { top: C.copperDark });
      g.block(x, GZ, 1.05, 1.05, LY + 2);
    }
    for (const s of [-1, 1]) {   // low walls out to the forecourt's edges: the gate is the way in
      const x0 = s * (GX + 0.37), x1 = s * FX, xm = (x0 + x1) / 2, w = Math.abs(x1 - x0);
      b.box(xm, 0, GZ, w, 0.85, 0.42, C.cream, { side: 0xe6dcc8, top: C.copper });
      b.box(xm, 0, GZ, w + 0.02, 0.16, 0.48, C.stoneDark);
      g.block(xm, GZ, w, 0.42, 0.85);
    }
    b.box(0, LY - 0.14, GZ, 2 * GX + 0.6, 0.14, 0.8, C.copperDark);
    b.box(0, LY, GZ, 2 * GX + 0.9, 1.3, 0.7, C.cream, { side: 0xe6dcc8, top: C.copper });
    this.picture(routeMap(), 0, LY + 0.65, GZ + 0.36, 2 * GX - 0.3, (2 * GX - 0.3) / 4.4, { glow: 0.3 });
    b.box(0, LY + 1.3, GZ, 2 * GX + 1.3, 0.2, 0.9, C.copper, { top: C.copperDark });
    const PY = LY + 1.5;
    b.roof(0, PY, GZ, 3.4, 0.7, 1.35, C.teal, { alongZ: true, gable: C.cream });
    this.disc(0, PY + 0.5, GZ + 0.37, 0.42, C.teal);
    this.disc(0, PY + 0.5, GZ + 0.39, 0.34, C.paper, { glow: 0.5 });
    const hand = (ang, len, wide) => {
      const cy = PY + 0.5, z = GZ + 0.41, dx = Math.sin(ang), dy = Math.cos(ang), px = dy * wide, py = -dx * wide;
      b.quad([-px, cy - py, z], [px, cy + py, z], [dx * len + px, cy + dy * len + py, z], [dx * len - px, cy + dy * len - py, z], C.ink, { both: true });
    };
    hand(-1.0, 0.25, 0.025); hand(1.05, 0.17, 0.032);
    for (let k = 0; k < 12; k += 3) { const a = (k / 12) * Math.PI * 2; b.box(Math.sin(a) * 0.27, PY + 0.5 + Math.cos(a) * 0.27 - 0.025, GZ + 0.4, 0.05, 0.05, 0.01, C.ink); }
    for (const s of [-1, 1]) {
      const x = s * (GX + 0.25);
      b.box(x, LY + 1.5, GZ, 0.32, 0.44, 0.32, C.glow, { glow: 1 });
      b.box(x, LY + 1.94, GZ, 0.46, 0.1, 0.46, C.teal);
      b.box(x, LY + 2.04, GZ, 0.1, 0.2, 0.1, C.copper);
    }
    b.box(0, PY + 1.3, GZ, 0.06, 1.0, 0.06, C.ink);
    b.quad([0.03, PY + 2.28, GZ], [0.8, PY + 2.06, GZ], [0.8, PY + 2.06, GZ], [0.03, PY + 1.84, GZ], C.tomato, { both: true });

    // ---- the steps up ----
    for (const [z, h] of [[-12.5, 0.15], [-12.9, 0.3]]) {
      b.box(0, 0, z, 6.4, h, 0.4, C.stoneDark, { top: C.cream });
      b.box(0, h - 0.035, z + 0.17, 6.4, 0.04, 0.07, C.copper, { skip: "b" });
      g.block(0, z, 6.4, 0.4, h);
    }
    for (const s of [-1, 1]) { b.box(s * 3.35, 0, -12.7, 0.3, P + 0.3, 0.8, C.stone, { top: C.copper }); g.block(s * 3.35, -12.7, 0.3, 0.8, P + 0.3); }

    // ---- the platform: a coping at the edge, the line to mind, a band to feel, flags, the carpet to the doorway ----
    const ZM = (ZB + ZF) / 2;
    b.box(0, 0, ZM, 2 * PX, P, ZB - ZF, C.stone, { side: C.stoneDark, skip: "btn" });
    b.box(0, 0, ZM + 0.1, 2 * PX, P - 0.1, ZB - ZF - 0.2, 0x8a8276, { skip: "btswe" });
    b.box(0, 0, ZB + 0.05, 2 * PX + 0.04, 0.16, 0.12, C.stoneDark, { skip: "b" });
    g.block(0, ZM, 2 * PX, ZB - ZF, P);
    this.floor(-PX, PX, -17.45, ZB, P, 0xc9bea8);
    for (let k = 0; k < 20; k++) b.box(-PX + 0.65 + k * 1.3, P - 0.1, -17.725, 1.3, 0.12, 0.55, k % 2 ? 0xe9e2d4 : 0xdcd3c3, { skip: "b" });
    this.floor(-PX, PX, -17.45, -17.2, P + 0.006, C.sun);
    this.floor(-PX, PX, -17.2, -16.8, P + 0.004, 0xd8cdb8);
    for (let x = -PX + 0.11, i = 0; x < PX; x += 0.22, i++) for (const z of [-17.09, -16.92]) { const xx = x + (z > -17 ? 0.11 : 0); if (xx < PX - 0.05) this.lay([[xx - 0.04, z - 0.04], [xx + 0.04, z - 0.04], [xx + 0.04, z + 0.04], [xx - 0.04, z + 0.04]], P + 0.008, 0xbcb09a); }
    courses(-PX, PX, -16.8, -13.5, P + 0.004, 0.825, 1.3);
    this.floor(-PX, PX, -13.47, ZB, P + 0.004, 0xd6ccb8);
    runner(-15.7, ZB, P + 0.008);
    this.floor(-1.05, 1.05, -16.8, -15.7, P + 0.008, 0xf6eedd);
    for (const zt of [-16.72, -16.3]) for (const s of [-1, 1]) this.lay([[0, zt], [s * 0.62, zt + 0.4], [s * 0.62, zt + 0.6], [0, zt + 0.2]], P + 0.012, C.sun);
    // a rail along the back, either side of the steps
    const rail = (x0, x1) => {
      const z = ZB - 0.1, n = Math.max(1, Math.round((x1 - x0) / 1.25));
      for (let i = 0; i <= n; i++) b.box(lerp(x0, x1, i / n), P, z, 0.07, 0.95, 0.07, C.copperDark);
      b.box((x0 + x1) / 2, P + 0.92, z, x1 - x0 + 0.07, 0.07, 0.1, C.copper);
      b.box((x0 + x1) / 2, P + 0.46, z, x1 - x0, 0.04, 0.04, C.copperDark);
      g.block((x0 + x1) / 2, z, x1 - x0, 0.14, P + 1.0);
    };
    rail(3.5, PX - 0.05); rail(-10.85, -3.5);

    // ---- two canopies, one each side; the middle is open to the sky over the tram's doorway. They are kept low at the
    //      track side, so the eye that follows the visitor riding out on the tram's roof sees over them ----
    const CB = -13.3, CF = -17.05, yB = 4.8, yF = 4.45, cy = (z) => lerp(yB, yF, (z - CB) / (CF - CB)), CZ = -14.2;
    for (const s of [-1, 1]) {
      const xi = s * 2.5, xo = s * 10.6, xm = (xi + xo) / 2, wl = Math.abs(xo - xi), lo = Math.min(xi, xo), hi = Math.max(xi, xo);
      for (const ax of [3.1, 6.65, 10.15]) {
        const x = s * ax, top = cy(CZ) - 0.24;
        b.box(x, P, CZ, 0.44, 0.42, 0.44, C.stone, { top: C.stoneDark });
        b.box(x, P + 0.42, CZ, 0.22, top - P - 0.42, 0.22, C.teal, { side: 0x1a5d5a });
        b.box(x, P + 0.42, CZ, 0.3, 0.12, 0.3, C.copper);
        b.box(x, top - 0.22, CZ, 0.36, 0.22, 0.36, C.copper);
        this.plank([x, P + 2.7, CZ], [x, cy(-16.75) - 0.05, -16.75], 0.12, C.teal);
        this.plank([x, P + 3.25, CZ], [x, cy(-13.45) - 0.05, -13.45], 0.12, C.teal);
        for (const f of [Math.PI / 2, -Math.PI / 2]) this.disc(x, P + 3.5, CZ - 0.95, 0.2, C.teal, { facing: f, out: 0.02 });
        g.post(x, CZ, 0.24, top);
      }
      b.box(xm, cy(CZ) - 0.26, CZ, wl, 0.24, 0.2, C.copper);
      b.quad([lo, cy(CB), CB], [hi, cy(CB), CB], [hi, cy(CF), CF], [lo, cy(CF), CF], 0xf0e6d1, { both: true });
      for (let x = lo + 0.45; x < hi; x += 0.9) this.plank([x, yB - 0.07, CB], [x, yF - 0.07, CF], 0.13, C.copperDark);
      b.quad([lo - 0.1, yB + 0.14, CB + 0.1], [hi + 0.1, yB + 0.14, CB + 0.1], [hi + 0.1, yF + 0.16, CF - 0.12], [lo - 0.1, yF + 0.16, CF - 0.12], C.teal, { both: true });
      for (let x = lo + 0.35; x < hi; x += 0.7) b.quad([x - 0.04, yB + 0.15, CB + 0.1], [x + 0.04, yB + 0.15, CB + 0.1], [x + 0.04, yF + 0.17, CF - 0.12], [x - 0.04, yF + 0.17, CF - 0.12], C.tealLight, { both: true });
      b.box(xm, yF - 0.08, CF - 0.12, wl + 0.24, 0.26, 0.1, C.copper);
      b.box(xm, yB - 0.08, CB + 0.1, wl + 0.24, 0.24, 0.1, C.copper);
      for (const x of [lo - 0.1, hi + 0.1]) this.plank([x, yB + 0.05, CB + 0.1], [x, yF + 0.05, CF - 0.12], 0.24, C.copper);
      this.valance([lo - 0.1, yF - 0.08, CF - 0.18], [hi + 0.1, yF - 0.08, CF - 0.18], 0.62, C.cream);
      for (const x of [lo - 0.16, hi + 0.16]) this.valance([x, yB - 0.08, CB + 0.1], [x, yF - 0.08, CF - 0.18], 0.5, C.cream);
      // lamps hanging in the front bays
      for (const ax of [4.9, 8.4]) {
        const x = s * ax, z = -16.15;
        b.box(x, 3.75, z, 0.04, cy(z) - 3.75, 0.04, C.ink);
        b.box(x, 3.3, z, 0.28, 0.42, 0.28, C.glow, { glow: 1 });
        b.box(x, 3.7, z, 0.4, 0.08, 0.4, C.teal); b.box(x, 3.24, z, 0.2, 0.07, 0.2, C.teal);
      }
    }

    // ---- the ticket booth at the west end: a lit window to the platform, an awning, a queue rail, the journey on its back ----
    const BX = -11.95, BZ = -14.45, BW = 2.0, BD = 2.5, BH = 2.55, WX = BX + BW / 2 + 0.012;
    b.box(BX, P, BZ, BW + 0.14, 0.36, BD + 0.14, C.stoneDark, { top: C.stone });
    b.box(BX, P + 0.36, BZ, BW, BH - 0.36, BD, C.cream, { side: 0xefe4cf });
    for (const [dx, dz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) b.box(BX + dx * BW / 2, P + 0.36, BZ + dz * BD / 2, 0.16, BH - 0.36, 0.16, C.copper);
    b.box(BX, P + BH, BZ, BW + 0.3, 0.2, BD + 0.3, C.copper, { top: C.copperDark });
    b.roof(BX, P + BH + 0.2, BZ, BW + 0.5, BD + 0.5, 1.15, C.teal, { gable: C.cream });
    b.quad([WX, P + 1.05, BZ + 0.7], [WX, P + 1.05, BZ - 0.7], [WX, P + 2.1, BZ - 0.7], [WX, P + 2.1, BZ + 0.7], 0xffe2a6, { glow: 0.9 });
    b.box(WX + 0.03, P + 2.1, BZ, 0.1, 0.1, 1.6, C.copper);
    for (const dz of [-0.75, 0.75]) b.box(WX + 0.03, P + 1.05, BZ + dz, 0.1, 1.05, 0.1, C.copper);
    for (const dz of [-0.24, 0.24]) b.box(WX + 0.01, P + 1.05, BZ + dz, 0.03, 1.05, 0.03, C.copperDark);
    b.box(WX + 0.17, P + 0.95, BZ, 0.36, 0.1, 1.7, C.copper, { top: C.copperDark });
    b.box(WX + 0.2, P + 1.05, BZ + 0.3, 0.16, 0.012, 0.22, C.paper);   // a ticket waiting on the counter
    for (let i = 0; i < 6; i++) {
      const z0 = BZ - 0.85 + i * (1.7 / 6), z1 = z0 + 1.7 / 6;
      b.quad([WX, P + 2.4, z1], [WX, P + 2.4, z0], [WX + 0.7, P + 2.04, z0], [WX + 0.7, P + 2.04, z1], i % 2 ? C.cream : C.tomato, { both: true });
    }
    this.valance([WX + 0.7, P + 2.06, BZ - 0.85], [WX + 0.7, P + 2.06, BZ + 0.85], 0.16, C.tomato, { board: 0.28, tip: 0.08, rail: C.tomato });
    b.box(BX, P + 0.55, BZ + BD / 2 + 0.01, 1.36, 1.8, 0.04, C.copper);
    this.picture(travelPoster(), BX, P + 1.45, BZ + BD / 2 + 0.035, 1.2, 1.65, { glow: 0.3 });
    g.block(BX, BZ, BW + 0.2, BD + 0.2, P + 3.5);
    const queue = [[-10.35, -15.5], [-9.15, -15.5], [-7.95, -15.5]];
    for (const [x, z] of queue) { b.box(x, P, z, 0.2, 0.05, 0.2, C.copperDark); b.box(x, P, z, 0.07, 0.95, 0.07, C.copper); b.box(x, P + 0.95, z, 0.12, 0.1, 0.12, C.sun); g.post(x, z, 0.08, P + 1); }
    for (let i = 0; i < queue.length - 1; i++) {
      const [x0, z0] = queue[i], [x1] = queue[i + 1], at = (t) => [lerp(x0, x1, t), P + 0.82 - 0.16 * 4 * t * (1 - t), z0];
      for (let k = 0; k < 4; k++) this.plank(at(k / 4), at((k + 1) / 4), 0.05, C.tomato);
    }

    // ---- waiting under the west canopy; parcels under the east one ----
    for (const x of [-4.88, -8.4, 8.4]) this.put("bench", { x, y: P, z: -13.75, w: 1.8, ry: Math.PI, solid: "box", stand: 0.55 });
    const trunk = this.put("camp-trunk", { x: -4.6, y: P, z: -14.85, w: 0.85, ry: 0.35, solid: "box", proxy: C.copper });
    this.put("camp-trunk", { x: -4.62, y: P + trunk.h, z: -14.86, w: 0.62, ry: -0.2, solid: false, proxy: C.copper });
    this.put("luggage-rack", { x: -6.65, y: P, z: -15.2, h: 0.75, ry: Math.PI / 2, solid: "box" });
    const cart = this.put("res-handcart", { x: 5.0, y: P, z: -14.95, w: 1.7, ry: Math.PI / 2, solid: "box", proxy: C.copper });
    this.put("res-mail-sack", { x: 4.75, y: P + cart.h * 0.42, z: -15.0, h: 0.75, solid: false });
    this.put("res-crates", { x: 5.45, y: P + cart.h * 0.42, z: -14.9, h: 0.62, ry: 0.2, solid: false });
    this.put("res-crates", { x: 11.9, y: P, z: -16.0, h: 1.0, ry: -0.4, solid: "box" });
    this.put("res-mail-sack", { x: 12.2, y: P, z: -15.0, h: 0.8, ry: 1, solid: 0.35 });
    this.put("res-clock", { x: 11.9, y: P, z: -13.85, h: 3.0, solid: 0.45, proxy: C.teal });
    for (const x of [-6.65, 6.65]) this.put("plant", { x, y: P, z: -13.5, h: 0.95, solid: 0.3 });
    this.put("planter-tall", { x: -2.85, y: P, z: -13.6, w: 0.95, ry: Math.PI / 2, solid: "box" });
    this.put("planter-tall", { x: 2.85, y: P, z: -13.6, w: 0.95, ry: Math.PI / 2, solid: "box" });

    // ---- the line: it starts here, at buffers, and goes east ----
    this.railway(-14.45, 110, TZ, 0, { detail: [-15, 26] });
    const SB = -14.95;
    b.box(SB, 0, TZ, 1.0, 0.8, 3.0, C.stone, { top: C.stoneDark });
    b.box(SB + 0.63, 0.4, TZ, 0.26, 0.44, 3.1, C.tomato);
    for (let i = 1; i < 8; i += 2) {
      const x = SB + 0.765, zA = TZ + 1.55 - i * (3.1 / 8), w = 3.1 / 8;
      b.quad([x, 0.4, zA], [x, 0.4, zA - w], [x, 0.84, zA - w - 0.2], [x, 0.84, zA - 0.2], C.cream);
    }
    for (const dz of [-0.75, 0.75]) { b.box(SB + 0.9, 0.48, TZ + dz, 0.3, 0.2, 0.2, C.rail); this.disc(SB + 1.06, 0.58, TZ + dz, 0.17, C.ink, { facing: Math.PI / 2 }); }
    b.box(SB, 0.8, TZ, 0.26, 0.3, 0.26, C.tomato, { glow: 1 }); b.box(SB, 1.1, TZ, 0.36, 0.08, 0.36, C.ink);
    // across the line: a low wall, a clipped hedge, the wires going east
    b.box(3, 0, -23.0, 54, 0.7, 0.4, C.stone, { top: C.cream });
    for (let x = -23; x <= 29; x += 4) b.box(x, 0, -23.0, 0.55, 0.92, 0.55, C.stone, { top: C.copper });
    b.box(3, 0, -23.9, 54, 1.6, 1.1, 0x5f8c58, { top: 0x74a268 });
    const PZ = -25.3, poles = [];
    for (let x = -19; x < 112; x += 11.5) poles.push(x);
    for (const x of poles) {
      // as the ride's poles (resort-land.js `pole`): a square post, a cross-arm, three white pots
      b.box(x, 0, PZ, 0.22, 6.8, 0.22, 0x6b4c36, { top: 0x8a6a50 });
      b.box(x, 6.25, PZ, 0.14, 0.14, 1.7, 0x5c4130);
      for (const dz of [-0.7, 0, 0.7]) b.box(x, 6.39 + (dz ? 0 : 0.22), PZ + dz, 0.11, 0.16, 0.11, C.cream, { top: 0xffffff });
    }
    for (let i = 0; i < poles.length - 1; i++) for (const dz of [-0.7, 0.7]) {
      const at = (t) => [lerp(poles[i], poles[i + 1], t), 6.52 - 0.45 * 4 * t * (1 - t), PZ + dz];
      for (let k = 0; k < 5; k++) this.plank(at(k / 5), at((k + 1) / 5), 0.04, C.ink);
    }
    // the signal, east of the platform, its arm raised: the way is clear
    const SX = 16.5, SZ = -22.3, SH = 6.4;
    b.box(SX, 0, SZ, 0.7, 0.35, 0.7, C.stone);
    b.box(SX, 0.35, SZ, 0.2, SH - 0.35, 0.2, C.cream, { side: 0xe6dcc8 });
    b.box(SX, 0.35, SZ, 0.24, 1.2, 0.24, C.ink);
    b.box(SX, SH, SZ, 0.3, 0.12, 0.3, C.copper); b.cyl(SX, SH + 0.12, SZ, 0.1, 0.32, C.copper, { r2: 0.02, seg: 6 });
    for (const dx of [-0.17, 0.17]) b.box(SX + dx, 0.35, SZ + 0.3, 0.04, SH - 1.4, 0.04, C.ink);
    for (let y = 0.7; y < SH - 1.1; y += 0.35) b.box(SX, y, SZ + 0.3, 0.34, 0.03, 0.03, C.ink);
    const pv = [SX - 0.14, SH - 0.85, SZ + 0.15], ang = 0.72;
    const arm = (t0, t1, colour, wide = 0.24) => {
      const dx = -Math.cos(ang), dy = Math.sin(ang), px = -dy * wide / 2, py = dx * wide / 2, A = [pv[0] + dx * t0, pv[1] + dy * t0], B = [pv[0] + dx * t1, pv[1] + dy * t1];
      b.quad([A[0] - px, A[1] - py, pv[2]], [B[0] - px, B[1] - py, pv[2]], [B[0] + px, B[1] + py, pv[2]], [A[0] + px, A[1] + py, pv[2]], colour, { both: true });
    };
    arm(-0.05, 1.55, C.tomato); arm(1.08, 1.24, C.cream, 0.25);
    this.disc(pv[0], pv[1], pv[2] + 0.01, 0.07, C.ink);
    b.box(SX + 0.3, SH - 1.4, SZ, 0.26, 0.36, 0.26, C.ink);
    this.disc(SX + 0.3, SH - 1.22, SZ + 0.14, 0.1, 0x7be38c, { glow: 1 });
    b.box(SX + 0.3, SH - 1.04, SZ, 0.34, 0.06, 0.34, C.ink);

    // ---- far off, up the line: the Forge on its hill, its saw-tooth roof and its lit glass ----
    this.hill(11, -100, 30, 15, 7.5, 0x8cbd80);
    const fx = 11, fy = 7.0, fz = -98, FW = 17, FH = 7.5, FD = 9, ry0 = fy + FH + 0.45, fzS = fz + FD / 2;
    b.box(fx, fy - 1.6, fz, FW, FH + 1.6, FD, C.cream, { side: 0xe9dcc4 });
    b.box(fx, fy + 3.2, fz, FW + 0.3, 0.45, FD + 0.3, C.teal);
    b.box(fx, fy + FH, fz, FW + 0.4, 0.45, FD + 0.4, C.teal, { top: C.tealLight });
    for (const yy of [fy + 0.7, fy + 4.1]) for (let i = 0; i < 5; i++) { const x = fx - FW / 2 + 1.6 + i * 3.2; b.quad([x - 0.9, yy, fzS + 0.02], [x + 0.9, yy, fzS + 0.02], [x + 0.9, yy + 2.1, fzS + 0.02], [x - 0.9, yy + 2.1, fzS + 0.02], 0xffe2a6, { glow: 0.85 }); }
    for (let i = 0; i < 4; i++) {
      const x0 = fx - FW / 2 + i * (FW / 4), x1 = x0 + FW / 4, z0 = fz - FD / 2, z1 = fzS, T = 2.8;
      b.quad([x0, ry0 + T, z1], [x0, ry0 + T, z0], [x1, ry0, z0], [x1, ry0, z1], C.teal, { both: true });
      b.quad([x0, ry0, z1], [x0, ry0, z0], [x0, ry0 + T, z0], [x0, ry0 + T, z1], 0xffedb8, { glow: 0.8, both: true });
      b.quad([x0, ry0, z1 + 0.01], [x1, ry0, z1 + 0.01], [x0, ry0 + T, z1 + 0.01], [x0, ry0 + T, z1 + 0.01], C.cream, { both: true });
      b.quad([x0, ry0 + T - 0.5, z1 + 0.03], [x0, ry0 + T, z1 + 0.03], [x1, ry0 + 0.02, z1 + 0.03], [x1 - 0.45 * (FW / 4) / T, ry0, z1 + 0.03], C.teal, { both: true });
      b.quad([x0, ry0, z1 + 0.02], [x0 + 0.5, ry0, z1 + 0.02], [x0 + 0.5, ry0 + T * (1 - 0.5 / (FW / 4)) - 0.5, z1 + 0.02], [x0, ry0 + T - 0.5, z1 + 0.02], 0xffedb8, { glow: 0.9, both: true });
    }
    b.box(fx - FW / 2 + 2.6, ry0 + 3.0, fzS - 1.2, 4.4, 1.6, 0.3, C.cream);
    b.box(fx - FW / 2 + 2.6, ry0 + 3.2, fzS - 1.03, 3.9, 1.2, 0.02, C.tomato, { glow: 0.3 });
    for (const dx of [-1.4, 1.4]) b.box(fx - FW / 2 + 2.6 + dx, ry0, fzS - 1.2, 0.2, 3.0, 0.2, C.copperDark);
    // trees beyond the hedge, kept out of the line of sight to the Forge
    for (const [x, z, n, h] of [[-12, -30, "tree-fir", 6.5], [-3.5, -36, "tree-birch", 6], [-20, -28.5, "oak", 5.6], [25, -30, "tree-fir", 7], [33, -38, "tree-broadleaf", 6.2], [12.5, -29.5, "tree-birch", 5.6], [-28, -34, "tree-fir", 7.5], [40, -29, "tree-fir", 6.4]]) this.put(n, { x, z, h, ry: x * 0.7, solid: false });
    return P;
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
