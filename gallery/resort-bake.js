// The resort: a rigged, walking figure pictured as a sheet of flat cards. Run once a figure by
// scripts/resort/bake_cards.py in a headless Chrome; the resort never loads the rig (except the one puppet on the
// capture stage, which is the point of that room).
//
// The dollhouse's sprites (cottage-sprites.js) are pictured from its one fixed camera. The resort's eye goes
// anywhere, so a figure is pictured from two sides, a little above eye level: from the front, a quarter turned, and
// from behind, a quarter turned. The page shows the front or the back as the figure faces towards or away from the
// eye, and the other two quarters are those in a mirror: a card that turns over like paper.
//
// What a sheet is: every frame the same size, in rows; one byte a pixel, the number of a colour in the figure's own
// short palette (0 nothing, 1 the paper edge round a figure, 2 the line inside it). The palette is in the .json, so
// a colourway is a palette, and a sheet costs a quarter of what a picture of the same size would.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1);
const QUARTER = 35 * Math.PI / 180, ABOVE = 12 * Math.PI / 180;

// Turn a bone about an axis of the room (not its own), where it stands (as cottage-sprites.js does).
function turn(bones, name, axis, degrees) {
  const bone = bones[name];
  if (!bone || !degrees) return;
  bone.parent.updateWorldMatrix(true, false);
  const parent = bone.parent.getWorldQuaternion(new THREE.Quaternion());
  const world = parent.clone().multiply(bone.quaternion);
  bone.quaternion.copy(parent.invert().multiply(new THREE.Quaternion().setFromAxisAngle(axis, degrees * Math.PI / 180).multiply(world)));
  bone.updateWorldMatrix(false, true);
}

// An arm from the T-pose: let down by `down` degrees, swung forward by `fwd`, the elbow bent by `bend`, swung across by `across`.
function arm(b, side, down, fwd = 0, bend = 0, across = 0) {
  const s = side === "l" ? 1 : -1;
  turn(b, "upper_arm_" + side, Z, -s * down);
  turn(b, "upper_arm_" + side, X, -fwd);
  turn(b, "upper_arm_" + side, Y, -s * across);
  turn(b, "forearm_" + side, X, -bend);
}
const wave = (k, n) => Math.sin((k / n) * Math.PI * 2);

// The poses the pipeline's walk does not give, built from the T-pose by turning bones. The figure faces +Z, its left is +X.
// name: [frames, seconds for the loop, (bones, frame, frames) => void, uses the walk clip]
export const POSES = {
  walk: [8, 0, null, true],
  run: [8, 0, (b) => { turn(b, "spine", X, 7); turn(b, "forearm_l", X, -70); turn(b, "forearm_r", X, -70); }, true],
  carry: [8, 0, (b, k, n, rest) => { rest("upper_arm_l", "upper_arm_r", "forearm_l", "forearm_r", "shoulder_l", "shoulder_r"); arm(b, "l", 72, 52, 38, 14); arm(b, "r", 72, 52, 38, 14); }, true],
  idle: [2, 2.6, (b, k) => { arm(b, "l", 74); arm(b, "r", 74); if (k) { turn(b, "chest", X, 2.5); turn(b, "head", X, 2.5); } }],
  jump: [2, 0.5, (b, k) => {
    if (!k) { arm(b, "l", -38); arm(b, "r", -38); turn(b, "thigh_l", X, -42); turn(b, "shin_l", X, 62); turn(b, "thigh_r", X, -18); turn(b, "shin_r", X, 30); turn(b, "chest", X, -4); }
    else { arm(b, "l", 8, 10); arm(b, "r", 8, 10); turn(b, "thigh_l", X, -10); turn(b, "thigh_r", X, 12); turn(b, "shin_r", X, 14); turn(b, "chest", X, 6); }
  }],
  sit: [1, 1, (b) => { turn(b, "thigh_l", X, -84); turn(b, "thigh_r", X, -84); turn(b, "shin_l", X, 84); turn(b, "shin_r", X, 84); arm(b, "l", 66, 10, 50); arm(b, "r", 66, 10, 50); }],
  hand: [2, 0.9, (b, k) => { arm(b, "l", 72, 78 + k * 6, 6, 12); arm(b, "r", 72, 78 + k * 6, 6, 12); turn(b, "chest", X, 5 + k * 5); }],
  wave: [4, 1.0, (b, k, n) => { arm(b, "l", 74); arm(b, "r", -46, 6, 0); turn(b, "forearm_r", Z, 52 + 26 * wave(k, n)); turn(b, "head", Z, -5); }],
  point: [2, 1.4, (b, k) => { arm(b, "l", 74); arm(b, "r", 72, 84 + k * 5, 4); turn(b, "chest", X, 4); }],
  pose: [4, 1.6, (b, k, n) => { arm(b, "l", -30 - 18 * wave(k, n), 8, 12); arm(b, "r", 40 + 18 * wave(k, n), 30, 20); turn(b, "chest", Z, 6 * wave(k, n)); turn(b, "thigh_l", X, -16 - 10 * wave(k, n)); turn(b, "shin_l", X, 26 + 12 * wave(k, n)); }],
  // at an easel: the brush hand up and down the canvas, the other hand out with the palette
  paint: [4, 1.5, (b, k, n) => { arm(b, "r", 72, 82 + 20 * wave(k, n), 16 + 10 * wave(k + 1, n)); arm(b, "l", 72, 26, 62, -8); turn(b, "head", X, -4 - 5 * wave(k, n)); turn(b, "chest", X, 3); }],
  // over a bench: both hands pressing clay, one then the other
  sculpt: [4, 1.3, (b, k, n) => { arm(b, "l", 72, 52 + 14 * wave(k, n), 40 - 12 * wave(k, n), 16); arm(b, "r", 72, 52 - 14 * wave(k, n), 40 + 12 * wave(k, n), 16); turn(b, "chest", X, 12); turn(b, "head", X, 10); }],
  // over a bench: one hand steadies the piece, the other strokes across it
  finish: [4, 1.2, (b, k, n) => { arm(b, "l", 72, 48, 34, 10); arm(b, "r", 72, 62, 24, 4 + 26 * wave(k, n)); turn(b, "chest", X, 9); turn(b, "head", X, 9); turn(b, "chest", Y, 5 * wave(k, n)); }],
  // small work held up close: both hands together, turning
  fit: [4, 1.4, (b, k, n) => { arm(b, "l", 72, 44, 80, 22 + 6 * wave(k, n)); arm(b, "r", 72, 44, 80, 22 - 6 * wave(k, n)); turn(b, "head", X, 12); turn(b, "chest", X, 5); }],
  // bent over a table, drawing
  draw: [4, 1.1, (b, k, n) => { arm(b, "l", 72, 40, 58, 6); arm(b, "r", 72, 50 + 6 * wave(k, n), 52 - 8 * wave(k + 1, n), 12 + 6 * wave(k, n)); turn(b, "chest", X, 17); turn(b, "head", X, 12); }],
  // filing: up to a high drawer, down to a low one
  file: [4, 2.4, (b, k) => {
    if (k < 2) { arm(b, "l", 74, 10, 10); arm(b, "r", 72, 118 + k * 8, 8); turn(b, "head", X, -12); }
    else { arm(b, "l", 72, 40, 30, 8); arm(b, "r", 72, 52 + (k - 2) * 8, 20, 8); turn(b, "chest", X, 14); turn(b, "head", X, 10); }
  }],
};

function kmeans(points, k, rounds = 14) {
  // points: Float32Array of r, g, b; returns k centres
  const n = points.length / 3;
  let centres = Array.from({ length: k }, (_, i) => { const at = Math.floor(((i + 0.5) / k) * n) * 3; return [points[at], points[at + 1], points[at + 2]]; });
  for (let round = 0; round < rounds; round++) {
    const sums = centres.map(() => [0, 0, 0, 0]);
    for (let i = 0; i < n; i++) {
      const r = points[i * 3], g = points[i * 3 + 1], b = points[i * 3 + 2];
      let best = 0, far = Infinity;
      for (let c = 0; c < centres.length; c++) { const d = (r - centres[c][0]) ** 2 * 0.9 + (g - centres[c][1]) ** 2 * 1.2 + (b - centres[c][2]) ** 2 * 0.7; if (d < far) { far = d; best = c; } }
      const s = sums[best]; s[0] += r; s[1] += g; s[2] += b; s[3]++;
    }
    centres = sums.map((s, c) => (s[3] ? [s[0] / s[3], s[1] / s[3], s[2] / s[3]] : centres[c]));
  }
  return centres;
}

/** Picture a rigged figure as a sheet of cards. Returns { png (a data URL: one byte a pixel, in the red), meta }. */
export async function bakeCards({ url, id, height = null, ppm = 128, sample = 3, anims = ["walk", "idle"], colours = 28, head = 1.0 }) {
  const gltf = await new GLTFLoader().loadAsync(url);
  const root = gltf.scene, scene = new THREE.Scene();
  scene.add(root);
  root.updateMatrixWorld(true);
  const bones = {}, meshes = [];
  root.traverse((o) => { if (o.isBone) bones[o.name] = o; if (o.isMesh) meshes.push(o); });
  const steps = new THREE.DataTexture(new Uint8Array([176, 176, 176, 255, 222, 222, 222, 255, 255, 255, 255, 255]), 3, 1);
  steps.minFilter = steps.magFilter = THREE.NearestFilter; steps.needsUpdate = true;
  for (const mesh of meshes) {
    const old = mesh.material;
    if (old.map) { old.map.magFilter = THREE.NearestFilter; old.map.minFilter = THREE.NearestFilter; old.map.generateMipmaps = false; old.map.needsUpdate = true; }
    mesh.material = new THREE.MeshToonMaterial({ map: old.map || null, color: old.map ? 0xffffff : old.color || 0xffffff, vertexColors: !!mesh.geometry.attributes.color, gradientMap: steps });
    mesh.frustumCulled = false;
  }
  const box = new THREE.Box3().setFromObject(root);
  const scale = height ? height / (box.max.y - box.min.y) : 1;
  root.scale.multiplyScalar(scale);
  const floor = -box.min.y * scale;
  root.position.set(-(box.min.x + box.max.x) / 2 * scale, floor, -(box.min.z + box.max.z) / 2 * scale);
  root.updateMatrixWorld(true);
  const tall = (box.max.y - box.min.y) * scale;
  const rest = Object.values(bones).map((b) => [b, b.position.clone(), b.quaternion.clone(), b.scale.clone()]);
  const restOf = Object.fromEntries(rest.map((r) => [r[0].name, r]));
  const reset = () => { for (const [b, p, q, s] of rest) { b.position.copy(p); b.quaternion.copy(q); b.scale.copy(s); } root.updateMatrixWorld(true); };
  const clip = gltf.animations.find((a) => /walk/i.test(a.name)) || gltf.animations[0];
  const mixer = new THREE.AnimationMixer(root);
  const action = clip ? mixer.clipAction(clip) : null;
  const hipsRest = bones.hips ? bones.hips.getWorldPosition(new THREE.Vector3()) : new THREE.Vector3(0, tall * 0.5, 0);
  const knee = bones.shin_l ? bones.shin_l.getWorldPosition(new THREE.Vector3()).y : tall * 0.28;
  const pose = (name, k, n) => {
    const [, , fn, walks] = POSES[name];
    reset();
    root.position.y = floor;
    if (walks && action) { action.play(); mixer.setTime((k / n) * clip.duration); } else if (action) action.stop();
    if (!walks) reset();
    // a pose over the walk puts the named bones back as they rest first, so the walk's own swing does not add to it
    if (fn) fn(bones, k, n, (...names) => { for (const nm of names) { const r = restOf[nm]; if (r) r[0].quaternion.copy(r[2]); } root.updateMatrixWorld(true); });
    if (name === "sit") root.position.y -= hipsRest.y - knee - 0.02;
    if (name === "jump") root.position.y += 0;
    if (head !== 1 && bones.head) bones.head.scale.setScalar(head);
    root.updateMatrixWorld(true);
  };

  scene.add(new THREE.AmbientLight(0xffffff, 2.05));
  const sun = new THREE.DirectionalLight(0xffffff, 1.15);
  scene.add(sun);
  const renderer = new THREE.WebGLRenderer({ antialias: false, alpha: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1);
  renderer.setClearColor(0x000000, 0);

  // every frame is pictured in a roomy cell first; the sheet's cell is then cut to what the frames really use
  const S = sample, roomW = Math.ceil((Math.max(1.5, tall * 1.05) * ppm) / 2) * 2, roomH = Math.ceil((tall * 1.22 + 0.25) * ppm), feetRow = Math.round(0.12 * ppm);
  renderer.setSize(roomW * S, roomH * S, false);
  const camera = new THREE.OrthographicCamera(-roomW / (2 * ppm), roomW / (2 * ppm), (roomH - feetRow) / ppm, -feetRow / ppm, 0.1, 60);
  const gl = renderer.getContext(), big = new Uint8Array(roomW * S * roomH * S * 4);
  const list = anims.map((name) => [name, POSES[name][0], POSES[name][1]]), perView = list.reduce((sum, a) => sum + a[1], 0);
  const frames = [];   // { rgb: Float32Array(roomW * roomH * 3), solid: Uint8Array }
  for (let view = 0; view < 2; view++) {
    // from the figure's right, a quarter round: in front of it, or behind it
    const az = view ? Math.PI - QUARTER : QUARTER;
    const from = new THREE.Vector3(-Math.sin(az) * Math.cos(ABOVE), Math.sin(ABOVE), Math.cos(az) * Math.cos(ABOVE));
    // the eye looks level at the figure's middle from a little above: the feet stay on the cell's foot line
    camera.position.copy(from).multiplyScalar(20);
    camera.lookAt(0, 0, 0);
    camera.updateMatrixWorld();
    const right = new THREE.Vector3().crossVectors(from.clone().negate(), Y).normalize();
    sun.position.copy(from).multiplyScalar(0.9).addScaledVector(right, -0.8).addScaledVector(Y, 1.0);   // over the eye's left shoulder
    for (const [name, count] of list) {
      for (let k = 0; k < count; k++) {
        pose(name, k, count);
        renderer.render(scene, camera);
        gl.readPixels(0, 0, roomW * S, roomH * S, gl.RGBA, gl.UNSIGNED_BYTE, big);
        const rgbs = new Float32Array(roomW * roomH * 3), solid = new Uint8Array(roomW * roomH);
        for (let y = 0; y < roomH; y++) for (let x = 0; x < roomW; x++) {
          let n = 0, r = 0, g = 0, b = 0;
          for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) {
            const at = (((roomH - 1 - y) * S + j) * roomW * S + x * S + i) * 4;
            if (big[at + 3] < 128) continue;
            n++; r += big[at]; g += big[at + 1]; b += big[at + 2];
          }
          if (n * 2 < S * S) continue;
          const o = y * roomW + x;
          solid[o] = 1; rgbs[o * 3] = r / n; rgbs[o * 3 + 1] = g / n; rgbs[o * 3 + 2] = b / n;
        }
        frames.push({ rgbs, solid });
      }
    }
  }
  renderer.dispose();

  // the figure's own short palette, gathered over every frame
  const seen = [];
  frames.forEach((f, fi) => { for (let i = 0; i < f.solid.length; i++) if (f.solid[i]) seen.push(fi, i); });
  const stride = Math.max(1, Math.floor(seen.length / 2 / 60000)), pts = [];
  for (let i = 0; i < seen.length / 2; i += stride) { const f = frames[seen[i * 2]], at = seen[i * 2 + 1] * 3; pts.push(f.rgbs[at], f.rgbs[at + 1], f.rgbs[at + 2]); }
  const centres = kmeans(new Float32Array(pts), colours);
  const nearest = (r, g, b) => { let best = 0, far = Infinity; for (let c = 0; c < centres.length; c++) { const d = (r - centres[c][0]) ** 2 * 0.9 + (g - centres[c][1]) ** 2 * 1.2 + (b - centres[c][2]) ** 2 * 0.7; if (d < far) { far = d; best = c; } } return best; };
  const PAPER = 1, LINE = 2, FIRST = 3;
  // the box every frame fits in
  let x0 = roomW, x1 = 0, y0 = roomH, y1 = 0;
  for (const f of frames) for (let y = 0; y < roomH; y++) for (let x = 0; x < roomW; x++) if (f.solid[y * roomW + x]) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  const pad = 3;
  x0 = Math.max(0, x0 - pad); y0 = Math.max(0, y0 - pad); x1 = Math.min(roomW - 1, x1 + pad); y1 = Math.min(roomH - 1, y1 + pad);
  const cw = x1 - x0 + 1, ch = y1 - y0 + 1, cols = Math.max(1, Math.floor(1024 / cw)), rows = Math.ceil(frames.length / cols);
  const sheetW = cols * cw, sheetH = rows * ch, sheet = new Uint8Array(sheetW * sheetH);
  frames.forEach((f, fi) => {
    const cell = new Uint8Array(cw * ch);
    for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) { const o = (y + y0) * roomW + x + x0; if (f.solid[o]) cell[y * cw + x] = FIRST + nearest(f.rgbs[o * 3], f.rgbs[o * 3 + 1], f.rgbs[o * 3 + 2]); }
    // a pixel none of its neighbours agree with takes theirs
    const was = cell.slice();
    for (let y = 1; y < ch - 1; y++) for (let x = 1; x < cw - 1; x++) {
      const i = y * cw + x, v = was[i];
      if (!v) continue;
      const a = was[i - 1], b = was[i + 1], c = was[i - cw], d = was[i + cw];
      if (a !== v && b !== v && c !== v && d !== v && a && a === b) cell[i] = a;
    }
    // a small gap inside the figure (between an arm and the body, along a seam the pose opened) is line, not paper:
    // what is outside is found by flooding in from the cell's edge, and a gap of fewer than 60 pixels is closed
    const outside = new Uint8Array(cw * ch), stack = [];
    for (let x = 0; x < cw; x++) stack.push(x, (ch - 1) * cw + x);
    for (let y = 0; y < ch; y++) stack.push(y * cw, y * cw + cw - 1);
    while (stack.length) {
      const i = stack.pop();
      if (outside[i] || cell[i]) continue;
      outside[i] = 1;
      const x = i % cw, y = (i - x) / cw;
      if (x > 0) stack.push(i - 1);
      if (x < cw - 1) stack.push(i + 1);
      if (y > 0) stack.push(i - cw);
      if (y < ch - 1) stack.push(i + cw);
    }
    const gapSeen = new Uint8Array(cw * ch);
    for (let i = 0; i < cw * ch; i++) {
      if (cell[i] || outside[i] || gapSeen[i]) continue;
      const gap = [], todo = [i];
      while (todo.length) {
        const j = todo.pop();
        if (cell[j] || outside[j] || gapSeen[j]) continue;
        gapSeen[j] = 1; gap.push(j);
        const x = j % cw, y = (j - x) / cw;
        if (x > 0) todo.push(j - 1);
        if (x < cw - 1) todo.push(j + 1);
        if (y > 0) todo.push(j - cw);
        if (y < ch - 1) todo.push(j + cw);
      }
      if (gap.length < 60) for (const j of gap) cell[j] = LINE;
    }
    // the line: the figure's own outermost pixels; then the paper edge, two pixels of it, outside
    const body = cell.slice(), at = (x, y) => (x < 0 || y < 0 || x >= cw || y >= ch ? 0 : body[y * cw + x]);
    for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) if (body[y * cw + x] && (!at(x - 1, y) || !at(x + 1, y) || !at(x, y - 1) || !at(x, y + 1))) cell[y * cw + x] = LINE;
    for (let ring = 0; ring < 2; ring++) {
      const now = cell.slice(), on = (x, y) => (x < 0 || y < 0 || x >= cw || y >= ch ? 0 : now[y * cw + x]);
      for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) if (!now[y * cw + x] && (on(x - 1, y) || on(x + 1, y) || on(x, y - 1) || on(x, y + 1) || (ring === 0 && (on(x - 1, y - 1) || on(x + 1, y - 1) || on(x - 1, y + 1) || on(x + 1, y + 1))))) cell[y * cw + x] = PAPER;
    }
    const cx = (fi % cols) * cw, cy = Math.floor(fi / cols) * ch;
    for (let y = 0; y < ch; y++) sheet.set(cell.subarray(y * cw, y * cw + cw), (cy + y) * sheetW + cx);
  });
  const canvas = document.createElement("canvas");
  canvas.width = sheetW; canvas.height = sheetH;
  const out = new Uint8ClampedArray(sheetW * sheetH * 4);
  for (let i = 0; i < sheet.length; i++) { out[i * 4] = out[i * 4 + 1] = out[i * 4 + 2] = sheet[i]; out[i * 4 + 3] = 255; }
  canvas.getContext("2d").putImageData(new ImageData(out, sheetW, sheetH), 0, 0);
  const hexOf = (c) => "#" + c.map((v) => Math.round(clampByte(v)).toString(16).padStart(2, "0")).join("");
  // the line is a deep shade of the figure's own darkest colours, never black
  const dark = centres.slice().sort((a, b) => (a[0] + a[1] + a[2]) - (b[0] + b[1] + b[2]))[0];
  const line = [dark[0] * 0.42 + 22, dark[1] * 0.36 + 14, dark[2] * 0.44 + 30];
  const meta = { format: "forge-cards/1", id, source: url, ppm, height_m: +tall.toFixed(3), cell: [cw, ch], feet: [Math.round(roomW / 2 - x0), (y1 + 1) - (roomH - feetRow)],
    views: ["front", "back"], quarter_deg: 35, above_deg: 12, mirrored: true, frames: perView, anims: {}, sheet: [sheetW, sheetH], cols,
    palette: ["#000000", "#fff6e6", hexOf(line), ...centres.map(hexOf)], walk: { seconds: clip ? +clip.duration.toFixed(3) : 1 }, memory_mb: +((sheetW * sheetH) / 1e6).toFixed(3) };
  let col = 0;
  for (const [name, count, seconds] of list) { meta.anims[name] = { col, frames: count, seconds: POSES[name][3] ? meta.walk.seconds : seconds }; col += count; }
  return { png: canvas.toDataURL("image/png"), meta };
}

const clampByte = (v) => Math.min(255, Math.max(0, v));
