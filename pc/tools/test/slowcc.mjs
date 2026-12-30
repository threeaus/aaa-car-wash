// slowcc.mjs [最大的一份编多少毫秒=700] [同时编几份=4] [车]：假装这台机器编着色器很慢（Windows 上的浏览器就是），看多久能洗、有没有哪一步逼着主线程干等、车里没编完时进车会不会好好等
import { S, ready } from './lib.mjs';
export default async (c) => {
  const p = c.page, ms = +(c.args[0] || 700), par = +(c.args[1] || 4), car = c.args[2] || 'sedan', T = process.env.TAG || '';
  if (car !== 'sedan') { await p.goto(c.url + 'game.json'); await p.evaluate((car) => sessionStorage.setItem('arc', JSON.stringify({ v: 10, car, cars: 0, nu: 0, fu: 0, t: Date.now(), got: [0], rk: [0], tr: [0], lot: {} })), car); }
  await p.addInitScript(({ ms, par }) => {
    const P = WebGL2RenderingContext.prototype, end = new WeakMap(), len = new WeakMap(), lane = new Array(par).fill(0), now = () => performance.now(), W = window.__CC = { n: 0, cost: 0, end: 0, stall: 0, at: [] };
    const keep = (k, f) => { const o = P[k]; P[k] = function (...a) { return f.call(this, (...b) => o.apply(this, b), ...a); }; };
    keep('shaderSource', (o, s, t) => { len.set(s, t.length); return o(s, t); }); keep('attachShader', (o, q, s) => { len.set(q, Math.max(len.get(q) || 0, len.get(s) || 0)); return o(q, s); });
    keep('linkProgram', (o, q) => { const r = o(q), k = ms * Math.max(0.12, Math.min(1, (len.get(q) || 0) / 16000)), i = lane.indexOf(Math.min(...lane)); lane[i] = Math.max(now(), lane[i]) + k; end.set(q, lane[i]); W.n++; W.cost += k; W.end = Math.max(W.end, lane[i]); return r; });
    const block = (q, who) => { const d = end.get(q) || 0, t = now(); if (q && t < d) { while (now() < d); W.stall += d - t; W.at.push([Math.round(t), who, Math.round(d - t), window.__gameApp && __gameApp.ready ? '玩着' : '加载中', new Error().stack.split('\n').slice(3, 7).map((x) => (/at (\S+)/.exec(x) || [])[1]).join('<')]); } };
    keep('getProgramParameter', (o, q, k) => { if (k === 0x91B1) return now() >= (end.get(q) || 0) && o(q, k); block(q, '查结果'); return o(q, k); });
    keep('useProgram', (o, q) => { block(q, '拿来画'); return o(q); }); keep('getUniformLocation', (o, q, n) => { block(q, '查变量'); return o(q, n); }); keep('getProgramInfoLog', (o, q) => { block(q, '查日志'); return o(q); });
  }, { ms, par });
  const t0 = Date.now(); await p.goto(c.url); await ready(p, 60000); const t1 = Date.now() - t0;
  const q = () => p.evaluate(() => ({ n: __CC.n, cost: Math.round(__CC.cost), left: Math.max(0, Math.round(__CC.end - performance.now())), stall: Math.round(__CC.stall), at: __CC.at.splice(0), ks: __gameApp.view.nursed.in.v })); const a = await q(); console.log(`能洗 ${t1} ms，着色器 ${a.n} 份共 ${a.cost} ms，还剩 ${a.left} ms 在编，车内编了 ${a.ks.toFixed(2)}，加载中干等 ${a.stall} ms`); for (const x of a.at) console.log('   ', x.join(' '));
  await p.mouse.move(c.W / 2, c.H * 0.55); await p.mouse.down(); for (let i = 0; i < 90; i++) { await p.mouse.move(c.W / 2 + 200 * Math.sin(i / 9), c.H * 0.55 + 60 * Math.sin(i / 14)); await c.sleep(16); } await p.mouse.up(); const b = await q(); console.log(`洗了一下以后：干等共 ${b.stall} ms，档位 ${await p.evaluate(() => __gameApp.view.level)}`); for (const x of b.at) console.log('   ', x.join(' '));
  // 画质一级级往下掉再升回来，每级洗几帧：换档不该逼出现编
  await c.sleep(1500);
  for (const n of [1, 2, 3, 4, 5, 6, 0]) { const o = await p.evaluate(async (n) => { const G = __gameApp, a = __CC.stall, m = __CC.n; G.view.setLevel(n); await new Promise((k) => { let i = 0; const f = () => (++i > 20 ? k() : requestAnimationFrame(f)); requestAnimationFrame(f); }); return [Math.round(__CC.stall - a), __CC.n - m, G.view.level]; }, n); console.log(`换到第 ${n} 级：干等 ${o[0]} ms，新编 ${o[1]} 份`); } { const l = await q(); for (const x of l.at) console.log('   ', x.join(' ')); }
  // 直接走到车门口：没备齐就该停在门外等，不能冻住
  await p.evaluate(() => { const G = __gameApp, k = G.s.tasks.findIndex((t) => t.sp === 'int'); window.__F = []; let l = performance.now(); const f = (t) => { __F.push(Math.round(t - l)); l = t; requestAnimationFrame(f); }; requestAnimationFrame(f); G.active.go(k); }); const t2 = Date.now(); let w = 0; while (Date.now() - t2 < 30000) { const r = await p.evaluate(() => ({ room: __gameApp.active.info.room, st: __gameApp.active.info.stock })); if (!w && r.st) w = Date.now() - t2; if (r.room === 'cab') break; await c.sleep(30); }
  const e = await q(), F = await p.evaluate(() => __F.filter((v) => v > 50)); console.log(`走到车里 ${Date.now() - t2} ms（备齐 ${w} ms），干等共 ${e.stall} ms，超过 50 ms 的帧 ${F.join(' ') || '没有'}`); for (const x of e.at) console.log('   ', x.join(' ')); await c.sleep(1200); await p.screenshot({ path: S + T + 'slowcc.png' });
};
