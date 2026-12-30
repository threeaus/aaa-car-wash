// sim.mjs：同一串动作，整张算和只算格子各走一遍，比最后的污渍贴图差多少；顺带量每步用时
import { boot, stocked } from './lib.mjs';
export default async (c) => {
  const p = c.page; await boot(c); await stocked(p);
  const R = await p.evaluate(async () => {
    const G = __gameApp, V = G.view, r = V.renderer, gl = V.gl, s = G.s.pk.sim, out = {}, H = new Float32Array(65536); for (let i = 0; i < 65536; i++) { const e = (i >> 10) & 31, m = i & 1023; H[i] = (i & 32768 ? -1 : 1) * (e ? e === 31 ? 9 : 2 ** (e - 15) * (1 + m / 1024) : 2 ** -14 * m / 1024); }
    const N = s.size, rd = () => { const a = new Uint16Array(N * N * 4); r.readRenderTargetPixels(s.a, 0, 0, N, N, a); return a; }, px = new Uint16Array(4), sync = () => r.readRenderTargetPixels(s.a, 0, 0, 1, 1, px);
    const path = (ty, sec, idle, dt = 1 / 60) => { const n = Math.round(sec / dt), at = (t) => [0.95 + 0.1 * Math.sin(t * 2), 0.55 + 0.35 * Math.sin(t * 3.1), 1.2 - t * 0.9]; const t0 = performance.now(); for (let i = 0; i < n; i++) s.step(dt, [{ a: at(i * dt), b: at((i + 1) * dt), r: ty === 4 ? 0.3 : 0.24, type: ty, dir: [-1, -0.1, 0], k: 1 }]); sync(); const t1 = performance.now(); for (let i = 0; i < idle / dt; i++) s.step(dt, []); sync(); return [(t1 - t0) / n, (performance.now() - t1) / (idle / dt)]; };
    for (const [name, ty, st] of [['冲', 1, [1, 0.92, 0, 0]], ['沫', 2, [0, 0.5, 0, 0.5]], ['手套', 3, [0, 0.5, 1, 0.8]], ['毛巾', 4, [0, 0, 0, 0.6]]]) {
      const S = []; for (const full of [1, 0]) { const T = s.tl; if (!T && !full) { for (let i = 0; i < 200 && !s.tl; i++) { s.step(1 / 60, [{ a: [0, 9, 0], b: [0, 9, 0], r: 0.1, type: 5, dir: [0, -1, 0], k: 0 }]); await new Promise((k) => setTimeout(k, 5)); } } const keep = s.tl, sv = s.sv; if (full) { s.tl = null; s.sv = null; } else if (T) { T.hot.fill(-1); T.prev = []; }
        s.fill(...st); s.acc = s.ev = 0; s.u.uT.value = 0; const t = path(ty, 1.5, 2); S.push([rd(), t]); if (full) { s.tl = keep; s.sv = keep ? null : undefined; } }
      const [a, b] = S.map((q) => q[0]), P = new Uint16Array(N * N * 4); r.readRenderTargetPixels(s.pos, 0, 0, N, N, P); const d = [0, 0, 0, 0], big = [0, 0, 0, 0], tot = [0, 0]; let n = 0; for (let i = 0; i < N * N; i++) { if (H[P[i * 4 + 3]] < 0.1) continue; n++; for (let k = 0; k < 4; k++) { const e = Math.abs(H[a[i * 4 + k]] - H[b[i * 4 + k]]); d[k] += e; if (e > 0.08) big[k]++; } tot[0] += H[a[i * 4]]; tot[1] += H[b[i * 4]]; }
      out[name] = { 平均差: d.map((x) => +(x / n).toFixed(5)), 差得多的占比: big.map((x) => +(x / n * 100).toFixed(3) + '%'), 灰: tot.map((x) => +(x / n).toFixed(4)), 整张: S[0][1].map((x) => +x.toFixed(2)), 格子: S[1][1].map((x) => +x.toFixed(2)), 格数: s.tl && s.tl.N };
    } return out;
  }); for (const k in R) console.log(k, JSON.stringify(R[k]));
};
