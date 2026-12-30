import fs from 'fs';import { octEnc, codeMesh, Dec } from '../src/codec.js';import { Enc } from './enc.mjs';
export function readBin(f) { const b = fs.readFileSync(f), n = b.readUInt32LE(0), h = JSON.parse(b.slice(4, 4 + n)), base = 4 + n, T = [0, Uint16Array, Int16Array, Uint32Array], ab = b.buffer.slice(b.byteOffset, b.byteOffset + b.length); return { h, arr: (i) => { const [t, o, l] = h.buf[i]; return new T[t](ab, base + o, l); } }; }
export const rq = (m, a) => Math.round(a / 65535 * m);
// 量化、按位置焊接、去掉退化三角
export function prep(o, { pb, nb, ub, qb = 12 }) {
  const { P, N, U, A, I, K = 0 } = o, PM = (1 << pb) - 1, UM = (1 << ub) - 1, NM = (1 << nb) - 1, n = P.length / 4, has = !!N, pid = new Map(), vid = new Map(), X = [], vp = [], n2 = [], u2 = [], q2 = [], rm = new Uint32Array(n), e = [0, 0];
  for (let i = 0; i < n; i++) { const x = rq(PM, P[i * 4]), y = rq(PM, P[i * 4 + 1]), z = rq(PM, P[i * 4 + 2]); let k = (x * 65536 + y) * 65536 + z, p = pid.get(k); if (p === undefined) { p = X.length / 3; pid.set(k, p); X.push(x, y, z); }
    let key = p + '', a = [], q = []; if (has) { octEnc(N[i * 4], N[i * 4 + 1], N[i * 4 + 2], NM, e); a = [e[0], e[1], rq(UM, U[i * 2]), rq(UM, U[i * 2 + 1])]; key += ',' + a; } for (let j = 0; j < K; j++) q.push(Math.round(A[i * K + j] / (1 << (16 - qb)))); if (K) key += ',' + q; let v = vid.get(key); if (v === undefined) { v = vp.length; vid.set(key, v); vp.push(p); if (has) { n2.push(a[0], a[1]); u2.push(a[2], a[3]); } q2.push(...q); } rm[i] = v; }
  const T = []; for (let i = 0; i < I.length; i += 3) { const a = rm[I[i]], b = rm[I[i + 1]], c = rm[I[i + 2]]; if (vp[a] !== vp[b] && vp[b] !== vp[c] && vp[a] !== vp[c]) T.push(a, b, c); }
  // 只留用到的
  const mv = new Int32Array(vp.length).fill(-1), mp = new Int32Array(X.length / 3).fill(-1), S = { I: new Uint32Array(T.length), vp: [], X: [], N: [], U: [], Q: [], rev: [] };
  T.forEach((v, i) => { if (mv[v] < 0) { mv[v] = S.vp.length; let p = vp[v]; if (mp[p] < 0) { mp[p] = S.X.length / 3; S.X.push(X[p * 3], X[p * 3 + 1], X[p * 3 + 2]); } S.vp.push(mp[p]); if (has) { S.N.push(n2[v * 2], n2[v * 2 + 1]); S.U.push(u2[v * 2], u2[v * 2 + 1]); } for (let j = 0; j < K; j++) S.Q.push(q2[v * K + j]); } S.I[i] = mv[v]; });
  return { S, d: { nt: T.length / 3, np: S.X.length / 3, nv: S.vp.length, nb: has ? nb : 0, K } };
}
export function meshIn(R, m) { const g = (k) => (m.a[k] ? R.arr(m.a[k][0]) : null), P = g('p'), n = P.length / 4, q = g('q'), e = g('e'), K = (q ? 4 : 0) + (e ? 2 : 0), A = K ? new Int16Array(n * K) : null; if (K) for (let i = 0; i < n; i++) { let j = 0; if (q) for (let k = 0; k < 4; k++) A[i * K + j++] = q[i * 4 + k]; if (e) for (let k = 0; k < 2; k++) A[i * K + j++] = e[i * 2 + k]; } return { P, N: g('n'), U: g('u'), A, K, I: g('i') }; }
export function encMesh(io, r) { return codeMesh(io, r.d, r.S); }
