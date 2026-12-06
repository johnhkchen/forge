// GLBs for the comparison page (evidence/simplify/models/), all in the raw mesh's own frame, browser-loadable.
//
//   node models.mjs mbin2glb IN.mbin OUT.glb          positions + smooth normals; polygons fanned into triangles
//   node models.mjs glb2mbin IN.glb OUT.mbin          a GLB's triangles (welded by position) as an mbin, Z-up
//   node models.mjs shift IN.glb OUT.glb DX DY DZ     a copy with the root node moved by (DX, DY, DZ), given in
//                                                     Blender's Z-up frame (clean.py moves its result to the floor;
//                                                     this puts it back where the raw mesh is). Mesh bytes unchanged.
import { NodeIO, Document } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { readMbin, triangulate, compact } from './mbin.mjs';

const [mode, src, dst, ...rest] = process.argv.slice(2);

function smoothNormals(p, ix) {
	const n = p.length / 3, acc = new Float64Array(n * 3);
	for (let t = 0; t < ix.length; t += 3) {
		const a = ix[t] * 3, b = ix[t + 1] * 3, c = ix[t + 2] * 3;
		const ux = p[b] - p[a], uy = p[b + 1] - p[a + 1], uz = p[b + 2] - p[a + 2];
		const vx = p[c] - p[a], vy = p[c + 1] - p[a + 1], vz = p[c + 2] - p[a + 2];
		const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
		for (const v of [a, b, c]) { acc[v] += nx; acc[v + 1] += ny; acc[v + 2] += nz; }
	}
	const out = new Float32Array(n * 3);
	for (let v = 0; v < n; v++) {
		const l = Math.hypot(acc[v * 3], acc[v * 3 + 1], acc[v * 3 + 2]) || 1;
		for (let c = 0; c < 3; c++) out[v * 3 + c] = acc[v * 3 + c] / l;
	}
	return out;
}

if (mode === 'mbin2glb') {
	const m = readMbin(src);
	const c = compact(triangulate(m.sizes, m.loops), m.pos);
	// Blender Z-up -> glTF Y-up: (x, y, z) -> (x, z, -y)
	const p = new Float32Array(c.pos.length);
	for (let v = 0; v < p.length; v += 3) { p[v] = c.pos[v]; p[v + 1] = c.pos[v + 2]; p[v + 2] = -c.pos[v + 1]; }
	const d = new Document();
	const buf = d.createBuffer();
	const nv = p.length / 3;
	const prim = d.createPrimitive()
		.setAttribute('POSITION', d.createAccessor().setType('VEC3').setArray(p).setBuffer(buf))
		.setAttribute('NORMAL', d.createAccessor().setType('VEC3').setArray(smoothNormals(p, c.idx)).setBuffer(buf))
		.setIndices(d.createAccessor().setType('SCALAR').setArray(nv < 65536 ? new Uint16Array(c.idx) : c.idx).setBuffer(buf))
		.setMaterial(d.createMaterial('clay').setBaseColorFactor([0.78, 0.74, 0.68, 1]).setMetallicFactor(0).setRoughnessFactor(0.8));
	d.createScene().addChild(d.createNode('mesh').setMesh(d.createMesh('mesh').addPrimitive(prim)));
	await new NodeIO().write(dst, d);
} else if (mode === 'glb2mbin') {
	// every triangle of a GLB (Y-up) as an mbin (Blender's Z-up), vertices welded by exact position
	const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
	const doc = await io.read(src);
	const key = new Map(), pos = [], idx = [];
	for (const node of doc.getRoot().listNodes()) {
		const mesh = node.getMesh();
		if (!mesh) continue;
		const m = node.getWorldMatrix();
		for (const prim of mesh.listPrimitives()) {
			const P = prim.getAttribute('POSITION').getArray();
			const I = prim.getIndices() ? prim.getIndices().getArray() : Uint32Array.from({ length: P.length / 3 }, (_, i) => i);
			const local = new Uint32Array(P.length / 3);
			for (let v = 0; v < P.length / 3; v++) {
				const x = P[v * 3], y = P[v * 3 + 1], z = P[v * 3 + 2];
				const wx = m[0] * x + m[4] * y + m[8] * z + m[12], wy = m[1] * x + m[5] * y + m[9] * z + m[13], wz = m[2] * x + m[6] * y + m[10] * z + m[14];
				const k = `${Math.fround(wx)},${Math.fround(wy)},${Math.fround(wz)}`;
				let r = key.get(k);
				if (r === undefined) { r = pos.length / 3; key.set(k, r); pos.push(wx, -wz, wy); }
				local[v] = r;
			}
			for (let t = 0; t < I.length; t += 3) {
				const a = local[I[t]], b = local[I[t + 1]], c = local[I[t + 2]];
				if (a !== b && b !== c && a !== c) idx.push(a, b, c);
			}
		}
	}
	const { writeMbin } = await import('./mbin.mjs');
	writeMbin(dst, new Float32Array(pos), new Uint32Array(idx.length / 3).fill(3), new Uint32Array(idx));
} else if (mode === 'shift') {
	const [dx, dy, dz] = rest.map(Number);
	const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
	const doc = await io.read(src);
	for (const scene of doc.getRoot().listScenes()) {
		for (const node of scene.listChildren()) {
			const t = node.getTranslation();
			node.setTranslation([t[0] + dx, t[1] + dz, t[2] - dy]);
		}
	}
	await io.write(dst, doc);
} else {
	throw new Error('mode?');
}
