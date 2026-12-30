// climb.mjs [起始档位] [秒]：真实时钟下从低档放手，看画质自己升不升得回来、升的时候卡不卡。要独占显卡（SOLO=1）
import { boot, bot, stocked } from './lib.mjs';
export default async (c) => {
  const p = c.page; await boot(c); await stocked(p); const [lv = '3', sec = '30'] = c.args;
  const r = await p.evaluate(([lv, sec]) => new Promise((ok) => {
    const G = __gameApp, V = G.view, L = [], F = []; V.setLevel(lv); G.pacer.work = 0; G.manual(false); let t0 = 0, last = 0, cur = lv; const A = G.active, inp = (t, x, y) => A.input(t, x, y, (x + 1) / 2 * G.hud.w, (1 - y) / 2 * G.hud.h, { pointerId: 1, timeStamp: performance.now(), pointerType: 'mouse' }); let on = false;
    const f = (t) => { if (!t0) t0 = last = t; const d = t - last; last = t; if (V.level !== cur) { cur = V.level; L.push([+((t - t0) / 1000).toFixed(1), cur, 0]); } if (L.length && t - t0 - L[L.length - 1][0] * 1000 < 700) L[L.length - 1][2] = Math.max(L[L.length - 1][2], Math.round(d)); F.push(d);
      // 每 3 秒里洗 2 秒、停 1 秒
      const a = (t - t0) / 1000, w = a % 3 < 2; if (w !== on) { inp(w ? 'pointerdown' : 'pointerup', 0, 0); on = w; } else if (on) inp('pointermove', Math.sin(a * 1.7) * 0.45, Math.cos(a * 1.1) * 0.35);
      if (t - t0 < sec * 1000) requestAnimationFrame(f); else { G.manual(true); F.sort((x, y) => x - y); ok({ from: lv, to: V.level, steps: L, p99: F[F.length * 0.99 | 0].toFixed(1), max: F[F.length - 1].toFixed(1), timer: !!G.pacer.tq, tried: G.pacer.tried }); } }; requestAnimationFrame(f);
  }), [+lv, +sec]); console.log(JSON.stringify(r));
};
