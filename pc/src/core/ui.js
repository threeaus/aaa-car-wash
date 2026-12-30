import { AddEquation, BufferAttribute, BufferGeometry, Camera, CanvasTexture, CustomBlending, DynamicDrawUsage, GLSL3, LinearFilter, Mesh, NoColorSpace, OneFactor, OneMinusSrcAlphaFactor, Scene, ShaderMaterial, Vector2, Vector3 } from 'three';
import { ROOM } from './glsl.js';
import { net } from './net.js';
import { sheet2d } from '../platform.js';

// 界面整层只有一个网格：每帧把要画的方片重排一遍，圆角、描边、圆弧、柔光、渐暗都在着色器里按实际像素现算，字从一张图里取。
// 什么都能连着动，线条在多大的屏上都是锐的，也不用整张画布重画重传
export const C = [0.957, 0.945, 0.925], AM = [1, 0.773, 0.541], INK = [0.078, 0.075, 0.071], NIGHT = [0.043, 0.043, 0.047];
const BLACK = [0, 0, 0], WHITE = [1, 1, 1], LAMP = [1, 0.913, 0.812], TAU = Math.PI * 2, MAX = 320;
export const mix = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
export const sat = (v) => Math.max(0, Math.min(1, v)), ease = (u) => 1 - (1 - sat(u)) ** 4, glide = (u) => { u = sat(u); return u * u * (3 - 2 * u); };
// 灯管起辉：闪两下才稳住。t 从通电算起，返回亮几成
export const strike = (t) => (t < 0 ? 0 : t < 0.05 ? 0.75 : t < 0.12 ? 0.10 : t < 0.16 ? 0.9 : t < 0.25 ? 0.32 : Math.min(1, 0.8 + (t - 0.25) * 1.6));
// 界面上会出现的字，按字号分好：开场一次写进字图，洗到一半不再停下来传图。字库也按这张表裁（tools/make_font.py）
const WORDS = { 42: '569', 21: '高压冲洗轮毂喷除铁锈粉刷净雪花泡沫手套擦干车身胎抹油收拾杂物吸尘铲泥浆', 18: '洗下一辆继续车这再次沉浸重新加载观赏', 17: '普通洗精至尊', 15: '长按', 14.5: '自动洗停止车库观赏重新', 13: '约分钟SA+' };

export function safeBox(w, h, snap, scene) {
  const s = snap && snap.safeArea;
  if (!s) return { l: 56 * w / 390, t: Math.min(196, h * 0.13), r: w * (scene === 'detail' ? 0.94 : 0.80), b: h * (scene === 'detail' ? 0.90 : 0.75) };
  const box = { l: Math.max(0, s.left), t: Math.max(0, s.top), r: Math.min(w, s.right), b: Math.min(h, s.bottom) };
  // 避让区只裁掉贴边占位，保住中央最大矩形
  for (const a of snap.avoidAreas || []) { const L = Math.max(box.l, a.left), R = Math.min(box.r, a.right), T = Math.max(box.t, a.top), B = Math.min(box.b, a.bottom); if (L >= R || T >= B) continue;
    const c = [{ ...box, r: L }, { ...box, l: R }, { ...box, b: T }, { ...box, t: B }].filter((q) => q.r > q.l && q.b > q.t).sort((p, q) => (q.r - q.l) * (q.b - q.t) - (p.r - p.l) * (p.b - p.t)); if (c[0]) Object.assign(box, c[0]); }
  return box;
}
const RAY = new Vector3();
// 工序名那一块背后有几成是前墙的亮窗。cb：镜头在车厢里时传入车厢尺寸，被仪表台或车顶挡住的不算
export function glare(cam, b, w, h, cb) {
  const c = cam.position; let n = 0; for (let i = 0; i < 6; i++) { RAY.set((b.l + 10 + (i % 3) * 85) / w * 2 - 1, 1 - (b.t + (i > 2 ? 42 : 4)) / h * 2, 0.5).unproject(cam).sub(c); const k = (ROOM.z1 - c.z) / RAY.z, x = c.x + RAY.x * k; if (cb) { const y = c.y + RAY.y * (-cb.firewall_y - 0.1 - c.z) / RAY.z; if (y < cb.belt_z + 0.02 || y > cb.roof_in_z) continue; } if (RAY.z > 1e-4 && Math.abs(x) < 3.06 && c.y + RAY.y * k < 3.02) n++; }
  return n / 6;
}

// ---- 一种材质画全部。position.z 是画法：0 字与图形 1 圆角矩形 2 圆弧 3 渐暗 4 照片
const material = (tA) => new ShaderMaterial({
  glslVersion: GLSL3, transparent: true, depthTest: false, depthWrite: false, toneMapped: false, blending: CustomBlending, blendEquation: AddEquation, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor,
  uniforms: { tA: { value: tA }, tP: { value: null }, tQ: { value: null }, uS: { value: new Vector2(2 / 390, -2 / 844) }, uPx: { value: 1.5 } },
  vertexShader: `in vec4 aA, aC; in vec2 aB; uniform vec2 uS; out vec2 vL; out vec4 vA, vC; out vec3 vB;
void main() { vL = uv; vA = aA; vB = vec3(aB, position.z); vC = aC; gl_Position = vec4(position.xy * uS + vec2(-1., 1.), 0., 1.); }`,
  fragmentShader: `precision highp float; uniform sampler2D tA, tP, tQ; uniform float uPx; in vec2 vL; in vec4 vA, vC; in vec3 vB; out vec4 oC;
void main() {
  float a = 0., d; vec3 c = vC.rgb; bool haze = false;
  if (vB.z < .5) a = textureLod(tA, vL, 0.).a;
  else if (vB.z < 1.5) { // 半宽 半高 圆角 描边宽；vB.x 柔边：正的是虚化的影，负的是灯光往外散
    vec2 q = abs(vL) - vA.xy + vA.z; d = length(max(q, 0.)) + min(max(q.x, q.y), 0.) - vA.z;
    if (vB.x > 0.) { a = clamp(.5 - d / (2. * vB.x), 0., 1.); a *= a * (3. - 2. * a); haze = true; }
    else if (vB.x < 0.) { a = 1. - clamp(d / -vB.x, 0., 1.); a *= a * a; haze = true; }
    else { if (vA.w > 0.) d = abs(d + vA.w * .5) - vA.w * .5; a = clamp(.5 - d * uPx, 0., 1.); }
  } else if (vB.z < 2.5) { // 半径 半线宽 半张角的正弦余弦；弧的正中朝上
    vec2 p = vec2(abs(vL.x), vL.y); d = (vA.w * p.x > vA.z * p.y ? length(p - vA.zw * vA.x) : abs(length(p) - vA.x)) - vA.y; a = clamp(.5 - d * uPx, 0., 1.);
  } else if (vB.z < 3.5) { a = vL.y * vL.y * (3. - 2. * vL.y); haze = true; }
  else { c *= mix(textureLod(tP, vL, 0.).rgb * vA.y, textureLod(tQ, vL, 0.).rgb * vA.z, vA.x); a = 1.; }
  a *= vC.a;
  if (haze) a = max(0., a + (fract(52.98292 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) - .5) * .008 * step(.002, a)); // 大片的渐变撒一点噪，不出一道道色阶
  oC = vec4(c * a, a * vB.y);
}` });
function sheet(n, m) {
  const g = new BufferGeometry(), q = {}, at = (k, s) => { const a = q[k] = new BufferAttribute(new Float32Array(n * 4 * s), s); a.setUsage(DynamicDrawUsage); g.setAttribute(k, a); }; at('position', 3); at('uv', 2); at('aA', 4); at('aB', 2); at('aC', 4);
  const I = new Uint16Array(n * 6); for (let i = 0; i < n; i++) I.set([0, 2, 1, 1, 2, 3].map((k) => i * 4 + k), i * 6); g.setIndex(new BufferAttribute(I, 1)); const mesh = new Mesh(g, m); mesh.frustumCulled = false; return { mesh, g, q };
}
export const hudSeed = () => [sheet(1, material(null)).mesh];

// ---- 画进字图的几样图形
// 车侧线，按真实尺寸（厘米，y 向上；第三个数是 1 的点留尖角），三款车同一比例
const SIDE = {
  sedan: { len: 540, w: [[91.6, 37, 37], [420, 37, 37]], p: [[8, 24], [2, 42], [5, 62], [13, 86, 1], [60, 99], [118, 106], [166, 111, 1], [216, 136], [262, 149], [312, 152], [362, 150], [410, 140], [455, 118, 1], [490, 107], [527, 101, 1], [534, 78], [539, 48], [530, 28]], g: [[[224, 103, 1], [232, 120, 1], [256, 133], [290, 139], [322, 138], [358, 130], [391, 104, 1]]] },
  sport: { len: 453, w: [[107.6, 34.6, 35], [374.6, 34.6, 35]], p: [[10, 20], [2, 40], [6, 51, 1], [45, 68], [92, 80], [116, 84, 1], [166, 105], [212, 119], [240, 121], [290, 115], [332, 103], [385, 94], [444, 82, 1], [449, 60], [452, 40], [438, 18]], g: [[[184, 81, 1], [189, 93, 1], [212, 106], [244, 110], [280, 106], [312, 97, 1], [262, 87]]] },
  suv: { len: 494, w: [[96, 42, 42.5], [385, 42, 42.5]], p: [[12, 34], [1, 44, 1], [1, 64, 1], [21, 68, 1], [22, 110, 1], [32, 116, 1], [90, 121], [146, 126, 1], [194, 192, 1], [202, 197, 1], [442, 197, 1], [449, 190, 1], [452, 66, 1], [474, 62, 1], [474, 40, 1], [446, 36]], g: [[[191, 137, 1], [191, 148, 1], [209, 181, 1], [257, 181, 1], [257, 137, 1]], [[277, 137, 1], [277, 181, 1], [348, 181, 1], [348, 137, 1]], [[368, 137, 1], [368, 181, 1], [438, 181, 1], [438, 137, 1]], [[458, 78, 1], [458, 144, 1], [486, 144, 1], [486, 78, 1]]] },
};
export const ICON = { w: 88, h: 38, k: 84 / 540 };
function spline(x, P, close) {
  const n = P.length, g = (i) => (close ? P[(i + n) % n] : P[Math.max(0, Math.min(n - 1, i))]); x.beginPath(); x.moveTo(P[0][0], P[0][1]);
  for (let i = 0; i < (close ? n : n - 1); i++) { const a = g(i - 1), b = g(i), c = g(i + 1), e = g(i + 2), s = b[2] ? [(c[0] - b[0]) / 3, (c[1] - b[1]) / 3] : [(c[0] - a[0]) / 6, (c[1] - a[1]) / 6], t = c[2] ? [(c[0] - b[0]) / 3, (c[1] - b[1]) / 3] : [(e[0] - b[0]) / 6, (e[1] - b[1]) / 6]; x.bezierCurveTo(b[0] + s[0], b[1] + s[1], c[0] - t[0], c[1] - t[1], c[0], c[1]); } if (close) x.closePath(); x.stroke();
}
const sideArt = (D) => (x) => { // 车轮着地的那条线在格子底边往上 2 像素
  const k = ICON.k, q = 1.4 / k; x.translate(-D.len * k / 2, ICON.h / 2 - 2); x.scale(k, -k); x.lineJoin = x.lineCap = 'round'; x.lineWidth = q; spline(x, D.p); x.lineWidth = q * 0.8; for (const g of D.g) spline(x, g, true);
  for (const [a, b, r] of D.w) for (const [R, w] of [[r - q / 2, q], [r * 0.42, q * 0.8]]) { x.lineWidth = w; x.beginPath(); x.arc(a, b, R, 0, 7); x.stroke(); }
};
const starArt = (x) => { x.scale(32, 32); const r = x.createRadialGradient(0, 0, 0, 0, 0, 0.5); r.addColorStop(0, 'rgba(255,255,255,.95)'); r.addColorStop(0.25, 'rgba(255,255,255,.35)'); r.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = r; x.fillRect(-1, -1, 2, 2); for (const [L, W] of [[1, 0.045], [0.42, 0.035]]) { for (let k = 0; k < 4; k++) { const s = x.createLinearGradient(0, 0, L, 0); s.addColorStop(0, '#fff'); s.addColorStop(0.4, 'rgba(255,255,255,.75)'); s.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = s; x.beginPath(); x.moveTo(0, -W); x.quadraticCurveTo(L * 0.25, -W * 0.25, L, 0); x.quadraticCurveTo(L * 0.25, W * 0.25, 0, W); x.fill(); x.rotate(Math.PI / 2); } x.rotate(Math.PI / 4); } };
// 评级的灯管字：骨架和天花板那片灯一样是六边形，折角都是 120°。每段 [x0, y0, x1, y1]，y 向下，字高 -1 到 LETTER
const V = 0.74, LETTER = 1 + 2 * V, H3 = 0.866, TUBE_S = [[H3, -0.5, 0, -1], [0, -1, -H3, -0.5], [-H3, -0.5, -H3, -0.5 + V], [-H3, -0.5 + V, 0, V], [0, V, H3, 0.5 + V], [H3, 0.5 + V, H3, 0.5 + 2 * V], [H3, 0.5 + 2 * V, 0, LETTER], [0, LETTER, -H3, 0.5 + 2 * V]];
const TUBE_A = [[-H3, LETTER, -H3, 0.98], [-H3, 0.98, -H3, -0.5], [-H3, -0.5, 0, -1], [0, -1, H3, -0.5], [H3, -0.5, H3, 0.98], [H3, 0.98, H3, LETTER], [-H3, 0.98, H3, 0.98]];
export const TUBES = [{ L: TUBE_S, dx: 0 }, { L: [...TUBE_A, [1.34, -0.55, 2.14, -0.55], [1.74, -0.95, 1.74, -0.15]], dx: -0.55 }, { L: TUBE_A, dx: 0 }];

export class Hud {
  // lo：字图至少按几倍像素写。入门机的画质档会来回变，一开始就按高的写好，免得洗到一半重写
  constructor(r, lo = 1, font = 'sans-serif') {
    this.r = r; this.lo = lo; this.px = r.getPixelRatio(); this.S = 0; this.font = font; this.w = 390; this.h = 844; this.box = { l: 20, t: 100, r: 370, b: 760 }; this.hits = []; this.down = null; this.n = 0; this.f = 0; this.dt = 0; this.E = new Map(); this.st = []; this.m = { x: 0, y: 0, s: 1, a: 1 };
    this.c = sheet2d(8, 8); this.c.width = this.cw = r.big ? 2048 : 1024; this.c.height = this.ch = this.cw / 2; this.top = r.big ? 3.6 : 2; this.x = this.c.getContext('2d'); const t = this.t = new CanvasTexture(this.c); t.colorSpace = NoColorSpace; t.flipY = false; t.premultiplyAlpha = false; t.minFilter = t.magFilter = LinearFilter; t.generateMipmaps = false; // 有的机器传图时会就地翻转、预乘：不翻、只用透明度，就都不受影响
    this.mat = material(t); this.q = sheet(MAX, this.mat); this.scene = new Scene(); this.scene.add(this.q.mesh); this.scene.matrixWorldAutoUpdate = false; this.cam = new Camera();
    this.gp = this.gt = this.tail = this.ang = 0; this.fl = 9; this.full = false; this.nm = null; this.no = null; this.fa = this.ta = 0; this.fp = null; this.hush = true; this.pn = null; this.wo = null; this.tg = new Map(); this.ink();
  }
  layout(w, h, box) { this.w = w; this.h = h; this.box = box; this.mat.uniforms.uS.value.set(2 / w, -2 / h); }
  setFont(f) { this.font = f; this.ink(); }
  // ---- 字图
  ink() {
    this.S = Math.min(this.top, Math.max(this.lo, this.px)); const x = this.x; x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, this.cw, this.ch); this.G = new Map(); this.sx = this.sy = this.sh = 0;
    this.art('star', 64, 64, starArt); for (const k in SIDE) this.art(k, ICON.w, ICON.h, sideArt(SIDE[k])); for (const z of Object.keys(WORDS).map(Number).sort((a, b) => b - a)) for (const ch of new Set(WORDS[z])) this.glyph(ch, z); this.t.needsUpdate = true;
  }
  cell(w, h) { if (this.sx + w > this.cw) { this.sx = 0; this.sy += this.sh; this.sh = 0; } if (this.sy + h > this.ch) { console.warn('[洗车] 字图满了'); return null; } const p = [this.sx, this.sy]; this.sx += w; this.sh = Math.max(this.sh, h); return p; }
  // 不裁剪：抖音容器的画布没有 clip，画的东西都得自己待在格子里
  slot(key, w, h, ox, oy, adv, draw) { const p = this.cell(w, h), x = this.x; if (!p) return { w: 0, h: 0, adv }; x.save(); x.fillStyle = x.strokeStyle = '#fff'; draw(x, p[0], p[1]); x.restore(); const g = { u0: p[0] / this.cw, v0: p[1] / this.ch, u1: (p[0] + w) / this.cw, v1: (p[1] + h) / this.ch, w: w / this.S, h: h / this.S, ox: ox / this.S, oy: oy / this.S, adv }; this.G.set(key, g); return g; }
  art(key, w, h, f) { const S = this.S, W = Math.ceil(w * S) + 2, H = Math.ceil(h * S) + 2; return this.slot(key, W, H, W / 2, H / 2, w, (x, X, Y) => { x.translate(X + W / 2, Y + H / 2); x.scale(S, S); f(x); }); }
  glyph(ch, z) {
    const key = z + ch, g = this.G.get(key); if (g) return g; const S = this.S, x = this.x; x.setTransform(1, 0, 0, 1, 0, 0); x.font = `500 ${z * S}px ${this.font}`; x.textAlign = 'left'; x.textBaseline = 'alphabetic';
    const adv = x.measureText(ch).width, up = Math.ceil(z * S * 0.98) + 2; this.t.needsUpdate = true; return this.slot(key, Math.ceil(adv) + 4, up + Math.ceil(z * S * 0.3), 2, up, adv / S, (c, X, Y) => c.fillText(ch, X + 2, Y + up));
  }
  // ---- 一帧：begin 之后按先后画（live：还有东西在过渡。没人碰时画面只跑 30 帧，过渡要跑满），后画的盖在上面；end 交给显卡
  begin(dt) { this.dt = dt; this.f++; this.n = 0; this.live = false; /* 鼠标停在哪个按钮上：按上一帧登记的位置认 */ this.hov = this.mx === undefined ? null : this.hit(this.mx, this.my); this.hits.length = 0; this.px = this.r.getPixelRatio(); if (this.px > this.S + 0.01 && this.S < this.top) this.ink(); }
  end() { const { g, q, mesh } = this.q; for (const k in q) { const a = q[k]; a.clearUpdateRanges(); if (this.n) a.addUpdateRange(0, this.n * 4 * a.itemSize); a.needsUpdate = true; } g.setDrawRange(0, this.n * 6); mesh.visible = this.n > 0; this.st.length = 0; this.m = { x: 0, y: 0, s: 1, a: 1 }; }
  render(r) { this.mat.uniforms.uPx.value = this.px; r.render(this.scene, this.cam); }
  // 往目标值靠，先快后慢。隔了一帧没问过就从 from 重新开始
  ez(k, to, rate = 10, from = 0) { let e = this.E.get(k); if (!e) this.E.set(k, e = { v: from, f: -9 }); if (e.f < this.f - 1) e.v = from; e.f = this.f; e.v += (to - e.v) * (1 - Math.exp(-rate * this.dt)); if (Math.abs(to - e.v) < 0.003) e.v = to; else this.live = true; return e.v; }
  val(k) { const e = this.E.get(k); return e && e.f >= this.f - 1 ? e.v : 0; }
  // 绕 (x, y) 缩放、整体变淡、平移，到 pop 为止
  push(x, y, s = 1, a = 1, dx = 0, dy = 0) { const t = this.m; this.st.push(t); this.m = { x: t.x + t.s * (x + dx - x * s), y: t.y + t.s * (y + dy - y * s), s: t.s * s, a: t.a * a }; }
  pop() { this.m = this.st.pop(); }
  // 一块方片：中心、半宽高、顺时针转角，形状参数，颜色。add 只加亮不遮挡
  tile(mode, x, y, hx, hy, r, a0, a1, a2, a3, soft, c, a, add, U) {
    const m = this.m; a *= m.a; if (a < 0.003 || this.n >= MAX) return; const i = this.n++ * 4, { position: P, uv: L, aA: A, aB: B, aC: D } = this.q.q, k = r ? Math.cos(r) : 1, n = r ? Math.sin(r) : 0, X = m.x + m.s * x, Y = m.y + m.s * y;
    for (let j = 0; j < 4; j++) { const u = j & 1 ? hx : -hx, v = j & 2 ? hy : -hy, o = i + j; P.array[o * 3] = X + m.s * (u * k - v * n); P.array[o * 3 + 1] = Y + m.s * (u * n + v * k); P.array[o * 3 + 2] = mode; L.array[o * 2] = U ? U[j & 1 ? 2 : 0] : u * m.s; L.array[o * 2 + 1] = U ? U[j & 2 ? 3 : 1] : -v * m.s; const q = o * 4, F = A.array, H = D.array; F[q] = a0; F[q + 1] = a1; F[q + 2] = a2; F[q + 3] = a3; H[q] = c[0]; H[q + 1] = c[1]; H[q + 2] = c[2]; H[q + 3] = a; B.array[o * 2] = soft; B.array[o * 2 + 1] = add ? 0 : 1; }
  }
  rect(x, y, w, h, r, c, a = 1, { sw = 0, soft = 0, add = 0, rot = 0 } = {}) { const s = this.m.s, e = Math.abs(soft) + 1; this.tile(1, x, y, w / 2 + e, h / 2 + e, rot, w / 2 * s, h / 2 * s, Math.min(r, w / 2, h / 2) * s, sw * s, soft * s, c, a, add); }
  disc(x, y, r, c, a = 1, o) { this.rect(x, y, r * 2, r * 2, r, c, a, o); }
  line(x0, y0, x1, y1, w, c, a = 1, o = {}) { const l = Math.hypot(x1 - x0, y1 - y0) + (o.butt ? 0 : w); this.rect((x0 + x1) / 2, (y0 + y1) / 2, l, w, o.butt ? 0 : w / 2, c, a, { ...o, rot: Math.atan2(y1 - y0, x1 - x0) }); }
  // 圆弧：从正上方顺时针量，from、to 是第几圈
  ring(x, y, R, w, c, a = 1, from = 0, to = 1, add = 0) { const h = Math.min(1, to - from) * Math.PI, s = this.m.s, e = R + w / 2 + 1; if (h < 0.006) return; this.tile(2, x, y, e, e, h > 3.14 ? 0 : (from + to) * Math.PI, R * s, w / 2 * s, h > 3.14 ? 0 : Math.sin(h), h > 3.14 ? -1 : Math.cos(h), 0, c, a, add); }
  // 照片：P、Q 两张按 k 掺着画，p、q 各自的亮度；U = [左, 上, 右, 下] 取图的范围
  photo(x, y, w, h, U, k, p, q, a) { this.tile(4, x, y, w / 2, h / 2, 0, k, p, q, 0, 0, WHITE, a, 0, U); }
  // 整屏宽的渐暗：y0 处最浓，到 y1 没有
  fade(y0, y1, c, a) { const u = y0 < y1; this.tile(3, this.w / 2, (y0 + y1) / 2, this.w / 2, Math.abs(y1 - y0) / 2, 0, 0, 0, 0, 0, 0, c, a, 0, [0, u ? 1 : 0, 0, u ? 0 : 1]); }
  sprite(key, x, y, k, c, a, add = 0, rot = 0) { const g = this.G.get(key); if (!g) return; if (k === 1 && !rot && this.m.s === 1) { const P = this.px; x = Math.round((x - g.w / 2) * P) / P + g.w / 2; y = Math.round((y - g.h / 2) * P) / P + g.h / 2; } this.tile(0, x, y, g.w / 2 * k, g.h / 2 * k, rot, 0, 0, 0, 0, 0, c, a, add, [g.u0, g.v0, g.u1, g.v1]); }
  // 字：al 0 靠左 0.5 居中 1 靠右；y 是基线。静止的字对齐到整像素。each 逐字的 [平移, 透明度]
  text(s, x, y, z, { a = 1, c = C, al = 0, ls = 0, each = null } = {}) {
    const P = this.px, G = [...s].map((ch) => this.glyph(ch, z)), W = G.reduce((n, g) => n + g.adv + ls, -ls), snap = this.m.s === 1; let X = x - W * al;
    G.forEach((g, i) => { const e = each ? each(i) : null; let l = X - g.ox, t = y - g.oy; if (snap) { l = Math.round(l * P) / P; t = Math.round(t * P) / P; } X += g.adv + ls; if (g.w) this.tile(0, l + g.w / 2, t + g.h / 2 + (e ? e[0] : 0), g.w / 2, g.h / 2, 0, 0, 0, 0, 0, 0, c, a * (e ? e[1] : 1), 0, [g.u0, g.v0, g.u1, g.v1]); }); return W;
  }
  wide(s, z, ls = 0) { return [...s].reduce((n, ch) => n + this.glyph(ch, z).adv + ls, -ls); }

  // ---- 按钮：渐入渐出，按下缩一点，抬手才算。同一处叠着几个时取最近的
  btn(id, x, y, w, h, show, live, tall = 44) {
    const a = this.ez('b' + id, show ? 1 : 0, show ? 9 : 16); if (a < 0.01) return false; const d = this.ez('d' + id, this.down === id ? 1 : 0, 26), o = this.hv = this.ez('h' + id, show && live && this.hov === id ? 1 : 0, 16); this.push(x, y, 1 - 0.04 * d + 0.03 * o, a, 0, (1 - a) * 8);
    if (show && live && a > 0.35) { const mx = Math.max(6, (44 - w) / 2), my = Math.max(4, (tall - h) / 2); this.hits.push({ id, x: x - w / 2 - mx, y: y - h / 2 - my, w: w + 2 * mx, h: h + 2 * my }); } return true;
  }
  over(px, py) { this.mx = px; this.my = py; }
  hit(px, py) { let id = null, b = 1e9; for (const h of this.hits) if (px >= h.x && px <= h.x + h.w && py >= h.y && py <= h.y + h.h) { const d = Math.abs(px - h.x - h.w / 2) / h.w + Math.abs(py - h.y - h.h / 2) / h.h; if (d < b) { b = d; id = h.id; } } return id; }
  // 作废眼下的按钮，等下一帧重新登记：卡顿时第二下点按会赶在重画之前到
  wipe() { this.hits.length = 0; this.down = null; }
  area(id, x, y, w, h) { this.hits.push({ id, x: x - w / 2, y: y - h / 2, w, h }); }
  ghostW(s) { return this.wide(s, 14.5, 0.6) + 27; }
  // 次级按钮。x 是中心；on 已经开着，反白
  ghost(id, s, x, y, { show = true, live = true, on = false } = {}) {
    const w = this.ghostW(s); if (!this.btn(id, x, y, w, 36, show, live)) return; const o = this.hv, k = this.ez('o' + id, on ? 1 : 0, 14); this.rect(x, y, w, 36, 18, mix(mix(NIGHT, C, 0.16 * o), C, k), 0.46 + 0.16 * o + (0.52 - 0.16 * o) * k); if (k < 1) this.rect(x, y, w, 36, 18, C, (0.34 + 0.40 * o) * (1 - k), { sw: 1 }); this.text(s, x, y + 5.2, 14.5, { al: 0.5, ls: 0.6, c: mix(C, INK, k) }); this.pop();
  }
  // 主按钮：一盏小灯箱。k 0 时是暗着的描边样子，1 点亮；bare 只留箭头前的字
  ctaW(s) { return this.wide(s, 18, 0.8) + 90; }
  cta(id, s, x, y, { show = true, live = true, k = 1, tall = 64 } = {}) {
    const w = this.ez('w' + id, this.ctaW(s), 18, this.ctaW(s)), h = 56; if (!this.btn(id, x, y, w, h, show, live, tall)) return; const o = this.hv, c = mix(C, INK, k), X = x + w / 2 - 33 + 3 * o, d = this.down === id ? 0.94 : 1; this.rect(x, y + 4, w - 20, h - 14, 21, LAMP, (0.20 + 0.16 * o) * k, { soft: 24 + 8 * o, add: 1 });
    this.rect(x, y, w, h, h / 2, mix(NIGHT, C, k).map((v) => v * d), 0.52 + 0.48 * k); if (k < 1) this.rect(x, y, w, h, h / 2, C, 0.36 * (1 - k), { sw: 1 }); this.text(s, x - 9, y + 6.4, 18, { al: 0.5, ls: 0.8, c }); this.line(X, y - 5.5, X + 5.5, y, 2, c); this.line(X + 5.5, y, X, y + 5.5, 2, c); this.pop();
  }
  // 右上角的叉
  cross(id, x, y, show = true) { if (!this.btn(id, x, y, 36, 36, show, true, 48)) return; const o = this.hv; this.disc(x, y, 18, mix(NIGHT, C, 0.16 * o), 0.46 + 0.16 * o); this.disc(x, y, 18, C, 0.34 + 0.40 * o, { sw: 1 }); for (const k of [-1, 1]) this.line(x - 5, y - 5 * k, x + 5, y + 5 * k, 1.7, C); this.pop(); }

  // ---- 洗车时常在的几样
  // 压暗：顶上 t、底下 b 各压几成，字才读得清；all 是整屏匀匀地暗
  shade(t, b = 0, all = 0) { const B = this.box, k0 = this.ez('vt', t, 5, t), k1 = this.ez('vb', b, 5), k2 = this.ez('va', all, 3.5); if (k2 > 0.003) this.rect(this.w / 2, this.h / 2, this.w + 4, this.h + 4, 0, BLACK, k2); this.fade(0, B.t + 140, BLACK, k0); this.fade(this.h, B.b - 230, BLACK, k1); }
  // 左上角的轮毂表盘：里圈是手上这一道，外圈是整辆车洗到哪了，中间那只轮毂跟着里圈转。o = { p, tot, gold, spin }，null 收起
  gauge(o) {
    const dt = this.dt, a = this.ez('gauge', o ? 1 : 0, 8); if (!o && a < 0.01) { this.gp = this.tail = 0; this.full = false; return; }
    if (o) {
      if (o.p < this.gp - 0.2 && !this.tail) this.tail = 1e-4; // 换下一道：满的那圈从尾巴收走，再从头长，不倒着退
      if (this.tail) { this.tail += dt / 0.42; if (this.tail >= 1) { this.tail = this.gp = 0; this.full = false; } } else { const g = this.gp; this.gp += (o.p - this.gp) * (1 - Math.exp(-dt * 5)); if (Math.abs(o.p - this.gp) < 0.0006) this.gp = o.p; this.ang += Math.max(0, this.gp - g) * TAU * 1.4; if (o.p >= 1 && this.gp > 0.96 && !this.full) { this.full = true; this.fl = 0; } }
      this.ang += (this.tail ? 2.2 : 0.25 + (o.spin || 0) * 1.8) * dt; this.gt += (Math.max(o.tot, 0) - this.gt) * (o.tot < this.gt ? 1 : 1 - Math.exp(-dt * 3)); this.gold = this.ez('gold', o.gold ? 1 : 0, 6);
    }
    this.fl += dt / 0.6; if (a < 0.01) return; const x = this.box.l + 26, y = this.box.t + 24, R = 26, r = 15, e = ease(this.tail), c1 = mix(C, AM, this.gold || 0), k = 0.45 + 0.5 * this.gp * (1 - e); this.push(x, y, 0.92 + 0.08 * a, a);
    this.disc(x, y, R - 6, BLACK, 0.34, { soft: 13 }); this.ring(x, y, R, 1.5, C, 0.20); this.ring(x, y, R, 1.5, AM, 1, 0, this.gt); this.ring(x, y, R - 5, 3, C, 0.17); this.ring(x, y, R - 5, 3, c1, 1, e, Math.max(e, this.gp));
    this.rim(x, y, r, this.ang, k);
    if (this.fl < 1) { const u = ease(this.fl); this.ring(x, y, R + 15 * u, 1.6 * (1 - u) + 0.4, mix(C, AM, 0.6), 0.85 * (1 - this.fl) ** 1.5); } this.pop();
  }
  // 表盘中间那只轮毂：转到 t，亮几成 k
  rim(x, y, r, t0, k) { this.ring(x, y, r - 0.6, 1.2, C, k); for (let i = 0; i < 5; i++) { const t = t0 + i * TAU / 5; for (const s of [-1, 1]) { const u = t + s * 0.42, v = t + s * 0.2; this.line(x + Math.sin(u) * r * 0.27, y - Math.cos(u) * r * 0.27, x + Math.sin(v) * r * 0.9, y - Math.cos(v) * r * 0.9, 1.5, C, k); } } this.disc(x, y, r * 0.17, C, k); }
  // 工序名：换的时候旧的往上散，新的一个字一个字浮上来
  name(s) {
    if (!this.nm || this.nm.s !== s) { const old = this.nm; this.no = old && old.s ? { s: old.s, t: 0 } : null; this.nm = { s, t: old ? (old.s ? -0.12 : 0) : s ? 9 : 0 }; } const x = this.box.l + 65, y = this.box.t + 31.4, n = this.nm, o = this.no; n.t += this.dt;
    if (n.s) this.rect(x + this.wide(n.s, 21, 0.8) / 2, y - 7, this.wide(n.s, 21, 0.8) - 16, 2, 1, BLACK, 0.30 * sat(n.t / 0.3), { soft: 20 });
    if (o) { o.t += this.dt; const u = o.t / 0.18; if (u >= 1) this.no = null; else this.text(o.s, x, y - 7 * u, 21, { ls: 0.8, a: 1 - u }); } if (n.s && n.t > 0) this.text(n.s, x, y, 21, { ls: 0.8, each: n.t > 0.8 ? null : (i) => { const u = (n.t - i * 0.035) / 0.42, e = ease(u); return [(1 - e) * 11, sat(u * 2.4)]; } });
  }
  // 等下载：底部一条细线，按已到的文件数走（或按给的几成 v），只进不退。不到半秒就好的等待不显示，免得一闪
  wait(on, v) {
    const dt = this.dt; if (!on) { this.wo = null; return; } const o = this.wo || (this.wo = { d: net.d, v: 0, t: 0 }); o.t += dt; const n = net.n - o.d, g = 0.95 * (v ?? (n ? (net.d - o.d) / n : 0)) + 0.05 * (1 - Math.exp(-o.t / 2)); if (g > o.v) o.v += (g - o.v) * Math.min(1, dt * 5);
    const a = sat((o.t - 0.45) / 0.3), W = 132, X = (this.box.l + this.box.r - W) / 2, Y = this.box.b - 44; this.rect(X + W / 2, Y, W, 2, 1, C, 0.22 * a); this.rect(X + W * o.v / 2, Y, Math.max(2, W * o.v), 2, 1, C, 0.95 * a);
  }
  // 手指：mode 1 来回擦（给了 path 就顺着它走），2 点一下，3 按下去、不松手、再拖。三种提示每轮之间都歇一小会儿，歇着的时候屏幕上什么都不动（hush），会让画面顿一下的活趁这时候做
  finger(at, now, mode, a = 1, path = null) {
    const dt = this.dt; /* 点一下的手势钉在东西上，镜头动它跟着动；换了一件就从头点，不慢慢滑过去 */ if (at && mode === 2 && this.fp && Math.hypot(at[0] - this.fp[0], at[1] - this.fp[1]) > 40) this.fp = null; if (at && mode > 1 && (this.fm !== mode || !this.fp || !(this.fa > 0.02))) this.f0 = now; this.ta += ((at && mode === 3 ? 1 : 0) - this.ta) * Math.min(1, dt * 6); this.fa += ((at ? a : 0) - this.fa) * Math.min(1, dt * 7);
    if (at) { this.fp = this.fp && this.fa > 0.05 && mode !== 2 ? [this.fp[0] + (at[0] - this.fp[0]) * Math.min(1, dt * 8), this.fp[1] + (at[1] - this.fp[1]) * Math.min(1, dt * 8)] : [...at]; this.fm = mode; } const k = this.fa; this.hush = k < 0.01 || !this.fp; if (this.hush) return;
    const b = this.box, X = Math.max(b.l + 30, Math.min(b.r - 30, this.fp[0])), Y = Math.max(b.t + (this.fm === 2 ? 44 : 120), Math.min(b.b - 24, this.fp[1])), tip = (x, y, r, o) => { this.disc(x, y + 1, r, BLACK, 0.40 * o, { soft: 8 }); this.disc(x, y, r, C, 0.96 * o); }, hoop = (x, y, r, o) => { this.ring(x, y, r + 0.8, 3, BLACK, 0.16 * o); this.ring(x, y, r, 1.6, C, o); };
    const trail = (f, n, o) => { for (let i = n; i > 0; i--) { const p = f(i / n), q = 1 - i / n; if (p) this.disc(p[0], p[1], 1.2 + 6.5 * q, C, o * 0.30 * q * q); } };
    if (this.fm === 2) { const u = ((now - (this.f0 || 0)) / 1.5) % 1, t = Math.min(1, u / 0.86), d = t < 0.32 ? t / 0.32 : 1, r = t < 0.32 ? 0 : (t - 0.32) / 0.68; if (r) hoop(X, Y, 13 + 27 * ease(r), k * 0.9 * (1 - r) ** 1.4); tip(X, Y - (1 - glide(d)) * 15, 11 * (1.12 - 0.12 * d), k * d * (r > 0.75 ? (1 - r) / 0.25 : 1)); this.hush = r >= 1; return; }
    if (this.ta > 0.01) { this.rect(X, Y + 45, 22, 2, 1, BLACK, 0.45 * k * this.ta, { soft: 18 }); this.text('长按', X, Y + 50.5, 15, { al: 0.5, ls: 1, a: k * this.ta }); }
    if (this.fm === 3) { // 一轮 2.6 秒：落指 → 停住，圈合拢 → 不抬手拖一个来回 → 抬起
      const u = ((now - (this.f0 || 0)) % 2.9) / 2.6; if (u >= 1) { this.hush = true; return; } const dn = Math.min(1, u / 0.09), up = Math.max(0, (u - 0.90) / 0.10), v = sat((u - 0.34) / 0.50), ds = glide(dn), g = (z) => [X + Math.sin(z * TAU) * 38, Y + Math.sin(z * TAU * 2) * 6], [x, y] = g(glide(v)), al = k * ds * (1 - up), rg = sat((u - 0.07) / 0.25);
      if (v > 0 && v < 1) trail((q) => g(glide(Math.max(0, v - 0.20 * q))), 20, al); hoop(x, y, 36 - 16 * rg * (2 - rg) + up * 12, al * (0.3 + 0.6 * rg)); tip(x, y - (1 - ds) * 14 - up * 10, 11 * (1.25 - 0.25 * ds + 0.2 * up), al); return;
    }
    const w = now % 3.8, k1 = k * Math.min(1, w / 0.18, Math.max(0, (3.5 - w) / 0.18)); if (w >= 3.5) { this.hush = true; return; } const f = path && this.fm === 1 ? (q) => path(Math.sin(q)) : (q) => [X + Math.sin(q) * 36, Y + Math.sin(q * 2) * 11], q = w * 3.6; trail((z) => f(q - 1.05 * z), 20, k1); const [x, y] = f(q); hoop(x, y, 20, k1 * 0.8); tip(x, y, 11, k1);
  }
  // 要收的东西各套一圈，由大收拢，一眼看出有几件、在哪。L = [东西, x, y, 半径]
  tags(L) {
    const T = this.tg; for (const k of T.keys()) if (!L.some((q) => q[0] === k)) T.delete(k);
    L.forEach(([k, x, y, r], i) => { const t = (T.has(k) ? T.get(k) : -0.07 * i) + this.dt; T.set(k, t); if (t < 0.6) this.live = true; if (t <= 0) return; const R = Math.max(21, Math.min(46, r * 1.08)) * (1 + 0.6 * (1 - ease(t / 0.42))) + Math.sin(t * 3.4) * 1.2, a = 0.9 * sat(0.3 + t / 0.2); this.ring(x, y, R + 0.8, 3.4, BLACK, 0.22 * a); this.ring(x, y, R, 1.8, C, a); });
  }
  // 按空了：手势从头点，圈再收拢一遍
  recall(now) { this.f0 = now; for (const k of this.tg.keys()) this.tg.set(k, 0); }
  // 向下的双箭头，指向平台按钮
  chevrons(on, x, y, t) { const a = this.ez('chev', on ? 1 : 0, 8); if (a < 0.01) return; for (let i = 0; i < 2; i++) { const u = (t + 1 - i * 0.22) % 1, o = a * (0.3 + 0.7 * Math.max(0, Math.sin(u * TAU))), Y = y + i * 9; this.line(x - 9, Y - 4, x, Y + 4, 2.2, C, o); this.line(x, Y + 4, x + 9, Y - 4, 2.2, C, o); } }
  // 做对了：原处荡开一圈
  ping(x, y) { this.pn = [x, y, 0]; }
  pingStep() { const p = this.pn; if (!p) return; p[2] += this.dt / 0.55; if (p[2] >= 1) { this.pn = null; return; } const e = ease(p[2]); this.ring(p[0], p[1], 15 + 36 * e, 1.8 - e, C, 0.95 * (1 - p[2]) ** 1.4); }
  // 星光：pts=[屏幕 x, y, 大小, 出现时刻, 时长]，t 为已过秒数
  shine(pts, t) { for (const p of pts || []) { const u = (t - p[3]) / p[4]; if (u <= 0 || u >= 1 || !p[2]) continue; const e = Math.sin(Math.PI * u ** 0.7); this.sprite('star', p[0], p[1], p[2] * (0.35 + 0.65 * e) / 64, [1, 0.965, 0.89], e, 1, 0.18 + u * 0.5); } }
  // 评级灯管字：n 0 S / 1 A+ / 2 A，h 字高，lit(i) 第 i 段亮几成
  tube(n, x, y, h, a = 1, lit = () => 1) {
    const { L, dx } = TUBES[n], u = h / (LETTER + 1), X = x + dx * u, Y = y - (LETTER - 1) / 2 * u, th = 0.122 * u; this.push(x, y, 1, a);
    // 灯头处留一点空，像天花板那片灯的接头。光晕各自收短，相邻两段在接头处正好拼成一段，不结疙瘩
    const seg = (q, cut, f) => { const l = Math.hypot(q[2] - q[0], q[3] - q[1]), g = Math.min(0.46, cut / l), p = (k) => [X + (q[0] + (q[2] - q[0]) * k) * u, Y + (q[1] + (q[3] - q[1]) * k) * u]; f(p(g), p(1 - g)); };
    L.forEach((q, i) => { const k = lit(i); if (k > 0.01) { seg(q, 0.27, (p, r) => this.line(...p, ...r, th, LAMP, 0.17 * k, { soft: -u * 1.05, add: 1 })); seg(q, 0.12, (p, r) => this.line(...p, ...r, th, LAMP, 0.30 * k, { soft: -u * 0.26, add: 1 })); } });
    L.forEach((q, i) => { const k = sat(lit(i)); seg(q, 0.075, (p, r) => this.line(...p, ...r, th, mix([0.42, 0.415, 0.40], [1, 0.992, 0.976], k), 0.55 + 0.45 * k, { butt: 1 })); }); this.pop();
  }
  // 换场面时把会动的几样归零
  rest() { this.fa = this.ta = 0; this.fp = null; this.hush = true; this.pn = null; this.wo = null; this.down = null; }
}
