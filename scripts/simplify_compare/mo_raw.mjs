// Comparison B, meshoptimizer straight on the raw TRELLIS.2 GLB: weld, simplify, keep the UVs and the texture.
//
//   node scripts/simplify_compare/mo_raw.mjs extract RAW.glb OUT_IMAGE      (the base colour image, as stored)
//   node scripts/simplify_compare/mo_raw.mjs build RAW.glb TEX512.png OUTDIR T [T ...]
//
// build, per variant and target, writes OUTDIR/<variant>-<T>.glb and .json:
//   (no picture but vertex colours, as the ship's surface: the colours ride along instead of UVs, kept per vertex)
//   1. weld: vertices with the same position and UV become one (normals are dropped and rebuilt smooth, by
//      position, after simplifying; TRELLIS's own normals would otherwise split vertices that are really one)
//   2. reduce (target_error 1.0, no error cap):
//        mo        simplify, no flags            respects UV seams (can stop short of the target)
//        moperm    simplify, ['Permissive']      may collapse across UV seams
//        sloppy    simplifySloppy, re-asked until near T; ignores seams and topology
//      ('Prune' is left off: with no error cap it deleted the whole raw mesh once simplify was stuck at the seams.)
//   3. write a GLB: positions, smooth normals, UVs, and one material like clean.py's output: the base colour
//      shrunk to 512 px (PNG, shrunk by Blender in shrink_tex.py, as clean.py's is PNG), metallic 0, roughness 1.
//      TRELLIS's metallic-roughness picture is dropped (clean.py drops it too).
import { mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { Document, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptSimplifier } from 'meshoptimizer';
import { compact, sloppyTo } from './mbin.mjs';

const [mode, rawPath, ...rest] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);

function onePrimitive(doc) {
	const prims = doc.getRoot().listMeshes().flatMap((m) => m.listPrimitives());
	if (prims.length !== 1) throw new Error(`expected one primitive, got ${prims.length}`);
	const nodes = doc.getRoot().listNodes().filter((n) => n.getMesh());
	const m = nodes[0].getWorldMatrix();
	const identity = m.every((v, i) => Math.abs(v - (i % 5 === 0 ? 1 : 0)) < 1e-9);
	if (!identity) throw new Error('raw node has a transform; not handled');
	return prims[0];
}

if (mode === 'extract') {
	const doc = await io.read(rawPath);
	const tex = onePrimitive(doc).getMaterial()?.getBaseColorTexture();
	if (!tex) { console.log('EXTRACT none (no base colour picture: vertex colours)'); process.exit(0); }
	writeFileSync(rest[0], tex.getImage());
	console.log(`EXTRACT ${tex.getMimeType()} ${tex.getSize()} -> ${rest[0]}`);
	process.exit(0);
}

const [texPath, outDir, ...ts] = rest;
const targets = ts.map(Number);
mkdirSync(outDir, { recursive: true });
await MeshoptSimplifier.ready;

const tRead0 = performance.now();
const doc = await io.read(rawPath);
const prim = onePrimitive(doc);
const P = prim.getAttribute('POSITION').getArray();
// what rides on each vertex: the UVs (a TRELLIS mesh, with its picture) or, with no picture, the vertex colours
const COLOURS = !prim.getAttribute('TEXCOORD_0') && !!prim.getAttribute('COLOR_0');
const CARRY = COLOURS ? 'COLOR_0' : 'TEXCOORD_0';
const UV = prim.getAttribute(CARRY).getArray();
const K = prim.getAttribute(CARRY).getElementSize();
if (!(UV instanceof Float32Array)) throw new Error(`${CARRY} is not float`);
const I = prim.getIndices().getArray();
const readSeconds = (performance.now() - tRead0) / 1000;

// 1. weld on position + UV, exactly equal bits
const tWeld0 = performance.now();
const nv0 = P.length / 3;
const pBits = new Uint32Array(P.buffer, P.byteOffset, P.length);
const uvBits = new Uint32Array(UV.buffer, UV.byteOffset, UV.length);
const key = new Map();
const remap = new Uint32Array(nv0);
const wp = [], wuv = [];
for (let v = 0; v < nv0; v++) {
	let k = `${pBits[v * 3]},${pBits[v * 3 + 1]},${pBits[v * 3 + 2]}`;
	for (let c = 0; c < K; c++) k += ',' + uvBits[v * K + c];
	let r = key.get(k);
	if (r === undefined) {
		r = wp.length / 3;
		key.set(k, r);
		wp.push(P[v * 3], P[v * 3 + 1], P[v * 3 + 2]);
		for (let c = 0; c < K; c++) wuv.push(UV[v * K + c]);
	}
	remap[v] = r;
}
const pos = new Float32Array(wp), uv = new Float32Array(wuv);
let idx = new Uint32Array(I.length);
let kept = 0;
for (let t = 0; t < I.length; t += 3) {   // drop triangles the weld made degenerate
	const a = remap[I[t]], b = remap[I[t + 1]], c = remap[I[t + 2]];
	if (a === b || b === c || a === c) continue;
	idx[kept++] = a; idx[kept++] = b; idx[kept++] = c;
}
idx = idx.slice(0, kept);
const weldSeconds = (performance.now() - tWeld0) / 1000;
// how many distinct positions (a vertex split only by its UV is a seam vertex)
const posOnly = new Set();
for (let v = 0; v < pos.length / 3; v++) posOnly.add(`${pos[v * 3]},${pos[v * 3 + 1]},${pos[v * 3 + 2]}`);
const weldInfo = { raw_vertices: nv0, welded_vertices: pos.length / 3, distinct_positions: posOnly.size,
	seam_vertex_share: +(1 - posOnly.size / (pos.length / 3)).toFixed(4), triangles: idx.length / 3 };
console.log('WELD ' + JSON.stringify(weldInfo));

const texBytes = COLOURS ? null : new Uint8Array(readFileSync(texPath));
MeshoptSimplifier.simplify(idx.slice(0, 3000), pos, 3, 300, 1.0, []);   // warm the wasm up

function smoothNormals(p, ix) {
	// area-weighted, shared by every vertex at the same position (so UV seams do not show as shading seams)
	const n = p.length / 3;
	const group = new Uint32Array(n);
	const seen = new Map();
	for (let v = 0; v < n; v++) {
		const k = `${p[v * 3]},${p[v * 3 + 1]},${p[v * 3 + 2]}`;
		let g = seen.get(k);
		if (g === undefined) { g = seen.size; seen.set(k, g); }
		group[v] = g;
	}
	const acc = new Float64Array(seen.size * 3);
	for (let t = 0; t < ix.length; t += 3) {
		const a = ix[t] * 3, b = ix[t + 1] * 3, c = ix[t + 2] * 3;
		const ux = p[b] - p[a], uy = p[b + 1] - p[a + 1], uz = p[b + 2] - p[a + 2];
		const vx = p[c] - p[a], vy = p[c + 1] - p[a + 1], vz = p[c + 2] - p[a + 2];
		const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
		for (const v of [ix[t], ix[t + 1], ix[t + 2]]) {
			const g = group[v] * 3;
			acc[g] += nx; acc[g + 1] += ny; acc[g + 2] += nz;
		}
	}
	const out = new Float32Array(n * 3);
	for (let v = 0; v < n; v++) {
		const g = group[v] * 3;
		const l = Math.hypot(acc[g], acc[g + 1], acc[g + 2]) || 1;
		out[v * 3] = acc[g] / l; out[v * 3 + 1] = acc[g + 1] / l; out[v * 3 + 2] = acc[g + 2] / l;
	}
	return out;
}

async function writeGlb(path, p, n, t, ix) {
	const d = new Document();
	const buf = d.createBuffer();
	const nv = p.length / 3;
	const prim = d.createPrimitive()
		.setAttribute('POSITION', d.createAccessor().setType('VEC3').setArray(p).setBuffer(buf))
		.setAttribute('NORMAL', d.createAccessor().setType('VEC3').setArray(n).setBuffer(buf))
		.setAttribute(CARRY, d.createAccessor().setType(K === 2 ? 'VEC2' : K === 3 ? 'VEC3' : 'VEC4').setArray(t).setBuffer(buf))
		.setIndices(d.createAccessor().setType('SCALAR').setArray(nv < 65536 ? new Uint16Array(ix) : ix).setBuffer(buf));
	const mat = d.createMaterial('piece').setMetallicFactor(0).setRoughnessFactor(1);
	if (!COLOURS) mat.setBaseColorTexture(d.createTexture('piece').setImage(texBytes).setMimeType('image/png'));
	prim.setMaterial(mat);
	const mesh = d.createMesh('piece').addPrimitive(prim);
	d.createScene().addChild(d.createNode('piece').setMesh(mesh));
	await new NodeIO().write(path, d);
}

const variants = {
	mo: (t) => MeshoptSimplifier.simplify(idx, pos, 3, t * 3, 1.0, []),
	moperm: (t) => MeshoptSimplifier.simplify(idx, pos, 3, t * 3, 1.0, ['Permissive']),
	sloppy: (t) => sloppyTo(MeshoptSimplifier, idx, pos, t),
};
for (const [name, run] of Object.entries(variants)) {
	for (const t of targets) {
		const t0 = performance.now();
		const [out, err] = run(t);
		const simplifySeconds = (performance.now() - t0) / 1000;
		const t1 = performance.now();
		const c = compact(out, pos, [[uv, K]]);
		const normals = smoothNormals(c.pos, c.idx);
		const file = join(outDir, `${name}-${t}.glb`);
		await writeGlb(file, c.pos, normals, c.extra[0], c.idx);
		const writeSeconds = (performance.now() - t1) / 1000;
		const tris = c.idx.length / 3;
		const rec = { method: name, target: t, ok: tris > 0, triangles: tris, vertices: c.pos.length / 3,
			reached: tris <= t * 1.05, reported_error: +err.toFixed(5), bytes: statSync(file).size,
			seconds: { read_glb: +readSeconds.toFixed(3), weld: +weldSeconds.toFixed(3), simplify: +simplifySeconds.toFixed(4),
				normals_and_write: +writeSeconds.toFixed(3) }, weld: weldInfo };
		writeFileSync(join(outDir, `${name}-${t}.json`), JSON.stringify(rec, null, 2));
		console.log('MORAW ' + JSON.stringify({ ...rec, weld: undefined }));
	}
}
