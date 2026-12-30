// 帧时间调速：持续偏慢就下一级画质，长期富余才回升；一直很稳的强机再往上试一档高清，吃不住立刻退回，过一阵再试，越试隔得越久。
// 没人碰、镜头也不动时只画 30 帧，手机不白白发热
const WAIT = [3500, 10000, 20000, 40000]; // 第几次试高清，要先稳够这么多毫秒
export class Pacer {
  constructor(view) { this.v = view; this.slowT = this.fastT = this.restT = 0; this.ema = 1; this.raised = this.probed = this.tried = this.hdT = 0; this.gap = 1000 / 60; this.cam = new Float32Array(7); this.gl = view.renderer.getContext(); this.Q = []; this.mute = 0; }
  // busy：有人在洗、在巡游等；flat：展柜等平面页
  step(dt, busy, flat) {
    this.flat = flat;     const c = this.v.camera, v = [c.position.x, c.position.y, c.position.z, c.quaternion.x, c.quaternion.y, c.quaternion.z, c.quaternion.w]; let d = 0; for (let i = 0; i < 7; i++) { d += Math.abs(v[i] - this.cam[i]); this.cam[i] = v[i]; }
    this.restT = busy || (d > 4e-4 && !flat) ? 0 : this.restT + dt; this.gap = this.v.tier && (this.v.fps < 60 || this.restT > 0.7) ? 1000 / 30 : 1000 / 60;
  }
  early(ms) { return this.v.tier && ms < (this.gap > 20 ? 29 : 10); }
  // 显卡手上最多压两帧，第三帧先不交。放着不管浏览器会排到三帧多，这时读一次洗净进度要等它们全画完，画面每隔三四百毫秒就停七八十毫秒；手指到画面也慢两拍。帧率不受影响。
  // 有的驱动从不答复：等过 120 毫秒照画，连着几次都这样以后就不再问
  jam(now) {
    const g = this.gl, Q = this.Q; if (!this.v.tier || this.mute > 3) return false; while (Q.length && g.clientWaitSync(Q[0].f, 0, 0) !== g.TIMEOUT_EXPIRED) { g.deleteSync(Q.shift().f); this.mute = 0; }
    if (Q.length < 2) return false; if (now - Q[0].t < 120) return true; g.deleteSync(Q.shift().f); this.mute++; return false;
  }
  sent(now) { const g = this.gl; if (!this.v.tier || this.mute > 3 || typeof g.fenceSync !== 'function') return; const f = g.fenceSync(g.SYNC_GPU_COMMANDS_COMPLETE, 0); if (f) { this.Q.push({ f, t: now }); g.flush(); } }
  // lull：这一刻画面静止、手也没在洗。切高清要重新分配画布，会停一两帧，挑这种时候换就看不出来
  frame(raw, lull) {
    const v = this.v; if (raw > 400 && v.tier || this.flat) return; /* 平面页、黑着灯换车：忙的是别的活，不能算成画面太重 */ const ms = Math.min(raw, this.gap * 3); /* 只看持续的慢：系统偶尔卡一下不算数 */ const lock = v.fps < 60, slow = lock ? 1.22 : 1.38; this.ema += (ms / this.gap - this.ema) * 0.12; const e = this.ema; if (v.hd) this.hdT += ms;
    if (v.hd && e > 1.2) { this.slowT += ms; this.fastT = 0; if (this.slowT > 450) { v.setHD(false); this.tried += this.hdT < 5000 ? 2 : 1; /* 一开就撑不住的多半真不行，少试一次 */ this.slowT = 0; this.ema = 1; } return; }
    if (e > slow) { this.slowT += ms; this.fastT = 0; } else if (e < 1.06) { if (lock || this.gap < 20) this.fastT += ms; this.slowT = 0; } else { this.slowT = 0; this.fastT = Math.max(0, this.fastT - ms * 4); } // 偶尔掉一帧只往回扣一点，不全部重来
    // 差得很远（不到 28 帧）就直接落到锁 30 帧那一级，不让人陪着逐级试
    if (v.tier && v.level < 3 && e > 2.1 && this.slowT > 600) { this.slowT = 0; v.setLevel(3); this.ema = 1; }
    else if (this.slowT > 900) { this.slowT = 0; if (v.setLevel(v.level + 1)) this.ema = 1; }
    else if (v.level && !lock && this.fastT > 9000 && this.raised < 1) { this.fastT = 0; this.raised++; v.setLevel(v.level - 1); }
    else if (lock && !v.lite && v.level === 3 && this.fastT > 40000 && this.probed < 1) { this.fastT = 0; this.probed++; v.setLevel(2); }
    else if (!v.level && !v.hd && this.tried < WAIT.length && this.fastT > WAIT[this.tried] && lull) { this.fastT = this.hdT = 0; if (!v.setHD(true)) this.tried = WAIT.length; }
  }
}
