// The mould loft: a TRELLIS piece's shape read back as numbers, so a recipe can be lofted from it (carpentry/loft.py
// turns them into a lathe recipe). In a shipyard the mould loft is where a model's lines are drawn out full size.
//
// The mesh is fitted as the page fits it, then sampled: points spread evenly over its surface (by area), each with the
// colour of its picture. It is cut into slices by height; for each, where its middle is (a cabriole leg's bends), how
// far its surface stands out (the median, and the 90th and 98th percentile: a capstan's bars stand far past the drum),
// which way the furthest points lie, and how bright it is (a barrel's hoops are dark bands).
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

export async function profileOf({ url, fit, slices = 12, samples = 30000 }) {
  const { pts, size, f, H, tris } = await sample({ url, fit, samples });
  return slicesOf(pts, size, f, H, tris, slices, samples);
}

/** A hull's stations: the mesh sliced across its long axis; at each, its half-breadth (the 95th percentile of how far
 *  its surface stands out from the middle line), its keel (lowest) and its sheer (highest). For carpentry/boat.py. */
export async function sectionsOf({ url, fit, stations = 17, samples = 40000 }) {
  const { pts, size, f } = await sample({ url, fit, samples });
  const long = size.x >= size.z ? 0 : 2, across = long === 0 ? 2 : 0, L = (long === 0 ? size.x : size.z) * f;
  const out = [];
  for (let k = 0; k < stations; k++) {
    const a = -L / 2 + (L * k) / (stations - 1), half = L / (2 * (stations - 1));
    const mine = pts.filter((p) => Math.abs(p[long] - a) <= half);
    if (!mine.length) { out.push({ at: a, n: 0 }); continue; }
    const zs = mine.map((p) => Math.abs(p[across])).sort((x, y) => x - y), ys = mine.map((p) => p[1]);
    out.push({ at: a, n: mine.length, half_breadth: zs[Math.floor(0.95 * (zs.length - 1))], keel: Math.min(...ys), sheer: Math.max(...ys) });
  }
  return { length: L, stations: out };
}

async function sample({ url, fit, samples }) {
  const gltf = await new GLTFLoader().loadAsync(url);
  gltf.scene.updateMatrixWorld(true);
  const parts = [];
  gltf.scene.traverse((o) => { if (o.isMesh) parts.push(o); });
  const box = new THREE.Box3().setFromObject(gltf.scene), size = box.getSize(new THREE.Vector3());
  const ratios = [[fit[0], fit[0] / size.x], [fit[1], fit[1] / size.z], [fit[2], fit[2] / size.y]].sort((a, b) => b[0] - a[0]);
  const f = Math.min(ratios[0][1], ratios[1][1]);
  const H = size.y * f;
  // every triangle, in fitted metres, with its area, uvs and the picture it reads
  const tris = [];
  let total = 0;
  for (const part of parts) {
    const pos = part.geometry.attributes.position, uv = part.geometry.attributes.uv, index = part.geometry.index;
    let pixels = null;
    const im = part.material.map?.image;
    if (im) { const cv = document.createElement("canvas"); cv.width = im.width; cv.height = im.height; const ctx = cv.getContext("2d"); ctx.drawImage(im, 0, 0); pixels = { w: im.width, h: im.height, d: ctx.getImageData(0, 0, im.width, im.height).data }; }
    const P = (i) => new THREE.Vector3().fromBufferAttribute(pos, i).applyMatrix4(part.matrixWorld).sub(new THREE.Vector3((box.min.x + box.max.x) / 2, box.min.y, (box.min.z + box.max.z) / 2)).multiplyScalar(f);
    const n = index ? index.count : pos.count;
    for (let t = 0; t < n; t += 3) {
      const ia = index ? index.getX(t) : t, ib = index ? index.getX(t + 1) : t + 1, ic = index ? index.getX(t + 2) : t + 2;
      const a = P(ia), b = P(ib), c = P(ic), area = new THREE.Vector3().crossVectors(b.clone().sub(a), c.clone().sub(a)).length() / 2;
      if (!(area > 0)) continue;
      total += area;
      tris.push({ a, b, c, area, cum: total, uv: uv ? [[uv.getX(ia), uv.getY(ia)], [uv.getX(ib), uv.getY(ib)], [uv.getX(ic), uv.getY(ic)]] : null, pixels });
    }
  }
  // points spread evenly by area (a fixed sequence, so the same mesh always gives the same numbers)
  let seed = 12345;
  const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };
  const pick = (x) => { let lo = 0, hi = tris.length - 1; while (lo < hi) { const mid = (lo + hi) >> 1; if (tris[mid].cum < x) lo = mid + 1; else hi = mid; } return tris[lo]; };
  const pts = [];
  for (let s = 0; s < samples; s++) {
    const t = pick(rnd() * total);
    let u = rnd(), v = rnd(); if (u + v > 1) { u = 1 - u; v = 1 - v; }
    const p = t.a.clone().multiplyScalar(1 - u - v).addScaledVector(t.b, u).addScaledVector(t.c, v);
    let lum = 0.5;
    if (t.uv && t.pixels) {
      const tu = t.uv[0][0] * (1 - u - v) + t.uv[1][0] * u + t.uv[2][0] * v, tv = t.uv[0][1] * (1 - u - v) + t.uv[1][1] * u + t.uv[2][1] * v;
      const x = Math.min(t.pixels.w - 1, Math.max(0, Math.floor(tu * t.pixels.w))), y = Math.min(t.pixels.h - 1, Math.max(0, Math.floor(tv * t.pixels.h))), i = (y * t.pixels.w + x) * 4;
      lum = (0.2126 * t.pixels.d[i] + 0.7152 * t.pixels.d[i + 1] + 0.0722 * t.pixels.d[i + 2]) / 255;
    }
    pts.push([p.x, p.y, p.z, lum]);
  }
  return { pts, size, f, H, tris: tris.length };
}

function slicesOf(pts, size, f, H, triangles, slices, samples) {
  const out = [];
  for (let k = 0; k < slices; k++) {
    const y0 = (H * k) / slices, y1 = (H * (k + 1)) / slices, mine = pts.filter((p) => p[1] >= y0 && p[1] < y1 + (k === slices - 1 ? 1e-6 : 0));
    if (!mine.length) { out.push({ t: (k + 0.5) / slices, y0, y1, n: 0 }); continue; }
    // the middle: the middle of its extent (not the mean, which a bar on one side would pull over)
    let x0 = Infinity, x1 = -Infinity, z0 = Infinity, z1 = -Infinity;
    for (const p of mine) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); z0 = Math.min(z0, p[2]); z1 = Math.max(z1, p[2]); }
    const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2;
    const rs = mine.map((p) => Math.hypot(p[0] - cx, p[2] - cz)).sort((a, b) => a - b), q = (s) => rs[Math.min(rs.length - 1, Math.floor(s * rs.length))];
    // which way the furthest stand out: the angle of the outermost tenth, folded to a quarter turn (bars come in fours)
    let sx = 0, sz = 0;
    const far = q(0.9);
    for (const p of mine) { const r = Math.hypot(p[0] - cx, p[2] - cz); if (r >= far) { const a = Math.atan2(p[2] - cz, p[0] - cx) * 4; sx += Math.cos(a); sz += Math.sin(a); } }
    out.push({ t: (k + 0.5) / slices, y0, y1, n: mine.length, cx, cz, r50: q(0.5), r90: q(0.9), r98: q(0.98), bars_deg: (Math.atan2(sz, sx) / 4) * 180 / Math.PI,
      lum: mine.reduce((s, p) => s + p[3], 0) / mine.length });
  }
  return { fit: [size.x * f, size.z * f, H], slices: out, samples, triangles };
}
