// cold.mjs [车]：不预热，从刚能玩那一刻起用真实时钟操作，记下每一次超过 30 毫秒的停顿和当时在干什么。要独占显卡（SOLO=1）
import { ready } from './lib.mjs';
export default async (c) => {
  const p = c.page; await p.addInitScript(() => { window.__LONG = []; let last = 0, t0 = 0; const P = WebGL2RenderingContext.prototype, L = P.linkProgram; window.__LK = 0; P.linkProgram = function (q) { window.__LK++; return L.call(this, q); }; const f = (t) => { const G = window.__gameApp; if (G && G.ready) { if (!t0) { t0 = t; window.__T0 = t; } else if (t - last > 30) __LONG.push([+((t - t0) / 1000).toFixed(2), Math.round(t - last), window.__DO || '', window.__LK]); } last = t; requestAnimationFrame(f); }; requestAnimationFrame(f); });
  await p.goto(c.url); await ready(p);
  const r = await p.evaluate(() => new Promise((ok) => {
    const G = __gameApp, A = G.active, inp = (t, x, y) => A.input(t, x, y, (x + 1) / 2 * G.hud.w, (1 - y) / 2 * G.hud.h, { pointerId: 1, timeStamp: performance.now(), pointerType: 'mouse' }), T = G.s.tasks;
    // 每道工序：跳过去，洗 2 秒
    const find = (st, ph) => T.findIndex((t) => t.st === st && (ph === undefined || t.ph === ph)); const Q = [['喷水', null], ['铁锈', [find(1), 0]], ['刷轮', [find(1), 1]], ['喷沫', [find(2), 0]], ['手套', [find(3), 0]], ['冲洗', [find(4), 0]], ['毛巾', [find(5), 0]], ['抹油', [find(6), 0]]]; let i = -1, t1 = 0, on = false; const t0 = performance.now();
    const f = () => { const t = performance.now(); if (i < 0 || t - t1 > 2600) { if (on) { inp('pointerup', 0, 0); on = false; } i++; t1 = t; if (i >= Q.length) { ok({ long: __LONG, programs: __LK, level: G.view.level, sec: +((t - t0) / 1000).toFixed(1) }); return; } window.__DO = Q[i][0]; if (Q[i][1] && Q[i][1][0] >= 0) { A.jump(Q[i][1][0], Q[i][1][1]); G.lens.snap = true; } }
      const a = (t - t1) / 1000; if (a > 0.5 && !on) { inp('pointerdown', 0, 0); on = true; } else if (on) inp('pointermove', Math.sin(a * 1.7) * 0.4, Math.cos(a * 1.1) * 0.3); requestAnimationFrame(f); }; requestAnimationFrame(f);
  })); console.log('总程序', r.programs, '档位', r.level, r.sec, '秒'); for (const l of r.long) console.log(l.join('  '));
};
