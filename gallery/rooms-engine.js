// Rooms: the needs engine. No page, no drawing: a room, what is in it and a guest go in; the guest's whole
// stay comes out (where they went, how each part of it felt and why, a score for each need, one mood).
// gallery/rooms.js draws it; scripts/rooms/test_rooms.mjs tests it with node.
//
// The rules that stop a room being "won" by piling things in:
//   used      a thing helps only when the guest's day uses it, where and when it is needed (a lamp across the
//             room does nothing for reading in bed; a lamp with no free socket never comes on)
//   clutter   floor covered and things to look at both count against calm, and walkways need clearance
//   weakest   the needs are combined so the lowest one weighs the most (combine(), below)
//   the stay  arrival, evening, night and morning are each lived: sun through the windows by the hour, lamps,
//             noise through walls, doors and windows by the hour, warmth, who can see in
//   luggage   every piece the guest brings needs somewhere to go, or it ends up on the floor
//   real      every item is a kind of real thing with a footprint, a price and plain effects (rooms-data.js)
//   guests    each guest weighs the needs differently, keeps different hours and has a different body
//   budget    the room has to be bought with what the booking allows
//
// Round two, on top of those:
//   delights  each guest has a few things they would love, tied to who they are and what they brought
//             (guest.delights, each a small test over the room). Found ones are noticed during the stay, quoted
//             first in the review, and are what lifts a sound room from about four stars to five.
//   their things  a guest's belongings (guest.belongings) are things the player places, free, like any other
//   gentle    inside one need a single bad moment dents the score and does not sink it; across needs the
//             weakest still weighs most
//   evidence  every moodlet carries what it was judged on (`ev`: the hour, the spot, the path walked, the lamps,
//             the line of sight) and the rule it came from in plain words (`rule`), so the page can show why
//   never refused  a thing may be put anywhere. One that overlaps another or sticks out of the room is simply
//             not usable, and the stay says so
//
// Measures: metres, x to the east, y to the south, the room's north-west corner at 0,0. Hours: 15 is 3 pm on the
// day of arrival, 27 is 3 am that night, 33 is 9 the next morning.
//
// Floors. Every floor is flat, and a room sits whole on one floor (room.floor; 0 is the ground). Every position
// the engine gives back carries that floor, and the walking grid and the light are worked out per floor (the
// grid cache is keyed by floor). Stairs and lifts are not walked: they are scripted links between floors
// (room.site.links, each { kind: "stairs" | "lift", floors: [from, to] }) that cost something to use: more with
// luggage, more for an unsteady guest (guest.walk.stairs), and footsteps on the floor above come down as noise
// (a noise source with through: "ceiling"). When a stay spans floors, a link joins one floor's grid to the next.
// Outdoors (the patio, later the garden) is its own layer on a floor: flat here, a zone things marked outdoor go in.

export const CELL = 0.125;          // the walking grid
export const SOCKETS = 2;           // per outlet
const CORD = 1.75;                  // how far a plug reaches
const REACH = 0.7;                  // an arm's reach from the pillow
const SQUEEZE = 0.18;               // half the gap a guest can sidle through
const CEILING_LUX = 110;            // the big light every room has, switched at the door
const POWER = -2, LOWEST = 0.05;    // how the needs are combined: the weakest weighs most
const DENT = 0.25;                  // inside one need: three parts the average of its moments, one part the worst of them
const DELIGHT_SHARE = 0.25;         // how much of the final joy is the guest's delights

export const NEEDS = [
  { id: "sleep", name: "Sleep" },
  { id: "light", name: "Light" },
  { id: "quiet", name: "Quiet" },
  { id: "privacy", name: "Privacy" },
  { id: "luggage", name: "Luggage" },
  { id: "arrival", name: "Arrival" },
  { id: "ease", name: "Getting about" },
  { id: "calm", name: "Calm" },
  { id: "comfort", name: "Comfort" },
  { id: "purpose", name: "Their own thing" },
  { id: "character", name: "Feels like the inn" },
];

/** Every moodlet's rule, in plain words, by the first part of its id. The page shows it beside the moodlet. */
export const RULES = {
  "walk": "The walk from the front desk to the door: a short garden walk is a pleasure, a long one with heavy bags is not, and each flight of stairs costs the guests who mind stairs.",
  "headroom": "A tall guest needs the doorway and the ceiling to clear their head. These are parts of the room, not of the furniture.",
  "first-view": "Five lines of sight fan out from the open door, the middle ones counting most. A window, an armchair, flowers, a print or a plant are a good first look; a bare wall is flat; the bed, the bathroom door, or anything a step inside the door is a poor one.",
  "welcome": "A jar of flowers or a tea tray that can be seen from the door is a small welcome.",
  "tucked-away": "Each guest wants a certain distance from the lounge. The room's place is compared with it.",
  "way-in": "The guest walks from the door to where the luggage goes. The way must be as wide as the guest; sidling counts against it.",
  "case": "A suitcase wants a luggage rack or a bench to lie open on. With neither it goes on the floor, where it is in the way.",
  "hanging": "Clothes that hang need hooks or a wardrobe the guest can get to; long clothes need the wardrobe.",
  "drawers": "Folded clothes need drawers or shelves the guest can get to.",
  "desk": "Desk work needs a desk and a seat at its front.",
  "desk-socket": "A guest who plugs in at the desk needs a free socket within 1.25 m of it. Each outlet has two sockets.",
  "light": "Light at a spot is daylight from the windows plus the lamps that reach it. A lamp only counts if it is plugged in, standing on something, and somewhere the guest can get to. With too little, the big ceiling light is used, which is never better than half marks.",
  "glare": "Direct sun through a bare window makes a patch on the floor that moves with the hour. If the spot, or the person sitting at it, is in the patch while it is being used, that is glare. Sheer curtains cure it.",
  "quiet": "Noise comes through a named wall, the door or a window at set hours, and fades with distance from it. Heavy furniture against a shared wall, a door seal, or drawn blackout curtains soften it.",
  "warmth": "The room has a temperature by the hour; sun through bare windows adds to it. A fan within 2.5 m cools a guest who is too warm; a blanket on the bed or chair warms one who is cold.",
  "seat": "Sitting wants a proper seat: an armchair is best, a desk chair or bench is half as good, the edge of the bed is poor.",
  "two-seats": "Two people sitting together need two seats within 2 m of each other.",
  "window-seat": "A seat within 1.9 m of a window has a view by day.",
  "tea": "Tea needs the kettle on a surface, plugged in, with a seat within 2.25 m. A surface at least 0.7 m high is better than a low one.",
  "bed": "The bed must sleep the party, be long and strong enough for the guest, and have a side that can be walked to.",
  "both-sides": "Two people sharing a bed each want a side they can walk to.",
  "dark": "With no blackout at a window, daylight wakes the guest soon after sunrise, and any light outside shines in all night. How much that matters depends on how late they mean to sleep.",
  "switch": "A lamp counts as switchable from bed if it is within 0.7 m of the pillow and works. Otherwise it is the ceiling light and a walk back in the dark.",
  "bedside": "A surface touching the head of the bed is somewhere for a glass of water.",
  "alarm": "A guest with an early start wants an alarm clock on a surface within reach of the pillow.",
  "night-warmth": "The coldest or warmest hour of the night, felt in bed. A fan near the bed or a blanket on it helps.",
  "night-path": "At night the guest walks from the open side of the bed to the bathroom door. The way must be as wide as the guest and not long.",
  "trips": "Along that night path: a cord crossing it, a case on the floor beside it, a small thing left on the floor, or (for an unsteady guest) the edge of a rug.",
  "night-light": "A night light within 2.5 m of the night path shows the way without waking anyone. A lamp by the pillow is second best when someone else is asleep.",
  "bed-light": "Reading in bed uses only the lamps within reach of the pillow. Two readers want one each side.",
  "mirror": "A guest who dresses up wants a tall mirror in good light.",
  "morning-light": "A guest who likes the morning wants daylight to reach the bed once the curtains are open.",
  "floor": "The share of the floor under furniture: up to about a third is easy; past half it is crowded.",
  "busy": "Everything in the room adds a little to look at, patterned things a little more. Spread over the room's area, too much is busy.",
  "clearance": "The ways a guest walks most (door to bed, bed to window, door to bathroom) must each be as wide as the guest.",
  "shower": "An unsteady guest wants a shower to walk into, not a bath to step over.",
  "motif": "Two or three things in the house pattern say where you are. None could be anywhere; four or more is too much.",
  "touches": "A print that can be seen from the door or the pillow, a fern within 1.6 m of a window, flowers on a surface: each kind counts once.",
  "bed-from-door": "If the pillow can be seen from the open door, the guest is on show to the corridor or the path.",
  "overlooked": "A window people pass looks in on the bed unless it has curtains or something tall stands between.",
  "play-floor": "A small child plays on the largest clear square of floor: 1.6 m across is plenty.",
  "outlets-covered": "With a small child, open sockets want covers.",
  "safe-reach": "With a small child: a kettle on a surface under 0.7 m, or a floor lamp or fan beside the play floor, can be pulled over.",
  "child-bed": "A child needs a bed of their own that can be seen from the grown-ups' pillow, within 3.5 m.",
  "child-dark": "A child's bedtime comes before sunset, so daylight on the small bed keeps them up.",
  "lamp-off-child": "After the child's bedtime, the grown-ups' reading lamp must not be within 2.2 m of the small bed in plain sight of it.",
  "practice-floor": "Dance practice wants 2 m of clear floor round the practice board (or the largest clear square, if the board is still in its case).",
  "practice-mirror": "A tall mirror within 3.2 m of the practice floor, in plain sight of it.",
  "practice-light": "Lamplight on the practice floor at midnight.",
  "full-out": "Heels at midnight carry through the floor to whoever is below (a rug under the board cuts that by two thirds) and through a shared wall, less with distance.",
  "darkroom-dark": "Developing prints needs blackout at every window.",
  "darkroom-bench": "The trays want a surface a metre wide.",
  "safelight": "A small lamp within 1.6 m of the trays.",
  "darkroom-water": "A short clear walk from the trays to the bathroom tap.",
  "garden-seat": "Watching the garden wants a seat within 1.9 m of a window that looks onto it.",
  "unseen": "To watch unseen, that window needs sheer curtains, or to be one nobody passes.",
  "watch-glare": "Direct sun on the garden seat while it is in use is glare.",
  "patio-seats": "Sitting out wants two garden chairs within 2.2 m of each other, and a table touching one of them.",
  "patio-private": "A patio the path passes is in plain view unless a screen or a tall plant stands between the seats and the path.",
  "early-seat": "When one of two is up early, they want a seat with light that does not reach the sleeper: a lamp more than 3 m from the pillow or hidden from it by something tall, or a seat outside.",
  "left-in-case": "A belonging the guest brought and found no place for stays in the case.",
  "unusable": "Two things on top of each other, or a thing sticking out of the room, cannot be used until they are moved.",
};

const mountOf = (kind) => kind.mount || "floor";
const clamp01 = (v) => Math.max(0, Math.min(1, v));
const ramp = (v, zero, one) => clamp01((v - zero) / (one - zero)); // 0 at `zero`, 1 at `one`, either way round
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);

// ---------- the clock ----------

export function clock(t) {
  const h = ((t % 24) + 24) % 24;
  let hour = Math.floor(h + 1e-6);
  const mins = Math.round((h - hour) * 60);
  const half = hour < 12 ? "am" : "pm";
  hour = hour % 12 || 12;
  return `${hour}${mins ? ":" + String(mins).padStart(2, "0") : ""} ${half}`;
}

export function clockSpan(t0, t1) {
  const a = clock(t0), b = clock(t1);
  if (a === b) return a;
  return a.slice(-2) === b.slice(-2) ? `${a.slice(0, -3)}–${b}` : `${a} – ${b}`;
}

// ---------- combining needs: the weakest weighs the most ----------

/** A weighted power mean leaning hard on the low scores: all at 0.8 gives 0.8; nine at 1 and one at 0.1 gives about 0.3. */
export function combine(parts, power = POWER) {
  let weight = 0, sum = 0;
  for (const p of parts) {
    if (!(p.weight > 0)) continue;
    weight += p.weight;
    sum += p.weight * Math.pow(Math.max(p.score, LOWEST), power);
  }
  return weight ? Math.pow(sum / weight, 1 / power) : 0;
}

// ---------- shapes ----------

const FRONT = { 0: [0, 1], 90: [-1, 0], 180: [0, -1], 270: [1, 0] }; // where a thing faces, by its turn
const frontOf = (it) => FRONT[((it.rot % 360) + 360) % 360] || FRONT[0];
const rightOf = (it) => { const f = frontOf(it); return [f[1], -f[0]]; };

export function boxOf(it, kind) {
  const turned = (it.rot || 0) % 180 !== 0;
  const hw = (turned ? kind.d : kind.w) / 2, hd = (turned ? kind.w : kind.d) / 2;
  return { x0: it.x - hw, y0: it.y - hd, x1: it.x + hw, y1: it.y + hd };
}

/** A box given in the thing's own terms: u across it (to its right), v out of its front. */
function localBox(it, u0, u1, v0, v1) {
  const f = frontOf(it), r = rightOf(it);
  const a = [it.x + r[0] * u0 + f[0] * v0, it.y + r[1] * u0 + f[1] * v0];
  const b = [it.x + r[0] * u1 + f[0] * v1, it.y + r[1] * u1 + f[1] * v1];
  return { x0: Math.min(a[0], b[0]), y0: Math.min(a[1], b[1]), x1: Math.max(a[0], b[0]), y1: Math.max(a[1], b[1]) };
}

const inBox = (p, b, pad = 0) => p[0] >= b.x0 - pad && p[0] <= b.x1 + pad && p[1] >= b.y0 - pad && p[1] <= b.y1 + pad;
const boxInBox = (a, b, slack = 0.011) => a.x0 >= b.x0 - slack && a.y0 >= b.y0 - slack && a.x1 <= b.x1 + slack && a.y1 <= b.y1 + slack;
const overlap = (a, b, slack = 0.011) => a.x0 < b.x1 - slack && b.x0 < a.x1 - slack && a.y0 < b.y1 - slack && b.y0 < a.y1 - slack;
const toBox = (p, b) => Math.hypot(Math.max(b.x0 - p[0], 0, p[0] - b.x1), Math.max(b.y0 - p[1], 0, p[1] - b.y1));
const boxGap = (a, b) => Math.hypot(Math.max(a.x0 - b.x1, 0, b.x0 - a.x1), Math.max(a.y0 - b.y1, 0, b.y0 - a.y1));
const centre = (b) => [(b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2];

function toSegment(p, a, b) {
  const dx = b[0] - a[0], dy = b[1] - a[1];
  const along = clamp01(((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy || 1));
  return Math.hypot(p[0] - a[0] - dx * along, p[1] - a[1] - dy * along);
}

/** How far along a ray (from p, direction v) it meets a box; Infinity if it misses. */
function rayBox(p, v, b) {
  let near = 0, far = Infinity;
  for (const [o, d, lo, hi] of [[p[0], v[0], b.x0, b.x1], [p[1], v[1], b.y0, b.y1]]) {
    if (Math.abs(d) < 1e-9) { if (o < lo || o > hi) return Infinity; continue; }
    const t0 = (lo - o) / d, t1 = (hi - o) / d;
    near = Math.max(near, Math.min(t0, t1));
    far = Math.min(far, Math.max(t0, t1));
  }
  return near <= far ? near : Infinity;
}

/** Can one point be seen from another, past the tall things? */
function sees(a, b, tall) {
  const len = dist(a, b);
  if (len < 1e-6) return true;
  const v = [(b[0] - a[0]) / len, (b[1] - a[1]) / len];
  return !tall.some((t) => rayBox(a, v, t.box) < len - 0.05);
}

// ---------- walls, doors and windows ----------

const WALLS = {
  N: { faces: 0, normal: [0, 1], at: (room, s) => [s, 0] },
  E: { faces: 90, normal: [-1, 0], at: (room, s) => [room.w, s] },
  S: { faces: 180, normal: [0, -1], at: (room, s) => [s, room.d] },
  W: { faces: 270, normal: [1, 0], at: (room, s) => [0, s] },
};

/** A door, window or outlet on a wall, as points in the room. */
export function opening(room, o) {
  const wall = WALLS[o.wall];
  const a = wall.at(room, o.at), b = wall.at(room, o.at + (o.width || 0));
  return { a, b, mid: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], normal: wall.normal, faces: o.faces ?? wall.faces };
}
const inward = (room, o, by) => { const g = opening(room, o); return [g.mid[0] + g.normal[0] * by, g.mid[1] + g.normal[1] * by]; };
const wallLength = (room, wall) => (wall === "N" || wall === "S" ? room.w : room.d);
const toWall = (room, wall, p) => ({ N: p[1], S: room.d - p[1], W: p[0], E: room.w - p[0] })[wall];

// ---------- the sun ----------

const SUNRISE = 6, SUNSET = 20;
/** Where the sun is at an hour of the day: its compass bearing and its height, in degrees. Null at night. */
export function sunAt(hour) {
  const h = ((hour % 24) + 24) % 24;
  if (h <= SUNRISE || h >= SUNSET) return null;
  const part = (h - SUNRISE) / (SUNSET - SUNRISE);
  return { bearing: 90 + 180 * part, height: 62 * Math.sin(Math.PI * part) };
}
const sky = (hour) => { const sun = sunAt(hour); return sun ? Math.sin((sun.height / 62) * (Math.PI / 2)) : 0; };

/** The patch of direct sun a window throws into the room at table height, as four corners. Null when the sun is not in that window. */
export function sunPatch(room, win, hour) {
  const sun = sunAt(hour);
  if (!sun) return null;
  const g = opening(room, win);
  const rad = (deg) => (deg * Math.PI) / 180;
  if (Math.cos(rad(sun.bearing - g.faces)) < 0.15 || sun.height < 2) return null;
  const v = [-Math.sin(rad(sun.bearing)), Math.cos(rad(sun.bearing))]; // the way the light travels over the floor
  const run = 1 / Math.tan(rad(sun.height));
  const from = Math.max(0, (win.sill ?? 0.9) - 0.75) * run, to = Math.min(7, ((win.head ?? 2.1) - 0.75) * run);
  return [g.a, g.b, g.b, g.a].map((p, i) => { const d = i < 2 ? from : to; return [p[0] + v[0] * d, p[1] + v[1] * d]; });
}

function inPatch(p, quad) {
  let sign = 0;
  for (let i = 0; i < 4; i++) {
    const a = quad[i], b = quad[(i + 1) % 4];
    const cross = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]);
    if (Math.abs(cross) < 1e-9) continue;
    if (sign && Math.sign(cross) !== sign) return false;
    sign = Math.sign(cross);
  }
  return true;
}

// ---------- reading the room ----------

/** Everything the stay needs to know about a room with these things in it, before anyone arrives. */
function setUp(room, layout, guest, catalogue) {
  const indoors = { x0: 0, y0: 0, x1: room.w, y1: room.d };
  const patio = room.patio || null;
  const problems = [];
  const items = (layout.items || []).map((raw, n) => {
    // A thing this guest's catalogue does not hold (another guest's belonging, say) is left out of the stay.
    const kind = catalogue[raw.kind] || { name: "something that is not here", price: 0, vis: 0, mount: "fitted" };
    const mount = kind.mount || "floor";
    const it = { n, id: raw.kind, kind, mount, floor: raw.floor ?? room.floor ?? 0, name: (kind.plain || kind.name).toLowerCase(), x: raw.x, y: raw.y, rot: raw.rot || 0, motif: !!raw.motif && !!kind.motifable, window: raw.window };
    if (mount !== "fitted" && mount !== "window") it.box = boxOf(it, kind);
    return it;
  });
  const cost = items.reduce((sum, it) => sum + it.kind.price, 0);

  for (const it of items) {
    if (!it.box) continue;
    if (it.floor !== (room.floor ?? 0)) { problems.push(`The ${it.name} is on another floor.`); it.misplaced = true; it.trouble = "on another floor"; continue; }
    it.outside = !!patio && boxInBox(it.box, patio);
    // Small things go wherever the thing they stand on goes, indoors or out.
    const where = it.kind.outdoor === "only" ? [patio] : it.kind.outdoor === "both" || mountOf(it.kind) === "top" ? [indoors, patio] : [indoors];
    if (!where.some((z) => z && boxInBox(it.box, z))) {
      problems.push(it.kind.outdoor === "only" ? `The ${it.name} belongs out on a patio.` : `The ${it.name} is not fully inside the room.`);
      it.misplaced = true;
      it.trouble = it.kind.outdoor === "only" ? "belongs on a patio" : "sticks out of the room";
    }
  }
  const floor = items.filter((it) => it.mount === "floor" && !it.kind.flat && !it.misplaced);
  for (let i = 0; i < floor.length; i++) {
    for (let j = i + 1; j < floor.length; j++) {
      if (!overlap(floor[i].box, floor[j].box)) continue;
      problems.push(`The ${floor[i].name} and the ${floor[j].name} are on top of each other, so neither can be used.`);
      floor[i].clash = floor[j]; floor[j].clash = floor[i];
      floor[i].trouble = `overlaps the ${floor[j].name}`; floor[j].trouble = `overlaps the ${floor[i].name}`;
    }
  }

  // Curtains hang on a window; small things sit on something.
  const windows = room.windows.map((win, n) => ({ ...win, n, g: opening(room, win), sheer: null, blackout: null }));
  for (const it of items.filter((x) => x.mount === "window")) {
    const win = windows[it.window];
    if (!win) { problems.push(`The ${it.name} have no window to hang at.`); continue; }
    if (win[it.kind.curtain]) { it.spare = true; continue; }
    win[it.kind.curtain] = it;
  }
  for (const it of items.filter((x) => x.mount === "top")) {
    const soft = it.kind.tops === "soft";
    it.on = floor.find((s) => (soft ? s.kind.soft : s.kind.surface) && inBox([it.x, it.y], s.box)) || null;
  }

  // Plugs: each outlet takes two, first come first served, and a cord only reaches so far.
  const outlets = room.outlets.map((o, n) => ({ n, at: opening(room, o).mid, used: [] }));
  for (const it of items.filter((x) => x.kind.power && !x.misplaced)) {
    const near = outlets.filter((o) => o.used.length < SOCKETS && dist(o.at, [it.x, it.y]) <= (it.kind.cord || CORD)).sort((a, b) => dist(a.at, [it.x, it.y]) - dist(b.at, [it.x, it.y]))[0];
    if (near) { near.used.push(it.n); it.outlet = near; }
    it.live = !!near && (it.mount !== "top" || !!it.on);
  }
  for (const it of items) if (it.kind.lamp && !it.kind.power && !it.misplaced) it.live = it.mount !== "top" || !!it.on; // a lantern needs no plug

  const ctx = {
    room, guest, catalogue, items, floor, level: room.floor ?? 0, windows, outlets, problems, cost, indoors, patio,
    tall: floor.filter((it) => it.kind.tall),
    fitted: (flag) => items.some((it) => it.mount === "fitted" && it.kind[flag]),
    grids: new Map(), fields: new Map(), luggageOnFloor: [],
    checks: [], legs: [],
  };
  ctx.blockers = () => [...floor.map((it) => ({ box: it.box, name: it.name })), ...ctx.luggageOnFloor];
  return ctx;
}

// ---------- walking ----------

function gridFor(ctx, radius) {
  const key = `${ctx.level}:${radius.toFixed(3)}`; // one grid per floor and body width
  if (ctx.grids.has(key)) return ctx.grids.get(key);
  const { room, patio } = ctx;
  const wide = room.w, deep = patio ? patio.y1 : room.d;
  const nx = Math.ceil(wide / CELL), ny = Math.ceil(deep / CELL);
  const margin = Math.min(radius, 0.3);
  const zones = [{ x0: margin, y0: margin, x1: room.w - margin, y1: room.d - margin }];
  if (patio) {
    zones.push({ x0: patio.x0 + margin, y0: patio.y0 + margin, x1: patio.x1 - margin, y1: patio.y1 - margin });
    const door = opening(room, room.windows.find((w) => w.door));
    zones.push({ x0: door.a[0] + margin, y0: room.d - margin - 0.01, x1: door.b[0] - margin, y1: patio.y0 + margin + 0.01 });
  }
  const blockers = ctx.blockers();
  const free = new Uint8Array(nx * ny);
  for (let j = 0; j < ny; j++) {
    for (let i = 0; i < nx; i++) {
      const p = [(i + 0.5) * CELL, (j + 0.5) * CELL];
      if (!zones.some((z) => inBox(p, z))) continue;
      if (blockers.some((b) => toBox(p, b.box) < Math.max(radius, 1e-6))) continue;
      free[j * nx + i] = 1;
    }
  }
  const grid = { nx, ny, free, radius, floor: ctx.level, point: (c) => [((c % nx) + 0.5) * CELL, (Math.floor(c / nx) + 0.5) * CELL] };
  ctx.grids.set(key, grid);
  return grid;
}

function nearestFree(grid, p, within) {
  let best = -1, bestD = within;
  const ci = Math.floor(p[0] / CELL), cj = Math.floor(p[1] / CELL), span = Math.ceil(within / CELL);
  for (let j = cj - span; j <= cj + span; j++) {
    for (let i = ci - span; i <= ci + span; i++) {
      if (i < 0 || j < 0 || i >= grid.nx || j >= grid.ny || !grid.free[j * grid.nx + i]) continue;
      const d = dist(p, [(i + 0.5) * CELL, (j + 0.5) * CELL]);
      if (d <= bestD) { bestD = d; best = j * grid.nx + i; }
    }
  }
  return best;
}

/** How far every free square is from a starting square, walking round things (Dijkstra, eight ways, no cutting corners). */
function fieldFrom(ctx, grid, start) {
  const key = `${grid.floor}:${grid.radius.toFixed(3)}:${start}`;
  if (ctx.fields.has(key)) return ctx.fields.get(key);
  const { nx, ny, free } = grid;
  const far = new Float64Array(nx * ny).fill(Infinity), prev = new Int32Array(nx * ny).fill(-1);
  const heap = [[0, start]];
  far[start] = 0;
  const push = (e) => { heap.push(e); let i = heap.length - 1; while (i > 0) { const up = (i - 1) >> 1; if (heap[up][0] <= heap[i][0]) break; [heap[up], heap[i]] = [heap[i], heap[up]]; i = up; } };
  const pop = () => {
    const top = heap[0], last = heap.pop();
    if (heap.length) {
      heap[0] = last;
      let i = 0;
      for (;;) { const l = 2 * i + 1, r = l + 1; let m = i; if (l < heap.length && heap[l][0] < heap[m][0]) m = l; if (r < heap.length && heap[r][0] < heap[m][0]) m = r; if (m === i) break; [heap[m], heap[i]] = [heap[i], heap[m]]; i = m; }
    }
    return top;
  };
  while (heap.length) {
    const [d, c] = pop();
    if (d > far[c]) continue;
    const ci = c % nx, cj = (c - ci) / nx;
    for (let dj = -1; dj <= 1; dj++) {
      for (let di = -1; di <= 1; di++) {
        if (!di && !dj) continue;
        const i = ci + di, j = cj + dj;
        if (i < 0 || j < 0 || i >= nx || j >= ny || !free[j * nx + i]) continue;
        if (di && dj && (!free[cj * nx + i] || !free[j * nx + ci])) continue;
        const nd = d + (di && dj ? Math.SQRT2 : 1) * CELL;
        if (nd < far[j * nx + i]) { far[j * nx + i] = nd; prev[j * nx + i] = c; push([nd, j * nx + i]); }
      }
    }
  }
  const field = { far, prev };
  ctx.fields.set(key, field);
  return field;
}

function clearLine(grid, a, b) {
  const steps = Math.ceil(dist(a, b) / (CELL / 2));
  for (let s = 1; s < steps; s++) {
    const p = [a[0] + ((b[0] - a[0]) * s) / steps, a[1] + ((b[1] - a[1]) * s) / steps];
    const i = Math.floor(p[0] / CELL), j = Math.floor(p[1] / CELL);
    if (i < 0 || j < 0 || i >= grid.nx || j >= grid.ny || !grid.free[j * grid.nx + i]) return false;
  }
  return true;
}

/**
 * Walk from a point to the nearest square a goal accepts. Tried first with room for the guest's body, then
 * sidling. { ok, squeezed, len, pts, end }; ok false when there is no way at all.
 */
function walk(ctx, from, goal) {
  const body = ctx.guest.radius;
  for (const radius of [body, Math.min(SQUEEZE, body - 0.08)]) {
    const grid = gridFor(ctx, radius);
    const start = nearestFree(grid, from, 1.2); // from a seat or a bed, the first step is off it
    if (start < 0) continue;
    const field = fieldFrom(ctx, grid, start);
    let best = -1;
    for (let c = 0; c < grid.free.length; c++) {
      if (!grid.free[c] || field.far[c] === Infinity) continue;
      if (best >= 0 && field.far[c] >= field.far[best]) continue;
      if (goal(grid.point(c), radius)) best = c;
    }
    if (best < 0) continue;
    const cells = [];
    for (let c = best; c >= 0; c = field.prev[c]) cells.push(grid.point(c));
    cells.reverse();
    const pts = [cells[0]];
    for (let i = 0; i < cells.length - 1;) { // pull the path straight where nothing is in the way
      let j = cells.length - 1;
      while (j > i + 1 && !clearLine(grid, cells[i], cells[j])) j--;
      pts.push(cells[j]);
      i = j;
    }
    return { ok: true, squeezed: radius !== body, len: field.far[best], pts, end: pts[pts.length - 1] };
  }
  return { ok: false, squeezed: false, len: Infinity, pts: [from], end: from };
}

const beside = (box, pad = 0.2) => (p, radius) => toBox(p, box) <= radius + pad;
const within = (box) => (p) => inBox(p, box);
const near = (point, by = 0.3) => (p) => dist(p, point) <= by;

/** The thing a sidled path passes closest to, to name in the cause. */
function pinch(ctx, path) {
  let name = "the furniture", gap = Infinity;
  for (const p of path.pts) for (const b of ctx.blockers()) { const d = toBox(p, b.box); if (d < gap) { gap = d; name = `the ${b.name}`; } }
  return name;
}

/** The largest clear square of floor indoors, for play or practice. */
function clearSquare(ctx) {
  const grid = gridFor(ctx, 0);
  const { nx, free } = grid, ny = Math.round(ctx.room.d / CELL);
  const run = new Uint16Array(nx * ny);
  let best = 0, at = [ctx.room.w / 2, ctx.room.d / 2];
  for (let j = 0; j < ny; j++) {
    for (let i = 0; i < nx; i++) {
      if (!free[j * nx + i]) continue;
      const side = i && j ? Math.min(run[j * nx + i - 1], run[(j - 1) * nx + i], run[(j - 1) * nx + i - 1]) + 1 : 1;
      run[j * nx + i] = side;
      if (side > best) { best = side; at = [(i + 1 - side / 2) * CELL, (j + 1 - side / 2) * CELL]; }
    }
  }
  return { side: best * CELL, at };
}

// ---------- light, noise, warmth ----------

const drawnAt = (ctx, win, t) => !!win.blackout && ctx.drawn.some(([a, b]) => t >= a && t < b);

function daylight(ctx, p, t) {
  let lux = 0;
  for (const win of ctx.windows) {
    const cover = drawnAt(ctx, win, t) ? 0.03 : win.sheer ? 0.75 : 1;
    lux += (300 * sky(t) * win.width * cover) / (1 + dist(p, win.g.mid) ** 2 / 2);
  }
  return lux;
}

/** The lamps that do something for a spot: plugged in, standing on something, and somewhere the guest can get to. */
function lampsFor(ctx, p, { fromBed = null, surface = null } = {}) {
  return ctx.items.filter((it) => {
    if (!it.kind.lamp || !it.live || !it.reachable) return false;
    if (it.kind.lamp.task && surface && it.on !== surface) return false; // a desk lamp lights the desk it stands on, not the next one
    if (fromBed && toBox([it.x, it.y], fromBed) > REACH) return false;
    return dist(p, [it.x, it.y]) < it.kind.lamp.range;
  });
}
const lampLux = (lamps, p) => lamps.reduce((sum, it) => sum + it.kind.lamp.lux * (1 - (dist(p, [it.x, it.y]) / it.kind.lamp.range) * 0.7), 0);

/** The hours a spot has direct sun on it through a bare window, between two times. */
function glareHours(ctx, p, t0, t1, eyes = null) {
  const hours = [], spots = eyes ? [p, eyes] : [p]; // sun on the work, or in the eyes of whoever sits at it
  for (let t = t0; t < t1 - 1e-6; t += 0.25) {
    if (ctx.windows.some((win) => { if (win.sheer || drawnAt(ctx, win, t)) return false; const quad = sunPatch(ctx.room, win, t); return quad && spots.some((q) => inPatch(q, quad)); })) hours.push(t);
  }
  return hours;
}
const firstRun = (hours) => { let end = hours[0]; for (const h of hours) { if (h - end > 0.26) break; end = h; } return [hours[0], end + 0.25]; };

function levelAt(table, t) {
  const h = ((t % 24) + 24) % 24;
  const row = (table || []).find(([a, b]) => h >= a && h < b);
  return row ? row[2] : 0;
}

/** How loud it is at a spot at a time, 0 to 1, and what is making the most of it. */
function noiseAt(ctx, p, t) {
  const { room } = ctx;
  let total = 0, loudest = null, most = 0;
  for (const src of room.noise || []) {
    let level = levelAt(src.hours, t);
    if (!level) continue;
    if (src.wall && !src.through) { // through a shared wall: heavy furniture against it helps, and so does distance
      const covered = ctx.floor.filter((it) => it.kind.mass && !it.outside && toWall(room, src.wall, centre(it.box)) < Math.max(it.kind.w, it.kind.d)).filter((it) => Math.min(toWall(room, src.wall, [it.box.x0, it.box.y0]), toWall(room, src.wall, [it.box.x1, it.box.y1])) < 0.16)
        .reduce((sum, it) => sum + (src.wall === "N" || src.wall === "S" ? it.box.x1 - it.box.x0 : it.box.y1 - it.box.y0), 0);
      level *= 1 - 0.5 * clamp01(covered / wallLength(room, src.wall));
      level /= 1 + toWall(room, src.wall, p) / 2.5;
    } else if (src.through === "door") {
      if (ctx.fitted("seal")) level *= 0.45;
      level /= 1 + dist(p, opening(room, room.door).mid) / 2;
    } else if (src.through === "ceiling") { // footsteps on the floor above: nothing in this room softens them
      level *= 1;
    } else { // through a window
      const win = ctx.windows[src.window];
      if (drawnAt(ctx, win, t)) level *= 0.6;
      level /= 1 + dist(p, win.g.mid) / 2;
    }
    if (src.through !== "ceiling" && ctx.items.some((it) => it.kind.flat && !it.misplaced)) level *= 0.92; // a rug takes the edge off a bare room
    total += level;
    if (level > most) { most = level; loudest = src.name; }
  }
  return { level: total, loudest };
}

function quietOver(ctx, p, t0, t1) {
  let worst = { level: 0, loudest: null, t: t0 };
  const hours = [];
  for (let t = t0; t < t1 - 1e-6; t += 0.5) {
    const n = noiseAt(ctx, p, t);
    if (n.level > 0.2) hours.push(t);
    if (n.level > worst.level) worst = { ...n, t };
  }
  return { ...worst, hours };
}

function warmthAt(ctx, p, t, { under = null } = {}) {
  let deg = levelAt(ctx.room.temp, t);
  for (const win of ctx.windows) {
    if (sunPatch(ctx.room, win, t)) deg += (drawnAt(ctx, win, t) ? 0.5 : win.sheer ? 1 : 2.2) * (win.width / 1.5);
  }
  const [low, high] = ctx.guest.comfortTemp;
  let felt = deg, help = null;
  if (felt > high) {
    const fan = ctx.items.find((it) => it.kind.fan && it.live && it.reachable && dist(p, [it.x, it.y]) <= 2.5);
    if (fan) { felt -= 3.5; help = "fan"; }
  }
  if (felt < low && under && ctx.items.some((it) => it.kind.blanket && it.on === under)) { felt += 4; help = "blanket"; }
  return { deg, felt, help, score: felt > high ? 1 - clamp01((felt - high) / 5) : felt < low ? 1 - clamp01((low - felt) / 5) : 1 };
}

// ---------- moodlets ----------

/**
 * One thing the stay was judged on. `good` and `bad` are each [title, cause, what the review calls it]; the
 * score picks which is said. 0.8 and up is a glad moodlet, 0.45 and down a gripe; between, it counts but stays quiet.
 */
function feel(ctx, need, id, score, weight, t0, t1, good, bad) {
  score = clamp01(score);
  const tone = score >= 0.8 ? "glad" : score <= 0.45 ? "gripe" : "flat";
  const [title, cause, say] = score >= 0.65 ? good : bad;
  const ev = { t: t0, ...(ctx.spot ? { at: ctx.spot } : {}), ...(ctx.ev || {}) };
  ctx.ev = null;
  ctx.checks.push({ id, need, score, weight, t0, t1, tone, title, cause, say, ev, rule: RULES[id.split(":")[0]] || null });
  return score;
}
/** What the next moodlet was judged on, for the page to draw: { t, at, items, lamps, path, line, rays, boxes, windows, noise, sun, ring }. */
function see(ctx, ev) { ctx.ev = Object.fromEntries(Object.entries(ev).filter(([, v]) => v !== null && v !== undefined)); }

// ---------- the parts of a stay ----------

const OUTSIDE = 0.5; // how far outside the door "away" is

function doorPoint(ctx) { return inward(ctx.room, ctx.room.door, Math.max(0.4, Math.min(ctx.guest.radius, 0.3) + 0.1)); }
function bathPoint(ctx) { return inward(ctx.room, ctx.room.bath, 0.4); }
const pillowBox = (bed) => localBox(bed, -bed.kind.w / 2, bed.kind.w / 2, -bed.kind.d / 2, -bed.kind.d / 2 + 0.7);
const pillow = (bed) => centre(pillowBox(bed));
const bedSides = (bed) => [-1, 1].map((s) => localBox(bed, s * bed.kind.w / 2, s * (bed.kind.w / 2 + 0.8), -bed.kind.d / 2, bed.kind.d * 0.2));

/** Before anyone arrives: what can be reached, which bed, where the luggage goes. */
function prepare(ctx) {
  const { guest, room, floor, items } = ctx;
  const door = doorPoint(ctx);

  // What the guest can get to at all. A thing walled in behind others is not used.
  const canReach = (it) => walk(ctx, door, it.outside || it.mount !== "wall" ? beside(it.box, 0.25) : near([it.x, it.y], 0.9)).ok; // a thing on the wall is reached across a chair or a table
  for (const it of items) {
    if (!it.box || it.misplaced) continue;
    if (it.mount === "top") continue;
    it.reachable = it.clash ? false : it.kind.flat ? true : canReach(it);
  }
  for (const it of items) if (it.mount === "top") it.reachable = it.on ? it.on.reachable : canReach(it);
  // A table that touches a seat the guest can get to is reached from the seat.
  for (const it of floor) {
    if (it.reachable || it.clash || !it.kind.surface) continue;
    if (floor.some((seat) => seat.kind.seat && seat.reachable && boxGap(seat.box, it.box) <= 0.5)) it.reachable = true;
  }
  for (const it of items) if (it.mount === "top" && it.on) it.reachable = it.on.reachable;
  // A lamp or a picture on the wall over a bed, a desk or a chest of drawers is reached across it.
  for (const it of items) {
    if (it.mount !== "wall" || it.misplaced) continue;
    if (floor.some((b) => !b.kind.tall && b.reachable && inBox([it.x, it.y], b.box))) it.reachable = true;
  }

  // Beds.
  const beds = floor.filter((it) => it.kind.bed && it.reachable);
  const fit = (bed) => (bed.kind.bed.sleeps >= guest.party.adults ? 2 : 0) + (guest.sturdy && bed.kind.bed.sturdy ? 1 : 0) + (bed.kind.bed.len >= (guest.bedLength || 0) ? 1 : 0) + bed.kind.bed.comfort - (bed.kind.bed.child ? 3 : 0);
  ctx.bed = beds.slice().sort((a, b) => fit(b) - fit(a))[0] || null;
  ctx.childBed = guest.party.child ? beds.filter((b) => b !== ctx.bed).sort((a, b) => (b.kind.bed.child ? 1 : 0) - (a.kind.bed.child ? 1 : 0))[0] || null : null;

  // When the blackout is drawn: while they sleep, and whenever the day asks for the dark.
  ctx.drawn = guest.schedule.filter((e) => e.do === "sleep" || e.do === "darkroom" || e.do === "bedtime").map((e) => [e.t0, e.until || e.t1]);

  // Luggage. Cases want something to lie open on; a trunk wants a bench; what has nowhere goes on the floor.
  const spots = floor.filter((it) => it.kind.luggage && it.reachable && !it.outside).map((it) => ({ it, left: it.kind.luggage.cases }));
  ctx.luggage = guest.luggage.map((piece) => {
    if (piece.kind !== "case" && piece.kind !== "trunk") return { ...piece, where: "kept" };
    const spot = spots.filter((s) => s.left > 0 && (piece.kind !== "trunk" || s.it.kind.luggage.trunk)).sort((a, b) => (a.it.kind.seat ? 1 : 0) - (b.it.kind.seat ? 1 : 0))[0];
    if (spot) { spot.left -= 1; spot.it.holds = piece; return { ...piece, where: "spot", on: spot.it }; }
    const patch = floorPatch(ctx, piece);
    if (!patch) return { ...piece, where: "bed" };
    ctx.luggageOnFloor.push({ box: patch, name: piece.name.replace(/^(a|an|the|her|his|their) /, "") });
    ctx.grids.clear(); ctx.fields.clear();
    return { ...piece, where: "floor", box: patch };
  });
  ctx.getIn = ctx.bed ? openSide(ctx, ctx.bed) : null;
}

/**
 * Which side of the bed the guest uses: the open one. A side that can be walked to at full width beats one
 * that has to be sidled to, which beats one that can't be reached; between two alike, the one with clearly
 * more clear floor; and if there is nothing in it, the one nearer the bathroom.
 */
function openSide(ctx, bed) {
  const door = doorPoint(ctx), bath = bathPoint(ctx), grid = gridFor(ctx, ctx.guest.radius);
  const sides = bedSides(bed).map((box) => {
    let open = 0;
    for (let c = 0; c < grid.free.length; c++) if (grid.free[c] && inBox(grid.point(c), box)) open += CELL * CELL;
    const way = walk(ctx, door, within(box));
    return { box, open, rank: way.ok ? (way.squeezed ? 1 : 2) : 0, toBath: dist(centre(box), bath) };
  });
  sides.sort((a, b) => b.rank - a.rank || (Math.abs(b.open - a.open) > 0.15 ? b.open - a.open : a.toBath - b.toBath));
  ctx.sides = sides;
  return within(sides[0].box);
}

function floorPatch(ctx, piece) {
  const { room } = ctx;
  const aim = ctx.bed ? [ctx.bed.x, ctx.bed.y] : [room.w / 2, room.d / 2];
  const door = doorPoint(ctx);
  let best = null, bestD = Infinity;
  for (const [w, d] of [[piece.w, piece.d], [piece.d, piece.w]]) {
    for (let y = 0; y + d <= room.d + 1e-6; y += 0.25) {
      for (let x = 0; x + w <= room.w + 1e-6; x += 0.25) {
        const box = { x0: x, y0: y, x1: x + w, y1: y + d };
        if (ctx.blockers().some((b) => overlap(box, b.box)) || toBox(door, box) < 0.5) continue;
        const far = dist(centre(box), aim);
        if (far < bestD) { bestD = far; best = box; }
      }
    }
  }
  return best;
}

const PARTS = {
  arrive(ctx, e) {
    const { guest, room } = ctx;
    const site = room.site, door = doorPoint(ctx);
    const climbs = (site.links || []).filter((l) => l.kind === "stairs").length; // each flight between floors costs
    // The walk to the room.
    const walkScore = clamp01(0.62 + 0.38 * guest.walk.enjoys * Math.min(site.walk, 90) / 90 - guest.walk.burden * Math.max(0, site.walk - 15) / 110 - climbs * (guest.walk.stairs || 0));
    feel(ctx, "arrival", "walk", walkScore, 1, e.t0, e.t0 + 0.25,
      site.garden ? ["A lovely walk in", `${site.walk} m along the garden path to the door`, "the walk through the garden to the door"] : ["Easy to find", `${site.walk} m from the front desk${climbs ? ", up one flight" : ""}`, "how easy the room was to find"],
      climbs && (guest.walk.stairs || 0) > 0.2 ? ["A climb with the bags", "the room is up a flight of stairs", "a room without the stairs"] : ["A long haul with the bags", `${site.walk} m of path with ${guest.luggage[0].name}`, "a shorter walk with the bags"]);
    // Doorway and ceiling: fixed parts of the room, so the only fix is another room.
    if (guest.height > 1.95) {
      const head = Math.min(ramp(room.door.height - guest.height, -0.35, 0.05), ramp(room.ceiling - guest.height, 0.1, 0.6));
      feel(ctx, "ease", "headroom", head, 2, e.t0, e.t1,
        ["Room to stand tall", `a ${room.door.height} m doorway and a ${room.ceiling} m ceiling`, "a doorway and a ceiling with room to stand up in"],
        ["Ducking", `a ${room.door.height} m doorway and a ${room.ceiling} m ceiling, for someone ${guest.height} m tall`, "a taller doorway and a higher ceiling"]);
    }
    // The first look from the door.
    const view = firstView(ctx);
    see(ctx, { rays: view.rays }); feel(ctx, "arrival", "first-view", view.score, 2, e.t0, e.t0 + 0.25,
      ["A good first look", `the door opens onto ${view.sees}`, `opening the door onto ${view.sees}`],
      [view.close ? "Walked into it" : "A flat first look", `the door opens onto ${view.sees}`, "something welcoming to see from the door"]);
    const welcome = ctx.items.find((it) => (it.kind.touch === "flowers" || it.kind.kettle) && it.on && !it.outside && sees(door, [it.x, it.y], ctx.tall));
    see(ctx, { items: welcome ? [welcome.n] : [], line: welcome ? [door, [welcome.x, welcome.y]] : null }); feel(ctx, "arrival", "welcome", welcome ? 1 : 0.55, 0.6, e.t0, e.t0 + 0.25,
      ["Somebody thought of me", `the ${welcome?.name} in sight from the door`, `the ${welcome?.name} waiting when the door opened`],
      ["No small welcome", "nothing set out to say hello", "a small welcome set out, a jar of flowers or a tea tray"]);
    // Where the room is.
    const secluded = clamp01(1 - Math.abs(site.seclusion - guest.wantsSeclusion) * 1.4);
    feel(ctx, "privacy", "tucked-away", secluded, 3, e.t0, e.t1,
      [site.seclusion > 0.7 ? "Tucked away" : "Close to things", site.about, site.seclusion > 0.7 ? "being tucked away at the quiet end of the garden" : "being close to everything"],
      [site.seclusion < guest.wantsSeclusion ? "In the thick of it" : "A long way out", site.about, site.seclusion < guest.wantsSeclusion ? "a room further from the lounge" : "a room nearer the lounge"]);
    // In with the bags.
    const first = ctx.luggage.find((l) => l.where === "spot");
    const goal = first ? beside(first.on.box) : ctx.bed ? beside(ctx.bed.box) : near([room.w / 2, room.d / 2], 0.6);
    const way = walk(ctx, door, goal);
    see(ctx, { path: way.pts }); feel(ctx, "ease", "way-in", way.ok ? (way.squeezed ? 0.4 : 1) : 0.05, 1.5, e.t0, e.t0 + 0.25,
      ["Straight in", "a clear way from the door with the bags", "a clear way in from the door"],
      way.ok ? ["Squeezed in", `the bags had to go sideways past ${pinch(ctx, way)}`, "a wider way in from the door"] : ["Stuck at the door", "no way through from the door", "a way in from the door"]);
    return way.ok ? way.end : door;
  },

  unpack(ctx, e) {
    const { guest } = ctx;
    const cases = ctx.luggage.filter((l) => l.where !== "kept");
    for (const piece of cases) {
      const short = piece.name;
      see(ctx, { items: piece.on ? [piece.on.n] : [], boxes: piece.box ? [piece.box] : [] }); feel(ctx, "luggage", `case:${short}`, piece.where === "spot" ? 1 : piece.where === "floor" ? 0.25 : 0.05, 2, e.t0, e.t1,
        ["Somewhere to open it", `${short} went on the ${piece.on?.name}`, `somewhere to open ${short.replace(/^(a|an) /, "the ")}`],
        piece.where === "floor" ? ["Living out of the floor", `${short} lay open on the floor`, `somewhere off the floor to open ${short.replace(/^(a|an) /, "the ")}`] : ["Nowhere for it", `${short} ended up on the bed`, `anywhere at all to put ${short.replace(/^(a|an) /, "the ")}`]);
    }
    const store = ctx.floor.concat(ctx.items.filter((it) => it.mount === "wall")).filter((it) => it.kind.storage && it.reachable && !it.outside);
    const hang = store.reduce((s, it) => s + (it.kind.storage.hang || 0), 0), fold = store.reduce((s, it) => s + (it.kind.storage.fold || 0), 0);
    const long = store.some((it) => it.kind.storage.long);
    const need = guest.storage;
    if (need.hang) {
      const got = Math.min(1, hang / need.hang) * (need.long && !long ? 0.4 : 1);
      see(ctx, { items: store.filter((it) => it.kind.storage.hang).map((it) => it.n) }); feel(ctx, "luggage", "hanging", got, 1.5, e.t0, e.t1,
        ["Hung up properly", `room to hang ${need.what}`, `room to hang ${need.what}`],
        need.long && hang && !long ? ["Dresses on a hook", `${need.what} need a full-length rail, not hooks`, `a wardrobe tall enough for ${need.what}`] : ["Nowhere to hang things", hang ? `hanging space for ${hang} of ${need.hang}` : `nowhere to hang ${need.what}`, `somewhere to hang ${need.what}`]);
    }
    if (need.fold) {
      see(ctx, { items: store.filter((it) => it.kind.storage.fold).map((it) => it.n) }); feel(ctx, "luggage", "drawers", Math.min(1, fold / need.fold), 1, e.t0, e.t1,
        ["Everything put away", "enough drawers for the folded things", "drawers enough to put everything away"],
        ["Clothes in the case", fold ? `drawers for about ${Math.round((fold / need.fold) * 100)}% of the folded things` : "no drawers or shelves at all", "more drawer space"]);
    }
    const spot = ctx.luggage.find((l) => l.where === "spot");
    return spot ? walk(ctx, ctx.here, beside(spot.on.box)).end : null;
  },

  desk(ctx, e) {
    const { guest } = ctx;
    const desks = ctx.floor.filter((it) => it.kind.surface?.work && it.reachable);
    const sets = desks.map((desk) => ({ desk, chair: ctx.floor.find((c) => c.kind.seat && !c.holds && c.reachable && inBox([c.x, c.y], localBox(desk, -desk.kind.w / 2, desk.kind.w / 2, desk.kind.d / 2, desk.kind.d / 2 + 0.8))) }));
    const set = sets.find((s) => s.chair) || sets[0];
    const what = e.what || "work";
    if (!set || !set.chair) {
      feel(ctx, "purpose", "desk", set ? 0.3 : 0.1, 3, e.t0, e.t1, ["", "", ""],
        set ? ["Stood at the desk", "a desk but nothing to sit on at it", "a chair at the desk"] : ["Worked on the bed", `nowhere to sit and ${what}`, `a desk to ${what} at`]);
      if (!set) return ctx.bed ? walk(ctx, ctx.here, ctx.getIn).end : null;
    } else {
      see(ctx, { items: [set.desk.n, set.chair.n] }); feel(ctx, "purpose", "desk", 1, 3, e.t0, e.t1, ["A proper desk", `a desk and a chair to ${what} at`, `a proper desk to ${what} at`], ["", "", ""]);
    }
    const p = [set.desk.x, set.desk.y];
    spotLight(ctx, e, p, { target: 300, surface: set.desk, where: "the desk", id: "desk", eyes: set.chair ? [set.chair.x, set.chair.y] : null });
    const free = ctx.outlets.find((o) => o.used.length < SOCKETS && toBox(o.at, set.desk.box) <= 1.25);
    if (guest.plugsIn) {
      feel(ctx, "purpose", "desk-socket", free ? 1 : 0.35, 1, e.t0, e.t1,
        ["Plugged in at the desk", "a free socket within reach of the desk", "a free socket right by the desk"],
        ["Nowhere to plug in", "no free socket within reach of the desk", "a free socket by the desk"]);
    }
    hush(ctx, e, p, { where: "the desk", id: "desk", doing: what });
    warm(ctx, e, p, { where: "at the desk", id: "desk" });
    return set.chair ? [set.chair.x, set.chair.y] : walk(ctx, ctx.here, beside(set.desk.box)).end;
  },

  sit(ctx, e) {
    const { guest } = ctx;
    const seats = ctx.floor.filter((it) => it.kind.seat && it.reachable && !it.holds && !it.outside);
    const byWindow = (seat) => ctx.windows.find((win) => dist([seat.x, seat.y], win.g.mid) <= 1.9);
    const worth = (seat) => seat.kind.seat.comfort + (byWindow(seat) ? 0.4 : 0);
    const seat = seats.slice().sort((a, b) => worth(b) - worth(a))[0];
    const doing = e.what || "sit";
    if (!seat) {
      feel(ctx, "comfort", `seat:${e.t0}`, 0.2, 2, e.t0, e.t1, ["", "", ""], ["Perched on the bed", `nowhere to ${doing} but the edge of the bed`, "a comfortable chair"]);
      return ctx.bed ? walk(ctx, ctx.here, ctx.getIn).end : null;
    }
    const p = [seat.x, seat.y];
    const cosy = seat.kind.seat.comfort * (guest.unsteady && !seat.kind.seat.arms ? 0.6 : 1);
    see(ctx, { items: [seat.n] }); feel(ctx, "comfort", `seat:${e.t0}`, cosy, 2, e.t0, e.t1,
      ["A good chair", `the ${seat.name} to ${doing} in`, `the ${seat.name}`],
      guest.unsteady && !seat.kind.seat.arms ? ["Hard to get up from", `the ${seat.name} has no arms to push up on`, "a chair with arms"] : ["Not much of a seat", `only the ${seat.name} to ${doing} in`, "a comfortable chair"]);
    if (e.two) {
      const second = seats.find((s) => s !== seat && dist([s.x, s.y], p) <= 2);
      feel(ctx, "comfort", `two-seats:${e.t0}`, second ? 1 : 0.3, 1.5, e.t0, e.t1,
        ["Side by side", `the ${seat.name} and the ${second?.name} together`, "two seats side by side"],
        ["Took turns in the chair", "one seat between two", "a second seat beside the first"]);
    }
    const win = byWindow(seat);
    if (sky((e.t0 + e.t1) / 2) > 0) {
      see(ctx, { items: [seat.n], line: win ? [p, win.g.mid] : null }); feel(ctx, "comfort", `window-seat:${e.t0}`, win ? 0.7 + 0.3 * (win.view ?? 0.6) : 0.5, 1.2, e.t0, e.t1,
        ["A chair by the window", `the ${seat.name} looks out on ${win?.looksAt}`, `the ${seat.name} by the window, looking out on ${win?.looksAt}`],
        ["Facing the wall", `the ${seat.name} is nowhere near a window`, "a chair by the window"]);
    }
    spotLight(ctx, e, p, { target: e.target || 200, where: `the ${seat.name}`, id: `seat:${e.t0}` });
    hush(ctx, e, p, { where: `the ${seat.name}`, id: `seat:${e.t0}`, doing });
    warm(ctx, e, p, { where: `in the ${seat.name}`, id: `seat:${e.t0}`, under: seat });
    return p;
  },

  tea(ctx, e) {
    const kettles = ctx.items.filter((it) => it.kind.kettle && !it.outside);
    const kettle = kettles.find((k) => k.live && k.reachable) || kettles[0];
    const seat = kettle && ctx.floor.find((s) => s.kind.seat && s.reachable && !s.holds && dist([s.x, s.y], [kettle.x, kettle.y]) <= 2.25);
    const works = kettle && kettle.live && kettle.reachable;
    const proper = works ? (kettle.on.kind.surface.h >= 0.7 ? 1 : 0.75) * (seat ? 1 : 0.6) : kettle ? 0.2 : 0.3;
    see(ctx, { items: [kettle, seat].filter(Boolean).map((it) => it.n), line: kettle && seat ? [[kettle.x, kettle.y], [seat.x, seat.y]] : null }); feel(ctx, e.need || "comfort", `tea:${e.t0}`, proper, e.weight || 1.5, e.t0, e.t1,
      ["Tea, done properly", `the kettle on the ${kettle?.on?.name}, plugged in, a seat beside it`, "a kettle where a kettle should be, with a seat beside it"],
      !kettle ? ["No tea", "no kettle in the room", "a kettle and a tea tray"] : !kettle.on ? ["Kettle on the floor", "the tea tray has nothing to stand on", "the kettle on a proper surface"] : !kettle.live ? ["A cold kettle", "no free socket within reach of the kettle", "a socket for the kettle"] : !seat ? ["Tea standing up", "no seat within reach of the tea tray", "a seat by the tea tray"] : ["Tea at knee height", `the kettle is down on the ${kettle.on.name}`, "the kettle up at a proper height"]);
    if (e.warm && works && seat) warm(ctx, e, [seat.x, seat.y], { where: "at tea", id: `tea:${e.t0}`, under: seat });
    return works ? (seat ? [seat.x, seat.y] : walk(ctx, ctx.here, beside(kettle.on.box)).end) : null;
  },

  away() { return "away"; },

  sleep(ctx, real) {
    const { guest, room, bed } = ctx;
    const e = { ...real, t1: real.until || real.t1 }; // a night broken by a trip to the bathroom is still judged whole
    if (!bed) {
      feel(ctx, "sleep", "bed", 0, 4, e.t0, e.t1, ["", "", ""], ["Slept on the floor", "there is no bed", "a bed"]);
      return null;
    }
    const kind = bed.kind.bed, head = pillowBox(bed), p = pillow(bed);
    const way = walk(ctx, ctx.here, ctx.getIn);
    // The bed itself.
    const room4 = kind.sleeps >= guest.party.adults ? 1 : 0.3;
    const long = kind.len >= (guest.bedLength || 0) ? 1 : 0.45, strong = !guest.sturdy || kind.sturdy ? 1 : 0.3;
    see(ctx, { items: [bed.n], boxes: ctx.sides.map((side) => side.box) }); feel(ctx, "sleep", "bed", Math.min(room4, long, strong) * (0.6 + 0.4 * kind.comfort) * (way.ok ? 1 : 0.5), 3, e.t0, e.t1,
      ["A bed that fits", `the ${bed.name}`, `a ${bed.name} that fitted`],
      room4 < 1 ? ["A tight fit", `the ${bed.name} sleeps ${kind.sleeps}, and there are ${guest.party.adults}`, "a bed wide enough for two"] : strong < 1 ? ["The slats complained", `the ${bed.name} is not built for ${guest.short}`, "a sturdier bed"] : long < 1 ? ["Feet over the end", `the ${bed.name} is ${kind.len} m long`, "a longer bed"] : ["Hard to get into", "the bed can only be climbed into from the foot", "a clear side to the bed"]);
    if (guest.party.adults > 1) {
      const sides = bedSides(bed).filter((b) => walk(ctx, doorPoint(ctx), within(b)).ok).length;
      see(ctx, { boxes: bedSides(bed) }); feel(ctx, "sleep", "both-sides", sides >= 2 ? 1 : 0.45, 1, e.t0, e.t1,
        ["A side each", "both sides of the bed can be walked to", "a side of the bed each"],
        ["Climbing over", "one side of the bed is against something", "a way in on both sides of the bed"]);
    }
    // Dark enough to sleep until they mean to wake.
    let woken = null;
    const bare = ctx.windows.filter((win) => !win.blackout);
    for (let t = e.t0; t < e.t1 - 0.25 && woken === null; t += 0.25) {
      if (!sunAt(t) || !bare.length) continue;
      const direct = bare.some((win) => { const quad = sunPatch(room, win, t); return quad && inPatch(p, quad); });
      const lux = bare.reduce((sum, win) => sum + (300 * sky(t) * win.width * (win.sheer ? 0.75 : 1)) / (1 + dist(p, win.g.mid) ** 2 / 2), 0);
      if (direct || lux > 45) woken = { t, direct };
    }
    const glow = bare.reduce((most, win) => Math.max(most, (win.glow || 0) / (1 + dist(p, win.g.mid) / 3)), 0);
    const dark = Math.min(woken ? 1 - clamp01((e.t1 - woken.t) / 3) * guest.sleepsLight : 1, 1 - glow * guest.sleepsLight);
    see(ctx, { at: p, t: woken ? woken.t : e.t0, sun: true, windows: bare.map((win) => win.n) }); feel(ctx, "sleep", "dark", dark, 2.5, woken ? woken.t : e.t0, e.t1,
      bare.length ? ["Dark enough", "nothing bright through the windows while they slept", "a room dark enough to sleep in"] : ["Properly dark", "blackout curtains drawn at every window", "the blackout curtains"],
      woken ? ["Woken by the sun", `${woken.direct ? "sun on the pillow" : "daylight in the room"} from ${clock(woken.t)}, and they meant to sleep till ${clock(e.t1)}`, "blackout curtains, to sleep past sunrise"] : ["A light outside the window", `${bare.find((w) => w.glow)?.glowFrom || "a light outside"} shines in all night`, "blackout curtains against the light outside"]);
    // Things within reach of the pillow.
    const lamps = lampsFor(ctx, p, { fromBed: head });
    real.lit = [];
    const farLamp = ctx.items.find((it) => it.kind.lamp && !it.kind.lamp.night && !lamps.includes(it));
    see(ctx, { boxes: [head], lamps: ctx.items.filter((it) => it.kind.lamp && !it.kind.lamp.night).map((it) => it.n) }); feel(ctx, "sleep", "switch", lamps.some((l) => !l.kind.lamp.night) ? 1 : 0.2, 2, e.t0, e.t0 + 0.5,
      ["Lights out from the pillow", `the ${lamps.find((l) => !l.kind.lamp.night)?.name} switches off from bed`, "a lamp to switch off from the pillow"],
      ["Up again for the light", farLamp ? (farLamp.live ? `the ${farLamp.name} is out of reach of the bed, so it was the big light and a walk back in the dark` : `the ${farLamp.name} has no socket, so it was the big light and a walk back in the dark`) : "only the big light, switched by the door", "a lamp within reach of the pillow"]);
    const table = ctx.floor.find((it) => it.kind.surface && it.reachable && boxGap(it.box, head) <= 0.3);
    see(ctx, { boxes: [head], items: table ? [table.n] : [] }); feel(ctx, "sleep", "bedside", table ? 1 : 0.4, 1, e.t0, e.t1,
      ["Somewhere for a glass of water", `the ${table?.name} beside the pillow`, "a table by the pillow"],
      ["Glasses on the floor", "nothing beside the bed to put things on", "a table by the pillow"]);
    if (guest.alarm) {
      const alarm = ctx.items.find((it) => it.kind.clock && it.on && toBox([it.x, it.y], head) <= REACH + 0.2);
      feel(ctx, "sleep", "alarm", alarm ? 1 : 0.3, 2, e.t1 - 0.25, e.t1,
        ["Up on time", `the alarm clock by the pillow, set for ${clock(e.t1)}`, "an alarm clock within reach"],
        ["Slept with one eye open", `nothing to wake them at ${clock(e.t1)}`, "an alarm clock by the bed"]);
    }
    // The night's noise and warmth.
    hush(ctx, e, p, { where: "the pillow", id: "night", doing: "sleep", need: "quiet", weight: 3 });
    let worst = null;
    for (let t = e.t0; t < e.t1; t += 1) { const w = warmthAt(ctx, p, t, { under: bed }); if (!worst || w.score < worst.score) worst = { ...w, t }; }
    feel(ctx, "sleep", "night-warmth", worst.score, 1.5, e.t0, e.t1,
      worst.help === "blanket" ? ["Snug", `${Math.round(worst.deg)}° at ${clock(worst.t)}, and an extra blanket on the bed`, "the extra blanket on a cool night"] : worst.help === "fan" ? ["A cool night's sleep", "the fan turning by the bed", "the fan by the bed"] : ["A comfortable night", `${Math.round(worst.deg)}° in the small hours`, "a comfortable night"],
      worst.felt > guest.comfortTemp[1] ? ["Too warm to sleep", `${Math.round(worst.deg)}° at ${clock(worst.t)} and no fan in reach of the bed`, "a fan near the bed"] : ["A cold night", `${Math.round(worst.deg)}° at ${clock(worst.t)} and only the one blanket`, "an extra blanket on the bed"]);
    if (ctx.childBed || guest.party.child) childNight(ctx, e);
    return way.ok ? way.end : p;
  },

  night(ctx, e) {
    const { guest, bed } = ctx;
    if (!bed) return null;
    const from = walk(ctx, doorPoint(ctx), ctx.getIn).end;
    const way = walk(ctx, from, near(bathPoint(ctx), 0.35));
    see(ctx, { path: way.pts }); feel(ctx, "ease", `night-path:${e.t0}`, way.ok ? (way.squeezed ? 0.35 : 1 - 0.3 * ramp(way.len, 5, 9)) : 0.05, 2.5, e.t0, e.t1,
      ["A clear way in the night", `${way.len.toFixed(1)} m from the bed to the bathroom with nothing in the way`, "a clear way to the bathroom at night"],
      way.ok ? (way.squeezed ? ["Sidled past in the dark", `the way to the bathroom squeezes past ${pinch(ctx, way)}`, "a wider way from the bed to the bathroom"] : ["A long way round", `${way.len.toFixed(1)} m round the furniture to the bathroom`, "a shorter way to the bathroom"]) : ["No way through", "the way from the bed to the bathroom is blocked", "a way from the bed to the bathroom"]);
    if (way.ok) {
      const snags = hazards(ctx, way);
      see(ctx, { path: way.pts }); feel(ctx, "ease", `trips:${e.t0}`, snags.length ? Math.max(0.1, 0.5 - 0.2 * (snags.length - 1)) : 1, guest.unsteady ? 2.5 : 1.5, e.t0, e.t1,
        ["Nothing underfoot", "nothing to trip on between the bed and the bathroom", "nothing to trip over in the night"],
        ["Stubbed a toe", `${snags.join(" and ")} on the way to the bathroom`, `a night path clear of ${snags[0]}`]);
      const glow = ctx.items.filter((it) => it.kind.lamp && it.live && it.reachable && (it.kind.lamp.night ? way.pts.some((q) => dist(q, [it.x, it.y]) <= it.kind.lamp.range) : toBox([it.x, it.y], pillowBox(bed)) <= REACH));
      const soft = glow.find((it) => it.kind.lamp.night);
      e.lit = glow.map((it) => it.n);
      see(ctx, { path: way.pts, lamps: glow.map((it) => it.n) }); feel(ctx, "light", `night-light:${e.t0}`, soft ? 1 : glow.length ? (guest.party.adults + guest.party.child > 1 ? 0.6 : 0.85) : 0.25, 2, e.t0, e.t1,
        soft ? ["A glow to steer by", "the night light shows the way without waking anyone", "the night light on the way to the bathroom"] : ["A lamp at hand", `the ${glow[0]?.name} by the pillow`, "a lamp at hand in the night"],
        glow.length ? ["Woke the other one", `only the ${glow[0].name} to see by, and it lit the whole bed`, "a night light on the way to the bathroom"] : ["Felt along the wall", "no light to reach for and none on the way", "a night light on the way to the bathroom"]);
    }
    e.back = true;
    return way.ok ? way : null;
  },

  morning(ctx, e) {
    const { guest, bed } = ctx;
    const mirror = ctx.items.find((it) => it.kind.mirror && it.reachable);
    if (guest.dresses) {
      const lux = mirror ? daylight(ctx, [mirror.x, mirror.y], e.t0) + lampLux(lampsFor(ctx, [mirror.x, mirror.y]), [mirror.x, mirror.y]) : 0;
      feel(ctx, "comfort", "mirror", mirror ? 0.55 + 0.45 * clamp01(lux / 150) : 0.35, 1.2, e.t0, e.t1,
        ["Ready to be seen", "a tall mirror in good light", "the tall mirror in good light"],
        mirror ? ["Dressing in the gloom", "the mirror is in a dark corner", "better light at the mirror"] : ["Dressed by guesswork", "no mirror to dress by", "a tall mirror"]);
    }
    if (bed && sky(e.t0) > 0.3 && guest.likesMorningSun) {
      const p = pillow(bed), lux = ctx.windows.reduce((sum, win) => sum + (300 * sky(e.t0) * win.width * (win.sheer ? 0.75 : 1)) / (1 + dist(p, win.g.mid) ** 2 / 2), 0);
      feel(ctx, "comfort", "morning-light", 0.45 + 0.55 * clamp01(lux / 120), 1, e.t0, e.t1,
        ["Curtains open on the morning", "daylight across the bed once the curtains were drawn back", "the morning light across the bed"],
        ["A dim morning", "the bed is a long way from any window", "more daylight by the bed in the morning"]);
    }
    return mirror ? walk(ctx, ctx.here, near([mirror.x, mirror.y], 0.7)).end : null;
  },

  leave(ctx) {
    return walk(ctx, ctx.here, near(doorPoint(ctx), 0.3)).end;
  },

  play(ctx, e) {
    const square = clearSquare(ctx);
    see(ctx, { at: square.at, boxes: [{ x0: square.at[0] - square.side / 2, y0: square.at[1] - square.side / 2, x1: square.at[0] + square.side / 2, y1: square.at[1] + square.side / 2 }] });
    feel(ctx, "purpose", "play-floor", ramp(square.side, 0.9, 1.6), 2, e.t0, e.t1,
      ["Room to play", `${square.side.toFixed(1)} m of clear floor for ${ctx.guest.child}`, `clear floor for ${ctx.guest.child} to play on`],
      ["Playing in the gaps", `the biggest clear patch of floor is ${square.side.toFixed(1)} m across`, `more clear floor for ${ctx.guest.child} to play on`]);
    const covered = ctx.fitted("covers");
    feel(ctx, "purpose", "outlets-covered", covered ? 1 : 0.3, 2, e.t0, e.t1,
      ["Outlets covered", "every socket has a cover", "the covers on the sockets"],
      ["Watching the sockets", "open sockets at a small child's height", "covers on the sockets"]);
    const risks = [];
    for (const it of ctx.items) {
      if (it.outside || it.misplaced) continue;
      if (it.kind.kettle && it.on && it.on.kind.surface.h < 0.7) risks.push(`the kettle is down on the ${it.on.name}`);
      if (it.kind.tippy && dist([it.x, it.y], square.at) < square.side / 2 + 0.6) risks.push(`the ${it.name} stands where it can be pulled over`);
    }
    feel(ctx, "purpose", "safe-reach", risks.length ? Math.max(0.1, 0.45 - 0.2 * (risks.length - 1)) : 1, 2, e.t0, e.t1,
      ["Nothing to pull over", "nothing hot or tippy within a small child's reach", "nothing hot or tippy in small hands' reach"],
      ["One eye on the room", risks.join("; "), "the kettle and the tall lamps kept out of small hands' reach"]);
    hush(ctx, e, square.at, { where: "the floor", id: "play", doing: "play", need: "quiet", weight: 0.5 });
    return square.at;
  },

  practice(ctx, e) {
    const { room } = ctx;
    const board = ctx.items.find((it) => it.kind.board && !it.misplaced && !it.outside);
    let square = clearSquare(ctx);
    if (board) { // the clear floor round the board: twice the distance from its middle to the nearest wall or piece of furniture
      const p = [board.x, board.y];
      const gap = Math.min(p[0], p[1], room.w - p[0], room.d - p[1], ...ctx.blockers().map((b) => toBox(p, b.box)));
      square = { side: gap * 2, at: p };
    }
    const half = square.side / 2;
    see(ctx, { at: square.at, boxes: [{ x0: square.at[0] - half, y0: square.at[1] - half, x1: square.at[0] + half, y1: square.at[1] + half }] });
    feel(ctx, "purpose", "practice-floor", ramp(square.side, 1.1, 2) * (board ? 1 : 0.85), 3, e.t0, e.t1,
      ["Room to turn", `${square.side.toFixed(1)} m of clear floor round the practice board`, "a clear floor to practise on"],
      board ? ["No room to turn", `only ${square.side.toFixed(1)} m clear round the board, and she wants 2 m`, "2 m of clear floor round the practice board"] : ["The board stayed in its case", `${square.side.toFixed(1)} m of clear floor, and nowhere set aside for the practice board`, "her practice board laid out on 2 m of clear floor"]);
    const mirror = ctx.items.find((it) => it.kind.mirror && it.reachable && dist([it.x, it.y], square.at) <= 3.2 && sees(square.at, [it.x, it.y], ctx.tall));
    see(ctx, { at: square.at, items: ctx.items.filter((it) => it.kind.mirror).map((it) => it.n), line: mirror ? [square.at, [mirror.x, mirror.y]] : null });
    feel(ctx, "purpose", "practice-mirror", mirror ? 1 : 0.35, 2, e.t0, e.t1,
      ["Line by line in the mirror", "a tall mirror in sight of the practice floor", "the mirror in sight of the practice floor"],
      ["Dancing blind", ctx.items.some((it) => it.kind.mirror) ? "the mirror can't be seen from the clear floor" : "no mirror to check a line in", "a tall mirror facing the practice floor"]);
    const lamps = lampsFor(ctx, square.at);
    e.lit = lamps.map((it) => it.n);
    const lux = daylight(ctx, square.at, e.t0) + lampLux(lamps, square.at);
    feel(ctx, "light", "practice-light", lux >= 180 ? 1 : Math.max(0.5 * clamp01((lux + CEILING_LUX) / 180), clamp01(lux / 180)), 1.5, e.t0, e.t1,
      ["Lit like a stage", "warm lamplight across the practice floor", "lamplight across the practice floor"],
      ["Under the big light", "only the ceiling light reaches the practice floor", "a lamp by the practice floor"]);
    // Her heels, and who is on the other side of the floor and the walls.
    const next = room.neighbours || { below: 0, walls: [] };
    const rug = ctx.items.find((it) => it.kind.flat && !it.kind.board && !it.misplaced && inBox(square.at, it.box));
    const through = Math.max(next.below * (rug ? 0.35 : 1), ...next.walls.map((n) => n.level / (1 + toWall(room, n.wall, square.at) / 1.5)), 0);
    const who = next.below * (rug ? 0.35 : 1) >= through - 1e-6 && next.below ? next.belowName : next.walls[0]?.name;
    see(ctx, { at: square.at, items: rug ? [rug.n] : [] });
    feel(ctx, "purpose", "full-out", 1 - through, 2.5, e.t0, e.t1,
      ["Danced full out", through < 0.05 ? "nobody near enough to hear her heels" : `far enough from ${who} that her heels won't carry${rug ? ", and a rug under the board" : ""}`, "being able to dance full out at midnight"],
      ["Danced on tiptoe", `her heels at ${clock(e.t0)} would carry to ${who}${rug ? "" : ", with no rug under the board"}`, next.below ? "a rug under the practice board, or a room with nobody below" : "a practice floor further from the neighbours' wall"]);
    return square.at;
  },

  darkroom(ctx, e) {
    const bare = ctx.windows.filter((win) => !win.blackout);
    const leak = bare.reduce((most, win) => Math.max(most, 0.5 + (win.glow || 0) / 2), 0);
    see(ctx, { windows: bare.map((win) => win.n) }); feel(ctx, "purpose", "darkroom-dark", 1 - leak, 3, e.t0, e.t1,
      ["Dark as a storeroom", "blackout at every window: the prints came out clean", "a room that goes fully dark for the prints"],
      ["Fogged prints", `${bare.length === 1 ? "one window has" : `${bare.length} windows have`} no blackout, and light got to the paper`, "blackout at every window, for developing prints"]);
    const benches = ctx.floor.filter((it) => it.kind.surface && it.reachable && !it.outside).sort((a, b) => b.kind.w - a.kind.w);
    const bench = benches[0];
    feel(ctx, "purpose", "darkroom-bench", bench ? ramp(bench.kind.w, 0.3, 1) : 0.1, 2, e.t0, e.t1,
      ["Trays in a row", `the ${bench?.name} is wide enough for three trays`, "a surface wide enough for the trays"],
      bench ? ["Trays on the bedside table", `the ${bench.name} is the widest surface in the room`, "a wider surface for the trays"] : ["Trays on the floor", "no surface to work at", "a surface to lay the trays on"]);
    if (!bench) return null;
    const p = [bench.x, bench.y];
    const safe = ctx.items.find((it) => it.kind.lamp?.small && it.live && it.reachable && dist([it.x, it.y], p) <= 1.6);
    e.lit = safe ? [safe.n] : [];
    feel(ctx, "light", "safelight", safe ? 1 : 0.3, 2, e.t0, e.t1,
      ["A small light to work by", `the ${safe?.name}, with his red sash over it`, "a small lamp by the trays"],
      ["Working by feel", "no small lamp near the trays, and the big light would ruin the paper", "a small lamp near the trays"]);
    hush(ctx, e, p, { where: "the trays", id: "darkroom", doing: "work" });
    const here = walk(ctx, ctx.here, beside(bench.box));
    const water = walk(ctx, here.end, near(bathPoint(ctx), 0.35));
    feel(ctx, "purpose", "darkroom-water", water.ok ? (water.squeezed ? 0.5 : 1 - 0.5 * ramp(water.len, 3.5, 7)) : 0.1, 1, e.t0, e.t1,
      ["Water close by", `${water.len.toFixed(1)} m from the trays to the tap`, "the trays a few steps from the tap"],
      ["A wet walk", water.ok ? `${water.len.toFixed(1)} m in the dark from the trays to the tap` : "no clear way from the trays to the tap", "the trays nearer the bathroom door"]);
    return here.end;
  },

  watch(ctx, e) {
    const seats = ctx.floor.filter((it) => it.kind.seat && it.reachable && !it.holds && !it.outside);
    const garden = ctx.windows.filter((win) => win.garden);
    let best = null;
    for (const seat of seats) for (const win of garden) { const d = dist([seat.x, seat.y], win.g.mid); if (d <= 1.9 && (!best || d < best.d)) best = { seat, win, d }; }
    if (!garden.length) {
      feel(ctx, "purpose", "garden-seat", 0.15, 3, e.t0, e.t1, ["", "", ""], ["No garden to watch", `this room looks out on ${ctx.windows[0].looksAt}`, "a room with a window onto the garden"]);
      return null;
    }
    feel(ctx, "purpose", "garden-seat", best ? 0.6 + 0.4 * best.seat.kind.seat.comfort : 0.2, 3, e.t0, e.t1,
      ["A seat on the garden", `the ${best?.seat.name} by the window onto ${best?.win.looksAt}`, `the ${best?.seat.name} at the garden window`],
      best ? ["A hard seat for a long watch", `only the ${best.seat.name} at the garden window`, "a softer chair at the garden window"] : ["Stood at the glass", "no seat near a window onto the garden", "a chair at the garden window"]);
    if (!best) return null;
    const p = [best.seat.x, best.seat.y];
    const hidden = best.win.sheer || (best.win.overlooked || 0) < 0.05;
    see(ctx, { items: [best.seat.n], windows: [best.win.n] }); feel(ctx, "privacy", "unseen", hidden ? 1 : 0.3, 2.5, e.t0, e.t1,
      ["Watching, unseen", best.win.sheer ? "sheer curtains: he can see the garden and the garden can't see him" : "nobody comes by this window", "watching the garden without being watched"],
      ["Sat well back from the glass", "a bare window: anyone in the garden can see in", "sheer curtains at the garden window"]);
    const glare = glareHours(ctx, p, e.t0, e.t1);
    if (glare.length) feel(ctx, "light", "watch-glare", 1 - clamp01(glare.length * 0.25 / (0.6 * (e.t1 - e.t0))), 1, ...firstRun(glare), ["", "", ""], ["Squinting", `sun in his eyes at the window, ${clockSpan(...firstRun(glare))}`, "shade at the garden window"]);
    return p;
  },

  patio(ctx, e) {
    const { room, patio } = ctx;
    if (!patio) return PARTS.sit(ctx, e);
    const seats = ctx.floor.filter((it) => it.kind.seat && it.outside && it.reachable);
    if (!seats.length) return PARTS.sit(ctx, e); // nothing set out on the patio: they sit indoors, and that is judged instead
    const table = ctx.floor.find((it) => it.kind.surface && it.outside && seats.some((s) => boxGap(s.box, it.box) <= 0.5));
    const pair = seats.length >= 2 && dist([seats[0].x, seats[0].y], [seats[1].x, seats[1].y]) <= 2.2;
    feel(ctx, "comfort", "patio-seats", pair ? (table ? 1 : 0.75) : seats.length ? 0.4 : 0.15, 3, e.t0, e.t1,
      ["An evening on the patio", "two chairs and a table outside, as the light goes", "two chairs and a table out on the patio at dusk"],
      pair ? ["Glasses on the ground", "two chairs outside but nothing to put a glass on", "a little table between the patio chairs"] : seats.length ? ["One chair between two", "a single chair on the patio", "a second chair on the patio"] : ["A bare patio", "nothing to sit on outside", "two chairs out on the patio"]);
    const p = [seats[0].x, seats[0].y];
    const seen = room.patio.overlooked || 0;
    const screened = !sees(room.patio.seenFrom, p, ctx.floor.filter((it) => it.outside && (it.kind.tall || it.kind.touch === "plant")));
    see(ctx, { line: [room.patio.seenFrom, p] }); feel(ctx, "privacy", "patio-private", screened ? 1 : 1 - seen, 2, e.t0, e.t1,
      ["A patio to themselves", screened && seen > 0.3 ? "screened from the path" : "nobody passes this patio", "having the patio to themselves"],
      ["Waved at all evening", "the patio is in plain view of the garden path", "a screen or tall plants between the patio and the path"]);
    return p;
  },
};
PARTS.asleep = (ctx) => (ctx.bed ? walk(ctx, ctx.here, ctx.getIn).end : null);
PARTS.bedtime = (ctx, e) => {
  // Winding down in bed with a book: only what can be reached from the pillow counts.
  const { bed } = ctx;
  if (!bed) return null;
  const p = pillow(bed);
  const lamps = lampsFor(ctx, p, { fromBed: pillowBox(bed) });
  e.lit = lamps.map((it) => it.n);
  const head = pillowBox(bed); // the page is held wherever on the pillow is nearest the lamp
  const lux = lamps.reduce((sum, it) => sum + it.kind.lamp.lux * (1 - (toBox([it.x, it.y], head) / it.kind.lamp.range) * 0.7), 0);
  const sides = new Set(lamps.filter((l) => !l.kind.lamp.night).map((l) => Math.sign((l.x - bed.x) * rightOf(bed)[0] + (l.y - bed.y) * rightOf(bed)[1])));
  const both = ctx.guest.party.adults > 1 && e.two;
  feel(ctx, "light", "bed-light", lux >= 120 ? (both && sides.size < 2 ? 0.7 : 1) : 0.3 + 0.3 * clamp01(lux / 120), 2, e.t0, e.t1,
    both && sides.size >= 2 ? ["A lamp each", "a lamp on each side of the bed, each with its own switch", "a lamp each to read by"] : ["Reading in bed", `the ${lamps[0]?.name} lights the page from the pillow`, "a lamp to read by in bed"],
    lux >= 120 ? ["One lamp between two", "a lamp on one side of the bed only", "a lamp on each side of the bed"] : ["The big light or nothing", "no lamp reaches the pillow, so it was the ceiling light", "a lamp to read by in bed"]);
  if (ctx.childBed) {
    const small = [ctx.childBed.x, ctx.childBed.y];
    const shines = lamps.filter((l) => !l.kind.lamp.night && dist([l.x, l.y], small) < 2.2 && sees([l.x, l.y], small, ctx.tall));
    see(ctx, { lamps: lamps.map((it) => it.n), items: [ctx.childBed.n], line: shines.length ? [[shines[0].x, shines[0].y], small] : null });
    feel(ctx, "sleep", "lamp-off-child", shines.length ? 0.3 : lamps.length ? 1 : 0.6, 2.5, e.t0, e.t1,
      [`A lamp that lets ${ctx.guest.child} sleep`, `the ${lamps[0]?.name} is on the far side from the small bed`, `a reading lamp that didn't wake ${ctx.guest.child}`],
      shines.length ? [`The lamp kept ${ctx.guest.child} up`, `the ${shines[0].name} is ${dist([shines[0].x, shines[0].y], small).toFixed(1)} m from the small bed, in plain sight of it`, `a reading lamp out of ${ctx.guest.child}'s sight`] : ["Sat in the dark", `no lamp by the bed, and the big light would wake ${ctx.guest.child}`, "a small lamp on the far side of the bed"]);
  }
  return walk(ctx, ctx.here, ctx.getIn).end;
};

PARTS.early = (ctx, e) => {
  // One of two is up while the other sleeps on: a seat, with light that does not reach the pillow.
  const { bed } = ctx;
  const who = e.who || "the early riser", other = e.other || "the sleeper";
  const head = bed ? pillow(bed) : null;
  const seats = ctx.floor.filter((it) => it.kind.seat && it.reachable && !it.holds).map((seat) => {
    const p = [seat.x, seat.y];
    if (seat.outside) return { seat, p, lit: true, wakes: null, lamps: [], worth: 1 };
    // Of the lamps that reach the seat, the one that can't be seen from the pillow is the one switched on.
    const reach = lampsFor(ctx, p).filter((l) => !l.kind.lamp.night);
    const shows = (l) => !!head && dist([l.x, l.y], head) < 3 && sees([l.x, l.y], head, ctx.tall);
    const lamps = reach.filter((l) => !shows(l));
    const day = daylight(ctx, p, e.t0 + 1) > 60;
    const wakes = !lamps.length && !day ? reach.find(shows) || null : null;
    const lit = lamps.length > 0 || day;
    return { seat, p, lit, wakes, lamps, worth: wakes ? 0.35 : lit ? 1 : 0.45 };
  }).sort((a, b) => b.worth * (0.7 + 0.3 * b.seat.kind.seat.comfort) - a.worth * (0.7 + 0.3 * a.seat.kind.seat.comfort));
  const best = seats[0];
  if (!best) {
    feel(ctx, "comfort", "early-seat", 0.2, 3, e.t0, e.t1, ["", "", ""], ["Crept out to the lounge", `nowhere for ${who} to sit while ${other} slept`, `somewhere for ${who} to sit in the early morning`]);
    return null;
  }
  e.lit = best.lamps.map((it) => it.n);
  see(ctx, { at: best.p, items: [best.seat.n], lamps: e.lit, line: best.wakes ? [[best.wakes.x, best.wakes.y], head] : head ? [best.p, head] : null });
  feel(ctx, "comfort", "early-seat", best.worth * (0.7 + 0.3 * best.seat.kind.seat.comfort), 3, e.t0, e.t1,
    [`${who}'s early hour`, best.seat.outside ? `${who} sat out on the patio in the first light, and ${other} slept on` : `${who} read by the ${best.lamps[0]?.name || "window"}, out of sight of the pillow, and ${other} slept on`, `an early-morning seat that let ${other} sleep`],
    best.wakes ? [`Woke ${other}`, `the ${best.wakes.name} ${who} read by is ${dist([best.wakes.x, best.wakes.y], head).toFixed(1)} m from the pillow, in plain sight of it`, `an early-morning seat whose lamp can't be seen from the pillow`] : !best.lit ? ["Sat in the dark", `with the blackout drawn for ${other}, no lamp reaches the ${best.seat.name}`, `a lamp by the early-morning seat, out of sight of the pillow`] : ["A hard seat at six", `only the ${best.seat.name} for ${who} to sit in`, "a softer early-morning seat"]);
  warm(ctx, e, best.p, { where: best.seat.outside ? "out on the patio" : `in the ${best.seat.name}`, id: "early", under: best.seat });
  return best.p;
};

function childNight(ctx, e) {
  const { guest, bed, childBed } = ctx;
  const t0 = guest.childBedtime || e.t0;
  if (!childBed) {
    feel(ctx, "sleep", "child-bed", 0.25, 3, t0, e.t1, ["", "", ""], ["Three in the bed", `no bed for ${guest.child}`, `a bed for ${guest.child}`]);
    return;
  }
  const a = pillow(bed), b = [childBed.x, childBed.y];
  const close = dist(a, b) <= 3.5 && sees(a, b, ctx.tall);
  feel(ctx, "sleep", "child-bed", close ? 1 : 0.5, 3, t0, e.t1,
    [`${guest.child} in sight`, `the ${childBed.name} can be seen from the big bed`, `${guest.child}'s bed in sight of ours`],
    ["Getting up to check", `the ${childBed.name} can't be seen from the big bed`, `${guest.child}'s bed where we could see it`]);
  // Bedtime comes before dark: is the small bed out of the evening sun, or the blackout drawn?
  const bare = ctx.windows.filter((win) => !win.blackout);
  const lux = bare.reduce((sum, win) => sum + (300 * sky(t0) * win.width * (win.sheer ? 0.75 : 1)) / (1 + dist(b, win.g.mid) ** 2 / 2), 0);
  if (sky(t0) > 0) {
    feel(ctx, "sleep", "child-dark", 1 - 0.75 * clamp01(lux / 40), 2, t0, t0 + 1,
      ["Asleep by half past", `dark enough for ${guest.child} at ${clock(t0)}, with the sun still up`, `a room dark enough for ${guest.child}'s bedtime`],
      ["Still light at bedtime", `daylight on the small bed at ${clock(t0)}`, `blackout curtains for ${guest.child}'s bedtime`]);
  }
}

// ---------- checks shared by several parts ----------

function spotLight(ctx, e, p, { target, surface = null, where, id, eyes = null }) {
  const need = e.t1 - e.t0;
  const lamps = lampsFor(ctx, p, { surface });
  e.lit = lamps.map((it) => it.n);
  let worst = { lux: Infinity, t: e.t0 };
  for (let t = e.t0; t < e.t1 - 1e-6; t += 0.5) { const lux = daylight(ctx, p, t) + lampLux(lamps, p); if (lux < worst.lux) worst = { lux, t }; }
  const enough = clamp01(worst.lux / target);
  const big = enough < 0.6;
  see(ctx, { at: p, t: worst.t, lamps: lamps.map((it) => it.n) }); feel(ctx, "light", `light:${id}`, big ? Math.max(enough, 0.5 * clamp01((worst.lux + CEILING_LUX) / target)) : enough, 2, e.t0, e.t1,
    lamps.length ? ["Good light", `the ${lamps[0].name} lights ${where}`, `good light at ${where}`] : ["Good daylight", `plenty of daylight at ${where}`, `the daylight at ${where}`],
    ["Peering", `by ${clock(worst.t)} only the big ceiling light reaches ${where}`, `a lamp at ${where}`]);
  const glare = glareHours(ctx, p, e.t0, e.t1, eyes);
  if (glare.length || sky((e.t0 + e.t1) / 2) > 0.2) {
    const run = glare.length ? firstRun(glare) : [e.t0, e.t1];
    see(ctx, { at: eyes || p, t: glare.length ? run[0] + 0.25 : e.t0, sun: true });
    feel(ctx, "light", `glare:${id}`, 1 - clamp01((glare.length * 0.25) / (0.6 * need)), 2, run[0], run[1],
      ["No glare", `${where} is out of the direct sun`, `${where} out of the glare`],
      ["Squinting", `glare on ${where}, ${clockSpan(run[0], run[1])}`, `shade on ${where} when the sun comes round at ${clock(run[0])}`]);
  }
}

function hush(ctx, e, p, { where, id, doing, need = "quiet", weight = 2 }) {
  const q = quietOver(ctx, p, e.t0, e.t1);
  const loud = q.level * ctx.guest.noise * (doing === "sleep" ? 1.3 : 1);
  const when = q.hours.length ? clockSpan(q.hours[0], q.hours[q.hours.length - 1] + 0.5) : clock(q.t);
  see(ctx, { at: p, t: q.t, noise: q.loudest }); feel(ctx, need, `quiet:${id}`, 1 - clamp01(loud * 1.25), weight, q.hours.length ? q.hours[0] : e.t0, e.t1,
    ["Peace and quiet", q.loudest ? `${q.loudest} can barely be heard at ${where}` : `nothing to hear at ${where}`, `the quiet`],
    [doing === "sleep" ? "Kept awake" : "Hard to hear yourself think", `${q.loudest}, ${when}, at ${where}`, doing === "sleep" ? `a quieter night, further from ${q.loudest}` : `a quieter spot to ${doing}`]);
}

function warm(ctx, e, p, { where, id, under = null }) {
  let worst = null;
  for (let t = e.t0; t < e.t1 - 1e-6; t += 0.5) { const w = warmthAt(ctx, p, t, { under }); if (!worst || w.score < worst.score) worst = { ...w, t }; }
  see(ctx, { at: p, t: worst.t, sun: true }); feel(ctx, "comfort", `warmth:${id}`, worst.score, 1.2, e.t0, e.t1,
    worst.help === "fan" ? ["A breeze", `the fan keeps it comfortable ${where}`, "the fan on a warm afternoon"] : worst.help === "blanket" ? ["Wrapped up", `${Math.round(worst.deg)}° ${where}, and a blanket on the chair`, "the blanket left on the chair"] : ["Just right", `${Math.round(worst.deg)}° ${where}`, "a room at just the right warmth"],
    worst.felt > ctx.guest.comfortTemp[1] ? ["Too warm", `${Math.round(worst.deg)}° ${where} at ${clock(worst.t)}, with the sun coming in`, "a fan, or sheer curtains against the afternoon sun"] : ["Chilly", `${Math.round(worst.deg)}° ${where} at ${clock(worst.t)}`, "a blanket on the chair"]);
}

/** What a walker could catch a foot on: things left on the floor, luggage, cords across the way, a rug's edge for the unsteady. */
function hazards(ctx, way) {
  const found = [];
  const along = (test) => way.pts.some((p, i) => { if (!i) return test(p); const a = way.pts[i - 1], n = Math.ceil(dist(a, p) / 0.1); for (let s = 0; s <= n; s++) if (test([a[0] + ((p[0] - a[0]) * s) / n, a[1] + ((p[1] - a[1]) * s) / n])) return true; return false; });
  for (const it of ctx.items) {
    if (it.mount === "top" && !it.on && !it.misplaced && along((p) => dist(p, [it.x, it.y]) < 0.4)) found.push(`the ${it.name} left on the floor`);
    if (it.outlet && it.mount !== "wall" && dist(it.outlet.at, [it.x, it.y]) > 0.6 && along((p) => toSegment(p, [it.x, it.y], it.outlet.at) < 0.12 && dist(p, [it.x, it.y]) > 0.45)) found.push(`the ${it.name}'s cord`);
    if (it.kind.flat && ctx.guest.unsteady && !it.misplaced && along((p) => inBox(p, it.box)) && along((p) => !inBox(p, it.box, 0.05))) found.push("the edge of the rug");
  }
  for (const piece of ctx.luggageOnFloor) if (along((p) => toBox(p, piece.box) < ctx.guest.radius + 0.12)) found.push(`the ${piece.name} on the floor`);
  return found;
}

/** What the open door shows: five lines of sight fanned into the room, the middle ones counting most. */
function firstView(ctx) {
  const { room } = ctx;
  const g = opening(room, room.door), from = [g.mid[0] + g.normal[0] * 0.05, g.mid[1] + g.normal[1] * 0.05];
  const solid = ctx.floor.filter((it) => !it.outside);
  const seen = new Map(), rays = [];
  let total = 0, weightSum = 0, close = false;
  [[-24, 1], [-12, 2], [0, 3], [12, 2], [24, 1]].forEach(([deg, weight]) => {
    const a = (deg * Math.PI) / 180, n = g.normal;
    const v = [n[0] * Math.cos(a) - n[1] * Math.sin(a), n[0] * Math.sin(a) + n[1] * Math.cos(a)];
    let hit = null, far = rayBox(from, [-v[0], -v[1]], { x0: 0, y0: 0, x1: room.w, y1: room.d }); // not used; the wall is found below
    far = Math.min(...[v[0] > 0 ? (room.w - from[0]) / v[0] : v[0] < 0 ? -from[0] / v[0] : Infinity, v[1] > 0 ? (room.d - from[1]) / v[1] : v[1] < 0 ? -from[1] / v[1] : Infinity]);
    for (const it of solid) { const t = rayBox(from, v, it.box); if (t < far) { far = t; hit = it; } }
    const at = [from[0] + v[0] * far, from[1] + v[1] * far];
    let score, label;
    if (hit) {
      const tops = ctx.items.filter((t) => t.on === hit);
      if (far < 1.1) { score = 0.2; label = `the side of the ${hit.name}, a step inside`; close = true; }
      else if (hit.kind.bed) { score = far < 3 ? 0.3 : 0.5; label = `the ${Math.abs(frontOf(hit)[0] * v[0] + frontOf(hit)[1] * v[1]) > 0.7 ? "foot" : "side"} of the bed`; }
      else if (tops.some((t) => t.kind.touch === "flowers")) { score = 1; label = `a jar of flowers on the ${hit.name}`; }
      else if (hit.kind.seat?.arms) { score = 1; label = "an armchair waiting"; }
      else if (hit.kind.touch === "plant") { score = 0.9; label = "a fern in a pot"; }
      else if (hit.kind.surface?.work) { score = 0.65; label = "the desk"; }
      else if (hit.kind.luggage) { score = 0.45; label = `the ${hit.name}`; }
      else if (hit.kind.tall) { score = 0.4; label = `the side of the ${hit.name}`; }
      else { score = 0.55; label = `the ${hit.name}`; }
    } else {
      const on = (o) => { const w = opening(room, o); return toSegment(at, w.a, w.b) < 0.12; };
      const win = ctx.windows.find(on);
      const hung = ctx.items.find((it) => it.mount === "wall" && (it.kind.touch || it.kind.mirror) && dist(at, [it.x, it.y]) < 0.6);
      if (win) { score = 0.75 + 0.25 * (win.view ?? 0.6); label = `the window onto ${win.looksAt}`; }
      else if (on(room.bath)) { score = 0.15; label = "the bathroom door"; }
      else if (hung) { score = 0.85; label = `the ${hung.name} on the far wall`; }
      else { score = 0.5; label = "a bare wall"; }
    }
    total += score * weight; weightSum += weight;
    rays.push([from, at]);
    seen.set(label, (seen.get(label) || 0) + weight);
  });
  const sees_ = [...seen.entries()].sort((a, b) => b[1] - a[1])[0][0];
  return { score: total / weightSum, sees: sees_, close, rays };
}

/** Things true of the whole stay, not of one hour. */
function wholeStay(ctx, t0, t1) {
  const { room, guest, items } = ctx;
  const area = room.w * room.d;
  const indoors = items.filter((it) => !it.outside && !it.misplaced);
  // Calm: how much floor is taken, and how much there is to look at.
  const taken = ctx.floor.filter((it) => !it.outside).reduce((sum, it) => sum + (it.box.x1 - it.box.x0) * (it.box.y1 - it.box.y0), 0) + ctx.luggageOnFloor.reduce((sum, l) => sum + (l.box.x1 - l.box.x0) * (l.box.y1 - l.box.y0), 0);
  const share = taken / area;
  feel(ctx, "calm", "floor", ramp(share, 0.58, 0.36), 2, t0, t1,
    ["Room to breathe", `${Math.round(share * 100)}% of the floor is taken up`, "how uncrowded the room felt"],
    ["Crowded", `${Math.round(share * 100)}% of the floor is furniture`, "less furniture and more floor"]);
  const busy = indoors.reduce((sum, it) => sum + it.kind.vis * (it.motif ? 1.3 : 1) * (it.mount === "top" && !it.on ? 2 : 1) * (it.spare ? 2 : 1), 0) / area;
  feel(ctx, "calm", "busy", ramp(busy, 1.25, 0.72), 2, t0, t1,
    ["Easy on the eye", `${indoors.length} things in the room, each with a job`, "a room that was easy on the eye"],
    ["A lot to look at", `${indoors.length} things in a ${Math.round(area)} m² room`, "fewer things in the room"]);
  // Getting about: the ways a guest walks most.
  const door = doorPoint(ctx);
  const ways = [];
  if (ctx.bed) {
    const bedside = walk(ctx, door, ctx.getIn);
    ways.push(["from the door to the bed", bedside]);
    // (a window over the bed is reached from the bed)
    for (const win of ctx.windows.filter((w) => !w.door && toBox([w.g.mid[0] + w.g.normal[0] * 0.45, w.g.mid[1] + w.g.normal[1] * 0.45], ctx.bed.box) > 0.3)) ways.push([`from the bed to the window onto ${win.looksAt}`, walk(ctx, bedside.ok ? bedside.end : door, near([win.g.mid[0] + win.g.normal[0] * 0.45, win.g.mid[1] + win.g.normal[1] * 0.45], 0.5))]);
  }
  ways.push(["from the door to the bathroom", walk(ctx, door, near(bathPoint(ctx), 0.35))]);
  const bad = ways.filter(([, w]) => !w.ok || w.squeezed);
  const clear = ways.reduce((sum, [, w]) => sum + (w.ok ? (w.squeezed ? 0.35 : 1) : 0), 0) / ways.length;
  see(ctx, { path: (bad[0] || ways[0])[1].pts }); feel(ctx, "ease", "clearance", clear, 2, t0, t1,
    ["Room to move", `${(guest.radius * 2).toFixed(1)} m clear on every way through the room`, "having room to move about"],
    ["Tight squeezes", bad.length ? `${bad[0][1].ok ? `it is a squeeze ${bad[0][0]}, past ${pinch(ctx, bad[0][1])}` : `no way ${bad[0][0]}`}; ${guest.short} wants ${(guest.radius * 2).toFixed(1)} m to walk through` : "", "wider ways through the room"]);
  if (room.bathroom.step && guest.unsteady) {
    feel(ctx, "ease", "shower", 0.25, 2, t0, t1, ["", "", ""], ["A high step into the bath", "this room has a bath to climb into, not a walk-in shower", "a room with a walk-in shower"]);
  } else if (guest.unsteady) {
    feel(ctx, "ease", "shower", 1, 2, t0, t1, ["A shower to walk into", "this room has a level walk-in shower", "the walk-in shower"], ["", "", ""]);
  }
  // Feels like the inn: the house pattern here and there, and a few touches where they are seen.
  const motif = indoors.concat(items.filter((it) => it.outside)).filter((it) => it.motif && !it.spare).length;
  feel(ctx, "character", "motif", [0.35, 0.7, 1, 1, 0.7, 0.5][Math.min(motif, 5)], 2, t0, t1,
    ["The house pattern, lightly", `the kettle-sprig stripe on ${motif} things: enough to know where you are`, "the kettle-sprig stripe here and there"],
    motif > 3 ? ["Stripes on everything", `the kettle-sprig stripe on ${motif} things`, "the house pattern on fewer things"] : ["Could be anywhere", motif ? "the house pattern on only one thing" : "nothing in the room carries the house pattern", "a little of the inn's own pattern in the room"]);
  const touches = new Set();
  const eyes = [door].concat(ctx.bed ? [pillow(ctx.bed)] : []);
  for (const it of indoors) {
    if (!it.kind.touch) continue;
    if (it.kind.touch === "picture" && eyes.some((p) => dist(p, [it.x, it.y]) <= 4.5 && sees(p, [it.x, it.y], ctx.tall))) touches.add("picture");
    if (it.kind.touch === "plant" && ctx.windows.some((win) => dist(win.g.mid, [it.x, it.y]) <= 1.6)) touches.add("plant");
    if (it.kind.touch === "flowers" && it.on) touches.add("flowers");
  }
  const misses = indoors.filter((it) => it.kind.touch && !touches.has(it.kind.touch));
  feel(ctx, "character", "touches", [0.4, 0.75, 1, 1][Math.min(touches.size, 3)], 1.5, t0, t1,
    ["Small touches", `${[...touches].map((t) => ({ picture: "a print where the eye lands", plant: "a fern in the light of the window", flowers: "flowers on the table" })[t]).join(", ")}`, "the small touches, each in the right place"],
    ["A little bare", misses.length ? `the ${misses[0].name} is ${misses[0].kind.touch === "plant" ? "too far from a window to do well" : misses[0].kind.touch === "picture" ? "hung where nobody looks" : "on the floor"}` : "nothing personal in the room", "a print in sight of the bed, or a fern by the window"]);
  // Who can see in.
  if (ctx.bed) {
    const p = pillow(ctx.bed), g = opening(room, room.door);
    const fromDoor = sees(g.mid, p, ctx.tall) && ((p[0] - g.mid[0]) * g.normal[0] + (p[1] - g.mid[1]) * g.normal[1]) / (dist(p, g.mid) || 1) > 0.5;
    let exposed = 0, through = null;
    for (const win of ctx.windows) {
      const seen = (win.overlooked || 0) * (win.sheer || win.blackout ? 0.15 : 1) * (sees(win.g.mid, p, ctx.tall) ? 1 : 0.3);
      if (seen > exposed) { exposed = seen; through = win; }
    }
    see(ctx, { line: [g.mid, p] }); feel(ctx, "privacy", "bed-from-door", fromDoor ? 0.4 : 1, 1, t0, t1,
      ["Out of sight of the door", "the pillow can't be seen when the door opens", "a bed out of sight of the door"],
      ["On show from the door", `the pillow is in plain view from ${room.site.garden ? "the path" : "the corridor"} when the door opens`, "a bed out of sight of the door"]);
    see(ctx, { line: through ? [through.g.mid, p] : null }); feel(ctx, "privacy", "overlooked", 1 - exposed, 2, t0, t1,
      ["Nobody looking in", ctx.windows.some((w) => w.overlooked > 0.3) ? "curtains at the window people pass" : "no window that anyone passes", "not being overlooked"],
      ["Overlooked", `the bed can be seen through the window onto ${through?.looksAt}`, `curtains at the window onto ${through?.looksAt}`]);
  }
}

// ---------- delights ----------

/**
 * What a delight's test (rooms-data.js) may ask of the room. Things are the engine's own records: x, y, kind,
 * on (what it stands on), outside, live, reachable. A test gives back something truthy when the delight is
 * there; an array of the things involved lets the page point at them.
 */
function asker(ctx) {
  const at = (a) => (Array.isArray(a) ? a : [a.x, a.y]);
  const ok = (it) => it && !it.misplaced && !it.clash && it.reachable !== false;
  const q = {
    room: ctx.room, guest: ctx.guest, bed: ctx.bed, childBed: ctx.childBed,
    own: (id) => ctx.items.find((it) => it.id === id && ok(it) && (it.mount !== "top" || it.on)) || null,
    all: (test) => ctx.items.filter((it) => ok(it) && it.box && test(it.kind, it)),
    dist: (a, b) => dist(at(a), at(b)),
    gap: (a, b) => boxGap(a.box, b.box),
    sees: (a, b) => sees(at(a), at(b), ctx.tall),
    door: doorPoint(ctx),
    doorway: opening(ctx.room, ctx.room.door).mid,
    pillow: ctx.bed ? pillow(ctx.bed) : null,
    byPillow: (it, reach = REACH) => !!ctx.bed && toBox([it.x, it.y], pillowBox(ctx.bed)) <= reach,
    windows: (test = () => true) => ctx.windows.filter(test),
    nearWindow: (it, within_, test = () => true) => ctx.windows.find((win) => test(win) && dist([it.x, it.y], win.g.mid) <= within_) || null,
    faces: (it, target, cos = 0.6) => { const f = frontOf(it), p = at(target), d = dist(p, [it.x, it.y]) || 1; return (f[0] * (p[0] - it.x) + f[1] * (p[1] - it.y)) / d >= cos; },
    facesWay: (it, way, cos = 0.7) => { const f = frontOf(it); return f[0] * way[0] + f[1] * way[1] >= cos; },
    lit: (it, within_ = 1.6) => ctx.items.filter((l) => l.kind.lamp && l.live && l.reachable && dist([l.x, l.y], [it.x, it.y]) <= within_),
    clearRound: (p) => Math.min(at(p)[0], at(p)[1], ctx.room.w - at(p)[0], ctx.room.d - at(p)[1], ...ctx.blockers().map((b) => toBox(at(p), b.box))) * 2,
    square: () => clearSquare(ctx),
    flushToWall: (it) => !!it.outside || Math.min(it.box.x0, it.box.y0, ctx.room.w - it.box.x1, ctx.room.d - it.box.y1) < 0.02,
    check: (id) => ctx.checks.find((c) => c.id === id || c.id.split(":")[0] === id) || null,
    need: (id) => { const mine = ctx.checks.filter((c) => c.need === id); return mine.length ? mine.reduce((sum, c) => sum + c.score, 0) / mine.length : 1; },
    wayIn: () => walk(ctx, doorPoint(ctx), ctx.getIn || near([ctx.room.w / 2, ctx.room.d / 2], 0.6)),
  };
  return q;
}

// ---------- the stay ----------

/**
 * Stars, to the half, from one (a kind guest never gives none) to five. A sound room with no delight in it
 * comes to about three and a half; four and up needs some of what the guest would love; five needs nearly all.
 */
export const starsFor = (joy) => Math.round((1 + 4 * joy) * 2) / 2;

/**
 * Live a guest's stay in a room. Returns:
 *   valid, problems, cost, overBudget
 *   checks      every moodlet: { id, need, score, weight, t0, t1, tone, title, cause, say }
 *   needs       per need the guest cares about: { id, name, score, weight, worst }
 *   mood, stars the needs combined so the weakest weighs most; stars is mood out of five, to the half
 *   stay        the day in order: { do, label, t0, t1, at, path, lit, away }
 *   luggage, outlets, windows, drawn   for drawing
 */
export function simulate(room, layout, guest, shop) {
  const catalogue = { ...shop, ...(guest.belongings || {}) };
  const ctx = setUp(room, layout, guest, catalogue);
  prepare(ctx);
  const first = guest.schedule[0].t0, last = guest.schedule[guest.schedule.length - 1].t1;
  const outside = inward(room, room.door, -OUTSIDE);
  ctx.here = doorPoint(ctx);
  const stay = [];
  for (const entry of guest.schedule) {
    const e = { ...entry, lit: [] };
    ctx.spot = null; ctx.ev = null;
    const got = PARTS[e.do](ctx, e);
    let path, at;
    if (got === "away") { at = outside; path = [ctx.here, doorPoint(ctx), outside]; ctx.here = doorPoint(ctx); }
    else if (got && got.pts) { at = got.end; path = [...got.pts]; if (e.back) path = [...path, ...got.pts.slice().reverse()]; at = e.back ? got.pts[0] : got.end; ctx.here = at; }
    else {
      at = got || ctx.here;
      const way = walk(ctx, ctx.here, near(at, 0.3));
      path = way.ok ? [...way.pts, at] : [ctx.here, at];
      ctx.here = at;
    }
    stay.push({ do: e.do, label: e.label, t0: e.t0, t1: e.t1, floor: ctx.level, at, path, lit: e.lit, away: got === "away", back: !!e.back });
  }
  ctx.spot = null;
  wholeStay(ctx, first, last);
  // What they brought and found no place for; what cannot be used where it is.
  const unplaced = Object.entries(guest.belongings || {}).filter(([id]) => !ctx.items.some((it) => it.id === id && !it.misplaced));
  for (const [id, kind] of unplaced) {
    feel(ctx, "luggage", `left-in-case:${id}`, 0.4, 1, first, last, ["", "", ""], ["Still in the case", `${kind.name} never came out: nowhere was made for it`, `a place for ${kind.name.replace(/^(His|Her|Their) /, (m) => m.toLowerCase())}`]);
  }
  for (const it of ctx.items.filter((x) => x.trouble)) {
    see(ctx, { items: [it.n] });
    feel(ctx, "ease", `unusable:${it.n}`, 0.2, 2, first, last, ["", "", ""], ["In the way", `the ${it.name} ${it.trouble}, so it can't be used`, `the ${it.name} somewhere it fits`]);
  }
  const q = asker(ctx);
  const delights = (guest.delights || []).map((d) => {
    const part = stay.find((p) => p.do === d.at) || stay[0];
    let found = false, items = [];
    try { const got = d.test(q); found = !!got; items = Array.isArray(got) ? got.filter((it) => it && it.n !== undefined).map((it) => it.n) : []; } catch { found = false; }
    return { id: d.id, found, t: part.t0 + Math.min(0.25, (part.t1 - part.t0) / 2), bubble: d.bubble, say: d.say, hint: d.hint, title: d.title, items };
  });

  const needs = NEEDS.map((need) => {
    const mine = ctx.checks.filter((c) => c.need === need.id);
    const weight = guest.weights[need.id] || 0;
    // Inside one need a single bad moment dents and does not sink: three parts the average, one part the worst.
    const total = mine.reduce((sum, c) => sum + c.weight, 0);
    const score = mine.length ? (1 - DENT) * (mine.reduce((sum, c) => sum + c.weight * c.score, 0) / total) + DENT * Math.min(...mine.map((c) => c.score)) : null;
    const worst = mine.slice().sort((a, b) => a.score - b.score)[0] || null;
    return { ...need, weight, score, worst, checks: mine };
  }).filter((n) => n.weight > 0 && n.score !== null);
  const mood = combine(needs);
  const share = delights.length ? delights.filter((d) => d.found).length / delights.length : 0;
  const joy = delights.length ? (1 - DELIGHT_SHARE) * mood + DELIGHT_SHARE * share : mood;
  const overBudget = Math.max(0, ctx.cost - guest.budget);
  return {
    valid: !ctx.problems.length && !overBudget, problems: ctx.problems, cost: ctx.cost, overBudget,
    checks: ctx.checks, needs, mood, delights, joy, stars: starsFor(joy), canCheckOut: !overBudget,
    unplaced: unplaced.map(([id]) => id),
    stay, t0: first, t1: last,
    luggage: ctx.luggage, drawn: ctx.drawn,
    outlets: ctx.outlets.map((o) => ({ at: o.at, used: o.used.length })),
    items: ctx.items.map((it) => ({ n: it.n, live: it.live, on: it.on ? it.on.n : null, reachable: it.reachable, needsPower: !!it.kind.power, outlet: it.outlet ? it.outlet.at : null, trouble: it.trouble || null })),
  };
}

/** Where the guest is at a time, and which moodlets they have by then. */
export function momentAt(result, t) {
  const part = result.stay.find((s) => t >= s.t0 && t < s.t1) || [...result.stay].reverse().find((s) => t >= s.t1) || result.stay[0];
  const walking = Math.min(0.3, (part.t1 - part.t0) * 0.4);
  const share = part.back ? clamp01((t - part.t0) / (part.t1 - part.t0)) : clamp01((t - part.t0) / walking);
  let left = share * part.path.slice(1).reduce((sum, p, i) => sum + dist(p, part.path[i]), 0);
  let at = part.path[0];
  for (let i = 1; i < part.path.length; i++) {
    const step = dist(part.path[i], part.path[i - 1]);
    if (left <= step) { const f = step ? left / step : 0; at = [part.path[i - 1][0] + (part.path[i][0] - part.path[i - 1][0]) * f, part.path[i - 1][1] + (part.path[i][1] - part.path[i - 1][1]) * f]; left = -1; break; }
    left -= step; at = part.path[i];
  }
  const felt = result.checks.filter((c) => c.tone !== "flat" && c.t0 <= t);
  const noticed = result.delights.filter((d) => d.found && d.t <= t);
  const fresh = felt.filter((c) => c.t0 > t - 1); // new in the last hour
  return { part, at, floor: part.floor, away: part.away && share >= 1, now: felt.filter((c) => c.t1 > t), felt, fresh, noticed, bubble: noticed.find((d) => t - d.t < 0.75) || null, drawn: result.drawn.some(([a, b]) => t >= a && t < b) };
}

// ---------- the review ----------

/**
 * A short, kind, particular review, put together from the moodlets: the two or three things that mattered
 * most and went well, and gently, the one or two that would have made the stay. `guest.voice` gives the words.
 */
export function review(result, guest) {
  const weight = Object.fromEntries(result.needs.map((n) => [n.id, n.weight]));
  const pull = (c) => (weight[c.need] || 0) * c.weight;
  const distinct = (list, n) => { const out = [], seen = new Set(); for (const c of list) { if (seen.has(c.say) || !c.say) continue; seen.add(c.say); out.push(c); if (out.length === n) break; } return out; };
  const glad = distinct(result.checks.filter((c) => c.tone === "glad" && weight[c.need]).sort((a, b) => pull(b) - pull(a)), 2);
  const wishes = distinct(result.checks.filter((c) => c.score < 0.6 && weight[c.need]).sort((a, b) => pull(b) * (1 - b.score) - pull(a) * (1 - a.score)), result.stars >= 4 ? 1 : 2);
  const list = (things) => (things.length > 2 ? `${things.slice(0, -1).join(", ")} and ${things[things.length - 1]}` : things.join(" and "));
  const tier = result.stars >= 4 ? "high" : result.stars >= 2.5 ? "mid" : "low";
  const v = guest.voice;
  const lines = [v.open[tier]];
  const loved = result.delights.filter((d) => d.found);
  if (loved.length && v.delight) lines.push(v.delight.replace("{things}", list(loved.slice(0, 3).map((d) => d.say))));
  if (glad.length) lines.push(v.praise.replace("{things}", list(glad.map((c) => c.say))));
  if (wishes.length) lines.push(v.wish.replace("{things}", list(wishes.map((c) => c.say))));
  lines.push(v.close[tier]);
  return { stars: result.stars, by: v.by, lines, text: lines.join(" "), glad, wishes, loved };
}
