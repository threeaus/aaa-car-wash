// 把实时混音台的效果（材质音色、车库回声、两轨错开、压限）提前录进声音文件：抖音小站只许运行时播放现成文件，不许处理声音。
// 用法：一个目录里放好 xhs/src/mix.js（实时版混音台）和 source/snd/*.mp3（干声），再用 tools/test/v13.tgz 里的 cap.mjs 跑
//   node cap.mjs <那个目录> tools/bake_snd.mjs <输出目录> [只录哪几个,…]
// 输出 *.mp3（开场就要响的六个 jet_mud、jet_paint、foam_paint、trigger、release、switch 放 game/assets/snd/，其余放 game/snd/assets/，名单在 core/audio.js 的 HERE）和 levels.js（放 game/core/）：每份文件录制时的音量，以及音量变化时实际响度怎么跟
import { execFileSync } from 'child_process'; import { mkdirSync, writeFileSync } from 'fs'; import path from 'path';
// 名字: [素材, 音色, 录制音量, 是否在车里, 码率, 声道]
const LOOPS = {
  jet_paint: ['jet', 'paint', 0.65, 0, 112, 2], jet_mud: ['jet', 'mud', 0.65, 0, 112, 2], jet_glass: ['jet', 'glass', 0.65, 0, 112, 2], jet_metal: ['jet', 'metal', 0.65, 0, 112, 2], jet_air: ['jet', 'air', 0.46, 0, 112, 2],
  foam_paint: ['foam', 'paint', 0.8, 0, 112, 2], foam_glass: ['foam', 'glass', 0.8, 0, 112, 2], foam_air: ['foam', 'air', 0.56, 0, 112, 2],
  scrub_lather: ['scrub', 'lather', 0.9, 0, 112, 2], scrub_spoke: ['scrub', 'spoke', 0.65, 0, 112, 2], scrub_bristle: ['scrub', 'bristle', 0.6, 1, 80, 1],
  room_flat: ['room', 'flat', 0.22, 0, 80, 2], room_hall: ['room', 'hall', 0.52, 0, 80, 2], room_cab: ['room', 'flat', 0.22, 1, 64, 2],
  vac: ['vac', 'flat', 0.9, 1, 80, 1], towel: ['towel', 'flat', 1.2, 0, 128, 2], wipe: ['wipe', 'flat', 1.1, 1, 96, 1], mud: ['mud', 'flat', 0.85, 1, 96, 1], spray: ['spray', 'slice', 3.2, 0, 96, 2],
};
const SHOTS = { trigger: [1.5, 0], release: [0.7, 0], clank: [1.6, 0], cloth: [1.1, 0], pick: [0.85, 1], latch: [1.2, 0], door: [0.85, 0], water: [0.5, 0], switch: [0.7, 0], tick: [0.5, 0] };
const STEP = [0.1, 0.25, 0.5, 1, 1.5];
export default async (c) => {
  const [out, only] = c.args, p = c.page, want = only && only.split(','), LV = {}; mkdirSync(out, { recursive: true }); await p.goto(c.url + 'mix.js');
  await p.evaluate(async () => {
    const M = await import('./mix.js'); window.M = M; window.BUF = {}; const R = 44100, d = new OfflineAudioContext(1, 1, R); window.dec = async (n) => (BUF[n] ||= await d.decodeAudioData(await (await fetch(n + '.mp3')).arrayBuffer()));
    // 混响里的随机尾巴每次都用同一串随机数，各份文件听起来才在同一个车库里
    const seeded = (f) => { const r = Math.random; let a = 7; Math.random = () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; try { return f(); } finally { Math.random = r; } };
    const still = (v, f) => { const r = Math.random; Math.random = () => v; try { return f(); } finally { Math.random = r; } };
    const desk = (len, cab) => { const c = new OfflineAudioContext(2, Math.ceil(len * R), R), m = new M.Mix(); m.c = c; m.on = true; seeded(() => m.desk()); if (cab) { m.wet.gain.value = 0.14; m.amb.frequency.value = 9000 * 0.085; } return m; };
    window.loopOf = async (n, tone, v, cab) => {
      const T = M.LOOP[n], P = M.PAD, m = desk(T * 3 + P + 0.01, cab); m.buf[n] = await dec(n);
      if (tone === 'slice') { const c = m.c, s = c.createBufferSource(), g = c.createGain(), q = m.pan(0), w = c.createGain(); s.buffer = m.buf[n]; s.loop = true; s.loopStart = P; s.loopEnd = P + T; g.gain.value = v; w.gain.value = 0.10; s.connect(g); g.connect(q); q.connect(m.bus); g.connect(w); w.connect(m.send); s.start(0, P); }
      else { const o = { v: 1, g: 1, r: 1, t: tone }; still(0, () => m.start(n, o)); o.n.gain.value = v; }
      const B = await m.c.startRendering(), a = Math.round((T * 2 - P) * R), k = Math.round((T + P * 2) * R); return [0, 1].map((h) => B.getChannelData(h).slice(a, a + k));
    };
    window.shotOf = async (n, v, cab) => { const b = await dec(n), m = desk(b.duration + 1.3, cab); m.buf[n] = b; still(0.5, () => m.play(n, v, 0, { rate: 1 })); const B = await m.c.startRendering(); return [0, 1].map((h) => B.getChannelData(h).slice()); };
    window.rms = (D) => { let e = 0; for (const d of D) for (const x of d) e += x * x; return 10 * Math.log10(e / D.length / D[0].length + 1e-12); }; window.top_ = (D) => { let e = 0; for (const d of D) for (const x of d) e = Math.max(e, Math.abs(x)); return e; };
    window.b64 = (D) => { const n = D[0].length, f = new Float32Array(n * 2); for (let i = 0; i < n; i++) { f[i * 2] = D[0][i]; f[i * 2 + 1] = D[1][i]; } const u = new Uint8Array(f.buffer); let s = ''; for (let j = 0; j < u.length; j += 32768) s += String.fromCharCode(...u.subarray(j, j + 32768)); return btoa(s); };
  });
  const save = (name, b, kb, ch) => { const raw = path.join(out, name + '.f32'); writeFileSync(raw, Buffer.from(b, 'base64')); execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'f32le', '-ar', '44100', '-ac', '2', '-i', raw, '-ac', String(ch), '-c:a', 'libmp3lame', '-b:a', kb + 'k', '-map_metadata', '-1', path.join(out, name + '.mp3')]); };
  for (const [name, [n, tone, v, cab, kb, ch]] of Object.entries(LOOPS)) {
    if (want && !want.includes(name)) continue;
    const r = await p.evaluate(async ([n, tone, v, cab, S]) => { const D = await loopOf(n, tone, v, cab), z = rms(D), L = []; for (const k of S) L.push(k === 1 ? 0 : +(rms(await loopOf(n, tone, v * k, cab)) - z).toFixed(1)); return { b: b64(D), z, L, pk: top_(D) }; }, [n, tone, v, cab, STEP]);
    save(name, r.b, kb, ch); LV[name] = [v, ...r.L]; console.log('[录]', name.padEnd(14), 'RMS', r.z.toFixed(1), '峰值', r.pk.toFixed(2), '音量×' + STEP.join('/'), r.L.join(' '));
  }
  for (const [name, [v, cab]] of Object.entries(SHOTS)) {
    if (want && !want.includes(name)) continue;
    const r = await p.evaluate(async ([n, v, cab, S]) => { const D = await shotOf(n, v, cab), pk = top_(D); let e = D[0].length; while (e > 0 && Math.max(Math.abs(D[0][e - 1]), Math.abs(D[1][e - 1])) < pk * 8e-4) e--; const F = D.map((d) => { const x = d.slice(0, e); for (let i = 0; i < 1800 && i < e; i++) x[e - 1 - i] *= i / 1800; return x; }), en = (D) => rms(D) + 10 * Math.log10(D[0].length), z = en(D), L = []; for (const k of S) L.push(k === 1 ? 0 : +(en(await shotOf(n, v * k, cab)) - z).toFixed(1)); return { b: b64(F), z: rms(F), L, pk, s: e / 44100 }; }, [name, v, cab, STEP]);
    save(name, r.b, 96, 2); LV[name] = [v, ...r.L]; console.log('[录]', name.padEnd(14), 'RMS', r.z.toFixed(1), '峰值', r.pk.toFixed(2), r.s.toFixed(2) + ' 秒', r.L.join(' '));
  }
  if (!want) writeFileSync(path.join(out, 'levels.js'), `// 由 tools/bake_snd.mjs 生成：[录制时的音量, 音量变到它的 ${STEP.join('/')} 倍时响度变多少（分贝）]\nexport const LEVEL = {\n${Object.entries(LV).map(([n, v]) => `  ${n}: ${JSON.stringify(v).replace(/,/g, ', ')},`).join('\n')}\n};\n`);
};
