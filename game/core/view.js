import { Color, DataTexture, LinearMipmapLinearFilter, LinearSRGBColorSpace, PerspectiveCamera, WebGLRenderTarget, RGBAFormat, Scene, Vector2, Vector4, WebGLRenderer } from 'three';
import { buildExt, disposeExt, fetchExt } from './pack.js';
import { loadBin, loadTex, parseGeo } from './assets.js';
import { RICH } from './assets.js';
import { home } from './depot.js';
import { buildEnv, buildFloor, buildGlow, buildRoom, ENVD, textCanvas } from './world.js';
import { Particles, Jet, Splash } from './vfx.js';
import { Spill } from './spill.js';
import { DirtSim } from './dirt.js';
import { rehearseOpening } from './open.js';
import { Wings } from './wing.js';
import { Ghost } from './ghost.js';
import { Fine } from './fine.js';
import { beat, pixel, smear } from './seed.js';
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
  // 入门机：按型号提前认出来，直接从省着画起步。抖音真机里的 navigator 是照一个模子造的，内存、核数永远报 4，照它判会把所有手机都当成入门机，那里只认末尾的机型；网页里内存不到 3G 的也算。
  // 宁可认漏：认漏了还有开场试画和调速兜着，认错了好手机就一直是糊的
  const ua = typeof navigator !== 'undefined' && navigator.userAgent || '', weak = /Mali-(4|T[678]|G31|G5[127]\b|G71|G72 MP[1-3]\b)|Adreno \(TM\) (3|4|5|60|61)\d|PowerVR|Apple A(9|10|11)\b/i.test(gpu) || +(/iPhone(\d+),/.exec(ua) || [])[1] < 11 || !/DouyinMiniGame/i.test(ua) && navigator.deviceMemory <= 2;
  const lite = tier === 1 && weak, simSize = lite ? 768 : [512, 1024, 2048][tier], an = Math.min(hi ? 8 : lite ? 2 : 4, renderer.capabilities.getMaxAnisotropy()); DirtSim.lazy = !hi; RICH.on = tier > 0 && !lite; smear.soft = pixel(); smear.top = tier ? null : smear.soft;
  let done = 0; const tot = 17, tick = (p) => p.then((x) => { done++; onProgress?.(done / tot); return x; });
  const M = { repeat: true, aniso: an };
  const files = Promise.all([
    fetchExt(key, an, tick), tick(loadBin('assets/room.bin')), tick(loadTex('assets/room.jpg', { aniso: 4 })), tick(loadTex('assets/envx.jpg', { mip: false })),
    tick(loadTex('assets/grime.jpg', M)), tick(loadTex('assets/beads_s.jpg', M)), tick(loadTex('assets/foam.jpg', M)), tick(loadTex('assets/conc.jpg', M)), tick(loadTex('assets/lather_s.jpg', M))]); files.catch(() => {});
  // 不靠素材就能建的先建，和开场要用的着色器一起交给驱动编；素材到齐时多半已经编好
  const nil = () => ({ value: null }), black = new DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1, RGBAFormat); black.needsUpdate = true;
  const U = { z: tier > 0, defines: ENVD, shared: { uTime: { value: 0 }, uLamp: { value: 1 }, uExpo: { value: 1.0 }, uRes: { value: new Vector2() }, uDk: { value: 1 }, uBias: { value: 0 }, uLow: { value: lite ? 1 : 0 }, tOcc: { value: null }, uOcc: { value: new Vector4() }, uVig: { value: 1 }, uFade: { value: 1 }, uSweep: { value: new Vector2(-9, 0) }, uHand: { value: new Vector4() }, uHandR: { value: 0.1 }, uJet: { value: new Vector4() }, uJetT: { value: new Vector4(1, 1, 1, 0) }, uHintC: { value: new Vector4() }, uHintM: { value: new Vector4() }, uHintB: { value: 0 }, tEnvPM: nil(), tEnvC: nil(), tGrime: nil(), tBeads: nil(), tFoam: nil(), tLath: nil() } }, S = U.shared;
  const scene = new Scene(), camera = new PerspectiveCamera(58, 0.5, 0.04, 40), glow = tier ? buildGlow(U) : null, spill = new Spill(renderer, tier, half), floor = buildFloor(U, { black, spill: spill.tex }); floor.renderOrder = 1;
  const fx = new Particles(U, lite ? 220 : [110, 380, 620][tier]), jet = new Jet(U), splash = new Splash(U);
  const fine = tier ? new Fine(renderer, U) : null; await rehearseOpening(renderer, { U, key, tier, half, spill, floor, glow, jet, fx, splash, fine }); const on = !!fine && fine.on; if (tier && !on) { smear.soft = null; console.warn('[洗车] 离屏拼图用不了，直接画'); }
  const [pk, room_, tRoom, tEnv, tGrime, tBeads, tFoam, tConc, tLath] = await files;
  const env = buildEnv(renderer, tEnv); tEnv.dispose(); Object.entries({ tEnvPM: env.pm, tEnvC: env.cube, tGrime, tBeads, tFoam, tLath }).forEach(([k, t]) => { S[k].value = t; }); floor.userData.u.tConc.value = tConc;
  U.txt = new CanvasTexture(textCanvas()); U.txt.colorSpace = NoColorSpace; U.txt.anisotropy = an; U.txt.generateMipmaps = true; U.txt.minFilter = LinearMipmapLinearFilter;
  const room = buildRoom(parseGeo(room_), tRoom, U); room.forEach((m) => { m.renderOrder = 1; scene.add(m); }); if (glow) scene.add(glow); scene.add(floor, fx.mesh, jet.mesh, splash.mesh);
  // 成品（底片、工具、界面）固定画这么多倍，超过两倍手机上看不出差别，只会发热；场景画几倍才是会变的那个。
  // 画质阶梯：[场景几倍, 倒影每几帧更新一次, 帧率, 省着画]。吃紧就下一级：先少画几个点，底片照样攒成同样清楚的成品，只是攒得慢一点；实在不够才锁 30 帧（每秒画的点和前一级一样多，单帧更细）；最后关掉倒影和不大看得出来的细节
  let W = 0, H = 0, D = 0, LV = 0, mi = 0, still = 0; const CAP = 1.5, L30 = tier ? 5 : 9, best = lite ? L30 : 0, TOP = lite ? CAP : 2; let OUT = TOP, back = 2;
  const LAD = tier ? [[1.5, hi ? 1 : 2, 60, 0], [1.25, 2, 60, 0], [1.1, 3, 60, 0], [1, 3, 60, 0], [0.85, 4, 60, 0], [1.25, 3, 30, 0], [1, 4, 30, 0], [1, 0, 30, 1]] : [[1, 0, 60, 0], [0.84, 0, 60, 0], [0.70, 0, 60, 0], [0.59, 0, 60, 0], [0.50, 0, 60, 0]], cmL = new Float32Array(16);
  let Q = LAD[0][0]; const fit = () => { const s = Math.min(Q, OUT, D); fine.fit(Math.round(W * s), Math.round(H * s)); };
  // 地面镜像：把车沿 y=0 翻转后以半分辨率渲染，带 mip 供粗糙地面取模糊
  const refl = new WebGLRenderTarget(4, 4, { generateMipmaps: true, minFilter: LinearMipmapLinearFilter, stencilBuffer: false }); const fu = floor.userData.u, cc = new Color();
  const mirror = (k) => { if (V.wing) V.wing.update(); const ev = LAD[LV][1]; if (!ev) k = 0; if (!fu.uReflK.value) mi = 99; fu.uReflK.value = k; if (k <= 0) return;
    // 镜头不动时倒影只有污渍在变，隔几帧更新一次足够
    const e = camera.matrixWorld.elements; let d = 0; for (let i = 0; i < 16; i++) { d += Math.abs(e[i] - cmL[i]); cmL[i] = e[i]; } still = d < 2e-4 ? still + 1 : 0; const n = still > 12 ? Math.max(ev, hi ? 2 : 4)  : hi && LV < 2 ? 1 : ev; if (++mi < n && !V.now) return; mi = 0; renderer.getClearColor(cc); const ca = renderer.getClearAlpha(); renderer.setClearColor(0, 0); V.ghost.draw(refl); renderer.setClearColor(cc, ca); fu.tRefl.value = refl.texture; };
  const V = { fine, hand: null, act: new Vector4(0, 0, 1, 0), born: key, refl, mirror, renderer, gl, scene, camera, U, floor, spill, fx, jet, splash, env, hi, half, simSize, tier, an, pack: null,
    // 水珠、泡沫的大图占首包一成半，头一帧又用不上：先拿小图画着，画完再下。传一张大图要顿一下，等手停着的时候（quiet）再换
    async soak(quiet) {
      await home('wet/assets/'); const L = await Promise.all(['beads', 'lather'].map((n) => loadTex(`wet/assets/${n}.jpg`, M)));
      for (const [i, k] of ['tBeads', 'tLath'].entries()) { for (const t = performance.now(); !quiet() && performance.now() - t < 4000;) await beat(); const o = S[k].value; renderer.initTexture(L[i]); S[k].value = L[i]; o.dispose(); await beat(); await beat(); }
    },
    // 换车：旧车的几何、贴图与渲染目标全部释放
    setCar(k) { const old = this.pack; if (fine) fine.cut(); if (!k.car) buildExt(this, k); this.pack = k; scene.add(k.car.group); floor.userData.u.tFloor.value = k.tFloor; for (const { uniforms: u } of [fx.mat, splash.mesh.material]) { u.tMac.value = k.mac.t; u.uMac0.value = k.mac.o; u.uMac1.value = k.mac.s; } if (this.wing) this.wing.bind(k); if (this.ghost) this.ghost.bind(k); if (old && old !== k) disposeExt(old); return k; },
    get car() { return this.pack.car; }, get sim() { return this.pack.sim; },
    lite, L30, best, get out() { return OUT; }, get level() { return LV; }, get fps() { return LAD[LV][2]; }, times: (n) => LAD[n][0],
    // 换档只是场景多画或少画几个点，画布不重来，随时能换
    setLevel(n) {
      n = Math.max(best, Math.min(LAD.length - 1, n)); if (n === LV) return false; LV = n; const q = Q, low = LAD[n][3]; Q = LAD[n][0]; U.shared.uLow.value = lite || low ? 1 : 0; if (!W) return true;
      // 成品缩小了的，等一级级稳稳爬回来就放大回去，不然忙过那一阵画面还一直糊着。画布要重建，最多来回两次
      if (low && OUT > CAP) { OUT = CAP; this.resize(W, H, D, true); } else if (n <= L30 && OUT < TOP && back-- > 0) { OUT = TOP; this.resize(W, H, D, true); } else if (on) fit(); else if (q !== Q) this.resize(W, H, D, true); return true;
    },
    resize(w, h, dpr, force) {
      if (!force && w === W && h === H && dpr === D) return false; W = w; H = h; D = dpr; const p = on ? Math.min(OUT, dpr) : tier ? Math.min(OUT, Q, dpr) : Math.min(CAP, dpr) * Q, q = (hi ? 0.5 : 0.36) * Math.min(CAP, dpr), m = Math.min(LAD[best][0], p);
      renderer.setPixelRatio(p); renderer.setSize(w, h, false); smear.on = true; camera.aspect = w / h; camera.updateProjectionMatrix(); const b = renderer.getDrawingBufferSize(U.shared.uRes.value);
      if (on) { fine.size(b.x, b.y, Math.round(w * m), Math.round(h * m)); fit(); } if (tier) refl.setSize(Math.max(8, Math.round(w * q)), Math.max(8, Math.round(h * q))); mi = 99; return true;
    } };
  if (tier && !lite) V.wing = new Wings(V, room, tRoom, floor); if (tier) V.ghost = new Ghost(V); V.setCar(pk); V.setLevel(best); return V;
}
