// inner.mjs <车>：把车内每个机位都拍一张（刚开门脏着的样子和洗好的样子）
import { boot, bot, setCar, stocked } from './lib.mjs';
export default async (c) => {
  const p = c.page, sh = await boot(c), [car = 'sedan', from = '0', to = '99'] = c.args; if (car !== 'sedan') await setCar(p, car); await stocked(p); await bot(p); await p.evaluate(() => ST(0, 0, 1, 2)); /* 先换成至尊档，工序编号才对得上 */
  const L = await p.evaluate(() => { const seen = new Set(); return __gameApp.s.tasks.map((t, i) => [i, t.st, t.cam.id, t.ph, t.ops ? t.ops.map((o) => o.id || o).join('/') : '']).filter((a) => a[1] >= 7 && !seen.has(a[2]) && seen.add(a[2])); }); console.log(JSON.stringify(L));
  for (const [i, , id] of L.slice(+from, +to)) { await p.evaluate((i) => { ST(i, 0, 40, 2); PROBES(); }, i); await stocked(p); await p.evaluate(() => { for (let k = 0; k < 4; k++) __gameApp.tick(1 / 60, 1); }); await sh(car[0] + car[1] + '_' + id); }
};
