// Forge gallery: is the tag field comfortable on a mid- to low-range phone? The budgets, in one place, and the
// verdict on each number the page shows (tag.js shows them). Plain numbers and no three.js.
//
// The device these are for: a phone of the cheaper half of what people carry (3 to 4 GB of memory shared with its
// graphics chip, a graphics chip of the Adreno 610 or Mali-G52 kind, a 60-a-second screen), in its browser.
// NONE OF THIS WAS MEASURED ON SUCH A PHONE. The limits are the usual rules of thumb for WebGL on phones, each
// with where it comes from, and the page's "Phone test" on the phone itself is the measurement that counts.
export const BUDGET = {
  // One frame on a 60-a-second screen. Arithmetic: 1000 / 60.
  frame_ms: 16.7,
  // A slow frame may miss one refresh and no more (the phone test's own rule for "holds": tag.js, judge()).
  slow_ms: 33.3,
  // The script's share of a frame (the game, the skeletons, placing, handing the draws over). Rule of thumb: the
  // page's own script gets about a quarter of a frame, a half at most; the rest is the browser's and the
  // graphics chip's.
  script_ms: [4, 8],
  // What the graphics chip holds for the page (pictures, meshes, poses). Rule of thumb: a browser tab on a 3 GB
  // phone is thrown out somewhere past 300 to 400 MB, and the phone's memory is the graphics chip's too. Half
  // of the low end of that is comfortable.
  memory_mb: [150, 300],
  // Draws a frame. Rule of thumb for WebGL on phones: each draw costs the script and the driver time, 100 is easy
  // and a few hundred is where frames start to drop.
  draws: [100, 300],
  // Triangles a frame. Rule of thumb for a cheap phone holding 60 a second: 100,000 is easy, 300,000 is the
  // most to ask (and these triangles are skinned to four bones each, which is dearer than a still mesh).
  triangles: [100_000, 300_000],
  // The widest picture a cheap phone's graphics chip takes (MAX_TEXTURE_SIZE; WebGL 2 promises 2048, nearly every
  // phone gives 4096).
  texture_px: 4096,
  // A frame is comfortable using half its time (the rest is room for a warm phone and a busy page), tight up to all.
  share: [0.5, 1],
  // How much slower the phone is than the computer the page is being watched on, when that is not a phone: an
  // ESTIMATE, and the weakest number here. A cheap phone's processor runs script about 4 times slower than a
  // recent laptop's (the gap browser benchmarks show between the two), and its graphics chip draws about 8 times
  // slower than a laptop's built-in one (if anything more: against a new MacBook the gap in graphics benchmarks
  // is wider). What the field costs the graphics chip with nobody on it (Field.emptyField: mostly the browser
  // handing a frame over) is taken as it is; only what the runners add is multiplied. On a phone every time is
  // taken as it is.
  slower: { script: 4, drawing: 8 },
};

export const BANDS = ["comfortable", "tight", "over"];
const band = (value, [easy, most]) => (value <= easy ? 0 : value <= most ? 1 : 2);
const pct = (v) => `${v < 0.1 ? (v * 100).toFixed(1) : Math.round(v * 100)}%`;
const big = (n) => (n >= 1e6 ? `${(n / 1e6).toFixed(1)} million` : Math.round(n).toLocaleString("en"));

// Is the page being watched on a phone? Then its own times are the answer; else they are scaled (BUDGET.slower).
export const onPhone = () => /Android|iPhone|iPad|Mobile/i.test(globalThis.navigator?.userAgent || "");

// What a reading of the field (tag.js: Field.reading) says against the budgets. Every fact is { value, band
// (0 comfortable, 1 tight, 2 over), share (of what is comfortable... of the most allowed), why, raw }.
//   r.script_ms   the script's work in a frame on this device;  r.gpu_ms the wait for the graphics chip to finish
//   r.work_slow_ms the work in the slow 5% of frames;  r.memory { total, fixed, grows, each } in MB
export function judge(r, phone = onPhone()) {
  const s = phone ? { script: 1, drawing: 1 } : BUDGET.slower;
  const how = phone ? "measured on this phone" : `estimated for a cheap phone: this computer's script time times ${s.script}, and what the runners add to its drawing time times ${s.drawing}`;
  const there = phone ? "here" : "on a cheap phone";
  const bare = Math.min(r.bare_ms || 0, r.gpu_ms || 0), runners = (r.gpu_ms || 0) - bare;
  const script = (r.script_ms || 0) * s.script, drawing = bare + runners * s.drawing, frame = script + drawing;
  const cards = /^card/.test(r.way || "");
  const slow = (r.work_slow_ms || 0) * (r.work_ms > 0 ? frame / r.work_ms : 1);
  const facts = {};
  const fact = (key, name, value, bandOf, share, why, raw) => { facts[key] = { key, name, value, band: bandOf, share, why, raw }; };
  fact("frame", "A frame's work", `${frame.toFixed(1)} ms ${there}`, band(frame / BUDGET.frame_ms, BUDGET.share), frame / BUDGET.frame_ms,
    `${pct(frame / BUDGET.frame_ms)} of the ${BUDGET.frame_ms} ms a frame has at 60 a second${frame > BUDGET.frame_ms * BUDGET.share[0] && drawing > script
      ? (cards ? "; nearly all of it is filling pixels (a card's picture is searched by depth), so fewer or smaller pixels help: a pixel look, or the search off far away" : "; nearly all of it is the graphics chip moving and filling triangles") : ""}`,
    `${(r.work_ms || 0).toFixed(2)} ms on this device (${(r.script_ms || 0).toFixed(2)} script, ${(r.gpu_ms || 0).toFixed(2)} drawing, of which ${bare.toFixed(2)} with nobody on the field), shown at ${(r.fps || 0).toFixed(0)} a second`);
  fact("slow", "The slow frames", `${slow.toFixed(1)} ms ${there}`, band(slow, [BUDGET.frame_ms, BUDGET.slow_ms]), slow / BUDGET.slow_ms,
    slow <= BUDGET.frame_ms ? "even the slowest 5% fit in one frame" : slow <= BUDGET.slow_ms ? "the slowest 5% miss a frame now and then" : "the slowest 5% miss more than one frame: it will stutter",
    `${(r.work_slow_ms || 0).toFixed(2)} ms work in the slowest 5% on this device; ${(r.slow_ms || 0).toFixed(1)} ms between those frames`);
  fact("script", "Script", `${script.toFixed(1)} ms ${there}`, band(script, BUDGET.script_ms), script / BUDGET.script_ms[1],
    `the game, the skeletons, placing and handing over the draws: ${pct(script / BUDGET.script_ms[0])} of the ${BUDGET.script_ms[0]} ms that is comfortable`,
    `${(r.game_ms || 0).toFixed(2)} game, ${(r.anim_ms || 0).toFixed(2)} skeletons, ${(r.place_ms || 0).toFixed(2)} placing, ${(r.draw_ms || 0).toFixed(2)} handing over, on this device`);
  const m = r.memory || { total: 0, fixed: 0, grows: 0, widest: 0 };
  const wide = m.widest > BUDGET.texture_px;
  fact("memory", "Held by the graphics chip", `${m.total.toFixed(0)} MB`, wide ? 2 : band(m.total, BUDGET.memory_mb), m.total / BUDGET.memory_mb[1],
    wide ? `a picture ${m.widest} wide is more than a cheap phone takes (${BUDGET.texture_px})`
      : `${pct(m.total / BUDGET.memory_mb[0])} of the ${BUDGET.memory_mb[0]} MB that is comfortable${m.total * 2 <= BUDGET.memory_mb[0] ? `: room for ${Math.floor(BUDGET.memory_mb[0] / Math.max(m.total, 0.01))} fields like this` : m.total > BUDGET.memory_mb[1] ? `, and past the ${BUDGET.memory_mb[1]} MB where a phone's browser may throw the page out` : ""}`,
    `${m.fixed.toFixed(1)} MB for the ${m.each?.length > 1 ? `${m.each.length} characters` : "character"} however many run, ${m.grows.toFixed(2)} MB that grows with the runners`);
  fact("draws", "Draws a frame", big(r.calls || 0), band(r.calls || 0, BUDGET.draws), (r.calls || 0) / BUDGET.draws[1],
    (r.calls || 0) <= BUDGET.draws[0] ? `${BUDGET.draws[0]} is easy for a phone` : `a phone is easy with ${BUDGET.draws[0]} and drops frames past ${BUDGET.draws[1]}`, "counted");
  fact("triangles", "Triangles a frame", big(r.triangles || 0), band(r.triangles || 0, BUDGET.triangles), (r.triangles || 0) / BUDGET.triangles[1],
    (r.triangles || 0) <= BUDGET.triangles[0] ? `${big(BUDGET.triangles[0])} is easy for a cheap phone` : `a cheap phone is easy with ${big(BUDGET.triangles[0])} and gives out past ${big(BUDGET.triangles[1])}`, "counted");
  // the whole answer: the worst band, and the fact nearest (or furthest past) its limit
  const list = Object.values(facts);
  const worst = Math.max(...list.map((f) => f.band));
  const limit = list.filter((f) => f.band === worst).sort((a, b) => b.share - a.share)[0];
  const what = `${limit.name.toLowerCase()} (${limit.value}: ${limit.why})`;
  const line = worst === 0 ? `Comfortable on a mid- to low-range phone. Nearest its limit: ${what}.`
    : worst === 1 ? `Tight on a mid- to low-range phone: it should run, with little to spare. The limit is ${what}.`
      : `Too much for a mid- to low-range phone as it stands. The limit is ${what}.`;
  return { facts, band: worst, limit: limit.key, limit_name: limit.name, line, how, phone };
}
