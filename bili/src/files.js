// 包内文件：名字带内容指纹，几何包用 gzip 压过，解开后逐字节相同。core/assets.js 要的字节和网址都从这里拿
import FILES from '../build/files.json';
import { gunzip } from './inflate.js';

// FILES[原路径] = [包内路径, 下载字节, 解开后字节]
const entry = (u) => { const f = FILES[u]; if (!f) throw new Error('包内没有 ' + u); return f; };
export const fileOf = (u) => (u.startsWith('data:') ? u : entry(u)[0]);
// 开场进度按字节算
const meter = new Map(); let total = 1, onBytes = null;
const count = (u, n) => { if (!meter.has(u)) return; meter.set(u, Math.max(meter.get(u), n)); if (onBytes) { let s = 0; meter.forEach((v) => { s += v; }); onBytes(Math.min(1, s / total)); } };
export function track(L, fn) { for (const u of L) if (!meter.has(u)) meter.set(u, 0); total = 0; meter.forEach((v, u) => { total += entry(u)[1]; }); onBytes = fn; }
export const untrack = () => { onBytes = null; meter.clear(); };

async function pull(u) {
  const [f, size, raw] = entry(u), r = await fetch(f); if (!r.ok) throw new Error(r.status + ' ' + f); let b;
  if (r.body && r.body.getReader && meter.has(u)) { const rd = r.body.getReader(), L = []; let n = 0; for (;;) { const { done, value } = await rd.read(); if (done) break; L.push(value); n += value.length; count(u, Math.min(size, n)); } b = new Uint8Array(n); let o = 0; for (const c of L) { b.set(c, o); o += c.length; } } else b = new Uint8Array(await r.arrayBuffer());
  if (b.length === raw) { count(u, size); return b; } // 没压过，或服务器已经替我们解开
  if (b[0] !== 0x1f || b[1] !== 0x8b) throw new Error('文件不完整 ' + f); count(u, size);
  if (typeof DecompressionStream === 'function') try { const o = await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); if (o.byteLength === raw) return new Uint8Array(o); } catch (e) { /* 换自带解压 */ }
  return new Uint8Array(gunzip(b, raw));
}
// 开场要用的文件一次全部排队下载，不等前一批解析完。没下成的由取用的一方隔几秒再试
const early = new Map();
export function warm(L) { for (const u of L) if (!early.has(u)) { const p = pull(u); p.catch(() => { if (early.get(u) === p) early.delete(u); }); early.set(u, p); } }
export const take = (u) => { const p = early.get(u); if (p) { early.delete(u); return p; } return pull(u); };
export const blobOf = async (u) => new Blob([await take(u)], { type: /\.png$/.test(u) ? 'image/png' : 'image/jpeg' });
