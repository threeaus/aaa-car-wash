// tour1.mjs <车> [洗法] [js]：收工后的几个展示镜头
import { boot, bot, setCar, stocked } from './lib.mjs';
export default async (c) => { const p = c.page, sh = await boot(c), [car = 'sedan', n = 0, js] = c.args; if (car !== 'sedan' || +n) await setCar(p, car, +n); await stocked(p); await bot(p); if (js) await p.evaluate(js);
  await p.evaluate(() => { const G = __gameApp; ST(G.s.tasks.length - 1, 0, 2, 2); G.s.polish(2); G.active.finish(); for (let i = 0; i < 800; i++) G.tick(1 / 60, 1, false); });
  for (let k = 0; k < 7; k++) { await p.evaluate(() => { for (let i = 0; i < 130; i++) __gameApp.tick(1 / 60, 1, false); for (let i = 0; i < 4; i++) __gameApp.tick(1 / 60, 6); }); if (js) await p.evaluate(js); await p.evaluate(() => __gameApp.tick(1 / 60, 1)); await sh(car + n + '_t' + k); } };
