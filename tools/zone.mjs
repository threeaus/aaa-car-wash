// 内饰判定点分区：把前后备箱编成独立区域(4)，并按伸手距离、分区、车壳遮挡重算每个站位够得着的点
// 用法: node tools/zone.mjs <原 iprobe.bin> <int.bin> <px.bin(车壳)> <输出 iprobe.bin> <车型>
import fs from 'node:fs';
import { BVH } from '../game/core/bvh.js';
const [, , src, geo, shellF, out, car] = process.argv;
const T = [0, Uint16Array, Int16Array, Uint32Array];
const open = (f) => { const b = fs.readFileSync(f), buf = b.buffer.slice(b.byteOffset, b.byteOffset + b.length), n = new DataView(buf).getUint32(0, true); return { buf, n, h: JSON.parse(Buffer.from(buf, 4, n).toString()), arr(i) { const [t, o, l] = this.h.buf[i]; return new T[t](buf, 4 + n + o, l); } }; };
const meshes = (f, want) => { const k = open(f), G = {}; for (const m of k.h.meshes) { if (want && !want(m)) continue; (G[m.group] = G[m.group] || []).push({ pos: k.arr(m.a.p[0]), idx: k.arr(m.a.i[0]), scl: m.scl, org: m.org }); } const o = {}; for (const g in G) o[g] = G[g].map((m) => new BVH(m)); return o; };
const I = meshes(geo), S = meshes(shellF), cast = (L, o, d, far) => { let b = null; for (const q of L || []) { const h = q.cast(o, d, b ? b.t : far); if (h) b = h; } return b; };
const p = open(src), h = p.h, A = h.buf.map((_, i) => p.arr(i)), c = h.n, s = h.scl / 65535, st = h.st;
// 前排够得到 1.7 米；坐到后排，手伸不到仪表台
const rear = (q) => q.group !== 'trunk' && /^(rear|back|rdoor|footR)/.test(q.id); for (const q of st) { q.r = q.group === 'trunk' ? 2.2 : rear(q) ? 1.5 : 1.7; q.zm = rear(q) ? (car === 'suv' ? -0.05 : 0.10) : 9; }
const before = st.map(() => 0), after = st.map(() => 0); let bay = 0, orphan = 0, blocked = 0;
for (let i = 0; i < c; i++) {
  const P = [0, 1, 2].map((k) => A[0][i * 4 + k] * s + h.org[k]), N = [0, 1, 2].map((k) => A[1][i * 4 + k] / 32767); let g = A[0][i * 4 + 3], M = A[3][i];
  if (g === 1) { const o = P.map((x, k) => x + N[k] * 0.012), d = N.map((x) => -x), a = cast([...(I.cabin || []), ...(I.doorRL || [])], o, d, 0.05), b = cast(I.bay, o, d, 0.05); if (b && (!a || b.t < a.t)) { g = 4; bay++; } }
  const M0 = M; for (let j = 0; j < st.length; j++) { if (!((M >>> j) & 1)) continue; before[j]++; const q = st[j], tr = q.group === 'trunk'; let ok = tr ? g > 2 : g < 3;
    if (ok && (g === 1 || g === 4)) { const v = P.map((x, k) => x - q.p[k]), l = Math.hypot(...v), d = v.map((x) => x / l); ok = l <= q.r && P[2] <= q.zm && !(g === 1 && l > 1.1 && Math.abs(N[0] * d[0] + N[1] * d[1] + N[2] * d[2]) < 0.16); if (ok && tr) { const w = cast(S.body, q.p, d, l); if (w && w.t < l - 0.07) { ok = false; blocked++; } } }
    if (ok) after[j]++; else M &= ~(1 << j); }
  if (M0 && !M) orphan++; A[0][i * 4 + 3] = g; A[3][i] = M >>> 0;
}
// 头部变长了：重写时把头补齐到 4 字节
let js = Buffer.from(JSON.stringify(h)); while ((js.length + 4) % 4) js = Buffer.concat([js, Buffer.from(' ')]); const head = Buffer.alloc(4); head.writeUInt32LE(js.length); fs.writeFileSync(out, Buffer.concat([head, js, Buffer.from(p.buf, 4 + p.n)]));
console.log(car, 'n', c, '备箱点', bay, '不再判定', orphan, '被车壳挡住', blocked); console.log(st.map((q, i) => `${q.id}${q.opt ? '*' : ''} ${before[i]}→${after[i]}`).join('  '));
