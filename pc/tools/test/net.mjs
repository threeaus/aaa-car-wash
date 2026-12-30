// net.mjs：慢网、偶尔断一下、一直断。看进度线走得顺不顺、断了会不会自己再取、取不到时说不说得清楚
import { S, ready } from './lib.mjs';
export default async (c) => {
  const p = c.page, ok = (n, v, x = '') => console.log(`${v ? '  通过' : '✗ 不对'} ${n} ${x}`);
  await p.addInitScript(() => { window.__K = []; const P = WebGL2RenderingContext.prototype, o = P.uniform4f; P.uniform4f = function (l, a, b, d, e) { if (d === 1 && e >= 1 && b >= 0 && b <= 1 && !(window.__gameApp && __gameApp.ready)) { const L = __K[__K.length - 1]; if (!L || L[1] !== a) __K.push([Math.round(performance.now()), a]); } return o.call(this, l, a, b, d, e); }; });
  const line = async () => { const K = await p.evaluate(() => __K); let gap = 0, back = 0; for (let i = 1; i < K.length; i++) { gap = Math.max(gap, K[i][0] - K[i - 1][0]); if (K[i][1] < K[i - 1][1] - 1e-4) back++; } return { gap, back, n: K.length, at: [0.25, 0.5, 0.75, 0.9].map((v) => (K.find((k) => k[1] >= v) || [0])[0]) }; };
  for (const slow of [1200, 5000]) { const t = Date.now(); await p.goto(c.url + '?slow=' + slow); await ready(p, 60000); const d = Date.now() - t, l = await line(); ok(`每包 ${slow} ms`, d < slow + 2600, `${d} ms 能洗，进度线最长停 ${l.gap} ms，倒退 ${l.back} 次，走到 25/50/75/90% 在 ${l.at.join('/')}`); }
  { const t = Date.now(); await p.goto(c.url + '?slow=300&fail=5'); await ready(p, 60000); ok('断了五次自己接上', true, Date.now() - t + ' ms'); }
  { await p.goto(c.url + '?slow=300&fail=99'); let m = null; for (let i = 0; i < 400 && !m; i++) { m = await p.evaluate(() => window.__dy.state && __dy.state.message); await c.sleep(50); } await c.sleep(700); ok('一直取不到会说清楚', !!m, m); await p.screenshot({ path: S + 'net-fail.png' }); const n = await p.evaluate(() => performance.timeOrigin); await Promise.all([p.waitForNavigation({ timeout: 8000 }), p.mouse.click(c.W / 2, c.H * 0.83)]); ok('点「重新加载」会重来', await p.evaluate(() => performance.timeOrigin) !== n); }
};
