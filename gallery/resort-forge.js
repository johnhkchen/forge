// Inside the Forge building: a corridor along glass-fronted rooms, one room for each thing Forge does.
//
// Forge starts from a few words and ends with a small painted thing that draws cleanly on a phone, or a character
// that walks. Each tool in that chain is shown as the person whose craft it does, doing it:
//
//   the picture model   an illustrator at an easel, painting from a note pinned beside her
//   TRELLIS             a sculptor, roughing out a lumpy form from the picture pinned on his wall
//   the clean-up        a finisher: the form is trimmed, then painted from the foot up
//   the rigging         a puppet maker, fitting joints one at a time
//   the motion model    a performer on a little stage, and the puppet copying her steps
//   the in-betweens     an in-betweener at a light table, drawing the frames between the key drawings
//   the sprites         a pixel artist, colouring the frames on a sheet: the card comes off it and walks out
//   the store           an archivist filing at her cabinet, and a sack that goes away through the hatch
//   the agents          a producer, going from room to room
//   the rented GPUs     the studio's power, coming in from outside along the wall
//
// Two lines run all the time, side by side: things to the west (picture, sculpt, finish and paint, out to the yard),
// characters to the east (the same start, then joints, motion, drawings, cards, and they walk out). The hall between
// them holds what both use. What moves between rooms is what there is to watch: a picture on a line, a form on a
// cart, a puppet on a hook, a sheaf of drawings.
//
// Everything on the two lines is a real past output of the pipeline: its picture (cottage/pictures/small/), its raw
// TRELLIS mesh as a light stand-in (resort/rough/, scripts/resort/standin.py: never the ten-megabyte original), its
// cleaned painted mesh, its skeleton and walk, its baked cards. Where each thing is, is worked out from the clock
// alone, so the rooms are busy from the moment the visitor walks in.
import * as THREE from "three";
import { clamp, lerp, ease, rgb, fit } from "./resort-engine.js";
import { Place, C } from "./resort-places.js";

const M4 = () => new THREE.Matrix4();
const SET = { m: new THREE.Matrix4(), p: new THREE.Vector3(), q: new THREE.Quaternion(), s: new THREE.Vector3(), up: new THREE.Vector3(0, 1, 0) };   // kept, so a step makes no rubbish
const seg = (age, a, b) => clamp((age - a) / (b - a), 0, 1);
const RW = 4.4, DEEP = 4.6, HALL = 3.5, TALL = 4.2, RAIL = -0.9;
const PROPS = ["pot-vase-painted", "carp-figurehead", "snowman", "sleigh", "studio-kiln", "pot-teapot", "reindeer-standing", "res-postbox"];
const CAST = ["conductor", "troll", "postie", "santa", "lineworker", "lizardkin"];
const EVERY = { props: 14, cast: 17 };           // seconds between one piece and the next on a line
const LIFE = { props: 38.5, cast: 99 };          // how long a piece is on its line
const JOINTS = ["head", "neck", "upper_arm_l", "upper_arm_r", "forearm_l", "forearm_r", "hand_l", "hand_r", "hips", "thigh_l", "thigh_r", "shin_l", "shin_r", "foot_l", "foot_r"];
const PUPPET = 1.25;                             // how tall a character is while it is being made: a puppet, not a person

/** A point `k` of the way along a bent path, eased at both ends. */
function along(k, pts, steady = false) {
  const lens = [];
  let total = 0;
  for (let i = 1; i < pts.length; i++) { lens.push(Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1], pts[i][2] - pts[i - 1][2])); total += lens[i - 1]; }
  let d = (steady ? k : ease(k)) * total;   // steady: at one pace (a walker); otherwise away gently and in gently (a thing on a line)
  for (let i = 0; i < lens.length; i++) {
    if (d <= lens[i] || i === lens.length - 1) { const t = lens[i] ? clamp(d / lens[i], 0, 1) : 0; return [0, 1, 2].map((j) => lerp(pts[i][j], pts[i + 1][j], t)); }
    d -= lens[i];
  }
  return pts[pts.length - 1];
}

/** The colours of a sheet turned round the wheel (but not skin, hair or greys): the same person's twin in other clothes. */
function twin(meta, turn) {
  const pairs = [];
  meta.palette.forEach((hex, i) => {
    if (i < 3) return;
    const n = parseInt(hex.slice(1), 16), c = new THREE.Color(n), hsl = {};
    c.getHSL(hsl);
    if (hsl.s < 0.3 || (hsl.h > 0.02 && hsl.h < 0.13)) return;
    c.setHSL((hsl.h + turn) % 1, hsl.s, hsl.l);
    pairs.push([n, c.getHex()]);
  });
  return pairs;
}

export class Forge extends Place {
  constructor(game) { super(game, { atlas: [2048, 1024], cards: 72, shadows: 48, panes: 24 }); this.name = "forge"; }

  async build() {
    const figures = this.manifest.figures || {};
    this.cast = CAST.filter((who) => figures[who] && this.manifest.cards.includes(who));
    this.props = PROPS.filter((n) => this.manifest.meshes[n]);
    const crew = ["illustrator", "sculptor", "finisher", "puppeteer", "performer", "inbetweener", "pixelartist", "archivist", "producer"];
    await this.load({
      meshes: [...this.props, "res-paint-cart", "res-clay-bench", "res-finish-bench", "res-joint-bench", "res-stage-light", "res-light-table", "res-pixel-desk", "res-card-cabinet", "res-mail-sack", "res-handcart", "res-noticeboard", "desk"],
      rough: [...this.props, ...this.cast], cards: ["visitor", ...crew, ...this.cast],
    });
    // each piece's picture, its still figure, and (for characters) its puppet
    const pictureOf = (n) => `cottage/pictures/small/${this.cast.includes(n) ? (figures[n].still.startsWith("resort") ? "res-" : "") + n + "-sheet" : n}.jpg`;
    this.items = {};
    await Promise.all([...this.props, ...this.cast].map(async (n) => {
      const isCast = this.cast.includes(n);
      const [picture, clean, puppet] = await Promise.all([this.assets.image(pictureOf(n)), isCast ? this.assets.mesh(figures[n].still) : this.m[n], isCast ? this.assets.figure(figures[n].walk) : null]);
      this.items[n] = { name: n, picture, clean, rough: this.m["rough:" + n] || clean, puppet, cast: isCast };
    }));

    const b = this.b, g = this.ground;
    this.light = { sun: [0.25, 0.85, 0.5], sunColour: 0x4c4841, sky: 0xc2baac, ground: 0x9c9286, fog: 0x2a2440, fogRange: [30, 90] };
    this.sky(0x2a2440, 0x2a2440, 0);
    const roomX = (wing, i) => wing * (HALL + RW / 2 + i * RW), west = -(HALL + 3 * RW), east = HALL + 7 * RW;
    this.rooms = { props: [0, 1, 2].map((i) => roomX(-1, i)), cast: [0, 1, 2, 3, 4, 5, 6].map((i) => roomX(1, i)) };

    // ---- the building ----
    this.floor(west - 1.2, east + 1.4, 0, 3.5, 0, 0xe9dcc3);
    this.floor(west - 1.2, east + 1.4, 1.15, 2.35, 0.012, C.sage);
    this.floor(west, -HALL, -DEEP, 0, 0, 0xd3e2cc); this.floor(-HALL, HALL, -DEEP, 0, 0, C.cream); this.floor(HALL, east, -DEEP, 0, 0, 0xf6e4c0);
    b.box((west + east) / 2, -0.5, 3.75, east - west + 2.6, 0.9, 0.5, 0x3b3350, { top: 0x4a4163 });                // the near edge of the floor
    b.quad([west, 0, -DEEP], [east, 0, -DEEP], [east, 5.6, -DEEP], [west, 5.6, -DEEP], C.cream, { colours: [0xf3ead8, 0xf3ead8, 0xd9cdb6, 0xd9cdb6] });
    for (const [x0, x1, c] of [[west, -HALL, C.sageDeep], [-HALL, HALL, C.copper], [HALL, east, C.sun]]) b.quad([x0, 0, -DEEP + 0.02], [x1, 0, -DEEP + 0.02], [x1, 1.0, -DEEP + 0.02], [x0, 1.0, -DEEP + 0.02], c);
    const walls = [west, ...this.rooms.props.map((x) => x + RW / 2), ...this.rooms.cast.map((x) => x - RW / 2), east];
    for (const x of walls) {
      b.box(x, 0, -DEEP / 2 - 0.85, 0.16, TALL, DEEP - 1.7, C.cream, { side: 0xe9dfcb, top: C.copper });           // a wall between rooms, stopping short of the glass: the lines pass
      b.box(x, 0, 0, 0.2, TALL + 0.5, 0.2, C.copper);
    }
    b.box(east, 0, -0.85, 0.16, TALL, 1.7, C.cream, { side: 0xe9dfcb, skip: "b" });   // the west end is open: the rail goes out to the yard
    b.box((west + east) / 2, 0, 0, east - west, 0.42, 0.16, C.cream, { top: C.copper });                             // the sill the glass stands on
    b.box((west + east) / 2, 3.6, 0, east - west, 0.14, 0.14, C.copper);
    for (const x of [...this.rooms.props, 0, ...this.rooms.cast]) {
      const wide = x === 0 ? HALL * 2 : RW;
      this.glass.quad([x - wide / 2 + 0.1, 0.42, 0.02], [x + wide / 2 - 0.1, 0.42, 0.02], [x + wide / 2 - 0.1, 3.6, 0.02], [x - wide / 2 + 0.1, 3.6, 0.02], [0.82, 0.93, 0.98], 0.07);
      b.quad([x - wide / 2 + 0.7, 4.6, -DEEP + 0.02], [x + wide / 2 - 0.7, 4.6, -DEEP + 0.02], [x + wide / 2 - 0.7, 5.2, -DEEP + 0.02], [x - wide / 2 + 0.7, 5.2, -DEEP + 0.02], 0xffe9b0, { glow: 0.6 });   // high windows
      b.cyl(x, 3.75, -2.3, 0.42, 0.3, C.teal, { r2: 0.1, seg: 8 }); b.cyl(x, 3.7, -2.3, 0.3, 0.05, C.glow, { seg: 8, glow: 1 }); this.plank([x, 4.05, -2.3], [x, 7.5, -2.3], 0.03, C.ink);
    }
    // the lines everything travels on: a rail on the floor, a line overhead
    for (const dz of [-0.24, 0.24]) b.box((west + east) / 2 - 1, 0, RAIL + dz, east - west + 2, 0.05, 0.06, C.rail);
    this.plank([west + 0.2, 3.3, RAIL], [east - 0.2, 3.3, RAIL], 0.05, C.ink);
    // ways out: the yard's daylight at the west end of the rail, and the door the characters leave by
    b.quad([west - 2.2, 0, RAIL - 1.4], [west - 2.2, 0, RAIL + 0.9], [west - 2.2, 2.9, RAIL + 0.9], [west - 2.2, 2.9, RAIL - 1.4], 0xcfe9f5, { glow: 2, colours: [C.grass, C.grass, 0xbfe2f4, 0xbfe2f4], both: true });
    this.floor(west - 2.2, west, RAIL - 1.4, RAIL + 0.9, 0.0, 0xd3e2cc);
    b.quad([east + 1.4, 0, 0.5], [east + 1.4, 0, 3.0], [east + 1.4, 3.0, 3.0], [east + 1.4, 3.0, 0.5], 0xcfe9f5, { glow: 2, colours: [C.grass, C.grass, 0xbfe2f4, 0xbfe2f4], both: true });
    g.box(west - 3, east + 2, -6, 0.3, 6);
    g.bounds = [west - 0.9, east + 1.1, 0.3, 3.2];

    // ---- the rooms' furniture ----
    const stand = (x) => { b.cyl(x + 0.45, 0, -2.3, 0.66, 0.7, C.cream, { top: C.copper, seg: 12 }); b.cyl(x + 0.45, 0.7, -2.3, 0.56, 0.08, C.copperDark, { seg: 12 }); };
    const dress = (x, name, o = {}) => this.put(name, { x: x - 1.35, z: -3.7, w: 1.5, solid: false, ...o });
    for (const wing of ["props", "cast"]) {
      const X = this.rooms[wing];
      // the easel, and a board for the note
      const ex = X[0] + 0.45;
      for (const s of [-1, 1]) this.plank([ex + s * 0.5, 0, -2.5], [ex + s * 0.12, 2.3, -2.72], 0.08, C.copperDark);
      this.plank([ex, 0, -3.3], [ex, 2.3, -2.72], 0.08, C.copperDark);
      b.box(ex, 0.86, -2.56, 1.3, 0.07, 0.14, C.copper);
      b.box(X[0] - 1.2, 1.7, -DEEP + 0.06, 1.0, 1.0, 0.06, C.copper); b.box(X[0] - 1.2, 1.76, -DEEP + 0.1, 0.88, 0.88, 0.04, 0xcfa56f);
      dress(X[0], "res-paint-cart", { x: X[0] - 0.9, z: -3.5, w: 1.1 });
      stand(X[1]); dress(X[1], "res-clay-bench");
      b.box(X[1] - 0.3, 1.82, -DEEP + 0.06, 1.0, 1.0, 0.06, C.copper); b.box(X[1] - 0.3, 1.88, -DEEP + 0.1, 0.88, 0.88, 0.04, 0xcfa56f);
      stand(X[2]); dress(X[2], "res-finish-bench");
    }
    const X = this.rooms.cast;
    stand(X[3]); dress(X[3], "res-joint-bench");
    b.cyl(X[4] + 0.2, 0, -2.3, 1.75, 0.3, C.sage, { top: 0xbcd3b3, seg: 16 });                                         // the little stage
    for (const [dx, dz, ry] of [[-1.7, -3.9, 0.6], [1.9, -3.9, -0.6]]) this.put("res-stage-light", { x: X[4] + dx, z: dz, h: 1.7, ry, solid: false, glow: 0.2 });
    this.put("res-light-table", { x: X[5] - 0.1, z: -2.0, w: 1.5, solid: false });
    for (const s of [-1.9, 1.9]) b.box(X[5] + s, 0, -3.2, 0.1, 2.5, 0.1, C.copperDark);
    b.box(X[5], 2.42, -3.2, 3.9, 0.07, 0.07, C.copperDark);                                                             // the peg bar, with blank sheets waiting
    this.pegs = [...Array(8)].map((_, j) => [X[5] - 1.61 + j * 0.46, 1.74, -3.18]);
    for (const [x, y, z] of this.pegs) b.quad([x - 0.2, y - 0.03, z - 0.02], [x + 0.2, y - 0.03, z - 0.02], [x + 0.2, y + 0.66, z - 0.02], [x - 0.2, y + 0.66, z - 0.02], C.paper);
    this.put("res-pixel-desk", { x: X[6] - 1.35, z: -1.9, w: 1.3, ry: Math.PI / 2, solid: false });
    b.box(X[6] + 0.45, 0.9, -3.5, 2.5, 1.9, 0.1, C.teal); for (const s of [-1.1, 1.1]) b.box(X[6] + 0.45 + s, 0, -3.5, 0.1, 0.9, 0.1, C.copperDark);   // the sheet the frames go onto
    this.cells = [...Array(8)].map((_, j) => [X[6] - 0.42 + (j % 4) * 0.58, 1.96 - Math.floor(j / 4) * 0.9, -3.43]);
    for (const [x, y, z] of this.cells) b.quad([x - 0.25, y - 0.03, z - 0.01], [x + 0.25, y - 0.03, z - 0.01], [x + 0.25, y + 0.8, z - 0.01], [x - 0.25, y + 0.8, z - 0.01], C.paper);
    // the hall: the archive, the producer's desk and the board the briefs are pinned to, the power coming in
    this.put("res-card-cabinet", { x: -2.1, z: -4.0, h: 2.2, solid: false });
    this.put("res-noticeboard", { x: 0.3, z: -4.15, h: 2.2, solid: false });
    this.put("desk", { x: 0.4, z: -2.4, w: 1.6, solid: false });
    for (const [x, z, t] of [[-0.9, -4.1, 0.8], [-3.0, -2.6, 0.7]]) this.put("res-mail-sack", { x, z, h: t, ry: x, solid: false });
    b.box(2.5, 0.9, -DEEP + 0.14, 1.5, 1.9, 0.28, C.teal, { top: C.tealLight });                                         // the switchboard
    for (const [dx, dy] of [[-0.4, 1.3], [0, 1.3], [0.4, 1.3], [-0.4, 0.7], [0, 0.7], [0.4, 0.7]]) b.box(2.5 + dx, 0.9 + dy - 0.1, -DEEP + 0.3, 0.2, 0.2, 0.04, dy > 1 ? C.sun : C.tomato, { glow: 1 });
    b.box(2.5, 2.8, -DEEP + 0.1, 0.16, 3.8, 0.12, C.ink);                                                                 // the cable down from outside
    b.box((west + east) / 2, 4.3, -DEEP + 0.08, east - west - 0.4, 0.09, 0.09, C.ink);                                   // and along to every room
    b.quad([-1.5, 0, -DEEP + 0.03], [-0.3, 0, -DEEP + 0.03], [-0.3, 1.1, -DEEP + 0.03], [-1.5, 1.1, -DEEP + 0.03], 0x241f33, { glow: 2 });   // the hatch the nightly sack leaves by

    // ---- what moves: each piece's picture, rough form and finished form; and what carries them ----
    for (const it of Object.values(this.items)) {
      const s = it.slots = { picture: b.slot(), rough: b.slot(), clean: b.slot() };
      const tile = it.picture ? this.atlas.add(it.picture, 128, 128) : null;
      b.quad([-0.56, -0.06, -0.012], [0.56, -0.06, -0.012], [0.56, 1.06, -0.012], [-0.56, 1.06, -0.012], C.paper, { slot: s.picture, h: 0, both: true });
      b.quad([-0.5, 0, 0], [0.5, 0, 0], [0.5, 1, 0], [-0.5, 1, 0], 0xffffff, { slot: s.picture, rect: tile, hs: [0, 0, 1, 1] });
      const size = (a) => (it.cast ? { h: PUPPET } : { scale: 1.2 / Math.max(a.size.x, a.size.y * 0.9, a.size.z) });
      if (it.rough) b.mesh(it.rough, fit(it.rough, size(it.rough)), { slot: s.rough, tint: 0xb5aea6 });
      if (it.clean) b.mesh(it.clean, (it.fit = fit(it.clean, size(it.clean))), { slot: s.clean });
      it.tall = it.clean ? it.clean.size.y * (it.cast ? PUPPET / it.clean.size.y : 1.2 / Math.max(it.clean.size.x, it.clean.size.y * 0.9, it.clean.size.z)) : 1;
    }
    this.carry = {};
    for (const wing of ["props", "cast"]) {
      const c = this.carry[wing] = { note: b.slot(), cart: b.slot(), hook: b.slot() };
      b.quad([-0.17, 0, 0], [0.17, 0, 0], [0.17, 0.42, 0], [-0.17, 0.42, 0], C.paper, { slot: c.note, both: true });
      for (let i = 0; i < 4; i++) b.quad([-0.12, 0.08 + i * 0.08, 0.004], [0.1 - (i % 2) * 0.06, 0.08 + i * 0.08, 0.004], [0.1 - (i % 2) * 0.06, 0.11 + i * 0.08, 0.004], [-0.12, 0.11 + i * 0.08, 0.004], C.ink, { slot: c.note });
      b.box(0, 0.16, 0, 1.3, 0.12, 0.8, C.copper, { slot: c.cart, top: 0xba7b4f });
      for (const [dx, dz] of [[-0.45, -0.3], [0.45, -0.3], [-0.45, 0.3], [0.45, 0.3]]) b.cyl(dx, 0, dz, 0.13, 0.16, C.ink, { slot: c.cart, seg: 6 });
      b.box(0, 0, 0, 0.05, 0.5, 0.05, C.ink, { slot: c.hook }); b.box(0, 0.5, 0, 0.3, 0.1, 0.12, C.tomato, { slot: c.hook });
    }
    this.out = b.slot();
    this.put("res-handcart", { slot: this.out, w: 1.5, ry: Math.PI / 2, proxy: C.copper, gw: 1.5, gd: 0.9, h: this.m["res-handcart"] ? undefined : 0.5 });
    this.beads = JOINTS.map(() => b.slot());
    for (const slot of this.beads) { b.box(0, -0.055, 0, 0.11, 0.11, 0.05, C.tomato, { slot, glow: 0.9, skip: "" }); b.box(0, -0.03, 0.03, 0.06, 0.06, 0.02, C.sun, { slot, glow: 1, skip: "" }); }
    this.sheaf = [b.slot(), b.slot()];
    for (const slot of this.sheaf) b.quad([-0.24, -0.03, -0.012], [0.24, -0.03, -0.012], [0.24, 0.7, -0.012], [-0.24, 0.7, -0.012], C.paper, { slot, both: true });
    this.sack = b.slot();
    this.put("res-mail-sack", { slot: this.sack, h: 0.7, proxy: 0xd8b98c });
    this.sparks = [0, 1, 2, 3].map(() => b.slot());
    for (const slot of this.sparks) b.box(0, -0.09, 0, 0.3, 0.18, 0.18, C.sun, { slot, glow: 1, skip: "" });

    this.finish();
    this.hidden = M4().makeScale(0, 0, 0);

    // ---- the people ----
    const who = (name, x, z, facing, o = {}) => this.person(name, { x, z, facing, ...o });
    this.crew = {};
    for (const wing of ["props", "cast"]) {
      const R = this.rooms[wing], swap = wing === "props" ? (n) => ({ swap: twin(this.sheets[n].meta, 0.42) }) : () => ({});
      // turned to the corridor, a quarter towards their work on its stand: their faces and what their hands do can be seen through the glass
      this.crew[wing] = [who("illustrator", R[0] - 0.6, -1.9, 0.75, swap("illustrator")), who("sculptor", R[1] - 0.7, -1.9, 0.75, swap("sculptor")), who("finisher", R[2] - 0.65, -1.9, 0.75, swap("finisher"))];
    }
    this.crew.cast.push(who("puppeteer", X[3] - 0.65, -1.9, 0.75), who("performer", X[4] - 0.75, -2.1, 0.5, { y: 0.3 }), who("inbetweener", X[5] - 1.2, -1.75, 0.8), who("pixelartist", X[6] - 1.3, -2.7, 0.9));
    this.archivist = who("archivist", -2.1, -3.2, Math.PI, { anim: "file" });
    const stops = (xs) => xs.map((x) => [x - 1.6, -1.35, 2.4, "point"]);
    this.stroll(who("producer", 0.4, -1.5, 0), [[0.6, -1.5, 3, "hand"], ...stops(this.rooms.props), [0.6, -1.4, 2, "hand", "carry"], ...stops(X), [X[6] - 1.6, -1.35, 0.1, "idle", "walk"]], 1.25);
    // the cards the two last rooms draw on, the sheaves that travel, the one that walks out
    const first = this.cards.addSheet(this.sheets[this.cast[0]]);
    this.sheetOf = Object.fromEntries(this.cast.map((n) => [n, this.cards.addSheet(this.sheets[n])]));
    const flat = () => { const c = this.cards.add(first, { show: false, shadow: false, anim: "walk" }); c.flat = { a: [0, 0, 0], b: [0, 0, 0], c: [0, 0, 0], d: [0, 0, 0], view: 0 }; return c; };
    this.pegCards = this.pegs.map(flat); this.cellCards = this.cells.map(flat); this.sheafCards = [flat(), flat()];
    this.walker = this.cards.add(first, { show: false, anim: "walk" });
    // the puppets on the stage: the rigged figure itself, one shown at a time
    for (const n of this.cast) {
      const it = this.items[n], root = it.puppet?.scene;
      if (!root) continue;
      if (!it.puppet.userData.ready) {
        root.traverse((o) => { if (o.isMesh) { const map = o.material.map; if (map) { map.colorSpace = THREE.NoColorSpace; map.magFilter = THREE.NearestFilter; map.needsUpdate = true; } o.material = new THREE.MeshBasicMaterial({ map }); o.frustumCulled = false; } });
        root.updateMatrixWorld(true);
        const at = new THREE.Vector3();
        it.puppet.userData.joints = JOINTS.map((name) => { const bone = root.getObjectByName(name); return bone ? bone.getWorldPosition(at).clone() : null; });
        it.puppet.userData.ready = true;
      }
      it.joints = it.puppet.userData.joints.map((p) => p && p.clone().applyMatrix4(it.fit));
      it.mixer = new THREE.AnimationMixer(root);
      const clip = it.puppet.animations.find((a) => /walk/i.test(a.name)) || it.puppet.animations[0];
      if (clip) { it.mixer.clipAction(clip).play(); it.clip = clip.duration; }
      root.matrixAutoUpdate = false; root.visible = false;
      this.scene.add(root);
    }
    this.arrive(0, 2.3, Math.PI);
    this.eye = { yaw: 0, pitch: 0.3, dist: 7.4, height: 1.5, follow: 0, fov: 50, shiftY: 0.7, yawRange: [-0.75, 0.75], pitchRange: [0.14, 0.8] };
    this.at = new THREE.Vector3();
    const look = (xs, wait) => xs.map((x) => ({ x, z: 1.8, wait }));
    this.route = [...look(this.rooms.props, 7), { x: 0, z: 2.1, wait: 3 }, ...look(X, 7), { x: 0, z: 2.1, wait: 2 }];
    this.loop = true;
    this.clock = 240;   // everything is already going
    this.state = "watching";
  }

  focus() { const p = this.you.mover.pos; return this.at.set(p.x, 0, 0.3); }

  set(slot, p, ry = 0, sx = 1, sy = sx) {
    this.world.place(slot, SET.m.compose(SET.p.set(p[0], p[1], p[2]), SET.q.setFromAxisAngle(SET.up, ry), SET.s.set(sx, sy, sx)));
  }

  /** A drawing of a character's walk, on a sheet of paper at (x, y, z). */
  draw(card, it, frame, p, sketch, wide = 0.4, tall = 0.62) {
    const sheet = this.sheetOf[it.name], [cw, ch] = sheet.meta.cell, k = Math.min(wide / cw, tall / ch), w = cw * k, h = ch * k;
    card.sheet = sheet; card.palette = sheet.palette; card.show = true; card.frameOverride = frame; card.sketch = sketch; card.anim = "walk";
    card.flat.a = [p[0] - w / 2, p[1], p[2]]; card.flat.b = [p[0] + w / 2, p[1], p[2]]; card.flat.c = [p[0] + w / 2, p[1] + h, p[2]]; card.flat.d = [p[0] - w / 2, p[1] + h, p[2]];
  }

  update(dt, t) {
    const W = this.world, you = this.you;
    this.strollAll(dt);
    if (you.mover.speed < 0.3 && you.mover.onGround) you.mover.facing += clamp(Math.atan2(Math.sin(Math.PI - you.mover.facing), Math.cos(Math.PI - you.mover.facing)), -dt * 4, dt * 4);   // standing, the visitor turns to watch
    // put everything away, then put out what each piece on the lines needs now
    for (const it of Object.values(this.items)) { for (const slot of Object.values(it.slots)) W.place(slot, this.hidden); if (it.puppet) it.puppet.scene.visible = false; }
    for (const slot of [...this.beads, ...this.sheaf, this.out]) W.place(slot, this.hidden);
    for (const c of [...this.pegCards, ...this.cellCards, ...this.sheafCards, this.walker]) c.show = false;
    this.busy = { props: [], cast: [] };
    this.gave = { props: [], cast: [] };
    for (const wing of ["props", "cast"]) {
      const X = this.rooms[wing], c = this.carry[wing], list = wing === "props" ? this.props : this.cast, dir = wing === "props" ? -1 : 1;
      this.set(c.note, [X[0] - 1.2, 1.95, -DEEP + 0.14]);
      this.set(c.cart, [X[1] + 0.45, 0, RAIL]);
      W.place(c.hook, this.hidden);
      if (!list.length) continue;
      const newest = Math.floor(t / EVERY[wing]);
      for (let n = newest; n >= 0 && t - n * EVERY[wing] < LIFE[wing]; n--) this.flow(wing, this.items[list[n % list.length]], t - n * EVERY[wing], X, c, dir);
      this.crew[wing].forEach((card, i) => { if (!card) return; const work = ["paint", "sculpt", "finish", "fit", "walk", "draw", "draw"][i]; card.anim = this.busy[wing][i] ? work : this.gave[wing][i] && work !== "walk" ? "hand" : "idle"; });
    }
    // the hall: a sack goes out by the hatch now and then; the power runs along the wall to every room
    const k = (t % 34) / 34;
    this.set(this.sack, k < 0.12 ? along(k / 0.12, [[-0.9, 0, -3.3], [-0.9, 0, -5.4]]) : [-0.9, 0, -3.3], 0, k < 0.12 ? 1 : seg(k, 0.5, 0.56));
    this.sparks.forEach((slot, i) => { const f = (t * 0.16 + i / 2) % 1, way = i % 2 ? 1 : -1, end = way > 0 ? HALL + 7 * RW - 0.4 : -(HALL + 3 * RW) + 0.4; this.set(slot, [lerp(2.5, end, f), 4.3, -DEEP + 0.16]); });
  }

  /** Where one piece is, `age` seconds after its brief came in: the same for a thing and a character as far as the finisher's room. */
  flow(wing, it, age, X, c, dir) {
    const W = this.world, s = it.slots, busy = this.busy[wing], gave = this.gave[wing];
    // the moment a piece leaves a pair of hands: held out, and a pleased face
    [[9.2, 0], [20.6, 1], [33.2, 2], ...(it.cast ? [[45, 3], [71.2, 5], [84.8, 6]] : [])].forEach(([at, i]) => { if (age >= at && age < at + 1.6) gave[i] = true; });
    const easel = [X[0] + 0.45, 0.95, -2.6], board = [X[1] - 0.3, 1.9, -DEEP + 0.14], spot = (i) => [X[i] + 0.45, 0.78, -2.3], line = (x, y = 2.15) => [x, y, RAIL];
    // the brief: a note from the hall, along the line, to the board beside the easel
    if (age < 2.4) this.set(c.note, along(seg(age, 0, 2.4), [[dir * 1.2, 1.3, -1.6], line(dir * 1.2, 2.85), line(X[0] - 1.2, 2.85), [X[0] - 1.2, 1.95, -DEEP + 0.14]]));
    // the picture: painted on the easel, then along the line to the sculptor's wall
    if (age >= 2.2 && age < 26) {
      W.dress(s.picture, { paint: seg(age, 2.8, 9) });
      if (age < 9.6) { this.set(s.picture, easel); busy[0] = age > 2.6 && age < 9.2; }
      else if (age < 12.6) { const k = seg(age, 9.6, 12.6); this.set(s.picture, along(k, [easel, line(easel[0]), line(board[0]), board]), 0, lerp(1, 0.8, k)); }
      else this.set(s.picture, board, 0, 0.8 * (1 - seg(age, 25.2, 26)));
    }
    // the rough form: built up on the stand, then by cart to the finisher
    if (age >= 12.8 && age < 26.2) {
      W.dress(s.rough, { paint: 0 });
      if (age < 21) { const k = ease(seg(age, 12.8, 20.4)); this.set(s.rough, spot(1), it.cast ? 0 : age * 0.5, 0.45 + 0.55 * k, 0.12 + 0.88 * k); busy[1] = age < 20.6; }
      else if (age < 24.4) {
        const p = along(seg(age, 21, 24.4), [spot(1), [X[1] + 0.45, 0.28, RAIL], [X[2] + 0.45, 0.28, RAIL], spot(2)]);
        this.set(s.rough, p, it.cast ? 0 : age * 0.5);
        this.set(c.cart, [clamp(p[0], Math.min(X[1], X[2]) + 0.45, Math.max(X[1], X[2]) + 0.45), 0, RAIL]);
      } else { this.set(s.rough, spot(2), it.cast ? 0 : age * 0.5, 1 - 0.05 * seg(age, 24.8, 26.2)); busy[2] = age > 24.6; }
    }
    if (age >= 24.4 && age < 25.6) this.set(c.cart, [lerp(X[2], X[1], seg(age, 24.4, 25.6)) + 0.45, 0, RAIL]);
    if (age < 26.2) return;
    // the finished form: trimmed (it comes out clean), then painted from the foot up
    W.dress(s.clean, { paint: seg(age, 27.4, 33) });
    const pop = 1 + 0.07 * (1 - seg(age, 26.2, 26.9));
    if (age < 33.6) { this.set(s.clean, spot(2), it.cast ? 0 : age * 0.5, pop); busy[2] = age < 33.2; return; }
    if (!it.cast) {
      // a thing is done: out to the yard on the handcart
      const p = along(seg(age, 33.6, 38.5), [spot(2), [X[2] + 0.45, 0.42, RAIL], [X[2] - RW / 2 - 3.4, 0.42, RAIL]]);
      this.set(s.clean, p, Math.PI / 2 * seg(age, 33.6, 35));
      this.set(this.out, [p[0], 0, RAIL]);
      return;
    }
    // a character goes on: by hook to the puppet maker, who fits its joints one at a time
    const hung = (p) => { this.set(s.clean, p); this.set(c.hook, [p[0], p[1] + it.tall, p[2]], 0, 1, (3.3 - p[1] - it.tall) / 0.5); };
    const joints = (p, n) => it.joints?.forEach((j, i) => { if (j && i < n) this.set(this.beads[i], [p[0] + j.x, p[1] + j.y, p[2] + j.z + 0.2]); });   // in front of the body, where they can be seen
    const stage = [X[4] + 0.55, 0.3, -2.3];
    if (age < 36.8) return hung(along(seg(age, 33.6, 36.8), [spot(2), line(spot(2)[0], 1.7), line(spot(3)[0], 1.7), spot(3)]));
    if (age < 45.6) { this.set(s.clean, spot(3)); joints(spot(3), Math.floor(seg(age, 37.4, 44.8) * JOINTS.length + 0.001)); busy[3] = age > 37 && age < 45; return; }
    if (age < 48.8) { const p = along(seg(age, 45.6, 48.8), [spot(3), line(spot(3)[0], 1.7), line(stage[0], 1.7), stage]); hung(p); joints(p, 99); return; }
    // on the stage the puppet copies the performer, step for step; the key drawings come off it
    if (age < 61.5) {
      const performer = this.crew.cast[4], root = it.puppet?.scene;
      busy[4] = age > 49.4 && age < 60;
      if (root && busy[4]) {
        root.visible = true;
        root.matrix.copy(M4().makeTranslation(...stage).multiply(it.fit));
        const stride = performer?.sheet.meta.anims.walk, secs = stride?.seconds || 1, steps = stride?.frames || 8;
        it.mixer.setTime((Math.floor((((performer?.time || age) / secs) % 1) * steps) / steps) * (it.clip || 1));   // the same step of the walk as the performer's card shows, held as long
        root.updateMatrixWorld(true);
      } else { this.set(s.clean, stage); joints(stage, 99); }
      if (age > 57) {
        const rise = [stage[0] + 1.15, 0.9 + 0.5 * ease(seg(age, 57, 58.4)), -1.7];
        const p = age < 59.4 ? rise : along(seg(age, 59.4, 62), [rise, line(rise[0], 2.5), line(this.pegs[0][0], 2.5), this.pegs[0]]);
        this.set(this.sheaf[0], p); this.draw(this.sheafCards[0], it, 0, p, 1);
      }
      return;
    }
    // the in-betweener: the key drawings on the bar, the ones between drawn in one at a time
    if (age < 72) {
      if (age < 62) { const p = along(seg(age, 59.4, 62), [[stage[0] + 1.15, 1.4, -1.7], line(stage[0] + 1.15, 2.5), line(this.pegs[0][0], 2.5), this.pegs[0]]); this.set(this.sheaf[0], p); this.draw(this.sheafCards[0], it, 0, p, 1); return; }
      this.pegs.forEach((p, j) => { if (j % 2 === 0 || age > 63.4 + (j - 1) * 1.05) this.draw(this.pegCards[j], it, j, p, 1); });
      busy[5] = age > 62.6 && age < 71.2;
      return;
    }
    // the pixel artist: the drawings go onto the sheet and are coloured, one frame at a time
    if (age < 74.4) { const p = along(seg(age, 72, 74.4), [this.pegs[7], line(this.pegs[7][0], 2.5), line(this.cells[0][0], 2.5), this.cells[0]]); this.set(this.sheaf[1], p); this.draw(this.sheafCards[1], it, 7, p, 1); return; }
    if (age < 86.6) {
      this.cells.forEach((p, j) => this.draw(this.cellCards[j], it, j, p, age > 75.4 + j * 1.15 ? 0 : 1, 0.46, 0.74));
      busy[6] = age > 75 && age < 84.8;
    }
    // and the card comes off the sheet, hops down, and walks out by the door
    if (age >= 84.8) {
      const w = this.walker, sheet = this.sheetOf[it.name], small = PUPPET / sheet.meta.height_m;
      w.sheet = sheet; w.palette = sheet.palette; w.show = true; w.scale = small; w.sketch = 0;
      if (age < 86.4) {
        const k = seg(age, 84.8, 86.4), from = [this.cells[5][0], 1.0, -3.3], to = [X[6] + 0.5, 0, -1.9];
        w.pos.set(lerp(from[0], to[0], k), lerp(from[1], to[1], k) + Math.sin(k * Math.PI) * 0.7, lerp(from[2], to[2], k));
        w.facing = 0; w.anim = "idle"; w.frameOverride = null; w.floor = 0;
      } else {
        // at its own walking pace, so its feet do not slide; then it is gone through the door
        const way = [[X[6] + 0.5, 0, -1.9], [X[6] + 1.75, 0, -0.5], [X[6] + 1.75, 0, 1.0], [X[6] + 3.9, 0, 1.6]], pace = (sheet.meta.walk?.speed || 1) * small;
        const k = ((age - 86.4) * pace) / 5.6, p = along(Math.min(0.999, k), way, true), q = along(Math.min(1, k + 0.02), way, true);
        w.pos.set(p[0], 0, p[2]); w.facing = Math.atan2(q[0] - p[0], q[2] - p[2]); w.anim = "walk"; w.rate = 1; w.frameOverride = null; w.floor = 0; w.show = k < 1;
      }
    }
  }

  dispose() {
    for (const it of Object.values(this.items || {})) if (it.puppet) { this.scene.remove(it.puppet.scene); it.mixer?.stopAllAction(); }
    super.dispose();
  }
}
