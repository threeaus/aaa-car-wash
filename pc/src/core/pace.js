// 帧时间调速：持续偏慢就下一级画质，长期富余才回升，升上去撑不住就退回来，过更久再试。
// 没人碰、镜头也不动时只画 30 帧，电脑不白白发热
const WAIT = [4000, 12000, 30000, 80000]; // 第几次往上试，要先稳够这么多毫秒
export class Pacer {
  constructor(view) { this.v = view; this.slowT = this.fastT = this.restT = 0; this.ema = 1; this.tried = 0; this.upT = 1e9; this.gap = 1000 / 60; this.cam = new Float32Array(7); this.gl = view.renderer.getContext(); this.Q = []; this.mute = 0; this.work = 0; this.timer(); }
  // 显卡画一帧要多久。能直接问就问：屏幕锁着刷新率，光看两帧的间隔不知道还有多少富余
  // Metal 上量出来的时间把相邻两帧叠着的那段也算进去，比真的大一倍，不能用
  timer() { this.tq = null; if (/metal/i.test(this.v.gpu)) return; try { const x = this.gl.getExtension('EXT_disjoint_timer_query_webgl2'); if (x) this.tq = { x, on: null, L: [] }; } catch (e) { /* 没有就只看间隔 */ } }
  open() { const q = this.tq, g = this.gl; if (!q || q.on || q.L.length > 3) return; q.on = g.createQuery(); g.beginQuery(q.x.TIME_ELAPSED_EXT, q.on); }
  close() { const q = this.tq, g = this.gl; if (!q) return; if (q.on) { g.endQuery(q.x.TIME_ELAPSED_EXT); q.L.push(q.on); q.on = null; } while (q.L.length && g.getQueryParameter(q.L[0], g.QUERY_RESULT_AVAILABLE)) { const f = q.L.shift(), bad = g.getParameter(q.x.GPU_DISJOINT_EXT); if (!bad) { const ms = g.getQueryParameter(f, g.QUERY_RESULT) / 1e6; if (ms > 0 && ms < 500) this.work += (ms - this.work) * (this.work ? 0.08 : 1); } g.deleteQuery(f); } }
  // busy：有人在洗、在巡游等；flat：车库等平面页
  step(dt, busy, flat) {
    this.flat = flat; const c = this.v.camera, v = [c.position.x, c.position.y, c.position.z, c.quaternion.x, c.quaternion.y, c.quaternion.z, c.quaternion.w]; let d = 0; for (let i = 0; i < 7; i++) { d += Math.abs(v[i] - this.cam[i]); this.cam[i] = v[i]; }
    this.restT = busy || (d > 4e-4 && !flat) ? 0 : this.restT + dt; this.gap = this.v.tier && (this.v.fps < 60 || this.restT > 1.2) ? 1000 / 30 : 1000 / 60;
  }
  early(ms) { return this.v.tier && ms < (this.gap > 20 ? 29 : 10); }
  // 显卡手上最多压两帧，第三帧先不交，手到画面才跟得上。有的驱动从不答复：等过 120 毫秒照画，连着几次都这样以后就不再问
  jam(now) {
    const g = this.gl, Q = this.Q; if (!this.v.tier || this.mute > 3) return false; while (Q.length && g.clientWaitSync(Q[0].f, 0, 0) !== g.TIMEOUT_EXPIRED) { g.deleteSync(Q.shift().f); this.mute = 0; }
    if (Q.length < 2) return false; if (now - Q[0].t < 120) return true; g.deleteSync(Q.shift().f); this.mute++; return false;
  }
  sent(now) { const g = this.gl; if (!this.v.tier || this.mute > 3 || typeof g.fenceSync !== 'function') return; const f = g.fenceSync(g.SYNC_GPU_COMMANDS_COMPLETE, 0); if (f) { this.Q.push({ f, t: now }); g.flush(); } }
  // lull：这一刻画面静止、手也没在洗。换档要重新分配画布，会停一两帧，挑这种时候往上换就看不出来
  frame(raw, lull) {
    const v = this.v; if (raw > 400 && v.tier || this.flat) return; /* 平面页、黑着灯换车：忙的是别的活，不能算成画面太重 */
    const ms = Math.min(raw, this.gap * 3), lock = v.fps < 60; this.ema += (ms / this.gap - this.ema) * 0.12; const e = this.ema; this.upT += ms;
    if (e > (lock ? 1.22 : 1.38)) { this.slowT += ms; this.fastT = 0; } else if (e < 1.08) { if (lock || this.gap < 20) this.fastT += ms; this.slowT = 0; } else { this.slowT = 0; this.fastT = Math.max(0, this.fastT - ms * 4); }
    // 差得远就一次多下几级，不让人陪着逐级试；刚升上来就撑不住的，下回隔更久再试
    if (this.slowT > (this.upT < 6000 ? 500 : 900)) { const n = e > 2.6 ? 3 : e > 1.9 ? 2 : 1; this.slowT = 0; if (this.upT < 8000) this.tried++; this.upT = 1e9; if (v.setLevel(v.level + n)) { this.ema = 1; this.work = 0; } }
    // 量得到显卡用时就按用时判断有没有富余，量不到就稳够时间试一下
    else if (v.level && this.tried < WAIT.length && this.fastT > WAIT[this.tried] && lull && (!this.work || this.work < (lock ? 13 : 8.5) || this.work > this.gap * 1.05 /* 帧率稳着却说一帧画不完：量得不准 */)) { this.fastT = 0; this.upT = 0; if (v.setLevel(v.level - 1)) this.work = 0; }
  }
}
