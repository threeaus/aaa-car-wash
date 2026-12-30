// 编码器：与 codec.js 的 Dec 对称
export class Enc {
  constructor() { this.o = []; this.low = 0; this.r = 0xffffffff; this.cache = 0; this.n = 1; this.enc = true; this.buf = new Uint8Array(1 << 16); this.len = 0; }
  put(b) { if (this.len === this.buf.length) { const q = new Uint8Array(this.len * 2); q.set(this.buf); this.buf = q; } this.buf[this.len++] = b; }
  shift() { if (this.low < 0xff000000 || this.low > 0xffffffff) { const c = this.low > 0xffffffff ? 1 : 0; let t = this.cache; do { this.put((t + c) & 255); t = 255; } while (--this.n); this.cache = Math.floor(this.low / 0x1000000) & 255; } this.n++; this.low = (this.low % 0x1000000) * 256; }
  bit(m, i, x) { const s = m.a, f = m.b, p = (s[i] + f[i]) >>> 5, bound = (this.r >>> 12) * p; if (!x) { this.r = bound; s[i] += (65535 - s[i]) >> 4; f[i] += (65535 - f[i]) >> 7; } else { this.low += bound; this.r = (this.r - bound) >>> 0; s[i] -= s[i] >> 4; f[i] -= f[i] >> 7; } while (this.r < 0x1000000) { this.r = (this.r << 8) >>> 0; this.shift(); } return x ? 1 : 0; }
  raw(n, v) { for (let k = n - 1; k >= 0; k--) { this.r >>>= 1; if ((v >>> k) & 1) this.low += this.r; if (this.r < 0x1000000) { this.r = (this.r << 8) >>> 0; this.shift(); } } return v; }
  end() { for (let i = 0; i < 5; i++) this.shift(); return this.buf.slice(0, this.len); }
}
