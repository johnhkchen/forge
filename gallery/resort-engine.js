// The resort's engine: a walkable 3D place drawn small and shown in square pixels, people as flat baked cards.
//
// The dollhouse (cottage.js) looks from a fixed corner. This looks from anywhere, so it is its own small engine, built
// on the same ideas and the same budget (cottage.js `verdict`): few draws, small pictures, nothing drawn that is not
// needed.
//
//   Atlas         every small picture of a scene on one sheet
//   WorldBuilder  everything solid in a scene as ONE draw: what is authored here (walls, floors, roofs: boxes with
//                 painted colours) and every small painted mesh from the pipeline (clean.py), on the one sheet. A thing
//                 that moves has a "slot": a row of a small table the graphics card reads, holding where it is, how much
//                 of it is painted yet, and whether it shows. Moving a thing is writing sixteen numbers.
//   CardBatch     every person in a scene as ONE draw: two triangles each, a frame of a sheet baked from the rigged,
//                 walking figure (scripts/resort/bake_cards.py). A card turns to face the eye and shows the figure
//                 from the side nearest to how it is turned to the eye (two sides baked for most people, five for the
//                 visitor, each mirrored for the other half), and flips like paper when it turns right over.
//   Shadows       a soft round shadow under each person and thing that moves: one draw
//   Glass         every pane in a scene: one draw
//   Stage         the renderer: a small picture, shown at a whole number of screen pixels to each
//   Mover         a body that runs, jumps and stops at walls
//   Rig           the eye: behind and above the visitor, turned by a drag
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

export const BUDGET = { memory_mb: 70, calls: 40, triangles: 200000, frame_ms: 33.3 };   // cottage.js: a mid- to low-range phone
export const rgb = (n) => [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
export const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
export const lerp = (a, b, t) => a + (b - a) * t;
export const ease = (t) => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
export const turnTo = (from, to) => Math.atan2(Math.sin(to - from), Math.cos(to - from));

// ---------------------------------------------------------------- pictures

/** Every small picture of a scene on one sheet. Tiles are laid in rows, each with its edge repeated round it. */
export class Atlas {
  constructor(w = 1024, h = 1024) {
    this.w = w; this.h = h;
    this.canvas = document.createElement("canvas");
    this.canvas.width = w; this.canvas.height = h;
    this.ctx = this.canvas.getContext("2d", { willReadFrequently: false });
    this.ctx.imageSmoothingEnabled = false;
    this.x = 0; this.y = 0; this.row = 0; this.tiles = 0;
    this.ctx.fillStyle = "#fff";
    this.ctx.fillRect(0, 0, 8, 8);
    this.white = [4 / w, 1 - 4 / h];
    this.x = 10; this.row = 10;
  }

  /** Lay a picture (an image, a canvas) on the sheet, `w` by `h` pixels; returns where it lies. */
  add(image, w = image.width, h = image.height) {
    const pad = 2;
    if (this.x + w + pad * 2 > this.w) { this.x = 0; this.y += this.row; this.row = 0; }
    if (this.y + h + pad * 2 > this.h) throw new Error(`the sheet of ${this.w} by ${this.h} is full`);
    const x = this.x + pad, y = this.y + pad, c = this.ctx;
    c.drawImage(image, 0, 0, image.width, image.height, x, y, w, h);
    // the edge repeated outward, so a neighbour never shows along a seam
    c.drawImage(this.canvas, x, y, w, 1, x, y - pad, w, pad);
    c.drawImage(this.canvas, x, y + h - 1, w, 1, x, y + h, w, pad);
    c.drawImage(this.canvas, x, y - pad, 1, h + pad * 2, x - pad, y - pad, pad, h + pad * 2);
    c.drawImage(this.canvas, x + w - 1, y - pad, 1, h + pad * 2, x + w, y - pad, pad, h + pad * 2);
    this.x += w + pad * 2; this.row = Math.max(this.row, h + pad * 2); this.tiles++;
    return { x, y, w, h };
  }

  /** A place on a tile (u across, v down, as a glTF has them) as a place on the sheet. */
  at(rect, u, v) { return [(rect.x + u * rect.w) / this.w, 1 - (rect.y + v * rect.h) / this.h]; }

  texture() {
    const t = new THREE.CanvasTexture(this.canvas);
    t.magFilter = THREE.NearestFilter; t.minFilter = THREE.LinearFilter; t.generateMipmaps = false;
    t.colorSpace = THREE.NoColorSpace;
    return t;
  }

  get bytes() { return this.w * this.h * 4; }
}

/** What the page fetches, once each: small meshes, figures' sheets, pictures. */
export class Assets {
  constructor(base = "") { this.base = base; this.cache = new Map(); this.loader = new GLTFLoader(); this.fetched = 0; }

  once(key, make) {
    if (!this.cache.has(key)) this.cache.set(key, make().catch((e) => { console.warn("resort: could not load", key, e.message || e); return null; }));
    return this.cache.get(key);
  }

  image(url) {
    return this.once("image:" + url, () => new Promise((yes, no) => {
      const img = new Image();
      img.onload = () => yes(img); img.onerror = () => no(new Error("no picture at " + url));
      img.src = this.base + url;
    }));
  }

  json(url) { return this.once("json:" + url, () => fetch(this.base + url).then((r) => { if (!r.ok) throw new Error(r.status + " " + url); return r.json(); })); }

  /** A small painted mesh from the pipeline: its points, its picture and its box. */
  mesh(url) {
    return this.once("mesh:" + url, async () => {
      const gltf = await this.loader.loadAsync(this.base + url);
      gltf.scene.updateMatrixWorld(true);
      const parts = [];
      gltf.scene.traverse((o) => { if (o.isMesh) parts.push(o); });
      const P = [], N = [], U = [], I = [], C = [];
      let image = null, coloured = false, base = 0;
      const v = new THREE.Vector3(), nm = new THREE.Matrix3();
      for (const m of parts) {
        const g = m.geometry, pos = g.attributes.position, nor = g.attributes.normal, uv = g.attributes.uv, col = g.attributes.color;
        nm.getNormalMatrix(m.matrixWorld);
        if (m.material.map?.image && !image) image = m.material.map.image;
        if (col) coloured = true;
        for (let i = 0; i < pos.count; i++) {
          v.fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld); P.push(v.x, v.y, v.z);
          if (nor) { v.fromBufferAttribute(nor, i).applyMatrix3(nm).normalize(); N.push(v.x, v.y, v.z); } else N.push(0, 1, 0);
          U.push(uv ? uv.getX(i) : 0, uv ? uv.getY(i) : 0);
          if (col) C.push(col.getX(i), col.getY(i), col.getZ(i)); else C.push(1, 1, 1);
        }
        const idx = g.index;
        if (idx) for (let i = 0; i < idx.count; i++) I.push(base + idx.getX(i)); else for (let i = 0; i < pos.count; i++) I.push(base + i);
        base += pos.count;
        g.dispose();
      }
      const box = new THREE.Box3().setFromArray(P);
      return { url, P, N, U, I, C, image, coloured, box, size: box.getSize(new THREE.Vector3()), triangles: I.length / 3 };
    });
  }

  /** A rigged figure as it came from the pipeline (the puppet on the capture stage): the scene, its bones, its walk. */
  figure(url) {
    return this.once("figure:" + url, async () => {
      const gltf = await this.loader.loadAsync(this.base + url);
      return gltf;
    });
  }

  /** A figure's baked cards: the sheet's index picture (one byte a pixel) and what is where on it. */
  sheet(id) {
    return this.once("sheet:" + id, async () => {
      const [meta, img] = await Promise.all([this.json(`resort/cards/${id}.json`), this.image(`resort/cards/${id}.png`)]);
      if (!meta || !img) throw new Error("no cards for " + id);
      const c = document.createElement("canvas");
      c.width = img.width; c.height = img.height;
      const ctx = c.getContext("2d", { willReadFrequently: true });
      ctx.drawImage(img, 0, 0);
      const px = ctx.getImageData(0, 0, img.width, img.height).data, index = new Uint8Array(img.width * img.height);
      for (let i = 0; i < index.length; i++) index[i] = px[i * 4];
      return { id, meta, index, w: img.width, h: img.height };
    });
  }
}

// ---------------------------------------------------------------- the solid world, one draw

const WORLD_VERT = /* glsl */`
  precision highp float;
  uniform highp sampler2D slots;
  attribute vec4 tint;
  attribute vec2 aux;
  varying vec2 vUv; varying vec4 vTint; varying vec3 vN; varying vec3 vW; varying float vH; varying vec4 vPrm; varying float vDepth;
  void main() {
    int s = int(aux.x + 0.5);
    mat4 m = mat4(texelFetch(slots, ivec2(0, s), 0), texelFetch(slots, ivec2(1, s), 0), texelFetch(slots, ivec2(2, s), 0), texelFetch(slots, ivec2(3, s), 0));
    vPrm = texelFetch(slots, ivec2(4, s), 0);
    vec4 w = m * vec4(position, 1.0);
    vN = normalize(mat3(m) * normal);
    vW = w.xyz; vUv = uv; vTint = tint; vH = aux.y;
    vec4 v = viewMatrix * w;
    vDepth = -v.z;
    gl_Position = projectionMatrix * v;
    if (vPrm.z < 0.5) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);   // put away
  }`;

const LIGHT_GLSL = /* glsl */`
  uniform vec3 sunDir; uniform vec3 sunColor; uniform vec3 skyColor; uniform vec3 groundColor;
  uniform vec4 lampAt[8]; uniform vec3 lampColor[8]; uniform int lamps;
  uniform vec3 fogColor; uniform vec2 fogRange;
  vec3 lightOn(vec3 n, vec3 w) {
    float d = dot(n, sunDir);
    float tone = d > 0.4 ? 1.0 : (d > -0.15 ? 0.62 : 0.3);            // three flat tones
    vec3 l = mix(groundColor, skyColor, n.y * 0.5 + 0.5) + sunColor * tone;
    for (int i = 0; i < 8; i++) {
      if (i >= lamps) break;
      vec3 to = lampAt[i].xyz - w;
      float far = length(to), reach = clamp(1.0 - far / lampAt[i].w, 0.0, 1.0);
      reach = floor(reach * 4.0 + 0.5) / 4.0;                          // in bands
      l += lampColor[i] * reach * (0.45 + 0.55 * max(dot(n, to / max(far, 0.001)), 0.0));
    }
    return l;
  }
  vec3 fogged(vec3 c, float depth) { return mix(c, fogColor, clamp((depth - fogRange.x) / (fogRange.y - fogRange.x), 0.0, 1.0) * 0.92); }`;

const WORLD_FRAG = /* glsl */`
  precision highp float;
  uniform sampler2D atlas;
  uniform vec3 clayA; uniform vec3 clayB;
  varying vec2 vUv; varying vec4 vTint; varying vec3 vN; varying vec3 vW; varying float vH; varying vec4 vPrm; varying float vDepth;
  ${LIGHT_GLSL}
  void main() {
    vec3 paint = texture2D(atlas, vUv).rgb * vTint.rgb;
    if (vTint.a > 1.5) { gl_FragColor = vec4(paint, 1.0); return; }      // the sky: as painted, no light, no haze
    // a piece not painted yet is bare clay; the paint comes up from its foot, with a brushed edge
    float edge = vH + 0.035 * sin(vUv.x * 61.0 + vUv.y * 37.0);
    float bare = 1.0 - step(edge, vPrm.x * 1.08 - 0.04);
    float lum = dot(paint, vec3(0.3, 0.59, 0.11));
    paint = mix(paint, mix(clayA, clayB, smoothstep(0.1, 0.9, lum)), bare);
    vec3 n = normalize(gl_FrontFacing ? vN : -vN);
    float glow = clamp(vTint.a + vPrm.y, 0.0, 1.0);
    vec3 lit = paint * lightOn(n, vW);
    vec3 c = mix(lit, paint * 1.15, glow);
    gl_FragColor = vec4(fogged(c, vDepth), 1.0);
  }`;

/** Everything solid in a scene, gathered into one draw. */
export class WorldBuilder {
  constructor(atlas) {
    this.atlas = atlas;
    this.P = []; this.N = []; this.U = []; this.C = []; this.A = []; this.I = [];
    this.slots = 1;      // slot 0 never moves
    this.count = 0;
    this.rects = new Map(); this.tile = 128;   // a piece's picture on the sheet: 128 pixels square is plenty at this size of screen
  }

  slot() { return this.slots++; }

  vert(x, y, z, nx, ny, nz, u, v, c, glow = 0, slot = 0, h = 0) {
    this.P.push(x, y, z); this.N.push(nx, ny, nz); this.U.push(u, v); this.C.push(c[0], c[1], c[2], glow); this.A.push(slot, h);
    return this.count++;
  }

  /** A flat four-cornered face: corners round it as seen from its front (anticlockwise). o: glow, slot, rect (a tile), both (seen from behind too). */
  quad(a, b, c, d, colour, o = {}) {
    const col = typeof colour === "number" ? rgb(colour) : colour;
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = d[0] - a[0], vy = d[1] - a[1], vz = d[2] - a[2];
    let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    const len = Math.hypot(nx, ny, nz) || 1; nx /= len; ny /= len; nz /= len;
    const [wu, wv] = this.atlas.white, r = o.rect;
    const uv = r ? [this.atlas.at(r, 0, 1), this.atlas.at(r, 1, 1), this.atlas.at(r, 1, 0), this.atlas.at(r, 0, 0)] : [[wu, wv], [wu, wv], [wu, wv], [wu, wv]];
    const cs = o.colours || [col, col, col, col];
    const i = [a, b, c, d].map((p, k) => this.vert(p[0], p[1], p[2], nx, ny, nz, uv[k][0], uv[k][1], typeof cs[k] === "number" ? rgb(cs[k]) : cs[k], o.glow || 0, o.slot || 0, o.hs ? o.hs[k] : o.h ?? 0));
    this.I.push(i[0], i[1], i[2], i[0], i[2], i[3]);
    if (o.both) this.I.push(i[0], i[2], i[1], i[0], i[3], i[2]);
    return this;
  }

  /** A box standing on y0, w across (x), h up, d deep (z), about its middle; o.ry turns it; o.top/o.side recolour; o.skip: faces left out ("b" bottom, "t" top, n s e w). */
  box(x, y0, z, w, h, d, colour, o = {}) {
    const cs = Math.cos(o.ry || 0), sn = Math.sin(o.ry || 0);
    const at = (px, py, pz) => [x + px * cs + pz * sn, y0 + py, z - px * sn + pz * cs];
    const hw = w / 2, hd = d / 2, skip = o.skip || "b";
    const top = o.top ?? colour, shade = o.side ?? colour;
    const q = (a, b, c, e, col) => this.quad(at(...a), at(...b), at(...c), at(...e), col, o);
    if (!skip.includes("t")) q([-hw, h, hd], [hw, h, hd], [hw, h, -hd], [-hw, h, -hd], top);
    if (!skip.includes("b")) q([-hw, 0, -hd], [hw, 0, -hd], [hw, 0, hd], [-hw, 0, hd], colour);
    if (!skip.includes("s")) q([-hw, 0, hd], [hw, 0, hd], [hw, h, hd], [-hw, h, hd], colour);
    if (!skip.includes("n")) q([hw, 0, -hd], [-hw, 0, -hd], [-hw, h, -hd], [hw, h, -hd], colour);
    if (!skip.includes("e")) q([hw, 0, hd], [hw, 0, -hd], [hw, h, -hd], [hw, h, hd], shade);
    if (!skip.includes("w")) q([-hw, 0, -hd], [-hw, 0, hd], [-hw, h, hd], [-hw, h, -hd], shade);
    return this;
  }

  /** An upright round post or drum on y0: radius r (r2 at the top), h tall. o.seg sides, o.cap a lid, o.top its colour. */
  cyl(x, y0, z, r, h, colour, o = {}) {
    const seg = o.seg || 10, r2 = o.r2 ?? r, col = typeof colour === "number" ? rgb(colour) : colour, [wu, wv] = this.atlas.white;
    const ring = [];
    for (let k = 0; k < seg; k++) {
      const a = (k / seg) * Math.PI * 2, c = Math.cos(a), s = Math.sin(a), slope = (r - r2) / (h || 1), nl = Math.hypot(1, slope);
      ring.push([this.vert(x + c * r, y0, z + s * r, c / nl, slope / nl, s / nl, wu, wv, col, o.glow || 0, o.slot || 0, 0),
        this.vert(x + c * r2, y0 + h, z + s * r2, c / nl, slope / nl, s / nl, wu, wv, col, o.glow || 0, o.slot || 0, 0)]);
    }
    for (let k = 0; k < seg; k++) { const [a, b] = ring[k], [c, d] = ring[(k + 1) % seg]; this.I.push(a, b, d, a, d, c); }
    if (o.cap !== false) {
      const tc = typeof (o.top ?? colour) === "number" ? rgb(o.top ?? colour) : (o.top ?? colour);
      const mid = this.vert(x, y0 + h, z, 0, 1, 0, wu, wv, tc, o.glow || 0, o.slot || 0, 0), rim = [];
      for (let k = 0; k < seg; k++) { const a = (k / seg) * Math.PI * 2; rim.push(this.vert(x + Math.cos(a) * r2, y0 + h, z + Math.sin(a) * r2, 0, 1, 0, wu, wv, tc, o.glow || 0, o.slot || 0, 0)); }
      for (let k = 0; k < seg; k++) this.I.push(mid, rim[(k + 1) % seg], rim[k]);
    }
    return this;
  }

  /** A pitched roof over a w by d footprint whose eaves are at y0: ridge along x (or along z with o.alongZ), `rise` high, with gable ends filled. */
  roof(x, y0, z, w, d, rise, colour, o = {}) {
    const hw = w / 2, hd = d / 2, g = o.gable ?? colour, R = (px, py, pz) => (o.alongZ ? [x + pz, y0 + py, z + px] : [x + px, y0 + py, z + pz]);
    const [a, b] = o.alongZ ? [hd, hw] : [hw, hd];
    this.quad(R(-a, 0, b), R(a, 0, b), R(a, rise, 0), R(-a, rise, 0), colour, { ...o, both: true });
    this.quad(R(a, 0, -b), R(-a, 0, -b), R(-a, rise, 0), R(a, rise, 0), colour, { ...o, both: true });
    this.quad(R(a, 0, b), R(a, 0, -b), R(a, rise, 0), R(a, rise, 0), g, { ...o, both: true });
    this.quad(R(-a, 0, -b), R(-a, 0, b), R(-a, rise, 0), R(-a, rise, 0), g, { ...o, both: true });
    return this;
  }

  /** A small painted mesh from the pipeline, moved by `matrix`. o.slot: it moves; o.tint; o.glow; o.rect: its picture's tile (laid once, shared). */
  mesh(asset, matrix, o = {}) {
    if (!asset) return this;
    // its picture is laid on this scene's sheet once, however many times the piece stands in the scene
    if (asset.image && !this.rects.has(asset)) { const t = Math.min(o.tile || this.tile, asset.image.width); this.rects.set(asset, this.atlas.add(asset.image, t, t)); }
    const rect = this.rects.get(asset);
    const tint = o.tint ? rgb(o.tint) : [1, 1, 1], v = new THREE.Vector3(), nm = new THREE.Matrix3().getNormalMatrix(matrix), base = this.count;
    const lo = asset.box.min.y, tall = asset.size.y || 1, [wu, wv] = this.atlas.white;
    for (let i = 0; i < asset.P.length / 3; i++) {
      const h = (asset.P[i * 3 + 1] - lo) / tall;
      v.set(asset.P[i * 3], asset.P[i * 3 + 1], asset.P[i * 3 + 2]).applyMatrix4(matrix);
      const px = v.x, py = v.y, pz = v.z;
      v.set(asset.N[i * 3], asset.N[i * 3 + 1], asset.N[i * 3 + 2]).applyMatrix3(nm).normalize();
      const [u, w] = rect ? this.atlas.at(rect, asset.U[i * 2], asset.U[i * 2 + 1]) : [wu, wv];
      const c = asset.coloured ? [asset.C[i * 3] * tint[0], asset.C[i * 3 + 1] * tint[1], asset.C[i * 3 + 2] * tint[2]] : tint;
      this.vert(px, py, pz, v.x, v.y, v.z, u, w, c, o.glow || 0, o.slot || 0, h);
    }
    for (const i of asset.I) this.I.push(base + i);
    return this;
  }

  build(light = {}) {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(this.P, 3));
    g.setAttribute("normal", new THREE.Float32BufferAttribute(this.N, 3));
    g.setAttribute("uv", new THREE.Float32BufferAttribute(this.U, 2));
    g.setAttribute("tint", new THREE.Float32BufferAttribute(this.C, 4));
    g.setAttribute("aux", new THREE.Float32BufferAttribute(this.A, 2));
    g.setIndex(this.count > 65535 ? new THREE.Uint32BufferAttribute(this.I, 1) : new THREE.Uint16BufferAttribute(this.I, 1));
    const bytes = this.count * (3 + 3 + 2 + 4 + 2) * 4 + this.I.length * (this.count > 65535 ? 4 : 2);
    const world = new World(g, this.atlas, this.slots, light);
    world.triangles = this.I.length / 3; world.bytes = bytes;
    this.P = this.N = this.U = this.C = this.A = this.I = null;
    return world;
  }
}

const IDENTITY = new THREE.Matrix4();

export class World {
  constructor(geometry, atlas, slots, light) {
    this.atlas = atlas;
    this.slotData = new Float32Array(slots * 5 * 4);
    for (let s = 0; s < slots; s++) { IDENTITY.toArray(this.slotData, s * 20); this.slotData.set([1, 0, 1, 0], s * 20 + 16); }
    this.slotTex = new THREE.DataTexture(this.slotData, 5, slots, THREE.RGBAFormat, THREE.FloatType);
    this.slotTex.magFilter = this.slotTex.minFilter = THREE.NearestFilter; this.slotTex.needsUpdate = true;
    this.texture = atlas.texture();
    this.uniforms = {
      slots: { value: this.slotTex }, atlas: { value: this.texture },
      clayA: { value: new THREE.Vector3(0.50, 0.47, 0.45) }, clayB: { value: new THREE.Vector3(0.80, 0.77, 0.73) },
      ...lightUniforms(light),
    };
    this.material = new THREE.ShaderMaterial({ uniforms: this.uniforms, vertexShader: WORLD_VERT, fragmentShader: WORLD_FRAG, side: THREE.DoubleSide });
    this.mesh = new THREE.Mesh(geometry, this.material);
    this.mesh.frustumCulled = false;
    this.slots = slots;
  }

  /** Where a moving thing is. */
  place(slot, matrix) { matrix.toArray(this.slotData, slot * 20); this.slotTex.needsUpdate = true; }

  /** How much of it is painted (0 bare clay, 1 all), how much it glows, whether it shows. */
  dress(slot, { paint, glow, show } = {}) {
    const at = slot * 20 + 16;
    if (paint !== undefined) this.slotData[at] = paint;
    if (glow !== undefined) this.slotData[at + 1] = glow;
    if (show !== undefined) this.slotData[at + 2] = show ? 1 : 0;
    this.slotTex.needsUpdate = true;
  }

  get memory() { return this.bytes + this.atlas.bytes + this.slotData.byteLength; }

  dispose() { this.mesh.geometry.dispose(); this.material.dispose(); this.texture.dispose(); this.slotTex.dispose(); }
}

/** The light of a scene: the sun, the sky and ground it stands between, up to eight lamps, and the haze. */
export function lightUniforms(l = {}) {
  const sun = new THREE.Vector3(...(l.sun || [0.45, 0.8, 0.4])).normalize();
  const lamps = (l.lamps || []).slice(0, 8);
  const at = Array.from({ length: 8 }, (_, i) => new THREE.Vector4(...(lamps[i] ? [lamps[i].x, lamps[i].y, lamps[i].z, lamps[i].reach || 6] : [0, 0, 0, 1])));
  const col = Array.from({ length: 8 }, (_, i) => new THREE.Vector3(...(lamps[i] ? rgb(lamps[i].colour ?? 0xffd9a0).map((v) => v * (lamps[i].power ?? 0.6)) : [0, 0, 0])));
  return {
    sunDir: { value: sun }, sunColor: { value: new THREE.Vector3(...rgb(l.sunColour ?? 0x8a8478)) },
    skyColor: { value: new THREE.Vector3(...rgb(l.sky ?? 0x8f97a6)) }, groundColor: { value: new THREE.Vector3(...rgb(l.ground ?? 0x6f6a66)) },
    lampAt: { value: at }, lampColor: { value: col }, lamps: { value: lamps.length },
    fogColor: { value: new THREE.Vector3(...rgb(l.fog ?? 0xcfe3ee)) }, fogRange: { value: new THREE.Vector2(...(l.fogRange || [60, 260])) },
  };
}

// ---------------------------------------------------------------- people, as cards: one draw

const CARD_VERT = /* glsl */`
  precision highp float;
  attribute vec3 uvl;      // where on the sheets: across, down (in pixels), which layer
  attribute vec3 look;     // which palette, how bright, how much it is washed to paper
  varying vec3 vUvl; varying vec3 vLook; varying float vDepth;
  void main() {
    vUvl = uvl; vLook = look;
    vec4 v = viewMatrix * vec4(position, 1.0);
    vDepth = -v.z;
    gl_Position = projectionMatrix * v;
  }`;
const CARD_FRAG = /* glsl */`
  precision highp float;
  precision highp sampler2DArray;
  uniform sampler2DArray sheets;
  uniform sampler2D palettes;
  uniform vec3 fogColor; uniform vec2 fogRange; uniform vec3 wash;
  varying vec3 vUvl; varying vec3 vLook; varying float vDepth;
  void main() {
    int i = int(texelFetch(sheets, ivec3(int(vUvl.x), int(vUvl.y), int(vUvl.z + 0.5)), 0).r * 255.0 + 0.5);
    if (i == 0) discard;
    vec3 c = texelFetch(palettes, ivec2(i, int(vLook.x + 0.5)), 0).rgb;
    c = mix(c, vec3(dot(c, vec3(0.3, 0.59, 0.11))) * vec3(0.55, 0.6, 0.75) + vec3(0.35, 0.36, 0.38), vLook.z);   // a pencil drawing: washed towards paper and blue line
    c *= vLook.y * wash;
    gl_FragColor = vec4(mix(c, fogColor, clamp((vDepth - fogRange.x) / (fogRange.y - fogRange.x), 0.0, 1.0) * 0.92), 1.0);
  }`;

const LAYER = 1024;
const LOOK_HOLD = 0.28, LOOK_WAIT = 0.1;   // a new direction is taken when the turn is 8 degrees past halfway to it, and not within a tenth of a second of the last

/**
 * The directions a sheet pictures a person from: [{ a, view, mirror }], a in radians round from the front towards its
 * right side. Each baked side (meta.view_deg; older sheets: a quarter in front and a quarter behind), and its mirror for
 * the left, except the dead front and the dead back, which are their own mirrors.
 */
export function directions(meta) {
  const q = meta.quarter_deg ?? 35, degs = meta.view_deg || [q, 180 - q], out = [];
  degs.forEach((deg, view) => {
    out.push({ a: deg * Math.PI / 180, view, mirror: false });
    if (meta.mirrored !== false && deg % 180) out.push({ a: -deg * Math.PI / 180, view, mirror: true });
  });
  return out;
}

/** One person (or one drawing of one): a frame of a sheet, standing at a place, facing a way. */
export class Card {
  constructor(batch, sheet, o = {}) {
    this.batch = batch; this.sheet = sheet;
    this.pos = new THREE.Vector3(o.x || 0, o.y || 0, o.z || 0);
    this.facing = o.facing || 0;       // the way the person faces: 0 is south (+z), a quarter turn is east (+x)
    this.anim = o.anim || "idle"; this.time = Math.random() * 3; this.rate = 1;
    this.scale = o.scale || 1; this.show = o.show !== false;
    this.palette = o.palette ?? sheet.palette; this.bright = 1; this.sketch = 0;
    this.side = 1; this.turn = 1;      // which way round the picture is, and the paper flip on its way there (-1 to 1)
    this.back = false;                 // showing its back, or a back quarter
    this.shown = null;                 // the direction pictured: one of the sheet's `dirs`, { a (radians from the front, + its right side to the eye), view, mirror }
    this.from = null;                  // while turning over like paper: the direction it turns from, shown until the paper is edge on
    this.held = 0;                     // seconds since the direction last changed
    this.toward = !!o.toward;          // greeting: its front is always to the eye, and it never turns over (a wave must not swap arms)
    this.was = this.anim;              // the pose last shown: a new pose starts at its first frame
    this.flat = null;                  // { a, b, c, d }: laid on a surface instead of standing to face the eye
    this.shadow = o.shadow !== false;
    this.frameOverride = null;
  }

  /**
   * Which of the sheet's directions to show, for how the person is turned to the eye (rel, radians: 0 facing it, more
   * than 0 turned so the eye sees its right side). The nearest one; but the one shown is kept until the turn is well
   * past halfway to the next (LOOK_HOLD) and for a moment after it changed (LOOK_WAIT), so the card does not flicker
   * at a boundary. Stepping to the next direction round is a cut, as an eight-way sprite does. Jumping right over to
   * the other side (the mirror, and more than 60 degrees round) turns over like paper. Returns what to draw now.
   */
  look(rel, dt) {
    const dirs = this.sheet.dirs, now = dirs.includes(this.shown) ? this.shown : null;   // (a card given another sheet starts afresh)
    this.held += dt;
    let best = dirs[0], cost = Infinity;
    for (const d of dirs) {
      // greeting: the nearest to dead front, never the mirror of what it shows (a wave must not swap arms)
      const c = this.toward ? Math.abs(d.a) + (now && d.mirror !== now.mirror ? 10 : 0) : Math.abs(turnTo(rel, d.a));
      if (c < cost) { cost = c; best = d; }
    }
    if (!now) { this.shown = best; this.side = this.turn = best.mirror ? -1 : 1; this.from = null; this.held = 0; }
    else if (best !== now && (this.toward || (Math.abs(turnTo(rel, now.a)) - cost > LOOK_HOLD && this.held > LOOK_WAIT))) {
      const was = this.drawn(), over = best.mirror !== was.mirror && Math.abs(turnTo(was.a, best.a)) > Math.PI / 3;
      this.from = over ? was : null;
      this.shown = best; this.held = 0;
      this.side = best.mirror ? -1 : 1;
      if (!over) this.turn = this.side;
    }
    this.turn += clamp(this.side - this.turn, -dt * 9, dt * 9);   // the flip, like paper
    const drawn = this.drawn();
    this.back = Math.abs(drawn.a) > Math.PI / 2;
    return drawn;
  }

  /** The direction on the card now: mid-flip, the one it turns from until the paper is edge on. */
  drawn() { return this.from && Math.sign(this.turn) !== this.side ? this.from : this.shown; }

  /**
   * The frame of the sheet being shown: [view, index among every frame of that view].
   * A gait shown the other way round is half a cycle on: the picture is a mirror, so its near leg is the other leg,
   * and half a cycle on that is the leg that is really forward. So a card turning over does not change feet.
   */
  frame(view, mirror = false) {
    const m = this.sheet.meta, a = m.anims[this.anim] || m.anims.idle || Object.values(m.anims)[0];
    let k = this.frameOverride;
    if (k === null || k === undefined) k = Math.floor((this.time / (a.seconds || 1)) * a.frames) + (mirror && a.stride ? a.frames >> 1 : 0);
    k = a.once ? Math.min(a.frames - 1, k) : ((k % a.frames) + a.frames) % a.frames;
    return [view, a.col + k];
  }
}

export class CardBatch {
  constructor(max = 96) {
    this.max = max; this.cards = []; this.sheets = new Map(); this.layers = []; this.shelf = { layer: -1, y: LAYER };
    this.paletteData = new Uint8Array(256 * 64 * 4); this.paletteRows = 0;
    this.P = new Float32Array(max * 12); this.U = new Float32Array(max * 12); this.L = new Float32Array(max * 12);
    const g = this.geometry = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(this.P, 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute("uvl", new THREE.BufferAttribute(this.U, 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute("look", new THREE.BufferAttribute(this.L, 3).setUsage(THREE.DynamicDrawUsage));
    const idx = new Uint16Array(max * 6);
    for (let i = 0; i < max; i++) idx.set([i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3], i * 6);
    g.setIndex(new THREE.BufferAttribute(idx, 1));
    this.uniforms = { sheets: { value: null }, palettes: { value: null }, fogColor: { value: new THREE.Vector3(1, 1, 1) }, fogRange: { value: new THREE.Vector2(60, 260) }, wash: { value: new THREE.Vector3(1, 1, 1) } };
    this.material = new THREE.ShaderMaterial({ uniforms: this.uniforms, vertexShader: CARD_VERT, fragmentShader: CARD_FRAG, side: THREE.DoubleSide });
    this.mesh = new THREE.Mesh(g, this.material);
    this.mesh.frustumCulled = false;
  }

  /** Take a figure's sheet in: its rows of frames laid into the layers, its colours into the palettes. o.swap: [[from, to], …] hex colours, for a colourway. */
  addSheet(loaded, o = {}) {
    if (!loaded) return null;
    const key = loaded.id + (o.swap ? ":" + JSON.stringify(o.swap) : "");
    if (this.sheets.has(key)) return this.sheets.get(key);
    const base = this.sheets.get(loaded.id);
    const m = loaded.meta, [cw, ch] = m.cell, rows = loaded.h / ch, strips = base ? base.strips : [];
    if (!base) {
      for (let r = 0; r < rows; r++) {
        if (this.shelf.y + ch > LAYER) { this.layers.push(new Uint8Array(LAYER * LAYER)); this.shelf = { layer: this.layers.length - 1, y: 0 }; }
        const to = this.layers[this.shelf.layer];
        for (let y = 0; y < ch; y++) to.set(loaded.index.subarray((r * ch + y) * loaded.w, (r * ch + y) * loaded.w + loaded.w), (this.shelf.y + y) * LAYER);
        strips.push({ layer: this.shelf.layer, y: this.shelf.y });
        this.shelf.y += ch;
      }
      this.dirty = true;
    }
    const palette = this.paletteRows++;
    m.palette.forEach((hexs, i) => {
      let c = parseInt(hexs.slice(1), 16);
      for (const [from, to] of o.swap || []) if (c === from) c = to;
      this.paletteData.set([(c >> 16) & 255, (c >> 8) & 255, c & 255, 255], (palette * 256 + i) * 4);
    });
    this.dirty = true;
    const sheet = { id: loaded.id, meta: m, strips, palette, cols: Math.floor(loaded.w / cw), dirs: directions(m) };
    this.sheets.set(key, sheet);
    return sheet;
  }

  add(sheet, o = {}) {
    if (!sheet) return null;
    const card = new Card(this, sheet, o);
    this.cards.push(card);
    return card;
  }

  remove(card) { const i = this.cards.indexOf(card); if (i >= 0) this.cards.splice(i, 1); }

  upload() {
    if (!this.dirty) return;
    this.dirty = false;
    const depth = Math.max(1, this.layers.length), data = new Uint8Array(LAYER * LAYER * depth);
    this.layers.forEach((l, i) => data.set(l, i * LAYER * LAYER));
    this.uniforms.sheets.value?.dispose();
    const t = new THREE.DataArrayTexture(data, LAYER, LAYER, depth);
    t.format = THREE.RedFormat; t.type = THREE.UnsignedByteType; t.magFilter = t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; t.unpackAlignment = 1; t.needsUpdate = true;
    this.uniforms.sheets.value = t;
    this.uniforms.palettes.value?.dispose();
    const p = new THREE.DataTexture(this.paletteData.slice(0, 256 * Math.max(1, this.paletteRows) * 4), 256, Math.max(1, this.paletteRows), THREE.RGBAFormat, THREE.UnsignedByteType);
    p.magFilter = p.minFilter = THREE.NearestFilter; p.needsUpdate = true;
    this.uniforms.palettes.value = p;
  }

  get memory() { return LAYER * LAYER * Math.max(1, this.layers.length) + 256 * Math.max(1, this.paletteRows) * 4 + this.max * 36 * 4; }

  /** Place every card for this eye. */
  update(camera, dt) {
    this.upload();
    const P = this.P, U = this.U, L = this.L;
    let n = 0;
    const eye = camera.position;
    for (const c of this.cards) {
      if (!c.show || n >= this.max) continue;
      if (c.anim !== c.was) {
        // a new pose starts at its beginning; but going from one gait to another (walk, run, carry) the legs keep
        // step: the same foot stays forward, though the two cycles may be of different lengths
        const A = c.sheet.meta.anims, a = A[c.anim], b = A[c.was];
        if (a && b && a.stride && b.stride) c.time = (((c.time / b.seconds - (b.phase || 0) + (a.phase || 0)) % 1 + 1) % 1) * a.seconds;
        else c.time = 0;
        c.was = c.anim;
      }
      c.time += dt * c.rate;
      const m = c.sheet.meta, [cw, ch] = m.cell, ppm = m.ppm, s = c.scale;
      let view = 0, mirror = false, ax, az, wide = (cw / ppm) * s;
      if (c.flat) {
        view = c.flat.view || 0; mirror = !!c.flat.mirror;
      } else {
        // which way the person faces, as the eye sees it: the side of the figure pictured nearest to that (Card.look)
        const toEye = Math.atan2(eye.x - c.pos.x, eye.z - c.pos.z), shown = c.look(turnTo(toEye, c.facing), dt);
        view = shown.view; mirror = shown.mirror;
        wide *= Math.max(0.04, Math.abs(c.turn));
        const dx = eye.x - c.pos.x, dz = eye.z - c.pos.z, len = Math.hypot(dx, dz) || 1;
        ax = dz / len; az = -dx / len;      // the card's across: square on to the eye, upright
      }
      const [v, f] = c.frame(view, mirror), perView = m.frames, at = v * perView + f, strip = c.sheet.strips[Math.floor(at / c.sheet.cols)];
      if (!strip) continue;
      const u0 = (at % c.sheet.cols) * cw, v0 = strip.y, o = n * 12;
      const ul = mirror ? u0 + cw : u0, ur = mirror ? u0 : u0 + cw;
      if (c.flat) {
        const { a, b, c: cc, d } = c.flat;   // bottom-left, bottom-right, top-right, top-left
        P.set([a[0], a[1], a[2], b[0], b[1], b[2], cc[0], cc[1], cc[2], d[0], d[1], d[2]], o);
      } else {
        const fx = m.feet[0] / cw, lift = (m.feet[1] / ppm) * s, tall = (ch / ppm) * s;
        const lx = mirror ? 1 - fx : fx;
        const x0 = c.pos.x - ax * wide * lx, z0 = c.pos.z - az * wide * lx, x1 = c.pos.x + ax * wide * (1 - lx), z1 = c.pos.z + az * wide * (1 - lx), y0 = c.pos.y - lift, y1 = y0 + tall;
        P.set([x0, y0, z0, x1, y0, z1, x1, y1, z1, x0, y1, z0], o);
      }
      U.set([ul, v0 + ch, strip.layer, ur, v0 + ch, strip.layer, ur, v0, strip.layer, ul, v0, strip.layer], o);
      for (let k = 0; k < 4; k++) L.set([c.palette, c.bright, c.sketch], o + k * 3);
      n++;
    }
    this.count = n;
    this.geometry.setDrawRange(0, n * 6);
    for (const name of ["position", "uvl", "look"]) this.geometry.attributes[name].needsUpdate = true;
  }

  dispose() { this.geometry.dispose(); this.material.dispose(); this.uniforms.sheets.value?.dispose(); this.uniforms.palettes.value?.dispose(); }
}

// ---------------------------------------------------------------- soft shadows and glass: one draw each

/** Flat see-through quads: round soft shadows on the ground, or panes of glass. */
export class Quads {
  constructor(max, { soft = false, fog = null } = {}) {
    this.max = max; this.n = 0; this.soft = soft;
    this.P = new Float32Array(max * 12); this.C = new Float32Array(max * 16); this.U = new Float32Array(max * 8);
    const g = this.geometry = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(this.P, 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute("rgba", new THREE.BufferAttribute(this.C, 4).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute("uv", new THREE.BufferAttribute(this.U, 2));
    const idx = new Uint16Array(max * 6);
    for (let i = 0; i < max; i++) { idx.set([i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3], i * 6); this.U.set([0, 0, 1, 0, 1, 1, 0, 1], i * 8); }
    g.setIndex(new THREE.BufferAttribute(idx, 1));
    this.material = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
      uniforms: { soft: { value: soft ? 1 : 0 } },
      vertexShader: "attribute vec4 rgba; varying vec4 vC; varying vec2 vUv; void main() { vC = rgba; vUv = uv; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }",
      fragmentShader: `precision highp float; uniform float soft; varying vec4 vC; varying vec2 vUv;
        void main() { float a = vC.a; if (soft > 0.5) { float d = length(vUv - 0.5) * 2.0; a *= d < 0.62 ? 1.0 : (d < 0.92 ? 0.5 : 0.0); } else { a += 0.10 * step(0.93, fract((vUv.x + vUv.y) * 1.7)); }
          if (a <= 0.003) discard; gl_FragColor = vec4(vC.rgb, a); }`,
    });
    this.mesh = new THREE.Mesh(g, this.material);
    this.mesh.frustumCulled = false; this.mesh.renderOrder = soft ? 1 : 3;
  }

  clear() { this.n = 0; }

  quad(a, b, c, d, colour, alpha) {
    if (this.n >= this.max) return;
    const o = this.n * 12, col = typeof colour === "number" ? rgb(colour) : colour;
    this.P.set([a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2], d[0], d[1], d[2]], o);
    for (let k = 0; k < 4; k++) this.C.set([col[0], col[1], col[2], alpha], this.n * 16 + k * 4);
    this.n++;
  }

  /** A round shadow on the ground. */
  blob(x, y, z, r, alpha = 0.26) { this.quad([x - r, y, z + r], [x + r, y, z + r], [x + r, y, z - r], [x - r, y, z - r], [0.1, 0.09, 0.16], alpha); }

  done() { this.geometry.setDrawRange(0, this.n * 6); this.geometry.attributes.position.needsUpdate = true; this.geometry.attributes.rgba.needsUpdate = true; }

  get memory() { return this.max * (12 + 16 + 8) * 4; }

  dispose() { this.geometry.dispose(); this.material.dispose(); }
}

// ---------------------------------------------------------------- the ground: what stops a body, what it stands on

/** Boxes and posts a body cannot pass, and tops it can stand on. */
export class Ground {
  constructor() { this.boxes = []; this.posts = []; this.floor = () => 0; this.bounds = null; }

  /** A solid block: x0..x1, z0..z1, from y0 up to y1. */
  box(x0, x1, z0, z1, y1 = 3, y0 = 0) { this.boxes.push({ x0: Math.min(x0, x1), x1: Math.max(x0, x1), z0: Math.min(z0, z1), z1: Math.max(z0, z1), y0, y1 }); return this; }

  /** A block by its middle and size. */
  block(x, z, w, d, y1 = 3, y0 = 0) { return this.box(x - w / 2, x + w / 2, z - d / 2, z + d / 2, y1, y0); }

  post(x, z, r, y1 = 3, y0 = 0) { this.posts.push({ x, z, r, y0, y1 }); return this; }

  /** The highest top under a body at (x, z) that it could be standing on with its feet at `feet`. */
  top(x, z, feet, r = 0.2) {
    let best = this.floor(x, z);
    for (const b of this.boxes) if (b.y1 <= feet + 0.36 && b.y1 > best && x > b.x0 - r && x < b.x1 + r && z > b.z0 - r && z < b.z1 + r) best = b.y1;
    for (const p of this.posts) if (p.y1 <= feet + 0.36 && p.y1 > best && Math.hypot(x - p.x, z - p.z) < p.r + r) best = p.y1;
    return best;
  }

  /** Push a body of radius r out of anything it cannot step onto. */
  clear(pos, r, feet, tall = 1.6) {
    for (let pass = 0; pass < 2; pass++) {
      for (const b of this.boxes) {
        if (b.y1 <= feet + 0.36 || b.y0 >= feet + tall) continue;
        const cx = clamp(pos.x, b.x0, b.x1), cz = clamp(pos.z, b.z0, b.z1), dx = pos.x - cx, dz = pos.z - cz, d = Math.hypot(dx, dz);
        if (d >= r) continue;
        if (d > 1e-5) { pos.x = cx + (dx / d) * r; pos.z = cz + (dz / d) * r; continue; }
        // inside: out by the nearest side
        const out = [[pos.x - b.x0, -1, 0], [b.x1 - pos.x, 1, 0], [pos.z - b.z0, 0, -1], [b.z1 - pos.z, 0, 1]].sort((p, q) => p[0] - q[0])[0];
        pos.x += out[1] * (out[0] + r); pos.z += out[2] * (out[0] + r);
      }
      for (const p of this.posts) {
        if (p.y1 <= feet + 0.36 || p.y0 >= feet + tall) continue;
        const dx = pos.x - p.x, dz = pos.z - p.z, d = Math.hypot(dx, dz) || 1e-5;
        if (d < r + p.r) { pos.x = p.x + (dx / d) * (r + p.r); pos.z = p.z + (dz / d) * (r + p.r); }
      }
    }
    if (this.bounds) { pos.x = clamp(pos.x, this.bounds[0] + r, this.bounds[1] - r); pos.z = clamp(pos.z, this.bounds[2] + r, this.bounds[3] - r); }
  }
}

/** A body that runs, jumps and stops at walls. */
export const RUN = 3.6, WALK = 1.0;   // metres a second: flat out, and at a stroll

export class Mover {
  constructor(x = 0, z = 0) {
    this.pos = new THREE.Vector3(x, 0, z); this.vel = new THREE.Vector3(); this.facing = Math.PI; this.radius = 0.3;
    this.onGround = true; this.sinceGround = 0; this.wantJump = 0; this.speed = 0; this.jumps = 0; this.locked = false;
  }

  /** move: where to go, in world x and z, up to length 1; jump: pressed this step. */
  step(dt, move, jump, ground) {
    const UP = 6.4, FALL = 19;
    if (this.locked) { this.vel.set(0, 0, 0); this.speed = 0; return; }
    const want = Math.min(1, Math.hypot(move.x, move.z));
    const tx = move.x * RUN, tz = move.z * RUN, grip = this.onGround ? 14 : 5;
    this.vel.x += clamp(tx - this.vel.x, -grip * dt * RUN, grip * dt * RUN);
    this.vel.z += clamp(tz - this.vel.z, -grip * dt * RUN, grip * dt * RUN);
    if (want > 0.08) this.facing += turnTo(this.facing, Math.atan2(move.x, move.z)) * Math.min(1, dt * 14);
    this.wantJump = jump ? 0.14 : Math.max(0, this.wantJump - dt);
    this.sinceGround = this.onGround ? 0 : this.sinceGround + dt;
    if (this.wantJump > 0 && this.sinceGround < 0.12) { this.vel.y = UP; this.onGround = false; this.sinceGround = 1; this.wantJump = 0; this.jumps++; }
    this.vel.y -= FALL * dt;
    this.pos.x += this.vel.x * dt; this.pos.z += this.vel.z * dt; this.pos.y += this.vel.y * dt;
    ground.clear(this.pos, this.radius, this.pos.y);
    const top = ground.top(this.pos.x, this.pos.z, this.pos.y, this.radius * 0.6);
    if (this.pos.y <= top && this.vel.y <= 0) { this.pos.y = top; this.vel.y = 0; this.onGround = true; }
    else if (this.onGround && this.pos.y - top < 0.4 && this.vel.y <= 0) { this.pos.y = top; this.vel.y = 0; }   // down a step, not a fall
    else this.onGround = false;
    this.speed = Math.hypot(this.vel.x, this.vel.z);
  }
}

// ---------------------------------------------------------------- the eye

/** The eye: behind and above the visitor, turned by a drag, kept within what the scene allows. */
export class Rig {
  constructor(camera) {
    this.camera = camera; this.yaw = 0; this.pitch = 0.3; this.dist = 7; this.height = 1.1;
    this.target = new THREE.Vector3(); this.limits = { yaw: null, pitch: [0.06, 1.1] }; this.follow = 0; this.lead = 0; this.fresh = true; this.sinceDrag = 9;
    this.shiftY = 0;
  }

  set(o) {
    for (const k of ["yaw", "pitch", "dist", "height", "follow", "lead", "shiftY"]) if (o[k] !== undefined) this[k] = o[k];
    this.limits = { yaw: o.yawRange || null, pitch: o.pitchRange || [0.06, 1.1] };
    if (o.fov) { this.camera.fov = o.fov; this.camera.updateProjectionMatrix(); }
    this.fresh = true;
  }

  drag(dx, dy) {
    this.yaw -= dx * 0.008; this.pitch += dy * 0.006; this.sinceDrag = 0;
    this.pitch = clamp(this.pitch, ...this.limits.pitch);
    if (this.limits.yaw) this.yaw = clamp(this.yaw, ...this.limits.yaw);
  }

  update(dt, at, facing, moving) {
    this.sinceDrag += dt;
    // swing round behind the visitor while they run and the eye is left alone
    if (this.follow && moving && this.sinceDrag > 1.2) {
      this.yaw += turnTo(this.yaw, facing + Math.PI) * Math.min(1, dt * this.follow);
      if (this.limits.yaw) this.yaw = clamp(this.yaw, ...this.limits.yaw);
    }
    const want = new THREE.Vector3(at.x, at.y + this.height, at.z);
    if (this.fresh) { this.target.copy(want); this.fresh = false; }
    else { this.target.x += (want.x - this.target.x) * Math.min(1, dt * 9); this.target.z += (want.z - this.target.z) * Math.min(1, dt * 9); this.target.y += (want.y - this.target.y) * Math.min(1, dt * 5); }
    const c = Math.cos(this.pitch), s = Math.sin(this.pitch);
    this.camera.position.set(this.target.x + Math.sin(this.yaw) * c * this.dist, this.target.y + s * this.dist, this.target.z + Math.cos(this.yaw) * c * this.dist);
    this.camera.lookAt(this.target.x, this.target.y + this.shiftY, this.target.z);
    this.camera.updateMatrixWorld();
  }

  /** A push on the stick (x right, y forward) as a direction on the ground. */
  onGround(x, y) { const c = Math.cos(this.yaw), s = Math.sin(this.yaw); return { x: x * c - y * s, z: -x * s - y * c }; }
}

// ---------------------------------------------------------------- the picture

/** The renderer: a small picture, shown at a whole number of screen pixels to each. */
export class Stage {
  constructor(canvas) {
    this.canvas = canvas;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: "high-performance", stencil: false });
    this.renderer.setPixelRatio(1);
    this.renderer.outputColorSpace = THREE.LinearSRGBColorSpace;   // the colours are painted as they are shown: nothing is converted
    this.renderer.info.autoReset = false;
    this.camera = new THREE.PerspectiveCamera(46, 1, 0.3, 600);
    this.size = [1, 1]; this.zoom = 1;
    this.last = { calls: 0, triangles: 0 };
    this.times = [];
  }

  /** Fit the picture to the page: about 400 picture pixels across the short side, each a whole number of CSS pixels. */
  fit(cssW, cssH) {
    const zoom = Math.max(1, Math.round(Math.min(cssW, cssH) / 400));
    const w = Math.max(2, Math.round(cssW / zoom)), h = Math.max(2, Math.round(cssH / zoom));
    if (w === this.size[0] && h === this.size[1]) return;
    this.size = [w, h]; this.zoom = zoom;
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  draw(scene) {
    const info = this.renderer.info;
    info.reset();
    const began = performance.now();
    this.renderer.render(scene, this.camera);
    this.times.push(performance.now() - began);
    if (this.times.length > 120) this.times.shift();
    this.last = { calls: info.render.calls, triangles: info.render.triangles };
  }

  /** What the picture itself holds on the graphics card: the colour, and the depth beside it. */
  get memory() { return this.size[0] * this.size[1] * 4 * 2; }

  dispose() { this.renderer.dispose(); }
}

/** Fit a mesh into a size: a matrix that stands it on the ground at the origin, `h` tall (or `w` across its longest side), turned by ry. */
export function fit(asset, o = {}) {
  const s = o.h ? o.h / asset.size.y : o.w ? o.w / Math.max(asset.size.x, asset.size.z) : o.scale || 1;
  const m = new THREE.Matrix4().makeRotationY(o.ry || 0);
  m.multiply(new THREE.Matrix4().makeScale(s, s, s));
  m.multiply(new THREE.Matrix4().makeTranslation(-(asset.box.min.x + asset.box.max.x) / 2, -asset.box.min.y, -(asset.box.min.z + asset.box.max.z) / 2));
  if (o.x !== undefined || o.y !== undefined || o.z !== undefined) m.premultiply(new THREE.Matrix4().makeTranslation(o.x || 0, o.y || 0, o.z || 0));
  return m;
}
