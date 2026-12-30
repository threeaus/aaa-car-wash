// 只把第 k 小的摆到位，左边都不比它大、右边都不比它小：划分够用了，比整段排序快好几倍
let seed = 1;
const settle = (O, C, ax, a, b, k) => {
  let l = a, r = b - 1;
  while (l < r) {
    seed = (seed * 16807) % 2147483647; const p = C[O[l + seed % (r - l + 1)] * 3 + ax]; let i = l, j = r;
    while (i <= j) { while (C[O[i] * 3 + ax] < p) i++; while (C[O[j] * 3 + ax] > p) j--; if (i <= j) { const t = O[i]; O[i++] = O[j]; O[j--] = t; } }
    if (k <= j) r = j; else if (k >= i) l = i; else return;
  }
};
// 静态三角网 BVH：中位数划分，叶子 ≤4 三角形，仅做最近命中
export class BVH {
  // later：先不长树，由外面一段段走完 grow()，走完之前不能投射
  constructor(m, later = false) {
    const n = m.idx.length / 3, s = m.scl / 65535, P = this.P = new Float32Array(n * 9);
    const C = new Float32Array(n * 3);
    for (let t = 0; t < n; t++) for (let k = 0; k < 3; k++) {
      const v = m.idx[t * 3 + k] * 4;
      for (let a = 0; a < 3; a++) { const x = m.pos[v + a] * s + m.org[a]; P[t * 9 + k * 3 + a] = x; C[t * 3 + a] += x / 3; }
    }
    const O = new Uint32Array(n); for (let i = 0; i < n; i++) O[i] = i;
    this.O = O; this.C = C; this.B = []; this.L = []; this.n = n; if (!later) for (const _ of this.grow());
  }
  *grow() {
    const { O, C, P, B, L } = this, S = [0, this.n, -1, 0]; let w = 0;
    while (S.length) {
      const slot = S.pop(), up = S.pop(), b = S.pop(), a = S.pop(), id = L.length; if (up >= 0) L[up][slot] = id;
      let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9], cl = [1e9, 1e9, 1e9], ch = [-1e9, -1e9, -1e9];
      for (let i = a; i < b; i++) { const t = O[i]; for (let q = 0; q < 3; q++) {
        for (let k = 0; k < 3; k++) { const x = P[t * 9 + k * 3 + q]; if (x < lo[q]) lo[q] = x; if (x > hi[q]) hi[q] = x; }
        const c = C[t * 3 + q]; if (c < cl[q]) cl[q] = c; if (c > ch[q]) ch[q] = c; } }
      B.push([lo[0], lo[1], lo[2], hi[0], hi[1], hi[2]]);
      if (b - a <= 4) L.push([a, b]);
      else {
        let ax = 0; for (let q = 1; q < 3; q++) if (ch[q] - cl[q] > ch[ax] - cl[ax]) ax = q;
        const m2 = (a + b) >> 1; settle(O, C, ax, a, b, m2); L.push([-1, 0, 0]); S.push(m2, b, id, 2, a, m2, id, 1);
      }
      if ((w += b - a) > 5000) { w = 0; yield; }
    }
    this.C = null;
  }
  // o,d: 数组；返回 {t,p,n} 或 null。双面
  cast(o, d, far = 50) {
    const st = [0], P = this.P; let best = far, bt = -1;
    const ix = 1 / (d[0] || 1e-9), iy = 1 / (d[1] || 1e-9), iz = 1 / (d[2] || 1e-9);
    while (st.length) {
      const i = st.pop(), b = this.B[i];
      let a = (b[0] - o[0]) * ix, c = (b[3] - o[0]) * ix, t0 = Math.min(a, c), t1 = Math.max(a, c);
      a = (b[1] - o[1]) * iy; c = (b[4] - o[1]) * iy; t0 = Math.max(t0, Math.min(a, c)); t1 = Math.min(t1, Math.max(a, c));
      a = (b[2] - o[2]) * iz; c = (b[5] - o[2]) * iz; t0 = Math.max(t0, Math.min(a, c)); t1 = Math.min(t1, Math.max(a, c));
      if (t1 < Math.max(t0, 0) || t0 > best) continue;
      const L = this.L[i];
      if (L.length === 3) { st.push(L[1], L[2]); continue; }
      for (let k = L[0]; k < L[1]; k++) {
        const q = this.O[k] * 9;
        const e1x = P[q + 3] - P[q], e1y = P[q + 4] - P[q + 1], e1z = P[q + 5] - P[q + 2], e2x = P[q + 6] - P[q], e2y = P[q + 7] - P[q + 1], e2z = P[q + 8] - P[q + 2];
        const px = d[1] * e2z - d[2] * e2y, py = d[2] * e2x - d[0] * e2z, pz = d[0] * e2y - d[1] * e2x, det = e1x * px + e1y * py + e1z * pz;
        if (Math.abs(det) < 1e-12) continue;
        const f = 1 / det, sx = o[0] - P[q], sy = o[1] - P[q + 1], sz = o[2] - P[q + 2], u = f * (sx * px + sy * py + sz * pz);
        if (u < 0 || u > 1) continue;
        const qx = sy * e1z - sz * e1y, qy = sz * e1x - sx * e1z, qz = sx * e1y - sy * e1x, v = f * (d[0] * qx + d[1] * qy + d[2] * qz);
        if (v < 0 || u + v > 1) continue;
        const t = f * (e2x * qx + e2y * qy + e2z * qz);
        if (t > 1e-4 && t < best) { best = t; bt = q; }
      }
    }
    if (bt < 0) return null;
    const a = this.triN(bt); if (a[0] * d[0] + a[1] * d[1] + a[2] * d[2] > 0) { a[0] = -a[0]; a[1] = -a[1]; a[2] = -a[2]; }
    return { t: best, p: [o[0] + d[0] * best, o[1] + d[1] * best, o[2] + d[2] * best], n: a };
  }
  triN(q) {
    const P = this.P, ax = P[q + 3] - P[q], ay = P[q + 4] - P[q + 1], az = P[q + 5] - P[q + 2], bx = P[q + 6] - P[q], by = P[q + 7] - P[q + 1], bz = P[q + 8] - P[q + 2];
    const x = ay * bz - az * by, y = az * bx - ax * bz, z = ax * by - ay * bx, l = Math.hypot(x, y, z) || 1; return [x / l, y / l, z / l, l / 2];
  }
  // 面积加权采样
  sample(count, seed = 1) {
    let s = seed; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    const A = new Float32Array(this.n); let tot = 0;
    for (let t = 0; t < this.n; t++) { tot += this.triN(t * 9)[3]; A[t] = tot; }
    const P = new Float32Array(count * 3), N = new Float32Array(count * 3);
    let t = 0;
    for (let i = 0; i < count; i++) {
      const x = (i + rnd()) / count * tot; while (t < this.n - 1 && A[t] < x) t++;
      let u = rnd(), v = rnd(); if (u + v > 1) { u = 1 - u; v = 1 - v; }
      const q = t * 9, n = this.triN(q);
      for (let k = 0; k < 3; k++) { P[i * 3 + k] = this.P[q + k] * (1 - u - v) + this.P[q + 3 + k] * u + this.P[q + 6 + k] * v; N[i * 3 + k] = n[k]; }
    }
    return { P, N, count, area: tot };
  }
}
