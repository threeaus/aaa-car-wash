// 老内核没有 DecompressionStream 时用：标准 gzip 解压
const LB = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258], LX = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0], DB = [1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577], DX = [0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13], CO = [16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15];
// 查表：下标是低 15 位，值 = 符号 << 4 | 码长
function table(len) { const n = new Uint16Array(16), at = new Uint16Array(16), T = new Uint16Array(32768); for (const l of len) if (l) n[l]++; let c = 0; for (let i = 1; i < 16; i++) { c = (c + (i > 1 ? n[i - 1] : 0)) << 1; at[i] = c; } for (let s = 0; s < len.length; s++) { const l = len[s]; if (!l) continue; let v = at[l]++, r = 0; for (let i = 0; i < l; i++) { r = (r << 1) | (v & 1); v >>= 1; } for (let k = r; k < 32768; k += 1 << l) T[k] = (s << 4) | l; } return T; }
let FL = null, FD = null;
export function gunzip(b, size) {
  let p = 10; const f = b[3]; if (f & 4) p += 2 + (b[p] | (b[p + 1] << 8)); if (f & 8) while (b[p++]); if (f & 16) while (b[p++]); if (f & 2) p += 2;
  const o = new Uint8Array(size); let w = 0, h = 0, n = 0, last = 0; const need = (k) => { while (n < k) { h |= (b[p++] || 0) << n; n += 8; } }, bits = (k) => { if (!k) return 0; need(k); const v = h & ((1 << k) - 1); h >>>= k; n -= k; return v; }, sym = (T) => { need(15); const e = T[h & 32767]; h >>>= e & 15; n -= e & 15; return e >> 4; };
  while (!last) {
    last = bits(1); const t = bits(2); if (t === 0) { h >>>= n & 7; n -= n & 7; const l = bits(16); bits(16); for (let i = 0; i < l; i++) o[w++] = bits(8); continue; }
    let L, D; if (t === 1) { if (!FL) { const q = new Uint8Array(288).fill(8, 0, 144).fill(9, 144, 256).fill(7, 256, 280).fill(8, 280); FL = table(q); FD = table(new Uint8Array(30).fill(5)); } L = FL; D = FD; }
    else if (t === 2) { const a = bits(5) + 257, d = bits(5) + 1, c = bits(4) + 4, q = new Uint8Array(19); for (let i = 0; i < c; i++) q[CO[i]] = bits(3); const C = table(q), z = new Uint8Array(a + d); for (let i = 0; i < a + d;) { const s = sym(C); if (s < 16) z[i++] = s; else { const v = s === 16 ? z[i - 1] : 0; let r = s === 16 ? 3 + bits(2) : s === 17 ? 3 + bits(3) : 11 + bits(7); while (r--) z[i++] = v; } } L = table(z.subarray(0, a)); D = table(z.subarray(a)); }
    else throw new Error('压缩数据损坏');
    for (;;) { const s = sym(L); if (s < 256) { o[w++] = s; if (w > size) throw new Error('压缩数据损坏'); continue; } if (s === 256) break; const l = LB[s - 257] + bits(LX[s - 257]), e = sym(D), d = DB[e] + bits(DX[e]); if (!(d <= w) || w + l > size) throw new Error('压缩数据损坏'); if (d >= l) o.copyWithin(w, w - d, w - d + l); else for (let i = 0; i < l; i++) o[w + i] = o[w + i - d]; w += l; }
  }
  if (w !== size) throw new Error('压缩数据损坏'); return o.buffer;
}
