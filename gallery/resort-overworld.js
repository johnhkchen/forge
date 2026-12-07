// The overworld the tram rolls through: farmland on a low bank, and five places the pipeline has already furnished,
// each a small landmark with edges of its own: the camp's clearing in a ring of firs, the winter yard behind its
// snowy wall with the barn, the pottery's walled yard with its kiln chimney, the joinery's timber yard and shed, the
// terrace raised on its stone wall. At the end the track runs into a cutting and under the hill to the Forge District.
//
// The ride's eye looks forward and to the north (left, as the tram runs east), so the five places all stand on that
// side; the south side is quieter farmland and the pond, for whoever turns round. The land is half a metre below the
// rails (G): the track runs on a bank. Everything here goes into the ride's one draw; only the windmill's sails and the
// kiln's smoke move, each a slot.
//
// Metres: x east, y up, z south.
import * as THREE from "three";
import { lerp } from "./resort-engine.js";
import { C } from "./resort-places.js";
import { L, seeded, shade, tri, patch, blob, curve, ribbon, beam, field, fence, hedge, fir, crownTree, poplar, detailedTrack, trackBridge, pole, signal, crossing, portal, log } from "./resort-land.js";

const G = -0.5;                          // the land, below the rails
const LANE = 108;                        // where the farm lane crosses the track
const BRIDGE = [52, 58];                 // where the track crosses the stream
const CUT = 228;                         // where the cutting to the tunnel begins
const MOUTH = 246;                       // the tunnel's mouth
const HILL = [277, 0, 30, 44, 17];       // the hill the tunnel goes under: x, z, rx, rz, tall

/** Every small painted mesh the overworld stands up (the ride loads these). */
export const OVERWORLD_MESHES = [
  "pup-tent", "campfire", "log-bench", "camp-lantern", "woodpile-summer", "camp-trunk", "tree-stump", "chuck-box",
  "stable", "sleigh", "reindeer-standing", "reindeer-eating", "reindeer-resting", "snowman", "tree-fir", "lantern-santa", "hay-bales", "woodpile",
  "pot-vase-painted", "pot-urn-three", "pot-teapot", "pot-jar-scales", "pot-gourd-painted", "pot-jar-drips", "studio-kiln", "studio-wheel", "pot-jar-speckle", "pot-jug-thick",
  "carp-figurehead", "carp-ships-wheel", "carp-barrel", "carp-capstan", "workbench", "tool-wall", "carp-chair-carved", "carp-arbor-top",
  "hot-tub", "patio-lounger", "bistro-set", "patio-table", "tree-palm", "rose-arch", "flower-bed",
  "oak", "tree-broadleaf", "tree-birch", "tree-apple", "rock-cluster", "boulder", "grass-tuft",
];

// how high a hill made by Place.hill is at (x, z): it is a half ellipsoid
const hillAt = ([hx, hz, rx, rz, h], x, z) => h * Math.sqrt(Math.max(0, 1 - ((x - hx) / rx) ** 2 - ((z - hz) / rz) ** 2));
// the cutting's walls rise from CUT to the tunnel's mouth
const wallAt = (x) => lerp(0.5, 5.6, Math.min(1, Math.max(0, (x - CUT) / (MOUTH - CUT))));

/** Build the overworld into the ride. Returns who stands where, and what moves. */
export function overworld(p) {
  const b = p.b, rnd = seeded(23);
  const put = (name, x, z, size, ry = 0, o = {}) => p.put(name, { x, z, y: o.y ?? G, ry, ...(size < 0 ? { w: -size } : { h: size }), solid: false, tint: o.tint });
  const ground = (pts, colour, o = {}) => patch(b, pts, (o.y ?? G) + (o.lift ?? 0.012), colour, o);
  const box = (x, y, z, w, h, d, colour, o) => b.box(x, y, z, w, h, d, colour, o);
  const people = [];

  // ---------------------------------------------------------------- the land, the hills, the track
  p.floor(-160, 440, -240, 240, G, C.grass);
  for (const [x, z, rx, rz, h, c] of [[-40, -160, 110, 60, 40, 0x86b97a], [95, -178, 120, 70, 52, 0x7fb07c], [230, -160, 100, 60, 38, 0x8cbd80], [20, 150, 120, 60, 36, 0x88b97e],
    [150, 165, 110, 70, 48, 0x80b27c], [-110, 20, 60, 110, 34, 0x82b47c], [360, 130, 90, 80, 30, 0x8fbf82], [372, -140, 80, 90, 36, 0x84b67c]]) p.hill(x, z, rx, rz, h, c, G);
  detailedTrack(b, -70, 252, 0, { land: G, bridges: [BRIDGE], cuttings: [[CUT, 252]] });
  trackBridge(b, (BRIDGE[0] + BRIDGE[1]) / 2, 0, 4.0, G);
  crossing(b, LANE, 0, 4.6, G);
  // lineside fences, open where the lane crosses, at the bridge and at the camp's stile
  for (const s of [-1, 1]) fence(b, [[-64, s * 3.9], [CUT, s * 3.9]], G, { gap: 2.9, tall: 1.0, colour: 0xa89070, skip: [[BRIDGE[0] - 0.6, BRIDGE[1] + 0.6], [LANE - 3, LANE + 3], ...(s < 0 ? [[24.2, 26.0]] : [])] });
  box(25.1, G, -3.9, 1.5, 0.28, 0.6, 0xa89070, { top: 0xbfa888 });   // the stile's step
  // telegraph poles along the north side, then up and over the hill (the power comes this way to the Forge)
  for (let x = -46; x < CUT - 4; x += 24) pole(b, x, G, -5.2);
  for (const [x, z] of [[236, -9], [252, -15], [268, -20], [286, -23], [304, -24]]) {
    const y = x < MOUTH ? Math.max(G, wallAt(x) - (-z - 3.1) / 3) : Math.max(G, hillAt(HILL, x, z) - 0.6);
    pole(b, x, y, z, 7.4);
  }
  signal(b, -12, G, -3.0, { clear: true, face: -1 });
  signal(b, 232, 0, -2.75, { clear: true, face: -1, tall: 4.6 });

  // ---------------------------------------------------------------- water: a stream from the hills, under the track, into the pond
  const stream = curve([[70, -118], [63, -90], [57, -64], [51, -45], [54, -30], [55.5, -16], [55, -5], [55, 4], [54, 9.5], [52.5, 12]], 5);
  ribbon(b, stream, (t) => 1.6 + t * 1.2, G + 0.03, L.water, { edge: 0x86a86a, edgeWide: 1.2 });
  ground(blob(52, 17.5, 11.5, 7.6, 13, 0.14, 2), 0x86a86a, { lift: 0.02 });
  ground(blob(52, 17.5, 10.4, 6.6, 13, 0.14, 2), L.water, { lift: 0.035, rim: L.water, mid: L.waterDeep });
  box(44.6, G, 16, 4.2, 0.42, 1.3, 0x9b7a5a, { top: 0xb08d68 });   // a jetty
  for (const [x, z] of [[43.2, 15.4], [43.2, 16.6], [46.4, 15.4], [46.4, 16.6]]) box(x, G, z, 0.16, 0.6, 0.16, 0x7a5a40);
  const reeds = (x, z, n = 5) => { for (let k = 0; k < n; k++) { const a = rnd() * 6.28, d = rnd() * 0.7; box(x + Math.cos(a) * d, G, z + Math.sin(a) * d, 0.07, 0.7 + rnd() * 0.7, 0.07, k % 2 ? L.reed : 0x8db866); } };
  for (const [x, z] of [[57.3, -8], [53.2, -12], [57.6, -21], [60.6, 13.5], [43.5, 20.5], [48, 23.6], [58.5, 21.6], [62.4, 17.6], [53.6, 6.2]]) reeds(x, z);
  crownTree(b, 59.5, G, -26, 7.5, { colour: 0x8ab65a, top: 0xa3c86e, round: 0.36 });   // a willow on the bank
  crownTree(b, 63.4, G, 21.6, 7, { colour: 0x8ab65a, top: 0xa3c86e, round: 0.36 });

  // ---------------------------------------------------------------- the countryside: fields in hedges, a lane to a farm, woods, a windmill
  // a hedge behind the places, and the fields beyond it
  hedge(b, [[-52, -35], [50.6, -35]], G, { seed: 1 }); hedge(b, [[55.8, -35], [LANE - 2.6, -35]], G, { seed: 2 }); hedge(b, [[LANE + 2.6, -35], [CUT + 6, -35]], G, { seed: 3 });
  hedge(b, [[-52, -76], [97, -76]], G, { seed: 4 }); hedge(b, [[103, -76], [250, -76]], G, { seed: 5 });
  for (const x of [-10, 20, 80, 140, 180, 220]) hedge(b, [[x, -36], [x, -75]], G, { seed: x + 9, tall: 1.1 });
  const y = G + 0.012;
  field(b, -50, -11, -74.4, -36.6, y, [L.hay, L.hayDark], { rows: 12 });
  field(b, -9, 19, -74.4, -36.6, y, [L.plough, L.ploughDark], { rows: 14, alongZ: true });
  field(b, 56.5, 79, -74.4, -36.6, y, [L.kale, L.kaleDark], { rows: 12, alongZ: true });
  field(b, LANE + 3, 139, -74.4, -36.6, y, [L.lavender, L.lavenderDark], { rows: 18, alongZ: true });
  field(b, 141, 179, -74.4, -36.6, y, [L.hay, L.hayDark], { rows: 12 });
  field(b, 181, 219, -74.4, -36.6, y, [L.plough, L.ploughDark], { rows: 18, alongZ: true });
  put("hay-bales", 32, -52, 1.3, 0.4); put("hay-bales", 41, -61, 1.3, -0.3);
  // trees along the hedges, cut from a few faces; a row of poplars between the pottery and the joinery
  for (const [x, z, t, kind] of [[-30, -35.5, 7, 0], [-10, -36, 6, 1], [12, -35.5, 7.5, 0], [20, -60, 6, 0], [80, -50, 7, 0], [96, -35.6, 6.5, 1], [128, -35.5, 7, 0], [140, -62, 6.5, 0],
    [166, -35.6, 7, 1], [180, -48, 6, 0], [205, -35.6, 7.5, 0], [220, -58, 6.8, 0], [-44, -76, 7, 0], [30, -76.5, 6.5, 1], [64, -76, 7.5, 0], [150, -76.5, 7, 0], [236, -76, 6.5, 1]]) {
    if (kind) poplar(b, x, G, z, t + 2); else crownTree(b, x, G, z, t, { colour: [0x6f9f4f, 0x7aa852, 0x669748][Math.floor(rnd() * 3)] });
  }
  for (const z of [-7.5, -13, -18.5, -24, -29.5]) poplar(b, 157.5, G, z, 9.5 + rnd() * 1.5);
  // the lane: from the crossing north to the farm, and south away over the fields
  const lane = curve([[LANE, -3.4], [LANE, -12], [106.6, -24], [108.6, -38], [105, -56], [101, -74], [98.5, -88]], 5);
  ribbon(b, lane, 3.0, G + 0.02, C.path, { edge: 0xc9d79c, edgeWide: 1.0 });
  ribbon(b, curve([[LANE, 3.4], [LANE, 10], [104, 22], [96, 34], [88, 52], [82, 80]], 5), 3.0, G + 0.02, C.path, { edge: 0xc9d79c, edgeWide: 1.0 });
  // the farm at the lane's end: a house, a barn, a round silo, trees
  box(92, G, -95, 8, 4.6, 6, C.cream, { side: 0xe8dcc6 }); b.roof(92, G + 4.6, -95, 8.8, 6.8, 2.8, C.tomato, { gable: C.cream });
  box(92, G + 4.6, -95.6, 0.8, 4, 0.8, L.brick);
  box(104, G, -97, 9, 5, 7, C.sage, { side: C.sageDeep }); b.roof(104, G + 5, -97, 9.8, 7.8, 3.2, C.copperDark, { gable: C.sage, alongZ: true });
  b.cyl(111, G, -99, 2.2, 9, C.stone, { seg: 9, top: C.teal }); b.cyl(111, G + 9, -99, 2.4, 1.6, C.teal, { r2: 0.2, seg: 9, cap: false });
  for (const [x, z] of [[84, -92], [86, -100], [116, -92]]) crownTree(b, x, G, z, 8 + rnd() * 2);
  // the windmill on its rise; its sails turn (a slot of their own)
  const MILL = [172, -96];
  p.hill(MILL[0], MILL[1], 12, 10, 3.2, 0x8cbd80, G);
  const my = G + 3.0;
  b.cyl(MILL[0], my, MILL[1], 2.6, 9.5, C.cream, { r2: 1.7, seg: 8, cap: false });
  b.cyl(MILL[0], my + 9.5, MILL[1], 2.0, 2.2, C.teal, { r2: 0.3, seg: 8, cap: false });
  box(MILL[0], my, MILL[1] + 2.4, 1.1, 2.0, 0.3, C.copperDark);
  const sails = b.slot();
  for (let k = 0; k < 4; k++) {
    const a = (k / 4) * Math.PI * 2, c = Math.cos(a), s = Math.sin(a), q = (r, w) => [c * r - s * w, s * r + c * w, 0];
    b.quad(q(0.7, -0.15), q(7.6, -0.15), q(7.6, 0.15), q(0.7, 0.15), C.copperDark, { slot: sails });
    b.quad(q(2.0, 0.15), q(7.4, 0.15), q(7.4, 1.4), q(2.0, 1.4), C.paper, { slot: sails });
  }
  b.box(0, -0.35, 0, 0.7, 0.7, 0.7, C.copper, { slot: sails, skip: "" });
  const hub = new THREE.Vector3(MILL[0], my + 8.6, MILL[1] + 2.25);
  // a wood line beyond the fields, and clumps of real trees near the places (in groups, not dots)
  for (let x = -60; x < 270; x += 5 + rnd() * 6) {
    const z = -84 - rnd() * 18, t = 6 + rnd() * 4;
    if (Math.hypot(x - MILL[0], z - MILL[1]) < 14 || Math.abs(x - 100) < 20) continue;
    if (rnd() < 0.55) fir(b, x, G, z, t + 1.5); else crownTree(b, x, G, z, t, { colour: [0x6f9f4f, 0x5f9149, 0x7aa852][Math.floor(rnd() * 3)] });
  }
  for (const [name, x, z, t, ry] of [["oak", -31, -11, 6.4, 0.3], ["tree-broadleaf", -26, -17, 5.8, 1.4], ["tree-birch", -0.5, -15, 6, 2], ["tree-birch", 2.6, -18, 5.4, 0.5],
    ["oak", 8.6, -11, 6.2, 2.4], ["tree-birch", 47.4, -9.4, 6, 1], ["tree-birch", 49.6, -14.2, 5.4, 2.2], ["oak", 102.5, -30, 6.6, 0.8], ["tree-broadleaf", 98.5, -33, 5.6, 2.4],
    ["tree-apple", 201.5, -10, 4, 0.2], ["tree-apple", 202.5, -16, 3.8, 1.9], ["tree-apple", 200.5, -22, 4.1, 3.3],
    ["oak", -20, 14, 6.4, 1], ["tree-broadleaf", -14, 20, 5.6, 2], ["oak", 24, 16, 6, 0.4], ["tree-broadleaf", 30, 22, 5.4, 2.6],
    ["oak", 150, 14, 6.2, 2.2], ["tree-broadleaf", 156, 19, 5.8, 0.9], ["oak", 196, 13, 6.4, 1.2]]) put(name, x, z, t, ry);
  put("rock-cluster", 13.4, -6.4, 1.1, 0.4); put("boulder", 61.6, -7.4, 1.4, 1.2); put("grass-tuft", 58.6, -10.5, 0.7, 0.3); put("grass-tuft", 51.8, 9.4, 0.7, 2);
  // the south side, for whoever turns round: hedged fields
  hedge(b, [[-52, 30], [LANE - 6, 30]], G, { seed: 11 }); hedge(b, [[LANE + 1, 30], [CUT, 30]], G, { seed: 12 });
  field(b, -46, 34, 7, 29, y, [L.hay, L.hayDark], { rows: 10 });
  field(b, 118, 190, 7, 29, y, [L.kale, L.kaleDark], { rows: 26, alongZ: true });
  for (const x of [36, 116, 192]) hedge(b, [[x, 6], [x, 29.5]], G, { seed: x, tall: 1.0 });
  for (let i = 0; i < 6; i++) for (let k = 0; k < 3; k++) {   // an orchard in rows
    const x = 68 + i * 5.2 + (k % 2) * 2.6, z = 9 + k * 5.4;
    crownTree(b, x, G, z, 3.6 + rnd() * 0.8, { colour: 0x77a650, top: 0x8dba5e, round: 0.42, trunk: 0.38 });
    for (let a = 0; a < 3; a++) box(x + Math.cos(a * 2.1 + i) * 0.9, G + 2.3 + a * 0.25, z + Math.sin(a * 2.1 + i) * 0.9, 0.24, 0.24, 0.24, C.tomato);
  }
  put("hay-bales", 12, 17, 1.3, 0.2);

  // ---------------------------------------------------------------- the start: a platelayers' hut and the signal by the line
  box(-5, G, -8, 3.2, 2.4, 2.4, C.cream, { side: 0xe6dcc8 }); b.roof(-5, G + 2.4, -8, 3.8, 3.0, 1.1, C.sage, { gable: C.cream });
  b.quad([-5.6, G, -6.78], [-4.4, G, -6.78], [-4.4, G + 1.9, -6.78], [-5.6, G + 1.9, -6.78], C.copper, {});
  box(-3.8, G, -7.6, 0.5, 3.3, 0.5, L.brick, { top: C.ink });
  box(-7.6, G, -7.2, 1.6, 0.5, 0.8, 0x8a6a50, { top: 0xa07c5c });   // a bench by it

  // ---------------------------------------------------------------- the camp: a clearing in a ring of firs
  ground(blob(31, -14, 12, 8, 14, 0.16, 1), L.earth, { rim: 0xcabc8f, mid: 0xc3ad80 });
  ground(blob(30, -12.4, 3.3, 2.6, 9, 0.1, 6), L.earthDark, { lift: 0.022 });
  ribbon(b, curve([[25.1, -4.2], [26.2, -6.2], [28.2, -8.6], [29.2, -10]], 3), 1.3, G + 0.018, L.earth);
  for (let k = 0; k < 9; k++) { const a = (k / 9) * Math.PI * 2; box(30 + Math.cos(a) * 1.25, G, -12 + Math.sin(a) * 1.0, 0.42, 0.26, 0.36, k % 2 ? 0x9d978e : 0xb7b0a5, { ry: a }); }
  for (const [name, x, z, size, ry] of [["pup-tent", 24.6, -16, 2.1, 0.5], ["pup-tent", 36.4, -18, 2.1, -0.4], ["campfire", 30, -12, 0.8, 0], ["log-bench", 27.4, -10.2, -2.2, 0.2],
    ["log-bench", 32.8, -10.0, -2.2, -0.3], ["camp-lantern", 23.6, -11.2, 0.7, 0], ["woodpile-summer", 40.6, -13.4, 1.2, 1.3], ["camp-trunk", 37.6, -11.2, 0.8, 0.4],
    ["chuck-box", 21.6, -13.6, 1.2, 0.6], ["tree-stump", 42.2, -9.2, 0.7, 0]]) put(name, x, z, size, ry);
  for (const [x, z, t] of [[22, -23.6, 9], [31, -26, 10.5], [40, -24, 8.8], [45.4, -17.4, 8]]) fir(b, x, G, z, t, { colour: 0x2b6347 });
  for (let k = 0; k < 15; k++) {   // the ring of firs behind and beside the clearing
    const a = Math.PI * (0.92 + (k / 14) * 1.16), r = 1.12 + rnd() * 0.22, x = 31 + Math.cos(a) * 16 * r, z = -14 + Math.sin(a) * 11.5 * r;
    if (z > -6) continue;
    fir(b, x, G, z, 6 + rnd() * 3.5);
  }
  people.push(["troll", 28.6, G, -13.6, -0.6]);

  // ---------------------------------------------------------------- the winter yard: snow behind a low wall, the barn, the paddock
  ground(blob(84, -17.5, 20, 11.5, 16, 0.1, 4), C.snow, { rim: L.snowShade, mid: 0xfbfdff, lift: 0.03 });
  for (const [x, z, rx, rz, h] of [[69.6, -25, 3.6, 2.2, 1.1], [99.4, -26, 3.2, 2, 1.0], [66.8, -14, 2.4, 2.8, 0.8], [102.6, -15, 2.0, 2.6, 0.7]]) p.hill(x, z, rx, rz, h, C.snow, G);   // drifts
  // the wall along the front: stones capped with snow, a gateway at the lane end
  for (let x = 66.5; x < 98; x += 2.2) box(x + 1.1, G, -6.6 - Math.sin(x) * 0.08, 2.24, 0.85 + (Math.floor(x) % 3) * 0.06, 0.7, 0xa8a196, { top: C.snow, side: 0x958e83 });
  for (const x of [98.6, 102.2]) { box(x, G, -6.6, 0.8, 1.5, 0.8, 0x958e83, { top: C.snow }); }
  ribbon(b, curve([[100.4, -5.4], [99, -8.6], [92, -11], [84, -11.6], [78.4, -11]], 4), 0.18, G + 0.045, 0xcfd9e4);   // the sleigh's runners in the snow
  ribbon(b, curve([[100.4, -4.4], [100.2, -8], [93, -10.2], [84.2, -10.6], [78.4, -10.1]], 4), 0.18, G + 0.045, 0xcfd9e4);
  ribbon(b, curve([[LANE, -6], [104.5, -6.2], [100.4, -6.6]], 2), 2.2, G + 0.02, C.path);
  // the barn: plank walls, a big door with braces, a loft door in the gable, snow on the roof
  const BX = 88, BZ = -26, bw = 10, bd = 8, bh = 4.4;
  box(BX, G, BZ, bw, bh, bd, L.barn, { side: L.barnDark });
  for (let x = BX - bw / 2 + 0.45; x < BX + bw / 2; x += 0.9) box(x, G, BZ + bd / 2 + 0.03, 0.12, bh, 0.06, L.barnDark, { skip: "b" });
  box(BX, G, BZ + bd / 2 + 0.06, 3.4, 3.1, 0.1, 0x5e2c20);
  box(BX, G + 3.1, BZ + bd / 2 + 0.08, 3.9, 0.24, 0.14, C.cream); for (const s of [-1, 1]) box(BX + s * 1.82, G, BZ + bd / 2 + 0.08, 0.24, 3.1, 0.14, C.cream);
  const zf = BZ + bd / 2 + 0.13;
  p.plank([BX - 1.6, G + 0.2, zf], [BX + 1.6, G + 2.8, zf], 0.2, C.cream); p.plank([BX - 1.6, G + 2.8, zf], [BX + 1.6, G + 0.2, zf], 0.2, C.cream);
  b.roof(BX, G + bh, BZ, bw + 1.0, bd + 0.6, 3.6, C.snow, { gable: L.barn, alongZ: true, glow: 0.3 });
  box(BX, G + bh + 0.5, BZ + bd / 2 + 0.36, 1.5, 1.4, 0.1, 0x5e2c20);
  box(BX, G + bh + 1.9, BZ + bd / 2 + 0.36, 1.8, 0.2, 0.14, C.cream);
  box(BX, G + bh + 2.3, BZ + bd / 2 + 0.5, 0.18, 0.18, 1.2, C.copperDark);   // the hoist beam
  for (const [name, x, z, size, ry] of [["stable", 74.4, -20.6, 3.4, 0], ["sleigh", 77.6, -10.6, 2.0, 0.3], ["reindeer-standing", 82.6, -11.4, 2.1, -0.6], ["reindeer-eating", 91.2, -13.6, 1.9, 0.5],
    ["reindeer-resting", 95.6, -17.2, 1.3, 2.4], ["snowman", 70.8, -11.4, 2.2, -0.5], ["lantern-santa", 97.4, -7.8, 1.5, 0], ["hay-bales", 92.6, -16.4, 1.4, 0.4], ["woodpile", 80.6, -21.4, 1.3, 0],
    ["tree-fir", 67.6, -30, 8.4, 0], ["tree-fir", 76, -33, 9.6, 1], ["tree-fir", 99.5, -31.5, 8.6, 2], ["tree-fir", 104, -23, 7.2, 3]]) put(name, x, z, size, ry);
  for (const [x, z, t] of [[63, -24, 7], [71.5, -33.5, 8], [82, -33.8, 7.4], [94, -33.6, 8.6], [62.4, -18, 6], [107, -30, 7.6]]) fir(b, x, G, z, t, { snow: true });
  people.push(["santa", 85, G, -13.6, -0.5]);

  // ---------------------------------------------------------------- the pottery: a walled yard, tiled; the kiln shed and its chimney; racks of pots drying
  const P0 = 116, P1 = 154, PZ0 = -24, PZ1 = -6.2;
  b.quad([P0, G + 0.03, PZ1], [P1, G + 0.03, PZ1], [P1, G + 0.03, PZ0], [P0, G + 0.03, PZ0], 0xeadcc0);
  for (let x = P0 + 2; x < P1 - 0.5; x += 2) b.quad([x - 0.05, G + 0.04, PZ1], [x + 0.05, G + 0.04, PZ1], [x + 0.05, G + 0.04, PZ0], [x - 0.05, G + 0.04, PZ0], 0xd6c4a2);
  for (let z = PZ0 + 2; z < PZ1 - 0.5; z += 2) b.quad([P0, G + 0.04, z + 0.05], [P1, G + 0.04, z + 0.05], [P1, G + 0.04, z - 0.05], [P0, G + 0.04, z - 0.05], 0xd6c4a2);
  const wall = (a, c) => { beam(b, a, c, G, 0.5, 1.0, L.brick, { top: C.cream, side: L.brickDark, over: 0.5 }); };
  wall([P0, PZ1], [P1, PZ1]); wall([P1, PZ1], [P1, PZ0]); wall([P1, PZ0], [P0, PZ0]); wall([P0, PZ0], [P0, -16.6]); wall([P0, -11.4], [P0, PZ1]);
  for (const [x, z] of [[P0, PZ1], [P1, PZ1], [P1, PZ0], [P0, PZ0], [128.6, PZ1], [141.3, PZ1], [P1, -15]]) box(x, G, z, 0.8, 1.3, 0.8, L.brickDark, { top: C.cream });
  for (const z of [-16.6, -11.4]) {   // the gateway: tall piers with a pot on each
    box(P0, G, z, 1.0, 2.1, 1.0, L.brick, { top: C.cream, side: L.brickDark });
    b.cyl(P0, G + 2.1, z, 0.34, 0.5, C.teal, { r2: 0.44, seg: 7 }); b.cyl(P0, G + 2.6, z, 0.44, 0.16, C.teal, { r2: 0.3, seg: 7, top: 0x16524f });
  }
  ribbon(b, curve([[LANE + 1.2, -14], [112, -14], [P0 - 0.4, -14]], 2), 3.2, G + 0.02, C.path);
  // the kiln shed: four posts and a tiled roof over the kiln, and its tall chimney
  for (const [x, z] of [[119.2, -22.8], [127.4, -22.8], [119.2, -17.2], [127.4, -17.2]]) box(x, G, z, 0.3, 3.4, 0.3, C.copperDark);
  b.roof(123.3, G + 3.4, -20, 9.6, 6.8, 1.6, 0xb5583c, { gable: C.copperDark });
  box(128.6, G, -23.2, 1.4, 9.6, 1.4, L.brick, { side: L.brickDark, top: C.ink });
  box(128.6, G + 7.4, -23.2, 1.6, 0.3, 1.6, C.cream); box(128.6, G + 9.6, -23.2, 1.6, 0.3, 1.6, L.brickDark);
  // racks of drying pots: plank shelves on posts, small pots in the house colours
  const POTS = [0xc0704f, C.cream, C.teal, 0xd9a36a, C.sage, 0xb5583c];
  for (const [x0, z] of [[132, -8.6], [138.6, -8.6], [145.2, -8.6]]) {
    for (const dx of [0, 4.6]) box(x0 + dx, G, z, 0.16, 2.2, 0.7, C.copperDark);
    for (const h of [0.5, 1.15, 1.8]) {
      box(x0 + 2.3, G + h, z, 4.8, 0.07, 0.75, 0xb48a5e);
      for (let k = 0; k < 5; k++) { const r = 0.14 + rnd() * 0.08, t = 0.3 + rnd() * 0.2, c = POTS[Math.floor(rnd() * POTS.length)]; b.cyl(x0 + 0.5 + k * 0.9, G + h + 0.07, z, r, t, c, { r2: r * 0.62, seg: 6 }); }
    }
  }
  for (const [name, x, z, size, ry] of [["studio-kiln", 123.3, -20.4, 3.0, 0], ["studio-wheel", 121, -9.4, 1.7, 0.5], ["pot-vase-painted", 137, -19.6, 6.2, 0.4], ["pot-urn-three", 146.4, -20.4, 5.2, 0],
    ["pot-teapot", 131.8, -15.6, 3.4, -0.7], ["pot-jar-scales", 151, -18.6, 4.6, 0.3], ["pot-jug-thick", 151.4, -11.4, 3.6, 0.9], ["pot-gourd-painted", 125, -12.4, 2.4, 0],
    ["pot-jar-drips", 141.6, -14.6, 2.2, 1], ["pot-jar-speckle", 127.4, -8.8, 1.8, 0.2]]) put(name, x, z, size, ry);
  // smoke from the chimney: three puffs that rise and fade, each a slot
  const puffs = [0, 1, 2].map(() => b.slot());
  for (const slot of puffs) b.box(0, -0.5, 0, 1, 1, 1, 0xeef0f2, { slot, skip: "", glow: 0.35 });
  const flue = new THREE.Vector3(128.6, G + 9.9, -23.2);

  // ---------------------------------------------------------------- the joinery: a timber yard, a lean-to shed, stacks of boards, logs
  const J0 = 161, J1 = 199, JZ0 = -27, JZ1 = -6.4;
  b.quad([J0, G + 0.025, JZ1], [J1, G + 0.025, JZ1], [J1, G + 0.025, JZ0], [J0, G + 0.025, JZ0], 0xdcc69c);
  for (const [a, c] of [[[J0, JZ1], [J1, JZ1]], [[J1, JZ1], [J1, JZ0]], [[J0, JZ0], [J0, JZ1]]]) beam(b, a, c, G, 0.2, 0.16, L.timberDark, { over: 0.2 });
  // a picket fence along the front, the gateway under the carved arbour top
  for (let x = J0 + 0.2; x < J1; x += 0.42) if (x < 176.2 || x > 180.6) box(x, G, JZ1 + 0.1, 0.12, 1.0, 0.06, C.cream, { skip: "b" });
  for (const h of [0.3, 0.75]) for (const [a, c] of [[J0, 176.2], [180.6, J1]]) box((a + c) / 2, G + h, JZ1 + 0.16, c - a, 0.1, 0.05, C.cream);
  for (const x of [176.4, 180.4]) box(x, G, JZ1, 0.36, 2.9, 0.36, C.copperDark, { top: C.copper });
  put("carp-arbor-top", 178.4, JZ1, -4.4, 0, { y: G + 2.6 });
  // the shed: a back wall of boards, posts, a roof of copper sheets sloping to the front
  box(173, G, -26.2, 22, 4.6, 0.4, L.timber, { side: L.timberDark });
  for (let x = 162.4; x < 184; x += 0.8) box(x, G, -25.98, 0.1, 4.6, 0.06, L.timberDark, { skip: "b" });
  for (let x = 162.2; x < 184.5; x += 5.4) box(x, G, -19.6, 0.32, 3.4, 0.32, C.copperDark);
  for (let k = 0; k < 12; k++) {
    const x0 = 161.6 + k * (22.8 / 12), x1 = x0 + 22.8 / 12;
    b.quad([x0, G + 3.4, -19.0], [x1, G + 3.4, -19.0], [x1, G + 4.8, -26.6], [x0, G + 4.8, -26.6], k % 2 ? C.copper : shade(C.copper, -0.1), {});
  }
  // stacks of boards drying, with sticks between the layers
  const stack = (x, z, long, wide, layers, ry = 0) => {
    const cs = Math.cos(ry), sn = Math.sin(ry);
    for (let k = 0; k < layers; k++) {
      const y0 = G + 0.16 + k * 0.3;
      box(x, y0, z, long, 0.2, wide, k % 2 ? 0xd8b384 : 0xc9a172, { ry, top: 0xe6c79c });
      for (const t of [-0.42, 0, 0.42]) box(x + cs * t * long, y0 + 0.2, z - sn * t * long, 0.14, 0.1, wide + 0.1, 0x8c6f52, { ry });
    }
    for (const t of [-0.42, 0, 0.42]) box(x + cs * t * long, G, z - sn * t * long, 0.24, 0.16, wide + 0.2, 0x6f5a4a, { ry });
  };
  stack(189, -11.6, 6, 1.6, 6); stack(189.4, -15.8, 6, 1.6, 4); stack(194.6, -21.2, 5, 1.4, 7, Math.PI / 2);
  // a pile of logs, cut ends out
  for (const [row, n] of [[0, 4], [1, 3], [2, 2]]) for (let k = 0; k < n; k++) {
    const z = -10.2 - (k - (n - 1) / 2) * 0.72, yy = G + 0.34 + row * 0.6;
    log(b, [163.2, yy, z], [168.6, yy, z], 0.36, 0x8a5a3a, 0xe3c08f);
  }
  // a sawhorse with a board across it
  for (const x of [170.6, 173.4]) { for (const s of [-1, 1]) p.plank([x, G, -13.2 + s * 0.4], [x, G + 0.9, -13.2], 0.12, L.timberDark); }
  box(172, G + 0.9, -13.2, 4.2, 0.08, 0.5, 0xd8b384);
  for (const [name, x, z, size, ry] of [["tool-wall", 168.6, -25.6, 3.0, 0], ["workbench", 168.8, -23.4, 1.4, 0], ["carp-chair-carved", 175.6, -22.6, 2.0, 0.4], ["carp-capstan", 180.6, -22.8, 2.4, 0],
    ["carp-figurehead", 185.4, -16.6, 6.6, -0.5], ["carp-ships-wheel", 195.8, -10.6, 5.0, -1.2], ["carp-barrel", 164, -16.4, 1.5, 0], ["carp-barrel", 165.6, -17.2, 1.5, 1]]) put(name, x, z, size, ry);
  box(185.4, G, -16.6, 2.6, 0.4, 2.2, 0x8c6f52, { top: 0xa98a68 });   // the figurehead's block
  people.push(["pirate-deckhand", 178.6, G, -13.4, -0.5]);

  // ---------------------------------------------------------------- the terrace: raised on a stone wall, paved, a pergola, palms in planters
  const T0 = 205, T1 = 229.5, TZ0 = -21.5, TZ1 = -7.5, TY = G + 0.75;
  box((T0 + T1) / 2, G, (TZ0 + TZ1) / 2, T1 - T0, 0.75, TZ1 - TZ0, C.stone, { top: C.cream, side: C.stoneDark });
  for (let x = T0 + 1.2; x < T1; x += 2.4) box(x, G, TZ1 + 0.02, 0.06, 0.75, 0.04, C.stoneDark, { skip: "b" });   // joints in the wall
  const inset = (k, c) => b.quad([T0 + k, TY + 0.01, TZ1 - k], [T1 - k, TY + 0.01, TZ1 - k], [T1 - k, TY + 0.01, TZ0 + k], [T0 + k, TY + 0.01, TZ0 + k], c);
  inset(0.7, C.sage); inset(1.1, C.cream);
  // steps down to the grass at the front
  for (let k = 0; k < 3; k++) box(214, G, TZ1 + 0.45 + k * 0.45, 4.0, 0.75 - (k + 1) * 0.25, 0.45, C.stone, { top: C.cream, side: C.stoneDark });
  ribbon(b, curve([[214, TZ1 + 1.6], [213.2, -5.2], [211.4, -4.4]], 2), 2.2, G + 0.02, C.path);
  // a balustrade along the edges: posts and a copper rail
  const rail = (a, c) => {
    const n = Math.round(Math.hypot(c[0] - a[0], c[1] - a[1]) / 1.2);
    for (let k = 0; k <= n; k++) box(lerp(a[0], c[0], k / n), TY, lerp(a[1], c[1], k / n), 0.14, 0.8, 0.14, C.cream);
    beam(b, a, c, TY + 0.8, 0.18, 0.1, C.copper, { over: 0.2 });
  };
  rail([T0 + 0.3, TZ1 + 0.25], [211.8, TZ1 + 0.25]); rail([216.2, TZ1 + 0.25], [T1 - 0.3, TZ1 + 0.25]); rail([T0 + 0.3, TZ1 + 0.25], [T0 + 0.3, TZ0 + 0.3]); rail([T1 - 0.3, TZ1 + 0.25], [T1 - 0.3, TZ0 + 0.3]);
  // the pergola over the west half
  for (const x of [207, 212.5, 218]) for (const z of [-9.4, -19.4]) box(x, TY, z, 0.3, 3.0, 0.3, C.cream, { side: 0xe6dcc8 });
  for (const z of [-9.4, -19.4]) box(212.5, TY + 3.0, z, 12.2, 0.26, 0.24, C.copper, { top: C.copperDark });
  for (let x = 206.6; x < 218.6; x += 1.0) box(x, TY + 3.26, -14.4, 0.12, 0.18, 11, C.copperDark);
  // the east half: the hot tub in a timber surround, planters with palms
  box(224.4, TY, -16.6, 4.4, 0.45, 4.4, 0x9b7356, { top: 0xb08664 });
  for (const [x, z] of [[207, -20.4], [228.4, -20.4], [228.4, -9]]) box(x, TY, z, 1.3, 0.8, 1.3, L.brick, { top: 0x6f5a4a, side: L.brickDark });
  for (const [name, x, z, size, ry] of [["hot-tub", 224.4, -16.6, 1.35, 0], ["patio-lounger", 209.4, -12.2, -2.2, 0.4], ["patio-lounger", 215.4, -12.4, -2.2, -0.5], ["bistro-set", 223.6, -10.4, 1.4, 0],
    ["patio-table", 212.4, -17.2, 1.2, 0], ["tree-palm", 207, -20.4, 7, 0], ["tree-palm", 228.4, -20.4, 8, 1], ["tree-palm", 228.4, -9, 6.4, 2], ["rose-arch", 214, -8.6, 3, 0]]) put(name, x, z, size, ry, { y: TY + (name === "tree-palm" ? 0.8 : 0) });
  put("flower-bed", 209.4, -6.3, -2.6, 0); put("flower-bed", 219.2, -6.3, -2.6, 0);
  people.push(["lizardkin", 219.6, TY, -13.6, -0.5]);

  // ---------------------------------------------------------------- the cutting and the tunnel: stone walls rising to the hill's mouth
  for (let x = CUT; x < MOUTH - 0.4; x += 2) {
    const x1 = Math.min(MOUTH - 0.4, x + 2), h0 = wallAt(x), h1 = wallAt(x1);
    for (const s of [-1, 1]) {
      const zi = s * 2.45, zo = s * 3.05, out0 = s * (3.05 + 3 * (h0 - G)), out1 = s * (3.05 + 3 * (h1 - G)), lip = zi - s * 0.12;
      b.quad([x, 0, zi], [x1, 0, zi], [x1, h1, zi], [x, h0, zi], C.stone, { colours: [C.stoneDark, C.stoneDark, C.stone, C.stone] });   // the wall's face
      b.quad([x, h0, lip], [x1, h1, lip], [x1, h1, zo], [x, h0, zo], C.cream);                                                           // its coping
      b.quad([x, h0 - 0.22, lip], [x1, h1 - 0.22, lip], [x1, h1, lip], [x, h0, lip], 0xe6dcc8);
      b.quad([x, h0, zo], [x1, h1, zo], [x1, G, out1], [x, G, out0], shade(L.bank, -0.03));                                              // the grass bank behind, falling away
      for (let yc = 0.8; yc < h1 - 0.35; yc += 0.8) {   // courses of stone
        const xa = Math.max(x, CUT + ((yc + 0.35 - 0.5) / 5.1) * (MOUTH - CUT));
        if (xa < x1) b.quad([xa, yc, zi - s * 0.02], [x1, yc, zi - s * 0.02], [x1, yc + 0.06, zi - s * 0.02], [xa, yc + 0.06, zi - s * 0.02], C.stoneDark);
      }
    }
  }
  for (const s of [-1, 1]) for (let x = CUT + 5; x < MOUTH - 2; x += 5) poplar(b, x, wallAt(x) - 0.6, s * 5.6, 6.5);
  portal(b, MOUTH, 0, 1, { wide: 15, tall: 7.6 });
  p.hill(...HILL, 0x86b97a, 0);
  p.hill(320, 30, 40, 40, 22, 0x7fb07c, G);
  p.hill(338, -70, 44, 36, 26, 0x7aab78, G);
  // the hill's crown of firs, and a lookout of stone on its north shoulder
  for (let k = 0; k < 12; k++) {
    const x = HILL[0] - 18 + rnd() * 36, z = -30 + rnd() * 52;
    const h0 = hillAt(HILL, x, z);
    if (h0 < 6 || (Math.abs(z) < 9 && x < HILL[0])) continue;
    fir(b, x, h0 - 0.6, z, 6 + rnd() * 3);
  }
  // beyond the hill's north shoulder, low on the far side: the roof of the Forge itself, its glass lit
  const FX = 308, FZ = -46, FH = 7;
  box(FX, G, FZ, 18, FH, 22, C.cream, { side: 0xe8dcc6 });
  box(FX - 9.1, G + 2.6, FZ, 0.3, 0.3, 22.4, C.teal);
  for (let k = 0; k < 6; k++) for (const yy of [0.9, 3.6]) b.quad([FX - 9.06, G + yy, FZ - 9 + k * 3.6], [FX - 9.06, G + yy, FZ - 7.4 + k * 3.6], [FX - 9.06, G + yy + 1.6, FZ - 7.4 + k * 3.6], [FX - 9.06, G + yy + 1.6, FZ - 9 + k * 3.6], 0xffe2a6, { glow: 0.9 });
  for (let k = 0; k < 4; k++) {
    const x0 = FX - 9 + k * 4.5, x1 = x0 + 4.5;
    b.quad([x0, G + FH, FZ + 11], [x0, G + FH, FZ - 11], [x0, G + FH + 2.4, FZ - 11], [x0, G + FH + 2.4, FZ + 11], 0xffedb8, { glow: 0.85 });
    b.quad([x0, G + FH + 2.4, FZ - 11], [x1, G + FH, FZ - 11], [x1, G + FH, FZ + 11], [x0, G + FH + 2.4, FZ + 11], C.teal, {});
  }

  return {
    people,
    /** The sails turn and the kiln smokes. */
    turn(world, t) {
      world.place(sails, new THREE.Matrix4().makeTranslation(hub.x, hub.y, hub.z).multiply(new THREE.Matrix4().makeRotationZ(-t * 0.55)));
      puffs.forEach((slot, i) => {
        const k = (t * 0.16 + i / 3) % 1, s = 0.5 + k * 1.3;
        world.place(slot, new THREE.Matrix4().compose(new THREE.Vector3(flue.x + k * 2.2, flue.y + k * 5, flue.z - k * 0.8), new THREE.Quaternion().setFromEuler(new THREE.Euler(k, k * 2, 0)), new THREE.Vector3(s, s * (1 - k * 0.6), s)));
      });
    },
  };
}
