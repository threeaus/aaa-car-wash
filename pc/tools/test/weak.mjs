// weak.mjs [显卡名] [车] [工序,…]：假装是另一块显卡，看起步档位、着色器、画面。默认老核显
import { boot, bot, setCar, stocked } from './lib.mjs';
const AT = { jet: [0, 0, 1.6], foam: [2, 0, 1.4], rinse: [4, 0, 1.4], towel: [5, 0, 1.2], oil: [6, 0, 0.8] };
export default async (c) => {
  const p = c.page, [gpu = 'ANGLE (Intel, Intel(R) HD Graphics 620 Direct3D11)', car = 'sedan', L = 'jet,foam,towel'] = c.args;
  if (gpu !== '-') await p.addInitScript((n) => { const P = WebGL2RenderingContext.prototype, g = P.getParameter; P.getParameter = function (k) { return k === 37446 ? n : g.call(this, k); }; }, gpu);
  const sh = await boot(c), t0 = Date.now(); console.log('显卡', await p.evaluate(() => { const V = __gameApp.view; return JSON.stringify({ gpu: V.gpu, level: V.level, tier: V.tier, scale: V.scale }); })); if (car !== 'sedan') await setCar(p, car); await stocked(p); await bot(p); await p.evaluate(() => ST(0, 0, 1, 2));
  for (const n of L.split(',')) { const [st, oi, sec] = AT[n]; await p.evaluate(([st, oi, sec]) => { ST(__gameApp.s.tasks.findIndex((t) => t.st === st), oi, 40, 2); PROBES(); BOT(sec, { until: 1e9 }); for (let i = 0; i < 10; i++) __gameApp.tick(1e-4, 1); }, [st, oi, sec]); await sh(n); await p.evaluate(() => LIFT()); console.log(n, ((Date.now() - t0) / 1000).toFixed(1) + ' 秒'); }
};
