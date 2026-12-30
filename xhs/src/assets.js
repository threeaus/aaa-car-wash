// 小红书版资源层：接口与抖音版 core/assets.js 一致。几何从数据图解码；贴图走包内图片，三通道数据图在显卡上拼回
import { BufferAttribute, BufferGeometry, Box3, LinearFilter, LinearMipmapLinearFilter, NoColorSpace, RepeatWrapping, RGBAFormat, Sphere, Texture, UnsignedByteType, Vector3, WebGLRenderTarget } from 'three';
import { Dec, meshGen, octDec, pointGen, sum32, volGen } from './codec.js';
import { fsMat, fsPass } from '../../game/core/dirt.js';
import { tally } from '../../game/core/net.js';
import TEX from '../build/tex.json';
export { later } from './smooth.js';

// 画质够的机器才给车内的圆边补圆，由 view.js 按档位打开。物品的单件大图装不进 10 MB 的包，一律用合图（见 build.mjs）
export const RICH = { on: false }, texBytes = () => Promise.reject(new Error('没有单件贴图'));
let R = null; export const bindGL = (r) => { R = r; };
export const pacing = { ms: 28, gap: 0 }; // 解码每片最长用时与间隔；进游戏后调小，不抢画面
const imgs = new Map();
// assets/ 里的图可能由平台按需去取：取不到隔一会儿再试，迟迟不答复的也算没取到
const LATER = [400, 1200, 3000], image = (src) => new Promise((res, rej) => { const go = (k) => { const im = new Image(), end = (ok) => { clearTimeout(t); im.onload = im.onerror = null; if (ok) res(im); else if (k < LATER.length) setTimeout(go, LATER[k], k + 1); else rej(new Error('图片加载失败 ' + src)); }, t = setTimeout(end, 20000, false); im.onload = () => end(true); im.onerror = () => end(false); im.src = src; }; go(0); });
const grab = (f) => { const p = imgs.get(f); if (p) { imgs.delete(f); return p; } return image(f); };
export const warm = (L) => { for (const f of L) if (!imgs.has(f)) { const p = image(f); p.catch(() => { if (imgs.get(f) === p) imgs.delete(f); }); imgs.set(f, p); } };

// ---- 数据图 → 字节。先走 2D 画布，校验不过再用显卡读回（个别内核会改动画布像素）
const check = (px) => { const n = (px.length / 4) * 3, b = new Uint8Array(n); for (let i = 0, o = 0; i < px.length; i += 4) { b[o++] = px[i]; b[o++] = px[i + 1]; b[o++] = px[i + 2]; } const u = (i) => (b[i] | (b[i + 1] << 8) | (b[i + 2] << 16) | (b[i + 3] << 24)) >>> 0, len = u(0); return len + 8 <= n && sum32(b, 8, len) === u(4) ? b.subarray(8, 8 + len) : null; };
function viaGL(im) { const gl = R && R.getContext(); if (!gl) return null; const t = gl.createTexture(), f = gl.createFramebuffer(), w = im.naturalWidth, h = im.naturalHeight, px = new Uint8Array(w * h * 4); R.resetState(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px); gl.deleteFramebuffer(f); gl.deleteTexture(t); R.resetState(); return check(px); }
async function bytes(f) {
  const im = await grab(f), c = document.createElement('canvas'), w = c.width = im.naturalWidth, h = c.height = im.naturalHeight; let b = null;
  try { const x = c.getContext('2d'); x.drawImage(im, 0, 0); b = check(x.getImageData(0, 0, w, h).data); } catch (e) { console.warn('[洗车] 画布读取失败', e && e.message); } c.width = c.height = 1; if (!b) b = viaGL(im); if (!b) throw new Error('数据校验失败 ' + f); return b;
}
// ---- 解码排队，一次一件，按片让出主线程
let queue = Promise.resolve(); const drive = (g) => new Promise((res, rej) => { const run = () => { try { const t = performance.now(); let r; do { r = g.next(); if (r.done) { res(r.value); return; } } while (performance.now() - t < pacing.ms); } catch (e) { rej(e); return; } setTimeout(run, pacing.gap); }; run(); });
const enqueue = (f) => { const p = queue.then(f); queue = p.catch(() => {}); return p; };
const text = (b, o, n) => { let s = ''; for (let i = 0; i < n; i += 8192) s += String.fromCharCode.apply(null, b.subarray(o + i, o + Math.min(n, i + 8192))); return JSON.parse(decodeURIComponent(escape(s))); };
function* geo(b, base, e) {
  const { h, s } = e, [pb, , ub] = h.q, PM = (1 << pb) - 1, UM = (1 << ub) - 1, raw = [], meshes = [];
  for (let i = 0; i < h.meshes.length; i++) {
    const m = h.meshes[i], [nt, np, nv, nb, K, hq, he] = m.d, D = yield* meshGen(new Dec(b, base + s[i]), { nt, np, nv, nb, K }), n = nv, P = new Uint16Array(n * 4); raw.push(D);
    for (let v = 0; v < n; v++) { const p = D.vp[v] * 3; for (let k = 0; k < 3; k++) P[v * 4 + k] = Math.round(D.X[p + k] * 65535 / PM); }
    const out = { name: m.name, group: m.group, mat: m.mat, lo: m.lo, hi: m.hi, org: m.org, scl: m.scl, pos: P, idx: n < 65536 ? new Uint16Array(D.I) : D.I }; meshes.push(out); yield;
    if (nb) {
      const N = new Int16Array(n * 4), U = new Uint16Array(n * 2), g = new BufferGeometry(); for (let v = 0; v < n; v++) { for (let k = 0; k < 3; k++) N[v * 4 + k] = Math.round(D.F[v * 3 + k] * 32767); U[v * 2] = Math.round(D.U[v * 2] * 65535 / UM); U[v * 2 + 1] = Math.round(D.U[v * 2 + 1] * 65535 / UM); }
      g.setAttribute('position', new BufferAttribute(P, 4, true)); g.setAttribute('normal', new BufferAttribute(N, 4, true)); g.setAttribute('uv', new BufferAttribute(U, 2, true));
      const part = (o, c) => { const A = new Int16Array(n * c); for (let v = 0; v < n; v++) for (let k = 0; k < c; k++) A[v * c + k] = Math.max(-32767, Math.min(32767, D.Q[v * K + o + k] * 16)); return A; };
      if (hq) g.setAttribute('aQ', new BufferAttribute(part(0, 4), 4, true)); if (he) g.setAttribute('aE', new BufferAttribute(part(hq ? 4 : 0, 2), 2, true)); g.setIndex(new BufferAttribute(out.idx, 1));
      const x = new Box3(new Vector3(...m.lo), new Vector3(...m.hi)); g.boundingBox = x; g.boundingSphere = x.getBoundingSphere(new Sphere()); out.geo = g; yield;
    }
  }
  return { v: { h, meshes }, raw: raw.filter((d) => d.N.length), PM, UM };
}
function* points(b, base, e, src) {
  const { h, s } = e, n = h.n, D = yield* pointGen(new Dec(b, base + s[0]), n), P = new Float32Array(n * 3), N = new Float32Array(n * 3), U = new Uint16Array(n * 2); let L = 0, base0 = 0;
  for (let i = 0; i < n; i++) { while (D.T[i] - base0 >= src.raw[L].I.length / 3) { base0 += src.raw[L].I.length / 3; L++; } const m = src.raw[L], t = (D.T[i] - base0) * 3, a = m.I[t], c = m.I[t + 1], d = m.I[t + 2], v = D.B[i * 2] / 31, w = D.B[i * 2 + 1] / 31, u = 1 - v - w; let l = 0; for (let k = 0; k < 3; k++) { P[i * 3 + k] = h.org[k] + (m.X[m.vp[a] * 3 + k] * u + m.X[m.vp[c] * 3 + k] * v + m.X[m.vp[d] * 3 + k] * w) / src.PM * h.scl; const q = N[i * 3 + k] = m.F[a * 3 + k] * u + m.F[c * 3 + k] * v + m.F[d * 3 + k] * w; l += q * q; } l = 1 / Math.sqrt(l || 1); for (let k = 0; k < 3; k++) N[i * 3 + k] *= l; for (let k = 0; k < 2; k++) U[i * 2 + k] = Math.round((m.U[a * 2 + k] * u + m.U[c * 2 + k] * v + m.U[d * 2 + k] * w) * 65535 / src.UM); }
  return { h, n, P, N, U, M: D.M, G: D.G, mt: D.mt };
}
// 厚沫外壳：还原成和 soft.bin 一样的字节
function* volume(b, base, { h: { n: [nx, ny, nz], o }, s }) { const v = yield* volGen(new Dec(b, base + s[0]), nx, ny, nz), r = new ArrayBuffer(16 + v.length), d = new Uint8Array(r); d[0] = nx; d[1] = ny; d[2] = nz; new Float32Array(r, 4, 3).set(o); for (let i = 0; i < v.length; i++) d[16 + i] = v[i] - (i % nx ? v[i - 1] : 0); return r; }
const packs = new Map(), FROM = { probe: 'ext', wprobe: 'wheel', iprobe: 'int' };
export const raw = (name) => bytes(`data/${name}.png`).then((b) => { const n = (b[0] | (b[1] << 8) | (b[2] << 16) | (b[3] << 24)) >>> 0; return { b, base: 4 + n, H: text(b, 4, n) }; });
const unpack = (name) => raw(name).then(({ b, base, H }) => enqueue(() => drive((function* () { const O = {}, G = {}; for (const k in H) { if (FROM[k]) O[k] = yield* points(b, base, H[k], G[FROM[k]]); else if (k === 'soft') O[k] = yield* volume(b, base, H[k]); else if (k === 'plit') O[k] = Uint8Array.from(JSON.stringify(H[k].h), (c) => c.charCodeAt(0)).buffer; else { G[k] = yield* geo(b, base, H[k]); O[k] = G[k].v; } } return O; })())));
// 路径 → [数据图, 条目]
const WHERE = (u) => { const f = u.split('/').pop(), c = u.startsWith('sport') || u === 'bits/assets/sport.bin' ? 'sport' : u.startsWith('suv') || u === 'bits/assets/suv.bin' ? 'suv' : 'sedan'; if (f === 'room.bin') return ['room', 'room']; const e = { 'ext.bin': 'ext', 'px.bin': 'px', 'wheel.bin': 'wheel', 'probe.bin': 'probe', 'wprobe.bin': 'wprobe', 'soft.bin': 'soft' }[f]; if (e) return [c + '_ext', e]; const i = { 'int.bin': 'int', 'ipx.bin': 'ipx', 'iprobe.bin': 'iprobe', 'plit.json': 'plit' }[f]; return i ? [c + '_int', i] : [c + '_bits', 'bits']; };
export function loadBin(u) { const [p, k] = WHERE(u); let e = packs.get(p); if (!e) { e = { p: unpack(p), t: 0 }; packs.set(p, e); const drop = () => { if (packs.get(p) === e) packs.delete(p); }; e.p.then(() => setTimeout(drop, 0), drop); } return tally(e.p.then((o) => o[k])); }
export const parseGeo = (g) => g, parsePoints = (p) => p;
export function utf8(b) { let s = ''; for (let i = 0; i < b.length; i++) s += String.fromCharCode(b[i]); return s; }

// ---- 贴图
const set = (t, { repeat = false, mip = true, aniso = 1 }) => { t.colorSpace = NoColorSpace; t.anisotropy = aniso; if (repeat) t.wrapS = t.wrapT = RepeatWrapping; t.generateMipmaps = mip; t.minFilter = mip ? LinearMipmapLinearFilter : LinearFilter; t.magFilter = LinearFilter; return t; };
let mS = null, mH = null;
function compose(im, mode, k, o) { // s：上下叠放的三张灰度 → RGB；n：高度 → 法线 + 高度
  const W = im.naturalWidth, H = mode === 's' ? im.naturalHeight / 3 : im.naturalHeight, src = set(new Texture(im), { mip: false }); src.flipY = false; src.needsUpdate = true;
  const rt = new WebGLRenderTarget(W, H, { type: UnsignedByteType, format: RGBAFormat, depthBuffer: false }); set(rt.texture, o);
  if (!mS) { mS = fsMat('uniform sampler2D t;uniform int H;void main(){ivec2 p=ivec2(gl_FragCoord.xy);p.y=H-1-p.y;o=vec4(texelFetch(t,p,0).g,texelFetch(t,p+ivec2(0,H),0).g,texelFetch(t,p+ivec2(0,2*H),0).g,1.);}', { t: { value: null }, H: { value: 0 } }); mH = fsMat('uniform sampler2D t;uniform int H;uniform float k;float h(ivec2 p){ivec2 s=textureSize(t,0);return texelFetch(t,(p+s)%s,0).g*255.;}void main(){ivec2 p=ivec2(gl_FragCoord.xy);p.y=H-1-p.y;vec2 d=k*.5*vec2(h(p+ivec2(1,0))-h(p-ivec2(1,0)),h(p+ivec2(0,1))-h(p-ivec2(0,1)));o=vec4(vec2(-d.x,d.y)/sqrt(1.+dot(d,d))*.5+.5,h(p)/255.,1.);}', { t: { value: null }, H: { value: 0 }, k: { value: 1 } }); }
  const m = mode === 's' ? mS : mH; m.uniforms.t.value = src; m.uniforms.H.value = H; if (k) m.uniforms.k.value = k; fsPass(R, m, rt); m.uniforms.t.value = null; src.dispose(); rt.texture.dispose = () => rt.dispose(); return rt.texture;
}
export const fileOf = (u) => TEX[u][0];
export const loadTex = (u, o = {}) => { const [f, mode, k] = TEX[u]; return tally(grab(f)).then((im) => { if (mode === 's' || mode === 'n') return compose(im, mode, k, o); const t = set(new Texture(im), o); t.needsUpdate = true; return t; }); };
