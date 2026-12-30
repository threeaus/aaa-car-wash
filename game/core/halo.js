import { BufferAttribute, BufferGeometry, CustomBlending, DoubleSide, DynamicDrawUsage, GLSL3, Mesh, OneMinusSrcAlphaFactor, ShaderMaterial, SrcAlphaFactor, Vector3, ZeroFactor } from 'three';

// 轮胎抹油的标圈：一圈贴着胎壁外形走的光，指明抹的是轮胎，不是轮毂。海绵抹到哪儿，哪儿的光就收掉，还亮着的就是没抹到的。
// 做在车上而不是画在界面上：翼子板、海绵块该挡住它的地方自然就挡住了
const N = 96, M = 7, TAU = Math.PI * 2, wrap = (a) => a - TAU * Math.round(a / TAU), clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const paint = (U) => new ShaderMaterial({
  glslVersion: GLSL3, transparent: true, depthWrite: false, side: DoubleSide, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4, blending: CustomBlending, blendSrc: SrcAlphaFactor, blendDst: OneMinusSrcAlphaFactor, blendSrcAlpha: ZeroFactor, blendDstAlpha: OneMinusSrcAlphaFactor,
  uniforms: { uFade: U.shared.uFade, uLamp: U.shared.uLamp, uA: { value: 0 }, uO: { value: 0 }, uT: { value: 0 } },
  vertexShader: 'in vec2 aQ; in float aK; out vec3 q; void main() { q = vec3(aQ, aK); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
  // q：绕圈走到哪（0 到 1，12 点起）、横向（-1 到 1）、这一段还剩几成。一条细亮线，两侧柔光，一颗亮点拖着尾巴绕圈跑
  fragmentShader: `precision highp float; uniform float uFade, uLamp, uA, uO, uT; in vec3 q; out vec4 o;
void main() {
  float y = abs(q.y), px = fwidth(q.y), c = fract(uT - q.x), run = exp(-c * 6.) * smoothstep(0., .02, c), w = .10 + .07 * run, core = smoothstep(w + px, w - px, y), glow = exp(-y * y * 5.) * (1. - y * y);
  o = vec4(mix(vec3(1., .773, .541), vec3(1., .965, .91), run), min(1., core * (.80 + .20 * run) + glow * (.18 + .58 * run)) * q.z * smoothstep(0., .06, uO * 1.06 - q.x) * uA * uFade * uLamp);
}` });

export class Halo {
  constructor(U) {
    const g = new BufferGeometry(), n = (N + 1) * M, I = []; this.K = new Float32Array(N).fill(1); this.goal = new Float32Array(N).fill(1); this.hid = new Float32Array(N); this.p = new Float32Array(n * 3); this.q = new Float32Array(n * 2); this.k = new Float32Array(n).fill(1);
    for (let i = 0; i < N; i++) for (let j = 0; j < M - 1; j++) { const a = i * M + j, b = a + M; I.push(a, b, a + 1, a + 1, b, b + 1); }
    g.setAttribute('position', new BufferAttribute(this.p, 3)); g.setAttribute('aQ', new BufferAttribute(this.q, 2)); const k = (this.ak = new BufferAttribute(this.k, 1)); k.setUsage(DynamicDrawUsage); g.setAttribute('aK', k); g.setIndex(I);
    const m = (this.mesh = new Mesh(g, paint(U))); m.visible = false; m.renderOrder = 7; m.frustumCulled = false; this.u = m.material.uniforms; this.a = this.o = 0; this.dim = 1; this.at = null; this.ver = -1;
  }
  // 量胎壁：从外往里打射线，记下每一圈往外鼓多少。橡胶从哪开始看采样点的材质码
  fit(pk) {
    if (this.pk === pk) return; this.pk = pk; const w = pk.h.wheels[0], P = pk.wprobe, s = Math.sign(w.c[0]), R = [], o = new Vector3(), d = new Vector3(); this.r = w.r;
    for (let i = 0; i < P.count; i++) { if (P.mt[i] !== 1 || P.P[i * 3] * s < 0 || Math.abs(P.P[i * 3 + 2] - w.c[2]) > w.r) continue; R.push(Math.hypot(P.P[i * 3 + 1] - w.c[1], P.P[i * 3 + 2] - w.c[2]) / w.r); } R.sort((a, b) => a - b); const r0 = (this.r0 = R[Math.floor(R.length * 0.02)] || 0.76);
    this.X = []; for (let i = 0; i < 14; i++) { const q = r0 + 0.01 + (0.975 - r0) * i / 13; let x = 0; for (let j = 0; j < 5; j++) { const a = 0.3 + j * 1.2566; o.set(w.c[0] + s * 0.6, w.c[1] + Math.cos(a) * q * w.r, w.c[2] + Math.sin(a) * q * w.r).applyMatrix4(pk.winv[0]); d.set(-s, 0, 0).transformDirection(pk.winv[0]); const h = pk.wbvh.cast([o.x, o.y, o.z], [d.x, d.y, d.z], 1); if (h) x = Math.max(x, Math.abs(o.set(...h.p).applyMatrix4(pk.wmat[0]).x - w.c[0])); } this.X.push([q, x || w.w / 2]); }
    const mid = (this.mid = r0 + 0.47 * (1 - r0)), hw = 0.36 * (1 - r0); this.lo = r0 + 0.25 * (1 - r0); this.hi = r0 + 0.80 * (1 - r0); this.out = this.rise(mid);
    for (let i = 0; i <= N; i++) for (let j = 0; j < M; j++) { const v = j / (M - 1) * 2 - 1, a = i / N * TAU, q = mid + v * hw, e = i * M + j; this.p.set([this.rise(q) + 0.003, Math.cos(a) * q * w.r, Math.sin(a) * q * w.r], e * 3); this.q.set([i / N, v], e * 2); }
    for (const k of ['position', 'aQ']) this.mesh.geometry.attributes[k].needsUpdate = true;
  }
  rise(q) { const X = this.X; let i = 0; while (i < X.length - 2 && q > X[i + 1][0]) i++; const [a, x] = X[i], [b, y] = X[i + 1], t = clamp((q - a) / (b - a), 0, 1); return x + (y - x) * t; }
  // 胎壁上的一点：轮子 w、从 12 点往车尾方向转过的角 a、半径 q（占轮胎半径几成）
  spot(p, n, w, a, q) { const s = Math.sign(w.c[0]), c = Math.cos(a), e = Math.sin(a), k = (this.rise(q + 0.02) - this.rise(q - 0.02)) / (0.04 * w.r), l = Math.hypot(1, k); p.set(w.c[0] + s * this.rise(q), w.c[1] + c * q * w.r, w.c[2] + e * q * w.r); if (n) n.set(s / l, -k * c / l, -k * e / l); return p; }
  turn(p, w) { return Math.atan2(p.z - w.c[2], p.y - w.c[1]); }
  // 海绵跟着手走：顺着圈绕过去，不从轮毂上抄近路
  slide(p, g, w, k, cap) { const a = this.turn(p, w), d = clamp(wrap(this.turn(g, w) - a) * k, -cap, cap), r = Math.hypot(p.y - w.c[1], p.z - w.c[2]) / w.r, q = Math.hypot(g.y - w.c[1], g.z - w.c[2]) / w.r; return this.spot(p, null, w, a + d, clamp(r + (q - r) * k, this.lo, this.hi)); }
  // P 这只轮胎的采样点；at 海绵在哪（没在抹就是 null）
  update(dt, on, w, key, P, L, ok, at, reach) {
    if (on && this.at !== key) { this.at = key; this.a = this.o = 0; this.K.fill(1); this.goal.fill(1); this.hid.fill(0); this.ver = -1; this.mesh.position.set(...w.c); this.mesh.scale.set(Math.sign(w.c[0]), w.r / this.r, w.r / this.r); }
    this.a += ((on ? 1 : 0) - this.a) * (1 - Math.exp(-dt * (on ? 8 : 7))); this.mesh.visible = this.a > 0.01; if (!this.mesh.visible) { if (!on) this.at = null; return; }
    this.o = Math.min(1, this.o + dt / 0.65); this.dim += ((at ? 0.62 : 1) - this.dim) * (1 - Math.exp(-dt * 6)); this.u.uA.value = this.a * this.dim; this.u.uO.value = 1 - (1 - this.o) ** 3; this.u.uT.value = (this.u.uT.value + dt / 2.4) % 1; if (!on) return;
    // 采样点约三分之一秒才读回一次：海绵刚经过的地方先当抹好了，过一会儿再按读回来的算，漏掉的会自己亮回来
    if (P.ver !== this.ver) { this.ver = P.ver; const n = new Float32Array(N), m = new Float32Array(N); for (const i of L) { const j = Math.floor(((Math.atan2(P.P[i * 3 + 2] - w.c[2], P.P[i * 3 + 1] - w.c[1]) / TAU) % 1 + 1) % 1 * N) % N, bad = ok(P.S, i * 4) ? 0 : 1; for (let e = -2; e < 3; e++) { const c = (j + e + N) % N, f = 1 - Math.abs(e) * 0.3; n[c] += f; m[c] += f * bad; } } for (let j = 0; j < N; j++) this.goal[j] = n[j] ? clamp((m[j] / n[j] - 0.14) / 0.30, 0, 1) : -1; for (let j = 0; j < N; j++) if (this.goal[j] < 0) { let e = 1; while (e < N / 2 && this.goal[(j + e) % N] < 0 && this.goal[(j - e + N) % N] < 0) e++; this.goal[j] = Math.max(0, this.goal[(j + e) % N], this.goal[(j - e + N) % N]); } }
    const c = at ? this.turn(at, w) : 0; for (let j = 0; j < N; j++) { this.hid[j] = Math.max(0, this.hid[j] - dt); if (at && Math.abs(wrap((j + 0.5) / N * TAU - c)) < reach) this.hid[j] = 0.7; const g = this.hid[j] > 0 ? 0 : this.goal[j]; this.K[j] += (g - this.K[j]) * (1 - Math.exp(-dt * (g < this.K[j] ? 16 : 5))); }
    for (let i = 0; i <= N; i++) { const k = (this.K[(i + N - 1) % N] + this.K[i % N]) / 2; for (let j = 0; j < M; j++) this.k[i * M + j] = k; } this.ak.needsUpdate = true;
  }
}
