// Cottage: a level file turned into things to draw. No three.js and no page here, so node can run it
// (scripts/cottage/test_level.mjs): the level and the catalogue go in; out come a few big batches of
// triangles (the Build pieces and the landscape as one, with every wall that can be cut away numbered), where
// each catalogue item stands, the lights, and the numbers for a cutaway.
//
// The level is the game's own format (cottage/levels/*.json): floors; rooms in the shape gallery/rooms-data.js
// uses (w, d, ceiling, door, windows by wall and distance along it) with a place on the site added; layout
// items as the needs engine reads them (kind, x, y, rot, floor); a landscape layer; lights; occupants in the
// shape of a guest. Measures: metres, x east, y south. Drawn: X east, Y up, Z south.

export const SIDES = ["N", "E", "S", "W"];
// Which sides are towards the camera from each of the four fixed views (the camera stands to the SE, SW, NW, NE).
export const NEAR = [["S", "E"], ["S", "W"], ["N", "W"], ["N", "E"]];
// near and far: a piece swapped by zoom (an item's `lod`): the full version from the level's `site.lod_from` pixels a metre in (Room), the light one under it
export const GROUP = { always: 0, upper: (room, side) => 1 + room * 4 + SIDES.indexOf(side), roof: (b) => 40 + b, loft: 50, near: 60, far: 61, count: 64 };

const hex = (s) => [parseInt(s.slice(1, 3), 16) / 255, parseInt(s.slice(3, 5), 16) / 255, parseInt(s.slice(5, 7), 16) / 255];
const mul = (c, k) => [Math.min(1, c[0] * k), Math.min(1, c[1] * k), Math.min(1, c[2] * k)];
const mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
const rnd = (n) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

export const PAINT = {
  snow: hex("#f3f6fb"), snowShade: hex("#d5deee"), snowDeep: hex("#b9c6de"), stone: hex("#b9b2a6"), stoneDark: hex("#8f8a84"),
  sage: hex("#a9c39a"), cream: hex("#f1e6c8"), trim: hex("#fff6df"), copper: hex("#b5683a"), copperDark: hex("#8a4c28"),
  red: hex("#b5483f"), teal: hex("#2f6f73"), mustard: hex("#d9a441"), straw: hex("#e0b84a"), cut: hex("#4a3a34"),
  glass: hex("#ffd98a"), pine: hex("#2f5d3a"), far: hex("#56628c"), farRoof: hex("#aab6d6"),
  roofTop: hex("#f3f6fb"), roofShade: hex("#d5deee"),
};
// What the ground and the roofs wear: snow in winter, a lawn and shingles in summer (a level's site.season).
const SEASONS = {
  winter: { snow: PAINT.snow, snowShade: PAINT.snowShade, snowDeep: PAINT.snowDeep, roofTop: PAINT.roofTop, roofShade: PAINT.roofShade, leaf: hex("#dfe9e6"), bloom: false },
  summer: { snow: hex("#b7d79a"), snowShade: hex("#a3c987"), snowDeep: hex("#8cb673"), roofTop: hex("#c98a6a"), roofShade: hex("#a86e52"), leaf: hex("#5e9a3c"), bloom: true },
  // (the Landscape kit's other two: one mesh serves every season, its leaf colour swapped; catalogue/resort.json `seasons`)
  spring: { snow: hex("#c6e6a2"), snowShade: hex("#b4db8e"), snowDeep: hex("#9cc777"), roofTop: hex("#c98a6a"), roofShade: hex("#a86e52"), leaf: hex("#9ccc4c"), bloom: true },
  autumn: { snow: hex("#cfc58e"), snowShade: hex("#c1b47c"), snowDeep: hex("#a99c66"), roofTop: hex("#c98a6a"), roofShade: hex("#a86e52"), leaf: hex("#d4782e"), bloom: false },
};
const FLOORS = {
  "boards-honey": ["#c98f55", "#bd834b", "#d39a60"], "boards-pale": ["#dcbf92", "#d2b384", "#e4c99f"], "boards-dark": ["#8f6240", "#84583a", "#9a6b47"],
  "tile-slate": ["#7d8794", "#6f7986"], "earth-straw": ["#a8854f", "#9d7a47", "#b39058"],
  // the campground's: a tent's canvas groundsheet, and a cabin's rough-sawn camp boards
  "groundsheet": ["#c9b98f", "#c2b287", "#cfc097"], "boards-camp": ["#a9764a", "#9d6c42", "#b47f51"],
  // the pottery's: a gallery's terracotta tiles (laid as the slate is), a studio's swept concrete
  "tile-terracotta": ["#c98a64", "#bd7d58"], "concrete": ["#bfb8ac", "#b8b1a5", "#c5beb2"],
};
const WALLS = {
  "plaster-cream": "#f1e6c8", "plaster-sage": "#cfdcc0", "plaster-teal": "#a9c9c4", "plank-brown": "#b07a4a",
  "clapboard-sage": "#9db58c", "clapboard-cream": "#efe3c0", "plank-red": "#a8473c",
  // canvas for a tent (its lines every 0.45 m read as seams), logs for a cabin (the same lines read as courses)
  "canvas-cream": "#eadfc2", "canvas-sage": "#b9c79e", "log-honey": "#b7834f", "log-brown": "#8f6240",
  // the pottery's: a gallery's limewashed walls (pale, so the pots are the colour), and warm clay brick outside
  "limewash": "#f5f0e4", "brick-clay": "#b86d4f",
};
// What a patio is laid with: felt tiles on the baseboard, in the toy-scale ground's own colours.
const PATIOS = {
  deck: null, pale: ["#e9e2d2"], mown: ["#c6e0a4", "#b3d38e"], sand: ["#e8d3a2", "#dfc893"], flag: ["#b9b2a6", "#a9a296", "#c4bdb0"],
  felt: ["#d9c38e", "#cfb883"],
  // the street's (round four): a muddy street, laid as the sand is, and its wheel ruts a shade darker
  mud: ["#8a6b4e", "#83654a"], ruts: ["#6f5440", "#6a503d"],
};

/** A batch of triangles: position, normal, colour, and four numbers a point carries (its cutaway group, which
 *  light makes it glow, a flag for window glass, how far into the haze it is). With `uv`, a place on the sheet;
 *  with `anim`, a pivot, an axis and the loop it plays. */
export class Geo {
  constructor({ uv = false, anim = false } = {}) {
    this.p = []; this.n = []; this.c = []; this.d = []; this.i = [];
    this.uv = uv ? [] : null;
    this.anim = anim ? { pivot: [], axis: [], loop: [] } : null;
    this.count = 0;
  }

  vert(p, n, c, data, uv, anim) {
    this.p.push(p[0], p[1], p[2]); this.n.push(n[0], n[1], n[2]);
    this.c.push(Math.round(c[0] * 255), Math.round(c[1] * 255), Math.round(c[2] * 255), 255);
    this.d.push(data[0] || 0, data[1] || 0, data[2] || 0, Math.round((data[3] || 0) * 255));
    if (this.uv) this.uv.push(uv ? uv[0] : 0.001, uv ? uv[1] : 0.001);
    if (this.anim) {
      const a = anim || { pivot: [0, 0, 0], axis: [1, 0, 0], loop: [0, 0, 1, 0] };
      this.anim.pivot.push(...a.pivot); this.anim.axis.push(...a.axis); this.anim.loop.push(...a.loop);
    }
    return this.count++;
  }

  /** A flat four-cornered face, corners in order round it; `out` is a point it faces away from. */
  face(a, b, c, d, colour, data, away) {
    const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [d[0] - a[0], d[1] - a[1], d[2] - a[2]];
    let n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    const len = Math.hypot(n[0], n[1], n[2]);
    if (len < 1e-9) return;
    n = [n[0] / len, n[1] / len, n[2] / len];
    let flip = false;
    if (away) flip = n[0] * (a[0] - away[0]) + n[1] * (a[1] - away[1]) + n[2] * (a[2] - away[2]) < 0;
    if (flip) n = [-n[0], -n[1], -n[2]];
    const k = [a, b, c, d].map((q) => this.vert(q, n, colour, data));
    if (flip) this.i.push(k[0], k[2], k[1], k[0], k[3], k[2]);
    else this.i.push(k[0], k[1], k[2], k[0], k[2], k[3]);
  }

  /** A six-faced solid from its four bottom corners (round in order) and four top corners above them.
   *  `colours`: one colour, or { all, top, bottom, sides: [four, one per bottom edge 01 12 23 30] }. */
  hexa(bottom, top, colours, data = [0, 0, 0, 0]) {
    const col = Array.isArray(colours) ? { all: colours } : colours;
    const mid = [0, 1, 2].map((k) => (bottom.reduce((s, q) => s + q[k], 0) + top.reduce((s, q) => s + q[k], 0)) / 8);
    this.face(top[0], top[1], top[2], top[3], col.top || col.all, data, mid);
    if (col.bottom !== null) this.face(bottom[0], bottom[1], bottom[2], bottom[3], col.bottom || col.all, data, mid);
    for (let e = 0; e < 4; e++) {
      const f = (e + 1) % 4;
      const colour = (col.sides && col.sides[e]) || col.all;
      if (colour === null) continue;
      this.face(bottom[e], bottom[f], top[f], top[e], colour, data, mid);
    }
  }

  /** A box. Sides in `colours.sides` are north, east, south, west. */
  box(x0, y0, z0, x1, y1, z1, colours, data) {
    this.hexa([[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]], [[x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]], colours, data);
  }

  triangles() { return this.i.length / 3; }

  arrays() {
    const out = {
      position: new Float32Array(this.p), normal: new Int8Array(this.n.map((v) => Math.round(v * 127))), color: new Uint8Array(this.c), data: new Uint8Array(this.d),
      index: this.count > 65535 ? new Uint32Array(this.i) : new Uint16Array(this.i),
    };
    if (this.uv) out.uv = new Float32Array(this.uv);
    if (this.anim) Object.assign(out, { pivot: new Float32Array(this.anim.pivot), axis: new Float32Array(this.anim.axis), loop: new Float32Array(this.anim.loop) });
    return out;
  }
}

// ---------- where things are ----------

export function roomBox(room) { return { x0: room.at[0], z0: room.at[1], x1: room.at[0] + room.w, z1: room.at[1] + room.d }; }

/** The ground's height at a place on the site (fixed steps). */
export function groundAt(level, x, y) {
  const t = level.landscape?.terrain;
  if (!t) return 0;
  const row = t.heights[Math.max(0, Math.min(t.heights.length - 1, Math.floor(y / t.cell)))];
  return (row[Math.max(0, Math.min(row.length - 1, Math.floor(x / t.cell)))] || 0) * t.step;
}

// What lies on what, from the snow up. Each layer has its own height, well apart, so no two are ever drawn in one place:
//   the snow; a path on it (PATH_UP, and each stretch of path a little over the last); a ground floor's boards
//   (FLOOR_UP, proud of the snow and of any path that runs up to the door); a rug or a mat on the boards (its own
//   thickness); the dark patch under a chair (SHADOW_UP over whatever it stands on).
export const FLOOR_UP = 0.05, PATH_UP = 0.012, PATH_STEP = 0.004, PATIO_UP = 0.12, SHADOW_UP = 0.04;   // the patch clears a rug (3 cm)

/** What is underfoot out of doors: a patio's boards where there are some, or the snow. */
export function outdoorsAt(level, x, z) {
  const patio = (level.landscape?.patios || []).find((p) => x >= p.x0 && x <= p.x1 && z >= p.y0 && z <= p.y1);
  return patio ? groundAt(level, patio.x0, patio.y0) + (patio.up ?? PATIO_UP) : groundAt(level, x, z);
}

/** The top of a floor's boards: where furniture stands and feet go. */
export function floorTop(level, index) {
  const floor = level.floors.find((f) => f.index === index) || level.floors[0];
  return floor.z + (floor.index === 0 ? FLOOR_UP : 0);
}

/** What someone at a place stands on: the boards indoors (a doorway counts), the snow out of doors. */
export function standAt(level, floor, x, z) {
  if (floor > 0) return floorTop(level, floor);
  const t = level.build?.wall?.thick || 0;
  const indoors = level.rooms.some((r) => r.floor === 0 && x >= r.at[0] - t && x <= r.at[0] + r.w + t && z >= r.at[1] - t && z <= r.at[1] + r.d + t);
  return indoors ? floorTop(level, 0) : outdoorsAt(level, x, z);
}

/** An item's place in the drawn world: where its middle stands, its turn about the upright, and its group. */
export function placeOf(level, item, kind, index) {
  const room = item.room ? level.rooms.find((r) => r.id === item.room) : null;
  const roomIndex = room ? level.rooms.indexOf(room) : -1;
  const floor = level.floors.find((f) => f.index === (item.floor ?? room?.floor ?? 0)) || level.floors[0];
  const x = (room ? room.at[0] : 0) + item.x, z = (room ? room.at[1] : 0) + item.y;
  const y = (room ? floorTop(level, floor.index) : outdoorsAt(level, x, z)) + (item.h ?? kind?.hang ?? 0);
  let group = floor.index > 0 ? GROUP.loft : GROUP.always;
  if (room && (kind?.mount === "wall" || kind?.mount === "window") && floor.index === 0) {
    // hung on a wall: it goes when that wall is cut away
    const gaps = { N: item.y, S: room.d - item.y, W: item.x, E: room.w - item.x };
    const side = SIDES.reduce((best, s) => (gaps[s] < gaps[best] ? s : best), "N");
    group = GROUP.upper(roomIndex, side);
  }
  // a piece standing on a wall shelf (`hangsOn`: that wall's side) goes when the wall is cut away, as the shelf does
  if (room && item.hangsOn && floor.index === 0) group = GROUP.upper(roomIndex, item.hangsOn);
  return { x, y, z, turn: -(item.rot || 0) * Math.PI / 180, scale: item.scale || 1, group, room, roomIndex, floor: floor.index, index };
}

/** A point of a piece, given in its own 0..1 box (u across, v back to front, h up), in the drawn world. */
export function pointOn(place, kind, u, v, h) {
  const lx = (u - 0.5) * kind.w * place.scale, lz = (v - 0.5) * kind.d * place.scale, c = Math.cos(place.turn), s = Math.sin(place.turn);
  return [place.x + lx * c + lz * s, place.y + h * (kind.h || 1) * place.scale, place.z - lx * s + lz * c];
}

// ---------- lights ----------

/** Every light in the level: the catalogue's lamps and fires where they stand, and the building's own fittings. */
export function lightsOf(level, kinds) {
  const lights = [];
  const boxOfRoom = (room) => {
    if (!room) return { box: [-1e4, -1e4, 1e4, 1e4], y: [-50, 100], indoor: 0 };
    const b = roomBox(room), f = level.floors.find((x) => x.index === room.floor);
    return { box: [b.x0 - 0.13, b.z0 - 0.13, b.x1 + 0.13, b.z1 + 0.13], y: [f.z - 0.2, f.z + 2.74 + (room.under ? 3 : room.ceiling > 2.7 ? 3 : 0)], indoor: 1 };
  };
  const add = (light) => { light.index = lights.length; lights.push(light); return light; };
  const everything = [...level.layout.items.map((it, n) => [it, n]), ...level.landscape.items.map((it, n) => [it, 1000 + n])];
  let lampNumber = 0;
  for (const [item, n] of everything) {
    const kind = kinds[item.kind];
    const source = kind?.fire || kind?.lamp;
    if (!source) continue;
    const place = placeOf(level, item, kind, n);
    add({ id: `${item.kind}-${n}`, item: n, kind: kind.fire ? "fire" : "lamp", pos: pointOn(place, kind, ...(source.at || [0.5, 0.5, 0.85])), colour: hex(source.colour || "#ffd08a"), range: source.range || 2,   // (the needs engine's lamps say how bright and how far, not where or what colour: its shade, warm)
      onAt: kind.fire ? -1 : 0.44 + 0.2 * rnd(++lampNumber * 3.7), floor: place.floor, room: place.room?.id || null, ...boxOfRoom(place.room) });
  }
  for (const [n, fit] of (level.lights?.fittings || []).entries()) {
    const room = fit.room ? level.rooms.find((r) => r.id === fit.room) : null;
    const floor = level.floors.find((f) => f.index === (fit.floor || 0));
    const x = (room ? room.at[0] : 0) + fit.x, z = (room ? room.at[1] : 0) + fit.y;
    add({ id: fit.id, kind: "lamp", fitting: fit.kind, pos: [x, (room ? floor.z : groundAt(level, x, z)) + fit.h, z], colour: hex(fit.colour), range: fit.range,
      onAt: 0.46 + 0.18 * rnd(n * 9.1 + 4), floor: floor.index, room: room?.id || null, ...boxOfRoom(room) });
  }
  // The windows of a room glow with that room's first light; everything far away shares one more slot.
  const roomLight = {};
  for (const room of level.rooms) {
    const mine = lights.filter((l) => l.room === room.id);
    roomLight[room.id] = (mine.find((l) => l.fitting === "pendant") || mine.find((l) => l.kind === "lamp") || mine[0])?.index ?? null;
  }
  return { lights, roomLight, farSlot: lights.length };
}

// ---------- the Build pieces and the landscape ----------

/** Everything authored from simple geometry, as one batch: ground, paths, fences, the far resort, floors,
 *  walls with their doors and windows, stairs, roofs. */
export function buildWorld(level, kinds, lighting) {
  const g = new Geo();
  Object.assign(PAINT, SEASONS[level.site?.season] || SEASONS.winter);
  const t = level.build.wall.thick, cut = level.build.wall.cut;
  const glowOf = (roomId) => (lighting.roomLight[roomId] ?? lighting.farSlot) + 1;
  const topFloor = (room) => !level.rooms.some((r) => r.floor > room.floor && r.at[0] === room.at[0] && r.at[1] === room.at[1]);
  const building = (room) => level.buildings.findIndex((b) => b.rooms.includes(room.id));

  ground(g, level);
  (level.landscape.paths || []).forEach((path, n) => pathStrip(g, level, path, n));
  for (const patio of level.landscape.patios || []) {
    const y = groundAt(level, patio.x0, patio.y0);
    const n = Math.round((patio.x1 - patio.x0) / 0.375);
    for (let k = 0; k < n; k++) {
      const x0 = patio.x0 + (k * (patio.x1 - patio.x0)) / n, x1 = patio.x0 + ((k + 1) * (patio.x1 - patio.x0)) / n;
      if (patio.surface === "pond" || patio.surface === "bed") { if (k === 0) gardenTile(g, level, patio); continue; }
      if (patio.surface === "none") continue;   // a level to stand on and nothing drawn: a boardwalk built of joinery stands over it
      const felt = PATIOS[patio.surface];
      if (felt && patio.surface !== "pale") {
        // a felt tile: the same strips, alternating like a mown lawn (or a sand pit, or flagstones), its top only a touch proud
        // (a mown lawn is the season's own ground in light and dark stripes: green in summer, gold in autumn, snow in winter)
        const strip = patio.surface === "mown" ? (k % 2 ? PAINT.snowShade : mix(PAINT.snow, [1, 1, 1], 0.12)) : hex(felt[k % felt.length]);
        g.box(x0, y, patio.y0, x1, y + (patio.up ?? PATIO_UP), patio.y1, { all: mul(strip, 0.86), top: mul(strip, 0.97 + 0.05 * rnd(k)), bottom: null });
        continue;
      }
      g.box(x0, y, patio.y0, x1 - 0.02, y + PATIO_UP, patio.y1, mul(patio.surface === "pale" ? hex("#e9e2d2") : PAINT.copper, 0.9 + 0.12 * rnd(k)));   // a deck, or a showroom's pale boards
    }
  }
  for (const fence of level.landscape.fences || []) fenceRun(g, level, fence);
  for (const far of level.landscape.backdrop?.resort || []) farBuilding(g, far, lighting.farSlot + 1);

  level.rooms.forEach((room, r) => {
    const b = roomBox(room), floor = level.floors.find((f) => f.index === room.floor), y0 = floor.z;
    const lift = room.floor === 0 ? FLOOR_UP : 0;   // a ground floor stands a little proud of the snow it is laid on
    const base = room.floor > 0 ? GROUP.loft : GROUP.always;
    const finish = room.finish || {};
    const inside = hex(WALLS[finish.wall] || "#f1e6c8"), outside = hex(WALLS[finish.outside] || "#9db58c");
    const top = topFloor(room);
    const roof = level.buildings[building(room)]?.roofs.find((rf) => b.x0 >= rf.over[0] - 0.01 && b.x1 <= rf.over[2] + 0.01 && b.z0 >= rf.over[1] - 0.01 && b.z1 <= rf.over[3] + 0.01);
    // how high a wall stands at a place: to the floor above, or up to the underside of the roof
    const wallTop = (x, z) => {
      if (!top) return level.floors.find((f) => f.index === room.floor + 1).z - y0 - 0.12;
      if (!roof) return room.ceiling;
      return roofHeight(roof, x, z) - y0 - 0.02;
    };

    // the floor: boards or tiles, laid in strips, with the stairwell left out
    const boards = (FLOORS[finish.floor] || FLOORS["boards-honey"]).map(hex);
    const voids = room.voids || [];
    const strips = Math.round(room.w / 0.375);
    for (let k = 0; k < strips; k++) {
      const x0 = b.x0 + (k * room.w) / strips, x1 = b.x0 + ((k + 1) * room.w) / strips;
      let spans = [[b.z0, b.z1]];
      for (const v of voids) {
        if (x0 + 0.01 >= room.at[0] + v.x1 || x1 - 0.01 <= room.at[0] + v.x0) continue;
        spans = spans.flatMap(([a, c]) => [[a, Math.min(c, room.at[1] + v.y0)], [Math.max(a, room.at[1] + v.y1), c]].filter(([p, q]) => q - p > 0.01));
      }
      for (const [z0, z1] of spans) {
        if (finish.floor?.startsWith("tile-")) {
          const rows = Math.round((z1 - z0) / 0.375);
          for (let j = 0; j < rows; j++) g.box(x0, y0 - 0.12, z0 + (j * (z1 - z0)) / rows, x1, y0 + lift, z0 + ((j + 1) * (z1 - z0)) / rows, { all: boards[(k + j) % 2], bottom: null }, [base]);
        } else g.box(x0, y0 - 0.12, z0, x1, y0 + lift, z1, { all: mul(boards[Math.floor(rnd(k * 3.3 + r) * boards.length)], 0.97 + 0.06 * rnd(k)), bottom: null }, [base]);
      }
    }
    // a stone footing round a ground-floor room
    if (room.floor === 0) g.box(b.x0 - t - 0.04, y0 - 0.12, b.z0 - t - 0.04, b.x1 + t + 0.04, y0 - 0.02, b.z1 + t + 0.04, { all: PAINT.stoneDark, top: null, bottom: null }, [base]);

    for (const side of SIDES) {
      if ((room.shared || []).includes(side)) continue;
      const along = side === "N" || side === "S";
      const len = along ? room.w : room.d;
      const upper = GROUP.upper(r, side);
      // a piece of this wall from a to b along it, y0..y1 (the top may slope), split where a cutaway cuts it
      const piece = (a, c, low, highA, highC, colours, flags = [0, 0], thick = [0, t]) => {
        const at = (s, off) => (side === "N" ? [b.x0 + s, b.z0 - off] : side === "S" ? [b.x0 + s, b.z1 + off] : side === "W" ? [b.x0 - off, b.z0 + s] : [b.x1 + off, b.z0 + s]);
        const solid = (lo, hiA, hiC, group) => {
          if (hiA - lo < 0.005 && hiC - lo < 0.005) return;
          const p = [at(a, thick[0]), at(c, thick[0]), at(c, thick[1]), at(a, thick[1])];
          g.hexa(p.map((q) => [q[0], y0 + lo, q[1]]), [[p[0][0], y0 + hiA, p[0][1]], [p[1][0], y0 + hiC, p[1][1]], [p[2][0], y0 + hiC, p[2][1]], [p[3][0], y0 + hiA, p[3][1]]],
            colours, [group, flags[0], flags[1], 0]);
        };
        if (low < cut) { solid(low, Math.min(cut, highA), Math.min(cut, highC), base); if (Math.max(highA, highC) > cut) solid(cut, highA, highC, upper); } else solid(low, highA, highC, upper);
      };
      const wallColours = { all: inside, top: PAINT.cut, sides: along ? [inside, outside, outside, outside] : [inside, PAINT.cut, outside, PAINT.cut] };   // inner face, an end, outer face, the other end
      const heightAt = (s) => { const q = side === "N" ? [b.x0 + s, b.z0] : side === "S" ? [b.x0 + s, b.z1] : side === "W" ? [b.x0, b.z0 + s] : [b.x1, b.z0 + s]; return wallTop(q[0], q[1]); };
      const openings = [...(room.door && room.door.wall === side ? [{ ...room.door, door: true }] : []), ...(room.doors || []).filter((d) => d.wall === side).map((d) => ({ ...d, door: true })),
        ...(room.windows || []).filter((w) => w.wall === side)].sort((p, q) => p.at - q.at);
      // the solid runs between openings, broken wherever the roof line turns (the ridge), with the corners filled
      // a corner belongs to one wall: the north or south one, unless that side is another room's to build
      const shared = room.shared || [];
      const ends = along ? [shared.includes("W") ? 0 : -t, shared.includes("E") ? len : len + t] : [shared.includes("N") ? -t : 0, shared.includes("S") ? len + t : len];   // (and stops short of a corner the room next door builds)
      const breaks = new Set(ends);
      if (top && roof) breaks.add(len / 2);
      for (const o of openings) { breaks.add(o.at); breaks.add(o.at + o.width); }
      const marks = [...breaks].sort((p, q) => p - q);
      for (let k = 0; k + 1 < marks.length; k++) {
        const a = marks[k], c = marks[k + 1], o = openings.find((x) => a >= x.at - 1e-6 && c <= x.at + x.width + 1e-6);
        const hA = heightAt(Math.max(0, Math.min(len, a))), hC = heightAt(Math.max(0, Math.min(len, c)));
        if (!o) { piece(a, c, 0, hA, hC, wallColours); continue; }
        if (o.door) {
          piece(a, c, o.height, hA, hC, wallColours);
          if (!o.open) {
            const paint = o.front ? PAINT.red : o.barn ? PAINT.copperDark : PAINT.copper;
            piece(a + 0.03, c - 0.03, 0, o.height, o.height, { all: paint, top: PAINT.cut }, [0, 0], [t * 0.3, t * 0.7]);
            piece(a + 0.2, c - 0.2, o.height * 0.55, o.height * 0.86, o.height * 0.86, mul(paint, 1.18), [0, 0], [t * 0.7, t * 0.78]);
          }
          piece(a - 0.06, a, 0, o.height + 0.06, o.height + 0.06, PAINT.trim, [0, 0], [t, t + 0.04]);
          piece(c, c + 0.06, 0, o.height + 0.06, o.height + 0.06, PAINT.trim, [0, 0], [t, t + 0.04]);
          piece(a, c, o.height, o.height + 0.06, o.height + 0.06, PAINT.trim, [0, 0], [t, t + 0.04]);
        } else {
          piece(a, c, 0, o.sill, o.sill, wallColours);
          piece(a, c, o.head, hA, hC, wallColours);
          piece(a, c, o.sill, o.head, o.head, PAINT.glass, [glowOf(room.id), 1], [t * 0.4, t * 0.6]);
          // a frame and one mullion each way, outside; a sill
          const fr = 0.07, out = [t, t + 0.04];
          piece(a - fr, a, o.sill - fr, o.head + fr, o.head + fr, PAINT.trim, [0, 0], out);
          piece(c, c + fr, o.sill - fr, o.head + fr, o.head + fr, PAINT.trim, [0, 0], out);
          piece(a, c, o.head, o.head + fr, o.head + fr, PAINT.trim, [0, 0], out);
          piece(a - fr, c + fr, o.sill - fr, o.sill, o.sill, PAINT.trim, [0, 0], [t, t + 0.09]);
          piece((a + c) / 2 - 0.025, (a + c) / 2 + 0.025, o.sill, o.head, o.head, PAINT.trim, [0, 0], [t * 0.35, t * 0.65]);
          piece(a, c, (o.sill + o.head) / 2 - 0.025, (o.sill + o.head) / 2 + 0.025, (o.sill + o.head) / 2 + 0.025, PAINT.trim, [0, 0], [t * 0.35, t * 0.65]);
          piece(a - fr, c + fr, o.sill - 0.05, o.sill, o.sill, PAINT.trim, [0, 0], [-0.08, 0]);
        }
      }
      // a skirting board along the inside, the one mark that says "a room"
      for (let k = 0; k + 1 < marks.length; k++) {
        const a = marks[k], c = marks[k + 1], o = openings.find((x) => a >= x.at - 1e-6 && c <= x.at + x.width + 1e-6);
        if (o?.door) continue;
        piece(Math.max(0, a), Math.min(len, c), 0, 0.12, 0.12, { all: PAINT.trim, bottom: null }, [0, 0], [-0.02, 0]);
      }
      // marks on the outside: a thin darker line every so often, the way weatherboard reads from far off
      const lineColour = mul(outside, 0.84);
      for (let h = 0.45; h < 6; h += 0.45) {
        for (let k = 0; k + 1 < marks.length; k++) {
          const a = marks[k], c = marks[k + 1], o = openings.find((x) => a >= x.at - 1e-6 && c <= x.at + x.width + 1e-6);
          if (o && ((o.door && h < o.height) || (!o.door && h > o.sill - 0.1 && h < o.head + 0.1))) continue;
          if (Math.min(heightAt(Math.max(0, Math.min(len, a))), heightAt(Math.max(0, Math.min(len, c)))) < h + 0.06) continue;
          piece(a, c, h, h + 0.05, h + 0.05, { all: lineColour, top: null, bottom: null }, [0, 0], [t, t + 0.012]);
        }
      }
    }

    // curtains: an item on a window (the needs engine's `mount: "window"`)
    for (const item of level.layout.items.filter((it) => it.room === room.id && kinds[it.kind]?.curtain && it.window != null)) {
      const w = room.windows[item.window], side = w.wall, upper = GROUP.upper(r, side);
      // blackout cloth is dark, or the house stripe's colour where the guest asked for the motif; a sheer is pale, and
      // hangs nearer the room than a blackout on the same window, so the two are never in one place
      const sheer = kinds[item.kind].curtain === "sheer", accent = item.paint?.sage || PAINT.sage;
      const cloth = sheer ? mix(PAINT.trim, accent, item.motif ? 0.45 : 0.12) : item.motif ? accent : hex("#5a5560");
      const [near, far] = sheer ? [0.1, 0.13] : [0.02, 0.08];
      const panel = (a, c) => {
        const q = (s, off) => (side === "N" ? [b.x0 + s, b.z0 + off] : side === "S" ? [b.x0 + s, b.z1 - off] : side === "W" ? [b.x0 + off, b.z0 + s] : [b.x1 - off, b.z0 + s]);
        const p = [q(a, near), q(c, near), q(c, far), q(a, far)];
        g.hexa(p.map((v) => [v[0], y0 + w.sill - 0.1, v[1]]), p.map((v) => [v[0], y0 + w.head + 0.1, v[1]]), { all: cloth, top: mul(cloth, 0.8) }, [upper, 0, 0, 0]);
      };
      if (item.drawn) panel(w.at - 0.1, w.at + w.width + 0.1);
      else if (sheer) { panel(w.at - 0.06, w.at + w.width * 0.3); panel(w.at + w.width * 0.7, w.at + w.width + 0.06); }   // drawn back, inside the blackout's
      else { panel(w.at - 0.18, w.at + 0.14); panel(w.at + w.width - 0.14, w.at + w.width + 0.18); }
    }

    for (const part of room.partitions || []) {
      g.box(b.x0 + part.x0, y0, b.z0 + part.y0, b.x0 + part.x1, y0 + part.h, b.z0 + part.y1, { all: PAINT.copper, top: PAINT.copperDark }, [base]);
    }
  });

  for (const stair of level.build.stairs || []) {
    const room = level.rooms.find((r) => r.id === stair.room), b = roomBox(room);
    const from = floorTop(level, stair.floors[0]), to = floorTop(level, stair.floors[1]);
    const rise = (to - from) / stair.steps, going = stair.run / stair.steps;
    const dir = { N: [0, -1], S: [0, 1], E: [1, 0], W: [-1, 0] }[stair.climbs];
    const cx = b.x0 + stair.x, cz = b.z0 + stair.y;
    for (let k = 0; k < stair.steps; k++) {
      const s0 = -stair.run / 2 + k * going, s1 = s0 + going;
      const xa = cx + dir[0] * s0 - Math.abs(dir[1]) * stair.w / 2, xb = cx + dir[0] * s1 + Math.abs(dir[1]) * stair.w / 2;
      const za = cz + dir[1] * s0 - Math.abs(dir[0]) * stair.w / 2, zb = cz + dir[1] * s1 + Math.abs(dir[0]) * stair.w / 2;
      const wood = hex(k % 2 ? "#b97f4a" : "#c58a52");
      g.box(Math.min(xa, xb), from, Math.min(za, zb), Math.max(xa, xb), from + (k + 1) * rise, Math.max(za, zb), { all: mul(wood, 0.82), top: wood, bottom: null }, [GROUP.always]);
    }
  }

  level.buildings.forEach((b, n) => {
    for (const roof of b.roofs || []) roofOver(g, roof, GROUP.roof(n), roof.paint ? roof.paint.map(hex) : null);
    for (const ch of b.chimneys || []) {
      g.box(ch.x - ch.w / 2, ch.from, ch.y - ch.d / 2, ch.x + ch.w / 2, ch.top, ch.y + ch.d / 2, PAINT.stone, [GROUP.roof(n)]);
      g.box(ch.x - ch.w / 2 - 0.05, ch.top, ch.y - ch.d / 2 - 0.05, ch.x + ch.w / 2 + 0.05, ch.top + 0.12, ch.y + ch.d / 2 + 0.05, PAINT.roofTop, [GROUP.roof(n)]);
    }
  });
  return g;
}

/** The height of a roof's underside over a place. */
export function roofHeight(roof, x, z) {
  const [x0, z0, x1, z1] = roof.over;
  if (roof.kind === "shed") {
    const k = roof.falls === "E" ? (x1 - x) / (x1 - x0) : roof.falls === "W" ? (x - x0) / (x1 - x0) : roof.falls === "S" ? (z1 - z) / (z1 - z0) : (z - z0) / (z1 - z0);
    return roof.eaves + roof.rise * Math.max(0, Math.min(1, k));
  }
  const k = roof.ridge === "EW" ? 1 - Math.abs(z - (z0 + z1) / 2) / ((z1 - z0) / 2) : 1 - Math.abs(x - (x0 + x1) / 2) / ((x1 - x0) / 2);
  return roof.eaves + roof.rise * Math.max(0, Math.min(1, k));
}

function roofOver(g, roof, group, paint = null) {
  const [x0, z0, x1, z1] = roof.over, o = roof.overhang, th = roof.thick ?? 0.16;
  const data = [group, 0, 0, 0];
  // what it is covered with: the season's (shingles, or snow), or its own ([top, edge], a tent's canvas)
  const [top, shade] = paint || [PAINT.roofTop, PAINT.roofShade];
  const colours = { all: paint ? mul(shade, 0.9) : PAINT.copperDark, top, sides: [shade, shade, shade, shade] };
  // one sloping slab from a low edge to a high edge, both given as two points
  const slab = (lowA, lowB, highB, highA) => {
    const bottom = [lowA, lowB, highB, highA];
    g.hexa(bottom, bottom.map((p) => [p[0], p[1] + th, p[2]]), colours, data);
  };
  if (roof.kind === "shed") {
    const slope = roof.rise / (x1 - x0);
    if (roof.falls === "E") slab([x1 + o, roof.eaves - o * slope, z0 - o], [x1 + o, roof.eaves - o * slope, z1 + o], [x0, roof.eaves + roof.rise, z1 + o], [x0, roof.eaves + roof.rise, z0 - o]);
    else slab([x0 - o, roof.eaves - o * slope, z1 + o], [x0 - o, roof.eaves - o * slope, z0 - o], [x1, roof.eaves + roof.rise, z0 - o], [x1, roof.eaves + roof.rise, z1 + o]);
    return;
  }
  if (roof.ridge === "EW") {
    const zm = (z0 + z1) / 2, slope = roof.rise / ((z1 - z0) / 2), ridge = roof.eaves + roof.rise, low = roof.eaves - o * slope;
    slab([x1 + o, low, z1 + o], [x0 - o, low, z1 + o], [x0 - o, ridge, zm], [x1 + o, ridge, zm]);
    slab([x0 - o, low, z0 - o], [x1 + o, low, z0 - o], [x1 + o, ridge, zm], [x0 - o, ridge, zm]);
    g.box(x0 - o, ridge + th - 0.04, zm - 0.14, x1 + o, ridge + th + 0.06, zm + 0.14, { all: top, bottom: null }, data);
  } else {
    const xm = (x0 + x1) / 2, slope = roof.rise / ((x1 - x0) / 2), ridge = roof.eaves + roof.rise, low = roof.eaves - o * slope;
    slab([x1 + o, low, z0 - o], [x1 + o, low, z1 + o], [xm, ridge, z1 + o], [xm, ridge, z0 - o]);
    slab([x0 - o, low, z1 + o], [x0 - o, low, z0 - o], [xm, ridge, z0 - o], [xm, ridge, z1 + o]);
    g.box(xm - 0.14, ridge + th - 0.04, z0 - o, xm + 0.14, ridge + th + 0.06, z1 + o, { all: top, bottom: null }, data);
  }
}

function ground(g, level) {
  const t = level.landscape.terrain, rows = t.heights.length, cols = t.heights[0].length;
  const at = (r, c) => (r < 0 || c < 0 || r >= rows || c >= cols ? null : t.heights[r][c] * t.step);
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const h = at(r, c), x0 = c * t.cell, z0 = r * t.cell, x1 = x0 + t.cell, z1 = z0 + t.cell;
      const snow = mix(PAINT.snow, PAINT.snowShade, 0.25 * rnd(r * 17 + c * 5.3));
      g.face([x0, h, z0], [x0, h, z1], [x1, h, z1], [x1, h, z0], snow, [0, 0, 0, 0], [x0, h - 1, z0]);
      // risers: where the neighbour is lower, a short bank of deeper snow
      for (const [dr, dc, a, b] of [[0, 1, [x1, z0], [x1, z1]], [0, -1, [x0, z1], [x0, z0]], [1, 0, [x1, z1], [x0, z1]], [-1, 0, [x0, z0], [x1, z0]]]) {
        const other = at(r + dr, c + dc) ?? -0.5;
        if (other < h) g.face([a[0], h, a[1]], [b[0], h, b[1]], [b[0], other, b[1]], [a[0], other, a[1]], PAINT.snowDeep, [0, 0, 0, 0], [(x0 + x1) / 2, h, (z0 + z1) / 2]);
      }
    }
  }
  // the country beyond: more snow, going off into the haze
  const w = level.site.w, d = level.site.d, far = 26, y = -0.5;
  const ring = [[[0, 0], [w, 0], [w + far, -far], [-far, -far]], [[w, 0], [w, d], [w + far, d + far], [w + far, -far]], [[w, d], [0, d], [-far, d + far], [w + far, d + far]], [[0, d], [0, 0], [-far, -far], [-far, d + far]]];
  for (const q of ring) {
    const base = g.count, snow = PAINT.snowShade;
    q.forEach((p, k) => g.vert([p[0], y, p[1]], [0, 1, 0], snow, [0, 0, 0, k < 2 ? 0.1 : 1]));
    g.i.push(base, base + 1, base + 2, base, base + 2, base + 3);
  }
}

/** A pond (a rim of rounded stones round still water, lily pads) or a planted bed (dark soil, low mounds of leaf,
 *  flowers when the season has them), laid on the ground like a patio tile. */
function gardenTile(g, level, patio) {
  const y = groundAt(level, patio.x0, patio.y0), { x0, y0: z0, x1, y1: z1 } = patio;
  if (patio.surface === "pond") {
    const rim = 0.3, water = hex(level.site?.season === "winter" ? "#d8e6f0" : "#79aec4");   // frozen white-blue in winter
    g.box(x0 + rim, y, z0 + rim, x1 - rim, y + 0.03, z1 - rim, { all: mul(water, 0.85), top: water, bottom: null });
    // the rim: stones of a few sizes and greys, end to end round the edge
    const edge = [[x0, z0, x1, z0 + rim], [x0, z1 - rim, x1, z1], [x0, z0 + rim, x0 + rim, z1 - rim], [x1 - rim, z0 + rim, x1, z1 - rim]];
    edge.forEach(([a0, b0, a1, b1], e) => {
      const along = a1 - a0 > b1 - b0, len = along ? a1 - a0 : b1 - b0, n = Math.max(1, Math.round(len / 0.45));
      for (let k = 0; k < n; k++) {
        const t0 = (k * len) / n + 0.02, t1 = ((k + 1) * len) / n - 0.02, hi = 0.1 + 0.06 * rnd(k * 3.1 + e);
        const c = mul(PAINT.stone, 0.86 + 0.2 * rnd(k * 1.7 + e * 5));
        if (along) g.box(a0 + t0, y, b0 + 0.02, a0 + t1, y + hi, b1 - 0.02, { all: mul(c, 0.85), top: c, bottom: null });
        else g.box(a0 + 0.02, y, b0 + t0, a1 - 0.02, y + hi, b0 + t1, { all: mul(c, 0.85), top: c, bottom: null });
      }
    });
    if (level.site?.season !== "winter") for (let k = 0; k < 3; k++) {   // lily pads
      const cx = x0 + rim + 0.3 + rnd(k * 9.3) * Math.max(0.1, x1 - x0 - 2 * rim - 0.6), cz = z0 + rim + 0.3 + rnd(k * 4.1 + 2) * Math.max(0.1, z1 - z0 - 2 * rim - 0.6);
      g.box(cx - 0.16, y + 0.03, cz - 0.16, cx + 0.16, y + 0.05, cz + 0.16, { all: mul(PAINT.leaf, 0.8), top: PAINT.leaf, bottom: null });
    }
    return;
  }
  const soil = hex("#7a5a3c");
  g.box(x0, y, z0, x1, y + 0.06, z1, { all: mul(soil, 0.8), top: soil, bottom: null });
  const step = 0.375, flowers = [hex("#f2a7c3"), hex("#f6d65a"), hex("#fbf6ee"), hex("#c98ad6")];
  for (let x = x0 + step / 2; x < x1 - 0.1; x += step) {
    for (let z = z0 + step / 2; z < z1 - 0.1; z += step) {
      const r = rnd(x * 7.7 + z * 3.3), hi = 0.12 + 0.12 * r, half = 0.13 + 0.04 * r;
      g.box(x - half, y + 0.06, z - half, x + half, y + 0.06 + hi, z + half, { all: mul(PAINT.leaf, 0.82), top: mul(PAINT.leaf, 1.05), bottom: null });
      if (PAINT.bloom && r > 0.35) {
        const f = flowers[Math.floor(rnd(x * 1.3 + z * 9.1) * flowers.length)];
        g.box(x - 0.06, y + 0.06 + hi, z - 0.06, x + 0.06, y + 0.12 + hi, z + 0.06, { all: mul(f, 0.88), top: f, bottom: null });
      }
    }
  }
}

function pathStrip(g, level, path, n = 0) {
  // each stretch of a path, and each corner patch, on a layer of its own: where two cross, one is plainly on top
  const layer = (k) => PATH_UP + PATH_STEP * ((n % 3) * 3 + k);
  const half = path.width / 2;
  if (path.surface === "stepping") { steppingStones(g, level, path, layer(0)); return; }
  // what it is laid with: the slab length and the colours it takes turns with
  const LAID = { gravel: [0.5, ["#cbbf9f", "#c2b593", "#d4c9ab"]], brick: [0.25, ["#b5604a", "#a85642", "#bf6c52"]], flag: [0.6, ["#b9b2a6", "#aaa398", "#c6bfb2"]] };
  const [slab, colours] = LAID[path.surface] || [0.75, null];
  const stone = PAINT.stone;
  for (let k = 0; k + 1 < path.pts.length; k++) {
    const a = path.pts[k], b = path.pts[k + 1], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const dir = [(b[0] - a[0]) / len, (b[1] - a[1]) / len], side = [-dir[1] * half, dir[0] * half];
    const slabs = Math.max(1, Math.round(len / slab));
    for (let s = 0; s < slabs; s++) {
      const p = [a[0] + dir[0] * (len * s) / slabs, a[1] + dir[1] * (len * s) / slabs], q = [a[0] + dir[0] * (len * (s + 1)) / slabs, a[1] + dir[1] * (len * (s + 1)) / slabs];
      const y = groundAt(level, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2) + layer(k % 2);
      const colour = colours ? mul(hex(colours[(s + k) % colours.length]), 0.95 + 0.08 * rnd(k * 7 + s * 1.3)) : mul(stone, 0.9 + 0.14 * rnd(k * 7 + s * 1.3));
      g.face([p[0] + side[0], y, p[1] + side[1]], [p[0] - side[0], y, p[1] - side[1]], [q[0] - side[0], y, q[1] - side[1]], [q[0] + side[0], y, q[1] + side[1]], colour, [0, 0, 0, 0], [p[0], y - 1, p[1]]);
    }
    const y = groundAt(level, b[0], b[1]) + layer(2);
    g.face([b[0] - half, y, b[1] - half], [b[0] - half, y, b[1] + half], [b[0] + half, y, b[1] + half], [b[0] + half, y, b[1] - half], mul(stone, 0.97), [0, 0, 0, 0], [b[0], y - 1, b[1]]);
  }
}

/** Stepping stones: round flat stones along the path's line, a stride apart, the grass between them. */
function steppingStones(g, level, path, up) {
  const r = Math.min(0.32, path.width / 2);
  let carry = 0.4, n = 0;
  for (let k = 0; k + 1 < path.pts.length; k++) {
    const a = path.pts[k], b = path.pts[k + 1], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    for (let d = carry; d <= len; d += 0.75, n++) {
      const x = a[0] + ((b[0] - a[0]) * d) / len, z = a[1] + ((b[1] - a[1]) * d) / len, y = groundAt(level, x, z), top = y + up + 0.03;
      const c = mul(PAINT.stone, 0.9 + 0.16 * rnd(n * 3.7)), rr = r * (0.85 + 0.2 * rnd(n * 1.9));
      const ring = Array.from({ length: 8 }, (_, i) => [x + rr * Math.cos((i + 0.5) * Math.PI / 4), z + rr * Math.sin((i + 0.5) * Math.PI / 4)]);
      const middle = g.vert([x, top, z], [0, 1, 0], c, [0, 0, 0, 0]);
      const rim = ring.map((q) => g.vert([q[0], top, q[1]], [0, 1, 0], c, [0, 0, 0, 0]));
      for (let i = 0; i < 8; i++) g.i.push(middle, rim[(i + 1) % 8], rim[i]);
      for (let i = 0; i < 8; i++) { const p = ring[i], q = ring[(i + 1) % 8]; g.face([p[0], top, p[1]], [q[0], top, q[1]], [q[0], y, q[1]], [p[0], y, p[1]], mul(c, 0.8), [0, 0, 0, 0], [x, top, z]); }
      carry = 0;
    }
    carry = Math.max(0, carry - len);
  }
}

/** A run of the Landscape kit's edges, by its kind: a rail fence (the first), a white picket fence, a dry-stone wall,
 *  or a clipped hedge. Each tiles: it is drawn post to post along the line, so a corner is two runs meeting. */
function fenceRun(g, level, fence) {
  if (fence.kind === "picket" || fence.kind === "stone-wall" || fence.kind === "hedge") { edgeRun(g, level, fence); return; }
  const wood = PAINT.copper;
  for (let k = 0; k + 1 < fence.pts.length; k++) {
    const a = fence.pts[k], b = fence.pts[k + 1], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const dir = [(b[0] - a[0]) / len, (b[1] - a[1]) / len];
    const gates = (fence.gates || []).filter((x) => x.segment === k);
    const posts = Math.max(1, Math.round(len / 1.5));
    for (let s = 0; s <= posts; s++) {
      const d = (len * s) / posts, x = a[0] + dir[0] * d, z = a[1] + dir[1] * d, y = groundAt(level, x, z);
      g.box(x - 0.07, y, z - 0.07, x + 0.07, y + fence.h, z + 0.07, { all: wood, top: PAINT.roofTop, bottom: null });
      if (s === posts) continue;
      const d1 = (len * (s + 1)) / posts;
      if (gates.some((gate) => d < gate.at + gate.width && d1 > gate.at)) continue;
      const x1 = a[0] + dir[0] * d1, z1 = a[1] + dir[1] * d1;
      for (const h of [0.45, 0.82]) {
        const w = 0.035;
        g.box(Math.min(x, x1) - (dir[0] ? 0 : w), y + h, Math.min(z, z1) - (dir[1] ? 0 : w), Math.max(x, x1) + (dir[0] ? 0 : w), y + h + 0.09, Math.max(z, z1) + (dir[1] ? 0 : w), { all: mul(wood, 0.92), top: PAINT.snow, bottom: null });
      }
    }
  }
}

function edgeRun(g, level, fence) {
  const white = hex("#f4efe2"), wood = PAINT.copper;
  for (let k = 0; k + 1 < fence.pts.length; k++) {
    const a = fence.pts[k], b = fence.pts[k + 1], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const dir = [(b[0] - a[0]) / len, (b[1] - a[1]) / len], side = [-dir[1], dir[0]];
    const gates = (fence.gates || []).filter((x) => x.segment === k);
    const at = (d, off = 0) => [a[0] + dir[0] * d + side[0] * off, a[1] + dir[1] * d + side[1] * off];
    // a block along the run from d0 to d1, `thick` across, y0..y1: four corners turned with the run
    const block = (d0, d1, thick, y0, y1, colours) => {
      const p = [at(d0, -thick / 2), at(d1, -thick / 2), at(d1, thick / 2), at(d0, thick / 2)];
      g.hexa(p.map((q) => [q[0], y0, q[1]]), p.map((q) => [q[0], y1, q[1]]), colours);
    };
    const open = (d0, d1) => gates.some((gate) => d0 < gate.at + gate.width && d1 > gate.at);
    const y = groundAt(level, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2), h = fence.h;
    if (fence.kind === "picket") {
      for (const d of [0, len]) block(d - 0.06, d + 0.06, 0.12, y, y + h + 0.08, { all: white, top: mul(white, 1.04), bottom: null });   // corner posts
      for (const gate of gates) for (const d of [gate.at, gate.at + gate.width]) block(d - 0.07, d + 0.07, 0.14, y, y + h + 0.14, { all: white, bottom: null });
      for (let d = 0.12; d < len - 0.1; d += 0.2) {
        if (open(d - 0.05, d + 0.05)) continue;
        block(d - 0.045, d + 0.045, 0.04, y, y + h - 0.06 * ((Math.round(d / 0.2) % 2)), { all: mul(white, 0.96), top: white, bottom: null });
      }
      for (const hh of [0.25, h - 0.25]) {   // the two rails behind the pickets, broken at a gate
        // (set behind the pickets, not through them, so no face of one lies in a face of the other)
        const rail = (d0, d1) => { if (d1 - d0 < 0.05) return; const p = [at(d0, 0.03), at(d1, 0.03), at(d1, 0.07), at(d0, 0.07)]; g.hexa(p.map((q) => [q[0], y + hh, q[1]]), p.map((q) => [q[0], y + hh + 0.07, q[1]]), mul(white, 0.9)); };
        let d0 = 0;
        for (const gate of [...gates].sort((p, q) => p.at - q.at)) { rail(d0, gate.at); d0 = gate.at + gate.width; }
        rail(d0, len);
      }
      continue;
    }
    if (fence.kind === "stone-wall") {
      const thick = 0.45, course = 0.22;
      for (let row = 0; row * course < h - 0.05; row++) {
        let d = row % 2 ? -0.2 : 0;
        for (let s = 0; d < len; s++) {
          const piece = 0.35 + 0.3 * rnd(row * 13.1 + s * 3.7 + k);
          const d0 = Math.max(0, d), d1 = Math.min(len, d + piece);
          if (d1 - d0 > 0.04 && !open(d0, d1)) {
            const c = mul(PAINT.stone, 0.82 + 0.24 * rnd(row * 5.3 + s * 1.1 + k * 2));
            block(d0 + 0.015, d1 - 0.015, thick - 0.03 * rnd(s + row), y + row * course, y + Math.min(h, (row + 1) * course) - 0.01, { all: mul(c, 0.88), top: c, bottom: null });
          }
          d += piece;
        }
      }
      let d0 = 0;   // the cope: one flat run of stones along the top
      for (const gate of [...gates].sort((p, q) => p.at - q.at).concat([{ at: len, width: 0 }])) {
        if (gate.at - d0 > 0.05) block(d0, gate.at, thick + 0.06, y + h - 0.01, y + h + 0.08, { all: mul(PAINT.stoneDark, 1.05), top: PAINT.stone, bottom: null });
        d0 = gate.at + gate.width;
      }
      continue;
    }
    // a hedge: a clipped block of leaf, its top a little uneven, the season's colour
    const thick = fence.thick || 0.7;
    for (let d = 0, s = 0; d < len - 0.01; d += 0.5, s++) {
      const d1 = Math.min(len, d + 0.5);
      if (open(d, d1)) continue;
      const hi = h - 0.06 * rnd(s * 2.3 + k * 7), c = mul(PAINT.leaf, 0.92 + 0.12 * rnd(s * 4.1 + k));
      block(d, d1, thick, y, y + hi, { all: mul(c, 0.8), top: mul(c, 1.08), bottom: null });
    }
  }
}

function farBuilding(g, far, glow) {
  const haze = 0.5, x0 = far.x, z0 = far.y, x1 = far.x + far.w, z1 = far.y + far.d, y0 = far.z - 0.5, y1 = far.z + far.h;
  g.box(x0, y0, z0, x1, y1, z1, PAINT.far, [0, 0, 0, haze]);
  const along = far.w >= far.d;
  const roof = { kind: "gable", ridge: along ? "EW" : "NS", over: [x0, z0, x1, z1], eaves: y1, rise: Math.min(far.w, far.d) * 0.35, overhang: 0.25 };
  const before = g.count;
  roofOver(g, roof, 0);
  for (let k = before; k < g.count; k++) g.d[k * 4 + 3] = Math.round(haze * 255);
  // lit windows on every side: the signature of the place, seen from far off
  const rows = far.h > 4 ? 2 : 1;
  for (const [ax, len, fixed, sign] of [["x", far.w, z1, 1], ["x", far.w, z0, -1], ["z", far.d, x1, 1], ["z", far.d, x0, -1]]) {
    const n = Math.max(1, Math.floor(len / 1.4));
    for (let k = 0; k < n; k++) {
      for (let row = 0; row < rows; row++) {
        if (rnd(k * 3.1 + row * 7.7 + fixed) < 0.22) continue;
        const s = ((k + 0.5) * len) / n, h0 = far.z + 0.9 + row * 2.4, off = fixed + sign * 0.03;
        const a = ax === "x" ? [x0 + s - 0.3, off] : [off, z0 + s - 0.3], b = ax === "x" ? [x0 + s + 0.3, off] : [off, z0 + s + 0.3];
        g.face([a[0], h0, a[1]], [b[0], h0, b[1]], [b[0], h0 + 0.8, b[1]], [a[0], h0 + 0.8, a[1]], PAINT.glass, [0, glow, 1, 0.15], [(x0 + x1) / 2, h0, (z0 + z1) / 2]);
      }
    }
  }
}

// ---------- pieces drawn from simple geometry instead of a mesh ----------

/** A catalogue kind with no mesh yet (a greybox), or one that never has one (a rug, a doormat, straw, a stand).
 *  Written into `g` in the piece's own space: x across, y up, z towards its front, middle on the floor. */
export function authoredPiece(g, kind, id, item, data, to) {
  const w = kind.w, d = kind.d, h = kind.h || 0.5;
  const box = (x0, y0, z0, x1, y1, z1, colours) => g.hexa(
    [[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]].map(to), [[x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]].map(to), colours, data);
  if (kind.authored === "rug") {
    const n = 8;
    const stripe = item.paint?.sage || PAINT.sage, edge = item.paint?.copper || PAINT.copper;   // (a colourway's own, where the item has one)
    box(-w / 2, 0, -d / 2, w / 2, 0.02, d / 2, { all: edge, bottom: null });
    for (let k = 0; k < n; k++) box(-w / 2 + 0.1 + (k * (w - 0.2)) / n, 0.02, -d / 2 + 0.1, -w / 2 + 0.1 + ((k + 1) * (w - 0.2)) / n, 0.03, d / 2 - 0.1, { all: k % 2 ? PAINT.cream : stripe, bottom: null });
    return;
  }
  if (kind.authored === "screen") {
    // a folding screen: three framed panels, each set a little before or behind the last, striped in the colourway
    const stripe = item.paint?.sage || PAINT.sage, wood = item.paint?.copper || PAINT.copper, each = w / 3, thick = Math.min(0.07, d / 3);
    for (let k = 0; k < 3; k++) {
      const x0 = -w / 2 + k * each, x1 = x0 + each, z = (k % 2 ? 1 : -1) * (d / 2 - thick) * 0.7, top = h - (k === 1 ? 0 : 0.04);
      box(x0, 0, z - thick, x0 + 0.05, top, z + thick, wood); box(x1 - 0.05, 0, z - thick, x1, top, z + thick, wood);
      box(x0 + 0.05, top - 0.07, z - thick, x1 - 0.05, top, z + thick, wood); box(x0 + 0.05, 0.08, z - thick, x1 - 0.05, 0.16, z + thick, wood);
      const bands = 5, low = 0.16, high = top - 0.07;
      for (let b = 0; b < bands; b++) box(x0 + 0.05, low + (b * (high - low)) / bands, z - thick * 0.6, x1 - 0.05, low + ((b + 1) * (high - low)) / bands, z + thick * 0.6, b % 2 ? stripe : PAINT.cream);
    }
    return;
  }
  if (kind.authored === "mat") { box(-w / 2, 0, -d / 2, w / 2, 0.03, d / 2, { all: hex("#8a6a48"), top: hex("#a27c55"), bottom: null }); return; }
  if (kind.authored === "straw") {
    box(-w / 2, 0, -d / 2, w / 2, 0.05, d / 2, { all: mul(PAINT.straw, 0.9), top: PAINT.straw, bottom: null });
    box(-w / 2 + 0.2, 0.05, -d / 2 + 0.3, w / 2 - 0.25, 0.09, d / 2 - 0.2, { all: mul(PAINT.straw, 1.08), bottom: null });
    return;
  }
  if (kind.authored === "board") {   // a backboard against the wall and a plank along its foot
    box(-w / 2, 0, -d / 2, w / 2, h, -d / 2 + 0.05, { all: PAINT.copper, top: PAINT.copperDark });
    box(-w / 2, 0.06, -d / 2 + 0.05, w / 2, 0.12, d / 2, { all: PAINT.copperDark, top: PAINT.copper });
    return;
  }
  if (kind.authored === "trestle") {
    box(-w / 2, h - 0.1, -0.07, w / 2, h, 0.07, PAINT.copper);
    for (const s of [-1, 1]) box(s * (w / 2 - 0.2) - 0.06, 0, -d / 2, s * (w / 2 - 0.2) + 0.06, h - 0.1, d / 2, PAINT.copperDark);
    return;
  }
  if (kind.authored === "plinth") {   // a gallery plinth: a pale block on a darker foot, with a lighter top for a piece to stand on
    const stone = hex(kind.proxy || "#efe9dd");
    box(-w / 2, 0, -d / 2, w / 2, 0.06, d / 2, { all: mul(stone, 0.72), bottom: null });
    box(-w / 2 + 0.02, 0.06, -d / 2 + 0.02, w / 2 - 0.02, h, d / 2 - 0.02, { all: stone, top: mul(stone, 1.06), bottom: null });
    return;
  }
  const paint = hex(kind.proxy || "#b9b2a6");
  if (kind.figure) { figure(box, id.includes("dozing"), paint); return; }
  if (kind.vessel) {
    // a pot or a figurine until its mesh exists: its profile as tapered tiers (each point a half-width as a share of
    // the footprint and a height as a share of the whole), so a vase reads as a vase and a jug as a jug
    let [r0, y0] = [kind.vessel[0][0], 0];
    kind.vessel.forEach(([r, top], k) => {
      const y1 = top * h, a = k === 0 ? r : r0, ring = (q, y) => [[-q * w / 2, y, -q * d / 2], [q * w / 2, y, -q * d / 2], [q * w / 2, y, q * d / 2], [-q * w / 2, y, q * d / 2]].map(to);
      g.hexa(ring(a, y0), ring(r, y1), { all: mul(paint, 0.9 + 0.1 * top), top: mul(paint, 1.15), bottom: k === 0 ? null : mul(paint, 0.8) }, data);
      [r0, y0] = [r, y1];
    });
    return;
  }
  if (kind.crown) {
    // a kit tree or shrub until its mesh exists: a trunk and a crown of the right shape, in the season's leaf (or the
    // colourway's, where the item carries one)
    const leaf = item.paint?.leaf || PAINT.leaf, top = mul(leaf, 1.12), side = mul(leaf, 0.85), bark = kind.bark ? hex(kind.bark) : PAINT.copperDark;
    const crown = (x, y0, y1) => box(-x, y0, -x, x, y1, x, { all: side, top });
    const r = Math.min(w, d) / 2;
    if (kind.crown === "round") { box(-0.12 * r, 0, -0.12 * r, 0.12 * r, h * 0.45, 0.12 * r, bark); crown(r * 0.95, h * 0.35, h * 0.8); crown(r * 0.65, h * 0.8, h); return; }
    if (kind.crown === "column") { box(-0.1 * r, 0, -0.1 * r, 0.1 * r, h * 0.5, 0.1 * r, bark); crown(r * 0.7, h * 0.4, h * 0.85); crown(r * 0.45, h * 0.85, h); return; }
    if (kind.crown === "palm") { box(-0.09 * r, 0, -0.09 * r, 0.09 * r, h * 0.85, 0.09 * r, bark); crown(r, h * 0.8, h * 0.88); crown(r * 0.4, h * 0.88, h); return; }
    if (kind.crown === "cone") {
      box(-0.1 * r, 0, -0.1 * r, 0.1 * r, h * 0.2, 0.1 * r, bark);
      for (let t = 0; t < 3; t++) { const rr = r * (1 - t * 0.27), y = h * (0.16 + t * 0.27); g.hexa([[-rr, y, -rr], [rr, y, -rr], [rr, y, rr], [-rr, y, rr]].map(to), [[-rr * 0.35, y + h * 0.3, -rr * 0.35], [rr * 0.35, y + h * 0.3, -rr * 0.35], [rr * 0.35, y + h * 0.3, rr * 0.35], [-rr * 0.35, y + h * 0.3, rr * 0.35]].map(to), { all: side, top }, data); }
      return;
    }
    if (kind.crown === "arch") {   // a garden arch: two posts and the covered top
      box(-w / 2, 0, -d / 2, -w / 2 + 0.18, h * 0.8, d / 2, hex("#f1e6c8")); box(w / 2 - 0.18, 0, -d / 2, w / 2, h * 0.8, d / 2, hex("#f1e6c8"));
      box(-w / 2 - 0.05, h * 0.72, -d / 2 - 0.05, w / 2 + 0.05, h, d / 2 + 0.05, { all: side, top }); return;
    }
    crown(r * 0.95, 0, h * 0.75); crown(r * 0.7, h * 0.75, h);   // a mound: a shrub, a tuft of grass, a fern
    return;
  }
  if (kind.planting) {
    // a tree until its mesh exists: three tiers, each with snow on it
    box(-0.12, 0, -0.12, 0.12, h * 0.2, 0.12, PAINT.copperDark);
    for (let k = 0; k < 3; k++) {
      const r = (w / 2) * (1 - k * 0.27), y = h * (0.16 + k * 0.27);
      g.hexa([[-r, y, -r], [r, y, -r], [r, y, r], [-r, y, r]].map(to), [[-r * 0.35, y + h * 0.3, -r * 0.35], [r * 0.35, y + h * 0.3, -r * 0.35], [r * 0.35, y + h * 0.3, r * 0.35], [-r * 0.35, y + h * 0.3, r * 0.35]].map(to), { all: PAINT.pine, top: PAINT.snow }, data);
      box(-r * 0.36, y + h * 0.3, -r * 0.36, r * 0.36, y + h * 0.33, r * 0.36, PAINT.snow);
    }
    return;
  }
  // a greybox: the piece's footprint and height, with a lighter top and a darker foot
  box(-w / 2, 0, -d / 2, w / 2, h * 0.12, d / 2, { all: mul(paint, 0.7), bottom: null });
  box(-w / 2 + 0.02, h * 0.12, -d / 2 + 0.02, w / 2 - 0.02, h, d / 2 - 0.02, { all: paint, top: mul(paint, 1.15) });
}

function figure(box, seated, coat) {
  const skin = hex("#f0c9a8"), beard = hex("#f6f2ea"), trousers = hex("#9a9186"), dark = hex("#4a4038");
  if (seated) {
    box(-0.27, 0.0, -0.62, 0.27, 0.56, -0.24, coat);                       // trunk, leaning back
    box(-0.25, 0.0, -0.3, 0.25, 0.2, 0.3, trousers);                        // thighs
    box(-0.2, 0.02, 0.3, 0.2, 0.17, 0.58, trousers);                        // shins, stretched out
    box(-0.2, 0.0, 0.58, 0.2, 0.2, 0.7, dark);                              // slippers
    box(-0.15, 0.56, -0.58, 0.15, 0.8, -0.3, skin);                         // head
    box(-0.16, 0.48, -0.36, 0.16, 0.66, -0.24, beard);                      // beard
    box(-0.16, 0.76, -0.6, 0.16, 0.9, -0.3, coat);                          // cap
    box(-0.05, 0.9, -0.5, 0.05, 0.98, -0.4, beard);                         // bobble
    box(-0.2, 0.22, -0.26, 0.2, 0.34, -0.12, beard);                        // mittens, folded
    return;
  }
  box(-0.17, 0, -0.1, -0.03, 0.75, 0.1, hex("#7a5a40")); box(0.03, 0, -0.1, 0.17, 0.75, 0.1, hex("#7a5a40"));
  box(-0.24, 0.72, -0.15, 0.24, 1.32, 0.15, coat);
  box(-0.14, 1.32, -0.13, 0.14, 1.6, 0.13, skin);
  box(-0.16, 1.5, -0.16, 0.16, 1.68, 0.12, hex("#dcdde2"));
  box(-0.12, 1.0, 0.15, 0.12, 1.14, 0.25, hex("#d9a441"));
}

/** The loop a point of a piece plays, if it is inside one of the kind's loop boxes: [kind, size, period, phase]. */
export function loopAt(kind, u, v, h, phase) {
  for (const loop of kind.loops || []) {
    const [u0, v0, h0, u1, v1, h1] = loop.box;
    if (u < u0 || u > u1 || v < v0 || v > v1 || h < h0 || h > h1) continue;
    // further from the pivot moves more, so a head bends at the neck instead of sliding off it
    const reach = Math.min(1, Math.hypot(u - loop.pivot[0], v - loop.pivot[1], h - loop.pivot[2]) * 3);
    return { code: { nod: 1, breathe: 2, sway: 3 }[loop.kind], amp: loop.amp * (loop.kind === "breathe" ? 1 : reach), period: loop.period, phase, pivot: loop.pivot, axis: loop.axis || "across" };
  }
  return null;
}

/** What is shown in a cutaway: one number per group (1 shown, 0 put away). `peel` is "roof", "loft" or "ground". */
export function showFor(level, view, peel) {
  const show = new Float32Array(GROUP.count).fill(1);
  if (peel === "roof") return show;
  level.buildings.forEach((b, n) => { show[GROUP.roof(n)] = 0; });
  if (peel === "ground") show[GROUP.loft] = 0;
  const near = NEAR[view];
  level.rooms.forEach((room, r) => {
    const top = !level.rooms.some((x) => x.floor > room.floor && x.at[0] === room.at[0] && x.at[1] === room.at[1]);
    for (const side of SIDES) {
      const g = GROUP.upper(r, side);
      if (peel === "ground" && room.floor > 0) { show[g] = 0; continue; }
      if (peel === "loft" && !top) continue;
      // a wall is cut when it is towards the camera, for this room or for the room that shares it
      const opposite = SIDES[(SIDES.indexOf(side) + 2) % 4];
      const neighbour = level.rooms.some((x) => x !== room && x.floor === room.floor && (x.shared || []).includes(opposite) && touches(room, x, side));
      if (near.includes(side) || (neighbour && near.includes(opposite))) show[g] = 0;
    }
  });
  return show;
}

function touches(a, b, side) {
  const p = roomBox(a), q = roomBox(b);
  if (side === "E") return Math.abs(q.x0 - p.x1) < 0.3 && q.z0 < p.z1 && q.z1 > p.z0;
  if (side === "W") return Math.abs(p.x0 - q.x1) < 0.3 && q.z0 < p.z1 && q.z1 > p.z0;
  if (side === "S") return Math.abs(q.z0 - p.z1) < 0.3 && q.x0 < p.x1 && q.x1 > p.x0;
  return Math.abs(p.z0 - q.z1) < 0.3 && q.x0 < p.x1 && q.x1 > p.x0;
}

/** Every piece to stand in the level: the layout's items, the landscape's, and the occupants where they are now. */
/**
 * A furnishing as it is stood in its room: whatever the level says, nothing is drawn through a wall. A piece on the
 * floor is moved back inside the room by however much it stood out; a piece that hangs on a wall has its back put
 * flat against the wall nearest it.
 */
export function flushTo(level, item, kind) {
  const room = item.room ? level.rooms.find((r) => r.id === item.room) : null;
  if (!room || !kind.w || !kind.d || item.on) return item;
  const turned = (((item.rot || 0) / 90) % 2 + 2) % 2 === 1, s = item.scale || 1;
  const w = ((turned ? kind.d : kind.w) * s) / 2, d = ((turned ? kind.w : kind.d) * s) / 2;
  let x = item.x, y = item.y;
  if (kind.mount === "wall") {
    const gaps = { N: y, S: room.d - y, W: x, E: room.w - x }, side = SIDES.reduce((best, k) => (gaps[k] < gaps[best] ? k : best), "N");
    if (side === "N") y = d; else if (side === "S") y = room.d - d; else if (side === "W") x = w; else x = room.w - w;
  }
  if (room.w >= 2 * w) x = Math.max(w, Math.min(room.w - w, x));
  if (room.d >= 2 * d) y = Math.max(d, Math.min(room.d - d, y));
  return x === item.x && y === item.y ? item : { ...item, x, y };
}

export function piecesOf(level, kinds) {
  const pieces = [];
  const push = (item, n) => {
    const kind = kinds[item.kind];
    if (!kind) throw new Error(`no such thing in the catalogue: ${item.kind}`);
    if (kind.curtain) return; // drawn with its window
    item = flushTo(level, item, kind);
    pieces.push({ id: item.kind, kind, item, place: placeOf(level, item, kind, n) });
  };
  level.layout.items.forEach((it, n) => push(it, n));
  level.landscape.items.forEach((it, n) => push(it, 1000 + n));
  (level.occupants || []).forEach((who, n) => { if (who.now && who.figure) push({ kind: who.figure, ...who.now, occupant: who.id }, 2000 + n); });
  return pieces;
}

// ---------- walking: a grid for each floor, and a way across it ----------

export const WALK_CELL = 0.25;

/** Where an occupant can walk: for each floor a grid of 0.25 m cells over the whole site, blocked by walls (but
 *  not their doorways), fences (but not their gates), and whatever stands on the floor; and the stairs that
 *  join one floor's grid to the next (a scripted link, as in the needs engine). */
export function walkGrid(level, kinds) {
  const cols = Math.ceil(level.site.w / WALK_CELL), rows = Math.ceil(level.site.d / WALK_CELL);
  const floors = {};
  for (const f of level.floors) floors[f.index] = { cols, rows, blocked: new Uint8Array(cols * rows).fill(f.index === 0 ? 0 : 1) };
  const cellOf = (x, z) => [Math.floor(x / WALK_CELL), Math.floor(z / WALK_CELL)];
  const fill = (floor, x0, z0, x1, z1, value) => {
    const g = floors[floor];
    for (let r = Math.max(0, Math.floor(z0 / WALK_CELL)); r < Math.min(rows, Math.ceil(z1 / WALK_CELL)); r++) {
      for (let c = Math.max(0, Math.floor(x0 / WALK_CELL)); c < Math.min(cols, Math.ceil(x1 / WALK_CELL)); c++) {
        const cx = (c + 0.5) * WALK_CELL, cz = (r + 0.5) * WALK_CELL;
        if (cx > x0 && cx < x1 && cz > z0 && cz < z1) g.blocked[r * cols + c] = value;
      }
    }
  };
  // an upper floor is only where its rooms are, less their stairwells
  for (const room of level.rooms.filter((r) => r.floor > 0)) {
    const b = roomBox(room);
    fill(room.floor, b.x0, b.z0, b.x1, b.z1, 0);
    for (const v of room.voids || []) fill(room.floor, b.x0 + v.x0 - 0.01, b.z0 + v.y0 - 0.01, b.x0 + v.x1 + 0.01, b.z0 + v.y1 + 0.01, 1);
  }
  const t = level.build.wall.thick;
  for (const room of level.rooms) {
    const b = roomBox(room);
    for (const side of SIDES) {
      if ((room.shared || []).includes(side)) continue;
      const along = side === "N" || side === "S", len = along ? room.w : room.d;
      const openings = [room.door, ...(room.doors || [])].filter((o) => o && o.wall === side);
      // the wall as a run of short pieces, left out where a doorway is
      for (let s = -t; s < len + t; s += WALK_CELL / 2) {
        if (openings.some((o) => s > o.at + 0.02 && s < o.at + o.width - 0.02)) continue;
        const x = along ? b.x0 + s : side === "W" ? b.x0 - t / 2 : b.x1 + t / 2, z = along ? (side === "N" ? b.z0 - t / 2 : b.z1 + t / 2) : b.z0 + s;
        const [c, r] = cellOf(x, z);
        if (c >= 0 && r >= 0 && c < cols && r < rows) floors[room.floor].blocked[r * cols + c] = 1;
      }
    }
    for (const part of room.partitions || []) fill(room.floor, b.x0 + part.x0 - 0.1, b.z0 + part.y0 - 0.1, b.x0 + part.x1 + 0.1, b.z0 + part.y1 + 0.1, 1);
  }
  for (const fence of level.landscape.fences || []) {
    for (let k = 0; k + 1 < fence.pts.length; k++) {
      const a = fence.pts[k], c = fence.pts[k + 1], len = Math.hypot(c[0] - a[0], c[1] - a[1]);
      for (let s = 0; s <= len; s += WALK_CELL / 2) {
        if ((fence.gates || []).some((gate) => gate.segment === k && s > gate.at && s < gate.at + gate.width)) continue;
        const [col, row] = cellOf(a[0] + ((c[0] - a[0]) * s) / len, a[1] + ((c[1] - a[1]) * s) / len);
        if (col >= 0 && row >= 0 && col < cols && row < rows) floors[0].blocked[row * cols + col] = 1;
      }
    }
  }
  for (const piece of piecesOf(level, kinds)) {
    const { kind, place, item } = piece;
    if (kind.flat || kind.mount || item.on || item.occupant || !kind.w) continue;
    const turned = Math.abs(Math.round((item.rot || 0) / 90)) % 2 === 1, k = place.scale;
    const hw = ((turned ? kind.d : kind.w) * k) / 2 + 0.08, hd = ((turned ? kind.w : kind.d) * k) / 2 + 0.08;
    fill(place.floor, place.x - hw, place.z - hd, place.x + hw, place.z + hd, 1);
  }
  // deep snow is slow going: indoors, on a path and on a patio a step costs one; anywhere else, more. So he keeps to the paths.
  const slow = new Uint8Array(cols * rows).fill(1);
  const quick = (x0, z0, x1, z1) => {
    for (let r = Math.max(0, Math.floor(z0 / WALK_CELL)); r < Math.min(rows, Math.ceil(z1 / WALK_CELL)); r++) for (let c = Math.max(0, Math.floor(x0 / WALK_CELL)); c < Math.min(cols, Math.ceil(x1 / WALK_CELL)); c++) slow[r * cols + c] = 0;
  };
  for (const room of level.rooms.filter((r) => r.floor === 0)) { const b = roomBox(room); quick(b.x0 - 0.3, b.z0 - 0.3, b.x1 + 0.3, b.z1 + 0.3); }
  for (const patio of level.landscape.patios || []) quick(patio.x0, patio.y0, patio.x1, patio.y1);
  for (const path of level.landscape.paths || []) {
    for (let k = 0; k + 1 < path.pts.length; k++) {
      const a = path.pts[k], c = path.pts[k + 1], len = Math.hypot(c[0] - a[0], c[1] - a[1]), half = path.width / 2 + 0.1;
      for (let s = 0; s <= len; s += WALK_CELL / 2) { const x = a[0] + ((c[0] - a[0]) * s) / len, z = a[1] + ((c[1] - a[1]) * s) / len; quick(x - half, z - half, x + half, z + half); }
    }
  }
  floors[0].slow = slow;
  const stairs = (level.build.stairs || []).map((stair) => {
    const room = level.rooms.find((r) => r.id === stair.room), b = roomBox(room);
    const dir = { N: [0, -1], S: [0, 1], E: [1, 0], W: [-1, 0] }[stair.climbs];
    const cx = b.x0 + stair.x, cz = b.z0 + stair.y, half = stair.run / 2;
    const alongX = dir[0] !== 0;
    fill(stair.floors[0], cx - (alongX ? half : stair.w / 2), cz - (alongX ? stair.w / 2 : half), cx + (alongX ? half : stair.w / 2), cz + (alongX ? stair.w / 2 : half), 1);
    const foot = [cx - dir[0] * (half + 0.2), cz - dir[1] * (half + 0.2)], head = [cx + dir[0] * (half + 0.3), cz + dir[1] * (half + 0.3)];
    return { id: stair.id, floors: stair.floors, foot, head, from: floorTop(level, stair.floors[0]), to: floorTop(level, stair.floors[1]) };
  });
  for (const stair of stairs) {   // the foot and the head of a stair are always somewhere to stand
    for (const [floor, p] of [[stair.floors[0], stair.foot], [stair.floors[1], stair.head]]) { const [c, r] = cellOf(p[0], p[1]); floors[floor].blocked[r * cols + c] = 0; }
  }
  return { cols, rows, floors, stairs, cell: WALK_CELL };
}

/** The shortest way across one floor's grid from one place to another, walking north, south, east or west only
 *  (so a walker is only ever seen from the angles he was pictured at). Points in site metres; null if there is none. */
export function wayAcross(grid, floor, from, to) {
  const g = grid.floors[floor], { cols, rows } = grid;
  const free = (c, r) => c >= 0 && r >= 0 && c < cols && r < rows && !g.blocked[r * cols + c];
  const nearest = (p) => {
    const c0 = Math.floor(p[0] / grid.cell), r0 = Math.floor(p[1] / grid.cell);
    for (let ring = 0; ring < 12; ring++) {
      let best = null;
      for (let r = r0 - ring; r <= r0 + ring; r++) for (let c = c0 - ring; c <= c0 + ring; c++) {
        if (Math.max(Math.abs(r - r0), Math.abs(c - c0)) !== ring || !free(c, r)) continue;
        const d = Math.hypot(c - c0, r - r0);
        if (!best || d < best[2]) best = [c, r, d];
      }
      if (best) return [best[0], best[1]];
    }
    return null;
  };
  const a = nearest(from), b = nearest(to);
  if (!a || !b) return null;
  const start = a[1] * cols + a[0], goal = b[1] * cols + b[0];
  const cost = new Float32Array(cols * rows).fill(Infinity), came = new Int32Array(cols * rows).fill(-1), dirOf = new Int8Array(cols * rows).fill(-1);
  const open = [[0, start]];
  cost[start] = 0;
  const steps = [[1, 0], [-1, 0], [0, 1], [0, -1]];
  while (open.length) {
    let low = 0;
    for (let k = 1; k < open.length; k++) if (open[k][0] < open[low][0]) low = k;
    const [, at] = open.splice(low, 1)[0];
    if (at === goal) break;
    const c = at % cols, r = (at - c) / cols;
    for (let d = 0; d < 4; d++) {
      const nc = c + steps[d][0], nr = r + steps[d][1];
      if (!free(nc, nr)) continue;
      const next = nr * cols + nc, turn = dirOf[at] >= 0 && dirOf[at] !== d ? 0.6 : 0;   // a turn costs a little: fewer zigzags
      const now = cost[at] + 1 + turn + (g.slow && g.slow[next] ? 2 : 0);
      if (now < cost[next]) { cost[next] = now; came[next] = at; dirOf[next] = d; open.push([now + Math.abs(nc - b[0]) + Math.abs(nr - b[1]), next]); }
    }
  }
  if (cost[goal] === Infinity) return null;
  const cells = [];
  for (let at = goal; at !== -1; at = came[at]) cells.push(at);
  cells.reverse();
  // keep the corners only
  const pts = cells.map((k) => [((k % cols) + 0.5) * grid.cell, (Math.floor(k / cols) + 0.5) * grid.cell]);
  return pts.filter((p, k) => k === 0 || k === pts.length - 1 || (pts[k + 1][0] - p[0]) * (p[1] - pts[k - 1][1]) !== (pts[k + 1][1] - p[1]) * (p[0] - pts[k - 1][0]));
}

/** A whole trip: across floors by the stairs where the floors differ. Legs of { floor, pts } and { stair, up }. */
export function tripBetween(grid, from, to) {
  if (from.floor === to.floor) { const pts = wayAcross(grid, from.floor, from.at, to.at); return pts ? [{ floor: from.floor, pts }] : null; }
  const stair = grid.stairs.find((s) => s.floors.includes(from.floor) && s.floors.includes(to.floor));
  if (!stair) return null;
  const up = to.floor > from.floor;
  const first = wayAcross(grid, from.floor, from.at, up ? stair.foot : stair.head), last = wayAcross(grid, to.floor, up ? stair.head : stair.foot, to.at);
  if (!first || !last) return null;
  return [{ floor: from.floor, pts: first }, { stair, up }, { floor: to.floor, pts: last }];
}

/** A place named in an occupant's day, in site metres: { room, x, y } is from the room's corner. */
export function spotOf(level, spot) {
  const room = spot.room ? level.rooms.find((r) => r.id === spot.room) : null;
  return { floor: spot.floor ?? room?.floor ?? 0, at: [(room ? room.at[0] : 0) + spot.x, (room ? room.at[1] : 0) + spot.y], room: room?.id || null };
}
