// The resort's shared catalogue, and the showroom furnished from it. Free.
//
//   node scripts/catalogue/build.mjs [--rooms <git ref>]     writes catalogue/resort.json and cottage/levels/showroom.json
//
// One catalogue for every place a guest stays: the inn rooms and bungalows of the rooms page (the needs engine,
// gallery/rooms-data.js on the rooms branch) and the cottage levels (gallery/cottage.js). It is made here from two
// halves: what a piece DOES, which is the needs engine's own CATALOGUE read from its branch word for word (footprint,
// price, and the effect fields the engine scores: bed, seat, lamp, storage, luggage, surface, mount, flat, outdoor...);
// and what it LOOKS like (height, mesh, the part that glows, the colourways), which is the table below. A kind the
// engine does not have yet is written in the engine's own shape, so the engine can score it the day it reads this file.
//
// The showroom is the rooms page's own Room 7 and Fern Bungalow, furnished with the engine's own answer layouts for
// two guests, and stood in a level the cottage page draws.
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const args = process.argv.slice(2);
const REF = args.includes("--rooms") ? args[args.indexOf("--rooms") + 1] : "HEAD";   // the rooms engine now lives on main

// the engine's data, from its own branch, untouched
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "rooms-"));
fs.writeFileSync(path.join(tmp, "rooms-data.mjs"), execFileSync("git", ["-C", REPO, "show", `${REF}:gallery/rooms-data.js`]));
const rooms = await import(pathToFileURL(path.join(tmp, "rooms-data.mjs")).href);
const commit = execFileSync("git", ["-C", REPO, "rev-parse", "--short", REF]).toString().trim();

// ---------- how each piece looks ----------
// h: height. mesh: cottage/meshes/<mesh>.glb. hang: how high a wall piece's foot hangs. drawn: the size it is drawn at
// where that is not the floor it takes (a squat toy lamp is wider than its footprint). glow: the part that lights, a box
// in the piece's own 0..1 space (u0, v0, h0, u1, v1, h1). ways: false for a piece whose colours are its own (a fern stays green).
const GLOW = { shade: { box: [0.1, 0.1, 0.5, 0.9, 0.9, 1] } };
const LOOKS = {
  "bed-single": { h: 0.85, mesh: "bed-single" },
  "bed-double": { h: 0.9, mesh: "bed-double" },
  "bed-long": { h: 0.95, mesh: "bed-double" },   // the double bed's mesh, drawn longer
  "bed-child": { h: 0.65, mesh: "bed-child" },
  bedside: { h: 0.55, mesh: "bedside-table" },
  "lamp-bedside": { h: 0.4, mesh: "lamp-bedside", drawn: { w: 0.3, h: 0.4 }, glow: GLOW.shade },
  "lamp-desk": { h: 0.42, mesh: "lamp-desk", drawn: { w: 0.3, h: 0.42 }, glow: GLOW.shade },
  "lamp-floor": { h: 1.2, mesh: "resort-floor-lamp", drawn: { w: 0.5, h: 1.3 }, glow: { box: [0.05, 0.05, 0.68, 0.95, 0.95, 1] } },
  "lamp-wall": { h: 0.3, mesh: "lamp-wall", hang: 1.5, drawn: { w: 0.3, h: 0.32 }, glow: GLOW.shade },
  "night-light": { h: 0.16, mesh: "night-light", hang: 0.3, drawn: { w: 0.14, h: 0.16 }, glow: { box: [0, 0, 0.3, 1, 1, 1] } },
  desk: { h: 0.75, mesh: "desk" },
  "chair-desk": { h: 0.85, mesh: "chair-desk" },
  armchair: { h: 1.0, mesh: "armchair" },
  rack: { h: 0.8, mesh: "luggage-rack" },
  bench: { h: 0.5, mesh: "bench" },
  wardrobe: { h: 1.9, mesh: "wardrobe" },
  dresser: { h: 0.95, mesh: "resort-dresser" },
  hooks: { h: 0.55, mesh: "coat-hooks", hang: 1.25 },
  blackout: { authored: "curtain" },
  sheer: { authored: "curtain" },
  rug: { h: 0.03, authored: "rug" },
  mirror: { h: 1.5, mesh: "mirror" },
  screen: { h: 1.7, authored: "screen" },   // three thin panels: TRELLIS tears them, so the page makes it of simple shapes
  picture: { h: 0.45, mesh: "framed-print", hang: 1.35 },
  "door-seal": {},
  "outlet-covers": {},
  plant: { h: 0.6, mesh: "plant", ways: ["wood"] },
  flowers: { h: 0.3, mesh: "flowers" },
  fan: { h: 1.1, mesh: "fan" },
  blanket: { h: 0.14, mesh: "blanket" },
  kettle: { h: 0.22, mesh: "tea-tray" },
  clock: { h: 0.16, mesh: "clock", drawn: { w: 0.16, h: 0.16 } },
  "patio-chair": { h: 0.85, mesh: "patio-chair" },
  "patio-table": { h: 0.55, mesh: "patio-table" },
};

// ---------- pieces the engine does not have yet, in its own shape ----------
const NEW = {
  sofa: { name: "Two-seat sofa", group: "Sit and work", w: 1.5, d: 0.875, price: 189, vis: 1.3, soft: true, seat: { comfort: 0.9, arms: true }, motifable: true, look: { h: 0.85, mesh: "sofa" } },
  daybed: { name: "Daybed", group: "Beds", w: 2, d: 0.875, price: 219, vis: 1.3, soft: true, bed: { sleeps: 1, len: 1.9, comfort: 0.7 }, seat: { comfort: 0.85 }, motifable: true, look: { h: 0.75, mesh: "resort-daybed" } },
  "towel-rack": { name: "Towel rack", group: "Luggage and clothes", w: 0.75, d: 0.375, price: 29, vis: 0.5, outdoor: "both", look: { h: 0.9, mesh: "towel-rack" } },
  "patio-lounger": { name: "Sun lounger", group: "Patio", w: 0.75, d: 1.875, price: 85, vis: 1, outdoor: "only", soft: true, seat: { comfort: 0.95 }, motifable: true, look: { h: 0.7, mesh: "patio-lounger" } },
  "bistro-set": { name: "Bistro table and two chairs", group: "Patio", w: 1.375, d: 0.75, price: 95, vis: 1, outdoor: "only", surface: true, seat: { comfort: 0.6 }, look: { h: 0.8, mesh: "bistro-set" } },
  "planter-tall": { name: "Tall hedge planter", group: "Patio", w: 1.25, d: 0.375, price: 65, vis: 1, outdoor: "only", tall: true, look: { h: 1.4, mesh: "planter-tall", ways: ["wood"] } },
  lantern: { name: "Patio lantern", group: "Patio", w: 0.375, d: 0.375, price: 22, vis: 0.5, outdoor: "only", lamp: { lux: 60, range: 2, small: true }, look: { h: 0.5, mesh: "lantern", glow: { box: [0.1, 0.1, 0.2, 0.9, 0.9, 0.65] } } },
  // the campground's (campground/DESIGN.md): pieces any outdoor place or cabin could use; the story pieces are in cottage/catalogue.json
  campfire: { name: "Campfire in a ring of stones", group: "Patio", w: 1, d: 1, price: 40, vis: 0.8, outdoor: "only", fire: { warmth: 6, range: 5.5, colour: "#ff9a3c", at: [0.5, 0.5, 0.6] }, smoke: true, look: { h: 0.55, mesh: "campfire", glow: { kind: "fire", box: [0.2, 0.2, 0.25, 0.8, 0.8, 1] }, ways: [] } },
  "log-bench": { name: "Log bench", group: "Patio", w: 1.75, d: 0.5, price: 35, vis: 0.6, outdoor: "only", seat: { comfort: 0.5 }, look: { h: 0.45, mesh: "log-bench", ways: ["wood"] } },
  "camp-lantern": { name: "Camp lantern", group: "Light", w: 0.25, d: 0.25, price: 18, vis: 0.2, mount: "top", outdoor: "both", lamp: { lux: 140, range: 2.6, colour: "#ffc76a", small: true, at: [0.5, 0.5, 0.6] }, look: { h: 0.35, mesh: "camp-lantern", glow: { kind: "lamp", box: [0.1, 0.1, 0.2, 0.9, 0.9, 0.8] }, ways: [] } },
  "camp-trunk": { name: "Explorer's trunk", group: "Luggage and clothes", w: 0.875, d: 0.5, price: 60, vis: 0.5, luggage: { cases: 1, trunk: true }, storage: { fold: 4 }, look: { h: 0.5, mesh: "camp-trunk", ways: ["wood"] } },
  "bunk-bed": { name: "Bunk bed", group: "Beds", w: 1, d: 2, price: 160, vis: 1.3, tall: true, bed: { sleeps: 2, len: 1.95, comfort: 0.6 }, motifable: true, look: { h: 1.6, mesh: "bunk-bed" } },
  washstand: { name: "Washstand with a basin and jug", group: "Luggage and clothes", w: 0.75, d: 0.5, price: 40, vis: 0.6, outdoor: "both", surface: { h: 0.8 }, look: { h: 0.95, mesh: "washstand", ways: ["wood"] } },
  "lantern-post": { name: "Lantern on a post", group: "Patio", w: 0.5, d: 0.5, price: 45, vis: 0.6, outdoor: "only", lamp: { lux: 120, range: 3.4, colour: "#ffc45e", at: [0.5, 0.5, 0.85] }, look: { h: 1.9, mesh: "lantern-post", drawn: { w: 1.2, d: 0.5, h: 1.9 }, glow: { kind: "lamp", box: [0.15, 0.15, 0.62, 0.85, 0.85, 0.9] }, ways: ["wood"] } },
  "string-post": { name: "Post with a string of bulbs", group: "Patio", w: 0.25, d: 0.25, price: 30, vis: 0.5, outdoor: "only", lamp: { lux: 60, range: 2.8, colour: "#ffd08a", at: [0.5, 0.5, 0.95] }, look: { h: 1.3, mesh: "string-post", drawn: { w: 1.0, d: 0.375, h: 1.3 }, glow: { kind: "lamp", box: [0, 0, 0.8, 1, 1, 1] }, ways: ["wood"] } },
  oak: { name: "Round oak", group: "Patio", w: 3, d: 3, price: 40, vis: 1, outdoor: "only", planting: true, look: { h: 3.6, mesh: "oak", crown: "round", seasons: true } },
  boulder: { name: "Grey boulder", group: "Patio", w: 0.875, d: 0.75, price: 5, vis: 0.3, outdoor: "only", look: { h: 0.45, mesh: "boulder", ways: [] } },
  // the Landscape kit (landscape/KIT.md): trees, shrubs, beds and garden pieces any outdoor level can use. A leafy piece
  // comes in the four seasons, its one leaf colour swapped (SEASONS, below); `crown` is its greybox's shape until its mesh exists
  "tree-broadleaf": { name: "Tall broadleaf tree", group: "Patio", w: 3, d: 3, price: 60, vis: 1, outdoor: "only", planting: true, look: { h: 4.5, mesh: "tree-broadleaf", crown: "round", seasons: true } },
  "tree-fir": { name: "Fir tree", group: "Patio", w: 2.25, d: 2.25, price: 55, vis: 1, outdoor: "only", planting: true, look: { h: 4.5, mesh: "tree-fir", crown: "cone", seasons: true } },
  "tree-apple": { name: "Apple tree", group: "Patio", w: 2.5, d: 2.5, price: 70, vis: 1, outdoor: "only", planting: true, touch: "fruit", look: { h: 3, mesh: "tree-apple", crown: "round", seasons: true } },
  "tree-birch": { name: "Birch tree", group: "Patio", w: 1.75, d: 1.75, price: 50, vis: 0.9, outdoor: "only", planting: true, look: { h: 4, mesh: "tree-birch", crown: "column", bark: "#efeae0", seasons: true } },
  "tree-palm": { name: "Palm tree", group: "Patio", w: 2.5, d: 2.5, price: 80, vis: 1, outdoor: "only", planting: true, look: { h: 4, mesh: "tree-palm", crown: "palm", seasons: true } },
  "shrub-round": { name: "Round shrub", group: "Patio", w: 1, d: 1, price: 20, vis: 0.5, outdoor: "only", planting: true, look: { h: 0.875, mesh: "shrub-round", crown: "mound", seasons: true } },
  "shrub-flowering": { name: "Flowering shrub", group: "Patio", w: 1.25, d: 1.25, price: 30, vis: 0.7, outdoor: "only", planting: true, touch: "flowers", look: { h: 1, mesh: "shrub-flowering", crown: "mound", seasons: true } },
  "flower-bed": { name: "Raised flower bed", group: "Patio", w: 1.5, d: 0.75, price: 35, vis: 0.7, outdoor: "only", touch: "flowers", look: { h: 0.5, mesh: "flower-bed", proxy: "#b5683a", seasons: true } },
  "grass-tuft": { name: "Tall grass", group: "Patio", w: 0.75, d: 0.75, price: 8, vis: 0.3, outdoor: "only", planting: true, look: { h: 0.75, mesh: "grass-tuft", crown: "mound", seasons: true } },
  "fern-clump": { name: "Ferns", group: "Patio", w: 0.875, d: 0.875, price: 10, vis: 0.3, outdoor: "only", planting: true, look: { h: 0.5, mesh: "fern-clump", crown: "mound", seasons: true } },
  "rock-cluster": { name: "Three rocks", group: "Patio", w: 1.25, d: 1, price: 8, vis: 0.3, outdoor: "only", look: { h: 0.5, mesh: "rock-cluster", proxy: "#a9a296", ways: [] } },
  "bird-bath": { name: "Bird bath", group: "Patio", w: 0.625, d: 0.625, price: 45, vis: 0.6, outdoor: "only", touch: "birds", look: { h: 0.875, mesh: "bird-bath", proxy: "#c9c6bf", ways: [] } },
  "rose-arch": { name: "Rose arch", group: "Patio", w: 1.75, d: 0.625, price: 90, vis: 1, outdoor: "only", touch: "flowers", look: { h: 2.25, mesh: "rose-arch", crown: "arch", seasons: true } },
  "tree-stump": { name: "Tree stump seat", group: "Patio", w: 0.75, d: 0.75, price: 12, vis: 0.4, outdoor: "only", seat: { comfort: 0.35 }, look: { h: 0.5, mesh: "tree-stump", proxy: "#8f6240", ways: ["wood"] } },
  "woodpile-summer": { name: "Woodpile", group: "Patio", w: 1.625, d: 0.625, price: 20, vis: 0.5, outdoor: "only", look: { h: 0.95, mesh: "woodpile-summer", ways: ["wood"] } },
};

const COLOURWAYS = {
  "kettle-sprig": { name: "Kettle-sprig", house: true, about: "the house palette: pale sage stripes on cream, copper-brown wood", accent: "#a5b27a", wood: "#ad4f1b" },   // (as the little pictures have them, measured: the swap starts from these)
  harbour: { name: "Harbour", about: "dusty blue stripes on cream, pale birch", accent: "#8fb2d0", wood: "#d2a56e" },
  berry: { name: "Winter berry", about: "soft cranberry stripes on cream, dark walnut", accent: "#cf7f86", wood: "#7c4a30" },
};
// Which colours of a piece's little picture are the stripe (the accent) and which the wood: by hue, how strong, how
// light (HSV; hue in degrees). A colourway moves those to its own, keeping each one's light and shade; cream, glass,
// brass and leaf are left alone. gallery/catalogue.js does the sum.
// The seasons: one more palette swap, of the leaf family only, for the Landscape kit's pieces. The house leaf is summer's
// (as the pictures paint it); a level's site.season says which a piece is drawn in. Winter frosts the leaves white.
const SEASONS = {
  spring: { name: "Spring", leaf: "#9ccc4c", about: "fresh yellow-green" },
  summer: { name: "Summer", leaf: "#5e9a3c", about: "the pictures' own mid green", house: true },
  autumn: { name: "Autumn", leaf: "#d4782e", about: "orange and rust" },
  winter: { name: "Winter", leaf: "#e6edf2", about: "frost and snow on every leaf" },
};
// What the Landscape tool draws itself from simple shapes (gallery/cottage-build.js), priced by the metre or the square metre:
// the runs that edge a garden (they tile: drawn post to post along a line, so a corner is two runs meeting) and the ground it is laid with.
const LANDSCAPE = {
  runs: {
    hedge: { name: "Clipped hedge", h: 1.0, thick: 0.7, price_m: 18, seasons: true },
    picket: { name: "Picket fence", h: 0.9, price_m: 12, gates: true },
    "rail-fence": { name: "Rail fence", h: 1.0, price_m: 8, gates: true },
    "stone-wall": { name: "Dry-stone wall", h: 0.7, thick: 0.45, price_m: 25, gates: true },
  },
  surfaces: {
    paths: { "cleared-stone": "Stone slabs", gravel: "Gravel", brick: "Brick", flag: "Flagstones", stepping: "Stepping stones" },
    tiles: { mown: "Mown lawn", sand: "Sand", flag: "Flagstones", felt: "Felt", deck: "Decking", pale: "Pale boards", bed: "Planted bed (flowers in season)", pond: "Pond with a stone rim" },
  },
};
const SWAP = {
  accent: { hue: [50, 165], sat: [0.18, 0.6], val: [0.38, 1] },
  wood: { hue: [9, 33], sat: [0.45, 1], val: [0.2, 0.83] },
  leaf: { hue: [62, 165], sat: [0.28, 1], val: [0.15, 1] },   // the seasons' family: only a piece that says `seasons` is swapped by it
};

const kinds = {};
const allWays = Object.keys(COLOURWAYS);
// Kinds whose mesh waits for its paid TRELLIS job: drawn as greyboxes (their `crown`) until then. Empty this when the meshes are made.
const PENDING = new Set(["tree-broadleaf", "tree-fir", "tree-apple", "tree-birch", "tree-palm", "shrub-round", "shrub-flowering", "flower-bed", "grass-tuft", "fern-clump", "rock-cluster", "bird-bath", "rose-arch", "tree-stump"]);
const put = (id, does, look, from) => {
  const art = look.mesh ? "mesh" : look.authored ? "authored" : "none";
  const { ways, seasons, ...rest } = look;
  // a leafy piece comes in the seasons (its leaf swapped), not in the house colourways
  kinds[id] = { ...does, ...rest, art, from, ...(PENDING.has(id) ? { pending: "the Landscape kit's TRELLIS job (landscape/KIT.md)" } : {}), ...(art === "none" ? {} : seasons ? { colourways: Object.keys(SEASONS), swaps: ["leaf"], seasons: true } : { colourways: allWays, swaps: ways || ["accent", "wood"] }) };
};
for (const [id, does] of Object.entries(rooms.CATALOGUE)) {
  if (!LOOKS[id]) throw new Error(`the engine has a kind this script has no look for: ${id}`);
  put(id, does, { ...LOOKS[id] }, "engine");
}
for (const [id, { look, ...does }] of Object.entries(NEW)) put(id, does, look, "resort");

const catalogue = {
  format: "forge-catalogue/1",
  id: "resort",
  name: "Resort furnishings",
  about: "One catalogue for the inn rooms, the bungalows and the cottages. A kind is the needs engine's kind (gallery/rooms-data.js CATALOGUE: w across and d front to back in metres on a 0.125 grid, front to the south at rot 0, price in credits, and the effect fields the engine scores) with how it is drawn added: h (height), art (mesh, authored, or none for a fitting with nothing to see), mesh (cottage/meshes/<mesh>.glb), hang (how high a wall piece hangs), drawn (the size it is drawn at where that differs from its footprint), glow (the part that lights, in its own 0..1 box), colourways (which it comes in) and swaps (which of its colours a colourway changes). `from` says whose it is: engine (copied word for word from the rooms branch) or resort (new here, in the engine's shape). Made by scripts/catalogue/build.mjs; do not edit by hand.",
  engine: { ref: REF, commit, kinds: Object.keys(rooms.CATALOGUE).length },
  motif: rooms.MOTIF,
  house: "kettle-sprig",
  colourways: COLOURWAYS,
  swap: SWAP,
  seasons: SEASONS,
  landscape: LANDSCAPE,
  groups: [...new Set(Object.values(kinds).map((k) => k.group))],
  kinds,
};
fs.mkdirSync(path.join(REPO, "catalogue"), { recursive: true });
fs.writeFileSync(path.join(REPO, "catalogue", "resort.json"), JSON.stringify(catalogue, null, 1) + "\n");
console.log(`CATALOGUE ${Object.keys(kinds).length} kinds (${Object.keys(rooms.CATALOGUE).length} the engine's, ${Object.keys(NEW).length} new), ${Object.values(kinds).filter((k) => k.art !== "none").length} drawn, ${allWays.length} colourways -> catalogue/resort.json`);

// ---------- the showroom ----------
// Two of the rooms page's rooms, each furnished by one of the engine's own answers, side by side on one lawn.
const SHOW = [
  { room: "room-7", guest: "ninja", way: "harbour", at: [2, 2], finish: { floor: "boards-honey", wall: "plaster-cream", outside: "clapboard-cream" }, building: "inn-room", name: "Room 7 at the inn" },
  { room: "bungalow-1", guest: "lamplighters", way: "kettle-sprig", at: [8.5, 2], finish: { floor: "boards-pale", wall: "plaster-sage", outside: "clapboard-sage" }, building: "bungalow", name: "Fern Bungalow" },
];
const level = {
  format: "forge-level/1", id: "showroom", name: "The showroom: an inn room and a bungalow",
  about: "Room 7 and Fern Bungalow from the rooms page (gallery/rooms-data.js ROOMS), each furnished with one of the needs engine's own answer layouts (ANSWERS), every piece from catalogue/resort.json. Made by scripts/catalogue/build.mjs.",
  grid: 0.125, catalogue: "../../catalogue/resort.json", site: { w: 15.5, d: 10.5, season: "summer" }, time: { hour: 18.5, dusk: 0.62 },
  floors: [{ index: 0, z: 0, name: "Ground" }], buildings: [], rooms: [],
  build: { wall: { thick: 0.125, cut: 0.3 }, stairs: [] }, layout: { items: [] },
  landscape: { terrain: { cell: 2, step: 0.25, heights: Array.from({ length: 6 }, () => Array(8).fill(0)) }, surface: "lawn", paths: [], patios: [], fences: [], zones: [], items: [] },
  lights: { fittings: [] }, occupants: [],
};
for (const show of SHOW) {
  const room = rooms.ROOMS.find((r) => r.id === show.room), answer = rooms.ANSWERS[show.guest].find((a) => a.room === show.room);
  const { noise, temp, neighbours, traits, ...shape } = room;
  // (a room upstairs at the inn is stood on the lawn here, to be looked into; the engine's patio door is a window
  // that opens, drawn as glass to the floor)
  level.rooms.push({ ...shape, floor: 0, at: show.at, finish: show.finish, windows: room.windows.map(({ door, ...w }) => (door ? { ...w, sill: 0.05, glazedDoor: true } : w)), was: { floor: room.floor } });
  level.buildings.push({ id: show.building, name: show.name, rooms: [room.id], focus: [show.at[0] + room.w / 2, show.at[1] + room.d / 2],
    roofs: [{ kind: "gable", ridge: "EW", over: [show.at[0], show.at[1], show.at[0] + room.w, show.at[1] + room.d], eaves: room.ceiling + 0.1, rise: 1.2, overhang: 0.3 }], chimneys: [] });
  // the engine's layout, as it is: its items are a kind, a place in the room and a turn, which is the level's own shape.
  // A guest's own things (own:...) are theirs, not the catalogue's, and are left out. A piece that stands on another
  // (mount: top) is told what it stands on, and a piece on a wall how high it hangs.
  const items = answer.items.filter((it) => !it.kind.startsWith("own:") && kinds[it.kind] && kinds[it.kind].art !== "none");
  for (const it of items) {
    const kind = kinds[it.kind], out = { room: room.id, floor: 0, ...it, way: show.way };
    if (kind.mount === "top") {
      const under = items.filter((o) => o !== it && o.x != null && !kinds[o.kind].mount && !kinds[o.kind].flat && (kinds[o.kind].surface || kinds[o.kind].storage || kinds[o.kind].seat || kinds[o.kind].bed))
        .map((o) => ({ o, far: Math.hypot(o.x - it.x, o.y - it.y) })).sort((a, b) => a.far - b.far)[0];
      if (under && under.far < 1.2) { out.on = under.o.kind; out.h = kinds[under.o.kind].h * (kinds[under.o.kind].bed ? 0.6 : kinds[under.o.kind].seat ? 0.5 : 1); }
    }
    level.layout.items.push(out);
  }
  level.lights.fittings.push({ id: `${room.id}-pendant`, kind: "pendant", floor: 0, room: room.id, x: room.w / 2, y: room.d / 2, h: room.ceiling - 0.3, colour: "#ffd08a", range: 3, on: "dusk" });
  if (room.patio) {
    // the bungalow's patio, with the garden pieces the engine does not know yet
    const p = room.patio, x0 = show.at[0] + p.x0, y0 = show.at[1] + p.y0 + 0.125;
    level.landscape.patios.push({ id: `${room.id}-patio`, surface: "deck", x0, y0, x1: show.at[0] + p.x1, y1: show.at[1] + p.y1 + 0.125 });
    const on = (kind, x, y, rot = 0, way = show.way) => level.landscape.items.push({ kind, x: x0 + x, y: y0 + y, rot, way });
    on("patio-lounger", 0.6, 1.0, 0); on("patio-lounger", 1.5, 1.0, 0, "berry"); on("bistro-set", 3.4, 0.7, 0); on("lantern", 2.3, 0.3); on("lantern", 4.7, 1.7);
    on("planter-tall", 0.7, 2.2, 0); on("planter-tall", 2.1, 2.2, 0); on("towel-rack", 4.5, 0.4, 90); on("plant", 2.3, 1.6);
  }
}
// the inn room gets the pieces its answer has no call for, so every kind is seen in a room once
const inn = level.rooms[0];
const more = (kind, x, y, rot, extra = {}) => level.layout.items.push({ room: inn.id, floor: 0, kind, x, y, rot, way: SHOW[0].way, ...extra });
more("rug", 1.9, 2.2, 0); more("plant", 3.5, 3.5, 0); more("lamp-desk", 0.45, 0.3, 0, { on: "desk", h: kinds.desk.h }); more("clock", 3.6, 2.5, 0, { on: "bedside", h: kinds.bedside.h });
more("sheer", undefined, undefined, undefined, { window: 0 });
more("wardrobe", 2.05, 0.3125, 0); more("mirror", 0.5, 3.6875, 180);
const bung = level.rooms[1];
const also = (kind, x, y, rot, extra = {}) => level.layout.items.push({ room: bung.id, floor: 0, kind, x, y, rot, way: SHOW[1].way, ...extra });
also("sofa", 4.0, 4.0625, 180); also("blanket", 3.6, 4.05, 0, { on: "sofa", h: 0.42 }); also("fan", 4.7, 0.3, 0); also("rug", 2.6, 3.0, 0);
for (const it of level.layout.items) for (const k of Object.keys(it)) if (it[k] === undefined) delete it[k];
fs.writeFileSync(path.join(REPO, "cottage", "levels", "showroom.json"), JSON.stringify(level, null, 1) + "\n");
console.log(`SHOWROOM ${level.rooms.length} rooms, ${level.layout.items.length} furnishings indoors, ${level.landscape.items.length} on the patio -> cottage/levels/showroom.json`);
fs.rmSync(tmp, { recursive: true, force: true });
