// 混音台：循环声左右两轨错开放，车库混响、声像、材质音色，总线压限后再出声。
// 各平台只负责把素材解成 AudioBuffer；循环段取文件中间整周期，避开 MP3 编码首尾静音
export const LOOP = { jet: 6, foam: 6, scrub: 6, vac: 6, spray: 6, room: 6, towel: 6.283, wipe: 7.12, mud: 6 }, SHOT = ['trigger', 'release', 'clank', 'cloth', 'pick', 'latch', 'door', 'water', 'switch', 'tick'], PAD = 0.3;
// 手里的动作声：手一停就收（数字是每秒收多快），也不能两轨错开，否则一来一回会糊成一片
const QUICK = { scrub: 16, towel: 11, wipe: 11, mud: 14 };
// 刷洗声素材每隔这么多秒刷一下：手往回走时从某一下的起头接着放
const BEAT = { scrub: 0.367, mud: 0.5 };
// 每种声音送多少进混响：枪口贴着车身的少，开关门、挂枪这些空间里的响动多
const WET = { jet: 0.10, foam: 0.12, spray: 0.10, vac: 0.10, scrub: 0.10, towel: 0.08, wipe: 0.06, mud: 0.06, room: 0, clank: 0.34, trigger: 0.22, release: 0.26, latch: 0.30, door: 0.42, switch: 0.44, water: 0.36, cloth: 0.10, pick: 0.14, tick: 0.12 };
// 水打在什么上面：[低频搁架 dB, 共鸣中心 Hz, 共鸣 dB, 高频搁架 dB]
const TONE = { paint: [0, 260, 4.5, 0], glass: [-4, 1900, 4, 1.5], metal: [-2, 3100, 4, 1], mud: [3, 420, 2, -7], air: [-9, 5200, 3, 0], soft: [1.5, 700, 1.5, -5], hall: [-7, 950, 7, 5],
  // 同一段刷洗声：手套裹着湿沫，闷；轮毂刷是硬毛刮金属，脆；车内刷扫在皮面上，介于两者之间
  lather: [2.5, 480, 3, -11], spoke: [-6, 3200, 5, 4], bristle: [-3, 1400, 4.5, -3], flat: [0, 1000, 0, 0] };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

// 约 9×12 米的水泥车库：先是几面墙的早反射，再是越来越闷的尾巴
function hall(c) {
  const R = c.sampleRate, n = Math.floor(R * 1.15), B = c.createBuffer(2, n, R);
  for (let k = 0; k < 2; k++) {
    const d = B.getChannelData(k); let lp = 0, e = 0;
    for (let i = 0; i < n; i++) { const t = i / R, a = clamp(0.62 * Math.exp(-t * 2.4), 0.06, 0.62), w = (Math.random() * 2 - 1) * Math.min(1, Math.max(0, t - 0.012) * 40) * Math.exp(-t * 5.6); lp += (w - lp) * a; d[i] = lp * 0.5; e += d[i] * d[i]; }
    for (const [t, g] of k ? [[0.0117, 0.5], [0.0231, -0.38], [0.0342, 0.3], [0.0519, -0.2]] : [[0.0093, 0.5], [0.0207, 0.36], [0.0378, -0.3], [0.0467, 0.22]]) d[Math.floor(t * R)] += g * Math.sqrt(e / 40);
    const g = 1 / Math.sqrt(e + 1e-9); for (let i = 0; i < n; i++) d[i] *= g;
  }
  return B;
}

export class Mix {
  constructor() { this.on = false; this.paused = false; this.buf = {}; this.vol = {}; this.last = {}; this.c = null; this.x = 0; this.cab = 0; this.cabV = 0; }
  // 首屏画完就先把台子搭好、挂起不出声：第一下按下去不用现搭，画面不顿。取素材的 load() 由各平台自己给
  prep() { const AC = window.AudioContext || window.webkitAudioContext; if (this.c || !AC) return; try { this.c = new AC(); this.desk(); if (!this.on) this.c.suspend?.().catch(() => {}); } catch (e) { this.c = null; } }
  // 每次按下、抬手都叫一遍：头一次真正开声；之后只管把被系统停掉的接上（来电、闹钟打断后的状态是 interrupted，不是 suspended）
  unlock() { if (!this.on) { this.on = true; this.prep(); this.load(); } if (this.c && this.c.state !== 'running' && !this.paused) this.c.resume().catch(() => {}); }
  // 建好上下文后调用一次
  desk() {
    const c = this.c, G = (v) => { const g = c.createGain(); g.gain.value = v; return g; };
    this.bus = G(1); const k = c.createDynamicsCompressor(), o = G(0.52); k.threshold.value = -15; k.knee.value = 9; k.ratio.value = 4; k.attack.value = 0.005; k.release.value = 0.18; this.bus.connect(k); k.connect(o); o.connect(c.destination);
    // 坐进车里：外面的声音闷下去，车库的回声也基本听不见了
    this.send = G(1); const v = c.createConvolver(); v.normalize = false; v.buffer = hall(c); this.wet = G(1); this.send.connect(v); v.connect(this.wet); this.wet.connect(this.bus);
    this.amb = c.createBiquadFilter(); this.amb.type = 'lowpass'; this.amb.frequency.value = 9000; this.amb.Q.value = 0.3; this.amb.connect(this.bus);
  }
  pan(v) { const c = this.c; if (!c.createStereoPanner) return null; const p = c.createStereoPanner(); p.pan.value = clamp(v, -1, 1); return p; }
  // rate 压低一点，水声更沉；tone 见上表；x 是工具在画面里的左右位置
  loop(n, v, rate = 1, tone = 'flat') { if (!this.on) return; const o = this.vol[n] || (this.vol[n] = { v: 0, g: 0, r: 1 }); o.g = v; o.r = rate; o.t = tone; }
  start(n, o) {
    const c = this.c, b = this.buf[n], G = c.createGain(), lo = c.createBiquadFilter(), pk = c.createBiquadFilter(), hi = c.createBiquadFilter(); G.gain.value = 0; o.k = 0; lo.type = 'lowshelf'; lo.frequency.value = 320; pk.type = 'peaking'; pk.Q.value = 0.9; hi.type = 'highshelf'; hi.frequency.value = 3600; lo.connect(pk); pk.connect(hi); hi.connect(G);
    const T = TONE[o.t] || TONE.flat; lo.gain.value = T[0]; pk.frequency.value = T[1]; pk.gain.value = T[2]; hi.gain.value = T[3]; o.F = [lo, pk, hi]; o.n = G; o.S = [];
    const at = Math.random() * LOOP[n]; if (n in QUICK || n === 'vac') this.reel(n, o, at, 0); /* 吸尘器只有一台电机，两轨错开会听成两台在打架 */ else { this.reel(n, o, at, 0, -0.62); this.reel(n, o, at + LOOP[n] * 0.47, 0, 0.62); }
    o.p = n === 'room' ? null : this.pan(this.x); const out = n === 'room' ? this.amb : this.bus; if (o.p) { G.connect(o.p); o.p.connect(out); } else G.connect(out); if (WET[n]) { o.w = c.createGain(); o.w.gain.value = WET[n]; G.connect(o.w); o.w.connect(this.send); }
  }
  // 一卷循环素材：自带小包络，换段时旧的收、新的起
  reel(n, o, at, fade, x) {
    const c = this.c, q = c.currentTime, s = c.createBufferSource(), e = c.createGain(), p = x ? this.pan(x) : null; s.buffer = this.buf[n]; s.loop = true; s.loopStart = PAD; s.loopEnd = PAD + LOOP[n]; s.playbackRate.value = o.r; if (fade) { e.gain.setValueAtTime(0, q); e.gain.linearRampToValueAtTime(1, q + fade); }
    s.connect(e); if (p) { e.connect(p); p.connect(o.F[0]); } else e.connect(o.F[0]); s.start(q, PAD + at % LOOP[n]); s.E = e; o.S.push(s);
  }
  // 手往回刷的那一下：轻轻断一口气，换到素材里另一下的起头，来回听得出来
  turn(n) {
    const c = this.c, o = this.vol[n]; if (!c || !o || !o.S || o.v < 0.02) return; const q = c.currentTime; if (q - o.k < 0.15) return; o.k = q; const s = o.S.pop(), b = BEAT[n] || 0.5; s.E.gain.cancelScheduledValues(q); s.E.gain.setTargetAtTime(0, q, 0.014); s.stop(q + 0.09); s.onended = () => { s.disconnect(); s.E.disconnect(); };
    this.reel(n, o, b * Math.floor(Math.random() * Math.floor(LOOP[n] / b)), 0.045);
  }
  stop(o) { for (const s of o.S) { s.stop(); s.disconnect(); s.E.disconnect(); } for (const f of [...o.F, o.n, o.p, o.w]) if (f) f.disconnect(); o.S = null; o.p = o.w = null; }
  // o：at 从素材第几秒开始放，rate 固定音高（不给就随机偏一点），after 过几秒再响
  play(n, v = 0.8, x = this.x * 0.6, o = {}) {
    if (!this.on || this.paused || n in LOOP) return; const now = Date.now(); if (now - (this.last[n] || 0) < 45) return; this.last[n] = now; if (!this.c) { this.tagPlay?.(n, v, o.at); return; }
    const c = this.c, b = this.buf[n]; if (!b) return; const q = c.currentTime + (o.after || 0), s = c.createBufferSource(), g = c.createGain(), p = this.pan(x), w = c.createGain(), k = v * (0.9 + Math.random() * 0.2); s.buffer = b; s.playbackRate.value = o.rate || 1 + (Math.random() - 0.5) * 0.09; if (o.at) { g.gain.setValueAtTime(0, q); g.gain.linearRampToValueAtTime(k, q + 0.004); } else g.gain.value = k; w.gain.value = WET[n] || 0; s.connect(g); if (p) { g.connect(p); p.connect(this.bus); } else g.connect(this.bus); g.connect(w); w.connect(this.send); s.onended = () => { for (const q of [s, g, p, w]) if (q) q.disconnect(); }; s.start(q, o.at || 0);
  }
  // 从循环素材里截一小段单独放：喷壶扣一下响一声，和画面里的扳机同拍。素材每 step 秒一声，共 n 声
  slice(k, v, step, n) {
    if (!this.on || this.paused || !this.c || !this.buf[k]) return; const c = this.c, q = c.currentTime, s = c.createBufferSource(), g = c.createGain(), p = this.pan(this.x * 0.55), w = c.createGain(); s.buffer = this.buf[k]; s.playbackRate.value = 0.94 + Math.random() * 0.12; g.gain.setValueAtTime(v * (0.88 + Math.random() * 0.24), q); g.gain.setTargetAtTime(0, q + step * 0.8, step * 0.08); w.gain.value = WET[k] || 0;
    s.connect(g); if (p) { g.connect(p); p.connect(this.bus); } else g.connect(this.bus); g.connect(w); w.connect(this.send); s.onended = () => { for (const o of [s, g, p, w]) if (o) o.disconnect(); }; s.start(q, PAD + step * Math.floor(Math.random() * n), step * 1.15);
  }
  update(dt) {
    if (!this.on || this.paused) return; const c = this.c, q = c ? c.currentTime : 0;
    if (c && this.wet) { this.cabV += (this.cab - this.cabV) * Math.min(1, dt * 2.2); const k = this.cabV; if (Math.abs(k - (this.cabL ?? -1)) > 0.004) { this.cabL = k; this.wet.gain.setTargetAtTime(1 - 0.86 * k, q, 0.05); this.amb.frequency.setTargetAtTime(9000 * Math.pow(0.085, k), q, 0.05); } }
    for (const n in this.vol) {
      const o = this.vol[n]; if (o.v === 0 && o.g === 0) continue; o.v += (o.g - o.v) * Math.min(1, dt * (n in QUICK ? (o.g > o.v ? 20 : QUICK[n]) : o.g > o.v ? 14 : 7)); if (o.g === 0 && o.v < 0.004) o.v = 0;
      if (!c) { this.tagLoop?.(n, o); continue; }
      if (!o.S && o.v > 0 && this.buf[n]) this.start(n, o); if (!o.S) continue; if (o.v === 0) { this.stop(o); continue; }
      o.n.gain.setTargetAtTime(o.v, q, 0.012); o.S.forEach((s, i) => { s.playbackRate.setTargetAtTime(o.r * (i ? 1.013 : 1), q, 0.03); }); if (o.p) o.p.pan.setTargetAtTime(clamp(this.x * 0.55, -0.6, 0.6), q, 0.05);
      const T = TONE[o.t] || TONE.flat; if (o.T !== T) { o.T = T; const [l, p, h] = o.F; l.gain.setTargetAtTime(T[0], q, 0.06); p.frequency.setTargetAtTime(T[1], q, 0.06); p.gain.setTargetAtTime(T[2], q, 0.06); h.gain.setTargetAtTime(T[3], q, 0.06); }
    }
  }
  pause() { this.paused = true; if (this.c) this.c.suspend?.().catch(() => {}); this.tagPause?.(); }
  resume() { this.paused = false; if (this.on && this.c) this.c.resume?.().catch(() => {}); }
}
