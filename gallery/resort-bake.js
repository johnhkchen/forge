// The resort: a rigged, walking figure pictured as a sheet of flat cards. Run once a figure by
// scripts/resort/bake_cards.py in a headless Chrome; the resort never loads the rig (except the one puppet on the
// capture stage, which is the point of that room).
//
// The dollhouse's sprites (cottage-sprites.js) are pictured from its one fixed camera. The resort's eye goes
// anywhere, so a figure is pictured from several sides, a little above eye level. Most people are pictured from two:
// from the front, a quarter turned, and from behind, a quarter turned; the other two quarters are those in a mirror,
// and the card turns over like paper between them. A figure may be pictured from more sides (`views`, in degrees
// round from its front towards its right: the visitor has the front, both quarters, the right side and the back);
// every side but the dead front and the dead back is mirrored for the figure's left. The page shows the side
// nearest to how the figure is turned to the eye (resort-engine.js `Card.look`).
//
// What a sheet is: every frame the same size, in rows; one byte a pixel, the number of a colour in the figure's own
// short palette (0 nothing, 1 the paper edge round a figure, 2 the line inside it). The palette is in the .json, so
// a colourway is a palette, and a sheet costs a quarter of what a picture of the same size would.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { paintFaces, makeTools, FACE_OF, FACE_FIX } from "./resort-faces.js";

const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1);
const QUARTER = 35, ABOVE = 12 * Math.PI / 180;
// the sides a figure is pictured from, unless told otherwise: the front quarter and the back quarter
export const VIEWS = [QUARTER, 180 - QUARTER];
const VIEW_NAMES = { 0: "front", 90: "side", 180: "back" };
const viewName = (deg) => VIEW_NAMES[deg] ?? (deg < 90 ? "front-quarter" : "back-quarter");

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
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
// The run. One leg's ankle through the twelve frames: [forward, in half-lengths of the stride on the ground; up, in leg
// lengths; toes let down, in degrees]. Frames 0 to 2 are on the ground and go back by one half-length each frame.
const RUN = {
  half: 0.4,
  ankle: [[1, 0, -8], [0, 0, 0], [-1, 0.02, 20], [-1.6, 0.14, 44], [-1.6, 0.42, 62], [-1.0, 0.55, 52], [-0.2, 0.52, 30], [0.7, 0.42, 12], [1.4, 0.36, 0], [1.8, 0.28, -10], [1.85, 0.17, -14], [1.55, 0.07, -12]],
  body: [-0.1, -0.115, -0.095, -0.05, -0.02, -0.055],   // the hips ride a little low; lowest as the leg takes the weight, highest in the air
};
// an arm held up beside the head from the T-pose: the upper arm `up` degrees above level, the forearm `fore` degrees from level (90 is straight up)
function raise(b, side, up, fore) {
  const s = side === "l" ? 1 : -1;
  turn(b, "upper_arm_" + side, Z, s * up);
  turn(b, "forearm_" + side, Z, s * (fore - up));
}

// The poses the pipeline's walk does not give, built from the T-pose by turning bones. The figure faces +Z, its left is +X.
// The cards are pictured from the figure's right, a quarter round: so the LEFT arm is the far one, and what it holds out in
// front shows clear of the body (the near arm, held out, crosses the chest and hides the face). The working hand is the left;
// the archivist, who is seen from behind at her cabinet, works with her right for the same reason.
// name: [frames, seconds for the loop, (bones, frame, frames, rest) => void, uses the walk clip]
export const POSES = {
  walk: [8, 0, null, true],
  // the run, twelve frames, made from the rest pose (not from the walk): each ankle is put where a runner's is, and
  // the knee follows. A step is six frames: three on the ground (the foot lands ahead, passes under, pushes off
  // behind, going back the same distance each frame, so the ground can pass under it without sliding) and three in
  // the air. The arms swing against the legs with the elbows bent. Returns how far the whole figure is lifted.
  run: [12, 0.64, (b, k, n) => {
    const at = (name) => b[name].getWorldPosition(new THREE.Vector3());
    const tilt = (from, to) => Math.atan2(to.z - from.z, from.y - to.y), far = (from, to) => Math.hypot(to.z - from.z, to.y - from.y);
    const hip0 = at("thigh_l"), knee0 = at("shin_l"), ankle0 = at("foot_l"), leg = hip0.y - ankle0.y, half = leg * RUN.half;
    const step = k % 6, body = leg * RUN.body[step];
    const lean = [];
    for (const [side, shift] of [["l", 0], ["r", 6]]) {
      const hip = at("thigh_" + side), knee = at("shin_" + side), ankle = at("foot_" + side);
      const l1 = far(hip, knee), l2 = far(knee, ankle), t1 = tilt(hip, knee), t2 = tilt(knee, ankle);
      const [z, up, toe] = RUN.ankle[(k + shift) % 12];
      // where the ankle goes, from the hip: forward, and down
      let dz = z * half, dy = -(hip.y - ankle.y) + up * leg - body;
      const reach = Math.hypot(dz, dy), most = (l1 + l2) * 0.985;
      if (reach > most) { dz *= most / reach; dy *= most / reach; }
      const d = Math.hypot(dz, dy), a1 = Math.atan2(dz, -dy) + Math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1));   // the thigh: the knee leads
      const kz = Math.sin(a1) * l1, ky = -Math.cos(a1) * l1, a2 = Math.atan2(dz - kz, ky - dy);                                    // the shin, from the knee to the ankle
      const deg = 180 / Math.PI;
      turn(b, "thigh_" + side, X, -(a1 - t1) * deg);
      turn(b, "shin_" + side, X, -((a2 - t2) - (a1 - t1)) * deg);
      turn(b, "foot_" + side, X, (a2 - t2) * deg + toe);   // the foot level again, then the toes let down
      lean.push(z);
    }
    // the arms against the legs: the left arm is forward when the left leg is back
    for (const [side, legZ] of [["l", lean[0]], ["r", lean[1]]]) {
      const f = clamp(-legZ / 1.6, -1, 1);   // 1: this arm forward; -1: back
      arm(b, side, 79, 4 + 34 * f, 78 + 10 * f, 5 * Math.max(0, f));
    }
    const twist = clamp(-lean[0] / 1.6, -1, 1) * 7;   // the shoulders turn with the arms
    turn(b, "spine", X, 9); turn(b, "chest", Y, -twist); turn(b, "head", Y, twist); turn(b, "head", X, -6);
    return body;
  }, false, true],
  // walking with something held against the chest in both arms
  carry: [8, 0, (b, k, n, rest) => { rest("upper_arm_l", "upper_arm_r", "forearm_l", "forearm_r", "shoulder_l", "shoulder_r", "hand_l", "hand_r"); arm(b, "l", 80, 24, 58, 6); arm(b, "r", 80, 24, 58, 6); }, true],
  idle: [2, 2.6, (b, k) => { arm(b, "l", 74); arm(b, "r", 74); if (k) { turn(b, "chest", X, 2.5); turn(b, "head", X, 2.5); } }],
  jump: [2, 0.5, (b, k) => {
    if (!k) { arm(b, "l", -38); arm(b, "r", -38); turn(b, "thigh_l", X, -42); turn(b, "shin_l", X, 62); turn(b, "thigh_r", X, -18); turn(b, "shin_r", X, 30); turn(b, "chest", X, -4); }
    else { arm(b, "l", 8, 10); arm(b, "r", 8, 10); turn(b, "thigh_l", X, -10); turn(b, "thigh_r", X, 12); turn(b, "shin_r", X, 14); turn(b, "chest", X, 6); }
  }],
  sit: [1, 1, (b) => { turn(b, "thigh_l", X, -84); turn(b, "thigh_r", X, -84); turn(b, "shin_l", X, 84); turn(b, "shin_r", X, 84); arm(b, "l", 66, 10, 50); arm(b, "r", 66, 10, 50); }],
  // a hand-off: both hands held out with it, and a little bow
  hand: [4, 1.6, (b, k, n) => { const t = [0, 0.7, 1, 0.7][k]; arm(b, "l", 80, 32 + 12 * t, 42 - 8 * t, -8); arm(b, "r", 80, 32 + 12 * t, 42 - 8 * t, -8); turn(b, "chest", X, 3 + 5 * t); turn(b, "head", X, -4 * t); }],
  // a wave: the near arm up beside the head, the forearm upright and swinging from the elbow like a windscreen wiper
  wave: [6, 1.1, (b, k, n) => { const w = wave(k, n); arm(b, "l", 76); raise(b, "r", 30 + 4 * w, 76 + 22 * w); turn(b, "hand_r", Z, 8 * w); turn(b, "chest", Z, 2.5); turn(b, "head", Z, 5); }],
  // the producer: the far arm pointing the way, the clipboard held to the chest in the near one
  point: [4, 2.0, (b, k, n) => { const t = [0, 1, 1, 0.5][k]; arm(b, "l", 86, 96 + 14 * t, 3, -46); arm(b, "r", 78, 26, 84, 34); turn(b, "chest", X, -2 * t); turn(b, "head", X, -4 * t); }],
  pose: [4, 1.6, (b, k, n) => { arm(b, "l", -30 - 18 * wave(k, n), 8, 12); arm(b, "r", 40 + 18 * wave(k, n), 30, 20); turn(b, "chest", Z, 6 * wave(k, n)); turn(b, "thigh_l", X, -16 - 10 * wave(k, n)); turn(b, "shin_l", X, 26 + 12 * wave(k, n)); }],
  // at an easel: the brush held out at arm's length, up and down the canvas; the palette on the other arm
  paint: [6, 2.0, (b, k, n) => { const w = wave(k, n); arm(b, "l", 84, 40 + 7 * w, 44 + 16 * w, -36); arm(b, "r", 80, 22, 52, 4); turn(b, "chest", X, -2); turn(b, "head", X, -2 - 4 * w); }],
  // at the turntable: the mallet lifted and brought down on the clay, the other hand steadying it
  sculpt: [6, 1.5, (b, k, n) => { const t = [0.15, 0.6, 1, 0.55, 0, 0][k]; arm(b, "l", 82, 40 + 14 * t, 26 + 70 * t, -32); arm(b, "r", 78, 50, 12, 6); turn(b, "chest", X, 11 - 5 * t); turn(b, "head", X, 9 - 3 * t); }],
  // a wide brush drawn slowly up the piece, the paint tin hanging from the other hand
  finish: [6, 2.2, (b, k, n) => { const t = [0, 0.25, 0.5, 0.75, 1, 0.5][k]; arm(b, "l", 84, 26 + 26 * t, 8 + 22 * t, -36); arm(b, "r", 80, 6, 8); turn(b, "chest", X, 9 - 9 * t); turn(b, "head", X, 8 - 10 * t); turn(b, "thigh_l", X, -8 + 8 * t); turn(b, "shin_l", X, 14 - 14 * t); turn(b, "thigh_r", X, -8 + 8 * t); turn(b, "shin_r", X, 14 - 14 * t); }],
  // a joint done up: the spanner swung up and down on it, the other hand holding the piece still
  fit: [6, 1.4, (b, k, n) => { const w = wave(k, n); arm(b, "l", 84, 42, 40 + 18 * w, -34); arm(b, "r", 78, 54, 14, 2); turn(b, "chest", X, 6); turn(b, "head", X, 8 + 3 * w); }],
  // bent over the desk: the pencil going to and fro, the other hand flat on the paper
  draw: [6, 1.3, (b, k, n) => { const w = wave(k, n); arm(b, "l", 82, 30 + 4 * w, 52, -26 + 9 * w); arm(b, "r", 80, 30, 46, 4); turn(b, "chest", X, 9); turn(b, "head", X, 7 + 2 * w); }],
  // at the cabinet: a card lifted to a high drawer, slid in, and the hand brought down for the next
  file: [6, 3.0, (b, k) => { const t = [0, 0.5, 1, 1, 0.5, 0][k], push = k === 3 ? 10 : 0; arm(b, "l", 76, 8, 12); arm(b, "r", 80, 52 + 62 * t + push, 46 - 40 * t); turn(b, "head", X, 6 - 16 * t); turn(b, "chest", X, 3 - 5 * t); }],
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
export async function bakeCards({ url, id, height = null, ppm = 128, sample = 3, anims = ["walk", "idle"], views = VIEWS, colours = 28, head = 1.0, faces = true, tools = true }) {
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
  // the faces drawn by hand (one picture of the figure for each expression), and the tools of the trade in the hands
  const drawn = meshes.map((m) => (faces ? paintFaces(m, bones, FACE_FIX[id] ?? {}) : null));
  const show = tools ? makeTools(bones, root, steps, id, tall) : () => {};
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
    const up = fn ? fn(bones, k, n,
      (...names) => { for (const nm of names) { const r = restOf[nm]; if (r) r[0].quaternion.copy(r[2]); } root.updateMatrixWorld(true); },
      // more(times, ...names): those bones turned that many times as far from rest as the walk has them
      (times, ...names) => { for (const nm of names) { const r = restOf[nm]; if (r) r[0].quaternion.slerpQuaternions(r[2], r[0].quaternion.clone(), times); } root.updateMatrixWorld(true); }) : 0;
    if (typeof up === "number") root.position.y += up;
    if (name === "sit") root.position.y -= hipsRest.y - knee - 0.02;
    if (name === "jump") root.position.y += 0;
    if (head !== 1 && bones.head) bones.head.scale.setScalar(head);
    const kind = FACE_OF[name] || "smile";
    for (const d of drawn) if (d) d.wear(kind);
    show(name);
    root.updateMatrixWorld(true);
  };

  scene.add(new THREE.AmbientLight(0xffffff, 2.05));
  const sun = new THREE.DirectionalLight(0xffffff, 1.15);
  scene.add(sun);
  const renderer = new THREE.WebGLRenderer({ antialias: false, alpha: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1);
  renderer.setClearColor(0x000000, 0);

  // every frame is pictured in a roomy cell first; the sheet's cell is then cut to what the frames really use
  const S = sample, roomW = Math.ceil((Math.max(2.2, tall * 1.4) * ppm) / 2) * 2, roomH = Math.ceil((tall * 1.22 + 0.25) * ppm), feetRow = Math.round(0.12 * ppm);
  renderer.setSize(roomW * S, roomH * S, false);
  const camera = new THREE.OrthographicCamera(-roomW / (2 * ppm), roomW / (2 * ppm), (roomH - feetRow) / ppm, -feetRow / ppm, 0.1, 60);
  const gl = renderer.getContext(), big = new Uint8Array(roomW * S * roomH * S * 4);
  const list = anims.map((name) => [name, POSES[name][0], POSES[name][1]]), perView = list.reduce((sum, a) => sum + a[1], 0);
  const frames = [];   // { rgb: Float32Array(roomW * roomH * 3), solid: Uint8Array }
  const limbs = {};    // pose: { feet: [[left forward, left up, right forward, right up] a frame], hands: [[left forward, right forward] a frame] }, in metres
  for (let view = 0; view < views.length; view++) {
    // from the figure's front, turned round towards its right by so many degrees (35: a quarter in front; 90: its right side; 180: its back)
    const az = views[view] * Math.PI / 180;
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
        if (!view && (POSES[name][3] || POSES[name][4]) && bones.foot_l && bones.foot_r && bones.hand_l && bones.hand_r) {
          const at = (nm) => bones[nm].getWorldPosition(new THREE.Vector3()), fl = at("foot_l"), fr = at("foot_r"), r3 = (v) => +v.toFixed(3);
          (limbs[name] ||= { feet: [], hands: [] }).feet.push([r3(fl.z), r3(fl.y), r3(fr.z), r3(fr.y)]);
          limbs[name].hands.push([r3(at("hand_l").z), r3(at("hand_r").z)]);
        }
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
    views: views.length === 2 && views[0] === QUARTER && views[1] === 180 - QUARTER ? ["front", "back"] : views.map(viewName), view_deg: views, quarter_deg: views[0], above_deg: 12, mirrored: true, frames: perView, anims: {}, sheet: [sheetW, sheetH], cols,
    palette: ["#000000", "#fff6e6", hexOf(line), ...centres.map(hexOf)], walk: { seconds: clip ? +clip.duration.toFixed(3) : 1, scale: +scale.toFixed(4) }, memory_mb: +((sheetW * sheetH) / 1e6).toFixed(3) };
  let col = 0;
  for (const [name, count, seconds] of list) {
    meta.anims[name] = { col, frames: count, seconds: POSES[name][3] ? meta.walk.seconds : seconds };
    if (limbs[name]) Object.assign(meta.anims[name], gait(limbs[name]), { limbs: limbs[name] });
    col += count;
  }
  const first = drawn.find((d) => d);
  return { png: canvas.toDataURL("image/png"), meta, faces: first ? first.shots : null, found: first ? first.found : null };
}

const clampByte = (v) => Math.min(255, Math.max(0, v));

/**
 * What a cycle of steps covers, read off the feet: { stride, phase }.
 * stride: how far the ground goes by in one cycle if the foot on the ground is not to slide: how far that foot goes
 * back from one frame to the next while it is down, times the frames. phase: where in the cycle (0 to 1) the left
 * foot is furthest ahead of the right, so two gaits can be kept in step.
 */
export function gait(limbs) {
  const feet = limbs.feet, n = feet.length;
  const low = Math.min(...feet.map((f) => Math.min(f[1], f[3]))), down = (y) => y - low < 0.03;
  let back = 0, count = 0;
  for (let k = 0; k < n; k++) {
    const a = feet[k], b = feet[(k + 1) % n];
    for (const [z, y] of [[0, 1], [2, 3]]) if (down(a[y]) && down(b[y]) && a[z] > b[z]) { back += a[z] - b[z]; count++; }
  }
  // the first wave of (left forward - right forward) round the cycle: where it peaks
  let re = 0, im = 0;
  feet.forEach((f, k) => { const d = f[0] - f[2], t = (k / n) * Math.PI * 2; re += d * Math.cos(t); im += d * Math.sin(t); });
  const phase = ((Math.atan2(im, re) / (Math.PI * 2)) % 1 + 1) % 1;
  return { stride: count ? +((back / count) * n).toFixed(3) : 0, phase: +phase.toFixed(3) };
}
