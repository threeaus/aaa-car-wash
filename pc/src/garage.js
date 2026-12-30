import { AM, C, ease, glide, INK, NIGHT, strike } from './core/ui.js';
import { loadTex } from './core/assets.js';
import { ORDER } from './core/cars.js';
import { OPS } from './core/session.js';
import { Garage as Base, plans as panel, slotAt } from './detail/garage.js';
import { form } from './hud.js';
export { COUNT, slotAt, cellOf } from './detail/garage.js';

// 底下不用给别人的按钮让地方，整体往下放
const down = (H, d, f) => { const b = H.box; H.box = { ...b, b: b.b + d }; f(); H.box = b; };
export const plans = (H, on, n, sel) => down(H, 40, () => panel(H, on, n, sel));

// 下面几样抖音版没有导出，改了要一起改：车漆打了灯的颜色、评级、没洗过的亮几成
const hex = (s) => [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16) / 255), PAINT = { sedan: ['#1d2f7a', '#7a1320', '#135a3c', '#26262a'], sport: ['#5a1fa8', '#e0bd12', '#b9babc', '#e2551b'], suv: ['#2f5c3c', '#b08a55', '#232427', '#c3c5c7'] }, RANK = ['S', 'A+', 'A'], DIM = 0.62;
for (const k in PAINT) PAINT[k] = PAINT[k].map(hex);
// 横版照片的宽高比、车轮着地在几成高
const RATIO = 1.6, FOOT = 0.80;

export class Garage extends Base {
  constructor() { super(); this.land = form.wide; }
  drop() { for (const e of this.T.values()) { e.off = true; if (e.t) e.t.dispose(); } this.T.clear(); this.a = this.b = -1; this.k = 1; }
  // 横竖两套照片，转了屏就换一套；留六张、取不到隔三秒再试，跟竖屏那套一样
  need(i) {
    if (this.land !== form.wide) { this.land = form.wide; this.drop(); } if (!this.land) return super.need(i);
    let e = this.T.get(i); if (!e || e.bad && performance.now() - e.bad > 3000) { const o = e = { t: null }; this.T.set(i, e); loadTex(`bili/show-${ORDER[i >> 2]}${i & 3}.jpg`, { mip: false }).then((t) => { if (o.off) t.dispose(); else o.t = t; }).catch(() => { o.bad = performance.now(); }); }
    e.at = ++this.n; if (this.T.size > 6) { let k = -1, m = 1e9; for (const [j, q] of this.T) if (q.at < m && j !== this.a && j !== this.b) { m = q.at; k = j; } if (k >= 0) { const q = this.T.get(k); q.off = true; if (q.t) q.t.dispose(); this.T.delete(k); } } return e.t;
  }
  draw(H, o, on) { this.need(o.sel); if (this.land) this.wide(H, o, on); else down(H, 28, () => super.draw(H, o, on)); }
  // 横屏：照片铺满，底下一排，左边挑车型，中间挑车漆，右边是按钮
  wide(H, o, on) {
    const U = H.mat.uniforms, a = H.ez('cab', on ? 1 : 0, on ? 13 : 9); if (a < 0.01) { if (this.b < 0) return; for (const [i, e] of this.T) if (i !== this.b) { e.off = true; if (e.t) e.t.dispose(); this.T.delete(i); } this.a = this.b = -1; U.tP.value = U.tQ.value = null; return; }
    const B = H.box, W = H.w, X = W / 2, Y = B.b - 32, m = o.sel >> 2, key = ORDER[m], have = (i) => o.got.has(slotAt(i)), rec = (i) => o.lot[slotAt(i)], part = (i) => { const r = rec(i); return r ? Math.max(0.04, r.w / 1000) : 0; }, half = rec(o.sel);
    // 换车时两张图叠着化过去；手快连点几下，就赶紧化完这张再化下一张。闲下来把这款车别的颜色也取好
    if (this.b !== o.sel && this.k >= 1 && this.need(o.sel)) { this.a = this.b; this.b = o.sel; this.k = this.a < 0 ? 1 : 0; } if (this.b >= 0) { this.need(this.b); if (this.a >= 0) this.need(this.a); } if (this.k < 1) { this.k = Math.min(1, this.k + H.dt / (this.b !== o.sel ? 0.12 : 0.42)); H.live = true; }
    if (this.k >= 1 && o.t > 0.5) for (let i = 1; i < 4; i++) if (!this.T.get(m * 4 + (o.sel + i & 3))) { this.need(m * 4 + (o.sel + i & 3)); break; }
    H.push(0, 0, 1, a); H.rect(X, H.h / 2, W + 4, H.h + 4, 0, NIGHT);
    if (this.b >= 0) {
      const lamp = (i) => { if (i < 0) return 0; const g = have(i) ? 1 : DIM + (1 - DIM) * 0.6 * part(i); return i !== o.fresh ? g : 0.16 + (g - 0.16) * strike(o.t - 0.55); }, P = this.T.get(this.a), Q = this.T.get(this.b);
      // 按窗口铺满；车轮别压到底下那一排
      const h = Math.max(H.h, W / RATIO), y = Math.max(H.h - h, Math.min(0, Y - 58 - FOOT * h)); U.tP.value = P ? P.t : null; U.tQ.value = Q ? Q.t : null; if (U.tQ.value) H.photo(X, y + h / 2, h * RATIO, h, [0, 1, 1, 0], U.tP.value ? glide(this.k) : 1, lamp(this.a), lamp(this.b), H.ez('ph', 1, 8)); if (this.b === o.fresh && o.t < 1.4) H.live = true;
    }
    const z = H.ez('half', half ? 1 : 0, half ? 10 : 16); H.fade(0, B.t + 130 + 60 * z, NIGHT, 0.5 + 0.4 * z); H.fade(H.h, B.b - 210, NIGHT, 0.96);
    const row = (i, f) => { const u = ease((o.t - 0.06 - i * 0.07) / 0.55); if (u < 1) H.live = true; H.push(0, 0, 1, u, 0, (1 - u) * 16); f(); H.pop(); };
    // 窗口窄就挨紧些；中间那组摆在正中，摆不下才往左靠
    const v = Math.max(0, Math.min(1, (W - 880) / 220)), w3 = 98 + 14 * v, w4 = 52 + 10 * v, L = B.l + 88 + w3 * 2, R0 = B.r - 306, hw = w4 * 1.5 + 27, mid = X - hw > L + 20 && X + hw < R0 - 20 ? X : (L + R0) / 2;
    row(0, () => ORDER.forEach((k, i) => { const x = B.l + 44 + i * w3, s = H.ez('m' + i, i === m ? 1 : 0, 12, i === m ? 1 : 0), v = H.ez('vm' + i, H.hov === 'm' + i ? 1 : 0, 16); H.sprite(k, x, Y - 8 - 2 * v * (1 - s), 1, C, 0.42 + 0.58 * Math.max(s, v * 0.6)); for (let j = 0; j < 4; j++) { const g = have(i * 4 + j), X0 = x - 16.5 + j * 11, q = part(i * 4 + j); H.rect(X0, Y + 20, 8.5, 2, 1, g ? AM : C, g ? 0.6 + 0.4 * s : 0.24); if (q && !g) H.rect(X0 - 4.25 + 4.25 * q, Y + 20, 8.5 * q, 2, 1, AM, 0.6 + 0.4 * s); } if (on) H.area('m' + i, x, Y, w3, 74); }));
    row(1, () => PAINT[key].forEach((c, j) => { const x = mid + (j - 1.5) * w4, i = m * 4 + j, s = H.ez('c' + i, i === o.sel ? 1 : 0, 14, i === o.sel ? 1 : 0), r = o.rank[slotAt(i)], g = c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11 > 0.42; H.push(x, Y, 1 - 0.06 * H.ez('d' + j, H.down === 'c' + j ? 1 : 0, 26) + 0.10 * H.ez('vc' + j, H.hov === 'c' + j ? 1 : 0, 18)); H.disc(x, Y, 17, c); H.disc(x, Y, 17, C, 0.18, { sw: 1 }); if (part(i)) { H.ring(x, Y, 27, 2, C, 0.16); H.ring(x, Y, 27, 2, AM, 1, 0, part(i)); } if (s > 0.01) H.ring(x, Y, 22 + 5 * (1 - s), 1.6, C, s); if (have(i) && r >= 0) H.text(RANK[r], x, Y + 4.8, 13, { al: 0.5, c: g ? INK : C }); H.pop(); if (on) H.area('c' + j, x, Y, w4, 60); }));
    const h = have(o.sel), t = half ? '继续洗' : h ? '再洗一次' : '洗这辆', cw = H.ctaW(t), g1 = H.ghostW('重新洗'), g2 = H.ghostW('观赏'), k1 = (g1 + 12) * H.ez('g1', half ? 1 : 0, 14, half ? 1 : 0), E = B.r - cw - 12;
    row(2, () => { H.cta('wash', t, B.r - cw / 2, Y, { show: on }); H.ghost('anew', '重新洗', E - g1 / 2, Y, { show: on && !!half }); H.ghost('view', '观赏', E - k1 - g2 / 2, Y, { show: on && h }); });
    // 没洗完的：左上角还是洗车时那只表盘，旁边是停在哪道工序
    if (half) { this.h = half; this.hs = o.sel; } const n = this.h && OPS[this.h.op];
    if (z > 0.01) { const x = B.l + 26, y = B.t + 24; H.push(x, y, 0.92 + 0.08 * z, z); H.disc(x, y, 20, NIGHT, 0.4, { soft: 13 }); H.ring(x, y, 25, 2.4, C, 0.18); H.ring(x, y, 25, 2.4, AM, 1, 0, H.ez('hw', part(this.hs) || this.h.w / 1000, 7)); H.rim(x, y, 15, 0, 0.8); H.pop(); if (n) H.text(n.name, B.l + 65, B.t + 31.4, 21, { ls: 0.8, a: z * H.ez('hs' + this.hs, 1, 10) }); }
    H.cross('close', B.r - 20, B.t + 24, on); H.pop();
  }
}
