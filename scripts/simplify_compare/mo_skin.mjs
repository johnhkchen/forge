// Comparison A, meshoptimizer on clean.py's prepared skin (the same input QuadriFlow and Decimate get).
//
//   node scripts/simplify_compare/mo_skin.mjs SKIN.mbin OUTDIR T [T ...]
//
// Variants (each from the full skin, target_error 1.0 = no error cap, so it goes as far as it can toward T):
//   mo        simplify, no flags
//   moreg     simplify, ['Regularize'] (more even triangles, a little less faithful)
//   sloppy    simplifySloppy, re-asked until it lands near T (it undershoots); ignores topology, can merge parts
// ('Prune' is left off: with no error cap it deletes whole parts once simplify is stuck, all of a raw TRELLIS mesh.)
// Writes OUTDIR/<variant>-<T>.mbin and .json (time of the simplify call alone, triangles reached, reported error).
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { MeshoptSimplifier } from 'meshoptimizer';
import { compact, readMbin, sloppyTo, triangulate, writeMbin } from './mbin.mjs';

const [skinPath, outDir, ...ts] = process.argv.slice(2);
const targets = ts.map(Number);
await MeshoptSimplifier.ready;
mkdirSync(outDir, { recursive: true });

const { pos, sizes, loops } = readMbin(skinPath);
const idx = triangulate(sizes, loops);
// warm the wasm up once so the first timed call is not paying for it
MeshoptSimplifier.simplify(idx.slice(0, 3000), pos, 3, 300, 1.0, []);

const variants = {
	mo: (t) => MeshoptSimplifier.simplify(idx, pos, 3, t * 3, 1.0, []),
	moreg: (t) => MeshoptSimplifier.simplify(idx, pos, 3, t * 3, 1.0, ['Regularize']),
	sloppy: (t) => sloppyTo(MeshoptSimplifier, idx, pos, t),
};
for (const [name, run] of Object.entries(variants)) {
	for (const t of targets) {
		const t0 = performance.now();
		const [out, err] = run(t);
		const seconds = (performance.now() - t0) / 1000;
		const c = compact(out, pos);
		const tris = c.idx.length / 3;
		writeMbin(join(outDir, `${name}-${t}.mbin`), c.pos, new Uint32Array(tris).fill(3), c.idx);
		const rec = { method: name, target: t, ok: tris > 0, seconds: +seconds.toFixed(4), start_triangles: idx.length / 3,
			triangles: tris, faces: tris, reported_error: +err.toFixed(5) };
		writeFileSync(join(outDir, `${name}-${t}.json`), JSON.stringify(rec, null, 2));
		console.log('MO ' + JSON.stringify(rec));
	}
}
