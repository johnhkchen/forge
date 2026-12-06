// Checks that an occupant can walk their day: node scripts/cottage/test_walk.mjs [level]
// The walking grid and the way across it are gallery/cottage-build.js's own (the same code the page runs).
// Every stop of the day must be reachable from the one before, across floors by the stair, walking north, south,
// east or west only, and never through a wall, a fence or a piece of furniture.
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { walkGrid, tripBetween, spotOf } from "../../gallery/cottage-build.js";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const level = JSON.parse(readFileSync(join(root, "cottage", "levels", `${process.argv[2] || "santa"}.json`), "utf8"));
const kinds = { ...JSON.parse(readFileSync(join(root, "catalogue", "resort.json"), "utf8")).kinds, ...JSON.parse(readFileSync(join(root, "cottage", "catalogue.json"), "utf8")).kinds };   // the shared catalogue, with the cottage's own laid over
const grid = walkGrid(level, kinds);
let failed = 0;
const check = (label, ok, detail = "") => { console.log(`    ${ok ? "ok  " : "FAIL"}  ${label}${ok || !detail ? "" : `  (${detail})`}`); if (!ok) failed++; };

for (const who of level.occupants.filter((o) => o.day)) {
  const stops = who.day.stops;
  let total = 0;
  for (let k = 0; k < stops.length; k++) {
    const from = spotOf(level, stops[(k + stops.length - 1) % stops.length].at), to = spotOf(level, stops[k].at);
    const trip = tripBetween(grid, from, to);
    let metres = 0, diagonal = 0, through = 0;
    for (const leg of trip || []) {
      if (!leg.pts) continue;
      for (let i = 0; i + 1 < leg.pts.length; i++) {
        const a = leg.pts[i], b = leg.pts[i + 1];
        metres += Math.abs(b[0] - a[0]) + Math.abs(b[1] - a[1]);
        if (Math.abs(b[0] - a[0]) > 1e-6 && Math.abs(b[1] - a[1]) > 1e-6) diagonal++;
        const steps = Math.ceil((Math.abs(b[0] - a[0]) + Math.abs(b[1] - a[1])) / grid.cell);
        for (let s = 0; s <= steps; s++) {
          const x = a[0] + ((b[0] - a[0]) * s) / Math.max(1, steps), z = a[1] + ((b[1] - a[1]) * s) / Math.max(1, steps);
          if (grid.floors[leg.floor].blocked[Math.floor(z / grid.cell) * grid.cols + Math.floor(x / grid.cell)]) through++;
        }
      }
    }
    total += metres;
    const stairs = (trip || []).filter((leg) => leg.stair).length;
    check(`${who.short}: to "${stops[k].label}" (${metres.toFixed(1)} m${stairs ? ", by the stair" : ""})`, !!trip && diagonal === 0 && through === 0, !trip ? "no way there" : `${diagonal} diagonal legs, ${through} cells walked through`);
  }
  console.log(`WALK ${who.name}: ${stops.length} stops, ${total.toFixed(0)} m round the day`);
}
process.exit(failed ? 1 : 0);
