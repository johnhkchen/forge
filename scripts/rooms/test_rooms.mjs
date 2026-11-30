// Tries the rooms needs engine (gallery/rooms-engine.js) with node: no page, no model, nothing paid.
//
//     node scripts/rooms/test_rooms.mjs
//
// What it shows:
//   answers    every guest has two good answers, different in kind, each four stars or better, in budget, with
//              nothing overlapping; a sensible first try, made without thinking about who they are, comes to
//              about three stars; an empty room is the floor
//   delights   each guest has four, each found by at least one of their answers and by none of the first tries
//              except by luck; a found delight is noticed at an hour of the stay and quoted first in the review;
//              a sound room with no delight in it stays under four stars
//   gentle     one bad moment in a need dents it and does not sink it; the weakest need still weighs most
//   never refused  a thing may overlap another or stick out of the room: the stay goes on, the thing is not
//              used, and a moodlet says so
//   evidence   every moodlet carries the hour and the rule it was judged by; paths, lamps and sight lines where
//              there are any; the guest gets into bed on the open side
//   stacking   ten lamps or ten chairs in a room do not beat a well-designed one, and adding them to a good
//              room never makes it better
//   used       a lamp out of reach of the bed does not count; nor one with no free socket; nor one walled in
//   clutter    a crowded room scores below a sparse, well-placed one bought with the same budget, and its calm
//              and its walkways are what suffer
//   weakest    the lowest need weighs the most: in the sums, and in a good room with only the bed taken out
//   guests     the same room scores differently for two guests, for reasons that are each guest's own
//   glare      direct sun depends on the hour and on which way the window faces; a desk in it gets a
//              "Squinting" moodlet with the hours in it, and sheer curtains cure it
//   the stay   luggage with nowhere to go ends up on the floor; over budget is not a valid room; a thing on
//              another floor is flagged; every position carries its floor; stairs cost the guest who minds them
//   review     kind, specific, built from the moodlets, in the guest's own voice

import { simulate, combine, review, sunPatch, sunAt, momentAt, clock, clockSpan, boxOf, starsFor, RULES } from "../../gallery/rooms-engine.js";
import { CATALOGUE, ROOMS, GUESTS, ANSWERS, KITS } from "../../gallery/rooms-data.js";
import { FIXTURE_GUESTS, LAYOUTS, FIRST_TRIES } from "./fixtures.mjs";

let failed = 0, cases = 0;
function check(label, ok, detail = "") {
  console.log(`    ${ok ? "ok  " : "FAIL"}  ${label}${!ok && detail !== "" ? `  (${String(detail).slice(0, 400)})` : ""}`);
  if (!ok) failed += 1;
}
function group(name, body) { cases += 1; console.log(`  ${name}`); body(); }

const room = (id) => ROOMS.find((r) => r.id === id);
const guest = (id) => [...GUESTS, ...FIXTURE_GUESTS].find((g) => g.id === id);
const stay = (roomId, guestId, items) => simulate(room(roomId), { items }, guest(guestId), CATALOGUE);
const the = (result, id) => result.checks.find((c) => c.id === id);
const need = (result, id) => result.needs.find((n) => n.id === id);
const I = (kind, x, y, rot = 0, more = {}) => ({ kind, x, y, rot, ...more });

/** Set n more of a thing down wherever there is floor, the way someone piling things in would. */
function pile(roomId, items, kind, n) {
  const r = room(roomId), out = [...items];
  const solid = (it) => !CATALOGUE[it.kind].mount && !CATALOGUE[it.kind].flat && it.x !== undefined;
  const hit = (a, b) => a.x0 < b.x1 - 0.011 && b.x0 < a.x1 - 0.011 && a.y0 < b.y1 - 0.011 && b.y0 < a.y1 - 0.011;
  const k = CATALOGUE[kind];
  let placed = 0;
  for (let y = k.d / 2; y <= r.d - k.d / 2 + 1e-6 && placed < n; y += 0.5) {
    for (let x = k.w / 2; x <= r.w - k.w / 2 + 1e-6 && placed < n; x += 0.5) {
      const it = I(kind, x, y);
      if (out.filter(solid).some((other) => hit(boxOf(it, k), boxOf(other, CATALOGUE[other.kind])))) continue;
      out.push(it); placed += 1;
    }
  }
  if (placed < n) throw new Error(`only room for ${placed} of ${n} ${kind}`);
  return out;
}

const GOOD = LAYOUTS["traveller@room-7"]; // a plain traveller's sound room: the mechanics are tested round it
const NINJA = ANSWERS.ninja.find((a) => a.room === "bungalow-5").items;
const good = stay("room-7", "traveller", GOOD);

console.log("rooms: the needs engine");

group("two good answers for every guest", () => {
  check("four or five guests, each a person: a story, wants, a wrinkle, things of their own, delights, a voice", GUESTS.length >= 4 && GUESTS.length <= 5 && GUESTS.every((g) => g.story && g.wants.length >= 2 && g.wants.length <= 3 && g.wrinkle && Object.keys(g.belongings).length >= 2 && g.delights.length >= 3 && g.voice.delight));
  for (const g of GUESTS) {
    const answers = ANSWERS[g.id] || [];
    check(`${g.short}: two answers or more`, answers.length >= 2);
    const lived = answers.map((a) => stay(a.room, g.id, a.items));
    answers.forEach((a, i) => {
      const res = lived[i];
      check(`${g.short}, "${a.name}" (${a.room}): ${res.stars} stars, ${res.cost} of ${g.budget} credits, ${res.delights.filter((d) => d.found).length} of ${res.delights.length} delights`, res.stars >= 4 && res.valid && res.cost <= g.budget, res.problems.join(" ") + " " + res.needs.map((n) => `${n.id} ${n.score.toFixed(2)}`).join(", "));
      check("    everything in it is used: plugged in, standing on something, within reach, nothing left in the case", res.items.every((it) => it.reachable !== false && (!it.needsPower || it.live)) && !res.unplaced.length, JSON.stringify(res.items.filter((it) => it.reachable === false || (it.needsPower && !it.live))) + res.unplaced);
    });
    // Different in kind: another room, or the bed somewhere else and a different set of things bought.
    const [a, b] = answers;
    const bed = (x) => x.items.find((it) => it.kind.startsWith("bed-") && it.kind !== "bed-child");
    const bought = (x) => x.items.filter((it) => !it.kind.startsWith("own:")).map((it) => it.kind).sort().join(",");
    const moved = Math.hypot(bed(a).x - bed(b).x, bed(a).y - bed(b).y) > 1 || bed(a).rot !== bed(b).rot;
    check("    the two are different in kind: another room, or the bed elsewhere and other things bought", a.room !== b.room || (moved && bought(a) !== bought(b)));
    const found = new Set(lived.flatMap((res) => res.delights.filter((d) => d.found).map((d) => d.id)));
    check(`    between them they find every one of ${g.short}'s delights`, g.delights.every((d) => found.has(d.id)), g.delights.filter((d) => !found.has(d.id)).map((d) => d.id));
  }
  check("the catalogue is about thirty things, each with a price", Object.keys(CATALOGUE).length >= 28 && Object.keys(CATALOGUE).length <= 36 && Object.values(CATALOGUE).every((k) => k.price > 0));
  check("every kit is made of catalogue things", KITS.every((kit) => kit.pieces.every(([id]) => CATALOGUE[id])));
  check("an inn room and a garden bungalow, the bungalow with a walk from the lounge", ROOMS.some((r) => r.kind === "inn") && ROOMS.some((r) => r.kind === "bungalow" && r.site.garden && r.site.walk > 0));
});

group("a generous floor, an insightful ceiling", () => {
  for (const g of GUESTS) {
    const t = FIRST_TRIES[g.id], res = stay(t.room, g.id, t.items);
    check(`${g.short}: a sensible first try comes to about three stars (${res.stars})`, res.stars >= 2.5 && res.stars <= 3.5, res.needs.map((n) => `${n.id} ${n.score.toFixed(2)}`).join(", "));
    const empty = stay(t.room, g.id, []);
    check(`    and an empty room is the floor (${empty.stars})`, empty.stars <= 1.5 && empty.stars >= 1);
    // The best answer with their own things left in the case: still a sound room, no longer a four-star one.
    const best = ANSWERS[g.id].map((a) => ({ a, res: stay(a.room, g.id, a.items) })).sort((x, y) => y.res.joy - x.res.joy)[0];
    const plain = stay(best.a.room, g.id, best.a.items.filter((it) => !it.kind.startsWith("own:")));
    check(`    the best answer without their own things falls from ${best.res.stars} to ${plain.stars}: the last stars are for knowing them`, plain.stars < best.res.stars && plain.stars <= 4);
  }
  check("stars run from one to five by halves: 3.5 for a sound room with no delight, 5 for nearly everything", starsFor(0) === 1 && starsFor(1) === 5 && starsFor(0.9 * 0.75) === 3.5 && starsFor(0.95) === 5);
  const traveller = stay("room-7", "traveller", GOOD);
  check(`a guest with no delights is judged on the needs alone (the traveller: ${traveller.stars})`, traveller.joy === traveller.mood && traveller.stars >= 4);
});

group("delights", () => {
  const g = guest("troll"), a = ANSWERS.troll[0], res = stay(a.room, "troll", a.items);
  const cup = res.delights.find((d) => d.id === "his-cup");
  check("the troll's own cup by the kettle is a delight, noticed at tea time", cup.found && Math.abs(cup.t - 16.75) < 0.01 && cup.items.length === 2);
  const m = momentAt(res, 16.9);
  check("at that hour the stay has his reaction to show", m.bubble && m.bubble.id === "his-cup" && /My cup/.test(m.bubble.bubble) && momentAt(res, 16.4).noticed.every((d) => d.id !== "his-cup"));
  const moved = stay(a.room, "troll", a.items.map((it) => (it.kind === "own:teacup" ? { ...it, x: 3.0, y: 0.375 } : it)));
  check("the same cup on the bedside table is only a cup", !moved.delights.find((d) => d.id === "his-cup").found && moved.joy < res.joy);
  const left = stay(a.room, "troll", a.items.filter((it) => it.kind !== "own:teacup"));
  check("left in the case, it is missed, and the moodlet says so", left.unplaced.includes("own:teacup") && /never came out/.test(the(left, "left-in-case:own:teacup").cause));
  const r = review(res, g);
  check("the review quotes the delights first, after the opening", r.lines[1].startsWith("I had not asked, and yet:") && r.loved.length >= 3 && r.text.includes(cup.say), r.text);
  check("their things cost nothing", res.cost === a.items.filter((it) => !it.kind.startsWith("own:")).reduce((sum, it) => sum + CATALOGUE[it.kind].price, 0));
  check("every delight has a hint to go on, a reaction and a line for the review", GUESTS.every((x) => x.delights.every((d) => d.hint && d.bubble && d.say && d.title && typeof d.test === "function")));
  const couple = ANSWERS.lamplighters.map((x) => stay(x.room, "lamplighters", x.items));
  check("the lamplighters' sunset is found two ways: on the patio, and at the west window", couple.every((c) => c.delights.find((d) => d.id === "sunset").found) && ANSWERS.lamplighters[0].items.some((it) => it.kind === "patio-chair") && !ANSWERS.lamplighters[1].items.some((it) => it.kind === "patio-chair"));
  const wake = stay(ANSWERS.lamplighters[1].room, "lamplighters", ANSWERS.lamplighters[1].items.filter((it) => it.kind !== "own:lantern").map((it) => (it.kind === "lamp-floor" ? { ...it, x: 1.65, y: 2.3 } : it)));
  check("the wrinkle bites: with Bram's only lamp in plain sight of the pillow, Odile is woken", the(wake, "early-seat").tone !== "glad" && /Odile/.test(the(wake, "early-seat").title + the(wake, "early-seat").cause), the(wake, "early-seat").cause);
});

group("gentle inside a need", () => {
  const base = stay("room-7", "traveller", GOOD);
  const noAlarm = stay("room-7", "traveller", GOOD.filter((it) => it.kind !== "clock"));
  check(`one gripe in a need of six moments dents it (sleep ${need(base, "sleep").score.toFixed(2)} to ${need(noAlarm, "sleep").score.toFixed(2)}) and does not sink it`, the(noAlarm, "alarm").tone === "gripe" && need(noAlarm, "sleep").score > 0.6 && need(noAlarm, "sleep").score < need(base, "sleep").score - 0.1);
  check(`and the stay falls by half a star or so, not by three (${base.stars} to ${noAlarm.stars})`, base.stars - noAlarm.stars <= 1 && noAlarm.stars < base.stars + 0.01);
});

group("nothing is refused", () => {
  const over = stay("room-7", "traveller", [...GOOD, I("dresser", 2.0, 1.0)]);
  check("a chest of drawers put down on the bed: the stay goes on", over.stay.length === guest("traveller").schedule.length && over.stars >= 1);
  check("neither can be used, and a moodlet says which and why", over.items[0].trouble === "overlaps the chest of drawers" && /overlaps the long sturdy bed, so it can't be used/.test(over.checks.filter((c) => c.id.startsWith("unusable")).map((c) => c.cause).join(" ")) && the(over, "bed").score === 0);
  const out = stay("room-7", "traveller", [...GOOD, I("armchair", 3.6, 3.6)]);
  check("a chair sticking out through the wall is not used either", out.items.at(-1).trouble === "sticks out of the room" && !out.valid);
  const patio = stay("room-7", "traveller", [...GOOD.slice(0, 4), I("patio-chair", 1.0, 3.0)]);
  check("a garden chair in a room with no patio says where it belongs", /belongs out on a patio/.test(patio.problems.join(" ")));
  const turned = [0, 90, 180, 270].map((rot) => stay("room-7", "traveller", [I("bed-long", 2.0, 1.875, rot)]));
  check("a bed can face any of four ways, and each is a stay", turned.every((res) => res.stay.length > 5 && the(res, "bed").score > 0.5) && new Set(turned.map((res) => res.stay.find((p) => p.do === "sleep").at.map((v) => v.toFixed(1)).join())).size === 4);
});

group("evidence, and rules to agree with", () => {
  const res = stay("room-7", "traveller", GOOD);
  check("every moodlet names its rule in plain words", res.checks.every((c) => typeof c.rule === "string" && c.rule.length > 30), res.checks.filter((c) => !c.rule).map((c) => c.id));
  const all = GUESTS.flatMap((g) => [...ANSWERS[g.id].map((a) => stay(a.room, g.id, a.items)), stay(FIRST_TRIES[g.id].room, g.id, FIRST_TRIES[g.id].items), stay("room-2", g.id, [])]).flatMap((r) => r.checks);
  check(`so does every moodlet of every guest (${new Set(all.map((c) => c.id.split(":")[0])).size} kinds, ${Object.keys(RULES).length} rules)`, all.every((c) => c.rule), [...new Set(all.filter((c) => !c.rule).map((c) => c.id))]);
  check("and the hour it was judged at", all.every((c) => typeof c.ev.t === "number"));
  check("the night walk shows its path; glare shows the spot and the hour; the first look shows its five lines of sight", the(res, "night-path:26").ev.path.length >= 2 && the(res, "glare:desk").ev.at.length === 2 && the(res, "first-view").ev.rays.length === 5);
  check("light shows which lamps counted; noise names its source", the(res, "light:desk").ev.lamps.length === 1 && the(stay("room-2", "traveller", GOOD), "quiet:night").ev.noise === "the lounge next door");
  // The open side of the bed: a bed against the west wall is got into from the east, whichever is nearer the door.
  const west = stay("room-7", "traveller", [I("bed-long", 0.875, 1.125)]);
  const side = west.stay.find((p) => p.do === "sleep").at;
  check("a bed against a wall is got into from its open side, not the side nearer the door", side[0] > 1.75, side);
  const mid = stay("bungalow-5", "traveller", [I("bed-double", 2.5, 1.0)]);
  check("with both sides open, the side nearer the bathroom", mid.stay.find((p) => p.do === "sleep").at[0] > 2.5, mid.stay.find((p) => p.do === "sleep").at);
});

group("stacking does not win", () => {
  const bed = [I("bed-long", 2.125, 1.125)];
  const lamps = stay("room-7", "traveller", pile("room-7", bed, "lamp-floor", 10));
  const chairs = stay("room-7", "traveller", pile("room-7", bed, "chair-desk", 10));
  check(`a bed and ten floor lamps (${lamps.mood.toFixed(2)}) is far below the well-designed room (${good.mood.toFixed(2)})`, lamps.mood < good.mood - 0.3);
  check(`a bed and ten chairs (${chairs.mood.toFixed(2)}) is far below the well-designed room`, chairs.mood < good.mood - 0.3);
  const lit = lamps.items.filter((it) => it.live).length;
  check(`of ten lamps, only as many come on as there are sockets in reach (${lit})`, lit < 10 && lit <= room("room-7").outlets.length * 2);
  let last = good.mood, never = true;
  const trail = [];
  for (let n = 1; n <= 10; n++) {
    const more = stay("room-7", "traveller", pile("room-7", GOOD, "lamp-floor", n));
    trail.push(more.mood.toFixed(2));
    if (more.mood > good.mood + 1e-9) never = false;
    last = more.mood;
  }
  check(`adding one to ten floor lamps to the good room never beats it (${trail.join(" ")})`, never);
  check("and with ten of them it is clearly worse", last < good.mood - 0.15, last);
  const seats = stay("room-7", "traveller", pile("room-7", GOOD, "chair-desk", 10));
  check(`ten more chairs in the good room make it worse (${seats.mood.toFixed(2)})`, seats.mood < good.mood - 0.15);
  check("the stacked rooms are also over budget, so they could not be bought", !seats.valid && seats.overBudget > 0);
});

group("only what is used counts", () => {
  const base = [I("bed-long", 2.125, 1.125), I("bedside", 3.25, 0.25)];
  const near = stay("room-7", "traveller", [...base, I("lamp-bedside", 3.125, 0.125)]);
  check("a lamp on the bedside table, by the pillow: lights out from the pillow", the(near, "switch").score === 1 && the(near, "bed-light").tone === "glad", the(near, "bed-light").score);
  const far = stay("room-7", "traveller", [...base, I("dresser", 0.25, 1.5, 270), I("lamp-bedside", 0.25, 1.5)]);
  check("the same lamp across the room, plugged in and working: it does not count", the(far, "switch").score < 0.3 && the(far, "bed-light").tone === "gripe" && far.items[3].live);
  check("and the moodlet says why", /out of reach of the bed/.test(the(far, "switch").cause), the(far, "switch").cause);
  check("the room with the reachable lamp is the better stay", near.mood > far.mood);
  const unplugged = stay("room-7", "traveller", [I("bed-long", 2.375, 2.625, 180), I("bedside", 1.25, 3.5), I("lamp-bedside", 1.25, 3.5)]);
  check("a lamp by the pillow with no socket in reach of its cord never comes on", !unplugged.items[2].live && the(unplugged, "switch").score < 0.3, the(unplugged, "switch").cause);
  const full = stay("room-7", "traveller", [I("lamp-floor", 3.5, 2.0), I("fan", 3.0, 2.75), I("lamp-floor", 2.5, 3.4)]);
  check("an outlet takes two plugs: the third thing in reach of it stays dark", full.items.filter((it) => it.live).length === 2 && !full.items[2].live);
  const walled = stay("room-7", "traveller", [...base, I("lamp-bedside", 3.125, 0.125), I("wardrobe", 3.375, 0.8125, 90), I("wardrobe", 3.375, 1.8125, 90)]);
  check("a bedside table walled in behind wardrobes cannot be got to, so it and its lamp do nothing for the walk to bed", walled.items[1].reachable === false || the(walled, "bedside").score < 1 || the(walled, "clearance").score < 1);
  const floor = stay("room-7", "traveller", [I("bed-long", 2.125, 1.125), I("lamp-bedside", 3.25, 0.25)]);
  check("a table lamp left on the floor is not a lamp", !floor.items[1].live);
});

group("clutter", () => {
  // The same money, spent on more and more things.
  const crowded = [
    I("bed-long", 2.125, 1.125), I("bedside", 3.25, 0.25), I("lamp-bedside", 3.125, 0.125),
    I("bedside", 0.25, 0.25), I("bedside", 0.25, 1.0), I("bedside", 0.875, 2.75), I("bedside", 3.25, 2.75),
    I("rack", 1.5, 2.75), I("rack", 2.5, 3.25, 90), I("rack", 0.5, 1.75),
    I("plant", 0.875, 0.5), I("plant", 3.5, 1.25), I("plant", 2.0, 3.5),
  ];
  const messy = stay("room-7", "traveller", crowded);
  check(`the crowded room costs about what the sparse one does (${messy.cost} and ${good.cost}), both in budget`, Math.abs(messy.cost - good.cost) <= 40 && messy.cost <= guest("traveller").budget && !messy.problems.length, messy.problems.join(" "));
  check(`and scores below it (${messy.mood.toFixed(2)} against ${good.mood.toFixed(2)})`, messy.mood < good.mood - 0.2);
  check("its calm is lower", need(messy, "calm").score < need(good, "calm").score - 0.15, need(messy, "calm").score);
  check("and getting about is harder", need(messy, "ease").score < need(good, "ease").score, need(messy, "ease").score);
  const calmOf = (n) => need(stay("room-7", "traveller", pile("room-7", [I("bed-long", 2.125, 1.125)], "chair-desk", n)), "calm").score;
  const steps = [0, 4, 8, 12].map(calmOf);
  check(`calm only falls as chairs go in (${steps.map((v) => v.toFixed(2)).join(" ")})`, steps.every((v, i) => !i || v <= steps[i - 1] + 1e-9) && steps[3] < steps[0] - 0.4);
  const blocked = stay("room-7", "alder", [I("bed-double", 1.25, 1.0), I("dresser", 2.9, 2.5), I("rack", 2.0, 2.9)]);
  check("a walkway narrower than the guest needs is a squeeze, named in the cause", blocked.checks.some((c) => c.need === "ease" && c.tone === "gripe" && /squeez|no way|blocked/i.test(c.title + c.cause)), blocked.checks.filter((c) => c.need === "ease").map((c) => c.title + ": " + c.cause).join(" | "));
});

group("the weakest need dominates", () => {
  const nine = Array.from({ length: 9 }, () => ({ score: 1, weight: 1 }));
  const one = combine([...nine, { score: 0.1, weight: 1 }]);
  check(`nine needs at 1 and one at 0.1 combine to ${one.toFixed(2)}, nowhere near their plain average of 0.91`, one < 0.35);
  check("ten needs at 0.8 combine to 0.8", Math.abs(combine(Array.from({ length: 10 }, () => ({ score: 0.8, weight: 1 }))) - 0.8) < 1e-9);
  check("raising the best need does less than raising the worst", combine([{ score: 0.3, weight: 1 }, { score: 0.9, weight: 1 }]) < combine([{ score: 0.5, weight: 1 }, { score: 0.7, weight: 1 }]));
  check("a need that matters more to a guest pulls harder", combine([{ score: 0.2, weight: 3 }, { score: 1, weight: 1 }]) < combine([{ score: 0.2, weight: 1 }, { score: 1, weight: 3 }]));
  const noBed = stay("room-7", "traveller", GOOD.filter((it) => it.kind !== "bed-long"));
  const others = noBed.needs.filter((n) => n.id !== "sleep" && n.id !== "light" && n.id !== "ease");
  check(`the good room without its bed: sleep fails and the stay with it (${noBed.mood.toFixed(2)}), though ${others.filter((n) => n.score >= 0.7).length} other needs are still fine`, noBed.mood < 0.3 && others.filter((n) => n.score >= 0.7).length >= 5);
  const lowest = good.needs.slice().sort((a, b) => a.score - b.score)[0];
  check("the mood is never above the plain average of the needs", good.mood <= good.needs.reduce((s, n) => s + n.score * n.weight, 0) / good.needs.reduce((s, n) => s + n.weight, 0) + 1e-9 && good.mood >= lowest.score - 1e-9);
});

group("each guest is different", () => {
  const alder = stay("room-7", "alder", GOOD), troll = stay("room-7", "troll", GOOD);
  check(`the traveller's good room is ${good.stars} stars for the traveller, ${alder.stars} for Mrs Alder, ${troll.stars} for the troll`, good.mood > alder.mood + 0.1 && good.mood > troll.mood + 0.1);
  check("Mrs Alder minds the stairs and the armless chair", /stairs/.test(the(alder, "walk").cause) && alder.checks.some((c) => /no arms/.test(c.cause)));
  check("the troll minds the doorway, and has nowhere for his trunk", the(troll, "headroom").tone === "gripe" && the(troll, "case:his trunk").tone === "gripe");
  check("neither of those is a moodlet of the traveller's", !the(good, "headroom") && the(good, "walk").tone !== "gripe");
  const ninjaItems = NINJA;
  const far = stay("bungalow-5", "ninja", ninjaItems), nearLounge = stay("bungalow-1", "ninja", ninjaItems);
  check(`the same furniture in the bungalow by the lounge is a worse stay for the ninja (${nearLounge.mood.toFixed(2)} against ${far.mood.toFixed(2)})`, nearLounge.mood < far.mood - 0.08);
  check("because of where it is", the(nearLounge, "tucked-away").score < the(far, "tucked-away").score - 0.4);
  const old = stay("bungalow-5", "alder", ninjaItems), oldNear = stay("bungalow-1", "alder", ninjaItems);
  check("but for Mrs Alder, carrying a bag, the near bungalow has the better walk", the(oldNear, "walk").score > the(old, "walk").score + 0.3);
  const best = [...GUESTS, ...FIXTURE_GUESTS].map((g) => stay("room-7", g.id, GOOD).mood);
  check("no two guests score the traveller's room the same", new Set(best.map((m) => m.toFixed(3))).size === best.length, best.map((m) => m.toFixed(2)).join(" "));
});

group("glare depends on the hour and the window", () => {
  const west = room("room-2"), east = room("room-7");
  check("no sun at night", sunAt(2) === null && sunAt(22) === null && sunAt(13) !== null);
  check("a west window has direct sun at 4 pm and none at 9 am", !!sunPatch(west, west.windows[0], 16) && !sunPatch(west, west.windows[0], 9));
  check("an east window has it at 9 am and not at 4 pm", !!sunPatch(east, east.windows[0], 9) && !sunPatch(east, east.windows[0], 16));
  const reach = (hour) => { const quad = sunPatch(west, west.windows[0], hour); return Math.max(...quad.map((p) => p[0])); };
  check(`the low sun reaches further into the room (${reach(15).toFixed(1)} m at 3 pm, ${reach(19).toFixed(1)} m at 7 pm)`, reach(19) > reach(15) + 1);
  // A desk under the west window of Room 2, used from 5:45 to 7:45 pm.
  const set = [I("bed-long", 3.5, 2.0, 90), I("desk", 0.3125, 1.75, 270), I("chair-desk", 0.875, 1.75, 90), I("lamp-desk", 0.25, 1.375)];
  const squint = the(stay("room-2", "traveller", set), "glare:desk");
  check(`at the west window: "${squint.title}: ${squint.cause}"`, squint.tone === "gripe" && squint.title === "Squinting" && /glare on the desk, \d/.test(squint.cause) && /pm/.test(squint.cause));
  const sheer = the(stay("room-2", "traveller", [...set, { kind: "sheer", window: 0 }]), "glare:desk");
  check("sheer curtains at that window cure it", sheer.score === 1);
  const moved = the(stay("room-2", "traveller", [I("bed-long", 3.5, 2.0, 90), I("desk", 1.5, 3.6875, 180), I("chair-desk", 1.5, 3.125, 0), I("lamp-desk", 1.125, 3.75)]), "glare:desk");
  check("so does moving the desk out of the sun's path", moved.score > squint.score + 0.5, moved.cause);
  const morning = the(stay("room-7", "traveller", [I("bed-long", 2.125, 1.125), I("desk", 3.4375, 1.625, 90), I("chair-desk", 2.875, 2.6, 270), I("desk", 3.4375, 2.9, 90)]), "glare:desk");
  check("the same hours at an east window: no glare, the sun is on the other side of the house", !morning || morning.score === 1, morning && morning.cause);
  const late = NINJA.filter((it) => it.kind !== "blackout");
  const woken = the(stay("bungalow-5", "ninja", late), "dark");
  check(`without blackout, a guest who sleeps late is woken by the sun, and told when: "${woken.cause}"`, woken.tone === "gripe" && /am/.test(woken.cause));
});

group("the stay", () => {
  const bare = stay("room-7", "traveller", [I("bed-long", 2.125, 1.125)]);
  check("a case with nowhere to go ends up on the floor, and is in the way from then on", bare.luggage[0].where === "floor" && !!bare.luggage[0].box && the(bare, "case:a carpet bag").tone === "gripe");
  check("with a luggage rack it has a place", good.luggage[0].where === "spot");
  const troll = stay("bungalow-5", "troll", [I("bed-long", 1.0, 3.0, 270), I("rack", 2.0, 0.25)]);
  check("the troll's trunk is too big for a rack", troll.luggage[0].where === "floor");
  const rich = stay("room-7", "traveller", [...GOOD, I("armchair", 1.2, 3.2)]);
  check("over budget is not a room that can be checked out of", !rich.valid && rich.overBudget === rich.cost - guest("traveller").budget);
  const upstairs = stay("room-7", "traveller", [...GOOD.slice(0, 3), { ...GOOD[4], floor: 0 }]);
  check("a thing on another floor is flagged and not used", /another floor/.test(upstairs.problems.join(" ")) && the(upstairs, "desk").score < 0.5);
  check("every part of the stay says which floor it is on (Room 7 is one up)", good.stay.every((p) => p.floor === 1) && momentAt(good, 18).floor === 1 && stay("room-2", "traveller", GOOD).stay.every((p) => p.floor === 0));
  check("stairs are a link with a cost, paid by the guest who minds them", room("room-7").site.links[0].kind === "stairs" && the(stay("room-7", "alder", GOOD), "walk").score < the(good, "walk").score - 0.3);
  check("the day runs in order, arrival to leaving, with no gaps a clock could fall into", good.stay.every((p, i) => p.t1 > p.t0 && (!i || p.t0 >= good.stay[i - 1].t1)) && good.stay[0].do === "arrive" && good.stay.at(-1).do === "leave");
  const walked = good.stay.find((p) => p.do === "night");
  check("the walk to the bathroom at night is a path through the room, there and back", walked.path.length >= 3 && walked.back);
  check("the guest is somewhere in the room at every hour", [17.1, 19, 22, 26.1, 28.9].every((t) => { const m = momentAt(good, t); return m.at[0] >= 0 && m.at[0] <= 3.75 && m.at[1] >= 0 && m.at[1] <= 3.75; }));
  check("moodlets come with the stay: none before arrival is over, more by morning", momentAt(good, 17.01).felt.length < momentAt(good, 29).felt.length);
  check("the clock reads like a person would say it", clock(15) === "3 pm" && clock(27.5) === "3:30 am" && clock(12) === "12 pm" && clockSpan(15, 17) === "3–5 pm" && clockSpan(23, 25) === "11 pm – 1 am");
  const noisy = stay("room-2", "traveller", GOOD);
  check("next to the lounge an early sleeper is kept awake, and the moodlet says by what and when", the(noisy, "quiet:night").tone === "gripe" && /the lounge next door, 9:30 pm/.test(the(noisy, "quiet:night").cause), the(noisy, "quiet:night").cause);
});

group("the review", () => {
  const r = review(good, guest("traveller"));
  check("a good stay: the guest's own opening, and what they were glad of, by name", r.lines[0] === guest("traveller").voice.open.high && /I was glad of/.test(r.text) && r.glad.length >= 2);
  check("built from templates and the moodlet log alone: the same stay always gives the same words", review(stay("room-7", "traveller", GOOD), guest("traveller")).text === r.text);
  check("it names things from the moodlet log", r.glad.every((c) => good.checks.includes(c) && r.text.includes(c.say)));
  const bad = stay("room-2", "traveller", [I("bed-single", 3.0, 1.0)]);
  const sad = review(bad, guest("traveller"));
  check("a poor stay is still kind, and says what would have helped", sad.wishes.length >= 1 && /next time/.test(sad.text) && /thank/i.test(sad.text), sad.text);
  check("no review is harsh", [...GUESTS, ...FIXTURE_GUESTS].every((g) => !/terrible|awful|worst|hate|disgust|never again/i.test(review(stay("room-2", g.id, []), g).text)));
  const ninja = review(stay("bungalow-5", "ninja", NINJA), guest("ninja"));
  check("the ninja never speaks: his review is a print, described by the front desk", /never says a word/.test(ninja.text) && !/\bI\b/.test(ninja.text), ninja.text);
  check("two guests in the same room write different reviews", review(stay("room-7", "alder", GOOD), guest("alder")).text !== r.text);
});

console.log(failed ? `${failed} rooms checks failed` : `the ${cases} rooms cases passed`);
process.exit(failed ? 1 : 0);
