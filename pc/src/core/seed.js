import { BufferAttribute, BufferGeometry, Camera, Color, HalfFloatType, InstancedMesh, LinearSRGBColorSpace, Mesh, SRGBColorSpace, WebGLRenderTarget } from 'three';

// 一份着色器要编几十到几百毫秒，编完头一次拿它画，显卡还要按“顶点格式 + 画到哪 + 怎么混合”再配一套状态。
// 用到哪份才交哪份，就得一份份干等，头一次打开白白多等好几秒。这里趁下载素材先一次全交出去（几份能同时编），
// 谁编好了就拿它画一个点把状态也配好，素材一到就能开场。
// 交过的一直留着：换车、进车会销毁旧材质，没有它占着位子，编好的程序也跟着被删，下次又得重编
const beds = new WeakMap(), cam = new Camera(), BG = new Color(), nap = (ms) => new Promise((k) => setTimeout(k, ms));
// 顶点格式和几何包一致的小三角；q 轮子与内饰另有的一路
export const tri = (q, e) => { const g = new BufferGeometry(), at = (k, a, n) => g.setAttribute(k, new BufferAttribute(a, n, true)); at('position', new Uint16Array(12), 4); at('normal', new Int16Array(12), 4); at('uv', new Uint16Array(6), 2); if (q) at('aQ', new Int16Array(12), 4); if (e) at('aE', new Uint16Array(6), 2); g.setIndex(new BufferAttribute(new Uint16Array(3), 1)); return g; };
// mats 可以是材质，也可以是现成的网格；返回网格
export function sow(r, mats, { geo = null, inst = false, srgb = false } = {}) {
  let B = beds.get(r); if (!B) beds.set(r, (B = [])); if (srgb) r.outputColorSpace = SRGBColorSpace;
  const L = mats.map((m) => (m.isMesh ? m : inst ? new InstancedMesh(geo || new BufferGeometry(), m, 1) : new Mesh(geo || new BufferGeometry(), m)));
  for (const q of L) { q.srgb = srgb; r.compile(q, cam); B.push(q); } if (srgb) r.outputColorSpace = LinearSRGBColorSpace; return L;
}
export const isRipe = (r, L) => L.every((q) => { const p = r.properties.get(q.material || q).currentProgram; return !p || p.isReady(); });
// 没给贴图的槽位先填空贴图，不然二维和立方贴图挤在同一个槽位上，这一笔会被驱动拒绝
function stuff(r, m) { const p = r.properties.get(m).currentProgram; if (!p || !m.isShaderMaterial) return; for (const u of p.getUniforms().seq) if ((u.type === 0x8b5e || u.type === 0x8b5f || u.type === 0x8b60) && !(u.id in m.uniforms)) m.uniforms[u.id] = { value: null }; }
// 场景画布和倒影各是一种格式：预热时各往一张同格式的小图上画一个点，正画着的画面一点不碰。由 view.js 建
export const fmt = { main: null, refl: null };
// 画一个点。t 为空就把场景要用的格式都过一遍
export function dot(r, q, t = null) {
  if (!t) { dot(r, q, fmt.main); if (fmt.refl) dot(r, q, fmt.refl); return; }
  const o = r.getRenderTarget(), v = q.visible, c = q.frustumCulled, g = q.geometry, n = g.instanceCount; if (n === 0) g.instanceCount = 1; /* 粒子还一颗没有时，这一笔会被整个跳过 */ stuff(r, q.material); q.visible = true; q.frustumCulled = false; if (q.srgb) r.outputColorSpace = SRGBColorSpace;
  r.setRenderTarget(t); r.render(q, cam); r.setRenderTarget(o); if (q.srgb) { r.outputColorSpace = LinearSRGBColorSpace; r.setClearColor(r.getClearColor(BG), r.getClearAlpha()); } q.visible = v; q.frustumCulled = c; if (n === 0) g.instanceCount = 0;
}
export const pixel = (hdr) => new WebGLRenderTarget(1, 1, hdr ? { type: HalfFloatType } : {});
// 等下一帧画完；页面在后台、没有帧可等时，靠定时器往下走
export const beat = () => new Promise((k) => { requestAnimationFrame(() => setTimeout(k, 0)); setTimeout(k, 50); });
// 一次全交出去会把手机的核全占住，正洗着的画面跟着掉帧：开场以后要的一帧只交一份，最多三份同时在编；有人在等（rush）就一次交完。交过的网格记进 out
export async function raise(r, lots, ms = 8000, tell = () => {}, out = [], rush = () => false) {
  const gl = r.getContext(), t = performance.now(), Q = lots.flatMap(([m, o]) => m.map((q) => [q, o])), on = []; let k = 0;
  const reap = () => { for (let i = on.length - 1; i >= 0; i--) if (isRipe(r, [on[i]])) { on.splice(i, 1); tell(++k / Q.length); } };
  for (const [m, o] of Q) { while (on.length > 2 && !rush() && performance.now() - t < ms) { await nap(16); reap(); } if (gl.isContextLost()) return; const [q] = sow(r, [m], o); on.push(q); out.push(q); if (!rush()) await beat(); reap(); }
  while (on.length && performance.now() - t < ms) { await nap(16); reap(); }
}
// 交出去的活显卡干完没有；问不了就当干完了
let last = null;
export function fence(r) {
  const gl = r.getContext(), f = typeof gl.fenceSync === 'function' ? gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0) : null; if (!f) return () => true; gl.flush(); let ok = false;
  return (last = () => { if (!ok && gl.clientWaitSync(f, 0, 0) !== gl.TIMEOUT_EXPIRED) { ok = true; gl.deleteSync(f); } return ok; });
}
// 最近一件重活干完没有。读回显卡数据要排在它后面，没干完就去读，画面会跟着停住
export const calm = () => !last || last();
// 预演：jobs = [[等哪几份编好, 做什么], …]。谁先好做谁，不占死主线程。驱动要是一直不答复，到点照常往下走
export async function rehearse(r, jobs, ms = 9000) {
  const t = performance.now(); let k = 0;
  while (jobs.length) {
    const late = performance.now() - t > ms, i = jobs.findIndex(([m]) => late || isRipe(r, m)); if (i < 0) { await nap(8); continue; } jobs.splice(i, 1)[0][1](); if (++k % 4 === 0) await nap(0);
  }
}
// 头一帧交出去以后，等它真画出来再揭开封面，免得露出黑屏；驱动不答复就到点放行
export const landed = (r, ms = 3000) => new Promise((ok) => {
  const done = fence(r), t = performance.now(), look = () => { if (!done() && performance.now() - t < ms) setTimeout(look, 16); else ok(); }; setTimeout(look, 0);
});
