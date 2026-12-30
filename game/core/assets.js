import { tally } from './net.js';
import { BufferAttribute, BufferGeometry, Box3, LinearFilter, LinearMipmapLinearFilter, NoColorSpace, RepeatWrapping, Sphere, Texture, Vector3 } from 'three';

// 弱网下偶尔丢一个请求很常见：隔 1 秒、3 秒各再试一次，都不行才算失败
export const retry = async (fn) => { for (let k = 0; ; k++) try { return await fn(); } catch (e) { if (k > 1) throw e; await new Promise((r) => setTimeout(r, k ? 3000 : 1000)); } };
export const loadBin = (url, min = 1000) => tally(retry(async () => { const b = await (await fetch(url)).arrayBuffer(); if (b.byteLength > min) return b; throw new Error('empty ' + url); }));

// 画质够的机器才取大一号的贴图；由 view.js 按档位打开
export const RICH = { on: false };

// 宿主不保证有 TextDecoder
export function utf8(b) { let s = '', i = 0; while (i < b.length) { const c = b[i++]; if (c < 128) s += String.fromCharCode(c); else if (c < 224) s += String.fromCharCode(((c & 31) << 6) | (b[i++] & 63)); else { const d = ((c & 15) << 12) | ((b[i++] & 63) << 6) | (b[i++] & 63); s += String.fromCharCode(d); } } return s; }
// 几何包为了好压缩，每个分量存的是与前一个点的差、高低字节分开放（tools/squeeze.py）；这里解回来，逐位不变
export function undo(b, o, l, c, A) {
  const out = new A(l), n = l / c;
  for (let k = 0; k < c; k++) {
    let v = 0;
    if (A === Uint32Array) for (let i = 0, p = o + k * n * 4, j = k; i < n; i++, p++, j += c) { const z = b[p] | b[p + n] << 8 | b[p + n * 2] << 16 | b[p + n * 3] << 24; v = (v + ((z >>> 1) ^ -(z & 1))) | 0; out[j] = v; }
    else for (let i = 0, p = o + k * n * 2, j = k; i < n; i++, p++, j += c) { const z = b[p] | b[p + n] << 8; v = (v + ((z >>> 1) ^ -(z & 1))) & 65535; out[j] = v; }
  }
  return out;
}
// 自定义几何包：JSON 头 + 类型数组。位置在顶点着色器里按 uOrg/uScl 解码
export function parseGeo(buf) {
  const n = new DataView(buf).getUint32(0, true);
  const bytes = new Uint8Array(buf, 4, n);
  let s = '';
  for (let i = 0; i < n; i += 8192) s += String.fromCharCode.apply(null, bytes.subarray(i, Math.min(n, i + 8192)));
  const h = JSON.parse(s), base = 4 + n, T = [0, Uint16Array, Int16Array, Uint32Array];
  const all = new Uint8Array(buf), arr = (i) => { const [t, o, l, c] = h.buf[i]; return c ? undo(all, base + o, l, c, T[t]) : new T[t](buf, base + o, l); };
  return { h, meshes: h.meshes.map((m) => {
    const out = { name: m.name, group: m.group, mat: m.mat, lo: m.lo, hi: m.hi, org: m.org, scl: m.scl, pos: arr(m.a.p[0]), idx: arr(m.a.i[0]) };
    if (m.a.n) {
      const g = new BufferGeometry();
      g.setAttribute('position', new BufferAttribute(out.pos, 4, true));
      g.setAttribute('normal', new BufferAttribute(arr(m.a.n[0]), 4, true));
      g.setAttribute('uv', new BufferAttribute(arr(m.a.u[0]), 2, true));
      if (m.a.q) g.setAttribute('aQ', new BufferAttribute(arr(m.a.q[0]), 4, true));
      if (m.a.e) g.setAttribute('aE', new BufferAttribute(arr(m.a.e[0]), 2, true));
      g.setIndex(new BufferAttribute(out.idx, 1));
      const b = new Box3(new Vector3(...m.lo), new Vector3(...m.hi));
      g.boundingBox = b; g.boundingSphere = b.getBoundingSphere(new Sphere());
      out.geo = g;
    }
    return out;
  }) };
}

// 图片在后台线程先解好再上传：<img> 要到上传那一刻才在主线程现解，一张大图就让画面停几十毫秒
const OPT = { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' };
// 有的内核不认翻转却不报错：先拿一张上白下黑的两像素图试一次，不对就全用 <img>
const PNG2 = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAACCAAAAAC86un7AAAADElEQVR42mP4z8AAAAMBAQD3A0FDAAAAAElFTkSuQmCC';
let able = null; const canBmp = () => able || (able = (async () => { try { const b = await createImageBitmap(new Blob([Uint8Array.from(atob(PNG2), (c) => c.charCodeAt(0))], { type: 'image/png' }), OPT), c = document.createElement('canvas'); c.width = 1; c.height = 2; const x = c.getContext('2d'); x.drawImage(b, 0, 0); b.close(); const q = x.getImageData(0, 0, 1, 2).data; return q[0] < 60 && q[4] > 200; } catch (e) { return false; } })());
const bitmap = async (url) => { const r = await fetch(url); if (r.status >= 400) throw new Error('tex ' + url); return createImageBitmap(await r.blob(), OPT); };
const tag = (url) => new Promise((res, rej) => { const im = new Image(); im.onload = () => res(im); im.onerror = () => rej(new Error('tex ' + url)); im.src = url; });
const picture = async (url) => { if (await canBmp()) try { return await bitmap(url); } catch (e) { /* 换 <img> 再取一次 */ } return tag(url); };
const dress = (im, { repeat = false, mip = true, aniso = 1 } = {}) => {
  const t = new Texture(im);
  if (typeof im.close === 'function') t.flipY = false; // 已经翻好
  // 解开的图很占内存（一台车近一百兆），传上显卡就放手。丢了画面是整套重取，用不着留底
  t.onUpdate = () => { t.onUpdate = t.source.data = null; im.close?.(); };
  t.colorSpace = NoColorSpace; t.anisotropy = aniso;
  if (repeat) t.wrapS = t.wrapT = RepeatWrapping;
  t.generateMipmaps = mip; t.minFilter = mip ? LinearMipmapLinearFilter : LinearFilter; t.magFilter = LinearFilter;
  t.needsUpdate = true; return t;
};
export const loadTex = async (url, o) => dress(await tally(retry(() => picture(url))), o);
// 和别的图装在同一个文件里的 JPEG
export async function texBytes(b, o) {
  if (await canBmp()) try { return dress(await createImageBitmap(new Blob([b], { type: 'image/jpeg' }), OPT), o); } catch (e) { /* 换 <img> 再解一次 */ }
  let s = ''; for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode.apply(null, b.subarray(i, i + 8192)); return dress(await tag('data:image/jpeg;base64,' + btoa(s)), o);
}

// 判定点包：头部是机位表与车辆尺寸
export function parsePoints(buf) {
  const n = new DataView(buf).getUint32(0, true), h = JSON.parse(utf8(new Uint8Array(buf, 4, n))), base = 4 + n, T = [0, Uint16Array, Int16Array, Uint32Array], A = h.buf.map(([t, o, l]) => new T[t](buf, base + o, l)), c = h.n;
  const P = new Float32Array(c * 3), N = new Float32Array(c * 3), G = new Uint8Array(c), mt = new Uint8Array(c), s = h.scl / 65535;
  for (let i = 0; i < c; i++) { for (let k = 0; k < 3; k++) { P[i * 3 + k] = A[0][i * 4 + k] * s + h.org[k]; N[i * 3 + k] = A[1][i * 4 + k] / 32767; } G[i] = A[0][i * 4 + 3]; mt[i] = A[1][i * 4 + 3]; }
  return { h, n: c, P, N, U: new Uint16Array(A[2]), M: A[3], G, mt };
}
