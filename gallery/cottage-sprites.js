// Cottage: a toon as a pre-rendered pixel sprite, the way an old park game drew its guests.
//
//   bake()    pictures a rigged, walking toon (a .glb with the pipeline's skeleton and its walk) from the game's own
//             fixed camera, small, in a few colours, with a one-pixel line round it: one sheet of every frame at
//             every size the camera can be. Run once, by scripts/cottage/bake_sprites.py; the page never loads the rig.
//   Walker    draws one frame of that sheet where the toon stands: one draw, two triangles, every sprite pixel
//             exactly one picture pixel.
//   Sim       walks an occupant through their day: the level's stops, the walking grid, the stair as a link.
//
// Why so few pictures are enough. The camera only ever stands at one of four corners, and a walker only ever walks
// north, south, east or west, so he is only ever seen from two angles: coming towards the camera a quarter turned,
// or going away a quarter turned. The other two are those in a mirror. Nothing in between is ever shown, so
// nothing has to be guessed, and nothing tears.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { spotOf, standAt, tripBetween } from "./cottage-build.js";
import { loadPicture } from "./cottage-impostors.js";

export const SIZES = [32, 24, 16, 12, 8];       // pixels to the metre: the camera only ever uses one of these
const ELEVATION = 30 * Math.PI / 180;
const CELL_M = [1.5, 2.1], FEET_M = 0.35;       // a frame holds 1.5 m across and 2.1 m up; the feet stand 0.35 m above its foot
// a figure taller than 1.8 m gets a frame as much bigger (the 2.5 m troll's head and shoulder were cut off by the frame's top and side)
const cellFor = (tall) => CELL_M.map((m) => +(m * Math.max(1, tall / 1.8)).toFixed(3));
// What is pictured: [name, frames, seconds for the loop]
// "settle" is the way down into a seat, from standing to dozing; played backwards it is getting up again
export const ANIMS = [["walk", 8, 0], ["idle", 2, 2.4], ["reach", 2, 1.2], ["sit", 1, 1], ["doze", 2, 4.0], ["settle", 4, 0.7]];
const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1);

// Turn a bone about an axis of the room (not its own), where it stands.
function turn(bones, name, axis, degrees) {
  const bone = bones[name];
  if (!bone) return;
  bone.parent.updateWorldMatrix(true, false);
  const parent = bone.parent.getWorldQuaternion(new THREE.Quaternion());
  const world = parent.clone().multiply(bone.quaternion);
  bone.quaternion.copy(parent.invert().multiply(new THREE.Quaternion().setFromAxisAngle(axis, degrees * Math.PI / 180).multiply(world)));
  bone.updateWorldMatrix(false, true);
}

// The poses the pipeline's motions don't give: built from the T-pose by turning bones. The toon faces +Z, left is +X.
const POSES = {
  idle: (b, k) => { turn(b, "upper_arm_l", Z, -72); turn(b, "upper_arm_r", Z, 72); if (k) { turn(b, "chest", X, 3); turn(b, "head", X, 3); } },
  reach: (b, k) => { turn(b, "upper_arm_l", Z, -72); turn(b, "upper_arm_r", Z, 72); turn(b, "upper_arm_r", X, k ? -78 : -62); turn(b, "forearm_r", X, -18); turn(b, "chest", X, 6); },
  sit: (b) => { turn(b, "thigh_l", X, -84); turn(b, "thigh_r", X, -84); turn(b, "shin_l", X, 84); turn(b, "shin_r", X, 84); turn(b, "upper_arm_l", Z, -66); turn(b, "upper_arm_r", Z, 66); turn(b, "forearm_l", X, -50); turn(b, "forearm_r", X, -50); },
  doze: (b, k) => {
    turn(b, "spine", X, -16); turn(b, "thigh_l", X, -80); turn(b, "thigh_r", X, -80); turn(b, "shin_l", X, 22); turn(b, "shin_r", X, 22);
    turn(b, "upper_arm_l", Z, -62); turn(b, "upper_arm_r", Z, 62); turn(b, "forearm_l", X, -55); turn(b, "forearm_r", X, -55); turn(b, "forearm_l", Y, -42); turn(b, "forearm_r", Y, 42);
    turn(b, "head", Z, 10); turn(b, "head", X, k ? 26 : 14);
  },
};

/** Picture a rigged toon as a sprite sheet. Returns { png (a data URL), meta }. */
export async function bake({ url, id, height = null, colours = 16, sizes = SIZES, lift = 1, head = 1 }) {
  const gltf = await new GLTFLoader().loadAsync(url);
  const root = gltf.scene;
  const scene = new THREE.Scene();
  scene.add(root);
  root.updateMatrixWorld(true);
  const bones = {}, meshes = [];
  root.traverse((o) => { if (o.isBone) bones[o.name] = o; if (o.isMesh) meshes.push(o); });
  const steps = new THREE.DataTexture(new Uint8Array([90, 90, 90, 255, 170, 170, 170, 255, 255, 255, 255, 255]), 3, 1);
  steps.minFilter = steps.magFilter = THREE.NearestFilter; steps.needsUpdate = true;
  for (const mesh of meshes) {
    const old = mesh.material;
    if (old.map) { old.map.magFilter = old.map.minFilter = THREE.NearestFilter; old.map.generateMipmaps = false; }
    mesh.material = new THREE.MeshToonMaterial({ map: old.map || null, color: old.color || 0xffffff, vertexColors: !!mesh.geometry.attributes.color, gradientMap: steps });
    mesh.frustumCulled = false;
  }
  // stand him at his height, feet on the floor, at the middle
  const box = new THREE.Box3().setFromObject(root);
  const scale = height ? height / (box.max.y - box.min.y) : 1;
  root.scale.multiplyScalar(scale);
  root.position.set(-(box.min.x + box.max.x) / 2 * scale, -box.min.y * scale, -(box.min.z + box.max.z) / 2 * scale);
  root.updateMatrixWorld(true);
  const tall = (box.max.y - box.min.y) * scale;
  const rest = Object.values(bones).map((b) => [b, b.position.clone(), b.quaternion.clone(), b.scale.clone()]);
  const reset = () => { for (const [b, p, q, s] of rest) { b.position.copy(p); b.quaternion.copy(q); b.scale.copy(s); } root.updateMatrixWorld(true); };
  const clip = gltf.animations.find((a) => /walk/i.test(a.name)) || gltf.animations[0];
  const mixer = new THREE.AnimationMixer(root);
  const action = clip ? mixer.clipAction(clip) : null;
  const hipsRest = bones.hips ? bones.hips.getWorldPosition(new THREE.Vector3()) : new THREE.Vector3(0, tall * 0.5, 0);
  const knee = bones.shin_l ? bones.shin_l.getWorldPosition(new THREE.Vector3()).y : tall * 0.28;
  const pose = (name, k, n) => {
    reset();
    root.position.y = -box.min.y * scale;
    if (name === "walk") {
      if (action) { action.play(); mixer.setTime((k / n) * clip.duration); }
    } else if (name === "settle") {
      // part of the way from standing to dozing: every bone turned that share of the way, the hips that share of the way down
      if (action) action.stop();
      const t = (k + 1) / (n + 1), ease = t * t * (3 - 2 * t);
      reset(); POSES.idle(bones, 0);
      const stood = Object.values(bones).map((b) => b.quaternion.clone());
      reset(); POSES.doze(bones, 0);
      Object.values(bones).forEach((b, i) => { b.quaternion.copy(stood[i].slerp(b.quaternion, ease)); });
      root.position.y -= (hipsRest.y - knee - 0.02) * ease;
    } else {
      if (action) action.stop();
      reset();
      POSES[name](bones, k);
      // seated: the hips come down to where the knees were
      if (name === "sit" || name === "doze") root.position.y -= hipsRest.y - knee - 0.02;
    }
    if (head !== 1 && bones.head) bones.head.scale.setScalar(head);   // a slightly bigger head and cap: what he is known by at 40 pixels
    root.updateMatrixWorld(true);
  };

  // three tones: about 0.7, 0.9 and 1.05 of the painted colour (three.js divides a light by pi)
  scene.add(new THREE.AmbientLight(0xffffff, 1.7));
  const sun = new THREE.DirectionalLight(0xffffff, 1.6);
  scene.add(sun);
  const renderer = new THREE.WebGLRenderer({ antialias: false, alpha: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1);
  renderer.setClearColor(0x000000, 0);
  const columns = ANIMS.reduce((sum, a) => sum + a[1], 0);
  const cellM = cellFor(tall), cells = (ppm) => [Math.ceil(cellM[0] * ppm / 2) * 2, Math.ceil(cellM[1] * ppm)];
  const sheetW = columns * cells(sizes[0])[0], sheetH = sizes.reduce((sum, ppm) => sum + cells(ppm)[1] * 2, 0);
  const sheet = new Uint8ClampedArray(sheetW * sheetH * 4);
  const meta = { format: "forge-sprite/1", id, source: url, height_m: +tall.toFixed(3), cell_m: cellM, feet_m: FEET_M, elevation: 30, sheet: [sheetW, sheetH],
    dirs: ["front", "back"], mirrored: true, anims: {}, sizes: {}, walk: { seconds: clip ? +clip.duration.toFixed(3) : 1 } };
  let column = 0;
  for (const [name, frames, seconds] of ANIMS) { meta.anims[name] = { column, frames, seconds: name === "walk" ? meta.walk.seconds : seconds }; column += frames; }

  let top = 0;
  for (const ppm of sizes) {
    const [w, h] = cells(ppm);
    renderer.setSize(w, h, false);
    const camera = new THREE.OrthographicCamera(-w / (2 * ppm), w / (2 * ppm), h / ppm - FEET_M, -FEET_M, 0.1, 50);
    const gl = renderer.getContext(), px = new Uint8Array(w * h * 4);
    meta.sizes[ppm] = { y: top, cell: [w, h], feet: [w / 2, Math.round(FEET_M * ppm)] };
    for (let dir = 0; dir < 2; dir++) {
      // towards the camera a quarter turned to its right; or going away, a quarter turned to its right
      const from = new THREE.Vector3(-Math.SQRT1_2 * Math.cos(ELEVATION), Math.sin(ELEVATION), (dir ? -1 : 1) * Math.SQRT1_2 * Math.cos(ELEVATION));
      camera.position.copy(from).multiplyScalar(20);
      camera.lookAt(0, 0, 0);
      camera.updateMatrixWorld();
      // the light comes over the camera's left shoulder, always: a mirrored frame is lit from the right
      const right = new THREE.Vector3().crossVectors(from.clone().negate(), Y).normalize();
      sun.position.copy(from).multiplyScalar(0.8).addScaledVector(right, -0.9).addScaledVector(Y, 0.9);
      let col = 0;
      for (const [name, frames] of ANIMS) {
        for (let k = 0; k < frames; k++, col++) {
          pose(name, k, frames);
          renderer.render(scene, camera);
          gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
          for (let y = 0; y < h; y++) {
            const to = ((top + dir * h + (h - 1 - y)) * sheetW + col * w) * 4;
            for (let x = 0; x < w; x++) {
              const a = px[(y * w + x) * 4 + 3] > 127;
              sheet[to + x * 4] = a ? px[(y * w + x) * 4] : 0; sheet[to + x * 4 + 1] = a ? px[(y * w + x) * 4 + 1] : 0; sheet[to + x * 4 + 2] = a ? px[(y * w + x) * 4 + 2] : 0; sheet[to + x * 4 + 3] = a ? 255 : 0;
            }
          }
        }
      }
    }
    top += h * 2;
  }
  renderer.dispose();

  // a few colours: k-means over what was pictured, every pixel snapped to its nearest
  const seen = [];
  for (let i = 0; i < sheet.length; i += 4) if (sheet[i + 3]) seen.push(i);
  const pick = (n) => seen[Math.floor(((n * 2654435761) % 4294967296) / 4294967296 * seen.length)];
  let palette = Array.from({ length: colours }, (_, k) => { const i = pick(k + 1); return [sheet[i], sheet[i + 1], sheet[i + 2]]; });
  const sample = seen.length > 30000 ? seen.filter((_, k) => k % Math.ceil(seen.length / 30000) === 0) : seen;
  const nearest = (r, g, b) => { let best = 0, far = Infinity; for (let k = 0; k < palette.length; k++) { const d = (r - palette[k][0]) ** 2 + (g - palette[k][1]) ** 2 + (b - palette[k][2]) ** 2; if (d < far) { far = d; best = k; } } return best; };
  for (let round = 0; round < 16; round++) {
    const sums = palette.map(() => [0, 0, 0, 0]);
    for (const i of sample) { const k = nearest(sheet[i], sheet[i + 1], sheet[i + 2]); sums[k][0] += sheet[i]; sums[k][1] += sheet[i + 1]; sums[k][2] += sheet[i + 2]; sums[k][3]++; }
    palette = sums.map((s, k) => (s[3] ? [s[0] / s[3], s[1] / s[3], s[2] / s[3]] : palette[k]));
  }
  // `lift` under 1 brightens the palette's darks (TRELLIS paints a deep red coat nearly maroon): a sprite this small has to read at a glance
  const shown = palette.map((c) => c.map((v) => 255 * (v / 255) ** lift));
  for (const i of seen) { const c = shown[nearest(sheet[i], sheet[i + 1], sheet[i + 2])]; sheet[i] = c[0]; sheet[i + 1] = c[1]; sheet[i + 2] = c[2]; }
  // a line one pixel wide round every frame, so he reads on snow, on boards and in the dark alike
  const line = [44, 34, 52];
  const lined = new Uint8ClampedArray(sheet);
  for (let y = 0; y < sheetH; y++) for (let x = 0; x < sheetW; x++) {
    const i = (y * sheetW + x) * 4;
    if (sheet[i + 3]) continue;
    const beside = (x > 0 && sheet[i - 1]) || (x < sheetW - 1 && sheet[i + 7]) || (y > 0 && sheet[i - sheetW * 4 + 3]) || (y < sheetH - 1 && sheet[i + sheetW * 4 + 3]);
    if (beside) { lined[i] = line[0]; lined[i + 1] = line[1]; lined[i + 2] = line[2]; lined[i + 3] = 255; }
  }
  const canvas = document.createElement("canvas");
  canvas.width = sheetW; canvas.height = sheetH;
  canvas.getContext("2d").putImageData(new ImageData(lined, sheetW, sheetH), 0, 0);
  meta.colours = colours + 1;
  meta.lift = lift;
  meta.palette = shown.map((c) => "#" + c.map((v) => Math.round(v).toString(16).padStart(2, "0")).join(""));
  meta.memory_mb = +((sheetW * sheetH * 4) / 1e6).toFixed(3);
  meta.frames = columns * 2;
  return { png: canvas.toDataURL("image/png"), meta };
}


// The sizes he is pictured at. Memory goes with the square of these: 64 pixels a metre alone was half of it and only the
// finest pixel size on the sharpest phones ever asked for it (the camera now stops at 48 there and shows a little more room).
export const LIT_SIZES = [48, 32, 24, 16, 12, 8];

/** Picture a rigged toon as a sprite sheet the room can light: his paint with no light on it, and beside it which
 *  way every pixel faces, packed into one sheet. Returns { png (a data URL), meta }.
 *
 *  What the first sheet got wrong, and what this does instead:
 *    light     it was lit once, in the bake, from the camera's left; here nothing is lit, and the page's shader lights
 *              each pixel by the hour and the lamps, the way it lights a chair
 *    colours   its palette was gathered after lighting; here the colours are the figure's own paint, untouched
 *    pixels    each pixel was one point of a small render; here he is rendered `sample` times bigger each way and each
 *              pixel takes the colour MOST of its patch has, so a thin thing is kept whole or dropped, never speckled
 *    specks    a pixel no neighbour agrees with takes its neighbours' colour
 *    face      at this size a rendered face is mush: the eyes and cheeks are stamped on by rule, the same at every
 *              size (never thinner than the line round him), open or asleep
 *    line      one pixel, and not one flat colour: each pixel of it is a darker shade of the paint beside it. Kept
 *              apart (half alpha), so the page can leave it off */
export async function bakeLit({ url, id, height = null, sizes = LIT_SIZES, head = 1.2, limbs = 1.12, sample = 4, face = true }) {
  const gltf = await new GLTFLoader().loadAsync(url);
  const root = gltf.scene;
  const scene = new THREE.Scene();
  scene.add(root);
  root.updateMatrixWorld(true);
  const bones = {}, meshes = [];
  root.traverse((o) => { if (o.isBone) bones[o.name] = o; if (o.isMesh) meshes.push(o); });
  const facing = new THREE.MeshNormalMaterial();
  for (const mesh of meshes) {
    const old = mesh.material;
    if (old.map) { old.map.magFilter = old.map.minFilter = THREE.NearestFilter; old.map.generateMipmaps = false; }
    mesh.userData.paint = new THREE.MeshBasicMaterial({ map: old.map || null, color: old.map ? 0xffffff : old.color || 0xffffff, vertexColors: !!mesh.geometry.attributes.color });
    mesh.frustumCulled = false;
  }
  const box = new THREE.Box3().setFromObject(root);
  const scale = height ? height / (box.max.y - box.min.y) : 1;
  root.scale.multiplyScalar(scale);
  root.position.set(-(box.min.x + box.max.x) / 2 * scale, -box.min.y * scale, -(box.min.z + box.max.z) / 2 * scale);
  root.updateMatrixWorld(true);
  const tall = (box.max.y - box.min.y) * scale;
  const rest = Object.values(bones).map((b) => [b, b.position.clone(), b.quaternion.clone(), b.scale.clone()]);
  const reset = () => { for (const [b, p, q, sc] of rest) { b.position.copy(p); b.quaternion.copy(q); b.scale.copy(sc); } root.updateMatrixWorld(true); };
  const clip = gltf.animations.find((a) => /walk/i.test(a.name)) || gltf.animations[0];
  const mixer = new THREE.AnimationMixer(root);
  const action = clip ? mixer.clipAction(clip) : null;
  const hipsRest = bones.hips ? bones.hips.getWorldPosition(new THREE.Vector3()) : new THREE.Vector3(0, tall * 0.5, 0);
  const knee = bones.shin_l ? bones.shin_l.getWorldPosition(new THREE.Vector3()).y : tall * 0.28;
  const pose = (name, k, n) => {
    reset();
    root.position.y = -box.min.y * scale;
    if (name === "walk") {
      if (action) { action.play(); mixer.setTime((k / n) * clip.duration); }
    } else if (name === "settle") {
      if (action) action.stop();
      const t = (k + 1) / (n + 1), ease = t * t * (3 - 2 * t);
      reset(); POSES.idle(bones, 0);
      const stood = Object.values(bones).map((b) => b.quaternion.clone());
      reset(); POSES.doze(bones, 0);
      Object.values(bones).forEach((b, i) => { b.quaternion.copy(stood[i].slerp(b.quaternion, ease)); });
      root.position.y -= (hipsRest.y - knee - 0.02) * ease;
    } else {
      if (action) action.stop();
      reset();
      POSES[name](bones, k);
      if (name === "sit" || name === "doze") root.position.y -= hipsRest.y - knee - 0.02;
    }
    // for a sprite only: a bigger head and cap (what he is known by) and thicker arms and legs, so a limb is never one pixel
    if (bones.head) bones.head.scale.setScalar(head);
    for (const limb of ["upper_arm_l", "upper_arm_r", "forearm_l", "forearm_r", "thigh_l", "thigh_r", "shin_l", "shin_r"]) if (bones[limb]) bones[limb].scale.set(limbs, 1, limbs);
    root.updateMatrixWorld(true);
  };

  const renderer = new THREE.WebGLRenderer({ antialias: false, alpha: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1);
  renderer.setClearColor(0x000000, 0);
  const columns = ANIMS.reduce((sum, a) => sum + a[1], 0);
  const cellM = cellFor(tall), cells = (ppm) => [Math.ceil(cellM[0] * ppm / 2) * 2, Math.ceil(cellM[1] * ppm)];
  const sheetW = columns * cells(sizes[0])[0], sheetH = sizes.reduce((sum, ppm) => sum + cells(ppm)[1] * 2, 0);
  const sheet = new Uint8ClampedArray(sheetW * sheetH * 4);
  const palette = [], numberOf = new Map();   // his colours, in the order they are met
  const number = (c) => { if (!numberOf.has(c)) { numberOf.set(c, palette.length); palette.push(c); } return numberOf.get(c); };
  const meta = { format: "forge-sprite/2", id, source: url, lit: true, height_m: +tall.toFixed(3), cell_m: cellM, feet_m: FEET_M, elevation: 30, sheet: [sheetW, sheetH],
    dirs: ["front", "back"], mirrored: true, anims: {}, sizes: {}, walk: { seconds: clip ? +clip.duration.toFixed(3) : 1 }, sample, head, limbs, line: "one pixel, a darker shade of the paint beside it" };
  let column = 0;
  for (const [name, frames, seconds] of ANIMS) { meta.anims[name] = { column, frames, seconds: name === "walk" ? meta.walk.seconds : seconds }; column += frames; }
  const seenColours = new Set();
  const SKIN = [238, 198, 164], EYE = [58, 44, 52], CHEEK = [233, 150, 140];

  let top = 0;
  for (const ppm of sizes) {
    const [w, h] = cells(ppm), S = sample;
    renderer.setSize(w * S, h * S, false);
    const camera = new THREE.OrthographicCamera(-w / (2 * ppm), w / (2 * ppm), h / ppm - FEET_M, -FEET_M, 0.1, 50);
    const gl = renderer.getContext(), big = new Uint8Array(w * S * h * S * 4), bigN = new Uint8Array(w * S * h * S * 4);
    meta.sizes[ppm] = { y: top, cell: [w, h], feet: [w / 2, Math.round(FEET_M * ppm)] };
    for (let dir = 0; dir < 2; dir++) {
      const from = new THREE.Vector3(-Math.SQRT1_2 * Math.cos(ELEVATION), Math.sin(ELEVATION), (dir ? -1 : 1) * Math.SQRT1_2 * Math.cos(ELEVATION));
      camera.position.copy(from).multiplyScalar(20);
      camera.lookAt(0, 0, 0);
      camera.updateMatrixWorld();
      let col = 0;
      for (const [name, frames] of ANIMS) {
        for (let k = 0; k < frames; k++, col++) {
          pose(name, k, frames);
          renderer.outputColorSpace = THREE.SRGBColorSpace;
          for (const mesh of meshes) mesh.material = mesh.userData.paint;
          renderer.render(scene, camera);
          gl.readPixels(0, 0, w * S, h * S, gl.RGBA, gl.UNSIGNED_BYTE, big);
          renderer.outputColorSpace = THREE.LinearSRGBColorSpace;   // a direction is not a colour: it is written as it is
          for (const mesh of meshes) mesh.material = facing;
          renderer.render(scene, camera);
          gl.readPixels(0, 0, w * S, h * S, gl.RGBA, gl.UNSIGNED_BYTE, bigN);
          // each pixel: the colour most of its patch has, and the middle of the ways that patch faces
          const key = new Int32Array(w * h).fill(-1), nx = new Float32Array(w * h), ny = new Float32Array(w * h), nz = new Float32Array(w * h);
          for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
            const votes = new Map();
            let solid = 0, ax = 0, ay = 0, az = 0;
            for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) {
              const at = (((h - 1 - y) * S + j) * w * S + x * S + i) * 4;
              if (big[at + 3] < 128) continue;
              solid++;
              const c = (big[at] << 16) | (big[at + 1] << 8) | big[at + 2];
              votes.set(c, (votes.get(c) || 0) + 1);
              ax += bigN[at] / 127.5 - 1; ay += bigN[at + 1] / 127.5 - 1; az += bigN[at + 2] / 127.5 - 1;
            }
            if (solid * 2 < S * S) continue;
            let best = -1, most = 0;
            for (const [c, n] of votes) if (n > most) { most = n; best = c; }
            const len = Math.hypot(ax, ay, az) || 1;
            key[y * w + x] = best; nx[y * w + x] = ax / len; ny[y * w + x] = ay / len; nz[y * w + x] = az / len;
          }
          const at4 = (x, y) => [[x - 1, y], [x + 1, y], [x, y - 1], [x, y + 1]].filter(([a, b]) => a >= 0 && b >= 0 && a < w && b < h).map(([a, b]) => b * w + a);
          // a pixel none of its neighbours agree with takes theirs; a pixel on its own is dropped
          const was = key.slice();
          for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
            const i = y * w + x;
            if (was[i] < 0) continue;
            const around = at4(x, y).map((j) => was[j]).filter((c) => c >= 0);
            if (!around.length) { key[i] = -1; continue; }
            if (around.length >= 2 && !around.includes(was[i])) {
              const tally = new Map();
              for (const c of around) tally.set(c, (tally.get(c) || 0) + 1);
              key[i] = [...tally].sort((a, b) => b[1] - a[1])[0][0];
            }
          }
          // the face, by rule: found as the skin showing in the top of the figure, coming towards the camera only
          if (face && dir === 0 && ppm >= 12) {
            let y0 = h, y1 = 0;
            for (let i = 0; i < w * h; i++) if (key[i] >= 0) { const y = Math.floor(i / w); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
            const like = (c, to) => Math.abs(((c >> 16) & 255) - to[0]) + Math.abs(((c >> 8) & 255) - to[1]) + Math.abs((c & 255) - to[2]);
            let sx = 0, sy = 0, n = 0;
            for (let y = Math.round(y0 + (y1 - y0) * 0.16); y < y0 + (y1 - y0) * 0.42; y++) for (let x = 0; x < w; x++)   // under the bobble (the same colour as his skin), above the mittens if (key[y * w + x] >= 0 && like(key[y * w + x], SKIN) < 70) { sx += x; sy += y; n++; }
            if (n >= 3) {
              const cx = Math.round(sx / n), cy = Math.round(sy / n), u = ppm >= 48 ? 2 : 1, gap = ppm >= 48 ? 3 : ppm >= 24 ? 2 : 1;
              const asleep = name === "doze" || (name === "settle" && k >= 2);
              const put = (x, y, c) => { if (x >= 0 && y >= 0 && x < w && y < h && key[y * w + x] >= 0) key[y * w + x] = (c[0] << 16) | (c[1] << 8) | c[2]; };
              for (const side of [-1, 1]) {
                const ex = cx + side * gap - (side < 0 ? u - 1 : 0), tallEye = asleep ? u : ppm >= 32 ? 2 * u : u, wide = asleep ? u + 1 : u;
                for (let j = 0; j < tallEye; j++) for (let i = 0; i < wide; i++) put(ex + i - (asleep && side < 0 ? 1 : 0), cy - tallEye + j + (asleep ? 1 : 0), EYE);
                if (ppm >= 24) for (let j = 0; j < u; j++) for (let i = 0; i < u; i++) put(cx + side * (gap + u) + i - (side < 0 ? u - 1 : 0), cy + 1 + j, CHEEK);
              }
            }
          }
          // into the sheet, with the line: each empty pixel beside him, a darker shade of the paint it is beside
          for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
            const i = y * w + x, to = ((top + dir * h + y) * sheetW + col * w + x) * 4;
            let from = i, line = 0;
            if (key[i] < 0) {   // an empty pixel beside him is a pixel of his line: it has the colour and the facing of the paint it is beside
              const beside = at4(x, y).find((j) => key[j] >= 0);
              if (beside === undefined) continue;
              from = beside; line = 128;
            }
            seenColours.add(key[from]);
            sheet[to] = Math.round((nx[from] + 1) * 127.5); sheet[to + 1] = Math.round((ny[from] + 1) * 127.5); sheet[to + 2] = number(key[from]) + line; sheet[to + 3] = 255;
          }
        }
      }
    }
    top += h * 2;
  }
  renderer.dispose();
  const toUrl = (data) => { const canvas = document.createElement("canvas"); canvas.width = sheetW; canvas.height = sheetH; canvas.getContext("2d").putImageData(new ImageData(data, sheetW, sheetH), 0, 0); return canvas.toDataURL("image/png"); };
  if (palette.length > 32) throw new Error(`he has ${palette.length} colours and the shader has room for 32`);
  meta.colours = seenColours.size;
  meta.packed = "R, G: which way the pixel faces, across and up (towards the camera is worked out); B: which palette colour, 128 more for his line; A: there or not";
  meta.palette = palette.map((c) => "#" + c.toString(16).padStart(6, "0"));
  meta.memory_mb = +((sheetW * sheetH * 4) / 1e6).toFixed(3);
  meta.by_size_mb = Object.fromEntries(sizes.map((ppm) => [ppm, +((sheetW * cells(ppm)[1] * 2 * 4) / 1e6).toFixed(3)]));
  meta.frames = columns * 2;
  return { png: toUrl(sheet), meta };
}

const SPRITE_VERT = /* glsl */ `
  uniform vec3 uPos; uniform vec2 uCell, uFeet, uRes; uniform float uUpPerPx, uAhead, uScale; uniform vec4 uUv; uniform float uFlip;
  varying vec2 vUv; varying vec3 vAt;
  void main() {
    vec4 at = projectionMatrix * viewMatrix * vec4(uPos, 1.0);
    vec2 px = floor((at.xy * 0.5 + 0.5) * uRes) + vec2(position.x * uCell.x - uFeet.x, position.y * uCell.y - uFeet.y) * uScale;   // whole pixels: one sprite pixel to uScale × uScale picture pixels (1 unless zoomed past the largest size he was pictured at)
    // how far away each row is: as if he were a card standing upright on his feet, so things in front of him cover him
    vec4 up = projectionMatrix * viewMatrix * vec4(uPos + vec3(0.0, max(0.0, position.y * uCell.y - uFeet.y) * uScale * uUpPerPx, 0.0), 1.0);
    gl_Position = vec4(px / uRes * 2.0 - 1.0, up.z - uAhead, 1.0);
    vUv = vec2(uUv.x + (uFlip > 0.5 ? 1.0 - position.x : position.x) * uUv.z, uUv.y + (1.0 - position.y) * uUv.w);
    vAt = uPos + vec3(0.0, max(0.0, position.y * uCell.y - uFeet.y) * uScale * uUpPerPx, 0.0);
  }`;
// `light` is the page's own lighting, the very code a chair is lit by (cottage.js LIGHT_GLSL): given which way a pixel
// faces and where it is, the light on it. A sheet with no normals (the first kind) is tinted as a whole, as before.
const spriteFrag = (light) => /* glsl */ `
  precision highp float;
  uniform sampler2D uSheet; uniform vec3 uTint, uRight, uUp, uTowards; uniform float uLit, uLine, uFlip, uOwn; uniform vec3 uPalette[32];      // few, so the shader's list of numbers stays inside what a modest phone allows
  uniform float uCompact; uniform sampler2D uNorm;   // the compact sheet (round five): two bytes a pixel, its facings from a list of 512
  varying vec2 vUv; varying vec3 vAt;
  ${light}
  void main() {
    vec4 c = texture2D(uSheet, vUv);
    if (c.a < 0.5) discard;
    vec3 col = c.rgb * uTint;                                     // the first kind of sheet: painted and lit already
    if (uLit > 0.5) {
      // the packed sheet: red and green are which way the pixel faces, blue is which of his colours it is
      float which = floor(c.b * 255.0 + 0.5);
      vec2 f = c.rg * 2.0 - 1.0;
      if (uCompact > 0.5) {
        // the compact one: red is the colour (0 nothing, 1 the first, 128 more for the line), green which facing of the list
        vec2 e = floor(c.rg * 255.0 + 0.5);
        if (e.x < 0.5) discard;
        float hi = floor(e.x / 128.0), r = e.x - hi * 128.0 - 1.0;
        which = r > 63.5 ? r + 64.0 : r;                            // (the line: 64 more here, 128 more below)
        f = texture2D(uNorm, vec2((e.y + hi * 256.0 + 0.5) / 512.0, 0.5)).rg * 2.0 - 1.0;
      }
      bool line = which > 127.5;
      if (line) { if (uLine < 0.5) discard; which -= 128.0; }       // a pixel of the line round him, when it is wanted
      vec3 paint = uPalette[int(which)];
      if (line) paint *= vec3(0.42, 0.36, 0.46);                  // a darker shade of the paint it is beside
      if (uFlip > 0.5) f.x = -f.x;                                // a mirrored frame faces the other way across
      vec3 n = normalize(f.x * uRight + f.y * uUp + sqrt(max(0.0, 1.0 - dot(f, f))) * uTowards);   // what faces the camera is all there is to see
      col = paint * (lightOn(n, vAt) + vec3(uOwn));               // the room's light, and a little of his own (0.12), so he is never lost in a dark corner (a prop's card: none)
      #ifdef GBUF
        gl_FragColor = gbufOut(paint, n, 0.0, 0.0, 0.0, 0.0); return;   // a card, baked into an impostor (gallery/cottage-impostors.js)
      #endif
    }
    gl_FragColor = vec4(floor(min(col, 1.0) * 28.0 + 0.5) / 28.0, 1.0);
  }`;

/** One sprite, drawn where its toon stands. */
export class Walker {
  /** `room`: the page's lighting ({ glsl, uniforms }), for a sheet of the kind the room lights (meta.packed). */
  // `compact` (round five): { base } where the sheet's sizes are, one compact picture each (scripts/cottage/compact_sprites.py):
  // only the size drawn and the sizes either side of it are kept on the graphics card; `onLoad` when one arrives
  constructor(image, meta, { room = null, compact = null, onLoad = null } = {}) {
    this.meta = meta;
    const t = image ? new THREE.Texture(image) : null;
    if (t) { t.flipY = false; t.magFilter = t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; t.colorSpace = THREE.NoColorSpace; t.premultiplyAlpha = false; t.needsUpdate = true; }
    this.texture = t;
    this.lit = !!(room && meta.packed);
    const paints = Array.from({ length: 32 }, (_, i) => { const c = (meta.palette || [])[i]; return c ? new THREE.Vector3(parseInt(c.slice(1, 3), 16) / 255, parseInt(c.slice(3, 5), 16) / 255, parseInt(c.slice(5, 7), 16) / 255) : new THREE.Vector3(); });
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(new Float32Array([0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0]), 3));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    this.uniforms = { ...(room ? room.uniforms : {}), uSheet: { value: this.texture }, uPalette: { value: paints }, uPos: { value: new THREE.Vector3() }, uCell: { value: new THREE.Vector2() }, uFeet: { value: new THREE.Vector2() }, uRes: { value: new THREE.Vector2(1, 1) },
      uUpPerPx: { value: 0.03 }, uAhead: { value: 0 }, uScale: { value: 1 }, uUv: { value: new THREE.Vector4() }, uFlip: { value: 0 }, uTint: { value: new THREE.Vector3(1, 1, 1) },
      uLit: { value: this.lit ? 1 : 0 }, uLine: { value: 1 }, uOwn: { value: 0.12 }, uRight: { value: new THREE.Vector3(1, 0, 0) }, uUp: { value: new THREE.Vector3(0, 1, 0) }, uTowards: { value: new THREE.Vector3(0, 0, 1) },
      uCompact: { value: compact ? 1 : 0 }, uNorm: { value: null } };
    if (compact) {
      const nb = new Uint8Array(512 * 4);
      meta.compact.normals.forEach(([x, y], i) => nb.set([Math.round((x + 1) * 127.5), Math.round((y + 1) * 127.5), 0, 255], i * 4));
      const nt = new THREE.DataTexture(nb, 512, 1, THREE.RGBAFormat, THREE.UnsignedByteType);
      nt.magFilter = nt.minFilter = THREE.NearestFilter; nt.generateMipmaps = false; nt.colorSpace = THREE.NoColorSpace; nt.needsUpdate = true;
      this.uniforms.uNorm.value = nt;
      this.compact = { base: compact.base, sizes: new Map(), loading: new Set(), fetched: 0, onLoad };
    }
    const light = room ? room.glsl : "vec3 lightOn(vec3 n, vec3 at) { return vec3(1.0); }";
    this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ vertexShader: SPRITE_VERT, fragmentShader: spriteFrag(light), uniforms: this.uniforms }));
    this.mesh.frustumCulled = false;
    this.mesh.userData.bytes = 4 * 12 + 12;
    this._bytes = meta.sheet[0] * meta.sheet[1] * 4;
    this.sizes = Object.keys(meta.sizes).map(Number).sort((p, q) => q - p);
  }

  /** On the graphics card: the whole sheet, or (compact) the sizes loaded now. */
  get bytes() { return this.compact ? [...this.compact.sizes.values()].reduce((s, x) => s + x.w * x.h * 2, 0) : this._bytes; }

  /** (compact) Keep `ppm` and the sizes either side of it; let the rest go. */
  want(ppm) {
    const C = this.compact, k = this.sizes.indexOf(ppm), keep = new Set([ppm, this.sizes[k - 1], this.sizes[k + 1]].filter(Boolean));
    for (const s of keep) {
      if (C.sizes.has(s) || C.loading.has(s)) continue;
      const info = this.meta.compact.sizes[s];
      if (!info) continue;
      C.loading.add(s);
      loadPicture(`${C.base}/${s}.png`).then(({ data, w, h, fetched }) => {
        C.loading.delete(s); C.fetched += fetched;
        const t = new THREE.DataTexture(data, w, h, THREE.RGFormat, THREE.UnsignedByteType);
        t.internalFormat = "RG8"; t.magFilter = t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; t.colorSpace = THREE.NoColorSpace; t.unpackAlignment = 1; t.needsUpdate = true;
        C.sizes.set(s, { texture: t, w, h });
        C.onLoad?.();
      }).catch(() => C.loading.delete(s));
    }
    for (const [s, x] of C.sizes) if (!keep.has(s)) { x.texture.dispose(); C.sizes.delete(s); }
  }

  /** `ppm` must be one of the sheet's sizes. `scale`: a whole number to draw each sprite pixel as scale × scale picture pixels
   *  (zoomed past his largest size). `front`: is he coming towards the camera; `flip`: mirrored. */
  // `ahead`: how far towards the camera his card is drawn, as a share of the camera's depth (cottage.js works it out in metres)
  show({ pos, anim, frame, front, flip, tint, ppm, scale = 1, res, view = null, line = true, ahead = 0 }) {
    const m = this.meta, size = m.sizes[ppm], a = m.anims[anim] || m.anims.idle, u = this.uniforms;
    const [w, h] = size.cell, col = a.column + (frame % a.frames);
    if (this.compact) {
      // its own picture for this size, frames across, front then back down; not here yet: nothing drawn this time
      this.want(ppm);
      const got = this.compact.sizes.get(ppm);
      u.uSheet.value = got ? got.texture : null;
      u.uCell.value.set(got ? w : 0, got ? h : 0); u.uFeet.value.set(size.feet[0], size.feet[1]); u.uRes.value.set(res[0], res[1]);
      u.uPos.value.set(pos[0], pos[1], pos[2]);
      u.uUpPerPx.value = 1 / (ppm * scale * Math.cos(ELEVATION)); u.uScale.value = scale;
      if (got) u.uUv.value.set((col * w) / got.w, (front ? 0 : h) / got.h, w / got.w, h / got.h);
      u.uFlip.value = flip ? 1 : 0; u.uTint.value.set(tint[0], tint[1], tint[2]);
      u.uLine.value = line ? 1 : 0; u.uAhead.value = ahead;
      if (view) { u.uRight.value.copy(view.right); u.uUp.value.copy(view.up); u.uTowards.value.copy(view.from); }
      return;
    }
    u.uPos.value.set(pos[0], pos[1], pos[2]);
    u.uCell.value.set(w, h); u.uFeet.value.set(size.feet[0], size.feet[1]); u.uRes.value.set(res[0], res[1]);
    u.uUpPerPx.value = 1 / (ppm * scale * Math.cos(ELEVATION)); u.uScale.value = scale;
    u.uUv.value.set((col * w) / m.sheet[0], (size.y + (front ? 0 : h)) / m.sheet[1], w / m.sheet[0], h / m.sheet[1]);
    u.uFlip.value = flip ? 1 : 0;
    u.uTint.value.set(tint[0], tint[1], tint[2]);
    u.uLine.value = line ? 1 : 0; u.uAhead.value = ahead;
    if (view) { u.uRight.value.copy(view.right); u.uUp.value.copy(view.up); u.uTowards.value.copy(view.from); }
  }

  dispose() { this.texture?.dispose(); for (const [, x] of this.compact?.sizes || []) x.texture.dispose(); this.uniforms.uNorm.value?.dispose(); this.mesh.geometry.dispose(); this.mesh.material.dispose(); }
}

const FACE = { N: [0, -1], S: [0, 1], E: [1, 0], W: [-1, 0] };
const SETTLE_S = 0.7;   // how long sitting down takes, and getting up

/** An occupant going about their day. `step(seconds)` moves the clock on and him with it. */
export class Sim {
  constructor(level, who, grid, meta, { hoursPerSecond = 1 / 30, speed = 1.7 } = {}) {
    Object.assign(this, { level, who, grid, meta, hoursPerSecond, speed });
    this.day = who.day;
    this.stride = meta.walk.stride_m || Math.max(0.5, (meta.walk.seconds || 1) * 1.15);   // metres to one turn of the walk
    this.jump(this.day.from);
  }

  floorZ(floor) { return this.level.floors.find((f) => f.index === floor).z; }
  stopAt(hour) { let k = 0; this.day.stops.forEach((s, n) => { if (hour >= s.t0) k = n; }); return k; }

  /** Put the clock at an hour, and him where he would be standing by then. */
  jump(hour) {
    this.hour = Math.max(this.day.from, Math.min(this.day.to - 0.001, hour));
    this.stop = this.stopAt(this.hour);
    const at = spotOf(this.level, this.day.stops[this.stop].at);
    this.floor = at.floor; this.xz = [...at.at]; this.trip = null; this.walked = 0; this.since = 0;
    this.facing = FACE[this.day.stops[this.stop].face || "S"];
    this.arrived = true; this.phase = null; this.seated = !!this.day.stops[this.stop].seat;
    this.onStair = null; this.upper = false; this.lift = 0;   // moved by the clock off a stair, he is no longer on it
  }

  step(seconds) {
    this.hour += seconds * this.hoursPerSecond;
    this.since += seconds;
    if (this.hour >= this.day.to) { this.hour = this.day.from; }
    const want = this.stopAt(this.hour);
    // sitting down and getting up take a moment each: he does not leave a chair in one frame
    if (this.phase) {
      this.phase.t += seconds / SETTLE_S;
      if (this.phase.t < 1) return;
      this.seated = this.phase.kind === "down";
      this.phase = null; this.since = 0;
    }
    if (want !== this.stop && this.seated) { this.phase = { kind: "up", t: 0, stop: this.day.stops[this.stop] }; this.seated = false; return; }
    if (want !== this.stop) {
      this.stop = want;
      const to = spotOf(this.level, this.day.stops[want].at);
      this.trip = tripBetween(this.grid, { floor: this.floor, at: this.xz }, to);
      this.leg = 0; this.point = 0; this.along = 0; this.arrived = !this.trip;
      if (!this.trip) { this.floor = to.floor; this.xz = [...to.at]; }
    }
    let left = this.arrived ? 0 : this.speed * seconds;
    while (left > 0 && this.trip) {
      const leg = this.trip[this.leg];
      if (!leg) {
        this.trip = null; this.arrived = true; this.since = 0; this.facing = FACE[this.day.stops[this.stop].face || "S"];
        if (this.day.stops[this.stop].seat) this.phase = { kind: "down", t: 0, stop: this.day.stops[this.stop] };
        break;
      }
      if (leg.stair) {
        const a = leg.up ? leg.stair.foot : leg.stair.head, b = leg.up ? leg.stair.head : leg.stair.foot, len = Math.hypot(b[0] - a[0], b[1] - a[1]);
        const go = Math.min(left * 0.6, len - this.along);
        this.along += go; left -= go / 0.6; this.walked += go;
        const f = this.along / len;
        this.xz = [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
        this.facing = [Math.sign(Math.round(b[0] - a[0])), Math.sign(Math.round(b[1] - a[1]))];
        // on the stair he rises with it, and belongs to the upper floor once he is past half way
        const rise = (f - 0.08) / 0.84;
        this.lift = (leg.stair.to - leg.stair.from) * Math.max(0, Math.min(1, leg.up ? rise : 1 - rise));
        this.floor = leg.stair.floors[0]; this.onStair = leg.stair; this.upper = (leg.up ? f : 1 - f) > 0.55;
        if (this.along >= len - 1e-6) { this.floor = leg.up ? leg.stair.floors[1] : leg.stair.floors[0]; this.lift = 0; this.onStair = null; this.upper = false; this.leg++; this.point = 0; this.along = 0; }
        continue;
      }
      this.floor = leg.floor;
      const a = leg.pts[this.point], b = leg.pts[this.point + 1];
      if (!b) { this.leg++; this.point = 0; this.along = 0; continue; }
      const len = Math.abs(b[0] - a[0]) + Math.abs(b[1] - a[1]);
      const go = Math.min(left, len - this.along);
      this.along += go; left -= go; this.walked += go;
      const f = len ? this.along / len : 1;
      this.xz = [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
      if (len) this.facing = [Math.sign(b[0] - a[0]), Math.sign(b[1] - a[1])];
      if (this.along >= len - 1e-6) { this.point++; this.along = 0; }
    }
  }

  /** Where he is and how he is drawn, now. */
  state() {
    const stop = this.day.stops[this.stop], walking = !this.arrived;
    let xz = this.xz, lift = this.onStair ? this.lift : 0, floor = this.floor, settling = null;
    if (this.phase && this.meta.anims.settle) {
      // between standing by the chair and sitting in it: the same share of the way across, and that frame of the way down
      const seat = spotOf(this.level, this.phase.stop.seat), stood = spotOf(this.level, this.phase.stop.at);
      const t = this.phase.kind === "down" ? this.phase.t : 1 - this.phase.t;
      xz = [stood.at[0] + (seat.at[0] - stood.at[0]) * t, stood.at[1] + (seat.at[1] - stood.at[1]) * t]; lift = (this.phase.stop.seat.h || 0) * t;
      settling = Math.max(0, Math.min(this.meta.anims.settle.frames - 1, Math.floor(t * this.meta.anims.settle.frames)));
      this.facing = FACE[this.phase.stop.face || "S"];
    } else if (!walking && stop.seat && this.seated) { const seat = spotOf(this.level, stop.seat); xz = seat.at; lift = stop.seat.h || 0; }
    const base = standAt(this.level, floor, xz[0], xz[1]);
    const anims = this.meta.anims, anim = settling !== null ? "settle" : walking ? "walk" : stop.seat && !this.seated ? "idle" : anims[stop.pose] ? stop.pose : "idle";
    const a = anims[anim];
    const frame = settling !== null ? settling : walking ? Math.floor((this.walked / this.stride) * a.frames) % a.frames : Math.floor(this.since / (a.seconds / a.frames)) % a.frames;
    return { pos: [xz[0], base + lift, xz[1]], floor: this.onStair && this.upper ? this.onStair.floors[1] : floor, walking, anim, frame, facing: this.facing, stop, hour: this.hour, seated: !!(settling !== null || (!walking && stop.seat && this.seated)),
      says: walking ? { going: true, title: stop.label } : { going: false, title: stop.moodlet?.title || stop.label, why: stop.moodlet?.why, need: stop.moodlet?.need, score: stop.moodlet?.score } };
  }
}
