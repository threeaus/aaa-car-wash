import { EXT, GLOSS, HERO, PLAN } from '../core/session.js';
import { glare, sat, strike, TUBES } from '../core/ui.js';
import { buildSteps, coat, fetchInt, forget, nurse, toss } from '../detail/interior.js';
export { forget };
import { bagsOf, fetchBits } from '../detail/bits.js';
import { home, open } from '../core/depot.js';
import { stations } from '../detail/stations.js';
import { CARS, ORDER, SLOT } from '../core/cars.js';
import { code, jobOf } from '../core/save.js';
import { cellOf, COUNT, Garage, plans, slotAt } from '../detail/garage.js';
import { arc, poseAz } from '../core/rail.js';
import { extSteps, fetchExt } from '../core/pack.js';
import { stocker } from '../detail/stock.js';
import { net } from '../core/net.js';
import { beat, dot, fence } from '../core/seed.js';
import { pathOf, Tour } from './tour.js';
import { Vector3 } from 'three';

const FOLEY = { lance: 'trigger', foam: 'trigger', spray: 'trigger', brush: 'clank', scraper: 'clank', mitt: 'cloth', towel: 'cloth', cloth: 'cloth', pad: 'cloth', vac: 'trigger' }, LOUD = { trigger: 1.5, clank: 1.2, cloth: 1.1 }, RUB = { mitt: 'scrub', brush: 'scrub', scraper: 'mud' }, GUNS = new Set(['lance', 'foam', 'spray', 'vac']);
// 主驾门洞里的一点：从方向盘和前排座椅之间穿过去，离四周最宽
const WAY = { sedan: [0.55, 1.11, 0.22], sport: [0.35, 0.90, 0.10], suv: [0.35, 1.56, 0.22] };
// 从车内深处下车：先到门洞正中，再斜穿到门外
const LEAVE = (key, tx) => { const w = WAY[key]; return [{ p: w, t: [tx * 0.5 - 0.30, w[1] - 0.32, -0.45], fov: 62, v: 1.5 }, { p: [1.45, w[1], w[2] * 0.6 - 0.15], t: [0, w[1] - 0.28, w[2] - 0.25], fov: 60, v: 2.2 }]; };
const nap = (ms) => new Promise((k) => setTimeout(k, ms));
// 一台车要用的东西。inn：车内的也要
const pull = async (key, n, an, inn, hurry) => { const c = CARS[key], [e, i] = await Promise.all([home(c.ext).then(() => fetchExt(key, an)), inn && fetchInt(key, c, n, hurry)]); return { key, e, i }; };
// 车内的包先下着，不拆：下载不占画面的工夫，拆才占
const stash = (key, n) => { for (const q of ['trim', CARS[key].int.split('/')[0], ...bagsOf(key, n)]) open(q).catch(() => {}); };
// 停在车里的那些步
const inside = (j) => !!j && !j.show && j.task >= EXT[j.pl || 0];
// 进详情要洗的是哪台车：存档里那台；没有存档、或这一趟已经洗开了，就是眼前这台
const wish = (ctx) => (ctx.arc && !ctx.prog ? ctx.arc.key : ctx.s.key);
// 节奏（秒），三种洗法一个样。hold：一道洗完先收起工具停一拍，看看成果再换下一件；除铁锈粉要等药液变紫，泡沫要等它挂住，油要看一眼亮起来的样子。next：换大工序前。
// least：一道至少动手这么久才算完，邻站顺手带到的不会让工具一露面就换掉；stuck：只剩零星几点、洗了这么久没进展就放行
const PACE = { hold: 0.55, iron: 1.1, foam: 0.8, oil: 0.9, next: 0.45, least: 2.4, stuck: 2.2 };
// 没下成的不算数，下回再备。单写在外面：写在 preload 里，这份数据会被 ctx.sip 一直拽着，换了车也放不掉
const fuse = (P, p) => { p.catch(() => { if (P.p === p) P.key = null; }); };
// 还在 Feed 时就先备着，点进来不用干等：先编着色器，load 才下文件。同一台车进去先洗车外，车内的只把包下好；另一款车、或要从车里接着洗的，要等的那几样也拆好
export function preload(ctx, load = true) {
  const { view, s } = ctx, key = wish(ctx), n = ctx.cars & 3, P = ctx.pre || (ctx.pre = {}), N = nurse(view), M = coat(view, key), hurry = () => ctx.wait, full = key !== s.key, inn = !ctx.prog && inside(ctx.arc); ctx.sip = () => N.sip() || !!M && M.sip(); ctx.fed = () => N.done && (!M || M.done); if (!load) return; if (!full && !inn) { stash(key, n); return; }
  /* 正备着、或场景已经自己取走的，不再备一份 */ if (P.key === key && P.full === full && P.inn === inn && (P.n === n || !inn || !P.p)) return; Object.assign(P, { key, n, full, inn, p: full ? pull(key, n, view.an, inn, hurry) : fetchInt(key, CARS[key], n, hurry) }); fuse(P, P.p); if (!inn) P.p.then(() => stash(key, n), () => {});
}
// 取走备好的那份，只能用一次：装上车以后贴图随车走，换下来就放掉了，再拿出来只剩空图。不管有没有现成的，都记下要的是哪台
const early = (ctx, key, n, full, inn) => { n &= 3; const P = ctx.pre || (ctx.pre = {}), p = P.key === key && P.full === full && P.inn === inn && (P.n === n || !inn) ? P.p : null; Object.assign(P, { key, n, full, inn, p: null }); return p; };
// 把一长串活分摊到多帧，一帧忙 pace() 毫秒左右。没人等的时候只做一点，显卡消化完上一口再喂下一口，Feed 照样顺；人在等、黑着灯，就多做一些。
// 活里交出来的若是函数，等它答 true 再往下；是 1，等显卡把交过去的做完。等不到也往下走
async function spread(g, r, pace) {
  for (let t = performance.now(); ;) {
    const { done, value } = g.next(); if (done) return value; if (!value && performance.now() - t < pace()) continue;
    const idle = fence(r), t0 = performance.now(); do await beat(); while ((value === 1 ? !idle() : value && !value() || pace() < 9 && !idle()) && performance.now() - t0 < 1500); t = performance.now();
  }
}
// 着色器头一回拿来画，显卡要停下来现编：黑着灯一份份过一遍，每份都等显卡做完；咽得快，下一口就多喂几份
function* steep(r, lots) {
  let n = 1; for (const N of lots) for (let any = true; any;) { any = false; const t = performance.now(); for (let i = 0; i < n; i++) any = N.sip() || any; if (any) { yield fence(r); n = performance.now() - t < 34 ? Math.min(8, n * 2) : 1; } }
}
// 搬进来，还没弄脏
const furnish = function* (view, s, d) { yield* s.moveIn(yield* buildSteps(view, d, true)); };
// 黑着灯换成另一台车：先腾掉眼前这台的车内，再把新车的贴图、网格一件件传进显卡，建好了整个换上。要从车里接着洗的，车内也一并装好
function* fit(view, s, { e, i }, n, lots) {
  const r = view.renderer, L = []; if (s.interior) { s.dropInterior(); s.buildTasks(); s.k = s.oi = 0; } yield* steep(r, lots); for (const t of [e.tAO, e.tFloor, e.tWAO, e.tTyre, e.tTread, e.tMud]) if (t) { r.initTexture(t); yield; }
  yield* extSteps(view, e, true); e.car.paint(n); e.car.group.traverse((m) => { if (m.isMesh) L.push(m); }); for (const m of L) { dot(r, m); yield; } view.setCar(e); s.setPack(); yield; if (i) yield* furnish(view, s, i);
}
export async function createDetail(ctx) {
  // 同一款车洗完过一遍，再洗时才给“自动洗”。洗法也随这款车洗过几种别的颜色一档档开放：头一种只有普通洗，第二种加精洗，第三种加至尊洗
  const had = (key) => [0, 1, 2, 3].some((n) => ctx.got.has(code(key, n))), canAuto = () => had(ctx.s.key), tiers = (key, n) => Math.min(PLAN.FULL, [0, 1, 2, 3].filter((c) => c !== (n & 3) && ctx.got.has(code(key, c))).length), planOf = (key, n) => Math.min(ctx.plan || 0, tiers(key, n));
  // 从头开始的，洗法按上回选的来（没开放到那一档就降下来）
  const plan = (j) => (j.task ? j : { ...j, pl: planOf(j.key, j.cars) });
  const { s, hud, audio, view } = ctx, U = view.U.shared, /* 灯快灭时画面也压到全黑：熄了灯窗外还亮着，直接切黑屏会跳一下 */ dusk = (v) => Math.max(0, Math.min(1, (v - 0.012) / 0.16)), R = view.renderer, expo = U.uExpo.value, tour = new Tour(s, U), key = wish(ctx), n0 = ctx.cars & 3, hurry = () => ctx.wait || !ctx.warm, pace = () => { if (ctx.gone) throw new Error('画面已经重来'); return ctx.dark ? 20 : hurry() ? 10 : 4; }; tour.expo = expo;
  s.book = stations; if (!s.stInt) { s.stInt = stations(s.key); s.buildTasks(); } if (ctx.arc && !ctx.prog) s.setPlan(plan(ctx.arc).pl, true);
  let mode = null, last = null, hold = 0, moved = 0, checkT = 0, end = false, evs = [], first = true, swap = null, next = null, nextErr = false, lamp = 1, lampG = 1, p = 0, g0 = 0, flash = 0, pend = null, show = null, burst = null, autoKey = '', tPrev = 0, roofed = null, cab = null, intro = null, downAt = 0, trav = 0, held = 0, knows = false, taps = 0, nudge = null, drip = 0, spin = 0, base = 0, ask = null, grab = null, slide = null, look = null; const garage = new Garage();
  // held0：从什么时候起停在车门外干等（0 没在等）
  let held0 = 0; const none = { of: null, done: false, v: 0, step: () => false, rush() {}, idle() {} }, stockUp = () => { const N = nurse(view); return s.interior ? Object.assign(stocker(s, view, () => N.v), { at: performance.now() }) : none; };
  // ---- 车内由后台备：取文件、建场景、弄脏，趁洗车外的时候一小段一小段做，不让人等。走到车门口还没好，才停在门外等一会儿
  // round 每重新开洗一回加一；tag 车里现在该是什么样，did 已经摆成了什么样；lazy 还没进详情，先只建不弄脏
  let crew = null, round = 0, did = '', rest = 0, fails = 0, fault = null, lazy = true; const cur = () => (show ? show.n : ctx.cars & 3), tag = () => (end ? [s.key, '洗净', s.tier] : [s.key, s.sd, s.plan, round]).join('|');
  // 还差什么：1 还没建 2 颜色不对 3 还没弄脏（或还没摆成洗净的样子）0 齐了。要从车里接着洗的，后两样由 lay 一并摆
  const lack = () => (!s.interior ? 1 : lazy || swap && inside(swap.job) ? 0 : s.interior.props.n !== cur() ? 2 : did !== tag() ? 3 : 0), set = () => stock.done && !crew && !lack();
  // 一帧做几毫秒。人在门口、黑着灯等，就多做一些；chew：这几帧忙的是备料，慢了不算画面太重
  const busy = () => !!(held0 || swap || ctx.wait), share = () => { if (ctx.gone) throw new Error('画面已经重来'); if (crew) crew.k++; ctx.chew = 3; return busy() ? 14 : ctx.spare; };
  // 弄脏到一半，局面又变了（换了洗法、换了颜色）：这一遍作废，回头重来
  const mess = function* (t) { const g = s.refill(true); for (let r; tag() === t && lack(); yield r.value) { r = g.next(); if (r.done) return true; } g.return(); return false; };
  const work = async (o) => {
    const on = () => { if (crew !== o || ctx.gone) throw new Error('不用备了'); };
    for (let w; (w = lack());) {
      const n = cur(), t = tag(), N = nurse(view); if (w === 1) { const d = await (early(ctx, s.key, n, false, true) || fetchInt(s.key, view.pack.cfg, n, busy)); if (held0) N.rush = true; await N.base; if (crew !== o || ctx.gone) toss(d); on(); await spread((o.g = furnish(view, s, d)), R, share); on(); stock = stockUp(); did = ''; }
      else if (w === 2) { const b = await fetchBits(s.key, n); on(); if (lack() === 2 && cur() === n) { s.interior.dress(b); stock = stockUp(); did = ''; } }
      else if (end) { s.shine(s.tier); did = t; } else { const ok = await spread((o.g = mess(t)), R, share); on(); if (ok) did = t; }
    }
  };
  // 看一眼还差什么，差就派人去备。没备成的隔几秒自己再来
  const tend = () => {
    if (crew || ctx.gone || ctx.dark || performance.now() < rest) return; const w = lack(); if (!w || swap && (swap.job.key !== s.key || w > 1 && !swap.in)) return; fault = null; const o = crew = { k: 0, d: net.d };
    work(o).then(() => { if (crew !== o) return; crew = null; fails = 0; open('show').catch(() => {}); if (s.task.sp === 'int' && !s.done && !end) gauge(); }, (e) => { if (crew !== o || ctx.gone) return; crew = null; console.warn('[洗车] 车内没备成', e); fault = e; rest = performance.now() + Math.min(20000, 3000 * 2 ** fails++); });
  };
  // 要换成另一台车了，手上这台的车内不用再备
  const fire = () => { const o = crew; crew = null; if (o && o.g) o.g.return(); };
  // 非等车内不可的时候：等它建好
  const built = async () => { fault = null; for (rest = 0; !s.interior || crew; await nap(50)) { if (ctx.gone) throw new Error('画面已经重来'); if (fault) throw fault; tend(); } };
  // 门口那条进度线走到几成：先是下载，再是建，最后是往显卡里传
  const near = () => (crew ? (crew.g ? 0.25 + 0.45 * (1 - Math.exp(-crew.k / 160)) : 0.25 * (net.n > crew.d ? (net.d - crew.d) / (net.n - crew.d) : 0)) : lack() ? 0 : 0.7 + 0.3 * stock.v);
  // 黑着灯把局面摆成做到第 j.task 步的样子。接着洗车内的，贴图、网格也一并传好，亮灯时门已经能开
  // 档里记着停在哪道工序。工序改过的按名字认回来；那道已经没有了，就接它后头那道
  const stepOf = (j) => { const L = s.tasks[Math.min(j.task, s.tasks.length - 1)].ops, i = L.indexOf(j.op); return i < 0 ? Math.min(j.oi || 0, L.length - 1) : i; };
  let laid = -1; const lay = function* (j) {
    if (inside(j)) { yield* steep(R, [nurse(view)]); if (stock.of !== s.interior) stock = stockUp(); for (const t = performance.now(); !stock.done && performance.now() - t < 3000;) { stock.rush(14); yield () => true; } }
    if (j.keep) return; yield fence(R); s.sd = j.sd ?? j.cars; s.setPlan(j.pl, true); yield* s.setup(j.task, true, !inside(j), stepOf(j), j.mp); laid = j.task; if (inside(j)) did = tag(); yield fence(R);
  };
  let lastN = [0, 0], swipe = null, stock = stockUp(), lent = false, calm = 0;
  // lent 存档里是另一款车，还没换上来：眼前这台只是暂放，这期间绝不写档
  // room 镜头此刻真正在哪：out 车外 / cab 车厢 / bay 箱口；doors 沿途要开关的门。
  // 门只认镜头走到了哪，不认做到了第几步：同一步被重来一遍、中途切走再回来，都照样先开门再进
  let room = 'out', doors = [];
  const at = (t, f) => evs.push({ t, f }), /* 顺手已经洗净的站点不再停，剩下的零星收尾时一并带净。要几乎全净才跳过；车外还剩整块没洗到的也得停，不然人没走到那一侧，沫就自己没了 */ ready = (t) => t.ops.every((o) => s.measureOf(t, o) >= s.opFor(t, o).need * 0.95 && !(t.sp === 'ext' && s.patch(t, o))), scope = () => (s.task.sp === 'int' ? `${s.stage}:${s.task.ph}` : `${s.stage}`), gate = (o) => { s.gate = { ...s.gate, ...o }; };
  // 毛巾声断续出现：响一两秒，静两三秒，长短都随机，免得一直蹭着膈应；擦的动作停了，静默照样往下走
  const tw = { t: 0, on: false }, rub = (dt, live) => { tw.t -= dt; if (tw.t <= 0 && (tw.on || live)) { tw.on = !tw.on; tw.t = tw.on ? 1.1 + Math.random() * 1.5 : 2 + Math.random(); } return tw.on ? 1 : 0; };
  // 手在屏幕上走多快（屏宽/秒）：工具从方向盘滑到后面的仪表台会一下子往里跳，那不算手快
  const eyeTo = new Vector3(), swift = () => { const C = view.camera, d = eyeTo.copy(s.at).sub(C.position), D = d.length() || 1, q = s.vel.dot(d) / D; return Math.sqrt(Math.max(0, s.vel.lengthSq() - q * q)) / (D * 2 * Math.tan(C.fov * Math.PI / 360) * Math.min(0.6, C.aspect)); };
  // 手往回走了没有：刷洗声跟着换一下，一来一回听得出来
  const way = new Vector3(), dirN = new Vector3(), turned = () => { const l = s.vel.length(); if (l < 0.10) return false; dirN.copy(s.vel).divideScalar(l); if (way.dot(dirN) < 0.1) { way.copy(dirN); return true; } way.lerp(dirN, 0.2).normalize(); return false; };
  // 从当前位姿到任务 k：途经被跳过的站点，路线始终连续
  const travel = (from, k, instant) => {
    const a = from === null ? null : s.tasks[from], b = s.tasks[k], cam = s.camOf(b), h = s.pk.h, cb = h.cabin, to = b.sp !== 'int' ? 'out' : b.st === 8 ? 'bay' : 'cab'; evs = []; doors = []; s.wish = null; s.entry = to !== 'out' && !(room === to && a && a.sp === 'int' && a.st === b.st);
    // 直接就位：车外的站点，或自检截图。进车不许走这条
    if (instant && (to === 'out' || instant === 2) || to === 'out' && room !== 'out') { s.rail.snap(cam); s.setDoors(to === 'cab' ? 1 : 0, to === 'bay' ? 1 : 0, true); s.showInterior(to !== 'out'); room = to; return 0; }
    if (to === 'out') { const nodes = arc(s.rail.cur, cam, 0).slice(1), far = nodes.length > 9; return s.rail.go(nodes, { vmax: far ? 6.2 : 5.4, wmax: far ? 76 : 66, min: 1.1, up: 0.38, dn: 0.64 }); }
    const F = 1.5, N = [], hop = room === to && a && a.sp === 'int' && a.st === b.st, speed = (n) => (Math.abs(n[0]) < cb.x_in + 0.15 && n[2] > -cb.rear_y - 0.2 ? (hop ? 1.36 : 0.8) : Math.abs(n[0]) < 1.35 && n[2] > -cb.rear_y ? 1.0 : 1.9), put = (L) => { for (const n of L) N.push({ p: n.p, t: n.t, fov: n.fov || cam.fov, v: (n.v || speed(n.p)) * F }); }; if (set()) s.showInterior(true);
    if (hop) { s.setDoors(to === 'cab' ? 1 : 0, to === 'bay' ? 1 : 0); put(a.ci === b.ci ? [b.cam] : pathOf(to === 'bay' ? s.bay : s.cab, a.ci, b.ci, true)); return s.rail.go(N, { vmax: 2.3, wmax: 86, min: 0.75, up: 0.34, dn: 0.60 }); }
    // 读档或换页回来：人还在车外，门关着，重新走一遍开门进车
    const e = s.inEnd ? s.bay.length - 1 : 0, E = s.bay[e].cam, z = Math.sign(E.p[2]), c0 = s.cab[0].cam, A = { p: [2.55, c0.p[1] + 0.22, -0.85], t: [h.hinge.doorFL.o[0] * 0.9, c0.p[1] - 0.30, 0.15], fov: 58 }, K = { p: [0.1, E.p[1] + 0.18, z * (Math.abs(E.p[2]) + 1.45)], t: [0, E.t[1], E.t[2]], fov: 62 };
    if (instant) { s.setDoors(0, 0, true); room = 'out'; s.rail.snap(to === 'cab' ? { p: [3.75, A.p[1] + 0.30, -0.55], t: [0.55, A.t[1] - 0.05, 0.15], fov: 58 } : { ...K, p: [K.p[0], K.p[1] + 0.06, K.p[2] + z * 0.8] }); }
    if (to === 'cab') {
      // 绕到驾驶门斜后方，看着门打开，再推近。接着上回洗、停靠点又在里头的，从门洞中间斜穿过去
      const w = WAY[s.key], deep = b.ci > 3 && instant, L = arc(s.rail.cur, A, 0).slice(1); put(L.map((n) => ({ ...n, v: 2.1 }))); const gA = N.length;
      put(deep ? [{ p: [1.45, w[1], w[2] * 0.6 - 0.15], t: [0, w[1] - 0.28, w[2] - 0.25], fov: 60, v: 1.3 }, { p: w, t: [b.cam.t[0] * 0.5 - 0.30, w[1] - 0.32, -0.45], fov: 62, v: 1.0 }, { ...b.cam, v: 0.95 }] : [c0, ...pathOf(s.cab, 0, b.ci, true)]);
      /* 接着上回的洗：人已经站在车门外，等车里备齐就开门，走快些 */ if (instant) for (const n of N) n.v *= 1.7;
      const T = s.rail.go(N, instant ? { vmax: 4.4, wmax: 95, min: 2.6 } : { vmax: 3.2, wmax: 66, min: 3.3 }), pass = s.rail.when(gA + 1); doors.push({ t: instant ? 0 : Math.max(0, pass - 2.3), pass, g: { doorFL: 1, trunk: 0 }, need: 'doorFL', to: 'cab' }); return T;
    }
    // 车厢收工：退到驾驶门、下车关门，沿车外走到箱口；人已在车外就直接绕过去
    if (room === 'cab') {
      const c = a && a.st === 7 ? a.ci : 0, o = s.cab[c].cam, w = WAY[s.key], v = E.via || [], x0 = Math.max(0, v.findIndex((n) => Math.abs(n.p[0]) >= 1.4)), far = (n) => Math.hypot(n.p[0] - o.p[0], n.p[2] - o.p[2]); /* 至尊洗收在车里最深处：不再沿路把每一站看一遍，从最近的一点接上出门的路；大G 从两个前座中间退出来 */ if (c <= 3) put(pathOf(s.cab, c, 0, true)); else if (s.inEnd) { if (o.p[2] < -0.45) put([{ p: [0.05, w[1] + 0.085, -0.12], t: [Math.min(-0.35, o.t[0] * 0.5 - 0.33), w[1] - 0.38, -0.38], fov: 60 }]); N.push(...LEAVE(s.key, o.t[0])); } else { const I = v.slice(0, x0); put(I.slice(I.reduce((b, n, i) => (far(n) < far(I[b]) ? i : b), 0))); } const out = N.length + 1; let box = 0;
      if (!s.inEnd) { const L = v.slice(x0).filter((n) => Math.abs(n.p[0]) > 1.4), q = L[L.length - 1]; put(L); put([{ p: [q.p[0] * 0.86, K.p[1], z * (Math.abs(E.p[2]) + 0.75)], t: [0.1, E.t[1] + 0.12, E.t[2]], fov: 62 }, K]); box = N.length; }
      else { const n1 = { p: [1.72, 1.5, -1.05], t: [0.5, 1.2, -0.5], fov: 60 }, n2 = { p: [2.6, 1.6, -2.3], t: [0.2, 1.2, -1.7], fov: 60 }, bk = { p: [0.34, 1.52, -4.55], t: [0.12, 1.15, -2.2], fov: 62 }; put([n1, n2]); put(arc(n2, bk, 0).slice(1)); box = N.length; put([{ p: [0.32, 1.46, -3.3], t: [0.1, 1.1, -2.0], fov: 62, v: 1.1 }]); }
      put([E]); const j = N.length; put(pathOf(s.bay, e, b.ci)); const T = s.rail.go(N, { vmax: 3.2, wmax: 72, min: 1.6 }), t1 = s.rail.when(out + (s.key === 'sport' ? 2 : 1)), t2 = s.rail.when(box || j); /* 箱盖等人绕到车尾、看得见了再掀 */ doors.push({ t: t1, pass: t1, g: { doorFL: 0 }, to: 'out' }, { t: Math.max(t1, t2 - 1.0), pass: t2, g: { trunk: 1 }, need: 'trunk', to: 'bay' }); return T;
    }
    put(instant ? [K] : arc(s.rail.cur, K, 0).slice(1)); const gK = N.length; put([E]); put(pathOf(s.bay, e, b.ci)); if (instant) for (const n of N) n.v *= 1.6; const T = s.rail.go(N, instant ? { vmax: 3.6, wmax: 80, min: 2.4 } : { vmax: 2.2, wmax: 48, min: 2.6 }), pass = s.rail.when(gK + 1); doors.push({ t: instant ? 0 : Math.max(0, pass - 2.5), pass, g: { doorFL: 0, trunk: 1 }, need: 'trunk', to: 'bay' }); return T;
  };
  // 每帧看一眼：镜头快到门口就开门；到了门口门还没开够，就在门外等着，绝不穿门。
  // 车内的东西没备齐时也先停在门外，玻璃照旧深色、门先不开：一画车内就要等着色器编完，画面会冻住好几秒。停着就在底部走一条进度线
  const port = () => {
    const r = s.rail, lit = !swap || lamp > 0.4, ok = set(); let cap = 1; for (const d of doors) { const now = r.s * r.T, into = d.need && d.to !== room; if (into && ok && !s.interior.shown) s.showInterior(true); if (!d.on && now >= d.t && (!into || ok && lit)) { d.on = true; gate(d.g); } if (into) { if (!ok || !lit) { const x = Math.max(0, d.t - 0.05) / r.T, at = r.s >= Math.min(x, cap) - 0.02 / r.T, t = performance.now(); cap = Math.min(cap, Math.max(r.s, x)); if (!ok) { if (at && !held0) { held0 = t; nurse(view).rush = true; } if (!crew && !lack()) stock.step(at ? 12 : 1, at ? t - Math.max(held0, stock.at) : 0); } } if (s.shut[d.need] < 0.8) cap = Math.min(cap, d.pass / r.T); } if (now >= d.pass && !(d.need && s.shut[d.need] < 0.8)) room = d.to; } r.cap = cap; if (ok || cap === 1) held0 = 0;
  };
  // 从 Feed 点进来：镜头到位后，水枪先在玩家点的那处横扫一把，动作接上，也顺带示范“按住拖”。一碰屏幕就交还玩家
  const V = new Vector3(), lead = (dt) => {
    if (mode || moved > 0 || s.auto || s.done || end || swap || pend || cab) { if (mode !== 'wash') s.release(); intro = null; return; } if (s.rail.left > 0.35) return; const o = intro;
    if (!o.a) { const P = s.pk.probe, vis = (x) => { V.set(...x).project(view.camera); return V.z < 1 && Math.abs(V.x) < 0.7 && Math.abs(V.y) < 0.5; }; let h = o.hit; if (!h || !vis(h)) { const i = s.leftover(P, s.op); h = i === undefined ? null : [P.P[i * 3], P.P[i * 3 + 1], P.P[i * 3 + 2]]; } if (!h || !vis(h)) { intro = null; return; } o.a = [V.x, V.y]; o.d = V.x > 0 ? -1 : 1; }
    o.t += dt; const u = Math.min(1, o.t / 1.5), e = u * u * (3 - 2 * u), x = o.a[0] + o.d * 0.62 * e, y = o.a[1] + 0.07 * Math.sin(e * 6.28); if (!s.down) { if (!s.press(x, y)) { intro = null; return; } } else s.move(x, y); if (u >= 1) { s.release(); intro = null; }
  };
  // 习惯点按的人：短促一点就松手，提醒“长按”；真的按住拖过就算学会了，之后只在连点三下时再提一次。只在车外提，进了车里不再提
  const tapped = (px, py) => { if (s.auto || s.done || !s.op.ok || s.rail.moving || s.task.sp === 'int') return; taps++; if (taps >= (knows ? 6 : 2)) { nudge = { t: 2.8, p: [px, py] }; taps = 0; } };
  // 收工评级：灯管字一段段起辉，亮稳了停一会儿；切到车头正面时断电，再在底部按钮上方起一个小的陪着巡游，不从车身上横穿过去。响声是继电器和镇流器，不拖音
  const LIT = 0.35, GAP = 0.085, full = () => LIT + GAP * TUBES[show.rank].L.length + 0.27, grade = () => {
    if (!end || !show || !TUBES[show.rank] || swap || !show.ph) return; const b = hud.box, X = hud.w / 2, h = Math.min(178, (b.b - b.t) * 0.28), y = b.t + (b.b - b.t) * 0.24, t = show.t, F = full();
    if (show.ph === 1) { hud.tube(show.rank, X, y, h, sat(t / 0.3), (i) => strike(t - LIT - i * GAP) * (1 + (t > F ? 0.7 * Math.exp(-(t - F) * 4) : 0))); return; }
    const off = show.back ? 0 : 1 - sat(t / 0.2); if (off > 0) hud.tube(show.rank, X, y, h, off, () => off);
    hud.tube(show.rank, X, b.b - 124, 54, show.back ? sat(t - 9) : sat((t - 0.5) / 0.15), (i) => (show.back ? 1 : strike(t - 0.6 - i * 0.05)));
  };
  // 点一下：工具从那里自己扫一把，沿着最近的脏处走
  const sweep = () => {
    const P = s.probeOf(s.task), op = s.op, L = P.list(s.task.bit, op.only || 0).filter((i) => !op.ok(P.S, i * 4)), W = [s.at.clone()], w = new Vector3(), D = op.r * 1.15, C = L.filter((_, i) => i % Math.max(1, Math.floor(L.length / 160)) === 0).map((i) => s.toWorld(new Vector3(P.P[i * 3], P.P[i * 3 + 1], P.P[i * 3 + 2]), P.G[i])).filter((v) => { w.copy(v).project(view.camera); return w.z < 1 && Math.abs(w.x) < 0.95 && Math.abs(w.y) < 0.9; });
    for (let n = 0; n < 7 && C.length; n++) { const c = W[W.length - 1]; let b = -1, bd = 1e9; C.forEach((v, i) => { const d = v.distanceTo(c); if (d < bd && W.every((q) => q.distanceTo(v) > D)) { bd = d; b = i; } }); if (b < 0 || bd > D * 4) break; W.push(C[b]); }
    if (W.length < 2) { s.release(); return; } swipe = { t: 0, W, T: 0.14 * (W.length - 1) + 0.1 };
  }, glide = (dt) => {
    if (s.done || end || swap || pend || s.auto) { swipe = null; if (mode !== 'wash') s.release(); return; } const o = swipe; o.t += dt; const f = Math.min(1, o.t / o.T) * (o.W.length - 1), i = Math.min(o.W.length - 2, Math.floor(f)), v = o.W[i].clone().lerp(o.W[i + 1], f - i).project(view.camera); if (s.down) s.move(v.x, v.y); else s.press(v.x, v.y); if (o.t >= o.T) { swipe = null; s.release(); }
  };
  // 手指一直没抬：镜头到下一站，接着洗，不用重新按
  const follow = () => { if (!last || mode || s.done || pend || end || swap || cab || s.auto || !s.op.ok || ask || s.rail.left > (s.task.sp === 'ext' && moved > 0 ? 0.6 : 0.35)) return; if (s.press(...lastN)) mode = 'wash'; };
  const cue = () => { const f = FOLEY[s.op.tool]; if (f) audio.play(f, LOUD[f]); };
  // mine 眼前这一趟写下的（或接着洗的）那条记录；anew 这一趟是点了“重新洗”开的头。
  // 重新洗的头一处还没洗完，旧记录先留着，后悔了回车库还能接着原来的洗；档比人到得晚，档里那台又洗得更多，也先不盖
  let mine = null, anew = false; const live = () => !!mine && ctx.lot[code(ctx.cur, ctx.cars)] === mine;
  // 记到哪一步：这道刚洗完、正歇着的，记成下一道
  const spot = () => { if (ask) return [0, 0]; if (pend) return [pend.k, 0]; const k = s.k, oi = s.oi; return !s.done ? [k, oi] : oi + 1 < s.task.ops.length ? [k, oi + 1] : k + 1 < s.tasks.length ? [k + 1, 0] : [k, oi]; };
  const record = () => {
    if (lent) return; const c = code(ctx.cur, ctx.cars), old = ctx.lot[c], [k, oi] = spot(), w = Math.max(1, Math.min(999, Math.round(whole(k, oi, k === s.k && oi === s.oi ? p : 0) * 1000)));
    if (k > 0 && (!old || old === mine || anew || w > old.w)) ctx.lot[c] = mine = { task: k, oi, pl: s.plan, q: [Math.round(s.mark[0] * 100), s.mark[1]], sd: s.sd, mp: s.task.sp === 'int' && s.mp || undefined, w, op: s.tasks[k].ops[oi] }; ctx.save(ctx.cur, ctx.cars, anew && !live());
  };
  // 要收的东西正好在底部按钮底下：把按钮收起来，不然一点就点到按钮上；收完也不再冒出来，免得正要下手时碰着
  const by = (x, y, rx, ry) => s.opId === 'pick' && !!s.interior && s.interior.props.left(s.task.cam.id).some((i) => { const w = s.itemNdc(i); return Math.abs((1 - w.y) / 2 * hud.h - y) < ry && Math.abs((w.x + 1) / 2 * hud.w - x) < rx; }); let shy = false, dodge = [false, false]; const covered = () => shy = shy || by(hud.w / 2, hud.box.b - 44, 120, 70);
  // 到站收拾停当、换工序、切走、打开车库时各记一次；在车里还记下洗成什么样
  let due = 0; const jot = () => { due = 0; if (end || swap || lent) return; if (s.task.sp === 'int') s.mp = s.tally(); record(); };
  // 到站先看这一站还剩多少活：前几道已经够了的跳过，进度从这会儿的样子算起。车内后到的，备齐了再看一遍
  const gauge = () => { while (s.oi < s.task.ops.length - 1 && s.measure() >= s.op.need && !s.loose) s.oi++; g0 = 0; s.more = s.spare(); base = s.measure(); };
  const enter = (k, oi = 0, instant = false) => {
    hold = 0; const from = first ? null : s.k; s.release(); mode = null; pend = ask = null; s.k = k; s.oi = oi; s.p = s.bestP = p = 0; s.idle = s.grind = 0; s.aidN = 0; s.done = false; s.more = null; travel(from, k, instant); first = false; record(); due = s.task.sp === 'int' ? 0.5 : 0; at(Math.max(0.2, s.rail.left * 0.75), cue); gauge(); if (s.auto && scope() !== autoKey) s.setAuto(false); };
  // 只在真正洗净擦干时庆祝：漆面扫过一道光、几点星光，镜头停一拍再走
  const party = (n = 9) => {
    const L = [], inT = s.task.sp === 'int' && !end, P = inT ? s.interior.probe : s.pk.probe, w = new Vector3(), C = view.camera, px = []; for (let i = 0; i < 260 && L.length < n; i++) { const k = Math.floor(Math.random() * P.count); w.set(P.P[k * 3], P.P[k * 3 + 1], P.P[k * 3 + 2]); s.toWorld(w, P.G[k]); const v = w.clone().project(C); if (v.z > 1 || Math.abs(v.x) > 0.86 || v.y > 0.62 || v.y < -0.8) continue; const x = v.x * hud.w / 2, y = v.y * hud.h / 2; if (px.some((q) => Math.hypot(q[0] - x, q[1] - y) < 58) || !s.seen(k, P)) continue; px.push([x, y]); L.push({ w: w.clone(), s: 54 + Math.random() ** 2 * 96, t: 0.08 + L.length * 0.075 + Math.random() * 0.06, d: 0.55 + Math.random() * 0.35 }); }
    burst = { t: 0, L, inT }; ctx.vibrate(); if (inT) glow(); else audio.play('water', 0.4);
  };
  const glow = () => { audio.play('cloth', 1.2); audio.play('switch', 0.7); audio.play('latch', 0.9, 0, { rate: 1.3, after: 0.02 }); };
  const advance = () => {
    s.done = false; const t = s.task, was = s.oi; let oi = was + 1; while (oi < t.ops.length) { s.oi = oi; if (s.measure() < s.op.need || s.loose) break; oi++; }
    s.grind = 0; if (oi < t.ops.length) { s.oi = oi; s.more = s.spare(); s.p = s.bestP = p = g0 = 0; base = s.measure(); s.idle = 0; s.aidN = 0; cue(); jot(); return; } s.oi = was;
    // 已经被顺手洗净的站点直接路过
    const T = s.tasks, st = t.st; let k = s.k + 1; while (k < T.length && (T[k].st === st || T[k].sp === 'int') && ready(T[k])) k++; s.tidy(k); if (k >= T.length || T[k].st !== st) s.finishStage(st);
    if (k >= T.length) { finish(); return; } if (T[k].st === st && T[k].ph === t.ph) { enter(k); return; }
    const clean = st === 5 || t.ph === 3; s.done = true; pend = { k, t: clean ? 1.6 : st === 6 ? 1.1 : PACE.next, clean }; s.release(); mode = null; if (clean) { if (t.ph === 3) s.finishCabin(); party(); } if (t.sp !== 'int') { const c = s.rail.cur; s.rail.go([{ p: c.p.map((x, i) => { const q = x + (x - c.t[i]) * 0.24, m = [4.5, 2.9, 6.2][i]; return Math.abs(q) > m && Math.abs(q) > Math.abs(x) ? Math.sign(x) * Math.max(m, Math.abs(x)) : q; }), t: [...c.t], fov: c.fov }], { vmax: 9, wmax: 99, min: 1.6 }); }
  };
  // 兜底：某件杂物迟迟没点到，就自动收走，绝不卡关
  const pickLeft = () => { if (end || swap || s.done || s.auto || s.opId !== 'pick' || s.rail.moving || s.idle < 10) return false; const i = s.interior.props.left(s.task.cam.id)[0]; if (!i) return false; s.idle = 7; s.interior.props.take(i); return true; };
  // 去洗某台车：有没洗完的就从那儿接着；re 是重新洗
  const start = (key, cars, re) => { const r = !re && ctx.lot[code(key, cars)]; return r ? jobOf(key, cars, r) : { ...plan(jobOf(key, cars)), anew: !!re }; };
  // 下一辆：先把没洗过的车型轮到，之后优先没洗过的颜色；轮到的这款有洗到一半的，就先接着那台
  const following = () => { const o = ORDER.indexOf(ctx.cur), L = Array.from({ length: 12 }, (_, i) => ({ key: ORDER[(o + i + 1) % 3], cars: ctx.cars + i + 1 })), j = L.find((j) => !had(j.key)) || L.find((j) => !ctx.got.has(code(j.key, j.cars))) || L[0], h = L.find((q) => q.key === j.key && ctx.lot[code(q.key, q.cars)]) || j; return start(h.key, h.cars); };
  const finish = () => {
    const me = code(s.key, ctx.cars), rk = s.rank, it = s.interior; ctx.got.add(me); /* 评级只升不降：盖章、巡游、展柜都用历史最高 */ if (!(ctx.rank[me] <= rk)) ctx.rank[me] = rk; /* 这一趟用的洗法，巡游按它摆；车库里看，按洗过的最讲究的那种 */ s.tier = s.plan; if (!(ctx.tier[me] >= s.plan)) ctx.tier[me] = s.plan; delete ctx.lot[me]; mine = null; anew = false;
    s.inOk = end = s.done = true; did = tag(); swipe = pend = mode = null; s.setAuto(false); s.release(); s.showInterior(true); it.sim.pull(0, 0, 0, 0, 3); s.pk.sim.pull(0, 0, 0, 0, 3); const f = view.floor.userData.u; f.uSoap.value = f.uMud.value = 0; s.wetness = 1; evs = []; doors = [];
    show = { ph: 0, t: 0, key: s.key, n: ctx.cars & 3, rank: ctx.rank[me], back: null }; const j = following(); ctx.save(j.key, j.cars);
    // 普通洗收在车厢里：退出来，下车，关门，绕到车头斜前方。跑车门是掀起来的，路过时不抬头
    if (s.task.st === 7) {
      const c0 = s.cab[0].cam, H = HERO[s.key], A = { p: [2.55, c0.p[1] + 0.22, -0.85], t: [s.pk.h.hinge.doorFL.o[0] * 0.9, c0.p[1] - 0.30, 0.15], fov: 58, v: 2.2 };
      const L = s.task.ci > 3 ? LEAVE(s.key, s.task.cam.t[0]) : pathOf(s.cab, s.task.ci, 0).map((n) => ({ ...n, t: [n.t[0], Math.min(n.t[1], n.p[1] - 0.18), n.t[2]], v: 1.6 }));
      s.rail.go([...L, A, ...arc(A, poseAz(38, 7, 5.4, [0, H.t[1], 0.5], 60), 0).slice(1).map((n) => ({ ...n, v: 4.4 }))], { vmax: 4.4, wmax: 66, min: 3.0 }); const t = s.rail.when(L.length + 1) * 0.94; doors.push({ t, pass: t, g: { doorFL: 0 }, to: 'out' }); glow(); return;
    }
    // 沿视线反方向直退出箱口，盖子合上，停在斜后方庆祝；随后黑场切进巡游
    const c = s.rail.cur, z = Math.sign(c.p[2]), back = { p: [c.p[0], c.p[1] + 0.10, z * Math.max(Math.abs(c.p[2]) + 0.9, 4.1)], t: [c.t[0] * 0.5, c.t[1], c.t[2]], fov: c.fov + 2, v: 1.3 }, mid = { p: [c.p[0] * 0.9, c.p[1] + 0.05, z * (Math.abs(c.p[2]) + 0.5)], t: [...c.t], fov: c.fov, v: 0.9 };
    const H = HERO[s.key], side = poseAz(z > 0 ? 24 : 152, 7, 5.3, [0, H.t[1], z * 0.6], 60); s.rail.go([mid, back, side], { vmax: 2.0, wmax: 28, min: 4.2 }); { const t = s.rail.when(2) * 0.80; doors.push({ t, pass: t, g: { doorFL: 0, trunk: 0 }, to: 'out' }); } glow();
  };
  // ---- 换车与展柜：job = { key 车型, cars 车漆序号, task 从哪一步开始, show 只观摩 }。先下载，熄灯后切换，再亮灯
  // 同一款车只洗车外的，什么都不用等
  const fetchCar = async (key, n, inn) => { if (key !== s.key) return early(ctx, key, n, true, inn) || pull(key, n, view.an, inn, () => !!swap); if (!inn) return {}; await built(); return { b: await fetchBits(key, n) }; };
  const prefetch = (j = swap ? swap.job : following()) => { const { key } = j, n = j.cars & 3, inn = inside(j); if (next && next.key === key && next.n === n && next.inn === inn || nextErr) return; const t = { key, n, inn }; next = t; fetchCar(key, n, inn).then(async (d) => { if (d.e) { const M = coat(view, key); await Promise.all([M && M.all, inn && nurse(view).base, inn && nurse(view).all]); } t.data = d; if (!inn) stash(key, n); }).catch((e) => { console.warn('[洗车] 车辆加载失败', e); if (next === t) { next = null; nextErr = true; } }); };
  const change = (job, fast) => { if (swap) return; if (cab) { cab = null; lamp = U.uLamp.value = U.uFade.value = 0; /* 车库页底下先把灯熄了，收起来时不会又看见刚才那台 */ } nextErr = false; if (job.key !== s.key) fire(); swap = { t: 0, job, fast }; prefetch(job); for (const q of [inside(job) && nurse(view), job.key !== s.key && coat(view, job.key)]) if (q) q.rush = true; lampG = 0; audio.play('switch', 0.8); s.setAuto(false); s.release(); mode = null; };
  // 黑着灯换上：一段段做，进度线照常走（busy 就是还没做完的那串活）；做完由 land 收尾
  const install = () => {
    const o = swap, j = o.job, d = next.data, N = nurse(view); next = null; lent = false; o.full = !!d.e; swipe = pend = burst = null; evs = []; doors = []; room = 'out';
    o.busy = (function* () { if (d.e) { s.plan = j.show ? 0 : j.pl || 0; fire(); yield* fit(view, s, d, j.cars & 3, [coat(view, j.key), inside(j) && N].filter(Boolean)); } else if (d.b && s.interior.props.n !== d.b.n) { s.interior.dress(d.b); stock = stockUp(); } if (!j.show) yield* lay(j); })();
    spread(o.busy, R, () => { if (ctx.gone) throw new Error('画面已经重来'); return 20; }).then(() => settle(o)).catch((e) => { if (ctx.gone) return; console.warn('[洗车] 换车失败', e); o.busy = null; if (away === o) { away = null; swap = o; ctx.light(); } if (swap === o) nextErr = true; });
  };
  // 都做完了，收尾
  const settle = (o) => { const g = o && o.busy; if (!g) return; while (!g.next().done); o.busy = null; if (away === o) { away = null; swap = o; land(o.job); leave(); ctx.light(); } else land(o.job); };
  // 正黑着灯，人退回了 Feed。换的是整台车：Feed 先跟着黑一会儿，这边接着换，换好再亮；
  // 还是这台车：车里从外面看不见，不陪着做完，只把车外摆成该有的样子就放人走，回来时再重新布置（redo）
  let away = null, redo = null;
  const drop = (o) => { const j = o.job; if (o.full || j.show) { away = o; swap = null; ctx.dark = true; return true; } o.busy.return(); o.busy = null; if (!j.keep) { s.setPlan(j.pl, true); s.preset(j.task, true); laid = j.task; lent = true; } land(j); if (!j.keep && inside(j)) { redo = j; did = ''; } lent = false; return false; };
  const land = (j) => {
    if (stock.of !== s.interior) stock = stockUp(); s.setPlan(j.show ? 0 : j.pl || 0, true); if (!j.show && !j.keep && !inside(j)) round++; view.car.paint(j.cars); evs = []; ask = null; doors = []; room = 'out'; pend = null; burst = null; U.uExpo.value = expo; moved = 0; shy = false; ctx.prog = null; swap.in = 1; view.reflK = 1;
    /* 上回停在车里的，门还开着：先关上、收好车里，不然重新洗就成了开着门冲水。要进车的，走到门口自己会再开 */ s.setDoors(0, 0, true); s.showInterior(false); view.car.u.uGA.value = 1;
    if (j.show) { s.polish(s.tier = ctx.tier[code(j.key, j.cars)] ?? 1); end = true; show = { ph: 2, t: 8.9, key: j.key, n: j.cars & 3, rank: ctx.rank[code(j.key, j.cars)] ?? null, back: j.back || null }; /* 车内还没到、或还是别的颜色：先只在车外转，备齐了再带人进去看 */ did = s.interior ? tag() : ''; s.inOk = set(); tour.start(); return; }
    end = false; show = null; tour.stop(); ctx.cars = j.cars; ctx.cur = j.key; first = true; if (!j.keep) { mine = j.rec || null; anew = !!j.anew; } if (!j.keep && laid !== j.task) { s.preset(j.task, !inside(j)); if (inside(j)) did = tag(); } laid = -1; if (j.q) s.mark = [...j.q]; if (j.ask ?? (!j.task && !j.oi && !j.keep && tiers(j.key, j.cars) > 0)) inquire(true); else enter(Math.min(j.task, s.tasks.length - 1), stepOf(j), true);
  };
  const again = () => (show && show.back ? { ...show.back, cars: ctx.cars } : following());
  // 接着档里的进度洗：灯暗一下再亮，人已经站在那一步跟前。返回 false 是从头开始，照常开场
  const restore = () => { if (!api.idle) return false; const j = plan(ctx.arc), same = j.key === s.key; if (same) s.setPlan(j.pl, true); if (!same || j.task > 0) { lent = true; change(j, true); return true; } anew = !!j.anew; return false; };
  const pick = (c) => { const key = SLOT[c >> 2], n = c & 3; if (!ctx.got.has(c)) return; if (show && show.key === key && show.n === n) { cab = null; if (!tour.on && !tour.o) tour.start(); return; } change({ key, cars: n, show: true, back: show ? show.back : { key: s.key, task: spot()[0], oi: spot()[1], sd: s.sd, mp: s.task.sp === 'int' ? s.mp : undefined, q: s.mark, pl: s.plan, ask: !!ask, rec: mine, anew } }); };
  // 打开车库：手上这台先存一笔，画面和自动洗都停在这一刻，收起来接着走。live：手上这台已经有自己的进度
  const openCab = () => {
    jot(); const me = show ? code(show.key, show.n) : code(s.key, ctx.cars); s.release(); mode = intro = swipe = null; hush(); look = cab = { t: 0, sel: cellOf(me), cur: show && !show.back ? -1 : cellOf(code(ctx.cur, ctx.cars)), live: live(), fresh: show && !show.back && !show.seen ? cellOf(me) : -1 }; if (show) show.seen = true;
    audio.play('switch', 0.6); if (cab.fresh >= 0) audio.play('switch', 0.8, 0, { rate: 0.8, after: 0.6 });
  };
  const press = (h) => {
    ctx.vibrate(); hud.wipe(); if (h === 'retry') { nextErr = false; fault = null; rest = 0; if (swap) prefetch(swap.job); return; } if (swap) return;
    if (h === 'next') change(again()); else if (h.startsWith('plan')) choose(+h.slice(4)); else if (h === 'auto') { if (s.auto) s.setAuto(false); else { s.release(); mode = null; moved = Math.max(moved, 1); s.setAuto(true); autoKey = scope(); } }
    else if (h === 'gal' || h === 'gar') openCab(); else if (!cab) return; else if (h === 'close') cab = null; else if (h === 'view') pick(slotAt(cab.sel)); else if (h === 'wash' || h === 'anew') {
      const c = slotAt(cab.sel), re = h === 'anew'; // 就是手上这台、这一趟：收起车库接着洗。头一处还没洗完又点重新洗，也一样
      if (cab.sel === cab.cur && (re ? !cab.live && !(show ? show.back.task : spot()[0]) : cab.live || !ctx.lot[c])) { anew = anew || re; cab = null; if (show) change({ ...again(), anew }); } else change(start(SLOT[c >> 2], c & 3, re));
    }
    // 换车型：先给洗到一半的，再给没洗过的颜色，都洗过就给头一种
    else if (h[0] === 'm') { const i = +h.slice(1) * 4, at = (f) => [0, 1, 2, 3].findIndex((n) => f(slotAt(i + n))), a = at((c) => ctx.lot[c]); if (i >> 2 !== cab.sel >> 2) see(i + (a < 0 ? Math.max(0, at((c) => !ctx.got.has(c))) : a)); } else if (h[0] === 'c') see((cab.sel & ~3) + +h.slice(1)); else if (h[0] === 'g') see(+h.slice(1));
  };
  const see = (i) => { if (cab.sel === i) return; cab.sel = i; cab.fresh = -1; audio.play('switch', 0.35, 0, { rate: 1.2 }); };
  // 整辆车洗到几成：按道数算，外圈跟着它走
  const whole = (k = s.k, oi = s.oi, q = p) => { let a = 0, b = 0; for (let i = 0; i < s.tasks.length; i++) { const n = s.tasks[i].ops.length; b += n; if (i < k) a += n; } return (a + oi + q) / b; };
  const paint = (now, dt) => {
    const B = hud.box, X = hud.w / 2, y0 = B.t + 24, op = s.op, idle = !end && !swap && !pend && !ask, start = idle && moved === 0 && !s.rail.moving, work = !end && !swap && !ask, ui = end && show && !swap && show.ph === 2 && show.t > 1.2, err = nextErr && swap || held0 && fault, idling = pend || s.done, out = ctx.got.size > 0 && !end && !swap, gal = start && !covered() && !ctx.got.size && s.k === 0 && !ctx.touched, big = end && show && !swap && show.ph === 1;
    hud.shade(work ? 0.54 + 0.14 * glare(view.camera, B, hud.w, hud.h, roofed) : ask || ui ? 0.42 : 0, ask ? 0.78 : ui ? 0.72 : gal ? 0.36 : 0, big ? 0.36 : 0);
    if (burst) hud.shine(burst.L.map((q) => { const w = q.w.clone().project(view.camera); return [(w.x + 1) / 2 * hud.w, (1 - w.y) / 2 * hud.h, w.z < 1 ? q.s : 0, q.t, q.d]; }), burst.t);
    hud.gauge(work ? { p: pend ? 1 : p, tot: whole(), gold: pend && pend.clean, spin: s.rail.moving || pend ? 1 : 0 } : null); hud.name(work ? op.name : ''); grade();
    { const t = s.auto ? '停止' : '自动洗', G = hud.ghostW('车库') / 2, g = hud.ghostW(t) / 2, low = B.r - B.l < 80 + hud.wide('喷除铁锈粉', 21, 0.8) + hud.ghostW('自动洗') + 12 + G * 2, ax = low ? B.r - g : B.r - G * 2 - 12 - g, ay = low ? y0 + 46 : y0;
      /* 要收的东西挨着哪个按钮，哪个先让开，收走了再回来。车库是退出用的，真压着东西才让 */ if (!s.rail.moving) dodge = [work && by(B.r - G, y0, G + 12, 34), work && !s.auto && by(ax, ay, g + 26, 56)];
      if (out || hud.val('bgar') > 0) hud.ghost('gar', '车库', B.r - G, y0, { show: out && !dodge[0] }); if (work || hud.val('bauto') > 0) hud.ghost('auto', t, ax, ay, { show: work && canAuto() && !dodge[1], live: !idling, on: !!s.auto }); }
    if (gal) garage.need(cellOf(code(s.key, ctx.cars))); const tail = ui || hud.val('bnext') > 0; if (!ask && !tail) hud.ghost('gal', '车库', X, B.b - 40, { show: gal });
    if (tail) { const t = show && show.back ? '继续洗车' : '洗下一辆', a = hud.ctaW(t), g = hud.ghostW('车库'); hud.cta('next', t, X - (g + 12) / 2, B.b - 44, { show: ui }); hud.ghost('gal', '车库', X + (a + 12) / 2, B.b - 44, { show: ui }); }
    plans(hud, !!ask && !swap && ask.t > ask.at, tiers(s.key, ctx.cars) + 1, ask ? ask.on : s.plan); hud.cta('retry', '重新加载', X, B.b - 54, { show: !!err });
    const at = (q) => [(q[0] + 1) / 2 * hud.w, (1 - q[1]) / 2 * hud.h], tidy = s.opId === 'pick', oil = s.opId === 'oil', /* 手里按着别处也照样指着杂物：不先收走，怎么按都没有反应 */ g = idle && !intro && !grab && (tidy || mode !== 'wash') && s.guide, ng = nudge && idle && mode !== 'wash'; if (s.slip) { s.slip = false; hud.recall(now); } hud.tags(idle && !intro ? s.mess.map(([i, x, y, r]) => [i, ...at([x, y]), r * hud.h / 2]) : []);
    if (s.task.sp === 'int') hud.ta = 0; /* 车里不写「长按」，车外带进来的余影也不留 */ hud.finger(ng ? nudge.p : g ? at(g) : null, now, tidy ? 2 : ng || !knows && !oil && s.task.sp !== 'int' ? 3 : 1, 1, oil && !ng && s.halo ? (u) => at(s.along(u)) : null); hud.pingStep();
    hud.wait(!err && (held0 || swap && lampG === 0 && lamp < 0.05), held0 || swap && swap.job.key === s.key && inside(swap.job) && !swap.busy ? near() : undefined);
  };
  // 从第一处没冲完的位置开始；车外的站点把镜头带过去，车内的从开门重新走
  const fresh = () => { let k = 0; while (k < s.count[0] - 1 && ready(s.tasks[k])) k++; return k; }, begin = (k, oi = 0) => { const t = s.tasks[k], int = t.sp === 'int'; enter(k, oi, int); if (!int) s.rail.go(arc(s.rail.cur, s.camOf(t), 0).slice(1), { vmax: 2, wmax: 34 }); };
  // 开洗前选洗法：镜头停在车头斜前方慢慢漂，点一下就按那一种开洗。只有普通洗可选的时候不问
  const front = (az) => { const H = HERO[s.key]; return poseAz(az, 7, Math.hypot(...H.p.map((x, i) => x - H.t[i])) + 0.1, [0, H.t[1], H.t[2]], H.fov); };
  // 点亮的那格：这款车刚开放新洗法时是新的那种，不然是上回选的
  const inquire = (snap) => { const n = tiers(s.key, ctx.cars), had = [0, 1, 2, 3].filter((c) => ctx.got.has(code(s.key, c))).length; s.release(); mode = null; first = true; pend = intro = null; s.k = s.oi = 0; s.p = p = 0; s.done = true; ask = { t: 0, at: snap ? 0.4 : 1.1, d: 1, on: had === n ? n : planOf(s.key, ctx.cars) }; const q = front(30); if (snap) s.rail.snap(q); else s.rail.go(arc(s.rail.cur, q, 0).slice(1), { vmax: 1.8, wmax: 28, min: 1.8 }); record(); };
  const choose = (n) => { if (!ask) return; ctx.plan = n; ask = null; s.done = false; s.setPlan(n, true); first = true; begin(fresh()); };
  // 手里的响声全收：离开这一页、打开车库时，自动洗可能正响着
  const hush = () => { spin = 0; for (const n of ['jet', 'foam', 'scrub', 'vac', 'towel', 'wipe', 'mud']) audio.loop(n, 0); };
  const leave = () => { held0 = 0; hush(); s.hold = false; intro = null; s.setAuto(false); s.release(); tour.stop(); ctx.prog = { k: pend ? pend.k : s.k, oi: pend ? 0 : s.oi, end, redo, ask: !!ask }; ask = null; redo = null; swipe = null; last = grab = slide = null; pend = null; burst = null; cab = null; ctx.flat = false; evs = []; doors = []; room = 'out'; s.rail.cap = 1; mode = null; audio.loop('room', 0); s.setDoors(0, 0, true); s.showInterior(false); view.car.u.uGA.value = 1; U.uExpo.value = expo; U.uLamp.value = U.uFade.value = lamp = lampG = 1; U.uSweep.value.y = 0; swap = null; view.reflK = 1; hud.rest(); };
  const api = {
    mount() {
      lazy = false;
      // 退回去的那一会儿车还没换完，又点进来：接着黑着灯等它
      if (away || swap) { swap = swap || away; away = null; ctx.dark = ctx.leaving = false; ctx.want = null; lamp = lampG = 0; return; }
      s.force = s.stand = null; intro = null; if (end) { show.ph = 2; show.t = 9; tour.start(); return; } 
      // 刚才已经黑着灯换上了档里那台车：头一帧画好了再亮灯
      if (ctx.dark) { ctx.dark = ctx.leaving = false; ctx.want = null; lamp = lampG = 0; swap = { t: 0, job: plan(ctx.arc) }; land(swap.job); swap.in = 2; return; }
      /* 档只在头一回进来、或上回还没换完就走了时套用；停在选洗法那一屏退出去过的，接着眼前这台 */ const blind = first && (!ctx.warm || ctx.veil); if ((lent || first && !ctx.prog) && ctx.arc && restore()) { if (blind) U.uLamp.value = U.uFade.value = lamp = 0; /* 封面底下、或画面刚找回来：直接从黑着灯开始，不让灯先亮一下 */ ctx.leaving = false; ctx.want = null; return; } const g = ctx.prog, k = g ? Math.min(g.k, s.tasks.length - 1) : fresh(); first = true;
      /* 刚才停在车里，看了眼 Feed 又回来：同样暗一下再亮，从开门接着走 */ if (g && (g.redo || s.tasks[k].sp === 'int')) { change(g.redo || { key: s.key, cars: ctx.cars, task: k, oi: g.oi, pl: s.plan, keep: true }, true); ctx.leaving = false; ctx.want = null; return; } if (g ? g.ask : tiers(s.key, ctx.cars) > 0) inquire(); else begin(k, g ? g.oi : 0); if (!ask && ctx.leaving && s.opId === 'jet') intro = { t: 0, hit: ctx.want }; ctx.leaving = false; ctx.want = null; },
    unmount() { if (!swap || !swap.busy || !drop(swap)) { leave(); return; } s.release(); audio.loop('room', 0); hud.rest(); U.uLamp.value = lamp = lampG = 0; },
    prep(hush) { tend(); if (!crew && s.interior) { if (stock.of !== s.interior) stock = stockUp(); if (!stock.done) stock.idle(true, false, hush); } },
    cancel() { jot(); s.release(); s.grip = 0; mode = null; intro = null; swipe = null; last = grab = slide = null; hud.down = null; },
    // 存档比场景晚到：还没动手洗的话，该问洗法就问
    get idle() { return !(moved > 0 || end || swap || cab); }, restore() { if (!restore() && tiers(s.key, ctx.cars) > 0) inquire(); },
    update(dt) {
      const busy = swap && swap.busy; s.hold = !!(busy || cab); ctx.flat = !!busy || !!cab && hud.val('cab') >= 1; if (busy) { U.uLamp.value = lamp = 0; return; } if (cab) { cab.t += dt; if (end) prefetch(); return; }
      for (let i = evs.length - 1; i >= 0; i--) if ((evs[i].t -= dt) <= 0) evs.splice(i, 1)[0].f();
      if (ask && !swap) { ask.t += dt; if (!s.rail.moving) { ask.d = -ask.d; s.rail.go([front(30 - ask.d * 13)], { vmax: 0.35, wmax: 2.4, min: 12, up: 2.2, dn: 2.2 }); } }
      port(); if (due > 0 && !s.settle && !s.rail.moving && (due -= dt) <= 0) jot(); calm = s.down || s.auto || s.rail.moving ? 0 : calm + dt; tend(); if (!crew && !swap && s.interior) { if (stock.of !== s.interior) stock = stockUp(); /* 正在车外转着看：趁这会儿把车内的传好 */ if (end && !stock.done && !tour.inside) stock.step(1); if (end && !s.inOk && set()) { s.inOk = true; tour.more(); } } if (!stock.done && !end && !swap && !crew) stock.idle(s.done && !pend || calm > 2, s.task.sp !== 'int' && s.k > s.extN * 0.6, s.done || hud.hush);
      if (pend && !swap && (pend.t -= dt) <= 0) enter(pend.k);
      if (mode === 'wash' && s.down && s.op.ok) { held += dt; if (held > 0.45) { knows = true; taps = 0; nudge = null; } } else held = 0; if (nudge && ((nudge.t -= dt) <= 0 || !s.op.ok || s.auto || s.done || s.task.sp === 'int')) nudge = null;
      if (intro) lead(dt); if (swipe) glide(dt); follow(); s.scr[0] = hud.w; s.scr[1] = hud.h;
      const op = s.op; checkT -= dt; if (!end && !swap && !pend && !ask && checkT <= 0) {
        checkT = 0.12; const raw = s.measure(), pr = s.probeOf(s.task), M = PACE; s.p = raw; const au = s.auto, seenAll = au && au.none > 0.35, rest = raw >= op.need && (au ? !seenAll && raw < (op.lax ? 0.93 : 0.975) && s.idle < 2 : !(s.grind > 8) && s.patch()), fresh = pr && pr.ver !== s.verDone, /* 轮子看着干净就算完：再冲不见动静、或手已经停下来看了，余下几点收尾时带净，绝不叫人回头去找 */ /* 正在见效就不算磨 */ dull = raw > s.bestP + 0.004 ? 0 : s.grind, enough = s.task.sp === 'wheel' && (raw > 0.62 && dull > 1 || raw > 0.7 && s.off > 0.9 || raw > 0.5 && s.act > 9),
          stuck = au ? seenAll || s.idle > 3 : enough || raw > op.need * 0.9 && dull > M.stuck, few = !au && op.ok && raw < 0.985 ? Math.max(0, 1 - s.act / (s.opId === 'iron' ? 1.6 : M.least)) : 0;
        /* 进度从到站那一刻的样子算起，每道都是从零走到满 */ p = Math.max(0, Math.min(rest ? 0.96 : 1, 0.97 - 0.95 * few + (few ? 0 : 0.03), (raw - base) / Math.max(0.04, op.need - base))); /* 碎渣还剩一片就接着吸，最多三秒，绝不卡关 */ const gr = !au && s.act < 3 ? s.loose : 0; if (gr) { g0 = Math.max(g0, gr); p = Math.min(p, 1 - 0.85 * gr / g0); }
        if ((raw >= op.need && !rest || stuck && op.ok) && !gr && !few && !s.done && s.rail.left < 0.5 && hold <= 0 && fresh) { s.done = true; p = 1; hold = s.opId === 'pick' ? 0.25 : s.opId === 'iron' ? M.iron : s.opId === 'foam' ? M.foam : s.opId === 'oil' ? M.oil : M.hold; flash = 1; s.finishOp(); /* 收起工具，看一眼洗好的样子 */ s.release(); if (mode === 'wash') mode = null; ctx.vibrate(); if (GUNS.has(op.tool)) audio.play('release', 0.7); } }
      if (pickLeft()) audio.play('pick', 0.8); if (s.done && !end && !pend && !swap && !ask) { hold -= dt; if (hold <= 0) { s.verDone = (s.probeOf(s.task) || {}).ver; advance(); hold = 0; } } flash = Math.max(0, flash - dt * 1.2);
      // 熄灯换车
      if (swap) { swap.t += dt; if (swap.f) { /* 新车头一帧画好了才亮灯，不让人看着它一顿一顿地出来 */ if (swap.f() || (swap.w += dt) > 2) { swap.f = null; lampG = 1; audio.play('switch', 0.8); } } else if (swap.in) { if (--swap.in < 1) { swap.w = 0; swap.f = fence(R); } } else if (lampG === 0 && lamp < 0.012 && next && next.key === swap.job.key && next.n === (swap.job.cars & 3) && next.data) install(); else if (lampG === 1 && lamp > 0.98) swap = null; } lamp += (lampG - lamp) * Math.min(1, dt * (lampG ? 2.2 : swap && swap.fast ? 15 : 6)); if (lampG && lamp > 0.995) lamp = 1; U.uLamp.value = lamp;
      // 庆祝：车外灯框滑过 1.5 秒，车内扫光 1.2 秒
      const sw = U.uSweep.value; if (burst) { burst.t += dt; const u = Math.min(1, burst.t / (burst.inT ? 1.2 : 1.5)), e = u * u * (3 - 2 * u); sw.set(burst.inT ? 2.0 - 4.6 * e : 6.8 - 12.8 * e, Math.sin(Math.PI * u) ** (burst.inT ? 0.6 : 0.35) * (burst.inT ? 0.9 : 1)); if (burst.t > 1.9) { burst = null; sw.y = 0; } }
      if (end && show && !(swap && lampG === 0 && lamp < 0.02)) {  if (show.ph === 0 && !s.rail.moving && !swap) { show.ph = 1; show.t = 0; party(12); } else if (show.ph) show.t += dt; if (show.ph === 1) { const n = show.hit || 0; if (n < 1 && show.t > LIT) { show.hit = 1; audio.play('switch', 0.5, 0, { rate: 1.25 }); audio.play('switch', 0.35, 0, { rate: 1.45, after: 0.21 }); } else if (n === 1 && show.t > full()) { show.hit = 2; ctx.vibrate(); audio.play('switch', 1.1, 0, { rate: 0.72 }); audio.play('door', 0.3, 0, { at: 0.606, rate: 0.8 }); } } if (show.ph === 1 && show.t > full() + 1.9) { show.ph = 2; show.t = 0; tour.start(); } if (show.ph === 2) tour.update(dt); if (show.ph && !show.back && show.t > 1.5) prefetch(); view.car.u.uDrl.value += ((show.ph ? 1 : 0) - view.car.u.uDrl.value) * Math.min(1, dt * 2); } U.uFade.value = tour.F * (swap ? dusk(lamp) : 1);
      if (s.good) { ctx.vibrate(); hud.ping((s.good[0] + 1) / 2 * hud.w, (1 - s.good[1]) / 2 * hud.h); s.good = null; }
      const it = s.interior, C = view.camera.position, cbn = s.pk.h.cabin, sill = Math.abs(C.x) < cbn.x_in + 0.25 && C.z < -cbn.firewall_y && C.z > -cbn.rear_y - 0.3 && C.y < cbn.roof_in_z + 0.1, inT = s.task.sp === 'int' && !end; if (it) {
        roofed = sill ? cbn : null; { const a = view.reflK ?? 1; view.reflK = sill ? (a < 0.04 ? 0 : a * Math.exp(-dt * 14)) : Math.min(1, a + dt * 2.2); /* 跨出门槛时倒影淡入，不会一帧里突然亮出来 */ } { const g = view.car.u.uGA, shut = end && !tour.on && s.shut.doorFL === 0 && s.shut.trunk === 0; const far = Math.hypot(Math.max(0, Math.abs(C.x) - 0.95), Math.max(0, Math.abs(C.z) - 2.4)), f = tour.on || s.task.st === 8 && !end ? 0 : Math.max(0, Math.min(1, (far - 0.9) / 1.6)); g.value += ((it.shown && !shut ? 0.30 + 0.70 * f * f * (3 - 2 * f) : 1) - g.value) * Math.min(1, dt * (tour.on ? 30 : 4)); /* 门都关上后玻璃慢慢变回深色，暗透了再收起车内 */ if (shut && it.shown && g.value > 0.98) s.showInterior(false); } const near = tour.inside ? 1 : inT ? (s.rail.moving && s.stage === 7 && s.rail.T > 3 ? Math.max(0, 1 - s.rail.left / 1.6) : 1) : 0; U.uExpo.value += (expo * (1 + near * 0.42) - U.uExpo.value) * Math.min(1, dt * 1.6);
        const lit = inT && (s.stage === 8 || s.task.ph === 3) || end; it.u.uPow.value += ((lit ? 1 : 0) - it.u.uPow.value) * Math.min(1, dt * 0.9); it.u.uStn.value += ((inT && s.task.ph === (s.plan === PLAN.FULL ? 2 : 3) ? 1 : 0) - it.u.uStn.value) * Math.min(1, dt * 2.5); it.u.uGloss.value += ((lit ? GLOSS[end ? s.tier : s.plan] || 0 : 0) - it.u.uGloss.value) * Math.min(1, dt * 1.2); it.u.uStar.value += ((end || s.stage > 7 || inT && s.task.ph === 3 ? view.pack.cfg.stars : 0) - it.u.uStar.value) * Math.min(1, dt * 0.7); }
      s.fresh = !end && !swap && !pend && !ask && moved < 0.6;
      const on = (mode === 'wash' || s.auto || intro || swipe) && s.toolK > 0.3, pw = s.pw, deep = 1 - 0.13 * pw, t = op.tool, w = swift(), v = 1 - Math.exp(-w / 0.9), wk = Math.max(0, Math.min(1, (w - 0.2) / 0.9)), /* 手越快越响：慢慢蹭轻轻的，来回搓起来才放开 */ loud = w > 0.05 ? 0.14 + 0.86 * wk * wk * (3 - 2 * wk) : 0, L = (n, k, r) => audio.loop(n, on ? k : 0, r, tn), tn = GUNS.has(t) ? s.tone : t === 'mitt' ? 'lather' : t === 'brush' ? (inT ? 'bristle' : 'spoke') : 'flat', sweep = (1 + 0.14 * Math.min(1, s.vel.length() / 2.5)) * (tn === 'air' ? 0.7 : 1); audio.x = on && s.eyeP ? s.eyeP[0] : audio.x * 0.9; audio.cab = inT && sill ? 1 : 0; audio.hold?.(t); L('jet', t === 'lance' ? ((s.mud && s.opId === 'jet' ? 0.56 : 0.45) + 0.2 * pw) * sweep : 0, deep); L('foam', t === 'foam' ? (0.66 + 0.22 * pw) * sweep : 0, deep); if (pw > 0.97 && !s.full) { s.full = true; ctx.vibrate(); } else if (pw < 0.5) s.full = false; audio.loop('room', end ? 0.52 : 0.22, 1, end ? 'hall' : 'flat'); if (end && !swap && !tour.inside && show && show.ph && (drip -= dt) <= 0) { drip = 1.5 + Math.random() * 2.4; audio.play('water', 0.35 + Math.random() * 0.35, Math.random() * 1.5 - 0.75, { rate: 0.82 + Math.random() * 0.34 }); } if (on && RUB[t] && turned()) audio.turn(RUB[t]); L('scrub', RUB[t] === 'scrub' ? (t === 'mitt' ? 1.08 : inT ? 0.72 : 0.78) * loud : 0, t === 'mitt' ? 0.72 + 0.26 * v : inT ? 0.90 + 0.34 * v : 1.02 + 0.36 * v); { /* 电机起转、断电滑停：音高和响度跟着转速走 */ const go = on && t === 'vac'; spin += ((go ? 1 : 0) - spin) * (1 - Math.exp(-dt * (go ? 8 : 6))); if (!go && spin < 0.02) spin = 0; audio.loop('vac', 0.90 * Math.min(1, spin * 1.15) ** 1.5, 0.52 + 0.48 * spin); } L('towel', t === 'towel' ? 1.5 * loud * rub(dt, on && w > 0.05) : 0); L('wipe', t === 'cloth' || t === 'pad' ? 1.3 * loud : 0); L('mud', t === 'scraper' ? loud : 0, 0.86 + 0.28 * v);
    },
    draw(now) {
      const dt = Math.min(0.05, Math.max(0.001, now - tPrev)); tPrev = now; hud.begin(dt); if (!cab || hud.val('cab') < 1) paint(now, dt); if (cab || hud.val('cab') > 0) garage.draw(hud, { got: ctx.got, rank: ctx.rank, lot: ctx.lot, ...look }, !!cab); hud.end();
    },
    input(type, nx, ny, px, py, e) {
      // 按钮按下先亮，抬手还在上面才算，滑开就作罢
      if (grab && e.pointerId === grab.p) { const on = hud.hit(px, py) === grab.id; if (type === 'pointermove') hud.down = on ? grab.id : null; else if (type !== 'pointerdown') { const h = grab.id; grab = hud.down = null; if (on && type === 'pointerup') press(h); } return; }
      // 车库里左右一划就是下一台
      if (slide && e.pointerId === slide.p) { if (type === 'pointermove' && cab && Math.abs(px - slide.x) > 34) { see((cab.sel + (px < slide.x ? 1 : COUNT - 1)) % COUNT); slide = null; } else if (type !== 'pointermove') slide = null; return; }
      if (type === 'pointerdown' && !mode && !grab) {
        audio.unlock(); const h = hud.hit(px, py); if (h) { grab = { id: h, p: e.pointerId }; hud.down = h; if (h === 'gar') garage.need(cellOf(code(s.key, ctx.cars))); /* 图先取着，抬手就能看见 */ return; } if (cab) slide = { x: px, p: e.pointerId }; if (swap || cab) return; swipe = null; lastN = [nx, ny]; last = [px, py, e.pointerId]; s.grip = 0; s.holdT = 0; downAt = e.timeStamp || performance.now(); trav = 0; if (end) { mode = 'show'; return; }
        if (s.auto && !pend) { if (!s.ray(nx, ny)) return; s.setAuto(false); } s.grip = e.pointerType === 'mouse' ? 2 : 1; s.lo = 0; /* 人还没走到位：先记着手指在哪，到了自动接着洗 */ mode = !s.done && s.coming && s.op.ok ? null : !s.done && s.press(nx, ny) ? 'wash' : 'look'; return; }
      if (!last || e.pointerId !== last[2]) return;
      if (type === 'pointermove') { lastN = [nx, ny]; const dx = (px - last[0]) / hud.w, dy = (py - last[1]) / hud.h; last[0] = px; last[1] = py; trav += Math.hypot(dx * hud.w, dy * hud.h); if (mode === 'show') { if (show && show.ph === 2) tour.drag(dx, dy); } else if (mode === 'wash') { if (!s.down && !s.done) s.press(nx, ny); s.move(nx, ny); moved += Math.hypot(dx, dy); } else if (mode === 'look') { if (!s.done && s.press(nx, ny)) mode = 'wash'; else s.look(dx, dy); } }
      if (type === 'pointerup' || type === 'pointercancel') { if (type === 'pointerup' && mode === 'wash' && trav < 14 && (e.timeStamp || performance.now()) - downAt < 260) { tapped(px, py); s.grip = 0; if (!s.done && !s.auto && !s.rail.moving && s.op.ok && s.hit && s.down) { sweep(); mode = null; last = null; return; } } s.release(); s.grip = 0; mode = null; last = null; }
    },
    // 自检/截图用
    jump(k, oi = 0, plan = PLAN.FULL) { s.setPlan(plan, true); s.stand = null; lamp = lampG = 1; swipe = null; end = false; show = null; tour.stop(); evs = []; hold = 0; intro = null; pend = null; burst = null; s.setAuto(false); s.preset(k); did = tag(); lazy = false; first = true; enter(k, oi, 2); s.oi = oi; evs = []; view.car.u.uGA.value = s.interior.shown ? 0.3 : 1; U.uExpo.value = expo * (s.task.sp === 'int' ? 1.42 : 1); }, finish, prefetch, change, travel, go: (k) => enter(k), tour, press,
    get info() { return { end, plan: s.plan, tint: cur(), ask: !!ask, tiers: tiers(s.key, ctx.cars), room, stock: set(), crew: !!crew || lack() > 0, held: !!held0, fault: !!fault, swipe: !!swipe, cab: cab && { ...cab }, live: live(), anew, k: s.k, oi: s.oi, n: s.tasks.length, op: s.opId, cam: s.task.cam.id, p: s.p, moving: s.rail.moving, done: s.done, swap: !!swap, key: s.key, next: !!(next && next.data), pend: !!pend, show, auto: !!s.auto, intro: !!intro }; }, get it() { return s.interior; },
  };
  // 进场。同一台车先洗车外：什么都不用等，点进来就能洗。停在车里没洗完的、另一款车，才要先备好
  try {
    const inn = !ctx.prog && inside(ctx.arc); if (key !== s.key) {
      // 存档里是另一款车：文件和着色器先备着，灯一直亮；人点进来了才熄灯，分步换上
      const lots = [coat(view, key), inn && nurse(view)].filter(Boolean), d = await (early(ctx, key, n0, true, inn) || pull(key, n0, view.an, inn, hurry));
      while (!hurry()) { pace(); await nap(60); } for (const q of lots) q.rush = true; await Promise.all([inn && nurse(view).base, ...lots.map((q) => q.all)]);
      ctx.dark = true; audio.play('switch', 0.8); for (let t = performance.now(), k = 1; k > 0;) { await beat(); k = Math.max(0, 1 - (performance.now() - t) / 260); U.uLamp.value = k * k; U.uFade.value = dusk(k * k); } await spread(fit(view, s, d, n0, lots), R, pace); if (inn) stock = stockUp(); await spread(lay(plan(ctx.arc)), R, pace);
    } else if (inn) await built();
  } catch (e) { fire(); throw e; } ctx.cur = ctx.cur || s.key; return api;
}
