import { BufferAttribute, BufferGeometry, Camera, ClampToEdgeWrapping, Data3DTexture, DepthTexture, GLSL3, HalfFloatType, LinearFilter, Matrix4, Mesh, NearestFilter, NoBlending, RedFormat, RepeatWrapping, RGBAFormat, ShaderMaterial, UnsignedByteType, UnsignedIntType, Vector2, Vector3, Vector4, WebGLRenderTarget } from 'three';
import { HDR } from './glsl.js';

// 整条画面后处理。场景先画进 RGB10_A2 的多重采样画布，存的是压过的 HDR（见 glsl.js 的 enc）：每像素四字节，和直接画屏幕一样省；
// 在压过的空间里混合与抗锯齿，亮灯管的边不会锯齿，半透明的观感也和人眼一致。然后依次：线性深度 → 遮挡 → 雾气 → 景深 → 泛光 → 合成上屏
const TRI = new BufferGeometry(); TRI.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
const VS = 'out vec2 v;void main(){v=position.xy*.5+.5;gl_Position=vec4(position.xy,0.,1.);}', cam = new Camera();
const HEAD = `precision highp float;precision highp sampler2D;in vec2 v;out vec4 o;
#define sat(x) clamp(x,0.,1.)
${HDR}
uniform vec4 uP,uQ;uniform vec2 uPx;uniform float uSeed;
float ign(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
// uP：投影 (1/P00, 1/P11, P02, P12)；uQ：(P22, P23, 近, 远)
float lin(float z){return uQ.y/((z*2.-1.)+uQ.x);}
vec3 vpos(vec2 u,float d){return vec3((u*2.-1.+uP.zw)*uP.xy*d,-d);}`;
const mat = (fs, u, defines) => new ShaderMaterial({ glslVersion: GLSL3, vertexShader: VS, fragmentShader: HEAD + fs, uniforms: u, ...(defines ? { defines } : {}), depthTest: false, depthWrite: false, blending: NoBlending, toneMapped: false });
const RT = (o) => new WebGLRenderTarget(2, 2, { depthBuffer: false, stencilBuffer: false, minFilter: LinearFilter, magFilter: LinearFilter, type: HalfFloatType, format: RGBAFormat, generateMipmaps: false, ...o });
const nil = () => ({ value: null });
// 时间抗锯齿的错位序列：十六帧一轮，每帧把画面错开不到一个像素
const HAL = Array.from({ length: 16 }, (_, i) => [2, 3].map((b) => { let n = i + 1, f = 1, r = 0; while (n) { f /= b; r += f * (n % b); n = Math.floor(n / b); } return r - 0.5; }));

// 雾气用的一小块可平铺噪声：两层值噪声叠起来
function smoke(n = 32) {
  const R = (x, y, z, s) => { let h = (x * 374761393 + y * 668265263 + z * 2147483647 + s * 974711) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967295; }, f = (t) => t * t * (3 - 2 * t), D = new Uint8Array(n * n * n);
  const at = (x, y, z, p, s) => { const k = n / p, X = Math.floor(x / k), Y = Math.floor(y / k), Z = Math.floor(z / k), u = f(x / k - X), v = f(y / k - Y), w = f(z / k - Z), q = (a, b, c) => R((X + a) % p, (Y + b) % p, (Z + c) % p, s), m = (a, b, t) => a + (b - a) * t; return m(m(m(q(0, 0, 0), q(1, 0, 0), u), m(q(0, 1, 0), q(1, 1, 0), u), v), m(m(q(0, 0, 1), q(1, 0, 1), u), m(q(0, 1, 1), q(1, 1, 1), u), v), w); };
  for (let z = 0; z < n; z++) for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) D[(z * n + y) * n + x] = 255 * (at(x, y, z, 4, 1) * 0.6 + at(x, y, z, 8, 2) * 0.28 + at(x, y, z, 16, 3) * 0.12);
  const t = new Data3DTexture(D, n, n, n); t.format = RedFormat; t.type = UnsignedByteType; t.wrapS = t.wrapT = t.wrapR = RepeatWrapping; t.minFilter = t.magFilter = LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return t;
}

// 开着哪些，合成与时间抗锯齿各用哪几个开关。次序固定：three 按次序认，次序不同会当成另一份再编一遍。
// 低档不算雾和遮挡，补一层远处发灰的底子（AIR）、整体压暗一点（FLAT），换档时明暗才对得上
const pick = (n) => { const d = {}; for (const k in n) if (n[k]) d[k] = 1; return d; }, kind = (on) => [pick({ AO: on.ao && !on.taa, DOF: on.dof, HAZE: on.haze && !on.taa, AIR: !on.haze, FLAT: !on.ao }), pick({ AO: on.ao, HAZE: on.haze })], same = (a, b) => Object.keys(a).join() === Object.keys(b).join();
export class Post {
  constructor(renderer, U, { samples = 4, float = true, on = {} } = {}) {
    this.r = renderer; this.U = U; this.mesh = new Mesh(TRI); this.mesh.frustumCulled = false; this.mesh.matrixAutoUpdate = false; this.samples = samples; this.w = this.h = 0; this.prev = [];
    this.on = { ao: true, haze: true, dof: true, taa: true, ...on }; this.fi = this.ti = 0; this.cut = true; this.vp = new Matrix4(); this.eye = new Vector3(); this.fwd = new Vector3(); this.fwd2 = new Vector3(); this.k8 = this.k9 = 0; this.fo = new Vector4(4, 0, 0, 0); // 对焦距离、背景虚化强度、前景虚化强度
    const P = this.P = { uSeed: { value: 0 }, uP: { value: new Vector4() }, uQ: { value: new Vector4() }, uPx: { value: new Vector2() } };
    this.scene = this.make(samples); const depth = { get value() { return P.d; }, set value(x) { P.d = x; } };
    this.tS = nil(); this.tZ = nil(); const zf = float ? { type: 1015 } : {};
    this.Z = RT({ minFilter: NearestFilter, magFilter: NearestFilter, ...zf }); this.A = [0, 1].map(() => RT({ minFilter: NearestFilter, magFilter: NearestFilter })); this.H = [0, 1].map(() => RT()); this.D = [0, 1].map(() => RT()); this.T = [0, 1].map(() => RT()); this.B = Array.from({ length: 6 }, () => RT()); this.C = Array.from({ length: 5 }, () => RT());
    // 半分辨率线性深度：四个里取最近的（前景优先），x 深度
    this.mZ = mat('uniform sampler2D tD;void main(){ivec2 p=ivec2(gl_FragCoord.xy)*2,m=textureSize(tD,0)-1;float a=texelFetch(tD,min(p,m),0).r,b=texelFetch(tD,min(p+ivec2(1,0),m),0).r,c=texelFetch(tD,min(p+ivec2(0,1),m),0).r,d=texelFetch(tD,min(p+ivec2(1),m),0).r;o=vec4(lin(((int(gl_FragCoord.x)+int(gl_FragCoord.y))&1)==0?min(min(a,b),min(c,d)):max(max(a,b),max(c,d))),0.,0.,1.);}', { ...P, tD: nil() });
    // 环境遮挡：GTAO，两个切面、每边四步。半径随距离放大，近看缝隙、远看车底都管得到
    this.mA = mat(`uniform sampler2D tZ;uniform vec4 uA;
float Zz(vec2 u){return textureLod(tZ,u,0.).r;}
void main(){float d=Zz(v);if(d>uQ.w*.9){o=vec4(1.,d,0.,1.);return;}vec3 P=vpos(v,d);
  vec3 r=vpos(v+vec2(uPx.x,0.),Zz(v+vec2(uPx.x,0.))),l=vpos(v-vec2(uPx.x,0.),Zz(v-vec2(uPx.x,0.))),t=vpos(v+vec2(0.,uPx.y),Zz(v+vec2(0.,uPx.y))),b=vpos(v-vec2(0.,uPx.y),Zz(v-vec2(0.,uPx.y)));
  vec3 X=abs(r.z-P.z)<abs(P.z-l.z)?r-P:P-l,Y=abs(t.z-P.z)<abs(P.z-b.z)?t-P:P-b,N=normalize(cross(X,Y)),V=normalize(-P);
  float R=clamp(d*uA.x,uA.y,uA.z),px=R/(d*uP.y*2.)/uPx.y;px=min(px,140.);float n0=ign(gl_FragCoord.xy+uSeed*5.588),n1=ign(gl_FragCoord.yx+31.7+uSeed*5.588),vis=0.;P+=N*d*.0012;
  for(int s=0;s<2;s++){float a=(float(s)+n0)*1.5707963;vec2 dir=vec2(cos(a),sin(a));vec3 D=vec3(dir,0.),O=D-dot(D,V)*V,ax=normalize(cross(O,V)),pn=N-ax*dot(N,ax);float pl=length(pn)+1e-5,cn=sat(dot(pn,V)/pl),n=sign(dot(O,pn))*acos(cn);
    float L0=cos(n+1.5707963),L1=cos(n-1.5707963),h0=L0,h1=L1;
    for(int i=0;i<4;i++){float q=(float(i)+.15+.85*n1)/4.;q*=q;vec2 f=dir*(q*px+1.2)*uPx;vec3 a0=vpos(v+f,Zz(v+f))-P,a1=vpos(v-f,Zz(v-f))-P;float e0=length(a0),e1=length(a1),w0=sat(1.6-1.6*e0/R),w1=sat(1.6-1.6*e1/R);h0=max(h0,mix(L0,dot(a0/e0,V),w0));h1=max(h1,mix(L1,dot(a1/e1,V),w1));}
    float g0=-acos(clamp(h1,-1.,1.)),g1=acos(clamp(h0,-1.,1.)),sn=sin(n);vis+=pl*((cn+2.*g0*sn-cos(2.*g0-n))+(cn+2.*g1*sn-cos(2.*g1-n)))*.25;}
  o=vec4(sat(vis*.5),d,0.,1.);}`, { ...P, tZ: nil(), uA: { value: new Vector4(0.085, 0.05, 0.42, 0) } });
    // 认深度的模糊，横竖各一遍
    this.mB = mat('uniform sampler2D t;uniform vec2 uD;void main(){vec2 c=textureLod(t,v,0.).rg;float s=c.r,w=1.,k=22./max(c.g,.2);for(int i=1;i<4;i++)for(int j=-1;j<2;j+=2){vec2 q=textureLod(t,v+uD*float(i*j),0.).rg;float e=exp(-float(i*i)*.16)*max(0.,1.-abs(q.g-c.g)*k);s+=q.r*e;w+=e;}o=vec4(s/w,c.g,0.,1.);}', { ...P, t: nil(), uD: { value: new Vector2() } });
    // 雾气：灯阵底下那一柱空气，冲水时水汽越积越多。四分之一分辨率走十步，再按深度抹匀
    this.smoke = smoke(); this.fog = { uEye: { value: new Vector3() }, uX: { value: new Vector3() }, uY: { value: new Vector3() }, uW: { value: new Vector3() }, uMist: { value: new Vector4(0, 0.6, 0, 1.4) }, uAir: { value: 0.0016 }, uT: { value: 0 }, uLamp: U.shared.uLamp, uFade: U.shared.uFade };
    this.mH = mat(`precision highp sampler3D;uniform sampler2D tZ;uniform sampler3D tN;uniform vec3 uEye,uX,uY,uW;uniform vec4 uMist;uniform float uAir,uT,uLamp,uFade,uK;
void main(){float d=textureLod(tZ,v,0.).r;vec2 n=(v*2.-1.+uP.zw)*uP.xy;vec3 D=uW+uX*n.x+uY*n.y;float L=min(d,11.),s=0.,T=1.,j=ign(gl_FragCoord.xy+uSeed*5.588);const int N=10;
  for(int i=0;i<N;i++){float t=(float(i)+j)/float(N);t=t*t*.35+t*.65;t*=L;float dt=L/float(N)*(t/L*.7+.65);vec3 p=uEye+D*t;if(p.y<0.)break;
    vec3 e=max(abs(p-vec3(0.,1.6,.1))-vec3(2.1,1.7,3.4),0.);float bm=exp(-dot(e,e)*1.6),m=texture(tN,p*vec3(.16,.22,.16)+vec3(uT*.006,-uT*.010,uT*.004)).r*.62+texture(tN,p*.47+vec3(-uT*.017,-uT*.021,0.)).r*.38;
    vec3 q=(p-uMist.xyz)*vec3(.66,.78,.66);float w=uAir*(.45+1.1*m)*(.55+.45*smoothstep(3.3,.4,p.y))+uMist.w*uK*smoothstep(.30,.78,m)*exp(-dot(q,q))*smoothstep(0.,.35,p.y);
    float E=(.10+bm*(.45+.55*smoothstep(0.,3.2,p.y)))*uLamp,a=1.-exp(-w*dt);s+=T*a*E;T*=1.-a;}
  o=vec4(vec3(.93,.97,1.)*s*uFade*2.2,T);}`, { ...P, ...this.fog, uK: { value: 1 }, tZ: nil(), tN: { value: this.smoke } });
    this.mI = mat('uniform sampler2D t,tZ;uniform vec2 uD;void main(){float c=textureLod(tZ,v,0.).r;vec4 s=vec4(0.);float w=0.;for(int i=-2;i<3;i++){vec2 u=v+uD*float(i);float e=exp(-float(i*i)*.35)*(.02+max(0.,1.-abs(textureLod(tZ,u,0.).r-c)/(c*.12)));s+=textureLod(t,u,0.)*e;w+=e;}o=s/w;}', { ...P, t: nil(), tZ: nil(), uD: { value: new Vector2() } });
    // 时间抗锯齿：遮挡和雾先算进这一帧，再和攒下来的前几帧合到一起。前几帧按深度挪到现在的位置，超出周围颜色范围的收回来，免得拖影；
    // 透明度里留着记号：1 不动的；1/3 手里的工具，按工具自己这一帧的移动去找前几帧；水花没法挪，越浓越只认这一帧
    this.mT = mat(`uniform sampler2D tS,tD,tO,tA,tH;uniform mat4 uRP,uRT;uniform vec2 uJ;uniform float uCut,uAoK,uTD;
vec3 yc(vec3 c){return vec3(dot(c,vec3(.25,.5,.25)),dot(c,vec3(.5,0.,-.5)),dot(c,vec3(-.25,.5,-.25)));}
vec3 cy(vec3 c){return vec3(c.x+c.y-c.z,c.x+c.z,c.x-c.y-c.z);}
vec3 cr(vec2 u,vec2 z){vec2 p=u*z,c=floor(p-.5)+.5,f=p-c,w0=f*(-.5+f*(1.-.5*f)),w1=1.+f*f*(-2.5+1.5*f),w2=f*(.5+f*(2.-1.5*f)),w3=f*f*(-.5+.5*f),q=w1+w2,a=(c-1.)/z,b=(c+w2/q)/z,d=(c+2.)/z;
  vec4 k=vec4(q.x*w0.y,w0.x*q.y,w3.x*q.y,q.x*w3.y);float m=q.x*q.y;return max((textureLod(tO,vec2(b.x,a.y),0.).rgb*k.x+textureLod(tO,vec2(a.x,b.y),0.).rgb*k.y+textureLod(tO,b,0.).rgb*m+textureLod(tO,vec2(d.x,b.y),0.).rgb*k.z+textureLod(tO,vec2(b.x,d.y),0.).rgb*k.w)/(k.x+k.y+k.z+k.w+m),0.);}
void main(){ivec2 p=ivec2(gl_FragCoord.xy),m=textureSize(tS,0)-1;vec2 sz=vec2(m+1);float z0=texelFetch(tD,p,0).r,zn=z0,a=1.;vec4 h=vec4(0.,0.,0.,1.);
  ivec2 pn=p;for(int i=0;i<4;i++){ivec2 e=clamp(p+ivec2(i&1,i>>1)*2-1,ivec2(0),m);float y=texelFetch(tD,e,0).r;if(y<zn){zn=y;pn=e;}}
  #ifdef AO
  {float z=lin(z0);vec2 q=v/uPx-.5,f=fract(q);ivec2 i=ivec2(floor(q)),n=textureSize(tA,0)-1;float s=0.,w=0.;for(int k=0;k<4;k++){ivec2 j=ivec2(k&1,k>>1);vec2 g=texelFetch(tA,clamp(i+j,ivec2(0),n),0).rg;float y=(j.x==1?f.x:1.-f.x)*(j.y==1?f.y:1.-f.y)*(.001+max(0.,1.-abs(g.g-z)*9./max(z,.2)));s+=g.r*y;w+=y;}a=pow(s/max(w,1e-5),1.35);}
  #endif
  #ifdef HAZE
  h=textureLod(tH,v,0.);
  #endif
  vec3 s=vec3(0.),m1=s,m2=s,c0=s;float w=0.,rc=0.;
  for(int y=-1;y<2;y++)for(int x=-1;x<2;x++){vec4 q=texelFetch(tS,clamp(p+ivec2(x,y),ivec2(0),m),0);vec3 c=dec(q.rgb);c*=1.-(1.-a)*uAoK*(1.-smoothstep(.9,3.,dot(c,vec3(.3,.59,.11))))*vec3(.952,.976,1.);
    vec3 e=yc(enc(c*h.a+h.rgb));vec2 o=vec2(x,y)-uJ;float g=exp(-2.29*dot(o,o));s+=e*g;w+=g;m1+=e;m2+=e*e;if(x==0&&y==0){c0=e;rc=1.-q.a;}}
  m1/=9.;vec3 sg=sqrt(max(m2/9.-m1*m1,0.));float d0=lin(zn);bool tl=abs(texelFetch(tS,pn,0).a-.333)<.15&&d0<uTD;vec4 q=(tl?uRT:uRP)*vec4(vpos(v,d0),1.);vec2 u=q.xy/q.w*.5+.5;if(tl)rc=0.;float sp=length((u-v)*sz),al=max(tl?mix(.20,.42,sat(sp*.06)):mix(.07,.20,sat(sp*.10)),rc);
  if(uCut>.5||q.w<=0.||u.x<0.||u.y<0.||u.x>1.||u.y>1.)al=1.;s=mix(s/w,c0,rc);
  if(al<.995){vec3 H=yc(cr(u,sz)),r=H-m1,t=abs(r)/(sg*1.25+.0015);float k=max(t.x,max(t.y,t.z));if(k>1.)H=m1+r/k;s=mix(H,s,al);}
  o=vec4(max(cy(s),0.),1.);}`, { ...P, tS: nil(), tD: nil(), tO: nil(), tA: nil(), tH: nil(), uRP: { value: new Matrix4() }, uRT: { value: new Matrix4() }, uTD: { value: 0 }, uJ: { value: new Vector2() }, uCut: { value: 1 }, uAoK: { value: 1 } }, { AO: 1, HAZE: 1 });
    // 景深：先算半分辨率的模糊圈（a 带符号：正的在焦外后方，负的在前方），再绕圈取样；只让该糊的往外散，清楚的车身边不渗进背景
    this.mC = mat('uniform sampler2D t,tZ;uniform vec4 uF;void main(){vec3 s=vec3(0.);float w=0.;for(int i=0;i<4;i++){vec3 c=dec(textureLod(t,v+(vec2(i&1,i>>1)-.5)*uPx,0.).rgb);float k=1./(1.+max(c.r,max(c.g,c.b)));s+=c*k;w+=k;}float d=textureLod(tZ,v,0.).r,b=uF.y*smoothstep(uF.x+uF.w,uF.x+uF.w+5.5,d)-uF.z*smoothstep(uF.x*.55,uF.x*.22,d);o=vec4(min(s/w,60.),b);}', { ...P, t: this.tS, tZ: nil(), uF: { value: this.fo } });
    this.mD = mat(`uniform sampler2D t;uniform float uR;void main(){vec4 c=textureLod(t,v,0.);vec4 s=vec4(c.rgb,1.);float far=abs(c.a);vec2 q=uPx;
  for(int i=1;i<49;i++){float r=sqrt(float(i)/48.),e=float(i)*2.3999632;vec4 k=textureLod(t,v+vec2(cos(e),sin(e))*r*uR*q,0.);float m=k.a<0.?-k.a:min(k.a,far*2.),w=smoothstep(max(r-.30,.015),r+.05,m);s.rgb+=k.rgb*w;s.a+=w;far=max(far,k.a<0.?-k.a*w:0.);}o=vec4(s.rgb/s.a,far);}`, { ...P, t: nil(), uR: { value: 12 } });
    // 圈与圈之间的空当再用小半径抹一遍，虚出来的光斑才是匀的
    this.mE = mat('uniform sampler2D t;uniform float uR;void main(){vec4 c=textureLod(t,v,0.);vec3 s=c.rgb*1.5;float w=1.5;for(int i=0;i<10;i++){float g=float(i)+.5,r=sqrt(g/10.),e=g*2.3999632;vec4 k=textureLod(t,v+vec2(cos(e),sin(e))*r*uR*.30*max(c.a,.12)*uPx,0.);float m=smoothstep(.01,.06,k.a);s+=k.rgb*m;w+=m;}o=vec4(s/w,c.a);}', { ...P, t: nil(), uR: { value: 12 } });
    // 泛光：一级级缩小再一级级放大叠回去。第一级按亮度压住孤点，免得水珠高光闪
    const T13 = 'vec3 A=T(-2.,-2.),B=T(0.,-2.),C=T(2.,-2.),D=T(-1.,-1.),E=T(1.,-1.),F=T(-2.,0.),G=T(0.,0.),H=T(2.,0.),I=T(-1.,1.),J=T(1.,1.),K=T(-2.,2.),L=T(0.,2.),M=T(2.,2.);';
    this.m1 = mat(`uniform sampler2D t;float W(vec3 c){return 1./(1.+dot(c,vec3(.25,.5,.25)));}vec3 T(float x,float y){return dec(textureLod(t,v+vec2(x,y)*uPx,0.).rgb);}void main(){${T13}
  vec3 a=(D+E+I+J)*.25,b=(A+B+G+F)*.25,c=(B+C+H+G)*.25,d=(F+G+L+K)*.25,e=(G+H+M+L)*.25;vec4 w=vec4(W(b),W(c),W(d),W(e))*.125;float z=W(a)*.5;vec3 s=(a*z+b*w.x+c*w.y+d*w.z+e*w.w)/(z+w.x+w.y+w.z+w.w);o=vec4(min(s,80.),1.);}`, { ...P, t: this.tS });
    this.m2 = mat(`uniform sampler2D t;vec3 T(float x,float y){return textureLod(t,v+vec2(x,y)*uPx,0.).rgb;}void main(){${T13}o=vec4((D+E+I+J)*.125+(A+C+K+M)*.03125+(B+F+H+L)*.0625+G*.125,1.);}`, { ...P, t: nil() });
    this.m3 = mat('uniform sampler2D t,tL;uniform vec2 uW;vec3 T(float x,float y){return textureLod(t,v+vec2(x,y)*uPx,0.).rgb;}void main(){vec3 s=(T(-1.,-1.)+T(1.,-1.)+T(-1.,1.)+T(1.,1.))*.0625+(T(0.,-1.)+T(-1.,0.)+T(1.,0.)+T(0.,1.))*.125+T(0.,0.)*.25;o=vec4(textureLod(tL,v,0.).rgb*uW.x+s*uW.y,1.);}', { ...P, t: nil(), tL: nil(), uW: { value: new Vector2(0.5, 0.5) } });
    // 合成：锐化 → 遮挡 → 景深 → 雾 → 泛光 → 暗角 → 影调 → 颗粒
    this.look = { uBloom: { value: new Vector2(0.07, 0) }, uAoK: { value: 1 }, uSharp: { value: 0.22 }, uVig: U.shared.uVig, uTime: U.shared.uTime, uGrain: { value: 1 }, uDofR: { value: 12 }, uIn: { value: 1 } };
    this.mX = mat(`uniform sampler2D tS,tD,tA,tH,tC,tB;uniform vec2 uBloom,uOut;uniform float uAoK,uSharp,uVig,uTime,uGrain,uIn,uLamp,uFade;
vec3 S(vec2 u){return textureLod(tS,u,0.).rgb;}
// AgX（Troy Sobotka）多项式近似。对比在对数域里拉开（支点 .69、斜率 1.23，照 Blender 的 Medium High Contrast 拟合）：暗处沉、亮处透
vec3 tone(vec3 v){const mat3 A=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104);
  const mat3 B=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116);
  v=A*max(v,1e-6);v=(log2(v)+12.47393)/(4.026069+12.47393);v=sat(.69+(v-.69)*1.232);vec3 x2=v*v,x4=x2*x2;v=15.5*x4*x2-40.14*x4*v+31.96*x4-6.868*x2*v+.4298*x2+.1191*v-.00232;
  v=max(v,0.);float l=dot(v,vec3(.2126,.7152,.0722));v=mix(vec3(l),v,1.10);return sat(pow(max(B*v,0.),vec3(2.2)));}
vec3 srgb(vec3 c){return mix(1.055*pow(c,vec3(1./2.4))-.055,c*12.92,step(c,vec3(.0031308)));}
void main(){vec2 q=1./vec2(textureSize(tS,0));vec3 e=S(v);
  // 对比自适应锐化：在压过的空间里做，亮边不起白圈
  if(uSharp>0.){vec3 a=S(v+vec2(0.,q.y)),b=S(v-vec2(0.,q.y)),c=S(v+vec2(q.x,0.)),d=S(v-vec2(q.x,0.)),lo=min(e,min(min(a,b),min(c,d))),hi=max(e,max(max(a,b),max(c,d))),w=-sqrt(sat(min(lo,1.-hi)/max(hi,1e-3)))*uSharp*.25;e=sat((a+b+c+d)*w+e)/(1.+4.*w)*1.;e=clamp(e,lo*.92,min(hi*1.06,.9995));}
  vec3 c=dec(e);float z=lin(textureLod(tD,v,0.).r);
  #ifdef AO
  {vec2 p=v/uPx-.5,f=fract(p);ivec2 i=ivec2(floor(p)),m=textureSize(tA,0)-1;float s=0.,w=0.;for(int k=0;k<4;k++){ivec2 j=ivec2(k&1,k>>1);vec2 g=texelFetch(tA,clamp(i+j,ivec2(0),m),0).rg;float y=(j.x==1?f.x:1.-f.x)*(j.y==1?f.y:1.-f.y)*(.001+max(0.,1.-abs(g.g-z)*9./max(z,.2)));s+=g.r*y;w+=y;}float a=s/max(w,1e-5);a=pow(a,1.35);float l=dot(c,vec3(.3,.59,.11));a=mix(1.,a,uAoK*(1.-smoothstep(.9,3.,l)));c*=mix(vec3(a),vec3(1.)-(1.-a)*vec3(.92,.96,1.),.6);}
  #endif
  #ifdef DOF
  {vec4 b=textureLod(tC,v,0.);c=mix(c,b.rgb,smoothstep(.02,.18,b.a));}
  #endif
  #ifdef HAZE
  {vec4 h=textureLod(tH,v,0.);c=c*h.a+h.rgb;}
  #endif
  #ifdef FLAT
  c*=.80;
  #endif
  #ifdef AIR
  {float f=1.-exp(-min(z,11.)*.0013);c=c*(1.-f)+vec3(.93,.97,1.)*f*.9*uLamp*uFade;}
  #endif
  c=mix(c,textureLod(tB,v,0.).rgb,uBloom.x);
  vec2 g=(v-vec2(.5,.47))*vec2(.82,1.);c*=mix(1.,1.03-.62*dot(g,g),uVig)*uIn;
  vec3 s=srgb(tone(c+vec3(.0012,.0013,.0015)));
  float n=ign(gl_FragCoord.xy+fract(uTime*7.13)*vec2(97.,61.))-.5,l=dot(s,vec3(.3,.59,.11));s+=n*(uGrain*.016*(1.-l)*smoothstep(0.,.12,l)+1./255.);
  o=vec4(s,1.);}`, { ...P, ...this.look, uLamp: U.shared.uLamp, uFade: U.shared.uFade, uOut: { value: new Vector2() }, tS: this.tS, tD: nil(), tA: nil(), tH: nil(), tC: nil(), tB: nil() }, {}); this.use({});
    this.small = new WebGLRenderTarget(4, 4, { depthBuffer: false });
    // 倒影先还原成真实亮度再缩小、抹开：压过的亮度拿来平均，细而亮的灯带会被抹没
    this.mL = mat('uniform sampler2D t;void main(){vec4 c=texelFetch(t,ivec2(gl_FragCoord.xy),0);o=vec4(min(dec(c.rgb),20.),c.a);}', { ...P, t: nil() });
  }
  // 场景画布。type 用字符串：three 不认识的常量会原样去 gl 上找
  make(samples) { const t = new WebGLRenderTarget(4, 4, { samples, format: RGBAFormat, type: 'UNSIGNED_INT_2_10_10_10_REV', minFilter: LinearFilter, magFilter: LinearFilter, generateMipmaps: false, stencilBuffer: false, depthBuffer: true }); t.texture.internalFormat = 'RGB10_A2'; t.depthTexture = new DepthTexture(4, 4, UnsignedIntType); t.depthTexture.minFilter = t.depthTexture.magFilter = NearestFilter; return t; }
  // 和场景画布同一种格式的小图：预热着色器时往这儿画一个点
  pixel() { const t = this.make(this.samples); t.setSize(1, 1); return t; }
  setSamples(n) { if (n === this.samples) return; const { width: w, height: h } = this.scene; this.scene.dispose(); this.scene.depthTexture.dispose(); this.samples = n; this.scene = this.make(n); this.scene.setSize(w, h); }
  setSize(w, h) {
    if (w === this.w && h === this.h) return; this.w = w; this.h = h; this.scene.setSize(w, h); const f = (n) => [Math.max(2, Math.ceil(w / n)), Math.max(2, Math.ceil(h / n))], h2 = f(2), h4 = f(4); this.Z.setSize(...h2); for (const t of [...this.A, ...this.D]) t.setSize(...h2); for (const t of this.H) t.setSize(...h4); for (const t of this.T) t.setSize(...(this.on.taa ? [w, h] : [2, 2])); this.cut = true;
    this.B.forEach((t, i) => t.setSize(...f(2 ** (i + 1)))); this.C.forEach((t, i) => t.setSize(...f(2 ** (i + 1))));
  }
  // 手里的工具：m 网格，at 布这类没有固定形状的按掌心走。画的时候整件往镜头让了一截（uNear），这里要还原
  tool(m, at, gun) {
    const u = this.mT.uniforms, A = this.tA || (this.tA = new Matrix4()), B = this.tB || (this.tB = new Matrix4()), k = this.tK || (this.tK = new Matrix4()); if (!m) { this.tm = null; u.uTD.value = 0; return; }
    const n = m.material.uniforms.uNear, q = 1 / (1 - Math.min(0.9, n ? n.value : 0)), v = this.cv; if (at) A.makeTranslation(at.x, at.y, at.z); else A.copy(m.matrixWorld); if (this.tm !== m) { this.tm = m; B.copy(A); }
    u.uRT.value.multiplyMatrices(this.vp, B).multiply(k.copy(A).invert()).multiply(v.matrixWorld).scale(this.fwd2.set(q, q, q)); B.copy(A);
    // 枪嘴是整把枪离镜头最远的地方，再往后的就是水花了
    if (gun) { const e = v.matrixWorldInverse.elements, p = m.matrixWorld.elements; u.uTD.value = -(e[2] * p[12] + e[6] * p[13] + e[10] * p[14] + e[14]) / q * 1.03; } else u.uTD.value = 1e3;
  }
  pass(m, t, src) { const u = m.uniforms.uPx.value; if (src) u.set(1 / src.width, 1 / src.height); this.mesh.material = m; this.r.setRenderTarget(t); this.r.render(this.mesh, cam); }
  // 开关变了就换一份着色器；关着的那几遍整个不跑
  use(o) {
    const on = Object.assign(this.on, o), t = on.taa, [X, T] = kind(on), set = (m, d) => { if (same(m.defines, d)) return; m.defines = d; m.needsUpdate = true; };
    set(this.mX, X); if (t) set(this.mT, T); if (this.w) for (const r of this.T) r.setSize(...(t ? [this.w, this.h] : [2, 2])); this.cut = true;
  }
  // 别的画质档要换上的那几份。L 是各档的开关
  spare(L) { const out = [], seen = []; for (const on of L) kind(on).forEach((d, i) => { const m = i ? this.mT : this.mX; if (i && !on.taa || same(m.defines, d) || seen.some(([a, b]) => a === m && same(b, d))) return; seen.push([m, d]); out.push(new ShaderMaterial({ glslVersion: GLSL3, vertexShader: VS, fragmentShader: m.fragmentShader, uniforms: {}, defines: d, depthTest: false, depthWrite: false, blending: NoBlending, toneMapped: false })); }); return out; }
  plain(src, dst) { this.mL.uniforms.t.value = src.texture; this.pass(this.mL, dst); }
  // 这一帧该错开多少（像素）
  get shift() { return HAL[(this.fi + 1) & 15]; }
  // 把取景框错开不到一个像素，画完再摆回来
  nudge(camera, on) { const e = camera.projectionMatrix.elements; if (!on) { e[8] = this.k8; e[9] = this.k9; return; } this.k8 = e[8]; this.k9 = e[9]; const [x, y] = HAL[this.fi = (this.fi + 1) & 15]; this.mT.uniforms.uJ.value.set(x, y); e[8] -= 2 * x / this.w; e[9] -= 2 * y / this.h; }
  run(camera, out = null, time = 0, grip = null) {
    const { P, r } = this, e = camera.projectionMatrix.elements, S = this.scene, on = this.on; P.uP.value.set(1 / e[0], 1 / e[5], e[8], e[9]); P.uQ.value.set(e[10], e[14], camera.near, camera.far); this.tS.value = S.texture; const dof = on.dof && (this.fo.y > 0.004 || this.fo.z > 0.004); P.uSeed.value = on.taa ? this.fi & 7 : 0;
    this.mZ.uniforms.tD.value = S.depthTexture; if (on.ao || on.haze || dof) this.pass(this.mZ, this.Z, S);
    if (on.ao) { this.mA.uniforms.tZ.value = this.Z.texture; this.pass(this.mA, this.A[0], this.Z); this.mB.uniforms.t.value = this.A[0].texture; this.mB.uniforms.uD.value.set(1 / this.Z.width, 0); this.pass(this.mB, this.A[1], this.Z); this.mB.uniforms.t.value = this.A[1].texture; this.mB.uniforms.uD.value.set(0, 1 / this.Z.height); this.pass(this.mB, this.A[0], this.Z); this.mX.uniforms.tA.value = this.A[0].texture; }
    if (on.haze) { const m = camera.matrixWorld.elements, f = this.fog; f.uX.value.set(m[0], m[1], m[2]); f.uY.value.set(m[4], m[5], m[6]); f.uW.value.set(-m[8], -m[9], -m[10]); f.uEye.value.set(m[12], m[13], m[14]); f.uT.value = time; this.mH.uniforms.tZ.value = this.mI.uniforms.tZ.value = this.Z.texture; this.pass(this.mH, this.H[0], this.H[0]); this.mI.uniforms.t.value = this.H[0].texture; this.mI.uniforms.uD.value.set(1 / this.H[0].width, 0); this.pass(this.mI, this.H[1], this.H[0]); this.mI.uniforms.t.value = this.H[1].texture; this.mI.uniforms.uD.value.set(0, 1 / this.H[0].height); this.pass(this.mI, this.H[0], this.H[0]); this.mX.uniforms.tH.value = this.H[0].texture; }
    if (on.taa) {
      const u = this.mT.uniforms, A = this.T[this.ti ^= 1], B = this.T[this.ti ^ 1], m = camera.matrixWorld.elements, d = Math.hypot(m[12] - this.eye.x, m[13] - this.eye.y, m[14] - this.eye.z), t = -(m[8] * this.fwd.x + m[9] * this.fwd.y + m[10] * this.fwd.z);
      // 换镜头（一帧里挪了很远或转了很多）：前几帧用不上，从头攒
      u.uCut.value = this.cut || d > 0.45 || t < 0.94 ? 1 : 0; this.cut = false; this.eye.set(m[12], m[13], m[14]); this.fwd.set(-m[8], -m[9], -m[10]);
      u.tS.value = S.texture; u.tD.value = S.depthTexture; u.tO.value = B.texture; u.tA.value = this.A[0].texture; u.tH.value = this.H[0].texture; u.uAoK.value = this.look.uAoK.value; u.uRP.value.multiplyMatrices(this.vp, camera.matrixWorld); this.cv = camera; this.tool(...(grip || [])); this.vp.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
      P.uPx.value.set(1 / this.Z.width, 1 / this.Z.height); this.pass(this.mT, A); this.tS.value = A.texture;
    }
    if (dof) { this.mC.uniforms.tZ.value = this.Z.texture; this.pass(this.mC, this.D[0], S); this.mD.uniforms.t.value = this.D[0].texture; this.mE.uniforms.uR.value = this.mD.uniforms.uR.value = this.look.uDofR.value * this.h / 1080; this.pass(this.mD, this.D[1], this.D[0]); this.mE.uniforms.t.value = this.D[1].texture; this.pass(this.mE, this.D[0], this.D[1]); }
    this.mX.uniforms.tC.value = dof ? this.D[0].texture : this.none(); const { B, C } = this; this.pass(this.m1, B[0], S); for (let i = 1; i < B.length; i++) { this.m2.uniforms.t.value = B[i - 1].texture; this.pass(this.m2, B[i], B[i - 1]); }
    const W = [0.34, 0.40, 0.46, 0.52, 0.56]; for (let i = C.length - 1; i >= 0; i--) { const up = i === C.length - 1 ? B[i + 1] : C[i + 1]; this.m3.uniforms.t.value = up.texture; this.m3.uniforms.tL.value = B[i].texture; this.m3.uniforms.uW.value.set(1 - W[i], W[i]); this.pass(this.m3, C[i], up); }
    this.mX.uniforms.tB.value = C[0].texture; this.mX.uniforms.tD.value = S.depthTexture; P.uPx.value.set(1 / this.Z.width, 1 / this.Z.height); this.pass(this.mX, out); r.setRenderTarget(null);
  }
  none() { if (!this.zero) { this.zero = RT(); this.zero.setSize(1, 1); const { r } = this; r.setRenderTarget(this.zero); r.setClearColor(0, 0); r.clear(); r.setClearColor(0x000000, 1); } return this.zero.texture; }
  // 供开场前先编好
  get mats() { return [this.mZ, this.mA, this.mB, this.mH, this.mI, ...(this.on.taa ? [this.mT] : []), this.mC, this.mD, this.mE, this.m1, this.m2, this.m3, this.mX, this.mL]; }
}
