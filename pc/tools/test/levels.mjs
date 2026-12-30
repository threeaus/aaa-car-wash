// levels.mjs <车> <状态,…> [档位,…]：同一时刻换着画质档位各拍一张
import { boot, bot, setCar, stocked } from './lib.mjs';
const AT = { jet: [0, 0, 2.2], foam: [2, 0, 1.6], mitt: [3, 0, 2.0], rinse: [4, 0, 2.0], towel: [5, 0, 1.6], oil: [6, 0, 1.0] };
export default async (c) => {
  const p = c.page, sh = await boot(c), [car = 'sedan', L = 'towel', V = '0,3,5'] = c.args; if (car !== 'sedan') await setCar(p, car); await stocked(p); await bot(p); await p.evaluate(() => ST(0, 0, 1, 2));
  for (const n of L.split(',')) { const [st, oi, sec] = AT[n]; await p.evaluate(([st, oi, sec]) => { ST(__gameApp.s.tasks.findIndex((t) => t.st === st), oi, 40, 2); PROBES(); BOT(sec, { until: 1e9 }); }, [st, oi, sec]);
    for (const l of V.split(',')) { await p.evaluate((l) => { __gameApp.view.setLevel(l); for (let i = 0; i < 14; i++) __gameApp.tick(1e-4, 1); }, +l); await sh(n + l); } await p.evaluate(() => LIFT()); }
};
