// The resort's people: their faces drawn by hand, and the tools of their trade put in their hands.
// Used by the card baker (resort-bake.js); the resort itself never loads this.
//
// Faces. TRELLIS leaves a face as a smudge: a few dozen texels, speckled where hair overhangs it. So the face is
// drawn again, the way a toy's face is painted: the head is looked at straight on, the skin is found and made
// clean, and eyes, brows, cheeks and a mouth are drawn on it with a pen. That drawing goes back on the head like
// a transfer (the tidy-mesh skill's face_swap does the same in Blender: a drawing thrown onto the front of the
// head, that turns with it), once for each expression, and the baker pictures each pose wearing the expression
// that suits it: a smile at rest, a frown of concentration at work, eyes shut with pleasure at a hand-off.
//
// Tools. A pose reads as a craft when the hand holds its tool: a brush and palette, a mallet, a flat brush and a
// tin, a screwdriver, a pencil, a card for the cabinet, a parcel or clipboard to carry. They are made here from
// simple shapes and held by the hand bones, so they are pictured with the figure.
import * as THREE from "three";

// which expression a pose wears
export const FACE_OF = { idle: "smile", walk: "smile", run: "smile", carry: "smile", sit: "smile", point: "smile", jump: "pleased", hand: "pleased", wave: "pleased", pose: "pleased",
  paint: "focus", sculpt: "focus", finish: "focus", fit: "focus", draw: "focus", file: "focus" };

// what the looking-for-a-face gets wrong for one figure, put right by hand: skin (a colour), dy and dx (the eyes moved, in eye-gaps), gap (the eye-gap scaled), mouth (false: a moustache is there)
export const FACE_FIX = {
  conductor: { dy: 0.14 },                                                         // his eyes were up under the peak of his cap
  finisher: { at: [0.503, 0.725, 0.19] },                                          // her cheeks were taken for her eyes
  producer: { window: [0.2, 0.47, 0.8, 0.86], hair: 0x0b0a0c, specks: 1, at: [0.5, 0.6, 0.23] },   // her hair was baked across her face
  pixelartist: { chin: 0.285 },                                                    // the big hat hid where the head ends
  troll: false,                                                                    // hunched: no head to find by its outline
  santa: false,                                                                    // all beard: his own face is left
};

const hex = (c) => "#" + [0, 1, 2].map((i) => Math.round(c[i]).toString(16).padStart(2, "0")).join("");

/** Draw the faces of one figure. Returns { wear(kind) (puts on smile, focus or pleased), shots: { before, smile, … } (data URLs of the head, straight on), found }, or null if no face was found. */
export function paintFaces(mesh, bones, fix = {}) {
  const map = mesh.material.map, g = mesh.geometry;
  if (fix === false || !map?.image || !mesh.skeleton || !g.attributes.skinIndex) return null;
  const pos = g.attributes.position, uv = g.attributes.uv, si = g.attributes.skinIndex, sw = g.attributes.skinWeight, index = g.index;
  const handsAt = ["hand_l", "hand_r"].map((n) => mesh.skeleton.bones.indexOf(bones[n]));
  mesh.skeleton.update();
  // every point where it stands at rest
  const P = new Float32Array(pos.count * 3), hand = new Uint8Array(pos.count), v = new THREE.Vector3();
  let top = -Infinity, low = Infinity, wide = 0;
  for (let i = 0; i < pos.count; i++) {
    mesh.getVertexPosition(i, v); v.applyMatrix4(mesh.matrixWorld);
    P.set([v.x, v.y, v.z], i * 3);
    top = Math.max(top, v.y); low = Math.min(low, v.y); wide = Math.max(wide, Math.abs(v.x));
    let best = 0, most = -1;
    for (let j = 0; j < 4; j++) { const w = sw.getComponent(i, j); if (w > most) { most = w; best = si.getComponent(i, j); } }
    hand[i] = handsAt.includes(best) ? 1 : 0;
  }
  // where the head ends: going down from the top, the narrowest place above the arms (which are held out, so the widest of all)
  const SL = 64, tall = top - low, half = new Float32Array(SL);
  for (let i = 0; i < pos.count; i++) { const k = Math.min(SL - 1, Math.floor(((top - P[i * 3 + 1]) / tall) * SL)); half[k] = Math.max(half[k], Math.abs(P[i * 3])); }
  let arms = half.findIndex((w) => w > wide * 0.62);
  if (arms < 3) arms = Math.floor(SL * 0.4);
  let widest = 0;
  for (let k = 0; k < arms; k++) if (half[k] > half[widest]) widest = k;
  let neck = arms - 1;
  for (let k = widest; k < arms; k++) if (half[k] && half[k] <= half[neck]) neck = k;
  const yb = fix.chin !== undefined ? top - fix.chin * tall : top - ((neck + 0.5) / SL) * tall;
  let x0 = Infinity, x1 = -Infinity;
  for (let i = 0; i < pos.count; i++) if (P[i * 3 + 1] >= yb && Math.abs(P[i * 3]) < wide * 0.6) { x0 = Math.min(x0, P[i * 3]); x1 = Math.max(x1, P[i * 3]); }
  if (!(x1 > x0)) return null;
  // the figure's picture, as numbers
  const src = document.createElement("canvas");
  src.width = map.image.width; src.height = map.image.height;
  const sctx = src.getContext("2d", { willReadFrequently: true });
  sctx.drawImage(map.image, 0, 0);
  const tex = sctx.getImageData(0, 0, src.width, src.height).data, TW = src.width, TH = src.height;
  const texel = (u, w) => (Math.min(TH - 1, Math.max(0, Math.floor(w * TH))) * TW + Math.min(TW - 1, Math.max(0, Math.floor(u * TW)))) * 4;
  // the head seen straight on: N by N pixels over a square that holds it
  const N = 320, cx = (x0 + x1) / 2, cy = (yb + top) / 2, side = Math.max(x1 - x0, top - yb) * 1.06, toPx = N / side;
  const zbuf = new Float32Array(N * N).fill(-Infinity), col = new Uint8ClampedArray(N * N * 4);
  const tris = [];
  for (let t = 0; t < index.count; t += 3) {
    const a = index.getX(t), b = index.getX(t + 1), c = index.getX(t + 2);
    const ax = P[a * 3], ay = P[a * 3 + 1], az = P[a * 3 + 2], bx = P[b * 3], by = P[b * 3 + 1], bz = P[b * 3 + 2], qx = P[c * 3], qy = P[c * 3 + 1], qz = P[c * 3 + 2];
    if (Math.max(ay, by, qy) < yb || Math.min(ax, bx, qx) > x1 || Math.max(ax, bx, qx) < x0) continue;
    const nz = (bx - ax) * (qy - ay) - (by - ay) * (qx - ax), nl = Math.hypot((by - ay) * (qz - az) - (bz - az) * (qy - ay), (bz - az) * (qx - ax) - (bx - ax) * (qz - az), nz) || 1;
    if (nz / nl < (fix.hair !== undefined ? -0.08 : 0.12)) continue;   // not turned to the front
    tris.push({ p: [[(ax - cx) * toPx + N / 2, N / 2 - (ay - cy) * toPx, az], [(bx - cx) * toPx + N / 2, N / 2 - (by - cy) * toPx, bz], [(qx - cx) * toPx + N / 2, N / 2 - (qy - cy) * toPx, qz]],
      u: [[uv.getX(a), uv.getY(a)], [uv.getX(b), uv.getY(b)], [uv.getX(c), uv.getY(c)]], i: [a, b, c] });
  }
  // fill each triangle on a grid: `plot(x, y, wa, wb, wc)` for every cell inside it (a little past its edges, with `slack`)
  const fill = (pts, plot, W, H, slack = 0) => {
    const [[ax, ay], [bx, by], [qx, qy]] = pts, area = (bx - ax) * (qy - ay) - (by - ay) * (qx - ax);
    if (Math.abs(area) < 1e-9) return;
    const lx = Math.max(0, Math.floor(Math.min(ax, bx, qx) - 1)), hx = Math.min(W - 1, Math.ceil(Math.max(ax, bx, qx) + 1)), ly = Math.max(0, Math.floor(Math.min(ay, by, qy) - 1)), hy = Math.min(H - 1, Math.ceil(Math.max(ay, by, qy) + 1));
    for (let y = ly; y <= hy; y++) for (let x = lx; x <= hx; x++) {
      const px = x + 0.5, py = y + 0.5;
      const wa = ((bx - px) * (qy - py) - (by - py) * (qx - px)) / area, wb = ((qx - px) * (ay - py) - (qy - py) * (ax - px)) / area, wc = 1 - wa - wb;
      if (wa < -slack || wb < -slack || wc < -slack) continue;
      plot(x, y, wa, wb, wc);
    }
  };
  for (const t of tris) fill(t.p, (x, y, wa, wb, wc) => {
    const z = wa * t.p[0][2] + wb * t.p[1][2] + wc * t.p[2][2], o = y * N + x;
    if (z <= zbuf[o]) return;
    zbuf[o] = z;
    const at = texel(wa * t.u[0][0] + wb * t.u[1][0] + wc * t.u[2][0], wa * t.u[0][1] + wb * t.u[1][1] + wc * t.u[2][1]);
    col[o * 4] = tex[at]; col[o * 4 + 1] = tex[at + 1]; col[o * 4 + 2] = tex[at + 2]; col[o * 4 + 3] = 255;
  }, N, N);
  const was = new Uint8ClampedArray(col);

  // the skin: the colour of the hands, if the face has it; or the colour there is most of in the middle of the head that could be skin
  const luma = (o) => col[o * 4] * 0.3 + col[o * 4 + 1] * 0.59 + col[o * 4 + 2] * 0.11;
  const near = (o, c, tol) => Math.hypot(col[o * 4] - c[0], col[o * 4 + 1] - c[1], col[o * 4 + 2] - c[2]) < tol;
  const most = (each) => {
    const counts = new Map();
    each((r, gg, b) => { const key = (r >> 4) << 8 | (gg >> 4) << 4 | (b >> 4), e = counts.get(key) || [0, 0, 0, 0]; e[0]++; e[1] += r; e[2] += gg; e[3] += b; counts.set(key, e); });
    const best = [...counts.values()].sort((p, q) => q[0] - p[0])[0];
    return best ? [best[1] / best[0], best[2] / best[0], best[3] / best[0]] : null;
  };
  const tol = fix.tol || 46;
  const share = (c) => { let n = 0, all = 0; for (let o = 0; o < N * N; o++) if (col[o * 4 + 3]) { all++; if (near(o, c, tol)) n++; } return n / (all || 1); };
  let skin = fix.skin !== undefined ? [(fix.skin >> 16) & 255, (fix.skin >> 8) & 255, fix.skin & 255] : null;
  if (!skin) {
    const hands = most((add) => { for (let i = 0; i < pos.count; i++) if (hand[i]) { const at = texel(uv.getX(i), uv.getY(i)); add(tex[at], tex[at + 1], tex[at + 2]); } });
    if (hands && share(hands) > 0.06) skin = hands;
  }
  if (!skin) skin = most((add) => {
    for (let y = Math.floor(N * 0.3); y < N * 0.92; y++) for (let x = Math.floor(N * 0.28); x < N * 0.72; x++) {
      const o = y * N + x, r = col[o * 4], gg = col[o * 4 + 1], b = col[o * 4 + 2];
      if (col[o * 4 + 3] && r > gg && gg > b && luma(o) > 100 && r - b > 30) add(r, gg, b);
    }
  });
  if (!skin) return null;

  // the face: the largest patch of skin
  const mask = new Uint8Array(N * N), seen = new Uint8Array(N * N);
  const flood = (start, inside) => {
    const cells = [start];
    seen[start] = 1;
    for (let i = 0; i < cells.length; i++) {
      const o = cells[i], x = o % N, y = (o - x) / N;
      if (x > 0 && !seen[o - 1] && inside(o - 1)) { seen[o - 1] = 1; cells.push(o - 1); }
      if (x < N - 1 && !seen[o + 1] && inside(o + 1)) { seen[o + 1] = 1; cells.push(o + 1); }
      if (y > 0 && !seen[o - N] && inside(o - N)) { seen[o - N] = 1; cells.push(o - N); }
      if (y < N - 1 && !seen[o + N] && inside(o + N)) { seen[o + N] = 1; cells.push(o + N); }
    }
    return cells;
  };
  const patches = (inside) => { seen.fill(0); const out = []; for (let o = 0; o < N * N; o++) if (!seen[o] && inside(o)) out.push(flood(o, inside)); return out; };
  const middle = (cells) => {
    let sx = 0, sy = 0, d = 0, ax = N, bx = 0, ay = N, by = 0;
    for (const c of cells) { const x = c % N, y = (c - x) / N; sx += x; sy += y; d += luma(c); ax = Math.min(ax, x); bx = Math.max(bx, x); ay = Math.min(ay, y); by = Math.max(by, y); }
    const w = bx - ax + 1, h = by - ay + 1;
    return { cells, x: sx / cells.length, y: sy / cells.length, luma: d / cells.length, round: Math.max(w, h) / Math.min(w, h) < 2.6 && cells.length > w * h * 0.42 };
  };
  const isSkin = (o) => col[o * 4 + 3] && near(o, skin, tol);
  const skins = patches(isSkin).sort((p, q) => q.length - p.length), face = skins[0];
  if (!face || face.length < N * N * 0.03) return null;
  for (const o of face) mask[o] = 1;
  let mean = [0, 0, 0];
  for (const o of face) { mean[0] += col[o * 4]; mean[1] += col[o * 4 + 1]; mean[2] += col[o * 4 + 2]; }
  mean = mean.map((c) => c / face.length);
  let fx0 = N, fx1 = 0, fy0 = N, fy1 = 0, sumX = 0;
  for (const o of face) { const x = o % N, y = (o - x) / N; fx0 = Math.min(fx0, x); fx1 = Math.max(fx1, x); fy0 = Math.min(fy0, y); fy1 = Math.max(fy1, y); sumX += x; }
  const mid = sumX / face.length, fh = fy1 - fy0, fw = fx1 - fx0;
  // specks of skin lost in the hair take the hair's colour
  const touched = new Uint8Array(N * N);
  for (const speck of skins.slice(1)) {
    if (speck.length > face.length * (fix.specks || 0.012)) continue;
    const todo = new Set(speck);
    for (let round = 0; round < 40 && todo.size; round++) for (const o of [...todo]) {
      const from = [o - 1, o + 1, o - N, o + N].find((n) => n >= 0 && n < N * N && col[n * 4 + 3] && !todo.has(n));
      if (from === undefined) continue;
      col[o * 4] = col[from * 4]; col[o * 4 + 1] = col[from * 4 + 1]; col[o * 4 + 2] = col[from * 4 + 2];
      touched[o] = 1; todo.delete(o);
    }
  }
  // the old eyes: the darkest two small blobs, one each side, level with each other
  const blobs = patches((o) => col[o * 4 + 3] && !mask[o] && luma(o) < 78).map(middle)
    .filter((h) => h.round && h.cells.length > face.length * 0.0012 && h.cells.length < face.length * 0.05 && h.x > fx0 && h.x < fx1 && h.y > fy0 && h.y < fy0 + fh * 0.8);
  let eyes = null, score = 0;
  for (const a of blobs) for (const b of blobs) {
    if (a.x >= mid || b.x <= mid || Math.abs(a.y - b.y) > fh * 0.1 || b.x - a.x < fw * 0.16 || b.x - a.x > fw * 0.56 || Math.abs((a.x + b.x) / 2 - mid) > fw * 0.12) continue;
    if (a.cells.length > b.cells.length * 2.6 || b.cells.length > a.cells.length * 2.6) continue;
    const s = (255 - a.luma) * a.cells.length + (255 - b.luma) * b.cells.length;
    if (s > score) { score = s; eyes = [a, b]; }
  }
  if (fix.at) eyes = null;
  if (eyes) for (const e of eyes) for (const o of e.cells) mask[o] = 1;
  // a face that hair was baked across (the producer): the face is where it is said to be, under the fringe
  if (fix.window) {
    const [wx0, wy0, wx1, wy1] = fix.window.map((f) => f * N), wm = (wx0 + wx1) / 2, hw = (wx1 - wx0) / 2, bend = wy0 + (wy1 - wy0) * 0.35;
    for (let y = Math.floor(wy0); y < wy1; y++) {
      const w = y < bend ? hw : hw * Math.sqrt(Math.max(0, 1 - ((y - bend) / (wy1 - bend)) ** 2));
      for (let x = Math.floor(wm - w); x < wm + w; x++) if (col[(y * N + x) * 4 + 3]) mask[y * N + x] = 1;
    }
  }
  // what the skin holds inside it: the old mouth and nose, cheeks, specks; a moustache or a fringe is too big and stays
  const rowMin = new Int32Array(N).fill(N), rowMax = new Int32Array(N).fill(-1), colMin = new Int32Array(N).fill(N), colMax = new Int32Array(N).fill(-1);
  for (const o of face) { const x = o % N, y = (o - x) / N; rowMin[y] = Math.min(rowMin[y], x); rowMax[y] = Math.max(rowMax[y], x); colMin[x] = Math.min(colMin[x], y); colMax[x] = Math.max(colMax[x], y); }
  const held = (o) => { const x = o % N, y = (o - x) / N; return x > rowMin[y] && x < rowMax[y] && y > colMin[x] && y < colMax[x]; };
  for (const hole of patches((o) => col[o * 4 + 3] && !mask[o])) {
    if (hole.length > face.length * (fix.keep || 0.075)) continue;
    let inside = 0;
    for (const o of hole) if (held(o)) inside++;
    if (inside > hole.length * 0.9) for (const o of hole) mask[o] = 1;
  }
  // the edge of the face made smooth: a pixel goes with most of those round it
  for (let round = 0; round < 2; round++) {
    const old = mask.slice(), R = 3;
    for (let y = R; y < N - R; y++) for (let x = R; x < N - R; x++) {
      const o = y * N + x;
      if (!col[o * 4 + 3]) continue;
      let n = 0;
      for (let j = -R; j <= R; j++) for (let i = -R; i <= R; i++) n += old[o + j * N + i];
      if (!old[o] && n > 30) mask[o] = 1;
    }
  }
  let ex = eyes ? (eyes[0].x + eyes[1].x) / 2 : mid, ey = eyes ? (eyes[0].y + eyes[1].y) / 2 : fy0 + fh * 0.42, gap = eyes ? eyes[1].x - eyes[0].x : fw * 0.4;
  if (fix.at) { ex = fix.at[0] * N; ey = fix.at[1] * N; gap = fix.at[2] * N; }
  gap *= fix.gap || 1; ex += (fix.dx || 0) * gap; ey += (fix.dy || 0) * gap;
  const inFace = (x, y) => x >= 0 && y >= 0 && x < N && y < N && mask[Math.round(y) * N + Math.round(x)];
  const my = Math.min(ey + gap * 0.74, fy1 - gap * 0.16);
  const mouth = fix.mouth ?? !!(inFace(ex, my) && inFace(ex - gap * 0.22, my) && inFace(ex + gap * 0.22, my));
  const light = mean[0] * 0.3 + mean[1] * 0.59 + mean[2] * 0.11, ink = light > 120 ? "#3a2830" : "#1d1418", lip = light > 120 ? "#8c3236" : "#5e1f24", dark = light < 90, pale = "#fff1e2";

  const hairAt = new Uint8Array(N * N);
  if (fix.hair !== undefined && fix.window) for (let o = 0; o < fix.window[3] * N * N; o++) if (col[o * 4 + 3] && !mask[o]) hairAt[o] = 1;
  // draw one expression on the head seen straight on (only the face takes the pen)
  const draw = (kind) => {
    const c = document.createElement("canvas");
    c.width = c.height = N;
    const ctx = c.getContext("2d", { willReadFrequently: true });
    if (kind === "before") { ctx.putImageData(new ImageData(new Uint8ClampedArray(was), N, N), 0, 0); return c; }
    ctx.fillStyle = `rgb(${mean.map(Math.round).join(",")})`;
    ctx.fillRect(0, 0, N, N);
    ctx.lineCap = "round"; ctx.lineJoin = "round";
    const d = gap;
    for (const s of [-1, 1]) {
      const x = ex + s * d / 2;
      ctx.fillStyle = "rgba(255, 96, 92, 0.36)";
      ctx.beginPath(); ctx.ellipse(ex + s * d * 0.8, ey + d * 0.46, d * 0.21, d * 0.15, 0, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = dark ? pale : ink; ctx.fillStyle = ink;
      if (kind === "pleased") {   // eyes shut in a smile
        ctx.lineWidth = d * 0.13;
        ctx.beginPath(); ctx.arc(x, ey + d * 0.12, d * 0.22, Math.PI * 1.12, Math.PI * 1.88); ctx.stroke();
        ctx.lineWidth = d * 0.09;
        ctx.beginPath(); ctx.arc(x, ey - d * 0.2, d * 0.3, Math.PI * 1.3, Math.PI * 1.7); ctx.stroke();
      } else {
        // an open eye; on dark skin it has its white, wider than tall, so it shows
        const low = kind === "focus" ? d * 0.05 : 0;   // at work the eyes look down at it
        if (dark) { ctx.fillStyle = pale; ctx.beginPath(); ctx.ellipse(x, ey + low, d * 0.27, d * 0.22, 0, 0, Math.PI * 2); ctx.fill(); ctx.fillStyle = "#0c0708"; }
        ctx.beginPath(); ctx.ellipse(x, ey + low, d * (dark ? 0.15 : 0.17), d * (dark ? 0.19 : 0.23), 0, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = "#ffffff";
        ctx.beginPath(); ctx.arc(x - d * 0.06, ey + low - d * (kind === "focus" ? 0.0 : 0.09), d * 0.06, 0, Math.PI * 2); ctx.fill();
        if (kind === "focus") {   // concentrating: eyes down on the work under the edge of the lid, brows drawn a little together
          ctx.fillStyle = `rgb(${mean.map(Math.round).join(",")})`;
          ctx.fillRect(x - d * 0.3, ey - d * 0.32, d * 0.6, d * 0.2);
          ctx.lineWidth = d * 0.07;
          ctx.beginPath(); ctx.moveTo(x - d * 0.2, ey - d * 0.12); ctx.lineTo(x + d * 0.2, ey - d * 0.12); ctx.stroke();
          ctx.lineWidth = d * 0.1;
          ctx.beginPath(); ctx.moveTo(x + s * d * 0.28, ey - d * 0.45); ctx.lineTo(x - s * d * 0.2, ey - d * 0.33); ctx.stroke();
        } else {
          ctx.lineWidth = d * 0.09;
          ctx.beginPath(); ctx.arc(x, ey - d * 0.12, d * 0.32, Math.PI * 1.3, Math.PI * 1.7); ctx.stroke();
        }
      }
    }
    if (mouth) {
      ctx.strokeStyle = dark ? pale : ink; ctx.lineWidth = d * 0.11;
      if (kind === "smile") { ctx.beginPath(); ctx.arc(ex, my - d * 0.26, d * 0.34, Math.PI * 0.2, Math.PI * 0.8); ctx.stroke(); }
      else if (kind === "focus") {   // the mouth shut, and the tip of the tongue out at its corner
        ctx.beginPath(); ctx.moveTo(ex - d * 0.16, my); ctx.lineTo(ex + d * 0.16, my); ctx.stroke();
        ctx.fillStyle = "#f2707c"; ctx.beginPath(); ctx.ellipse(ex + d * 0.17, my + d * 0.07, d * 0.1, d * 0.09, 0, 0, Math.PI * 2); ctx.fill();
      }
      else {   // an open smile
        ctx.fillStyle = lip;
        ctx.beginPath(); ctx.moveTo(ex - d * 0.34, my - d * 0.12); ctx.lineTo(ex + d * 0.34, my - d * 0.12); ctx.arc(ex, my - d * 0.12, d * 0.34, 0, Math.PI); ctx.closePath(); ctx.fill();
        ctx.lineWidth = d * 0.07; ctx.stroke();
      }
    }
    const img = ctx.getImageData(0, 0, N, N);
    for (let o = 0; o < N * N; o++) if (!mask[o]) { if (hairAt[o]) { img.data[o * 4] = (fix.hair >> 16) & 255; img.data[o * 4 + 1] = (fix.hair >> 8) & 255; img.data[o * 4 + 2] = fix.hair & 255; continue; } img.data[o * 4] = col[o * 4]; img.data[o * 4 + 1] = col[o * 4 + 1]; img.data[o * 4 + 2] = col[o * 4 + 2]; img.data[o * 4 + 3] = col[o * 4 + 3]; }
    ctx.putImageData(img, 0, 0);
    return c;
  };

  // The drawing goes on like a transfer, not into the figure's own picture (which gives a face a few dozen texels, and the
  // producer's none of her own): the front of the head is copied as a thin skin of its own, which takes the drawing straight
  // on, follows the same bones, and is pictured just in front of the head it lies on.
  const pick = [], spot = (x, y) => { const ix = Math.round(x), iy = Math.round(y); return ix >= 0 && iy >= 0 && ix < N && iy < N && (mask[iy * N + ix] || touched[iy * N + ix] || hairAt[iy * N + ix]); };
  for (const t of tris) {
    const [a, b, c] = t.p;
    if (spot(a[0], a[1]) || spot(b[0], b[1]) || spot(c[0], c[1]) || spot((a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3)) pick.push(t);
  }
  const count = pick.length * 3, skin4 = (attr, i, to, at) => { for (let j = 0; j < 4; j++) to[at * 4 + j] = attr.getComponent(i, j); };
  const gp = new Float32Array(count * 3), gn = new Float32Array(count * 3), gu = new Float32Array(count * 2), gi = new Uint16Array(count * 4), gw = new Float32Array(count * 4), nrm = g.attributes.normal;
  pick.forEach((t, n) => t.i.forEach((i, j) => {
    const at = n * 3 + j;
    gp.set([pos.getX(i), pos.getY(i), pos.getZ(i)], at * 3);
    if (nrm) gn.set([nrm.getX(i), nrm.getY(i), nrm.getZ(i)], at * 3);
    gu.set([t.p[j][0] / N, t.p[j][1] / N], at * 2);
    skin4(si, i, gi, at); skin4(sw, i, gw, at);
  }));
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(gp, 3));
  if (nrm) geo.setAttribute("normal", new THREE.BufferAttribute(gn, 3)); else geo.computeVertexNormals();
  geo.setAttribute("uv", new THREE.BufferAttribute(gu, 2));
  geo.setAttribute("skinIndex", new THREE.BufferAttribute(gi, 4));
  geo.setAttribute("skinWeight", new THREE.BufferAttribute(gw, 4));
  const textures = {}, shots = { before: draw("before").toDataURL("image/png") };
  for (const kind of ["smile", "focus", "pleased"]) {
    const drawn = draw(kind), t = new THREE.CanvasTexture(drawn);
    t.flipY = false; t.colorSpace = map.colorSpace; t.magFilter = t.minFilter = THREE.NearestFilter; t.generateMipmaps = false;
    textures[kind] = t; shots[kind] = drawn.toDataURL("image/png");
  }
  const transfer = new THREE.SkinnedMesh(geo, new THREE.MeshToonMaterial({ map: textures.smile, gradientMap: mesh.material.gradientMap, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -6 }));
  transfer.position.copy(mesh.position); transfer.quaternion.copy(mesh.quaternion); transfer.scale.copy(mesh.scale);
  mesh.parent.add(transfer);
  transfer.bind(mesh.skeleton, mesh.bindMatrix);
  transfer.frustumCulled = false;
  return { wear: (kind) => { transfer.material.map = textures[kind] || textures.smile; }, shots,
    found: { eyes: !!eyes, mouth, skin: hex(mean), at: [+(ex / N).toFixed(3), +(ey / N).toFixed(3), +(gap / N).toFixed(3)], chin: +((top - yb) / tall).toFixed(3), triangles: pick.length } };
}

// ---------------------------------------------------------------- tools

const WOOD = 0x9a6a3a, PALE = 0xc79a62, CREAM = 0xfff1d6, TEAL = 0x1f6f6b, TOMATO = 0xd9442e, SUN = 0xf2b632, STEEL = 0x8d8794, INK = 0x3a2f3f, SAGE = 0xa9c4a0;

/** The tools of each pose, held by the hands (or the chest, for what is carried). Returns show(pose): puts out that pose's and puts the rest away. */
export function makeTools(bones, root, steps, id, tall = 1.65) {
  const k = tall / 1.65, sets = {}, all = [];
  const stuff = (colour) => new THREE.MeshToonMaterial({ color: colour, gradientMap: steps });
  const rod = (len, r, colour, at = 0, r2 = r) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(r2 * k, r * k, len * k, 8), stuff(colour)); m.position.y = (at + len / 2) * k; return m; };
  const block = (w, h, d, colour, x = 0, y = 0, z = 0) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w * k, h * k, d * k), stuff(colour)); m.position.set(x * k, y * k, z * k); return m; };
  const here = (name) => bones[name]?.getWorldPosition(new THREE.Vector3());
  // a tool in a hand: built along its own up, then pointed the way the hand points (out along the arm), tipped up by `lift` and forward by `fwd` degrees
  const held = (pose, side, parts, lift = 0, fwd = 0, back = 0.05) => {
    const hand = bones["hand_" + side], from = here("forearm_" + side), at = here("hand_" + side);
    if (!hand || !from || !at) return;
    const dir = at.clone().sub(from).normalize(), group = new THREE.Group();
    for (const p of parts) group.add(p);
    const aim = dir.clone().applyAxisAngle(new THREE.Vector3(0, 0, 1), (side === "l" ? 1 : -1) * lift * Math.PI / 180).applyAxisAngle(new THREE.Vector3(0, 1, 0), (side === "l" ? -1 : 1) * fwd * Math.PI / 180);
    group.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), aim);
    group.position.copy(at).addScaledVector(dir, 0.03 * k).addScaledVector(aim, -back * k);
    root.attach(group); hand.attach(group);
    (sets[pose] ||= []).push(group); all.push(group);
  };
  // something carried against the chest
  const carried = (pose, parts, y = -0.12, z = 0.27) => {
    const chest = bones.chest, at = here("chest");
    if (!chest || !at) return;
    const group = new THREE.Group();
    for (const p of parts) group.add(p);
    group.position.set(at.x, at.y + y * k, at.z + z * k);
    root.attach(group); chest.attach(group);
    (sets[pose] ||= []).push(group); all.push(group);
  };
  // something worn or held close: fixed to a bone at `offset` from it, its front turned to `facing`
  const worn = (pose, bone, parts, offset, facing) => {
    const at = here(bone);
    if (!at) return;
    const group = new THREE.Group();
    for (const p of parts) group.add(p);
    group.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(...facing).normalize());
    group.position.set(at.x + offset[0] * k, at.y + offset[1] * k, at.z + offset[2] * k);
    root.attach(group); bones[bone].attach(group);
    (sets[pose] ||= []).push(group); all.push(group);
  };
  // the illustrator: a brush in the working hand, and a palette with its dabs on the other arm
  held("paint", "l", [rod(0.36, 0.018, WOOD), rod(0.05, 0.026, STEEL, 0.36), rod(0.12, 0.042, TOMATO, 0.41, 0.014)], 0, 52);
  const palette = new THREE.Mesh(new THREE.CylinderGeometry(0.19 * k, 0.19 * k, 0.03 * k, 12), stuff(PALE));
  palette.rotation.x = Math.PI / 2;
  const dabs = [TOMATO, SUN, TEAL, CREAM].map((c, i) => block(0.075, 0.075, 0.03, c, [-0.08, 0.02, 0.09, -0.02][i], [0.04, 0.09, 0.0, -0.08][i], 0.016));
  worn("paint", "chest", [palette, ...dabs], [-0.2, -0.24, 0.2], [-0.45, 0.35, 0.82]);
  // the sculptor: a mallet
  held("sculpt", "l", [rod(0.3, 0.02, WOOD), block(0.16, 0.14, 0.26, PALE, 0, 0.34, 0)], 0, 62);
  // the finisher: a wide flat brush, and the tin of paint hanging from the other hand
  held("finish", "l", [rod(0.22, 0.022, WOOD), block(0.05, 0.06, 0.2, STEEL, 0, 0.25, 0), block(0.045, 0.12, 0.2, TEAL, 0, 0.34, 0)], 0, 38);
  held("finish", "r", [rod(0.2, 0.1, TOMATO, 0.05), rod(0.03, 0.108, CREAM, 0.25), rod(0.05, 0.1, CREAM, 0.1)], 0, 0, -0.02);
  // the puppet maker and the line worker: a spanner
  held("fit", "l", [rod(0.3, 0.02, STEEL), block(0.04, 0.12, 0.15, STEEL, 0, 0.34, 0), block(0.044, 0.07, 0.065, INK, 0, 0.375, 0)], 0, 30);
  // the in-betweener and the pixel artist: a pencil, point down to the paper
  held("draw", "l", [rod(0.26, 0.024, SUN), rod(0.07, 0.024, PALE, 0.26, 0.004), rod(0.04, 0.026, TOMATO, -0.04)], 0, -48, 0.08);
  // the archivist: a card for the cabinet
  held("file", "r", [block(0.012, 0.26, 0.2, CREAM, 0, 0.16, 0), block(0.014, 0.05, 0.08, TEAL, 0, 0.3, 0.04)], 0, 24, 0);
  // what is carried: a parcel, a box of cards, a clipboard (which the producer keeps to the chest while pointing)
  const clipboard = () => [block(0.26, 0.34, 0.02, WOOD), block(0.22, 0.28, 0.012, CREAM, 0, -0.01, 0.014), block(0.1, 0.035, 0.03, STEEL, 0, 0.16, 0.012)];
  if (id === "postie") carried("carry", [block(0.34, 0.24, 0.24, PALE), block(0.35, 0.05, 0.25, CREAM), block(0.05, 0.25, 0.25, CREAM), block(0.1, 0.08, 0.01, TOMATO, 0.08, 0.04, 0.125)], -0.2, 0.3);
  else if (id === "archivist") carried("carry", [block(0.34, 0.24, 0.2, TEAL), block(0.18, 0.09, 0.01, CREAM, 0, 0.02, 0.105), block(0.3, 0.05, 0.16, CREAM, 0, 0.13, 0)], -0.2, 0.3);
  else carried("carry", clipboard(), -0.06, 0.24);
  carried("point", clipboard(), -0.06, 0.24);
  for (const g of all) g.visible = false;
  return (pose) => { for (const g of all) g.visible = false; for (const g of sets[pose] || []) g.visible = true; };
}
