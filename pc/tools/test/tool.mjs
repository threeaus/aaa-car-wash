// tool.mjs <车> <状态,…> [格数]：手里的工具沿同一条路线走，新旧两种抗锯齿各拍一张，看轮廓和布纹
import { boot, bot, setCar, stocked } from './lib.mjs';
const AT = { jet: [0], wheel: [1, undefined, 1], foam: [2], mitt: [3], rinse: [4], towel: [5], vac: [7], bay: [8] };
export default async (c) => {
  const p = c.page, sh = await boot(c), [car = 'sedan', L = 'towel', C = 'n,o'] = c.args; if (car !== 'sedan') await setCar(p, car); await stocked(p); await bot(p);
  for (const n of L.split(',')) {
    const [st, ph, oi = 0] = AT[n]; await p.evaluate(([st, ph, oi]) => { const T = __gameApp.s.tasks; ST(T.findIndex((t) => t.st === st && (ph === undefined || t.ph === ph)), oi, 40, 2); PROBES(); }, [st, ph, oi]); await stocked(p);
    for (const v of C.split(',')) for (const mv of [1, 0]) {
      await p.evaluate(([v, mv]) => { const G = __gameApp, A = G.active, P = G.view.post; P.use({ taa: v !== 'o' }); P.setSamples(v === 'o' ? 4 : 0); const inp = (t, x, y) => A.input(t, x, y, (x + 1) / 2 * G.hud.w, (1 - y) / 2 * G.hud.h, { pointerId: 1, timeStamp: performance.now(), pointerType: 'mouse' });
        inp('pointerdown', -0.1, -0.25); for (let i = 0; i < 40; i++) { inp('pointermove', -0.1 + i * 0.006, -0.25 + Math.sin(i * 0.1) * 0.05); G.tick(1 / 60, 1, true); } if (!mv) for (let i = 0; i < 24; i++) { inp('pointermove', 0.134, -0.285); G.tick(1 / 60, 1, true); } }, [v, mv]);
      await sh('tool_' + n + '_' + v + (mv ? '_m' : '_s')); await p.evaluate(() => { const G = __gameApp; G.active.input('pointerup', 0, 0, 0, 0, { pointerId: 1, timeStamp: performance.now(), pointerType: 'mouse' }); for (let i = 0; i < 30; i++) G.tick(1 / 60, 1, true); });
    }
  }
};
