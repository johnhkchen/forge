// Cottage: a level of the dollhouse game, drawn the way the game will draw it ("Plan, the toy").
//
//   #/cottage/<level>     cottage/levels/<level>.json, with cottage/catalogue.json
//
// How it is drawn, and why it is cheap enough for a mid- to low-range phone:
//   small     the whole picture is drawn small (about 300 pixels across on a phone) and blown up with square
//             pixels by the browser, so the graphics card fills a tenth of the pixels the screen has
//   few       everything authored (ground, paths, fences, floors, walls, roofs, the far resort) is ONE batch;
//             every catalogue piece that stands still is one more, on one shared sheet of small pictures; the
//             pieces that move (the occupants, the reindeer) are a third. A cutaway is a list of numbers the
//             shader reads (which walls and roofs are put away), not a rebuild
//   still     nothing is drawn unless something changed. With the idle loops on, twelve pictures a second
//   fixed     the camera stands at one of four corners and never in between
//   light     one sun or moon by the hour, lamps and fires as a short list the shader walks, in bands
//
// gallery/cottage-build.js turns the level into the batches; this file draws them and is the page.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { forCottage, loadCatalogue, paintsOf, swapColour, swapPixels } from "./catalogue.js";
import { Geo, GROUP, SHADOW_UP, authoredPiece, buildWorld, lightsOf, loopAt, piecesOf, pointOn, showFor, roomBox, groundAt, walkGrid } from "./cottage-build.js";
import { SIZES, Sim, Walker } from "./cottage-sprites.js";
import { CameraRig, PEEL_NAMES, ICONS, layoutConsole, pixelScale, viewerChrome, wireCamera } from "./cottage-controls.js";
import { DISPLAYS, Display, rememberDisplay, rememberedDisplay } from "./cottage-display.js";
import { LOOKS, WoodGeo, joineryPiece, loadPaint, loadWood, remapToSpecies, woodLines, woodMesh } from "./cottage-wood.js";
import { CardSet } from "./cottage-cards.js";
import { Impostors } from "./cottage-impostors.js";

const LIGHTS = 28;          // the most lamps and fires a level may have (the shader's list is this long)
const TICK = 1 / 12;        // the idle loops move twelve times a second
const ELEVATION = 30;       // the camera looks down at this angle: a 2:1 pixel slope
const BUDGET = { memory_mb: 70, calls: 40, triangles: 200000, frame_ms: 33.3, slower: 12 }; // a mid- to low-range phone

const VERT = /* glsl */ `
  attribute vec4 color;
  attribute vec4 aData;       // cutaway group, the light it glows with (0 none), glass flag, haze
  uniform float uShow[${GROUP.count}];
  uniform float uTime;
  varying vec3 vCol; varying vec3 vN; varying vec3 vW; varying vec3 vFx;
  #ifdef USE_SHEET
    varying vec2 vUv;
  #endif
  #ifdef USE_LOOPS
    attribute vec3 aPivot; attribute vec3 aAxis; attribute vec4 aLoop;   // loop: kind, size, period, phase
  #endif
  void main() {
    vec3 p = position; vec3 n = normal;
    #ifdef USE_LOOPS
      if (aLoop.x > 0.5) {
        float s = sin(6.28318 * (uTime / aLoop.z + aLoop.w));
        if (aLoop.x > 1.5 && aLoop.x < 2.5) {
          p = aPivot + (p - aPivot) * (1.0 + aLoop.y * (0.5 + 0.5 * s));          // breathe: swell about a point
        } else {
          float a = aLoop.y * (aLoop.x < 1.5 ? (0.5 + 0.5 * s) * (0.5 + 0.5 * s) : s); // nod (down and back) or sway
          vec3 r = p - aPivot; float c = cos(a), d = sin(a);
          p = aPivot + r * c + cross(aAxis, r) * d + aAxis * dot(aAxis, r) * (1.0 - c);
          n = n * c + cross(aAxis, n) * d + aAxis * dot(aAxis, n) * (1.0 - c);
        }
      }
    #endif
    vW = p; vN = n; vCol = color.rgb; vFx = vec3(aData.y, aData.z, aData.w / 255.0);
    #ifdef USE_SHEET
      vUv = uv;
    #endif
    gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
    if (uShow[int(aData.x + 0.5)] < 0.5) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);    // put away: off the picture
  }`;

// The light on a surface: which way it faces and where it is in, light out. One piece of shader, used by everything
// that is lit: the Build pieces, the furniture, and Santa's sprite (which hands it the facing its sheet holds).
export const LIGHT_GLSL = /* glsl */ `
  uniform vec3 uSunDir, uSunCol, uSkyCol, uGroundCol;
  uniform vec4 uLPos[${LIGHTS}];     // where, and how far it reaches
  uniform vec4 uLCol[${LIGHTS}];     // colour times how bright it is now; w: 1 for a light indoors
  uniform vec4 uLBox[${LIGHTS}];     // the room it is in (x0, z0, x1, z1)
  uniform vec2 uLY[${LIGHTS}];       // and that room's floor to ceiling
  uniform int uCount;
  vec3 lightOn(vec3 n, vec3 at) {
    float d = dot(n, uSunDir);
    float band = d > 0.5 ? 1.0 : d > 0.0 ? 0.55 : 0.0;                             // three flat tones
    vec3 light = mix(uGroundCol, uSkyCol, n.y * 0.5 + 0.5) + uSunCol * band;
    for (int i = 0; i < ${LIGHTS}; i++) {
      if (i >= uCount) break;
      vec3 to = uLPos[i].xyz - at;
      float far = length(to);
      float reach = clamp(1.0 - far / uLPos[i].w, 0.0, 1.0);
      if (reach <= 0.0) continue;
      float inX = step(uLBox[i].x, at.x) * step(at.x, uLBox[i].z) * step(uLBox[i].y, at.z) * step(at.z, uLBox[i].w);
      float inY = step(uLY[i].x, at.y) * step(at.y, uLY[i].y);
      // a lamp indoors lights its own room, and spills a little onto the snow outside
      float where = inX * inY + (1.0 - inX) * inY * step(0.5, n.y) * 0.4 * uLCol[i].w;
      float facing = max(dot(n, to / far), 0.0) * 0.65 + 0.35;
      light += uLCol[i].rgb * floor(reach * sqrt(reach) * facing * 5.0 + 0.5) / 5.0 * where;
    }
    return light;
  }
  #ifdef GBUF
    // the impostor bake (gallery/cottage-impostors.js): what a pixel is made of, not how it is lit. Pass 1: its paint, and
    // the light it glows with, glass and rope as flags; pass 2: which way it faces, and its haze; pass 3: how far away it is
    uniform float uGbuf;
    vec4 gbufOut(vec3 base, vec3 n, float glowWith, float glass, float rope, float haze) {
      if (uGbuf < 1.5) return vec4(base, (floor(glowWith + 0.5) + glass * 32.0 + rope * 64.0) / 255.0);
      if (uGbuf < 2.5) {   // the facing as an octahedron, 12 bits a side
        vec2 o = n.xy / (abs(n.x) + abs(n.y) + abs(n.z));
        if (n.z < 0.0) o = (1.0 - abs(o.yx)) * vec2(o.x >= 0.0 ? 1.0 : -1.0, o.y >= 0.0 ? 1.0 : -1.0);
        vec2 q = floor((o * 0.5 + 0.5) * 4095.0 + 0.5), hi = floor(q / 16.0);
        return vec4(hi.x, (q.x - hi.x * 16.0) * 16.0 + floor(q.y / 256.0), q.y - floor(q.y / 256.0) * 256.0, floor(haze * 255.0 + 0.5)) / 255.0;
      }
      float v = floor(gl_FragCoord.z * 16777215.0), r = floor(v / 65536.0), g = floor((v - r * 65536.0) / 256.0);
      return vec4(r, g, v - r * 65536.0 - g * 256.0, 255.0) / 255.0;
    }
  #endif`;

const FRAG = /* glsl */ `
  precision highp float;             // places are in metres across a 30 m site: a phone's medium precision would band the lamplight
  uniform vec3 uHazeCol;
  uniform float uGlow[${LIGHTS + 2}];
  varying vec3 vCol; varying vec3 vN; varying vec3 vW; varying vec3 vFx;
  #ifdef USE_SHEET
    uniform sampler2D uSheet; varying vec2 vUv;
  #endif
  ${LIGHT_GLSL}
  void main() {
    vec3 base = vCol;
    #ifdef USE_SHEET
      base *= texture2D(uSheet, vUv).rgb;
    #endif
    vec3 n = normalize(vN);
    #ifdef BOTH_SIDES
      if (!gl_FrontFacing) n = -n;      // a thin piece's skin can face either way: light whichever side is seen
    #endif
    #ifdef GBUF
      gl_FragColor = gbufOut(base, n, vFx.x, step(0.5, vFx.y), 0.0, vFx.z); return;
    #endif
    float glow = uGlow[int(vFx.x + 0.5)];
    if (vFx.y > 0.5) base = mix(vec3(0.42, 0.52, 0.66), base, glow);               // window glass: sky by day, lamplight by night
    vec3 col = base * lightOn(n, vW) + base * glow * (vFx.x > 0.5 ? 1.0 : 0.0) * (vFx.y > 0.5 ? 0.9 : 0.75);
    col = mix(col, uHazeCol, vFx.z);
    gl_FragColor = vec4(floor(col * 28.0 + 0.5) / 28.0, 1.0);                      // a few levels a colour, like a palette
  }`;

// The line, when everything has one: drawn on the finished picture, one picture pixel wide, wherever a thing stands
// in front of what is behind it, and never one flat colour: each pixel of it is a darker shade of the thing's own.
const LINE_FRAG = /* glsl */ `
  precision highp float;
  uniform sampler2D tColour, tDepth; uniform vec2 uPx; uniform float uSpan, uStep; varying vec2 vUv;
  void main() {
    vec4 c = texture2D(tColour, vUv);
    float d = texture2D(tDepth, vUv).r;
    float behind = max(max(texture2D(tDepth, vUv + vec2(uPx.x, 0.0)).r, texture2D(tDepth, vUv - vec2(uPx.x, 0.0)).r), max(texture2D(tDepth, vUv + vec2(0.0, uPx.y)).r, texture2D(tDepth, vUv - vec2(0.0, uPx.y)).r));
    float edge = step(uStep, (behind - d) * uSpan) * step(behind, 0.99999) ;   // a step back to something: where the land ends there is nothing behind, and no line
    #ifdef BAKED_LINES
      // a backdrop's pixel (gallery/cottage-impostors.js) brings its outline baked from the full depth: used where it and
      // the four beside it are all backdrop (alpha under 0.75); where a toon meets it, the line is found here as ever
      float a4 = max(max(texture2D(tColour, vUv + vec2(uPx.x, 0.0)).a, texture2D(tColour, vUv - vec2(uPx.x, 0.0)).a), max(texture2D(tColour, vUv + vec2(0.0, uPx.y)).a, texture2D(tColour, vUv - vec2(0.0, uPx.y)).a));
      if (c.a < 0.75 && a4 < 0.75) edge = c.a < 0.375 ? 1.0 : 0.0;
    #endif
    gl_FragColor = vec4(c.rgb * mix(vec3(1.0), vec3(0.50, 0.44, 0.56), edge), 1.0);
  }`;

const SHADOW_VERT = /* glsl */ `
  attribute vec4 aData; uniform float uShow[${GROUP.count}];
  void main() {
    gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0);
    if (uShow[int(aData.x + 0.5)] < 0.5) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  }`;

// Snow, the Z's over a sleeper and chimney smoke: single pixels, placed by the shader.
const DOT_VERT = /* glsl */ `
  attribute vec2 aOff; attribute vec4 aDot;      // a pixel offset; kind, phase, speed, size
  uniform float uTime; uniform vec2 uRes; uniform vec3 uTint[3]; uniform float uOn[3]; uniform float uFly;
  varying vec4 vCol;
  void main() {
    vec3 p = position; float k = fract(uTime * aDot.z + aDot.y); float a = 1.0;
    if (aDot.x < 0.5 && uFly > 0.5) {
      // a summer night's fireflies instead of snow: low over the grass, drifting, each blinking on its own beat
      p.y = 0.35 + 1.1 * fract(aDot.y * 7.31) + 0.2 * sin(uTime * 0.9 + aDot.y * 30.0);
      p.x += sin(uTime * 0.31 + aDot.y * 21.0) * 0.7; p.z += cos(uTime * 0.27 + aDot.y * 17.0) * 0.7;
      a = uOn[0] * smoothstep(0.35, 0.9, sin(uTime * (1.1 + aDot.z * 9.0) + aDot.y * 53.0));
    } else if (aDot.x < 0.5) { p.y = position.y - k * 9.0; p.x += sin(uTime * 0.7 + aDot.y * 40.0) * 0.35; a = uOn[0]; }
    else if (aDot.x < 1.5) { p.y += k * 0.7; a = uOn[1] * step(k, 0.85); }
    else { p += vec3(k * 0.9, k * 2.4, 0.0); a = uOn[2] * (1.0 - k) * 0.7; }
    vec4 at = projectionMatrix * viewMatrix * vec4(p, 1.0);
    vec2 px = aOff + (aDot.x > 0.5 && aDot.x < 1.5 ? vec2(k * 7.0, 0.0) : vec2(0.0));
    at.xy = (floor(at.xy * uRes * 0.5) + 0.5 + px) / (uRes * 0.5);
    gl_Position = at; gl_PointSize = aDot.x > 1.5 ? aDot.w + k * 3.0 : aDot.w;
    vCol = vec4(uTint[int(aDot.x + 0.5)], a);
  }`;
const DOT_FRAG = /* glsl */ `precision mediump float; varying vec4 vCol; void main() { if (vCol.a < 0.02) discard; gl_FragColor = vCol; }`;

// The sky and the sun by the dusk slider: mid-afternoon, golden hour, dusk, night.
const SKY = [
  { t: 0.0, sun: [0.60, 0.55, 0.46], sky: [0.58, 0.62, 0.72], ground: [0.44, 0.45, 0.52], haze: [0.72, 0.80, 0.90], high: 44 },
  { t: 0.4, sun: [0.80, 0.52, 0.30], sky: [0.56, 0.50, 0.60], ground: [0.40, 0.36, 0.46], haze: [0.95, 0.72, 0.58], high: 16 },
  { t: 0.62, sun: [0.42, 0.24, 0.30], sky: [0.36, 0.34, 0.54], ground: [0.24, 0.24, 0.40], haze: [0.56, 0.42, 0.60], high: 7 },
  { t: 0.8, sun: [0.10, 0.11, 0.20], sky: [0.22, 0.24, 0.44], ground: [0.14, 0.16, 0.30], haze: [0.20, 0.20, 0.40], high: 30 },
  { t: 1.0, sun: [0.08, 0.10, 0.20], sky: [0.15, 0.18, 0.36], ground: [0.09, 0.11, 0.24], haze: [0.09, 0.11, 0.25], high: 40 },
];
function skyAt(t) {
  const k = Math.max(1, SKY.findIndex((s) => s.t >= t));
  const a = SKY[k - 1], b = SKY[k], f = (t - a.t) / (b.t - a.t);
  const mix = (key) => a[key].map((v, i) => v + (b[key][i] - v) * f);
  return { sun: mix("sun"), sky: mix("sky"), ground: mix("ground"), haze: mix("haze"), high: a.high + (b.high - a.high) * f };
}
const smooth = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

class Cottage {
  constructor(pane, level, catalogue, manifest) {
    Object.assign(this, { pane, level, catalogue, kinds: catalogue.kinds, manifest });
    this.state = { view: 0, peel: "ground", focus: level.buildings[0]?.id || "all", dusk: level.time?.dusk ?? 0.7, live: true, pan: [0, 0], zoom: null, free: null,
      figure: "lit", line: "all", pixels: "medium" };   // how Santa is drawn, who has a line round them, how big a picture pixel is
    this.canvas = document.createElement("canvas");
    this.canvas.className = "cottage-canvas";
    pane.append(this.canvas);
    this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, antialias: false, alpha: false, powerPreference: "low-power", stencil: false });
    this.renderer.setPixelRatio(1);
    this.renderer.outputColorSpace = THREE.LinearSRGBColorSpace;   // colours are painted as they are shown: nothing is converted
    this.renderer.info.autoReset = false;
    this.scene = new THREE.Scene();
    this.camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 400);
    this.times = []; this.drawn = []; this.frames = 0; this.clock = 0; this.error = null;
    this.lighting = lightsOf(level, this.kinds);
    if (this.lighting.lights.length > LIGHTS) this.error = `this level has ${this.lighting.lights.length} lights and the shader takes ${LIGHTS}`;
    const n = LIGHTS;
    this.uniforms = {
      uShow: { value: new Float32Array(GROUP.count).fill(1) }, uTime: { value: 0 }, uGbuf: { value: 0 }, uSheet: { value: null }, uCount: { value: Math.min(n, this.lighting.lights.length) },
      uSunDir: { value: new THREE.Vector3(0.4, 0.6, 0.5) }, uSunCol: { value: new THREE.Vector3() }, uSkyCol: { value: new THREE.Vector3() }, uGroundCol: { value: new THREE.Vector3() }, uHazeCol: { value: new THREE.Vector3() },
      uLPos: { value: Array.from({ length: n }, () => new THREE.Vector4()) }, uLCol: { value: Array.from({ length: n }, () => new THREE.Vector4()) },
      uLBox: { value: Array.from({ length: n }, () => new THREE.Vector4()) }, uLY: { value: Array.from({ length: n }, () => new THREE.Vector2()) }, uGlow: { value: new Float32Array(n + 2) },
    };
    this.lighting.lights.slice(0, n).forEach((l, i) => {
      this.uniforms.uLPos.value[i].set(l.pos[0], l.pos[1], l.pos[2], l.range);
      this.uniforms.uLBox.value[i].set(...l.box);
      this.uniforms.uLY.value[i].set(...l.y);
    });
    this.resize = this.resize.bind(this);
    this.observer = new ResizeObserver(this.resize);
    this.observer.observe(pane);
    this.seen = new IntersectionObserver((entries) => { this.visible = entries[0].isIntersecting; if (this.visible) this.invalidate(); });
    this.seen.observe(pane);
    this.visible = true;
    this.cam = {};   // the camera between rests (gallery/cottage-controls.js): angle, ppm, glide
    this.display = new Display(this.renderer);   // off (pixel-exact), a CRT or the handheld's LCD (gallery/cottage-display.js)
    this.loop = this.loop.bind(this);
  }

  material(defines) {
    return new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms: this.uniforms, defines, side: "BOTH_SIDES" in defines ? THREE.DoubleSide : THREE.FrontSide });
  }

  mesh(geo, defines) {
    const a = geo.arrays(), g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(a.position, 3));
    g.setAttribute("normal", new THREE.BufferAttribute(a.normal, 3, true));
    g.setAttribute("color", new THREE.BufferAttribute(a.color, 4, true));
    g.setAttribute("aData", new THREE.BufferAttribute(a.data, 4, false));
    if (a.uv) g.setAttribute("uv", new THREE.BufferAttribute(a.uv, 2));
    if (a.pivot) { g.setAttribute("aPivot", new THREE.BufferAttribute(a.pivot, 3)); g.setAttribute("aAxis", new THREE.BufferAttribute(a.axis, 3)); g.setAttribute("aLoop", new THREE.BufferAttribute(a.loop, 4)); }
    g.setIndex(new THREE.BufferAttribute(a.index, 1));
    const mesh = new THREE.Mesh(g, this.material(defines));
    mesh.frustumCulled = false;
    mesh.userData.bytes = Object.values(a).reduce((sum, arr) => sum + arr.byteLength, 0);
    mesh.userData.triangles = a.index.length / 3;
    this.scene.add(mesh);
    return mesh;
  }

  async load() {
    const level = this.level, kinds = this.kinds, doc = this.catalogue;
    // a furnishing in a colourway other than the house's: the paints an authored piece is made of, in that colourway
    const swaps = doc.colourways && doc.swap;
    const wayOf = (item, kind) => {
      // a leafy piece of the Landscape kit is drawn in the season (the level's, or its own), its leaf colour swapped
      if (doc.seasons && kind.seasons) { const season = item.season || level.site?.season; return season && season !== "summer" && doc.seasons[season] ? season : null; }
      return swaps && item.way && item.way !== doc.house && doc.colourways[item.way] && (kind.colourways || []).includes(item.way) ? item.way : null;
    };
    for (const item of [...level.layout.items, ...level.landscape.items]) {
      const way = kinds[item.kind] && wayOf(item, kinds[item.kind]);
      if (way) item.paint = paintsOf(doc, way);
    }
    this.world = this.mesh(buildWorld(level, kinds, this.lighting), {});
    const pieces = piecesOf(level, kinds);
    // an occupant may be pictured together with what they are using (Santa asleep in his armchair is one piece):
    // then the pieces under them are left out while they are there
    const hidden = new Set();
    for (const who of level.occupants || []) {
      const together = who.now?.together;
      if (!together || !this.manifest.meshes[kinds[together.kind]?.mesh]) continue;
      const mine = pieces.find((p) => p.item.occupant === who.id);
      const host = pieces.find((p) => p.id === together.replaces[0] && p.place.room?.id === who.now.room);
      if (!mine || !host) continue;
      for (const p of pieces) if (together.replaces.includes(p.id) && p.place.room?.id === who.now.room) hidden.add(p);
      Object.assign(mine, { id: together.kind, kind: kinds[together.kind], place: { ...host.place, z: host.place.z + (together.forward || 0) * Math.cos(host.place.turn), x: host.place.x + (together.forward || 0) * Math.sin(host.place.turn) } });
    }
    // an occupant with a day and a sprite sheet walks it, drawn as a sprite; the figure that stood for them is left out
    this.walkers = [];
    for (const who of level.occupants || []) {
      if (!who.day || !who.sprite) continue;
      let sheet = null;
      const picture = (file) => new Promise((done) => { const im = new Image(); im.onload = () => done(im); im.onerror = () => done(null); im.src = `cottage/sprites/${file}`; });
      for (const name of [who.sprite, "stand-in"]) {
        // drawn with impostors (round five), a toon's compact sheet: a picture a size, only the ones near the zoom loaded
        const small = this.compactFigures ? await fetch(`cottage/sprites/compact/${name}.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null) : null;
        if (small) { sheet = { name, meta: small, image: null, compact: { base: `cottage/sprites/compact/${name}` } }; break; }
        const meta = await fetch(`cottage/sprites/${name}.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
        if (!meta) continue;
        const image = await picture(`${name}.png`);
        if (image) { sheet = { name, meta, image }; break; }
      }
      if (!sheet) continue;
      this.grid = this.grid || walkGrid(level, kinds);
      const room = { glsl: LIGHT_GLSL, uniforms: this.uniforms };
      const walker = new Walker(sheet.image, sheet.meta, { room, compact: sheet.compact || null, onLoad: () => this.invalidate() });
      this.scene.add(walker.mesh);
      const entry = { who, walker, lit: walker, sheet: sheet.name, sim: new Sim(level, who, this.grid, sheet.meta, who.pace_m_s ? { speed: who.pace_m_s } : {}) }   // (a toon may walk at their own sheet's pace);
      // the sheet he had before (lit once in the bake, tinted as a whole, a flat line), kept to set beside the new one
      entry.older = async () => {
        if (entry.flat !== undefined) return entry.flat;
        const meta = await fetch(`cottage/sprites/${who.sprite}-old.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
        const image = meta ? await picture(`${who.sprite}-old.png`) : null;
        entry.flat = image ? new Walker(image, meta) : null;
        if (entry.flat) { entry.flat.mesh.visible = false; this.scene.add(entry.flat.mesh); }
        return entry.flat;
      };
      this.walkers.push(entry);
      for (const piece of pieces) if (piece.item.occupant === who.id) hidden.add(piece);
      for (const piece of [...hidden]) if (piece.item.occupant !== who.id && who.now?.together?.replaces.includes(piece.id)) hidden.delete(piece);   // his chair stays: he walks to it
    }
    if (this.walkers.length) { this.state.sim = true; this.state.dusk = Math.max(0, (this.walkers[0].sim.hour - 15) / 5.5); }
    const standing = pieces.filter((p) => !hidden.has(p));
    // the pictures of every mesh that exists, packed onto one sheet
    const wanted = [...new Set(standing.map((p) => p.kind.mesh).filter((m) => m && this.manifest.meshes[m]))];
    // a colourway is the same mesh with its little picture's colours moved: one more tile on the sheet for each
    // mesh-and-colourway that is used, and nothing else
    const tiles = new Map();
    // wood (gallery/cottage-wood.js): pieces built from a joinery recipe go into one batch of their own, and a mesh whose
    // kind (or item) names a species has its own wood colours moved onto that species' ramp: one more tile each
    this.woodLib = standing.some((p) => p.kind.joinery || p.kind.species || p.item.species) ? await loadWood() : null;
    // a level's paint sheet: its signboards and painted false fronts, a picture at each size the camera rests at (round four)
    if (this.woodLib && level.paint) this.woodLib.paint = await loadPaint(level.paint);
    for (const p of standing) {
      if (!p.kind.mesh || !this.manifest.meshes[p.kind.mesh] || p.kind.joinery) continue;
      p.way = wayOf(p.item, p.kind);
      p.tile = p.way ? `${p.kind.mesh}@${p.way}` : p.kind.mesh;
      const species = this.woodLib && (p.item.species || p.kind.species);
      if (species && this.woodLib.index[species] !== undefined) p.tile += `#${species}`;
      tiles.set(p.tile, { mesh: p.kind.mesh, way: p.way, families: p.kind.swaps, species: p.tile.includes("#") ? species : null });
    }
    const loader = new GLTFLoader();
    const loaded = {};
    await Promise.all(wanted.map(async (name) => {
      const gltf = await loader.loadAsync(`cottage/meshes/${this.manifest.meshes[name].file}`);
      const parts = [];
      gltf.scene.updateMatrixWorld(true);
      gltf.scene.traverse((o) => { if (o.isMesh) parts.push(o); });
      loaded[name] = { parts, image: parts[0]?.material.map?.image || null };
    }));
    const recoloured = ({ mesh, way, families, species }) => {
      if (species) return remapToSpecies(recoloured({ mesh, way, families }), this.woodLib.rows[this.woodLib.index[species]]);
      const image = loaded[mesh].image;
      if (!image || !way) return image;
      const canvas = document.createElement("canvas"); canvas.width = image.width; canvas.height = image.height;
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      ctx.drawImage(image, 0, 0);
      const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height);
      swapPixels(pixels.data, doc, way, families);
      ctx.putImageData(pixels, 0, 0);
      return canvas;
    };
    const sheet = this.packSheet([...tiles].map(([key, tile]) => [key, recoloured(tile)]));
    this.colourways = [...new Set([...tiles.values()].map((tile) => tile.way || doc.house || "as drawn"))];
    this.uniforms.uSheet.value = sheet.texture;
    this.sheet = sheet;

    const still = new Geo({ uv: true }), moving = new Geo({ uv: true, anim: true }), shadows = [];
    const woodGeo = this.woodLib ? new WoodGeo(this.woodLib) : null;
    const cards = [];
    this.counts = { meshes: 0, greybox: 0, authored: 0, kinds: {} };
    this.costs = {};
    this.spans = [];   // where each piece is in its batch (vertices and triangles), for gallery/cottage-efficiency.js
    standing.forEach((piece, n) => {
      const { kind, place } = piece, source = loaded[kind.mesh];
      if (piece.item.lod === "near" || piece.item.lod === "far") place.group = piece.item.lod === "near" ? GROUP.near : GROUP.far;   // swapped by zoom
      const light = this.lighting.lights.find((l) => l.item === place.index);
      const moves = (kind.loops || []).length > 0;
      const g = moves ? moving : still;
      const c = Math.cos(place.turn), s = Math.sin(place.turn), k = place.scale;
      const to = (q) => [place.x + (q[0] * c + q[2] * s) * k, place.y + q[1] * k, place.z + (-q[0] * s + q[2] * c) * k];
      const first = g.count, firstIndex = g.i.length;
      const joined = !!(kind.joinery && woodGeo), woodFirst = woodGeo?.count, woodFirstIndex = woodGeo?.i.length, lineFirst = woodGeo?.lines.count;
      let fit = null;
      if (kind.card) {
        // a flat picture card baked from a piece (gallery/cottage-cards.js): no triangles of its own here, one quad drawn where it stands
        fit = { w: kind.w, d: kind.d, h: kind.h || 0.5 };
        cards.push({ piece, place, fit, n });
      } else if (joined) {
        // a recipe by name is the level's own (`joinery`: the shared recipes it uses, cottage/joinery.json), or written into the kind
        const recipe = typeof kind.joinery === "string" ? this.level.joinery?.[kind.joinery] : kind.joinery;
        if (!recipe) throw new Error(`no joinery recipe ${kind.joinery} for ${piece.id}`);
        // (a far version is seeded as its near one, by place, so its boards keep their tones across the swap)
        joineryPiece(woodGeo, recipe, { to, data: [place.group, 0, 0, 0], key: kind.seed_as ? `${kind.seed_as}@${piece.item.x},${piece.item.y}` : `${piece.id}#${n}`, look: piece.item.look || kind.look, species: piece.item.species || kind.pin_species });
        this.counts.authored++;
        fit = { w: kind.w, d: kind.d, h: kind.h || 0.5 };
      } else if (source) {
        // fit the mesh to the kind's footprint and height, standing on the floor, front to the south at turn 0
        const box = new THREE.Box3();
        for (const part of source.parts) box.union(new THREE.Box3().setFromBufferAttribute(part.geometry.attributes.position).applyMatrix4(part.matrixWorld));
        const size = box.getSize(new THREE.Vector3()), mid = box.getCenter(new THREE.Vector3());
        // fitted by its two biggest measures (a wall piece by its width and height, a bed by its footprint): the
        // third is whatever the mesh makes it, so a thin or a squat mesh is never shrunk to nothing
        // (`drawn` in the catalogue is the size it is drawn at where that differs from the footprint the needs engine counts:
        // a squat toy lamp is wider than the floor it takes up)
        const dw = kind.drawn?.w ?? kind.w, dd = kind.drawn?.d ?? kind.drawn?.w ?? kind.d, dh = kind.drawn?.h ?? kind.h;
        const ratios = [[dw, dw / size.x], [dd, dd / size.z], [dh || 0, (dh || 1e9) / size.y]].sort((a, b) => b[0] - a[0]);
        const f = Math.min(ratios[0][1], ratios[1][1]);
        fit = { w: size.x * f, d: size.z * f, h: size.y * f };
        // As it is drawn, it stands inside its room: a mesh is as deep as it came out, which may be deeper than the
        // floor the catalogue gives it, so it is stood again here by its real size. Against a wall, its back is put flat to it.
        if (place.room && !piece.item.on) {
          const b = roomBox(place.room), turned = Math.abs(Math.sin(place.turn)) > 0.5;
          const hw = ((turned ? fit.d : fit.w) * k) / 2, hd = ((turned ? fit.w : fit.d) * k) / 2;
          if (kind.mount === "wall") {
            const gaps = [place.z - b.z0, b.x1 - place.x, b.z1 - place.z, place.x - b.x0], side = gaps.indexOf(Math.min(...gaps));
            if (side === 0) place.z = b.z0 + hd; else if (side === 1) place.x = b.x1 - hw; else if (side === 2) place.z = b.z1 - hd; else place.x = b.x0 + hw;
          }
          if (b.x1 - b.x0 >= 2 * hw) place.x = Math.max(b.x0 + hw, Math.min(b.x1 - hw, place.x));
          if (b.z1 - b.z0 >= 2 * hd) place.z = Math.max(b.z0 + hd, Math.min(b.z1 - hd, place.z));
        }
        const rect = sheet.rects[piece.tile], v = new THREE.Vector3(), nn = new THREE.Vector3(), nm = new THREE.Matrix3();
        for (const part of source.parts) {
          const pos = part.geometry.attributes.position, nor = part.geometry.attributes.normal, uv = part.geometry.attributes.uv, col = part.geometry.attributes.color, index = part.geometry.index, base = g.count;
          const seen = (x) => (x > 0.0031308 ? 1.055 * x ** (1 / 2.4) - 0.055 : 12.92 * x);
          nm.getNormalMatrix(part.matrixWorld);
          for (let i = 0; i < pos.count; i++) {
            v.fromBufferAttribute(pos, i).applyMatrix4(part.matrixWorld);
            const local = [(v.x - mid.x) * f, (v.y - box.min.y) * f, (v.z - mid.z) * f];
            nn.fromBufferAttribute(nor, i).applyMatrix3(nm).normalize();
            const normal = [nn.x * c + nn.z * s, nn.y, -nn.x * s + nn.z * c];
            const at = rect && uv ? [(rect.x + uv.getX(i) * rect.w) / sheet.w, (rect.y + uv.getY(i) * rect.h) / sheet.h] : null;
            // a piece with no picture carries its colour on its corners (a .glb keeps that as light: brought back to colours as seen)
            let own = col && !rect ? [seen(col.getX(i)), seen(col.getY(i)), seen(col.getZ(i))] : [1, 1, 1];
            if (col && !rect && piece.way) own = swapColour(own, doc, piece.way, kind.swaps);
            g.vert(to(local), normal, own, [place.group, 0, 0, 0], at, null);
          }
          if (index) for (let i = 0; i < index.count; i++) g.i.push(base + index.getX(i)); else for (let i = 0; i < pos.count; i++) g.i.push(base + i);
        }
        this.counts.meshes++;
      } else {
        authoredPiece(g, kind, piece.id, piece.item, [place.group, 0, 0, 0], to);
        if (kind.authored) this.counts.authored++; else this.counts.greybox++;
        fit = { w: kind.w, d: kind.d, h: kind.h || 0.5 };
      }
      this.counts.kinds[piece.id] = (this.counts.kinds[piece.id] || 0) + 1;
      if (!kind.card)   // (a card's span is the card set's, made below)
      if (joined && woodGeo.lines.count > lineFirst)   // its ropes: a span of the lines batch (a piece of only ropes has no other)
        this.spans.push({ id: woodGeo.count > woodFirst ? `${piece.id}:lines` : piece.id, n, group: place.group, batch: "lines", v0: lineFirst, v1: woodGeo.lines.count, i0: 0, i1: 0, mesh: null, tile: [0, 0], authored: "lines" });
      if (!kind.card && !(joined && woodGeo.count === woodFirst && woodGeo.lines.count > lineFirst))
      this.spans.push({ id: piece.id, n, group: place.group, ...(joined ? { batch: "wood", v0: woodFirst, v1: woodGeo.count, i0: woodFirstIndex, i1: woodGeo.i.length } : { batch: moves ? "moving" : "still", v0: first, v1: g.count, i0: firstIndex, i1: g.i.length }),
        mesh: source ? kind.mesh : null, tile: source && sheet.rects[piece.tile] ? [sheet.rects[piece.tile].w, sheet.rects[piece.tile].h] : [0, 0], authored: kind.authored || (source ? null : "greybox") });
      if (source) {
        const cost = this.costs[piece.id] || (this.costs[piece.id] = { count: 0, vertices: g.count - first, triangles: 0, tile: sheet.rects[piece.tile] ? [sheet.rects[piece.tile].w, sheet.rects[piece.tile].h] : [0, 0], fit, moves });
        cost.count++;
        cost.triangles = source.parts.reduce((sum, part) => sum + (part.geometry.index ? part.geometry.index.count : part.geometry.attributes.position.count) / 3, 0);
      }
      // what glows and what moves are boxes in the piece's own 0..1 space: mark the points inside them
      const inverse = (p) => { const dx = (p[0] - place.x) / k, dz = (p[2] - place.z) / k; return [(dx * c - dz * s) / fit.w + 0.5, (dx * s + dz * c) / fit.d + 0.5, (p[1] - place.y) / k / fit.h]; };
      const own = { ...kind, w: fit.w, d: fit.d, h: fit.h };
      for (let i = first; i < g.count; i++) {
        const [u, vv, hh] = inverse([g.p[i * 3], g.p[i * 3 + 1], g.p[i * 3 + 2]]);
        if (kind.glow && light) {
          const b = kind.glow.box;
          if (u >= b[0] && u <= b[3] && vv >= b[1] && vv <= b[4] && hh >= b[2] && hh <= b[5]) g.d[i * 4 + 1] = light.index + 1;
        }
        if (moves) {
          const loop = loopAt(kind, u, vv, hh, (n * 0.37) % 1);
          if (loop) {
            const axis = loop.axis === "front" ? [s, 0, c] : loop.axis === "up" ? [0, 1, 0] : [c, 0, -s];
            const pivot = pointOn(place, own, ...loop.pivot);
            for (let j = 0; j < 3; j++) { g.anim.pivot[i * 3 + j] = pivot[j]; g.anim.axis[i * 3 + j] = axis[j]; }
            g.anim.loop.splice(i * 4, 4, loop.code, loop.amp, loop.period, loop.phase);
          }
        }
      }
      // a soft dark patch under whatever stands on a floor or on the ground
      if (!kind.flat && !kind.mount && !piece.item.on && piece.item.lod !== "far") {   // (a far version shares its near one's patch)
        const w = fit.w / 2 + 0.06, d = fit.d / 2 + 0.06, y = place.y - (piece.item.h || 0) + SHADOW_UP;
        const corner = (x, z) => { const q = to([x, 0, z]); return [q[0], y, q[2]]; };
        shadows.push({ group: place.group, quad: [corner(-w, -d), corner(-w, d), corner(w, d), corner(w, -d)] });
      }
    });
    this.still = this.mesh(still, { USE_SHEET: "", BOTH_SIDES: "" });
    this.moving = this.mesh(moving, { USE_SHEET: "", USE_LOOPS: "", BOTH_SIDES: "" });
    if (cards.length) {
      this.cards = new CardSet(this, { glsl: LIGHT_GLSL, uniforms: this.uniforms });
      for (const card of cards) await this.cards.add(card);
    }
    if (woodGeo?.lines.count) {
      this.ropes = woodLines(woodGeo, { uniforms: this.uniforms, lightGlsl: LIGHT_GLSL, groupCount: GROUP.count });
      this.scene.add(this.ropes);
    }
    if (woodGeo?.count) {
      this.wood = woodMesh(this.woodLib, woodGeo, { uniforms: this.uniforms, lightGlsl: LIGHT_GLSL, groupCount: GROUP.count, glowCount: LIGHTS + 2 });
      const ppm = this.wood.material.uniforms.uPpm;
      this.wood.onBeforeRender = () => { ppm.value = this.ppm || 16; };
      this.scene.add(this.wood);
    }
    this.addShadows(shadows);
    this.addDots();
    this.ready = true;
    this.resize();
    requestAnimationFrame(this.loop);
  }

  // Every mesh's small picture on one sheet, so every piece is one draw. A white corner is kept for greyboxes.
  packSheet(images) {
    const pad = 1, tiles = images.filter(([, im]) => im).sort((a, b) => b[1].height - a[1].height);
    let w = 256;
    const area = tiles.reduce((sum, [, im]) => sum + (im.width + 2) * (im.height + 2), 64);
    while (w * w < area * 1.15) w *= 2;
    const rects = {};
    let x = 8, y = 0, row = 8;
    for (const [name, im] of tiles) {
      if (x + im.width + pad * 2 > w) { x = 0; y += row; row = 0; }
      rects[name] = { x: x + pad, y: y + pad, w: im.width, h: im.height };
      x += im.width + pad * 2; row = Math.max(row, im.height + pad * 2);
    }
    const h = Math.ceil((y + row) / 4) * 4;   // as tall as it needs to be, no taller: a sheet need not be a power of two
    const canvas = document.createElement("canvas");
    canvas.width = w; canvas.height = h;
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, 8, 8);
    for (const [name, im] of tiles) {
      const r = rects[name];
      ctx.drawImage(im, r.x - 1, r.y - 1, r.w + 2, r.h + 2);   // a one-pixel skirt, so an edge never reads its neighbour
      ctx.drawImage(im, r.x, r.y, r.w, r.h);
    }
    const texture = new THREE.CanvasTexture(canvas);
    texture.flipY = false; texture.magFilter = texture.minFilter = THREE.NearestFilter; texture.generateMipmaps = false; texture.colorSpace = THREE.NoColorSpace;
    return { texture, rects, w, h, bytes: w * h * 4, tiles: tiles.length };
  }

  addShadows(shadows) {
    const p = [], d = [], i = [];
    shadows.forEach((s, n) => { for (const q of s.quad) { p.push(...q); d.push(s.group, 0, 0, 0); } i.push(n * 4, n * 4 + 1, n * 4 + 2, n * 4, n * 4 + 2, n * 4 + 3); });
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(p), 3));
    g.setAttribute("aData", new THREE.BufferAttribute(new Uint8Array(d), 4, false));
    g.setIndex(i);
    const material = new THREE.ShaderMaterial({ vertexShader: SHADOW_VERT, fragmentShader: "void main() { gl_FragColor = vec4(0.07, 0.07, 0.2, 0.22); }", uniforms: { uShow: this.uniforms.uShow }, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
    this.shadows = new THREE.Mesh(g, material);
    this.shadows.frustumCulled = false;
    this.shadows.userData.bytes = p.length * 4 + d.length + i.length * 2;
    this.scene.add(this.shadows);
  }

  addDots() {
    const p = [], off = [], dot = [], level = this.level;
    const rnd = (n) => { const x = Math.sin(n * 91.7 + 13.1) * 43758.5453; return x - Math.floor(x); };
    for (let k = 0; k < 320; k++) { p.push(-4 + rnd(k) * (level.site.w + 8), 9, -4 + rnd(k + 0.5) * (level.site.d + 8)); off.push(0, 0); dot.push(0, rnd(k * 3), 0.05 + rnd(k * 7) * 0.06, 1); }
    // a sleeper's Z's: three small letters of single pixels, rising
    for (const who of level.occupants || []) {
      if (!(who.now?.loops || []).includes("zzz")) continue;
      const room = level.rooms.find((r) => r.id === who.now.room), floor = level.floors.find((f) => f.index === room.floor);
      const at = [room.at[0] + who.now.x + 0.25, floor.z + 1.45, room.at[1] + who.now.y - 0.45];
      const Z = [[0, 0], [1, 0], [2, 0], [2, -1], [1, -2], [0, -3], [0, -4], [1, -4], [2, -4]];
      for (let z = 0; z < 3; z++) for (const [x, y] of Z) { p.push(...at); off.push(x + z * 2, y + 5 + z * 3); dot.push(1, z / 3, 0.28, 1); }
    }
    for (const b of level.buildings) for (const ch of b.chimneys || []) {
      if (!ch.smoke) continue;
      for (let k = 0; k < 5; k++) { p.push(ch.x, ch.top + 0.2, ch.y); off.push(0, 0); dot.push(2, k / 5, 0.16, 2); }
    }
    for (const item of level.landscape.items) {   // a campfire smokes like a chimney (a kind with `smoke`)
      if (!this.kinds[item.kind]?.smoke) continue;
      for (let k = 0; k < 5; k++) { p.push(item.x, 0.7, item.y); off.push(0, 0); dot.push(2, k / 5, 0.16, 2); }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(p), 3));
    g.setAttribute("aOff", new THREE.BufferAttribute(new Float32Array(off), 2));
    g.setAttribute("aDot", new THREE.BufferAttribute(new Float32Array(dot), 4));
    this.dotUniforms = { uTime: this.uniforms.uTime, uRes: { value: new THREE.Vector2(1, 1) }, uTint: { value: [new THREE.Vector3(1, 1, 1), new THREE.Vector3(0.82, 0.9, 1), new THREE.Vector3(0.8, 0.8, 0.86)] }, uOn: { value: [1, 1, 1] }, uFly: { value: this.level.site?.fireflies ? 1 : 0 } };
    this.dots = new THREE.Points(g, new THREE.ShaderMaterial({ vertexShader: DOT_VERT, fragmentShader: DOT_FRAG, uniforms: this.dotUniforms, transparent: true, depthWrite: false }));
    this.dots.frustumCulled = false;
    this.dots.userData.bytes = p.length * 4 + off.length * 4 + dot.length * 4;
    this.scene.add(this.dots);
  }

  // The picture is drawn small and shown big: a whole number of the device's own pixels to each drawn pixel (how many
  // is gallery/cottage-controls.js's viewerConfig), set on whole device pixels, so nothing is ever scaled by a fraction.
  resize() {
    const box = this.pane.getBoundingClientRect();
    if (!box.width || !box.height) return;
    const ratio = window.devicePixelRatio || 1;
    this.zoom = pixelScale(this.state.pixels);
    const w = Math.max(64, Math.floor((box.width * ratio) / this.zoom + 1e-6)), h = Math.max(64, Math.floor((box.height * ratio) / this.zoom + 1e-6));
    // with a display (a CRT, an LCD) the level is drawn at this size all the same, and the canvas is the device's own pixels
    if (this.display.on) { this.renderer.setSize(w * this.zoom, h * this.zoom, false); this.display.size(w, h, this.zoom); }
    else { this.renderer.setSize(w, h, false); this.display.free(); }
    this.canvas.style.setProperty("--cw", `${(w * this.zoom) / ratio}px`);
    this.canvas.style.setProperty("--ch", `${(h * this.zoom) / ratio}px`);
    // in the middle of the pane, to the device pixel
    this.canvas.style.setProperty("--cx", `${Math.floor((box.width * ratio - w * this.zoom) / 2) / ratio}px`);
    this.canvas.style.setProperty("--cy", `${Math.floor((box.height * ratio - h * this.zoom) / 2) / ratio}px`);
    this.size = [w, h];
    if (this.dotUniforms) this.dotUniforms.uRes.value.set(w, h);
    this.onResize?.();
    this.invalidate();
  }

  // What the camera should take in: the whole site, or one building.
  region() {
    const level = this.level, focus = this.state.focus;
    if (focus === "all") return { x0: 0, z0: 0, x1: level.site.w, z1: level.site.d, top: level.site.top ?? 5 };
    // looking where the viewer dragged it to: a point, kept with its height so nothing jumps
    if (focus === "free" && this.state.free) { const [x, y, z] = this.state.free; return { x0: x - 3, z0: z - 3, x1: x + 3, z1: z + 3, top: 0, y }; }
    const followed = this.walkers?.find((x) => x.who.id === focus);
    if (followed) { const at = followed.sim.state().pos; return { x0: at[0] - 3, z0: at[2] - 3, x1: at[0] + 3, z1: at[2] + 3, top: 2.2, y: at[1] }; }
    // a spot the level names (a row of plinths, a corner of the yard): its own box, close enough to read the pieces
    const spot = (level.spots || []).find((x) => x.id === focus);
    if (spot) return { x0: spot.box[0], z0: spot.box[1], x1: spot.box[2], z1: spot.box[3], top: spot.top ?? 2 };
    const b = level.buildings.find((x) => x.id === focus) || level.buildings[0];
    if (!b) return { x0: 0, z0: 0, x1: level.site.w, z1: level.site.d, top: 3 };
    const boxes = b.rooms.map((id) => roomBox(level.rooms.find((r) => r.id === id)));
    const tall = this.state.peel === "roof" ? Math.max(...b.roofs.map((r) => r.eaves + r.rise)) : this.state.peel === "loft" && b.rooms.length > 2 ? 4.2 : 2.2;
    return { x0: Math.min(...boxes.map((q) => q.x0)) - 0.9, z0: Math.min(...boxes.map((q) => q.z0)) - 0.9, x1: Math.max(...boxes.map((q) => q.x1)) + 0.9, z1: Math.max(...boxes.map((q) => q.z1)) + 0.9, top: tall };
  }

  // The camera: one of four corners at rest (`state.view`), or between two while it turns (`cam.angle`); looking at the
  // middle of what it is asked to take in (`state.focus`), moved along the ground by `state.pan` (metres); as close as
  // fits that (`state.zoom` null) or a chosen number of pixels to the metre. gallery/cottage-controls.js drives the
  // in-betweens through `cam` (angle, ppm, and a glide from where it was looking); at rest `cam` is empty.
  frame() {
    const [w, h] = this.size, cam = this.cam;
    const angle = cam.angle ?? this.state.view;
    this.view = this.viewAt(angle);
    const { from, right, up } = this.view;
    this.ppm = cam.ppm ?? this.restingPpm();
    // with a sprite in the picture, it is drawn at the size it was pictured at nearest this (the same, at rest)
    // past his largest size, a size that goes into it a whole number of times, each sprite pixel drawn as a block
    if (this.walkers?.length) { const sizes = this.walkers[0].walker.sizes; this.spritePpm = sizes.reduce((best, size) => (Math.abs(Math.log(size / this.ppm)) < Math.abs(Math.log(best / this.ppm)) ? size : best), sizes[0]); this.spriteScale = 1;
      if (this.ppm > sizes[0] * 1.02) { const whole = Math.round(this.ppm), fit = sizes.find((s) => whole % s === 0 && whole / s <= 4); if (fit) { this.spritePpm = fit; this.spriteScale = whole / fit; } else { this.spritePpm = sizes[0]; this.spriteScale = Math.max(1, Math.round(this.ppm / sizes[0])); } } }
    const ppm = this.ppm;
    const target = this.targetNow();
    if (cam.glide) target.lerpVectors(cam.glide.from, target, cam.glide.k);
    this.target = target.clone();
    // the camera stands on whole picture pixels, so the place moves a whole pixel at a time and never crawls
    const a = target.dot(right), b = target.dot(up);
    // (with impostors the screen's edge, not its middle, is put on a whole pixel: the pictures were made on that grid; the
    // same as before when the picture is an even number of pixels across)
    const ha = this.impostors ? (w / 2) % 1 : 0, hb = this.impostors ? (h / 2) % 1 : 0;
    const centre = target.clone().addScaledVector(right, (Math.round(a * ppm - ha) + ha) / ppm - a).addScaledVector(up, (Math.round(b * ppm - hb) + hb) / ppm - b);
    this.camera.left = -w / (2 * ppm); this.camera.right = w / (2 * ppm); this.camera.top = h / (2 * ppm); this.camera.bottom = -h / (2 * ppm);
    // the camera's depth is the place and no more: every bit of it goes on telling near from far
    const reach = this.reach || (this.reach = this.world.geometry.boundingSphere || (this.world.geometry.computeBoundingSphere(), this.world.geometry.boundingSphere));
    const mid = reach.center.dot(from), slack = this.depthSlack || [0, 0];   // (the sweep widens it, to find surfaces that only just hold apart)
    this.camera.near = 150 + centre.dot(from) - mid - reach.radius - 2 - slack[0]; this.camera.far = 150 + centre.dot(from) - mid + reach.radius + 2 + slack[1];
    this.camera.position.copy(centre).addScaledVector(from, 150);
    this.camera.up.set(0, 1, 0);
    this.camera.lookAt(centre);
    this.camera.updateProjectionMatrix();
    this.camera.updateMatrixWorld();
  }

  // Which way the camera looks at a turn of `angle` quarters: 0 from the south-east, then south-west, north-west, north-east.
  viewAt(angle) {
    const el = ELEVATION * Math.PI / 180, a = (45 + 90 * angle) * Math.PI / 180;
    const from = new THREE.Vector3(Math.cos(a) * Math.cos(el), Math.sin(el), Math.sin(a) * Math.cos(el));
    const forward = from.clone().negate(), right = new THREE.Vector3().crossVectors(forward, new THREE.Vector3(0, 1, 0)).normalize(), up = new THREE.Vector3().crossVectors(right, forward).normalize();
    return { from, right, up, angle };
  }

  // As close as the camera can come and still take in the whole of what it is looking at, from the corner it rests at.
  fitPpm() {
    const [w, h] = this.size, { right, up } = this.viewAt(Math.round(this.cam.angle ?? this.state.view)), r = this.region();
    let minR = Infinity, maxR = -Infinity, minU = Infinity, maxU = -Infinity;
    for (const x of [r.x0, r.x1]) for (const z of [r.z0, r.z1]) for (const y of [r.y || 0, (r.y || 0) + r.top]) {
      const q = new THREE.Vector3(x, y, z), a = q.dot(right), b = q.dot(up);
      minR = Math.min(minR, a); maxR = Math.max(maxR, a); minU = Math.min(minU, b); maxU = Math.max(maxU, b);
    }
    let ppm = Math.max(3, Math.floor(Math.min(w / (maxR - minR), h / (maxU - minU))));   // whole pixels to the metre
    // with a sprite in the picture, only the sizes it was pictured at: one sprite pixel is always one picture pixel
    if (this.walkers?.length) { const sizes = this.walkers[0].walker.sizes; ppm = sizes.find((size) => size <= ppm) || sizes[sizes.length - 1]; }
    return ppm;
  }

  restingPpm() { return this.state.zoom ?? this.fitPpm(); }

  // Where the camera looks: the middle of the region (a box's middle is the middle of its picture), moved by the pan,
  // and never off the edge of the site.
  targetNow() {
    const r = this.region(), site = this.level.site;
    const base = new THREE.Vector3((r.x0 + r.x1) / 2, (r.y || 0) + r.top / 2, (r.z0 + r.z1) / 2);
    this.base = base.clone();
    const pan = this.state.pan || [0, 0];
    return new THREE.Vector3(Math.max(0, Math.min(site.w, base.x + (pan[0] || 0))), base.y, Math.max(0, Math.min(site.d, base.z + (pan[1] || 0))));
  }

  light(time) {
    const t = this.state.dusk, sky = skyAt(t), u = this.uniforms;
    u.uSunCol.value.set(...sky.sun); u.uSkyCol.value.set(...sky.sky); u.uGroundCol.value.set(...sky.ground); u.uHazeCol.value.set(...sky.haze);
    const high = sky.high * Math.PI / 180, around = (t < 0.72 ? 235 : 150) * Math.PI / 180;   // the sun in the south-west; later the moon in the south-east
    u.uSunDir.value.set(Math.sin(around) * Math.cos(high), Math.sin(high), -Math.cos(around) * Math.cos(high)).normalize();
    this.renderer.setClearColor(new THREE.Color(...sky.haze), 1);
    const dark = 0.3 + 0.7 * smooth(0.2, 0.8, t);
    let lit = 0;
    this.lighting.lights.slice(0, LIGHTS).forEach((l, i) => {
      // lamps come on one after another as it gets dark; a fire is always lit, and flickers
      let on = l.kind === "fire" ? 0.84 + 0.16 * Math.sin(time * 9.1 + i * 2.3) * Math.sin(time * 5.3 + i) : smooth(l.onAt, l.onAt + 0.035, t);
      if (this.state.peel === "ground" && l.floor > 0) on = 0;
      if (on > 0.5 && l.kind !== "fire") lit++;
      const k = on * dark * (l.kind === "fire" ? 1.7 : l.indoor ? 1.5 : 1.15);
      u.uLCol.value[i].set(l.colour[0] * k, l.colour[1] * k, l.colour[2] * k, l.indoor);
      u.uGlow.value[i + 1] = on * (l.kind === "fire" ? 0.9 : 1);
    });
    u.uGlow.value[this.lighting.farSlot + 1] = smooth(0.42, 0.6, t);
    this.lit = lit;
    if (this.dotUniforms) {
      const bright = 0.55 + 0.45 * (1 - smooth(0.3, 0.9, t));
      this.dotUniforms.uTint.value[0].set(bright, bright, Math.min(1, bright + 0.1));
      const dozing = !this.walkers?.length || this.walkers.some(({ sim }) => { const st = sim.state(); return !st.walking && st.anim === "doze"; });
      this.dotUniforms.uOn.value[1] = this.state.peel === "ground" && dozing ? 1 : 0;   // Z's only over someone asleep
      this.dotUniforms.uOn.value[2] = this.state.peel === "roof" ? 1 : 0;
      // snow falls in winter (and in a level that names no season), leaves in autumn; nothing in spring or summer
      const season = this.level.site?.season || "winter";
      this.dotUniforms.uOn.value[0] = season === "winter" || season === "autumn" ? 1 : 0;
      if (season === "autumn") this.dotUniforms.uTint.value[0].set(0.95, 0.55, 0.22);
      if (this.level.site?.fireflies) {   // but a summer site may have fireflies, out as the light goes
        this.dotUniforms.uOn.value[0] = smooth(0.55, 0.8, t);
        this.dotUniforms.uTint.value[0].set(1.0, 0.92, 0.45);
      }
    }
  }

  invalidate() { this.dirty = true; }

  // The picture drawn aside first, with how far away each pixel is, then put on the screen with the line added.
  drawLined() {
    const [w, h] = this.size;
    if (!this.aside || this.aside.width !== w || this.aside.height !== h) {
      this.aside?.dispose();
      this.aside = new THREE.WebGLRenderTarget(w, h, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true });
      this.aside.depthTexture = new THREE.DepthTexture(w, h);
      this.aside.texture.colorSpace = THREE.NoColorSpace;
      if (!this.liner) {
        const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ vertexShader: "varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }", fragmentShader: LINE_FRAG, depthTest: false, depthWrite: false, defines: this.impostors && this.impostors.mode !== "pieces" ? { BAKED_LINES: "" } : {},
          uniforms: { tColour: { value: null }, tDepth: { value: null }, uPx: { value: new THREE.Vector2() }, uSpan: { value: 1 }, uStep: { value: 0.3 } } }));
        quad.frustumCulled = false;
        this.liner = { scene: new THREE.Scene(), camera: new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), quad };
        this.liner.scene.add(quad);
      }
      const u = this.liner.quad.material.uniforms;
      u.tColour.value = this.aside.texture; u.tDepth.value = this.aside.depthTexture; u.uPx.value.set(1 / w, 1 / h);
    }
    const u = this.liner.quad.material.uniforms;
    u.uSpan.value = this.camera.far - this.camera.near;
    u.uStep.value = Math.max(0.3, 3.5 / this.ppm);   // a step back of 30 cm is an edge; more when a pixel of flat floor is already that deep
    this.renderer.setRenderTarget(this.aside);
    this.renderer.render(this.scene, this.camera);
    this.renderer.setRenderTarget(this.display.on ? this.display.target : null);
    this.renderer.render(this.liner.scene, this.liner.camera);
  }

  // Which of Santa's two sheets is drawn (the one lit by the room, or the one he had before).
  async useFigure(which) {
    for (const entry of this.walkers || []) {
      const flat = which === "flat" ? await entry.older() : null;
      entry.walker = flat || entry.lit;
      entry.lit.mesh.visible = entry.walker === entry.lit;
      if (entry.flat) entry.flat.mesh.visible = entry.walker === entry.flat;
    }
    this.state.figure = which;
    this.invalidate();
  }

  // The light where a walker stands, worked out here the way the shader works it out for a floor: sky, sun, and each lamp in reach.
  lightAt(pos) {
    const u = this.uniforms, sky = u.uSkyCol.value, ground = u.uGroundCol.value, sun = u.uSunCol.value;
    const light = [ground.x * 0.25 + sky.x * 0.75 + sun.x * 0.55, ground.y * 0.25 + sky.y * 0.75 + sun.y * 0.55, ground.z * 0.25 + sky.z * 0.75 + sun.z * 0.55];
    this.lighting.lights.slice(0, LIGHTS).forEach((l, i) => {
      const far = Math.hypot(l.pos[0] - pos[0], l.pos[1] - (pos[1] + 1), l.pos[2] - pos[2]), reach = Math.max(0, 1 - far / l.range);
      if (!reach) return;
      const inX = pos[0] >= l.box[0] && pos[0] <= l.box[2] && pos[2] >= l.box[1] && pos[2] <= l.box[3], inY = pos[1] + 0.5 >= l.y[0] && pos[1] + 0.5 <= l.y[1];
      const where = inX && inY ? 1 : inY && l.indoor ? 0.4 : 0;
      const k = Math.round(reach * Math.sqrt(reach) * 0.8 * 5) / 5 * where, c = u.uLCol.value[i];
      light[0] += c.x * k; light[1] += c.y * k; light[2] += c.z * k;
    });
    return light;
  }

  // Each walker's frame for where he is and which way he is going, as this camera sees him.
  showWalkers() {
    this.says = [];
    for (const { who, walker, sim } of this.walkers || []) {
      const st = sim.state(), { from, right } = this.view;
      const front = st.facing[0] * from.x + st.facing[1] * from.z > 0, flip = st.facing[0] * right.x + st.facing[1] * right.z < 0;
      // His card stands on his feet, a step nearer the camera than he is, so the floor he walks on never cuts his shoes.
      // Sitting, he is part of his chair: seen from its front he is drawn in front of it, seat and arms and all; seen
      // from behind, at its middle, so its back covers him to the shoulders.
      const metres = st.seated ? (front ? 0.75 : 0) : 0.3;
      walker.show({ pos: st.pos, anim: st.anim, frame: st.frame, front, flip, tint: walker.lit ? [1, 1, 1] : this.lightAt(st.pos), ppm: this.spritePpm ?? this.ppm, scale: this.spriteScale ?? 1, res: this.size, view: this.view, line: this.state.line === "santa",
        ahead: (2 * metres) / (this.camera.far - this.camera.near) });
      walker.mesh.visible = !(st.floor > 0 && this.state.peel === "ground");
      // where his bubble goes on the picture, in picture pixels from its top left
      const head = new THREE.Vector3(st.pos[0], st.pos[1] + walker.meta.height_m + 0.25, st.pos[2]).project(this.camera);
      this.says.push({ who: who.id, name: who.short, shown: walker.mesh.visible, x: (head.x * 0.5 + 0.5) * this.size[0], y: (1 - (head.y * 0.5 + 0.5)) * this.size[1], ...st.says, hour: st.hour, floor: st.floor, walking: st.walking, anim: st.anim });
    }
  }

  draw() {
    const led = this.walkers?.find((x) => x.who.id === this.state.focus);
    if (led) {   // following him: lift what is over his head (outdoors nothing is, and the cutaway is the viewer's)
      const st = led.sim.state(), indoors = this.level.rooms.some((r) => r.floor === st.floor && (({ x0, z0, x1, z1 }) => st.pos[0] >= x0 && st.pos[0] <= x1 && st.pos[2] >= z0 && st.pos[2] <= z1)(roomBox(r)));
      if (st.floor > 0) this.state.peel = "loft"; else if (indoors) this.state.peel = "ground";
    }
    this.frame();
    this.showWalkers();
    this.uniforms.uShow.value = showFor(this.level, (((Math.round(this.cam.angle ?? this.state.view)) % 4) + 4) % 4, this.state.peel);   // turning, the walls put away are the nearest corner's
    // a piece swapped by zoom: its full version from Room in, its light one further out (or both, when the efficiency harness asks: lodForce)
    const show = this.uniforms.uShow.value, near = this.lodForce ? this.lodForce[0] : this.ppm >= (this.level.site?.lod_from ?? 24) ? 1 : 0;
    show[GROUP.near] = near; show[GROUP.far] = this.lodForce ? this.lodForce[1] : 1 - near;
    this.cards?.show();
    this.impostors?.prepare();   // at rest, the pictures in place of the meshes (gallery/cottage-impostors.js)
    this.uniforms.uTime.value = this.clock;
    this.light(this.clock);
    for (const { walker, sim } of this.walkers || []) if (!walker.lit) walker.uniforms.uTint.value.set(...this.lightAt(sim.state().pos));
    const began = performance.now();
    this.renderer.info.reset();
    if (this.state.line === "all") this.drawLined(); else { this.renderer.setRenderTarget(this.display.on ? this.display.target : null); this.renderer.render(this.scene, this.camera); }
    if (this.display.on) this.display.present();   // the display's pass: the picture to the screen as a tube or an LCD would show it
    this.last = { ms: performance.now() - began, calls: this.renderer.info.render.calls, triangles: this.renderer.info.render.triangles + (this.renderer.info.render.points || 0) };
    this.times.push(this.last.ms); if (this.times.length > 60) this.times.shift();
    this.drawn.push(began); this.frames++;
    this.dirty = false;
    this.onDraw?.();
  }

  loop(now) {
    if (this.gone) return;
    requestAnimationFrame(this.loop);
    if (!this.ready || !this.visible || document.hidden || this.measuring) return;
    if (this.state.live) {
      const tick = Math.floor(now / 1000 / TICK);
      if (tick !== this.tick) {
        const ticks = Math.min(6, this.tick ? tick - this.tick : 1);
        this.tick = tick; this.clock = tick * TICK; this.dirty = true;
        if (this.state.sim) {   // the day goes on: he walks, and the evening comes with the clock
          for (const { sim } of this.walkers || []) sim.step(ticks * TICK);
          if (this.walkers?.length) this.state.dusk = Math.max(0, Math.min(1, (this.walkers[0].sim.hour - 15) / 5.5));
        }
      }
    }
    if (this.dirty) this.draw();
  }

  // Draw a run of pictures as fast as they will go, each one finished before the next starts (reading one pixel
  // back makes the graphics card finish), and say how long a picture took.
  async measure(count = 40) {
    this.measuring = true;
    const gl = this.renderer.getContext(), pixel = new Uint8Array(4), took = [];
    for (let k = 0; k < count + 5; k++) {
      this.clock += TICK;
      if (this.state.sim) for (const { sim } of this.walkers || []) sim.step(TICK);
      const began = performance.now();
      this.draw();
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
      if (k >= 5) took.push(performance.now() - began);
      if (k % 8 === 7) await new Promise((r) => setTimeout(r, 0));
    }
    this.measuring = false;
    took.sort((a, b) => a - b);
    this.measured = { median: took[Math.floor(took.length / 2)], slow: took[Math.floor(took.length * 0.95)], count };
    return this.measured;
  }

  // What the graphics card is holding for this page, in MB, counted from what was handed to it.
  memory() {
    const [w, h] = this.size;
    const geometry = [this.world, this.still, this.moving, this.wood, this.ropes, this.shadows, this.dots].reduce((sum, m) => sum + (m?.userData.bytes || 0), 0);
    const woodPicture = this.wood?.userData.atlasBytes || 0;   // the textured look's grain tiles
    const sprites = (this.walkers || []).reduce((sum, x) => sum + x.walker.bytes, 0) + (this.cards?.bytes() || 0);   // the sheet being drawn (the other, if it was asked for, is only there to be compared), and any cards
    const picture = w * h * 4 * 3 + (this.state.line === "all" ? w * h * 8 : 0)         // and the picture drawn aside, when everything has a line
      + this.display.bytes(w * this.zoom, h * this.zoom);                               // and a display's targets and its bigger canvas, when there is one
    const imp = this.impostors ? this.impostors.bytes() : { textures: 0, geometry: 0 };    // the impostors' atlases, tile cache and quads, when they are on
    return { geometry: geometry / 1e6, sheet: (this.sheet.bytes + woodPicture) / 1e6, sprites: sprites / 1e6, picture: picture / 1e6, impostors: (imp.textures + imp.geometry) / 1e6,
      total: (geometry + this.sheet.bytes + woodPicture + sprites + picture + imp.textures + imp.geometry) / 1e6 };
  }

  // Meshes or cards? What the pieces that have a mesh cost as they are drawn now, and what the same pieces would
  // cost as flat cards pictured at the four fixed views (at `ppm` pixels a metre, the closest the camera comes):
  // one picture a view, or two if a card is to be lit again as the evening comes (colour, and which way it faces).
  ways(ppm = 32) {
    const el = ELEVATION * Math.PI / 180;
    let mesh = 0, sheet = 0, meshTriangles = 0, cardOnce = 0, cards = 0, kinds = 0;
    for (const cost of Object.values(this.costs)) {
      const perVertex = cost.moves ? 76 : 36;   // position, normal, colour, the four numbers, a place on the sheet (and a loop)
      mesh += cost.count * (cost.vertices * perVertex + cost.triangles * 3 * 2);
      sheet += (cost.tile[0] + 2) * (cost.tile[1] + 2) * 4;
      meshTriangles += cost.count * cost.triangles;
      const wide = Math.ceil((cost.fit.w + cost.fit.d) * Math.SQRT1_2 * ppm) + 2, tall = Math.ceil(((cost.fit.w + cost.fit.d) * Math.SQRT1_2 * Math.sin(el) + cost.fit.h * Math.cos(el)) * ppm) + 2;
      cardOnce += wide * tall * 4 * 4;          // four views, four bytes a pixel
      cards += cost.count * (4 * 36 + 12);
      kinds++;
    }
    return { kinds, pieces: Object.values(this.costs).reduce((sum, c) => sum + c.count, 0), ppm,
      mesh: { mb: (mesh + sheet) / 1e6, geometry_mb: mesh / 1e6, pictures_mb: sheet / 1e6, triangles: meshTriangles, draws: 2 },
      cards_fixed_light: { mb: (cardOnce + cards) / 1e6, triangles: Object.values(this.costs).reduce((sum, c) => sum + c.count * 2, 0), draws: 1 },
      cards_relit: { mb: (cardOnce * 2 + cards) / 1e6, triangles: Object.values(this.costs).reduce((sum, c) => sum + c.count * 2, 0), draws: 1 } };
  }

  reading() {
    if (!this.ready || !this.last) return { ready: false, error: this.error };
    const now = performance.now();
    this.drawn = this.drawn.filter((at) => now - at < 1000);
    const mean = this.times.reduce((a, b) => a + b, 0) / Math.max(1, this.times.length);
    return {
      ready: true, error: this.error, display: { mode: this.display.mode, strength: this.display.strength }, figure: this.state.figure, line: this.state.line, pixel_size: this.state.pixels, level: this.level.id, view: this.state.view, peel: this.state.peel, focus: this.state.focus, dusk: this.state.dusk, live: this.state.live,
      pixels: this.size, zoom: this.zoom, ppm: this.ppm, calls: this.last.calls, triangles: this.last.triangles, draw_ms: mean, measured: this.measured || null,
      drawn_last_second: this.drawn.length, frames: this.frames, memory: this.memory(), lights: this.lighting.lights.length, lamps_lit: this.lit,
      pieces: this.counts, sheet: { w: this.sheet.w, h: this.sheet.h, tiles: this.sheet.tiles }, ways: this.ways(),
      sim: !!this.state.sim, says: this.says || [],
      camera: { view: this.state.view, zoom: this.state.zoom, ppm: this.ppm, pan: this.state.pan, focus: this.state.focus, angle: this.cam.angle ?? this.state.view, moving: !!this.cam.moving },
      sprites: (this.walkers || []).map((x) => ({ who: x.who.id, sheet: x.sheet, size: x.walker.meta.sheet, compact: !!x.walker.compact, loaded: x.walker.compact ? [...x.walker.compact.sizes.keys()] : null, fetched_kb: x.walker.compact ? x.walker.compact.fetched / 1e3 : (x.walker.meta.png_bytes || 0) / 1e3, frames: x.walker.meta.frames, colours: x.walker.meta.colours, sizes: Object.keys(x.walker.meta.sizes).map(Number), by_size_mb: x.walker.meta.by_size_mb || null, memory_mb: x.walker.bytes / 1e6, fetch_kb: (x.walker.meta.png_bytes || 0) / 1e3 })),
      impostors: this.impostors ? { mode: this.impostors.mode, active: this.impostors.active, fetched_kb: this.impostors.fetched / 1e3, loads: this.impostors.loads } : null,
      batches: { world: this.world.userData.triangles, still: this.still.userData.triangles, moving: this.moving.userData.triangles, ...(this.wood ? { wood: this.wood.userData.triangles } : {}), ...(this.ropes ? { rope_segments: this.ropes.userData.segments } : {}) },
      ...(this.wood ? { wood_look: this.wood.userData.look() } : {}),
    };
  }

  set(change) {
    if ("pixels" in change) { this.state.pixels = change.pixels; this.resize(); }
    if ("dusk" in change && this.walkers?.length && !("keepClock" in change)) for (const { sim } of this.walkers) sim.jump(15 + change.dusk * 5.5);   // the slider is the clock: he is put where he would be by then
    delete change.keepClock;
    // a new thing to look at is looked at from its middle, as close as it fits (unless the change says otherwise)
    if ("focus" in change && change.focus !== this.state.focus) { if (!("pan" in change)) change.pan = [0, 0]; if (!("zoom" in change)) change.zoom = null; }
    Object.assign(this.state, change); this.invalidate(); }

  /** The display: "off", "crt" or "lcd", and how strong (0 to 1). */
  setDisplay(mode, strength = this.display.strength) {
    const was = this.display.mode;
    this.display.mode = DISPLAYS.some(([m]) => m === mode) ? mode : "off";
    this.display.strength = Math.max(0, Math.min(1, strength));
    this.state.display = this.display.mode;
    if (was !== this.display.mode) { this.display.fresh = true; this.resize(); }
    this.invalidate();
  }

  dispose() {
    this.gone = true;
    this.observer.disconnect(); this.seen.disconnect();
    for (const m of [this.world, this.still, this.moving, this.shadows, this.dots]) { m?.geometry.dispose(); m?.material.dispose(); }
    for (const entry of this.walkers || []) { entry.lit.dispose(); entry.flat?.dispose(); }
    this.cards?.dispose();
    this.impostors?.dispose();
    this.aside?.dispose(); this.liner?.quad.material.dispose(); this.display.dispose();
    this.sheet?.texture.dispose();
    this.wood?.userData.dispose();
    this.ropes?.geometry.dispose(); this.ropes?.material.dispose();
    this.renderer.dispose();
  }
}

/** What a phone would make of it: each number against a mid- to low-range phone's budget. */
export function verdict(r, onPhone) {
  if (!r.ready || !r.measured) return null;
  const phoneMs = onPhone ? r.measured.slow : r.measured.slow * BUDGET.slower;
  const rows = [
    { what: "Memory on the graphics card", value: `${r.memory.total.toFixed(1)} MB`, limit: `${BUDGET.memory_mb} MB`, ok: r.memory.total <= BUDGET.memory_mb, room: BUDGET.memory_mb / r.memory.total },
    { what: "Draws a picture", value: String(r.calls), limit: String(BUDGET.calls), ok: r.calls <= BUDGET.calls, room: BUDGET.calls / r.calls },
    { what: "Triangles a picture", value: r.triangles.toLocaleString(), limit: BUDGET.triangles.toLocaleString(), ok: r.triangles <= BUDGET.triangles, room: BUDGET.triangles / r.triangles },
    { what: onPhone ? "Time to draw a picture, here" : `Time to draw a picture, on a phone ${BUDGET.slower} times slower than this`, value: `${phoneMs.toFixed(1)} ms`, limit: `${BUDGET.frame_ms.toFixed(0)} ms`, ok: phoneMs <= BUDGET.frame_ms, room: BUDGET.frame_ms / phoneMs },
  ];
  const ok = rows.every((x) => x.ok), tight = Math.min(...rows.map((x) => x.room));
  return { ok, tight, rows, guessed: !onPhone, line: ok ? (tight > 3 ? "Comfortable on a mid- to low-range phone" : "Fits a mid- to low-range phone, without much to spare") : "Too heavy for a mid- to low-range phone as it stands" };
}

export function cottagePage({ h, wanted, made = null }) {   // `made`: a level made on the spot (the catalogue page's), in place of a file
  // `~pieces`, `~backdrop` or `~hybrid` after the level: drawn with impostors (round five), where the level has them baked
  const drawMode = ((wanted || "").match(/~(\w+)/) || [])[1] || null;
  const [id, seasonWanted] = (wanted || "santa").replace(/~\w+/, "").split("@");
  const pane = h("div", { class: "pane cottage-pane" }, h("div", { class: "status" }, "Setting the cottage out…"));
  const stage = h("div", { class: `stage cottage-stage${made ? " clay-surface" : ""}` }, pane);
  const facts = h("div", { class: "facts cottage-facts" });
  const says = h("div", { class: "cottage-verdict clay-surface" });
  const about = h("div", { class: "cottage-about" });
  const title = made ? h("h2", { class: "cottage-title" }, made.title || made.level.name) : h("h1", { class: "cottage-title" }, "Santa's vacation cottage");
  let lede = null;   // (the line under the title: a level may bring its own)
  const ways = h("div", { class: "cottage-verdict clay-surface" });
  const chip = (label, pressed, onclick) => h("button", { class: "chip clay-chip", type: "button", "aria-pressed": String(pressed), onclick }, label);
  const press = (chips, i) => chips.forEach((c, k) => c.setAttribute("aria-pressed", String(k === i)));
  const fact = (k, v, small) => h("div", { class: "fact clay-surface" }, h("div", { class: "k" }, k), h("div", { class: "v" }, v, small ? h("small", {}, ` ${small}`) : null));
  const onPhone = matchMedia("(pointer: coarse)").matches && Math.min(screen.width, screen.height) < 600;
  let cottage = null, rig = null, timer = null, syncCamera = () => {};

  // the handheld round the picture (gallery/cottage-controls.js): the pad, the face buttons, the select chips, a sheet
  const ui = viewerChrome(h, { stage, title, embedded: !!made });
  const b = ui.buttons, sel = ui.chips;
  const VIEWS = ["From the south-east", "From the south-west", "From the north-west", "From the north-east"];
  const viewName = h("span", { class: "cottage-view" }, VIEWS[0]);
  const PEELS = [["roof", "Roofs on"], ["loft", "Loft"], ["ground", "Ground floor"]];
  const peelChips = PEELS.map(([peel, label], i) => chip(label, peel === "ground", () => { press(peelChips, i); cottage.set({ peel }); rig?.save(); }));
  b.cutaway.onclick = () => { if (!cottage) return; const order = PEELS.map((p) => p[0]), peel = order[(order.indexOf(cottage.state.peel) + 1) % 3]; cottage.set({ peel }); rig?.save(); };
  const focusChips = [], focusIds = [];
  const focusRow = h("span", { class: "cottage-chips" });
  const seasonRow = h("span", { class: "cottage-chips" });
  const dusk = h("input", { type: "range", min: "0", max: "1", step: "0.01", value: "0.7", class: "cottage-dusk", "aria-label": "Time of day", oninput: () => { cottage.set({ dusk: Number(dusk.value) }); hour(); } });
  const clock = h("span", { class: "cottage-clock" });
  const timeWord = sel.time.querySelector("span");
  const hour = () => {
    const t = 15 + Number(dusk.value) * 5.5, hh = Math.floor(t + 1e-6), mm = Math.floor((t - hh) * 60 / 5) * 5, said = `${hh > 12 ? hh - 12 : hh}:${String(mm % 60).padStart(2, "0")} pm`;
    clock.textContent = `${said}${cottage?.lit ? `, ${cottage.lit} lamps lit` : ""}`;
    if (timeWord.textContent !== said) { timeWord.textContent = said; const night = Number(dusk.value) > 0.66, icon = sel.time.querySelector("svg"); if (sel.time.dataset.night !== String(night)) { sel.time.dataset.night = String(night); icon.outerHTML = night ? ICONS.moon : ICONS.sun; } }
  };
  // the toon's thought: a small pip over their head, opened into the full bubble for a few seconds when their mood
  // changes, when they are tapped (or followed), or when the pip is tapped; tapping the open bubble closes it
  const bubble = h("div", { class: "cottage-bubble", hidden: true, role: "button", tabindex: "0" });
  let thoughtUntil = 0, thoughtTimer = null;
  const think = (ms) => {
    thoughtUntil = ms ? performance.now() + ms : 0; bubble.dataset.text = "";
    clearTimeout(thoughtTimer); if (ms) thoughtTimer = setTimeout(() => cottage?.invalidate(), ms + 50);
    cottage?.invalidate();
  };
  const toggleThought = () => think(performance.now() < thoughtUntil ? 0 : 6000);
  bubble.addEventListener("click", (e) => { e.stopPropagation(); toggleThought(); });
  bubble.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggleThought(); } });
  for (const kind of ["pointerdown", "touchstart"]) bubble.addEventListener(kind, (e) => e.stopPropagation(), { passive: true });
  // three things to try on the phone itself: how Santa is drawn, who has a line round them, how big a picture pixel is
  const pick = (choices, chosen, apply) => { const chips = choices.map(([value, label]) => chip(label, value === chosen, () => { press(chips, choices.findIndex((c) => c[0] === value)); apply(value); })); return chips; };
  const figureChips = pick([["lit", "Lit by the room"], ["flat", "As he was"]], "lit", (v) => cottage.useFigure(v));
  const lineChips = pick([["all", "Everything"], ["santa", "Santa only"], ["none", "No lines"]], "all", (v) => cottage.set({ line: v }));
  const pixelChips = pick([["chunky", "Chunky"], ["medium", "Medium"], ["fine", "Fine"]], "medium", (v) => { cottage.set({ pixels: v }); fit(); });
  const dayPlay = () => {
    const on = !!cottage?.state.sim;
    if (sel.day.getAttribute("aria-pressed") === String(on)) return;
    day.setAttribute("aria-pressed", String(on)); sel.day.setAttribute("aria-pressed", String(on)); sel.day.querySelector("svg").outerHTML = on ? ICONS.pause : ICONS.play;
  };
  const day = chip("Santa's day", true, () => { cottage.set({ sim: !cottage.state.sim }); dayPlay(); });
  sel.day.onclick = () => day.click();
  const live = chip("Idle loops", true, () => { const on = !cottage.state.live; cottage.set({ live: on }); live.setAttribute("aria-pressed", String(on)); });
  const again = h("button", { class: "toggle clay-button clay-button--soft", type: "button", onclick: async () => { again.disabled = true; await cottage.measure(); again.disabled = false; show(); } }, "Measure again");
  // the day's steps: each stop of the toon's day, to jump to
  const stops = h("span", { class: "cottage-chips cottage-stops" });
  const reset = h("button", { class: "chip clay-chip", type: "button", onclick: () => { rig?.reset(); ui.open(null, false); } }, "Put the view back");
  const costs = h("a", { class: "chip clay-chip cottage-costs-link", href: "#cottage-costs", onclick: (e) => { e.preventDefault(); ui.open(null, false); document.getElementById("cottage-costs")?.scrollIntoView({ behavior: "smooth" }); } }, "What it costs to draw ↓");
  ui.section("time", "Time of day", dusk, clock);
  const daySection = ui.section("day", "The day", day, stops);
  ui.section("view", "View", viewName, reset);
  ui.section("cutaway", "Cutaway", ...peelChips);
  ui.section("look", "Look at", focusRow);
  // a level with joinery (gallery/cottage-wood.js) offers its wood looks
  const woodRow = h("span", { class: "cottage-chips" });
  const woodSection = ui.section("woodlook", "Look", woodRow);
  woodSection.hidden = true;
  const seasonSection = ui.section("season", "Season", seasonRow);
  seasonSection.hidden = true;
  const santaSection = made ? null : ui.section("figure", "Santa", ...figureChips);
  ui.section("line", "Line", ...lineChips);
  ui.section("pixels", "Pixels", ...pixelChips);
  // the display: pixel-exact, a CRT or the handheld's LCD, and how strong; kept per viewer
  let display = rememberedDisplay();
  const displayChips = pick(DISPLAYS, display.mode, (mode) => { display = { ...display, mode }; rememberDisplay(display); cottage?.setDisplay(mode, display.strength); strength.disabled = mode === "off"; });
  const strength = h("input", { type: "range", min: "0", max: "1", step: "0.05", value: String(display.strength), class: "cottage-dusk cottage-strength", "aria-label": "Display strength", disabled: display.mode === "off",
    oninput: () => { display = { ...display, strength: Number(strength.value) }; rememberDisplay(display); cottage?.setDisplay(display.mode, display.strength); } });
  ui.section("display", "Display", ...displayChips, h("label", { class: "cottage-strength-label" }, h("span", {}, "Strength"), strength));
  ui.section("motion", "Motion", live, again, made ? null : costs);
  // the handheld fits the phone: on every resize, and when the pixel size changes
  const fit = () => { layoutConsole(ui, pixelScale(cottage?.state.pixels || "medium")); };
  if (!made) { document.body.classList.add("cottage-viewer"); fit(); window.addEventListener("resize", fit); window.visualViewport?.addEventListener("resize", fit); }

  const show = () => {
    if (!cottage?.ready) return;
    const r = cottage.reading();
    if (!r.ready) return;
    hour();
    const m = r.measured;
    facts.replaceChildren(
      fact("Memory on the graphics card", `${r.memory.total.toFixed(1)} MB`, `${r.memory.geometry.toFixed(1)} shapes, ${r.memory.sheet.toFixed(1)} pictures, ${r.memory.picture.toFixed(1)} screen`),
      fact("Draws a picture", String(r.calls), `${r.triangles.toLocaleString()} triangles`),
      fact("Time to draw a picture", m ? `${m.median.toFixed(1)} ms` : "…", m ? `${m.slow.toFixed(1)} ms in the slow 5%, on this device` : "measuring"),
      fact("Pictures drawn in the last second", String(r.drawn_last_second), r.live ? "idle loops on: 12 a second at most" : "nothing moves: nothing drawn"),
      fact("Drawn at", `${r.pixels[0]} by ${r.pixels[1]}`, `${r.zoom} device pixels to each, ${r.ppm} to the metre (${Math.round(r.ppm * r.zoom)} device pixels)`),
      fact("Pieces", String(r.pieces.meshes + r.pieces.greybox + r.pieces.authored), `${r.pieces.meshes} meshes, ${r.pieces.greybox} greyboxes, ${r.pieces.authored} authored; ${r.lights} lights`),
    );
    const v = verdict(r, onPhone);
    if (v) {
      says.replaceChildren(
        h("p", { class: `cottage-line ${v.ok ? "ok" : "no"}` }, v.line, v.guessed ? " (the time is a guess from this device; open it on the phone for the real one)" : " (measured on this phone)"),
        h("table", { class: "cottage-table" }, h("tbody", {}, ...v.rows.map((row) => h("tr", { class: row.ok ? "ok" : "no" }, h("th", {}, row.what), h("td", {}, row.value), h("td", {}, `of ${row.limit}`), h("td", {}, row.room >= 1 ? `${row.room.toFixed(row.room < 10 ? 1 : 0)}× to spare` : "over"))))),
      );
    }
    const w = r.ways;
    if (w.kinds) {
      const row = (name, way, note) => h("div", { class: "cottage-way" }, h("strong", {}, name), h("span", {}, `${way.mb.toFixed(2)} MB, ${way.triangles.toLocaleString()} triangles, ${way.draws} ${way.draws === 1 ? "draw" : "draws"}`), h("small", {}, note));
      ways.replaceChildren(
        h("p", { class: "cottage-line" }, `Meshes or cards? The ${w.pieces} pieces that have a mesh (${w.kinds} kinds), each way`),
        row("Small meshes, as drawn here", w.mesh, "lit by the hour and by every lamp; any of the four views; one thing can stand in or behind another"),
        row("Cards, one picture a view", w.cards_fixed_light, "the light is painted in, so a new set for every hour; a card is flat, so sitting in a chair has to be pictured together"),
        row("Cards that can be lit again", w.cards_relit, "colour and facing for each of the four views"),
        h("p", { class: "cottage-note" }, `Cards counted at ${w.ppm} pixels a metre, the closest the camera comes. Either way the pieces are one or two draws, and the picture is small, so neither way is what the time goes on.`));
    }
    window.forgeCottage = { ...r, verdict: v, presets: rig ? rig.presets() : [] };
    if (r.sprites.length) {
      const sp = r.sprites[0];
      const whose = cottage.walkers[0]?.who.short || "Santa";   // (the stand-in sheet is Roosevelt's own walk: a stand-in only for anyone else)
      facts.append(fact(`${whose}'s sprite sheet`, `${sp.memory_mb.toFixed(1)} MB`, `one sheet, ${sp.size[0]} by ${sp.size[1]}${r.figure === "lit" ? ": which way each pixel faces and which of his colours it is" : ""}; ${sp.frames} frames at ${sp.sizes.length} sizes (${Math.min(...sp.sizes)} to ${Math.max(...sp.sizes)} pixels a metre), ${sp.colours} colours${sp.sheet === "stand-in" && whose === "Santa" ? "; a stand-in toon until Santa is made" : ""}`));
    }
  };

  (async () => {
    try {
      const [level, [shared, own], manifest] = await Promise.all([
        made ? made.level : fetch(`cottage/levels/${id}.json`).then((r) => r.json()),
        // the resort's shared catalogue, with the cottage levels' own story pieces laid over it
        Promise.all([made?.catalogue || loadCatalogue(), fetch("cottage/catalogue.json").then((r) => r.json())]),
        fetch("cottage/meshes/manifest.json").then((r) => (r.ok ? r.json() : { meshes: {} })).catch(() => ({ meshes: {} })),
      ]);
      pane.replaceChildren();
      if (!made) title.textContent = level.name;
      // a level says whose catalogue it is furnished from: the resort's alone (a showroom), or with the cottage's own
      // story pieces laid over (Santa's household)
      const catalogue = forCottage(shared, /resort(\.json)?$/.test(level.catalogue || "") ? null : own);
      // and a level's own stand-ins for kinds not made yet (greyboxes until their meshes exist), laid over both
      if (level.kinds) catalogue.kinds = { ...catalogue.kinds, ...level.kinds };
      if (level.lede) lede.textContent = level.lede;
      if (level.seasons) {
        if (seasonWanted && level.seasons.includes(seasonWanted)) level.site.season = seasonWanted;
        const now = level.site.season;
        seasonRow.append(...level.seasons.map((season) => chip(season[0].toUpperCase() + season.slice(1), season === now, () => { location.hash = `#/cottage/${id}${season === (level.home_season || "summer") ? "" : `@${season}`}`; })));
        seasonSection.hidden = false;
        sel.season.hidden = false;
        sel.season.querySelector("span").textContent = now[0].toUpperCase() + now.slice(1);
      }
      cottage = new Cottage(pane, level, catalogue, manifest);
      cottage.compactFigures = !!drawMode;   // every impostor way (and `~compact` on its own) draws the toons from compact sheets
      page.cottage = cottage;
      cottage.setDisplay(display.mode, display.strength);
      dusk.value = String(cottage.state.dusk);
      const targets = [...level.buildings.map((b) => [b.id, b.name.replace(/^The /, "").replace(/^./, (c) => c.toUpperCase())]), ...(level.spots || []).map((s) => [s.id, s.name]), ["all", "The whole place"]];
      targets.forEach(([focus, label], i) => { const c = chip(label, i === 0, () => { press(focusChips, i); cottage.set({ focus }); rig?.save(); }); focusChips.push(c); focusIds.push(focus); focusRow.append(c); });
      about.replaceChildren(
        level.occupants.length ? h("h2", {}, "Who is staying") : null,
        ...level.occupants.map((who) => h("div", { class: "cottage-who clay-surface" }, h("h3", {}, who.name), h("p", {}, who.who), h("ul", {}, ...who.brief.map((line) => h("li", {}, line))), h("p", { class: "cottage-like" }, who.like),
          who.roles ? h("div", { class: "cottage-roles" }, h("p", {}, "What she does, three ways (the first is the one laid out here):"),
            h("ul", {}, ...who.roles.options.map((role) => h("li", {}, h("strong", {}, role.name), `: ${role.about} Her room: ${role.room}.`)))) : null)),
        // a gallery's museum labels: each piece's number, what it tests, what we expect, and (once it is made) what happened
        ...(level.labels ? [h("h2", {}, level.labels.title || "The labels"), level.labels.about ? h("p", {}, level.labels.about) : null,
          ...level.labels.rows.map((row) => h("div", { class: "cottage-labels" }, h("h3", {}, row.title),
            ...row.cards.map((card) => h("div", { class: "cottage-label clay-surface" }, h("strong", {}, `${card.n}. ${card.title}`),
              h("p", {}, h("em", {}, "Tests: "), card.variable), h("p", {}, h("em", {}, "We expect: "), card.hypothesis),
              h("p", { class: card.result ? "" : "cottage-note" }, h("em", {}, "Result: "), card.result || "not made yet (a greybox stands in)")))))] : []),
        h("h2", {}, "What the level file holds"),
        h("p", {}, `${level.floors.length} floors, ${level.buildings.length} buildings, ${level.rooms.length} rooms (${level.rooms.map((r) => r.name).join("; ")}), ${level.layout.items.length} furnishings from the catalogue, ${level.landscape.items.length} things in the landscape, ${cottage.lighting.lights.length} lights, ${level.occupants.length} occupants.`),
      );
      await cottage.load();
      if (["pieces", "backdrop", "hybrid"].includes(drawMode) && level.impostors) {
        const base = `cottage/impostors/${level.impostors}`;
        const manifest = await fetch(`${base}/manifest.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
        if (manifest) {
          cottage.impostors = new Impostors(cottage, manifest, drawMode, { base, glsl: LIGHT_GLSL, glowCount: LIGHTS + 2 });
          cottage.aside?.dispose(); cottage.aside = null; cottage.liner = null;   // the line pass again, reading a backdrop's baked outline
        }
      }
      if (cottage.wood) {
        woodRow.append(...pick(LOOKS, cottage.wood.userData.look(), (look) => { cottage.wood.userData.setLook(look); cottage.invalidate(); }));
        woodSection.hidden = false;
      }
      // whoever walks their day can be followed, and is, to begin with
      cottage.walkers.forEach(({ who }) => {
        const i = focusChips.length;
        const c = chip(`Follow ${who.short}`, false, () => { press(focusChips, i); rig?.follow(who.id); ui.open(null, false); });
        focusChips.push(c); focusIds.push(who.id); focusRow.insertBefore(c, focusRow.children[0] || null);
      });
      const toon = cottage.walkers[0]?.who;
      if (toon && toon.id !== "santa") { day.textContent = `${toon.short}'s day`; lineChips[1].textContent = `${toon.short} only`; if (santaSection) santaSection.querySelector("h3").textContent = toon.short; }
      if (toon) {
        sel.day.hidden = false; sel.day.setAttribute("aria-label", `${toon.short}'s day`); sel.day.title = `${toon.short}'s day: play or pause`;
        daySection.querySelector("h3").textContent = `${toon.short}'s day`;
        stops.append(...toon.day.stops.map((stop) => h("button", { class: "chip clay-chip", type: "button", onclick: () => { cottage.set({ sim: true, dusk: Math.max(0, Math.min(1, (stop.t0 + 0.02 - 15) / 5.5)) }); dayPlay(); dusk.value = String(cottage.state.dusk); hour(); } },
          `${Math.floor(stop.t0) > 12 ? Math.floor(stop.t0) - 12 : Math.floor(stop.t0)}:${String(Math.round((stop.t0 % 1) * 60)).padStart(2, "0")} ${stop.label}`)));
        cottage.set({ focus: toon.id, keepClock: true }); pane.append(bubble);
      } else daySection.hidden = true;
      dayPlay();
      // the camera's controls, and where it opens: on the toon, close (or where this level was last left)
      rig = new CameraRig(cottage, { surface: pane, persist: made ? null : `forge.cottage.camera.${id}`, defaultFocus: cottage.state.focus,
        onChange: () => press(focusChips, focusIds.indexOf(cottage.state.focus)) });
      page.rig = rig;
      if (!rig.restore() && toon) cottage.state.zoom = rig.openPpm();
      rig.onChange();
      syncCamera = wireCamera(ui, rig, { followName: toon?.short });
      { const follow = rig.follow.bind(rig); rig.follow = (...a) => { think(6000); return follow(...a); }; }   // tapping the toon opens their thought too
      cottage.onResize = () => { rig.cached = null; };
      cottage.onDraw = () => {
        // the clock, the cutaway, the camera's buttons and the bubble follow what was just drawn
        if (Math.abs(Number(dusk.value) - cottage.state.dusk) > 0.004) dusk.value = String(cottage.state.dusk);
        hour(); dayPlay();
        PEELS.forEach(([peel], i) => peelChips[i].setAttribute("aria-pressed", String(peel === cottage.state.peel)));
        if (b.cutaway.dataset.peel !== cottage.state.peel) { b.cutaway.dataset.peel = cottage.state.peel; b.cutaway.innerHTML = ICONS[cottage.state.peel]; b.cutaway.setAttribute("aria-label", `Cutaway: ${PEEL_NAMES[cottage.state.peel]}`); }
        viewName.textContent = VIEWS[cottage.state.view];
        syncCamera();
        const say = (cottage.says || [])[0];
        if (!say || !say.shown) { bubble.hidden = true; return; }
        const k = cottage.zoom / (window.devicePixelRatio || 1);
        const text = say.going ? `→ ${say.title}` : say.title;
        if (!say.going && bubble.dataset.mood !== say.title) { bubble.dataset.mood = say.title; think(4500); }   // a new mood: say it, briefly
        const open = performance.now() < thoughtUntil, sign = say.going ? "→" : say.score >= 0.6 ? "＋" : "－";
        if (bubble.dataset.text !== `${open}|${text}`) {
          bubble.dataset.text = `${open}|${text}`;
          if (open) bubble.replaceChildren(h("strong", {}, say.going ? text : `${sign} ${say.title}`), say.going || !say.why ? null : h("small", {}, say.why));
          else bubble.replaceChildren(h("strong", {}, sign));
          bubble.className = `cottage-bubble ${say.going ? "going" : say.score >= 0.6 ? "glad" : "sorry"}${open ? " open" : " pip"}`;
          bubble.setAttribute("aria-label", open ? `${say.title}: tap to close` : `${toon?.short || "They"}: ${say.title}. Tap to read`);
          bubble.title = open ? "" : text;
        }
        bubble.hidden = false;
        const edge = open ? 70 : 16;
        const x = Math.max(edge, Math.min(pane.clientWidth - edge, cottage.canvas.offsetLeft + say.x * k)), y = Math.max(open ? 38 : 26, cottage.canvas.offsetTop + say.y * k);
        bubble.style.transform = `translate(${Math.round(x)}px, ${Math.round(y)}px) translate(-50%, -100%)`;
      };
      cottage.invalidate();
      await new Promise((r) => setTimeout(r, 300));
      await cottage.measure();
      show();
      timer = setInterval(show, 500);
    } catch (error) {
      pane.replaceChildren(h("div", { class: "status" }, `The cottage could not be set out: ${error.message}`));
      window.forgeCottage = { ready: false, error: String(error.stack || error) };
    }
  })();

  lede = h("p", { class: "cottage-lede" }, made?.lede || (id === "santa" ? "The world's busiest host gets hosted. A level of the dollhouse game, drawn the way the game will draw it: turn it, lift the roofs, and let the evening come."
    : "A level of the dollhouse game, drawn the way the game will draw it: turn it, lift the roofs, and let the evening come."));
  const below = h("div", { class: "cottage-below" },
    made ? null : lede,
    h("h2", { id: "cottage-costs" }, "What it costs to draw"), says, facts, ways, about);
  const page = h("section", { class: `cottage-page${made ? "" : " cottage-page--viewer"}` },
    made ? title : null, made ? lede : null,
    ui.console, below);
  page.dispose = () => {
    clearInterval(timer); rig?.dispose(); cottage?.dispose(); delete window.forgeCottage;
    if (!made) { document.body.classList.remove("cottage-viewer"); delete document.body.dataset.cottageLayout; window.removeEventListener("resize", fit); window.visualViewport?.removeEventListener("resize", fit); }
  };
  return page;
}
