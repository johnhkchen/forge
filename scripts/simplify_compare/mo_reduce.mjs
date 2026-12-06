// One meshoptimizer reduction, for clean.py --reducer meshopt|meshopt-regularize.
//
//   node scripts/simplify_compare/mo_reduce.mjs IN.mbin OUT.mbin TARGET_TRIANGLES [regularize]
//
// simplify with no error cap (target_error 1.0), flags [] or ['Regularize'], unused vertices dropped.
// Prints one line: MOREDUCE {"triangles":..,"seconds":..,"error":..} (seconds = the simplify call alone).
import { MeshoptSimplifier } from 'meshoptimizer';
import { compact, readMbin, triangulate, writeMbin } from './mbin.mjs';

const [src, dst, target, mode] = process.argv.slice(2);
await MeshoptSimplifier.ready;
const { pos, sizes, loops } = readMbin(src);
const idx = triangulate(sizes, loops);
const t0 = performance.now();
const [out, err] = MeshoptSimplifier.simplify(idx, pos, 3, Number(target) * 3, 1.0, mode === 'regularize' ? ['Regularize'] : []);
const seconds = (performance.now() - t0) / 1000;
const c = compact(out, pos);
const tris = c.idx.length / 3;
writeMbin(dst, c.pos, new Uint32Array(tris).fill(3), c.idx);
console.log('MOREDUCE ' + JSON.stringify({ triangles: tris, seconds: +seconds.toFixed(4), error: +err.toFixed(5) }));
