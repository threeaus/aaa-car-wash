// assets/ 里的图由平台按需取，可能取不到、来得晚。node cap.mjs dist net.mjs <哪种>：
//   retry  KILL='assets/' KILLN=1      每张头一回都失败：自己再试，换车照常
//   dead   KILL='assets/sport' KILLN=4 换到跑车四回都失败：给「重新加载」，点了能接着换
//   photo  KILL='assets/show_'         车库大图全没有：车库照常能用
//   boot   CAR=sport KILL='assets/sport' KILLN=4  上回停在跑车，开场就取不到：封面上给按钮，点了能进
//   late   NET=700                     每个文件都晚 0.7 秒
import { ARC, REC, host, ready, until } from './kit.mjs';
export default async (c) => { const m = c.args[0], p = c.page, bad = [], out = {}; await host(c, m === 'boot' ? ARC({ car: 'sport', got: [4], lot: { 8: REC(3, 0, 0, 90, 'jet') } }) : ARC({ got: [4] })); const t0 = Date.now(); await p.goto(c.url);
  const tap = (id) => p.evaluate((id) => { const G = __gameApp, h = G.hud.hits.find((h) => h.id === id); if (!h) return 0; const X = h.x + h.w / 2, Y = h.y + h.h / 2; for (const t of ['pointerdown', 'pointerup']) G.active.input(t, X / G.hud.w * 2 - 1, 1 - Y / G.hud.h * 2, X, Y, { pointerId: 9, timeStamp: performance.now(), pointerType: 'touch' }); return 1; }, id), has = (id, ms) => until(c, (id) => __gameApp.hud.hits.some((h) => h.id === id), ms, id), at = () => p.evaluate(() => [__gameApp.s.key, __gameApp.s.k, __gameApp.active.info.swap].join());
  if (m === 'boot') { await ready(c, 30000); out.封面 = await p.evaluate(() => [document.getElementById('boot').className, document.getElementById('tip').textContent, !document.getElementById('again').hidden].join('|')); out.多久 = Date.now() - t0; await p.screenshot({ path: c.out + '/net_boot.png' }); if (!/^stop\|加载没有完成\|true/.test(out.封面)) bad.push('没给按钮'); /* 头一回没走到的图，下一回照样各失败四次 */ out.点了 = 0; while (out.点了 < 5 && (await p.evaluate(() => document.getElementById('boot').className)) !== 'done') { out.点了++; await p.click('#again'); await c.sleep(500); await ready(c, 30000); } await until(c, () => !__gameApp.active.info.swap, 9000); out.再进 = await at(); if (!/^sport,3/.test(out.再进)) bad.push('点了没接上'); }
  else { await ready(c, 30000); out.开场 = Date.now() - t0; await c.sleep(1200); const t = Date.now();
    if (m === 'photo') { await tap('gar'); await c.sleep(1500); if (!(await p.evaluate(() => !!__gameApp.active.info.cab))) bad.push('车库没开'); await tap('m1'); await c.sleep(500); await tap('c2'); await c.sleep(1200); await p.screenshot({ path: c.out + '/net_photo.png' }); await tap('wash'); }
    else await p.evaluate(() => { __gameApp.active.change({ key: 'sport', cars: 2, task: 0, oi: 0, pl: 0, ask: false }); });
    if (m === 'dead') { await has('retry', 30000); out.多久给按钮 = Date.now() - t; await c.sleep(400); await p.screenshot({ path: c.out + '/net_dead.png' }); await tap('retry'); }
    await until(c, () => __gameApp.s.key === 'sport' && !__gameApp.active.info.swap, 30000).catch(() => bad.push('没换到跑车')); out.换车 = Date.now() - t; out.现在 = await at(); await p.screenshot({ path: `${c.out}/net_${m}_end.png` }); }
  const er = await p.evaluate(() => ERRS.slice(0, 4)); bad.push(...er.filter((e) => !(['dead', 'boot'].includes(m) && /加载失败|启动失败/.test(e)))); console.log(bad.length ? '✗' : '✓', m, JSON.stringify(out), bad.join('；')); };
