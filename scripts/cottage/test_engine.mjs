// Hands a room of a cottage level to the needs engine (gallery/rooms-engine.js, from the rooms branch) and prints
// what the occupant makes of their stay. It shows the level file is the engine's own shapes: the room, the layout
// items and the guest go in as they are written.
//
//   node scripts/cottage/test_engine.mjs [ENGINE.js DATA.js] [level] [room] [occupant]
//
// With no engine given it looks for gallery/rooms-engine.js and gallery/rooms-data.js, and says so and stops
// (exit 0) if they are not here yet. What is adapted, and only here:
//   - the engine's rooms are guest rooms with one door and a bathroom door; a loft has a stair head instead, so the
//     stair's void stands in for the door, and the bathroom (not in this level yet) is put beside it
//   - a catalogue kind made of two engine kinds (`kit`) is set down as those two
//   - the engine's own catalogue is used for every kind it has; the cottage's adds the rest
import { existsSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const args = process.argv.slice(2);
const given = args.length >= 2 && args[0].endsWith("js");
const enginePath = given ? resolve(args[0]) : join(root, "gallery", "rooms-engine.js");
const dataPath = given ? resolve(args[1]) : join(root, "gallery", "rooms-data.js");
const [levelId = "santa", roomId = "loft", who = "santa"] = given ? args.slice(2) : args;
if (!existsSync(enginePath) || !existsSync(dataPath)) {
  console.log("ENGINE the needs engine is not in this checkout (gallery/rooms-engine.js): nothing run");
  process.exit(0);
}
const engine = await import(pathToFileURL(enginePath).href);
const data = await import(pathToFileURL(dataPath).href);
const level = JSON.parse(readFileSync(join(root, "cottage", "levels", `${levelId}.json`), "utf8"));
const mine = JSON.parse(readFileSync(join(root, "cottage", "catalogue.json"), "utf8")).kinds;
const catalogue = { ...mine, ...data.CATALOGUE };

const room = { ...level.rooms.find((r) => r.id === roomId) };
const guest = level.occupants.find((o) => o.id === who);
const adapted = [];
if (!room.door) {
  const v = (room.voids || [])[0];
  room.door = { wall: "W", at: v ? v.y1 - 0.9 : 0.5, width: 0.9, height: 2.0 };
  adapted.push("the stair head stands in for the door");
}
if (!room.bath) { room.bath = { wall: "S", at: 0.2, width: 0.8 }; room.bathroom = { step: false, about: "not in the level yet" }; adapted.push("a bathroom door is assumed"); }
room.outlets = room.outlets || []; room.windows = room.windows || []; room.neighbours = room.neighbours || { below: 0, walls: [] };

const items = [];
for (const it of level.layout.items.filter((x) => x.room === roomId)) {
  const kind = mine[it.kind];
  if (kind?.kit) { for (const k of kind.kit) items.push({ ...it, kind: k }); adapted.push(`${it.kind} set down as ${kind.kit.join(" and ")}`); } else items.push(it);
}
const result = engine.simulate(room, { items }, guest, catalogue);
console.log(`ENGINE ${guest.name} in the ${room.name.toLowerCase()} of ${level.name}: ${result.stars} stars, mood ${result.mood.toFixed(2)}, cost ${result.cost} of ${guest.budget}${result.problems.length ? `, problems: ${result.problems.join(" ")}` : ""}`);
for (const need of result.needs.slice().sort((a, b) => a.score - b.score)) {
  const worst = need.worst;
  console.log(`    ${need.score.toFixed(2)}  ${(need.name || need.id).padEnd(12)} ${worst ? (worst.label || worst.title || "") + (worst.why ? `: ${worst.why}` : "") : ""}`.slice(0, 190));
}
console.log(`    adapted: ${adapted.join("; ") || "nothing"}`);
