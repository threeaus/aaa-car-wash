// perf.mjs <车> <状态,…> [每项秒数] [锁定档位]：真实时钟下跑，量帧间隔、显卡用时、主线程用时。要独占显卡（SOLO=1）
import { boot, bot, setCar, stocked } from './lib.mjs';
const AT = { jet: [0], wheel: [1, undefined, 1], foam: [2], mitt: [3], rinse: [4], towel: [5], vac: [7], bay: [8] };
export default async (c) => {
  const p = c.page; await boot(c); const [car = 'sedan', L = 'jet', sec = 6, lv = ''] = c.args; if (car !== 'sedan') await setCar(p, car); await stocked(p); await bot(p); await p.evaluate(() => ST(0, 0, 1, 2)); /* 先换成至尊档，工序编号才对得上 */
  for (const n of L.split(',')) {
    if (n === 'end') await p.evaluate(() => { const G = __gameApp; ST(G.s.tasks.length - 1, 0, 2, 2); G.s.polish(2); G.active.finish(); for (let i = 0; i < 260; i++) G.tick(1 / 60, 1, false); });
    else { const [st, ph, oi = 0] = AT[n]; await p.evaluate(([st, ph, oi]) => { const T = __gameApp.s.tasks; ST(T.findIndex((t) => t.st === st && (ph === undefined || t.ph === ph)), oi, 40, 2); PROBES(); }, [st, ph, oi]); await stocked(p); await p.evaluate(() => BOT(0.8, { until: 1e9 })); }
    const r = await p.evaluate(([sec, lv, end]) => new Promise((ok) => {
      const G = __gameApp, V = G.view, A = G.active, F = [], C = []; if (lv !== '') { V.setLevel(+lv); } const l0 = V.level, set = V.setLevel; if (lv !== '') V.setLevel = () => false;
      const S = G.s, up = S.update; let cpu = 0; const dr = V.draw; V.draw = function (...a) { const t = performance.now(); dr.apply(V, a); cpu = performance.now() - t; C.push(cpu); };
      G.pacer.work = 0; for (const q of [G.s.pk.probe, G.s.pk.wprobe, G.s.interior && G.s.interior.probe]) if (q && q.mode === 'sync') q.mode = 'async'; G.manual(false); let t0 = 0, last = 0, k = 0; const inp = (t, x, y) => A.input(t, x, y, (x + 1) / 2 * G.hud.w, (1 - y) / 2 * G.hud.h, { pointerId: 1, timeStamp: performance.now(), pointerType: 'mouse' });
      const f = (t) => { if (!t0) { t0 = last = t; if (!end) inp('pointerdown', 0, 0); } else { F.push(t - last); last = t; if (!end) { const a = (t - t0) / 1000; inp('pointermove', Math.sin(a * 1.7) * 0.45, Math.cos(a * 1.1) * 0.35); } } if (t - t0 < sec * 1000) requestAnimationFrame(f); else { if (!end) inp('pointerup', 0, 0); G.manual(true); V.setLevel = set; V.draw = dr; F.sort((a, b) => a - b); C.sort((a, b) => a - b); const m = F.reduce((a, b) => a + b, 0) / F.length; ok({ fps: +(1000 / m).toFixed(1), p95: +F[F.length * 0.95 | 0].toFixed(1), max: +F[F.length - 1].toFixed(1), drawn: C.length, gpu: +G.pacer.work.toFixed(1), cpu50: +C[C.length >> 1].toFixed(1), cpu95: +C[C.length * 0.95 | 0].toFixed(1), lv: l0 + '→' + V.level, res: [V.U.shared.uRes.value.x, V.U.shared.uRes.value.y].join('x'), fx: V.fx.p ? V.fx.p.length : -1, k: G.s.opId }); } }; requestAnimationFrame(f);
    }), [+sec, lv, n === 'end']); console.log(car, n, JSON.stringify(r));
  }
};
