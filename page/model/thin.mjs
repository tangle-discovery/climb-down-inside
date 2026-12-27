// node page/model/thin.mjs in.bin out.bin: takes triangles away where nobody would miss them (meshoptimizer: error in metres, directions and finishes kept)
import fs from 'node:fs'; import { MeshoptSimplifier as M } from 'meshoptimizer';
await M.ready; M.useExperimentalFeatures = true; const b = fs.readFileSync(process.argv[2]), hl = b.readUInt32LE(0), jobs = JSON.parse(b.subarray(4, 4 + hl)), at = 4 + hl, out = [];
const f32 = (o, n) => new Float32Array(b.buffer.slice(b.byteOffset + at + o, b.byteOffset + at + o + n * 4)), u32 = (o, n) => new Uint32Array(b.buffer.slice(b.byteOffset + at + o, b.byteOffset + at + o + n * 4));
const head = []; let off = 0;
for (const j of jobs) { const P = f32(j.p, j.n * 3), A = f32(j.a, j.n * 4), I = u32(j.i, j.t * 3); const [r, e] = M.simplifyWithAttributes(I, P, 3, A, 4, [j.w, j.w, j.w, 10], null, Math.max(3, Math.floor(j.want) * 3), j.err, ['ErrorAbsolute', 'Prune']); head.push([off, r.length / 3, e]); off += r.byteLength; out.push(Buffer.from(r.buffer, r.byteOffset, r.byteLength)); }
const h = Buffer.from(JSON.stringify(head)), l = Buffer.alloc(4); l.writeUInt32LE(h.length); fs.writeFileSync(process.argv[3], Buffer.concat([l, h, ...out]));
