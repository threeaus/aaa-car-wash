import { BufferAttribute, BufferGeometry, Camera, ClampToEdgeWrapping, DoubleSide, DynamicDrawUsage, FloatType, GLSL3, HalfFloatType, LinearFilter, Mesh, NearestFilter, NoBlending, RGBAFormat, Scene, ShaderMaterial, UnsignedByteType, DataTexture, Matrix4, Vector2, Vector3, Vector4, WebGLRenderTarget } from 'three';
import { COMMON } from './glsl.js';
import { calm } from './seed.js';

const FSV = 'out vec2 v;void main(){v=position.xy*.5+.5;gl_Position=vec4(position.xy,0.,1.);}';
let fs;
const quad = (mat) => {
  if (!fs) {
    const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    fs = { scene: new Scene(), cam: new Camera(), mesh: new Mesh(g, mat) }; fs.mesh.frustumCulled = false; fs.scene.add(fs.mesh);
  }
  fs.mesh.material = mat; return fs;
};
export function fsPass(renderer, mat, target) {
  const f = quad(mat), old = renderer.getRenderTarget(), ac = renderer.autoClear;
  renderer.autoClear = false; renderer.setRenderTarget(target); renderer.render(f.scene, f.cam); renderer.setRenderTarget(old); renderer.autoClear = ac;
}
export const fsMat = (frag, uniforms, defines = {}) => new ShaderMaterial({ glslVersion: GLSL3, vertexShader: FSV, fragmentShader: 'in vec2 v;out vec4 o;\n' + frag, uniforms, defines, depthTest: false, depthWrite: false, blending: NoBlending });

// 把车身展开到贴图上：记下每个像素对应的位置（0）或法线（1）。dense：几块面挤在同一格时归贴得最密的那块——密封条、滚边是借旁边大面的格子用，不能反过来把大面的记录盖掉
const bakeM = (which, dense = false) => new ShaderMaterial({ glslVersion: GLSL3, side: DoubleSide, depthTest: dense, depthWrite: dense, blending: NoBlending, uniforms: { uOrg: { value: new Vector3() }, uScl: { value: 1 }, uCode: { value: 1 }, uTile: { value: new Vector3(0, 0, 1) }, uM: { value: new Matrix4() }, uJ: { value: new Vector2() } },
  vertexShader: 'uniform vec3 uOrg,uTile;uniform float uScl;uniform mat4 uM;uniform vec2 uJ;out vec3 a,w;void main(){w=(uM*vec4(uOrg+position*uScl,1.)).xyz;a=' + (which ? 'mat3(uM)*normal' : 'w') + ';gl_Position=vec4((uTile.xy+uv*uTile.z)*2.-1.+uJ,0.,1.);}', fragmentShader: 'uniform float uCode;uniform vec2 uJ;in vec3 a,w;out vec4 o;void main(){o=vec4(' + (which ? 'normalize(a)' : 'a') + ',uCode);' + (dense ? 'float s=max(length(dFdx(w)),length(dFdy(w)));gl_FragDepth=.49*s/(s+.02)+(uJ.x==0.?0.:.5);' : '') + '}' });
// 扩边：认准挨得最近的那一片，差得超过 r 的是别的零件，不掺进来——两片之间掺出来的位置哪儿都不是，永远洗不到
const dilM = () => fsMat('uniform sampler2D t;uniform float r;const ivec2 D[8]=ivec2[8](ivec2(1,0),ivec2(-1,0),ivec2(0,1),ivec2(0,-1),ivec2(1,1),ivec2(-1,1),ivec2(1,-1),ivec2(-1,-1));void main(){ivec2 p=ivec2(gl_FragCoord.xy);vec4 c=texelFetch(t,p,0);if(c.a<.5){vec4 s=vec4(0.),a=s;for(int i=0;i<8;i++){vec4 q=texelFetch(t,p+D[i],0);if(q.a>.5){if(a.a<.5)a=q;if(distance(q.xyz,a.xyz)<r)s+=vec4(q.xyz,1.);}}if(s.a>0.)c=vec4(s.xyz/s.a,a.a);}o=c;}', { t: { value: null }, r: { value: 9 } });
const cpM = () => fsMat('uniform sampler2D t;void main(){o=texelFetch(t,ivec2(gl_FragCoord.xy),0);}', { t: { value: null } });
// 重力在 UV 里的方向（m -> uv），须在扩边前算导数
const gravM = (u) => fsMat(`uniform sampler2D tP,tN;uniform float uS;void main(){ivec2 p=ivec2(gl_FragCoord.xy);vec4 c=texelFetch(tP,p,0);o=vec4(0.);if(c.a<.5)return;
      vec4 r=texelFetch(tP,p+ivec2(1,0),0),l=texelFetch(tP,p-ivec2(1,0),0),u=texelFetch(tP,p+ivec2(0,1),0),d=texelFetch(tP,p-ivec2(0,1),0);
      vec3 a=r.a>.5?r.xyz-c.xyz:c.xyz-l.xyz,b=u.a>.5?u.xyz-c.xyz:c.xyz-d.xyz;if((r.a<.5&&l.a<.5)||(u.a<.5&&d.a<.5))return;
      vec3 n=normalize(texelFetch(tN,p,0).xyz);vec3 g=vec3(0,-1,0);g-=n*dot(n,g);float s=length(g);
      float aa=dot(a,a),bb=dot(b,b),ab=dot(a,b),det=aa*bb-ab*ab;if(det<1e-14||max(aa,bb)>.01)return;float ga=dot(g,a),gb=dot(g,b);
      vec2 w=vec2(ga*bb-gb*ab,gb*aa-ga*ab)/det/uS;o=vec4(clamp(w,-6.,6.),smoothstep(.30,.75,s),1.);}`, u);
const simM = (u, flow) => fsMat(SIM, u, flow ? { FLOW: 1 } : {}), fillM = () => fsMat('uniform vec4 c;void main(){o=c;}', { c: { value: new Vector4() } });
const lookM = (frag, u) => fsMat('precision highp float;\n' + COMMON + 'uniform sampler2D tP,tN,tAO;\n' + frag, u);
// uK=1 只在建判定点时用一次：该点读到的四个像素里，若有明显一份属于别处（贴图共用、相邻碎片）或根本没有模型覆盖，b 写 0
const readM = (u) => fsMat(`uniform sampler2D tU,tS;uniform highp sampler2D tP,tQ;uniform float uK;void main(){ivec2 p=ivec2(gl_FragCoord.xy);vec4 q=texelFetch(tU,p,0)*255.;vec2 w=vec2(q.r+q.g*256.,q.b+q.a*256.)/65535.;o=textureLod(tS,w,0.);
      if(uK>.5){ivec2 n=textureSize(tP,0);vec2 g=w*vec2(n)-.5,f=fract(g);ivec2 b=ivec2(floor(g));vec3 Q=texelFetch(tQ,p,0).xyz;float e=0.;
        for(int j=0;j<2;j++)for(int i=0;i<2;i++){vec4 a=texelFetch(tP,clamp(b+ivec2(i,j),ivec2(0),n-1),0);if(a.a<.1||distance(a.xyz,Q)>.06)e+=(i==0?1.-f.x:f.x)*(j==0?1.-f.y:f.y);}
        if(e>.12)o.b=0.;}}`, { tP: { value: null }, tQ: { value: null }, uK: { value: 0 }, ...u });
// 供提前编译：建污渍贴图要用的（第一份是回读用的）/ 洗的时候要用的
export const dirtSeed = (looks) => [readM({ tU: { value: null }, tS: { value: null } }), bakeM(0), bakeM(1), bakeM(0, true), bakeM(1, true), gravM({}), dilM(), cpM(), fillM(), boundM(), ...looks.map((f) => lookM(f, {}))];
// 用 4×4 的小贴图把整套流程先走一遍，显卡就把每一步的状态都配好了
export function rehearseDirt(r, geo, half, looks, [read]) { const list = [{ geo, org: [0, 0, 0], scl: 1 }]; new DirtSim(r, list, null, { size: 4, look: 4, half, dense: true }).dispose(); const s = new DirtSim(r, list, null, { size: 4, look: 4, half }); for (const f of looks) s.makeLook(f, { tDecal: { value: null } }); s.fill(0, 0, 0, 0); fsPass(r, read.material, s.look); s.nudge = (sim) => fsPass(r, sim.material, s.b); return s; }
const NSP = 72, spotM = (u) => fsMat(`precision highp float;uniform sampler2D tP;uniform vec4 uB[${NSP}];uniform int n;uniform float b;
      float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
      float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
      float v3(vec3 p){return vn(p.xy+p.z*vec2(.71,.37))*.5+vn(p.zy*1.03+p.x*vec2(.43,.67)+9.)*.5;}
      void main(){vec4 P=texture(tP,v);if(P.a<.1){o=vec4(0.);return;}float e=(v3(P.xyz*11.)-.5)*.9+(v3(P.xyz*31.+4.)-.5)*.5+(v3(P.xyz*97.+8.)-.5)*.25,k=0.;
        for(int i=0;i<n;i++){float d=length(P.xyz-uB[i].xyz)/uB[i].w;k=max(k,1.-smoothstep(.30,1.20,d+e*1.25));}
        float w=v3(P.xyz*19.+3.)*.6+v3(P.xyz*57.+6.)*.4,q=k*mix(.62,.92,smoothstep(.30,.70,w));o=vec4(max(q,b*.8),max(q,b),0.,0.);}`, u), mudM = (u) => fsMat('uniform sampler2D tL;uniform float g;void main(){float a=textureLod(tL,v,0.).a;o=vec4(a,mix(g,1.,smoothstep(.05,.45,a)),0.,0.);}', u);
export const patchSeed = (looks) => [simM({}, false), spotM({}), mudM({}), ...looks.map((f) => lookM(f, {}))];
// 每个贴图槽都要占上（空的也行）：不占就都落在 0 号，立体贴图和平面贴图挤在一个槽上，这一笔会被驱动拒绝
export const simSeed = (flow) => simM(Object.fromEntries(['tS', 'tP', 'tN', 'tF', 'tL', ...(flow ? ['tMac'] : [])].map((k) => [k, { value: null }])), flow);

export const NB = 10;
export const T = { JET: 1, FOAM: 2, MITT: 3, TOWEL: 4, VAC: 5, BRUSH: 6, CLOTH: 7, FILL: 8, IRON: 9, OIL: 10, SHADE: 11, SLUR: 12, SCRUB: 13, WIPE: 14, LIFT: 15 };

const SIM = /* glsl */`
precision highp float;
uniform sampler2D tS,tP,tN,tF,tL;uniform float uDt,uFl,uT,uStep,uEvap,uPullK,uSlow,uSlur,uFilm;uniform vec4 uPull;uniform float uPullG;uniform int uN;uniform vec4 uA[${NB}],uB[${NB}],uC[${NB}];
#ifdef FLOW
uniform highp sampler3D tMac;uniform vec3 uMac0,uMac1;
#endif
float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
// 三维值噪声：四面体格子，四个角，和二维的一样快。不能把三维位置压成二维来取：总有一个朝向的面正好顺着被压掉的方向，
// 噪声在上面拉成一根根长条（驾驶侧斜着的车窗就是），泡沫边会长出尖毛
float h3(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float vs(vec3 p){vec3 s=floor(p+(p.x+p.y+p.z)/3.),x=p-s+(s.x+s.y+s.z)/6.,g=step(x.yzx,x),l=1.-g,i=min(g,l.zxy),j=max(g,l.zxy),a=x-i+1./6.,b=x-j+1./3.,c=x-.5;vec4 w=max(.5-vec4(dot(x,x),dot(a,a),dot(b,b),dot(c,c)),0.);w*=w;return .04+.92*dot(w,vec4(h3(s),h3(s+i),h3(s+j),h3(s+1.)))/(w.x+w.y+w.z+w.w);}
void main(){
  vec4 P=texture(tP,v);vec4 S=texture(tS,v);if(P.a<.1){o=S;return;}
  vec3 n=texture(tN,v).xyz;vec4 F=texture(tF,v);vec2 an=abs(n.xz);vec4 L=texture(tL,v);
  float col=an.x>an.y?P.z:P.x,nb=vs(P.xyz*8.)*.55+vs(P.xyz*21.+7.)*.45;  // nb：泡沫的边缘是鼓包，不拉丝
  #ifdef FLOW
  // 竖条先按 nb 错开再取噪声：直接取会一齿一齿一样宽，冲开的泡沫边成了梳子
  float ns=vn(vec2((col+(nb-.5)*.07)*38.,P.y*9.))*.62+vn(vec2(col*14.+7.,P.y*4.))*.38;
  ns=mix(vn(P.xz*13.)*.55+vn(P.xz*34.+5.)*.30+vn(P.xz*90.)*.15,ns,smoothstep(.15,.6,F.z));
  #else
  // 三层各转一个角度、再按 nb 推一推：都顺着坐标轴的话，铲过的泥印、擦过的沫边会排成一根根竖条
  vec2 iq=vec2(P.x-(P.y+P.z)*.5,(P.y-P.z)*.87)+(nb-.5)*vec2(.055,-.045);float ns=vn(mat2(.82,.57,-.57,.82)*iq*17.)*.55+vn(mat2(.42,-.91,.91,.42)*iq*41.)*.30+vn(mat2(.98,.17,-.17,.98)*iq*120.)*.15;
  #endif
  // 顽固度：厚泥块、青苔/霉斑、鸟粪要多停留一会儿才下得来
  float rs=1./(1.+1.7*smoothstep(.50,.95,L.g)*L.r+2.4*L.b),rg=1./(1.+.9*smoothstep(.45,.95,L.g)+1.2*L.b);
  float steep=F.z;
  // 顺重力平流：水沿细股快速下淌并冲走浮灰，泡沫缓慢下滑
  #ifdef FLOW
  float st=smoothstep(.50,.72,vn(vec2(col*46.,P.y*2.2))*.7+vn(vec2(col*17.+9.,P.y*.8))*.3)*steep;
  if(st>.01){vec4 U=texture(tS,v-F.xy*uFl*.75);if(texture(tP,v-F.xy*uFl*.75).a>.5){float a=U.a*(1.-uDt*.45);if(a>S.a&&U.a>.62){S.a=mix(S.a,a,st);S.r=max(0.,S.r-st*uDt*.9*S.a);S.g=max(min(S.g,.62),S.g-st*uDt*.25);}}}
  // 泥浆：借用 B 分量，跟着重力快速下淌，越淌越稀
  if(uSlur>.5){if(uStep>0.){float nf=vn(vec2(col*21.,P.y*1.6))*.65+vn(vec2(col*57.,P.y*4.))*.35;vec2 q=v-F.xy*uStep*(.30+.55*nf);vec4 U=texture(tS,q);float a=S.b*(1.-uStep*1.5);if(texture(tP,q).a>.5)a=max(a,U.b*(1.-uStep*(.45+1.3*(1.-smoothstep(.25,.6,nf)))));S.b=a*(1.-uStep*.12);}}
  else if(uStep>0.){if(steep>.05){float nf=vn(vec2(col*9.+(nb-.5)*2.2,P.y*2.6))*.75+vn(vec2(col*19.,P.y*5.))*.25;vec2 q=v-F.xy*uStep*(.005+.026*nf*nf)*smoothstep(.25,.9,S.b+.15);vec4 U=texture(tS,q);if(texture(tP,q).a>.5)S.b=mix(S.b,U.b,(U.b>S.b?.9:.22)*smoothstep(.40,.62,max(U.b,S.b)));}
    // 厚沫的边慢慢塌成细泡：相邻处落差太陡就互相匀一匀，匀到两三厘米宽为止；挨着的别的零件不掺进来
    vec2 e=1.5/vec2(textureSize(tS,0));vec4 q=vec4(texture(tS,v+vec2(e.x,0.)).b,texture(tS,v-vec2(e.x,0.)).b,texture(tS,v+vec2(0.,e.y)).b,texture(tS,v-vec2(0.,e.y)).b);float g=smoothstep(.20,.48,max(max(q.x,q.y),max(q.z,q.w))-min(min(q.x,q.y),min(q.z,q.w)));
    if(g>0.){
      #define NR(o) ((distance(texture(tP,v+o).xyz,P.xyz)<.05)?1.:0.)
      vec4 w=vec4(NR(vec2(e.x,0.)),NR(vec2(-e.x,0.)),NR(vec2(0.,e.y)),NR(vec2(0.,-e.y)));float n4=dot(w,vec4(1.));if(n4>.5)S.b=mix(S.b,dot(q,w)/n4,g*.45);}}
  #endif
  for(int i=0;i<uN;i++){
    vec4 A=uA[i],B=uB[i],C=uC[i];int cd=int(B.w+.5),gr=cd/16,ty=cd-gr*16;if(gr>0&&abs(P.a-float(gr))>.3)continue;
    vec3 ba=B.xyz-A.xyz,pa=P.xyz-A.xyz;float t=clamp(dot(pa,ba)/max(dot(ba,ba),1e-6),0.,1.);float d=length(pa-ba*t)/A.w;
    if(d>1.25)continue;
    if(ty==8){float fz=smoothstep(.35,.6,S.b);S=mix(S,vec4(C.xyz,C.w-1.),1.-smoothstep(.75-.20*fz,1.1,d-mix(ns*.34,(nb*.75+vs(P.xyz*52.)*.25-.36)*1.05,fz)));continue;}
    if(ty==11){float q=1.-smoothstep(.72,1.05,d+(ns-.5)*.12);S.r=min(S.r,mix(S.r,.16,q*C.w));continue;}
    if(ty==3||ty==14){bool w=ty==14;vec3 sx=ba-n*dot(ba,n);float sl=length(sx);sx=sl>1e-4?sx/sl:normalize(cross(n,vec3(.31,.17,.93)));vec3 sw=cross(n,sx);float ac=dot(w?P.xyz:P.xyz-B.xyz,sw),al=w?dot(P.xyz,sx)*1.7:uT;
      // 拖痕是毛条拉出来的：横着看一道一道，跟着手套走，边走边慢慢变；几遍叠在一起时以最后一遍为准。
      // 14 是收尾时自动补的那几下：东一下西一下，花纹要是也跟着落点走就成了一团团白斑，改按车身上的位置铺，补多少下都是同一片拖痕
      float f1=vn(vec2(ac*40.+vn(vec2(al*1.3,1.))*1.4,al*1.1)),f2=vn(vec2(ac*104.+7.,al*2.3+3.)),f3=vs(P.xyz*21.);float dm=d+(f3-.5)*.08+(f1-.5)*.26;float fc=smoothstep(-.35,.25,-dot(n,C.xyz)),core=(1.-smoothstep(.62,.92,dm))*fc*min(1.,C.w);
      float e3=core*uDt*C.w;S.g-=e3*4.4*rg;S.r-=e3*4.;S.a=max(S.a,min(.66,S.a+e3));
      float st3=smoothstep(.50,.86,f1*.62+f2*.38+(f3-.5)*.16);float tb=mix(.015+uFilm*(.75+.5*f3),.40,st3);float ks=w?core*.90:1.-exp(-core*uDt*20.);S.b=mix(S.b,S.b>tb?tb:mix(S.b,tb,.8),ks);
      float rd=smoothstep(.74,.98,dm)*(1.-smoothstep(1.02,1.22,dm))*(w||sl<1e-4?0.:fc);S.b=max(S.b,mix(S.b,.22+.70*f3*(.45+f2),rd*mix(.10,1.,smoothstep(.22,.50,S.b))*(1.-exp(-uDt*7.))));continue;}
    // 轮毂刷：中间起厚沫，往外薄成一圈细泡，盖到还没刷净的地方上；刷净的范围比沫小一圈，来回刷多少遍边上都留着过渡，不会磨成一刀切
    if(ty==13){float nn=vn(P.zy*vec2(43.,41.)+P.x*9.)*.6+vn(P.zy*108.+3.)*.4,fc=smoothstep(-.35,.25,-dot(n,C.xyz))*min(1.,C.w),q=d+(nb-.5)*.20+(nn-.5)*.26,lk=(1.-smoothstep(.50,1.18,q))*fc;
      S.a=max(S.a,min(.36*(1.-smoothstep(.92,1.24,q))*fc,S.a+uDt*3.));if(lk<=0.)continue;float e=(1.-smoothstep(.52,1.08,q))*fc*C.w*uDt,f0=smoothstep(.58,1.06,q);
      S.g=min(S.g,max(S.g-e*4.5*rg*(.60+.40*S.b),f0*.55));S.r=min(S.r,max(S.r-e*5.,f0*.80));S.b=max(S.b-e*.5,min(mix(.64,.80,smoothstep(.25,.72,nn))*smoothstep(0.,.60,lk),S.b+C.w*lk*uDt*.9));S.a=min(.6,S.a+e*2.);continue;}
    if(ty==6){float wd=.36*(1.-smoothstep(.78,1.16,d+(nb-.5)*.16))*smoothstep(-.35,.25,-dot(n,C.xyz))*min(1.,C.w);S.a=max(S.a,min(wd,S.a+uDt*3.));}  // 泡沫外头先洇开一圈湿
    float ne=ty==2?nb:ty==1?mix(ns,nb,.55*smoothstep(.10,.40,S.b)):ns;
    #ifdef FLOW
    if(ty==4){vec3 sx=ba-n*dot(ba,n);float sl=length(sx);sx=sl>1e-4?sx/sl:normalize(cross(n,vec3(.31,.17,.93)));ne=mix(.5,vn(vec2(dot(P.xyz-A.xyz,cross(n,sx))*24.,dot(P.xyz,sx)*3.))*.6+nb*.4,.6);}  // 毛巾的边顺着擦的方向，不是水往下淌的竖条
    #endif
    d+=(ne-.5)*.30;
    float k=1.-smoothstep(.50,1.,d),fk=-dot(n,C.xyz);float face=smoothstep(-.35,.25,fk);
    #ifdef FLOW
    // 车外喷的水和沫会裹住窗台、密封条这些朝天朝地的窄面；门缝、把手坑的侧壁哪怕背着喷头也会被填进去，看周围那片大面朝哪边（见 soft.js）。整片背过去的照旧不沾
    if(ty<3&&k>0.){face=smoothstep(-.80,-.20,fk);if(face<1.){vec3 m=textureLod(tMac,(P.xyz-uMac0)*uMac1,0.).xyz*2.-1.;float l=length(m);if(l>.3)face=max(face,smoothstep(-.35,.15,-dot(m,C.xyz)/l));}}
    #endif
    k*=face*C.w;if(k<=0.)continue;float e=k*uDt;
    if(ty==1){float r0=S.r;S.r-=e*7.*rs;if(uSlur>.5)S.b=min(1.,S.b+e*7.*(1.-min(1.,e*2.2))+(r0-max(S.r,0.))*1.9);S.g=S.g>.5?max(.5,S.g-e*2.5):S.g;S.b-=e*7.;S.a=min(1.,S.a+e*12.);}
    else if(ty==2){float ed=1.-smoothstep(.2,1.,d),cl=vs(P.xyz*36.)*.55+vs(P.xyz*92.+3.)*.45;ed*=mix(smoothstep(.36,.60,cl+(ed-.30)*1.1),1.,smoothstep(.45,.80,ed));S.b=min(1.,S.b+e*2.4*ed);S.a=min(1.,S.a+e*1.5);S.r-=e*.8;}
    else if(ty==12){S.b=max(S.b,C.w*(1.-smoothstep(.3,1.,d)));S.a=min(1.,S.a+uDt*3.);S.r-=uDt*.10;continue;}
    else if(ty==4){S.a-=e*8.;S.b-=e*8.;S.r-=e*3.;S.g-=e*3.;}
    else if(ty==5){S.r-=e*7.*rs;}
    else if(ty==6){S.g-=e*4.5*rg*(.60+.40*S.b);S.r-=e*5.;S.b=max(S.b-e*.5,min(mix(.30,.74,smoothstep(.22,.74,ns))*smoothstep(0.,.75,k),S.b+e*.55));S.a=min(.6,S.a+e*2.);}
    else if(ty==7){S.a-=e*8.;S.b-=e*8.;S.r-=e*5.;S.g-=e*4.;}
    else if(ty==15){S.g-=e*4.5*rg;S.r-=e*5.;}
    else if(ty==9){S.b=min(1.,S.b+e*2.6);S.a=min(1.,S.a+e*2.);S.r-=e*1.2;}
    else if(ty==10){S.a=min(1.,S.a+e*2.8);}
  }
  S.a-=((S.a>.70?uDt*.22:0.)+uSlow*.0035)*uEvap;S.b-=uSlow*(S.b>.5?.005:S.b>.2?.002:0.);
  if(uPullK>0.&&(uPullG<.5||(uPullG<1.5?P.a<2.5:P.a>2.5))){float b0=S.b,g0=S.g;S=mix(S,max(uPull,0.),step(vec4(0.),uPull)*(1.-exp(-uPullK*uDt)));if(uPull.z>.5)S.b=max(S.b,b0);S.g=min(S.g,g0);}
  o=clamp(S,0.,1.);
}`;

// 污渍贴图分成 TN×TN 格，先量出每格落在车上哪一块（位置压成八位，三厘米一档）
const TN = 64, LO = -4.1, SPN = 8.2;
const boundM = () => fsMat(`uniform highp sampler2D tP;void main(){ivec2 g=ivec2(gl_FragCoord.xy);bool M=g.x>=${TN};int n=textureSize(tP,0).x/${TN};ivec2 q=ivec2(M?g.x-${TN}:g.x,g.y)*n;vec3 m=vec3(9.);float h=0.;
      for(int j=0;j<n;j++)for(int i=0;i<n;i++){vec4 p=texelFetch(tP,q+ivec2(i,j),0);if(p.a>.1){m=min(m,M?-p.xyz:p.xyz);h=1.;}}m=((M?-m:m)-(${LO.toFixed(1)}))/${SPN.toFixed(1)}*255.;o=vec4((M?ceil(m):floor(m))/255.,h);}`, { tP: { value: null } });
let cells; const cellPos = () => { if (!cells) { const A = new Float32Array(TN * TN * 12), e = 2 / TN; for (let i = 0; i < TN * TN; i++) { const x = (i % TN) * e - 1, y = (i / TN | 0) * e - 1; A.set([x, y, 0, x + e, y, 0, x + e, y + e, 0, x, y + e, 0], i * 12); } cells = new BufferAttribute(A, 3); } return cells; };

export class DirtSim {
  static lazy = false; // 手机上打开：隔帧合并计算
  // later：摊平、求流向、扩边先不做，由外面把 todo 里的活一件件做完，做完之前贴图还不能用
  constructor(renderer, list, tAO, { size, look, half, flow: fl = true, later = false, dense = false }) {
    this.r = renderer; this.size = size;
    const opt = (type, filter = LinearFilter) => ({ type, format: RGBAFormat, minFilter: filter, magFilter: filter, depthBuffer: false, stencilBuffer: false, generateMipmaps: false, wrapS: ClampToEdgeWrapping, wrapT: ClampToEdgeWrapping });
    const ty = half ? HalfFloatType : UnsignedByteType; this.half = half;
    const rt = (s = size, t = ty, f) => new WebGLRenderTarget(s, s, opt(t, f));
    const pos = rt(size, HalfFloatType, NearestFilter), nrm = rt(size, HalfFloatType, NearestFilter), tmp = new WebGLRenderTarget(size, size, { ...opt(HalfFloatType, NearestFilter), depthBuffer: dense });
    // UV 空间栅格化：静止姿态位置 / 法线
    const sc = new Scene(), cam = new Camera();
    const ms = list.map((m) => { const q = new Mesh(m.geo); q.frustumCulled = false; sc.add(q); return q; });
    const todo = this.todo = [], step = later ? 16 : ms.length || 1;
    // 滚边、窗框、密封条在贴图上不到一个像素宽，按像素中心画会漏掉：先往四角各错开半个像素画一遍垫底，再照正常位置画
    const J = 1 / size, JIT = [[J, J], [-J, J], [J, -J], [-J, -J]];
    for (const [w, target] of [[0, pos], [1, nrm]]) { for (const jit of size > 64 ? [1, 0] : [0]) for (let a = 0; a < (ms.length || 1); a += step) todo.push(() => {
      const old = renderer.getRenderTarget(), oc = renderer.getClearAlpha(); renderer.setClearAlpha(0);
      ms.forEach((q, i) => { if (!(q.visible = i >= a && i < a + step)) return; q.material = bakeM(w, dense); q.material.uniforms.uOrg.value.set(...list[i].org); q.material.uniforms.uScl.value = list[i].scl; q.material.uniforms.uCode.value = list[i].code || 1; if (list[i].tile) q.material.uniforms.uTile.value.set(...list[i].tile); if (list[i].M) q.material.uniforms.uM.value.copy(list[i].M); });
      renderer.setRenderTarget(dense ? tmp : target); if (!a && (jit || size <= 64)) renderer.clear(); if (jit) for (const [x, y] of JIT) { for (const q of ms) if (q.visible) q.material.uniforms.uJ.value.set(x, y); renderer.render(sc, cam); } else renderer.render(sc, cam); ms.forEach((q) => { if (q.visible) q.material.dispose(); }); renderer.setRenderTarget(old); renderer.setClearAlpha(oc);
    }); if (dense) todo.push(() => { cp.uniforms.t.value = tmp.texture; fsPass(renderer, cp, target); }); }
    const dil = dilM(), cp = cpM();
    const flow = rt(size, HalfFloatType, NearestFilter);
    const fm = gravM({ tP: { value: pos.texture }, tN: { value: nrm.texture }, uS: { value: size } });
    todo.push(() => fsPass(renderer, fm, flow)); for (const [t, r] of [[pos, 0.12], [nrm, 0.9], [flow, 99]]) todo.push(() => { dil.uniforms.r.value = r; for (let k = 0; k < 3; k++) { dil.uniforms.t.value = t.texture; fsPass(renderer, dil, tmp); cp.uniforms.t.value = tmp.texture; fsPass(renderer, cp, t); } });
    todo.push(() => { tmp.dispose(); dil.dispose(); fm.dispose(); }); this.cp = cp; if (!later) while (todo.length) todo.shift()();
    this.pos = pos; this.nrm = nrm; this.flow = flow;
    this.a = rt(); this.b = rt();
    const L = this.look = rt(look, UnsignedByteType); L.texture.generateMipmaps = true; L.texture.minFilter = LinearFilter;
    this.lookArgs = { tAO };
    this.u = { tS: { value: null }, tP: { value: pos.texture }, tN: { value: nrm.texture }, tF: { value: flow.texture }, tL: { value: L.texture }, uEvap: { value: 1 }, uSlow: { value: 0 }, uSlur: { value: 0 }, uFilm: { value: 0 }, uPullK: { value: 0 }, uPull: { value: new Vector4(-1, -1, -1, -1) }, uPullG: { value: 0 }, uDt: { value: 0 }, uFl: { value: 0 }, uT: { value: 0 }, uStep: { value: 0 }, tMac: { value: null }, uMac0: { value: new Vector3() }, uMac1: { value: new Vector3() }, uN: { value: 0 }, uA: { value: [] }, uB: { value: [] }, uC: { value: [] } };
    for (let i = 0; i < NB; i++) { this.u.uA.value.push(new Vector4()); this.u.uB.value.push(new Vector4()); this.u.uC.value.push(new Vector4()); }
    this.sim = simM(this.u, fl);
    this.fillM = fillM();
    this.fadeM = fsMat('uniform sampler2D t;uniform float k;void main(){o=max(vec4(0.),texelFetch(t,ivec2(gl_FragCoord.xy),0)*k-.004);}', { t: { value: null }, k: { value: 1 } });
    this.state = { value: this.a.texture }; this.live = 0; this.acc = 0;
  }
  makeLook(frag, uniforms, keep) {
    const m = this.lookM || lookM(frag, { uTime: { value: 0 }, uLamp: { value: 1 }, uExpo: { value: 1 }, tP: { value: this.pos.texture }, tN: { value: this.nrm.texture }, tAO: { value: this.lookArgs.tAO }, ...uniforms });
    fsPass(this.r, m, this.look); if (keep) this.lookM = m; else m.dispose();
  }
  fill(r, g, b, a) { this.eq = true; this.held = null; this.fillM.uniforms.c.value.set(r, g, b, a); fsPass(this.r, this.fillM, this.a); fsPass(this.r, this.fillM, this.b); this.state.value = this.a.texture; this.live = 0; }
  // 断点续洗：把均匀的薄沫改写成手套擦过的弧形沫痕
  // film：手套擦过还留多厚一层薄沫，要和真洗时一样，否则接下来的冲洗站一到就算冲好了
  smear(film = 0) {
    this.flush();
    if (!this.smearM) this.smearM = fsMat(`precision highp float;uniform sampler2D tS,tP,tN;uniform float uFilm;
      float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
      float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
      void main(){vec4 S=texture(tS,v),P=texture(tP,v);vec3 n=abs(texture(tN,v).xyz);vec2 q=n.y>.7?P.xz:n.x>n.z?P.zy:P.xy;
        // 补印叠了很多层，沫的边是陡的：先看四周几厘米里平均有多厚，由厚到薄慢慢过渡
        float ab=S.b,an=1.;if(P.a>.1&&S.g<.05&&S.b>.33)for(int i=0;i<14;i++){float a=float(i)*2.4,r=(.35+.65*float(i)/13.)*.0085;vec2 u=v+vec2(cos(a),sin(a))*r;vec4 p=texture(tP,u);if(p.a>.1&&distance(p.xyz,P.xyz)<.10){ab+=texture(tS,u).b;an++;}}ab/=an;
        if(P.a>.1&&S.g<.05&&S.b>.004&&ab<.97){vec2 g=q/.42,c0=floor(g);float e=.5,wb=vn(q*7.)*.16+vn(q*26.)*.07;
          // 一把压一把：每一把是一段弧，边缘羽化，后擦的盖住先擦的
          for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 c=c0+vec2(i,j),ct=(c+.5+(vec2(h(c),h(c+7.))-.5)*.8)*.42;float m=1.-smoothstep(.20,.40,length(q-ct)+wb-.10);if(m<=0.)continue;float th=(h(c+3.)-.5)*1.5;vec2 w=q-ct-vec2(sin(th),cos(th))*.62;float r=length(w),k=atan(-w.x,-w.y);e=mix(e,vn(vec2(r*36.+h(c)*40.,k*3.))*.62+vn(vec2(r*95.,k*6.+h(c)*9.))*.38,m);}
          float bl=vn(q*6.+3.)*.45+vn(q*17.+1.)*.33+vn(q*46.)*.22;S.b=mix(S.b,mix(.015+uFilm*(.75+.5*vn(q*21.+5.)),.46,smoothstep(.52,.80,e*.46+bl*.62+(vn(q*90.)-.5)*.14))*smoothstep(.02,.33,S.b),smoothstep(.96,.48,ab+(vn(q*33.)*.6+vn(q*88.)*.4-.5)*.34));}
        o=S;}`, { tS: { value: null }, tP: { value: this.pos.texture }, tN: { value: this.nrm.texture }, uFilm: { value: 0 } });
    this.smearM.uniforms.uFilm.value = film; this.smearM.uniforms.tS.value = this.a.texture; fsPass(this.r, this.smearM, this.b); this.eq = false; [this.a, this.b] = [this.b, this.a]; this.state.value = this.a.texture;
  }
  // 按 look.a 里的遮罩铺初始泥量：只有溅到的地方才有
  // 泥外面还蒙着多少灰膜由 g 决定
  seed(g = 1) {
    if (!this.seedM) this.seedM = mudM({ tL: { value: null }, g: { value: g } }); this.seedM.uniforms.tL.value = this.look.texture; this.eq = true;
    fsPass(this.r, this.seedM, this.a); fsPass(this.r, this.seedM, this.b); this.state.value = this.a.texture; this.live = 0;
  }
  // 一摊一摊地弄脏：B = [[x,y,z,半径]…]，边缘参差，斑外只留一层薄灰 base
  patch(B, base) {
    const N = NSP, m = this.patM || (this.patM = spotM({ tP: { value: this.pos.texture }, uB: { value: Array.from({ length: N }, () => new Vector4()) }, n: { value: 0 }, b: { value: 0 } })), u = m.uniforms;
    u.n.value = Math.min(N, B.length); u.b.value = base; B.slice(0, N).forEach((q, i) => u.uB.value[i].set(...q)); this.held = null; this.eq = true; fsPass(this.r, m, this.a); fsPass(this.r, m, this.b); this.state.value = this.a.texture; this.live = 0;
  }
  fade(k) { this.flush(); const u = this.fadeM.uniforms; u.t.value = this.a.texture; u.k.value = k; fsPass(this.r, this.fadeM, this.b); this.eq = false; [this.a, this.b] = [this.b, this.a]; this.state.value = this.a.texture; }
  // 整体收敛到某个状态（分量为 -1 表示保持不变），用于一道大工序全部完成之后
  // part：0 全部 1 车厢 2 前后备箱
  pull(r, g, b, a, sec = 2.5, k = 2.2, part = 0) { this.u.uPull.value.set(r, g, b, a); this.u.uPullG.value = part; this.pullT = sec; this.pullK = k; }
  dispose() { for (const t of [this.pos, this.nrm, this.flow, this.a, this.b, this.look]) t.dispose(); for (const m of [this.sim, this.fillM, this.fadeM, this.cp, this.smearM, this.seedM, this.patM, this.lookM]) if (m) m.dispose(); const s = this.sv; if (s) { const gl = this.r.getContext(); gl.deleteBuffer(s.b); gl.deleteSync(s.f); s.t.dispose(); s.m.dispose(); } if (this.tl) this.tl.mesh.geometry.dispose(); this.sv = this.tl = null; }
  // brushes: [{a,b,r,type,dir,k,g}]，坐标均为静止姿态
  // 手机上隔帧合并计算：同一把工具的前后两段接成一段，时间相加，结果一样，读写显存减半
  step(dt, brushes) {
    if (!DirtSim.lazy) return this.run(dt, brushes); if (this.live <= 0 && !brushes.length && !(this.pullT > 0) && !this.held) return;
    const h = this.held, near = (a, b) => Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) + Math.abs(a[2] - b[2]) < 1e-4;
    if (!h) { this.held = { dt, L: brushes.slice() }; if (dt < 0.026) return; } else if (h.L.length === brushes.length && brushes.every((q, i) => q.type === h.L[i].type && (q.g || 0) === (h.L[i].g || 0) && near(q.a, h.L[i].b))) { h.dt += dt; h.L = brushes.map((q, i) => ({ ...q, a: h.L[i].a })); } else if (h.L.length + brushes.length <= NB) { const t = h.dt + dt, part = (q, w) => q.type === T.FILL || q.type === T.SHADE || q.type === T.SLUR ? q : { ...q, k: q.k * w }; h.L = [...h.L.map((q) => part(q, h.dt / t)), ...brushes.map((q) => part(q, dt / t))]; h.dt = t; } else { this.flush(); this.held = { dt, L: brushes.slice() }; if (dt < 0.026) return; }
    this.flush();
  }
  flush() { const h = this.held; if (h) { this.held = null; this.run(h.dt, h.L); } }
  run(dt, brushes) {
    if (this.pullT > 0) { this.pullT -= dt; this.live = Math.max(this.live, 0.2); } this.u.uPullK.value = this.pullT > 0 ? this.pullK : 0;
    if (brushes.length) this.live = 6; if (this.live <= 0) return; this.live -= dt;
    const u = this.u, n = Math.min(NB, brushes.length); this.acc += dt;
    u.uStep.value = 0; if (this.acc > (this.u.uSlur.value ? 0.055 : 0.12)) { u.uStep.value = this.acc; this.acc = 0; }
    // 蒸发极慢，逐帧扣会被半精度截断放大，攒够半秒再扣一次
    this.ev = (this.ev || 0) + dt; u.uSlow.value = 0; if (this.ev > 0.5) { u.uSlow.value = this.ev; this.ev = 0; }
    u.uDt.value = dt; u.uT.value += dt; u.uN.value = n;
    for (let i = 0; i < n; i++) { const q = brushes[i]; u.uA.value[i].set(...q.a, q.r); u.uB.value[i].set(...q.b, q.type + 16 * (q.g || 0)); u.uC.value[i].set(...q.dir, q.k); }
    u.uFl.value = dt; u.tS.value = this.a.texture; const T = this.tl || this.got();
    // 整体收敛时处处都在变，整张算
    if (T && !(this.pullT > 0) && brushes.length <= NB) this.part(T, dt, brushes, n); else { fsPass(this.r, this.sim, this.b); this.eq = false; } [this.a, this.b] = [this.b, this.a]; this.state.value = this.a.texture;
  }
  // 每格的范围由显卡算好、不等它，答到了才开始挑格子；读不回来就一直整张算
  got() {
    const r = this.r, gl = r.getContext(), s = this.sv; if (s === null || typeof gl.fenceSync !== 'function' || typeof gl.getBufferSubData !== 'function' || this.size < 256) return null;
    if (!s) {
      const m = boundM(), t = new WebGLRenderTarget(TN * 2, TN, { type: UnsignedByteType, format: RGBAFormat, minFilter: NearestFilter, magFilter: NearestFilter, depthBuffer: false }), b = gl.createBuffer(), old = r.getRenderTarget(); m.uniforms.tP.value = this.pos.texture; fsPass(r, m, t); r.setRenderTarget(t);
      gl.bindBuffer(gl.PIXEL_PACK_BUFFER, b); gl.bufferData(gl.PIXEL_PACK_BUFFER, TN * TN * 8, gl.STREAM_READ); gl.readPixels(0, 0, TN * 2, TN, gl.RGBA, gl.UNSIGNED_BYTE, 0); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); r.setRenderTarget(old); this.sv = { b, t, m, f: gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0) }; gl.flush(); return null;
    }
    const w = gl.clientWaitSync(s.f, 0, 0); if (w === gl.TIMEOUT_EXPIRED) return null; const U = new Uint8Array(TN * TN * 8); if (w !== gl.WAIT_FAILED) { gl.bindBuffer(gl.PIXEL_PACK_BUFFER, s.b); gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, U); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); }
    gl.deleteBuffer(s.b); gl.deleteSync(s.f); s.t.dispose(); s.m.dispose(); this.sv = null; const id = [], X = [], at = (x, y, k) => U[(y * TN * 2 + x) * 4 + k]; for (let i = 0; i < TN * TN; i++) { const x = i % TN, y = i / TN | 0; if (at(x, y, 3) < 128) continue; id.push(i); for (const o of [0, TN]) for (let k = 0; k < 3; k++) X.push(at(x + o, y, k) / 255 * SPN + LO); } if (!id.length) return null;
    const N = id.length, g = new BufferGeometry(); g.setAttribute('position', cellPos()); g.setIndex(new BufferAttribute(new Uint16Array(TN * TN * 6), 1).setUsage(DynamicDrawUsage)); const mesh = new Mesh(g, this.sim), scene = new Scene(); mesh.frustumCulled = false; scene.add(mesh);
    return this.tl = { N, id, X, mesh, scene, hot: new Float32Array(N).fill(-1), last: new Float32Array(N), by: new Uint32Array(N), f: 0, now: 0, at: 0, lap: 0, prev: [] };
  }
  // 工具够得着的格子（水还要算上往下淌的那一截）每帧算；别处的滑沫、蒸发轮着来，八分之一秒轮一圈。
  // 两张贴图来回倒，这一帧写过、下一帧不再写的格子要补抄一遍，两张才一致
  part(T, dt, brushes, n) {
    const { X, hot, by, last, id, N } = T, u = this.u, now = (T.now += dt), f = ++T.f; if (!this.eq) { this.cp.uniforms.t.value = this.a.texture; fsPass(this.r, this.cp, this.b); this.eq = true; T.prev = []; }
    for (let k = 0; k < n; k++) {
      const q = brushes[k], R = q.r * 1.25 + 0.01, jet = q.type === 1, dn = R + (jet ? 0.9 : 0), till = now + (jet ? 1.6 : 0.2), x0 = Math.min(q.a[0], q.b[0]) - R, x1 = Math.max(q.a[0], q.b[0]) + R, y0 = Math.min(q.a[1], q.b[1]) - dn, y1 = Math.max(q.a[1], q.b[1]) + R, z0 = Math.min(q.a[2], q.b[2]) - R, z1 = Math.max(q.a[2], q.b[2]) + R;
      for (let i = 0, j = 0; i < N; i++, j += 6) if (X[j] < x1 && X[j + 3] > x0 && X[j + 1] < y1 && X[j + 4] > y0 && X[j + 2] < z1 && X[j + 5] > z0) hot[i] = till;
    }
    const A = [], C = []; for (let i = 0; i < N; i++) if (hot[i] > now) { A.push(i); by[i] = f; last[i] = now; } let m = Math.min(N, Math.ceil(N * dt / 0.12)), age = 0; const lap = T.lap;
    while (m-- > 0) { const i = T.at; if (++T.at >= N) { T.at = 0; T.lap++; } if (by[i] === f) continue; if (!C.length) age = Math.min(0.5, now - last[i]); C.push(i); by[i] = f; last[i] = now; }
    const D = T.prev.filter((i) => by[i] !== f), g = T.mesh.geometry, ix = g.index, I = ix.array; let c = 0; for (const L of [A, C, D]) for (const i of L) { const v = id[i] * 4; I[c++] = v; I[c++] = v + 1; I[c++] = v + 2; I[c++] = v; I[c++] = v + 2; I[c++] = v + 3; } T.prev = A.concat(C); if (!c) return;
    ix.clearUpdateRanges(); ix.addUpdateRange(0, c); ix.needsUpdate = true; const r = this.r, old = r.getRenderTarget(), ac = r.autoClear; r.autoClear = false; r.setRenderTarget(this.b);
    const go = (mat, from, len) => { if (!len) return; T.mesh.material = mat; g.setDrawRange(from * 6, len * 6); r.render(T.scene, fs.cam); }; u.uSlow.value = 0; go(this.sim, 0, A.length);
    u.uDt.value = u.uStep.value = age; u.uFl.value = Math.min(age, 0.03); u.uN.value = 0; u.uSlow.value = lap & 3 ? 0 : age * 4; go(this.sim, A.length, C.length); this.cp.uniforms.t.value = this.a.texture; go(this.cp, A.length + C.length, D.length); r.setRenderTarget(old); r.autoClear = ac;
  }
}

// 判定点：离线算好的可见采样点。状态直接从 GPU 污渍贴图回读，画面上还脏就不算过；回读不可用的环境退回 CPU 镜像
const proven = new WeakMap(); // 哪块画布的回读链路已经验过，走得通哪一种
export class Probe {
  // later：不当场等显卡。验证那一趟先发出去，等 got() 答到了，再由外面调 proof() 收
  constructor(renderer, sim, d, later = false) {
    Object.assign(this, d); const n = this.count = d.n; this.r = renderer; this.sim = sim; this.S = new Float32Array(n * 4); this.ver = 0; this.cache = new Map(); this.mode = 'cpu'; this.age = 9;
    const W = this.w = 256, H = this.h = Math.ceil(n / W), U = new Uint8Array(W * H * 4); for (let i = 0; i < n; i++) { const u = d.U[i * 2], v = d.U[i * 2 + 1]; U[i * 4] = u & 255; U[i * 4 + 1] = u >> 8; U[i * 4 + 2] = v & 255; U[i * 4 + 3] = v >> 8; }
    this.tex = new DataTexture(U, W, H, RGBAFormat); this.tex.needsUpdate = true; this.rt = new WebGLRenderTarget(W, H, { type: UnsignedByteType, format: RGBAFormat, minFilter: NearestFilter, magFilter: NearestFilter, depthBuffer: false });
    this.m = readM({ tU: { value: this.tex }, tS: { value: null } });
    this.buf = new Uint8Array(W * H * 4); const gl = this.gl = renderer.getContext();
    // 用一组已知值验证回读链路；同一趟顺带找出读错地方、怎么洗都不会变的点（this.dead），它们不参与判定与提醒
    const Q = new Float32Array(W * H * 4), u = this.m.uniforms; for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) Q[i * 4 + k] = d.P[i * 3 + k]; u.tQ.value = new DataTexture(Q, W, H, RGBAFormat, FloatType); u.tQ.value.needsUpdate = true; u.tP.value = sim.pos.texture; u.uK.value = 1; this.dead = null;
    sim.fill(0.8, 0.4, 0.2, 0.6); this.draw(); if (later && proven.get(renderer) === 'async') { this.mode = 'async'; this.ask(); } else this.proof();
    u.tQ.value.dispose(); u.tQ.value = u.tP.value = null; u.uK.value = 0;
  }
  proof() {
    const n = this.count, b = this.buf, gl = this.gl, way = this.has, ok = () => Math.abs(b[0] - 204) < 4 && Math.abs(b[1] - 102) < 4 && Math.abs(b[3] - 153) < 4; let m = 'cpu';
    try { this.land(); if (ok()) m = typeof gl.fenceSync === 'function' && typeof gl.getBufferSubData === 'function' ? 'async' : 'sync'; else if (way) { this.land(); if (ok()) m = 'sync'; } } catch (e) { /* 读不回来，按 CPU 镜像走 */ }
    this.mode = m; proven.set(this.r, m); if (m === 'cpu') return; this.take(); const D = new Uint8Array(n); let c = 0; for (let i = 0; i < n; i++) if (b[i * 4 + 2] < 25) { D[i] = 1; c++; } if (c < n * 0.3) this.dead = D; this.cache.clear();
  }
  draw() { this.m.uniforms.tS.value = this.sim.state.value; fsPass(this.r, this.m, this.rt); }
  pull0() { this.r.readRenderTargetPixels(this.rt, 0, 0, this.w, this.h, this.buf); this.take(); }
  // 异步读回分三步：ask 发起，got 问到了没有，land 收货（没等到就当场同步读）。has：手上这份 buf 是异步收来的
  ask() {
    const gl = this.gl; this.has = false; // 每次都重新开一块：接着写旧的那块，浏览器会一直报“还没读就又写了”
    if (!this.pbo) this.pbo = gl.createBuffer(); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.pbo); gl.bufferData(gl.PIXEL_PACK_BUFFER, this.buf.length, gl.STREAM_READ);
    const old = this.r.getRenderTarget(); this.r.setRenderTarget(this.rt); gl.readPixels(0, 0, this.w, this.h, gl.RGBA, gl.UNSIGNED_BYTE, 0); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); this.r.setRenderTarget(old); this.sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush(); if (!this.sync) this.mode = 'sync';
  }
  grab() { const gl = this.gl; gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.pbo); gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, this.buf); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); }
  drop0() { if (this.sync) { this.gl.deleteSync(this.sync); this.sync = null; } }
  got() { if (!this.sync) return true; const gl = this.gl, s = gl.clientWaitSync(this.sync, 0, 0); if (s === gl.TIMEOUT_EXPIRED) return false; this.drop0(); if (s !== gl.WAIT_FAILED) { this.grab(); this.has = true; } return true; }
  land() { this.drop0(); if (!this.has) this.r.readRenderTargetPixels(this.rt, 0, 0, this.w, this.h, this.buf); this.has = false; }
  take() { const { S, buf } = this; for (let i = this.count * 4 - 1; i >= 0; i--) S[i] = buf[i] / 255; this.ver++; }
  fill(r, g, b, a) { const S = this.S; for (let k = 0; k < S.length; k += 4) { S[k] = r; S[k + 1] = g; S[k + 2] = b; S[k + 3] = a; } this.drop = true; this.ver++; }
  // 每 .28 秒发起一次；异步路径用 PBO + fence，不阻塞渲染。部分真机驱动的 fence 永远不返回，等 1.5 秒就改成同步读回，进度绝不停摆
  update(dt) {
    if (this.mode === 'cpu') { this.ver++; return; } this.age += dt; const gl = this.gl;
    if (this.sync) { const s = gl.clientWaitSync(this.sync, 0, 0); if (s === gl.TIMEOUT_EXPIRED ? this.age < 1.5 : this.age < 1 && !calm()) return; this.drop0(); if (s === gl.ALREADY_SIGNALED || s === gl.CONDITION_SATISFIED) { this.grab(); if (!this.drop) this.take(); this.drop = false; } else this.mode = 'sync'; return; }
    if (this.age < (DirtSim.lazy ? 0.34 : 0.28)) return; this.age = 0; this.drop = false; this.draw(); if (this.mode === 'sync') this.pull0(); else this.ask();
  }
  now() { if (this.mode === 'cpu') return; this.sim.flush(); this.drop0(); this.has = false; this.draw(); this.pull0(); }
  // now 的异步走法：发出去，显卡答到了再收，画面不用停住等
  *soon() { if (this.mode !== 'async') { this.now(); return; } this.sim.flush(); this.drop0(); this.has = false; this.draw(); this.ask(); yield () => this.got(); this.land(); this.take(); this.drop = false; this.age = 0; }
  // 某机位的采样点序号；only 按材质码过滤（1 橡胶，6 橡胶以外），7 = 一开始就溅了泥的点
  // skip 标记的点（雨刮槽）不参与判定与提醒；all=1 时照样列出，供收尾时一并洗净
  // C：每站只认画面中间、正对镜头的点，贴边的归相邻那一站
  list(bit, only = 0, all = 0) { const k = bit * 16 + only * 2 + all, M = all ? this.M : this.C || this.M; let L = this.cache.get(k); if (!L) { L = []; for (let i = 0; i < this.count; i++) if ((M[i] >>> bit) & 1 && !(this.dead && this.dead[i]) && (all || !this.skip || !this.skip[i]) && (!only || (only === 7 ? !this.mudy || this.mudy[i] : only === 6 ? this.mt[i] !== 1 : this.mt[i] === only))) L.push(i); this.cache.set(k, L); } return L; }
  dispose() { this.tex.dispose(); this.rt.dispose(); this.m.dispose(); if (this.pbo) this.gl.deleteBuffer(this.pbo); }
  step(dt, br) {
    if (this.mode !== 'cpu') return; const { P, N, S, G } = this;
    for (const q of br) {
      const [ax, ay, az] = q.a, bx = q.b[0] - ax, by = q.b[1] - ay, bz = q.b[2] - az, bb = Math.max(1e-6, bx * bx + by * by + bz * bz), r2 = q.r * q.r;
      for (let i = 0; i < this.count; i++) {
        if (q.g && G[i] !== q.g) continue; const px = P[i * 3] - ax, py = P[i * 3 + 1] - ay, pz = P[i * 3 + 2] - az; let t = (px * bx + py * by + pz * bz) / bb; t = t < 0 ? 0 : t > 1 ? 1 : t;
        const dx = px - bx * t, dy = py - by * t, dz = pz - bz * t, d2 = dx * dx + dy * dy + dz * dz; if (d2 > r2) continue; const k = i * 4;
        if (q.type === T.FILL) { S[k] = q.dir[0]; S[k + 1] = q.dir[1]; S[k + 2] = q.dir[2]; S[k + 3] = q.k - 1; continue; }
        const f = -(N[i * 3] * q.dir[0] + N[i * 3 + 1] * q.dir[1] + N[i * 3 + 2] * q.dir[2]); if (f < -0.35) continue;
        const d = Math.sqrt(d2 / r2), e = (d < 0.5 ? 1 : 1 - (d - 0.5) / 0.5) * Math.min(1, (f + 0.35) / 0.6) * q.k * dt;
        switch (q.type) {
          case 1: S[k] -= e * 5; if (S[k + 1] > 0.5) S[k + 1] -= e * 2.5; S[k + 2] -= e * 7; S[k + 3] += e * 12; break;
          case 2: S[k + 2] += e * 2.2; S[k + 3] += e * 1.5; S[k] -= e * 0.8; break;
          case 14: case 3: S[k + 1] -= e * 3.6; S[k] -= e * 4; S[k + 2] += (0.16 - S[k + 2]) * Math.min(1, e * 8); break;
          case 4: S[k + 3] -= e * 8; S[k + 2] -= e * 8; break;
          case 5: S[k] -= e * 5; break;
          case 13: case 6: S[k + 1] -= e * 3.6 * (0.60 + 0.40 * S[k + 2]); S[k] -= e * 5; S[k + 2] = Math.min(0.70, S[k + 2] + e * (q.type === 13 ? 0.9 : 0.55)); break;
          case 7: S[k + 3] -= e * 8; S[k + 2] -= e * 8; S[k + 1] -= e * 4; S[k] -= e * 5; break;
          case 15: S[k + 1] -= e * 3.6; S[k] -= e * 5; break;
          case 9: S[k + 2] += e * 2.6; break;
          case 10: S[k + 3] += e * 2.8; break;
        }
        for (let c = 0; c < 4; c++) S[k + c] = S[k + c] < 0 ? 0 : S[k + c] > 1 ? 1 : S[k + c];
      }
    }
  }
}
