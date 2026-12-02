// The cottage's display: how the finished picture reaches the screen. An optional pass after everything is drawn.
//
//   off   pixel-exact: the picture as drawn, each pixel a square of device pixels (the browser blows it up)
//   crt   a tube: a little bloom and halation round bright pixels (the lanterns, the fire, fireflies at dusk), a
//         slight sideways blend between neighbours as composite video had, scanlines and an aperture grille lined
//         up with the whole-number pixel scale (faded out under 3 device pixels a game pixel, where they cannot be
//         drawn), and a mild gamma and phosphor curve
//   lcd   the Game Boy Color's own screen: a faint gap between pixels and a little response ghosting
//
// Cost: the level is drawn exactly as before, into a picture-sized target; then one full-screen pass at the device's
// resolution (the canvas grows to it), and for the tube one more small pass for the glow, at an eighth of the picture's
// size each way. The LCD draws the scene into two pictures in turn, for its ghost. 1 or 2 more draws.
import * as THREE from "three";

export const DISPLAYS = [["off", "Off"], ["crt", "CRT"], ["lcd", "Handheld LCD"]];
const KEY = "forge.cottage.display";

/** The viewer's display, kept per viewer (this browser): { mode, strength }. */
export function rememberedDisplay() {
  try {
    const kept = JSON.parse(localStorage.getItem(KEY) || "null");
    if (kept && DISPLAYS.some(([m]) => m === kept.mode)) return { mode: kept.mode, strength: Number.isFinite(kept.strength) ? Math.max(0, Math.min(1, kept.strength)) : 0.5 };
  } catch { /* no storage, or nothing kept */ }
  return { mode: "off", strength: 0.5 };
}
export function rememberDisplay(display) {
  try { localStorage.setItem(KEY, JSON.stringify({ mode: display.mode, strength: display.strength })); } catch { /* only forgotten */ }
}

const QUAD_VERT = "varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }";

// the glow: the bright part of the picture, blurred, at an eighth of its size each way, in one pass. Nine bilinear
// taps (each the mean of 2 x 2 pixels) on a 4-pixel grid round each eighth-size pixel, only what is bright kept,
// weighted like a small Gaussian; the screen's pass blows it up with a bilinear tap, which softens it once more.
const GLOW_FRAG = /* glsl */ `
  precision mediump float;
  uniform sampler2D tSrc; uniform vec2 uTexel; varying vec2 vUv;
  vec3 bright(vec2 at) { vec3 c = texture2D(tSrc, at).rgb; return c * smoothstep(0.6, 1.0, max(c.r, max(c.g, c.b))); }
  void main() {
    vec2 o = uTexel * 4.0;
    vec3 c = bright(vUv) * 0.25
      + (bright(vUv + vec2(o.x, 0.0)) + bright(vUv - vec2(o.x, 0.0)) + bright(vUv + vec2(0.0, o.y)) + bright(vUv - vec2(0.0, o.y))) * 0.125
      + (bright(vUv + o) + bright(vUv - o) + bright(vUv + vec2(o.x, -o.y)) + bright(vUv + vec2(-o.x, o.y))) * 0.0625;
    gl_FragColor = vec4(c * 1.6, 1.0);   // (the blur spreads it thin: a little more, so a lamp still glows)
  }`;

// the screen itself, one device pixel at a time
const SCREEN_FRAG = /* glsl */ `
  precision highp float;
  uniform sampler2D tSrc, tBloom, tPrev; uniform vec2 uGame; uniform float uPx, uMode, uStrength, uGhost;
  varying vec2 vUv;
  float luma(vec3 c) { return dot(c, vec3(0.299, 0.587, 0.114)); }
  void main() {
    vec2 dev = gl_FragCoord.xy;                       // device pixels, from the bottom left
    vec2 g = dev / uPx, cell = floor(g), f = g - cell;  // which game pixel, and where in it
    vec2 uv = (cell + 0.5) / uGame;
    vec3 c = texture2D(tSrc, uv).rgb;
    float s = uStrength, fine = smoothstep(2.0, 3.0, uPx);   // scanlines, mask and gaps need 3 device pixels a game pixel
    if (uMode < 1.5) {
      // CRT. Composite video's sideways blend: towards the neighbour on the near side, more at the edge
      float dx = f.x - 0.5;
      vec3 side = texture2D(tSrc, uv + vec2(sign(dx) / uGame.x, 0.0)).rgb;
      c = mix(c, side, abs(dx) * 0.7 * s);
      vec3 lin = c * c;                                 // (gamma 2 for 2.2: a multiply, not a pow, on 1.5 million pixels)
      // the beam: a scanline per game pixel row, fuller where it is bright (bright lines bloom over the gap)
      float l = luma(c);
      float beam = 1.0 - (0.55 * s * fine) * pow(abs(f.y - 0.5) * 2.0, 2.0 + 2.0 * l) ;
      // the aperture grille: red, green and blue stripes, one device pixel each
      float m = mod(dev.x, 3.0), k = 1.0 - 0.28 * s * fine;
      vec3 mask = m < 1.0 ? vec3(1.0, k, k) : m < 2.0 ? vec3(k, 1.0, k) : vec3(k, k, 1.0);
      lin *= beam * mask / ((1.0 + 2.0 * k) / 3.0) / (1.0 - 0.09 * s * fine);   // brightness kept: the grille and the gap take light away
      // halation: the glow round bright things, from the eighth-size glow
      vec3 glow = texture2D(tBloom, vUv).rgb;
      lin += glow * glow * (1.1 * s);
      vec3 outc = sqrt(max(lin, 0.0));
      // phosphor: a little more contrast in the middle tones, a touch warmer whites
      outc = mix(outc, outc * outc * (3.0 - 2.0 * outc), 0.25 * s) * vec3(1.0, 0.99, 0.97 + 0.03 * (1.0 - s));
      gl_FragColor = vec4(outc, 1.0);
    } else {
      // Handheld LCD: slow pixels (a little of the last picture stays), and a faint dark gap along each pixel's right
      // and bottom edge, a device pixel wide
      c = mix(c, texture2D(tPrev, uv).rgb, uGhost);
      float edge = 1.0 / uPx;
      float gap = max(step(1.0 - edge, f.x), step(f.y, edge));
      c *= 1.0 - gap * 0.22 * s * fine;
      gl_FragColor = vec4(c, 1.0);
    }
  }`;

export class Display {
  constructor(renderer) {
    this.renderer = renderer;
    this.mode = "off"; this.strength = 0.5;
    this.quadScene = new THREE.Scene();
    this.camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
    this.quad.frustumCulled = false;
    this.quadScene.add(this.quad);
    const mat = (frag, uniforms) => new THREE.ShaderMaterial({ vertexShader: QUAD_VERT, fragmentShader: frag, uniforms, depthTest: false, depthWrite: false });
    this.glow = mat(GLOW_FRAG, { tSrc: { value: null }, uTexel: { value: new THREE.Vector2() } });
    this.screen = mat(SCREEN_FRAG, { tSrc: { value: null }, tBloom: { value: null }, tPrev: { value: null }, uGame: { value: new THREE.Vector2() }, uPx: { value: 3 }, uMode: { value: 1 }, uStrength: { value: 0.5 }, uGhost: { value: 0 } });
    this.targets = null;
  }

  get on() { return this.mode !== "off"; }

  /** The picture's size (w, h) and the device pixels to each picture pixel: the targets follow. */
  size(w, h, px) {
    if (this.targets && this.targets.w === w && this.targets.h === h) { this.px = px; return; }
    this.free();
    const t = (tw, th, filter, depth = false) => {
      const target = new THREE.WebGLRenderTarget(tw, th, { minFilter: filter, magFilter: filter, depthBuffer: depth, generateMipmaps: false });
      target.texture.colorSpace = THREE.NoColorSpace;
      return target;
    };
    const qw = Math.max(1, Math.ceil(w / 8)), qh = Math.max(1, Math.ceil(h / 8));   // the bloom at an eighth of the picture each way
    // the scene's own picture (with its depth, as the canvas had), read with bilinear taps only by the bloom; the LCD
    // keeps the one before too (two in turn), for its ghost
    this.targets = { w, h, qw, qh, scene: t(w, h, THREE.LinearFilter, true), prev: null, bloom: t(qw, qh, THREE.LinearFilter) };
    this.px = px;
    this.fresh = true;
  }

  /** Where the scene is drawn when the display is on. */
  get target() { return this.targets?.scene || null; }

  pass(material, target) {
    this.quad.material = material;
    this.renderer.setRenderTarget(target);
    this.renderer.render(this.quadScene, this.camera);
  }

  /** The scene's picture to the screen (the canvas, at the device's resolution). */
  present() {
    const T = this.targets, s = this.strength;
    const src = T.scene.texture, bloom = T.bloom.texture;
    if (this.mode === "crt") {
      this.glow.uniforms.tSrc.value = src; this.glow.uniforms.uTexel.value.set(1 / T.w, 1 / T.h);
      this.pass(this.glow, T.bloom);
    }
    const lcd = this.mode === "lcd";
    if (lcd && !T.prev) { T.prev = new THREE.WebGLRenderTarget(T.w, T.h, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true, generateMipmaps: false }); T.prev.texture.colorSpace = THREE.NoColorSpace; this.fresh = true; }
    const u = this.screen.uniforms;
    u.tSrc.value = src; u.tBloom.value = bloom; u.uGame.value.set(T.w, T.h); u.uPx.value = this.px; u.uMode.value = lcd ? 2 : 1; u.uStrength.value = s;
    u.tPrev.value = lcd ? T.prev.texture : src; u.uGhost.value = lcd && !this.fresh ? 0.35 * s : 0;   // (a fresh start keeps nothing: no ghost of a black screen)
    this.fresh = false;
    this.pass(this.screen, null);
    if (lcd) [T.scene, T.prev] = [T.prev, T.scene];   // the next picture is drawn over the older one
  }

  /** What it holds on the graphics card, in bytes, beyond the plain picture: its targets and the bigger canvas. */
  bytes(canvasW, canvasH) {
    const T = this.targets;
    if (!T || !this.on) return 0;
    const targets = T.w * T.h * 8 + T.qw * T.qh * 4 + (T.prev ? T.w * T.h * 8 : 0);
    return targets + (canvasW * canvasH - T.w * T.h) * 8;   // the canvas grows to the device's pixels (colour and depth)
  }

  free() {
    if (!this.targets) return;
    for (const k of ["scene", "prev", "bloom"]) this.targets[k]?.dispose();
    this.targets = null;
  }

  dispose() {
    this.free();
    for (const m of [this.glow, this.screen]) m.dispose();
    this.quad.geometry.dispose();
  }
}
