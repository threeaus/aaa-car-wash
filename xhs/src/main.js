import './compat.js';
import { createView } from '../../game/core/view.js';
import { Session } from '../../game/core/session.js';
import { Hud, safeBox } from '../../game/core/ui.js';
import { CARS } from '../../game/core/cars.js';
import { turn, unpack, VER } from '../../game/core/save.js';
import { createDetail, forget } from '../../game/scenes/detail.js';
import { pointerToCanvasUV } from '../../game/pointer-coordinates.js';
import { FIRST, Sound } from './audio.js';
import { Pacer } from '../../game/core/pace.js';
import { primer } from '../../game/core/prime.js';
import { landed, smear } from '../../game/core/seed.js';
import { fileOf, pacing, warm } from './assets.js';
import { dropSmooth, smooth, smoothStep } from './smooth.js';
import { keepOn, loadSave, vibrate, windowBox, writeSave } from './platform.js';

const $ = (id) => document.getElementById(id), canvas = $('game'), cover = $('boot'), line = $('bar'), tip = $('tip'), again = $('again'), audio = new Sound(), later = (n) => [3000, 10000, 30000][Math.min(n, 2)];
let view, s, hud, ctx, detail, box = null, face = 'sans-serif', paused = document.hidden, manual = false, time = 0, last = 0, raf = null, rest = null;
let gen = 0, live = false, opened = false, landing = false, dead = false; // gen 第几回搭画面；live 场景能动了；opened 封面揭开了；landing 头一帧还在显卡手里；dead 停在封面上等人点
// ---- 封面与进度先由 index.html 直接显示，这里只推进度
let shown = 0; const progress = (v) => { shown = Math.max(shown, v); line.style.transform = `scaleX(${shown})`; }, breath = () => new Promise((r) => setTimeout(r, 0));
const still = () => { if (raf !== null) cancelAnimationFrame(raf); clearTimeout(rest); raf = rest = null; };
const halt = (msg, retry = true) => { if (dead) return; dead = true; still(); audio.pause(); keepOn(false); cover.className = 'stop'; tip.textContent = msg; again.hidden = !retry; };
again.addEventListener('click', () => location.reload());

const size = () => { const r = canvas.getBoundingClientRect(); return [Math.round(r.width || window.innerWidth), Math.round(r.height || window.innerHeight), window.devicePixelRatio || 1]; };
// 尺寸、安全区都没变就什么也不动：重设画布会清空画面
let laid = ''; function layout() { if (!view || dead) return; const [w, h, d] = size(), k = [w, h, d, JSON.stringify(box)].join(); if (k === laid || w < 40 || h < 40) return; laid = k; const cut = view.resize(w, h, d); if (live) detail.cancel(); hud.layout(w, h, safeBox(w, h, box, 'detail')); if (cut && rest !== null) { clearTimeout(rest); rest = null; schedule(); } }
async function measure() { const [w, h] = size(); box = await windowBox(w, h); if (!paused) layout(); }
for (const type of ['pointerdown', 'pointermove', 'pointerup', 'pointercancel']) canvas.addEventListener(type, (e) => { if (!opened || dead) return; const u = pointerToCanvasUV(e, canvas); if (!u) return; if (type === 'pointerdown' && canvas.setPointerCapture) try { canvas.setPointerCapture(e.pointerId); } catch (x) { /* 无捕获能力 */ } detail.input(type, u.x * 2 - 1, 1 - u.y * 2, u.x * hud.w, u.y * hud.h, e); });
// iOS 只认抬手作为开声音的手势，按下那次未必放行
for (const t of ['pointerup', 'touchend']) canvas.addEventListener(t, () => { if (audio.on) audio.unlock(); });
for (const t of ['touchstart', 'touchmove', 'gesturestart', 'contextmenu']) canvas.addEventListener(t, (e) => e.preventDefault(), { passive: false });
let sizeT = 0; window.addEventListener('resize', () => { if (paused) return; layout(); clearTimeout(sizeT); sizeT = setTimeout(measure, 250); });

// ---- 存档（格式见 game/core/save.js）：每台车各洗到哪儿、洗过哪些。读成功了才写，合并写入且间隔 3 秒；切后台时立即写掉。没读成、没写成都隔 3、10、30 秒再试
let canSave = false, why = '', saveT = null, savedAt = 0, saved = '', bad = 0, tries = 0, warned = false;
const notice = (t) => { if (warned) return; warned = true; const n = $('note'); n.textContent = t; n.className = 'on'; setTimeout(() => { n.className = ''; }, 3600); };
async function flush() {
  clearTimeout(saveT); saveT = null; if (!canSave || !ctx || !ctx.last) return; const t = JSON.stringify(ctx.last); if (t === saved) return; savedAt = Date.now();
  if (await writeSave(t)) { saved = t; bad = 0; return; } notice('这次的进度没有存上'); if (!saveT && bad < 9) saveT = setTimeout(flush, later(bad++));
}
// 下回打开先洗哪台：car、cars；nu 是刚点了重新洗、头一处还没洗完
function save(car, cars, nu) {
  const all = (o) => Array.from({ length: 12 }, (_, i) => (o[i] === undefined ? -1 : o[i])); ctx.last = { v: VER, car, cars, nu: nu ? 1 : 0, fu: ctx.plan || 0, got: [...ctx.got], rk: all(ctx.rank), tr: all(ctx.tier), lot: ctx.lot };
  if (canSave) { if (!saveT) saveT = setTimeout(flush, Math.max(400, 3200 - (Date.now() - savedAt))); } else if (why !== 'fail' && (ctx.got.size || Object.keys(ctx.lot).length)) notice(why === 'bad' ? '存档没有读出来，这次的进度不会保存' : '当前版本不能保存进度');
}
async function read() { const r = await loadSave(); if (!r.ok) { why = r.why; return null; } const a = r.data && unpack(r.data); if (r.data && !a) { why = 'bad'; return null; } canSave = true; why = ''; return a; }
// 开场那次没读成的，洗着的时候再读。读到了：手上这台已经动手的不动，只把别的收下；同一台两边都有，留洗得多的那份
async function reread() {
  if (dead || canSave || why !== 'fail') return; if (!opened || paused) { setTimeout(reread, 1000); return; } const a = await read(); if (why === 'fail') { if (++tries < 3) setTimeout(reread, later(tries)); else { why = 'bad'; if (ctx.last) save(ctx.last.car, ctx.last.cars, ctx.last.nu); } return; }
  if (a) { for (const c in a.lot) if (!ctx.got.has(+c) && !(ctx.lot[c] && ctx.lot[c].w >= a.lot[c].w)) ctx.lot[c] = a.lot[c]; for (const c of a.got) ctx.got.add(c); a.rk.forEach((r, i) => { if (r >= 0 && !(ctx.rank[i] <= r)) ctx.rank[i] = r; }); a.tr.forEach((r, i) => { if (r >= 0 && !(ctx.tier[i] >= r)) ctx.tier[i] = r; }); if (ctx.plan === undefined) ctx.plan = a.fu;
    if (opened && detail.idle) { ctx.arc = turn(a); ctx.cars = a.cars; if (a.car === s.key) view.car.paint(a.cars); detail.restore(); } }
  if (ctx.last) save(ctx.last.car, ctx.last.cars, ctx.last.nu);
}

// ---- 前后台
function hide() { if (paused) return; paused = true; clearTimeout(lostT); if (live) detail.cancel(); audio.pause(); still(); keepOn(false); flush(); }
function show() { if (!paused) return; paused = false; if (dead) return; if (back) { rebuild(); return; } if (lost) { lostT = setTimeout(plead, 4000); return; } audio.resume(); last = performance.now(); dimT = 0; if (live) { keepOn(true); layout(); measure(); } schedule(); }
document.addEventListener('visibilitychange', () => (document.hidden ? hide() : show())); window.addEventListener('pagehide', hide); window.addEventListener('pageshow', () => { if (!document.hidden) show(); });
// 显卡被系统收走（来电、切后台、内存紧）：先停下存好，盖回封面；还回来后整套画面重建，从手上这一步接着洗。
// 接连丢就不再自己重来，给个按钮；一直不还回来也一样
let lost = false, back = false, lostN = 0, lostAt = 0, lostT = 0; const plead = () => halt(canSave ? '画面中断了，进度已保留' : '画面中断了');
canvas.addEventListener('webglcontextlost', (e) => {
  e.preventDefault(); if (dead) return; const now = Date.now(); lostN = now - lostAt > 60000 ? 1 : lostN + 1; lostAt = now; gen++; if (live) detail.cancel(); if (ctx) { ctx.gone = true; flush(); } audio.pause(); still(); forget(); dropSmooth(); if (view) view.renderer.dispose(); view = detail = null; live = opened = landing = back = false; lost = true; laid = '';
  shown = 0; progress(0.02); cover.className = ''; canvas.style.visibility = 'hidden'; clearTimeout(lostT); if (lostN > 3) plead(); else if (!paused) lostT = setTimeout(plead, 4000);
});
canvas.addEventListener('webglcontextrestored', () => { if (dead || view) return; lost = false; clearTimeout(lostT); if (paused) back = true; else rebuild(); });
function rebuild() { back = false; canvas.style.visibility = ''; audio.resume(); start(ctx); }

// ---- 帧循环与画质调速，规则与抖音版一致
function step(dt) { time += dt; detail.update(dt); s.update(dt); audio.update(dt); detail.draw(time); }
function render() { const r = view.renderer; if (!ctx.flat) view.mirror(view.reflK === undefined ? 1 : view.reflK); r.setRenderTarget(null); r.clear(); if (!ctx.flat) r.render(view.scene, view.camera); hud.render(r); smear.on = false; }
let pacer = null, prime = null;
function schedule() { if (!paused && !dead && live && !landing && raf === null && rest === null && !manual) raf = requestAnimationFrame(frame); }
const sync1 = new Uint8Array(4), breathe = () => { const gl = view.renderer.getContext(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, sync1); rest = setTimeout(() => { rest = null; schedule(); }, 40); };
function frame(now) {
  raf = null; if (paused || dead || !live) return; const raw = now - last; if (opened && (pacer.early(raw) || pacer.jam(now))) { if (smear.on) { render(); pacer.sent(now); } schedule(); return; } const dt = Math.min(0.05, Math.max(0.001, raw / 1000)); last = now; if (opened && !smooth.busy) pacer.frame(raw, !s.rail.moving && (s.done || !s.down && !s.auto));
  step(dt); pacer.step(dt, s.down || s.auto || ctx.busy || hud.live, ctx.flat); if (opened) { if (prime) { prime.step(); if (prime.done) prime = null; } tempo(); if (!prime) smoothStep(view.renderer, s); } render(); pacer.sent(now); if (!opened && !dim(now)) { open(); return; } if (view.tier) schedule(); else breathe();
}
// 解码：画面亮着时只用零碎时间，不抢帧；黑着灯换车时放开做
const black = () => view.U.shared.uLamp.value < 0.02, tempo = () => { const b = black(); pacing.ms = b ? 28 : 5; pacing.gap = b ? 0 : 12; };
// 接着上回的洗：封面底下先把人送到那一步，灯要亮了才揭。等太久、或者没取到要人点重新加载，也揭
let dimT = 0; const dim = (now) => { if (!black() || hud.hits.some((h) => h.id === 'retry')) return false; dimT = dimT || now; const t = (now - dimT) / 1000; progress(0.8 + 0.18 * (1 - Math.exp(-t / 2))); return t < 15; };
// 头一帧真画出来了再揭封面
function open() { const g = gen; landing = true; landed(view.renderer).then(() => { if (g !== gen || dead) return; landing = false; opened = true; dimT = 0; progress(1); tempo(); cover.className = 'done'; keepOn(!paused); last = performance.now(); schedule(); audio.load(FIRST); if (why === 'fail' && !tries) setTimeout(reread, later(0)); }); }
const font = async () => { if (typeof FontFace !== 'function' || !document.fonts) return; const q = await new FontFace('WashUI', 'url(core/ui.woff2)').load(); document.fonts.add(q); face = '"WashUI", sans-serif'; if (hud) hud.setFont(face); };

// o：显卡被收走前的那一局，照着它重建
async function start(o) {
  const g = ++gen, gone = () => g !== gen || dead; pacing.ms = 28; pacing.gap = 0;
  try {
    let k = { cars: 0, got: new Set(), rank: {}, tier: {}, lot: {}, arc: null };
    if (o) k = { cars: o.cars, got: o.got, rank: o.rank, tier: o.tier, lot: o.lot, plan: o.plan, arc: o.last ? turn(o.last) : o.arc, last: o.last };
    else {
      const t = document.createElement('canvas').getContext('webgl2'); if (!t) { halt('这台手机暂不支持 3D 画面', false); return; } { const x = t.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); }
      const a = await read(); if (gone()) return; if (a) { a.got.forEach((c) => k.got.add(c)); a.rk.forEach((r, i) => { if (r >= 0) k.rank[i] = r; }); a.tr.forEach((r, i) => { if (r >= 0) k.tier[i] = r; }); Object.assign(k, { cars: a.cars, lot: a.lot, plan: a.fu, arc: turn(a) }); }
    }
    if (k.arc) k.cars = k.arc.cars; const key = k.arc ? k.arc.key : 'sedan', I = CARS[key].int; progress(0.06); const f = font().catch(() => {}); warm(['data/' + key + '_int.png', ...['int_light.jpg', 'int_dir.jpg', 'envi.jpg', 'ui.jpg'].map((n) => fileOf(I + n))]);
    const v = await createView(canvas, (q) => { if (!gone()) progress(0.06 + q * 0.54); }, key); if (gone()) { v.renderer.dispose(); /* 收掉的是丢画面以前那套，它会动到共用的显卡状态 */ if (view) view.renderer.resetState(); return; } view = v; pacer = new Pacer(v); progress(0.62); await f; await breath(); if (gone()) return;
    hud = new Hud(v.renderer, v.lite ? 1.25 : 1, face); s = new Session(v, audio); /* 抖音版先过一遍首屏，这两个那时就有数了；这里直接开洗，空着的话头一回算进度就出错，仪表盘会一直坏下去 */ s.act = s.off = 0; v.car.paint(k.cars); ctx = { touched: false, view: v, s, hud, audio, vibrate, save, light() {}, want: null, leaving: false, last: null, ...k };
    progress(0.66); const d = await createDetail(ctx); if (gone()) return; progress(0.8); await breath(); await measure(); if (gone()) return; detail = d; layout(); d.mount(); live = true; prime = v.tier ? primer(s, v) : null; last = performance.now(); dimT = 0; await breath(); if (gone()) return; schedule(); audio.prep();
  } catch (e) { if (gone()) return; console.error('[洗车] 启动失败', e); halt('加载没有完成'); }
}
start();

// 自检入口：可暂停实时循环、逐帧推进
window.__gameApp = { get view() { return view; }, get s() { return s; }, scene: 'detail', get active() { return detail; }, get ready() { return opened; }, get hud() { return hud; }, get got() { return ctx.got; }, get rank() { return ctx.rank; }, get tier() { return ctx.tier; }, get last() { return ctx.last; }, get lot() { return ctx.lot; }, get rounding() { return smooth.busy; }, manual(on) { manual = on; if (on && raf !== null) { cancelAnimationFrame(raf); raf = null; } if (!on) { last = performance.now(); schedule(); } }, tick(dt, n = 1, draw = true) { for (let i = 0; i < n; i++) step(dt); if (draw) { view.now = !dt; render(); view.now = false; } }, to() {} };
