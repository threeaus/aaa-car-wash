/// <reference path="./.dy/dy.d.ts" />
import { createView } from './core/view.js';
import { Session } from './core/session.js';
import { Hud, safeBox } from './core/ui.js';
import { FIRST, Sound } from './core/audio.js';
import { Pacer } from './core/pace.js';
import { solid } from './core/fine.js';
import { primer } from './core/prime.js';
import { landed, smear } from './core/seed.js';
import { turn, unpack, VER } from './core/save.js';
import { createFeed } from './scenes/feed.js';
import { pointerToCanvasUV } from './pointer-coordinates.js';

const ready = dy.deferFeedReady();
dy.setPreferredFramesPerSecond?.(60);
const canvas = document.getElementById('game');
let view, s, hud, ctx, feed, detail, active, wanted = 'feed', activeName = '', detailReq = null, detailErr = false, snapshot = dy.getSafeArea(), paused = true, last = 0, raf = null, readySent = false, disposed = false, time = 0, gen = 0;
let landing = false, veil = false; // 头一帧还在显卡手里；画布因为丢了画面先藏着
let face = 'sans-serif', manual = false, rest = null; // rest：渲染空档。期内任何来源的 schedule 都要等，否则切页会多出一条循环把空档占满
const audio = new Sound();

const size = () => { const r = canvas.getBoundingClientRect(); return [Math.max(1, Math.round(r.width || window.innerWidth)), Math.max(1, Math.round(r.height || window.innerHeight)), window.devicePixelRatio || 1]; };
function layout() { if (!view) return; const [w, h, d] = size(), cut = view.resize(w, h, d); active?.cancel?.(); hud.layout(w, h, safeBox(w, h, snapshot, wanted)); if (cut && rest !== null) { clearTimeout(rest); rest = null; schedule(); } /* 改尺寸会清空画布，这时还歇着就会黑一下 */ }
function mount(sc, name) { if (active === sc) return; active?.unmount?.(); active = sc; activeName = name; sc.mount?.(); }
const loadDetail = () => import('./scenes/detail.js');
function sync() {
  if (!view) return;
  if (wanted === 'feed') return mount(feed, 'feed');
  if (detail) { soak(); return mount(detail, 'detail'); }
  if (!active) mount(feed, 'feed');
  if (!detail && !detailReq && !detailErr) prepare();
}
// 黑着灯换车时人退回了 Feed：换好了再亮灯，按新车重新站位
const light = () => { if (!ctx.dark) return; ctx.dark = ctx.flat = false; view.U.shared.uLamp.value = view.U.shared.uFade.value = 1; active = null; mount(feed, 'feed'); };
// 建详情场景：正常在切页时建；Feed 洗完一角、画面静下来后会提前建好，点进去就不用等
function prepare() {
  // 人已经点进来、档还没读到：等一小会儿，免得先按眼前这台建好，又要换成档里那台
  const g = gen;
  detailReq = Promise.all([loadDetail(), wanted === 'detail' && !arcOk ? Promise.race([loadArc(), new Promise((k) => setTimeout(k, 700))]) : 0]).then(([m]) => m.createDetail(ctx)).then((d) => { if (g !== gen) return; detail = d; /* 黑着灯换车时人又退回去了 */ if (wanted === 'feed') light(); }).catch((e) => { if (g !== gen) return; console.warn('[洗车] 详情加载失败', e); detailErr = true; light(); }).finally(() => { if (g !== gen) return; detailReq = null; if (wanted === 'detail' && !detailErr) { layout(); sync(); } });
}
// 首包里只有小图的那两样，头一帧画完就去取大的；没取到，下回备料时再试
const soak = () => { if (!view || view.soaked) return; const v = view, g = gen; v.soaked = true; v.soak(() => { if (g !== gen) throw new Error('画面已经重来'); return !s.down && !s.rail.moving; }).catch(() => { v.soaked = false; }); };
// 看了几秒或已经动手的人多半会点进去：先把进车要用的着色器编好，再下文件和声音（load）
const warmUp = (load = true) => { const w = load ? 2 : 1; if (!readySent || ctx.warmed >= w) return; ctx.warmed = w; loadDetail().then((m) => m.preload(ctx, load && !detail)).catch(() => { ctx.warmed = 0; }); if (load) { soak(); audio.load(); } };
for (const type of ['pointerdown', 'pointermove', 'pointerup', 'pointercancel']) canvas.addEventListener(type, (e) => {
  if (!view || !active) return; const u = pointerToCanvasUV(e, canvas); if (!u) return; const px = u.x * hud.w, py = u.y * hud.h;
  if (detailErr && wanted === 'detail' && type === 'pointerup') { detailErr = false; sync(); return; }
  if (activeName !== wanted && !ctx.wait) return; if (type === 'pointerup' && audio.on) audio.unlock(); // iOS 与部分安卓只认抬手作为开声音的手势
  active.input(type, u.x * 2 - 1, 1 - u.y * 2, px, py, e);
});
// Feed 自定义入口：先动画面（镜头推近、入口收起），同时请求进详情；宿主报错或迟迟不切页，就还原画面并请出平台自带按钮，绝不把人困在 Feed
let entering = 0;
const hostEntry = (why) => { ctx.leaving = false; if (wanted !== 'feed') return; feed.stay?.(); if (ctx.hostBtn) return; console.warn('[洗车] 改用平台入口', why); ctx.hostBtn = true; try { Promise.resolve(dy.setBtnVisibility?.(true)).catch(() => {}); } catch (e) { /* 宿主无此能力 */ } };
function enterDetail() {
  if (entering) return; ctx.leaving = true; entering = setTimeout(() => { entering = 0; if (!paused) hostEntry('超时'); }, 3000);
  Promise.resolve().then(() => dy.enterDetail()).catch((e) => { clearTimeout(entering); entering = 0; hostEntry(e && e.message); });
}
dy.onLifecycleChange((st) => {
  const was = paused; paused = !st.visible; const nx = st.scene ?? 'feed', ch = nx !== wanted; wanted = nx; if (ch) { detailErr = false; clearTimeout(entering); entering = 0; if (nx === 'feed') ctx.leaving = false; }
  if (paused) { active?.cancel?.(); audio.pause(); if (arcTimer) put(); if (raf !== null) cancelAnimationFrame(raf); raf = null; return; }
  audio.resume(); if (was && readySent) loadArc(); if (was) last = performance.now(); if (ch || activeName !== wanted) { layout(); sync(); } schedule();
});
dy.onSafeAreaChange((n) => { snapshot = n; layout(); });
window.addEventListener('resize', () => { snapshot = dy.getSafeArea(); layout(); });
// 显卡被系统收走（来电、切后台、内存紧）：先停下，还回来后整套画面重建，从手上这一步接着洗
canvas.addEventListener('webglcontextlost', (e) => {
  e.preventDefault(); if (disposed) return; if (!view) { gen++; return; } active?.cancel?.(); audio.pause(); if (raf !== null) cancelAnimationFrame(raf); raf = null; clearTimeout(rest); rest = null; gen++; if (ctx) ctx.gone = true; loadDetail().then((d) => d.forget()).catch(() => {}); view.renderer.dispose(); view = active = feed = detail = detailReq = null; activeName = ''; detailErr = false;
  veil = true; canvas.style.visibility = 'hidden'; /* 浏览器会在没了画面的画布上画一张哭脸 */ clearTimeout(lostT); lostT = setTimeout(plead, 2500);
});
canvas.addEventListener('webglcontextrestored', () => { if (disposed || view) return; clearTimeout(lostT); document.getElementById('again')?.remove(); if (!paused) audio.resume(); boot(); });
// 画布已经画不出东西时的退路
let lostT = null; function plead() { if (document.getElementById('again')) return; const b = document.createElement('button'); b.id = 'again'; b.textContent = '重新加载'; b.addEventListener('click', () => location.reload()); document.body.append(b); }

// ---- 云存档：每台车各洗到哪儿、洗过哪些（格式见 core/save.js）；读档成功后才允许写，写入合并且间隔 >= 3s。没读到、没写上都隔 3、10、30 秒再试
let arcOk = false, arcGo = null, arcIn = null, arcT = 0, arcTimer = null, arcSent = '', arcTry = 0, arcBad = 0; const later = (n) => [3000, 10000, 30000][Math.min(n, 2)];
const loadArc = () => arcGo || (arcGo = readArc().finally(() => { arcGo = null; }));
async function readArc() {
  if (arcOk || !dy.loadArchive) return;
  try { const r = await dy.loadArchive(); if (r && r.ok) { arcOk = true; if (r.exist) arcIn = unpack(JSON.parse(r.archive)); } }
  catch (e) { console.warn('[洗车] 读档失败', e && e.message); } finally { if (!arcOk && arcTry < 9) setTimeout(() => { if (!paused) loadArc(); }, later(arcTry++)); } takeArc();
}
// 档和画面谁先到都行，两样齐了才把进度交给这一局。眼前这台和档里是同一款，才换成档里的颜色。
// 人已经在详情里洗开了，手上这台不动，只把别的收下：同一台车两边都有，留洗得多的那份；这会儿刚洗完的，档里没洗完的旧记录不收
function takeArc() {
  const a = arcIn; if (!a || !ctx || !view) return; arcIn = null; for (const c in a.lot) if (!ctx.got.has(+c) && !(ctx.lot[c] && ctx.lot[c].w >= a.lot[c].w)) ctx.lot[c] = a.lot[c]; for (const c of a.got) ctx.got.add(c); a.rk.forEach((r, i) => { if (r >= 0 && !(ctx.rank[i] <= r)) ctx.rank[i] = r; }); a.tr.forEach((r, i) => { if (r >= 0 && !(ctx.tier[i] >= r)) ctx.tier[i] = r; });
  if (ctx.plan === undefined) ctx.plan = a.fu; if (activeName === 'detail' ? !detail.idle : ctx.prog) return;
  ctx.arc = turn(a); ctx.cars = a.cars; if (a.car === s.key) view.car.paint(a.cars); if (activeName === 'detail') detail.restore(); else if (ctx.warmed && !detail) { const w = ctx.warmed; ctx.warmed = 0; warmUp(w > 1); }
}
// 下回打开先洗哪台：car、cars；nu 是刚点了重新洗、头一处还没洗完
function save(car, cars, nu) {
  if (activeName !== 'detail') return; ctx.last = { v: VER, car, cars, nu: nu ? 1 : 0, fu: ctx.plan || 0, got: [...ctx.got], rk: Array.from({ length: 12 }, (_, i) => ctx.rank[i] ?? -1), tr: Array.from({ length: 12 }, (_, i) => ctx.tier[i] ?? -1), lot: ctx.lot }; if (arcOk && dy.saveArchive && !arcTimer) arcTimer = setTimeout(put, Math.max(400, 3200 - (Date.now() - arcT)));
}
// 切到后台时不等间隔，手上这份马上写掉
async function put() {
  clearTimeout(arcTimer); arcTimer = null; const t = JSON.stringify(ctx.last); if (!ctx.last || t === arcSent) return; arcT = Date.now(); let r = null;
  try { r = await dy.saveArchive(t); } catch (e) { r = { code: e && e.message }; }
  if (r && r.ok) { arcSent = t; arcBad = 0; return; } console.warn('[洗车] 存档失败', r && r.code, r && r.logid); if (!arcTimer && arcBad < 9) arcTimer = setTimeout(put, later(arcBad++));
}
function step(dt) { time += dt; active.update(dt); s.update(dt); audio.update(dt); active.draw(time); }
function render() {
  const r = view.renderer, f = view.fine, flat = ctx.flat; if (!flat) view.mirror(view.reflK ?? 1); if (flat && f) f.cut(); /* 平面页这会儿车可能已经换了 */
  if (!flat && f && f.on) { const c = view.car; if (c.stir) { f.hot = f.loose = c.stir; c.stir = 0; } f.draw(view.scene, view.camera, view.hand, view.act); }
  else { r.setRenderTarget(null); r.clear(); if (!flat) { r.render(view.scene, view.camera); solid(r); } } hud.render(r); smear.on = false;
}
let pacer = null, prime = null;
function schedule() { if (!paused && !landing && raf === null && rest === null && view && !manual) raf = requestAnimationFrame(frame); }
// 软件渲染/极低端机：GPU 命令会越积越多，浏览器的触点命中查询随之超时、点按丢失。每帧同步一次并留出空档
const sync1 = new Uint8Array(4), breathe = () => { const gl = view.renderer.getContext(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, sync1); rest = setTimeout(() => { rest = null; schedule(); }, 40); };
function frame(now) {
  raf = null; if (paused || disposed) return; const raw = now - last; if (pacer.early(raw) || pacer.jam(now)) { if (smear.on && readySent && active) { render(); pacer.sent(now); } schedule(); return; } const dt = Math.min(0.05, Math.max(0.001, raw / 1000)); last = now; if (readySent) pacer.frame(raw);
  if (active) { const t0 = performance.now(); step(dt); /* chew：这几帧在编着色器，慢了不算画面太重 */ pacer.step(dt, s.down || s.auto || ctx.busy || hud.live, ctx.flat || ctx.chew > 0); if (ctx.chew) ctx.chew--; if (prime && readySent) { prime.step(); if (prime.done) prime = null; } render(); pacer.sent(now); pacer.spent(performance.now() - t0); if (!readySent) { const g = gen; landing = true; landed(view.renderer).then(() => { landing = false; if (g !== gen) { schedule(); return; } if (view.fine && view.fine.on) pacer.tune(render); readySent = true; last = performance.now(); ready(); schedule(); setTimeout(() => { if (wanted === 'feed') loadDetail().catch(() => {}); loadArc(); audio.load(FIRST); /* 头一把就要响 */ soak(); }, 60); }); return; } }
  if (veil && (activeName === wanted || detailErr)) { veil = false; canvas.style.visibility = ''; }
  if (view.tier) schedule(); else breathe();
}
// 字库只有几十个字，一开始就取；万一比画面还晚到，先用系统字，到了再换
async function font() { const path = 'fonts/WashUI.ttf'; let f = dy.loadFont?.(path); if (!f && typeof FontFace === 'function' && document.fonts) { const q = await new FontFace('WashUI', `url(${path})`).load(); document.fonts.add(q); f = q.family; } if (f) { face = JSON.stringify(f) + ', sans-serif'; hud?.setFont(face); } }
function dispose() { if (disposed) return; disposed = true; if (raf !== null) cancelAnimationFrame(raf); audio.pause(); view?.renderer.dispose(); }
window.addEventListener('pagehide', (e) => { if (!(e && e.persisted)) dispose(); });

function boot() {
  const g = ++gen, o = ctx, keep = o ? { cars: o.cars, cur: o.cur, got: o.got, rank: o.rank, tier: o.tier, lot: o.lot, arc: o.last ? turn(o.last) : o.arc, plan: o.plan, hostBtn: o.hostBtn } : {};
  loadArc(); if (!o) setTimeout(() => audio.prep(), 0); // 趁素材还在路上把声音台子搭好：要占主线程一百来毫秒，揭开封面以后再搭画面会顿
  createView(canvas).then((v) => {
    if (g !== gen) { v.renderer.dispose(); return; } view = v; pacer = new Pacer(v); hud = new Hud(v.renderer, v.tier ? Math.min(v.out, window.devicePixelRatio || 1) : 1, face); s = new Session(v, audio);
    ctx = { cars: 0, got: new Set(), rank: {}, tier: {}, lot: {}, arc: null, touched: false, view: v, s, hud, audio, vibrate: () => { try { dy.vibrateShort?.({}); } catch (e) { /* 无振动能力 */ } }, save, enter: enterDetail, light, warmUp, warm: () => { if (readySent && !detail && !detailReq && !detailErr) prepare(); }, /* 画面静着的时候接着备车内要用的，点进去更顺 */ prep: (hush) => detail?.prep(hush), want: null, leaving: false, hostBtn: false, ...keep, get wait() { return wanted === 'detail' && activeName === 'feed' && !detailErr; }, /* 一帧里脚本还腾得出几毫秒，留给后台备料 */ get spare() { return Math.max(2, Math.min(7, pacer.gap * 0.7 - pacer.cpu)); }, get fail() { return wanted === 'detail' && detailErr; }, /* 画面丢过、还藏着没露出来 */ get veil() { return veil; } };
    if (o && (!ctx.arc || ctx.arc.key === s.key)) v.car.paint(ctx.cars); takeArc(); feed = createFeed(ctx); layout(); sync(); prime = v.tier ? primer(s, v) : null; last = performance.now(); schedule();
  }).catch((e) => { console.error('[洗车] 启动失败', e); if (!readySent) { readySent = true; ready(); } plead(); });
}
font().catch(() => {}); boot();

// 预览与自检入口：可暂停实时循环、逐帧推进
window.__gameApp = { get view() { return view; }, get pacer() { return pacer; }, get s() { return s; }, get scene() { return activeName; }, get active() { return active; }, get ready() { return readySent; }, get hud() { return hud; }, get got() { return ctx.got; }, get rank() { return ctx.rank; }, get tier() { return ctx.tier; }, get last() { return ctx.last; }, get lot() { return ctx.lot; }, manual(on) { manual = on; if (on && raf !== null) { cancelAnimationFrame(raf); raf = null; } if (!on) { last = performance.now(); schedule(); } }, tick(dt, n = 1, draw = true) { for (let i = 0; i < n; i++) step(dt); if (draw) { view.now = !dt; render(); view.now = false; } }, to(scene) { wanted = scene; layout(); sync(); }, dispose };
