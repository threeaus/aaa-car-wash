// 混音台：只播放包内现成的声音文件，运行时只管放哪一份、多响、多快。
// 材质音色、车库回声、两轨错开、压限都由 tools/bake_snd.mjs 提前录进文件（抖音小站不许运行时处理声音）；实时处理的那一版留在 xhs/src/mix.js。
// 循环段取文件中间整周期，避开 MP3 编码首尾静音
import { LEVEL } from './levels.js';
import { audioContext } from '../platform.js';
export const LOOP = { jet: 6, foam: 6, scrub: 6, vac: 6, spray: 6, room: 6, towel: 6.283, wipe: 7.12, mud: 6 }, PAD = 0.3;
// 手里的动作声：手一停就收（数字是每秒收多快）
const QUICK = { scrub: 16, towel: 11, wipe: 11, mud: 14 };
// 刷洗声素材每隔这么多秒刷一下：手往回走时从某一下的起头接着放
const BEAT = { scrub: 0.367, mud: 0.5 };
// 同一种声音，打在漆面、泥、玻璃、金属上各录了一份；没录的用最像的那份
const KIND = { jet: ['paint', 'mud', 'glass', 'metal', 'air'], foam: ['paint', 'glass', 'air'], scrub: ['lather', 'spoke', 'bristle'], room: ['flat', 'hall', 'cab'] }, NEAR = { metal: 'glass' };
// 手里拿着哪把工具，会用到哪种循环声
const HUM = { lance: 'jet', foam: 'foam', mitt: 'scrub', brush: 'scrub', scraper: 'mud', towel: 'towel', cloth: 'wipe', pad: 'wipe', vac: 'vac', spray: 'spray' };
// 循环段解开一份要占 2 MB 多内存，全解开有四十多：用到才解，最多留这么多份，久没响过的先放掉
const KEEP = 7;
export const loops = (f) => f.split('_')[0] in LOOP;
// 抖音小站的接口清单里没有 suspend / resume / state：有就用，没有就算了
const ramp = (p, v, q, t) => { if (p.setTargetAtTime) p.setTargetAtTime(v, q, t); else p.value = v; }, rise = (p, v, q, t) => { if (p.linearRampToValueAtTime) { p.setValueAtTime(0, q); p.linearRampToValueAtTime(v, q + t); } else p.value = v; };
const call = (c, k) => { try { c[k]?.()?.catch?.(() => {}); } catch (e) { /* 开不了声不影响玩法 */ } };
const fileOf = (n, t) => { const k = KIND[n]; return k ? n + '_' + (k.includes(t) ? t : k.includes(NEAR[t]) ? NEAR[t] : k[0]) : n; };
// 音量 v 对应的放大倍数：录的时候压过限，越响涨得越少
const AT = [0.1, 0.25, 0.5, 1, 1.5].map(Math.log2);
const level = (f, v) => {
  if (!(v > 0)) return 0; const [v0, ...d] = LEVEL[f], x = Math.log2(v / v0); let i = 1; while (i < 4 && x > AT[i]) i++;
  const k = x < AT[0] ? 6.02 : (d[i] - d[i - 1]) / (AT[i] - AT[i - 1]); return 10 ** ((x < AT[0] ? d[0] + (x - AT[0]) * k : d[i - 1] + (x - AT[i - 1]) * k) / 20);
};

export class Mix {
  constructor() { this.on = false; this.paused = false; this.buf = {}; this.hot = {}; this.vol = {}; this.last = {}; this.c = null; this.x = 0; this.cab = 0; }
  // 首屏画完就先把上下文建好、挂起不出声：第一下按下去不用现建，画面不顿。取素材的 load() 由各平台自己给
  prep() { if (this.c) return; try { this.c = audioContext(); if (!this.c) return; this.bus = this.c.createGain(); this.bus.connect(this.c.destination); if (!this.on && this.c.resume) call(this.c, 'suspend'); } catch (e) { this.c = null; } }
  // 每次按下、抬手都叫一遍：头一次真正开声；之后只管把被系统停掉的接上（来电、闹钟打断后的状态是 interrupted，不是 suspended）
  unlock() { if (!this.on) { this.on = true; this.prep(); this.load(); } if (this.c && this.c.state !== 'running' && !this.paused) call(this.c, 'resume'); }
  need(f) { this.hot[f] = this.c.currentTime; if (this.buf[f] === undefined) this.load([f]); }
  // 换了工具：趁镜头还在路上，把它用得着的几份先解开
  hold(t) { if (!this.on || !this.c || t === this.tool) return; this.tool = t; const n = HUM[t]; if (n) for (const k of KIND[n] || ['']) this.need(k ? n + '_' + k : n); }
  trim() { const V = Object.values(this.vol), L = Object.keys(this.hot).filter((f) => this.buf[f] && !V.some((o) => o.s && o.f === f)).sort((a, b) => this.hot[a] - this.hot[b]); for (let k = L.length + V.filter((o) => o.s).length - KEEP; k > 0 && L.length; k--) delete this.buf[L.shift()]; }
  // rate 压低一点，水声更沉；tone 见 KIND
  loop(n, v, rate = 1, tone = 'flat') { if (!this.on) return; const o = this.vol[n] || (this.vol[n] = { v: 0, g: 0, r: 1 }); o.g = v; o.r = rate; o.t = tone; }
  // 放一卷循环素材：at 是从第几秒起；自带小包络，换段时旧的收、新的起
  reel(n, o, f, at, fade) {
    const c = this.c, q = c.currentTime, s = c.createBufferSource(), e = c.createGain(); s.buffer = this.buf[f]; s.loop = true; s.loopStart = PAD; s.loopEnd = PAD + LOOP[n]; s.playbackRate.value = o.r; if (fade) rise(e.gain, 1, q, fade);
    s.connect(e); e.connect(o.n); s.start(q, PAD + at % LOOP[n]); o.s = s; o.e = e; /* 不能挂在 s 上，真机会丢 */ o.f = f; o.at = at; o.q = q; o.k = q; o.R = o.r;
  }
  fade({ s, e }, t) { const q = this.c.currentTime; e.gain.cancelScheduledValues?.(q); ramp(e.gain, 0, q, t); s.stop(q + t * 6); s.onended = () => { s.disconnect(); e.disconnect(); }; }
  // 手往回刷的那一下：轻轻断一口气，换到素材里另一下的起头，来回听得出来
  turn(n) { const o = this.vol[n]; if (!this.c || !o || !o.s || o.v < 0.02 || this.c.currentTime - o.k < 0.15) return; const b = BEAT[n] || 0.5; this.fade(o, 0.02); this.reel(n, o, o.f, b * Math.floor(Math.random() * Math.floor(LOOP[n] / b)), 0.045); }
  stop(o) { o.s.stop(); o.s.disconnect(); o.e.disconnect(); o.n.disconnect(); o.s = o.e = o.n = null; }
  // x 是左右位置（文件里已经摆好了声像，现在不用）；o：at 从素材第几秒开始放，rate 固定音高（不给就随机偏一点），after 过几秒再响
  play(n, v = 0.8, x = 0, o = {}) {
    if (!this.on || this.paused || n in LOOP) return; const now = Date.now(); if (now - (this.last[n] || 0) < 45) return; this.last[n] = now; if (!this.c) { this.tagPlay?.(n, level(n, v), o.at); return; }
    const c = this.c, b = this.buf[n]; if (!b) return; const q = c.currentTime + (o.after || 0), s = c.createBufferSource(), g = c.createGain(), k = level(n, v * (0.9 + Math.random() * 0.2)); s.buffer = b; s.playbackRate.value = o.rate || 1 + (Math.random() - 0.5) * 0.09; if (o.at) rise(g.gain, k, q, 0.004); else g.gain.value = k;
    s.connect(g); g.connect(this.bus); s.onended = () => { s.disconnect(); g.disconnect(); }; s.start(q, o.at || 0);
  }
  // 从循环素材里截一小段单独放：喷壶扣一下响一声，和画面里的扳机同拍。素材每 step 秒一声，共 n 声
  slice(k, v, step, n) {
    if (!this.on || this.paused || !this.c) return; this.need(k); if (!this.buf[k]) return; const c = this.c, q = c.currentTime, s = c.createBufferSource(), g = c.createGain(); s.buffer = this.buf[k]; s.playbackRate.value = 0.94 + Math.random() * 0.12; g.gain.value = level(k, v * (0.88 + Math.random() * 0.24)); if (g.gain.setTargetAtTime) g.gain.setTargetAtTime(0, q + step * 0.8, step * 0.08);
    s.connect(g); g.connect(this.bus); s.onended = () => { s.disconnect(); g.disconnect(); }; s.start(q, PAD + step * Math.floor(Math.random() * n), step * 1.15);
  }
  update(dt) {
    if (!this.on || this.paused) return; const c = this.c;
    for (const n in this.vol) {
      const o = this.vol[n]; if (o.v === 0 && o.g === 0) continue; o.v += (o.g - o.v) * Math.min(1, dt * (n in QUICK ? (o.g > o.v ? 20 : QUICK[n]) : o.g > o.v ? 14 : 7)); if (o.g === 0 && o.v < 0.004) o.v = 0;
      let f = fileOf(n, n === 'room' && this.cab ? 'cab' : o.t); if (!c) { this.tagLoop?.(f, o, level(f, o.v)); continue; }
      if (o.v === 0) { if (o.s) this.stop(o); continue; } const q = c.currentTime; this.need(f);
      if (!o.s) { if (!this.buf[f]) f = (KIND[n] || []).map((t) => n + '_' + t).find((k) => this.buf[k]); if (!f) continue; o.n = c.createGain(); o.n.gain.value = 0; o.n.connect(this.bus); this.reel(n, o, f, Math.random() * LOOP[n], 0); }
      o.at += (q - o.q) * o.R; o.q = q; o.R = o.r;
      // 从泥打到漆面、从漆面扫到玻璃：几份文件是同一段水声，从同一个位置叠过去，只听见音色变了
      if (f !== o.f && this.buf[f] && q - o.k > 0.2) { this.fade(o, n === 'room' ? 0.25 : 0.05); this.reel(n, o, f, o.at, n === 'room' ? 0.6 : 0.12); }
      ramp(o.n.gain, level(o.f, o.v), q, 0.012); ramp(o.s.playbackRate, o.r, q, 0.03);
    }
  }
  // 停下来时先自己收声：没有 suspend 的容器里，循环声会在后台一直响
  pause() { this.paused = true; if (this.c) { for (const n in this.vol) { const o = this.vol[n]; o.v = 0; if (o.s) this.stop(o); } this.bus.gain.value = 0; call(this.c, 'suspend'); } this.tagPause?.(); }
  resume() { this.paused = false; if (!this.c) return; this.bus.gain.value = 1; if (this.on) call(this.c, 'resume'); }
}
