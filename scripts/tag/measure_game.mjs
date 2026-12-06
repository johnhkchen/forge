// How the game of tag plays (gallery/tag-game.js), counted without a browser:
//
//   node scripts/tag/measure_game.mjs                      the game as it is now
//   node scripts/tag/measure_game.mjs --before a5faeba     the game as it was in that commit's gallery/tag.js
//   ... --minutes 10 --seeds 3 --counts 10,50,250 --json out.json --cost     (--cost: only the cost of a step)
//
// For fields of one character and of several it counts: tags a minute; how long a chase lasts (from "it" setting
// off to his tag), mean and worst; how often "it" leaves one runner for another; the share of runner-time spent
// within 2 m of an edge, and of two edges (a corner), beside what an even spread over the field would give; the
// share in the middle quarter of the field (even: 25%); runners going nowhere (meant to be moving for 3 s, never
// 0.75 m from where they began) and runners on top of each other (another within 0.5 m); and what a step costs
// at 100 and 1000 runners. For several characters, each one's share of the tags taken and of the time as "it",
// how long "it" was after a runner of that kind before he tagged him, and how often such a runner got away.
//
// The game before could only play one character. Asked for several it is given each runner's own speeds in
// place of the one set (the least change that lets it play them at all), so the two can be set side by side.
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath, pathToFileURL } from "node:url";
import path from "node:path";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const args = process.argv.slice(2);
const flag = (name, otherwise) => { const at = args.indexOf(`--${name}`); return at < 0 ? otherwise : args[at + 1]; };
const STEP = 1 / 60;
const RUN = 0, WANDER = 1, DODGE = 2, BREATH = 3, TAGGED = 5;

// Each character's speeds (m/s) and how long his moves last (s), as the tag page works them out from his clips
// (window.forgeTag.field.speeds and .lengths, 29 November 2026). Roosevelt has the filmed tag moves; the others
// play their own walk and run, and hold one pose for a tag, being tagged, a breath and a laugh.
const plain = (walk, run, runS) => ({ speeds: { walk, run, sprint: run, dodge: run, tag: 0, tagged: 0, breath: 0, laugh: 0 },
  lengths: { walk: 0.85, run: runS, sprint: runS, dodge: runS, tag: 1 / 30, tagged: 1 / 30, breath: 1 / 30, laugh: 1 / 30 } });
const CAST = {
  roosevelt: { speeds: { walk: 1.32, run: 4.318, sprint: 4.472, dodge: 0, tag: 0, tagged: 0, breath: 0, laugh: 0 },
    lengths: { walk: 0.867, run: 0.733, sprint: 0.7, dodge: 1.2, tag: 1.2, tagged: 1.7, breath: 2.7, laugh: 1.2 } },
  lincoln: plain(1.584, 3.797, 1.233),
  dancer: plain(1.606, 3.735, 0.567),
  villager: plain(1.481, 3.608, 0.633),
  ninja: plain(1.336, 3.418, 0.667),
  pirate: plain(1.141, 2.96, 0.667),
  tintoy: plain(0.928, 2.312, 1.233),
  builder: plain(0.827, 2.176, 0.7),
};
const FIELDS = {
  "Roosevelt alone": ["roosevelt"],
  "the builder robot alone": ["builder"],
  "four mixed (Roosevelt, Lincoln, the dancer, the tin toy)": ["roosevelt", "lincoln", "dancer", "tintoy"],
  "the whole cast of eight": Object.keys(CAST),
};

// The game to play: today's, or the one in an older commit's tag.js, cut out and given each runner's own speeds.
async function gameOf(before) {
  if (!before) return (await import(pathToFileURL(path.join(ROOT, "gallery/tag-game.js")).href)).Game;
  const whole = execFileSync("git", ["-C", ROOT, "show", `${before}:gallery/tag.js`], { encoding: "utf8", maxBuffer: 1 << 26 });
  let text = whole.slice(whole.indexOf("// ---------- the game ----------"), whole.indexOf("// ---------- the moves, sampled once ----------"));
  text = text.replace("constructor(count, seed, speeds, lengths) {", `constructor(count, seed, speeds, lengths, who) {
    this.who = who || new Uint8Array(count);
    this.all = Array.isArray(speeds) ? speeds : [speeds];
    this.allLengths = Array.isArray(lengths) ? lengths : [lengths];
    speeds = this.all[0]; lengths = this.allLengths[0];`)
    .replaceAll("speeds.", "this.all[this.who[i]].").replaceAll("speeds[this.move(i)]", "this.all[this.who[i]][this.move(i)]")
    .replaceAll("this.lengths.", "this.allLengths[this.who[i]].");
  const file = path.join(process.env.TMPDIR || "/tmp", `tag-game-${before}.mjs`);
  writeFileSync(file, `const STEP = 1 / 60;\n${text}\nexport { Game };\n`);
  return (await import(pathToFileURL(file).href)).Game;
}

// Who the old game's "it" is heading for: it never said, so its rule is said again here.
function oldPrey(g) {
  const it = g.it;
  if (!(g.state[it] === RUN || g.state[it] === WANDER) || g.wait[it] > 0) return -1;
  let prey = -1, nearest = 1e9;
  for (let i = 0; i < g.count; i++) {
    if (i === it || g.safe[i] > 0 || g.state[i] === TAGGED) continue;
    const d = Math.hypot(g.x[i] - g.x[it], g.z[i] - g.z[it]) + (g.state[i] === BREATH ? -1.5 : 0);
    if (d < nearest) { nearest = d; prey = i; }
  }
  return prey;
}

function play(Game, names, count, seed, minutes) {
  const kinds = names.map((n) => CAST[n]);
  const who = Uint8Array.from({ length: count }, (_, i) => i % kinds.length);
  const g = new Game(count, seed, kinds.length > 1 ? kinds.map((k) => k.speeds) : kinds[0].speeds, kinds.length > 1 ? kinds.map((k) => k.lengths) : kinds[0].lengths, who);
  const old = g.prey === undefined;
  const half = g.half, steps = Math.round(minutes * 60 / STEP);
  const hunting = () => (g.state[g.it] === RUN || g.state[g.it] === WANDER) && !(old && g.wait[g.it] > 0);
  const chases = [], chasesBy = names.map(() => []), stints = names.map(() => []), away = names.map(() => 0), taken = names.map(() => 0), asIt = names.map(() => 0);
  let began = null, prey = -1, since = 0, switches = 0, tags = 0;
  let samples = 0, edge = 0, corner = 0, middle = 0, close = 0, windows = 0, nowhere = 0;
  const fromX = new Float32Array(count), fromZ = new Float32Array(count), moving = new Uint8Array(count), strayed = new Uint8Array(count);
  for (let k = 0; k < steps; k++) {
    const it = g.it, on = hunting();
    if (on && began === null) began = k;
    const now = on ? (old ? oldPrey(g) : g.prey) : -1;
    if (now !== prey) {
      // he left one for another while the first could still be tagged
      if (prey >= 0 && now >= 0 && g.safe[prey] <= 0 && g.state[prey] !== TAGGED && g.it === it) { switches += 1; if ((k - since) * STEP >= 1) away[who[prey]] += 1; }
      prey = now;
      since = k;
    }
    asIt[who[it]] += 1;
    g.step(STEP);
    if (g.tags > tags) {
      tags = g.tags;
      const took = (k + 1 - (began ?? k)) * STEP;
      chases.push(took);
      chasesBy[who[it]].push(took);
      taken[who[g.it]] += 1;
      stints[who[g.it]].push((k + 1 - since) * STEP);
      began = null;
      prey = -1;
    }
    if (k % 6 === 0) {
      for (let i = 0; i < count; i++) {
        const ax = Math.abs(g.x[i]), az = Math.abs(g.z[i]);
        samples += 1;
        if (half - Math.max(ax, az) < 2) edge += 1;
        if (half - Math.min(ax, az) < 2) corner += 1;
        if (ax < half / 2 && az < half / 2) middle += 1;
        const s = g.state[i];
        if (!(s === RUN || s === WANDER || s === DODGE) || (i === g.it && !hunting())) moving[i] = 0;
        if (Math.hypot(g.x[i] - fromX[i], g.z[i] - fromZ[i]) > 0.75) strayed[i] = 1;
      }
      // on top of each other (the two in a tag are meant to be)
      for (let i = 0; i < count; i++) {
        if (i === g.it || g.state[i] === 4 || g.state[i] === TAGGED) continue;
        for (let j = 0; j < count; j++) {
          if (j === i || j === g.it) continue;
          if (Math.abs(g.x[i] - g.x[j]) < 0.5 && Math.hypot(g.x[i] - g.x[j], g.z[i] - g.z[j]) < 0.5) { close += 1; break; }
        }
      }
    }
    if (k % 180 === 179) {
      for (let i = 0; i < count; i++) {
        windows += 1;
        if (moving[i] && !strayed[i]) nowhere += 1;
        fromX[i] = g.x[i]; fromZ[i] = g.z[i]; moving[i] = 1; strayed[i] = 0;
      }
    }
  }
  const even = { edge: 1 - ((half - 2) / half) ** 2, corner: (2 / half) ** 2 };
  return { count, half, minutes, tags, chases, worst: Math.max(0, ...chases, began === null ? 0 : (steps - began) * STEP), switches, edge: edge / samples, corner: corner / samples,
    middle: middle / samples, close: close / samples, nowhere: nowhere / Math.max(1, windows), even, taken, asIt: asIt.map((v) => v / steps), chasesBy, stints, away };
}

function cost(Game, names, count, steps = 1800) {
  const kinds = names.map((n) => CAST[n]);
  const who = Uint8Array.from({ length: count }, (_, i) => i % kinds.length);
  const g = new Game(count, 7, kinds.length > 1 ? kinds.map((k) => k.speeds) : kinds[0].speeds, kinds.length > 1 ? kinds.map((k) => k.lengths) : kinds[0].lengths, who);
  for (let k = 0; k < 600; k++) g.step(STEP);
  const t0 = performance.now();
  for (let k = 0; k < steps; k++) g.step(STEP);
  return (performance.now() - t0) / steps;
}

const mean = (list) => (list.length ? list.reduce((a, b) => a + b, 0) / list.length : 0);
const pct = (v) => `${(v * 100).toFixed(1)}%`;
const before = flag("before", null);
const Game = await gameOf(before);
const minutes = Number(flag("minutes", 10)), seeds = Number(flag("seeds", 3)), counts = String(flag("counts", "10,50,250")).split(",").map(Number);
const out = { game: before ? `as in ${before}` : "now", minutes, seeds, fields: [], cost: {} };
console.log(`The game ${out.game}: ${seeds} games of ${minutes} minutes for each field\n`);
if (!args.includes("--cost")) {
  for (const [title, names] of Object.entries(FIELDS)) {
    for (const count of counts) {
      const games = Array.from({ length: seeds }, (_, k) => play(Game, names, count, 7 + k * 101, minutes));
      const all = (key) => games.flatMap((x) => x[key]);
      const total = (key) => games.reduce((sum, x) => sum + x[key], 0);
      const share = (key) => mean(games.map((x) => x[key]));
      const tags = total("tags"), time = minutes * seeds;
      const row = { field: title, count, half: games[0].half, tags_a_minute: tags / time, chase_mean_s: mean(all("chases")), chase_worst_s: Math.max(...games.map((x) => x.worst)),
        switches_a_minute: total("switches") / time, switches_a_chase: total("switches") / Math.max(1, tags), edge: share("edge"), edge_even: games[0].even.edge, corner: share("corner"),
        corner_even: games[0].even.corner, middle: share("middle"), nowhere: share("nowhere"), close: share("close") };
      console.log(`${title}, ${count} runners (a field ${(row.half * 2).toFixed(0)} m square)`);
      console.log(`  tags a minute ${row.tags_a_minute.toFixed(1)};  a chase ${row.chase_mean_s.toFixed(1)} s, the worst ${row.chase_worst_s.toFixed(0)} s;  "it" changes his mind ${row.switches_a_minute.toFixed(1)} times a minute (${row.switches_a_chase.toFixed(2)} a chase)`);
      console.log(`  within 2 m of an edge ${pct(row.edge)} (even: ${pct(row.edge_even)}), of a corner ${pct(row.corner)} (even: ${pct(row.corner_even)});  in the middle quarter ${pct(row.middle)} (even: 25.0%)`);
      console.log(`  going nowhere ${pct(row.nowhere)};  on top of another ${pct(row.close)}`);
      if (names.length > 1) {
        row.kinds = names.map((name, k) => {
          const stints = games.flatMap((x) => x.stints[k]), got = games.reduce((sum, x) => sum + x.taken[k], 0), free = games.reduce((sum, x) => sum + x.away[k], 0);
          return { name, tagged_share: got / Math.max(1, tags), it_share: mean(games.map((x) => x.asIt[k])), his_chase_s: mean(games.flatMap((x) => x.chasesBy[k])),
            chased_s: mean(stints), caught_in_2s: stints.filter((s) => s < 2).length / Math.max(1, stints.length), got_away: free / Math.max(1, free + got) };
        });
        console.log(`  each kind is ${pct(1 / names.length)} of the field:`);
        for (const k of row.kinds) console.log(`    ${k.name.padEnd(10)} takes ${pct(k.tagged_share).padStart(6)} of the tags, is "it" ${pct(k.it_share).padStart(6)} of the time (his chases ${k.his_chase_s.toFixed(1).padStart(5)} s);  chased ${k.chased_s.toFixed(1).padStart(4)} s before he is tagged, ${pct(k.caught_in_2s).padStart(6)} of them inside 2 s;  got away ${pct(k.got_away).padStart(6)} of the times "it" went for him`);
      }
      console.log("");
      out.fields.push(row);
    }
  }
}
for (const [title, names] of [["one character", ["roosevelt"]], ["eight characters", Object.keys(CAST)]]) {
  for (const count of [100, 1000]) {
    const ms = Math.min(cost(Game, names, count), cost(Game, names, count), cost(Game, names, count));
    out.cost[`${title}, ${count}`] = ms;
    console.log(`a step, ${title}, ${count} runners: ${ms.toFixed(3)} ms`);
  }
}
if (flag("json", null)) writeFileSync(flag("json"), JSON.stringify(out, null, 1));
