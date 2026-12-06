// How much of its picture a GLB uses: the summed area of its triangles in UV space (islands do not overlap in a
// fresh unwrap), as a share of the unit square. Prints one JSON line per file.
//   node uvcover.mjs A.glb [B.glb ...]
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';

const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
for (const path of process.argv.slice(2)) {
	const doc = await io.read(path);
	let area = 0;
	for (const mesh of doc.getRoot().listMeshes()) {
		for (const prim of mesh.listPrimitives()) {
			const uv = prim.getAttribute('TEXCOORD_0');
			if (!uv) continue;
			const T = uv.getArray();
			const I = prim.getIndices().getArray();
			for (let t = 0; t < I.length; t += 3) {
				const a = I[t] * 2, b = I[t + 1] * 2, c = I[t + 2] * 2;
				area += Math.abs((T[b] - T[a]) * (T[c + 1] - T[a + 1]) - (T[c] - T[a]) * (T[b + 1] - T[a + 1])) / 2;
			}
		}
	}
	console.log(JSON.stringify({ path, uv_used_pct: +(area * 100).toFixed(2) }));
}
