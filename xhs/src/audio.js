// 实时混音台（抖音版改成了只播放录好的文件，见 tools/bake_snd.mjs）；声音从数据图解码成 AudioBuffer，一份份在空当里解
import { pacing, raw } from './assets.js';
import { Dec } from './codec.js';
import { soundGen } from './sound-codec.js';
import { LOOP, Mix, SHOT } from './mix.js';
// 头一把就要响的先备好，其余等人动手以后再解
export const FIRST = ['jet', 'trigger', 'release'];
export class Sound extends Mix {
  load(L = [...FIRST, 'foam', 'room', ...Object.keys(LOOP), ...SHOT], tries = 2) {
    if (!this.c) return; const W = this.want || (this.want = []); for (const n of L) if (!this.buf[n] && !W.includes(n)) W.push(n); if (this.run || !W.length) return; this.run = true;
    raw('snd').then(async ({ b, base, H }) => { const S = H.snd; while (W.length) { const n = W[0]; if (S[n] && !this.buf[n]) { const { d, s } = S[n], g = soundGen(new Dec(b, base + s), d); let r; do { const t = performance.now(); do r = g.next(); while (!r.done && performance.now() - t < Math.min(8, pacing.ms)); if (!r.done) await new Promise((q) => setTimeout(q, 6)); } while (!r.done); const B = this.c.createBuffer(1, r.value.length, d[0]); B.getChannelData(0).set(r.value); this.buf[n] = B; await new Promise((q) => setTimeout(q, 0)); } W.shift(); } this.run = false; })
      .catch((e) => { this.run = false; console.warn('[洗车] 声音加载失败', e && e.message); if (tries > 1) setTimeout(() => this.load([], tries - 1), 2000); });
  }
}
