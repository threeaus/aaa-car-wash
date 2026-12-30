import { Color, DataTexture, LinearMipmapLinearFilter, LinearSRGBColorSpace, PerspectiveCamera, WebGLRenderTarget, RGBAFormat, Scene, Vector2, Vector4, WebGLRenderer } from 'three';
import { buildExt, disposeExt, fetchExt } from './pack.js';
import { loadBin, loadTex, parseGeo } from './assets.js';
import { RICH } from './assets.js';
import { buildEnv, buildFloor, buildGlow, buildRoom, ENVD, textCanvas } from './world.js';
import { Particles, Jet, Splash } from './vfx.js';
import { Spill } from './spill.js';
import { DirtSim } from './dirt.js';
import { rehearseOpening } from './open.js';
import { Wings } from './wing.js';
import { Ghost } from './ghost.js';
import { pixel, smear } from './seed.js';
import { CanvasTexture, NoColorSpace } from 'three';

export async function createView(canvas, onProgress, key = 'sedan') {
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: 'high-performance', stencil: false });
  renderer.autoClear = false; renderer.setClearColor(0x050506, 1);
  // 我的着色器自己转好了 sRGB。这里按线性输出，画屏幕和画倒影就能共用同一份程序，要编的着色器少一半；底色因此要直接给成品值
  renderer.outputColorSpace = LinearSRGBColorSpace; renderer.setClearColor(new Color().setRGB(0.0078, 0.0078, 0.0078), 1);
  renderer.debug.checkShaderErrors = false; // 逐个查编译日志会让每个新着色器都卡住主线程；测试脚本另有检查
  const gl = renderer.getContext(), ext = renderer.extensions;
  // 单面、双面在 three 里算两份程序，其实只差一个剔除开关：材质一律报单面，要画两面的打上 both，画之前再把剔除关掉
  { const st = renderer.state, set = st.setMaterial; st.setMaterial = (m, cw) => { set(m, cw); if (m.both) st.disable(gl.CULL_FACE); }; }
  const half = !!(ext.get('EXT_color_buffer_float') || ext.get('EXT_color_buffer_half_float'));
  const maxT = renderer.capabilities.maxTextureSize, touch = typeof navigator !== 'undefined' && /iPhone|Android|Mobile/i.test(navigator.userAgent || '');
  // 画质三档：2 桌面 / 1 手机 / 0 软件渲染或极低端。档位只决定离屏精度，帧率由 setScale 动态兜底
  const di = ext.get('WEBGL_debug_renderer_info'), gpu = di ? String(gl.getParameter(di.UNMASKED_RENDERER_WEBGL) || '') : '', soft = /swiftshader|llvmpipe|software/i.test(gpu) || !half || maxT < 4096;
  const tier = soft ? 0 : !touch && maxT >= 8192 ? 2 : 1, hi = tier === 2;
  // 入门机：按显卡型号与内存提前识别，直接从省电档起步，不让用户先卡几秒再降
  const weak = /Mali-(4|T[678]|G31|G5[127]\b|G71|G72 MP[1-3]\b)|Adreno \(TM\) (3|4|5|60|61)\d|PowerVR|Apple A(9|10|11)\b/i.test(gpu) || (navigator.deviceMemory > 0 && navigator.deviceMemory <= 4);
  const lite = tier === 1 && weak, simSize = lite ? 768 : [512, 1024, 2048][tier], an = Math.min(hi ? 8 : lite ? 2 : 4, renderer.capabilities.getMaxAnisotropy()); DirtSim.lazy = !hi; RICH.on = tier > 0 && !lite; smear.soft = tier ? null : pixel();
  let done = 0; const tot = 17, tick = (p) => p.then((x) => { done++; onProgress?.(done / tot); return x; });
  const M = { repeat: true, aniso: an };
  const files = Promise.all([
    fetchExt(key, an, tick), tick(loadBin('assets/room.bin')), tick(loadTex('assets/room.jpg', { aniso: 4 })), tick(loadTex('assets/envx.jpg', { mip: false })),
    tick(loadTex('assets/grime.jpg', M)), tick(loadTex('assets/beads.jpg', M)), tick(loadTex('assets/foam.jpg', M)), tick(loadTex('assets/conc.jpg', M)), tick(loadTex('assets/lather.jpg', M))]); files.catch(() => {});
  // 不靠素材就能建的先建，和开场要用的着色器一起交给驱动编；素材到齐时多半已经编好
  const nil = () => ({ value: null }), black = new DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1, RGBAFormat); black.needsUpdate = true;
  const U = { z: tier > 0, defines: lite ? { ...ENVD, LITE: 1 } : ENVD, shared: { uTime: { value: 0 }, uLamp: { value: 1 }, uExpo: { value: 1.0 }, uRes: { value: new Vector2() }, uVig: { value: 1 }, uFade: { value: 1 }, uSweep: { value: new Vector2(-9, 0) }, uHand: { value: new Vector4() }, uHandR: { value: 0.1 }, uJet: { value: new Vector4() }, uJetT: { value: new Vector4(1, 1, 1, 0) }, uHintC: { value: new Vector4() }, uHintM: { value: new Vector4() }, uHintB: { value: 0 }, tEnvPM: nil(), tEnvC: nil(), tGrime: nil(), tBeads: nil(), tFoam: nil(), tLath: nil() } }, S = U.shared;
  const scene = new Scene(), camera = new PerspectiveCamera(58, 0.5, 0.04, 40), glow = tier ? buildGlow(U) : null, spill = new Spill(renderer, tier, half), floor = buildFloor(U, { black, spill: spill.tex }); floor.renderOrder = 1;
  const fx = new Particles(U, lite ? 220 : [110, 380, 620][tier]), jet = new Jet(U), splash = new Splash(U);
  await rehearseOpening(renderer, { U, key, tier, half, spill, floor, glow, jet, fx, splash });
  const [pk, room_, tRoom, tEnv, tGrime, tBeads, tFoam, tConc, tLath] = await files;
  const env = buildEnv(renderer, tEnv); tEnv.dispose(); Object.entries({ tEnvPM: env.pm, tEnvC: env.cube, tGrime, tBeads, tFoam, tLath }).forEach(([k, t]) => { S[k].value = t; }); floor.userData.u.tConc.value = tConc;
  U.txt = new CanvasTexture(textCanvas()); U.txt.colorSpace = NoColorSpace; U.txt.anisotropy = an; U.txt.generateMipmaps = true; U.txt.minFilter = LinearMipmapLinearFilter;
  const room = buildRoom(parseGeo(room_), tRoom, U); room.forEach((m) => { m.renderOrder = 1; scene.add(m); }); if (glow) scene.add(glow); scene.add(floor, fx.mesh, jet.mesh, splash.mesh);
  // 画质阶梯：[分辨率, 倒影每几帧更新一次, 帧率]。吃紧就下一级，先让看不出的地方省，再锁 30 帧求稳，最后才糊
  let W = 0, H = 0, D = 0, Q = 1, LV = 0, mi = 0, still = 0, hd = false; const CAP = lite ? 1.25 : 1.5, HD = 2; const LAD = tier ? [[1, hi ? 1 : 2, 60], [0.84, 2, 60], [0.72, 3, 60], [0.86, 3, 30], [0.72, 4, 30], [0.60, 0, 30]] : [[1, 0, 60], [0.84, 0, 60], [0.70, 0, 60], [0.59, 0, 60], [0.50, 0, 60]], cmL = new Float32Array(16);
  // 地面镜像：把车沿 y=0 翻转后以半分辨率渲染，带 mip 供粗糙地面取模糊
  const refl = new WebGLRenderTarget(4, 4, { generateMipmaps: true, minFilter: LinearMipmapLinearFilter, stencilBuffer: false }); const fu = floor.userData.u, cc = new Color();
  const mirror = (k) => { if (V.wing) V.wing.update(); const ev = LAD[LV][1]; if (!ev) k = 0; if (!fu.uReflK.value) mi = 99; fu.uReflK.value = k; if (k <= 0) return;
    // 镜头不动时倒影只有污渍在变，隔几帧更新一次足够
    const e = camera.matrixWorld.elements; let d = 0; for (let i = 0; i < 16; i++) { d += Math.abs(e[i] - cmL[i]); cmL[i] = e[i]; } still = d < 2e-4 ? still + 1 : 0; const n = still > 12 ? Math.max(ev, hi ? 2 : 4)  : hi && LV < 2 ? 1 : ev; if (++mi < n && !V.now) return; mi = 0; renderer.getClearColor(cc); const ca = renderer.getClearAlpha(); renderer.setClearColor(0, 0); V.ghost.draw(refl); renderer.setClearColor(cc, ca); fu.tRefl.value = refl.texture; };
  const V = { born: key, refl, mirror, renderer, gl, scene, camera, U, floor, spill, fx, jet, splash, env, hi, half, simSize, tier, an, pack: null,
    // 换车：旧车的几何、贴图与渲染目标全部释放
    setCar(k) { const old = this.pack; if (!k.car) buildExt(this, k); this.pack = k; scene.add(k.car.group); floor.userData.u.tFloor.value = k.tFloor; for (const { uniforms: u } of [fx.mat, splash.mesh.material]) { u.tMac.value = k.mac.t; u.uMac0.value = k.mac.o; u.uMac1.value = k.mac.s; } if (this.wing) this.wing.bind(k); if (this.ghost) this.ghost.bind(k); if (old && old !== k) disposeExt(old); return k; },
    get car() { return this.pack.car; }, get sim() { return this.pack.sim; }, get scale() { return Q; },
    lite, get level() { return LV; }, get fps() { return LAD[LV][2]; }, get hd() { return hd; },
    // 高清档：高分屏上按两倍像素画，只给跑得动的机器
    setHD(on) { if (on === hd || (on && (!tier || lite || Math.min(HD, D) < CAP + 0.1))) return false; hd = on; if (W) this.resize(W, H, D, true); return true; },
    setLevel(n) { n = Math.max(0, Math.min(LAD.length - 1, n)); if (n === LV) return false; LV = n; if (Q !== LAD[n][0]) { Q = LAD[n][0]; if (W) this.resize(W, H, D, true); } return true; },
    resize(w, h, dpr, force) { if (!force && w === W && h === H && dpr === D) return false; W = w; H = h; D = dpr; const p = Math.min(CAP, dpr); renderer.setPixelRatio((hd && LV === 0 ? Math.min(HD, dpr) : p) * Q); renderer.setSize(w, h, false); smear.on = true; camera.aspect = w / h; camera.updateProjectionMatrix(); renderer.getDrawingBufferSize(U.shared.uRes.value); const q = (hi ? 0.5 : 0.36) * p * Q; if (tier) refl.setSize(Math.max(8, Math.round(w * q)), Math.max(8, Math.round(h * q))); mi = 99; return true; } };
  if (tier && !lite) V.wing = new Wings(V, room, tRoom, floor); if (tier) V.ghost = new Ghost(V); V.setCar(pk); if (lite) V.setLevel(3); return V;
}
