// real.mjs <车>：从喷沫开始让机器人真的洗到冲沫，拍手套擦完、开始冲洗时车身上残沫的样子
import { boot, bot, setCar, stocked } from './lib.mjs';
export default async (c) => {
  const p = c.page, sh = await boot(c), [car = 'sedan'] = c.args; if (car !== 'sedan') await setCar(p, car); await stocked(p); await bot(p);
  await p.evaluate(() => { const T = __gameApp.s.tasks; ST(T.findIndex((t) => t.st === 3), 0, 40, 1); PROBES(); });
  for (let i = 0; i < 40; i++) { const r = await p.evaluate(() => { const s = __gameApp.s, k = s.tasks.findIndex((t) => t.st === 4); if (s.k >= k) return { go: true, k: s.k }; BOT(6, { until: k, v: 2.2 }); return { go: s.k >= k, k: s.k, m: +s.measure().toFixed(2) }; }); if (i === 2) { await p.evaluate(() => __gameApp.tick(1 / 60, 1)); await sh('mid'); } if (r.go) break; }
  await p.evaluate(() => { LIFT(); __gameApp.tick(1 / 60, 90, false); __gameApp.tick(1 / 60, 1); }); await sh('r0'); await p.evaluate(() => { BOT(2, { until: 1e9 }); __gameApp.tick(1 / 60, 1); }); await sh('r1');
};
