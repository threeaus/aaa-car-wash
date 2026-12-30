// 打开、记下首帧和可玩时间，拍一张
import { S, ready } from './lib.mjs';
export default async (c) => { const { page: p } = c, t0 = Date.now(); await p.goto(c.url); await c.sleep(700); await p.screenshot({ path: S + 'first0.png' }); await ready(p, 60000); console.log('可玩', Date.now() - t0, 'ms'); await c.sleep(1500); await p.screenshot({ path: S + 'first1.png' }); console.log(await p.evaluate(() => JSON.stringify({ gpu: __gameApp.view.gpu, tier: __gameApp.view.tier, lv: __gameApp.view.level, res: __gameApp.view.U.shared.uRes.value, work: __gameApp.pacer.work, ready: __dy.ready, packs: __dy.packs }))); };
