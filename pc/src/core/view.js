import { CanvasTexture, Color, DataTexture, HalfFloatType, LinearFilter, LinearMipmapLinearFilter, LinearSRGBColorSpace, Matrix4, NoColorSpace, PerspectiveCamera, RGBAFormat, Scene, Vector2, Vector4, WebGLRenderer, WebGLRenderTarget, ZeroFactor } from 'three';
import { buildExt, disposeExt, fetchExt } from './pack.js';
import { loadBin, loadTex, parseGeo, RICH } from './assets.js';
import { buildEnv, buildFloor, buildRoom, ENVD, textCanvas } from './world.js';
import { Particles, Jet, Splash } from './vfx.js';
import { Spill } from './spill.js';
import { DirtSim } from './dirt.js';
import { rehearseOpening } from './open.js';
import { Wings } from './wing.js';
import { Ghost } from './ghost.js';
import { Post } from './post.js';
import { fmt, raise } from './seed.js';

// 画质阶梯。吃紧就下一级：先收分辨率，再把倒影换成简化的车，然后依次关掉雾、景深、遮挡，最后锁 30 帧求稳
// q 分辨率（边长）；ms 采样数（有时间抗锯齿就不用再多重采样，省下的显存带宽在笔记本上能多跑三成）；taa 时间抗锯齿；mir 倒影：2 真车真屋子 1 简化车；ev 倒影隔几帧画一次
const LAD = [
  { q: 1, ms: 0, mir: 2, ev: 1, ao: 1, haze: 1, dof: 1, taa: 1, fps: 60 },
  { q: 0.86, ms: 0, mir: 2, ev: 1, ao: 1, haze: 1, dof: 1, taa: 1, fps: 60 },
  { q: 0.76, ms: 0, mir: 2, ev: 2, ao: 1, haze: 1, dof: 0, taa: 1, fps: 60 },
  { q: 0.70, ms: 0, mir: 1, ev: 1, ao: 1, haze: 0, dof: 0, taa: 1, fps: 60 },
  { q: 0.62, ms: 0, mir: 1, ev: 2, ao: 0, haze: 0, dof: 0, taa: 1, fps: 60 },
  { q: 0.50, ms: 0, mir: 1, ev: 3, ao: 0, haze: 0, dof: 0, taa: 1, fps: 60 },
  { q: 0.60, ms: 0, mir: 1, ev: 3, ao: 0, haze: 0, dof: 0, taa: 1, fps: 30 },
];
// 场景最多画这么多像素：再大的屏幕也是画到这么多再放大锐化，界面始终按屏幕原尺寸画
const MAXPX = 2560 * 1440, FLIP = new Matrix4().makeScale(1, -1, 1);
// 核显起步就低几级，跑得动再往上升，不让人先卡几秒
const rank = (s) => (/swiftshader|llvmpipe|software|basic render/i.test(s) ? 6 : /Intel.*(HD|UHD) Graphics|Mali|Adreno|PowerVR|GMA|GeForce (GT |MX|[2-8]\d\d(M|\b))|Radeon (HD|R[2-7] )/i.test(s) ? 4 : /Intel.*(Iris|Graphics)|Radeon(\(TM\))? (Graphics|Vega)|GTX (9|1050|1630|1650)|Apple M1\b(?! (Pro|Max|Ultra))/i.test(s) ? 2 : 0);

export async function createView(canvas, context, key, [w0, h0, d0], onProgress, after) {
  if (typeof canvas.addEventListener !== 'function') canvas.addEventListener = canvas.removeEventListener = () => {};
  const renderer = new WebGLRenderer({ canvas, context, antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance' });
  // 着色器自己管颜色，一律按线性输出，画到哪儿都是同一份程序
  renderer.autoClear = false; renderer.outputColorSpace = LinearSRGBColorSpace; renderer.setClearColor(0x000000, 1); renderer.debug.checkShaderErrors = false;
  const gl = renderer.getContext(), ext = renderer.extensions, U0 = { flip: false };
  // 单面、双面在 three 里算两份程序，其实只差一个剔除开关：材质一律报单面，要画两面的打上 both，画之前再把剔除关掉。
  // 画倒影时世界是翻过来的，正反面跟着对调
  { const st = renderer.state, set = st.setMaterial; st.setMaterial = (m, cw) => { if (m.rct) m.blendSrcAlpha = U0.flip ? null : ZeroFactor; /* 水花在主画面的透明度里留记号，见 post.js */ set(m, U0.flip ? !cw : cw); if (m.both) st.disable(gl.CULL_FACE); }; }
  const float = !!ext.get('EXT_color_buffer_float'), half = float || !!ext.get('EXT_color_buffer_half_float'), maxT = renderer.capabilities.maxTextureSize, maxS = renderer.capabilities.maxSamples || 4;
  const di = ext.get('WEBGL_debug_renderer_info'), gpu = di ? String(gl.getParameter(di.UNMASKED_RENDERER_WEBGL) || '') : '', soft = !half || maxT < 4096 || rank(gpu) === 6, start = soft ? 5 : rank(gpu), weak = start > 3;
  // tier：2 正常 0 软件渲染。lite 沿用手机版的开关，电脑上不用
  const tier = soft ? 0 : 2, hi = tier === 2, lite = false, simSize = soft ? 512 : weak ? 1024 : 2048, an = Math.min(soft ? 2 : weak ? 4 : 16, renderer.capabilities.getMaxAnisotropy()); DirtSim.lazy = weak; RICH.on = !weak;
  let LV = start; const S0 = (n) => Math.min(maxS, soft ? 0 : LAD[n].ms), use = (n) => { const L = LAD[n]; return { ao: !!L.ao && !soft, haze: !!L.haze && !soft, dof: !!L.dof && !soft, taa: !!L.taa && !soft }; };
  let done = 0; const tot = 17, tick = (p) => p.then((x) => { done++; onProgress?.(done / tot); return x; });
  const M = { repeat: true, aniso: an };
  const files = Promise.all([
    fetchExt(key, an, tick), tick(loadBin('assets/room.bin')), tick(loadTex('assets/room.jpg', { aniso: an })), tick(loadTex('assets/envx.jpg', { mip: false })),
    tick(loadTex('assets/grime.jpg', M)), tick(loadTex('assets/beads.jpg', M)), tick(loadTex('assets/foam.jpg', M)), tick(loadTex('assets/conc.jpg', M)), tick(loadTex('assets/lather.jpg', M))]); files.catch(() => {});
  // 不靠素材就能建的先建，和开场要用的着色器一起交给驱动编；素材到齐时多半已经编好
  const nil = () => ({ value: null }), black = new DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1, RGBAFormat); black.needsUpdate = true;
  const U = { z: tier > 0, defines: weak ? ENVD : { ...ENVD, HI: 1 }, shared: { uTime: { value: 0 }, uRct: { value: 0 }, uLamp: { value: 1 }, uExpo: { value: 1.2 }, uRes: { value: new Vector2(1920, 1080) }, uVig: { value: 1 }, uFade: { value: 1 }, uSweep: { value: new Vector2(-9, 0) }, uHand: { value: new Vector4() }, uHandR: { value: 0.1 }, uJet: { value: new Vector4() }, uJetT: { value: new Vector4(1, 1, 1, 0) }, uHintC: { value: new Vector4() }, uHintM: { value: new Vector4() }, uHintB: { value: 0 }, tEnvPM: nil(), tEnvC: nil(), tGrime: nil(), tBeads: nil(), tFoam: nil(), tLath: nil(), tConc: nil() } }, S = U.shared;
  // 倒影：半分辨率，带 mip 供粗糙地面取模糊
  const post = new Post(renderer, U, { samples: S0(LV), float, on: use(LV) }), reflT = (ms) => new WebGLRenderTarget(4, 4, { samples: ms, type: half ? HalfFloatType : undefined, format: RGBAFormat, generateMipmaps: true, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, stencilBuffer: false }); let refl = reflT(0); const raw = reflT(0); raw.texture.generateMipmaps = false; raw.texture.minFilter = LinearFilter; // raw：镜像相机拍下的原样，还原亮度后才缩成 refl
  fmt.main = post.pixel(); fmt.refl = LAD[LV].mir > 1 ? reflT(0) : null; if (fmt.refl) fmt.refl.setSize(1, 1);
  const scene = new Scene(), camera = new PerspectiveCamera(58, 1.6, 0.04, 40), spill = new Spill(renderer, tier, half), floor = buildFloor(U, { black, spill: spill.tex }); floor.renderOrder = 1; camera.layers.enable(1);
  const fx = new Particles(U, soft ? 160 : weak ? 420 : 1700), jet = new Jet(U), splash = new Splash(U), eye = new PerspectiveCamera(); eye.matrixAutoUpdate = eye.matrixWorldAutoUpdate = false;
  await rehearseOpening(renderer, { U, key, tier, half, spill, floor, glow: null, jet, fx, splash, post }); if (after) after(renderer, U);
  const [pk, room_, tRoom, tEnv, tGrime, tBeads, tFoam, tConc, tLath] = await files;
  const env = buildEnv(renderer, tEnv, Math.min(1024, tEnv.image.height)); tEnv.dispose(); Object.entries({ tEnvPM: env.pm, tEnvC: env.cube, tGrime, tBeads, tFoam, tLath, tConc }).forEach(([k, t]) => { S[k].value = t; });
  U.txt = new CanvasTexture(textCanvas()); U.txt.colorSpace = NoColorSpace; U.txt.anisotropy = an; U.txt.generateMipmaps = true; U.txt.minFilter = LinearMipmapLinearFilter;
  const room = buildRoom(parseGeo(room_), tRoom, U); room.forEach((m) => { m.renderOrder = 1; scene.add(m); }); scene.add(floor, fx.mesh, jet.mesh, splash.mesh);
  // 第 1 层只有真画面看得见：地面自己不进倒影；灯管在地面上的倒影由着色器解析算，更亮更准
  for (const m of [floor, ...room.filter((m) => /^lamp/.test(m.userData.kind))]) m.layers.set(1);
  let W = 0, H = 0, D = 0, mi = 99, still = 0, fog = 0, rise = 0, tPrev = 0; const cmL = new Float32Array(16), fu = floor.userData.u, black0 = new Color(0);
  const look = () => { eye.projectionMatrix.copy(camera.projectionMatrix); eye.projectionMatrixInverse.copy(camera.projectionMatrixInverse); eye.matrixWorld.multiplyMatrices(FLIP, camera.matrixWorld); eye.matrixWorldInverse.multiplyMatrices(camera.matrixWorldInverse, FLIP); };
  function mirror(k) {
    if (V.wing) V.wing.update(); const L = LAD[LV], real = L.mir > 1; if (!fu.uReflK.value) mi = 99; fu.uReflK.value = k; fu.uReal.value = real ? 1 : 0; if (k <= 0) return;
    // 简化的倒影在镜头不动时只有污渍在变，隔几帧更新一次；真倒影里有水花，每次都画
    const e = camera.matrixWorld.elements; let d = 0; for (let i = 0; i < 16; i++) { d += Math.abs(e[i] - cmL[i]); cmL[i] = e[i]; } still = d < 2e-4 ? still + 1 : 0; const n = still > 12 && !real ? Math.max(L.ev, 2) : L.ev; if (++mi < n && !V.now) return; mi = 0;
    renderer.setClearColor(black0, 0); if (real) { look(); if (post.on.taa) { const p = eye.projectionMatrix.elements, [x, y] = post.shift; p[8] -= 2 * x / refl.width; p[9] -= 2 * y / refl.height; } U0.flip = true; S.uRct.value = 1; const a = scene.matrixWorldAutoUpdate; renderer.setRenderTarget(raw); renderer.clear(); renderer.render(scene, eye); scene.matrixWorldAutoUpdate = a; U0.flip = false; S.uRct.value = 0; post.plain(raw, refl); renderer.setRenderTarget(null); } else V.ghost.draw(refl); renderer.setClearColor(black0, 1); fu.tRefl.value = refl.texture;
  }
  const size = () => { // 场景内部画多大
    const L = LAD[LV], cap = Math.min(1, Math.sqrt(MAXPX / (W * H * D * D))), k = D * cap * L.q; return [Math.max(16, Math.round(W * k)), Math.max(16, Math.round(H * k))];
  };
  function fit() {
    const [w, h] = size(), L = LAD[LV], ms = S0(LV); post.setSamples(ms); post.setSize(w, h); U.shared.uRes.value.set(w, h); post.use(use(LV)); post.look.uSharp.value = soft ? 0.24 : L.q < 1 || w < W * D - 2 ? 0.46 : L.taa ? 0.32 : 0.22;
    const real = L.mir > 1, q = real ? 0.5 : 0.42, rw = Math.max(8, Math.round(w * q)), rh = Math.max(8, Math.round(h * q)); refl.setSize(rw, rh); raw.setSize(real ? rw : 1, real ? rh : 1); mi = 99;
  }
  const V = { born: key, refl, mirror, renderer, gl, scene, camera, U, floor, spill, fx, jet, splash, env, hi, half, simSize, tier, an, post, gpu, pack: null, lite, start, rich: !weak,
    // 换车：旧车的几何、贴图与渲染目标全部释放
    setCar(k) { const old = this.pack; if (!k.car) buildExt(this, k); this.pack = k; scene.add(k.car.group); floor.userData.u.tFloor.value = k.tFloor; for (const { uniforms: u } of [fx.mat, splash.mesh.material]) { u.tMac.value = k.mac.t; u.uMac0.value = k.mac.o; u.uMac1.value = k.mac.s; } if (this.wing) this.wing.bind(k); if (this.ghost) this.ghost.bind(k); if (old && old !== k) disposeExt(old); return k; },
    get car() { return this.pack.car; }, get sim() { return this.pack.sim; }, get scale() { return LAD[LV].q; }, get level() { return LV; }, get levels() { return LAD.length; }, get fps() { return LAD[LV].fps; },
    setLevel(n) { n = Math.max(0, Math.min(LAD.length - 1, n)); if (n === LV) return false; LV = n; if (W) fit(); return true; },
    resize(w, h, dpr) { if (w === W && h === H && dpr === D) return false; W = w; H = h; D = Math.min(2, dpr); renderer.setPixelRatio(D); renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); fit(); D = dpr; return true; },
    // 焦点跟着眼前要洗的地方走；离得近时背后虚得多，退远了几乎不虚
    focus(d, dt = 1) { const f = post.fo, k = 1 - Math.exp(-dt * 5); f.x += (d - f.x) * k; const n = Math.max(0, Math.min(1, (2.9 - f.x) / 2.0)); f.y += ((0.09 + 0.85 * n * n) - f.y) * k; f.w = 0.35 + f.x * 0.38; },
    // 冲水时水汽慢慢涨起来，停了再慢慢散
    draw(flat, hud, time, hold = false) {
      const r = renderer, dt = Math.min(0.1, Math.max(0, time - tPrev)); tPrev = time; const out = hold ? fmt.main : null;
      if (!flat) {
        const u = jet.u, on = jet.mesh.visible && !u.uFoam.value ? u.uK.value : 0, m = post.fog.uMist.value; fog += ((on ? 1 : 0) - fog) * (1 - Math.exp(-dt * (on ? 0.32 : 0.40))); m.w = 0.13 * fog; if (on) { const p = splash.u.uC.value, k = 1 - Math.exp(-dt * 2); m.x += (p.x - m.x) * k; m.y += (Math.min(1.1, p.y * 0.8 + 0.2) - m.y) * k; m.z += (p.z - m.z) * k; }
        mirror(this.reflK ?? 1); r.setRenderTarget(post.scene); r.clear(); const taa = post.on.taa; if (taa) post.nudge(camera, true); r.render(scene, camera); if (taa) post.nudge(camera, false); if (hold) post.cut = true; rise = hold ? 0 : soft ? 1 : Math.min(1, rise + dt / 0.7); post.look.uIn.value = rise * rise * (3 - 2 * rise); post.run(camera, out, time, this.grip);
      } else { post.cut = true; r.setRenderTarget(out); r.setClearColor(0x0b0b0c, 1); r.clear(); r.setClearColor(black0, 1); }
      hud.render(r); r.setRenderTarget(null);
    },
    // 没有显卡的机器：手上有活时不做抗锯齿，停下来再补上
    rest(on) { if (soft) post.setSamples(on ? Math.min(4, maxS) : 0); },
    // 换画质档时要用的几份着色器先在后台编着，真要降级时不用停下来等
    stash() { return raise(renderer, [[post.spare(LAD.map((_, n) => use(n))), { geo: post.mesh.geometry }]]); },
    // 加载画面刚撤：从黑里亮起来
    rise() { rise = 0; } };
  if (!soft) V.wing = new Wings(V, room, tRoom, floor); V.ghost = new Ghost(V); V.setCar(pk); return V;
}
