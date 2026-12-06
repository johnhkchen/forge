// mbin: the mesh file the Blender and Node sides hand each other (format in bl_common.py).
import { readFileSync, writeFileSync } from 'node:fs';

export function readMbin(path) {
	const buf = readFileSync(path);
	if (buf.toString('latin1', 0, 4) !== 'MBIN') throw new Error(`not an mbin: ${path}`);
	const hlen = buf.readUInt32LE(4);
	const head = JSON.parse(buf.toString('utf8', 8, 8 + hlen));
	let off = 8 + hlen;
	off += (4 - (off % 4)) % 4;
	const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
	const pos = new Float32Array(ab, off, head.nv * 3).slice();
	off += head.nv * 12;
	const sizes = new Uint32Array(ab, off, head.nf).slice();
	off += head.nf * 4;
	const loops = new Uint32Array(ab, off, head.nl).slice();
	return { pos, sizes, loops };
}

export function writeMbin(path, pos, sizes, loops) {
	let head = Buffer.from(JSON.stringify({ nv: pos.length / 3, nf: sizes.length, nl: loops.length }));
	const pad = (4 - ((8 + head.length) % 4)) % 4;
	head = Buffer.concat([head, Buffer.from(' '.repeat(pad))]);
	const pre = Buffer.alloc(8);
	pre.write('MBIN', 0, 'latin1');
	pre.writeUInt32LE(head.length, 4);
	writeFileSync(path, Buffer.concat([pre, head, Buffer.from(pos.buffer, pos.byteOffset, pos.byteLength),
		Buffer.from(sizes.buffer, sizes.byteOffset, sizes.byteLength), Buffer.from(loops.buffer, loops.byteOffset, loops.byteLength)]));
}

// polygons -> triangle index list (fan; the skin is quads from the voxel remesh)
export function triangulate(sizes, loops) {
	let n = 0;
	for (const s of sizes) n += s - 2;
	const out = new Uint32Array(n * 3);
	let o = 0, l = 0;
	for (const s of sizes) {
		for (let k = 1; k < s - 1; k++) {
			out[o++] = loops[l]; out[o++] = loops[l + k]; out[o++] = loops[l + k + 1];
		}
		l += s;
	}
	return out;
}

// keep only the vertices an index buffer uses; returns { pos, idx } (and the remap for other attributes)
export function compact(idx, pos, extra = []) {
	const remap = new Int32Array(pos.length / 3).fill(-1);
	let nv = 0;
	const out = new Uint32Array(idx.length);
	for (let i = 0; i < idx.length; i++) {
		const v = idx[i];
		if (remap[v] < 0) remap[v] = nv++;
		out[i] = remap[v];
	}
	const p = new Float32Array(nv * 3);
	const ex = extra.map(([arr, k]) => [arr, k, new Float32Array(nv * k)]);
	for (let v = 0; v < remap.length; v++) {
		const r = remap[v];
		if (r < 0) continue;
		p[r * 3] = pos[v * 3]; p[r * 3 + 1] = pos[v * 3 + 1]; p[r * 3 + 2] = pos[v * 3 + 2];
		for (const [arr, k, dst] of ex) for (let c = 0; c < k; c++) dst[r * k + c] = arr[v * k + c];
	}
	return { pos: p, idx: out, extra: ex.map((e) => e[2]) };
}

// simplifySloppy lands well short of the count asked for (it snaps to a grid), so ask again, scaled by how far
// off it was, up to 8 times, keeping the closest result at or under target * 1.05. Times include the retries.
export function sloppyTo(Simplifier, idx, pos, target) {
	let ask = target * 3, best = null;
	for (let i = 0; i < 8; i++) {
		const [out, err] = Simplifier.simplifySloppy(idx, pos, 3, null, Math.min(ask - (ask % 3), idx.length), 1.0);
		const got = out.length / 3;
		if (got <= target * 1.05 && (!best || got > best[0].length / 3)) best = [out, err];
		if (got >= target * 0.97 && got <= target * 1.05) break;
		ask = Math.round(ask * Math.min(4, Math.max(0.5, target / Math.max(1, got))) * (got > target ? 0.98 : 1.0));
	}
	return best || Simplifier.simplifySloppy(idx, pos, 3, null, target * 3, 1.0);
}
