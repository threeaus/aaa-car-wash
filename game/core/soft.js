import { ClampToEdgeWrapping, Data3DTexture, LinearFilter, RGBAFormat, UnsignedByteType, Vector3 } from 'three';

// 厚沫把门缝、格栅、窗框、后视镜根部都埋住，看到的是裹在整辆车外面的一层圆滑沫面。
// 这层壳是离线算好的（tools/build_shell.py，改过 ext.bin 要重烘）：每 3.6 厘米一格，记着离壳面多远。
// 这里还原成立体贴图：a = 距离（−6…+14 厘米，正数在壳里），rgb = 壳面朝外的方向，由相邻几格的差算出来
const C = 0.036;
const sm = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
export function* shell(buf) {
  const [nx, ny, nz] = new Uint8Array(buf, 0, 3), o = new Float32Array(buf, 4, 3), d = new Uint8Array(buf, 16), X = nx, Y = nx * ny, V = Y * nz, b = new Uint8Array(V), O = new Uint8Array(V * 4).fill(128);
  let t0 = performance.now(); const late = () => { const t = performance.now(); if (t - t0 < 2) return false; t0 = t; return true; };
  for (let i = 0, v = 0; i < V; i++) { v = i % nx ? v + d[i] : d[i]; b[i] = v; O[i * 4 + 3] = b[i]; if ((i & 65535) === 0 && late()) yield; }
  // 量程以外的格子、方向互相抵消的地方（薄片中间）都没有可靠的朝向，留空，由着色器用零件自己的朝向
  for (let z = 1; z < nz - 1; z++) {
    for (let i = z * Y + 1, e = i + Y - 2; i < e; i++) {
      const f = b[i]; if (f === 0 || f === 255) continue;
      const x = b[i - 1] - b[i + 1], y = b[i - X] - b[i + X], w = b[i - Y] - b[i + Y], l = Math.sqrt(x * x + y * y + w * w); if (l < 4) continue;
      const q = 127 / l * sm(0, 30, f) * sm(0, 30, 255 - f) * sm(20, 50, l); O[i * 4] = 128 + x * q; O[i * 4 + 1] = 128 + y * q; O[i * 4 + 2] = 128 + w * q;
    }
    if (late()) yield;
  }
  const t = new Data3DTexture(O, nx, ny, nz); t.format = RGBAFormat; t.type = UnsignedByteType; t.minFilter = t.magFilter = LinearFilter; t.wrapS = t.wrapT = t.wrapR = ClampToEdgeWrapping; t.unpackAlignment = 4; t.needsUpdate = true;
  return { t, o: new Vector3(o[0], o[1], o[2]), s: new Vector3(1 / (nx * C), 1 / (ny * C), 1 / (nz * C)) };
}
