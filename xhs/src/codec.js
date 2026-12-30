// 自适应二进制算术编码。编码与解码共用同一套流程：io.bit 编码时写入 b，解码时返回读到的位
export class Dec {
  constructor(b, o = 0) { this.b = b; this.o = o + 5; this.r = 0xffffffff; this.c = ((b[o + 1] << 24) | (b[o + 2] << 16) | (b[o + 3] << 8) | b[o + 4]) >>> 0; this.enc = false; }
  bit(m, i) {
    const s = m.a, f = m.b, p = (s[i] + f[i]) >>> 5; let r = this.r, x; const bound = (r >>> 12) * p;
    if (this.c < bound) { r = bound; s[i] += (65535 - s[i]) >> 4; f[i] += (65535 - f[i]) >> 7; x = 0; } else { this.c = (this.c - bound) >>> 0; r = (r - bound) >>> 0; s[i] -= s[i] >> 4; f[i] -= f[i] >> 7; x = 1; }
    while (r < 0x1000000) { r = (r << 8) >>> 0; this.c = ((this.c << 8) | this.b[this.o++]) >>> 0; } this.r = r; return x;
  }
  raw(n) { let v = 0; while (n-- > 0) { this.r >>>= 1; let x = 0; if (this.c >= this.r) { this.c -= this.r; x = 1; } v = v * 2 + x; if (this.r < 0x1000000) { this.r = (this.r << 8) >>> 0; this.c = ((this.c << 8) | this.b[this.o++]) >>> 0; } } return v; }
}
export class Mod { constructor(n) { this.a = new Uint16Array(n).fill(32768); this.b = new Uint16Array(n).fill(32768); } }
// 有符号残差：先编位数，再编符号与高两位，低位直接写
export class Res {
  constructor(ctx) { this.t = new Mod(ctx * 32); this.s = new Mod(ctx * 20); this.m = new Mod(ctx * 80); }
  code(io, c, v) {
    let nb = 0, a = 0; if (io.enc) { a = v < 0 ? -v : v; nb = a ? 32 - Math.clz32(a) : 0; }
    let n = 1; for (let k = 4; k >= 0; k--) n = n * 2 + io.bit(this.t, c * 32 + n, (nb >> k) & 1); nb = n - 32; if (!nb) return 0;
    const neg = io.bit(this.s, c * 20 + nb, v < 0 ? 1 : 0); let x = 1, l = nb - 1; if (l > 0) { const b = io.bit(this.m, c * 80 + nb * 4, (a >> (l - 1)) & 1); x = x * 2 + b; l--; if (l > 0) { x = x * 2 + io.bit(this.m, c * 80 + nb * 4 + 1 + b, (a >> (l - 1)) & 1); l--; } }
    if (l > 0) x = x * Math.pow(2, l) + io.raw(l, a & ((1 << l) - 1)); return neg ? -x : x;
  }
}
const lg = (v) => { v = v < 0 ? -v : v; v |= 0; return v ? 32 - Math.clz32(v) : 0; }, mn = (a, b) => (a < b ? a : b);
export function octDec(x, y, m, o, i) { let u = x / m * 2 - 1, v = y / m * 2 - 1; const z = 1 - Math.abs(u) - Math.abs(v); if (z < 0) { const a = u; u = (1 - Math.abs(v)) * (a < 0 ? -1 : 1); v = (1 - Math.abs(a)) * (v < 0 ? -1 : 1); } const l = 1 / Math.sqrt(u * u + v * v + z * z); o[i] = u * l; o[i + 1] = v * l; o[i + 2] = z * l; }
export function octEnc(x, y, z, m, o) { const s = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1; let u = x / s, v = y / s; if (z < 0) { const a = u; u = (1 - Math.abs(v)) * (a < 0 ? -1 : 1); v = (1 - Math.abs(a)) * (v < 0 ? -1 : 1); } o[0] = Math.round((u * 0.5 + 0.5) * m); o[1] = Math.round((v * 0.5 + 0.5) * m); }
const wrap = (d, m) => { const n = m + 1, h = n >> 1; return d > h ? d - n : d < -h ? d + n : d; }; // 八面体折叠边上的残差取短的那边
/* 网格。d：{ nt, np, nv, nb 法线位数, K 附加属性维数 }；S（仅编码）：{ I 三角的点号, vp 点->位置号, X 位置, N 八面体法线, U, Q }
   以位置拓扑生长：每个三角接在已有边上，新位置用平行四边形预测；同一位置可有多组法线/uv */
export function* meshGen(io, d, S) {
  const { nt, np, nv, K = 0 } = d, hasN = !!d.nb, M = (1 << (d.nb || 1)) - 1, enc = io.enc;
  const I = new Uint32Array(nt * 3), X = new Int32Array(np * 3), vp = new Uint32Array(nv), N = new Int16Array(hasN ? nv * 2 : 0), F = new Float64Array(hasN ? nv * 3 : 0), U = new Int32Array(hasN ? nv * 2 : 0), Q = new Int32Array(nv * K);
  const head = new Int32Array(np).fill(-1), nxt = new Int32Array(nv).fill(-1), oH = new Int32Array(np).fill(-1), oN = new Int32Array(nt * 3).fill(-1), iH = new Int32Array(np).fill(-1), iN = new Int32Array(nt * 3).fill(-1), cl = new Uint8Array(nt * 3), st = [];
  const mS = new Mod(16 * 8 * 5), mF = new Mod(64), mE = new Mod(64), rI = new Res(1), rP = new Res(3 * 20), rN = new Res(2 * 14 * 3), rU = new Res(2 * 20 * 3), rQ = new Res(Math.max(1, K) * 3);
  let t = 0, P = 0, V = 0, hist = 0, lf = 0; const o2 = [0, 0], g = [0, 0, 0], eN = [0, 0, 0, 0], eU = [0, 0, 0], cN = new Float64Array(12), cU = new Float64Array(6);
  // 编码侧的查询表
  let mapP, mapV, em, done, seek = 0; if (enc) { mapP = new Int32Array(np).fill(-1); mapV = new Int32Array(nv).fill(-1); done = new Uint8Array(nt); em = new Map(); for (let i = 0; i < nt; i++) for (let k = 0; k < 3; k++) { const e = S.vp[S.I[i * 3 + k]] * np + S.vp[S.I[i * 3 + (k + 1) % 3]], q = em.get(e); if (q) q.push(i * 3 + k); else em.set(e, [i * 3 + k]); } }
  const px = (p, sp, a, b, o) => { // 编一个新位置
    const L = a < 0 ? 19 : mn(18, lg(Math.max(Math.abs(X[a * 3] - X[b * 3]), Math.abs(X[a * 3 + 1] - X[b * 3 + 1]), Math.abs(X[a * 3 + 2] - X[b * 3 + 2])))); if (enc) { mapP[sp] = p; S.rev[p] = sp; }
    for (let k = 0; k < 3; k++) { const q = a < 0 ? (p ? X[p * 3 - 3 + k] : 0) : o < 0 ? (X[a * 3 + k] + X[b * 3 + k]) >> 1 : X[a * 3 + k] + X[b * 3 + k] - X[o * 3 + k]; X[p * 3 + k] = q + rP.code(io, L * 3 + k, enc ? S.X[sp * 3 + k] - q : 0); }
  };
  const vert = (p, sv, ref, w, a, b, o, pa, pb) => { // 新点：法线、uv、附加属性。a b 为同三角已知的两点（可缺），o 为邻接三角的对点
    const v = V++; vp[v] = p; nxt[v] = head[p]; head[p] = v; if (enc) mapV[sv] = v; if (!hasN && !K) return v;
    const two = a >= 0 && b >= 0, one = a >= 0 ? a : b;
    if (hasN) {
      let same = 0; if (ref >= 0) same = io.bit(mF, 40 + w, enc && S.N[sv * 2] === N[ref * 2] && S.N[sv * 2 + 1] === N[ref * 2 + 1] ? 1 : 0);
      if (same) { N[v * 2] = N[ref * 2]; N[v * 2 + 1] = N[ref * 2 + 1]; } else {
        let c, x, y, z; const gx = g[0], gy = g[1], gz = g[2];
        if (one >= 0) { const q = two ? b : one, ax = F[one * 3], ay = F[one * 3 + 1], az = F[one * 3 + 2], bx = F[q * 3], by = F[q * 3 + 1], bz = F[q * 3 + 2];
          cN[0] = ax + bx; cN[1] = ay + by; cN[2] = az + bz; cN[3] = gx; cN[4] = gy; cN[5] = gz; cN[6] = 3 * gx - ax - bx; cN[7] = 3 * gy - ay - by; cN[8] = 3 * gz - az - bz; cN[9] = 1.5 * gx + (ax + bx) * 0.25; cN[10] = 1.5 * gy + (ay + by) * 0.25; cN[11] = 1.5 * gz + (az + bz) * 0.25;
          c = 0; for (let i = 1; i < 4; i++) if (eN[i] < eN[c]) c = i; x = cN[c * 3]; y = cN[c * 3 + 1]; z = cN[c * 3 + 2]; const df = Math.max(Math.abs(ax + bx - 2 * gx), Math.abs(ay + by - 2 * gy), Math.abs(az + bz - 2 * gz), Math.abs(ax - bx), Math.abs(ay - by), Math.abs(az - bz)); c = (two ? 0 : 14) + mn(13, lg(df * M * 0.5)); } else { x = gx; y = gy; z = gz; c = 28; }
        octEnc(x, y, z, M, o2); for (let k = 0; k < 2; k++) { const r = rN.code(io, c * 2 + k, enc ? wrap(S.N[sv * 2 + k] - o2[k], M) : 0); N[v * 2 + k] = (o2[k] + r) & M; }
      }
      octDec(N[v * 2], N[v * 2 + 1], M, F, v * 3); if (one >= 0 && !same) for (let i = 0; i < 4; i++) { const x = cN[i * 3], y = cN[i * 3 + 1], z = cN[i * 3 + 2], l = Math.sqrt(x * x + y * y + z * z) || 1; eN[i] = eN[i] * 0.94 + Math.min(0.3, 1 - (x * F[v * 3] + y * F[v * 3 + 1] + z * F[v * 3 + 2]) / l + 1e-5); }
      same = 0; if (ref >= 0) same = io.bit(mF, 48 + w, enc && S.U[sv * 2] === U[ref * 2] && S.U[sv * 2 + 1] === U[ref * 2 + 1] ? 1 : 0);
      if (same) { U[v * 2] = U[ref * 2]; U[v * 2 + 1] = U[ref * 2 + 1]; } else {
        let c, x, y; if (two) { // 三个候选：保角外推（两种手性由邻接三角定）、平行四边形、中点
          const du = U[b * 2] - U[a * 2], dv = U[b * 2 + 1] - U[a * 2 + 1], ex = X[pb * 3] - X[pa * 3], ey = X[pb * 3 + 1] - X[pa * 3 + 1], ez = X[pb * 3 + 2] - X[pa * 3 + 2], fx = X[p * 3] - X[pa * 3], fy = X[p * 3 + 1] - X[pa * 3 + 1], fz = X[p * 3 + 2] - X[pa * 3 + 2], e2 = ex * ex + ey * ey + ez * ez || 1, s = (fx * ex + fy * ey + fz * ez) / e2; let h = Math.sqrt(Math.max(0, (fx * fx + fy * fy + fz * fz) / e2 - s * s));
          let sg = 1; if (o >= 0) { const cr = du * (U[o * 2 + 1] - U[a * 2 + 1]) - dv * (U[o * 2] - U[a * 2]); sg = cr > 0 ? -1 : 1; } h *= sg;
          cU[0] = U[a * 2] + s * du - h * dv; cU[1] = U[a * 2 + 1] + s * dv + h * du; if (o >= 0) { cU[2] = U[a * 2] + U[b * 2] - U[o * 2]; cU[3] = U[a * 2 + 1] + U[b * 2 + 1] - U[o * 2 + 1]; } else { cU[2] = cU[0]; cU[3] = cU[1]; } cU[4] = (U[a * 2] + U[b * 2]) / 2; cU[5] = (U[a * 2 + 1] + U[b * 2 + 1]) / 2;
          c = 0; for (let i = 1; i < 3; i++) if (eU[i] < eU[c]) c = i; x = cU[c * 2]; y = cU[c * 2 + 1]; c = (o >= 0 ? 0 : 20) + mn(19, lg(Math.max(Math.abs(du), Math.abs(dv)))); } else if (one >= 0) { x = U[one * 2]; y = U[one * 2 + 1]; c = 40; } else { x = v ? U[v * 2 - 2] : 0; y = v ? U[v * 2 - 1] : 0; c = 41; }
        x = Math.round(Math.max(0, Math.min(65535, x))); y = Math.round(Math.max(0, Math.min(65535, y))); U[v * 2] = x + rU.code(io, c * 2, enc ? S.U[sv * 2] - x : 0); U[v * 2 + 1] = y + rU.code(io, c * 2 + 1, enc ? S.U[sv * 2 + 1] - y : 0);
        if (two) for (let i = 0; i < 3; i++) eU[i] = eU[i] * 0.94 + Math.min(200, Math.abs(cU[i * 2] - U[v * 2]) + Math.abs(cU[i * 2 + 1] - U[v * 2 + 1]));
      }
    }
    for (let k = 0; k < K; k++) { const c = two ? (o >= 0 ? 0 : 1) : 2, q = two ? (o >= 0 && c === 0 ? (Q[a * K + k] + Q[b * K + k]) >> 1 : (Q[a * K + k] + Q[b * K + k]) >> 1) : one >= 0 ? Q[one * K + k] : ref >= 0 ? Q[ref * K + k] : 0; Q[v * K + k] = q + rQ.code(io, c * K + k, enc ? S.Q[sv * K + k] - q : 0); }
    return v;
  };
  // 一个角：沿用邻接三角的点 / 同位置的其他点 / 新点
  const corner = (p, isNew, sv, ref, w, a, b, o, pa, pb) => {
    if (isNew) return vert(p, sv, -1, w, a, b, o, pa, pb); const m = enc ? mapV[sv] : 0;
    if (ref >= 0) { const s = io.bit(mF, w * 4 + (lf & 3), m === ref ? 1 : 0); lf = lf * 2 + s; if (s) return ref; }
    let i = 0; for (let v = head[p]; v >= 0; v = nxt[v]) { if (v === ref) continue; if (io.bit(mF, 24 + mn(3, i++) + (w === 2 ? 4 : 0), m === v ? 1 : 0)) return v; }
    return vert(p, sv, ref >= 0 ? ref : head[p], w, a, b, o, pa, pb);
  };
  const face = (a, b, c) => { const ax = X[a * 3], ay = X[a * 3 + 1], az = X[a * 3 + 2], ex = X[b * 3] - ax, ey = X[b * 3 + 1] - ay, ez = X[b * 3 + 2] - az, fx = X[c * 3] - ax, fy = X[c * 3 + 1] - ay, fz = X[c * 3 + 2] - az, x = ey * fz - ez * fy, y = ez * fx - ex * fz, z = ex * fy - ey * fx, l = Math.sqrt(x * x + y * y + z * z) || 1; g[0] = x / l; g[1] = y / l; g[2] = z / l; };
  const link = (h, a, b) => { // 登记有向边 a->b；若对边已在且未闭合就一起闭合
    oN[h] = oH[a]; oH[a] = h; iN[h] = iH[b]; iH[b] = h; for (let e = oH[b]; e >= 0; e = oN[e]) if (!cl[e] && e !== h) { const k = e % 3, q = vp[I[k === 2 ? e - 2 : e + 1]]; if (q === a) { cl[e] = cl[h] = 1; return; } } st.push(h); };
  const old = (sp) => { const p = P - 1 - rI.code(io, 0, enc ? P - 1 - mapP[sp] : 0); return p; };
  let step = 0; while (t < nt) {
    if ((++step & 1023) === 0) yield; if (!st.length) {
      let sc = 0; if (enc) { while (done[seek]) seek++; done[seek] = 1; sc = seek * 3; } const p = [0, 0, 0], w = [0, 0, 0];
      for (let k = 0; k < 3; k++) { const sp = enc ? S.vp[S.I[sc + k]] : 0; w[k] = P ? io.bit(mE, k * 2, enc && mapP[sp] < 0 ? 1 : 0) : 1; if (w[k]) { p[k] = P++; px(p[k], sp, k === 2 ? p[0] : -1, k === 2 ? p[1] : -1, -1); } else p[k] = old(sp); }
      face(p[0], p[1], p[2]); const v = [-1, -1, -1]; for (let k = 0; k < 3; k++) I[t * 3 + k] = v[k] = corner(p[k], w[k], enc ? S.I[sc + k] : 0, -1, 3 + k, k ? v[0] : -1, k === 2 ? v[1] : -1, -1, p[0], p[1]);
      const h = t * 3; t++; link(h, p[0], p[1]); link(h + 1, p[1], p[2]); link(h + 2, p[2], p[0]); continue;
    }
    const h = st.pop(); if (cl[h]) continue; const k = h % 3, va = I[h], vb = I[k === 2 ? h - 2 : h + 1], vo = I[k === 0 ? h + 2 : h - 1], a = vp[va], b = vp[vb], o = vp[vo];
    // 两侧还开着口的相邻边，给出最可能的第三点
    let ca = -1, cb = -1; for (let e = iH[a]; e >= 0; e = iN[e]) if (!cl[e] && vp[I[e]] !== b) { ca = e; break; } for (let e = oH[b]; e >= 0; e = oN[e]) if (!cl[e]) { const q = I[e % 3 === 2 ? e - 2 : e + 1]; if (vp[q] !== a) { cb = q; break; } }
    let sy = 0, sc = -1, sp = -1; if (enc) { const L = em.get(S.rev[b] * np + S.rev[a]); if (L) for (const c of L) if (!done[(c / 3) | 0]) { sc = c; break; } if (sc >= 0) { sp = S.vp[S.I[sc % 3 === 0 ? sc + 2 : sc - 1]]; const m = mapP[sp]; sy = m < 0 ? 1 : ca >= 0 && vp[I[ca]] === m ? 2 : cb >= 0 && vp[cb] === m ? 3 : 4; done[(sc / 3) | 0] = 1; } }
    const cx = (((ca >= 0 ? 1 : 0) + (cb >= 0 ? 2 : 0) + (ca >= 0 && cb >= 0 && vp[I[ca]] === vp[cb] ? 4 : 0)) * 16 + (hist & 15)) * 5; let y = 0;
    if (io.bit(mS, cx, sy === 1 ? 1 : 0)) y = 1; else if (ca >= 0 && io.bit(mS, cx + 1, sy === 2 ? 1 : 0)) y = 2; else if (cb >= 0 && io.bit(mS, cx + 2, sy === 3 ? 1 : 0)) y = 3; else if (io.bit(mS, cx + 3, sy === 4 ? 1 : 0)) y = 4;
    hist = (hist * 4 + (y > 3 ? 0 : y)) & 15; if (!y) { cl[h] = 1; continue; } cl[h] = 1;
    let x, rx = -1; if (y === 1) { x = P++; px(x, sp, a, b, o); } else if (y === 2) { rx = I[ca]; x = vp[rx]; } else if (y === 3) { rx = cb; x = vp[rx]; } else { x = old(sp); rx = head[x]; }
    face(b, a, x); const q = t * 3, sb = enc ? S.I[sc] : 0, sa = enc ? S.I[sc % 3 === 2 ? sc - 2 : sc + 1] : 0, sx = enc ? S.I[sc % 3 === 0 ? sc + 2 : sc - 1] : 0;
    const nb = corner(b, false, sb, vb, 0, -1, -1, -1, 0, 0), na = corner(a, false, sa, va, 1, nb, -1, -1, 0, 0), both = na === va && nb === vb, nx = corner(x, y === 1, sx, rx, y === 1 ? 6 : 2, na, nb, both ? vo : -1, a, b);
    I[q] = nb; I[q + 1] = na; I[q + 2] = nx; t++; oN[q] = oH[b]; oH[b] = q; iN[q] = iH[a]; iH[a] = q; cl[q] = 1; link(q + 2, x, b); link(q + 1, a, x);
  }
  return { I, X, vp, N, U, Q, F, nv: V, np: P };
}
export const run = (g) => { let r; do r = g.next(); while (!r.done); return r.value; };
export const codeMesh = (io, d, S) => run(meshGen(io, d, S));
/* 判定点：落在哪个三角、重心坐标、机位掩码。L：各网格 { I, X, vp, N?, U?, F } 按次序拼起来编号 */
export function* pointGen(io, n, S) {
  const rT = new Res(3), g = new Mod(64), m = new Mod(4 * 256), f = new Mod(8), T = new Uint32Array(n), B = new Uint8Array(n * 2), G = new Uint8Array(n), mt = new Uint8Array(n), M = new Uint32Array(n), enc = io.enc; let t = 0, G0 = 0, m0 = 0, M0 = 0, l = 0, s1 = 0;
  const tr = (md, base, bits, v) => { let q = 1; for (let k = bits - 1; k >= 0; k--) q = q * 2 + io.bit(md, base + q, (v >> k) & 1); return q - (1 << bits); };
  for (let i = 0; i < n; i++) {
    if ((i & 1023) === 1023) yield; const d = rT.code(io, l, enc ? S.T[i] - t : 0); t = T[i] = t + d; l = d ? (d < 4 ? 1 : 2) : 0; const v = io.raw(10, enc ? S.B[i * 2] * 32 + S.B[i * 2 + 1] : 0); B[i * 2] = v >> 5; B[i * 2 + 1] = v & 31;
    if (io.bit(f, 0, enc && (S.G[i] !== G0 || S.mt[i] !== m0) ? 1 : 0)) { G0 = tr(g, 0, 3, enc ? S.G[i] : 0); m0 = tr(g, 16, 3, enc ? S.mt[i] : 0); } G[i] = G0; mt[i] = m0;
    s1 = io.bit(f, 1 + (s1 ? 1 : 0), enc && S.M[i] !== M0 ? 1 : 0); if (s1) { let x = 0; const q = enc ? (S.M[i] ^ M0) >>> 0 : 0; for (let k = 0; k < 4; k++) x = (x | (tr(m, k * 256, 8, (q >>> (k * 8)) & 255) << (k * 8))) >>> 0; M0 = (M0 ^ x) >>> 0; } M[i] = M0;
  }
  return { T, B, G, mt, M };
}
export const sum32 = (b, o = 0, n = b.length) => { let a = 1, c = 0; for (let i = o; i < o + n;) { const e = Math.min(i + 4096, o + n); for (; i < e; i++) { a += b[i]; c += a; } a %= 65521; c %= 65521; } return (c * 65536 + a) >>> 0; };
// 厚沫外壳的距离场：每格一字节，按左、下、后三个方向的已知格外推，只编差值。S（仅编码）：原值
export function* volGen(io, nx, ny, nz, S) {
  const Y = nx * ny, V = Y * nz, b = new Uint8Array(V), r = new Res(81);
  for (let z = 0, i = 0; z < nz; z++) {
    for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++, i++) {
      const a = x ? b[i - 1] : 0, c = y ? b[i - nx] : 0, e = z ? b[i - Y] : 0, ac = x && y ? b[i - nx - 1] : 0, ae = x && z ? b[i - Y - 1] : 0, ce = y && z ? b[i - Y - nx] : 0, q = a + c + e - ac - ae - ce + (x && y && z ? b[i - Y - nx - 1] : 0), p = q < 0 ? 0 : q > 255 ? 255 : q;
      const k = lg(Math.max(Math.abs(a - ac), Math.abs(c - ac), Math.abs(e - ae), Math.abs(a - ae), Math.abs(c - ce), Math.abs(e - ce))), s = a + c + e === 0 ? 0 : a + c + e === 765 ? 1 : 2; b[i] = p + r.code(io, (s * 3 + (q < 0 ? 0 : q > 255 ? 2 : 1)) * 9 + mn(8, k), io.enc ? S[i] - p : 0);
    }
    yield;
  }
  return b;
}
