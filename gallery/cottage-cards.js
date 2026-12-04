// Cards: a 3D piece baked into a flat picture, drawn as one quad where the piece stands, lit by the room as the toons
// are (gallery/cottage-sprites.js). The carpentry studio's paint shop (carpentry/STUDIO.md, round two) asks whether that
// beats the mesh.
//
//   bakeCard   pictures a cleaned mesh from the game's own fixed camera, from the four corners, at every size the
//              toons are pictured at: per pixel, which way it faces and which of its few colours it is (its wood first
//              moved onto its species' ramp, as the page does for the mesh), with a one-pixel line. The same packed
//              sheet as a lit toon, so the toon's Walker draws it
//   CardSet    the cards of a level: one Walker (one draw) each, the corner chosen by the view and the piece's turn,
//              the size by the zoom (a whole number of picture pixels to each card pixel past its largest)
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { Walker, LIT_SIZES } from "./cottage-sprites.js";
import { WoodGeo, joineryPiece, loadWood, remapToSpecies } from "./cottage-wood.js";

const ELEVATION = 30 * Math.PI / 180;

/** The four corners the camera stands at, as cottage.js's viewAt has them: 0 from the south-east, then south-west, north-west, north-east. */
function corner(k) {
  const a = (45 + 90 * k) * Math.PI / 180;
  return new THREE.Vector3(Math.cos(a) * Math.cos(ELEVATION), Math.sin(ELEVATION), Math.sin(a) * Math.cos(ELEVATION));
}

/**
 * url: the cleaned mesh (cottage/meshes/<name>.glb); id; fit: [w, d, h] the kind's size in metres (fitted by its two
 * biggest measures, as the page fits a mesh); species: its wood (cottage/wood.json), or null; views: 4 (or 2: the
 * south-east and south-west only, the others drawn from them); sizes: pixels a metre; sample: render this many times
 * bigger each way and keep the colour most of each patch has.
 */
export async function bakeCard({ url, recipe = null, id, fit, species = null, views = 4, sizes = LIT_SIZES, sample = 4 }) {
  // a joinery recipe may be baked instead of a mesh (round four: a tray of cups as one card far off): its boards in their
  // flat tones, as the wood batch draws them at Plan
  const root = recipe ? await recipeObject(recipe) : (await new GLTFLoader().loadAsync(url)).scene, scene = new THREE.Scene();
  if (recipe) url = `recipe:${recipe.name}`;
  scene.add(root);
  root.updateMatrixWorld(true);
  const meshes = [];
  root.traverse((o) => { if (o.isMesh) meshes.push(o); });
  let ramp = null;
  if (species) { const lib = await loadWood(); ramp = lib.rows[lib.index[species]]; }
  for (const mesh of meshes) {
    let map = mesh.material.map || null;
    if (map && ramp) { const t = new THREE.CanvasTexture(remapToSpecies(map.image, ramp)); t.flipY = map.flipY; t.colorSpace = map.colorSpace; map = t; }
    if (map) { map.magFilter = map.minFilter = THREE.NearestFilter; map.generateMipmaps = false; }
    mesh.userData.paint = new THREE.MeshBasicMaterial({ map, color: map ? 0xffffff : mesh.material.color || 0xffffff, vertexColors: !!mesh.material.vertexColors, side: THREE.DoubleSide });
    mesh.userData.facing = new THREE.MeshNormalMaterial({ side: THREE.DoubleSide });
    mesh.frustumCulled = false;
  }
  // fitted as the page fits it: its two biggest measures to the kind's, standing on the floor, its middle at 0
  const box = new THREE.Box3().setFromObject(root), size = box.getSize(new THREE.Vector3());
  const ratios = [[fit[0], fit[0] / size.x], [fit[1], fit[1] / size.z], [fit[2], fit[2] / size.y]].sort((a, b) => b[0] - a[0]);
  // a recipe is baked at its own size, about its own origin (where its piece stands), so its card lands where its boards
  // would: not fitted to a box, which moves and stretches a cluster whose parts are not centred (the troll's table set)
  const f = recipe ? 1 : Math.min(ratios[0][1], ratios[1][1]);
  root.scale.setScalar(f);
  if (recipe) root.position.set(0, 0, 0);
  else root.position.set(-(box.min.x + box.max.x) / 2 * f, -box.min.y * f, -(box.min.z + box.max.z) / 2 * f);
  root.updateMatrixWorld(true);
  const W = recipe ? 2 * Math.max(-box.min.x, box.max.x) : size.x * f, D = recipe ? 2 * Math.max(-box.min.z, box.max.z) : size.z * f, H = recipe ? box.max.y : size.y * f;
  const reach = (W + D) * Math.SQRT1_2;   // across the picture, from any corner
  const renderer = new THREE.WebGLRenderer({ antialias: false, alpha: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1); renderer.setClearColor(0x000000, 0);
  const cell = (ppm) => { const w = Math.ceil(reach * ppm / 2) * 2 + 4, feet = Math.ceil(reach / 2 * Math.sin(ELEVATION) * ppm) + 2; return [w, Math.ceil((reach / 2 * Math.sin(ELEVATION) + H * Math.cos(ELEVATION)) * ppm) + feet + 2, feet]; };
  const sheetW = views * cell(sizes[0])[0], sheetH = sizes.reduce((s, ppm) => s + cell(ppm)[1], 0);
  const sheet = new Uint8ClampedArray(sheetW * sheetH * 4);
  const palette = [], numberOf = new Map();
  const counts = new Map();
  const meta = { format: "forge-sprite/2", id, source: url, card: true, lit: true, height_m: +H.toFixed(3), fit: [+W.toFixed(3), +D.toFixed(3), +H.toFixed(3)], elevation: 30,
    sheet: [sheetW, sheetH], views, dirs: ["front"], mirrored: false, anims: { idle: { column: 0, frames: views, seconds: 1 } }, sizes: {}, walk: { seconds: 1 }, sample,
    species, line: "one pixel, a darker shade of the paint beside it" };
  const cells = [];   // (filled in two passes: the colours first, then a palette of at most 32, then the sheet)
  let top = 0;
  for (const ppm of sizes) {
    const [w, h, feet] = cell(ppm), S = sample;
    renderer.setSize(w * S, h * S, false);
    meta.sizes[ppm] = { y: top, cell: [w, h], feet: [w / 2, feet] };
    const camera = new THREE.OrthographicCamera(-w / (2 * ppm), w / (2 * ppm), (h - feet) / ppm, -feet / ppm, 0.1, 100);
    const gl = renderer.getContext(), big = new Uint8Array(w * S * h * S * 4), bigN = new Uint8Array(w * S * h * S * 4);
    const corners = views === 2 ? [0, 2] : [0, 1, 2, 3];   // two: the front (south-east) and the back (north-west); the other two are their mirrors
    for (let k = 0; k < views; k++) {
      const from = corner(corners[k]);
      camera.position.copy(from).multiplyScalar(40); camera.up.set(0, 1, 0); camera.lookAt(0, 0, 0); camera.updateMatrixWorld();
      // the floor's middle is the card's feet: shift the picture so it lands on the feet pixel (a pure turn keeps it in the middle across)
      renderer.outputColorSpace = THREE.SRGBColorSpace;
      for (const m of meshes) m.material = m.userData.paint;
      renderer.render(scene, camera); gl.readPixels(0, 0, w * S, h * S, gl.RGBA, gl.UNSIGNED_BYTE, big);
      renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
      for (const m of meshes) m.material = m.userData.facing;
      renderer.render(scene, camera); gl.readPixels(0, 0, w * S, h * S, gl.RGBA, gl.UNSIGNED_BYTE, bigN);
      const key = new Int32Array(w * h).fill(-1), nx = new Float32Array(w * h), ny = new Float32Array(w * h);
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
        const votes = new Map(); let solid = 0, ax = 0, ay = 0, az = 0;
        for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) {
          const at = (((h - 1 - y) * S + j) * w * S + x * S + i) * 4;
          if (big[at + 3] < 128) continue;
          solid++;
          const c = (big[at] << 16) | (big[at + 1] << 8) | big[at + 2];
          votes.set(c, (votes.get(c) || 0) + 1);
          ax += bigN[at] / 127.5 - 1; ay += bigN[at + 1] / 127.5 - 1; az += bigN[at + 2] / 127.5 - 1;
        }
        if (solid * 2 < S * S) continue;   // a pixel mostly empty is empty: a thin thing is kept whole or dropped, never speckled
        let best = -1, most = 0;
        for (const [c, n] of votes) if (n > most) { most = n; best = c; }
        const len = Math.hypot(ax, ay, az) || 1;
        key[y * w + x] = best; nx[y * w + x] = ax / len; ny[y * w + x] = ay / len;
        counts.set(best, (counts.get(best) || 0) + 1);
      }
      cells.push({ ppm, k, w, h, top, key, nx, ny });
    }
    top += h;
  }
  renderer.dispose();
  // at most 32 colours (the shader's list): the most used, and every other moved to the nearest of them
  const ranked = [...counts].sort((a, b) => b[1] - a[1]).map(([c]) => c);
  const kept = ranked.slice(0, 32);
  const rgb = (c) => [(c >> 16) & 255, (c >> 8) & 255, c & 255];
  const nearest = (c) => { const [r, g, b] = rgb(c); let best = kept[0], d0 = Infinity; for (const k of kept) { const [r2, g2, b2] = rgb(k); const d = (r - r2) ** 2 + (g - g2) ** 2 + (b - b2) ** 2; if (d < d0) { d0 = d; best = k; } } return best; };
  const number = (c) => { if (!numberOf.has(c)) { const k = kept.includes(c) ? c : nearest(c); if (!numberOf.has(k)) { numberOf.set(k, palette.length); palette.push(k); } numberOf.set(c, numberOf.get(k)); } return numberOf.get(c); };
  for (const { k, w, h, top: y0, key, nx, ny } of cells) {
    const at4 = (x, y) => [[x - 1, y], [x + 1, y], [x, y - 1], [x, y + 1]].filter(([a, b]) => a >= 0 && b >= 0 && a < w && b < h).map(([a, b]) => b * w + a);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const i = y * w + x, to = ((y0 + y) * sheetW + k * w + x) * 4;
      let from = i, line = 0;
      if (key[i] < 0) { const beside = at4(x, y).find((j) => key[j] >= 0); if (beside === undefined) continue; from = beside; line = 128; }
      sheet[to] = Math.round((nx[from] + 1) * 127.5); sheet[to + 1] = Math.round((ny[from] + 1) * 127.5); sheet[to + 2] = number(key[from]) + line; sheet[to + 3] = 255;
    }
  }
  const canvas = document.createElement("canvas"); canvas.width = sheetW; canvas.height = sheetH;
  canvas.getContext("2d").putImageData(new ImageData(sheet, sheetW, sheetH), 0, 0);
  meta.colours = palette.length; meta.colours_before_merging = counts.size;
  meta.packed = "R, G: which way the pixel faces, across and up (towards the camera is worked out); B: which palette colour, 128 more for its line; A: there or not";
  meta.palette = palette.map((c) => "#" + c.toString(16).padStart(6, "0"));
  meta.memory_mb = +((sheetW * sheetH * 4) / 1e6).toFixed(3);
  meta.by_size_mb = Object.fromEntries(sizes.map((ppm) => [ppm, +((sheetW * meta.sizes[ppm].cell[1] * 4) / 1e6).toFixed(3)]));
  meta.frames = views;
  return { png: canvas.toDataURL("image/png"), meta };
}

/** A joinery recipe as a plain mesh: each part in its flat tone from its species' ramp (the end grain a step darker),
 *  the colours as seen turned to linear light, so the bake's sRGB output gives them back. */
async function recipeObject(recipe) {
  const lib = await loadWood(), wg = new WoodGeo(lib);
  joineryPiece(wg, recipe, { to: (q) => q, data: [0, 0, 0, 0], key: recipe.name });
  const a = wg.arrays(), n = wg.count, col = new Float32Array(n * 3);
  const linear = (v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
  for (let i = 0; i < n; i++) {
    const row = a.wood[i * 4], seed = a.wood[i * 4 + 1] / 255, end = a.local[i * 3 + 2] > 0.5 && a.wood[i * 4 + 3] !== 5;
    const tone = Math.max(0, 1 + Math.floor(seed * 2.999) - (end ? 1 : 0));
    const c = lib.rows[row][tone];
    for (let k = 0; k < 3; k++) col[i * 3 + k] = linear(c[k]);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(a.position, 3));
  g.setAttribute("normal", new THREE.BufferAttribute(new Float32Array(Array.from(a.normal, (v) => v / 127)), 3));
  g.setAttribute("color", new THREE.BufferAttribute(col, 3));
  g.setIndex(new THREE.BufferAttribute(a.index, 1));
  const mesh = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true }));
  const root = new THREE.Group(); root.add(mesh);
  return root;
}

/** The level's cards: one Walker each, shown where its piece stands. */
export class CardSet {
  constructor(cottage, room) { this.c = cottage; this.room = room; this.list = []; this.sheets = new Map(); }

  async add({ piece, place, fit, n }) {
    const id = piece.kind.card;
    if (!this.sheets.has(id)) {
      const meta = await fetch(`cottage/sprites/${id}.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
      const image = meta ? await new Promise((done) => { const im = new Image(); im.onload = () => done(im); im.onerror = () => done(null); im.src = `cottage/sprites/${id}.png`; }) : null;
      this.sheets.set(id, meta && image ? { meta, image } : null);
    }
    const sheet = this.sheets.get(id);
    if (!sheet) return;   // no sheet baked yet: nothing is drawn (the piece's span is still counted, at no pixels)
    const walker = new Walker(sheet.image, sheet.meta, { room: this.room });
    walker.uniforms.uOwn.value = 0;   // lit by the room alone, as the mesh beside it is
    this.c.scene.add(walker.mesh);
    const quarter = Math.round(place.turn / (Math.PI / 2));
    // its box in the world, for gallery/cottage-efficiency.js
    const turned = Math.abs(Math.sin(place.turn)) > 0.5, hw = ((turned ? fit.d : fit.w) * place.scale) / 2, hd = ((turned ? fit.w : fit.d) * place.scale) / 2;
    const box = [place.x - hw, place.y, place.z - hd, place.x + hw, place.y + fit.h * place.scale, place.z + hd];
    const span = { id: piece.id, n, group: place.group, batch: "card", card: id, v0: 0, v1: 0, i0: 0, i1: 0, mesh: null, tile: sheet.meta.sheet, authored: "card", box, sheet: id };
    this.c.spans.push(span);
    // a low, wide piece (a tray of cups) is drawn its own half-depth nearer the camera, so the floor or the counter it stands
    // on never cuts its near half away (round four); upright cards stand at their feet, as before
    this.list.push({ walker, place, quarter, span, sheet: id, views: sheet.meta.views || 4, ahead: piece.kind.card_ahead || 0 });
  }

  /** Each card at the size nearest the zoom (a whole number of picture pixels to each of its pixels past its largest), from the corner the camera stands at. */
  show() {
    const c = this.c, ppm = Math.round(c.ppm), view = ((Math.round(c.cam.angle ?? c.state.view) % 4) + 4) % 4;
    for (const card of this.list) {
      const sizes = card.walker.sizes;   // biggest first
      let size = sizes.find((s) => s === ppm), scale = 1;
      if (!size) { const s = sizes.find((z) => ppm > z && ppm % z === 0 && ppm / z <= 4); if (s) { size = s; scale = ppm / s; } else size = sizes.find((z) => z <= ppm) || sizes[sizes.length - 1]; }
      let k = (view + card.quarter + 4) % 4, flip = false;
      if (card.views === 2) { flip = k % 2 === 1; k = k < 2 ? 0 : 1; }   // two corners baked (front, back): the other two drawn as their mirrors
      card.walker.show({ pos: [card.place.x, card.place.y, card.place.z], anim: "idle", frame: k, front: true, flip, tint: [1, 1, 1], ppm: size, scale, res: c.size, view: c.view, line: false, ahead: card.ahead ? (2 * card.ahead) / (c.camera.far - c.camera.near) : 0 });   // the page's line pass draws its outline, as it does a mesh's (its own baked line would add a ring of pixels outside)
      card.walker.mesh.visible = !card.hidden && c.uniforms.uShow.value[card.place.group] !== 0;
    }
  }

  bytes() { return [...this.sheets.values()].reduce((s, x) => s + (x ? x.meta.sheet[0] * x.meta.sheet[1] * 4 : 0), 0); }

  dispose() { for (const card of this.list) card.walker.dispose(); }
}
