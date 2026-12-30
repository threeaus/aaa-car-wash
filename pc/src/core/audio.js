import { loadBin } from './assets.js';
import { LEVEL } from './levels.js';
import { loops, Mix } from './mix.js';
// 包内预制 MP3；首次点按后才出声
const BASE = 'assets/snd/';
export const FIRST = ['jet_mud', 'trigger', 'jet_paint', 'release', 'foam_paint'];
export class Sound extends Mix {
  // 一声一声的短音全部备好，循环段等用到再解（见 mix.js 的 need）；解不开的隔几秒才许再试
  load(L = [...FIRST, ...Object.keys(LEVEL).filter((n) => !loops(n))]) { if (this.c) for (const n of L) if (this.buf[n] === undefined) { this.buf[n] = null; loadBin(BASE + n + '.mp3').then((b) => this.c.decodeAudioData(b)).then((b) => { this.buf[n] = b; this.trim(); }).catch(() => { setTimeout(() => { delete this.buf[n]; }, 4000); }); } }
}
