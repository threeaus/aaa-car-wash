import { HERO } from './core/session.js';
import { poseAz } from './core/rail.js';

// 机位按竖屏取景：左右窄，车正好撑满。画面横过来，左右多出一大片，车就显得小。
// 这里按眼前要看的范围收窄视角，再上下挪一挪画面，让它落在界面空出来的地方、占到该有的大小。手机竖屏原样不动
const D = Math.PI / 180, PHONE = 0.62;
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], unit = (a) => { const l = Math.hypot(...a) || 1; return a.map((x) => x / l); };
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
// 从 q 这个机位看过去，这些点离画面中心最远到哪（正切值）：左右、上、下
function reach(q, P, L, o) {
  const f = unit(sub(q.t, q.p)), r = unit(cross(f, [0, 1, 0])), u = cross(r, f);
  for (const i of L) { const d = sub([P[i * 3], P[i * 3 + 1], P[i * 3 + 2]], q.p), z = dot(d, f); if (z < 0.2) continue; const y = dot(d, u) / z; o.x = Math.max(o.x, Math.abs(dot(d, r)) / z); o.up = Math.max(o.up, y); o.dn = Math.max(o.dn, -y); }
}
const thin = (L, n) => { const k = Math.max(1, Math.floor(L.length / n)); return L.filter((_, i) => i % k === 0); };

export class Lens {
  constructor(s, hud) { this.s = s; this.hud = hud; this.key = ''; this.g = { k: 1, v: 0 }; this.shot = null; this.snap = true; this.v = this.at = 0; s.zoom = 1; }
  // m：左右、上、下各放到离画面中心多远（0–1）。视角最多收到 lo 倍；hi 是贴近的镜头，车本来就出画，只收一点、不挪
  fit(poses, L, m, lo, hi) {
    const o = { x: 0, up: -9, dn: -9 }, fov = Math.max(...poses.map((q) => q.fov)), k = (t) => Math.atan(t) * 2 / D / fov; for (const q of poses) reach(q, L.P, L.I, o);
    const n = k(Math.max(o.x / (this.asp * m.x), (o.up + o.dn) / (m.up + m.dn))); if (n > (hi || 1)) return { k: hi || 1, v: 0 };
    const z = Math.max(lo, n), t = Math.tan(fov * z * D / 2); return { k: z, v: Math.max(-0.3, Math.min(0.3, (m.up - m.dn) / 2 - (o.up - o.dn) / 2 / t)) };
  }
  // 整辆车：车身上的点，加四个轮子着地的地方（越野车底盘高，光看车身会把轮子裁掉）
  get car() {
    const P = this.s.pk.probe; if (this.of !== P) { this.of = P; const L = []; for (const i of thin(Array.from({ length: P.count }, (_, i) => i), 500)) L.push(P.P[i * 3], P.P[i * 3 + 1], P.P[i * 3 + 2]); for (const w of this.s.pk.h.wheels) L.push(w.c[0], w.c[1] - w.r, w.c[2]); this.all = { P: L, I: Array.from({ length: L.length / 3 }, (_, i) => i) }; }
    return this.all;
  }
  // 界面从底下往上占了 h：那条线以上才放车
  floor(h) { const H = this.hud; return 2 * (H.box.b - h) / H.h - 1; }
  want(i, tour) {
    const s = this.s, t = s.task, H = HERO[s.key], B = this.hud.box, h = this.hud.h;
    if (i.ask) { const d = Math.hypot(...sub(H.p, H.t)) + 0.1; return this.fit([17, 30, 43].map((a) => poseAz(a, 7, d, [0, H.t[1], H.t[2]], H.fov)), this.car, { x: 0.74, up: 0.78, dn: this.floor(146) }, 0.5); }
    if (i.end) {
      if (tour.o) return this.fit([tour.pose({ az: 90, el: 8, d: 6 })], this.car, { x: 0.9, up: 0.8, dn: this.floor(156) }, 0.6);
      const c = tour.on && tour.i >= 0 ? tour.L[tour.i] : null;
      if (c) return c.int || c.bay ? { k: 1, v: 0 } : this.fit([c.a, c.n[c.n.length - 1]], this.car, { x: 0.8, up: 0.8, dn: this.floor(156) }, 0.55, 0.86);
      // 从车门还是后备箱出来，停的地方不一样，按镜头要去的那处算。评级大字挂在车顶上方，给它让开
      const R = s.rail, q = R.moving && R.L ? R.L[R.L.length - 1] : R.cur; return this.fit([q], this.car, { x: 0.74, up: 1 - 2 * (B.t + (B.b - B.t) * 0.385) / h, dn: 0.8 }, 0.55);
    }
    if (t.sp === 'int') return { k: 1, v: 0 };
    const P = s.probeOf(t), wide = t.sp === 'ext' && t.cam.id[0] === 'q' && t.cam.id.length === 3;
    return this.fit([s.camOf(t)], wide ? this.car : { P: P.P, I: thin(P.list(t.bit, 0), 400) }, t.sp === 'wheel' ? { x: 0.8, up: 0.74, dn: 0.74 } : { x: wide ? 0.88 : 0.8, up: 0.8, dn: 0.82 }, 0.5);
  }
  update(dt, asp, d) {
    const s = this.s; if (asp <= PHONE) { s.zoom = 1; this.v = 0; this.snap = true; this.shift(); return; }
    this.asp = asp; const i = d.info, T = d.tour, key = [s.key, asp.toFixed(2), this.hud.h | 0, i.ask || i.end ? [this.hud.box.t | 0, this.hud.box.b | 0] : 0, i.ask, i.end, i.end ? [T.on, T.i, !!T.o] : s.k].join();
    if (key !== this.key) { this.key = key; this.g = this.want(i, T); }
    // 巡游换镜是黑场，灯熄着、车库盖着时也看不见：直接到位
    const shot = i.end && T.on ? T.i : null, cut = shot !== null && shot !== this.shot && shot >= 0; this.shot = shot;
    if (this.snap || cut || i.swap && s.v.U.shared.uLamp.value < 0.02 || i.cab) { s.zoom = this.g.k; this.v = this.g.v; this.snap = false; } else { const e = Math.min(1, dt * 1.8); s.zoom += (this.g.k - s.zoom) * e; this.v += (this.g.v - this.v) * e; }
    this.shift();
  }
  // 画面整体往上挪 v（半个屏高为 1）。挪的是取景框，透视不变
  shift() { const C = this.s.v.camera, v = Math.abs(this.v) < 0.001 ? 0 : this.v, a = this.asp; if (v === this.at && (!v || a === this.aa)) return; if (Math.abs(v - this.at) < 2e-4 && a === this.aa && v) return; this.at = v; this.aa = a; if (v) C.setViewOffset(a, 1, 0, v / 2, a, 1); else C.clearViewOffset(); }
}
