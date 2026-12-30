import { Mod, Res } from './codec.js';
// 音效解码：MDCT 频谱，分频段记能量；中低频逐根编码，高频只记能量、用噪声补（这些声音本来就是水声、摩擦声）
export const bandsOf = (M, rate) => { const E = [0], hz = rate / 2 / M; let f = 0; while (E[E.length - 1] < M) { f += Math.max(4 * hz, 110 + f * 0.16); const k = Math.min(M, Math.max(E[E.length - 1] + 4, Math.round(f / hz))); E.push(M - k < 4 ? M : k); if (k >= M) break; } E[E.length - 1] = M; return E; };
export const stepOf = (hz) => (hz < 6000 ? 0.85 : hz < 10000 ? 1.7 : 0);
export function dct4(M) { // 长度 M（2 的幂）的 DCT-IV，自身即逆变换
  const H = M / 2, c = new Float64Array(H), s = new Float64Array(H), re = new Float64Array(H), im = new Float64Array(H), wr = new Float64Array(H), wi = new Float64Array(H), rv = new Uint16Array(H); let b = 0; while (1 << b < H) b++;
  for (let i = 0; i < H; i++) { const a = -Math.PI * (4 * i + 0.5) / (4 * M); // 4n+1 与 4k 两段相位平分到前后两次旋转
    c[i] = Math.cos(a); s[i] = Math.sin(a); wr[i] = Math.cos(-2 * Math.PI * i / H); wi[i] = Math.sin(-2 * Math.PI * i / H); let r = 0; for (let k = 0; k < b; k++) r |= ((i >> k) & 1) << (b - 1 - k); rv[i] = r; }
  return (X, Y) => { for (let i = 0; i < H; i++) { const a = X[2 * i], q = X[M - 1 - 2 * i], j = rv[i]; re[j] = a * c[i] - q * s[i]; im[j] = a * s[i] + q * c[i]; }
    for (let n = 2; n <= H; n *= 2) { const h = n / 2, st = H / n; for (let i = 0; i < H; i += n) for (let k = 0; k < h; k++) { const p = i + k, q = p + h, x = re[q] * wr[k * st] - im[q] * wi[k * st], y = re[q] * wi[k * st] + im[q] * wr[k * st]; re[q] = re[p] - x; im[q] = im[p] - y; re[p] += x; im[p] += y; } }
    for (let i = 0; i < H; i++) { Y[2 * i] = re[i] * c[i] - im[i] * s[i]; Y[M - 1 - 2 * i] = -(re[i] * s[i] + im[i] * c[i]); } };
}
export const winOf = (M) => { const w = new Float64Array(2 * M); for (let i = 0; i < 2 * M; i++) w[i] = Math.sin(Math.PI * (i + 0.5) / (2 * M)); return w; };
// 频谱的熵编码，两侧共用。S = { L 能量级, Q 量化值 }
export function specs(io, nf, M, E, rate, S, each) {
  const B = E.length - 1, L = new Int16Array(B), Q = new Int32Array(M), rL = new Res(3 * 3), rQ = new Res(12), P = new Int32Array(M + 2), enc = io.enc, hz = rate / 2 / M;
  for (let f = 0; f < nf; f++) {
    for (let b = 0; b < B; b++) { const c = (f ? 0 : 3) + (b < 6 ? 0 : b < 14 ? 1 : 2), q = f ? L[b] : b ? L[b - 1] : 0; L[b] = q + rL.code(io, c, enc ? S.L[f * B + b] - q : 0); }
    for (let b = 0; b < B; b++) { const st = stepOf(E[b] * hz); for (let k = E[b]; k < E[b + 1]; k++) { if (!st || L[b] <= -40) { Q[k] = 0; P[k] = 0; continue; } const m = (k ? Math.abs(Q[k - 1]) * 2 : 0) + (k > 1 ? Math.abs(Q[k - 2]) : 0) + P[k] + P[k + 1], c = (st > 1 ? 6 : 0) + (m < 1 ? 0 : m < 2 ? 1 : m < 4 ? 2 : m < 6 ? 3 : m < 9 ? 4 : 5); Q[k] = rQ.code(io, c, enc ? S.Q[f * M + k] : 0); } }
    for (let k = 0; k < M; k++) P[k] = Math.abs(Q[k]); each && each(f, L, Q);
  }
}
export function* soundGen(io, d) { // d = [采样率, 块长, 块数, 样本数]
  const [rate, M, nf, n] = d, E = bandsOf(M, rate), T = dct4(M), w = winOf(M), o = new Float32Array((nf + 1) * M), X = new Float64Array(M), Y = new Float64Array(M), hz = rate / 2 / M; let sd = 12345;
  const rnd = () => { sd = (Math.imul(sd, 1103515245) + 12345) | 0; return sd / 2147483648; }, G = [];
  specs(io, nf, M, E, rate, null, (f, L, Q) => G.push([L.slice(), Q.slice()]));
  for (let f = 0; f < nf; f++) {
    const [L, Q] = G[f]; G[f] = null; for (let b = 0; b < E.length - 1; b++) { const r = L[b] <= -40 ? 0 : Math.pow(2, L[b] / 2), st = stepOf(E[b] * hz); let z = 1.73; if (st) { let e = 0, nz = 0; for (let k = E[b]; k < E[b + 1]; k++) if (Q[k]) e += Q[k] * Q[k] * st * st; else nz++; z = nz ? 1.73 * Math.min(st * 0.29, Math.sqrt(Math.max(0, E[b + 1] - E[b] - e) / nz)) : 0; } for (let k = E[b]; k < E[b + 1]; k++) X[k] = Q[k] ? Q[k] * st * r : z * r * rnd(); }
    T(X, Y); const g = 2 / M, h = M / 2, p = f * M; for (let i = 0; i < 2 * M; i++) { const m = i + h; o[p + i] += w[i] * g * (m < M ? Y[m] : m < 2 * M ? -Y[2 * M - 1 - m] : -Y[m - 2 * M]); } if ((f & 15) === 15) yield;
  }
  return o.subarray(M, M + n);
}
