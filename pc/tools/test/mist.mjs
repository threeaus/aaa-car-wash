// mist.mjs [车]：真实时钟下按住水枪不放，1/3/8/15 秒各拍一张，看水汽罩得重不重
import { S, ready, setCar } from './lib.mjs';
export default async (c) => { const p = c.page, T = process.env.TAG || '', [car = 'sedan'] = c.args; await p.goto(c.url); await ready(p); await c.sleep(900);
  await p.evaluate(() => { const G = __gameApp; G.active.jump(0, 0, 2); G.s.measure = () => 0; }); await c.sleep(900); const X = c.W * 0.5, Y = c.H * 0.5; await p.mouse.move(X, Y); await p.mouse.down(); const t0 = Date.now(), at = [1, 3, 8, 15]; let i = 0;
  while (at.length) { const t = (Date.now() - t0) / 1000; await p.mouse.move(X + c.W * 0.2 * Math.sin(t * 1.1), Y + c.H * 0.16 * Math.sin(t * 0.73)); await c.sleep(16); if (t > at[0]) { const n = at.shift(); await p.screenshot({ path: S + T + 'mist' + n + '.png' }); console.log(n + ' 秒 水汽', await p.evaluate(() => __gameApp.view.post.fog.uMist.value.w.toFixed(3))); } } await p.mouse.up(); };
