// prof.mjs <车> <状态,…> [变体,…] [档位]：画面定格，同一帧连画 N 次后读回一个像素，量出显卡画一帧真正要多久；再逐项关掉看各占多少。要独占显卡（SOLO=1）
import { boot, bot, setCar, stocked } from './lib.mjs';
const AT = { jet: [0], wheel: [1, undefined, 1], foam: [2], mitt: [3], rinse: [4], towel: [5], vac: [7], bay: [8] };
export default async (c) => {
  const p = c.page; await boot(c); const [car = 'sedan', L = 'jet', X = 'base,tick,mirror,nowater,floor,car,room,taa,ao,haze,dof,empty,base', lv = '0'] = c.args; if (car !== 'sedan') await setCar(p, car); await stocked(p); await bot(p); await p.evaluate((n) => __gameApp.view.setLevel(+n), lv);
  for (const n of L.split(',')) {
    if (n === 'end') await p.evaluate(() => { const G = __gameApp; ST(G.s.tasks.length - 1, 0, 2, 2); G.s.polish(2); G.active.finish(); for (let i = 0; i < 260; i++) G.tick(1 / 60, 1, false); });
    else { const [st, ph, oi = 0] = AT[n]; await p.evaluate(([st, ph, oi]) => { const T = __gameApp.s.tasks; ST(T.findIndex((t) => t.st === st && (ph === undefined || t.ph === ph)), oi, 40, 2); PROBES(); }, [st, ph, oi]); await stocked(p); await p.evaluate(() => BOT(2.2, { until: 1e9 })); }
    const R = await p.evaluate((X) => {
      const G = __gameApp, V = G.view, gl = V.gl, P = V.post, px = new Uint8Array(4); G.tick(1 / 60, 1); let tm = 100; const hud = { render() {} };
      const sync = () => { gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); };
      const run = (n) => { for (let i = 0; i < 3; i++) V.draw(false, hud, tm += 1 / 60); sync(); const a = []; for (let k = 0; k < 4; k++) { const t = performance.now(); for (let i = 0; i < n; i++) if (T.live) G.tick(1 / 60, 1, true); else V.draw(false, hud, tm += 1 / 60); sync(); a.push((performance.now() - t) / n); } return Math.min(...a); };
      const vis = (o) => [() => { o.k0 = o.visible; o.visible = false; }, () => { o.visible = o.k0; }], kids = V.scene.children;
      const room = kids.filter((m) => m.userData && m.userData.kind && m !== V.floor), all = (l) => [() => l.forEach((m) => { m.k0 = m.visible; m.visible = false; }), () => l.forEach((m) => { m.visible = m.k0; })];
      const T = { base: [() => {}, () => {}], mirror: [() => { V.reflK = 0; }, () => { V.reflK = undefined; }], fx: vis(V.fx.mesh), jetmesh: vis(V.jet.mesh), splash: vis(V.splash.mesh), floor: vis(V.floor), car: vis(V.car.group), room: all(room), nowater: all([V.fx.mesh, V.jet.mesh, V.splash.mesh]) };
      for (const k of ['taa', 'ao', 'haze', 'dof']) T[k] = [() => P.use({ [k]: false }), () => P.use({ [k]: true })]; for (const n of [2, 0]) T['ms' + n] = [() => P.setSamples(n), () => P.setSamples(4)];
      T.tick = [() => { T.live = true; }, () => { T.live = false; }]; T.empty = [() => V.scene.traverse((m) => { if (m.isMesh) { m.k0 = m.visible; m.visible = false; } }), () => V.scene.traverse((m) => { if (m.isMesh) m.visible = m.k0; })];
      const out = {}; for (const x of X.split(',')) { const f = T[x]; if (!f) continue; f[0](); const q = +run(12).toFixed(1); out[x] = out[x] === undefined ? q : [out[x], q]; f[1](); } out.fxn = V.fx.p.length; out.k = G.s.opId; out.res = V.U.shared.uRes.value.x; return out;
    }, X); console.log(car, n, JSON.stringify(R)); await p.evaluate(() => LIFT());
  }
};
