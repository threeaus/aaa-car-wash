import { ShaderChunk } from 'three';
// 与 tools/room.py 的 HEX 参数一致
export const HEX = { h: 3.22, R: 0.62, w: 0.028, x: 2.05, z0: -3.35, z1: 3.55 };
export const ROOM = { x0: -5, x1: 5, z0: -6.4, z1: 7.2, h: 3.55 };

export const COMMON = /* glsl */`
#define PI 3.14159265
#define sat(x) clamp(x,0.,1.)
uniform float uTime, uLamp, uExpo, uVig, uFade;uniform vec2 uSweep;
// 庆祝时从车头扫到车尾的一道亮光，只在洗净处可见
vec3 swp(vec3 w,vec4 S){float d=(w.z+w.y*.55-uSweep.x)/.20;return vec3(1.,.97,.90)*uSweep.y*(exp(-d*d)+.30*exp(-abs(d)*.9))*(1.-S.r)*(1.-S.b);}
uniform vec4 uHand;uniform float uHandR;
float handSh(vec3 w){float d=distance(w,uHand.xyz)/uHandR;return 1.-uHand.w*.62*(1.-smoothstep(.72,1.55,d));}
uniform vec2 uRes;uniform float uDk,uBias,uLow;
// 场景画得比成品小时（fine.js），显卡会自动挑小一号的贴图，拼出来就比成品糊一级：按成品的大小挑
#define TX(s,u) texture(s,u,uBias)
#define DX(v) (dFdx(v)*uDk)
#define DY(v) (dFdy(v)*uDk)
#define FW(v) (fwidth(v)*uDk)
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h22(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.xx+q.yz)*q.zy);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
// 五次插值噪声及其解析导数：xy=梯度 z=值
vec3 vnd(vec2 p){vec2 i=floor(p),f=fract(p),u=f*f*f*(f*(f*6.-15.)+10.),d=30.*f*f*(f*(f-2.)+1.);float a=h21(i),b=h21(i+vec2(1,0)),c=h21(i+vec2(0,1)),e=h21(i+vec2(1,1));float k=a-b-c+e;return vec3(d*(vec2(b-a,c-a)+k*u.yx),a+(b-a)*u.x+(c-a)*u.y+k*u.x*u.y);}
float fb(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*vn(p);p=p*2.03+17.1;a*=.5;}return s;}
vec3 unlog(vec3 c){return (exp2(c*9.)-1.)/8.;}
// AgX（Troy Sobotka）多项式近似 + 轻微提对比与饱和
vec3 agx(vec3 v){
  const mat3 A=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104);
  const mat3 B=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116);
  v=A*max(v,1e-6);v=sat((log2(v)+12.47393)/(4.026069+12.47393));
  vec3 x2=v*v,x4=x2*x2;v=15.5*x4*x2-40.14*x4*v+31.96*x4-6.868*x2*v+.4298*x2+.1191*v-.00232;
  float l=dot(v,vec3(.2126,.7152,.0722));v=pow(max(v,0.),vec3(1.16));v=mix(vec3(l),v,1.22);
  return sat(pow(max(B*v,0.),vec3(2.2)));}
vec3 toSRGB(vec3 c){return mix(1.055*pow(c,vec3(1./2.4))-.055,c*12.92,step(c,vec3(.0031308)));}
vec4 outc(vec3 c,float a){vec2 vg=(gl_FragCoord.xy/max(uRes,vec2(1.))-vec2(.5,.47))*vec2(.82,1.);c*=mix(1.,1.05-1.30*dot(vg,vg),uVig);vec3 s=toSRGB(agx(c*uExpo*uFade+vec3(.0044,.0046,.0050)));s+=(h21(gl_FragCoord.xy+fract(uTime)*61.)-.5)/255.;return vec4(s,a);}
`;

// 蜂巢灯解析反射：射线打到灯平面，求到六边形网格边的距离。
// 反射落点的像素足迹（fq）决定最小模糊，高曲率处才不会断成虚线；离得最近的边和次近的边都看（折到第一象限里判断），灯阵最外圈的拐角上最近那条可能没装灯管；糊到看不清单根灯管时退化成边缘柔和的面光。
// 一样的函数发八份、按编号用，同一份着色器里每个编号只许用一次：它个头大，用到两处编译器就会做成真正的“调用”，在分支里一调用，旁边没走进分支的像素就丢了手上的数，画面冒黑方块。只用一次的一定就地展开。同理不提前返回
const HEXL = (n) => `float hexL${n}(vec3 P,vec3 R,float blur){
  #ifdef INTERIOR
  return 0.;
  #else
  float t=(HXH-P.y)/max(R.y,.02);vec2 q=P.xz+R.xz*t;float b=max(blur*t+.0042*t,clamp(.5*(hxP+2.*t*hxN)/max(R.y,.1)-.10,0.,.14)),wb=b*1.3+.35,I=0.;vec2 e0=vec2(2.45,3.75)-abs(q-vec2(0.,.1));
  if(R.y>.02&&min(e0.x,e0.y)>-wb){  // 朝下的、落点在灯阵外头的，结果就是零
  if(b<.30){  // 糊到看不清单根灯管，就不必数六边形
  const float W=${(HEX.R * Math.sqrt(3)).toFixed(6)};const float HX=${(HEX.x / HEX.R / Math.sqrt(3)).toFixed(6)},HZ=${((HEX.z1 - HEX.z0) / 2 / HEX.R / Math.sqrt(3)).toFixed(6)},OZ=${((HEX.z1 + HEX.z0) / 2 / HEX.R / Math.sqrt(3)).toFixed(6)};const vec2 s=vec2(1.,1.7320508);
  vec2 p=q/W;vec4 hc=floor(vec4(p,p-vec2(.5,1.))/s.xyxy)+.5;vec4 h=vec4(p-hc.xy*s,p-(hc.zw+.5)*s);
  bool k=dot(h.xy,h.xy)<dot(h.zw,h.zw);vec2 l=k?h.xy:h.zw,a=abs(l),g=(k?hc.xy*s:(hc.zw+.5)*s)-vec2(0.,OZ);g=vec2(l.x<0.?-g.x:g.x,l.y<0.?-g.y:g.y);
  float ea=a.x,eb=dot(a,vec2(.5,.8660254)),ec=eb-ea;bool u=ea>eb;vec2 na=u?vec2(1.,0.):vec2(.5,.8660254),nb=u?vec2(.5,.8660254):ea>ec?vec2(1.,0.):vec2(-.5,.8660254);
  #define OUT(v) max(abs(v.x)-HX,abs(v.y)-HZ)
  na+=g;nb+=g;float o0=OUT(g),d=(min(o0,OUT(na))<0.?.5-max(ea,eb):min(o0,OUT(nb))<0.?.5-(u?eb:max(ea,ec)):9.)*W;
  float w=${HEX.w.toFixed(3)};I=smoothstep(w+b,w-b*.55-.004,d)*min(1.,(w*1.15)/(b*.9+w*.75));}
  float area=.075*smoothstep(-wb,wb,e0.x)*smoothstep(-wb,wb,e0.y);
  I=mix(I,area,smoothstep(.05,.30,b))*uLamp*smoothstep(.02,.10,R.y);}
  return I;
  #endif
}
`;
// 镜面用：一个像素里反射方向变化太大时取两点、四点平均，灯管不会断成虚线。窄镀铬条一个像素就跨过半个灯阵：四点平均还不够，灯管本身也要跟着糊开
const HEXA = (n, m) => `float hexA${n}(vec3 P,vec3 R,float blur){
  #ifdef INTERIOR
  return 0.;
  #else
  float q=length(hxX)+length(hxY),f=(HXH-P.y)/max(R.y,.05)*q,h=0.;blur+=min(.16,q*.30);int N=f<.020||R.y<.0?1:f<.055?2:4;
  vec2 k=N==1?vec2(0.):N==2?vec2(.25):vec2(.125,.375);
  for(int i=0;i<N;i++){h+=hexL${m}(P,N==1?R:normalize(R+hxX*k.x+hxY*k.y),blur);k=vec2(-k.y,k.x);if(N==2)k.y=-.25;}
  return h/float(N);
  #endif
}
`;
// 清晰反射图每面多少点：全景原图一圈 1024 点，384 已经一点不丢。着色器里的级别都按每面 512 写，取图时减去差的那一截
export const ENVC = 384, ENVL = Math.log2(512 / ENVC).toFixed(3);
export const ENV = /* glsl */`
uniform sampler2D tEnvPM; uniform samplerCube tEnvC;
#define cubeUV_minMipLevel_ 4.
${ShaderChunk.cube_uv_reflection_fragment}
const float HXH=${HEX.h.toFixed(3)};
#ifdef INTERIOR
uniform vec3 uBxL,uBxH,uBxC;uniform vec4 uEt;
// 全景是按默认内饰拍的：换了配色，反射里原来的皮色也换成新的
vec3 dye(vec3 c){float m=max(c.r,max(c.g,c.b)),s=(m-min(c.r,min(c.g,c.b)))/max(m,1e-4);return mix(c,dot(c,vec3(.33))*uEt.rgb,uEt.w*smoothstep(.10,.45,s));}
#else
#define dye(c) (c)
#endif
// 房间盒体视差校正
vec3 boxp(vec3 P,vec3 R){
  #ifdef INTERIOR
  // 座舱近似成盒体：反射落点相对全景拍摄点校正，后视镜与漆面才能映出正确位置
  vec3 lo=uBxL,hi=uBxH;P=clamp(P,lo+.02,hi-.02);R=normalize(R+1e-5);vec3 a=(hi-P)/R,b=(lo-P)/R,m=max(a,b);return P+R*min(min(m.x,m.y),m.z)-uBxC;
  #else
  vec3 a=(vec3(5.,3.55,7.2)-P)/R,b=(vec3(-5.,0.,-6.4)-P)/R,m=max(a,b);float t=min(min(m.x,m.y),m.z);return P+R*t-vec3(0.,.95,.2);
  #endif
}
// hxD：每像素的反射方向变化量，由各材质在分支外算好写进来。在分支里求导或按梯度取贴图，显卡会拿同一小方块里没走进分支的像素凑数，物体边沿就冒黑方块
float hxD=0.;
vec3 envS(vec3 P,vec3 R,float lod){vec3 d=normalize(boxp(P,R));lod=max(lod,min(3.6,log2(max(1.,hxD*110.))));return dye(textureLod(tEnvC,d,lod-${ENVL}).rgb)*mix(.25,1.,uLamp);}
vec3 envR(vec3 P,vec3 R,float r){return dye(textureCubeUV(tEnvPM,normalize(boxp(P,R)),r).rgb)*mix(.25,1.,uLamp);}
// hxP/hxN：每像素的位置/法线变化量，由各材质在入口处写入。不能对落点 q 直接求导，像素块之间的误差会在玻璃上显出网格
float hxP=0.,hxN=0.;vec3 hxX=vec3(0.),hxY=vec3(0.);
${[1,2,3,4,5,6,7,8].map(HEXL).join('')}// 糊到看不清单根灯管的地方直接当一片面光算，不必去数六边形
float hexB(vec3 P,vec3 R,float blur){
  #ifdef INTERIOR
  return 0.;
  #else
  float t=(HXH-P.y)/max(R.y,.02),wb=max(blur*t+.0042*t,0.)*1.3+.35;vec2 e=vec2(2.45,3.75)-abs(P.xz+R.xz*t-vec2(0.,.1));return .075*smoothstep(-wb,wb,e.x)*smoothstep(-wb,wb,e.y)*uLamp*smoothstep(.02,.10,R.y);
  #endif
}
${HEXA(1,7)}${HEXA(2,8)}// 清晰与模糊两种房间反射按 k 混合：用不到的那一种不去采样
vec3 envM(vec3 P,vec3 R,float r,float k){vec3 d=normalize(boxp(P,R)),a=vec3(0.),b=a;float l=min(3.6,log2(max(1.,hxD*110.)));if(k<.996)a=dye(textureLod(tEnvC,d,l-${ENVL}).rgb);if(k>.004)b=dye(textureCubeUV(tEnvPM,d,r).rgb);return mix(a,b,k)*mix(.25,1.,uLamp);}
vec3 irr(vec3 P,vec3 n){
  #ifdef INTERIOR
  return textureCubeUV(tEnvPM,n,1.).rgb;
  #else
  vec3 e=textureCubeUV(tEnvPM,n,1.).rgb*mix(.25,1.,uLamp);float u=.5+.5*n.y;
  // 蜂巢灯阵的漫射贡献：朝上最强，并随离灯阵中心的距离衰减；立面只看得见自己前方那一截灯，越往下看得越斜、越暗
  float f=1.-smoothstep(2.2,4.6,abs(P.x))*.6,h=HXH-P.y,w=max(.35,dot(abs(n.xz),vec2(2.05,3.45)-sign(n.xz)*P.xz));
  return e+vec3(1.,.985,.96)*uLamp*.86*f*pow(u,1.7)*mix(clamp((1.-h/sqrt(h*h+w*w))*8.9,.45,1.8),1.,abs(n.y));
  #endif
}
`;
export const LAMP = '31.';
// 工具单独画在最上面一层（fine.js）：比它近的车门、后视镜按场景深度把它挡住。四个点各比一次再插值，挡出来的边才不是一格一格的
export const HID = /* glsl */`
uniform highp sampler2D tOcc;uniform vec4 uOcc;
bool hid(){if(uOcc.x<=0.)return false;vec2 q=gl_FragCoord.xy*uOcc.xy+uOcc.zw-.5,f=fract(q);ivec2 i=ivec2(floor(q)),m=ivec2(uRes*uOcc.xy+.5)-1,z=ivec2(0);
  vec4 b=step(vec4(texelFetch(tOcc,clamp(i,z,m),0).r,texelFetch(tOcc,clamp(i+ivec2(1,0),z,m),0).r,texelFetch(tOcc,clamp(i+ivec2(0,1),z,m),0).r,texelFetch(tOcc,clamp(i+1,z,m),0).r),vec4(gl_FragCoord.z));return mix(mix(b.x,b.y,f.x),mix(b.z,b.w,f.x),f.y)>.5;}
`;
// 泡沫里看得出个头的圆泡：车内和车轮共用
export const BBL = /* glsl */`
// 大颗的圆泡：错开的格子里每格最多一颗，整颗落在自己格里。x 泡身  y 边上的亮圈  z 高光。太远时一颗占不到几个像素，就淡掉
vec3 bbl(vec2 q,float sd,float k,float w){float y=floor(q.y);q.x+=.5*mod(y,2.);vec2 i=vec2(floor(q.x),y),r=h22(i+sd);float n=h11(dot(i,vec2(7.31,3.77))+sd),a=.14+.32*r.x*r.x;vec2 f=q-i-.5-(r.yx-.5)*(1.-2.*a)*.9;float d=length(f)/a,e=w/a;vec2 h=f/a-vec2(-.38,.42);
  return step(n,k)*smoothstep(.55,.22,w)*vec3(1.-smoothstep(1.-e,1.,d),smoothstep(.62,.90,d)*(1.-smoothstep(1.-e,1.,d)),smoothstep(.20+e,.06,length(h)));}
`;
