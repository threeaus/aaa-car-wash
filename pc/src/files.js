// 包内文件。每件素材在哪个分包、叫什么、原来多大，打包时写进 build/files.json；几何包用 gzip 压过，解开后逐字节相同
import META from '../build/files.json';
import { gunzip } from './inflate.js';

const { packs: PACKS, files: FILES } = META; // packs[名字] = 字节数；files[原路径] = [分包, 包内路径, 压后字节, 解开后字节]
const entry = (u) => { const f = FILES[u]; if (!f) throw new Error('包内没有 ' + u); return f; }, nap = (ms) => new Promise((r) => setTimeout(r, ms));
let fs = null; const disk = () => fs || (fs = dy.getFileSystemManager());

// ---- 分包：要用到再取，没取成隔一会儿再试
const got = new Map(), done = {}; let meter = null;
const tell = () => { if (meter) { let a = 0, b = 0; for (const p of meter.L) { a += PACKS[p] * (done[p] || 0); b += PACKS[p]; } meter.fn(b ? a / b : 1); } };
export function track(L, fn) { meter = { L: L.filter((p) => p in PACKS), fn }; tell(); }
export const untrack = () => { meter = null; };
const fetchPack = (name) => new Promise((ok, no) => {
  let over = false; const end = (e) => { if (over) return; over = true; if (e) no(e); else { done[name] = 1; tell(); ok(); } }, step = (e) => { const p = Math.min(0.99, (Number(e && e.progress) || 0) / 100); if (p > (done[name] || 0)) { done[name] = p; tell(); } };
  const t = dy.loadSubpackage({ name, success: () => end(), fail: (e) => end(new Error('分包 ' + name + ' ' + (e && e.errMsg || ''))) }); if (t && t.onProgressUpdate) t.onProgressUpdate(step); if (t && typeof t.then === 'function') t.then(() => end(), (e) => end(e instanceof Error ? e : new Error('分包 ' + name)));
});
export function pack(name) {
  if (!(name in PACKS)) return Promise.resolve(); let p = got.get(name); if (p) return p;
  p = (async () => { for (let k = 0; ; k++) try { return await fetchPack(name); } catch (e) { if (k > 1) throw e; await nap(k ? 3000 : 1000); } })(); got.set(name, p); p.catch(() => { got.delete(name); }); return p;
}

const read = (path) => new Promise((ok, no) => disk().readFile({ filePath: path, success: (r) => ok(r.data), fail: (e) => no(new Error(path + ' ' + (e && e.errMsg || '读不到'))) }));
async function pull(u) {
  const [p, f, size, raw] = entry(u); if (p) await pack(p); const d = await read(f), b = d instanceof ArrayBuffer ? new Uint8Array(d) : new Uint8Array(d.buffer, d.byteOffset, d.byteLength); if (b.length === raw && size === raw) return b;
  if (b[0] !== 0x1f || b[1] !== 0x8b) { if (b.length === raw) return b; throw new Error('文件不完整 ' + f); }
  if (typeof DecompressionStream === 'function') try { const o = await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); if (o.byteLength === raw) return new Uint8Array(o); } catch (e) { /* 换自带解压 */ }
  return new Uint8Array(gunzip(b, raw));
}
// 开场要用的先一起取，不等前一批解析完
const early = new Map();
export function warm(L) { for (const u of L) if (!early.has(u)) { const p = pull(u); p.catch(() => { if (early.get(u) === p) early.delete(u); }); early.set(u, p); } }
export const take = (u) => { const p = early.get(u); if (p) { early.delete(u); return p; } return pull(u); };
export const has = (u) => u in FILES;
export const pathOf = (u) => entry(u)[1];
// 字节要自成一段：几何包按偏移直接当类型数组用
export const bytes = async (u) => { const b = await take(u); return b.byteOffset || b.byteLength !== b.buffer.byteLength ? b.slice().buffer : b.buffer; };
export const blobOf = async (u) => new Blob([await take(u)], { type: /\.png$/.test(u) ? 'image/png' : /\.webp$/.test(u) ? 'image/webp' : 'image/jpeg' });
