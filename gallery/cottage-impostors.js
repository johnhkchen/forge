// Impostors (carpentry round five, carpentry/STUDIO.md): the dollhouse camera only ever rests at four corners and six
// zooms, so a thing that stands still can be pictured once at each rest and drawn as that picture.
//
//   bake        the page's own shaders, told to say what each pixel is made of instead of how it is lit (cottage.js GBUF):
//               its paint (and the lamp it glows with, glass, rope), which way it faces, how far away it is, and how many
//               ground shadows lie on it. Every pixel of every picture is then 4 bytes: a colour from one palette of at
//               most 1,023 (the level's), a facing from one palette of 1,024, and its distance in 12 bits. The pictures are
//               on the camera's own pixel grid, so at rest a picture pixel is exactly a screen pixel.
//                 pieces     (A) each still piece on its own, packed onto one atlas a view and zoom: one draw for all of them
//                 backdrop   (B) the whole still level in one picture a view, zoom and cutaway, cut into 256-pixel tiles
//   Impostors   draws them: lit again every frame by the same light as everything else (the hour, the lamps), the distance
//               written back as depth, so a toon walks behind the counter and the outline pass finds the edges as before.
//               Mid-glide (a turn, a zoom between presets) the meshes are drawn instead: a picture is only right at rest.
//
// What a texel holds (RGBA8): R the colour's low byte, G the facing's low byte, B the colour's two high bits, the
// facing's two high bits and the distance's four high bits, A the distance's low byte: 1,023 colours (0: nothing),
// 1,024 facings and 12 bits of distance across each tile's or piece's own depth (a few millimetres a step). The pictures' rows run bottom to top (the camera's own up), so texel (x, y) is grid pixel
// (x0 + x, y0 + y).
import * as THREE from "three";
import { GROUP, showFor } from "./cottage-build.js";

export const TILE = 256;
const ELEVATION = 30 * Math.PI / 180;
const SHADOW = [0.07, 0.07, 0.2], SHADOW_A = 0.22;   // cottage.js addShadows: each ground shadow blends this over

/** The camera's basis at a corner, as cottage.js viewAt has it. */
export function basis(view) {
  const a = (45 + 90 * view) * Math.PI / 180;
  const from = new THREE.Vector3(Math.cos(a) * Math.cos(ELEVATION), Math.sin(ELEVATION), Math.sin(a) * Math.cos(ELEVATION));
  const right = new THREE.Vector3().crossVectors(from.clone().negate(), new THREE.Vector3(0, 1, 0)).normalize();
  const up = new THREE.Vector3().crossVectors(right, from.clone().negate()).normalize();
  return { from, right, up };
}

// ===================================================================================================== the bake ======

let S = null;   // the bake session: the swapped materials, the counts for the palettes, and the palettes once made

const gbufMaterial = (m) => new THREE.ShaderMaterial({ vertexShader: m.vertexShader, fragmentShader: m.fragmentShader, uniforms: m.uniforms, defines: { ...(m.defines || {}), GBUF: "" }, side: m.side });

/** Begin a bake on a loaded cottage (the meshes way). */
export function bakeBegin(c) {
  const meshes = { world: c.world, still: c.still, moving: c.moving, wood: c.wood, lines: c.ropes };
  const own = new Map(), gbuf = new Map();
  for (const m of Object.values(meshes)) if (m) { own.set(m, m.material); gbuf.set(m, gbufMaterial(m.material)); }
  for (const card of c.cards?.list || []) { own.set(card.walker.mesh, card.walker.mesh.material); gbuf.set(card.walker.mesh, gbufMaterial(card.walker.mesh.material)); }
  const shadowGbuf = new THREE.ShaderMaterial({ vertexShader: c.shadows.material.vertexShader, fragmentShader: "void main() { gl_FragColor = vec4(1.0 / 255.0, 0.0, 0.0, 1.0); }",
    uniforms: c.shadows.material.uniforms, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  // how far the level reaches: every batch's box
  const box = new THREE.Box3();
  for (const m of [c.world, c.still, c.wood, c.moving]) if (m && m.geometry.attributes.position.count) { m.geometry.computeBoundingBox(); box.union(m.geometry.boundingBox); }
  for (const card of c.cards?.list || []) { const b = card.span.box; box.expandByPoint(new THREE.Vector3(b[0], b[1], b[2])); box.expandByPoint(new THREE.Vector3(b[3], b[4] + 0.5, b[5])); }
  const sphere = box.getBoundingSphere(new THREE.Sphere());
  const keep = { state: { ...c.state }, cam: c.cam, size: c.size, view: c.view, ppm: c.ppm, measuring: c.measuring, show: Float32Array.from(c.uniforms.uShow.value),
    walkers: (c.walkers || []).map((x) => [x, x.walker.mesh.visible]), dots: c.dots?.visible, clear: c.renderer.getClearColor(new THREE.Color()), clearAlpha: c.renderer.getClearAlpha() };
  c.measuring = true;   // the page's own loop draws nothing while this runs
  if (c.impostors) { keep.impostorsOff = c.impostors.off; c.impostors.off = true; c.impostors.hide(); }   // (baking on a page drawn with them)
  for (const [x] of keep.walkers) x.walker.mesh.visible = false;
  if (c.dots) c.dots.visible = false;
  S = { c, meshes, own, gbuf, shadowGbuf, box, sphere, keep, colours: new Map(), normals: new Map(), palette: null, target: null, ms: 0, renders: 0 };
  return { box: [box.min.toArray(), box.max.toArray()], sphere: [sphere.center.toArray(), sphere.radius] };
}

export function bakeEnd() {
  if (!S) return;
  const { c, keep } = S;
  for (const [m, mat] of S.own) m.material = mat;
  for (const m of Object.values(S.meshes)) if (m) m.geometry.setDrawRange(0, Infinity);
  for (const card of c.cards?.list || []) card.hidden = false;
  for (const m of [...S.gbuf.values(), S.shadowGbuf]) m.dispose();
  for (const [x, vis] of keep.walkers) x.walker.mesh.visible = vis;
  if (c.dots) c.dots.visible = keep.dots;
  Object.assign(c, { cam: keep.cam, size: keep.size, view: keep.view, ppm: keep.ppm, measuring: keep.measuring });
  if (c.impostors) c.impostors.off = keep.impostorsOff;
  Object.assign(c.state, keep.state);
  c.uniforms.uShow.value = keep.show; c.uniforms.uGbuf.value = 0;
  c.renderer.setClearColor(keep.clear, keep.clearAlpha);
  c.renderer.setRenderTarget(null);
  S.target?.dispose();
  for (const m of [c.world, c.still, c.wood, c.moving, c.ropes, c.shadows]) if (m) m.visible = true;
  const out = { ms: S.ms, renders: S.renders };
  S = null;
  c.invalidate();
  return out;
}

/** What the cutaway shows at a view and peel, and which of a swapped piece's halves at a zoom. */
function showAt(c, view, peel, ppm) {
  const show = peel ? showFor(c.level, view, peel) : new Float32Array(GROUP.count).fill(1);
  const near = ppm >= (c.level.site?.lod_from ?? 24) ? 1 : 0;
  show[GROUP.near] = near; show[GROUP.far] = 1 - near;
  return show;
}
/** The cutaways that differ at a view: { key: [peels...] } (the street's loft and ground floor are the same picture). */
export function peelsAt(c, view) {
  const out = {}, used = new Set((c.spans || []).map((s) => s.group));
  for (const m of [c.world, c.still, c.wood, c.moving]) { const d = m?.geometry.attributes.aData?.array; if (d) for (let i = 0; i < d.length; i += 4) used.add(d[i]); }
  for (const peel of ["roof", "loft", "ground"]) {
    const show = showFor(c.level, view, peel), key = [...used].sort((a, b) => a - b).map((g) => show[g]).join("");
    (out[key] = out[key] || []).push(peel);
  }
  return Object.values(out);
}

/** The camera on the bake's grid: grid pixel (x, y) at `ppm` is the world point right·x/ppm + up·y/ppm (+ from·c). */
function aim(view, ppm, rect) {
  const { c, sphere } = S, { from, right, up } = basis(view), cam = c.camera, K = 400;
  const mid = sphere.center.dot(from), r = sphere.radius + 2;
  cam.position.copy(from).multiplyScalar(K); cam.up.set(0, 1, 0); cam.lookAt(0, 0, 0);
  cam.left = rect.x0 / ppm; cam.right = (rect.x0 + rect.w) / ppm; cam.bottom = rect.y0 / ppm; cam.top = (rect.y0 + rect.h) / ppm;
  cam.near = K - mid - r; cam.far = K - mid + r;
  cam.updateProjectionMatrix(); cam.updateMatrixWorld();
  c.view = { from, right, up, angle: view };
  return { from, right, up, K, c0: mid - r, span: 2 * r };
}

/** The grid-pixel box of some points (Float32 xyz) at a view and zoom, a pixel to spare each side. */
function pixelBox(points, from0, to0, view, ppm) {
  const { right, up } = basis(view);
  let a0 = Infinity, a1 = -Infinity, b0 = Infinity, b1 = -Infinity;
  for (let i = from0; i < to0; i++) {
    const x = points[i * 3], y = points[i * 3 + 1], z = points[i * 3 + 2];
    const a = x * right.x + y * right.y + z * right.z, b = x * up.x + y * up.y + z * up.z;
    if (a < a0) a0 = a; if (a > a1) a1 = a; if (b < b0) b0 = b; if (b > b1) b1 = b;
  }
  if (a0 > a1) return null;
  const x0 = Math.floor(a0 * ppm) - 2, y0 = Math.floor(b0 * ppm) - 2;
  return { x0, y0, w: Math.ceil(a1 * ppm) + 2 - x0, h: Math.ceil(b1 * ppm) + 2 - y0 };
}

/** Draw what is wanted into a rect of the grid, four passes; returns the raw passes (bottom row first). */
function renderRect(view, ppm, rect, { only = null, shadows = true } = {}) {
  const { c } = S, r = c.renderer, t0 = performance.now();
  const g = aim(view, ppm, rect);
  if (!S.target || S.target.width < rect.w || S.target.height < rect.h) {
    S.target?.dispose();
    const w = Math.max(rect.w, S.target?.width || 0, 256), h = Math.max(rect.h, S.target?.height || 0, 256);
    S.target = new THREE.WebGLRenderTarget(w, h, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true });
    S.target.texture.colorSpace = THREE.NoColorSpace;
  }
  const T = S.target;
  c.ppm = ppm; c.size = [rect.w, rect.h]; c.state.view = view; c.cam = {};
  c.cards?.show();   // each card at this zoom and corner (its size, its pixel)
  // what is drawn: everything still, or one span
  const visible = new Set();
  if (!only) { for (const k of ["world", "still", "wood", "lines"]) if (S.meshes[k]) visible.add(S.meshes[k]); for (const card of c.cards?.list || []) visible.add(card.walker.mesh); }
  else if (only.batch === "card") visible.add(only.card.walker.mesh);
  else visible.add(S.meshes[only.batch]);
  for (const m of [...Object.values(S.meshes), ...(c.cards?.list || []).map((x) => x.walker.mesh)]) if (m) m.visible = visible.has(m);
  for (const card of c.cards?.list || []) card.walker.mesh.visible = visible.has(card.walker.mesh) && c.uniforms.uShow.value[card.place.group] !== 0;
  if (only && only.batch !== "card") S.meshes[only.batch].geometry.setDrawRange(only.batch === "lines" ? only.v0 : only.i0, only.batch === "lines" ? only.v1 - only.v0 : only.i1 - only.i0);
  for (const [m, mat] of S.gbuf) m.material = mat;
  c.shadows.visible = false;
  r.setViewport(0, 0, rect.w, rect.h); r.setScissor(0, 0, rect.w, rect.h); r.setScissorTest(true);
  T.viewport.set(0, 0, rect.w, rect.h); T.scissor.set(0, 0, rect.w, rect.h); T.scissorTest = true;
  r.setRenderTarget(T);
  r.setClearColor(0x000000, 0);
  const passes = [];
  for (const pass of [1, 2, 3]) {
    c.uniforms.uGbuf.value = pass;
    r.clear(true, true, false);
    r.render(c.scene, c.camera);
    const px = new Uint8Array(rect.w * rect.h * 4);
    r.readRenderTargetPixels(T, 0, 0, rect.w, rect.h, px);
    passes.push(px);
  }
  // the ground shadows on what is drawn: counted, against the depth just drawn
  let shade = null;
  if (shadows && !only) {
    for (const m of visible) m.visible = false;
    const mat = c.shadows.material; c.shadows.material = S.shadowGbuf; c.shadows.visible = true;
    r.clear(true, false, false);
    const auto = r.autoClear; r.autoClear = false;
    r.render(c.scene, c.camera);
    r.autoClear = auto;
    c.shadows.material = mat; c.shadows.visible = false;
    shade = new Uint8Array(rect.w * rect.h * 4);
    r.readRenderTargetPixels(T, 0, 0, rect.w, rect.h, shade);
    for (const m of visible) m.visible = true;
  }
  if (only && only.batch !== "card") S.meshes[only.batch].geometry.setDrawRange(0, Infinity);
  T.scissorTest = false; r.setScissorTest(false);
  r.setRenderTarget(null);
  c.uniforms.uGbuf.value = 0;
  S.ms += performance.now() - t0; S.renders++;
  return { rect, passes, shade, geo: g };
}

// (a far ground's haze runs smoothly: a colour for each of its steps)
const HAZE = (v) => v;
const colourKey = (p1, p2, sh, i) => (((p1[i] << 16) | (p1[i + 1] << 8) | p1[i + 2]) * 16777216) + ((p1[i + 3] << 16) | (Math.min(255, HAZE(p2[i + 3])) << 8) | Math.min(3, sh ? sh[i] : 0));
const normalKey = (p2, i) => (p2[i] << 16) | (p2[i + 1] << 8) | p2[i + 2];

/** What a rendered rect is made of, pixel by pixel: its colour and facing keys, how far away, there or not. With
 *  `border` (a backdrop's tile, drawn a pixel bigger all round) the rect's inside, each pixel marked where the page's line
 *  pass would draw an outline (cottage.js LINE_FRAG: a step back of `step` metres or more to one of the four beside it,
 *  none of them empty), worked out here from the full depth, so the picture's outline is the meshes' to the pixel. */
function readRect(raw, { border = 0, step = 0 } = {}) {
  const [p1, p2, p3] = raw.passes, { w, h } = raw.rect, cam = S.c.camera, K = raw.geo.K;
  const dist = new Float32Array(w * h), there = new Uint8Array(w * h);
  for (let k = 0; k < w * h; k++) {
    if (p3[k * 4 + 3] === 0) continue;
    const i = k * 4, z = ((p3[i] << 16) | (p3[i + 1] << 8) | p3[i + 2]) / 16777215;
    dist[k] = K - (cam.near + z * (cam.far - cam.near)); there[k] = 1;
  }
  const W = w - 2 * border, H = h - 2 * border, n = W * H;
  const ck = new Float64Array(n), nk = new Int32Array(n), c = new Float32Array(n), on = new Uint8Array(n);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const k = (y + border) * w + x + border, o = y * W + x, i = k * 4;
    if (!there[k]) continue;
    let key = colourKey(p1, p2, raw.shade, i);
    if (border) {
      const nb = [k - 1, k + 1, k - w, k + w];
      if (nb.every((j) => there[j]) && dist[k] - Math.min(...nb.map((j) => dist[j])) >= step) key += 128 * 65536;   // flags bit 7: an outline
    }
    ck[o] = key; nk[o] = normalKey(p2, i); c[o] = dist[k]; on[o] = 1;
  }
  return { w: W, h: H, ck, nk, c, on };
}

/** Count what a rendered rect is made of, for the palettes. */
function tally(r) {
  for (let o = 0; o < r.w * r.h; o++) {
    if (!r.on[o]) continue;
    S.colours.set(r.ck[o], (S.colours.get(r.ck[o]) || 0) + 1);
    S.normals.set(r.nk[o], (S.normals.get(r.nk[o]) || 0) + 1);
  }
}

// ---------- the jobs ----------
// a job: { kind: "backdrop", view, ppm, peel } or { kind: "pieces", view, ppm }

/** The grid box of the whole still level at a view and zoom. */
function levelBox(view, ppm) {
  const b = S.box, pts = new Float32Array(24);
  let k = 0;
  for (const x of [b.min.x, b.max.x]) for (const y of [b.min.y, b.max.y]) for (const z of [b.min.z, b.max.z]) { pts[k++] = x; pts[k++] = y; pts[k++] = z; }
  return pixelBox(pts, 0, 8, view, ppm);
}

/** The spans drawn at a zoom (a swapped piece's far half far out, its near half close in), each with its grid box. */
function spansAt(view, ppm) {
  const { c } = S, show = showAt(c, view, null, ppm), out = [];
  c.uniforms.uShow.value = show;
  c.ppm = ppm; c.state.view = view; c.cam = {}; c.view = { ...basis(view), angle: view };
  const { right, up } = basis(view);
  c.cards?.show();
  (c.spans || []).forEach((s, index) => {
    if (show[s.group] === 0) return;
    let rect = null, card = null;
    if (s.batch === "card") {
      card = c.cards.list.find((x) => x.span === s);
      if (!card || !card.walker.mesh.visible) return;
      const u = card.walker.uniforms, p = u.uPos.value, sc = u.uScale.value;
      const fx = Math.floor((p.x * right.x + p.y * right.y + p.z * right.z) * ppm), fy = Math.floor((p.x * up.x + p.y * up.y + p.z * up.z) * ppm);
      rect = { x0: fx - Math.round(u.uFeet.value.x * sc) - 1, y0: fy - Math.round(u.uFeet.value.y * sc) - 1, w: Math.round(u.uCell.value.x * sc) + 2, h: Math.round(u.uCell.value.y * sc) + 2 };
    } else {
      const m = S.meshes[s.batch];
      if (!m) return;
      rect = pixelBox(m.geometry.attributes.position.array, s.v0, s.v1, view, ppm);
    }
    if (rect) out.push({ ...s, index, rect, card });
  });
  return out;
}

/** Phase one: draw a job and count its colours and facings (nothing is kept). */
export function bakeCount(job) {
  const { c } = S;
  if (job.kind === "backdrop") {
    c.uniforms.uShow.value = showAt(c, job.view, job.peel, job.ppm);
    const box = levelBox(job.view, job.ppm);
    for (const rect of tilesOf(box)) tally(readRect(renderRect(job.view, job.ppm, grow(rect)), { border: 1, step: lineStep(job.ppm) }));
  } else {
    for (const s of spansAt(job.view, job.ppm)) { c.uniforms.uShow.value = showAt(c, job.view, null, job.ppm); tally(readRect(renderRect(job.view, job.ppm, s.rect, { only: s }))); }
  }
  return { colours: S.colours.size, normals: S.normals.size };
}

const grow = (r) => ({ x0: r.x0 - 1, y0: r.y0 - 1, w: r.w + 2, h: r.h + 2 });
const lineStep = (ppm) => Math.max(0.3, 3.5 / ppm);   // cottage.js drawLined's uStep

function tilesOf(box) {
  const out = [];
  for (let ty = Math.floor(box.y0 / TILE); ty * TILE < box.y0 + box.h; ty++) for (let tx = Math.floor(box.x0 / TILE); tx * TILE < box.x0 + box.w; tx++) out.push({ x0: tx * TILE, y0: ty * TILE, w: TILE, h: TILE, tx, ty });
  return out;
}

/** Phase two: the level's palettes, from everything counted. */
export function bakePalette({ colours = 1023, normals = 1024, spread = 512 } = {}) {
  const ranked = [...S.colours].sort((a, b) => b[1] - a[1]);
  const split = (k) => { const hi = Math.floor(k / 16777216), lo = k - hi * 16777216; return { r: hi >> 16, g: (hi >> 8) & 255, b: hi & 255, flags: lo >> 16, haze: (lo >> 8) & 255, shade: lo & 255 }; };
  const kept = ranked.slice(0, colours).map(([k]) => k);
  const keptSplit = kept.map(split);
  const colourOf = new Map(kept.map((k, i) => [k, i + 1]));   // 0 is nothing
  let movedPx = 0, allPx = 0;
  for (const [k, n] of ranked) {
    allPx += n;
    if (colourOf.has(k)) continue;
    movedPx += n;
    const q = split(k);
    let best = 0, bd = Infinity;
    keptSplit.forEach((p, i) => { const d = (p.r - q.r) ** 2 + (p.g - q.g) ** 2 + (p.b - q.b) ** 2 + (p.flags !== q.flags || p.shade !== q.shade ? 1e6 : 0) + (p.haze - q.haze) ** 2 * 4; if (d < bd) { bd = d; best = i; } });
    colourOf.set(k, best + 1);
  }
  // facings: the most used kept exactly (flat faces: most of a level), and a spread of others for the curved
  const nRanked = [...S.normals].sort((a, b) => b[1] - a[1]);
  const dec = octDecode;
  const nKept = [], nKeys = [];
  const exact = nRanked.length <= normals ? nRanked.length : normals - spread;
  for (let i = 0; i < exact; i++) { nKept.push(dec(nRanked[i][0])); nKeys.push(nRanked[i][0]); }
  for (let i = 0; nKept.length < normals && nRanked.length > normals; i++) {   // a Fibonacci sphere
    const y = 1 - (2 * (i + 0.5)) / spread, r = Math.sqrt(1 - y * y), a = i * 2.39996323;
    nKept.push([Math.cos(a) * r, y, Math.sin(a) * r]); nKeys.push(-1);
  }
  const normalOf = new Map(nKeys.map((k, i) => [k, i]).filter(([k]) => k >= 0));
  let nMoved = 0, nAll = 0;
  for (const [k, n] of nRanked) {
    nAll += n;
    if (normalOf.has(k)) continue;
    nMoved += n;
    const v = dec(k);
    let best = 0, bd = -2;
    nKept.forEach((p, i) => { const d = p[0] * v[0] + p[1] * v[1] + p[2] * v[2]; if (d > bd) { bd = d; best = i; } });
    normalOf.set(k, best);
  }
  S.palette = { colourOf, normalOf, colours: keptSplit, normals: nKept };
  return { colours: keptSplit.map((p) => [p.r, p.g, p.b, p.flags, p.haze, p.shade]), normals: nKept.map((v) => v.map((x) => +x.toFixed(4))),
    counted: { colours: S.colours.size, normals: S.normals.size }, moved: { colour_px: movedPx, normal_px: nMoved, of_px: allPx } };
}

/** A read rect as texels (RGBA8, see the top). Misses (a colour not counted) go to the nearest. Its depth range is its own. */
function encode(r) {
  const { w, h } = r, out = new Uint8Array(w * h * 4), P = S.palette;
  let empty = true, missed = 0, lo = Infinity, hi = -Infinity;
  for (let o = 0; o < w * h; o++) if (r.on[o]) { if (r.c[o] < lo) lo = r.c[o]; if (r.c[o] > hi) hi = r.c[o]; }
  const c0 = Math.floor((lo - 0.01) * 1000) / 1000, span = Math.max(0.05, Math.ceil((hi - c0 + 0.01) * 1000) / 1000);
  for (let o = 0; o < w * h; o++) {
    if (!r.on[o]) continue;
    const i = o * 4, ck = r.ck[o], nk = r.nk[o];
    let ci = P.colourOf.get(ck);
    if (ci === undefined) { missed++; ci = nearestColour(ck); P.colourOf.set(ck, ci); }
    let ni = P.normalOf.get(nk);
    if (ni === undefined) { ni = nearestNormal(nk); P.normalOf.set(nk, ni); }
    const q = Math.max(0, Math.min(4095, Math.round((r.c[o] - c0) / span * 4095)));
    out[i] = ci & 255; out[i + 1] = ni & 255; out[i + 2] = (ci >> 8) | ((ni >> 8) << 2) | ((q >> 8) << 4); out[i + 3] = q & 255;
    empty = false;
  }
  return { data: out, empty, missed, depth: [c0, span] };
}
function nearestColour(ck) {
  const P = S.palette, hi = Math.floor(ck / 16777216), lo = ck - hi * 16777216, q = { r: hi >> 16, g: (hi >> 8) & 255, b: hi & 255, flags: lo >> 16, haze: (lo >> 8) & 255, shade: lo & 255 };
  let best = 0, bd = Infinity;
  P.colours.forEach((p, i) => { const d = (p.r - q.r) ** 2 + (p.g - q.g) ** 2 + (p.b - q.b) ** 2 + (p.flags !== q.flags || p.shade !== q.shade ? 1e6 : 0) + (p.haze - q.haze) ** 2 * 4; if (d < bd) { bd = d; best = i; } });
  return best + 1;
}
function nearestNormal(nk) {
  const v = octDecode(nk);
  let best = 0, bd = -2;
  S.palette.normals.forEach((p, i) => { const d = p[0] * v[0] + p[1] * v[1] + p[2] * v[2]; if (d > bd) { bd = d; best = i; } });
  return best;
}
/** A facing from its 24-bit octahedral code (cottage.js gbufOut). */
function octDecode(k) {
  const u = (k >> 12) & 4095, v = k & 4095;
  let x = (u / 4095) * 2 - 1, y = (v / 4095) * 2 - 1, z = 1 - Math.abs(x) - Math.abs(y);
  if (z < 0) { const ox = x; x = (1 - Math.abs(y)) * (ox >= 0 ? 1 : -1); y = (1 - Math.abs(ox)) * (y >= 0 ? 1 : -1); }
  const l = Math.hypot(x, y, z) || 1;
  return [x / l, y / l, z / l];
}

/** The view's distance range (14 bits across the level's sphere). */
export function depthOf(view) {
  const { from } = basis(view), mid = S.sphere.center.dot(from), r = S.sphere.radius + 2;
  return { c0: +(mid - r).toFixed(4), span: +(2 * r).toFixed(4) };
}

/** Phase three: draw a job, encode it, and hand back its files (PNG, base64) and what the page needs to place them. */
export async function bakeJob(job) {
  const { c } = S, depth = depthOf(job.view), t0 = performance.now(), files = [];
  let missed = 0;
  if (job.kind === "backdrop") {
    c.uniforms.uShow.value = showAt(c, job.view, job.peel, job.ppm);
    const box = levelBox(job.view, job.ppm), tiles = [];
    for (const rect of tilesOf(box)) {
      const e = encode(readRect(renderRect(job.view, job.ppm, grow(rect)), { border: 1, step: lineStep(job.ppm) }));
      missed += e.missed;
      if (e.empty) continue;
      const png = await pngOf(e.data, TILE, TILE, 4);
      files.push({ name: `${rect.tx}_${rect.ty}.png`, b64: b64(png) });
      tiles.push([rect.tx, rect.ty, png.length, ...e.depth]);
    }
    return { files, meta: { tile: TILE, tiles, box, depth, texels: tiles.length * TILE * TILE, bytes: tiles.length * TILE * TILE * 4, png_bytes: tiles.reduce((s, t) => s + t[2], 0), missed, ms: Math.round(performance.now() - t0) } };
  }
  // pieces: each on its own, packed onto atlas pages (shelves, tallest first)
  const spans = spansAt(job.view, job.ppm), cells = [];
  for (const s of spans) {
    c.uniforms.uShow.value = showAt(c, job.view, null, job.ppm);
    const e = encode(readRect(renderRect(job.view, job.ppm, s.rect, { only: s })));
    missed += e.missed;
    if (!e.empty) cells.push({ s, data: e.data, rect: s.rect, depth: e.depth });
  }
  const MAXW = 2048;
  cells.sort((a, b) => b.rect.h - a.rect.h || b.rect.w - a.rect.w);
  const pages = [];
  let page = null;
  for (const cell of cells) {
    const { w, h } = cell.rect;
    if (!page || (page.x + w > MAXW && page.y + page.row + h > MAXW)) { page = { x: 0, y: 0, row: 0, w: 0, cells: [] }; pages.push(page); }
    if (page.x + w > MAXW) { page.x = 0; page.y += page.row; page.row = 0; }
    cell.at = [page.x, page.y]; page.cells.push(cell);
    page.x += w; page.row = Math.max(page.row, h); page.w = Math.max(page.w, page.x);
  }
  const rects = [], meta = [];
  for (let p = 0; p < pages.length; p++) {
    const pg = pages[p], W = Math.max(4, Math.ceil(pg.w / 4) * 4), H = Math.max(4, Math.ceil((pg.y + pg.row) / 4) * 4), data = new Uint8Array(W * H * 4);
    for (const cell of pg.cells) {
      const { w, h } = cell.rect, [ax, ay] = cell.at;
      for (let y = 0; y < h; y++) data.set(cell.data.subarray(y * w * 4, (y + 1) * w * 4), ((ay + y) * W + ax) * 4);
      rects.push([cell.rect.x0, cell.rect.y0, w, h, p, ax, ay, cell.s.group, cell.s.index, ...cell.depth]);
    }
    const png = await pngOf(data, W, H, 4);
    files.push({ name: `page${p}.png`, b64: b64(png) });
    meta.push({ w: W, h: H, png_bytes: png.length });
  }
  return { files, meta: { pages: meta, rects, depth, texels: meta.reduce((s, p) => s + p.w * p.h, 0), bytes: meta.reduce((s, p) => s + p.w * p.h * 4, 0), used_texels: cells.reduce((s, x) => s + x.rect.w * x.rect.h, 0),
    png_bytes: meta.reduce((s, p) => s + p.png_bytes, 0), missed, ms: Math.round(performance.now() - t0) } };
}

// ---------- PNG, written here so every byte is kept as it is (a canvas would premultiply the alpha) ----------
const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
function crc32(bytes) { let c = 0xffffffff; for (let i = 0; i < bytes.length; i++) c = CRC[(c ^ bytes[i]) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }

/** An 8-bit PNG of `channels` (3: RGB, 4: RGBA), rows as given, each row's filter the one that leaves the smallest sum. */
export async function pngOf(data, w, h, channels) {
  const stride = w * channels, raw = new Uint8Array(h * (stride + 1)), tmp = new Uint8Array(stride);
  for (let y = 0; y < h; y++) {
    const row = data.subarray(y * stride, (y + 1) * stride), prev = y ? data.subarray((y - 1) * stride, y * stride) : null;
    let bestF = 0, bestSum = Infinity, best = null;
    for (let f = 0; f < 5; f++) {
      if (f >= 2 && !prev) break;
      let sum = 0;
      for (let i = 0; i < stride; i++) {
        const a = i >= channels ? row[i - channels] : 0, b = prev ? prev[i] : 0, c = prev && i >= channels ? prev[i - channels] : 0;
        let pr = 0;
        if (f === 1) pr = a; else if (f === 2) pr = b; else if (f === 3) pr = (a + b) >> 1;
        else if (f === 4) { const p = a + b - c, pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c); pr = pa <= pb && pa <= pc ? a : pb <= pc ? b : c; }
        const v = (row[i] - pr) & 255; tmp[i] = v; sum += v < 128 ? v : 256 - v;
      }
      if (sum < bestSum) { bestSum = sum; bestF = f; best = tmp.slice(); }
    }
    raw[y * (stride + 1)] = bestF; raw.set(best, y * (stride + 1) + 1);
  }
  const z = new Uint8Array(await new Response(new Blob([raw]).stream().pipeThrough(new CompressionStream("deflate"))).arrayBuffer());
  const chunk = (type, body) => { const out = new Uint8Array(12 + body.length), dv = new DataView(out.buffer); dv.setUint32(0, body.length); for (let i = 0; i < 4; i++) out[4 + i] = type.charCodeAt(i); out.set(body, 8); dv.setUint32(8 + body.length, crc32(out.subarray(4, 8 + body.length))); return out; };
  const ihdr = new Uint8Array(13), dv = new DataView(ihdr.buffer);
  dv.setUint32(0, w); dv.setUint32(4, h); ihdr[8] = 8; ihdr[9] = { 4: 6, 3: 2, 2: 4, 1: 0 }[channels]; ihdr[10] = 0; ihdr[11] = 0; ihdr[12] = 0;
  const parts = [new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ihdr), chunk("IDAT", z), chunk("IEND", new Uint8Array(0))];
  const out = new Uint8Array(parts.reduce((s, p) => s + p.length, 0));
  let o = 0; for (const p of parts) { out.set(p, o); o += p.length; }
  return out;
}
export function b64(bytes) { let s = ""; for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000)); return btoa(s); }

// ================================================================================================== the drawing ======

/** A picture's bytes, exactly as written. Read here, not by the browser: its decoder premultiplies the alpha (where these
 *  pictures keep distance), and the colours of a half-transparent texel come back changed. Our own PNGs only: 8 bits,
 *  RGB or RGBA, not interlaced. */
export async function loadPicture(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  const bytes = new Uint8Array(await r.arrayBuffer()), dv = new DataView(bytes.buffer);
  let at = 8, w = 0, h = 0, ch = 4;
  const idat = [];
  while (at < bytes.length) {
    const n = dv.getUint32(at), type = String.fromCharCode(...bytes.subarray(at + 4, at + 8));
    if (type === "IHDR") { w = dv.getUint32(at + 8); h = dv.getUint32(at + 12); ch = { 6: 4, 2: 3, 4: 2, 0: 1 }[bytes[at + 17]]; }
    else if (type === "IDAT") idat.push(bytes.subarray(at + 8, at + 8 + n));
    at += 12 + n;
  }
  const raw = new Uint8Array(await new Response(new Blob(idat).stream().pipeThrough(new DecompressionStream("deflate"))).arrayBuffer());
  const stride = w * ch, out = new Uint8Array(w * h * ch);
  for (let y = 0; y < h; y++) {
    const f = raw[y * (stride + 1)], src = y * (stride + 1) + 1, o = y * stride, p = o - stride;
    for (let i = 0; i < stride; i++) {
      const x = raw[src + i], a = i >= ch ? out[o + i - ch] : 0, b = y ? out[p + i] : 0, c = y && i >= ch ? out[p + i - ch] : 0;
      let pr = 0;
      if (f === 1) pr = a; else if (f === 2) pr = b; else if (f === 3) pr = (a + b) >> 1;
      else if (f === 4) { const q = a + b - c, pa = Math.abs(q - a), pb = Math.abs(q - b), pc = Math.abs(q - c); pr = pa <= pb && pa <= pc ? a : pb <= pc ? b : c; }
      out[o + i] = (x + pr) & 255;
    }
  }
  return { data: out, w, h, channels: ch, fetched: bytes.length };
}
export function dataTexture(bitmapOrData, w, h, format = THREE.RGBAFormat, internal = null) {
  const t = new THREE.DataTexture(bitmapOrData, w, h, format, bitmapOrData instanceof Float32Array ? THREE.FloatType : THREE.UnsignedByteType);
  t.format = format; if (internal) t.internalFormat = internal;
  t.flipY = false; t.magFilter = t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; t.colorSpace = THREE.NoColorSpace; t.premultiplyAlpha = false; t.unpackAlignment = 1; t.needsUpdate = true;
  return t;
}

const VERT = /* glsl */ `
  precision highp float;
  in vec3 position;              // a corner: (0 or 1, 0 or 1)
  in vec4 aRect;                 // where on the grid: x0, y0, width, height (pixels at the bake's zoom)
  in vec3 aAtlas;                // where on the atlas, and its cutaway group
  in vec2 aDepth;                // its own nearest distance and depth range (metres along the view)
  uniform mat4 projectionMatrix, viewMatrix;
  uniform vec2 uEdge, uRes;      // the screen's bottom-left on the grid, in metres; its size in pixels
  uniform float uPpm, uBakePpm;
  uniform float uShow[${GROUP.count}];
  out vec2 vTex; out vec2 vG; out vec2 vDepth;
  void main() {
    vDepth = aDepth;
    vec2 g = aRect.xy + position.xy * aRect.zw;
    vec2 px = (g / uBakePpm - uEdge) * uPpm;
    vTex = aAtlas.xy + position.xy * aRect.zw; vG = g;
    gl_Position = vec4(px / uRes * 2.0 - 1.0, 0.0, 1.0);
    if (uShow[int(aAtlas.z + 0.5)] < 0.5) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  }`;
const fragOf = (lightGlsl, glowCount) => /* glsl */ `
  precision highp float;
  uniform sampler2D uAtlas, uPal, uNor;
  uniform vec3 uRight, uUp, uFrom, uHazeCol;
  uniform float uBakePpm, uCamC, uNear, uFar, uMark;
  uniform float uGlow[${glowCount}];
  in vec2 vTex; in vec2 vG; in vec2 vDepth;
  out vec4 outColour;
  ${lightGlsl}
  void main() {
    vec4 e = floor(texelFetch(uAtlas, ivec2(floor(vTex)), 0) * 255.0 + 0.5);
    float chi = mod(e.b, 4.0), nhi = mod(floor(e.b / 4.0), 4.0), dhi = floor(e.b / 16.0), ci = e.r + chi * 256.0;
    if (ci < 0.5) discard;
    vec4 p0 = texelFetch(uPal, ivec2(int(ci), 0), 0), p1 = texelFetch(uPal, ivec2(int(ci), 1), 0);
    vec3 base = p0.rgb;
    float flags = floor(p0.a * 255.0 + 0.5), glowWith = mod(flags, 32.0), glass = mod(floor(flags / 32.0), 2.0), rope = mod(floor(flags / 64.0), 2.0), outline = floor(flags / 128.0);
    float haze = p1.r, shade = floor(p1.g * 255.0 + 0.5);
    vec3 n = normalize(texelFetch(uNor, ivec2(int(e.g + nhi * 256.0), 0), 0).xyz * 2.0 - 1.0);
    float c = vDepth.x + (dhi * 256.0 + e.a) / 4095.0 * vDepth.y;
    vec2 g = (floor(vG) + 0.5) / uBakePpm;           // the middle of the picture's pixel, as the bake saw it
    vec3 at = uRight * g.x + uUp * g.y + uFrom * c;
    vec3 col;
    float glow = uGlow[int(glowWith + 0.5)];
    if (rope > 0.5) col = base * (lightOn(vec3(0.0, 0.6, 0.8), at) * 0.85 + 0.1);
    else {
      if (glass > 0.5) base = mix(vec3(0.42, 0.52, 0.66), base, glow);
      col = base * lightOn(n, at) + base * glow * (glowWith > 0.5 ? 1.0 : 0.0) * (glass > 0.5 ? 0.9 : 0.75);
    }
    col = mix(col, uHazeCol, haze);
    col = floor(col * 28.0 + 0.5) / 28.0;
    for (int k = 0; k < 3; k++) if (float(k) < shade) col = mix(col, vec3(${SHADOW.join(", ")}), ${SHADOW_A});
    // a backdrop marks its pixels for the line pass (cottage.js LINE_FRAG): 0.5, or 0.25 where its outline is baked in
    outColour = vec4(col, uMark > 0.5 ? (outline > 0.5 ? 0.25 : 0.5) : 1.0);
    gl_FragDepth = clamp((uCamC - c - uNear) / (uFar - uNear), 0.0, 1.0);
  }`;

/** One batch of picture quads (rects on one atlas): one draw. */
class Layer {
  constructor(owner, texture, rects, bytes) {
    const n = rects.length, pos = new Float32Array(n * 12), rect = new Float32Array(n * 16), atlas = new Float32Array(n * 12), depth = new Float32Array(n * 8), index = [];
    rects.forEach((r, i) => {
      [[0, 0], [1, 0], [1, 1], [0, 1]].forEach(([x, y], k) => {
        pos.set([x, y, 0], (i * 4 + k) * 3); rect.set([r.x0, r.y0, r.w, r.h], (i * 4 + k) * 4); atlas.set([r.ax, r.ay, r.group || 0], (i * 4 + k) * 3); depth.set([r.c0, r.span], (i * 4 + k) * 2);
      });
      index.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3);
    });
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3)); g.setAttribute("aRect", new THREE.BufferAttribute(rect, 4)); g.setAttribute("aAtlas", new THREE.BufferAttribute(atlas, 3)); g.setAttribute("aDepth", new THREE.BufferAttribute(depth, 2));
    g.setIndex(index);
    this.mesh = new THREE.Mesh(g, owner.materialFor(texture));
    this.mesh.frustumCulled = false; this.mesh.visible = false;
    this.texture = texture; this.bytes = bytes; this.geometryBytes = pos.byteLength + rect.byteLength + atlas.byteLength + depth.byteLength + index.length * 2;
    this.triangles = n * 2;
    owner.c.scene.add(this.mesh);
  }
  dispose() { this.mesh.parent?.remove(this.mesh); this.mesh.geometry.dispose(); this.mesh.material.dispose(); this.texture?.dispose(); }
}

/**
 * The impostors of a level, drawn at rest. `mode`: "pieces" (A: every still piece a picture on one atlas, the ground and
 * walls stay meshes), "backdrop" (B: the whole still level one picture), "hybrid" (B out to Room, meshes from Close in).
 * The meshes stay loaded: they are drawn mid-glide, and while a picture is still on its way.
 */
export class Impostors {
  constructor(c, manifest, mode, { base, glsl, glowCount, keep = 0 } = {}) {
    Object.assign(this, { c, m: manifest, mode, base, glsl, glowCount, keep });
    this.layers = new Map();       // key -> { layer, used } | { loading: Promise }
    this.fetched = 0; this.loads = 0; this.active = false; this.frame = 0;
    const P = manifest.palette;
    const pal = new Uint8Array(1024 * 2 * 4);
    P.colours.forEach(([r, g, b, flags, haze, shade], i) => { pal.set([r, g, b, flags], (i + 1) * 4); pal.set([haze, shade, 0, 255], (1024 + i + 1) * 4); });
    const nor = new Float32Array(1024 * 4);   // (floats: a flat face lit right at a band's edge must not be moved across it)
    P.normals.forEach((v, i) => nor.set([v[0] * 0.5 + 0.5, v[1] * 0.5 + 0.5, v[2] * 0.5 + 0.5, 1], i * 4));
    this.pal = dataTexture(pal, 1024, 2); this.nor = dataTexture(nor, 1024, 1);
    this.uniforms = { ...c.uniforms, uPal: { value: this.pal }, uNor: { value: this.nor }, uEdge: { value: new THREE.Vector2() }, uRes: { value: new THREE.Vector2(1, 1) }, uPpm: { value: 16 }, uBakePpm: { value: 16 },
      uRight: { value: new THREE.Vector3() }, uUp: { value: new THREE.Vector3() }, uFrom: { value: new THREE.Vector3() }, uCamC: { value: 0 }, uNear: { value: 0 }, uFar: { value: 1 }, uMark: { value: mode === "pieces" ? 0 : 1 } };
    // the tiles of a backdrop share one atlas on the graphics card, big enough for the screen and a ring of tiles round it
    this.cache = null;
  }

  hide() {
    for (const [, x] of this.layers) for (const l of x.layers || []) l.mesh.visible = false;
    if (this.cache?.layer) this.cache.layer.mesh.visible = false;
  }

  materialFor(texture) {
    return new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: fragOf(this.glsl, this.glowCount), uniforms: { ...this.uniforms, uAtlas: { value: texture } } });
  }

  /** Is the camera at a rest the pictures were made for? */
  restKey() {
    const c = this.c, cam = c.cam;
    if (cam.moving || (cam.angle !== undefined && Math.abs(cam.angle - Math.round(cam.angle)) > 1e-6)) return null;
    if (cam.ppm !== undefined && Math.abs(cam.ppm - Math.round(cam.ppm)) > 1e-6) return null;
    const ppm = Math.round(c.ppm), view = ((Math.round(cam.angle ?? c.state.view) % 4) + 4) % 4;
    if (!this.m.zooms.includes(ppm)) return null;
    if (this.mode === "hybrid" && ppm > (this.m.hybrid_to ?? 24)) return null;
    return { ppm, view };
  }

  /** Called by the page before each picture: picture or meshes. */
  prepare() {
    const c = this.c, rest = this.off ? null : this.restKey();   // (`off`: the meshes, to measure against)
    this.frame++;
    let layers = null;
    if (rest) layers = this.mode === "pieces" ? this.piecesAt(rest) : this.backdropAt(rest);
    const on = !!layers;
    this.active = on;
    this.hide();
    const meshesOn = !on;
    for (const m of [c.still, c.wood, c.ropes]) if (m) m.visible = meshesOn;
    for (const card of c.cards?.list || []) { card.hidden = !meshesOn; if (!meshesOn) card.walker.mesh.visible = false; }
    if (this.mode !== "pieces") { c.world.visible = meshesOn; c.shadows.visible = meshesOn; }
    if (!on) return false;
    const { from, right, up } = basis(rest.view), [w, h] = c.size, ppm = c.ppm;
    const centre = c.camera.position.clone().addScaledVector(from, -150);   // cottage.js frame(): the camera stands 150 m out
    const u = this.uniforms;
    u.uEdge.value.set(centre.dot(right) - w / (2 * ppm), centre.dot(up) - h / (2 * ppm));
    u.uRes.value.set(w, h); u.uPpm.value = ppm; u.uBakePpm.value = rest.ppm;
    u.uRight.value.copy(right); u.uUp.value.copy(up); u.uFrom.value.copy(from);
    u.uCamC.value = c.camera.position.dot(from); u.uNear.value = c.camera.near; u.uFar.value = c.camera.far;
    for (const layer of layers) layer.mesh.visible = true;
    return true;
  }

  // ---------- A: the pieces' atlas, a view and zoom at a time ----------
  piecesAt({ view, ppm }) {
    const key = `pieces/v${view}/${ppm}`, got = this.layers.get(key);
    if (got?.layers) { got.used = this.frame; return got.layers; }
    if (!got) this.load(key, async () => {
      const job = this.m.pieces[`v${view}/${ppm}`];
      if (!job) return [];
      const layers = [];
      for (let p = 0; p < job.pages.length; p++) {
        const { data, w, h, fetched } = await loadPicture(`${this.base}/pieces/v${view}-${ppm}/page${p}.png`);
        this.fetched += fetched;
        const rects = job.rects.filter((r) => r[4] === p).map(([x0, y0, w, h, , ax, ay, group, , c0, span]) => ({ x0, y0, w, h, ax, ay, group, c0, span }));
        layers.push(new Layer(this, dataTexture(data, w, h), rects, w * h * 4));
      }
      return layers;
    });
    return null;
  }

  // ---------- B: the backdrop's tiles under the screen (and a ring round it), on one shared atlas ----------
  backdropAt({ view, ppm }) {
    const peelKey = (this.m.peels[view] || []).findIndex((list) => list.includes(this.c.state.peel));
    const job = this.m.backdrop[`v${view}/p${peelKey}/${ppm}`];
    if (!job) return null;
    const u = this.uniforms, c = this.c, [w, h] = c.size, { from, right, up } = basis(view);
    const centre = c.camera.position.clone().addScaledVector(from, -150);
    const gx0 = Math.floor((centre.dot(right) - w / (2 * ppm)) * ppm), gy0 = Math.floor((centre.dot(up) - h / (2 * ppm)) * ppm);
    const tiles = new Map(job.tiles.map((t) => [`${t[0]}_${t[1]}`, t]));
    const want = [];
    for (let ty = Math.floor(gy0 / TILE) - this.keep; ty <= Math.floor((gy0 + h) / TILE) + this.keep; ty++)
      for (let tx = Math.floor(gx0 / TILE) - this.keep; tx <= Math.floor((gx0 + w) / TILE) + this.keep; tx++) if (tiles.has(`${tx}_${ty}`)) want.push([tx, ty]);
    const cols = Math.ceil(w / TILE) + 1 + 2 * this.keep, rows = Math.ceil(h / TILE) + 1 + 2 * this.keep;
    if (!this.cache || this.cache.cols < cols || this.cache.rows < rows) this.makeCache(Math.max(cols, this.cache?.cols || 0), Math.max(rows, this.cache?.rows || 0));
    const C = this.cache, set = `v${view}/p${peelKey}/${ppm}`;
    if (C.set !== set) { C.set = set; C.slots.clear(); }
    let missing = 0;
    for (const [tx, ty] of want) {
      const k = `${tx}_${ty}`;
      if (C.failed.has(`${set}/${k}`)) return null;
      if (C.slots.has(k)) { C.slots.get(k).used = this.frame; continue; }
      missing++;
      this.loadTile(set, view, peelKey, ppm, tx, ty);
    }
    // the tiles on screen must all be there, or the meshes are drawn this time
    const onScreen = want.filter(([tx, ty]) => tx * TILE < gx0 + w && (tx + 1) * TILE > gx0 && ty * TILE < gy0 + h && (ty + 1) * TILE > gy0);
    if (onScreen.some(([tx, ty]) => !C.slots.has(`${tx}_${ty}`))) return null;
    const shown = onScreen.map(([tx, ty]) => `${tx}_${ty}`).join(",");
    if (C.dirty || C.shown !== shown) {
      const rects = onScreen.map(([tx, ty]) => { const s = C.slots.get(`${tx}_${ty}`), t = tiles.get(`${tx}_${ty}`); return { x0: tx * TILE, y0: ty * TILE, w: TILE, h: TILE, ax: s.x * TILE, ay: s.y * TILE, group: 0, c0: t[3], span: t[4] }; });
      if (C.layer) { C.layer.mesh.parent?.remove(C.layer.mesh); C.layer.mesh.geometry.dispose(); }
      C.layer = new Layer(this, C.texture, rects, 0);
      C.layer.mesh.material.dispose(); C.layer.mesh.material = C.material;
      C.dirty = false; C.shown = shown;
    }
    void missing;
    return [C.layer];
  }

  makeCache(cols, rows) {
    if (this.cache) { this.cache.texture.dispose(); this.cache.material.dispose(); if (this.cache.layer) { this.cache.layer.mesh.parent?.remove(this.cache.layer.mesh); this.cache.layer.mesh.geometry.dispose(); } }
    const texture = new THREE.DataTexture(new Uint8Array(cols * TILE * rows * TILE * 4), cols * TILE, rows * TILE, THREE.RGBAFormat, THREE.UnsignedByteType);
    texture.flipY = false; texture.magFilter = texture.minFilter = THREE.NearestFilter; texture.generateMipmaps = false; texture.colorSpace = THREE.NoColorSpace; texture.needsUpdate = true;
    this.cache = { cols, rows, texture, material: this.materialFor(texture), slots: new Map(), set: null, dirty: true, layer: null, pending: new Set(), failed: new Set() };
    this.c.renderer.initTexture(texture);
  }

  loadTile(set, view, peelKey, ppm, tx, ty) {
    const C = this.cache, k = `${set}/${tx}_${ty}`;
    if (C.pending.has(k)) return;
    C.pending.add(k);
    this.loads++;
    loadPicture(`${this.base}/backdrop/v${view}-p${peelKey}-${ppm}/${tx}_${ty}.png`).then(({ data, fetched }) => {
      C.pending.delete(k);
      this.fetched += fetched;
      if (this.cache !== C || C.set !== set) return;
      // a free slot, or the one used longest ago
      let slot = null;
      const taken = new Set([...C.slots.values()].map((s) => s.y * C.cols + s.x));
      for (let i = 0; i < C.cols * C.rows && !slot; i++) if (!taken.has(i)) slot = { x: i % C.cols, y: Math.floor(i / C.cols) };
      if (!slot) { let old = null; for (const [key, s] of C.slots) if (!old || s.used < old[1].used) old = [key, s]; C.slots.delete(old[0]); slot = { x: old[1].x, y: old[1].y }; }
      slot.used = this.frame;
      C.slots.set(`${tx}_${ty}`, slot);
      const gl = this.c.renderer.getContext(), props = this.c.renderer.properties.get(C.texture);
      gl.bindTexture(gl.TEXTURE_2D, props.__webglTexture);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
      gl.texSubImage2D(gl.TEXTURE_2D, 0, slot.x * TILE, slot.y * TILE, TILE, TILE, gl.RGBA, gl.UNSIGNED_BYTE, data);
      this.c.renderer.resetState();
      C.dirty = true;
      this.c.invalidate();
    }).catch(() => { C.pending.delete(k); C.failed.add(k); });   // not baked (or not fetched): the meshes, and it is not asked for again
  }

  load(key, make) {
    const entry = { loading: true };
    this.layers.set(key, entry);
    this.loads++;
    make().then((layers) => {
      entry.layers = layers; entry.used = this.frame; delete entry.loading;
      // keep only this and the last `keep` sets: the rest go
      const sets = [...this.layers].filter(([, x]) => x.layers).sort((a, b) => b[1].used - a[1].used);
      for (const [k, x] of sets.slice(1 + this.keep)) { x.layers.forEach((l) => l.dispose()); this.layers.delete(k); }
      this.c.invalidate();
    }).catch((e) => { console.warn("impostors:", key, e); entry.failed = String(e); });
  }

  /** On the graphics card now: the atlases and the tile cache (and their quads). */
  bytes() {
    let tex = 0, geo = 0;
    for (const [, x] of this.layers) for (const l of x.layers || []) { tex += l.bytes; geo += l.geometryBytes; }
    if (this.cache) { tex += this.cache.cols * this.cache.rows * TILE * TILE * 4; geo += this.cache.layer?.geometryBytes || 0; }
    return { textures: tex + 1024 * 2 * 4 + 1024 * 16, geometry: geo };
  }

  triangles() { let t = 0; for (const [, x] of this.layers) for (const l of x.layers || []) if (l.mesh.visible) t += l.triangles; if (this.cache?.layer?.mesh.visible) t += this.cache.layer.triangles; return t; }

  dispose() { for (const [, x] of this.layers) for (const l of x.layers || []) l.dispose(); if (this.cache) { this.cache.texture.dispose(); this.cache.material.dispose(); this.cache.layer?.mesh.geometry.dispose(); } this.pal.dispose(); this.nor.dispose(); }
}

/** (debugging) What the bake sees at one grid pixel: its paint, facing and distance, and the palette's facing for it. */
export function probe(view, ppm, gx, gy, peel = "ground") {
  S.c.uniforms.uShow.value = showAt(S.c, view, peel, ppm);
  const raw = renderRect(view, ppm, { x0: gx - 8, y0: gy - 8, w: 17, h: 17 }), i = (8 * 17 + 8) * 4;
  const [p1, p2, p3] = raw.passes, nk = normalKey(p2, i);
  return { paint: Array.from(p1.slice(i, i + 4)), facing: octDecode(nk), haze: p2[i + 3], shade: raw.shade?.[i], there: p3[i + 3], palette: S.palette ? S.palette.normals[S.palette.normalOf.get(nk) ?? nearestNormal(nk)] : null };
}

// ======================================================================== the figures' sheets, made compact (C) ======

/**
 * A lit toon's packed sheet (gallery/cottage-sprites.js, 4 bytes a pixel, every size on one picture) as one compact
 * picture a size, 2 bytes a pixel: the colour (0 nothing, 1 + which of the sheet's colours, 64 more for the line) with
 * the facing's top bit as 128, and the facing's low byte: which of 512 facings (the sheet's own, found by k-means over every facing it holds, weighted by how often). Each
 * size's picture is only as wide as its frames. Returns the pictures (PNG, grey and alpha: the two bytes) and the meta.
 */
export async function compactFigure(image, meta) {
  const cv = document.createElement("canvas"); cv.width = image.width; cv.height = image.height;
  const ctx = cv.getContext("2d", { willReadFrequently: true }); ctx.drawImage(image, 0, 0);
  const px = ctx.getImageData(0, 0, cv.width, cv.height).data, W = cv.width;
  const columns = Math.max(...Object.values(meta.anims).map((a) => a.column + a.frames));
  // the facings it holds, and how often
  const seen = new Map();
  for (let i = 0; i < px.length; i += 4) if (px[i + 3] > 127) { const k = (px[i] << 8) | px[i + 1]; seen.set(k, (seen.get(k) || 0) + 1); }
  const pts = [...seen].map(([k, n]) => [((k >> 8) / 127.5) - 1, ((k & 255) / 127.5) - 1, n]).sort((a, b) => b[2] - a[2]);
  const N = 512;
  let centres = pts.slice(0, N).map((p) => [p[0], p[1]]);
  const nearest = (p) => { let best = 0, bd = Infinity; for (let i = 0; i < centres.length; i++) { const d = (centres[i][0] - p[0]) ** 2 + (centres[i][1] - p[1]) ** 2; if (d < bd) { bd = d; best = i; } } return best; };
  if (pts.length > N) for (let it = 0; it < 8; it++) {
    const sum = centres.map(() => [0, 0, 0]);
    for (const p of pts) { const k = nearest(p); sum[k][0] += p[0] * p[2]; sum[k][1] += p[1] * p[2]; sum[k][2] += p[2]; }
    centres = centres.map((c, i) => (sum[i][2] ? [sum[i][0] / sum[i][2], sum[i][1] / sum[i][2]] : c));
  }
  const codeOf = new Map(pts.map((p) => [((Math.round((p[0] + 1) * 127.5)) << 8) | Math.round((p[1] + 1) * 127.5), nearest(p)]));
  let err = 0, errN = 0;
  for (const p of pts) { const c = centres[nearest(p)]; err += Math.hypot(c[0] - p[0], c[1] - p[1]) * p[2]; errN += p[2]; }
  const files = [], sizes = {};
  for (const [ppm, s] of Object.entries(meta.sizes)) {
    const [w, h] = s.cell, sw = columns * w, sh = 2 * h, out = new Uint8Array(sw * sh * 2);
    for (let y = 0; y < sh; y++) for (let x = 0; x < sw; x++) {
      const i = ((s.y + y) * W + x) * 4;
      if (px[i + 3] < 128) continue;
      const o = (y * sw + x) * 2, which = px[i + 2], code = codeOf.get((px[i] << 8) | px[i + 1]);   // (which colour, 128 more for the line)
      out[o] = 1 + (which & 127) + (which > 127 ? 64 : 0) + (code >> 8) * 128; out[o + 1] = code & 255;
    }
    const png = await pngOf(out, sw, sh, 2);
    files.push({ ppm: Number(ppm), b64: b64(png) });
    sizes[ppm] = { w: sw, h: sh, bytes: sw * sh * 2, png_bytes: png.length };
  }
  return { files, compact: { sizes, normals: centres.map((c) => [+c[0].toFixed(4), +c[1].toFixed(4)]), facings_before: pts.length, mean_facing_error: +(err / errN).toFixed(4) } };
}
