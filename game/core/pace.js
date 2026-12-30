// 帧时间调速：持续偏慢就下一级，一直稳才往上试一级，试不住马上退回、隔得更久再试。换一级只是场景多画或少画几个点（见 fine.js），画面不闪、不重来。
// 没人碰、镜头也不动时只画 30 帧，手机不白白发热
const UP = [4000, 12000, 36000, 108000], RISE = [10000, 90000]; // 往上试一级、从 30 帧试回 60 帧，各要先稳够这么多毫秒；第二个起是前几次没试住的
export class Pacer {
  constructor(view) { this.v = view; this.slowT = this.fastT = this.restT = this.wait = this.bad = this.sunk = 0; this.ema = 1; this.cpu = 4; this.tryT = 1e9; this.gap = 1000 / 60; this.cam = new Float32Array(7); this.gl = view.renderer.getContext(); this.Q = []; this.mute = 0; }
  // busy：有人在洗、在巡游等；flat：展柜等平面页
  step(dt, busy, flat) {
    this.flat = flat; const c = this.v.camera, v = [c.position.x, c.position.y, c.position.z, c.quaternion.x, c.quaternion.y, c.quaternion.z, c.quaternion.w]; let d = 0; for (let i = 0; i < 7; i++) { d += Math.abs(v[i] - this.cam[i]); this.cam[i] = v[i]; }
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
  // 封面还盖着的时候量一量：最省、最清楚两级各画两帧，算出从哪一级起步，省得一揭开就先卡几秒再往下降。
  // 显卡闲着时降了频，头一回量出来会偏慢：慢了就再量一回，取快的。还是偏慢也不要紧，稳住以后会自己往上试；
  // 最后一级连成品都要缩小，不凭这几帧就定，真跑起来还慢才降到那儿
  tune(draw) {
    const v = this.v, g = this.gl, px = new Uint8Array(4), read = () => g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px), lo = v.lite ? v.L30 + 1 : v.L30 - 1, sq = (L) => v.times(L) ** 2;
    const cost = (L) => { v.setLevel(L); draw(); read(); const t = performance.now(); draw(); draw(); read(); return (performance.now() - t) / 2; };
    let a = cost(lo); if (a > 11 && a < 45) a = Math.min(a, cost(lo)); const b = a > 16 ? 0 : cost(v.best), k = b ? Math.max(0, b - a) / (sq(v.best) - sq(lo)) : a * 0.6, at = (L) => a + (sq(L) - sq(lo)) * k; let L = v.best;
    while (L < v.L30 + (v.lite ? 2 : 1) && at(L) > (L < v.L30 - 1 ? 12 : L < v.L30 ? 14.5 : 26)) L++; v.setLevel(L); this.told = [a, b, L];
  }
  // 脚本自己这一帧花了多久
  spent(ms) { this.cpu += (Math.min(ms, 60) - this.cpu) * 0.05; }
  to(L) { if (this.v.setLevel(L)) { this.ema = 1; this.wait = 300; } this.slowT = this.fastT = 0; }
  frame(raw) {
    const v = this.v, L = v.level, lock = v.fps < 60; if (raw > 400 && v.tier || this.flat) return; /* 平面页、黑着灯换车：忙的是别的活，不能算成画面太重 */ this.tryT += raw; if (this.wait > 0) { this.wait -= raw; return; } /* 刚换过级，显卡手里压着的还是旧的 */
    const ms = Math.min(raw, this.gap * 3); /* 只看持续的慢：系统偶尔卡一下不算数 */ this.ema += (ms / this.gap - this.ema) * 0.12; const e = this.ema;
    // 慢一大截的很快就降；只慢一点点（隔一阵丢一帧，看着一顿一顿）的多看一会儿再降
    if (e > 1.3) this.slowT += ms; else if (e > (lock ? 1.05 : 1.1)) this.slowT += ms * 0.35; /* 锁 30 帧时晚一拍只多半帧，数字上差得少，看着一样顿 */ else this.slowT = Math.max(0, this.slowT - ms); if (e > (lock ? 1.03 : 1.06)) this.fastT = Math.max(0, this.fastT - ms * 4); else if (lock || this.gap < 20) this.fastT += ms;
    if (this.slowT > 500) {
      if (this.tryT < 9000) { if (this.rose) this.sunk++; else this.bad++; } this.tryT = 1e9;
      // 慢在脚本上，少画几个点没有用：清晰度不动，直接换成 30 帧
      this.to(Math.max(L + (e > 2.4 ? 2 : 1), !lock && this.cpu > 13 ? v.L30 : 0));
    } else if (L > v.best && (L === v.L30 ? !v.lite && this.cpu < 9 && this.fastT > RISE[this.sunk] : this.fastT > UP[this.bad])) { this.rose = L === v.L30; this.tryT = 0; this.to(L - 1); }
  }
}
