// The resort's road out: the tram ride past what has been made, and the Forge District where it stops.
// (The pavilion is resort-places.js; the Forge building's inside is resort-forge.js.)
//
// Metres: x east, y up, z south. The tram runs east.
import * as THREE from "three";
import { clamp, lerp, ease, rgb } from "./resort-engine.js";
import { Place, C } from "./resort-places.js";
import { overworld, OVERWORLD_MESHES } from "./resort-overworld.js";

const M4 = () => new THREE.Matrix4();
const seeded = (seed) => () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };

// ---------------------------------------------------------------- the ride

export class Ride extends Place {
  constructor(game) { super(game, { atlas: [2048, 1024], cards: 16 }); this.name = "ride"; }

  async build() {
    await this.load({ meshes: [...OVERWORLD_MESHES, "res-tram"], cards: ["visitor", "conductor", "santa", "troll", "lizardkin", "pirate-deckhand"] });
    this.sky();
    this.land = overworld(this);   // the farmland on its bank, the track, the five places, the cutting and the hill (resort-overworld.js)
    this.tram = this.tramAt(-34, 0);
    this.finish();
    this.moveTram(this.tram);
    // who lives out here
    for (const [who, x, y, z, facing] of this.land.people) this.person(who, { x, y, z, facing });
    this.conductor = this.person("conductor", { facing: Math.PI / 2 });
    this.arrive(this.tram.x, this.tram.z, Math.PI / 2, this.tram.deck);
    this.you.mover.locked = true;
    this.eye = { yaw: -1.22, pitch: 0.4, dist: 17, height: 2.0, follow: 0, fov: 54, shiftY: 0.4, yawRange: [-2.5, 0.6], pitchRange: [0.1, 0.9] };
    this.at = new THREE.Vector3();
    this.tram.speed = 7;
    this.seat();
  }

  seat() {
    const t = this.tram, you = this.you;
    you.mover.pos.set(t.x + t.back, t.seat, t.z + t.side);   // the visitor rides on the roof (or, in the open tram, inside on a bench)
    you.mover.facing = t.faces;
    you.card.anim = "sit";
    this.conductor.pos.set(t.x + t.front, t.deck, t.z + 0.1);
    this.at.set(t.x + 5, 0.6, t.z);
  }

  focus() { return this.at; }

  frame(dt, camera) { this.land.turn(this.world, this.clock); super.frame(dt, camera); }

  update(dt, t) {
    const tram = this.tram;
    if (!this.asked) { this.asked = true; this.game.hold(true); this.game.prepare("district").catch(() => {}); }   // the next place is got ready while this one rolls by
    tram.speed = Math.min(12.5, tram.speed + dt * 2.2);
    tram.x += tram.speed * dt;
    this.moveTram(tram, t);
    this.seat();
    if (tram.x > 243 && !this.left) { this.left = true; this.game.go("district"); }
  }
}

// ---------------------------------------------------------------- the Forge District

const X0 = 36;            // the Forge building's front, facing west down the road
const ROAD = 6;           // the road's middle (z)
const WIN = [-9, -4.2, 0.6, 11.4, 16.2, 21];   // windows along the front (z); the door is between, at the road

export class District extends Place {
  constructor(game) { super(game, { atlas: [1024, 1024], cards: 24 }); this.name = "district"; }

  async build() {
    await this.load({
      meshes: ["res-tram", "res-postbox", "res-noticeboard", "res-transformer", "res-cable-drum", "res-crates", "res-van", "res-mail-sack", "res-handcart", "res-clock", "res-kiosk",
        "oak", "tree-broadleaf", "tree-birch", "shrub-round", "shrub-flowering", "flower-bed", "lantern", "bench", "planter-tall", "way-post", "lantern-post", "rock-cluster"],
      cards: ["visitor", "conductor", "postie", "lineworker", "illustrator", "sculptor", "finisher", "puppeteer", "pixelartist", "producer"],
    });
    const b = this.b, g = this.ground, rnd = seeded(5);
    this.light = { ...this.light, sun: [-0.6, 0.66, 0.45] };   // the afternoon sun, on the building's front
    this.sky();
    this.floor(-200, 220, -200, 200, 0, C.grass);
    for (const [x, z, rx, rz, h, c] of [[120, -120, 110, 70, 44, 0x7fb07c], [150, 90, 90, 90, 36, 0x86b97a], [-20, -170, 120, 60, 40, 0x88b97e], [-40, 160, 130, 60, 34, 0x8cbd80], [210, 0, 60, 100, 30, 0x82b47c]]) this.hill(x, z, rx, rz, h, c);

    // the yard: paving, and the road from the platform to the door
    this.floor(-40, X0, -15, 22, 0.012, 0xe2d8c2);
    this.floor(-17, X0, ROAD - 2.6, ROAD + 2.6, 0.02, C.path);
    for (let x = -14; x < X0 - 2; x += 4) this.floor(x, x + 2, ROAD - 0.12, ROAD + 0.12, 0.028, C.cream);
    for (const z of [ROAD - 2.6, ROAD + 2.6]) this.floor(-17, X0, z - 0.14, z + 0.14, 0.026, C.stoneDark);

    // the platform, and the tram coming out of the hill
    const P = 0.45, TZ = 14.4;
    this.track(-78, -13.6, TZ);
    b.box(-14, 0, TZ, 0.8, 1.2, 2.6, C.tomato, { top: C.cream });   // the end of the line
    this.tunnel(-58, TZ, -1);
    b.box(-27, 0, 10.6, 22, P, 3.6, C.stone, { top: C.cream }); g.block(-27, 10.6, 22, 3.6, P);
    this.floor(-38, -16, 12.0, 12.36, P + 0.012, C.sun);
    for (const [x, d] of [[-15.6, 0.3], [-15.2, 0.15]]) { b.box(x, 0, 10.6, 0.4, d, 3.2, C.stoneDark, { top: C.stone }); g.block(x, 10.6, 0.4, 3.2, d); }
    for (const x of [-35, -27, -19]) this.post(x, P, 9.3, 3.3, { thick: 0.26, cap: C.teal });
    b.box(-27, P + 3.3, 9.3, 17.4, 0.22, 0.22, C.copper);
    b.roof(-27, P + 3.5, 10.3, 19, 3.4, 0.8, C.sage, { gable: C.cream });
    this.put("res-clock", { x: -22.4, y: P, z: 9.6, h: 2.9, solid: 0.4, proxy: C.teal });
    this.put("bench", { x: -30.5, y: P, z: 9.5, w: 1.8, ry: Math.PI, solid: "box", stand: 0.55 });
    g.box(-80, -13.2, 12.5, 16.4, 4);

    // ---- the Forge building: a studio with a saw-tooth roof, the name on its board, lit windows ----
    const H = 9.4, zA = -12, zB = 24, deep = 18, W = zB - zA, zm = (zA + zB) / 2;
    const rows = [[1.15, 3.55], [5.45, 7.85]], ww = 2.9, dw = 3.2, dh = 3.5;
    // the front: bands along it, piers between the openings
    const band = (y0, y1, colour) => b.box(X0 + 0.3, y0, zm, 0.6, y1 - y0, W, colour, { side: C.cream });
    for (const [z0, z1] of [[zA, ROAD - dw / 2], [ROAD + dw / 2, zB]]) b.box(X0 + 0.3, 0, (z0 + z1) / 2, 0.6, rows[0][0], z1 - z0, C.stone, { side: C.stone });
    band(rows[0][1], rows[1][0], C.cream); band(rows[1][1], H, C.cream);
    b.box(X0 + 0.2, 4.15, zm, 0.8, 0.3, W + 0.4, C.teal);
    b.box(X0 + 0.2, H, zm, 0.9, 0.5, W + 0.6, C.teal, { top: C.tealLight });
    for (let r = 0; r < 2; r++) {
      const [y0, y1] = rows[r], gaps = [...WIN.map((z) => [z, ww]), ...(r === 0 ? [[ROAD, dw]] : [[ROAD, ww * 1.5]])].sort((p, q) => p[0] - q[0]);
      let z = zA;
      for (const [zc, w] of [...gaps, [zB + 0.01, 0]]) {
        const z1 = zc - w / 2;
        if (z1 > z + 0.01) b.box(X0 + 0.3, y0, (z + z1) / 2, 0.6, y1 - y0, z1 - z, C.cream, { side: C.cream });
        z = zc + w / 2;
      }
      for (const [zc, w] of gaps) {   // a sill under each window, a head over it
        if (r || zc !== ROAD) b.box(X0 + 0.12, y0 - 0.12, zc, 0.9, 0.14, w + 0.3, C.copper);
        b.box(X0 + 0.12, y1, zc, 0.9, 0.12, w + 0.2, C.copper);
      }
    }
    // the door: open, lit from inside, a canopy over it, a step
    for (const s of [-1, 1]) b.box(X0 - 0.05, 0, ROAD + s * (dw / 2 + 0.2), 0.9, dh + 0.3, 0.4, C.copper, { side: C.copperDark });
    b.box(X0 - 0.05, dh + 0.1, ROAD, 0.9, 0.34, dw + 0.8, C.copper);
    for (const s of [-1, 1]) this.plank([X0 - 1.9, dh + 0.5, ROAD + s * 2.1], [X0, dh + 1.3, ROAD + s * 2.1], 0.08, C.copperDark);
    b.quad([X0 - 2, dh + 0.5, ROAD - 2.2], [X0 - 2, dh + 0.5, ROAD + 2.2], [X0, dh + 1.3, ROAD + 2.2], [X0, dh + 1.3, ROAD - 2.2], C.tomato, { both: true, colours: [C.tomato, C.tomato, 0xe8604a, 0xe8604a] });
    this.floor(X0 - 1.6, X0 + 3, ROAD - dw / 2, ROAD + dw / 2, 0.035, C.cream);
    // what is behind the front: floors, a warm back wall, and the people at work, seen through the windows
    b.box(X0 + 1.7, 0, zm, 2.4, 0.04, W, 0xe9d9b8); b.box(X0 + 1.7, 4.2, zm, 2.4, 0.2, W, 0xe9d9b8);
    b.quad([X0 + 2.9, 0, zA], [X0 + 2.9, 0, zB], [X0 + 2.9, H, zB], [X0 + 2.9, H, zA], 0xffe2a6, { glow: 0.92, colours: [0xffd58a, 0xffd58a, 0xfff0c4, 0xfff0c4] });
    // the sides, the back and the saw-tooth roof
    b.box(X0 + deep / 2 + 0.3, 0, zA + 0.3, deep, H, 0.6, C.cream, { side: C.cream }); b.box(X0 + deep / 2 + 0.3, 0, zB - 0.3, deep, H, 0.6, C.cream);
    b.box(X0 + deep + 0.3, 0, zm, 0.6, H, W, C.cream);
    for (let i = 0; i < 4; i++) {
      const x0 = X0 + 0.6 + i * 4.4, x1 = x0 + 4.4;
      b.quad([x0, H + 0.5, zB], [x0, H + 0.5, zA], [x0, H + 2.6, zA], [x0, H + 2.6, zB], 0xffedb8, { glow: 0.7, both: true });            // the glass, facing the road
      b.quad([x0, H + 2.6, zA], [x1, H + 0.5, zA], [x1, H + 0.5, zB], [x0, H + 2.6, zB], C.teal, { both: true });                         // the slope behind it
      for (const z of [zA, zB]) b.quad([x0, H + 0.5, z], [x1, H + 0.5, z], [x0, H + 2.6, z], [x0, H + 2.6, z], C.cream, { both: true });
    }
    g.box(X0, X0 + deep, zA, ROAD - dw / 2, H); g.box(X0, X0 + deep, ROAD + dw / 2, zB, H);
    g.box(X0 + 3, X0 + deep, ROAD - dw / 2, ROAD + dw / 2, H);
    // the board on the roof: the name, and nothing else
    const sign = document.createElement("canvas");
    sign.width = 384; sign.height = 128;
    const s2 = sign.getContext("2d");
    s2.fillStyle = "#fff6e6"; s2.fillRect(0, 0, 384, 128);
    s2.strokeStyle = "#1f6f6b"; s2.lineWidth = 8; s2.strokeRect(8, 8, 368, 112);
    s2.fillStyle = "#d9442e"; s2.textAlign = "center"; s2.textBaseline = "middle";
    s2.font = "900 86px 'Arial Rounded MT Bold', 'Avenir Next', 'Helvetica Neue', Arial, sans-serif";
    s2.fillText("Forge", 192, 70);
    const tile = this.atlas.add(sign, 384, 128), bw = 11.4, bh = 3.8, by = H + 3.4;
    b.quad([X0 - 0.3, by, ROAD - bw / 2], [X0 - 0.3, by, ROAD + bw / 2], [X0 - 0.3, by + bh, ROAD + bw / 2], [X0 - 0.3, by + bh, ROAD - bw / 2], 0xffffff, { rect: tile, glow: 0.8 });
    b.box(X0 - 0.1, by - 0.2, ROAD, 0.36, bh + 0.4, bw + 0.4, C.copper, { skip: "w" });
    for (const s of [-1, -0.34, 0.34, 1]) b.box(X0 + 0.1, H + 0.5, ROAD + s * (bw / 2 - 0.4), 0.3, by - H - 0.6, 0.3, C.copperDark);
    for (let i = 0; i < 13; i++) b.box(X0 - 0.42, by + bh + 0.22, ROAD - bw / 2 + 0.25 + i * ((bw - 0.5) / 12), 0.2, 0.26, 0.26, C.glow, { glow: 1 });

    // ---- what the building leans on ----
    // the gatehouse post office, where the briefs come in
    const hut = (x, z, w, d, tall, wall, roof, o = {}) => {
      b.box(x, 0, z, w, tall, d, wall, { side: o.side ?? wall });
      b.roof(x, tall, z, w + 0.7, d + 0.7, tall * 0.42, roof, { gable: wall, alongZ: o.alongZ });
      if (o.door) b.quad(...o.door, o.doorColour ?? C.copper, { both: true });
      g.block(x, z, w, d, tall + 1);
    };
    hut(-3, -6.4, 5.4, 4.2, 3.0, C.cream, C.tomato, { door: [[-3.7, 0, -4.28], [-2.3, 0, -4.28], [-2.3, 2.2, -4.28], [-3.7, 2.2, -4.28]] });
    b.quad([-1.6, 1.2, -4.28], [-0.6, 1.2, -4.28], [-0.6, 2.1, -4.28], [-1.6, 2.1, -4.28], C.glow, { glow: 0.9, both: true });
    this.put("res-postbox", { x: -6.6, z: -3.4, h: 1.7, solid: 0.45, proxy: C.tomato });
    this.put("res-noticeboard", { x: 0.9, z: -3.3, h: 2.3, solid: 0.5, proxy: C.copper, gw: 1.8, gd: 0.4 });
    // the power house: what the studio runs on comes in from outside, over the hill, on wires
    hut(17.5, -8.6, 5, 4, 3.2, 0xdfe6e2, C.teal, { door: [[16.6, 0, -6.58], [18.4, 0, -6.58], [18.4, 2.3, -6.58], [16.6, 2.3, -6.58]], doorColour: C.tealLight });
    this.put("res-transformer", { x: 22.6, z: -7.4, h: 2.3, solid: 0.9, proxy: C.teal });
    this.put("res-cable-drum", { x: 13.2, z: -6.4, h: 1.5, ry: 0.5, solid: 0.6, proxy: C.copper });
    const poles = [[66, -70, 15], [50, -42, 13.5], [34, -24, 12], [22.6, -9.4, 8.5]];
    for (const [x, z, tall] of poles) { b.box(x, 0, z, 0.32, tall, 0.32, C.copperDark); b.box(x, tall - 0.9, z, 0.2, 0.2, 3.2, C.copperDark); if (z > -40) g.post(x, z, 0.3, 6); }
    this.wire = [...poles.map(([x, z, tall]) => [x, tall - 0.75, z]), [22.6, 2.4, -7.4]];
    const hang = (a, c, n = 6, drop = 1.1) => { for (let i = 0; i < n; i++) { const P = (t) => [lerp(a[0], c[0], t), lerp(a[1], c[1], t) - drop * 4 * t * (1 - t), lerp(a[2], c[2], t)]; this.plank(P(i / n), P((i + 1) / n), 0.07, C.ink); } };
    for (let i = 0; i < 3; i++) for (const dz of [-1.3, 1.3]) hang([this.wire[i][0], this.wire[i][1], this.wire[i][2] + dz], [this.wire[i + 1][0], this.wire[i + 1][1], this.wire[i + 1][2] + dz]);
    hang([22.6, 7.7, -9.4], [X0 + 2, H + 1.2, -6], 6, 0.8);
    this.sparks = [0, 1, 2].map(() => b.slot());
    for (const slot of this.sparks) b.box(0, -0.2, 0, 0.4, 0.4, 0.4, C.sun, { slot, glow: 1, skip: "" });
    // the depot: a van that takes a copy of everything away each night
    hut(6, 18.2, 7, 4.2, 3.2, C.cream, C.sage, { door: [[3.4, 0, 16.08], [8.6, 0, 16.08], [8.6, 2.6, 16.08], [3.4, 2.6, 16.08]], doorColour: 0x6f5a4a });
    this.put("res-van", { x: 14.6, z: 15.8, h: 2.3, ry: -Math.PI / 2 - 0.25, solid: 1.5, proxy: C.cream, gw: 4.2, gd: 2 });
    for (const [x, z, t] of [[11.2, 14.6, 0.95], [10.4, 15.5, 0.8], [11.6, 15.9, 0.7]]) this.put("res-mail-sack", { x, z, h: t, ry: x, solid: 0.35, proxy: 0xd8b98c });
    // the staging yard: crates to climb and jump along, a low one on the road itself
    for (const [x, z, t] of [[9.5, ROAD + 0.2, 0.55], [22, 10.4, 0.6], [24.3, 10.6, 1.05], [26.9, 10.5, 1.5], [29.6, 10.7, 1.05]]) this.put("res-crates", { x, z, h: t, ry: 0.1 * x, solid: "box", proxy: C.copper, gw: t * 1.3, gd: t * 1.1 });
    this.put("res-handcart", { x: 31.4, z: 1.6, w: 1.5, ry: 0.6, solid: 0.6, proxy: C.copper });
    this.put("res-cable-drum", { x: 27.6, z: -3.4, h: 1.3, ry: 1.9, solid: 0.55, proxy: C.copper });
    // green things, lamps down the road
    for (const x of [-10, 0, 10, 20, 30]) for (const s of [-1, 1]) this.put("lantern", { x: x + (s > 0 ? 5 : 0), z: ROAD + s * 3.2, h: 1.0, solid: 0.25 });
    for (const [x, z] of [[-12, -9], [8, -11.5], [29, -11], [-9, 19.5], [23, 19.5], [-22, -2], [-33, 2], [31.5, 19.5]]) this.put(["oak", "tree-broadleaf", "tree-birch"][Math.floor(rnd() * 3)], { x, z, h: 5 + rnd() * 2, ry: rnd() * 6, solid: 0.45 });
    for (const z of [-3, 15]) this.put("planter-tall", { x: X0 - 1.3, z, w: 3.2, ry: Math.PI / 2, solid: "box" });
    for (const [x, z] of [[-13, 3], [-13, 9], [3.5, -2.6], [33, 13]]) this.put(rnd() > 0.5 ? "shrub-round" : "shrub-flowering", { x, z, h: 1.2, ry: rnd() * 6, solid: 0.5 });
    for (let i = 0; i < 40; i++) { const a = rnd() * 6.28, d = 48 + rnd() * 50, x = Math.cos(a) * d, z = Math.sin(a) * d; if (x > X0 - 4 && Math.abs(z - zm) < 26 || (x < -40 && Math.abs(z - TZ) < 8)) continue; this.put(["oak", "tree-broadleaf", "tree-birch"][i % 3], { x, z, h: 5 + rnd() * 3, ry: a, solid: false }); }
    g.bounds = [-38.4, X0 + 2.6, -14.5, 21.5];

    this.tram = this.tramAt(-66, TZ);
    this.finish();
    this.moveTram(this.tram);
    // the people: at the windows, on their rounds
    const crew = [["illustrator", "paint"], ["sculptor", "sculpt"], ["finisher", "finish"], ["puppeteer", "fit"], ["pixelartist", "draw"], ["producer", "point"]];
    WIN.forEach((z, i) => {
      const [who, anim] = crew[i % crew.length];
      const c = this.person(who, { x: X0 + 1.5, y: 0.04, z: z + (i % 2 ? 0.4 : -0.3), facing: i % 2 ? -1.1 : -2.0, anim, shadow: false });
      if (c) c.bright = 0.82;
    });
    [["pixelartist", "draw"], ["illustrator", "paint"], ["finisher", "finish"], ["sculptor", "sculpt"]].forEach(([who, anim], i) => {
      const c = this.person(who, { x: X0 + 1.5, y: 4.4, z: [WIN[0], WIN[2], WIN[3], WIN[5]][i], facing: i % 2 ? -1.9 : -1.2, anim, shadow: false });
      if (c) c.bright = 0.82;
    });
    this.stroll(this.person("postie"), [[-3, -3.4, 2.2, "hand", "carry"], [-3, 2.2], [8, 4.2], [34.4, ROAD - 0.9, 1.6, "hand", "walk"], [20, 7.8], [-2, 7.6], [-3, 2.2]], 1.35);
    this.worker = this.person("lineworker", { x: 21.2, z: -5.6, facing: 0.4, anim: "fit" });
    this.conductor = this.person("conductor", { facing: Math.PI / 2 });
    this.arrive(this.tram.x, this.tram.z, Math.PI / 2, this.tram.deck);
    this.you.mover.locked = true;
    this.eye = { yaw: -Math.PI / 2, pitch: 0.2, dist: 8.6, height: 1.5, follow: 1.7, fov: 52, shiftY: 2.0 };
    this.route = [{ x: -14, z: 9.8 }, { x: -6, z: ROAD, jump: true }, { x: 4, z: ROAD + 0.2 }, { x: 12.4, z: ROAD + 0.2, hop: 3.9 }, { x: 19, z: ROAD + 0.4, jump: true }, { x: 23.4, z: 8.2 }, { x: 27, z: 8.6 },
      { x: 30, z: ROAD + 0.6, jump: true }, { x: 33.5, z: ROAD }, { x: X0 + 1.2, z: ROAD }];
    this.state = "arriving";
    this.game.hold(true);
  }

  update(dt, t) {
    const you = this.you, tram = this.tram, P = 0.45;
    this.strollAll(dt);
    // light along the wires, in from outside
    this.sparks.forEach((slot, i) => {
      const w = this.wire, k = ((t * 0.22 + i / 3) % 1) * (w.length - 1), a = w[Math.floor(k)], c = w[Math.min(w.length - 1, Math.floor(k) + 1)], f = k % 1;
      this.world.place(slot, M4().makeTranslation(lerp(a[0], c[0], f), lerp(a[1], c[1], f) - (Math.floor(k) < 3 ? 1.1 * 4 * f * (1 - f) : 0), lerp(a[2], c[2], f)));
    });
    const far = Math.hypot(you.mover.pos.x - this.worker.pos.x, you.mover.pos.z - this.worker.pos.z);
    if (far < 8) this.greeting = true; else if (far > 10.5) this.greeting = false;   // not on and off at the edge
    const near = !!this.greeting;
    this.worker.anim = near ? "wave" : "fit";
    this.worker.toward = near;
    this.worker.facing = near ? Math.atan2(you.mover.pos.x - this.worker.pos.x, you.mover.pos.z - this.worker.pos.z) : 0.4;
    if (this.state === "arriving") {
      // out of the hill and up to the platform, slowing
      const stop = -26.5, left = stop - tram.x;
      tram.speed = clamp(left * 1.1, 1.4, 11);
      tram.x = Math.min(stop, tram.x + tram.speed * dt);
      this.moveTram(tram, t);
      you.mover.pos.set(tram.x + tram.back, tram.seat, tram.z + tram.side); you.mover.facing = tram.faces; you.card.anim = "sit";
      this.conductor.pos.set(tram.x + tram.front, tram.deck, tram.z + 0.1);
      if (left < 0.01) { this.state = "stepping"; this.since = 0; this.from = you.mover.pos.clone(); tram.speed = 0; }
    } else if (this.state === "stepping") {
      this.since += dt;
      const k = clamp((this.since - 0.4) / 0.5, 0, 1);
      you.mover.pos.set(lerp(this.from.x, this.from.x + 0.6, k), lerp(this.from.y, P, k) + Math.sin(k * Math.PI) * 0.6, lerp(this.from.z, 11.0, k));
      you.mover.facing = lerp(Math.PI / 2, Math.PI * 0.75, k);
      you.card.anim = k > 0 && k < 1 ? "jump" : "idle"; you.card.frameOverride = k > 0 && k < 1 ? (k < 0.5 ? 0 : 1) : null;
      if (this.since > 1.1) { this.state = "free"; you.mover.locked = false; you.mover.onGround = true; this.conductor.anim = "wave"; this.conductor.toward = true; this.game.hold(false); }
    } else if (this.state === "free") {
      const p = you.mover.pos;
      this.conductor.facing = Math.atan2(p.x - this.conductor.pos.x, p.z - this.conductor.pos.z);
      if (p.x > X0 + 0.5 && Math.abs(p.z - ROAD) < 1.6) { this.state = "in"; this.game.hold(true); this.game.go("forge"); }
    }
  }
}
