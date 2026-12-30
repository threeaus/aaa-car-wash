import { BufferAttribute, BufferGeometry, Camera, Color, DepthTexture, GLSL3, HalfFloatType, LinearFilter, Matrix4, Mesh, NearestFilter, NoBlending, ShaderMaterial, UnsignedIntType, Vector2, Vector4, WebGLRenderTarget } from 'three';

// 清晰度。整屏照手机原本的清晰度逐点算，多数手机算不动；少画几成再拉大，边沿就是锯齿、整张发糊。
// 这里场景只画一部分点，每一帧错开不到一个像素，再把一帧帧拼进一张高清的底片：镜头停住时越攒越细，边沿、细缝、灯管倒影都不再有台阶；镜头动时按深度把上一张底片挪到新位置接着攒。
// 手里的工具一直在动，混在一起攒会一路扫花底片：它不进底片，最后照成品的清晰度单独画在上面，被车身挡住的部分按场景深度抠掉（glsl.js 的 HID）。界面同样不走这里。
// 场景的 alpha 不是透明度，是给拼图看的记号：1 照常攒；水雾、水花、飞着的东西把它往下压，压得越低越只看眼前这一帧，不然一闪而过的水珠会被冲淡、拖尾
const PASS = 'void main(){gl_Position=vec4(position.xy,0.,1.);}', HEADS = 'precision highp float;precision highp sampler2D;out vec4 o;';
const mat = (fs, uniforms) => new ShaderMaterial({ glslVersion: GLSL3, vertexShader: PASS, fragmentShader: HEADS + fs, uniforms, depthTest: false, depthWrite: false, blending: NoBlending, toneMapped: false });
const quad = (m) => { const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); const q = new Mesh(g, m); q.frustumCulled = false; q.matrixAutoUpdate = false; return q; };
const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
const TAPS = [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, 1], [1, -1], [-1, -1]], at = (x, y) => `clamp(i+ivec2(${x},${y}),ivec2(0),m)`;

// 底片的 alpha 记这一点攒了几帧
const MERGE = `uniform sampler2D tC,tD,tH;uniform vec2 uIn,uOut,uJ;uniform mat4 uRe;uniform float uMv,uGo,uHard,uCap,uMean;uniform vec4 uK,uAct;
vec3 yc(vec3 c){return vec3(dot(c,vec3(.25,.5,.25)),dot(c,vec3(.5,0.,-.5)),dot(c,vec3(-.25,.5,-.25)));}
vec3 cy(vec3 c){return vec3(c.x+c.y-c.z,c.x+c.z,c.x-c.y-c.z);}
vec3 past(vec2 u){vec2 p=u*uOut,c=floor(p-.5)+.5,f=p-c,w0=f*(-.5+f*(1.-.5*f)),w1=1.+f*f*(-2.5+1.5*f),w2=f*(.5+f*(2.-1.5*f)),w3=f*f*(-.5+.5*f),w=w1+w2,a=(c-1.)/uOut,b=(c+w2/w)/uOut,d=(c+2.)/uOut;
  vec3 s=texture(tH,vec2(b.x,a.y)).rgb*(w.x*w0.y)+texture(tH,vec2(a.x,b.y)).rgb*(w0.x*w.y)+texture(tH,b).rgb*(w.x*w.y)+texture(tH,vec2(d.x,b.y)).rgb*(w3.x*w.y)+texture(tH,vec2(b.x,d.y)).rgb*(w.x*w3.y);
  return max(s/(w.x*w0.y+w0.x*w.y+w.x*w.y+w3.x*w.y+w.x*w3.y),0.);}
void main(){
  vec2 uv=gl_FragCoord.xy/uOut,p=uv*uIn+uJ;ivec2 i=ivec2(p),m=ivec2(uIn)-1;vec2 d=vec2(i)+.5-p;float q=uOut.x/uIn.x,kn=-uK.x*q*q,wn=0.,re=1.;vec3 a2=vec3(0.),lo=vec3(9.),hi=-lo,sn=a2,sw=a2;
  // 取样权重横竖分开算。二次样条正好盖住 3×3、到边上自己归零，换到下一个取样点时不跳；用别的，水雾里会显出一层细网格
  vec3 X=vec3(d.x-1.,d.x,d.x+1.),Y=vec3(d.y-1.,d.y,d.y+1.),nx=exp(X*X*kn),ny=exp(Y*Y*kn),bx=vec3(.5*(.5+d.x)*(.5+d.x),.75-d.x*d.x,.5*(.5-d.x)*(.5-d.x)),by=vec3(.5*(.5+d.y)*(.5+d.y),.75-d.y*d.y,.5*(.5-d.y)*(.5-d.y));
  ${TAPS.map(([x, y]) => `{vec4 s=texelFetch(tC,${at(x, y)},0);vec3 c=yc(s.rgb);float n=nx[${x + 1}]*ny[${y + 1}],w=bx[${x + 1}]*by[${y + 1}];a2+=c*c*w;lo=min(lo,c);hi=max(hi,c);sn+=c*n;wn+=n;sw+=c*w;re=min(re,1.-(1.-s.a)*min(1.,w*6.));}`).join('\n  ')}
  vec4 h=vec4(0.);
  if(uGo>.5){if(uMv<.5)h=texelFetch(tH,ivec2(gl_FragCoord.xy),0);
    else{float zc=texelFetch(tD,i,0).r,zm=zc,zl=0.,zr=0.,zd=0.,zu=0.;${TAPS.slice(1).map(([x, y], j) => `{float t=texelFetch(tD,${at(x, y)},0).r;zm=min(zm,t);${['zr=t;', 'zl=t;', 'zu=t;', 'zd=t;'][j] || ''}}`).join('')}
      // 深度：平面上的深度在屏幕上是线性的，照坡度推到这一点。斜着的地面、顶棚拿邻点的凑合，每帧差零点几个点，攒几十帧就成了拖影。周围有明显更近的东西（前景的边）才跟着它走
      zr-=zc;zl=zc-zl;zu-=zc;zd=zc-zd;float z=(1.-zc)*1.03<1.-zm?zm:zc-(abs(zr)<abs(zl)?zr:zl)*d.x-(abs(zu)<abs(zd)?zu:zd)*d.y;
      vec4 b=uRe*vec4(uv*2.-1.,z*2.-1.,1.);vec2 u=b.xy/b.w*.5+.5;if(b.w>0.&&min(u.x,u.y)>0.&&max(u.x,u.y)<1.)h=vec4(past(u),texture(tH,u).a);}}
  float N=min(h.a,uCap),rc=1.-smoothstep(0.,1.,re);
  vec3 wide=sw,H=yc(h.rgb),mu=sw,sg=sqrt(max(a2-mu*mu,0.));
  vec3 bl=max(lo,mu-uK.z*sg),bh=min(hi,mu+uK.z*sg),ce=.5*(bl+bh),ex=.5*(bh-bl)+.002,v=H-ce,t3=abs(v)/ex;float t=max(t3.x,max(t3.y,t3.z));
  // 静止的细线这一帧没画到，周围一圈就都没有它：只慢慢收，不当场抹掉。手底下正在变的一片收得快，冲掉的泥不赖着不走
  vec2 ad=(uv-uAct.xy)*vec2(uOut.x/uOut.y,1.);float ac=uAct.w*smoothstep(1.,.55,length(ad)/uAct.z),soft=mix(max(uK.w,ac),1.,uHard);rc=max(rc,min(.7,ac*1.5)*smoothstep(1.,2.5,t));
  soft=mix(1.,soft,smoothstep(12.,30.,N));if(t>1.){H=mix(H,ce+v/t,soft);N=mix(N,min(N,22.),soft);}
  // 攒得还少的地方先用平滑的。挨着的几个点要是有的取最近那一点、有的取平均，水雾里就是一片网点
  N*=1.-rc;H=mix(wide,H,min(1.,N));float al=mix(wn/(N*uMean+wn),1.,rc);
  o=vec4(cy(mix(H,mix(wide,sn/max(wn,1e-5),min(1.,N*.12)*(1.-rc)),al)),N+1.);}`;

const SHOW = `uniform sampler2D tH;uniform float uSharp,uSeed;uniform vec2 uOut;
float hs(vec2 p){return fract(52.98292*fract(dot(p,vec2(.06711056,.00583715))));}
void main(){ivec2 p=ivec2(gl_FragCoord.xy),m=ivec2(uOut)-1;
  vec3 e=texelFetch(tH,p,0).rgb,a=texelFetch(tH,max(p-ivec2(0,1),ivec2(0)),0).rgb,b=texelFetch(tH,max(p-ivec2(1,0),ivec2(0)),0).rgb,c=texelFetch(tH,min(p+ivec2(1,0),m),0).rgb,d=texelFetch(tH,min(p+ivec2(0,1),m),0).rgb;
  vec3 lo=min(min(a,b),min(c,d)),hi=max(max(a,b),max(c,d)),l=max(-min(lo,e)/(4.*hi+1e-4),(1.-max(hi,e))/(4.*lo-4.0001));float k=clamp(max(l.r,max(l.g,l.b)),-.1875,0.)*uSharp;
  o=vec4((k*(a+b+c+d)+e)/(4.*k+1.)+(hs(gl_FragCoord.xy+uSeed)-.5)/255.,1.);}`;

// 不经过底片、直接画到画布时：场景里那些记号留在了画布的透明通道里，有的宿主合成时会当真，补回不透明
export const solid = (r) => { const g = r.getContext(); r.state.buffers.color.setMask(true); g.colorMask(false, false, false, true); r.clear(true, false, false); g.colorMask(true, true, true, true); };

export class Fine {
  constructor(r, U) {
    this.r = r; this.S = U.shared; this.on = false; this.cam = new Camera(); this.n = 0; this.k = 0; this.go = false; this.hot = 0; this.loose = 0; this.px = 0; this.sig = 0; this.w = this.h = this.W = this.H = 0;
    this.c = new WebGLRenderTarget(4, 4, { minFilter: NearestFilter, magFilter: NearestFilter, stencilBuffer: false, depthTexture: new DepthTexture(4, 4, UnsignedIntType) });
    this.f = [0, 1].map(() => new WebGLRenderTarget(4, 4, { type: HalfFloatType, depthBuffer: false, minFilter: LinearFilter, magFilter: LinearFilter }));
    const f = (v) => ({ value: v }), u = (this.u = { tC: f(this.c.texture), tD: f(this.c.depthTexture), tH: f(null), uIn: f(new Vector2()), uOut: f(new Vector2()), uJ: f(new Vector2()), uRe: f(new Matrix4()), uMv: f(0), uGo: f(0), uHard: f(0), uCap: f(64), uMean: f(0.36), uK: f(new Vector4(2.2, 2.0, 1.25, 0.08)), uAct: f(new Vector4(0, 0, 1, 0)) });
    this.s = { tH: f(null), uOut: u.uOut, uSharp: f(0.6), uSeed: f(0) }; this.a = quad(mat(MERGE, u)); this.b = quad(mat(SHOW, this.s)); this.vp = new Matrix4(); this.pv = new Matrix4(); this.iv = new Matrix4(); this.eye = new Matrix4();
  }
  // 有的驱动建得出这几张离屏图，却画不进去、读不回来：开场先拿几个像素走一遍（攒一帧、挪一次再攒、上屏），颜色对得上才用这套画法，不然退回直接画到画布
  test() {
    const { r, u, s, f } = this, gl = r.getContext(), t = new WebGLRenderTarget(4, 4, { depthBuffer: false }), px = new Uint8Array(4), C = r.getClearColor(new Color()), A = r.getClearAlpha(); let ok = true;
    const to = (q) => { r.setRenderTarget(q); ok = ok && gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE; return ok; };
    this.size(8, 8, 4, 4); r.setClearColor(new Color().setRGB(0.2, 0.5, 0.8), 1); if (to(this.c)) r.clear(); r.setClearColor(C, A); u.uIn.value.set(4, 4); u.uOut.value.set(8, 8); u.uMv.value = 1; u.uRe.value.identity();
    for (let i = 0; i < 2; i++) { u.uGo.value = i; u.tH.value = f[i ^ 1].texture; if (to(f[i])) r.render(this.a, this.cam); } s.tH.value = f[1].texture;
    if (to(t)) { r.render(this.b, this.cam); r.readRenderTargetPixels(t, 1, 1, 1, 1, px); ok = [51, 128, 204].every((v, i) => Math.abs(v - px[i]) < 6); } r.setRenderTarget(null); t.dispose(); this.go = false; return (this.on = ok);
  }
  // W H 成品多大；w h 场景最多画多大
  size(W, H, w, h) { this.W = W; this.H = H; for (const t of this.f) t.setSize(W, H); this.c.setSize(w, h); this.fit(w, h); this.go = false; }
  // 只换场景画多少点，贴图不重建，随时可换
  fit(w, h) { this.w = w = Math.min(w, this.c.width); this.h = h = Math.min(h, this.c.height); this.c.viewport.set(0, 0, w, h); const q = (this.W / w) ** 2; this.N = Math.max(8, Math.min(32, Math.ceil(8 * q))); this.u.uMean.value = Math.PI / (this.u.uK.value.x * q); }
  cut() { this.go = false; }
  // hand 手里的工具，act 正在变的一片 (x, y, 半径, 多快)
  draw(scene, cam, hand, act) {
    const { r, S, u, c, w, h } = this, P = cam.projectionMatrix, e = P.elements, a = e[8], b = e[9]; cam.updateMatrixWorld(); this.vp.multiplyMatrices(P, cam.matrixWorldInverse); if (hand && !hand.visible) hand = null;
    // 镜头跳到别处：旧的对不上，从头攒
    { const m = cam.matrixWorld.elements, o = this.eye.elements; if (Math.hypot(m[12] - o[12], m[13] - o[13], m[14] - o[14]) > 0.6 || m[8] * o[8] + m[9] * o[9] + m[10] * o[10] < 0.93) this.go = false; this.eye.copy(cam.matrixWorld); }
    // 灯在变、亮光扫过：整屏的颜色都不是上一帧的了
    { const q = S.uSweep.value, g = S.uLamp.value * 3 + S.uFade.value * 5 + S.uExpo.value * 7 + q.y * (11 + q.x); if (Math.abs(g - this.sig) > 1e-4) this.hot = Math.max(this.hot, 3); this.sig = g; }
    this.n = (this.n + 1) % this.N; const x = halton(this.n + 1, 2) - 0.5, y = halton(this.n + 1, 3) - 0.5; e[8] -= 2 * x / w; e[9] -= 2 * y / h; S.uRes.value.set(w, h); S.uDk.value = w / this.W; S.uBias.value = Math.log2(w / this.W); if (hand) hand.visible = false;
    r.setRenderTarget(c); r.clear(); r.render(scene, cam); e[8] = a; e[9] = b; S.uDk.value = 1; S.uBias.value = 0; S.uRes.value.set(this.W, this.H);
    let d = 0; const p = this.pv.elements, q = this.vp.elements; for (let i = 0; i < 16; i++) d += Math.abs(p[i] - q[i]); const mv = d > 1e-6; u.uRe.value.copy(this.pv).multiply(this.iv.copy(this.vp).invert());
    // 镜头走得多快（成品上的点）决定旧底片收得多狠；镜头那点呼吸摆动不算动
    let px = 0; if (mv) for (let i = 0; i < 4; i++) { const m = u.uRe.value.elements, X = i & 1 ? 0.7 : -0.7, Y = i & 2 ? 0.7 : -0.7, Z = (e[14] - 3 * e[10]) / 3, D = m[3] * X + m[7] * Y + m[11] * Z + m[15]; px = Math.max(px, Math.hypot(((m[0] * X + m[4] * Y + m[8] * Z + m[12]) / D - X) * this.W, ((m[1] * X + m[5] * Y + m[9] * Z + m[13]) / D - Y) * this.H) / 2); } this.px = px;
    u.uMv.value = mv ? 1 : 0; u.uHard.value = this.hot > 0 ? 1 : Math.min(1, Math.max(0, (px - 0.4) / 2.6)); if (this.hot > 0) this.hot--; u.uCap.value = this.loose > 0 ? 4 : 2 * this.N; if (this.loose > 0) this.loose--; u.uGo.value = this.go ? 1 : 0; u.uIn.value.set(w, h); u.uOut.value.set(this.W, this.H); u.uJ.value.set(x, y); if (act) u.uAct.value.copy(act); else u.uAct.value.w = 0;
    u.tH.value = this.f[this.k].texture; this.k ^= 1; r.setRenderTarget(this.f[this.k]); r.clear(true, false, false); /* 手机显卡画之前不清一下，会先把旧内容从内存搬回来，白费一趟 */ r.render(this.a, this.cam); this.pv.copy(this.vp); this.go = true;
    this.s.tH.value = this.f[this.k].texture; this.s.uSeed.value = (this.s.uSeed.value + 5.588238) % 640; r.setRenderTarget(null); r.clear(); r.render(this.b, this.cam);
    if (hand) { S.tOcc.value = c.depthTexture; S.uOcc.value.set(w / this.W, h / this.H, x, y); hand.visible = true; r.render(hand, cam); S.uOcc.value.x = 0; S.tOcc.value = null; }
  }
}
