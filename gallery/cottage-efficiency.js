// Efficiency: what each piece's triangles and texels buy on screen. Free; nothing here is drawn on the page itself.
//
//   scripts/cottage/efficiency.py opens a level, imports this module and calls measureLevel(cottage, options).
//
// For every zoom preset and every view it draws the whole level three times, at that zoom, on an off-screen canvas
// big enough to hold all of it (the camera has no perspective, so a piece's pixels at a zoom do not depend on where
// the screen is):
//   lit      as the game draws it: banded light, the shared line, mid-afternoon, the ground floor cut away
//   albedo   the same lit by a flat white light and no line: the colours the pieces are made of
//   ids      each piece in its own colour (its number), the authored world in one more, the sky in none
// and, for one of each kind (the one most seen in that view), it draws the piece on its own, and a box that stands
// where it stands, painted with the piece's own top and side colours (12 triangles), and the same box cut into three
// bands by height (each band its own average colour), and says how many of the piece's pixels the box gets wrong:
// the pixels the piece's triangles earn.
//
// Out come counts and colour histograms; the colour science (Lab, contrast, coherence) is done in Python.
import * as THREE from "three";
import { Geo } from "./cottage-build.js";

const DAY = 0.15;               // mid-afternoon: every level measured in the same light
const EARN_DE = 15;             // a pixel the box gets wrong: more than this apart in CIE Lab (a clearly different colour, not a step of the same one)
const TOP_COLOURS = 40;         // colours kept per kind and pass (the rest are counted as "other")

// ---------- colour ----------
const LIN = Array.from({ length: 256 }, (_, i) => { const v = i / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
const LABS = new Map();
function labOf(r, g, b) {
  const key = (r << 16) | (g << 8) | b;
  let got = LABS.get(key);
  if (got) return got;
  const R = LIN[r], G = LIN[g], B = LIN[b];
  const f = (t) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
  const fx = f((0.4124 * R + 0.3576 * G + 0.1805 * B) / 0.95047), fy = f(0.2126 * R + 0.7152 * G + 0.0722 * B), fz = f((0.0193 * R + 0.1192 * G + 0.9505 * B) / 1.08883);
  got = [116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)];
  LABS.set(key, got);
  return got;
}
const deltaE = (p, i, q, j) => { const a = labOf(p[i], p[i + 1], p[i + 2]), b = labOf(q[j], q[j + 1], q[j + 2]); return Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]); };
const differs = (p, q, i) => Math.abs(p[i] - q[i]) + Math.abs(p[i + 1] - q[i + 1]) + Math.abs(p[i + 2] - q[i + 2]) > 6;

// ---------- the id and solo materials, made from the batch's own vertex shader ----------
// (so whatever moves a point, puts it away for a cutaway or sways it in a loop, does the same here)
function patchVertex(source, tail) {
  const end = source.lastIndexOf("}");
  return "attribute vec3 aId;\nvarying vec3 vId;\nuniform float uSolo;\n" + source.slice(0, end) +
    `  vId = aId;\n  float myId = floor(aId.r * 255.0 + 0.5) + 256.0 * floor(aId.g * 255.0 + 0.5);\n  if (uSolo > 0.5 && abs(myId - uSolo) > 0.5) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);\n${tail}\n}`;
}
const ID_FRAG = "varying vec3 vId; void main() { gl_FragColor = vec4(vId, 1.0); }";
// how high each pixel is (metres: the whole part over 32, the fraction) and how much it faces up
const GEOM_FRAG = "varying vec3 vN; varying vec3 vW; void main() { float y = clamp(vW.y, 0.0, 31.99); gl_FragColor = vec4(fract(y), floor(y) / 32.0, normalize(vN).y * 0.5 + 0.5, 1.0); }";

function materialsFor(mesh, isWorld) {
  const m = mesh.material, all = { ...m.uniforms, uSolo: { value: 0 } };
  const vertex = patchVertex(m.vertexShader, isWorld ? "  vId = vec3(0.0, 0.0, 1.0);" : "");
  // a material that cuts holes (a lattice card) draws its own ids and heights, so the holes stay holes
  const own = m.userData?.passes;
  return {
    own: m,
    id: new THREE.ShaderMaterial({ vertexShader: vertex, fragmentShader: own ? m.fragmentShader : ID_FRAG, uniforms: all, defines: { ...m.defines, ...(own ? { OUT_ID: "" } : {}) }, side: m.side }),
    geom: new THREE.ShaderMaterial({ vertexShader: vertex, fragmentShader: own ? m.fragmentShader : GEOM_FRAG, uniforms: all, defines: { ...m.defines, ...(own ? { OUT_GEOM: "" } : {}) }, side: m.side }),
    solo: new THREE.ShaderMaterial({ vertexShader: vertex, fragmentShader: m.fragmentShader, uniforms: all, defines: { ...m.defines }, side: m.side }),
    all,
  };
}

function tagIds(mesh, spans, batch) {
  const count = mesh.geometry.attributes.position.count, ids = new Uint8Array(count * 3);
  spans.forEach((s, k) => {
    if (s.batch !== batch) return;
    const id = k + 1;
    for (let v = s.v0; v < s.v1; v++) { ids[v * 3] = id & 255; ids[v * 3 + 1] = id >> 8; }
  });
  mesh.geometry.setAttribute("aId", new THREE.BufferAttribute(ids, 3, true));
}

// ---------- a piece's box ----------
function boxesOf(meshes, spans) {
  return spans.map((span) => {
    if (span.box) return span.box;   // a card (gallery/cottage-cards.js) says where it stands
    const pos = meshes[span.batch].geometry.attributes.position.array, box = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
    for (let v = span.v0; v < span.v1; v++) for (let k = 0; k < 3; k++) { box[k] = Math.min(box[k], pos[v * 3 + k]); box[k + 3] = Math.max(box[k + 3], pos[v * 3 + k]); }
    return box;
  });
}

function proxyMesh(c, box, own, group, bands) {
  const g = new Geo(), [x0, y0, z0, x1, y1, z1] = box, data = [group, 0, 0, 0];
  if (!bands) g.box(x0, y0, z0, x1, y1, z1, { all: own.side, top: own.top, bottom: null }, data);
  else for (let k = 0; k < 3; k++) {
    const a = y0 + ((y1 - y0) * k) / 3, b = y0 + ((y1 - y0) * (k + 1)) / 3;
    g.box(x0, a, z0, x1, b, z1, { all: own.bands[k], top: k === 2 ? own.top : own.bands[k], bottom: null }, data);
  }
  const mesh = c.mesh(g, {});
  mesh.visible = false;
  return mesh;
}

// ---------- drawing at a size, and reading it back ----------
function setSize(c, w, h) { c.size = [w, h]; c.renderer.setSize(w, h, false); }

function readScreen(c) {
  const gl = c.renderer.getContext(), [w, h] = c.size, px = new Uint8Array(w * h * 4);
  gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
  return px;
}

/** The whole site's extent across and up the picture from a view, in metres from its middle. */
function siteExtent(c, view) {
  const { right, up } = c.viewAt(view), site = c.level.site, top = site.top ?? 5;
  const mid = new THREE.Vector3(site.w / 2, top / 2, site.d / 2);
  let r = 0, u = 0;
  for (const x of [0, site.w]) for (const y of [0, top]) for (const z of [0, site.d]) {
    const q = new THREE.Vector3(x, y, z).sub(mid);
    r = Math.max(r, Math.abs(q.dot(right))); u = Math.max(u, Math.abs(q.dot(up)));
  }
  return { r, u };
}

function boxExtent(c, view, b) {
  const { right, up } = c.viewAt(view), mid = new THREE.Vector3((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2);
  let r = 0, u = 0;
  for (const x of [b[0], b[3]]) for (const y of [b[1], b[4]]) for (const z of [b[2], b[5]]) {
    const q = new THREE.Vector3(x, y, z).sub(mid);
    r = Math.max(r, Math.abs(q.dot(right))); u = Math.max(u, Math.abs(q.dot(up)));
  }
  return { mid, r, u };
}

const breathe = () => new Promise((r) => setTimeout(r, 0));

/** A picture (RGBA, bottom row first, as read back) to a canvas, the right way up. */
function toCanvas(px, w, h) {
  const canvas = document.createElement("canvas"); canvas.width = w; canvas.height = h;
  const ctx = canvas.getContext("2d"), im = ctx.createImageData(w, h);
  for (let y = 0; y < h; y++) im.data.set(px.subarray((h - 1 - y) * w * 4, (h - y) * w * 4), y * w * 4);
  ctx.putImageData(im, 0, 0);
  return canvas;
}

// ---------- the measurement ----------
/**
 * options: views ([0, 1, 2, 3]), presets ([{ id, label, ppm }], the page's own), earned (true), pictures (preset ids
 * to keep a picture and a heat map of, view 0), sheet (preset ids for the earned contact sheet, view 0).
 */
export async function measureLevel(c, options = {}) {
  const views = options.views || [0, 1, 2, 3];
  const presets = options.presets;
  const pictures = new Set(options.pictures || ["board", "plan", "room"]);
  const sheetZooms = options.sheet || ["plan", "close"];
  const spans = c.spans || [];
  const meshes = { still: c.still, moving: c.moving, ...(c.wood ? { wood: c.wood } : {}), ...(c.ropes ? { lines: c.ropes } : {}) };
  const day = options.dusk ?? DAY;
  const cards = c.cards?.list || [];
  const piecesShown = (on) => { for (const m of Object.values(meshes)) m.visible = on; for (const card of cards) card.hidden = !on; };
  const keep = { state: { ...c.state }, cam: c.cam, walkers: c.walkers, size: c.size, light: c.light, dots: c.dots?.visible, shadows: c.shadows?.visible };
  const u = c.uniforms;
  c.state.live = false; c.state.sim = false; c.state.peel = "ground"; c.state.pan = [0, 0]; c.state.dusk = options.dusk ?? DAY; c.cam = {};
  c.walkers = [];               // the toons are not pieces: they are left out of the pictures
  const sprites = (keep.walkers || []).flatMap((x) => [x.lit, x.flat]).filter(Boolean).map((w) => [w.mesh, w.mesh.visible]);
  for (const [mesh] of sprites) mesh.visible = false;
  const display = c.display.mode;
  if (c.dots) c.dots.visible = false;
  c.setDisplay("off");
  c.measuring = true;           // the page's own loop draws nothing while this runs
  const lookWas = c.wood?.userData.look();
  if (options.look && c.wood) c.wood.userData.setLook(options.look);   // the wood's look for the whole level (pinned pieces keep theirs)
  if (c.wood) c.wood.material.uniforms.uDitherScreen.value = options.ditherScreen ? 1 : 0;   // the old dither, held by the screen, to measure its crawl

  for (const [name, mesh] of Object.entries(meshes)) tagIds(mesh, spans, name);
  const worldIds = new Uint8Array(c.world.geometry.attributes.position.count * 3);
  c.world.geometry.setAttribute("aId", new THREE.BufferAttribute(worldIds, 3, true));
  const mats = { world: materialsFor(c.world, true) };
  for (const [name, mesh] of Object.entries(meshes)) mats[name] = materialsFor(mesh, false);
  // (the world is never a solo: it stays as the ground every piece is seen against)
  // a card draws its own id (its alpha cuts it), and stands for "a side" at its foot in the heights pass
  const cardMats = cards.map((card) => {
    const k = spans.indexOf(card.span) + 1, m = card.walker.mesh.material, uniforms = { ...m.uniforms, uIdCol: { value: new THREE.Vector3((k & 255) / 255, (k >> 8) / 255, 0) } };
    const frag = (out) => `uniform sampler2D uSheet; uniform vec3 uIdCol; varying vec2 vUv; void main() { vec4 t = texture2D(uSheet, vUv); if (t.a < 0.5 || t.b * 255.0 > 127.5) discard; gl_FragColor = ${out}; }`;   // (its baked line is not drawn: the line pass draws it)
    return { own: m, id: new THREE.ShaderMaterial({ vertexShader: m.vertexShader, fragmentShader: frag("vec4(uIdCol, 1.0)"), uniforms }),
      geom: new THREE.ShaderMaterial({ vertexShader: m.vertexShader, fragmentShader: frag("vec4(0.0, 0.0, 0.5, 1.0)"), uniforms }), span: k };
  });
  let soloId = 0;
  const use = (which) => {
    for (const [name, m] of Object.entries(mats)) (name === "world" ? c.world : meshes[name]).material = m[name === "world" && which === "solo" ? "own" : which];
    cards.forEach((card, i) => { card.walker.mesh.material = cardMats[i][which === "id" || which === "geom" ? which : "own"]; card.hidden = which === "solo" ? cardMats[i].span !== soloId : false; });
  };
  const solo = (id) => { soloId = id; for (const m of Object.values(mats)) m.all.uSolo.value = id; cards.forEach((card, i) => { if (id) card.hidden = cardMats[i].span !== id; }); };
  const albedoLight = function () {
    keep.light.call(this, 0);
    u.uSunCol.value.set(0, 0, 0); u.uSkyCol.value.set(1, 1, 1); u.uGroundCol.value.set(1, 1, 1); u.uCount.value = 0;
  };
  const lightsCount = u.uCount.value;

  // what each piece costs to hold and to draw
  const bytesPerVertex = (mesh) => Object.entries(mesh.geometry.attributes).filter(([k]) => k !== "aId").reduce((s, [, a]) => s + a.array.BYTES_PER_ELEMENT * a.itemSize, 0);
  const indexBytes = (mesh) => mesh.geometry.index.array.BYTES_PER_ELEMENT;
  const pieceCost = spans.map((s) => {
    if (s.batch === "card") return { triangles: 2, vertices: 4, geometry_bytes: 4 * 12 + 12, texels: s.tile[0] * s.tile[1] };
    if (s.batch === "lines") return { triangles: 0, segments: (s.v1 - s.v0) / 2, vertices: s.v1 - s.v0, geometry_bytes: (s.v1 - s.v0) * bytesPerVertex(meshes.lines), texels: 0 };
    const mesh = meshes[s.batch];
    return { triangles: (s.i1 - s.i0) / 3, vertices: s.v1 - s.v0, geometry_bytes: (s.v1 - s.v0) * bytesPerVertex(mesh) + (s.i1 - s.i0) * indexBytes(mesh), texels: s.tile[0] * s.tile[1] };
  });
  const world = { triangles: c.world.userData.triangles, bytes: c.world.userData.bytes };
  const boxes = boxesOf(meshes, spans);
  const proxies = new Set();
  const dropProxy = (m) => { c.scene.remove(m); m.geometry.dispose(); m.material.dispose(); proxies.delete(m); };

  const out = { look: options.look || lookWas || null, level: c.level.id, name: c.level.name, site: c.level.site, day, views, presets, world, spans: spans.map((s, k) => ({ id: s.id, n: s.n, batch: s.batch, group: s.group, mesh: s.mesh, authored: s.authored, tile: s.tile, ...pieceCost[k] })), lod_from: c.level.site?.lod_from ?? 24, pairs: options.pairs || [],
    zooms: [], pictures: {}, sheet: null, budget: { triangles_drawn: c.last?.triangles, memory_mb: c.memory().total, calls: c.last?.calls, phone_picture: keep.size } };
  const sheetCells = [], pairCells = [];   // [kind, zoom, piece canvas, box canvas, earned]
  const started = performance.now();

  try {
    for (const preset of presets) {
      const zoom = { id: preset.id, label: preset.label, ppm: preset.ppm, views: [] };
      for (const view of views) {
        // ---- the whole level at this zoom, three ways ----
        const ext = siteExtent(c, view), W = 2 * Math.ceil(ext.r * preset.ppm) + 16, H = 2 * Math.ceil(ext.u * preset.ppm) + 16;
        setSize(c, W, H);
        Object.assign(c.state, { focus: "all", zoom: preset.ppm, view, pan: [0, 0], line: "all" });
        c.light = keep.light;
        c.draw();
        const lit = readScreen(c);
        const litCanvas = pictures.has(preset.id) && view === 0 ? toCanvas(lit, W, H) : null;
        c.state.line = "none"; c.light = albedoLight; c.draw(); u.uCount.value = lightsCount; c.light = keep.light;
        const albedo = readScreen(c);
        c.state.line = "all";
        // ids: drawn into a target of its own, on black
        use("id"); solo(0);
        const shadowsOn = c.shadows.visible; c.shadows.visible = false;
        const rt = new THREE.WebGLRenderTarget(W, H, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true });
        c.renderer.setRenderTarget(rt); c.renderer.setClearColor(0x000000, 1); c.renderer.clear(); c.renderer.render(c.scene, c.camera);
        const ids = new Uint8Array(W * H * 4); c.renderer.readRenderTargetPixels(rt, 0, 0, W, H, ids);
        use("geom"); c.renderer.clear(); c.renderer.render(c.scene, c.camera);
        const geom = new Uint8Array(W * H * 4); c.renderer.readRenderTargetPixels(rt, 0, 0, W, H, geom);
        c.renderer.setRenderTarget(null); rt.dispose();
        c.shadows.visible = shadowsOn; use("own");
        // ---- count ----
        const px = new Uint32Array(spans.length + 1), litHist = new Map(), albHist = new Map();
        // what each piece shows of itself, as made (albedo): its top (faces that look up), its sides, and three bands by height
        const seenCol = new Float64Array(spans.length * 20);
        let worldPx = 0, skyPx = 0;
        for (let i = 0; i < ids.length; i += 4) {
          if (ids[i + 2] > 127) { worldPx++; continue; }
          const id = ids[i] | (ids[i + 1] << 8);
          if (!id) { skyPx++; continue; }
          px[id]++;
          {
            const k = id - 1, b = boxes[k], y = Math.round((geom[i + 1] / 255) * 32) + geom[i] / 255, up = (geom[i + 2] / 255) * 2 - 1;
            const band = Math.min(2, Math.max(0, Math.floor(((y - b[1]) / Math.max(1e-6, b[4] - b[1])) * 3)));
            for (const slot of [up > 0.7 ? 0 : 1, 2 + band]) { const o = k * 20 + slot * 4; seenCol[o] += albedo[i]; seenCol[o + 1] += albedo[i + 1]; seenCol[o + 2] += albedo[i + 2]; seenCol[o + 3]++; }
          }
          const kind = spans[id - 1].id;
          let a = litHist.get(kind); if (!a) litHist.set(kind, (a = new Map()));
          const lk = (lit[i] << 16) | (lit[i + 1] << 8) | lit[i + 2]; a.set(lk, (a.get(lk) || 0) + 1);
          let b = albHist.get(kind); if (!b) albHist.set(kind, (b = new Map()));
          const ak = (albedo[i] << 16) | (albedo[i + 1] << 8) | albedo[i + 2]; b.set(ak, (b.get(ak) || 0) + 1);
        }
        const top = (m) => { const all = [...m].sort((x, y) => y[1] - x[1]); const kept = all.slice(0, TOP_COLOURS); return { colours: kept.map(([k, n]) => [k >> 16, (k >> 8) & 255, k & 255, n]), other: all.slice(TOP_COLOURS).reduce((s, x) => s + x[1], 0) }; };
        const v = { view, size: [W, H], world_px: worldPx, sky_px: skyPx, piece_px: [...px.slice(1)], lit: {}, albedo: {}, earned: {} };
        for (const [kind, m] of litHist) v.lit[kind] = top(m);
        for (const [kind, m] of albHist) v.albedo[kind] = top(m);
        // ---- the heat map: each piece by its triangles per pixel here ----
        if (litCanvas) {
          const heat = new Uint8Array(W * H * 4);
          for (let i = 0; i < ids.length; i += 4) {
            let col;
            if (ids[i + 2] > 127) { const g = (lit[i] + lit[i + 1] + lit[i + 2]) / 3; col = [g * 0.5 + 90, g * 0.5 + 90, g * 0.5 + 90]; }
            else {
              const id = ids[i] | (ids[i + 1] << 8);
              if (!id) col = [235, 235, 240];
              else {
                const tpp = pieceCost[id - 1].triangles / Math.max(1, px[id]);
                col = tpp < 0.25 ? [46, 160, 67] : tpp < 1 ? [222, 196, 40] : tpp < 4 ? [236, 120, 30] : [200, 40, 40];
              }
            }
            heat[i] = col[0]; heat[i + 1] = col[1]; heat[i + 2] = col[2]; heat[i + 3] = 255;
          }
          out.pictures[preset.id] = { lit: litCanvas.toDataURL("image/png"), heat: toCanvas(heat, W, H).toDataURL("image/png"), size: [W, H], ppm: preset.ppm };
        }
        // ---- what the triangles earn: each kind's most-seen piece against its box ----
        if (options.earned !== false) {
          const best = new Map();
          spans.forEach((s, k) => { if (px[k + 1] > 0 && (!best.has(s.id) || px[k + 1] > px[best.get(s.id) + 1])) best.set(s.id, k); });
          for (const [kind, k] of best) {
            const mean = (slot, fall) => { const o = k * 20 + slot * 4, n = seenCol[o + 3]; return n ? [seenCol[o] / n / 255, seenCol[o + 1] / n / 255, seenCol[o + 2] / n / 255] : fall; };
            const all = (() => { let r = 0, g = 0, b = 0, n = 0; for (const slot of [0, 1]) { const o = k * 20 + slot * 4; r += seenCol[o]; g += seenCol[o + 1]; b += seenCol[o + 2]; n += seenCol[o + 3]; } return [r / n / 255, g / n / 255, b / n / 255]; })();
            const mine = { top: mean(0, mean(1, all)), side: mean(1, mean(0, all)), bands: [2, 3, 4].map((slot) => mean(slot, all)) };
            const e = boxExtent(c, view, boxes[k]);
            const w = 2 * Math.ceil(e.r * preset.ppm) + 8, h = 2 * Math.ceil(e.u * preset.ppm) + 8;
            setSize(c, w, h);
            Object.assign(c.state, { focus: "free", free: [e.mid.x, e.mid.y, e.mid.z], zoom: preset.ppm, view, pan: [0, 0] });
            piecesShown(false);
            c.draw(); const back = readScreen(c);
            piecesShown(true); use("solo"); solo(k + 1);
            c.draw(); const piece = readScreen(c);
            use("own"); solo(0); piecesShown(false);
            const box = proxyMesh(c, boxes[k], mine, spans[k].group, false); proxies.add(box); box.visible = true; c.draw(); const boxed = readScreen(c); dropProxy(box);
            const bands = proxyMesh(c, boxes[k], mine, spans[k].group, true); proxies.add(bands); bands.visible = true; c.draw(); const banded = readScreen(c); dropProxy(bands);
            piecesShown(true);
            let seen = 0, union = 0, unionB = 0, wrong = 0, wrongB = 0, shape = 0;
            const diff = new Uint8Array(piece.length);
            for (let i = 0; i < piece.length; i += 4) {
              const isPiece = differs(piece, back, i);
              if (isPiece) seen++;
              const g = (back[i] + back[i + 1] + back[i + 2]) / 6 + 100; diff[i] = diff[i + 1] = diff[i + 2] = g; diff[i + 3] = 255;
              const isBox = differs(boxed, back, i);
              if (isPiece || isBox) { union++; diff[i] = 250; diff[i + 1] = diff[i + 2] = 235; if (deltaE(piece, i, boxed, i) > EARN_DE) { wrong++; if (isPiece !== isBox) shape++; diff[i] = 214; diff[i + 1] = 40; diff[i + 2] = 40; } }
              if (isPiece || differs(banded, back, i)) { unionB++; if (deltaE(piece, i, banded, i) > EARN_DE) wrongB++; }
            }
            v.earned[kind] = { span: k, crop: [w, h], seen, union, earned: union ? wrong / union : 0, shape: union ? shape / union : 0, paint: union ? (wrong - shape) / union : 0, union_bands: unionB, earned_bands: unionB ? wrongB / unionB : 0 };
            if (view === 0 && sheetZooms.includes(preset.id)) sheetCells.push([kind, preset.id, toCanvas(piece, w, h), toCanvas(boxed, w, h), v.earned[kind].earned, toCanvas(diff, w, h)]);
            await breathe();
          }
        }
        // ---- pairs: two builds of one piece side by side (a swap's near and far, a mesh and its card, TRELLIS and a recipe) ----
        v.pairs = {};
        for (const [a, b] of options.pairs || []) {
          const ka = spans.findIndex((s) => s.id === a), kb = spans.findIndex((s) => s.id === b);
          if (ka < 0 || kb < 0) continue;
          const ea = boxExtent(c, view, boxes[ka]), eb = boxExtent(c, view, boxes[kb]);
          const w = 2 * Math.ceil(Math.max(ea.r, eb.r) * preset.ppm) + 10, h = 2 * Math.ceil(Math.max(ea.u, eb.u) * preset.ppm) + 10;
          setSize(c, w, h);
          c.lodForce = [1, 1];   // both versions of a swapped piece drawn, whatever the zoom: the solo picks one
          const grab = (k, e) => {
            Object.assign(c.state, { focus: "free", free: [e.mid.x, e.mid.y, e.mid.z], zoom: preset.ppm, view, pan: [0, 0] });
            piecesShown(false); c.draw(); const back = readScreen(c);
            piecesShown(true); use("solo"); solo(k + 1); c.draw(); const shot = readScreen(c);
            use("own"); solo(0);
            return { back, shot };
          };
          const A = grab(ka, ea), B = grab(kb, eb);
          c.lodForce = null;
          // the two are drawn each at its own place, so a pixel of rounding may sit between them: the best of nine offsets
          let best = null;
          for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
            let union = 0, wrong = 0, inA = 0, inB = 0, edge = 0;
            for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
              const i = (y * w + x) * 4, j = ((y + dy) * w + (x + dx)) * 4;
              const pa = differs(A.shot, A.back, i), pb = differs(B.shot, B.back, j);
              if (pa) inA++; if (pb) inB++;
              if (!pa && !pb) continue;
              union++;
              const ca = pa ? A.shot : A.back, cb = pb ? B.shot : B.back;
              if (deltaE(ca, i, cb, j) > EARN_DE) { wrong++; if (pa !== pb) edge++; }
            }
            if (!best || (union && wrong / union < best.share)) best = { share: union ? wrong / union : 0, shape: union ? edge / union : 0, union, a_px: inA, b_px: inB, offset: [dx, dy] };
          }
          v.pairs[`${a}|${b}`] = best;
          if (view === 0 && ["plan", "room", "close", "macro"].includes(preset.id)) pairCells.push([`${a}|${b}`, preset.id, toCanvas(A.shot, w, h), toCanvas(B.shot, w, h), best.share]);
          await breathe();
        }
        // ---- crawl: the camera moved one game pixel; a piece that holds still on itself changes nowhere (a screen-anchored dither does) ----
        v.crawl = {};
        for (const kind of options.crawl || []) {
          const k = spans.findIndex((s) => s.id === kind);
          if (k < 0 || !px[k + 1]) continue;
          const e = boxExtent(c, view, boxes[k]), w = 2 * Math.ceil(e.r * preset.ppm) + 10, h = 2 * Math.ceil(e.u * preset.ppm) + 10;
          setSize(c, w, h);
          const { right } = c.viewAt(view);
          const shot = (dx) => {
            Object.assign(c.state, { focus: "free", free: [e.mid.x + right.x * dx / preset.ppm, e.mid.y, e.mid.z + right.z * dx / preset.ppm], zoom: preset.ppm, view, pan: [0, 0] });
            piecesShown(true); use("solo"); solo(k + 1); c.draw(); const got = readScreen(c); use("own"); solo(0);
            piecesShown(false); c.draw(); const back = readScreen(c); piecesShown(true);
            return { got, back };
          };
          const A = shot(0), B = shot(1);
          let mask = 0, moved = 0;
          for (let y = 0; y < h; y++) for (let x = 1; x < w - 1; x++) {
            const i = (y * w + x) * 4, j = (y * w + x - 1) * 4;   // what was at x is at x - 1 now
            const pa = differs(A.got, A.back, i), pb = differs(B.got, B.back, j);
            if (!pa && !pb) continue;
            mask++;
            if (pa !== pb || deltaE(A.got, i, B.got, j) > EARN_DE) moved++;
          }
          v.crawl[kind] = { share: mask ? moved / mask : 0, px: mask };
          await breathe();
        }
        zoom.views.push(v);
        await breathe();
      }
      out.zooms.push(zoom);
    }
    out.sheet = sheetCells.length ? contactSheet(sheetCells, sheetZooms) : null;
    out.pairs_sheet = pairCells.length ? pairSheet(pairCells) : null;
  } finally {
    for (const m of [...proxies]) dropProxy(m);
    use("own");
    for (const m of Object.values(mats)) { m.id.dispose(); m.geom.dispose(); m.solo.dispose(); }
    cards.forEach((card, i) => { card.walker.mesh.material = cardMats[i].own; card.hidden = false; cardMats[i].id.dispose(); cardMats[i].geom.dispose(); });
    c.lodForce = null;
    c.light = keep.light; c.walkers = keep.walkers; c.cam = keep.cam;
    for (const [mesh, on] of sprites) mesh.visible = on;
    c.setDisplay(display);
    if (lookWas) c.wood.userData.setLook(lookWas);
    if (c.dots) c.dots.visible = keep.dots;
    Object.assign(c.state, keep.state);
    c.measuring = false;
    c.resize();
    c.draw();
  }
  out.seconds = (performance.now() - started) / 1000;
  return out;
}

/** Each pair side by side at each zoom (view 0), blown up with square pixels, with the share of pixels that differ. */
function pairSheet(cells) {
  const pairs = [...new Set(cells.map((x) => x[0]))], zooms = ["plan", "room", "close", "macro"], CELL = 120, LABEL = 210;
  const canvas = document.createElement("canvas"); canvas.width = LABEL + zooms.length * 2 * CELL; canvas.height = 28 + pairs.length * (CELL + 8);
  const ctx = canvas.getContext("2d"); ctx.imageSmoothingEnabled = false;
  ctx.fillStyle = "#f4f1ea"; ctx.fillRect(0, 0, canvas.width, canvas.height); ctx.fillStyle = "#333"; ctx.font = "12px sans-serif";
  zooms.forEach((z, j) => ctx.fillText(`${z}: first | second`, LABEL + j * 2 * CELL + 4, 18));
  pairs.forEach((pair, n) => {
    const y0 = 28 + n * (CELL + 8), [a, b] = pair.split("|");
    ctx.fillStyle = "#333"; ctx.fillText(a.slice(0, 30), 4, y0 + 16); ctx.fillText("vs " + b.slice(0, 27), 4, y0 + 32);
    zooms.forEach((z, j) => {
      const cell = cells.find((x) => x[0] === pair && x[1] === z);
      if (!cell) return;
      ctx.fillText(`${z}: ${Math.round(cell[4] * 100)}% differ`, 4, y0 + 52 + j * 15);
      [cell[2], cell[3]].forEach((im, q) => {
        const k = Math.max(1, Math.floor(Math.min(CELL / im.width, CELL / im.height)));
        const w = Math.min(CELL, im.width * k), h = Math.min(CELL, im.height * k);
        ctx.drawImage(im, 0, 0, Math.min(im.width, CELL / k), Math.min(im.height, CELL / k), LABEL + (j * 2 + q) * CELL + (CELL - w) / 2, y0 + (CELL - h) / 2, w, h);
      });
    });
  });
  return canvas.toDataURL("image/png");
}

/** Each kind's piece beside its 12-triangle box, at the sheet's zooms, blown up with square pixels. */
function contactSheet(cells, zooms) {
  const kinds = [...new Set(cells.map((x) => x[0]))], CELL = 112, LABEL = 150, cols = 2;
  const perRow = LABEL + zooms.length * 3 * CELL, rows = Math.ceil(kinds.length / cols);
  const canvas = document.createElement("canvas"); canvas.width = perRow * cols; canvas.height = 28 + rows * (CELL + 6);
  const ctx = canvas.getContext("2d"); ctx.imageSmoothingEnabled = false;
  ctx.fillStyle = "#f4f1ea"; ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = "#333"; ctx.font = "12px sans-serif";
  for (let c = 0; c < cols; c++) zooms.forEach((z, j) => { ctx.fillText(`${z}: piece | box | red: the box is wrong`, c * perRow + LABEL + j * 3 * CELL + 4, 18); });
  kinds.forEach((kind, n) => {
    const x0 = (n % cols) * perRow, y0 = 28 + Math.floor(n / cols) * (CELL + 6);
    ctx.fillStyle = "#333"; ctx.fillText(kind.slice(0, 22), x0 + 4, y0 + 16);
    zooms.forEach((z, j) => {
      const cell = cells.find((x) => x[0] === kind && x[1] === z);
      if (!cell) return;
      ctx.fillText(`${z} earns ${Math.round(cell[4] * 100)}%`, x0 + 4, y0 + 34 + j * 16);
      [cell[2], cell[3], cell[5]].forEach((im, q) => {
        const k = Math.max(1, Math.floor(Math.min(CELL / im.width, CELL / im.height)));
        const cx = x0 + LABEL + (j * 3 + q) * CELL, w = Math.min(CELL, im.width * k), h = Math.min(CELL, im.height * k);
        ctx.drawImage(im, 0, 0, Math.min(im.width, CELL / k), Math.min(im.height, CELL / k), cx + (CELL - w) / 2, y0 + (CELL - h) / 2, w, h);
      });
    });
  });
  return canvas.toDataURL("image/png");
}
