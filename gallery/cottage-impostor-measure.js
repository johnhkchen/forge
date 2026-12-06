// Measuring the impostors (carpentry round five) against the meshes, in one page: the same camera, the same light, the
// meshes drawn with the impostors switched off and then on. Free; carpentry/impostor_measure.py drives it.
import * as THREE from "three";

const LIN = Array.from({ length: 256 }, (_, i) => { const v = i / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
const LABS = new Map();
function lab(r, g, b) {
  const key = (r << 16) | (g << 8) | b;
  let got = LABS.get(key);
  if (got) return got;
  const R = LIN[r], G = LIN[g], B = LIN[b], f = (t) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
  const fx = f((0.4124 * R + 0.3576 * G + 0.1805 * B) / 0.95047), fy = f(0.2126 * R + 0.7152 * G + 0.0722 * B), fz = f((0.0193 * R + 0.1192 * G + 0.9505 * B) / 1.08883);
  got = [116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)];
  LABS.set(key, got);
  return got;
}

/** Draw now and read the whole canvas back (bottom row first). */
export function grab(c) {
  c.draw();
  const gl = c.renderer.getContext(), [w, h] = c.size, px = new Uint8Array(w * h * 4);
  gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
  return { w, h, px, calls: c.last.calls, triangles: c.last.triangles, active: !!c.impostors?.active };
}

/** The share of pixels that differ visibly (CIE Lab, dE 15, the efficiency harness's measure) and at all. `shift`: compare
 *  b moved by (dx, dy) pixels against a (for the one-pixel pan), over the part both show. */
export function differ(a, b, { dx = 0, dy = 0, mask = null } = {}) {
  let n = 0, seen = 0, any = 0;
  for (let y = Math.max(0, -dy); y < Math.min(a.h, a.h - dy); y++) for (let x = Math.max(0, -dx); x < Math.min(a.w, a.w - dx); x++) {
    const i = (y * a.w + x) * 4, j = ((y + dy) * b.w + (x + dx)) * 4;
    if (mask && !mask[y * a.w + x]) continue;
    seen++;
    if (a.px[i] === b.px[j] && a.px[i + 1] === b.px[j + 1] && a.px[i + 2] === b.px[j + 2]) continue;
    any++;
    const p = lab(a.px[i], a.px[i + 1], a.px[i + 2]), q = lab(b.px[j], b.px[j + 1], b.px[j + 2]);
    if (Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]) > 15) n++;
  }
  return { visible: seen ? n / seen : 0, any: seen ? any / seen : 0, pixels: seen };
}

/** Two grabs side by side (and a third, where they differ in magenta), as a PNG data URL, each pixel `k` times. */
export function sideBySide(a, b, { k = 2, diff = true, labels = null } = {}) {
  const gap = 6, n = diff ? 3 : 2, W = (a.w * n + gap * (n - 1)) * k, H = a.h * k;
  const canvas = document.createElement("canvas"); canvas.width = W; canvas.height = H;
  const ctx = canvas.getContext("2d"); ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, W, H);
  const put = (g, at, f) => {
    const img = ctx.createImageData(g.w * k, g.h * k);
    for (let y = 0; y < g.h; y++) for (let x = 0; x < g.w; x++) {
      const i = ((g.h - 1 - y) * g.w + x) * 4, col = f(i);
      for (let v = 0; v < k; v++) for (let u = 0; u < k; u++) img.data.set([col[0], col[1], col[2], 255], (((y * k + v) * g.w * k) + x * k + u) * 4);
    }
    ctx.putImageData(img, at, 0);
  };
  put(a, 0, (i) => [a.px[i], a.px[i + 1], a.px[i + 2]]);
  put(b, (a.w + gap) * k, (i) => [b.px[i], b.px[i + 1], b.px[i + 2]]);
  if (diff) put(a, (a.w + gap) * 2 * k, (i) => {
    const same = a.px[i] === b.px[i] && a.px[i + 1] === b.px[i + 1] && a.px[i + 2] === b.px[i + 2];
    if (same) { const l = (a.px[i] + a.px[i + 1] + a.px[i + 2]) / 3; return [l * 0.35 + 150, l * 0.35 + 150, l * 0.35 + 150]; }
    const p = lab(a.px[i], a.px[i + 1], a.px[i + 2]), q = lab(b.px[i], b.px[i + 1], b.px[i + 2]);
    return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]) > 15 ? [230, 0, 160] : [250, 170, 220];
  });
  if (labels) { ctx.font = `${8 * k}px sans-serif`; ctx.fillStyle = "#000"; labels.forEach((t, i) => { ctx.fillStyle = "rgba(255,255,255,0.8)"; ctx.fillRect((a.w + gap) * i * k, 0, ctx.measureText(t).width + 8, 11 * k); ctx.fillStyle = "#000"; ctx.fillText(t, (a.w + gap) * i * k + 4, 9 * k); }); }
  return canvas.toDataURL("image/png");
}

/** Draw until the impostors are on screen (their pictures fetched), or give up. */
export async function settle(c, ms = 8000) {
  const t0 = performance.now();
  while (performance.now() - t0 < ms) {
    c.draw();
    if (c.impostors?.active) return true;
    await new Promise((r) => setTimeout(r, 40));
  }
  return false;
}

/** The pixels a toon covers (drawn alone, magenta on black), as a mask. */
export function toonMask(c) {
  // the toons' pixels: where the picture changes when they are taken out of it
  const a = grab(c), show = c.showWalkers;
  c.showWalkers = function () { show.call(this); for (const x of this.walkers || []) x.walker.mesh.visible = false; };
  const b = grab(c);
  c.showWalkers = show;
  const mask = new Uint8Array(a.w * a.h);
  for (let k = 0; k < mask.length; k++) mask[k] = a.px[k * 4] !== b.px[k * 4] || a.px[k * 4 + 1] !== b.px[k * 4 + 1] || a.px[k * 4 + 2] !== b.px[k * 4 + 2] ? 1 : 0;
  return mask;
}

// ---------- what carpentry/impostor_measure.py asks for ----------

/** Put the camera at a rest (or between rests: `angle`, `ppm`), at an hour, with a cutaway; the day stood still. */
export function place(c, { zoom, view = 0, peel = "ground", dusk = 0.3, pan = [0, 0], angle = null, ppm = null, focus = "all" }) {
  c.set({ sim: false, keepClock: true, dusk, focus, zoom, view, pan, peel, live: false });
  if (c.walkers?.length) for (const { sim } of c.walkers) sim.jump(15 + dusk * 5.5);   // (each toon where they would be by then)
  c.clock = 10; c.cam = {};
  if (angle !== null || ppm !== null) c.cam = { ...(angle !== null ? { angle } : {}), ...(ppm !== null ? { ppm } : {}), moving: true };
}

/** What is on the graphics card and what a picture costs to draw, now. */
export function costs(c) {
  const g = grab(c), m = c.memory(), mb = (x) => +(x / 1e6).toFixed(3);
  const part = (o) => o?.userData?.bytes || 0;
  const meshes = { world: mb(part(c.world)), still: mb(part(c.still)), wood: mb(part(c.wood)), ropes: mb(part(c.ropes)), shadows: mb(part(c.shadows)), sheet: mb(c.sheet.bytes), wood_pictures: mb(c.wood?.userData.atlasBytes || 0), cards: mb(c.cards?.bytes() || 0) };
  return { calls: g.calls, triangles: g.triangles, active: g.active, memory: Object.fromEntries(Object.entries(m).map(([k, v]) => [k, +v.toFixed(3)])), meshes,
    sprites: (c.walkers || []).map((x) => ({ who: x.who.id, mb: mb(x.walker.bytes), loaded: x.walker.compact ? [...x.walker.compact.sizes.keys()] : null })), pixels: c.size, ppm: c.ppm };
}

/** Draw until the impostors and the toons' sheets (compact: the size drawn) are all there. */
export async function ready(c, ms = 10000) {
  const t0 = performance.now();
  while (performance.now() - t0 < ms) {
    c.draw();
    const toons = (c.walkers || []).every((x) => !x.walker.compact || x.walker.compact.sizes.has(c.spritePpm));
    if (toons && (!c.impostors || c.impostors.off || c.impostors.active || !c.impostors.restKey())) return true;
    await new Promise((r) => setTimeout(r, 40));
  }
  return false;
}

/** The meshes against the impostors at one rest, in this page. */
export async function compare(c, opts, { picture = false, k = 2 } = {}) {
  place(c, opts);
  if (c.impostors) c.impostors.off = true;
  await ready(c);
  const a = grab(c);
  if (c.impostors) c.impostors.off = false;
  const ok = await ready(c);
  const b = grab(c);
  return { ok, active: b.active, diff: differ(a, b), calls: [a.calls, b.calls], triangles: [a.triangles, b.triangles], picture: picture ? sideBySide(a, b, { k }) : null };
}

/** Frame time, fairly: the meshes and the impostors in turns, `rounds` times `count` pictures each; medians of each round. */
export async function timeBoth(c, opts, { rounds = 5, count = 40 } = {}) {
  place(c, opts); await ready(c);
  const off = [], on = [];
  for (let r = 0; r < rounds; r++) {
    for (const which of r % 2 ? ["on", "off"] : ["off", "on"]) {
      if (c.impostors) c.impostors.off = which === "off";
      await ready(c);
      const m = await c.measure(count);
      (which === "off" ? off : on).push(m.median);
    }
  }
  if (c.impostors) c.impostors.off = false;
  const med = (xs) => { const s = [...xs].sort((a, b) => a - b); return s[Math.floor(s.length / 2)]; };
  return { meshes_ms: +med(off).toFixed(3), impostors_ms: +med(on).toFixed(3), rounds: { off, on } };
}

/** A one-pixel pan to the right: how much of the picture changes other than by moving one pixel along. */
export async function shimmer(c, opts) {
  place(c, opts); await ready(c);
  const a = grab(c), { right } = c.view, ppm = c.ppm, p = opts.pan || [0, 0];
  c.set({ pan: [p[0] + right.x / ppm, p[1] + right.z / ppm], keepClock: true });
  await ready(c);
  const b = grab(c);
  return differ(a, b, { dx: -1 });
}

/** Between rests: what is drawn mid-turn and mid-zoom (the impostors stand down for the meshes). */
export async function midGlide(c, opts) {
  place(c, opts); await ready(c);
  const rest = grab(c);
  place(c, { ...opts, angle: (opts.view || 0) + 0.5 });
  const turn = grab(c);
  place(c, { ...opts, ppm: opts.zoom * 1.25 });
  const zoom = grab(c);
  return { rest: { calls: rest.calls, triangles: rest.triangles, active: rest.active }, turn: { calls: turn.calls, triangles: turn.triangles, active: turn.active }, zoom: { calls: zoom.calls, triangles: zoom.triangles, active: zoom.active },
    picture: sideBySide(rest, turn, { k: 2, diff: false }) };
}

/** What this page has fetched for the level, from the browser's own record (bytes as they came over the wire). */
export function fetched() {
  const out = { total: 0, impostors: 0, sprites: 0, meshes: 0, other: 0 };
  for (const e of performance.getEntriesByType("resource")) {
    const u = e.name, n = e.encodedBodySize || e.transferSize || 0;
    if (!/\/(cottage|catalogue)\//.test(u)) continue;
    out.total += n;
    if (u.includes("/impostors/")) out.impostors += n; else if (u.includes("/sprites/")) out.sprites += n; else if (u.includes("/meshes/")) out.meshes += n; else out.other += n;
  }
  return Object.fromEntries(Object.entries(out).map(([k, v]) => [k, +(v / 1e3).toFixed(1)]));
}

/** A grab's pixels, for comparing across two pages (base64 of RGBA, bottom row first). */
export function pixels64(g) { let s = ""; for (let i = 0; i < g.px.length; i += 0x8000) s += String.fromCharCode.apply(null, g.px.subarray(i, i + 0x8000)); return btoa(s); }
export function fromPixels64(b64, w, h) { const bin = atob(b64), px = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) px[i] = bin.charCodeAt(i); return { w, h, px }; }
