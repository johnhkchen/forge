// Wood: one material for every wooden thing, so form and material are separate.
//
//   cottage/wood.json      the shared library: species (pine, oak, walnut, ship-weathered, the pirate's paints), each a
//                          ramp of five colours, darkest to lightest, and how its grain runs
//   a kind's `joinery`     a piece of furniture as data: parts (boards, turned parts, bent boards, lattices) with sizes, a
//                          species and a finish. No TRELLIS: a board is a box of 12 triangles, and every part of every
//                          piece goes into ONE batch, one draw
//   a kind's `species`     on a TRELLIS mesh: its own wood colours are thrown away and re-mapped, by brightness, onto the
//                          species' ramp (paint and metal, which are not wood-coloured, are left alone)
//
// Looks (the page's "Look" chips; one number the shader reads, so nothing is rebuilt):
//   textured   today's way: the grain held in a small picture per species, sampled along each board (texels on the card)
//   flat       one tone per board, picked from the ramp by the board's seed: colour blocks, no picture, no grain
//   grain      the grain drawn by the shader along each board's long axis, one game pixel wide, seeded per board. It
//              only appears where it can show: under Room zoom (24 px a metre) the board is its flat tone
//
// Lattices (trellises, arbors, rope nets) can be built three ways, to be measured against each other:
//   boxes      every slat a thin box (12 triangles each)
//   card       one quad, two triangles a panel: the shader cuts the gaps out (alpha test), slats never thinner than a
//              game pixel; where the gaps would be under four pixels it dithers to the right coverage instead of shimmering.
//              The fixed camera stands at a 45 degree corner, so a panel square to the site is never seen edge on
//   decal      the same pattern painted on a solid panel (the gaps in a backing colour), for a lattice against a wall
//
// Round four (the street, carpentry/STUDIO.md):
//   seams      a board or a deck with `seams: w` is planked in paint: one long board, its planks' seams drawn across it
//              every w metres, one iso line wide. Only where a plank shows: where the seams would be under SEAM_PX
//              pixels apart along a row of the picture, only every second (or fourth) is drawn and the planks between
//              share one tone, so a long run never beats into a moire. (`seams_naive`: every seam at its true width,
//              the way real gaps between boards are drawn, kept to measure against)
//   picture    a flat face carrying a pixel-art picture from the level's paint sheet (cottage/paint/<level>.png, written
//              by carpentry/paint.py): signboards and painted false fronts. The sheet holds the picture drawn at each
//              size the camera rests at, a game pixel a texel (a wall square to the site is seen at 45 degrees, so
//              0.707 of a metre across and 0.866 up), so lettering is drawn in whole screen pixels at every rest zoom
import * as THREE from "three";

export const LOOKS = [["textured", "Textured"], ["flat", "Flat blocks"], ["grain", "Pixel grain"]];
const GRAIN_FROM = 24;            // game pixels a metre from which the grain is drawn (Room and closer)
const SEAM_PX = 6;                // a deck's plank seams no closer than this along a row of the picture (a 2:1 line is 2 px a row)
const PAINT_LEVELS = 8;           // the most sizes a paint sheet holds
const ATLAS = 64, TEXELS_PER_M = 32;   // the textured look: a 64-texel tile per species, 32 texels a metre (2 m repeat)

const hex = (s) => [parseInt(s.slice(1, 3), 16) / 255, parseInt(s.slice(3, 5), 16) / 255, parseInt(s.slice(5, 7), 16) / 255];
const hash = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return ((h >>> 0) % 10007) / 10007; };

/** The library, flattened: every species and every paint a row of five colours. */
export function woodLibrary(doc) {
  const rows = [], index = {}, grain = [];
  for (const [id, sp] of Object.entries(doc.species)) {
    index[id] = rows.length; rows.push(sp.ramp.map(hex)); grain.push(sp.grain);
    for (const [paint, ramp] of Object.entries(sp.paints || {})) { index[`${id}:${paint}`] = rows.length; rows.push(ramp.map(hex)); grain.push(sp.grain); }
  }
  return { doc, rows, index, grain };
}

export async function loadWood() {
  const doc = await fetch("cottage/wood.json").then((r) => r.json());
  return woodLibrary(doc);
}

// ---------- the shader ----------
const WOOD_VERT = /* glsl */ `
  attribute vec4 color;
  attribute vec4 aData;       // cutaway group, the light it glows with, glass flag, haze
  attribute vec4 aWood;       // species row, seed, look (0: the page's), what it is (0 board, 1 lattice card, 2 lattice decal, 4 seamed deck, 5 picture)
  attribute vec3 aLocal;      // along the grain, across it (metres), and 1 on an end (end grain)
  attribute vec3 aLat;        // a lattice's spacing and slat width (metres), and 1 for a diamond lattice
  uniform float uShow[GROUP_COUNT];
  varying vec3 vCol; varying vec3 vN; varying vec3 vW; varying vec3 vFx; varying vec4 vWood; varying vec3 vLocal; varying vec3 vLat;
  void main() {
    vec3 p = position;
    vW = p; vN = normal; vCol = color.rgb; vFx = vec3(aData.y, aData.z, aData.w / 255.0);
    vWood = vec4(aWood.x, aWood.y / 255.0, aWood.z, aWood.w); vLocal = aLocal; vLat = aLat;
    gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
    if (uShow[int(aData.x + 0.5)] < 0.5) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  }`;

function woodFrag(lightGlsl, rows) {
  return /* glsl */ `
  precision highp float;
  uniform vec3 uHazeCol;
  uniform float uGlow[GLOW_COUNT];
  uniform vec3 uRamp[${rows * 5}];
  uniform vec4 uGrain[${rows}];     // spacing (m), wave, knots, strength
  uniform float uLook, uPpm, uDitherScreen;
  uniform sampler2D uAtlas; uniform float uAtlasRows;
  uniform sampler2D uPaint; uniform float uPaintLevels[${PAINT_LEVELS}]; uniform float uPaintCount; uniform float uPaintW;
  varying vec3 vCol; varying vec3 vN; varying vec3 vW; varying vec3 vFx; varying vec4 vWood; varying vec3 vLocal; varying vec3 vLat;
  #ifdef OUT_ID
    varying vec3 vId;
  #endif
  ${lightGlsl}
  float h1(float n) { return fract(sin(n * 91.345 + 7.13) * 43758.5453); }
  float bayer4(vec2 f) {
    vec2 p = mod(floor(f), 4.0);
    int i = int(p.x + p.y * 4.0);
    float m[16];
    m[0]=0.0; m[1]=8.0; m[2]=2.0; m[3]=10.0; m[4]=12.0; m[5]=4.0; m[6]=14.0; m[7]=6.0; m[8]=3.0; m[9]=11.0; m[10]=1.0; m[11]=9.0; m[12]=15.0; m[13]=7.0; m[14]=13.0; m[15]=5.0;
    float v = 0.0; for (int k = 0; k < 16; k++) if (k == i) v = m[k];
    return (v + 0.5) / 16.0;
  }
  vec3 ramp(int row, int k) { return uRamp[row * 5 + k]; }
  void main() {
    int row = int(vWood.x + 0.5);
    float seed = vWood.y, look = vWood.z > 0.5 ? vWood.z - 1.0 : uLook, what = vWood.w;
    // a board's own tone: one of the ramp's middle three, by its seed
    int tone = 1 + int(floor(seed * 2.999));
    vec3 base = ramp(row, tone);
    bool slatPx = true;
    if (what > 4.5 && what < 5.5) {
      // a picture from the paint sheet: the size the camera rests at (or a whole number of times it), else the largest under the zoom
      if (gl_FrontFacing && uPaintCount > 0.5) {
        int li = 0; float L = uPaintLevels[0]; bool exact = false;
        for (int k = 0; k < ${PAINT_LEVELS}; k++) {
          if (float(k) >= uPaintCount) break;
          float s = uPaintLevels[k], m = uPpm / s;
          if (abs(m - floor(m + 0.5)) < 0.01 && floor(m + 0.5) <= 4.0) { li = k; L = s; exact = true; }
          else if (!exact && s <= uPpm + 0.01) { li = k; L = s; }
        }
        float du = L * 0.70710678, dv = vLocal.z > 0.5 ? du : L * 0.8660254;
        float wpx = floor(vLat.y * du + 0.5), hpx = floor(vLat.z * dv + 0.5);
        float col = clamp(floor(vLocal.x * du), 0.0, wpx - 1.0), rowp = clamp(floor(vLocal.y * dv), 0.0, hpx - 1.0);
        // the header: two texels a picture and size, where it starts across and down (low byte, high byte; opaque, so the
        // browser keeps them as written)
        float hdr = (vLat.x * ${PAINT_LEVELS}.0 + float(li)) * 2.0;
        vec4 hx = floor(texelFetch(uPaint, ivec2(int(mod(hdr, uPaintW)), int(floor(hdr / uPaintW))), 0) * 255.0 + 0.5);
        vec4 hy = floor(texelFetch(uPaint, ivec2(int(mod(hdr + 1.0, uPaintW)), int(floor((hdr + 1.0) / uPaintW))), 0) * 255.0 + 0.5);
        vec2 at = vec2(hx.r + hx.g * 256.0 + col, hy.r + hy.g * 256.0 + hpx - 1.0 - rowp);
        vec4 t = texelFetch(uPaint, ivec2(at + 0.5), 0);
        if (t.a < 0.5) discard;
        base = t.rgb; slatPx = false;
      }
    } else if (what > 3.5 && what < 4.5) {
      // a deck planked in paint: seams across it every vLat.x metres on its top, drawn only where they can show
      if (vN.y > 0.7 && vLat.x > 0.0) {
        float sp = vLat.x, k = vLat.y > 0.5 ? 1.0 : max(1.0, ceil(${SEAM_PX.toFixed(1)} / (sp * uPpm * 1.41421356)));
        float span = sp * k, q = vLocal.y / span;
        float d = abs(fract(q + 0.5) - 0.5) * span;
        // the planks between two drawn seams share one tone (a plank of its own only where it is wide enough to show)
        base = ramp(row, 1 + int(floor(h1(floor(q) + seed * 13.0) * 2.999)));
        // a seam: a 2:1 line two pixels a row (half of 1.414 / ppm metres each side); naive, a true 12 mm gap
        if (d < (vLat.y > 0.5 ? 0.006 : 0.70710678 / uPpm)) { base = ramp(row, 0); slatPx = false; }
      }
    } else if (what > 0.5) {
      // a lattice: slats along both ways (or both diagonals), never thinner than a game pixel
      vec2 q = vLocal.xy;
      // vLat.z: 1 a diamond lattice; 2 + s: the second way's spacing is s (a shroud web's ratlines), not the first's
      if (vLat.z > 0.5 && vLat.z < 1.5) q = vec2(q.x + q.y, q.x - q.y) * 0.70710678;
      float sp = vLat.x, sp2 = vLat.z > 1.5 ? vLat.z - 2.0 : vLat.x, half_ = max(vLat.y * 0.5, 0.5 / uPpm);
      vec2 d = abs(fract(q / vec2(sp, sp2) + 0.5) - 0.5) * vec2(sp, sp2);
      bool on = d.x < half_ || d.y < half_;
      if (min(sp, sp2) * uPpm < 4.0) {   // the gaps would be under four pixels: dither to the slats' coverage instead
        float fx = min(1.0, 2.0 * half_ / sp), fy = min(1.0, 2.0 * half_ / sp2); float cover = 1.0 - (1.0 - fx) * (1.0 - fy);
        // held by the piece, a game pixel a step, so it does not crawl when the camera pans (uDitherScreen: the old way, held by the screen, for the measurement)
        on = bayer4(uDitherScreen > 0.5 ? gl_FragCoord.xy : floor(vLocal.xy * uPpm)) < cover;
      }
      if (!on) {
        if (what < 1.5) discard;
        slatPx = false; base = vCol;          // a decal: the gap shows the backing colour
      }
    }
    if (slatPx) {
      vec4 g = uGrain[row];
      if (look < 0.5) {
        // textured: the species' tile, along and across the board
        vec2 uv = vec2(fract(vLocal.x * ${TEXELS_PER_M.toFixed(1)} / ${ATLAS.toFixed(1)} + seed), (float(row) + fract(vLocal.y * ${TEXELS_PER_M.toFixed(1)} / ${ATLAS.toFixed(1)} + seed * 3.0)) / uAtlasRows);
        base = texture2D(uAtlas, uv).rgb;
      } else if (look > 1.5 && uPpm >= ${GRAIN_FROM.toFixed(1)}) {
        if (vLocal.z > 0.5) {
          // end grain: rings round the heart of the board
          float r = length(fract(vLocal.xy / 0.12 + seed) - 0.5) * 0.12;
          float ring = fract(r / max(g.x, 2.0 / uPpm));
          base = ring < 1.0 / (max(g.x, 2.0 / uPpm) * uPpm) ? ramp(row, max(tone - 1, 0)) : ramp(row, max(tone - 1, 0)) * 0.5 + base * 0.5;
        } else {
          // long grain: wavy lines along the board, a game pixel wide, at least four pixels apart, broken into long dashes
          // the way a pixel artist draws it; now and then a knot
          float sp = max(g.x, 4.0 / uPpm);
          float across = vLocal.y + g.y * sp * sin(vLocal.x * 2.3 + seed * 41.0) + seed * 3.7;
          float t = fract(across / sp);
          float line = step(t, 1.1 / (sp * uPpm)) * step(0.3, h1(floor(vLocal.x / 0.22 + seed * 5.0) + floor(across / sp) * 7.0 + seed * 13.0));
          float k = floor(vLocal.x / 0.6 + seed * 9.0);
          vec2 knot = vec2(fract(vLocal.x / 0.6 + seed * 9.0) - 0.5, (fract(across / (sp * 4.0)) - 0.5) * 2.0);
          float isKnot = step(1.0 - g.z * 0.5, h1(k + seed * 17.0)) * step(length(knot * vec2(0.6 / 0.08, 1.0)), 1.0);
          base = mix(base, ramp(row, max(tone - 1, 0)), clamp(line * g.w * 2.2 + isKnot, 0.0, 1.0));
        }
      } else if (vLocal.z > 0.5) {
        base = ramp(row, max(tone - 1, 0));    // flat, but an end is the darker step: end grain soaks up the light
      }
    }
    vec3 n = normalize(vN);
    if (!gl_FrontFacing) n = -n;
    #ifdef GBUF
      gl_FragColor = gbufOut(base, n, vFx.x, 0.0, 0.0, vFx.z); return;
    #endif
    float glow = uGlow[int(vFx.x + 0.5)];
    vec3 col = base * lightOn(n, vW) + base * glow * (vFx.x > 0.5 ? 0.75 : 0.0);
    col = mix(col, uHazeCol, vFx.z);
    gl_FragColor = vec4(floor(col * 28.0 + 0.5) / 28.0, 1.0);
    #ifdef OUT_ID
      gl_FragColor = vec4(vId, 1.0);
    #endif
    #ifdef OUT_GEOM
      float y = clamp(vW.y, 0.0, 31.99); gl_FragColor = vec4(fract(y), floor(y) / 32.0, n.y * 0.5 + 0.5, 1.0);
    #endif
  }`;
}

// ---------- the textured look's picture: a tile of grain per species ----------
function atlasOf(lib) {
  const canvas = document.createElement("canvas"); canvas.width = ATLAS; canvas.height = ATLAS * lib.rows.length;
  const ctx = canvas.getContext("2d"), im = ctx.createImageData(canvas.width, canvas.height);
  lib.rows.forEach((ramp, row) => {
    const g = lib.grain[row];
    for (let y = 0; y < ATLAS; y++) for (let x = 0; x < ATLAS; x++) {
      const along = x / TEXELS_PER_M, across = y / TEXELS_PER_M;
      const wav = across + g.wave * g.spacing * Math.sin(along * 2.3 * Math.PI) ;
      const t = (((wav / g.spacing) % 1) + 1) % 1;
      const noise = Math.sin(x * 12.9898 + y * 78.233 + row) * 43758.5453 % 1;
      let c = ramp[2];
      if (t < 0.28) c = ramp[1]; else if (t > 0.8 && Math.abs(noise) > 0.5) c = ramp[3];
      const i = ((row * ATLAS + y) * ATLAS + x) * 4;
      im.data[i] = c[0] * 255; im.data[i + 1] = c[1] * 255; im.data[i + 2] = c[2] * 255; im.data[i + 3] = 255;
    }
  });
  ctx.putImageData(im, 0, 0);
  const texture = new THREE.CanvasTexture(canvas);
  texture.magFilter = texture.minFilter = THREE.NearestFilter; texture.generateMipmaps = false; texture.colorSpace = THREE.NoColorSpace;
  texture.wrapS = THREE.RepeatWrapping; texture.flipY = false;   // row 0 is the first species, at the top
  return { texture, bytes: canvas.width * canvas.height * 4 };
}

// ---------- the batch ----------
export class WoodGeo {
  constructor(lib) { this.lib = lib; this.p = []; this.n = []; this.c = []; this.d = []; this.w = []; this.l = []; this.t = []; this.i = []; this.count = 0; this.lines = { p: [], c: [], d: [], count: 0 }; }

  /** A rope or a stay: one segment of a line drawn one screen pixel wide at every zoom (gl.LINES). */
  line(a, b, colour, data) {
    const L = this.lines;
    for (const q of [a, b]) { L.p.push(...q); L.c.push(Math.round(colour[0] * 255), Math.round(colour[1] * 255), Math.round(colour[2] * 255), 255); L.d.push(data[0] || 0, data[1] || 0, data[2] || 0, Math.round((data[3] || 0) * 255)); L.count++; }
  }

  vert(p, n, c, data, wood, local, lat) {
    this.p.push(...p); this.n.push(...n); this.c.push(Math.round(c[0] * 255), Math.round(c[1] * 255), Math.round(c[2] * 255), 255);
    this.d.push(data[0] || 0, data[1] || 0, data[2] || 0, Math.round((data[3] || 0) * 255));
    this.w.push(...wood); this.l.push(...local); this.t.push(...lat);
    return this.count++;
  }

  /** A flat four-cornered face, corners round it, facing away from `away`; `uv` its along/across coordinates per corner. */
  quad(q, uv, end, ctx, away) {
    const u = q[1].map((v, k) => v - q[0][k]), v = q[3].map((x, k) => x - q[0][k]);
    let n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    const len = Math.hypot(...n); if (len < 1e-9) return;
    n = n.map((x) => x / len);
    const flip = away && n[0] * (q[0][0] - away[0]) + n[1] * (q[0][1] - away[1]) + n[2] * (q[0][2] - away[2]) < 0;
    if (flip) n = n.map((x) => -x);
    const k = q.map((p, j) => this.vert(p, n, ctx.colour || [1, 1, 1], ctx.data, ctx.wood, [uv[j][0], uv[j][1], end ? 1 : uv[j][2] || 0], ctx.lat || [0, 0, 0]));
    if (flip) this.i.push(k[0], k[2], k[1], k[0], k[3], k[2]); else this.i.push(k[0], k[1], k[2], k[0], k[2], k[3]);
  }

  arrays() {
    return { position: new Float32Array(this.p), normal: new Int8Array(this.n.map((v) => Math.round(v * 127))), color: new Uint8Array(this.c), data: new Uint8Array(this.d),
      wood: new Uint8Array(this.w), local: new Float32Array(this.l), lat: new Float32Array(this.t), index: this.count > 65535 ? new Uint32Array(this.i) : new Uint16Array(this.i) };
  }
}

const LOOK_CODE = { textured: 1, flat: 2, grain: 3 };
const WHAT = { board: 0, card: 1, decal: 2 };

/**
 * One piece of joinery into the batch. `to` maps a point in the piece's own space (metres; x across its width, y up, z
 * its depth, the middle of its footprint at 0) to the world; `data` is its cutaway group. `item.look` may pin a look.
 */
export function joineryPiece(wg, recipe, { to, data, key, look, species: pinned }) {
  const lib = wg.lib;
  const rowOf = (sp, finish) => {
    const name = finish && finish !== "raw" && finish !== "oiled" ? `${sp}:${finish}` : sp;
    return lib.index[name] ?? lib.index[sp] ?? 0;
  };
  const lookCode = LOOK_CODE[look] || 0;
  recipe.parts.forEach((part, n) => {
    const sp = pinned || part.species || recipe.species || "oak", row = rowOf(sp, part.finish || recipe.finish);
    const seed = Math.floor(hash(`${key}|${n}`) * 255);
    const ctx = { data, wood: [row, seed, lookCode, 0], colour: part.backing ? hex(part.backing) : [1, 1, 1] };
    if (part.seams) { ctx.wood[3] = 4; ctx.lat = [part.seams, part.seams_naive ? 1 : 0, 0]; }
    const kind = part.part || "board";
    if (kind === "board") board(wg, part, ctx, to);
    else if (kind === "turned") turned(wg, part, ctx, to);
    else if (kind === "bent") bent(wg, part, ctx, to);
    else if (kind === "lattice") lattice(wg, part, ctx, to, n, key);
    else if (kind === "strip") strip(wg, part, ctx, to);
    else if (kind === "sweep") sweep(wg, part, ctx, to);
    else if (kind === "picture") picture(wg, part, ctx, to);
    else if (kind === "line") {   // a rope: its colour the middle of its ramp
      const ramp = lib.rows[row], path = part.path || [part.from, part.to];
      for (let k = 0; k + 1 < path.length; k++) wg.line(to(path[k]), to(path[k + 1]), ramp[part.tone ?? 1], ctx.data);
    }
  });
}

/** A part's own turn (`r`: degrees about x, then y, then z, round its centre `c`), then the piece's `to`. */
function turner(part, to) {
  if (!part.r) return to;
  const [ax, ay, az] = part.r.map((d) => (d * Math.PI) / 180), c = part.c;
  return (q) => {
    let [x, y, z] = [q[0] - c[0], q[1] - c[1], q[2] - c[2]];
    [y, z] = [y * Math.cos(ax) - z * Math.sin(ax), y * Math.sin(ax) + z * Math.cos(ax)];
    [x, z] = [x * Math.cos(ay) + z * Math.sin(ay), -x * Math.sin(ay) + z * Math.cos(ay)];
    [x, y] = [x * Math.cos(az) - y * Math.sin(az), x * Math.sin(az) + y * Math.cos(az)];
    return to([x + c[0], y + c[1], z + c[2]]);
  };
}

/** A board, post, beam or panel: a box `s` big round `c`, its grain along its longest side (or `grain`: x, y or z). */
function board(wg, part, ctx, to, skip = {}) {
  to = turner(part, to);
  const [cx, cy, cz] = part.c, [sx, sy, sz] = part.s;
  const axis = part.grain ? "xyz".indexOf(part.grain) : [sx, sy, sz].indexOf(Math.max(sx, sy, sz));
  const lo = [cx - sx / 2, cy - sy / 2, cz - sz / 2], hi = [cx + sx / 2, cy + sy / 2, cz + sz / 2];
  const P = (x, y, z) => to([x ? hi[0] : lo[0], y ? hi[1] : lo[1], z ? hi[2] : lo[2]]);
  const mid = to([cx, cy, cz]);
  // faces by the axis they face along: for each, its four corners (0/1 per axis) and which axis runs across it
  const faces = [
    [0, [[0, 0, 0], [0, 1, 0], [0, 1, 1], [0, 0, 1]]], [0, [[1, 0, 0], [1, 1, 0], [1, 1, 1], [1, 0, 1]]],
    [1, [[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]]], [1, [[0, 1, 0], [1, 1, 0], [1, 1, 1], [0, 1, 1]]],
    [2, [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]]], [2, [[0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]]],
  ];
  faces.forEach(([facing, corners], f) => {
    if (skip[f] || (part.bottom === false && f === 2)) return;
    const end = facing === axis;
    const acrossAxis = end ? (axis === 1 ? 0 : 1) : [0, 1, 2].find((a) => a !== axis && a !== facing);
    const alongAxis = end ? (axis === 1 ? 2 : axis === 0 ? 2 : 0) : axis;
    const uv = corners.map((k) => { const pt = k.map((b, a) => (b ? hi[a] : lo[a])); return [pt[alongAxis], pt[acrossAxis]]; });
    wg.quad(corners.map((k) => P(...k)), uv, end, ctx, mid);
  });
}

/** A lathe-turned part: a profile of [radius, height share] turned round `axis` (y unless said), `sides` facets. */
function turned(wg, part, ctx, to) {
  to = turner(part, to);
  const sides = part.sides || 8, [cx, cy, cz] = part.c, len = part.length, prof = part.profile;
  const axis = part.axis || "y";
  // a ring may stand off the axis ([radius, share, dx, dz]: a lofted cabriole leg's bends, carpentry/loft.py)
  const at = (r, t, a, ox = 0, oz = 0) => {
    const along = -len / 2 + t * len, x = Math.cos(a) * r + ox, z = Math.sin(a) * r + oz;
    if (axis === "y") return [cx + x, cy + along, cz + z];
    if (axis === "x") return [cx + along, cy + x, cz + z];
    return [cx + x, cy + z, cz + along];
  };
  const centre = (t, ox = 0, oz = 0) => at(0, t, 0, ox, oz);
  for (let k = 0; k + 1 < prof.length; k++) {
    const [r0, t0, x0 = 0, z0 = 0] = prof[k], [r1, t1, x1 = 0, z1 = 0] = prof[k + 1];
    for (let s = 0; s < sides; s++) {
      const a0 = (s / sides) * Math.PI * 2, a1 = ((s + 1) / sides) * Math.PI * 2;
      const q = [at(r0, t0, a0, x0, z0), at(r0, t0, a1, x0, z0), at(r1, t1, a1, x1, z1), at(r1, t1, a0, x1, z1)].map(to);
      const round = (r, a) => a * Math.max(r, 0.01);
      if (r0 < 1e-4 && r1 < 1e-4) continue;
      wg.quad(q, [[t0 * len, round(r0, a0)], [t0 * len, round(r0, a1)], [t1 * len, round(r1, a1)], [t1 * len, round(r1, a0)]], false, ctx, to(centre((t0 + t1) / 2, (x0 + x1) / 2, (z0 + z1) / 2)));
    }
  }
  // the ends: flat caps of end grain
  const ends = [[...prof[0], -1], [...prof[prof.length - 1], 1]].map(([r, t, ...rest]) => [r, t, rest.length > 1 ? rest[0] : 0, rest.length > 1 ? rest[1] : 0, rest[rest.length - 1]]);
  if (part.caps !== false) for (const [r, t, ox, oz, out] of ends) {
    if (r < 1e-4) continue;
    const ring = Array.from({ length: sides }, (_, s) => at(r, t, (s / sides) * Math.PI * 2, ox, oz));
    const behind = to(centre(t - out * 0.1, ox, oz));
    for (let s = 1; s + 1 < sides; s += 2) {
      const q = [ring[0], ring[s], ring[s + 1], ring[Math.min(s + 2, sides - 1)]];
      wg.quad(q.map(to), q.map((p) => [p[0], p[2]]), true, ctx, behind);
    }
  }
}

/** A bent board (an arbor's arch, a hull's rib): `segments` boards along an arc of `radius` from angle a0 to a1
 *  (degrees, 0 is along +x, 90 straight up), in the plane across x (or `plane: "z"`), `s`: [thickness, width]. */
function bent(wg, part, ctx, to) {
  to = turner(part, to);
  const n = part.segments || 6, [cx, cy, cz] = part.c, r = part.radius, [thick, wide] = part.s;
  const a0 = (part.from ?? 0) * Math.PI / 180, a1 = (part.to ?? 180) * Math.PI / 180;
  for (let k = 0; k < n; k++) {
    const t0 = a0 + ((a1 - a0) * k) / n, t1 = a0 + ((a1 - a0) * (k + 1)) / n;
    const pt = (a, rr, side) => part.plane === "z" ? [cx + side, cy + Math.sin(a) * rr, cz + Math.cos(a) * rr] : [cx + Math.cos(a) * rr, cy + Math.sin(a) * rr, cz + side];
    const ri = r - thick / 2, ro = r + thick / 2, h = wide / 2;
    const corners = { i0a: pt(t0, ri, -h), i1a: pt(t1, ri, -h), o1a: pt(t1, ro, -h), o0a: pt(t0, ro, -h), i0b: pt(t0, ri, h), i1b: pt(t1, ri, h), o1b: pt(t1, ro, h), o0b: pt(t0, ro, h) };
    const mid = to(pt((t0 + t1) / 2, r, 0)), L0 = r * (t0 - a0), L1 = r * (t1 - a0);
    const Q = (a, b, c, d, uv, end) => wg.quad([a, b, c, d].map((p) => to(p)), uv, end, ctx, mid);
    Q(corners.o0a, corners.o1a, corners.o1b, corners.o0b, [[L0, -h], [L1, -h], [L1, h], [L0, h]]);     // outside (the top of an arch)
    Q(corners.i0a, corners.i1a, corners.i1b, corners.i0b, [[L0, -h], [L1, -h], [L1, h], [L0, h]]);     // inside
    Q(corners.i0a, corners.i1a, corners.o1a, corners.o0a, [[L0, 0], [L1, 0], [L1, thick], [L0, thick]]);
    Q(corners.i0b, corners.i1b, corners.o1b, corners.o0b, [[L0, 0], [L1, 0], [L1, thick], [L0, thick]]);
    if (k === 0) Q(corners.i0a, corners.o0a, corners.o0b, corners.i0b, [[0, 0], [thick, 0], [thick, wide], [0, wide]], true);
    if (k === n - 1) Q(corners.i1a, corners.o1a, corners.o1b, corners.i1b, [[0, 0], [thick, 0], [thick, wide], [0, wide]], true);
  }
}

/** A lattice panel `s` [width, height] round `c`, in the plane facing z (or `facing: "x"`, or `"y"` lying flat), slats
 *  `slat` wide every `spacing`, square or `diamond`; built `way`: boxes, card or decal. */
function lattice(wg, part, ctx, to, n, key) {
  const [cx, cy, cz] = part.c, [w, h] = part.s, sp = part.spacing || 0.2, slat = part.slat || 0.03, depth = part.depth || slat;
  const facing = part.facing || "z", way = part.way || "card";
  // a point on the panel (a along its width, b along its height, c through it) in the piece's space
  const P = (a, b, c = 0) => facing === "z" ? [cx + a, cy + b, cz + c] : facing === "x" ? [cx + c, cy + b, cz + a] : [cx + a, cy + c, cz + b];
  if (way === "boxes") {
    const slats = [];
    if (part.diamond) {
      // diagonal slats, clipped to the panel as boxes would be cut: each a box along its own diagonal
      for (const dir of [1, -1]) for (let o = -w - h; o <= w + h; o += sp * Math.SQRT2) {
        // the segment of the line b = dir*a + o inside the panel
        const pts = [];
        for (const a of [-w / 2, w / 2]) { const b = dir * a + o; if (b >= -h / 2 && b <= h / 2) pts.push([a, b]); }
        for (const b of [-h / 2, h / 2]) { const a = (b - o) / dir; if (a > -w / 2 && a < w / 2) pts.push([a, b]); }
        if (pts.length < 2) continue;
        slats.push({ from: pts[0], to: pts[1] });
      }
      for (const s of slats) {
        const [a0, b0] = s.from, [a1, b1] = s.to, L = Math.hypot(a1 - a0, b1 - b0);
        if (L < slat) continue;
        const ua = (a1 - a0) / L, ub = (b1 - b0) / L, pa = -ub * slat / 2, pb = ua * slat / 2;
        const ring = [[a0 + pa, b0 + pb], [a1 + pa, b1 + pb], [a1 - pa, b1 - pb], [a0 - pa, b0 - pb]];
        const front = ring.map(([a, b]) => to(P(a, b, depth / 2))), back = ring.map(([a, b]) => to(P(a, b, -depth / 2)));
        const mid = to(P((a0 + a1) / 2, (b0 + b1) / 2, 0)), uv = [[0, 0], [L, 0], [L, slat], [0, slat]];
        wg.quad(front, uv, false, ctx, mid); wg.quad(back, uv, false, ctx, mid);
        for (let e = 0; e < 4; e++) { const f = (e + 1) % 4; wg.quad([front[e], front[f], back[f], back[e]], [[0, 0], [L, 0], [L, depth], [0, depth]], false, ctx, mid); }
      }
      return;
    }
    const box = (a0, a1, b0, b1, along) => {
      const lo = P(a0, b0, -depth / 2), hi = P(a1, b1, depth / 2);
      const c = lo.map((v, k) => (v + hi[k]) / 2), s = lo.map((v, k) => Math.abs(hi[k] - v));
      board(wg, { c, s, grain: along }, ctx, to);
    };
    const across = facing === "x" ? "z" : "x", up = facing === "y" ? "z" : "y";
    for (let a = -w / 2 + sp / 2; a < w / 2; a += sp) box(a - slat / 2, a + slat / 2, -h / 2, h / 2, up);
    for (let b = -h / 2 + sp / 2; b < h / 2; b += sp) box(-w / 2, w / 2, b - slat / 2, b + slat / 2, across);
    return;
  }
  const card = { ...ctx, wood: [ctx.wood[0], ctx.wood[1], ctx.wood[2], WHAT[way] ?? 1], lat: [sp, slat, part.diamond ? 1 : part.spacing2 ? 2 + part.spacing2 : 0] };
  if (way === "decal") card.colour = hex(part.backing || "#3a3328");
  // any four corners may be given (a shroud web: two chainplates and the masthead), the pattern laid across them as across the panel
  const corners = (part.corners || [P(-w / 2, -h / 2), P(w / 2, -h / 2), P(w / 2, h / 2), P(-w / 2, h / 2)]).map(to);
  // the panel's own coordinates, offset so a slat runs down each edge
  const uv = [[0, 0], [w, 0], [w, h], [0, h]].map(([a, b]) => [a - sp / 2, b - sp / 2]);
  const away = to(P(0, 0, -1));
  if (way === "decal") {
    // painted on a thin solid panel: its face and back
    wg.quad(corners, uv, false, card, away);
    const back = [P(-w / 2, -h / 2, -depth), P(w / 2, -h / 2, -depth), P(w / 2, h / 2, -depth), P(-w / 2, h / 2, -depth)].map(to);
    wg.quad(back, uv, false, card, to(P(0, 0, 1)));
  } else wg.quad(corners, uv, false, card, away);   // one quad, both sides lit (the material is two-sided)
}

/** A flat face carrying a picture from the level's paint sheet (a signboard, a false front painted on): `s` [w, h]
 *  round `c`, facing z (south; or `facing: "x"`, east; or "y", lying face up), the picture's left edge to the left as
 *  seen from in front. Its back is a plain board of the part's species. One quad, two triangles. */
function picture(wg, part, ctx, to) {
  to = turner(part, to);
  const [cx, cy, cz] = part.c, [w, h] = part.s, facing = part.facing || "z";
  const index = wg.lib.paint?.index?.[part.picture];
  const P = (a, b) => (facing === "z" ? [cx + a, cy + b, cz] : facing === "x" ? [cx, cy + b, cz - a] : [cx + a, cy, cz - b]);
  const corners = [P(-w / 2, -h / 2), P(w / 2, -h / 2), P(w / 2, h / 2), P(-w / 2, h / 2)].map(to);
  const behind = to(facing === "z" ? [cx, cy, cz - 1] : facing === "x" ? [cx - 1, cy, cz] : [cx, cy - 1, cz]);
  if (index === undefined) { wg.quad(corners, [[0, 0], [w, 0], [w, h], [0, h]], false, ctx, behind); return; }   // (no sheet: a plain board face)
  const card = { ...ctx, wood: [ctx.wood[0], ctx.wood[1], ctx.wood[2], 5], lat: [index, w, h] };
  // its own metres from the bottom-left corner as seen from in front; z of the local coordinate: 1 lying flat
  const flat = facing === "y" ? 1 : 0;
  wg.quad(corners, [[0, 0, flat], [w, 0, flat], [w, h, flat], [0, h, flat]], false, card, behind);
}

/** A skin through rows of points (a boat's strake, a deck): quads between each row and the next, the grain along the rows.
 *  `rows`: [[p0, p1, ...], [q0, q1, ...], ...] in the piece's space, every row the same length; `inside`: a point the
 *  skin faces away from (the material is two-sided, so it is lit from whichever side is seen). */
function strip(wg, part, ctx, to) {
  const rows = part.rows, inside = to(part.inside || [0, 0, 0]);
  const along = rows.map((row) => { let s = 0; return row.map((p, k) => (k ? (s += Math.hypot(p[0] - row[k - 1][0], p[1] - row[k - 1][1], p[2] - row[k - 1][2])) : 0)); });
  for (let r = 0; r + 1 < rows.length; r++) {
    const a = rows[r], b = rows[r + 1];
    for (let k = 0; k + 1 < a.length; k++) {
      const q = [a[k], a[k + 1], b[k + 1], b[k]];
      const across = (p, s) => s * Math.hypot(b[k][0] - a[k][0], b[k][1] - a[k][1], b[k][2] - a[k][2]);
      wg.quad(q.map(to), [[along[r][k], across(0, r)], [along[r][k + 1], across(0, r)], [along[r + 1][k + 1], across(0, r + 1)], [along[r + 1][k], across(0, r + 1)]], false, ctx, inside);
    }
  }
}

/** A board swept along a path (a rib following a hull's section, a keel rising to the stem): a square section `s`
 *  [thickness, width], its width along `side` (a direction in the piece's space), the grain along the path. */
function sweep(wg, part, ctx, to) {
  const path = part.path, [thick, wide] = part.s, side = part.side || [1, 0, 0];
  const norm = (v) => { const l = Math.hypot(...v) || 1; return v.map((x) => x / l); };
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const rings = path.map((p, k) => {
    const t = norm(k === 0 ? path[1].map((v, i) => v - p[i]) : k === path.length - 1 ? p.map((v, i) => v - path[k - 1][i]) : path[k + 1].map((v, i) => v - path[k - 1][i]));
    const u = norm(cross(t, side)), w = norm(cross(u, t));   // u: through the board (thickness), w: across it (width)
    return [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => p.map((v, i) => v + u[i] * a * thick / 2 + w[i] * b * wide / 2));
  });
  let s0 = 0;
  for (let k = 0; k + 1 < path.length; k++) {
    const len = Math.hypot(...path[k + 1].map((v, i) => v - path[k][i])), mid = to(path[k].map((v, i) => (v + path[k + 1][i]) / 2));
    for (let e = 0; e < 4; e++) {
      const f = (e + 1) % 4, w0 = e % 2 ? wide : thick;
      wg.quad([rings[k][e], rings[k][f], rings[k + 1][f], rings[k + 1][e]].map(to), [[s0, 0], [s0, w0], [s0 + len, w0], [s0 + len, 0]], false, ctx, mid);
    }
    s0 += len;
  }
  for (const [k, out] of [[0, -1], [path.length - 1, 1]]) {   // the two ends: end grain
    const behind = to(path[k].map((v, i) => v - out * 0.01 * (path[Math.min(path.length - 1, k + 1)][i] - path[Math.max(0, k - 1)][i])));
    wg.quad(rings[k].map(to), [[0, 0], [thick, 0], [thick, wide], [0, wide]], true, ctx, behind);
  }
}

/** The ropes of a level as one batch of lines: one screen pixel wide at every zoom, never lost and never thicker (gl.LINES). */
export function woodLines(wg, { uniforms, lightGlsl, groupCount }) {
  const L = wg.lines, g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(L.p), 3));
  g.setAttribute("color", new THREE.BufferAttribute(new Uint8Array(L.c), 4, true));
  g.setAttribute("aData", new THREE.BufferAttribute(new Uint8Array(L.d), 4, false));
  const material = new THREE.ShaderMaterial({
    vertexShader: /* glsl */ `
      attribute vec4 color; attribute vec4 aData; uniform float uShow[${groupCount}];
      varying vec3 vCol; varying vec3 vW; varying vec3 vN;
      void main() {
        vCol = color.rgb; vW = position; vN = vec3(0.0, 1.0, 0.0);
        gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0);
        if (uShow[int(aData.x + 0.5)] < 0.5) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      precision highp float;
      varying vec3 vCol; varying vec3 vW; varying vec3 vN;
      ${lightGlsl}
      void main() {
        #ifdef GBUF
          gl_FragColor = gbufOut(vCol, vec3(0.0, 0.6, 0.8), 0.0, 0.0, 1.0, 0.0); return;
        #endif
        vec3 col = vCol * (lightOn(vec3(0.0, 0.6, 0.8), vW) * 0.85 + 0.1); gl_FragColor = vec4(floor(col * 28.0 + 0.5) / 28.0, 1.0); }`,
    uniforms: { ...uniforms },
  });
  const lines = new THREE.LineSegments(g, material);
  lines.frustumCulled = false;
  lines.userData.bytes = L.p.length * 4 + L.c.length + L.d.length;
  lines.userData.segments = L.count / 2;
  lines.userData.triangles = 0;
  return lines;
}

/** The batch as a mesh with its material: one draw for every wooden thing in the level. */
export function woodMesh(lib, wg, { uniforms, lightGlsl, groupCount, glowCount }) {
  const a = wg.arrays(), g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(a.position, 3));
  g.setAttribute("normal", new THREE.BufferAttribute(a.normal, 3, true));
  g.setAttribute("color", new THREE.BufferAttribute(a.color, 4, true));
  g.setAttribute("aData", new THREE.BufferAttribute(a.data, 4, false));
  g.setAttribute("aWood", new THREE.BufferAttribute(a.wood, 4, false));
  g.setAttribute("aLocal", new THREE.BufferAttribute(a.local, 3));
  g.setAttribute("aLat", new THREE.BufferAttribute(a.lat, 3));
  g.setIndex(new THREE.BufferAttribute(a.index, 1));
  const atlas = atlasOf(lib);
  const own = {
    uRamp: { value: lib.rows.flat().map((c) => new THREE.Vector3(...c)) },
    uGrain: { value: lib.grain.map((gr) => new THREE.Vector4(gr.spacing, gr.wave, gr.knots, gr.strength)) },
    uLook: { value: 2 }, uPpm: { value: 16 }, uDitherScreen: { value: 0 }, uAtlas: { value: atlas.texture }, uAtlasRows: { value: lib.rows.length },
    ...paintUniforms(lib.paint),
  };
  const material = new THREE.ShaderMaterial({
    vertexShader: WOOD_VERT.replace("GROUP_COUNT", String(groupCount)), fragmentShader: woodFrag(lightGlsl, lib.rows.length).replace("GLOW_COUNT", String(glowCount)),
    uniforms: { ...uniforms, ...own }, side: THREE.DoubleSide,
  });
  material.userData.passes = true;   // gallery/cottage-efficiency.js: draw ids and heights with this shader (so a card's gaps stay gaps)
  const mesh = new THREE.Mesh(g, material);
  mesh.frustumCulled = false;
  mesh.userData.bytes = Object.values(a).reduce((s, arr) => s + arr.byteLength, 0);
  mesh.userData.atlasBytes = atlas.bytes + (lib.paint?.bytes || 0);   // the textured look's tiles, and the paint sheet
  mesh.userData.triangles = a.index.length / 3;
  mesh.userData.setLook = (look) => { own.uLook.value = { textured: 0, flat: 1, grain: 2 }[look] ?? 2; };
  mesh.userData.look = () => ["textured", "flat", "grain"][own.uLook.value];
  mesh.userData.dispose = () => { g.dispose(); material.dispose(); atlas.texture.dispose(); own.uPaint.value?.dispose?.(); };
  return mesh;
}

// ---------- the paint sheet (round four: signboards and painted false fronts) ----------
/** A level's paint sheet (cottage/paint/<name>.json and .png, carpentry/paint.py): the pictures by name, the sizes each
 *  is drawn at, and the sheet. Its first rows say where each picture at each size starts (two bytes across, two down). */
export async function loadPaint(name) {
  const meta = await fetch(`cottage/paint/${name}.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  if (!meta) return null;
  const image = await new Promise((done) => { const im = new Image(); im.onload = () => done(im); im.onerror = () => done(null); im.src = `cottage/paint/${name}.png`; });
  if (!image) return null;
  const texture = new THREE.Texture(image);
  texture.magFilter = texture.minFilter = THREE.NearestFilter; texture.generateMipmaps = false; texture.flipY = false; texture.colorSpace = THREE.NoColorSpace;
  texture.premultiplyAlpha = false; texture.needsUpdate = true;
  return { meta, texture, index: Object.fromEntries(Object.entries(meta.pictures).map(([k, v]) => [k, v.index])), levels: meta.levels, bytes: meta.sheet[0] * meta.sheet[1] * 4 };
}

function paintUniforms(paint) {
  const levels = new Array(PAINT_LEVELS).fill(1);
  (paint?.levels || []).forEach((v, k) => { if (k < PAINT_LEVELS) levels[k] = v; });
  return { uPaint: { value: paint?.texture || null }, uPaintLevels: { value: levels }, uPaintCount: { value: paint ? Math.min(PAINT_LEVELS, paint.levels.length) : 0 }, uPaintW: { value: paint ? paint.meta.sheet[0] : 1 } };
}

// ---------- TRELLIS's own wood, re-mapped to a species ----------
/** Every wood-coloured pixel of a mesh's picture moved onto the species' ramp by brightness (rank, so the picture's
 *  own light and dark survive); paint and metal (not wood-coloured) are left alone, unless `all`. */
export function remapToSpecies(image, ramp, all = false) {
  const canvas = document.createElement("canvas"); canvas.width = image.width; canvas.height = image.height;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  ctx.drawImage(image, 0, 0);
  const px = ctx.getImageData(0, 0, canvas.width, canvas.height), d = px.data;
  const lum = (i) => 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];
  const woody = (i) => {
    if (all) return true;
    const r = d[i] / 255, g = d[i + 1] / 255, b = d[i + 2] / 255, mx = Math.max(r, g, b), mn = Math.min(r, g, b);
    if (mx - mn < 0.06) return mx > 0.12 && mx < 0.85;          // greys: weathered wood
    let h = mx === r ? ((g - b) / (mx - mn)) % 6 : mx === g ? (b - r) / (mx - mn) + 2 : (r - g) / (mx - mn) + 4;
    h *= 60; if (h < 0) h += 360;
    return h >= 6 && h <= 58 && (mx - mn) / mx < 0.97 && mx > 0.1;   // TRELLIS paints its wood very saturated
  };
  const picked = [];
  for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 0 && woody(i)) picked.push(i);
  const sorted = picked.map(lum).sort((a, b) => a - b);
  const cuts = [0.1, 0.3, 0.6, 0.85].map((q) => sorted[Math.floor(q * (sorted.length - 1))] ?? 0);
  const rgb = ramp.map((c) => c.map((v) => Math.round(v * 255)));
  for (const i of picked) {
    const l = lum(i); let k = 0; while (k < 4 && l > cuts[k]) k++;
    d[i] = rgb[k][0]; d[i + 1] = rgb[k][1]; d[i + 2] = rgb[k][2];
  }
  ctx.putImageData(px, 0, 0);
  return canvas;
}
