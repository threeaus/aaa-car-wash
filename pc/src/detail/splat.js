import { ClampToEdgeWrapping, DataTexture, FloatType, NearestFilter, RGBAFormat, Vector2 } from 'three';

// 车厢里的泥：不是均匀糊一层，而是鞋、爪子、轮子甩进来的一摊摊。CPU 随机撒点直到覆盖率够数，GPU 按同一份清单画出边缘与泥点
const MAX = 150, W = 3;
export const SPLAT = /* glsl */`
uniform highp sampler2D tSp;uniform vec2 uSpN;
float splats(vec3 p,vec3 n,vec2 q,float f,float f2,float f3,out float cl){
  float m=0.;cl=0.;float e=(f-.5)*1.10+(f2-.5)*.55+(f3-.5)*.22;
  for(int i=0;i<${MAX};i++){
    if(i>=int(uSpN.x))break;vec4 A=texelFetch(tSp,ivec2(0,i),0);vec3 D=p-A.xyz;float l=dot(D,D),R=A.w*2.3;if(l>R*R)continue;
    vec4 B=texelFetch(tSp,ivec2(1,i),0),C=texelFetch(tSp,ivec2(2,i),0);float fc=smoothstep(-.10,.35,dot(n,B.xyz));if(fc<=0.)continue;
    vec3 t=normalize(cross(B.xyz,abs(B.y)<.8?vec3(0.,1.,0.):vec3(0.,0.,1.))),w=cross(B.xyz,t);float ca=cos(C.x),sa=sin(C.x);vec2 u=vec2(dot(D,t),dot(D,w));u=vec2(u.x*ca+u.y*sa,u.y*ca-u.x*sa);
    if(C.y<.5){  // 一摊泥：中间厚，边缘犬牙交错，四周甩着点子；立面上往下拖长
      vec3 S=D;S.y*=mix(.62,1.,abs(B.y))*(D.y<0.?1.:1.25);float d=length(S)/A.w;d=mix(d,length(vec2(u.x*.80,u.y*1.22))/A.w,.5*abs(B.y));
      m=max(m,smoothstep(1.02,.70,d+e*.85)*fc*C.w);cl=max(cl,smoothstep(2.2,.85,d)*fc);
    }else if(C.y<1.5){  // 鞋印：前掌、后跟、鞋底花纹
      u/=A.w;float a=length((u-vec2(.30,.02))/vec2(.62,.33)),b=length((u-vec2(-.62,0.))/vec2(.30,.26));float s=max(smoothstep(1.02,.94,a),smoothstep(1.04,.94,b));
      float tr=smoothstep(.30,.42,abs(fract(u.x*6.5+abs(u.y)*1.6)-.5)*2.);m=max(m,s*tr*fc*step(.30,f2*.6+f3*.4)*C.w);
    }else{  // 爪印
      u/=A.w;float s=smoothstep(1.,.85,length((u-vec2(-.30,0.))/vec2(.40,.48)));for(int k=0;k<4;k++){float g=(float(k)-1.5)*.62;s=max(s,smoothstep(1.,.80,length((u-vec2(.52*cos(g),.62*sin(g)))/vec2(.24,.17))));}
      m=max(m,s*fc*C.w);
    }
  }
  if(cl>.02){float o=0.;for(int k=0;k<2;k++){vec2 g=q*(k==0?31.:67.)+float(k)*7.3,id=floor(g),r=h22(id+3.),c=fract(g)-.5-(r-.5)*.5;float on=step(1.-cl*cl*(k==0?.42:.55),h21(id+11.));o=max(o,on*smoothstep(1.,.65,length(c)/(.10+.30*r.x*cl+.06*(f3-.5))));}m=max(m,o*.95);}
  return m;}
`;
// 定了种子的随机数：同一辆车每次摆出来的脏都一样，退出再进来看到的还是离开时那台
export const dice = (s) => () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), s | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
export class Splats {
  constructor(cab) {
    this.fl = cab.floor_z; this.D = new Float32Array(W * MAX * 4); this.t = new DataTexture(this.D, W, MAX, RGBAFormat, FloatType); this.t.minFilter = this.t.magFilter = NearestFilter; this.t.wrapS = this.t.wrapT = ClampToEdgeWrapping; this.t.generateMipmaps = false; this.n = new Vector2(); this.u = { tSp: { value: this.t }, uSpN: { value: this.n } };
  }
  // 各处挂泥的机会与大小：脚下最多，座面与门板下半截其次，仪表台和顶棚只有零星几点
  odds(y, up) { const h = y - this.fl; if (up < -0.4) return [0.05, 0.020, 0.030]; if (up > 0.6) return h < 0.20 ? [1, 0.10, 0.25] : h < 0.80 ? [0.42, 0.07, 0.17] : [0.10, 0.03, 0.07]; return h < 0.45 ? [0.60, 0.07, 0.17] : h < 0.80 ? [0.24, 0.05, 0.13] : [0.07, 0.025, 0.05]; }
  // cover 弄脏多少；bits 只弄脏这几站看得见的地方，0 为全部
  roll(P, cover, bits = 0, rnd = Math.random) {
    const rn = () => rnd() - 0.5;
    const on = (i) => (bits ? P.M[i] & bits : P.M[i]); const n = P.count, hit = this.hit = new Uint8Array(n), L = [], all = []; for (let i = 0; i < n; i++) if (on(i)) all.push(i); let got = 0; const use = all.length;
    const add = (i, r, ty, a, k) => { const c = i * 3; L.push([P.P[c], P.P[c + 1], P.P[c + 2], r, P.N[c], P.N[c + 1], P.N[c + 2], 0, a, ty, 0, k]); if (ty) return; const q = r * 0.86; for (let j = 0; j < n; j++) { if (hit[j]) continue; const b = j * 3, x = P.P[b] - P.P[c], y = P.P[b + 1] - P.P[c + 1], z = P.P[b + 2] - P.P[c + 2]; if (x * x + y * y + z * z < q * q && P.N[b] * P.N[c] + P.N[b + 1] * P.N[c + 1] + P.N[b + 2] * P.N[c + 2] > 0.1) { hit[j] = 1; if (on(j)) got++; } } };
    const cast = (Q, full) => { for (let t = 0, end = full(); t < 9000 && L.length < MAX - 26 && !end; t++) { const i = Q[Math.floor(rnd() * Q.length)]; if (hit[i] && rnd() < 0.85) continue; const o = this.odds(P.P[i * 3 + 1], P.N[i * 3 + 1]); if (rnd() > o[0]) continue; add(i, o[1] + (o[2] - o[1]) * rnd() ** 1.4, 0, rnd() * 6.28, 0.72 + 0.28 * rnd()); end = full(); } };
    for (const [Q, full] of Splats.shares(P, bits, cover, hit)) cast(Q, full); cast(all, () => got >= use * cover);
    // 干净处的鞋印，和一串从座椅上踩过去的爪印
    const flat = (lo, hi) => { for (let t = 0; t < 600; t++) { const i = Math.floor(rnd() * n), h = P.P[i * 3 + 1] - this.fl; if (on(i) && P.N[i * 3 + 1] > 0.86 && h > lo && h < hi && !hit[i]) return i; } return -1; };
    for (let k = 0; k < 5; k++) { const i = k < 3 ? flat(-0.1, 0.15) : flat(0.2, 0.7); if (i >= 0) add(i, 0.135, 1, rnd() * 6.28, 0.70); }
    for (let k = 0; k < 2; k++) { const i = flat(0.2, 0.8); if (i < 0) continue; const a = rnd() * 6.28; for (let s = 0; s < 8; s++) { const d = (s - 3.5) * 0.085, x = P.P[i * 3] + Math.cos(a) * d - Math.sin(a) * (s % 2 ? 0.035 : -0.035) + rn() * 0.02, z = P.P[i * 3 + 2] + Math.sin(a) * d + Math.cos(a) * (s % 2 ? 0.035 : -0.035) + rn() * 0.02; let b = -1, bd = 0.06; for (let j = 0; j < n; j++) { if (P.N[j * 3 + 1] < 0.8) continue; const q = Math.hypot(P.P[j * 3] - x, P.P[j * 3 + 2] - z) + Math.abs(P.P[j * 3 + 1] - P.P[i * 3 + 1]) * 0.5; if (q < bd) { bd = q; b = j; } } if (b >= 0 && L.length < MAX) { add(b, 0.034, 2, -a + rn() * 0.4, 0.68); const l = L[L.length - 1]; l[0] = x; l[2] = z; } } }
    this.D.fill(0); L.slice(0, MAX).forEach((l, i) => this.D.set(l, i * W * 4)); this.n.x = Math.min(MAX, L.length); this.t.needsUpdate = true;
  }
  // 只弄脏几站时，每站先保底分到一份：全凭运气的话，有的站几下就没活了，工具白换一轮。
  // 按 12 厘米一格记下前面各站看得见的地方，连同四周一圈都不算这一站的：前面收尾时会顺手带干净
  static shares(P, bits, cover, hit) {
    const J = [], W = 64, core = new Uint8Array(W ** 3), near = new Uint8Array(W ** 3), f = (x) => Math.max(1, Math.min(W - 2, Math.floor(x / 0.12) + 32)), cell = (i) => (f(P.P[i * 3]) * W + f(P.P[i * 3 + 1])) * W + f(P.P[i * 3 + 2]);
    for (let b = 0; bits >>> b; b++) {
      if (!(bits >>> b & 1)) continue; const A = [], L = []; for (let i = 0; i < P.count; i++) if (P.M[i] >>> b & 1) { const c = cell(i); A.push(c); if (!near[c]) L.push(i); }
      for (const c of A) { if (core[c]) continue; core[c] = 1; for (let k = 0; k < 27; k++) near[c + (k % 3 - 1) + (Math.floor(k / 3) % 3 - 1) * W + (Math.floor(k / 9) - 1) * W * W] = 1; }
      const goal = Math.min(L.length * 0.62, Math.max(L.length * cover * 0.7, 760 * cover)); if (L.length) J.push([L, () => { let c = 0; for (const i of L) c += hit[i]; return c >= goal; }]);
    } return J;
  }
  // 烟灰与油渍也是一摊一摊的：座面、脚下最多，仪表台零星几处。写进 sim.patch 的圆斑清单 [x,y,z,r]
  static spots(P, cover, bits, fl, rnd = Math.random) {
    const n = P.count, on = (i) => (bits ? P.M[i] & bits : P.M[i]), hit = new Uint8Array(n), B = [], all = []; for (let i = 0; i < n; i++) if (on(i)) all.push(i); let got = 0; const use = all.length;
    const cast = (Q, full) => { for (let t = 0, end = full(); t < 6000 && B.length < 72 && !end; t++) { const i = Q[Math.floor(rnd() * Q.length)], c = i * 3, h = P.P[c + 1] - fl; if (hit[i] || rnd() > (P.N[c + 1] < -0.4 ? 0.15 : P.N[c + 1] > 0.6 ? 1 : h < 0.7 ? 0.7 : 0.45)) continue; const r = 0.09 + rnd() ** 1.3 * 0.16, q = r * r * 0.80; B.push([P.P[c], P.P[c + 1], P.P[c + 2], r]); for (let j = 0; j < n; j++) { if (hit[j]) continue; const b = j * 3; if ((P.P[b] - P.P[c]) ** 2 + (P.P[b + 1] - P.P[c + 1]) ** 2 + (P.P[b + 2] - P.P[c + 2]) ** 2 < q) { hit[j] = 1; if (on(j)) got++; } } end = full(); } };
    for (const [Q, full] of Splats.shares(P, bits, cover, hit)) cast(Q, full); cast(all, () => got >= use * cover);
    return { B, hit };
  }
  // 判定只看真正溅到泥的点；回读不可用时按清单估。wait：外面肯一帧帧等，读回就不卡主线程
  *mark(P, thin = 1, wait = false) {
    if (P.mode === 'cpu') { for (let i = 0; i < P.count; i++) { P.S[i * 4] = this.hit[i]; P.S[i * 4 + 1] = this.hit[i] ? 1 : thin; P.S[i * 4 + 2] = P.S[i * 4 + 3] = 0; } } else if (wait) yield* P.soon(); else P.now(); const d = new Uint8Array(P.count); let c = 0, u = 0; for (let i = 0; i < P.count; i++) { if (P.S[i * 4] > 0.30) { d[i] = 1; if (P.M[i]) c++; } if (P.M[i]) u++; } P.mudy = d; P.cache.clear(); P.ver++; this.cover = c / u;
  }
  dispose() { this.t.dispose(); }
}
