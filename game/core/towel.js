import { BufferAttribute, BufferGeometry, DoubleSide, GLSL3, Mesh, ShaderMaterial, Vector2, Vector3, Vector4 } from 'three';
import { COMMON, ENV, HID, LAMP } from './glsl.js';

// 吸水大毛巾：9×9 个控制点沿车身表面一步步「走」出去，走空了就垂下来；
// 着色器里用三次 B 样条铺成软布，再叠上推挤出来的褶皱、对折的两层厚边和扭绳绒面。
const N = 9, C = 4, HX = 0.290, HZ = 0.235, ROW = N + 2, up = new Vector3(0, 1, 0), dn = new Vector3(0, -1, 0);

export function makeTowel(U) {
  const nx = 60, nz = 52, P = [], I = []; for (let L = 0; L < 2; L++) { const b = P.length / 3; for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) { const e = (t) => Math.sign(t) * (1 - (1 - Math.abs(t)) ** 1.55); P.push(e(i / nx * 2 - 1), e(j / nz * 2 - 1), L); } for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = b + j * (nx + 1) + i; I.push(a, a + nx + 1, a + 1, a + 1, a + nx + 1, a + nx + 2); } }
  const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(P), 3)); g.setIndex(I);
  const m = new Mesh(g, new ShaderMaterial({ glslVersion: GLSL3, side: DoubleSide, defines: { ...U.defines }, uniforms: { ...U.shared, uNear: { value: 0 }, uSway: { value: new Vector3() }, uP: { value: Array.from({ length: ROW * ROW }, () => new Vector3()) }, uMv: { value: new Vector2() }, uSt: { value: new Vector4(0, 0, 0, 0) } },
    vertexShader: `uniform float uNear;uniform vec3 uP[${ROW * ROW}];uniform vec2 uMv;uniform vec4 uSt;out vec3 vW,vN,vT;out vec4 vC;out float vR;
vec3 B,S,D;
void surf(vec2 st){vec2 x=(st*.5+.5)*${(N - 1).toFixed(1)}+1.,i=clamp(floor(x),1.,${(N - 1).toFixed(1)}),f=x-i,g=1.-f,f2=f*f,f3=f2*f;
  vec2 w[4],d[4];w[0]=g*g*g/6.;w[1]=(3.*f3-6.*f2+4.)/6.;w[2]=(-3.*f3+3.*f2+3.*f+1.)/6.;w[3]=f3/6.;d[0]=-.5*g*g;d[1]=1.5*f2-2.*f;d[2]=-1.5*f2+f+.5;d[3]=.5*f2;
  B=S=D=vec3(0.);int a=int(i.x)-1,b=int(i.y)-1;for(int q=0;q<4;q++){vec3 r=vec3(0.),t=vec3(0.);for(int k=0;k<4;k++){vec3 p=uP[(b+q)*${ROW}+a+k];r+=p*w[k].x;t+=p*d[k].x;}B+=r*w[q].y;S+=t*w[q].y;D+=r*d[q].y;}}
float rg(float x,float w){return exp(-x*x/(w*w));}
// 褶皱：静止时几道压不平的旧折痕；推着走时前沿堆出横褶、后沿拉出放射状的绷纹
float wrk(vec2 c,float L){float r2=dot(c,c),press=1.-.88*exp(-r2/.0078),sp=length(uMv);
  float h=.0150*rg(c.x*.82+c.y*.57-.105+.018*sin(c.y*19.+L),.031)+.0120*rg(c.x*.45-c.y*.89-.105+.016*sin(c.x*15.),.034)+.0135*rg(c.x*.96+c.y*.28+.150+.020*sin(c.y*14.+1.),.036)+.0100*rg(c.x*.20+c.y*.98-.150+.014*sin(c.x*17.+2.),.030)+.0045*sin(c.x*27.+c.y*11.+L*1.7)*sin(c.y*23.-c.x*9.);
  if(sp>.01){vec2 v=uMv/sp;float a=dot(c,v),b=dot(c,vec2(-v.y,v.x)),s=min(sp,1.);
    float fr=smoothstep(.03,.20,a),y=.5+.5*sin(a*84.+2.6*sin(b*13.+1.)+1.2*sin(b*29.)+L);h=mix(h,h*.6,s*fr)+s*fr*(.0190*y*y+.004*sin(b*30.+a*26.));
    float bk=smoothstep(-.075,-.21,a),z=.5+.5*sin(b/(abs(a)*.55+.07)*6.5+.6);h=mix(h,h*.45,s*bk)+s*bk*.0100*z*z;}
  return h*press;}
float hgt(vec2 st,float L){vec2 hs=vec2(${HX},${HZ});float m=max(abs(st.x),abs(st.y)),e=sqrt(max(0.,1.-pow(m,14.)));vec2 c=st*hs;
  // 边角微微翘起
  float cr=smoothstep(.55,1.,abs(st.x))*smoothstep(.55,1.,abs(st.y));
  return L*.0062+.0068*e+wrk(c,L)*(.35+.65*e)*(.75+.35*L)+cr*.010*(1.+L)+uSt.y*.02*dot(st,st);}
void main(){float L=position.z;vec2 st=position.xy,hs=vec2(${HX},${HZ});float a=pow(abs(st.x)*abs(st.y),8.)*.045;st*=1.-a;st+=vec2(.030*sin(st.y*3.7+L*.6)+.016*sin(st.y*9.+2.),.036*sin(st.x*4.4+.8+L*.5)+.018*sin(st.x*10.))*vec2(st.x*st.x,st.y*st.y)*sign(st);{float sp=length(uMv);if(sp>.01){vec2 v=uMv/sp;float a=dot(st,v);st-=v*a*(.10+.07*sin(dot(st,vec2(-v.y,v.x))*5.+1.))*min(sp,1.)*smoothstep(-.4,.6,a);}}st*=mix(1.,.972,L);st+=L*vec2(.010,-.008);
  surf(st);vec3 nb=normalize(cross(D,S));const float e=.012;float h=hgt(st,L),hx=(hgt(st+vec2(e,0.),L)-h)/(e*hs.x),hz=(hgt(st+vec2(0.,e),L)-h)/(e*hs.y);vec3 tx=normalize(S),tz=normalize(D);
  vR=wrk(st*hs,L);vN=normalize(nb-tx*clamp(hx,-3.,3.)-tz*clamp(hz,-3.,3.));vT=tx;vec4 w=modelMatrix*vec4(B+nb*h,1.);w.y=max(w.y,.012);vW=w.xyz;vC=vec4(st*hs,min(hs.x*(1.-abs(st.x)),hs.y*(1.-abs(st.y))),L);
  vec4 q=viewMatrix*w;gl_Position=projectionMatrix*q;float z=q.z*(1.-uNear);gl_Position.z=(projectionMatrix[2][2]*z+projectionMatrix[3][2])/-z*gl_Position.w;}`,
    fragmentShader: `precision highp float;in vec3 vW,vN,vT;in vec4 vC;in float vR;out vec4 o;uniform vec4 uSt;${COMMON}${ENV}${HID}const float PT=.0056;
// 扭绳绒圈：一粒粒倒向同一侧的短绳绒，错行排布，彼此叠压，圈身带斜向捻纹
float loop1(vec2 p,vec2 id){vec2 r=h22(id+7.3),q=p-(r-.5)*vec2(.44,.62);float a=.50+(r.x-.5)*1.15,c=cos(a),n=sin(a);q=vec2(c*q.x+n*q.y,-n*q.x+c*q.y);float y=max(abs(q.y)-.52,0.),d=(q.x*q.x+y*y)/.30;if(d>=1.)return 0.;float tw=abs(fract(q.y*1.55+q.x*1.1+r.y)-.5)*2.;return sqrt(1.-d)*(.78+.22*smoothstep(.0,.5,tw))*(.66+.42*r.y);}
float pile(vec2 c){vec2 p=c/vec2(PT,PT*1.55);p.x+=.35*vn(c*34.);float m=0.;for(int k=-1;k<2;k++){float i=floor(p.x)+float(k),y=p.y+.5*mod(i,2.)+h11(i)*.3,j=floor(y);vec2 q=vec2(p.x-i-.5,(y-j-.5)*1.55);m=max(m,loop1(q,vec2(i,j)));m=max(m,loop1(q-vec2(0.,q.y>0.?1.55:-1.55),vec2(i,j+(q.y>0.?1.:-1.))));}return m;}
void main(){if(hid())discard;vec3 V=normalize(cameraPosition-vW),N=normalize(vN);if(dot(N,V)<0.&&!gl_FrontFacing)N=-N;vec2 c=vC.xy;float L=vC.w;vec3 X=normalize(vT-N*dot(vT,N)),Z=cross(X,N);
  float fw=max(length(DX(c)),length(DY(c)))/PT,fd=1.-smoothstep(.22,.62,fw);const float e=.0006;
  float h=.62,gx=0.,gz=0.;if(fd>.01){h=pile(c);gx=(pile(c+vec2(e,0.))-h)*fd;gz=(pile(c+vec2(0.,e))-h)*fd;h=mix(.62,h,fd);}
  // 倒绒：手掌抹过的方向不同，绒面一片深一片浅
  float np=vn(c*vec2(17.,13.)+3.)*.6+vn(c*41.+9.)*.4,wt=smoothstep(.05,.75,uSt.x*1.7-length(c*vec2(1.,1.15))*2.6+(vn(c*13.+5.)-.5)*.30)*.85;
  vec3 col=mix(vec3(.105,.185,.290),vec3(.155,.250,.370),np);col*=mix(1.,.46,wt);float ro=mix(.95,.62,wt),fz=1.;
  // 缎面包边与明线
  float ed=vC.z,hem=1.-smoothstep(.0082,.0090,ed);if(hem>0.){float wv=.5+.5*sin((c.x+c.y)*2600.)*(1.-smoothstep(.1,.5,fw*2.));vec3 hc=mix(vec3(.040,.060,.092),vec3(.060,.088,.130),wv);col=mix(col,hc,hem);h=mix(h,.95-.35*smoothstep(.006,.0085,ed),hem);gx*=1.-hem;gz*=1.-hem;fz=1.-hem;ro=mix(ro,.5,hem);}
  float al=abs(ed-.0066),aw=max(.0007,fw*PT*.6),st=(1.-smoothstep(aw*.6,aw*1.3,al))*smoothstep(.25,.4,abs(fract((abs(c.x)>abs(c.y)*${(HX / HZ).toFixed(3)}?c.y:c.x)/.0046)-.5)*2.)*min(1.,.0011/aw);col=mix(col,vec3(.60,.38,.03),st*.85);
  vec3 Np=normalize(N-(X*gx+Z*gz)*1.35);float nv=sat(dot(N,V)),ao=mix(.26,1.16,h)*mix(1.,.80,(1.-L)*smoothstep(.02,.0,ed));
  ao*=mix(.62,1.06,smoothstep(-.002,.013,vR));vec3 E=irr(vW,Np);float lit=.62+.52*dot(Np,vec3(.23,.88,.0))+.22*nv;vec3 k=col*E*lit*ao;k+=fz*col*E*(.9*pow(1.-nv,2.5)+.10)*(1.-.6*wt);
  vec3 R=reflect(-V,Np);k+=(envR(vW,R,ro)+hexL1(vW,R,ro*.45+.004)*${LAMP})*(.012+.30*pow(1.-nv,5.))*mix(.25,1.,max(wt*.8,1.-fz))*ao;o=outc(k,1.);}` })); m.material.top = true;
  m.frustumCulled = false; const A = (n) => Array.from({ length: n }, () => new Vector3());
  m.userData.st = { q: A(N * N), d: A(N * N), lf: new Float32Array(N * N), up: new Float32Array(N * N), odd: 0, risk: 0, t: A(N * N), r: A(N * N), b: A(N * N), n: A(N * N), off: new Vector3(), x: null, v: new Vector2(), wet: 0, k: 0, fresh: true }; return m;
}

const o = new Vector3(), w = new Vector3(), d2 = new Vector3(), n2 = new Vector3(), nP = new Vector3();
// 布的内力：每根纱、每条对角、每隔一格都有最短和最长。哪一角被挂住、被提起，旁边的跟着走，抽不成条，也折不成刀口
const LINK = (() => { const x = 2 * HX / (N - 1), z = 2 * HZ / (N - 1), g = Math.hypot(x, z), R = [], add = (a, b, lo, hi) => R.push([a, b, lo, hi]);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const q = j * N + i; if (i < N - 1) add(q, q + 1, x * 0.62, x * 1.12); if (j < N - 1) add(q, q + N, z * 0.62, z * 1.12); if (i < N - 1 && j < N - 1) { add(q, q + N + 1, g * 0.64, g * 1.16); add(q + 1, q + N, g * 0.64, g * 1.16); } if (i < N - 2) add(q, q + 2, x * 1.34, x * 2.2); if (j < N - 2) add(q, q + 2 * N, z * 1.34, z * 2.2); }
  return R; })(), MASS = Array.from({ length: N * N }, (_, q) => { const r = Math.max(Math.abs(q % N - C), Math.abs((q / N | 0) - C)); return r === 0 ? 0 : r === 1 ? 0.35 : 1; }), RL = LINK.length;
function relax(P, times) {
  for (let e = 0; e < times; e++) for (let k = 0; k < RL; k++) { const [a, b, lo, hi] = LINK[e & 1 ? RL - 1 - k : k], A = P[a], B = P[b], x = B.x - A.x, y = B.y - A.y, z = B.z - A.z, l = Math.sqrt(x * x + y * y + z * z); if (l < 1e-5 || l >= lo && l <= hi) continue; const f = (l - (l > hi ? hi : lo)) / l / (MASS[a] + MASS[b]), u = f * MASS[a], v = f * MASS[b]; A.x += x * u; A.y += y * u; A.z += z * u; B.x -= x * v; B.y -= y * v; B.z -= z * v; }
}
// 从手掌这一侧往车身探：前面的凹槽、倒扣底下还有没有够得着的面。有就斜着搭过去，坡度不超过 up
function reach(cast, p, d, ds, up, P, Nn, D) {
  d2.copy(d).addScaledVector(nP, -d.dot(nP)); if (d2.lengthSq() < 0.05) return 0; d2.normalize();
  for (const q of [1, 1.8, 2.8, 4]) {
    const h = cast(o.copy(p).addScaledVector(d2, ds * q).addScaledVector(nP, 0.26), w.copy(nP).negate(), 0.60); if (!h) continue; w.set(h.p[0], h.p[1], h.p[2]).sub(p); const a = w.dot(nP) / (ds * q); if (a > up || a < -1.15) continue;
    D.copy(d2).addScaledVector(nP, a).normalize(); P.copy(p).addScaledVector(D, ds); Nn.copy(nP).addScaledVector(D, -nP.dot(D)).normalize(); return 1;
  }
  return 0;
}
// 从 (p,n) 沿切向 d 走 ds：贴着面走；前面没有面就往下弯，再没有就自然下垂
function step(cast, p, n, d, ds, P, Nn, D) {
  // 迎面有台阶（前杠、轮眉）：顶住后顺着台阶往外爬
  { const g = cast(o.copy(p).addScaledVector(n, 0.018), d, ds); if (g) { n2.set(g.n[0], g.n[1], g.n[2]); if (n2.dot(d) < -0.45 && cast(o.copy(p).addScaledVector(n, 0.055), d, ds * 1.3)) { if (reach(cast, p, d, ds, 1.7, P, Nn, D)) return 1; P.set(g.p[0], g.p[1], g.p[2]).addScaledVector(n, Math.max(0.004, (ds - g.t) * 0.9)); D.copy(n).addScaledVector(d, 0.25).addScaledVector(n2, -D.copy(n).addScaledVector(d, 0.25).dot(n2)).normalize(); Nn.copy(n).multiplyScalar(0.5).addScaledVector(n2, 0.8).normalize(); D.addScaledVector(Nn, -D.dot(Nn)).normalize(); return 1; } } }
  let h = cast(o.copy(p).addScaledVector(d, ds).addScaledVector(n, 0.085), w.copy(n).negate(), 0.150);
  // 前方是缝或凹槽、再过去两三步面又回到差不多的高度：布绷过去，不往里掉（外凸的曲面越走越低，不会误判）
  if (!h || h.t > 0.099) for (const m of [2, 3, 4]) { const g = cast(o.copy(p).addScaledVector(d, ds * m).addScaledVector(n, 0.085), w.copy(n).negate(), 0.085 + 0.011 * m); if (!g) continue; D.set(g.p[0], g.p[1], g.p[2]).sub(p).normalize(); P.copy(p).addScaledVector(D, ds); Nn.copy(n).addScaledVector(D, -n.dot(D)).normalize(); return 1; }
  if (!h) { d2.copy(d).multiplyScalar(0.62).addScaledVector(n, -0.70).addScaledVector(dn, 0.25).normalize(); n2.copy(n).addScaledVector(d2, -n.dot(d2)).normalize(); h = cast(o.copy(p).addScaledVector(d2, ds).addScaledVector(n2, 0.07), w.copy(n2).negate(), 0.115); }
  if (h) {
    P.set(h.p[0], h.p[1], h.p[2]); w.copy(P).sub(p); const l = w.length() || 1; if (l > ds * 1.25) { w.multiplyScalar(ds * 1.25 / l); P.copy(p).add(w); } n2.set(h.n[0], h.n[1], h.n[2]); const q = n2.dot(n); if (q > 0.1) Nn.copy(n).multiplyScalar(0.35).addScaledVector(n2, 0.50).normalize(); else Nn.copy(n);
    D.copy(w).addScaledVector(Nn, -w.dot(Nn)).normalize(); return 1;
  }
  if (reach(cast, p, d, ds, 1.2, P, Nn, D)) return 1;
  // 前面是空的：往下、往旁边走就自然垂下去；往上走时布有点挺度，只会往空处靠，不会折回来盖住自己
  if (d.y > 0.2) D.copy(d).multiplyScalar(0.85).addScaledVector(n, -0.5).normalize(); else D.copy(d).multiplyScalar(0.55).addScaledVector(dn, 0.95).addScaledVector(n, 0.10).normalize(); P.copy(p).addScaledVector(D, ds); Nn.copy(n).addScaledVector(D, -n.dot(D)); if (Nn.lengthSq() < 1e-3) Nn.copy(d); Nn.normalize(); return 0;
}
const p0 = new Vector3(), dd = new Vector3(), X = new Vector3(), Z = new Vector3(), M = Array.from({ length: N }, () => new Vector3());

// at/nrm：手掌压着的点；right/toCam：镜头方向决定毛巾朝向；k：0 收起 → 1 贴住
export function drape(m, dt, { at, nrm: n0, right, eye, vel, k, cast, wet }) {
  const s = m.userData.st, nrm = s.nm || (s.nm = n0.clone()); {
    // 掌心四周各探一条线，拟合出大面的朝向：布不会因为手指压在缝里就整块歪掉
    const V = s.vd || (s.vd = new Vector3()), a = [], Y = s.vu || (s.vu = new Vector3()); V.copy(at).sub(eye).normalize(); Y.crossVectors(right, V).normalize(); for (const [x, y] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { let b = null; for (const R of [0.10, 0.072, 0.045]) { if (R < 0.05 && b) break; const h = cast(o.copy(at).addScaledVector(right, x * R).addScaledVector(Y, y * R).addScaledVector(V, -0.22), V, 0.40); if (h && (!b || h.t < b.t - 0.03)) b = h; } a.push(b && new Vector3(...b.p)); }
    let top = 0; const q = a.filter(Boolean); if (q.length > 2) { w.set(0, 0, 0); for (const p of q) w.add(p); top = Math.min(0.09, -w.multiplyScalar(1 / q.length).sub(at).dot(V)); }
    const g = V.clone().multiplyScalar(-0.25).add(n0); if (a[0] && a[1] && a[2] && a[3]) { const n = a[0].clone().sub(a[1]).cross(w.copy(a[2]).sub(a[3])).normalize(); if (n.dot(V) > 0) n.negate(); g.multiplyScalar(0.45).addScaledVector(n, 1.4); } else g.addScaledVector(V, -0.8);
    g.normalize(); s.top = (s.top || 0) + ((top > 0.012 ? top - 0.006 : 0) - (s.top || 0)) * (k < 0.12 || s.fresh ? 1 : 1 - Math.exp(-dt * 16)); nrm.lerp(g, k < 0.12 || s.fresh ? 1 : 1 - Math.exp(-dt * 14)).normalize(); }
  const U = m.material.uniforms, dsx = 2 * HX / (N - 1), dsz = 2 * HZ / (N - 1), near = k < 0.12 || s.fresh;
  X.copy(right).addScaledVector(nrm, -right.dot(nrm)); if (X.lengthSq() < 0.02) X.copy(s.x || new Vector3(0, 0, 1)).addScaledVector(nrm, -(s.x || Z).dot(nrm)); X.normalize(); s.x = s.x && !near ? s.x.lerp(X, 1 - Math.exp(-dt * 6)).addScaledVector(nrm, -s.x.dot(nrm)).normalize() : X.clone(); X.copy(s.x);
  // 手腕带着布稍微拧向行进方向
  nP.copy(nrm); Z.crossVectors(X, nrm); const vx = vel.dot(X), vz = vel.dot(Z); s.v.x += (Math.max(-1.2, Math.min(1.2, vx * 1.5)) - s.v.x) * (1 - Math.exp(-dt * 7)); s.v.y += (Math.max(-1.2, Math.min(1.2, vz * 1.5)) - s.v.y) * (1 - Math.exp(-dt * 7)); const tw = Math.max(-0.28, Math.min(0.28, s.v.x * s.v.y * 0.35)) + 0.10; X.applyAxisAngle(nrm, tw); Z.crossVectors(X, nrm);
  const col = (i) => { const q = C * N + i, P = s.t, T = s.n; dd.copy(Z).addScaledVector(T[q], -Z.dot(T[q])).normalize(); for (const g of [1, -1]) { M[0].copy(dd).multiplyScalar(g); for (let a = 1; a <= C; a++) { const f = q + (a - 1) * g * N, t = f + g * N; step(cast, P[f], T[f], M[a - 1], dsz, P[t], T[t], M[a]); } } };
  { const q = C * N + C; s.t[q].copy(at).addScaledVector(s.vd, -s.top); s.n[q].copy(nrm); for (const g of [1, -1]) { M[0].copy(X).multiplyScalar(g); for (let a = 1; a <= C; a++) { const f = q + (a - 1) * g, t = f + g; step(cast, s.t[f], s.n[f], M[a - 1], dsx, s.t[t], s.n[t], M[a]); } } }
  for (let i = 0; i < N; i++) col(i);
  // 落点突然跳到另一层（后视镜 → 车门）：整块布滑过去，不瞬移
  if (!s.last) s.last = at.clone(); p0.copy(at).sub(s.last); s.last.copy(at); { const l = p0.length(), c = Math.max(0.05, dt * 3.5); if (near) s.off.set(0, 0, 0); else if (l > c) s.off.addScaledVector(p0, -(1 - c / l)); s.off.multiplyScalar(Math.exp(-dt * 13)); }
  // 布的张力：掉进坑里的点被邻居拎起来，歪出去的行列拉顺
  for (let i = 0; i < N * N; i++) s.r[i].copy(s.t[i]); for (let e = 0; e < 3; e++) for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const mid = i === C && j === C, q = j * N + i; w.set(0, 0, 0); let c = 0; for (const [a, b] of [[i, 1], [j, N]]) { if (a > 0 && a < N - 1) { w.add(s.r[q - b]).add(s.r[q + b]); c += 2; } else { const g = a ? -b : b; w.addScaledVector(s.r[q + g], 2).sub(s.r[q + 2 * g]); c++; } } w.multiplyScalar(1 / c).sub(s.r[q]); const n = s.n[q], h = w.dot(n); w.addScaledVector(n, -h); s.r[q].addScaledVector(w, mid ? 0 : 0.35).addScaledVector(n, h > 0.006 ? (h - 0.006) * 0.75 : h < -0.022 ? (h + 0.022) * 0.5 : 0); }
  // 布拉不长：离手远的点最多比邻居多出两成半；朝手掌这一侧翘起的坡度也有限，布不会竖起来只剩一条侧边
  for (let a = 1; a <= C; a++) for (let b = 0; b <= C; b++) for (const x of [1, -1]) for (const z of b ? [1, -1] : [1]) { for (const [i, j, f, L] of [[C + a * x, C + b * z, -x, dsx], [C + b * z, C + a * x, -x * N, dsz]]) { const q = j * N + i; w.copy(s.r[q]).sub(s.r[q + f]); { const u = w.dot(nP), k = Math.sqrt(Math.max(1e-8, w.lengthSq() - u * u)); if (u > 1.2 * k) { s.r[q].addScaledVector(nP, 1.2 * k - u); w.addScaledVector(nP, 1.2 * k - u); } } const l = w.length(); if (l > L * 1.25) s.r[q].copy(s.r[q + f]).addScaledVector(w, L * 1.25 / l); } }
  // 绕过车顶边、翼子板棱这种硬角时布会自己拱起一点；不拱的话两点之间的弦从棱里穿过去，布就被棱切成两截
  for (let q = 0; q < N * N; q++) s.b[q].set(0, 0, 0);
  for (let q = 0; q < N * N; q++) for (const [g, L] of [[q % N < N - 1 ? 1 : 0, dsx], [q < N * N - N ? N : 0, dsz]]) { if (!g) continue; const a = s.n[q], b = s.n[q + g], c = a.dot(b); if (c > 0.85 || w.copy(s.r[q + g]).sub(s.r[q]).dot(n2.copy(b).sub(a)) <= 0) continue; const e = n2.copy(a).add(b).length(); if (e < 0.2) continue; n2.multiplyScalar(Math.min(0.036, L * 0.60 * (0.85 - c)) / e); if (n2.dot(a) > 0) { s.b[q].add(n2); s.b[q + g].add(n2); } }
  for (let q = 0; q < N * N; q++) { const l = s.b[q].length(); s.r[q].addScaledVector(s.b[q], l > 0.045 ? 0.045 / l : 1); }
  const f = near ? 1 : 1 - Math.exp(-dt * 17), cap = dt * (1.1 + 1.3 * Math.min(2, vel.length())), sp = Math.min(1.2, vel.length()), lift = (1 - k), kk = k * k * (3 - 2 * k); s.fresh = false;
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const q = j * N + i, r = ((i - C) ** 2 + (j - C) ** 2) / (C * C * 2); w.copy(s.r[q]).addScaledVector(s.n[q], 0.0015).sub(at); if (sp > 0.02) w.addScaledVector(vel, -0.022 * r * Math.min(1, 1.2 / sp));
    if (kk < 0.999) { d2.copy(X).multiplyScalar((i - C) * dsx * 0.82).addScaledVector(Z, (j - C) * dsz * 0.82).addScaledVector(dn, r * 0.14); w.lerp(d2, 1 - kk); } w.sub(s.q[q]).multiplyScalar(f); if (!near && w.length() > cap) w.setLength(cap); s.q[q].add(w);
  }
  // 布只会搭在凸出来的件外面：朝着镜头的点要是落到了车身后头（备胎圈、后视镜、轮眉），就沿视线提到它前面来。
  // 离手越远能提得越高；再高就够不着了，留在那件东西后面，由它挡住。平时只查四边、隔帧一半；查到了，或者落点刚跳到别处，再整块查
  const vis = 1 - U.uNear.value; s.odd ^= 1; if (near || s.off.lengthSq() > 1e-4) s.risk = 0.5; else s.risk -= dt; const whole = s.risk > 0;
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const q = j * N + i, e = i === 0 || j === 0 || i === N - 1 || j === N - 1, look = ((i + j) & 1) === s.odd && (whole || e), d = s.d[q].copy(s.q[q]); s.up[q] = s.lf[q]; if (!look) continue;
    d2.copy(d).add(at).add(s.off).addScaledVector(nrm, lift * 0.10).sub(eye); const l = d2.length(); d2.multiplyScalar(1 / l);
    const h = s.n[q].dot(d2) < -0.12 && cast(eye, d2, l * vis - 0.012), z = h ? Math.min(0.03 + 0.55 * d.length(), l - h.t / vis + 0.006) : 0; if (h) s.risk = 0.5; s.up[q] = s.lf[q] = z > s.lf[q] || near ? z : s.lf[q] + (z - s.lf[q]) * (1 - Math.exp(-dt * 24));
  }
  // 提起一点，四邻也得跟着抬：相邻两点最多差大半格，像帐篷一样撑过去
  for (let e = 0; e < 2; e++) for (let k = 0; k < N * N; k++) { const q = e ? N * N - 1 - k : k, i = q % N, j = q / N | 0, g = e ? 1 : -1, x = i + g, y = j + g; let v = s.up[q]; if (x >= 0 && x < N) v = Math.max(v, s.up[q + g] - dsx * 0.7); if (y >= 0 && y < N) v = Math.max(v, s.up[q + g * N] - dsz * 0.7); s.up[q] = v; }
  for (let q = 0; q < N * N; q++) if (s.up[q] > 1e-4) { d2.copy(s.d[q]).add(at).add(s.off).addScaledVector(nrm, lift * 0.10).sub(eye).normalize(); s.d[q].addScaledVector(d2, -s.up[q]); }
  relax(s.d, 6);
  // 反卷一次，让 B 样条穿过控制点；四周外推一圈
  const G = (i, j) => s.d[Math.max(0, Math.min(N - 1, j)) * N + Math.max(0, Math.min(N - 1, i))], A = U.uP.value, W = [1 / 6, 4 / 6, 1 / 6];
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const a = A[(j + 1) * ROW + i + 1].copy(G(i, j)).multiplyScalar(2); if (i && j && i < N - 1 && j < N - 1) { for (let y = -1; y < 2; y++) for (let x = -1; x < 2; x++) a.addScaledVector(G(i + x, j + y), -W[x + 1] * W[y + 1]); } else a.addScaledVector(G(i, j), -1); }
  for (let i = 1; i <= N; i++) { A[i].copy(A[ROW + i]).multiplyScalar(2).sub(A[2 * ROW + i]); A[N * ROW + ROW + i].copy(A[N * ROW + i]).multiplyScalar(2).sub(A[(N - 1) * ROW + i]); } for (let j = 0; j < ROW; j++) { const b = j * ROW; A[b].copy(A[b + 1]).multiplyScalar(2).sub(A[b + 2]); A[b + N + 1].copy(A[b + N]).multiplyScalar(2).sub(A[b + N - 1]); }
  U.uMv.value.copy(s.v); s.wet += ((wet ? 1 : 0) - s.wet) * (1 - Math.exp(-dt * (wet ? 0.16 : 0.5))); U.uSt.value.set(s.wet, 1 - kk, 0, 0); m.position.copy(at).add(s.off).addScaledVector(nrm, lift * 0.10); m.quaternion.set(0, 0, 0, 1); m.scale.setScalar(1);
}
