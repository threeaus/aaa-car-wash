import { BufferAttribute, BufferGeometry, CapsuleGeometry, CylinderGeometry, DoubleSide, Euler, GLSL3, Group, LatheGeometry, Matrix4, Mesh, Quaternion, ShaderMaterial, SphereGeometry, TorusGeometry, TubeGeometry, CatmullRomCurve3, Vector2, Vector3, Vector4, BoxGeometry } from 'three';
import { COMMON, ENV, LAMP, PILE } from './glsl.js';

// 合并小几何并写入逐顶点材质：aM = (r,g,b,rough) aK = (metal, fuzz)；metal 写 .002/.004 是贴在外面的第一、二层（标签、色条），写负数是沾了多少沫
const toolM = (U, defs = {}) => new ShaderMaterial({ glslVersion: GLSL3, side: DoubleSide, defines: { ...U.defines, ...defs }, uniforms: { ...U.shared, uSway: { value: new Vector3() }, uHose: { value: new Vector3() }, uHs: { value: new Vector3() }, uHd: { value: new Vector3(0, 0.55, -1) }, uHr: { value: new Vector4(0.0105, 0, 0.07, 0.36) }, uTrg: { value: 0 }, uNear: { value: 0 } }, vertexShader: `uniform float uNear,uTrg;uniform vec3 uSway,uHose,uHs,uHd;uniform vec4 uHr;in vec4 aM;in vec2 aK;out vec4 m;out vec3 k;out vec3 vW,vN,vL;out vec4 vH;
        void main(){vec3 p=position;float nr=uNear;p+=uSway*aK.y*max(0.,-p.y+.03)*(1.+.4*sin(p.x*90.+p.z*70.));if(aK.y>.002&&aK.y<.009)p.y+=uTrg*max(0.,-.012-p.z)*.42; // 喷壶扳机：绕根部往后扣
        vL=position;m=aM;k=vec3(max(aK,vec2(0.)),max(-aK.x,0.));vH=vec4(0.);vec4 w=modelMatrix*vec4(p,1.);vN=mat3(modelMatrix)*normal;
        if(aK.y<0.){ // 软管：从枪尾出发，中段按长度下垂，落到操作者手边。uHr = 半径、波纹圈数、出口直段、下垂比例
          float t=-aK.y-1.;t*=t;mat3 R=mat3(modelMatrix);vec3 a=(modelMatrix*vec4(uHs,1.)).xyz,q=normalize(R*uHd),z=uHose;float L=distance(a,z);vec3 b1=a+q*(uHr.z+.10*L)+(z-a)*.10,b2=mix(a,z,.55)-vec3(0.,uHr.w*L,0.);
          float s=1.-t;vec3 P=s*s*s*a+3.*s*s*t*b1+3.*s*t*t*b2+t*t*t*z,D=normalize(s*s*(b1-a)+2.*s*t*(b2-b1)+t*t*(z-b2)),X=normalize(cross(D,vec3(.13,1.,.21))),Y=cross(X,D);vN=X*position.x+Y*position.y;w.xyz=P+vN*uHr.x*length(R[0]);if(uHr.y>0.){vH=vec4(D,t*uHr.y);nr=mix(uNear,.62,smoothstep(0.,.5,t));}}
        float f=.012+normalize(vN).y*.0105+(aK.x<.005?k.x*.6:0.),d=w.y-f;w.y=f+mix(max(d,0.),.5*(d+sqrt(d*d+.055)),smoothstep(.35,.95,length(p)));vW=w.xyz;vec4 q=viewMatrix*w;gl_Position=projectionMatrix*q;if(nr>0.){float z=q.z*(1.-nr);gl_Position.z=(projectionMatrix[2][2]*z+projectionMatrix[3][2])/-z*gl_Position.w;}}`,
      fragmentShader: `precision highp float;uniform mat4 modelMatrix;in vec4 m;in vec3 k;in vec3 vW,vN,vL;in vec4 vH;out vec4 o;uniform float uRct;${COMMON}${ENV}
#ifdef HI
${PILE}
#endif
uniform sampler2D tGrime,tBeads;void main(){float fl=length(fwidth(vL));vec3 V=normalize(cameraPosition-vW),N=normalize(vN);if(!gl_FrontFacing)N=-N;float gv=1.;if(vH.w>0.){float ph=vH.w*6.2832,am=1.-smoothstep(1.2,3.2,fwidth(ph));N=normalize(N+vH.xyz*sin(ph)*.75*am);gv=mix(.72,.34+.66*sqrt(.5+.5*cos(ph)),am);} // 波纹管
        vec3 mc=m.rgb;float mr=m.a;
        #ifdef INTERIOR
        // 胡桃木手板：顺着长轴的年轮与棕眼，外面一层半哑清漆
        if(abs(m.a-.52)<.002){vec3 q=vL;q.x+=.0022*sin(q.z*34.+1.)+.0011*sin(q.z*81.+q.x*60.);float a=q.x*1.+q.y*.75,w1=vn(vec2(a*260.,q.z*11.)),w2=vn(vec2(a*1100.+9.,q.z*26.)),rg=.5+.5*sin(a*1500.+w1*7.+q.z*9.),po=smoothstep(.70,.86,vn(vec2(a*2300.+3.,q.z*75.)));
          mc=mix(vec3(.052,.022,.0095),vec3(.205,.104,.047),sat(.10+.42*w1+.42*rg))*(.78+.40*w2)*(1.-.55*po);mr=.33+.10*w2+.22*po;N=normalize(N+mat3(modelMatrix)*vec3((w2-.5)*.10+(rg-.5)*.05,0.,0.)/max(length(mat3(modelMatrix)[0]),1e-4));}
        #endif
        #ifdef HI
        // 超细纤维巾：细密的绒圈
        if(abs(k.y-.72)<.004){vec2 q=vL.xz*1.9;vec3 p=nap(q,fl*1.35/PT);N=normalize(N-(normalize(mat3(modelMatrix)*vec3(1.,0.,0.))*p.y+normalize(mat3(modelMatrix)*vec3(0.,0.,1.))*p.z)*1.5);mc*=mix(.34,1.32,p.x);}
        #endif
        // 用着的刷子：毛尖、板沿裹着沫，一团一团的；板面一层水，挂着小水珠
        float sf=0.,s2=.5,hb=0.;if(k.z>0.){vec2 q=vL.xz+vL.y*vec2(.55,.35);float s1=vn(q*150.);s2=vn(q*430.+7.)*.6+vn(q*1100.+3.)*.4;sf=smoothstep(-.10,.10,k.z*1.12-.06-(s1*.62+s2*.38));N=normalize(N+(normalize(mat3(modelMatrix)*vec3(1.,0.,0.))*(vn(q*820.+3.)-.5)+normalize(mat3(modelMatrix)*vec3(0.,0.,1.))*(vn(q*820.+31.)-.5))*1.1*sf);
          if(k.y<.01){vec3 b=textureLod(tBeads,vL.xz*4.6+.3,max(0.,log2(max(fl,1e-6)*4710.))).rgb;float bm=smoothstep(.10,.30,b.b)*(1.-sf)*smoothstep(.10,.14,k.z);vec2 bn=(b.rg*2.-1.)*1.5*bm;N=normalize(N+normalize(mat3(modelMatrix)*vec3(1.,0.,0.))*bn.x+normalize(mat3(modelMatrix)*vec3(0.,0.,1.))*bn.y);mr=min(mr,.26);hb=bm*pow(sat(dot(reflect(-V,N),normalize(vec3(.25,.9,.35)))),14.);}}
        vec3 R=reflect(-V,N);float nv=sat(dot(N,V)),F=mix(.04,.7,k.x)+.9*pow(1.-nv,5.)*pow(1.-mr*.9,1.6);
        vec3 E=irr(vW,N);float hn=length(fwidth(normalize(vN))),ra=mix(mr,min(.80,m.a+hn*.85),k.x);
        #ifdef INTERIOR
        E=mix(vec3(dot(E,vec3(.3,.5,.2))),E,.12)*2.1;
        #endif
        float fz=k.y>0.?texture(tGrime,vL.xz*9.+vL.y*5.).r:.5;vec3 c=mc*E*(1.-k.x)*(1.+(fz-.5)*.7*step(.01,k.y))+k.y*pow(1.-nv,2.)*m.rgb*E*.8;vec3 sp=envR(vW,R,ra);
        #ifdef INTERIOR
        sp=mix(vec3(dot(sp,vec3(.3,.5,.2))),sp,.15);
        #endif
        c+=(sp+vec3(1.)*hexL1(vW,R,ra*.45+.004)*${LAMP})*F*mix(vec3(1.),m.rgb*1.3,k.x)*(1.-min(1.,k.y));c+=hb*.9*uLamp;c=mix(c,vec3(.90,.91,.92)*(E*(.70+.40*s2)+.05),sf);c*=gv;o=outc(c,mix(.3334,1.,uRct));}` });
export const toolSeed = (U) => [toolM(U)];
// 和工具网格同样顶点格式的一个小三角
export const toolBit = () => { const g = new BufferGeometry(); for (const [k, n] of [['position', 3], ['normal', 3], ['aM', 4], ['aK', 2]]) g.setAttribute(k, new BufferAttribute(new Float32Array(3 * n), n)); g.setIndex(new BufferAttribute(new Uint16Array(3), 1)); return g; };
class Bag {
  constructor() { this.p = []; this.n = []; this.c = []; this.k = []; this.i = []; }
  add(g, m, col, rough = 0.5, metal = 0, fuzz = 0) {
    if (m) g.applyMatrix4(m); const b = this.p.length / 3, P = g.attributes.position, N = g.attributes.normal;
    for (let i = 0; i < P.count; i++) { this.p.push(P.getX(i), P.getY(i), P.getZ(i)); this.n.push(N.getX(i), N.getY(i), N.getZ(i)); this.c.push(...col, rough); this.k.push(metal, fuzz); }
    if (g.index) for (let i = 0; i < g.index.count; i++) this.i.push(b + g.index.getX(i)); else for (let i = 0; i < P.count; i++) this.i.push(b + i); g.dispose(); return this;
  }
  // 从第 n 个点起，按位置写沾沫多少
  soap(n, f) { for (let i = n; i < this.p.length / 3; i++) this.k[i * 2] = -Math.max(0, Math.min(1, f(this.p[i * 3], this.p[i * 3 + 1], this.p[i * 3 + 2]))); }
  mesh(U, defs = {}) {
    const g = new BufferGeometry(), f = (a, s) => new BufferAttribute(new Float32Array(a), s);
    g.setAttribute('position', f(this.p, 3)); g.setAttribute('normal', f(this.n, 3)); g.setAttribute('aM', f(this.c, 4)); g.setAttribute('aK', f(this.k, 2)); g.setIndex(this.p.length / 3 > 65535 ? new BufferAttribute(new Uint32Array(this.i), 1) : new BufferAttribute(new Uint16Array(this.i), 1));
    const m = new Mesh(g, toolM(U, defs));
    m.frustumCulled = false; const u = m.material.uniforms; if (this.hs) u.uHs.value.set(...this.hs); if (this.hd) u.uHd.value.set(...this.hd); if (this.hr) u.uHr.value.set(...this.hr); return m;
  }
}
const T = (x, y, z, rx = 0, ry = 0, rz = 0, s = 1) => new Matrix4().makeRotationFromEuler(new Euler(rx, ry, rz)).scale(new Vector3(s, s, s)).setPosition(x, y, z);
const BLK = [0.018, 0.018, 0.02], STEEL = [0.7, 0.7, 0.72], YEL = [0.75, 0.42, 0.01];
const lathe = (pts, seg = 20) => new LatheGeometry(pts.map(([r, y]) => new Vector2(r, y)), seg);

const tube = (pts, r, n = 20, k = 12) => new TubeGeometry(new CatmullRomCurve3(pts.map((p) => new Vector3(...p))), n, r, k);
// 枪身 + 手柄 + 扳机 + 高压管，y0 为枪身中点
function grip(b, y0) {
  b.add(lathe([[0.0001, -0.092], [0.014, -0.092], [0.022, -0.078], [0.0275, -0.045], [0.0285, 0.02], [0.0275, 0.066], [0.020, 0.084], [0.0001, 0.088]], 20), T(0, y0, 0), YEL, 0.36);
  b.add(lathe([[0.0288, -0.012], [0.0292, -0.010], [0.0292, 0.010], [0.0288, 0.012]], 20), T(0, y0, 0), BLK, 0.5);
  b.add(tube([[0, y0 + 0.045, -0.004], [0, y0 + 0.062, -0.040], [0, y0 + 0.088, -0.092], [0, y0 + 0.108, -0.140]], 0.0185), null, BLK, 0.62);
  for (let k = 0; k < 5; k++) { const f = 0.35 + k * 0.13; b.add(new TorusGeometry(0.0188, 0.0016, 5, 16), T(0, y0 + 0.045 + 0.063 * f, -0.004 - 0.136 * f, 0.42), [0.03, 0.03, 0.032], 0.7); }
  b.add(tube([[0, y0 - 0.005, -0.022], [0, y0 - 0.002, -0.052], [0, y0 + 0.022, -0.082], [0, y0 + 0.050, -0.108]], 0.0042, 12, 8), null, STEEL, 0.25, 1);
  b.add(new CylinderGeometry(0.0145, 0.0145, 0.034, 6), T(0, y0 + 0.114, -0.155, 1.17 + Math.PI / 2), [0.62, 0.45, 0.18], 0.3, 1);
  b.add(tube([[0, y0 + 0.112, -0.150], [0, y0 + 0.122, -0.178]], 0.0105, 3, 10), null, BLK, 0.55);
  hose(b, 56, 10, BLK, 0.55); b.hs = [0, y0 + 0.120, -0.172];
}
// 软管：形状全在顶点着色器里算，这里只铺管壁，弧长参数写进 aK.y（-1..-2）
function hose(b, n, k, col, rough) { const v0 = b.p.length / 3; for (let i = 0; i <= n; i++) for (let j = 0; j <= k; j++) { const t = j / k * Math.PI * 2; b.p.push(Math.cos(t), Math.sin(t), 0); b.n.push(0, 0, 1); b.c.push(...col, rough); b.k.push(0, -1 - i / n); if (i < n && j < k) { const q = v0 + i * (k + 1) + j, r = q + k + 1; b.i.push(q, r, q + 1, q + 1, r, r + 1); } } }
// 与着色器同一条曲线：躲车身时拿来取样。a 起点 q 出口方向 z 终点
const _a = new Vector3(), _b = new Vector3(), _c = new Vector3();
export function hoseAt(out, a, q, z, t, u) { const h = u.uHr.value, L = a.distanceTo(z), s = 1 - t; _a.copy(a); _b.copy(z).sub(a).multiplyScalar(0.10).add(a).addScaledVector(q, h.z + 0.10 * L); _c.copy(a).lerp(z, 0.55); _c.y -= h.w * L; out.set(0, 0, 0).addScaledVector(_a, s * s * s).addScaledVector(_b, 3 * s * s * t).addScaledVector(_c, 3 * s * t * t).addScaledVector(z, t * t * t); out.y = Math.max(0.02, out.y); return out; }
// 约定：枪类工具 +Y 指向后（握把），喷嘴在原点
export function makeLance(U) {
  const b = new Bag();
  b.add(lathe([[0.004, 0], [0.011, 0], [0.012, 0.004], [0.012, 0.030], [0.017, 0.034], [0.017, 0.052], [0.013, 0.056], [0.013, 0.070]]), null, STEEL, 0.18, 1);
  for (let k = 0; k < 3; k++) b.add(new TorusGeometry(0.0168, 0.0016, 6, 20), T(0, 0.038 + k * 0.005, 0, Math.PI / 2), BLK, 0.5);
  b.add(new CylinderGeometry(0.0068, 0.0068, 0.62, 16), T(0, 0.37, 0), STEEL, 0.14, 1);
  b.add(lathe([[0.0001, 0.12], [0.0125, 0.125], [0.0155, 0.14], [0.0155, 0.30], [0.0125, 0.315], [0.0001, 0.32]]), T(0, 0.02, 0), BLK, 0.55);
  for (let k = 0; k < 9; k++) b.add(new TorusGeometry(0.0158, 0.0013, 5, 18), T(0, 0.172 + k * 0.016, 0, Math.PI / 2), [0.03, 0.03, 0.032], 0.7);
  grip(b, 0.74);
  return b.mesh(U);
}
export function makeFoamGun(U) {
  const b = new Bag();
  b.add(lathe([[0.012, 0], [0.024, 0.002], [0.026, 0.05], [0.019, 0.062], [0.017, 0.085], [0.0001, 0.086]]), null, BLK, 0.4); b.add(new TorusGeometry(0.0245, 0.003, 8, 24), T(0, 0.012, 0, Math.PI / 2), YEL, 0.35);
  b.add(new CylinderGeometry(0.013, 0.013, 0.10, 14), T(0, 0.12, 0), [0.62, 0.45, 0.18], 0.25, 1); b.add(new CylinderGeometry(0.017, 0.017, 0.022, 6), T(0, 0.15, 0), [0.62, 0.45, 0.18], 0.3, 1);
  b.add(lathe([[0.0001, -0.265], [0.040, -0.262], [0.047, -0.25], [0.04703, -0.245], [0.04705, -0.243], [0.0471, -0.235], [0.04773, -0.14], [0.048, -0.10], [0.042, -0.065], [0.022, -0.035], [0.022, 0]], 26), T(0, 0.118, -0.030, 1.38), [0.55, 0.60, 0.64], 0.15);
  b.add(lathe([[0.0001, -0.245], [0.0445, -0.243], [0.0485, -0.235], [0.0488, -0.14], [0.0001, -0.14]], 26), T(0, 0.118, -0.030, 1.38), [0.52, 0.22, 0.32], 0.25, 0.002);
  b.add(new CylinderGeometry(0.026, 0.026, 0.03, 20), T(0, 0.116, -0.036, 1.38), BLK, 0.5); b.add(new CylinderGeometry(0.0075, 0.0075, 0.30, 12), T(0, 0.32, 0), STEEL, 0.15, 1);
  grip(b, 0.52);
  return b.mesh(U);
}
// 贴面工具：+Y 为表面法线
// 雪尼尔手套：每根绒条是一小段弯垂的软管，根部压暗、尖部提亮，朝四周倒伏互相叠压
export function makeMitt(U) {
  const b = new Bag(), rnd = (() => { let s = 7; return () => ((s = (s * 16807) % 2147483647) / 2147483647); })(), X = 0.092, Y = 0.025, Z = 0.124, CY = 0.029;
  b.add(new SphereGeometry(1, 24, 12), new Matrix4().makeScale(X * 0.98, Y * 0.95, Z * 0.98).setPosition(0, CY, 0), [0.055, 0.005, 0.008], 0.95, 0, 0.6);
  const noodle = (p, n, out, len, r, s, wet) => {
    const S = 6, K = 7, side = new Vector3().crossVectors(n, out).normalize(), o = b.p.length / 3, c = p.clone(), d = new Vector3().addScaledVector(n, 0.75).addScaledVector(out, 0.75).normalize(), bend = 1.0 + rnd() * 0.7, tw = (rnd() - 0.5) * 0.9, v = new Vector3(), q = new Vector3();
    for (let i = 0; i <= S; i++) { const t = i / S, rr = r * (i === S ? 0.25 : i === S - 1 ? 0.82 : 1) * (1 + 0.10 * Math.sin(i * 2.4 + p.x * 900));
      q.crossVectors(side, d).normalize(); const shade = 0.28 + 0.95 * t ** 0.8;
      for (let k = 0; k < K; k++) { const a = k / K * 6.2832, cx = Math.cos(a), sx = Math.sin(a); v.copy(side).multiplyScalar(cx).addScaledVector(q, sx); b.p.push(c.x + v.x * rr, c.y + v.y * rr, c.z + v.z * rr); if (i === S) v.addScaledVector(d, 2).normalize(); b.n.push(v.x, v.y, v.z);
        const w = wet * t; b.c.push((0.40 * s) * shade * (1 - w) + 0.62 * w, (0.020 * s) * shade * (1 - w) + 0.60 * w, (0.030 * s) * shade * (1 - w) + 0.60 * w, 0.95); b.k.push(0, 0.75); }
      c.addScaledVector(d, len / S); d.addScaledVector(n, -bend / S).addScaledVector(side, tw / S).normalize(); }
    for (let i = 0; i < S; i++) for (let k = 0; k < K; k++) { const A = o + i * K + k, B = o + i * K + (k + 1) % K; b.i.push(A, A + K, B, B, A + K, B + K); }
    const e = o + S * K; for (let k = 1; k < K - 1; k++) b.i.push(e, e + k, e + k + 1);
  };
  const N = 520, G = 2.39996;
  for (let i = 0; i < N; i++) { const y = 1 - (i + 0.5) / N * 1.55, h = Math.sqrt(Math.max(0, 1 - y * y)), a = i * G + (rnd() - 0.5) * 0.5, x = Math.cos(a) * h, z = Math.sin(a) * h;
    const n = new Vector3(x / X, y / Y, z / Z).normalize(), a2 = a + (rnd() - 0.5) * 2.2, out = new Vector3(Math.cos(a2) + x * 1.4, -0.35 * h, Math.sin(a2) + z * 1.4); out.addScaledVector(n, -out.dot(n)).normalize();
    noodle(new Vector3(x * X, CY + y * Y, z * Z).addScaledVector(n, -0.003), n, out, 0.017 + rnd() * 0.008, 0.0052 + rnd() * 0.0012, 0.78 + rnd() * 0.45, y < 0.15 ? 0.95 * rnd() ** 0.5 : Math.max(0, Math.sin(x * 5 + 1) * Math.sin(z * 4.3 + 2) - 0.35 + rnd() * 0.4) * 1.3); }
  // 松紧袖口
  const cuff = []; for (let i = 0; i <= 14; i++) { const t = i / 14; cuff.push([0.040 + 0.006 * Math.sin(t * 3.1) + (i % 2) * 0.0016, t * 0.062]); } cuff.push([0.036, 0.061], [0.034, 0.02]);
  cuff.push([0.030, 0.030], [0.0001, 0.030]);
  b.add(lathe(cuff, 30), new Matrix4().makeRotationX(Math.PI / 2 - 0.30).scale(new Vector3(1.15, 1, 0.62)).setPosition(0, CY + 0.004, Z * 0.86), [0.045, 0.045, 0.05], 0.95, 0, 0.5);
  return b.mesh(U);
}
// 吸尘扒头：扁口 -> 圆管放样，软管沿弧长起伏成均匀的螺纹；全部哑光黑塑料
export function makeVac(U) {
  const b = new Bag(), K = 40, grid = (rows, fn, col, rough) => {
    const P = [], I = []; for (let i = 0; i <= rows; i++) for (let k = 0; k <= K; k++) P.push(...fn(i / rows, k / K * 6.28318531, i)); for (let i = 0; i < rows; i++) for (let k = 0; k < K; k++) { const a = i * (K + 1) + k; I.push(a, a + K + 1, a + 1, a + 1, a + K + 1, a + K + 2); }
    const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(P), 3)); g.setIndex(I); g.computeVertexNormals(); const N = g.attributes.normal; for (let i = 0; i <= rows; i++) { const a = i * (K + 1), c = a + K, n = [0, 1, 2].map((q) => N.array[a * 3 + q] + N.array[c * 3 + q]), l = Math.hypot(...n) || 1; N.setXYZ(a, n[0] / l, n[1] / l, n[2] / l); N.setXYZ(c, n[0] / l, n[1] / l, n[2] / l); } b.add(g, null, col, rough); };
  const sp = (a, e) => Math.sign(a) * Math.abs(a) ** e, ss = (t) => t * t * (3 - 2 * t), PL = [0.150, 0.155, 0.165];
  // 吸口裙边（浅灰植绒条）与扁口外壳；后倾 -0.38 弧度接到软管
  const loft = (t, a) => { const q = ss(Math.min(1, t * 1.02)), ex = 0.34 + 0.66 * q, X = 0.060 * (1 - q) + 0.0185 * q, Z = 0.0165 * (1 - q) + 0.0185 * q, y = 0.007 + t * 0.112, back = -0.034 * t * t; return [sp(Math.cos(a), ex) * X, y, sp(Math.sin(a), ex) * Z + back]; };
  grid(22, loft, PL, 0.62);
  grid(4, (t, a) => [sp(Math.cos(a), 0.34) * (0.0605 + 0.0012 * Math.sin(t * 3.14)), t * 0.0085, sp(Math.sin(a), 0.34) * (0.0170 + 0.0012 * Math.sin(t * 3.14))], [0.060, 0.060, 0.063], 0.95);
  b.add(new TorusGeometry(0.0205, 0.0036, 12, 40), new Matrix4().makeRotationX(Math.PI / 2 - 0.42).setPosition(0, 0.118, -0.033), [0.62, 0.40, 0.015], 0.40);
  // 15 厘米带两道凸环的硬质握管，之后是波纹软管，弯到画面右下角外
  const c = new CatmullRomCurve3([[0, 0.112, -0.030], [0, 0.150, -0.048], [0, 0.205, -0.075], [0, 0.248, -0.099]].map((p) => new Vector3(...p)), false, 'centripetal'), len = c.getLength(), M = 48, F = c.computeFrenetFrames(M, false), S = c.getSpacedPoints(M);
  grid(M, (t, a, i) => { const d = t * len, r = 0.0182 + 0.0030 * Math.max(0, 1 - ((d - 0.012) / 0.010) ** 4) + 0.0046 * Math.max(0, 1 - ((d - len + 0.014) / 0.015) ** 6), n = F.normals[i], q = F.binormals[i], p = S[i]; return [p.x + (n.x * Math.cos(a) + q.x * Math.sin(a)) * r, p.y + (n.y * Math.cos(a) + q.y * Math.sin(a)) * r, p.z + (n.z * Math.cos(a) + q.z * Math.sin(a)) * r]; }, [0.017, 0.017, 0.018], 0.66);
  hose(b, 72, 18, [0.017, 0.017, 0.018], 0.66); b.hs = [0, 0.245, -0.097]; b.hd = [0, 0.873, -0.488]; b.hr = [0.0198, 88, 0.05, 0.10];
  return b.mesh(U);
}
// 塑料铲刀：宽薄刀片贴地、短柄上扬，刀口朝 -Z，刃上堆着刚刮下来的泥
export function makeScraper(U) {
  const b = new Bag(), rnd = (() => { let s = 23; return () => ((s = (s * 16807) % 2147483647) / 2147483647); })(), R = 0.62, c = Math.cos(R), s = Math.sin(R), at = (l) => [0.003 + s * l, -0.050 + c * l], K = 30;
  const plate = (l0, l1, w0, w1, h, col, ro) => { const g = new SphereGeometry(1, K, K >> 1), p = g.attributes.position, e = (v, q) => Math.sign(v) * Math.abs(v) ** q; for (let i = 0; i < p.count; i++) { const x = e(p.getX(i), 0.22), y = e(p.getY(i), 0.45), z = e(p.getZ(i), 0.22), t = (z + 1) / 2, l = l0 + (l1 - l0) * t, w = w0 + (w1 - w0) * t, [Y, Z] = at(l), H = h * (0.35 + 0.65 * Math.min(1, t * 2.5)); p.setXYZ(i, x * w, Y + c * y * H, Z - s * y * H); } g.computeVertexNormals(); b.add(g, null, col, ro); };
  plate(0, 0.052, 0.064, 0.060, 0.0016, [0.56, 0.53, 0.45], 0.36); plate(0.046, 0.066, 0.0615, 0.054, 0.0062, [0.62, 0.40, 0.015], 0.34);
  const P = (l, k = 0) => { const [y, z] = at(l); return [0, y + k * c, z - k * s]; };
  const C = new CatmullRomCurve3([P(0.060), P(0.080, 0.002), P(0.115, 0.004), P(0.165, 0.002), P(0.200, -0.004)].map((p) => new Vector3(...p))); b.add(new TubeGeometry(C, 26, 0.0135, 24), null, [0.022, 0.022, 0.024], 0.62);
  // 尾盖比握把粗一圈，边上收圆角：一样粗的话两个多面体互相穿，交界是一圈锯齿
  { const o = C.getPointAt(0.955), q = C.getTangentAt(0.98), g = lathe([[0.0128, -0.0002], [0.0140, 0.0001], [0.0148, 0.0009], [0.0151, 0.0022], [0.0151, 0.0060], [0.0147, 0.0092], [0.0133, 0.0124], [0.0108, 0.0148], [0.0073, 0.0163], [0.0036, 0.0170], [0.00001, 0.0172]], 36); g.applyQuaternion(new Quaternion().setFromUnitVectors(new Vector3(0, 1, 0), q)); b.add(g, T(o.x, o.y, o.z), [0.62, 0.40, 0.015], 0.34); }
  for (let k = 0; k < 8; k++) { const [x, y, z] = P(0.094 + k * 0.011, 0.0035); b.add(new TorusGeometry(0.0138, 0.0012, 6, 20), T(x, y, z, R - Math.PI / 2 + Math.PI / 2 * 0), [0.03, 0.03, 0.032], 0.8); }
  for (let i = 0; i < 70; i++) { const u = rnd() * 2 - 1, r = 0.0035 + rnd() ** 2 * 0.0095, l = 0.004 + rnd() ** 1.6 * 0.026, [y, z] = at(l), g = new SphereGeometry(r, 9, 7), q = g.attributes.position; for (let k = 0; k < q.count; k++) { const f = 0.78 + 0.34 * Math.abs(Math.sin(q.getX(k) * 700 + i) * Math.cos(q.getZ(k) * 610 + q.getY(k) * 480)); q.setXYZ(k, q.getX(k) * f * 1.25, q.getY(k) * f, q.getZ(k) * f); } g.computeVertexNormals(); b.add(g, T(u * 0.060, y + r * 0.45, z - r * 0.35), [0.085, 0.058, 0.035], 0.42); }
  return b.mesh(U);
}
// 刷毛根部挤出来的沫：细碎、哑光、互相挤在一起，大小差得开，不能像一圈珠子
const suds = (b, rnd, n, r0, r1, at) => { const n0 = b.p.length / 3; for (let i = 0; i < n; i++) { const r = r0 + rnd() ** 3 * r1, g = new SphereGeometry(r, 9, 7), p = g.attributes.position, s = rnd() * 9; for (let k = 0; k < p.count; k++) { const x = p.getX(k) / r, y = p.getY(k) / r, z = p.getZ(k) / r, f = 0.72 + 0.46 * Math.abs(Math.sin(x * 2.9 + s) * Math.cos(z * 2.6 + y * 2.1 + s * 1.7)); p.setXYZ(k, x * r * f * 1.25, y * r * f * 0.9, z * r * f * 1.25); } g.computeVertexNormals(); const [x, y, z] = at(rnd() * 6.283, rnd(), rnd()); b.add(g, T(x, y, z), [0.86, 0.86, 0.865], 0.97, 0, 0.22); } b.soap(n0, () => 1); };
// 马毛板刷：胡桃木手板 + 植毛束，+Y 为表面法线，长轴沿 Z
export function makeBrush(U) {
  const b = new Bag(), rnd = (() => { let s = 3; return () => ((s = (s * 16807) % 2147483647) / 2147483647); })(), X = 0.030, Z = 0.072, up = new Vector3(0, 1, 0);
  // 手板：跑道形截面，上沿大圆角、侧面一道指槽
  const L = [[0.94, 0], [1, 0.0015], [1, 0.006], [0.965, 0.0095], [0.975, 0.013], [0.99, 0.016], [0.95, 0.0215], [0.90, 0.0238], [0.84, 0.0255], [0.77, 0.02655], [0.69, 0.0274], [0.60, 0.0280], [0.50, 0.02845], [0.40, 0.02877], [0.30, 0.0290], [0.20, 0.02916], [0.10, 0.02926], [0.001, 0.0293]], K = 56, P = [], I = [];
  for (const [s, y] of L) for (let k = 0; k < K; k++) { const a = k / K * 6.28319, c = Math.cos(a), t = Math.sin(a), e = 1 - (1 - s) * X / Z; P.push(Math.sign(c) * Math.abs(c) ** 0.8 * X * s, 0.024 + y, Math.sign(t) * Math.abs(t) ** 0.72 * Z * (s < 0.5 ? s : e)); }
  for (let i = 0; i < L.length - 1; i++) for (let k = 0; k < K; k++) { const A = i * K + k, B = i * K + (k + 1) % K; I.push(A, A + K, B, B, A + K, B + K); }
  const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(P), 3)); g.setIndex(I); g.computeVertexNormals(); b.add(g, null, [0.150, 0.072, 0.032], 0.52); const n0 = b.p.length / 3;
  // 毛束：深棕根、浅色尖，外圈外撇；边缘挂着泡沫
  for (let iz = -9; iz <= 9; iz++) for (let ix = -4; ix <= 4; ix++) { const x = (ix + (iz & 1) * 0.5) / 4.6, z = iz / 9.6; if (Math.abs(x) ** 2.4 + Math.abs(z) ** 3 > 0.97) continue; for (let j = 0; j < 5; j++) {
    const d = new Vector3(x * 0.30 + (rnd() - 0.5) * 0.18, -1, z * 0.22 + (rnd() - 0.5) * 0.18).normalize(), h = 0.0235 + rnd() * 0.002, f = rnd(), q = new Quaternion().setFromUnitVectors(up, d); b.add(new CylinderGeometry(0.0010, 0.00075, h, 3, 1, true), new Matrix4().compose(new Vector3(x * X * 0.90 + (rnd() - 0.5) * 0.003, 0.0245, z * Z * 0.94 + (rnd() - 0.5) * 0.003).addScaledVector(d, h / 2), q, new Vector3(1, 1, 1)), [0.10 + f * 0.09, 0.062 + f * 0.06, 0.035 + f * 0.04], 0.75, 0, 0.35); } }
  b.soap(n0, (x, y) => 0.96 - y / 0.021);
  suds(b, rnd, 150, 0.0016, 0.0040, (a, u, v) => [Math.cos(a) * X * (0.98 + u * 0.16), 0.0015 + v * v * 0.012, Math.sin(a) * Z * (0.98 + u * 0.08)]);
  return b.mesh(U);
}
// 轮毂长柄刷：包胶握把 + 弯颈 + 植毛刷头，握把朝 +Z 上扬
export function makeWheelBrush(U) {
  const b = new Bag(), rnd = (() => { let s = 11; return () => ((s = (s * 16807) % 2147483647) / 2147483647); })(), up = new Vector3(0, 1, 0), X = 0.024, Z = 0.043;
  b.add(block(X, 0.0085, Z, 0.55, 32), T(0, 0.036, 0), [0.030, 0.030, 0.033], 0.42);
  b.add(tube([[0, 0.040, 0.030], [0, 0.047, 0.056], [0, 0.066, 0.092], [0, 0.092, 0.130]], 0.0082, 24, 14), null, [0.030, 0.030, 0.033], 0.42);
  b.soap(0, (x, y, z) => 0.27 + 0.62 * Math.max(0, Math.min(1, (0.0385 - y) / 0.009)) - 0.25 * Math.max(0, Math.min(1, (z - 0.040) / 0.012)));
  b.add(tube([[0, 0.088, 0.124], [0, 0.112, 0.160], [0, 0.150, 0.220], [0, 0.178, 0.268]], 0.0142, 26, 18), null, [0.020, 0.020, 0.022], 0.72);
  b.add(tube([[0, 0.085, 0.120], [0, 0.093, 0.132]], 0.0156, 4, 18), null, [0.62, 0.40, 0.015], 0.34); b.add(new SphereGeometry(0.0155, 18, 12), T(0, 0.180, 0.271), [0.62, 0.40, 0.015], 0.34);
  for (let k = 0; k < 11; k++) { const f = k / 10; b.add(new TorusGeometry(0.0146, 0.0012, 6, 20), T(0, 0.103 + f * 0.063, 0.146 + f * 0.102, Math.PI - 0.55 + 1.57 * 0), [0.028, 0.028, 0.030], 0.8); }
  const n0 = b.p.length / 3; for (let iz = -8; iz <= 8; iz++) for (let ix = -4; ix <= 4; ix++) { const x = (ix + (iz & 1) * 0.5) / 4.5, z = iz / 8.4; if (x * x + Math.abs(z) ** 2.6 > 1) continue; for (let j = 0; j < 6; j++) { const d = new Vector3(x * 0.42 + (rnd() - 0.5) * 0.22, -1, z * 0.34 + (rnd() - 0.5) * 0.22).normalize(), h = 0.031 + rnd() * 0.003, f = rnd(), q = new Quaternion().setFromUnitVectors(up, d); b.add(new CylinderGeometry(0.0009, 0.0007, h, 3, 1, true), new Matrix4().compose(new Vector3(x * X * 0.88, 0.032, z * Z * 0.90).addScaledVector(d, h / 2), q, new Vector3(1, 1, 1)), f > 0.72 ? [0.34, 0.34, 0.35] : [0.045 + f * 0.03, 0.045 + f * 0.03, 0.05 + f * 0.03], 0.7, 0, 0.35); } }
  b.soap(n0, (x, y) => 1 - y / 0.027);
  suds(b, rnd, 130, 0.0014, 0.0034, (a, u, v) => [Math.cos(a) * X * (1.22 + u * 0.28), 0.002 + v * v * 0.012, Math.sin(a) * Z * (1.10 + u * 0.18)]);
  const m = b.mesh(U); m.userData.spine = [[0, 0.050, 0.062], [0, 0.080, 0.113], [0, 0.112, 0.160], [0, 0.146, 0.214], [0, 0.180, 0.271]]; return m;
}
// 对折的超细纤维巾：四层圆边叠片，折边一侧连续、另一侧错层
export function makeCloth(U, col) {
  const b = new Bag(), nx = 40, nz = 36;
  for (let L = 0; L < 4; L++) { const P = [], I = [], X = 0.092 - L * 0.0022, Z = 0.080 - L * 0.0030, y0 = L * 0.0072, ox = Math.sin(L * 2.1) * 0.0035, oz = L % 2 ? -0.003 : 0.002, c = [col[0] * (1 + L * 0.05), col[1] * (1 + L * 0.05), col[2] * (1 + L * 0.05)];
    for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) { const u = i / nx * 2 - 1, v = j / nz * 2 - 1, su = Math.sign(u) * (1 - (1 - Math.abs(u)) ** 1.6), sv = Math.sign(v) * (1 - (1 - Math.abs(v)) ** 1.6), m = Math.max(Math.abs(su), Math.abs(sv)), e = Math.max(0, 1 - m ** 9), rr = 1 - 0.10 * (Math.abs(su) * Math.abs(sv)) ** 5;
      const wr = (0.0040 * Math.sin(su * 3.1 + sv * 2.2 + L * 0.5) + 0.0026 * Math.sin(su * 7.5 - sv * 4.1 + L * 0.9) + 0.0045 * Math.exp(-(((su * 0.8 + sv * 0.6 - 0.2) / 0.16) ** 2))) * (0.35 + 0.22 * L);
      P.push((su * X + ox + 0.004 * Math.sin(sv * 4 + L)) * rr, y0 + 0.0078 * Math.sqrt(e) + wr * e + 0.001, (sv * Z + oz + 0.003 * Math.sin(su * 5 + L * 1.3)) * rr); }
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i; I.push(a, a + nx + 1, a + 1, a + 1, a + nx + 1, a + nx + 2); }
    const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(P), 3)); g.setIndex(I); g.computeVertexNormals(); b.add(g, null, c, 0.95, 0, 0.72); }
  return b.mesh(U);
}
// 圆角块：超椭球，e 越小棱角越方
const block = (X, Y, Z, e = 0.35, seg = 28) => { const g = new SphereGeometry(1, seg, seg >> 1), p = g.attributes.position, s = (v) => Math.sign(v) * Math.abs(v) ** e; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), h = Math.hypot(x, z) || 1, cy = s(y); p.setXYZ(i, s(x / h) * X * Math.min(1, h ** e), cy * Y, s(z / h) * Z * Math.min(1, h ** e)); } g.computeVertexNormals(); return g; };
// 轮胎蜡海绵：吸饱了蜡的弧面海绵块 + 硬质握柄，+Y 为表面法线
export function makePad(U) {
  const b = new Bag(), rnd = (() => { let s = 5; return () => ((s = (s * 16807) % 2147483647) / 2147483647); })();
  b.add(block(0.026, 0.017, 0.056, 0.42, 40), T(0, 0.017, 0), [0.030, 0.030, 0.034], 0.95, 0, 0.55); b.add(block(0.0255, 0.004, 0.0555, 0.4, 40), T(0, 0.004, 0), [0.010, 0.010, 0.012], 0.12);
  b.add(block(0.0185, 0.0055, 0.046, 0.45, 40), T(0, 0.037, 0), [0.62, 0.40, 0.015], 0.32); b.add(block(0.0112, 0.015, 0.038, 0.55, 32), T(0, 0.052, 0), [0.62, 0.40, 0.015], 0.32); b.add(block(0.0115, 0.004, 0.026, 0.6, 24), T(0, 0.064, 0), BLK, 0.6);
  for (let i = 0; i < 60; i++) { const a = rnd() * 6.283, r = 0.0012 + rnd() * 0.0016; b.add(new SphereGeometry(r, 6, 5), T(Math.sign(Math.cos(a)) * Math.abs(Math.cos(a)) ** 0.42 * 0.0255, 0.007 + rnd() * 0.022, Math.sign(Math.sin(a)) * Math.abs(Math.sin(a)) ** 0.42 * 0.0555), [0.012, 0.012, 0.014], 0.9); }
  return b.mesh(U);
}
// 扳机喷壶：喷嘴在原点，+Y 朝后，瓶身垂向 -Z
export function makeSpray(U) {
  const b = new Bag(), RED = [0.42, 0.012, 0.016], WH = [0.62, 0.63, 0.64], X = Math.PI / 2;
  b.add(lathe([[0.0025, 0], [0.0085, 0.0005], [0.0098, 0.003], [0.0098, 0.013], [0.0075, 0.016], [0.0075, 0.022]], 24), null, RED, 0.35);
  b.add(block(0.0125, 0.036, 0.0145, 0.45), T(0, 0.052, 0.003), WH, 0.38); b.add(block(0.0105, 0.016, 0.019, 0.5), T(0, 0.074, -0.012), WH, 0.38);
  b.add(tube([[0, 0.030, -0.010], [0, 0.026, -0.030], [0, 0.030, -0.052], [0, 0.040, -0.070]], 0.0052, 16, 10), null, RED, 0.4, 0, 0.005);
  b.add(new CylinderGeometry(0.0165, 0.0165, 0.024, 28), T(0, 0.074, -0.036, X), RED, 0.42); for (let k = 0; k < 14; k++) b.add(new BoxGeometry(0.0022, 0.022, 0.0016), new Matrix4().makeRotationX(X).multiply(new Matrix4().makeRotationY(k / 14 * 6.283)).multiply(new Matrix4().makeTranslation(0, 0, 0.0168)).premultiply(new Matrix4().makeTranslation(0, 0.074, -0.036)), RED, 0.5);
  // 瓶身、标签、色条在同样的高度上分段：放低压到地面时三层一起变形，里层不会从外层里顶出来
  const at = (r, ...y) => y.map((v) => [r, v]);
  b.add(lathe([[0.0001, -0.250], [0.036, -0.250], [0.0415, -0.244], ...at(0.0425, -0.232, -0.215, -0.213, -0.196, -0.195, -0.182, -0.181, -0.130, -0.128, -0.115), [0.040, -0.098], [0.030, -0.076], [0.0175, -0.060], [0.0165, -0.046]], 36), T(0, 0.074, 0, X), [0.23, 0.018, 0.085], 0.16);
  b.add(lathe([[0.0428, -0.215], ...at(0.0444, -0.213, -0.196, -0.195, -0.182, -0.181, -0.130), [0.0428, -0.128]], 36), T(0, 0.074, 0, X), [0.70, 0.70, 0.69], 0.45, 0.002); b.add(lathe([[0.0440, -0.196], ...at(0.0458, -0.195, -0.182), [0.0440, -0.181]], 36), T(0, 0.074, 0, X), [0.03, 0.03, 0.032], 0.5, 0.004);
  return b.mesh(U);
}
