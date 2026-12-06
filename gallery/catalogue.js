// The resort's shared catalogue (catalogue/resort.json, made by scripts/catalogue/build.mjs): reading it, handing it to
// the needs engine, and its colourways. No drawing in here, so node can run it (scripts/catalogue/test_catalogue.mjs).
//
// One file, two readers:
//   the needs engine   wants CATALOGUE: { id: { name, group, w, d, price, vis, and the effects it scores } }.
//                      engineCatalogue(doc) is that. For the rooms page the switch is one line: where it has
//                        import { CATALOGUE } from "./rooms-data.js";
//                      it would have
//                        const CATALOGUE = engineCatalogue(await loadCatalogue());
//   the cottage page   wants the same kinds with how they are drawn: forCottage(doc, own) is the shared kinds, with a
//                      level's own story pieces (cottage/catalogue.json: Santa's sleigh is nobody else's) laid over.
//
// A colourway is a palette swap: every piece is one mesh with one small picture of few colours, and a colourway moves
// two families of those colours (the stripe and the wood) to its own, keeping each colour's light and shade.

export const SHARED = "catalogue/resort.json";

export async function loadCatalogue(url = SHARED) {
  const doc = await fetch(url).then((r) => r.json());
  if (doc.format !== "forge-catalogue/1") throw new Error(`not a catalogue this page reads: ${doc.format}`);
  return doc;
}

/** The catalogue as the needs engine reads it. (The drawing fields ride along; the engine reads only its own.) */
export function engineCatalogue(doc) { return doc.kinds; }

/** The catalogue as a cottage level reads it: the shared kinds, and that level's own laid over them. */
export function forCottage(doc, own = null) {
  return { ...doc, kinds: { ...doc.kinds, ...(own?.kinds || {}) } };
}

// ---------- colour ----------
export const hex = (s) => [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16) / 255);
export function toHsv([r, g, b]) {
  const max = Math.max(r, g, b), min = Math.min(r, g, b), d = max - min;
  let h = 0;
  if (d > 1e-6) h = max === r ? ((g - b) / d + 6) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [h * 60, max ? d / max : 0, max];
}
export function fromHsv([h, s, v]) {
  h = ((h % 360) + 360) % 360;
  const c = v * s, x = c * (1 - Math.abs(((h / 60) % 2) - 1)), m = v - c;
  const [r, g, b] = h < 60 ? [c, x, 0] : h < 120 ? [x, c, 0] : h < 180 ? [0, c, x] : h < 240 ? [0, x, c] : h < 300 ? [x, 0, c] : [c, 0, x];
  return [r + m, g + m, b + m];
}

/** Which family a colour belongs to (accent, wood), or null: by hue, strength and lightness (doc.swap). */
export function familyOf(rgb, doc, families = ["accent", "wood"]) {
  const [h, s, v] = toHsv(rgb);
  for (const name of families) {
    const f = doc.swap[name];
    if (h >= f.hue[0] && h <= f.hue[1] && s >= f.sat[0] && s <= f.sat[1] && v >= f.val[0] && v <= f.val[1]) return name;
  }
  return null;
}

/**
 * A colour as a colourway has it: a colour of the stripe's family goes to the colourway's stripe, one of the wood's
 * to its wood, by as much as the house colour of that family differs from the colourway's (so a shadow on sage
 * becomes the same shadow on blue). Any other colour is given back as it came.
 */
export function swapColour(rgb, doc, way, families = ["accent", "wood"]) {
  if (!way || way === doc.house) return rgb;
  const family = familyOf(rgb, doc, families);
  if (!family) return rgb;
  // (a season is a swap like a colourway, of the leaf family only: from summer's leaf, the house season, to its own)
  const table = family === "leaf" ? doc.seasons : doc.colourways, home = family === "leaf" ? "summer" : doc.house;
  if (!table?.[way]?.[family] || way === home) return rgb;
  const from = toHsv(hex(table[home][family])), to = toHsv(hex(table[way][family])), [h, s, v] = toHsv(rgb);
  return fromHsv([to[0] + Math.max(-12, Math.min(12, h - from[0])), Math.max(0, Math.min(1, s * (to[1] / from[1]))), Math.max(0, Math.min(1, v * (to[2] / from[2])))]);
}

/** A swap for a whole picture's pixels (RGBA bytes, changed in place). Few colours, so each is worked out once. */
export function swapPixels(data, doc, way, families) {
  const seen = new Map();
  for (let i = 0; i < data.length; i += 4) {
    const key = (data[i] << 16) | (data[i + 1] << 8) | data[i + 2];
    let to = seen.get(key);
    if (to === undefined) {
      const c = swapColour([data[i] / 255, data[i + 1] / 255, data[i + 2] / 255], doc, way, families);
      to = [Math.round(c[0] * 255), Math.round(c[1] * 255), Math.round(c[2] * 255)];
      seen.set(key, to);
    }
    data[i] = to[0]; data[i + 1] = to[1]; data[i + 2] = to[2];
  }
  return data;
}

// ---------- levels made from the catalogue ----------

/** The kinds there is something to draw of, in the catalogue's order, a group at a time. */
/** The two paints a piece made of simple shapes takes from a colourway (a rug's stripe and its edge). */
export function paintsOf(doc, way) {
  const w = doc.colourways[way] || doc.colourways[doc.house];
  const leaf = (doc.seasons?.[way] || doc.seasons?.summer)?.leaf;   // (a season brings its leaf; a colourway leaves it as summer's)
  return { sage: hex(w.accent), copper: hex(w.wood), ...(leaf ? { leaf: hex(leaf) } : {}) };
}

export function drawnKinds(doc, group = null) {
  return Object.entries(doc.kinds).filter(([, k]) => k.art !== "none" && !k.curtain && (!group || k.group === group)).map(([id]) => id);
}

/**
 * A level that is nothing but the catalogue set out on a floor to be looked at: a row for each piece, a place in the
 * row for each colourway, every one front to the south. The cottage page draws it like any level, so it can be turned.
 */
export function lineupLevel(doc, ids, ways = Object.keys(doc.colourways), { across = 3 } = {}) {
  const cell = (id) => Math.max(doc.kinds[id].w || 0.5, doc.kinds[id].d || 0.5, 0.6) + 0.5;
  const columns = [];   // each column of the floor holds some pieces, one under the other
  const perColumn = Math.ceil(ids.length / across);
  ids.forEach((id, n) => { const c = Math.floor(n / perColumn); (columns[c] = columns[c] || []).push(id); });
  const items = [], margin = 0.35;
  let x = margin, deep = 0;
  for (const column of columns) {
    const wide = Math.max(...column.map(cell));
    let y = margin;
    for (const id of column) {
      const size = cell(id), kind = doc.kinds[id];
      ways.forEach((way, k) => items.push({ kind: id, x: x + k * wide + wide / 2, y: y + size / 2, rot: 0, way, ...(kind.hang ? { h: 0 } : {}) }));
      y += size;
    }
    x += wide * ways.length + 0.6; deep = Math.max(deep, y);
  }
  const w = x - 0.6 + margin, d = deep + margin, cells = (m) => Math.ceil(m / 2);
  return {
    format: "forge-level/1", id: "catalogue-lineup", name: "The catalogue, set out", grid: 0.125, catalogue: "resort", site: { w, d, top: 1.2, season: "summer" }, time: { hour: 13, dusk: 0.15 },
    floors: [{ index: 0, z: 0, name: "Ground" }], buildings: [], rooms: [], build: { wall: { thick: 0.125, cut: 0.3 }, stairs: [] }, layout: { items: [] },
    landscape: { terrain: { cell: 2, step: 0.25, heights: Array.from({ length: cells(d) }, () => Array(cells(w)).fill(0)) }, paths: [], fences: [], zones: [],
      patios: [{ id: "floor", surface: "pale", x0: 0.1, y0: 0.1, x1: w - 0.1, y1: d - 0.1 }], items },
    lights: { fittings: [] }, occupants: [],
  };
}
