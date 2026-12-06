// Checks a cottage level without a browser: node scripts/cottage/test_level.mjs [level id]
// The level and the catalogue go through gallery/cottage-build.js (the same code the page runs) and the numbers
// that must hold are checked: every item is a catalogue kind and stands inside its room on its own floor,
// nothing on a floor overlaps, the lights fit the shader's list, the batches are small.
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { buildWorld, lightsOf, piecesOf, showFor, GROUP, NEAR } from "../../gallery/cottage-build.js";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const id = process.argv[2] || "santa";
const level = JSON.parse(readFileSync(join(root, "cottage", "levels", `${id}.json`), "utf8"));
const kinds = { ...JSON.parse(readFileSync(join(root, "catalogue", "resort.json"), "utf8")).kinds, ...JSON.parse(readFileSync(join(root, "cottage", "catalogue.json"), "utf8")).kinds, ...(level.kinds || {}) };   // the shared catalogue, with the cottage's own laid over, and the level's own stand-ins over both
let failed = 0;
const check = (label, ok, detail = "") => { console.log(`    ${ok ? "ok  " : "FAIL"}  ${label}${ok || !detail ? "" : `  (${detail})`}`); if (!ok) failed++; };

const boxOf = (it, kind) => { const turned = (it.rot || 0) % 180 !== 0, hw = (turned ? kind.d : kind.w) / 2, hd = (turned ? kind.w : kind.d) / 2; return { x0: it.x - hw, y0: it.y - hd, x1: it.x + hw, y1: it.y + hd }; };
const overlap = (a, b) => a.x0 < b.x1 - 0.011 && b.x0 < a.x1 - 0.011 && a.y0 < b.y1 - 0.011 && b.y0 < a.y1 - 0.011;

const unknown = level.layout.items.concat(level.landscape.items).filter((it) => !kinds[it.kind]).map((it) => it.kind);
check("every item is a kind in the catalogue", unknown.length === 0, unknown.join(", "));
const floors = new Set(level.floors.map((f) => f.index));
check("every room and every item says which floor it is on", level.rooms.every((r) => floors.has(r.floor)) && level.layout.items.every((it) => floors.has(it.floor)));
const wrongFloor = level.layout.items.filter((it) => level.rooms.find((r) => r.id === it.room)?.floor !== it.floor).map((it) => it.kind);
check("an item is on its room's floor", wrongFloor.length === 0, wrongFloor.join(", "));

const outside = [], clash = [];
for (const room of level.rooms) {
  const mine = level.layout.items.filter((it) => it.room === room.id && kinds[it.kind].w && !kinds[it.kind].mount && !it.on);
  for (const it of mine) {
    const b = boxOf(it, kinds[it.kind]);
    if (b.x0 < -0.011 || b.y0 < -0.011 || b.x1 > room.w + 0.011 || b.y1 > room.d + 0.011) outside.push(`${it.kind} in ${room.id}`);
  }
  const solid = mine.filter((it) => !kinds[it.kind].flat && it.h == null);
  for (let i = 0; i < solid.length; i++) for (let j = i + 1; j < solid.length; j++) {
    if (kinds[solid[i].kind].animal && kinds[solid[j].kind].animal) continue;
    if (overlap(boxOf(solid[i], kinds[solid[i].kind]), boxOf(solid[j], kinds[solid[j].kind]))) clash.push(`${solid[i].kind} and ${solid[j].kind} in ${room.id}`);
  }
  const stair = (level.build.stairs || []).find((s) => s.room === room.id);
  if (stair) {
    const along = stair.climbs === "N" || stair.climbs === "S";
    const sb = { x0: stair.x - (along ? stair.w : stair.run) / 2, x1: stair.x + (along ? stair.w : stair.run) / 2, y0: stair.y - (along ? stair.run : stair.w) / 2, y1: stair.y + (along ? stair.run : stair.w) / 2 };
    for (const it of solid) if (overlap(boxOf(it, kinds[it.kind]), sb)) clash.push(`${it.kind} and the stair in ${room.id}`);
  }
  for (const o of [room.door, ...(room.doors || []), ...(room.windows || [])].filter(Boolean)) {
    const len = o.wall === "N" || o.wall === "S" ? room.w : room.d;
    if (o.at < 0 || o.at + o.width > len + 0.001) outside.push(`an opening on the ${o.wall} wall of ${room.id}`);
  }
}
check("every furnishing is inside its room", outside.length === 0, outside.join("; "));
check("nothing stands in something else", clash.length === 0, clash.join("; "));
const names = level.layout.items.concat(level.landscape.items).filter((it) => it.name).map((it) => it.name);
const poem = ["Dasher", "Dancer", "Prancer", "Vixen", "Comet", "Cupid", "Donder", "Blitzen"];
check("the reindeer are named from the 1823 poem, each once", names.every((n) => poem.includes(n)) && new Set(names).size === names.length, names.join(", "));

const lighting = lightsOf(level, kinds);
check("the lights fit the shader's list of 28", lighting.lights.length <= 28, String(lighting.lights.length));
const world = buildWorld(level, kinds, lighting);
check("the Build pieces and landscape are one batch under 30,000 triangles", world.triangles() < 30000, String(world.triangles()));
const bad = world.p.findIndex((v) => !Number.isFinite(v));
check("every point of it is a number", bad < 0, `at ${bad}`);
const groups = new Set(); for (let k = 0; k < world.count; k++) groups.add(world.d[k * 4]);
check("every cutaway group is one the shader has", [...groups].every((g) => g < GROUP.count));
const pieces = piecesOf(level, kinds);
check("the occupants stand in the level", pieces.filter((p) => p.item.occupant).length === level.occupants.length);
for (let view = 0; view < 4; view++) {
  const show = showFor(level, view, "ground");
  const living = Math.max(0, level.rooms.findIndex((r) => r.id === "living"));   // (or the first room, in a level with no living room)
  const cutOK = NEAR[view].every((side) => show[GROUP.upper(living, side)] === 0);
  if (!cutOK) check(`view ${view}: the living room's near walls are cut`, false);
}
check("on the ground-floor cutaway the roofs and the loft are put away", showFor(level, 0, "ground")[GROUP.loft] === 0 && showFor(level, 0, "ground")[GROUP.roof(0)] === 0 && showFor(level, 0, "roof")[GROUP.roof(0)] === 1);
console.log(`LEVEL ${id}: ${level.rooms.length} rooms, ${level.layout.items.length} furnishings, ${level.landscape.items.length} in the landscape, ${lighting.lights.length} lights, ${world.triangles()} triangles authored, ${pieces.length} pieces`);
process.exit(failed ? 1 : 0);
