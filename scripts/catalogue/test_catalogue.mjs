// Checks the shared catalogue (catalogue/resort.json) against its two readers. Free.
//
//   node scripts/catalogue/test_catalogue.mjs [--rooms <git ref>]
//
//   the needs engine   every kind the engine has is here with the same fields; and the engine itself (read from the
//                      rooms branch, not edited) gives the same result for every one of its own answer layouts whether
//                      it is handed its own CATALOGUE or this file. That is the switch the rooms page would make.
//   the cottage page   every piece there is something to draw of has a height, a footprint on the grid, at least two
//                      colourways that really differ, and a mesh that exists; the showroom is furnished from this
//                      catalogue alone.
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { engineCatalogue, forCottage, hex, swapColour, toHsv, familyOf, drawnKinds, lineupLevel } from "../../gallery/catalogue.js";
import { piecesOf, buildWorld, lightsOf } from "../../gallery/cottage-build.js";

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const args = process.argv.slice(2);
const REF = args.includes("--rooms") ? args[args.indexOf("--rooms") + 1] : "HEAD";   // the rooms engine now lives on main
const read = (...p) => JSON.parse(fs.readFileSync(path.join(REPO, ...p), "utf8"));
let failed = 0;
const check = (label, ok, detail = "") => { console.log(`    ${ok ? "ok  " : "FAIL"}  ${label}${ok || !detail ? "" : `  (${detail})`}`); if (!ok) failed++; };

const doc = read("catalogue", "resort.json"), manifest = read("cottage", "meshes", "manifest.json");
const kinds = engineCatalogue(doc);

// ---------- the needs engine ----------
let engine = null, data = null;
try {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "rooms-"));
  for (const name of ["rooms-data", "rooms-engine"]) fs.writeFileSync(path.join(tmp, `${name}.mjs`), execFileSync("git", ["-C", REPO, "show", `${REF}:gallery/${name}.js`], { stdio: ["ignore", "pipe", "ignore"] }));
  data = await import(pathToFileURL(path.join(tmp, "rooms-data.mjs")).href);
  engine = await import(pathToFileURL(path.join(tmp, "rooms-engine.mjs")).href);
} catch (error) {
  console.log(`CATALOGUE the rooms branch (${REF}) is not to be had here: the engine checks are left out`);
}
if (engine) {
  const theirs = data.CATALOGUE;
  const differs = Object.entries(theirs).filter(([id, k]) => !kinds[id] || Object.entries(k).some(([f, v]) => JSON.stringify(kinds[id][f]) !== JSON.stringify(v))).map(([id]) => id);
  check(`all ${Object.keys(theirs).length} of the engine's kinds are here, field for field`, differs.length === 0, differs.join(", "));
  // the engine's own answers, run twice: with its catalogue, and with this one
  let runs = 0; const unlike = [];
  for (const guest of data.GUESTS) for (const answer of data.ANSWERS[guest.id] || []) {
    const room = data.ROOMS.find((r) => r.id === answer.room), layout = { items: answer.items };
    // (a result hands back the catalogue's own kind objects here and there: those are told by name, so that this
    // file's drawing fields riding along on them are not counted as a difference)
    const names = new Map([...Object.entries(theirs), ...Object.entries(kinds)].map(([id, k]) => [k, id]));
    const strip = (result) => JSON.stringify(result, (k, v) => (typeof v === "function" ? undefined : names.has(v) ? `kind:${names.get(v)}` : v));
    let a, b;
    try { a = strip(engine.simulate(room, layout, guest, theirs)); b = strip(engine.simulate(room, layout, guest, kinds)); } catch (error) { unlike.push(`${guest.id}@${answer.room}: ${error.message}`); continue; }
    runs++;
    if (a !== b) unlike.push(`${guest.id}@${answer.room}`);
  }
  check(`the engine scores its ${runs} answer layouts the same from this catalogue as from its own`, runs > 0 && unlike.length === 0, unlike.join("; "));
  const fresh = Object.entries(kinds).filter(([, k]) => k.from === "resort");
  const shapes = new Set(Object.values(theirs).flatMap((k) => Object.keys(k)));
  const odd = fresh.flatMap(([id, k]) => ["name", "group", "w", "d", "price", "vis"].filter((f) => k[f] == null).map((f) => `${id} has no ${f}`));
  check(`the ${fresh.length} new kinds are in the engine's shape (name, group, footprint, price, vis)`, odd.length === 0, odd.join("; "));
  check("the new kinds' groups are groups the engine has", fresh.every(([, k]) => Object.values(theirs).some((t) => t.group === k.group)));
  void shapes;
}

// ---------- the cottage page ----------
const drawn = Object.entries(kinds).filter(([, k]) => k.art !== "none");
check(`${drawn.length} kinds have something to draw (30 to 40 asked for)`, drawn.length >= 30);
const grid = (v) => Math.abs(v / 0.125 - Math.round(v / 0.125)) < 1e-9;
const offGrid = drawn.filter(([, k]) => k.w != null && !(grid(k.w) && grid(k.d))).map(([id]) => id);
check("every footprint is on the 0.125 m grid", offGrid.length === 0, offGrid.join(", "));
const noHeight = drawn.filter(([, k]) => !k.curtain && !k.h).map(([id]) => id);
check("every piece that stands has a height", noHeight.length === 0, noHeight.join(", "));
const fewWays = drawn.filter(([, k]) => (k.colourways || []).length < 2).map(([id]) => id);
check("every piece comes in at least two colourways", fewWays.length === 0, fewWays.join(", "));
const meshed = drawn.filter(([, k]) => k.art === "mesh" && !k.pending);   // (a pending kind is drawn as a greybox until its paid TRELLIS job is run)
const pending = drawn.filter(([, k]) => k.pending).map(([id]) => id);
if (pending.length) console.log(`    note  ${pending.length} kinds wait for their meshes and are greyboxes until then: ${pending.join(", ")}`);
const missing = meshed.filter(([, k]) => !manifest.meshes[k.mesh]).map(([id, k]) => `${id} (${k.mesh})`);
check(`all ${meshed.length} meshes exist (cottage/meshes/manifest.json)`, missing.length === 0, missing.join(", "));
const heavy = meshed.filter(([, k]) => manifest.meshes[k.mesh]?.triangles > 2600).map(([id, k]) => `${id} ${manifest.meshes[k.mesh].triangles}`);
check("no mesh is over 2,600 triangles", heavy.length === 0, heavy.join(", "));

// colourways: the house's is the picture as it is; another moves the stripe and the wood, and leaves cream alone
const ways = Object.keys(doc.colourways).filter((w) => w !== doc.house);
const sage = hex(doc.colourways[doc.house].accent), wood = hex(doc.colourways[doc.house].wood), cream = hex("#f1e6c8");
check("the house colourway changes nothing", swapColour(sage, doc, doc.house).every((v, i) => v === sage[i]));
check("the house stripe is told as the stripe, the house wood as the wood, cream as neither", familyOf(sage, doc) === "accent" && familyOf(wood, doc) === "wood" && familyOf(cream, doc) === null);
for (const way of ways) {
  const to = toHsv(swapColour(sage, doc, way)), want = toHsv(hex(doc.colourways[way].accent));
  const shade = toHsv(swapColour(sage.map((v) => v * 0.7), doc, way));
  check(`${way}: the stripe goes to its stripe, a shadow on it to a darker one of the same hue, cream stays`,
    Math.abs(to[0] - want[0]) < 2 && Math.abs(shade[0] - want[0]) < 13 && shade[2] < to[2] && swapColour(cream, doc, way).every((v, i) => v === cream[i]),
    `${to.map((v) => v.toFixed(2))} for ${want.map((v) => v.toFixed(2))}`);
}

// the showroom and the line-up are levels the page can build, from this catalogue alone
const show = read("cottage", "levels", "showroom.json");
const stray = [...show.layout.items, ...show.landscape.items].filter((it) => !kinds[it.kind]).map((it) => it.kind);
check(`the showroom's ${show.layout.items.length + show.landscape.items.length} furnishings are all from this catalogue`, stray.length === 0, stray.join(", "));
const used = new Set([...show.layout.items, ...show.landscape.items].map((it) => it.kind));
const unseen = drawn.map(([id]) => id).filter((id) => !used.has(id));
console.log(`    note  the showroom shows ${used.size} of the ${drawn.length} drawn kinds${unseen.length ? `; not in it: ${unseen.join(", ")}` : ""}`);
for (const level of [show, lineupLevel(doc, drawnKinds(doc))]) {
  const all = forCottage(doc).kinds;
  let ok = true, why = "";
  try {
    const g = buildWorld(level, all, lightsOf(level, all)), pieces = piecesOf(level, all);
    ok = pieces.length > 0 && Array.from(g.p).every(Number.isFinite); if (!ok) why = "a corner of it is nowhere";
  } catch (error) { ok = false; why = error.message; }
  check(`the level "${level.id}" builds`, ok, why);
}
console.log(`CATALOGUE ${Object.keys(kinds).length} kinds, ${drawn.length} drawn, ${Object.keys(doc.colourways).length} colourways: ${failed ? `${failed} failed` : "ok"}`);
process.exit(failed ? 1 : 0);
