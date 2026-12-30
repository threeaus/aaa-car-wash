// look.mjs <车> <状态,…> [页面里先跑的代码]：拍几个状态，供调画面用
import { boot, S, bot, setCar, stocked } from './lib.mjs';
const AT = { jet: [0, undefined, 0, 2.2], jet0: [0, undefined, 0, 0], wheel: [1, undefined, 1, 1.2], iron: [1, undefined, 0, 1.0], foam: [2, undefined, 0, 1.6], mitt: [3, undefined, 0, 2.0], rinse: [4, undefined, 0, 2.0], towel: [5, undefined, 0, 1.6], oil: [6, undefined, 0, 1.0], vac: [7, undefined, 1, 1.4], wipe: [7, 3, 0, 1.4], bay: [8, undefined, 0, 1.2] };
export default async (c) => {
  const p = c.page, sh = await boot(c), [car = 'sedan', L = 'jet', js] = c.args; if (car !== 'sedan') await setCar(p, car); await stocked(p); await bot(p); await p.evaluate(() => ST(0, 0, 1, 2)); /* 先换成至尊档，工序编号才对得上 */ if (js) await p.evaluate(js);
  for (const q of L.split(',')) { const [n, off = 0] = q.split('+'); if (n === 'end') { await p.evaluate(() => { const G = __gameApp; ST(G.s.tasks.length - 1, 0, 2, 2); G.s.polish(2); G.active.finish(); for (let i = 0; i < 400; i++) G.tick(1 / 60, 1, false); G.tick(1 / 60, 1); }); await sh('end'); continue; }
    const [st, ph, oi, sec] = AT[n]; await p.evaluate(([st, ph, oi, off]) => { const T = __gameApp.s.tasks; ST(T.findIndex((t) => t.st === st && (ph === undefined || t.ph === ph)) + off, oi, 40, 2); PROBES(); }, [st, ph, oi, +off]); await stocked(p); await p.evaluate((s) => { if (s) BOT(s, { until: 1e9 }); __gameApp.tick(1 / 60, 1); }, sec); if (js) await p.evaluate(js); await p.evaluate(() => __gameApp.tick(1 / 60, 1)); await sh(car[0] + car[1] + '_' + n + (off || '')); await p.evaluate(() => LIFT()); }
};
