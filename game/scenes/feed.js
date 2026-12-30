import { FEEDCAM } from '../core/session.js';
import { Vector3 } from 'three';
import { arc, poseAz } from '../core/rail.js';
import { glare } from '../core/ui.js';

// Feed：只有单击。点哪里，工具就从那里出发扫一长把。
// 进详情页有两条路，都由玩家的单击触发：底部入口，或洗完一角后直接点还脏着的车身（水枪当场冲上去，镜头推近，进去接着冲同一处）
const SEQ = ['jet', 'foam', 'rinse'], WP = 11, STEP = 0.18;
// 取事件自带的发生时刻：掉帧时回调会排队，用处理时刻会把点按误判成长按
const at = (e) => e.timeStamp || performance.now();
// 洗完一角后镜头绕到侧面，把没洗的大半辆亮出来
const REST = { sedan: poseAz(60, 11, 5.15, [0, 0.94, -0.15], 66), suv: poseAz(60, 10, 5.15, [0, 1.14, -0.15], 66), sport: poseAz(60, 12, 5.0, [0, 0.76, -0.10], 64) };
export function createFeed(ctx) {
  const { s, hud, audio } = ctx; let tPrev = 0, full = false, stroke = null, k = 0, taps = 0, stay = 0, done = false, hold = 0, press = null, p = 0, down = false, key = s.key, cars = 0, back = false, calm = 0, show = 0, spot = null, tapAt = 0, wall = 0, quiet = 0, sipAt = 0, lit = 0;
  const V = new Vector3(); let bit = 2;
  const list = () => s.pk.probe.list(bit);
  // 详情页会从第一处没冲完的位置接手，这里先认出是哪一站
  const nextTask = () => { let i = 0; while (i < s.count[0] - 1 && s.measureOf(s.tasks[i], 'jet') >= s.opFor(s.tasks[i], 'jet').need) i++; return s.tasks[i]; };
  const dirty = () => !full && !back && done, /* 档里还有洗到一半的车，或者轮到另一款车：进去是接着那台，不是眼前这台 */ due = () => !ctx.prog && ctx.arc && (ctx.arc.task > 0 || ctx.arc.key !== s.key);
  const go = (hit) => {
    if (ctx.leaving) return; ctx.want = hit; const t = back || full || due() ? null : nextTask();
    if (t) { bit = t.bit; s.force = 'jet'; if (hit) { const w = route(hit, 6); s.release(); V.set(...hit).project(s.v.camera); if (s.press(V.x, V.y)) stroke = { t: 0, w }; } s.rail.go(arc(s.rail.cur, s.camOf(t), 0).slice(1), { vmax: 1.6, wmax: 26, min: 1.6 }); }
    ctx.enter();
  };
  // 从 from 出发，依次挑最近的未完成采样点，串成一笔
  const route = (from, n) => {
    const { P, S: B } = s.pk.probe, ok = s.op.ok, R = s.op.r * 1.25, U = list().filter((i) => !ok(B, i * 4)), out = [from]; let c = from;
    while (out.length <= n && U.length) { let b = -1, bd = 1e9; for (const u of U) { const j = u * 3, d = Math.hypot(P[j] - c[0], P[j + 1] - c[1], P[j + 2] - c[2]); if (d >= bd) continue; let near = 0; for (const o of out) if (Math.hypot(P[j] - o[0], P[j + 1] - o[1], P[j + 2] - o[2]) < R) { near = 1; break; } if (!near || out.length === 1) { bd = d; b = j; } } if (b < 0) break; c = [P[b], P[b + 1], P[b + 2]]; out.push(c); }
    if (out.length === 1) out.push([from[0], from[1] - 0.15, from[2] + 0.3]); return out;
  };
  const paint = (now, dt) => {
    const w = performance.now(); if (wall) stay += Math.min(1, (w - wall) / 1000); wall = w; const B = hud.box, gone = ctx.leaving || ctx.wait || ctx.fail, host = ctx.hostBtn, lead = done || taps >= 3 || due(), X = hud.w / 2; if (ctx.dark) { hud.wait(true); return; }
    // 入口不抢开场：洗过一把、或看了几秒没动手才浮现（低端机一把水冲得慢，按真实时间兜底）；请求进详情后立刻收起
    show = !gone && (done || taps > 0 && (!stroke || w - tapAt > 2500) || taps > 1 || stay > (due() ? 0.8 : 5)) ? 1 : 0; lit = done ? lit + dt : 0;
    // 洗完一角，表盘满一圈亮一下，随后收起，把画面让给车
    const work = !full && !back && !ctx.fail && lit < 1.4; hud.shade(work ? 0.5 + 0.14 * glare(s.v.camera, B, hud.w, hud.h) : 0, show && lead && !host ? 0.42 : 0); hud.gauge(work ? { p: done ? 1 : p, tot: 0, gold: done } : null); hud.name(work ? s.op.name : '');
    let f = null; if (gone || down) f = null; else if (!done && taps === 0 && !due()) f = !(stay > 1.6 || ctx.fed && ctx.fed()) ? null : [B.l + (B.r - B.l) * 0.52, B.t + (B.b - B.t) * 0.62]; else if (dirty() && !host && calm > 0.6) { if (!spot) { const q = nextTask(), P = s.pk.probe, L = P.list(q.bit).filter((i) => P.S[i * 4] > 0.4); let b = 9; for (let n = 0; n < 60 && L.length; n++) { const i = L[Math.floor(n * L.length / 60)]; if (!s.seen(i, P)) continue; V.set(P.P[i * 3], P.P[i * 3 + 1], P.P[i * 3 + 2]).project(s.v.camera); const d = Math.hypot(V.x - 0.12, V.y + 0.02); if (d < b) { b = d; spot = [(V.x + 1) / 2 * hud.w, (1 - V.y) / 2 * hud.h]; } } } f = spot; }
    if (calm === 0) spot = null; hud.finger(f, now, 2); /* 开场头一秒多画面是静的，手指也先不出来：趁这时候把车内的着色器一份份过掉。之后只在手指歇着时偶尔补一份 */ if (hud.hush && ctx.sip && (stay < 1.6 || due() ? quiet > 0.1 && w - sipAt > 25 : quiet > 0.6 && w - sipAt > 500) && ctx.sip()) { sipAt = w; ctx.chew = 3; }
    // 宿主不支持自定义入口时改用平台按钮，这里只留一对指过去的箭头
    hud.cta('enter', full ? '观赏' : '沉浸洗车', X, B.b - 50, { show: show && !host, k: hud.ez('lead', lead ? 1 : 0, 6, lead ? 1 : 0), tall: 88 }); hud.chevrons(host && lead && !gone, X, B.b - 26, now * 0.8); hud.cta('retry', '重新加载', X, B.b - 54, { show: ctx.fail }); hud.wait(ctx.wait);
  };
  const use = () => { s.k = 0; s.oi = 0; s.stand = s.corner; s.force = SEQ[Math.min(k, 2)]; };
  return {
    restore() {},
    // 宿主没切页：镜头退回来，等玩家用平台按钮
    stay() { ctx.want = null; stroke = null; s.release(); bit = 2; use(); s.rail.go([done && !full ? REST[s.key] : FEEDCAM[s.key]], { vmax: 1.6, wmax: 24, min: 1.4 }); },
    mount() { const g = ctx.prog; if (s.key !== key || ctx.cars !== cars) { key = s.key; cars = ctx.cars; k = 0; done = false; } full = !!(g && g.end); back = !!(g && !full && g.k > 0); if (back || full) { done = true; k = 2; p = 1; } bit = 2; ctx.want = null; show = back || full ? 1 : 0; calm = 0; use(); s.done = false; const c = done && !full ? REST[s.key] : FEEDCAM[s.key]; down = false; /* 已经站在那儿了就别走；刚才人在车里，也直接站到车外，不从车身里穿出来 */ const H = s.pk.h.cabin, q = s.rail.cur.p; if (Math.hypot(...c.p.map((x, i) => x - q[i])) < 0.02 || Math.abs(q[0]) < H.x_in + 0.4 && q[1] < H.roof_in_z + 0.3 && q[2] > -H.rear_y - 1 && q[2] < -H.firewall_y + 1) s.rail.snap(c); else s.rail.go(arc(s.rail.cur, c, 0).slice(1), { vmax: 2.4, wmax: 40 }); stroke = null; ctx.view.reflK = 1; },
    unmount() { s.release(); stroke = null; s.force = s.stand = null; hud.rest(); }, cancel() { press = null; down = false; hud.down = null; },
    update(dt) {
      s.hold = false; if (ctx.dark) { ctx.flat = s.hold = s.v.U.shared.uLamp.value <= 0; if (stroke) { stroke = null; s.release(); } audio.loop('jet', 0); audio.loop('foam', 0); return; } /* 已经点进来，正黑着灯换成档里那台车 */ if (hold > 0) hold -= dt;
      if (stroke) {
        stroke.t += dt; const L = stroke.w.length - 1, f = stroke.t / (STEP * L); if (f >= 1) { stroke = null; s.release(); }
        else { const e = f * L, i = Math.min(L - 1, Math.floor(e)), u = e - i, a = stroke.w[Math.max(0, i - 1)], b = stroke.w[i], c = stroke.w[i + 1], d = stroke.w[Math.min(L, i + 2)]; V.set(...[0, 1, 2].map((k) => 0.5 * (2 * b[k] + (c[k] - a[k]) * u + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * u * u + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * u * u * u))).project(s.v.camera); s.move(V.x, V.y); }
      }
      // 备料不跟正冲着的那一把抢：停一秒多先编着色器，再停一会儿、或冲完一把才下文件；洗过一角、或存档里还有洗到一半的车，就把车里也提前建好
      const still = !stroke && hold <= 0 && !s.rail.moving && !ctx.leaving; quiet = still ? quiet + dt : 0; if (ctx.leaving || still && (stay > 0.1 || taps > 0)) ctx.warmUp(ctx.leaving || stay > (due() ? 0.3 : 2.5) || taps > 0);
      calm = done && still ? calm + dt : 0; if (calm > 0.5 || quiet > 0.4 && stay > 0.6 && due()) { ctx.warm(); ctx.prep(hud.hush); }
      if (!done && !ctx.leaving) { p = Math.min(1, s.measureOf(s.corner, SEQ[k]) / 0.87); if (p >= 1 && !stroke && hold <= 0) { s.finishOp(); audio.play('release', 0.7); hold = 1.4; k++; if (k > 2) { done = true; k = 2; p = 1; s.rail.go([REST[s.key]], { vmax: 1.2, wmax: 16, min: 2.6 }); } use(); } }
      const u = s.v.car.u.uDrl; u.value += ((done ? 0.9 : 0) - u.value) * dt * 2; const t = s.op.tool; const tn = stroke ? s.tone : 'flat'; if (stroke && s.eyeP) audio.x = s.eyeP[0]; audio.loop('jet', stroke && t === 'lance' ? 0.45 : 0, 1, tn); audio.loop('foam', stroke && t === 'foam' ? 0.62 : 0, 1, tn);
    },
    draw(now) {
      const dt = Math.min(0.05, Math.max(0.001, now - tPrev)); tPrev = now; hud.begin(dt); paint(now, dt); hud.end();
    },
    input(type, nx, ny, px, py, e) {
      if (type !== 'pointermove') hud.down = null; if (ctx.leaving && !ctx.wait || ctx.dark) { press = null; down = false; return; } if (type === 'pointerdown') { press = { id: e.pointerId, x: px, y: py, t: at(e), entry: hud.hit(px, py) === 'enter' }; down = press.entry; hud.down = down ? 'enter' : null; return; }
      if (type === 'pointermove' && press && Math.hypot(px - press.x, py - press.y) > 22) { press = null; down = false; hud.down = null; return; }
      if (type !== 'pointerup' || !press || e.pointerId !== press.id) { if (type === 'pointercancel') { press = null; down = false; } return; }
      const ok = at(e) - press.t < 900, entry = press.entry; press = null; down = false; if (!ok) return; if (entry) { if (hud.hit(px, py) === 'enter') { audio.unlock(); ctx.vibrate(); go(null); } return; } const b = hud.box; if (px < b.l || px > b.r || py < b.t || py > b.b) return;
      if (done && !ctx.wait) { // 刚洗完那一下多半是手还没停，先不当作进详情；镜头停稳后点到车身才算
        if (full || ctx.hostBtn || calm < 0.6) return; const h = s.ray(nx, ny); if (!h || h.g === 'wheel') return; audio.unlock(); ctx.vibrate(); ctx.touched = true; go(back ? null : [...h.p]); return; }
      audio.unlock(); taps++; tapAt = performance.now(); ctx.touched = true; if (s.press(nx, ny) || s.press(nx * 0.6, Math.max(-0.25, Math.min(0, ny)))) { stroke = { t: 0, w: route([...s.hit.p], WP) }; ctx.vibrate(); }
    },
    get info() { return { host: !!ctx.hostBtn, back, calm, show, leaving: ctx.leaving, k, p, done, taps, stroke: !!stroke }; },
  };
}
