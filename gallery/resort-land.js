// The resort's countryside, built from plain crisp shapes: the track on its bank, fences, hedges, fields, water, lanes,
// trees cut from a few flat faces, poles and signals, a tunnel's stone mouth. Each helper draws into a place's one
// builder (`p.b`), so none of it costs a draw of its own: only triangles, and these are cheap ones.
//
// Shared by the ride (resort-road.js). The station may use `detailedTrack` too: it draws the same rails at the same
// height as Place.track (the tram's wheels sit on them), with ballast, closer sleepers, and a bank down to the land.
//
// Metres: x east, y up, z south.
import { rgb, lerp } from "./resort-engine.js";
import { C } from "./resort-places.js";

export const seeded = (seed) => () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
const col = (c) => (typeof c === "number" ? rgb(c) : c);
export const shade = (c, k) => { const v = col(c); return k < 0 ? v.map((x) => x * (1 + k)) : v.map((x) => x + (1 - x) * k); };

// the land's own colours
export const L = {
  bank: 0x8fb877, ballast: 0xb3a995, ballastDark: 0x9a907f, sleeper: 0x6e4a33, rail: 0x6b6470, railTop: 0xa39dab,
  hedge: 0x5f9150, hedgeTop: 0x77a862, meadow: 0xa3cd86, hay: 0xe4cf86, hayDark: 0xd2b86c, plough: 0xb28a62, ploughDark: 0x9b7552,
  lavender: 0x9d8fc6, lavenderDark: 0x86a36e, kale: 0x6fa565, kaleDark: 0x8cbd72, timber: 0xb79a76, timberDark: 0x8c6f52, post: 0x7a5a40,
  fir: 0x2f6b4c, firLight: 0x3f8259, leaf: 0x6f9f4f, leafLight: 0x86b55c, trunk: 0x6b4a34, water: 0x7fc6df, waterDeep: 0x5fb0cf, reed: 0x7aa457,
  earth: 0xc9b48a, earthDark: 0xb19c72, brick: 0xc0704f, brickDark: 0xa45c40, snowShade: 0xdfe8f0, barn: 0x9c4a32, barnDark: 0x7e3a28,
};

/** One triangle, seen from both sides; o.up turns it to face the sky. */
export function tri(b, a, c, d, colour, o = {}) {
  const ux = c[0] - a[0], uy = c[1] - a[1], uz = c[2] - a[2], vx = d[0] - a[0], vy = d[1] - a[1], vz = d[2] - a[2];
  let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
  const len = Math.hypot(nx, ny, nz) || 1; nx /= len; ny /= len; nz /= len;
  const cs = o.colours || [colour, colour, colour];
  // the shader lights the side it is seen from, by the winding: so to face the sky, the corners are turned round too
  if (o.up && ny < 0) return tri(b, a, d, c, colour, { ...o, colours: [cs[0], cs[2], cs[1]] });
  const [wu, wv] = b.atlas.white;
  const i = [a, c, d].map((q, k) => b.vert(q[0], q[1], q[2], nx, ny, nz, wu, wv, col(cs[k]), o.glow || 0, o.slot || 0, 0));
  b.I.push(i[0], i[1], i[2]);
}

/** A flat shape on the ground, y high, its outline [[x, z], …] (roughly round: drawn as a fan from its middle). */
export function patch(b, pts, y, colour, o = {}) {
  const cx = pts.reduce((s, q) => s + q[0], 0) / pts.length, cz = pts.reduce((s, q) => s + q[1], 0) / pts.length;
  const mid = o.rim ? col(o.mid ?? colour) : col(colour), rim = o.rim ? col(o.rim) : mid;
  for (let i = 0; i < pts.length; i++) {
    const a = pts[i], c = pts[(i + 1) % pts.length];
    tri(b, [cx, y + (o.dome || 0), cz], [a[0], y, a[1]], [c[0], y, c[1]], colour, { up: true, colours: [mid, rim, rim], glow: o.glow });
  }
}

/** An outline that is round but not quite: n points about (x, z), rx by rz, each pushed in or out a little. */
export function blob(x, z, rx, rz, n = 11, wobble = 0.18, seed = 3) {
  const rnd = seeded(seed * 7919 + 17), pts = [];
  for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2, k = 1 + (rnd() - 0.5) * 2 * wobble; pts.push([x + Math.cos(a) * rx * k, z + Math.sin(a) * rz * k]); }
  return pts;
}

/** A smooth line through the given points (Catmull-Rom), `each` pieces between two of them. */
export function curve(pts, each = 4) {
  const out = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(pts.length - 1, i + 2)];
    for (let k = 0; k < each; k++) {
      const t = k / each, t2 = t * t, t3 = t2 * t;
      out.push([0, 1].map((j) => 0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3)));
    }
  }
  out.push(pts[pts.length - 1]);
  return out;
}

/** A band along a line on the ground (a lane, a stream), `wide` across, y high. o.edge: a second, wider band under it in another colour. */
export function ribbon(b, pts, wide, y, colour, o = {}) {
  if (o.edge) ribbon(b, pts, wide + o.edgeWide, y - 0.004, o.edge);
  const side = pts.map((q, i) => {
    const a = pts[Math.max(0, i - 1)], c = pts[Math.min(pts.length - 1, i + 1)], dx = c[0] - a[0], dz = c[1] - a[1], len = Math.hypot(dx, dz) || 1;
    const w = (typeof wide === "function" ? wide(i / (pts.length - 1)) : wide) / 2;
    return [[q[0] - (dz / len) * w, q[1] + (dx / len) * w], [q[0] + (dz / len) * w, q[1] - (dx / len) * w]];
  });
  for (let i = 0; i < pts.length - 1; i++) {
    const [l0, r0] = side[i], [l1, r1] = side[i + 1];
    tri(b, [l0[0], y, l0[1]], [r0[0], y, r0[1]], [r1[0], y, r1[1]], colour, { up: true });
    tri(b, [l0[0], y, l0[1]], [r1[0], y, r1[1]], [l1[0], y, l1[1]], colour, { up: true });
  }
}

/** A box laid between two points on the ground (a rail, a hedge, a wall): `wide` across, `tall` high, standing on y. */
export function beam(b, a, c, y, wide, tall, colour, o = {}) {
  const dx = c[0] - a[0], dz = c[1] - a[1], len = Math.hypot(dx, dz);
  b.box((a[0] + c[0]) / 2, y, (a[1] + c[1]) / 2, len + (o.over || 0), tall, wide, colour, { ...o, ry: Math.atan2(-dz, dx) });
}

/** A field: a rectangle of rows, two colours turn about, the rows along x (or along z with o.alongZ). */
export function field(b, x0, x1, z0, z1, y, colours, o = {}) {
  const n = o.rows || 8;
  for (let i = 0; i < n; i++) {
    const c = colours[i % colours.length];
    if (o.alongZ) { const a = lerp(x0, x1, i / n), e = lerp(x0, x1, (i + 1) / n); b.quad([a, y, z1], [e, y, z1], [e, y, z0], [a, y, z0], c); }
    else { const a = lerp(z0, z1, i / n), e = lerp(z0, z1, (i + 1) / n); b.quad([x0, y, e], [x1, y, e], [x1, y, a], [x0, y, a], c); }
  }
}

/** Posts and two rails along a line of points; o.gap between posts, o.tall, o.colour, o.cap (a colour for the post tops), o.skip: [[x0, x1], …] left open along x. */
export function fence(b, pts, y, o = {}) {
  const gap = o.gap || 2.6, tall = o.tall || 1.05, colour = o.colour ?? L.timber, open = (x) => (o.skip || []).some(([a, e]) => x > a && x < e);
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i], c = pts[i + 1], len = Math.hypot(c[0] - a[0], c[1] - a[1]), n = Math.max(1, Math.round(len / gap));
    for (let k = 0; k <= n; k++) {
      if (k === n && i < pts.length - 2) continue;
      const x = lerp(a[0], c[0], k / n), z = lerp(a[1], c[1], k / n);
      if (open(x)) continue;
      b.box(x, y, z, 0.16, tall, 0.16, colour, { top: o.cap ?? shade(colour, 0.25) });
    }
    for (let k = 0; k < n; k++) {
      const x0 = lerp(a[0], c[0], k / n), z0 = lerp(a[1], c[1], k / n), x1 = lerp(a[0], c[0], (k + 1) / n), z1 = lerp(a[1], c[1], (k + 1) / n);
      if (open((x0 + x1) / 2)) continue;
      for (const h of o.rails || [0.42, 0.82]) beam(b, [x0, z0], [x1, z1], y + h * tall, 0.07, 0.1, o.rail ?? colour, { over: 0.1, top: o.railTop });
    }
  }
}

/** A clipped hedge along a line: a long box with a lighter top, and a few higher clumps along it so it is not a wall. */
export function hedge(b, pts, y, o = {}) {
  const tall = o.tall || 1.25, wide = o.wide || 1.1, colour = o.colour ?? L.hedge, top = o.top ?? L.hedgeTop, rnd = seeded(o.seed || 5);
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i], c = pts[i + 1], len = Math.hypot(c[0] - a[0], c[1] - a[1]);
    beam(b, a, c, y, wide, tall, colour, { top, over: wide * 0.6 });
    for (let s = 3 + rnd() * 4; s < len - 1; s += 5 + rnd() * 7) {
      const t = s / len, x = lerp(a[0], c[0], t), z = lerp(a[1], c[1], t), w = 1.3 + rnd() * 1.4, h = 0.3 + rnd() * 0.45;
      beam(b, [x - ((c[0] - a[0]) / len) * w / 2, z - ((c[1] - a[1]) / len) * w / 2], [x + ((c[0] - a[0]) / len) * w / 2, z + ((c[1] - a[1]) / len) * w / 2], y + tall - 0.05, wide * 0.8, h, colour, { top });
    }
  }
}

// ---- trees cut from a few flat faces: cheap enough to stand in rows and woods ----

/** A fir: a square trunk and three tiers of seven-sided cones; o.snow puts white on each tier's tip. */
export function fir(b, x, y, z, tall, o = {}) {
  const r = tall * 0.27, colour = o.colour ?? L.fir, lit = o.light ?? L.firLight;
  b.box(x, y, z, r * 0.3, tall * 0.2, r * 0.3, L.trunk);
  for (let k = 0; k < 3; k++) {
    const y0 = y + tall * (0.14 + k * 0.24), h = tall * (0.46 - k * 0.06), rr = r * (1 - k * 0.24);
    b.cyl(x, y0, z, rr, h, k === 2 ? lit : colour, { r2: 0, seg: 7, cap: false });
    if (o.snow) b.cyl(x, y0 + h * 0.6, z, rr * 0.42, h * 0.4, C.snow, { r2: 0, seg: 7, cap: false });
    b.cyl(x, y0, z, rr, 0.001, shade(colour, -0.25), { seg: 7, cap: true, top: shade(colour, -0.25) });
  }
}

/** A leafy tree: a trunk and a cut crown (two seven-sided cones base to base), a lighter top. */
export function crownTree(b, x, y, z, tall, o = {}) {
  const r = tall * (o.round ?? 0.3), colour = o.colour ?? L.leaf, top = o.top ?? L.leafLight, ry = o.trunk ?? 0.42;
  b.box(x, y, z, tall * 0.07, tall * ry + 0.2, tall * 0.07, L.trunk);
  const mid = y + tall * (ry + (1 - ry) * 0.42);
  b.cyl(x, y + tall * ry, z, r * 0.35, mid - y - tall * ry, shade(colour, -0.12), { r2: r, seg: 7, cap: false });
  b.cyl(x, mid, z, r, y + tall - mid, top, { r2: r * 0.18, seg: 7, cap: true, top });
}

/** A poplar: tall and narrow, a column of leaves on a short trunk. */
export function poplar(b, x, y, z, tall, o = {}) {
  const r = tall * 0.13, colour = o.colour ?? 0x6e9c4e;
  b.box(x, y, z, 0.22, tall * 0.15, 0.22, L.trunk);
  b.cyl(x, y + tall * 0.12, z, r * 0.6, tall * 0.3, shade(colour, -0.1), { r2: r, seg: 6, cap: false });
  b.cyl(x, y + tall * 0.42, z, r, tall * 0.58, colour, { r2: 0, seg: 6, cap: false });
}

// ---- the railway ----

/** The track along x at z, from x0 to x1, rails where Place.track puts them (the tram rides on them): ballast with a
 *  shoulder each side, sleepers a metre apart, two rails with bright tops, and a grass bank from the ballast down to the
 *  land at o.land (below 0 for a bank). o.bridges: [[x0, x1], …] where there is neither ballast nor bank (the track
 *  crosses on its own deck); o.cuttings: [[x0, x1], …] ballast but no bank (the walls of a cutting stand there instead). */
export function detailedTrack(b, x0, x1, z, o = {}) {
  const land = o.land ?? 0, spans = (holes) => {
    const out = [];
    let x = x0;
    for (const [a, e] of [...holes].sort((p, q) => p[0] - q[0])) { out.push([x, a]); x = e; }
    out.push([x, x1]);
    return out.filter(([a, e]) => e - a > 0.1);
  };
  for (const [a, e] of spans(o.bridges || [])) {
    for (const s of [-1, 1]) b.quad([a, 0, z + s * 2.15], [e, 0, z + s * 2.15], [e, 0.1, z + s * 1.55], [a, 0.1, z + s * 1.55], L.ballastDark);   // the ballast's shoulder
    b.quad([a, 0.1, z + 1.55], [e, 0.1, z + 1.55], [e, 0.1, z - 1.55], [a, 0.1, z - 1.55], L.ballast);
  }
  if (land < 0) for (const [a, e] of spans([...(o.bridges || []), ...(o.cuttings || [])])) for (const s of [-1, 1]) {
    const lo = shade(L.bank, -0.1);   // the bank, from the land up to the ballast's foot
    b.quad([a, land, z + s * 3.6], [e, land, z + s * 3.6], [e, 0, z + s * 2.15], [a, 0, z + s * 2.15], L.bank, { colours: [lo, lo, L.bank, L.bank] });
  }
  for (let x = x0 + 0.5; x < x1; x += 1.0) b.box(x, 0.06, z, 0.3, 0.08, 2.4, L.sleeper, { skip: "b", top: shade(L.sleeper, 0.12) });
  for (const dz of [-0.75, 0.75]) b.box((x0 + x1) / 2, 0.12, z + dz, x1 - x0, 0.1, 0.13, L.rail, { skip: "b", top: L.railTop });
}

/** A small bridge carrying the track over a stream at x, the land at `land`: stone abutments, two painted girders, a rail along each side. */
export function trackBridge(b, x, z, span, land, o = {}) {
  const colour = o.colour ?? C.teal;
  for (const s of [-1, 1]) {
    b.box(x + s * (span / 2 + 0.7), land - 0.4, z, 1.4, -land + 0.4 + 0.08, 5.2, C.stoneDark, { side: 0xa39a8c, top: C.stone });          // the abutments
    b.box(x, -0.55, z + s * 1.55, span + 1.6, 0.62, 0.34, colour, { top: shade(colour, 0.2) });                                              // the girders
    for (let k = 0; k <= 4; k++) b.box(x - span / 2 - 0.4 + k * ((span + 0.8) / 4), 0.07, z + s * 1.9, 0.09, 0.95, 0.09, colour);           // the rail along the side
    b.box(x, 0.98, z + s * 1.9, span + 1.0, 0.09, 0.11, colour);
  }
  b.box(x, -0.08, z, span + 1.6, 0.14, 3.4, 0x6a6470, { skip: "b" });   // the deck
}

/** A telegraph pole: a square post, a cross-arm, three white pots on it. */
export function pole(b, x, y, z, tall = 6.8, o = {}) {
  b.box(x, y, z, 0.22, tall, 0.22, o.colour ?? 0x6b4c36, { top: 0x8a6a50 });
  b.box(x, y + tall - 0.55, z, 0.14, 0.14, 1.7, 0x5c4130);
  for (const dz of [-0.7, 0, 0.7]) b.box(x, y + tall - 0.41 + (dz ? 0 : 0.22), z + dz, 0.11, 0.16, 0.11, C.cream, { top: 0xffffff });
}

/** A signal on the near side of the track: a white post, a red arm with a cream band, a lamp that glows. o.clear: the arm raised. */
export function signal(b, x, y, z, o = {}) {
  const tall = o.tall || 5.4, up = o.clear ? 0.55 : 0, face = o.face ?? 1;
  b.box(x, y, z, 0.7, 0.3, 0.7, C.stoneDark, { top: C.stone });
  b.box(x, y + 0.3, z, 0.2, tall, 0.2, C.cream, { side: 0xe0d6c2 });
  b.box(x, y + tall + 0.3, z, 0.3, 0.16, 0.3, C.ink);
  b.cyl(x, y + tall + 0.46, z, 0.1, 0.22, C.ink, { r2: 0, seg: 5, cap: false });
  const ay = y + tall - 0.6;
  b.quad([x + 0.12 * face, ay, z], [x + 0.12 * face, ay + 0.28, z], [x + 0.12 * face, ay + 0.28 + up, z + face * 1.25], [x + 0.12 * face, ay + up, z + face * 1.25], C.tomato, {});
  b.quad([x + 0.13 * face, ay + 0.04 + up * 0.75, z + face * 0.9], [x + 0.13 * face, ay + 0.24 + up * 0.75, z + face * 0.9], [x + 0.13 * face, ay + 0.24 + up * 0.92, z + face * 1.08], [x + 0.13 * face, ay + 0.04 + up * 0.92, z + face * 1.08], C.cream, {});
  b.box(x + 0.2 * face, ay - 0.7, z, 0.3, 0.42, 0.3, C.ink);
  b.box(x + 0.36 * face, ay - 0.62, z, 0.04, 0.24, 0.2, o.clear ? 0x8ff08a : 0xff8a6a, { glow: 1 });
  for (let k = 0; k < 6; k++) b.box(x - 0.18 * face, y + 0.5 + k * 0.6, z, 0.05, 0.05, 0.38, 0xb7ad9b);   // the ladder's rungs
}

/** A level crossing where a lane crosses the track at x: boards between and beside the rails, white gates folded back along the track. */
export function crossing(b, x, z, wide, land) {
  b.box(x, 0.02, z, wide, 0.18, 3.4, 0x9b8165, { skip: "b", top: 0xa98f72 });
  for (const s of [-1, 1]) {
    b.quad([x - wide / 2, land + 0.01, z + s * 3.6], [x + wide / 2, land + 0.01, z + s * 3.6], [x + wide / 2, 0.0, z + s * 2.15], [x - wide / 2, 0.0, z + s * 2.15], C.path);
    for (const e of [-1, 1]) {
      const px = x + e * (wide / 2 + 0.4), pz = z + s * 3.7;
      b.box(px, land, pz, 0.3, 1.9, 0.3, C.cream, { top: C.tomato });
      // the gate, swung back to lie along the track's fence
      for (const h of [0.35, 1.25]) b.box(px - e * 2.1, land + h, pz + s * 0.05, 4.2, 0.13, 0.1, C.cream);
      for (let k = 0; k < 4; k++) b.box(px - e * (0.3 + k * 1.2), land + 0.35, pz + s * 0.05, 0.09, 1.0, 0.09, C.cream);
      b.box(px - e * 2.1, land + 1.2, pz + s * 0.09, 0.62, 0.24, 0.04, C.tomato);
    }
  }
}

/** A tunnel's mouth in a stone face, along the track at x (the hill to the east, dir 1): a wall of courses, a ring of
 *  dressed stones round the opening, wing walls, a parapet with a copper coping; the dark inside. */
export function portal(b, x, z, dir, o = {}) {
  const w = o.wide || 15, tall = o.tall || 7.6, open = 4.9, high = 4.9, face = x - dir * 0.2;
  // the face, in three pieces round the opening, with a course line every 0.9 m
  for (const s of [-1, 1]) b.box(face, 0, z + s * (open / 2 + (w - open) / 4), 1.4, tall, (w - open) / 2, C.stoneDark, { side: 0xe2d9c6, glow: 0.12 });
  b.box(face, high, z, 1.4, tall - high, open, C.stoneDark, { side: 0xe2d9c6, glow: 0.12 });
  const side = (w - open - 1.5) / 2;
  for (let y = 0.9; y < tall - 0.2; y += 0.9) {
    if (y > high + 0.8) b.box(face - dir * 0.72, y, z, 0.06, 0.06, w, C.stoneDark, { skip: "b" });
    else for (const s of [-1, 1]) b.box(face - dir * 0.72, y, z + s * (open / 2 + 0.75 + side / 2), 0.06, 0.06, side, C.stoneDark, { skip: "b" });
  }
  // the ring of dressed stones round the opening, every other one darker
  const ring = [];
  for (let k = 0; k < 5; k++) ring.push([z - open / 2 - 0.35, (k + 0.5) * (high / 5)], [z + open / 2 + 0.35, (k + 0.5) * (high / 5)]);
  for (let k = 0; k < 6; k++) ring.push([z - open / 2 - 0.3 + (k + 0.5) * ((open + 0.6) / 6), high + 0.35]);
  ring.forEach(([rz, ry], k) => b.box(face - dir * 0.76, ry - 0.36, rz, 0.14, 0.72, ry > high ? (open + 0.6) / 6 - 0.08 : 0.7, k % 2 ? 0xe9e1d0 : 0xc8bfae));
  b.box(face - dir * 0.8, high + 0.2, z, 0.2, 0.75, 0.9, C.copper, { top: C.copperDark });   // the keystone
  // the parapet and its coping
  b.box(face, tall, z, 1.7, 0.5, w + 0.4, C.cream, { top: C.stone });
  b.box(face, tall + 0.5, z, 1.9, 0.24, w + 0.8, C.copper, { top: C.copperDark });
  // wing walls, stepping down to the cutting's walls
  for (const s of [-1, 1]) for (let k = 0; k < 3; k++) b.box(face - dir * (1.9 + k * 1.8), 0, z + s * (w / 2 - 0.6), 1.8, tall * (0.8 - k * 0.2), 1.2, C.stoneDark, { side: 0xd8cfbc, top: C.cream });
  b.box(x + dir * 9.4, 0.03, z, 18, high, open, 0x241f33, { glow: 2, skip: "b" });   // the dark inside
  // daylight at the far end, and a lamp each side of the mouth
  const far = x + dir * 18.2, hw = open * 0.36;
  b.quad([far, 0.2, z - dir * hw], [far, 0.2, z + dir * hw], [far, high * 0.78, z + dir * hw], [far, high * 0.78, z - dir * hw], 0xfff1c8, { glow: 2 });
  for (const s of [-1, 1]) {
    b.box(face - dir * 0.95, 3.0, z + s * (open / 2 + 1.25), 0.5, 0.12, 0.12, C.ink);
    b.box(face - dir * 1.15, 2.5, z + s * (open / 2 + 1.25), 0.36, 0.5, 0.36, C.glow, { glow: 1, top: C.ink });
  }
}

/** A lying log: a six-sided prism from a to b (points [x, y, z]), r across; its cut ends paler. */
export function log(b, a, c, r, colour = 0x8a5a3a, ends = 0xe3c08f) {
  const dx = c[0] - a[0], dy = c[1] - a[1], dz = c[2] - a[2], len = Math.hypot(dx, dy, dz), u = [dx / len, dy / len, dz / len];
  // two directions across the log
  let s = [-u[2], 0, u[0]]; const sl = Math.hypot(...s) || 1; s = s.map((v) => v / sl);
  const t = [u[1] * s[2] - u[2] * s[1], u[2] * s[0] - u[0] * s[2], u[0] * s[1] - u[1] * s[0]];
  const ring = (p) => Array.from({ length: 6 }, (_, k) => { const ang = (k / 6) * Math.PI * 2 + 0.26, cs = Math.cos(ang) * r, sn = Math.sin(ang) * r; return [p[0] + s[0] * cs + t[0] * sn, p[1] + s[1] * cs + t[1] * sn, p[2] + s[2] * cs + t[2] * sn]; });
  const A = ring(a), B = ring(c);
  for (let k = 0; k < 6; k++) { const j = (k + 1) % 6; b.quad(A[k], B[k], B[j], A[j], k % 2 ? colour : shade(colour, -0.12), {}); }
  for (const [R, p] of [[A, a], [B, c]]) for (let k = 0; k < 6; k++) tri(b, p, R[k], R[(k + 1) % 6], ends);
}
