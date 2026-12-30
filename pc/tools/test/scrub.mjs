// scrub.mjs <车> <ph> [st]：看车内某道工序在每个机位上工具有没有出来、提示圈落在哪
import { boot, bot, setCar, stocked } from './lib.mjs';
export default async (c) => {
  const p = c.page, sh = await boot(c), [car = 'sport', ph = '2', st = '7', n = '4'] = c.args; if (car !== 'sedan') await setCar(p, car); await stocked(p); await bot(p); await p.evaluate(() => ST(0, 0, 1, 2));
  const L = await p.evaluate(([ph, st]) => __gameApp.s.tasks.map((t, i) => [i, t.st, t.ph, t.cam.id]).filter((a) => a[1] === st && a[2] === ph), [+ph, +st]); console.log(JSON.stringify(L));
  for (const [i, , , id] of L.slice(0, +n)) { await p.evaluate((i) => { ST(i, 0, 40, 2); PROBES(); }, i); await stocked(p); const r = await p.evaluate(() => { BOT(1.4, { until: 1e9 }); const s = __gameApp.s; __gameApp.tick(1 / 60, 1); return { op: s.opId, down: s.down, m: +s.measure().toFixed(2), ptr: s.ptr.map((v) => +v.toFixed(2)), at: s.at.toArray().map((v) => +v.toFixed(2)) }; }); console.log(id, JSON.stringify(r)); await sh(car[0] + car[1] + '_s' + ph + '_' + id); await p.evaluate(() => LIFT()); }
};
