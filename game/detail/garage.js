import { AM, C, ease, glide, INK, mix, NIGHT, sat, strike } from '../core/ui.js';
import { loadTex } from '../core/assets.js';
import { ORDER, SLOT } from '../core/cars.js';
import { home } from '../core/depot.js';
import { OPS } from '../core/session.js';

export const COUNT = ORDER.length * 4, slotAt = (i) => SLOT.indexOf(ORDER[i >> 2]) * 4 + (i & 3), cellOf = (c) => ORDER.indexOf(SLOT[c >> 2]) * 4 + (c & 3);

// 开洗前选洗法：几格并成一块面板，每格写清大约多少分钟。亮着的一格跟着手指走，抬手就开洗
const PLANS = [['5', '普通洗'], ['6', '精洗'], ['9', '至尊洗']];
export function plans(H, on, n, sel) {
  const a = H.ez('plans', on ? 1 : 0, on ? 7 : 16); if (a < 0.01) return; const W = Math.min(n > 2 ? 360 : 292, H.w - 30), h = 112, x = H.w / 2, y = H.box.b - 112, /* 底下让出一条：抖音详情页的右下角有它自己的音乐开关 */ w = W / n, z = 42, d = H.down && H.down.startsWith('plan') ? +H.down.slice(4) : sel, q = H.ez('plan', d, 18, d);
  H.push(x, y, 0.97 + 0.03 * a, a, 0, (1 - a) * 14); H.rect(x, y, W, h, 18, NIGHT, 0.84); H.rect(x, y, W, h, 18, C, 0.18, { sw: 1 }); H.rect(x - W / 2 + w * (q + 0.5), y, w - 10, h - 10, 13, C, 0.98);
  for (let i = 0; i < n; i++) {
    const [m, s] = PLANS[i], X = x - W / 2 + w * (i + 0.5), c = mix(C, INK, sat(1.3 - Math.abs(q - i) * 1.6)), l = H.wide(m, z), v = H.wide('约', 13), u = H.wide('分钟', 13, 0.4), L = X - (v + 3 + l + 2 + u) / 2 + v + 3; H.push(X, y, Math.min(1, w / 124)); H.text('约', L - v - 3, y - 2, 13, { c, a: 0.8 }); H.text(m, L, y - 2, z, { c }); H.text('分钟', L + l + 2, y - 2, 13, { c, a: 0.8, ls: 0.4 }); H.text(s, X, y + 29.5, 17, { c, al: 0.5, ls: 0.8 }); H.pop();
    if (on && a > 0.4) H.area('plan' + i, X, y, w, h + 8);
  } H.pop();
}

// 色点画的是车漆打了灯以后的样子，不是着色器里的底色
const hex = (s) => [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16) / 255), PAINT = { sedan: ['#1d2f7a', '#7a1320', '#135a3c', '#26262a'], sport: ['#5a1fa8', '#e0bd12', '#b9babc', '#e2551b'], suv: ['#2f5c3c', '#b08a55', '#232427', '#c3c5c7'] };
for (const k in PAINT) PAINT[k] = PAINT[k].map(hex);
// 图里车轮着地处在几成高
const FOOT = 0.71, RATIO = 1200 / 780, RANK = ['S', 'A+', 'A'], DIM = 0.42;
// 车库：上面一张大图是选中的那台，洗过的亮着灯，没洗过的停在暗处，洗到一半的亮到半路；下面换车型、换颜色
export class Garage {
  constructor() { this.T = new Map(); this.a = this.b = -1; this.k = 1; this.n = 0; this.h = null; this.hs = -1; }
  // 图用到才取，留六张，最久没看的先放掉。取不到的隔三秒再试
  need(i) {
    let e = this.T.get(i); if (!e || e.bad && performance.now() - e.bad > 3000) { this.T.set(i, e = { t: null }); const o = e, A = 'show/assets/'; home(A).then(() => loadTex(`${A}${ORDER[i >> 2]}${i & 3}.jpg`, { mip: false })).then((t) => { o.t = t; }).catch(() => { o.bad = performance.now(); }); }
    e.at = ++this.n; if (this.T.size > 6) { let k = -1, m = 1e9; for (const [j, q] of this.T) if (q.at < m && j !== this.a && j !== this.b) { m = q.at; k = j; } if (k >= 0) { this.T.get(k).t?.dispose(); this.T.delete(k); } } return e.t;
  }
  // o = { got 洗过的编号, rank, lot 没洗完的记录, sel 选中, fresh 刚洗好头一回进来看的, t 打开了几秒 }
  draw(H, o, on) {
    const a = H.ez('cab', on ? 1 : 0, on ? 13 : 9); if (a < 0.01) { if (this.b >= 0) { for (const [i, e] of this.T) if (i !== this.b) { e.t?.dispose(); this.T.delete(i); } this.a = this.b = -1; H.mat.uniforms.tP.value = H.mat.uniforms.tQ.value = null; } return; } /* 关上就只留最后看的那张 */ const B = H.box, X = H.w / 2, W = H.w, dt = H.dt, m = o.sel >> 2, key = ORDER[m], have = (i) => o.got.has(slotAt(i)), rec = (i) => o.lot[slotAt(i)], part = (i) => { const r = rec(i); return r ? Math.max(0.04, r.w / 1000) : 0; }, half = rec(o.sel), U = H.mat.uniforms, w3 = Math.min(112, (W - 92) / 2.6);
    // 换车时两张图叠着化过去；手快连点几下，就赶紧化完这张再化下一张
    if (this.b !== o.sel && this.k >= 1 && this.need(o.sel)) { this.a = this.b; this.b = o.sel; this.k = this.a < 0 ? 1 : 0; } if (this.b >= 0) { this.need(this.b); if (this.a >= 0) this.need(this.a); } if (this.k < 1) { this.k = Math.min(1, this.k + dt / (this.b !== o.sel ? 0.12 : 0.42)); H.live = true; } if (this.k >= 1 && o.t > 0.5) for (let i = 1; i < 4; i++) if (!this.T.get(m * 4 + (o.sel + i & 3))) { this.need(m * 4 + (o.sel + i & 3)); break; }
    H.push(0, 0, 1, a); H.rect(X, H.h / 2, W + 4, H.h + 4, 0, NIGHT);
    if (this.b >= 0) { const lamp = (i) => { if (i < 0) return 0; const g = have(i) ? 1 : DIM + (1 - DIM) * 0.6 * part(i); return i !== o.fresh ? g : 0.16 + (g - 0.16) * strike(o.t - 0.55); }, P = this.T.get(this.a), Q = this.T.get(this.b), foot = B.b - 246, s = Math.max(1, Math.min(1.14, foot / (FOOT * W * RATIO))), h = W * RATIO * s, y = Math.min(0, foot - FOOT * h), k = glide(this.k); U.tP.value = P ? P.t : null; U.tQ.value = Q ? Q.t : null; if (U.tQ.value) H.photo(X + Math.min(0.045, (s - 1) / 2) * W, y + h / 2, W * s, h, [0, 1, 1, 0], U.tP.value ? k : 1, lamp(this.a), lamp(this.b), H.ez('ph', 1, 8)); if (this.b === o.fresh && o.t < 1.4) H.live = true; }
    const z = H.ez('half', half ? 1 : 0, half ? 10 : 16); /* 左上角有字时顶上多压一点，不然字和灯线搅在一起 */ H.fade(0, B.t + 130 + 60 * z, NIGHT, 0.62 + 0.32 * z); const y1 = B.b - 150; H.fade(y1, B.b - 450, NIGHT, 1); H.rect(X, (y1 + H.h + 4) / 2, W + 4, H.h + 4 - y1, 0, NIGHT);
    const row = (i, f) => { const u = ease((o.t - 0.06 - i * 0.07) / 0.55); if (u < 1) H.live = true; H.push(0, 0, 1, u, 0, (1 - u) * 16); f(); H.pop(); };
    row(0, () => ORDER.forEach((k, i) => { const x = X + (i - 1) * w3, y = B.b - 224, s = H.ez('m' + i, i === m ? 1 : 0, 12, i === m ? 1 : 0); H.sprite(k, x, y, 1, C, 0.36 + 0.64 * s); for (let j = 0; j < 4; j++) { const g = have(i * 4 + j), X0 = x - 16.5 + j * 11, q = part(i * 4 + j); H.rect(X0, y + 28, 8.5, 2, 1, g ? AM : C, g ? 0.6 + 0.4 * s : 0.2); if (q && !g) H.rect(X0 - 4.25 + 4.25 * q, y + 28, 8.5 * q, 2, 1, AM, 0.6 + 0.4 * s); } if (on) H.area('m' + i, x, y + 4, w3, 74); }));
    row(1, () => PAINT[key].forEach((c, j) => { const x = X + (j - 1.5) * 62, y = B.b - 144, i = m * 4 + j, s = H.ez('c' + i, i === o.sel ? 1 : 0, 14, i === o.sel ? 1 : 0), r = o.rank[slotAt(i)], g = c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11 > 0.42; H.push(x, y, 1 - 0.06 * H.ez('d' + j, H.down === 'c' + j ? 1 : 0, 26)); H.disc(x, y, 17, c); H.disc(x, y, 17, C, 0.18, { sw: 1 }); if (part(i)) { H.ring(x, y, 27, 2, C, 0.16); H.ring(x, y, 27, 2, AM, 1, 0, part(i)); } if (s > 0.01) H.ring(x, y, 22 + 5 * (1 - s), 1.6, C, s); if (have(i) && r >= 0) H.text(RANK[r], x, y + 4.8, 13, { al: 0.5, c: g ? INK : C }); H.pop(); if (on) H.area('c' + j, x, y, 62, 56); }));
    // 按钮这一排让开右下角：那儿有抖音自己的音乐开关
    const h = have(o.sel), t = half ? '继续洗' : h ? '再洗一次' : '洗这辆', cw = H.ctaW(t), Y = B.b - 72, g1 = H.ghostW('重新洗') + 12, g2 = H.ghostW('观赏') + 12, k1 = g1 * H.ez('g1', half ? 1 : 0, 14, half ? 1 : 0), k2 = g2 * H.ez('g2', h ? 1 : 0, 14, h ? 1 : 0), q = X - (k1 + k2) / 2, R = q + cw / 2 + 12;
    row(2, () => { H.cta('wash', t, q, Y, { show: on }); H.ghost('anew', '重新洗', R + (g1 - 12) / 2, Y, { show: on && !!half }); H.ghost('view', '观赏', R + k1 + (g2 - 12) / 2, Y, { show: on && h }); });
    // 没洗完的：左上角还是洗车时那只表盘，一圈是整辆洗到哪了，旁边是停在哪道工序
    if (half) { this.h = half; this.hs = o.sel; } const n = this.h && OPS[this.h.op];
    if (z > 0.01) { const x = B.l + 26, y = B.t + 24; H.push(x, y, 0.92 + 0.08 * z, z); H.disc(x, y, 20, NIGHT, 0.4, { soft: 13 }); H.ring(x, y, 25, 2.4, C, 0.18); H.ring(x, y, 25, 2.4, AM, 1, 0, H.ez('hw', part(this.hs) || this.h.w / 1000, 7)); H.rim(x, y, 15, 0, 0.8); H.pop(); if (n) H.text(n.name, B.l + 65, B.t + 31.4, 21, { ls: 0.8, a: z * H.ez('hs' + this.hs, 1, 10) }); }
    H.cross('close', B.r - 20, B.t + 24, on); H.pop();
  }
}
