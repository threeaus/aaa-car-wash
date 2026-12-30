import { Vector3 } from 'three';
// 镜头轨道：位姿 = {p 机位, t 视点, fov}。车外沿柱面绕行，车内沿途经点走样条，始终单段缓入缓出
const D = 180 / Math.PI, len = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]), mix = (a, b, f) => a + (b - a) * f, mix3 = (a, b, f) => [mix(a[0], b[0], f), mix(a[1], b[1], f), mix(a[2], b[2], f)];
export const azOf = (p) => (Math.atan2(p[0], p[2]) * D + 360) % 360;
const dirOf = (q) => { const d = [q.t[0] - q.p[0], q.t[1] - q.p[1], q.t[2] - q.p[2]], l = Math.hypot(...d) || 1; return d.map((x) => x / l); };
// 仰角的正切：两站之间的镜头绝不比两端仰得更高，不会扫到车顶去
const el = (q) => (q.t[1] - q.p[1]) / Math.max(1e-3, Math.hypot(q.t[0] - q.p[0], q.t[2] - q.p[2]));
// 画面真正转了多少：俯看时左右转身，视线方向变得少，画面却整个在转，按偏航和俯仰合起来算
const ang = (a, b) => { const u = dirOf(a), v = dirOf(b), y = Math.atan2(u[0], u[2]) - Math.atan2(v[0], v[2]); return Math.hypot(Math.abs(y) > Math.PI ? 2 * Math.PI - Math.abs(y) : y, Math.asin(u[1]) - Math.asin(v[1])) * D; };
// 大机位离车远，从车侧绕过去时贴着墙走，不出房间
const side = (v, m, a, b) => Math.sign(v) * Math.min(Math.abs(v), Math.max(m, Math.abs(a), Math.abs(b)));
// 车外：半径/高度/方位角分别插值，永不穿过车身；turn>0 逆时针（方位角增大），0 取近路
export function arc(a, b, turn = 0) {
  const A = azOf(a.p); let d = azOf(b.p) - A; d = ((d % 360) + 540) % 360 - 180; if (turn > 0 && d < -80) d += 360; if (turn < 0 && d > 80) d -= 360;
  const ra = Math.hypot(a.p[0], a.p[2]), rb = Math.hypot(b.p[0], b.p[2]), n = Math.max(6, Math.ceil(Math.abs(d) / 8)), out = [];
  for (let i = 0; i <= n; i++) { const f = i / n, z = (A + d * f) / D, big = Math.sin(f * Math.PI) * Math.max(0, Math.abs(d) - 50) / 130, c = Math.abs(Math.cos(z)), r = Math.max(mix(ra, rb, f), Math.min(1, big * 3) * mix(3.7, 4.9, c * c)), t = mix3(a.t, b.t, f); const k = Math.min(1, big * 1.4); out.push({ p: [side(Math.sin(z) * r, 4.4, a.p[0], b.p[0]), mix(a.p[1], b.p[1], f) + big * 0.35, side(Math.cos(z) * r, 6.1, a.p[2], b.p[2])], t: [t[0] * (1 - k * 0.6), t[1], t[2] * (1 - k * 0.5)], fov: mix(a.fov, b.fov, f) }); }
  return out;
}
const cr = (a, b, c, d, u) => 0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u * u * u);
export class Rail {
  constructor(pose) { this.cur = JSON.parse(JSON.stringify(pose)); this.out = JSON.parse(JSON.stringify(pose)); this.L = null; this.s = 1; this.T = 1; this.cap = 1; this.pace = 1; }
  // vmax: 米/秒（节点可用 v 单独限速），wmax: 度/秒（峰值）
  // up / dn：起步和收尾各用固定的一小段时间变速，中间匀速。路再长，也不多花时间在缓动上
  go(nodes, { vmax = 2.0, wmax = 34, min = 1.1, up = 0.55, dn = 0.8 } = {}) {
    const N = [this.cur, ...nodes], S = []; for (let i = 0; i < N.length - 1; i++) { const a = N[Math.max(0, i - 1)], b = N[i], c = N[i + 1], d = N[Math.min(N.length - 1, i + 2)], m = 10; for (let k = i ? 1 : 0; k <= m; k++) { const u = k / m, f = (x) => [0, 1, 2].map((q) => cr(a[x][q], b[x][q], c[x][q], d[x][q], u)); const q = { p: f('p'), t: f('t') }, h = Math.hypot(q.t[0] - q.p[0], q.t[2] - q.p[2]), e0 = el(b), e1 = el(c), w = Math.min(1, u / 0.22), /* 从仰头的站位去低处：头两成路程就把头低下来再走，不从顶棚上扫过去 */ up = (e0 > e1 ? mix(e0, e1, w * w * (3 - 2 * w)) : e1) + 0.03; if (q.t[1] - q.p[1] > h * up) q.t[1] = q.p[1] + h * up; S.push({ ...q, fov: mix(b.fov || 60, c.fov || 60, u), v: mix(b.v || c.v || vmax, c.v || vmax, u) }); } }
    // 按“位移或转角更慢者”重新参数化，转弯与平移都匀速
    const n = S.length - 1, d = [], g = [], c = []; for (let i = 0; i < n; i++) { d.push(len(S[i + 1].p, S[i].p)); g.push(ang(S[i + 1], S[i])); c.push(Math.max(d[i] / S[i + 1].v, g[i] / wmax, 1e-5)); }
    // 走着走着要转头时提前慢下来，转完再提速：正反各扫一遍，平移和转头都不突然变速
    const pass = (from, to, st) => { let v = 1e9, w = 1e9; for (let i = from; i !== to; i += st) { if (d[i] < 1e-4 && g[i] < 0.02) continue; c[i] = Math.max(c[i], d[i] / Math.sqrt(v * v + 2.2 * vmax * d[i] + 1e-6), g[i] / Math.sqrt(w * w + 4 * wmax * g[i] + 1e-6)); v = d[i] / c[i]; w = g[i] / c[i]; } }; pass(n - 1, -1, -1); pass(0, n, 1);
    const C = [0]; for (let i = 0; i < n; i++) C.push(C[i] + c[i]); const f = Math.min(1, Math.sqrt(C[n] / (up + dn) * 2)); up *= f; dn *= f; /* 挪得很近时起步收尾也跟着短 */ this.L = S; this.C = C; this.up = up; this.dn = dn; this.T = Math.max(min, C[n] + (up + dn) / 2, up + dn); this.cap = 1; this.pace = 1; this.s = 0; this.i = 0; return this.T;
  }
  // 时间过了 x（0–1）时，路程走了几成
  ease(x) { const { T, up, dn } = this, t = x * T; return (t < up ? t * t / up / 2 : t < T - dn ? t - up / 2 : T - (up + dn) / 2 - (T - t) ** 2 / dn / 2) / (T - (up + dn) / 2); }
  // 经过第 j 个节点的时刻（缓动曲线求逆）
  when(j) { const e = this.C[Math.min(this.C.length - 1, j * 10)] / this.C[this.C.length - 1]; let a = 0, b = 1; for (let i = 0; i < 22; i++) { const m = (a + b) / 2; if (this.ease(m) < e) a = m; else b = m; } return this.T * b; }
  snap(q) { this.L = null; this.s = this.cap = 1; this.i = 0; this.cur = { p: [...q.p], t: [...q.t], fov: q.fov }; this.out = { p: [...q.p], t: [...q.t], fov: q.fov }; }
  get moving() { return this.s < 1; }
  get left() { return (1 - this.s) * this.T; }
  update(dt) {
    // cap：前面的门还没开，镜头慢慢停在这里等，开了再慢慢起步
    if (this.s < 1) { const go = this.cap < 1 ? Math.max(0, Math.min(1, (this.cap - this.s) * this.T * 4)) : 1; this.pace += (go - this.pace) * Math.min(1, dt * 10); if (this.s < this.cap) this.s = Math.min(this.cap, this.s + dt / this.T * this.pace); const g = this.ease(this.s) * this.C[this.C.length - 1]; let i = this.i || 0; if (this.C[i] > g) i = 0; while (i < this.C.length - 2 && this.C[i + 1] < g) i++; this.i = i; const f = Math.min(1, (g - this.C[i]) / (this.C[i + 1] - this.C[i])), a = this.L[i], b = this.L[i + 1]; this.cur = { p: mix3(a.p, b.p, f), t: mix3(a.t, b.t, f), fov: mix(a.fov, b.fov, f) }; if (this.s >= 1) this.i = 0; }
    const k = 1 - Math.exp(-dt * 9), o = this.out, c = this.cur; o.p = mix3(o.p, c.p, k); o.t = mix3(o.t, c.t, k); o.fov = mix(o.fov, c.fov, k); return o;
  }
}
export const poseAz = (az, el, d, t, fov) => { const a = az / D, e = el / D; return { p: [t[0] + d * Math.sin(a) * Math.cos(e), t[1] + d * Math.sin(e), t[2] + d * Math.cos(a) * Math.cos(e)], t: [...t], fov }; };
export const V = (a) => new Vector3(...a);
