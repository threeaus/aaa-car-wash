import { loadBin } from './assets.js';
import { home } from './depot.js';
import { LEVEL } from './levels.js';
import { loops, Mix } from './mix.js';
// 包内预制 MP3；首次点按后才出声。Feed 里头几把就要响的随主包，其余的在 snd 包里，用到才下；没到的那会儿先拿最像的一份顶着（见 mix.js 的 update）
export const FIRST = ['jet_mud', 'trigger', 'jet_paint', 'release', 'foam_paint'];
const HERE = new Set([...FIRST, 'switch']), file = (n) => (HERE.has(n) ? 'assets/snd/' : 'snd/assets/') + n + '.mp3', take = (n) => home(file(n)).then(() => loadBin(file(n)));
export class Sound extends Mix {
  // 一声一声的短音全部备好，循环段等用到再解（见 mix.js 的 need）；解不开的隔几秒才许再试
  load(L = [...FIRST, ...Object.keys(LEVEL).filter((n) => !loops(n))]) { if (this.c) for (const n of L) if (this.buf[n] === undefined) { this.buf[n] = null; take(n).then((b) => this.c.decodeAudioData(b)).then((b) => { this.buf[n] = b; this.trim(); }).catch(() => { setTimeout(() => { delete this.buf[n]; }, 4000); }); } }
  // 没有 Web Audio 的环境退回播放器标签
  tag(n, loop) { this.el = this.el || {}; let e = this.el[n]; if (!e) { e = this.el[n] = new Audio(); e.loop = !!loop; home(file(n)).then(() => { e.src = file(n); }, () => { delete this.el[n]; }); } return e; }
  tagPlay(n, v, at) { try { const e = this.tag(n); e.currentTime = at || 0; e.volume = Math.min(1, v); e.play()?.catch?.(() => {}); } catch (e) { /* 播放失败不影响玩法 */ } }
  tagLoop(f, o, v) { if (o.q && o.q !== f) { this.el[o.q].pause(); o.q = null; } const e = this.tag(f, true); e.volume = Math.min(1, v); if (v > 0 && !o.q) { o.q = f; e.play()?.catch?.(() => { o.q = null; }); } else if (v === 0 && o.q) { o.q = null; e.pause(); } }
  tagPause() { for (const n in this.el) this.el[n].pause(); for (const n in this.vol) this.vol[n].q = null; }
}
