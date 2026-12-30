import './compat.js';
import { stage, size, onResize, onArea, onKey, onLife, onPointer, pressed, setScene, insets, frame as raf0, unframe } from './platform.js';
import { Cover } from './cover.js';
import { createView } from './core/view.js';
import { Session } from './core/session.js';
import { FIRST, Sound } from './core/audio.js';
import { Pacer } from './core/pace.js';
import { primer } from './core/prime.js';
import { landed } from './core/seed.js';
import { turn } from './core/save.js';
import { createDetail, forget } from './scenes/detail.js';
import { fetchInt, nurse } from './detail/interior.js';
import { CARS } from './core/cars.js';
import { pack, pathOf, track, untrack } from './files.js';
import { WideHud } from './hud.js';
import { Lens } from './lens.js';
import { Store } from './store.js';

const ready = dy.deferFeedReady();
// live 场景建好了；opened 加载画面撤了；touched 人动过手
const ATTR = { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: false }, now = () => performance.now(), wait = (ms) => new Promise((r) => setTimeout(r, ms));
const audio = new Sound(); let cover = null, view, s, hud, ctx = null, detail = null, lens, pacer, prime = null, gen = 0, face = 'sans-serif', live = false, opened = false, touched = false, dead = false, paused = false, manual = false, landing = false, raf = null, rest = null, last = 0, time = 0, told = false;

// ---- 加载画面。三维引擎接手以后仍由它画，画完把状态还给引擎
let coverT = 0, coverR = null; const progress = (v) => { if (cover) cover.to(v); };
function paint() {
  coverR = null; if (!cover || opened || paused) return; const t = now(), [w, h, d] = size(), k = view ? 0 : Math.min(2, d), dt = Math.min(0.1, (t - coverT) / 1000); coverT = t;
  if (!view) { const W = Math.round(w * k), H = Math.round(h * k); if (stage.width !== W || stage.height !== H) { stage.width = W; stage.height = H; } }
  cover.draw(stage.width, stage.height, stage.width / w, dt, t / 1000); if (view) view.renderer.resetState(); if (!told && (cover.has || t > 2500)) { told = true; ready(); } coverR = raf0(paint);
}
const show0 = () => { if (coverR === null && cover) { coverT = now(); coverR = raf0(paint); } };
const stop = () => { if (raf !== null) unframe(raf); raf = null; clearTimeout(rest); rest = null; };
const halt = (msg, retry = true) => {
  if (dead) return; dead = true; opened = false; stop(); audio.pause(); if (!told) { told = true; ready(); } if (dy.reportGameState) Promise.resolve(dy.reportGameState({ state: 'error', message: msg })).catch(() => {});
  // 画布要是彻底没了，自己什么也画不出来：请宿主弹一句，点哪儿都重来
  if (!cover) try { cover = new Cover(stage.getContext('webgl2', ATTR)); } catch (e) { cover = null; try { if (dy.showToast) dy.showToast({ title: msg, duration: 6000 }); } catch (e) { /* 弹不了就算了 */ } return; }
  cover.again = retry; cover.fail(msg, face); show0();
};

// ---- 布局：铺满窗口，文字与按钮让开宿主的控件
// big 窗口多大；room 眼下四边留了多少，goal 该留多少
let big = '', room = null, goal = null; const place = () => { const [w, h] = size(); hud.fit(w, h, room); };
function layout() {
  if (!view || !hud || dead) return; const [w, h, d] = size(), z = [w, h, d].join(), m = insets(w, h);
  // 窗口没变，只是宿主收放四周的控件。头一下点进来正好碰上：手里按着的接着按，松手了界面再挪
  if (z === big) { goal = m; return; }
  big = z; room = goal = m; const cut = view.resize(w, h, d); place(); lens.snap = true;
  // 按着的时候窗口变了大小：手上的活不停，坐标按新尺寸重算
  if (live && held) { spot(rx, ry); detail.refit(px, py); send('pointermove'); } else if (live) detail.cancel();
  if (cut && rest !== null) { clearTimeout(rest); rest = null; schedule(); }
}
function settle(dt) { if (room === goal || held) return; const e = 1 - Math.exp(-dt * 9), n = {}; let far = 0; for (const k of ['l', 't', 'r', 'b']) { n[k] = room[k] + (goal[k] - room[k]) * e; far = Math.max(far, Math.abs(goal[k] - n[k])); } room = far < 0.5 ? goal : n; place(); }
onResize(layout); onArea(layout);

// ---- 鼠标。只认左键；松开时可能没有坐标，沿用上一处
let held = false, sure = false, off = 0, rx = 0, ry = 0, px = 0, py = 0; const spot = (x, y) => { const [w, h] = size(); rx = x; ry = y; px = x / w * (hud ? hud.w : w); py = y / h * (hud ? hud.h : h); }, send = (type, e) => detail.input(type, px / hud.w * 2 - 1, 1 - py / hud.h * 2, px, py, { pointerId: 1, pointerType: 'mouse', button: 0, timeStamp: now(), ...e });
onPointer((type, x, y, e) => {
  const [w, h] = size(); if (dead) { if (type === 'pointerdown' && (!cover || cover.hit(x, y, w, h))) again(); return; } if (x >= 0 || x < 0) spot(x, y); if (!live || !opened) return;
  if (type === 'pointerdown') { if (e.button > 0) return; touched = true; held = true; audio.unlock(); send(type); } else if (type === 'pointermove') { if (held && e.buttons === 0) { held = false; send('pointerup'); return; } if (held) send(type); else hud.over(px, py); } else if (held && !(e.button > 0)) { held = false; send(type); }
});
const drop = () => { held = false; if (live) detail.cancel(); };
// 按着的时候切走窗口，宿主不一定报松手：它说过按着、后来又一直说没按着，就当松了
function slipped(t) { if (!held) { sure = false; off = 0; return; } const q = pressed(); if (q) { sure = true; off = 0; } else if (q === false && sure) { if (!off) off = t; else if (t - off > 200) { held = false; send('pointercancel'); } } }
onKey((down, e) => { if (down && live && opened) audio.unlock(); });

// ---- 存档：云端一份，本机一份
const start = (a) => ({ cars: a.cars, arc: turn(a), plan: a.fu, got: new Set(a.got), rank: Object.fromEntries(a.rk.map((r, i) => [i, r]).filter((q) => q[1] >= 0)), tier: Object.fromEntries(a.tr.map((r, i) => [i, r]).filter((q) => q[1] >= 0)), lot: { ...a.lot } });
const store = new Store((a) => {
  // 云端那份来晚了：人还没动手就按它重新站位；已经洗开了，手上这台不动，只把别的收下
  const go = () => { if (dead) return; if (!live || detail.info.swap) { setTimeout(go, 250); return; } if (!touched && detail.idle) { Object.assign(ctx, start(a)); if (a.car === s.key) view.car.paint(a.cars); detail.restore(); return; }
    for (const c in a.lot) if (!ctx.got.has(+c) && !(ctx.lot[c] && ctx.lot[c].w >= a.lot[c].w)) ctx.lot[c] = a.lot[c]; for (const c of a.got) ctx.got.add(c); a.rk.forEach((r, i) => { if (r >= 0 && !(ctx.rank[i] <= r)) ctx.rank[i] = r; }); a.tr.forEach((r, i) => { if (r >= 0 && !(ctx.tier[i] >= r)) ctx.tier[i] = r; }); }; go();
});
function save(car, cars, nu) { ctx.last = store.of(ctx, car, cars, nu); store.save(ctx.last); }

// ---- 前后台与沉浸
let seen = null; onLife((on, sc) => { if (seen === 'detail' && sc !== 'detail') drop(); seen = sc; setScene(sc); layout(); if (on === !paused) return; if (!on) { paused = true; drop(); audio.pause(); stop(); store.put(); return; } paused = false; audio.resume(); last = now(); store.load(); show0(); schedule(); });
if (typeof globalThis.addEventListener === 'function') globalThis.addEventListener('blur', drop);
// 显卡被系统收走：加载画面先顶上，还回来后整套画面重建，从手上这一步接着洗
let lostT = 0; if (typeof stage.addEventListener === 'function') {
  stage.addEventListener('webglcontextlost', (e) => { e.preventDefault(); if (dead) return; drop(); store.put(); audio.pause(); stop(); gen++; if (ctx) ctx.gone = true; forget(); if (view) view.renderer.dispose(); view = detail = prime = cover = null; live = opened = landing = false; big = ''; clearTimeout(lostT); lostT = setTimeout(() => halt('画面中断了，进度已保留'), 6000); });
  stage.addEventListener('webglcontextrestored', () => { if (dead || view) return; clearTimeout(lostT); if (!paused) audio.resume(); begin(); run(build()); });
}

// ---- 帧循环与画质调速
// 焦点：手上的工具落在哪就对在哪；没动手时对在镜头看着的那块车身上
let near = 4; function aim(dt) {
  const C = view.camera, q = s.rail.cur, e = C.position, d = Math.hypot(q.t[0] - q.p[0], q.t[1] - q.p[1], q.t[2] - q.p[2]), out = s.task.sp !== 'int' || detail.info.end; near = s.down || s.auto ? Math.max(0.35, e.distanceTo(s.at)) : out ? Math.max(0.9, d - (d > 3 ? 1.0 : 0.15)) : Math.max(0.4, d * 0.8); view.car.through(!out); view.focus(near, dt);
}
function step(dt) { time += dt; settle(dt); lens.update(dt, view.camera.aspect, detail); detail.update(dt); s.update(dt); aim(dt); audio.update(dt); detail.draw(time); }
function render() { view.draw(ctx.flat, hud, time); }
function schedule() { if (!paused && !dead && live && !landing && raf === null && rest === null && !manual) raf = raf0(frame); }
const sync1 = new Uint8Array(4), breathe = () => { const gl = view.renderer.getContext(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, sync1); rest = setTimeout(() => { rest = null; schedule(); }, 40); };
function frame() {
  raf = null; const t = now(); if (paused || dead || !live) return; const raw = t - last; if (opened && (pacer.early(raw) || pacer.jam(t))) { schedule(); return; } const dt = Math.min(0.05, Math.max(0.001, raw / 1000)); last = t; slipped(t); if (opened) pacer.frame(raw, !s.rail.moving && (s.done || !s.down && !s.auto));
  step(dt); /* chew：这几帧在编着色器，慢了不算画面太重 */ pacer.step(dt, s.down || s.auto || ctx.busy || hud.live, ctx.flat || ctx.chew > 0); if (ctx.chew) ctx.chew--; if (prime && opened) { prime.step(); if (prime.done) prime = null; }
  // 接着上回的洗：加载画面底下黑着灯摆好，灯亮起来才揭开
  if (!opened) { if (!detail.info.swap || view.U.shared.uLamp.value > 0.02 || t - born > 15000) { uncover(); return; } progress(Math.min(0.99, (cover ? cover.k : 0) + 0.002)); schedule(); return; }
  view.rest(!s.down && !s.auto); pacer.open(); render(); pacer.close(); pacer.sent(t); if (view.tier) schedule(); else breathe();
}
let born = 0; function uncover() {
  const g = gen; landing = true; view.draw(ctx.flat, hud, time, true); landed(view.renderer).then(() => { if (g !== gen || dead) return; landing = false; opened = true; view.rise(); if (cover) { if (coverR !== null) unframe(coverR); coverR = null; cover.dispose(); cover = null; view.renderer.resetState(); } if (!told) { told = true; ready(); } last = now(); schedule(); setTimeout(() => audio.load(FIRST), 60); setTimeout(() => audio.load(), 1500); if (view.tier) setTimeout(() => { if (g === gen && !dead) view.stash(); }, 1200); });
}

// 头一次打开和画面丢了重来走同一条路
let first = {}; async function build() {
  const g = ++gen, o = ctx, last0 = o ? { cars: o.cars, cur: o.cur, got: o.got, rank: o.rank, tier: o.tier, lot: o.lot, plan: o.plan, arc: o.last ? turn(o.last) : o.arc } : first, arc = last0.arc, key = arc ? arc.key : 'sedan', gone = (v) => { if (g === gen) return false; if (v) v.renderer.dispose(); return true; };
  const L = ['base', key + '-x', 'cabin', key + '-i'], n0 = last0.cars & 3, kin = {}; let got = 0, made = 0; const bar = () => progress(0.04 + got * 0.70 + made * 0.14); track(L, (v) => { got = v; bar(); }); for (const n of L) pack(n).catch(() => {});
  // 车里的东西和车外的一道备：素材同时下；着色器等车外的编完就接着编，不等素材
  const going = createView(stage, stage.getContext('webgl2', ATTR), key, size(), (x) => { made = x; bar(); }, (r, U) => { kin.renderer = r; kin.U = U; nurse(kin).rush = true; }), pre = fetchInt(key, CARS[key], n0, () => true); pre.catch(() => {});
  const v = await going; if (gone(v)) return; v.nursed = kin.nursed; view = v; pacer = new Pacer(v); await wait(0); if (gone()) return;
  hud = new WideHud(v.renderer, v.lite ? 1.25 : 1, face, true); s = new Session(v, audio); lens = new Lens(s, hud);
  ctx = { cars: 0, got: new Set(), rank: {}, tier: {}, lot: {}, arc: null, touched: false, view, s, hud, audio, vibrate: () => {}, save, light: () => {}, want: null, leaving: false, last: null, pre: { key, n: n0, full: false, p: pre }, ...last0 }; if (arc) v.car.paint(ctx.cars);
  const d = await createDetail(ctx); if (gone()) return; untrack(); progress(0.92); await wait(0); if (gone()) return;
  detail = d; layout(); s.update(0.016); d.mount(); lens.snap = true; live = true; prime = v.tier ? primer(s, v) : null; last = born = now(); progress(0.96); schedule();
}
const run = (p) => p.catch((e) => { if (ctx && ctx.gone && !dead) return; console.error('[洗车] 启动失败', e); halt('加载没有完成'); });
function begin() { cover = new Cover(stage.getContext('webgl2', ATTR)); show0(); dy.getFileSystemManager().readFile({ filePath: 'cover.jpg', success: async (r) => { try { const b = await createImageBitmap(new Blob([r.data], { type: 'image/jpeg' }), { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); if (cover) cover.picture(b); b.close(); if (view) view.renderer.resetState(); } catch (e) { /* 没有图也有进度线 */ } }, fail: () => {} }); }
// 出错后重来：能重新载入就重新载入，不能就从头再建一遍
function again() { try { if (globalThis.location && typeof globalThis.location.reload === 'function') { globalThis.location.reload(); return; } } catch (e) { /* 往下走 */ } dead = false; if (cover) { cover.dispose(); cover = null; } if (view) view.renderer.dispose(); view = detail = prime = null; live = false; try { begin(); } catch (e) { halt('画面中断了，进度已保留'); return; } run(build()); }
async function open() {
  const gl = stage.getContext('webgl2', ATTR); if (!gl) { if (!told) { told = true; ready(); } console.error('[洗车] 没有 WebGL2'); return; }
  begin(); try { const f = dy.loadFont && dy.loadFont('fonts/WashUI.ttf'); if (f) face = JSON.stringify(f) + ', sans-serif'; } catch (e) { /* 先用系统字 */ }
  setTimeout(() => audio.prep(), 0); const a = await Promise.race([store.load(), wait(1500)]); if (a) { first = start(a); store.taken = true; } await build();
}
run(open());

globalThis.__gameApp = { get view() { return view; }, get s() { return s; }, get scene() { return live ? 'detail' : ''; }, get active() { return detail; }, get ready() { return opened; }, get hud() { return hud; }, get got() { return ctx.got; }, get rank() { return ctx.rank; }, get tier() { return ctx.tier; }, get lot() { return ctx.lot; }, get last() { return ctx.last; }, get lens() { return lens; }, get pacer() { return pacer; }, store, manual(on) { manual = on; if (on) stop(); else { last = now(); schedule(); } }, tick(dt, n = 1, draw = true) { for (let i = 0; i < n; i++) step(dt); if (draw) { view.now = !dt; render(); view.now = false; } }, to() {} };
