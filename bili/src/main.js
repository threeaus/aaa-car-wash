import './compat.js';
import { createView } from '../../game/core/view.js';
import { Session } from '../../game/core/session.js';
import { FIRST, Sound } from '../../game/core/audio.js';
import { Pacer } from '../../game/core/pace.js';
import { primer } from '../../game/core/prime.js';
import { landed, smear } from '../../game/core/seed.js';
import { RICH } from '../../game/core/assets.js';
import { turn, VER } from '../../game/core/save.js';
import { createDetail, forget } from '../../game/scenes/detail.js';
import { pointerToCanvasUV } from '../../game/pointer-coordinates.js';
import { fileOf, track, untrack, warm } from './files.js';
import { WideHud } from './hud.js';
import { Lens } from './lens.js';
import { container, insets, keepOn, onClose, refresh, vibrate } from './platform.js';
import { Store } from './store.js';
import BOOT from './boot.json';

// live 场景建好了；opened 封面揭开了；touched 人动过手
const $ = (id) => document.getElementById(id), canvas = $('game'), boot = $('boot'), line = $('bar'), tip = $('tip'), again = $('again'), audio = new Sound(), wait = (ms) => new Promise((r) => setTimeout(r, ms));
let view, s, hud, ctx = null, detail = null, lens, pacer, prime = null, gen = 0, face = 'sans-serif', live = false, opened = false, touched = false, dead = false, paused = document.hidden, manual = false, landing = false, raf = null, rest = null, last = 0, time = 0;

// ---- 封面：进度只进不退
let shown = 0; const progress = (v) => { shown = Math.max(shown, v); line.style.transform = `scaleX(${shown})`; }, stop = () => { if (raf !== null) cancelAnimationFrame(raf); raf = null; clearTimeout(rest); rest = null; };
const halt = (msg, retry = true) => { if (dead) return; dead = true; stop(); audio.pause(); boot.className = 'stop'; tip.textContent = msg; again.hidden = !retry; };
again.addEventListener('click', () => location.reload());

// ---- 布局：铺满窗口，文字与按钮让开安全区
const size = () => { const r = canvas.getBoundingClientRect(); return [Math.max(1, Math.round(r.width || window.innerWidth)), Math.max(1, Math.round(r.height || window.innerHeight)), window.devicePixelRatio || 1]; };
let laid = ''; function layout() { if (!view || !hud || dead) return; const [w, h, d] = size(), m = insets(w, h), k = [w, h, d, m.l, m.t, m.r, m.b].join(); if (k === laid) return; laid = k; const cut = view.resize(w, h, d); if (live) detail.cancel(); hud.fit(w, h, m); lens.snap = true; if (cut && rest !== null) { clearTimeout(rest); rest = null; schedule(); } }
let sizeT = 0; window.addEventListener('resize', () => { layout(); clearTimeout(sizeT); sizeT = setTimeout(() => refresh().then(layout), 250); });

// ---- 触控与鼠标
let held = null; for (const type of ['pointerdown', 'pointermove', 'pointerup', 'pointercancel']) canvas.addEventListener(type, (e) => {
  if (!live || dead) return; const u = pointerToCanvasUV(e, canvas); if (!u) return; const px = u.x * hud.w, py = u.y * hud.h;
  if (type === 'pointerdown') { if (e.button > 0) return; touched = true; held = e.pointerId; if (canvas.setPointerCapture) try { canvas.setPointerCapture(e.pointerId); } catch (x) { /* 无捕获能力 */ } } else if (e.pointerType === 'mouse' && held === null) { canvas.style.cursor = hud.hit(px, py) ? 'pointer' : ''; return; }
  if (type === 'pointerup' || type === 'pointercancel') held = null; detail.input(type, u.x * 2 - 1, 1 - u.y * 2, px, py, e);
});
// iOS 只认抬手作为开声音的手势，按下那次未必放行
for (const t of ['pointerup', 'touchend']) canvas.addEventListener(t, () => { if (audio.on) audio.unlock(); });
for (const t of ['touchstart', 'touchmove', 'gesturestart', 'contextmenu']) canvas.addEventListener(t, (e) => e.preventDefault(), { passive: false });

// ---- 存档
const twelve = (o) => Array.from({ length: 12 }, (_, i) => o[i] ?? -1), start = (a) => ({ cars: a.cars, arc: turn(a), plan: a.fu, got: new Set(a.got), rank: Object.fromEntries(a.rk.map((r, i) => [i, r]).filter((q) => q[1] >= 0)), tier: Object.fromEntries(a.tr.map((r, i) => [i, r]).filter((q) => q[1] >= 0)), lot: { ...a.lot } });
let warned = false, mark = ''; const notice = (t) => { if (warned) return; warned = true; const n = $('note'); n.textContent = t; n.className = 'on'; setTimeout(() => { n.className = ''; }, 3600); };
const store = new Store(() => !touched, late);
// 云端那份来晚了。人还没动手就按它重新站位；已经洗开了，手上这台不动，只把别的收下：同一台车两边都有，留洗得多的那份，这会儿刚洗完的不收旧记录
function late(a, anew) {
  if (!live || detail.info.swap) { setTimeout(late, 250, a, anew); return; }
  if (anew && !touched && detail.idle) { Object.assign(ctx, start(a)); if (a.car === s.key) view.car.paint(a.cars); detail.restore(); return; }
  for (const c in a.lot) if (!ctx.got.has(+c) && !(ctx.lot[c] && ctx.lot[c].w >= a.lot[c].w)) ctx.lot[c] = a.lot[c]; for (const c of a.got) ctx.got.add(c); a.rk.forEach((r, i) => { if (r >= 0 && !(ctx.rank[i] <= r)) ctx.rank[i] = r; }); a.tr.forEach((r, i) => { if (r >= 0 && !(ctx.tier[i] >= r)) ctx.tier[i] = r; });
}
// 下回打开先洗哪台：car、cars；nu 是刚点了重新洗、头一处还没洗完。换了车、换了大工序、洗完一台，才往云端写
function save(car, cars, nu) {
  const o = ctx.last = { v: VER, car, cars, nu: nu ? 1 : 0, fu: ctx.plan || 0, got: [...ctx.got], rk: twelve(ctx.rank), tr: twelve(ctx.tier), lot: ctx.lot }, any = ctx.got.size > 0 || Object.keys(ctx.lot).length > 0 || car !== 'sedan' || (cars & 3) > 0, k = [car, cars, s.task && s.task.st, ctx.got.size].join(), key = mark !== '' && mark !== k; mark = k;
  if (any && !store.save(o, key)) notice('当前环境不能保存进度');
}

// ---- 前后台
function hide() { if (paused) return; paused = true; if (live) detail.cancel(); audio.pause(); stop(); keepOn(false); store.push(true); }
function show() { if (!paused || dead) return; paused = false; audio.resume(); last = performance.now(); if (opened) { keepOn(true); refresh().then(layout); } schedule(); }
document.addEventListener('visibilitychange', () => (document.hidden ? hide() : show())); window.addEventListener('pagehide', hide); window.addEventListener('pageshow', () => { if (!document.hidden) show(); }); onClose(() => { if (live) detail.cancel(); store.push(true); });
// 显卡被系统收走（来电、切后台、内存紧）：封面先盖上，还回来后整套画面重建，从手上这一步接着洗
let lostT = 0; canvas.addEventListener('webglcontextlost', (e) => {
  e.preventDefault(); if (dead) return; if (live) detail.cancel(); store.push(true); audio.pause(); stop(); gen++; if (ctx) ctx.gone = true; forget(); if (view) view.renderer.dispose(); view = detail = prime = null; live = opened = landing = false; laid = '';
  shown = 0; progress(0.02); boot.className = ''; clearTimeout(lostT); lostT = setTimeout(() => halt(store.fail && !store.ok ? '画面中断了' : '画面中断了，进度已保留'), 6000);
});
canvas.addEventListener('webglcontextrestored', () => { if (dead || view) return; clearTimeout(lostT); if (!paused) audio.resume(); run(build()); });

// ---- 帧循环与画质调速，规则与抖音版一致
function step(dt) { time += dt; lens.update(dt, view.camera.aspect, detail); detail.update(dt); s.update(dt); audio.update(dt); detail.draw(time); }
function render() { const r = view.renderer; if (!ctx.flat) view.mirror(view.reflK ?? 1); r.setRenderTarget(null); r.clear(); if (!ctx.flat) r.render(view.scene, view.camera); hud.render(r); smear.on = false; }
function schedule() { if (!paused && !dead && live && !landing && raf === null && rest === null && !manual) raf = requestAnimationFrame(frame); }
// 软件渲染、极低端机：命令会越积越多，点按随之丢失。每帧同步一次并留出空档
const sync1 = new Uint8Array(4), breathe = () => { const gl = view.renderer.getContext(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, sync1); rest = setTimeout(() => { rest = null; schedule(); }, 40); };
function frame(now) {
  raf = null; if (paused || dead || !live) return; const raw = now - last; if (opened && (pacer.early(raw) || pacer.jam(now))) { if (smear.on) { render(); pacer.sent(now); } schedule(); return; } const dt = Math.min(0.05, Math.max(0.001, raw / 1000)); last = now; if (opened) pacer.frame(raw, !s.rail.moving && (s.done || !s.down && !s.auto));
  step(dt); /* chew：这几帧在编着色器，慢了不算画面太重 */ pacer.step(dt, s.down || s.auto || ctx.busy || hud.live, ctx.flat || ctx.chew > 0); if (ctx.chew) ctx.chew--; if (prime && opened) { prime.step(); if (prime.done) prime = null; } render(); pacer.sent(now);
  // 接着上回的洗：封面底下黑着灯摆好，灯亮起来才揭开。摆得太久也揭，底下有进度线
  if (!opened && (!detail.info.swap || view.U.shared.uLamp.value > 0.02 || now - born > 15000)) { uncover(); return; } if (!opened) progress(Math.min(0.99, shown + 0.002)); if (view.tier) schedule(); else breathe();
}
let born = 0; function uncover() {
  const g = gen; landing = true; landed(view.renderer).then(() => { if (g !== gen || dead) return; landing = false; opened = true; progress(1); boot.className = 'done'; keepOn(!paused); last = performance.now(); schedule(); setTimeout(() => audio.load(FIRST), 60); setTimeout(() => audio.load(), 1500); });
}
// 字库只有几十个字，一开始就取；万一比画面还晚到，先用系统字，到了再换
async function font() { if (typeof FontFace !== 'function' || !document.fonts) return; const q = await new FontFace('WashUI', `url(${fileOf('fonts/WashUI.ttf')})`).load(); document.fonts.add(q); face = '"WashUI", sans-serif'; if (hud) hud.setFont(face); }

// 头一次打开和画面丢了重来走同一条路
async function build(box) {
  const g = ++gen, o = ctx, last0 = o ? { cars: o.cars, cur: o.cur, got: o.got, rank: o.rank, tier: o.tier, lot: o.lot, plan: o.plan, arc: o.last ? turn(o.last) : o.arc } : first, arc = last0.arc, key = arc ? arc.key : 'sedan', n = arc ? arc.cars & 3 : 0, gone = (v) => { if (g === gen) return false; if (v) v.renderer.dispose(); return true; };
  // 画质档在 createView 头一段里就定下来了，不用等它做完，就知道车主的东西该下哪一套
  const base = [...BOOT.all, ...BOOT[key]]; warm(base); const p = createView(canvas, null, key), more = BOOT[key + n][RICH.on ? 0 : 1]; warm(more); track([...base, ...more], (v) => progress(0.04 + v * 0.78));
  const v = await p; if (gone(v)) return; view = v; pacer = new Pacer(v); await wait(0); if (gone()) return;
  hud = new WideHud(v.renderer, v.lite ? 1.25 : 1, face, Math.min(screen.width, screen.height) > 500); s = new Session(v, audio); lens = new Lens(s, hud);
  ctx = { cars: 0, got: new Set(), rank: {}, tier: {}, lot: {}, arc: null, touched: false, view, s, hud, audio, vibrate, save, light: () => {}, want: null, leaving: false, last: null, ...last0 }; if (arc) v.car.paint(ctx.cars);
  const d = await createDetail(ctx); if (gone()) return; untrack(); progress(0.90); await wait(0); if (box) await Promise.race([box, wait(1200)]); if (gone()) return;
  detail = d; layout(); /* 场景头一帧就要读手上动了多久这些数，先空走一步把它们备好（抖音版里是 Feed 先走的） */ s.update(0.016); d.mount(); lens.snap = true; live = true; prime = v.tier ? primer(s, v) : null; last = born = performance.now(); progress(0.94); schedule();
}
let first = {}; const run = (p) => p.catch((e) => { if (ctx && ctx.gone && !dead) return; console.error('[洗车] 启动失败', e); halt('加载没有完成'); });
async function open() {
  { const t = document.createElement('canvas').getContext('webgl2'); if (!t) { halt('当前设备暂不支持 3D 画面', false); return; } const x = t.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); }
  // 公用文件先下，等存档确定是哪辆车再下那辆车的。趁素材在路上把声音台子搭好
  warm(BOOT.all); setTimeout(() => audio.prep(), 0); font().catch(() => {}); const box = container(() => layout()).catch(() => {}), a = await store.load(); if (a) first = start(a); await build(box);
}
run(open());

window.__gameApp = { get view() { return view; }, get s() { return s; }, get scene() { return live ? 'detail' : ''; }, get active() { return detail; }, get ready() { return opened; }, get hud() { return hud; }, get got() { return ctx.got; }, get rank() { return ctx.rank; }, get tier() { return ctx.tier; }, get lot() { return ctx.lot; }, get last() { return ctx.last; }, get lens() { return lens; }, store, manual(on) { manual = on; if (on) stop(); else { last = performance.now(); schedule(); } }, tick(dt, n = 1, draw = true) { for (let i = 0; i < n; i++) step(dt); if (draw) { view.now = !dt; render(); view.now = false; } }, to() {} };
