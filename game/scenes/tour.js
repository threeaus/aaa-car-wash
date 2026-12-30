import { HERO } from '../core/session.js';
import { poseAz } from '../core/rail.js';

// 巡游分镜：每镜 = 起点 + 走位 + 时长；换镜用短黑场，不甩镜头。车内与箱内的走位沿用洗车时验证过的路径
const D = Math.PI / 180, FADE = 0.34;
// near：抄近路，途经的站位只借它的最后一个过渡点，不挨个停过去。来回走的是同一条线
export const pathOf = (A, a, b, near) => { const N = []; if (b > a) for (let i = a + 1; i <= b; i++) { const v = A[i].cam.via || []; if (near && i < b) N.push(...v.slice(-1)); else N.push(...v, A[i].cam); } else for (let i = a; i > b; i--) { const v = [...(A[i].cam.via || [])].reverse(); N.push(...(near && i < a ? v.slice(0, 1) : v)); if (!near || i - 1 === b) N.push(A[i - 1].cam); } return N.map((v) => ({ p: v.p, t: v.t, fov: v.fov || 60 })); };
const VIEW = { sedan: { h: 0.78, d: 4.7, front: 1.25, top: 0.95, cab: [[4, 6], [10, 11]] }, suv: { h: 1.02, d: 4.9, front: 1.1, top: 1.25, cab: [[4, 6], [10, 12]] }, sport: { h: 0.62, d: 4.35, front: 1.1, top: 0.75, cab: [[4, 6], [8, 9]] } };
function shots(s) {
  const c = VIEW[s.key], L = [], h = c.h, w = s.wst.find((q) => q.p[0] > 0 && q.p[2] > 0) || s.wst[0], add = (T, a, ...n) => L.push({ T, a, n }), side = (k) => ({ p: [w.p[0] + 0.15, w.p[1] + 0.06, w.p[2] + k], t: [w.t[0], w.t[1], w.t[2] + k * 0.35], fov: w.fov });
  add(5.2, poseAz(4, 3, c.d + 0.5, [0, h, c.front], 50), poseAz(30, 5, c.d - 0.2, [0.05, h, c.front - 0.25], 52));
  add(4.2, side(0.42), side(-0.34));
  add(6.2, { p: [3.95, h + 0.42, 2.35], t: [0.2, h - 0.02, 1.45], fov: 56 }, { p: [4.05, h + 0.34, 0], t: [0.2, h - 0.04, -0.1], fov: 56 }, { p: [3.95, h + 0.42, -2.2], t: [0.2, h - 0.02, -1.5], fov: 56 });
  add(5.0, poseAz(148, 7, c.d + 0.35, [0, h, -1.0], 54), poseAz(176, 5, c.d + 0.25, [0, h, -1.15], 54));
  add(4.8, poseAz(318, 27, 3.7, [0, c.top, 0.9], 56), poseAz(350, 23, 3.8, [0, c.top, 1.1], 56));
  if (s.inOk) for (const [i, [a, b]] of c.cab.entries()) if (s.cab[b]) L.push({ T: i ? 5.0 : 7.5, a: s.cab[a].cam, n: pathOf(s.cab, a, b), int: 1 });
  const B = s.bay, e = s.inEnd ? B.length - 1 : 0, f = s.inEnd ? e - 1 : 1; if (!s.inOk || !(s.tier ?? 1)) {} /* 普通洗没碰后备箱，不带人去看 */ else if (s.inEnd) { const c = (B.find((q) => q.cam.id === 'cargo') || B[e]).cam; L.push({ T: 4.8, a: { p: c.p.map((x, i) => x + (x - c.t[i]) * 0.85), t: [...c.t], fov: 58 }, n: [{ p: c.p, t: c.t, fov: c.fov || 60 }], bay: 1 }); }
  else if (B[f]) L.push({ T: 4.4, a: B[e].cam, n: pathOf(B, e, f), bay: 1 });
  add(4.6, { ...HERO[s.key], p: HERO[s.key].p.map((x, i) => x + (i === 1 ? 0.35 : 0)), fov: HERO[s.key].fov + 3 }, HERO[s.key]); return L;
}
export class Tour {
  constructor(s, U) { this.s = s; this.U = U; this.on = false; this.i = 0; this.t = 0; this.o = null; this.free = 0; this.F = 1; /* 换镜黑场，1 是全亮；写进 uFade 由 detail 统一做，熄灯换车也要用它 */ }
  start() { this.L = shots(this.s); this.on = true; this.i = -1; this.o = null; this.free = 0; this.drip = 3; this.cutTo(0); }
  stop() { this.on = false; this.o = null; this.F = 1; }
  // 巡到一半车内才备齐：前几镜都在车外，次序不变，把车内那几镜接上
  more() { if (this.on && this.i < 5) this.L = shots(this.s); }
  // 先压黑，再切到第 i 镜
  cutTo(i) { this.to = i; this.f = 0; }
  get cur() { return this.on && this.i >= 0 ? this.L[this.i] : null; }
  get inside() { const c = this.cur; return !!(c && c.int && !this.o); }
  place(q) { const s = this.s; s.setDoors(q.int ? 1 : 0, q.bay ? 1 : 0, true); s.showInterior(!!(q.int || q.bay)); s.rail.snap({ p: q.a.p, t: q.a.t, fov: q.a.fov }); s.ry = s.rp = s.offY = s.offP = 0; s.rail.go(q.n, { vmax: 9, wmax: 400, min: q.T }); this.U.uExpo.value = (this.expo || 1) * (q.int ? 1.42 : 1); }
  update(dt) {
    if (this.on && this.to !== undefined) { this.f += dt; this.F = Math.max(0, 1 - this.f / (FADE * 0.5)); if (this.F <= 0) { this.i = this.to; this.to = undefined; this.t = 0; if (this.i >= this.L.length) { this.on = false; this.orbit(); } else { this.place(this.L[this.i]); this.s.audio.play('switch', 0.3, 0, { rate: 0.8 }); } } return; }
    // 刚洗完的车还在滴水：隔几秒一阵，远近左右都不一样；坐进车里就听不见了
    if (!this.inside && (this.drip = (this.drip ?? 3) - dt) <= 0) { this.drip = 5 + Math.random() * 5; this.s.audio.play('water', 0.35 + Math.random() * 0.25, Math.random() * 1.4 - 0.7, { at: Math.random() * 1.2 }); }
    this.F += (1 - this.F) * Math.min(1, dt * 9); if (this.F > 0.995) this.F = 1;
    if (this.on) { this.t += dt; const q = this.L[this.i]; if (this.t > q.T - 0.12) { if (this.i === this.L.length - 1) { this.on = false; this.orbit(); } else this.cutTo(this.i + 1); } return; }
    if (this.o) { const o = this.o; this.free += dt; if (this.free > 14) { this.start(); return; } /* 停手一会儿，接着巡游 */ o.go += (this.free > 2.5 ? 5.5 * dt : 0); o.az += (o.go - o.az) * Math.min(1, dt * 6); o.el += (o.ge - o.el) * Math.min(1, dt * 6); this.s.rail.snap(this.pose(o)); }
  }
  pose(o) { const c = VIEW[this.s.key], sn = Math.abs(Math.sin(o.az * D)), r = Math.min(o.d, 4.55 / Math.max(0.2, sn)), lift = Math.min(o.el, Math.asin(Math.min(0.99, (2.95 - c.h) / r)) / D); return poseAz(o.az, lift, r, [0, c.h + 0.06, 0.15 * Math.cos(o.az * D)], 62 + 8 * sn); }
  // 环绕：从当前机位的方位角接过去
  orbit() { const C = this.s.rail.cur, az = Math.atan2(C.p[0], C.p[2]) / D; this.s.setDoors(0, 0, true); this.s.showInterior(false); this.o = { az, go: az, el: 8, ge: 8, d: 6.0 }; if (this.on) this.on = false; this.free = 0; }
  // 拖动：车外接管为自由环绕，车内只张望
  drag(dx, dy) { const c = this.cur; if (this.to !== undefined) return; if (!this.o) { if (c && (c.int || c.bay)) { this.s.look(dx, dy); return; } const p = this.s.rail.cur; this.on = false; this.orbit(); const d = Math.hypot(...p.p); this.o.d = Math.max(4.6, Math.min(6, d)); this.o.el = this.o.ge = Math.max(3, Math.min(35, Math.asin(Math.min(1, (p.p[1] - VIEW[this.s.key].h) / d)) / D)); } this.free = 0; this.o.go -= dx * 170; this.o.ge = Math.max(3, Math.min(38, this.o.ge + dy * 70)); }
}
