import { AddEquation, CustomBlending, DoubleSide, FrontSide, GLSL3, Group, Matrix4, Mesh, OneFactor, OneMinusSrcAlphaFactor, ShaderMaterial, Vector2, Vector3, Vector4 } from 'three';
import { BBL, COMMON, ENV, LAMP } from './glsl.js';
import { wingU } from './wing.js';

export const VERT = /* glsl */`
uniform vec3 uOrg,uTile;uniform float uScl;in vec4 aQ;
out vec3 vR,vWr,vN,vNr;out vec2 vU,vS;out vec4 vQ;
#ifdef SEAM
in vec2 aE;out vec2 vE;uniform float uSeam;
#endif
#ifdef TRIM
uniform highp int uMt;
#endif
#if defined(RUBBER)&&defined(MUDDY)
// 越野胎：泥和厚沫把胎肩的花纹沟糊平，冲掉才露出沟来。沟壁沟底太窄，在污渍图里挤成一条线收不到沫，借同一角度胎侧上的
uniform highp sampler2D tS;out float vF;
#endif
void main(){
#ifdef SEAM
vE=uSeam>.5?aE*.2:vec2(9.);
#endif
vR=uOrg+position*uScl;vNr=normal;vU=uv;vS=uTile.xy+uv*uTile.z;vQ=vec4(aQ.xyz*1.5,aQ.w);vec4 w=modelMatrix*vec4(vR,1.);vWr=w.xyz;vN=mat3(modelMatrix)*normal;
#if defined(RUBBER)&&defined(MUDDY)
{float x=abs(vR.x),r=length(vR.yz);vF=0.;if(x>.10&&r>.36){vec2 e=vR.yz/r;if(vR.x>0.)vF=textureLod(tS,uTile.xy+(vec2(.37141,.62859)+vec2(-e.y,e.x)*.358)*uTile.z,0.).b;
  float k=max(smoothstep(.05,.34,vF),smoothstep(.18,.70,textureLod(tS,vS,0.).r));vec3 q=vec3(0.,-e.y,e.x),n=normal;n-=q*dot(n,q)*k;vN=mat3(modelMatrix)*normalize(n);  // 沟壁压平以后不再朝侧面受光
  if(x<.1333&&min(.49975-.932*x,.60057-1.724*x)-r>.004){vec2 d=mix(vec2(.0047,.0070),vec2(.0063,.0038),smoothstep(.112,.119,x))*(x>.127?.42:1.);w=modelMatrix*vec4(vR+vec3(sign(vR.x)*d.x,e*d.y)*k,1.);vWr=w.xyz;}}}
#endif
gl_Position=projectionMatrix*viewMatrix*w;
#ifdef TRIM
if(uMt==7){vec4 e=viewMatrix*w;float d=length(e.xyz);e.xyz*=1.-min(.012*d,.006/d);gl_Position=projectionMatrix*e;}  // 滚边细，往镜头让几毫米，不会被两边的皮面吃成一截一截；让的是实际距离，隔着车门不会透出来
#endif
}`;

export const DIRT_LIB = /* glsl */`
uniform sampler2D tS,tL,tAO,tGrime,tBeads,tFoam,tLath;
in vec3 vR,vWr,vN,vNr;in vec2 vU,vS;in vec4 vQ;out vec4 o;uniform vec4 uHintC,uHintM,uJet,uJetT;uniform float uHintB;
// 漏洗处的提示：只在残留物本身上泛起一层掠过的微光
float hint(vec4 S,vec3 w,float g){if(uHintC.w<=.001)return 0.;float q=smoothstep(.10,.42,dot(uHintM,S)+uHintB);float d=distance(w,uHintC.xyz)*g;return uHintC.w*q*smoothstep(.46,.04,d)*(.7+.3*sin(uTime*3.2));}
vec2 duv,ddx_,ddy_;vec3 tu,tv;float lo0;
vec3 dXr,dYr;
// 1024 见方的贴图按 1 米一张铺时该取第几层；掠射时往清楚的方向让一点
void lod0(){float a=max(dot(ddx_,ddx_),1e-14),b=max(dot(ddy_,ddy_),1e-14),M=max(a,b);lo0=10.+.5*log2(M)-min(1.,.25*log2(M/min(a,b)));}
// 第二主轴：棱线附近两个投影方向各取一次再融合，泥面不会在拐角处断开
void dom2(){vec3 a=abs(vNr);float m=max(a.x,max(a.y,a.z));if(a.y==m)a.y=-1.;else if(a.x==m)a.x=-1.;else a.z=-1.;vec3 X=dXr,Y=dYr;
  if(a.y>max(a.x,a.z)){duv=vR.xz;ddx_=X.xz;ddy_=Y.xz;tu=vec3(1,0,0);tv=vec3(0,0,1);}
  else if(a.x>a.z){duv=vR.zy;ddx_=X.zy;ddy_=Y.zy;tu=vec3(0,0,1);tv=vec3(0,1,0);}
  else{duv=vR.xy;ddx_=X.xy;ddy_=Y.xy;tu=vec3(1,0,0);tv=vec3(0,1,0);}lod0();}
void dom(){vec3 a=abs(vNr),X=dFdx(vR),Y=dFdy(vR);dXr=X;dYr=Y;
  if(a.y>max(a.x,a.z)){duv=vR.xz;ddx_=X.xz;ddy_=Y.xz;tu=vec3(1,0,0);tv=vec3(0,0,1);}
  else if(a.x>a.z){duv=vR.zy;ddx_=X.zy;ddy_=Y.zy;tu=vec3(0,0,1);tv=vec3(0,1,0);}
  else{duv=vR.xy;ddx_=X.xy;ddy_=Y.xy;tu=vec3(1,0,0);tv=vec3(0,1,0);}lod0();}
float foot(float s){return max(length(ddx_),length(ddy_))*s*1024.;}
vec4 td(sampler2D t,vec2 s,vec2 of){return textureGrad(t,duv*s+of,ddx_*s,ddy_*s);}
// 分支里取贴图用这个：层级先算好，不求导
vec4 tl(sampler2D t,float s,vec2 of){return textureLod(t,duv*s+of,lo0+log2(s));}
uniform sampler2D tMud;
// 糊在车上的厚泥：高度图三种尺度叠用。泥少了先从薄处露底，厚块最后才掉
// 返回覆盖度；g 坡度，h 高度，e 泥边投在底材上的阴影
float mud(vec2 p,float side,float rem,float amt,float thin,out vec2 g,out float h,out float e){
  vec3 a=tl(tMud,1.45,vec2(0.)).rgb,b=textureLod(tMud,duv.yx*.52+.37,lo0-.943).rgb,c=tl(tMud,4.7,vec2(.13,.71)).rgb;h=.50*a.b+.36*b.b+.14*c.b;
  float x=rem*1.30-(1.-h)*.92-(1.-amt)*.22-(1.-thin)*.40;
  g=-((a.rg*2.-1.)*vec2(1.,-1.)*1.35+(b.gr*2.-1.)*vec2(-1.,1.)*1.0+(c.rg*2.-1.)*vec2(1.,-1.)*.7)*mix(.55,1.25,amt);
  float m=smoothstep(0.,.05,x);g*=1.+1.4*m*(1.-smoothstep(.02,.20,x));e=smoothstep(-.12,.01,x)*(1.-m)*step(.03,rem);return m;}
vec3 mudC(vec2 p,float h,float amt,float wet,out float gl){
  vec2 q=p+(vec2(vn(p*9.),vn(p*9.+31.))-.5)*.14;float a=vn(q*1.1+5.)*.5+vn(q*3.7)*.3+vn(q*13.)*.2;float dry=smoothstep(.12,.95,(1.-amt)*.45+a*.80);
  float cv=tl(tMud,1.45,vec2(0.)).b-textureLod(tMud,duv*1.45,max(lo0+.54,5.5)).b;float ao=clamp(1.+cv*2.1,.38,1.18);
  gl=sat(1.15-dry*1.5)*smoothstep(-.10,.10,cv);gl=max(gl,wet);vec3 c=mix(vec3(.118,.077,.047),vec3(.255,.186,.124),dry);return c*mix(1.,.50,wet)*ao;}
`;

// 外观：一个着色器按材质分支；脏污分层 清漆 -> 油膜(G) -> 浮灰(R) -> 泡沫(B) -> 水(A)
const HEAD = /* glsl */`
precision highp float;precision highp sampler2D;
${COMMON}${ENV}${DIRT_LIB}
uniform vec3 uPA,uPB,uCal;uniform vec2 uVs;uniform float uJp;uniform vec4 uRim,uTxt;uniform vec3 uDr0,uDr1,uTr0,uTr1;uniform vec2 uOpn;uniform sampler2D tFl;
#ifdef MAC
// 厚沫是裹在车外面的一层圆滑的壳（soft.js 的立体贴图：朝向 + 离壳面多远）。门缝、格栅、台阶都埋在里面，所以不能照零件自己的表面画沫：
// macN() 从零件表面迎着镜头走到壳面，纹理在壳面上取（mP_ 位置，mX_ mY_ 它随屏幕怎么变），光照用壳面的朝向。沫越薄越贴回零件本身
// ml_ 这里的壳可不可信（背着外面的里侧、薄片上为 0），sh_ 壳面高出零件多少（高出一截就不再吃缝底的暗）
uniform highp sampler3D tMac;uniform vec3 uMac0,uMac1;
float ml_=1.,sh_=0.;vec3 mP_=vec3(0.),mX_=vec3(0.),mY_=vec3(0.);
// xyz 壳面朝向，w 离壳面多远（米，正数在壳里）
vec4 mac(vec3 p){vec4 q=textureLod(tMac,(p-uMac0)*uMac1,0.);q.xyz=q.xyz*2.-1.;ml_=length(q.xyz);q.xyz/=max(ml_,1e-3);q.w=q.w*.2-.06;return q;}
vec3 macN(float b,vec3 v,float f){vec3 n=normalize(vNr)*f;vec4 q=mac(vR);float d=q.w,s=0.,t=smoothstep(-.045,-.025,d)*max(smoothstep(.25,.6,ml_),smoothstep(.08,.10,d));
  if(t>0.){for(int i=0;i<7;i++){if(abs(q.w)<.002)break;s=clamp(s+q.w/(ml_<.3?1.:max(dot(v,q.xyz),.35)),-.04,.45);q=mac(vR+v*s);}t*=smoothstep(.25,.6,ml_)*smoothstep(.022,.010,abs(q.w));}
  float k=t*smoothstep(.20,.60,b);sh_=k*smoothstep(.016,.030,d);mP_=vR+v*s*k;ml_=t;vec3 m=normalize(mix(n,q.xyz,t*smoothstep(.20,.38,b))),g=mix(n,m,k);float c=max(dot(v,g),.3),e=smoothstep(0.,.5,k);vec3 x=dXr-v*dot(dXr,v),y=dYr-v*dot(dYr,v);mX_=mix(dXr,x-v*dot(x,g)/c,e);mY_=mix(dYr,y-v*dot(y,g)/c,e);return m;}
// 大G 踏板：侧裙、台面（带一道道防滑棱）、外沿沿着横截面展开成一条连续的坐标，沫把棱埋平了，不能一道棱换一个铺法
float stp_=0.;
void domM(vec3 a){vec3 X=mX_,Y=mY_;
  if(a.y>max(a.x,a.z)){duv=mP_.xz;ddx_=X.xz;ddy_=Y.xz;tu=vec3(1,0,0);tv=vec3(0,0,1);}
  else if(a.x>a.z){duv=mP_.zy;ddx_=X.zy;ddy_=Y.zy;tu=vec3(0,0,1);tv=vec3(0,1,0);
  #ifdef MUDDY
  if(stp_>0.){float k=sign(vR.x)*stp_,q=abs(normalize(vNr).y);float h_=.5*step(.4649,vR.y)*step(vR.y,.4725)*stp_;duv.y+=(.4665-vR.y)*h_-(abs(vR.x)-.857)*stp_;ddx_.y-=X.x*k+X.y*h_;ddy_.y-=Y.x*k+Y.y*h_;tv=normalize(vec3(-k*q,1.02-q,0.));}
  #endif
  }
  else{duv=mP_.xy;ddx_=X.xy;ddy_=Y.xy;tu=vec3(1,0,0);tv=vec3(0,1,0);}lod0();}
#endif
// 一个投影方向上的沫：xyz 坡度（世界方向） w 高度；cv 是和斜上方一点的高差，用来分凹凸
float axN(vec3 a){vec3 n=abs(normalize(vNr));return a.y>max(a.x,a.z)?n.y:a.x>a.z?n.x:n.z;}
float gz_=0.;  // 斜看的程度：横向被压成一条，纹理取糊一点
// 斜着看时前一团挡住后一团：沿视线往沫里走几步，先碰上哪团就画哪团。只按投影轴算，不跟着局部朝向走，过门缝才不会撕开
// pv_ 视线（车身坐标）和沫厚（米），pn_ 沫面朝向，dq_ 这一点实际看到的是旁边多远的地方
vec4 pv_=vec4(0.);vec3 pn_=vec3(0.);vec2 dq_=vec2(0.);
vec4 lath(mat3 M,float sd,out float cv){vec2 k=sd>.5?vec2(.84,1.15):vec2(.78),p=duv;float ks=sd>.5?.47:.31,l=lo0+(sd>.5?.20:-.36)+gz_*.9;dq_=vec2(0.);
  #ifndef LITE
  if(pv_.w>.001){vec3 ax=cross(tu,tv);float an=dot(ax,pn_),c=dot(ax,pv_.xyz)*sign(an);vec2 d=vec2(dot(pv_.xyz,tu),dot(pv_.xyz,tv))*(pv_.w*smoothstep(0.,.16,c)*smoothstep(.25,.55,abs(an))/max(max(c,dot(pn_,pv_.xyz)),.26));float dl=length(d);
  if(dl>.02){d*=smoothstep(.02,.06,dl);float s=.08,e0=0.;for(int i=0;i<5;i++){vec2 q=duv-d*s;float e=.60*textureLod(tLath,q*k,l+.7).b+.40*textureLod(tLath,q.yx*ks+.21,l-.77).b-1.+s;if(e>0.){if(i>0)s-=.14*e/(e-e0);break;}e0=e;s+=.14;}
  dq_=-d*s;p+=dq_;}}
  #endif
  vec3 a=textureLod(tLath,p*k,l).rgb,b=textureLod(tLath,p.yx*ks+.21,l-1.47).rgb;cv=a.b-textureLod(tLath,p*k+vec2(.012,.030),l).b;
  vec2 g=-((a.rg*2.-1.)*vec2(1.,-1.)+(b.gr*2.-1.)*vec2(-1.,1.)*.8);return vec4(normalize(M*tu)*g.x+normalize(M*tv)*g.y,.60*a.b+.40*b.b);}
float inB(vec3 p,vec3 a,vec3 b){vec3 d=max(a-p,p-b);return 1.-smoothstep(0.,.14,max(d.x,max(d.y,d.z)));}uniform float uKi;uniform float uGA,uWax,uDrl,uIron,uScr,uOil,uPol,uSlur;uniform sampler2D tTxt;
#ifdef LIN
uniform vec4 uCb,uMb;uniform vec2 uCz;  // 车厢：半宽 地板 车顶 哪类（1 车身 2 后门）；紧贴车身的后视镜壳：下 上 后 前；后墙 前墙
// 从车里能看见的钣金（饰板之间的缝、座椅边上）：实车那里是黑毡和密封条，不会是车漆。驾驶门开着时从外面看得到的门框除外
// 只在开着门、或镜头已经在车里时才算：平时从外面看，风挡边框上的灰和泡沫照旧
float lining(vec3 e){float k=max(sat(max(uOpn.x,uOpn.y)*3.),1.-smoothstep(.0,.25,max(abs(e.x)-uCb.x-.05,max(uCz.x-e.z,e.z-uCz.y))));if(uCb.w*k<.01)return 0.;vec3 n=normalize(vNr);
  #ifdef TWO
  if(!gl_FrontFacing)n=-n;
  #endif
  float x=abs(vR.x),b=max(max(x-uCb.x-.05,uCb.y-.15-vR.y),max(vR.y-uCb.z-.03,max(uCz.x-vR.z,vR.z-uCz.y))),f=dot(n,normalize(vec3(0.,(uCb.y+uCb.z)*.5,(uCz.x+uCz.y)*.5)-vR)),d=0.;
  if(uCb.w>1.5)f=min(f,-n.x*sign(vR.x));else{f=max(f,(1.-smoothstep(.15,.35,n.x*sign(vR.x)))*(1.-smoothstep(.5,.6,abs(n.y)))*smoothstep(uCb.x-.14,uCb.x-.10,x)*(1.-smoothstep(uCb.z-.12,uCb.z-.06,vR.y)));d=step(0.,vR.x)*smoothstep(uCb.x-.05,uCb.x-.02,x)*(1.-smoothstep(0.,.05,max(max(uDr0.y-vR.y,vR.y-uDr1.y),max(uDr0.z-vR.z,vR.z-uDr1.z))));}
  return k*(1.-smoothstep(0.,.03,b))*smoothstep(.02,.14,f)*(1.-d)*(1.-step(.79,x)*step(uMb.x,vR.y)*step(vR.y,uMb.y)*step(uMb.z,vR.z)*step(vR.z,uMb.w));}
#endif
#ifdef CHROME
uniform sampler2D tMir;uniform mat4 uMv;uniform vec4 uMn,uMc;  // 后视镜：另画的倒影、它的取景、镜面法线（w 开关）、镜心（w 取样层级）
#endif
#if defined(RUBBER)&&defined(MUDDY)
in float vF;
#endif
${BBL}
#ifdef HI
// 灰面上的圆点：雨点砸出的小坑和溅上来的泥点共用。错开的格子里每格最多一颗，tl 往下拖的尾巴。x 身子 y 一圈边 zw 往外的方向（只在边上有）
vec4 pox(vec2 q,float sd,float k,float w,float tl){float y=floor(q.y);q.x+=.5*mod(y,2.);vec2 i=vec2(floor(q.x),y),r=h22(i+sd);float n=h11(dot(i,vec2(5.17,9.31))+sd),a=.05+.30*r.x*r.x*r.x;vec2 f=q-i-.5-(r.yx-.5)*(1.-2.8*a)*.95;if(f.y<0.)f.y*=1.-tl*r.y;
  float l=length(f),d=l/a,e=w/a,b=d-.92;return step(n,k)*smoothstep(.55,.20,w)*vec4(1.-smoothstep(.78-e,1.02+e,d),exp(-(d-1.10)*(d-1.10)*14.)/(1.+2.*e),f/max(l,1e-4)*exp(-b*b*16.)/(1.+2.*e));}
#endif
#ifdef WHL
uniform sampler2D tTyre,tTread;uniform vec4 uTy;  // 胎圈半径 胎肩半径 胎面宽 花纹重复
#endif
const float LMP=${LAMP};
#ifdef LITE
#define MW .22
#else
#define MW .01
#endif
`;
// 轮子
const FRAGW = /* glsl */`${HEAD}
void main(){
  dom();vec3 vW=vWr;vec3 camP=cameraPosition;vec3 V=normalize(camP-vW);vec3 N=normalize(vN);
  vec4 S=texture(tS,vS),L=texture(tL,vS);float ao=texture(tAO,vU).r;ao=ao*ao*(3.-2.*ao)*.5+ao*.5;
  #if defined(RUBBER)&&defined(MUDDY)
  S.b=max(S.b,vF);
  #endif
 
  // 遮挡是关着门烘的：门和箱盖打开后，门腔、门槛、立柱露在外面，照得到灯
  float oil=S.a*uOil;S.a*=1.-uOil;
  mat3 M=mat3(modelMatrix_);vec3 TU=normalize(M*tu),TV=normalize(M*tv);
  float dist=length(camP-vW);hxP=length(fwidth(vWr));hxN=length(fwidth(vN));
  vec3 g1=td(tGrime,vec2(1.3),vec2(0.)).rgb,g2=td(tGrime,vec2(6.1),vec2(.37,.11)).rgb;
  float up=vNr.y;
  // ---- 遮罩
  float side=smoothstep(.72,.45,abs(up));
  float n=mix(g1.r,g2.r,.62);
  // 立面积灰薄，露出底下漆色；顶面厚
  float dcap=mix(1.,.30+.62*smoothstep(.10,.72,L.r),side);
  #if   defined(RUBBER)
  dcap*=.86;
  #endif
  float dust=smoothstep(n*.72,n*.72+.30,S.r*1.03)*dcap;dust*=1.-L.a*.93;
  // 门上手写字：距离场贴图，槽底露漆、两侧堆灰脊
  const float cutT=0.,ridge=0.;
  #ifdef MUDDY
  vec2 mg;float mh,me,mgl=0.,mam=sat(L.g*1.06),mthin=smoothstep(.12,.50,L.r);mg=vec2(0.);mh=me=0.;dust=0.;bool md=S.r>.012;if(md)dust=mud(duv,side,S.r,mam,mthin,mg,mh,me);
  vec3 mgv=TU*mg.x+TV*mg.y,mc2=vec3(0.);float mw,mg2=0.;{vec3 an=abs(vNr);float m1=max(an.x,max(an.y,an.z)),m3=min(an.x,min(an.y,an.z));mw=.5*smoothstep(.55,1.,(an.x+an.y+an.z-m1-m3)/m1);}
  if(md&&mw>MW){vec2 s0=duv,s1=ddx_,s2=ddy_,gg;vec3 t0=tu,t1=tv;float hh,ee,l_=lo0;dom2();float dd=mud(duv,side,S.r,mam,mthin,gg,hh,ee);mc2=mudC(duv,hh,mam,S.a,mg2);mgv=mix(mgv,normalize(M*tu)*gg.x+normalize(M*tv)*gg.y,mw);dust=mix(dust,dd,mw);me=mix(me,ee,mw);duv=s0;ddx_=s1;ddy_=s2;tu=t0;tv=t1;lo0=l_;}
  dust*=1.-cutT*.94;
  #endif
  // 冲洗后残留的油膜成片附着，边缘带竖向拖痕，其余地方已经干净
  float film=0.;if(S.g>.004){float fpn=g1.g*.40+g2.r*.22+L.r*.20+textureLod(tGrime,duv*mix(vec2(1.7,1.7),vec2(3.1,.55),side)+vec2(.7,.2),lo0+1.).r*.34;
  film=S.g*smoothstep(.98-S.g*1.02,1.20-S.g*.98,fpn)*mix(.70,1.05,g1.g)*(1.-cutT*.55);}
  float wet=S.a;
  // ---- 泡沫：柔和的厚薄起伏 + 下滑的竖向流挂 + 圆孔 + 毫米级细泡
  // 没有泡沫的地方整段跳过：看不出差别，省下大半采样
  vec3 l1=vec3(0.),l2=vec3(0.),fb3=vec3(0.);vec4 lw=vec4(0.);float lh=0.,lcv=0.,fth=0.,foam=0.,thick=0.;vec3 ha=vec3(0.),hc=vec3(0.);float tf_=1.;bool fo=S.b>.008;vec3 Nb=N;float aoF=ao;
  // 轮子上的沫：三四厘米一团的鼓包，面上全是毫米级的泡；薄处先碎成一颗颗，露出黑胶和辐条。轮辐后头的内筒、刹车盘只溅到一点
  vec3 wn_=vec3(0.),u0=vec3(0.);float wh_=.57;
  if(fo){float pw=max(length(ddx_),length(ddy_));
  vec3 a=tl(tLath,4.6,vec2(.13,.41)).rgb,b=textureLod(tLath,duv.yx*1.9+.21,lo0+.93).rgb,f2=textureLod(tFoam,duv.yx*23.+.17,lo0+3.52).rgb;
  fb3=textureLod(tFoam,duv*11.+.4,lo0+2.46).rgb;l1=vnd(vR.zy*8.7+vR.x*5.+7.);l2=vnd(duv*6.5+vec2(3.,1.7));wh_=mix(a.b*.25+b.b*.75,a.b*.6+b.b*.4,uScr);
  #ifdef RUBBER
  float dp=0.,sh=smoothstep(uTy.y-.034,uTy.y+.002,length(vR.yz));  // 胎肩上挂不住，断断续续露出黑胶，外圈不会是一整道圆弧
  #else
  float dp=max(smoothstep(.060,.022,vR.x),smoothstep(.25,.70,-dot(normalize(vNr).yz,normalize(vR.yz)))*smoothstep(.115,.095,vR.x)),sh=0.;
  #endif
  // 枪喷上去的挂成一团团，团与团之间露胎；刷出来的铺满一片
  fth=min(S.b,mix(.50,.86,uScr))+(wh_-.57)*mix(1.05,.52,uScr)+(fb3.b-.62)*.24-sh*.66*l1.z-dp*.5;
  foam=smoothstep(.17,.34,fth)*.97;thick=smoothstep(.28,.72,fth);
  float ro_=smoothstep(.03,.12,S.b)*(1.-.8*smoothstep(.30,.55,fth))*(1.-dp);ha=bbl(duv/.0105,3.1,.62,pw/.0105)*ro_;hc=bbl(duv.yx/.0060+.37,8.7,.5,pw/.0060)*ro_;u0=max(ha,hc*vec3(1.,.8,.3));
  foam=mix(foam,foam*.60+.46*u0.y,u0.x);
  wn_=(TU*(a.r*2.-1.)-TV*(a.g*2.-1.))*.58+(TV*(b.r*2.-1.)-TU*(b.g*2.-1.))*.50+(TU*(fb3.r*2.-1.)+TV*(fb3.g*2.-1.))*.22+(TV*(f2.r*2.-1.)+TU*(f2.g*2.-1.))*.12;}
  // ---- 水：水膜流动 + 水珠
  bool wt=wet>.04;vec3 bt=vec3(0.),b2=vec3(0.);if(wt){bt=tl(tBeads,2.7,vec2(0.)).rgb;b2=tl(tBeads,.95,vec2(.31,.17)).rgb;}float cs=smoothstep(5.5,1.8,foot(2.7));float cs2=smoothstep(5.5,2.2,foot(.95))*(1.-cs);
  float hz=sat(film*.55+dust*.5+S.b*.55);float bead=smoothstep(.0,.10,wet*1.18-(1.-bt.b)*1.0-.08)*step(.02,bt.b)*(1.-smoothstep(.70,.92,wet));
  #if !defined(PAINT)&&!defined(GLASS)&&!defined(CHROME)&&!defined(LENS)&&!defined(RIM)
  bead*=.18;
  #endif
  float bdB=smoothstep(.0,.10,wet*1.1-(1.-b2.b)*1.0-.05)*step(.02,b2.b)*(1.-smoothstep(.70,.92,wet));
  #if !defined(PAINT)&&!defined(GLASS)&&!defined(CHROME)&&!defined(LENS)&&!defined(RIM)
  bdB*=.18;
  #endif
  // 水膜：一个低频、低幅的波面（避免焦散状白纹），立面再叠几条往下跑的细股
  float flow=smoothstep(.66,.95,wet);float cw=1.,cc=0.,rk=0.;vec2 wv=vec2(0.);
  if(flow>.002){vec2 wf=mix(vec2(3.1,2.3),vec2(5.2,1.5),side);vec3 w1=vnd(duv*wf+mix(vec2(uTime*.05,uTime*.11),vec2(0.,uTime*.55),side));wv=w1.xy*wf*mix(.0010,.0024,side);
  float cx=duv.x*11.,ci=floor(cx);vec2 cr=h22(vec2(ci,3.7));cc=fract(cx)-.5-(cr.x-.5)*.45-(vn(vec2(duv.y*4.3+cr.y*30.,ci))-.5)*.34;cw=.05+.07*cr.y;
  float rp=smoothstep(.46,.66,vn(vec2(duv.y*1.25+uTime*(.55+.6*cr.x),ci*7.3)));rk=smoothstep(cw,cw*.72,abs(cc))*rp*flow*side*smoothstep(.012,.004,length(ddx_)+length(ddy_));}
  vec2 wn=((bt.rg*2.-1.)*bead*1.15*cs+(b2.rg*2.-1.)*bdB*.95*cs2)*(1.-rk)+wv*flow+vec2(cc/cw*(.42*smoothstep(.0042,.0012,length(ddx_)+length(ddy_)))*rk,0.);  // 细股远看只有一两个像素宽，弧度收小，不然反光成一串白点
  vec3 Nc=normalize(N+(TU*wn.x+TV*wn.y));float bq=smoothstep(.06,.5,wet)*(1.-flow)*(1.-foam);
  vec3 Nw=N;float wr=length(vR.yz);vec3 Rr=vec3(0.,vR.yz/max(wr,1e-4)),Th=vec3(0.,Rr.z,-Rr.y);
  float ndv=sat(dot(N,V));vec3 R=reflect(-V,Nc);float fr=pow(1.-sat(dot(Nc,V)),5.);hxD=length(fwidth(R));
  float so=sat(pow(ndv+ao,1.6)-1.+ao);vec3 E=irr(vW,N)*ao;vec3 c=vec3(0.);float a=1.;
  float wg=max(wet*.8,uWax*.35);
  // 被厚泥或厚沫盖严的地方不用算底下的漆
  if(dust<.988){
  #if   defined(RUBBER)
    // 胎侧字标/环纹与胎面花纹都来自高度图，解析求坡度
    float th=atan(-vR.z,vR.y)/6.2831853,sv=(wr-uTy.x)/(uTy.y-uTy.x);vec3 dX=dXr,dY=dYr;float ci_=1./(6.2831853*wr);vec2 gx=vec2(dot(Th,dX)*ci_,dot(Rr,dX)/(uTy.y-uTy.x)),gy=vec2(dot(Th,dY)*ci_,dot(Rr,dY)/(uTy.y-uTy.x)),sq=vec2(th,clamp(sv,.004,.996));
    float trd=smoothstep(.80,.45,abs(vNr.x))*step(.92,sv);const vec2 ee=vec2(1./2048.,1./256.);
    #define TH(d) textureGrad(tTyre,sq+d,gx,gy).r
    float h0=TH(vec2(0.)),hu=(TH(vec2(ee.x,0.))-TH(vec2(-ee.x,0.)))*.0025/(2.*ee.x/ci_),hv=(TH(vec2(0.,ee.y))-TH(vec2(0.,-ee.y)))*.0025/(2.*ee.y*(uTy.y-uTy.x));
    vec2 tq2=vec2(th*uTy.w,vR.x/uTy.z+.5),g2x=vec2(gx.x*uTy.w,dX.x/uTy.z),g2y=vec2(gy.x*uTy.w,dY.x/uTy.z);const vec2 ef=vec2(1./256.,1./512.);
    #define TR(d) textureGrad(tTread,tq2+d,g2x,g2y).r
    float t0=TR(vec2(0.)),tu_=(TR(vec2(ef.x,0.))-TR(vec2(-ef.x,0.)))*.8,tv_=(TR(vec2(0.,ef.y))-TR(vec2(0.,-ef.y)))*.8;
    vec3 nl=normalize(vNr)-mix(Th*clamp(hu,-1.4,1.4)+Rr*clamp(hv,-1.4,1.4),Th*tu_+vec3(1.,0.,0.)*tv_,trd);Nw=normalize(M*nl);Nw=normalize(Nw+(Nc-N));R=reflect(-V,Nw);E=irr(vW,Nw)*ao;
    float gro=(1.-t0)*trd,rel=clamp((h0-.5)*1.6,-.5,.9)*(1.-trd);
    // 十年风吹日晒：胶料发灰返褐，沟槽里嵌满泥
    vec3 rb=vec3(.046,.0445,.043)*(1.+.55*rel)*(1.-.72*gro);rb*=.86+.28*g2.r;rb=mix(rb,vec3(.075,.064,.050)*(.7+.6*g2.r),sat(S.g*(.45+.55*g1.g)));
    // 抹上油：胶吃透了油近乎全黑，面上一层流平的清亮油膜。海绵绕着轮子抹，抹痕沿圆周拉长：边上先断成一道道湿痕，再连成一片
    float ol=0.,st_=.5,sw_=.5,sl_=.5,wt_=0.;if(oil>.003){float a_=th*6.2831853;st_=vn(vec2(a_*5.,wr*190.))*.6+vn(vec2(a_*13.+2.,wr*430.))*.4;sw_=vn(vec2(a_*2.2+4.,wr*22.));sl_=vn(vec2(a_*1.6+1.3,2.5));ol=smoothstep(.06+.34*st_,.22+.42*st_,oil);
    float hd=distance(vW,uHand.xyz)/.15;wt_=ol*uHand.w*exp(-hd*hd);}  // 海绵刚走过的地方油还厚，没流平
    rb=mix(rb,vec3(.0046,.0046,.0052)*(1.+.6*rel),ol);
    // 油填平了胶面的细纹，只留住字标的棱；远看时最里圈的小字一个笔画不到一个像素，收掉，不然碎成白点
    float px_=length(vec2(dot(Rr,dX),dot(Rr,dY))),lt_=.30*(1.-trd)*mix(1.,.15,smoothstep(.0004,.0011,px_)*step(sv,.42));
    vec3 nO=normalize(M*(normalize(vNr)-(Th*clamp(hu,-1.4,1.4)+Rr*clamp(hv,-1.4,1.4))*lt_+Rr*((st_-.5)*(.08+.22*wt_)+(sw_-.5)*.18*wt_))),RO=reflect(-V,nO),Rm=normalize(mix(R,RO,ol));
    float sg=mix(.020+.26*fr,(.045+.955*pow(1.-sat(dot(nO,V)),5.))*(1.-.6*trd),ol);sg=max(sg,(.05+.5*fr)*wg);
    c=rb*E+(envR(vW,Rm,mix(.62,mix(.12,.40,trd),ol))+hexL1(vW,Rm,mix(.24,mix(.055,.16,trd),ol))*LMP*mix(.22,1.,ol))*sg*so*(1.-film*.8)*(1.-.8*gro);
    // 灯都在头顶，胎侧映不到：给鼓起来的胎侧补一条长灯带的倒影，绕着轮子弯过去，里侧边缘利落、往外化开，顶上最亮。下半圈亮在贴着轮圈的内沿
    if(ol>.002){float ea=.010+min(.2,hxD*.5),rv_=dot(RO,M*Rr),x1=rv_-.36-(sw_-.5)*.14,d0=(rv_-.46)/(.20+ea),bl=(RO.y-.42)/(.05+ea);
    c+=vec3(1.,.985,.96)*((exp(-d0*d0)*.09+smoothstep(-ea,ea,x1)*exp(-max(0.,x1)*10.)*1.15)*mix(.13,1.,smoothstep(-.20,1.,(M*Rr).y+(sl_-.5)*.7))*(1.+.9*wt_)+(exp(-bl*bl)*smoothstep(.1,-.5,Rr.y)+wt_*.5*st_)*.20)*(1.-.9*trd)*ol*mix(.45,1.,so)*uLamp*(1.-film*.8);}
  #elif defined(RIM)
    // part: R 车削亮面  G 螺栓/轮盖  B 黑色件
    vec3 Nb=normalize(Nc+M*Rr*(.05+.22*smoothstep(uTy.x*.25,uTy.x,wr)));R=reflect(-V,Nb);float mc=smoothstep(.3,.7,vQ.x),fs_=smoothstep(.3,.7,vQ.y),bk=smoothstep(.3,.7,vQ.z);float lath=.5+.5*sin(wr*5200.);lath=mix(.5,lath,smoothstep(.9,.3,length(vec2(dot(Rr,dXr),dot(Rr,dYr)))*1650.));
    vec3 f0=mix(mix(uRim.rgb,vec3(.78,.79,.80),max(mc,fs_)),vec3(.03),bk);float ro=mix(mix(uRim.a,.10+.05*lath,mc),.12,fs_);ro=mix(ro,.35,bk);float po_=uPol*(1.-S.r)*(1.-S.g)*(1.-S.b);f0=min(f0*(1.+.40*po_),vec3(.97));ro=max(ro*(1.-.5*po_),min(.55,hxN*.9));  // 至尊洗刷过的轮圈：药液把吃进漆里的铁粉都带走了，更亮，倒影更清楚
    // 清晰的灯管只算一次：喷漆面归最外层的清漆（底漆那层糊成一片面光），车削面和黑色件归自己
    // 从轮辐间看进去的内筒：反射线是往轮拱里射的，照不到顶灯，只映得出暗处
    float wi_=smoothstep(.16,-.14,R.x*sign(vW.x)),pt=step(bk,.5)*step(mc,.5),hl=hexL1(vW,R,mix(ro*.30+hz*.12,.006+hz*.1,pt))*LMP*(1.-wi_);
    // 轮辐是平的，墙边黄柜、红柜的倒影会缩成一块色斑，看着像没洗掉的污渍：反射只留明暗，颜色压淡
    vec3 er=mix(envR(vW,R,ro),envR(vW,R,.5),hz);er=mix(vec3(dot(er,vec3(.3,.59,.11))),er,.28)*mix(1.,.42,wi_);er*=1.+.30*po_*smoothstep(.02,.30,er.g);
    c=(er+mix(hl,hexB(vW,R,ro*.30+hz*.12)*LMP*(1.-wi_),pt)*(.75+.25*lath))*mix(f0,vec3(1.),fr*.8)*so*(1.-film*.6)+f0*.07*E;
    c=mix(c,envS(vW,R,0.)*mix(1.,.42,wi_)+hl,pt*(.04+.96*fr)*mix(.55,1.1,po_)*(1.-film));
    #ifdef HI
    {vec3 T_=normalize(M*Th),B_=normalize(cross(Nb,T_));float sx_=sign(vW.x),q=0.;vec3 P3[3];P3[0]=vec3(3.62*sx_,3.25,vW.z*.4);P3[1]=vec3(1.5*sx_,3.22,.1+vW.z*.5);P3[2]=vec3(2.4*sx_,1.6,7.2);
    for(int i=0;i<3;i++){vec3 ld=P3[i]-vW;ld=normalize(ld);vec3 h=normalize(V+ld);float nh=max(dot(Nb,h),.05),th=dot(T_,h)/(i==2?.17:.12),bh=dot(B_,h)/.52;q+=exp(-(th*th+bh*bh)/(nh*nh))*sat(dot(Nb,ld)*3.)*(i==0?.95:i==1?1.25:.80);}
    c+=mix(f0,vec3(1.),fr*.8)*q*mix(1.,.45,bk)*(.80+.40*lath)*so*(1.-wi_)*(1.-film*.7)*mix(.80,1.15,po_)*uLamp;}
    #endif
  #elif defined(DISC)
    if(uKi<.5){vec3 pc=mix(vec3(.05,.05,.052),uCal,smoothstep(.3,.7,vQ.x));float F=.045+.955*fr;c=pc*E+(envR(vW,R,.12+hz*.4)+hexL1(vW,R,.02+hz*.1)*LMP)*F*so*(1.-film*.6);}
    else{float fr_=smoothstep(.3,.7,vQ.x);float br=.5+.5*sin(wr*900.+h11(floor(wr*200.))*6.);vec3 mt=mix(vec3(.10),vec3(.46,.45,.44)*(.8+.2*br),fr_);vec3 rust=mix(vec3(.33,.115,.035),vec3(.16,.05,.02),g2.r);
    c=mix((envR(vW,R,.30)+hexL2(vW,R,.10)*LMP)*mt*so,rust*E,smoothstep(.25,.8,S.g*1.1+g2.g*.2-.1));}
  #else
    bool hg_=uKi>.5&&uKi<1.5;float jg=uJp>.5?0.:jm;vec3 pc=hg_?mix(vec3(.012),vec3(.100),jg):mix(vec3(.026,.026,.027),vec3(.135,.137,.142),jm);float ro=hg_?mix(.12,.35,jg):.55,sp=hg_?1.:uKi>1.5?.22:.7;vec3 f0=vec3(.04);
    if(uKi>1.5){float mt=vQ.y;pc=mix(pc*(1.-.6*mt),vec3(.56,.55,.50),vQ.z);ro=mix(ro,.34,max(mt,vQ.z*.5));sp=mix(sp,1.,mt);f0=mix(f0,vec3(.46,.465,.48),mt);}  // 锁扣板、铰链座、螺栓是金属，胎压标签是浅色
    c=pc*E+(envR(vW,R,ro+hz*.3)+hexL1(vW,R,ro*.4+hz*.1)*LMP)*(f0+.9*fr)*sp*so*(1.-film*.6)+vec3(.050,.050,.052)*(1.-ao)*(.5-.4*N.y)*(.6+.6*g1.r)*.20*uLamp;
    // 剪刀门掀起来时门的内壳、门框整片朝着镜头：和车身喷的是同一道漆
    // 越往里越暗；离外皮十来厘米处绕一圈黑色密封条
    if(!hg_&&uJp*jm>.01){float F=.045+.955*fr,dx=uDr1.x-abs(vR.x),dp=mix(1.,.34,smoothstep(.03,.30,dx)),wd=abs(dXr.x)+abs(dYr.x),sl=smoothstep(.013+wd,.009,abs(dx-.115));vec3 jc=(uPA*(E*1.10+envR(vW,R,.30)*.55)+.006*E)*dp+(envM(vW,R,.30,.25)+hexL2(vW,R,.03)*LMP*.10)*F*mix(1.,dp,.6);jc=mix(jc,vec3(.012)*E*dp+envR(vW,R,.5)*.03,sl);c=mix(c,jc,jm);}
  #endif
  }
  // ---- 油膜/水痕：灰褐色半透明膜，带干涸水渍圈
  float spot=max(g1.b*.8,g2.b*.55)*S.g*(.35+.65*step(.001,film));
  if(S.g>.004){vec3 fc=mix(vec3(.20,.185,.155),vec3(.125,.105,.080),L.g);float fa=sat(film*.60+spot*.22)*(1.-.45*wet);
  c=mix(c,fc*E*mix(1.,.55,wet)+envR(vW,R,.5)*.02*so,fa);a=mix(a,1.,fa);}
  // ---- 浮灰层：浅灰积尘 -> 泥褐，叠加中尺度深浅斑与干水渍圈
  if(dust>.002
  #ifdef MUDDY
  ||me>.002
  #endif
  ){vec3 g0=tl(tGrime,.36,vec2(.21,.63)).rgb;vec3 dc=mix(vec3(.47,.44,.385),vec3(.185,.140,.095),sat(L.g*1.05+(g0.g-.5)*.75));dc*=.62+.38*g1.r+.34*(g2.r-.3)+.42*(g0.r-.42);dc*=1.+.30*(g1.b*.7+g2.b*.5)*(1.-L.g)-.22*g0.b;dc=mix(dc,vec3(.085,.105,.040),sat(L.b*1.3)*.85);
  dc=mix(dc,dc*vec3(.36,.33,.30),wet*.95);vec3 dn=normalize(N+(TU*(g2.r-.5)+TV*(g2.g-.5))*.35);
  #ifdef MUDDY
  dc=mudC(duv,mh,mam,wet,mgl);if(mw>MW){dc=mix(dc,mc2,mw);mgl=mix(mgl,mg2,mw);}dn=normalize(N-mgv);c*=1.-.62*me*(1.-cutT);
  #endif
  float edge=dust*(1.-dust)*4.;vec3 dl=dc*irr(vW,dn)*ao*(1.-edge*.28);
  dl+=(envR(vW,R,.35)+hexB(vW,R,.12)*LMP)*(.02+.25*fr)*wet*so;
  #ifdef MUDDY
  {vec3 dm=normalize(N+(dn-N)*.45);vec3 Rm=reflect(-V,dm);float Fm=.045+.40*pow(1.-sat(dot(dm,V)),5.);dl=dc*irr(vW,dn)*ao*max(.18,.72+1.15*dot(dn-N,vec3(.32,.80,.38)))+(envR(vW,Rm,.24)+hexL5(vW,Rm,.075)*LMP*.55)*Fm*mgl*so;}
  #else
  // 掠射角绒感
  dl*=1.+.35*pow(1.-ndv,3.)*(1.-wet);
  #endif
  c=mix(c,dl,dust);a=mix(a,1.,dust);}
  // 泥水：立面上成股往下淌，平面上漫开；厚的地方不透明，薄处能透出底下的漆
  // 槽边灰脊的明暗
  c*=1.+ridge*dust*.22;
  // ---- 泡沫
  if(fo){
  vec3 Nf=normalize(N+wn_*(.45+.55*thick));
  vec3 fcol=mix(vec3(.95,.965,.98),vec3(.63,.55,.44),sat(S.g*.34+S.r*.5)*(1.-thick*.8));
  fcol*=1.12;
  // 铁粉去除剂：本身是清的，只留一层湿亮；碰到铁粉的地方变紫，一股股往下淌，铁粉越多股与股越连成片
  float li=0.;{float rk_=vn(vec2(vR.z*46.,vR.y*5.+uTime*.20))*.6+vn(vec2(vR.z*110.,vR.y*13.+uTime*.32))*.4;float rk2=vn(vec2(vR.z*19.,vR.y*2.2+uTime*.09));float ir_=smoothstep(.02,.55,S.g),rv=rk_*.62+rk2*.38-mix(.58,.33,ir_),rc=smoothstep(-.06,.09,rv)*sat(S.b*1.9-.45)*smoothstep(.012,.06,S.g),rd=smoothstep(0.,.24,rv);
  #ifdef RUBBER
  rc*=.30;
  #endif
  float ui=uIron*mix(1.,smoothstep(.10,.36,S.g+(l2.z-.5)*.10+(fb3.b-.5)*.16-max(ha.x,hc.x)*.12),uScr);vec3 lq=mix(vec3(.30,.31,.29),mix(vec3(.27,.040,.175),vec3(.092,.008,.074),rd),smoothstep(0.,.45,rc));float la=sat(S.b*1.4)*mix(.03+.07*rk_*rk_,mix(.30,.90,rd),rc);
  #ifdef RUBBER
  la*=.30;lq=mix(lq,vec3(.20,.20,.19),.6);Nf=normalize(mix(Nf,N,ui*.85));
  #endif
  #ifndef RUBBER
  fcol*=mix(vec3(1.),vec3(.90,.62,.84),uScr*uIron*smoothstep(.02,.34,S.g)*.9);
  #endif
  fcol=mix(fcol,lq,ui);foam=mix(foam,la,ui);thick*=1.-ui;li=ui;}
  vec3 fl_=irr(vW,normalize(mix(Nf,vec3(0.,1.,0.),.18)));float fk_=dot(Nf,vec3(.22,.90,.37))-dot(Nb,vec3(.22,.90,.37));
  vec3 fo_=fcol*(fl_*(.72+.28*mix(aoF,1.,.42*thick))*(.90+.60*fk_)*clamp(.80+.34*wh_,.80,1.10)*(.84+.24*fb3.b)+.10);fo_+=.45*u0.z*uLamp*fl_;
  fo_*=1.+.85*smoothstep(.36,1.,fo_.g);  // 受光的沫面再提亮一截，凹处不动：白得起来，也更有体积
  fo_+=(hexB(vW,reflect(-V,Nf),.14)*LMP+fl_*.3)*.03;  // 沫面的微光；房间倒影在这里看不出，用受光代替，省一次采样
  fo_*=mix(1.,.20+.80*ao,li);  // 药液贴着底面，凹进去的内筒里跟着暗
  c=mix(c,fo_*.30,.30*smoothstep(.04,.25,S.b)*(1.-foam)*(1.-.75*dust)*(1.-uIron*(1.-uScr)));  // 团与团之间蒙着一层薄皂水
  c=mix(c,fo_,foam);a=mix(a,1.,foam);foam*=1.-.85*li;}
  // 水珠自带高光与边缘暗圈
  if(wt)c+=max(bead*cs,bdB*cs2*.8)*pow(sat(dot(reflect(-V,Nc),normalize(vec3(.25,.9,.35)))),40.)*1.1*(1.-foam)*uLamp;
  // 水枪底下的流水：立面上拉着白沫成片往下跑，平面上向四周推开
  if(uJet.w>.01){vec3 jd=vW-uJet.xyz;vec2 jp=vec2(dot(jd,TU),dot(jd,TV));float jn=1.-smoothstep(.10,.22,abs(dot(jd,Nc))),T=uTime,W=uJetT.w,jf=0.;
    if(jn>0.){if(side>.5){float d=-jp.y,wb=vn(vec2(jp.x*9.,T*1.3))-.5,x=jp.x+(vn(vec2(d*7.-T*3.,jp.x*4.))-.5)*.05*min(1.,d*6.);float mk=smoothstep(W*1.05,W*.55,abs(x)+wb*.10+max(0.,d-.12)*.12)*smoothstep(-W*.30,W*.12,d)*smoothstep(.95+wb*.5,.10,d);
      float s=vn(vec2(x*46.,d*4.2-T*6.5))*.45+vn(vec2(x*105.+3.,d*11.-T*12.))*.35+vn(vec2(x*210.,d*31.-T*21.))*.20;jf=mk*smoothstep(.40,.78,s+.30*exp(-max(0.,d)*9.)-.10*min(1.,d*1.6));}
      else{float r=length(jp)+1e-4,g0=T*4.3,g1=g0+.5,h0=fract(g0),z0=mix(1.6,.68,h0),z1=mix(1.6,.68,fract(g1));vec2 o0=h22(vec2(floor(g0),5.))*30.,o1=h22(vec2(floor(g1),8.))*30.;float s=mix(vn(jp*56.*z0+o0)*.5+vn(jp*130.*z0+o0)*.5,vn(jp*56.*z1+o1)*.5+vn(jp*130.*z1+o1)*.5,abs(h0*2.-1.));jf=smoothstep(W*1.8,W*.3,r+(vn(jp*8.+T)-.5)*.16)*smoothstep(.42,.80,s+.22*exp(-r*7.));}
      jf*=jn*uJet.w;c=mix(c,vec3(.86,.90,.94)*uJetT.rgb*(irr(vW,Nc)*.62+.05),jf*.62);a=mix(a,1.,jf*.6);}}
  #ifdef RUBBER
  float hq=hint(vec4(S.rgb,S.a+oil),vWr,1.);
  #else
  float hq=hint(S,vWr,1.)*(1.-uOil);  // 抹油时只指轮胎
  #endif
  c*=handSh(vW);{
#ifdef MUDDY
  c+=(c*1.1+vec3(.045,.045,.042))*hq;
#else
  c+=(c*.8+vec3(.046,.050,.055))*hq;
#endif
  }if(uSweep.y>0.){  // 庆祝：一圈灯框从车头滑到车尾，车身映出它流过去的亮线；漫射只跟着微微一亮
    vec3 ha=(vec3(5.,3.55,7.2)-vW)/R,hb=(vec3(-5.,0.,-6.4)-vW)/R,hm=max(ha,hb),hp=vW+R*min(min(hm.x,hm.y),hm.z);
    float hd=hp.z-uSweep.x,hw=.13+min(.6,hxD*2.2)+hz*.8,hl=(exp(-hd*hd/(hw*hw))*.13/hw+.10*exp(-max(0.,hd)*1.5)*step(0.,hd))*smoothstep(.15,.9,hp.y),hc=(1.-S.r)*(1.-S.b),dz=(vW.z-uSweep.x*.5)*1.1;
    #if   defined(RIM)||defined(LAMPS)
    float hf=.25;
    #else
    float hf=.015+.12*fr;
    #endif
    c+=(vec3(1.,.97,.91)*hl*hf*26.+c*.30/(1.+dz*dz))*uSweep.y*hc;}
  o=outc(c,1.);
}`;
// 车身。从最上面一层往下叠，cB 是已经叠好的颜色，cM 是底下还能透出来几成；每层算完就放手，车漆放在最后。
// 显卡同时能跑多少个像素，看的是手上要留多少中间量：先算车漆再一层层盖上去，泡沫那一大把数得陪着车漆从头留到尾，没有泡沫的车也跟着慢
const FRAG = /* glsl */`${HEAD}
#define LAY(x,k) {float k_=k;cB+=(cM*k_)*(x);cM*=1.-k_;}
void main(){
  dom();vec3 vW=vWr;vec3 camP=cameraPosition;vec3 V=normalize(camP-vW);vec3 N=normalize(vN);
  #ifdef TWO
  if(!gl_FrontFacing)N=-N;
  #endif
  #ifdef BARE
  vec4 S=vec4(0.),L=vec4(.5,.2,0.,0.);float ao=1.,jm=0.;
  #else
  vec4 S=texture(tS,vS),L=texture(tL,vS);float ao=texture(tAO,vU).r;ao=ao*ao*(3.-2.*ao)*.5+ao*.5;
  #ifdef LENS
  float bw=1.;if(!gl_FrontFacing){bw=smoothstep(.30,.05,S.b);S=vec4(0.);}  // 灯罩不写深度，内壁会叠在外壁上：外面糊着沫的时候内壁隐去
  #endif
  // 遮挡是关着门烘的：门和箱盖打开后，门腔、门槛、立柱露在外面，照得到灯
  float jl=1.;
  #ifdef LIN
  if(uJp>.5&&uCb.w>.5)jl=1.-smoothstep(uJp,uJp+.02,vR.z);  // 剪刀门带走一截翼子板：门柱往前是轮拱里头，黑的
  #endif
  float jm=max(sat(uOpn.x*3.)*inB(vR,uDr0,uDr1)*jl,sat(uOpn.y*3.)*inB(vR,uTr0,uTr1));{float a0=ao;ao=max(ao,.60*jm);jm*=1.-smoothstep(.12,.55,a0);}
  #ifdef TWO
  // 剪刀门的内壳：朝车里的面全算，遮挡贴图里零星的亮块不留黑缝
  if(uJp>.5)jm=max(jm,sat(uOpn.x*3.)*inB(vR,uDr0,uDr1)*jl*smoothstep(-.02,-.30,(gl_FrontFacing?1.:-1.)*vNr.x*sign(vR.x)));
  #endif
  #ifdef LIN
  if(uKi>1.5){if(vU.x+vU.y<.002)S=vec4(0.);L=vec4(0.);ao=vQ.x;jm=0.;}  // 后补的黑塑料内衬：不参与脏污，遮挡写在顶点上
  else if(uJp>.5&&uKi>.5&&vR.z<-1.55)S.b*=mix(.05,1.,smoothstep(.222,.262,vR.y));  // 跑车尾下的扩散器：竖着的薄鳍挂不住厚沫，裹满了像一排獠牙
  #endif
  #endif
  #ifdef MUDDY
  float slur=S.b*uSlur;S.b*=1.-uSlur;
  #endif
  mat3 M=mat3(modelMatrix_);vec3 TU=normalize(M*tu),TV=normalize(M*tv);
  vec3 g1=td(tGrime,vec2(1.3),vec2(0.)).rgb,g2=vec3(.5);if(S.r>.002||S.g>.002)g2=td(tGrime,vec2(6.1),vec2(.37,.11)).rgb;  // 没灰没油的地方，细的那层污渍用不上
  float up=vNr.y;
  float side=smoothstep(.72,.45,abs(up));
  // ---- 泡沫：柔和的厚薄起伏 + 毫米级细泡。遮罩和受光一次算完，往下只带颜色、盖住几成、落在底下的影子
  float foam=0.,fsh=1.;vec3 fo_=vec3(0.);
  #ifndef BARE
  if(S.b>.008){vec3 l1,l2,fb3,ha=vec3(0.),hc=vec3(0.);vec4 lw;float lh,lcv,fth,thick,tf_;vec3 Nb=N;float aoF=ao;
    float fsd=side,fax=step(max(abs(vNr.x),abs(vNr.z)),abs(vNr.y));fax=1.-fax;float fna=1.;
  #ifdef MAC
  bool mk=S.b>.20;vec3 mn=vec3(0.);  // 薄薄一层沫膜用不着壳，照零件本身画
  if(mk){float ff_=1.;
  #ifdef TWO
  if(!gl_FrontFacing)ff_=-1.;
  #endif
  mn=macN(S.b,normalize(V*M),ff_);Nb=M*mn;
  mn=abs(mn);{vec3 tn=abs(normalize(vNr));mn=normalize(mix(tn,mn,ml_));
  #ifdef MUDDY
  stp_=step(abs(vR.z-.005),.845)*step(.857,abs(vR.x))*step(.40,vR.y)*smoothstep(.62,.50,vR.y);if(stp_>0.){mn=vec3(1.,.05,.05);mP_=vR;mX_=dXr;mY_=dYr;}
  #endif
  }domM(mn);fsd=smoothstep(.72,.45,mn.y);fax=mn.y>max(mn.x,mn.z)?0.:1.;fna=max(axN(mn),stp_);
  // 厚沫填平了窄槽：遮挡取周围几格里最亮的，大片的明暗不变
  {vec2 e=vec2(3.5/1024.);vec2 f=vec2(e.x,-e.y);float q=max(max(textureLod(tAO,vU+e,0.).r,textureLod(tAO,vU-e,0.).r),max(textureLod(tAO,vU+f,0.).r,textureLod(tAO,vU-f,0.).r));q=q*q*(3.-2.*q)*.5+q*.5;aoF=mix(mix(ao,max(ao,q),smoothstep(.25,.6,S.b)),1.,sh_);}}
  #endif
  l1=vnd(duv*3.3+7.);l2=vnd(duv*vec2(mix(6.5,5.0,fsd),6.5)+vec2(3.,1.7));
  // 厚沫的起伏来自烘焙的泡沫高度图：两种尺度叠用；立面多半是斜着看的，横向放宽一些，看上去才是圆团
  #ifdef MAC
  gz_=smoothstep(.52,.12,abs(dot(mk?Nb:N,V)));
  #else
  gz_=smoothstep(.52,.12,abs(dot(N,V)));
  #endif
  vec2 po_=vec2(0.);
  #ifdef MAC
  if(mk&&stp_<.5){pv_=vec4(V*M,.07*smoothstep(.20,.60,S.b));pn_=Nb*M;}
  #endif
  lw=lath(M,fax,lcv);po_=dq_;
  #ifdef MAC
  // 转角处两个方向各取一次，按沫团高低咬合在一起，不留笔直的接缝。第二个方向不再算团与团的遮挡，省显卡
  if(mk){float m1=max(mn.x,max(mn.y,mn.z)),m2=mn.x+mn.y+mn.z-m1-min(mn.x,min(mn.y,mn.z)),mb=.5*smoothstep(.50,1.,m2/m1)*smoothstep(.22,.34,S.b);
  if(mb>.01){vec3 b=mn;if(b.y==m1)b.y=-1.;else if(b.x==m1)b.x=-1.;else b.z=-1.;domM(b);pv_.w=0.;float c2;vec4 w2=lath(M,b.y>max(b.x,b.z)?0.:1.,c2);float q=smoothstep(-.14,.14,lw.w-w2.w+(1.-2.*mb)*.5);lw=mix(w2,lw,q);lcv=mix(c2,lcv,q);l1=mix(vnd(duv*3.3+7.),l1,q);l2=mix(vnd(duv*vec2(mix(6.5,5.0,fsd),6.5)+vec2(3.,1.7)),l2,q);domM(mn);}}
  #endif
  duv+=po_;
  lh=lw.w;
  // 薄薄一层时厚薄跟着擦出来的拖痕走，堆厚了才由沫团的高低说了算
  float fw=mix(.38,1.,smoothstep(.20,.55,S.b));
  fth=(S.b+.49*smoothstep(.35,.62,S.b)*(1.-S.b))*mix(.86,(.50+.34*l1.z+.34*mix(l2.z,.62,fsd*(1.-fsd)*3.6))*(.52+1.05*lh),fw);
  fb3=textureLod(tFoam,duv*17.+.4,lo0+3.09).rgb;
  #ifdef MAC
  if(fth<.80)  // 再厚就看不出一颗颗的泡了
  #endif
  {float pw=max(length(ddx_),length(ddy_));ha=bbl(duv/.024,3.1,.5,pw/.024);hc=bbl(duv.yx/.013+.37,8.7,.5,pw/.013);}
  tf_=smoothstep(.66,.44,S.b);foam=1.-exp(-fth*fth*8.5);float hpt=smoothstep(.62,.38,l2.z*.6+g1.r*.4);float fks=smoothstep(.20,.50,fna),h1_=smoothstep(.80,.42,fth)*hpt*fks*tf_,h2_=smoothstep(.62,.25,fth)*.75*fks*tf_;foam*=1.-max(ha.x*h1_,hc.x*h2_)*.66;if(fth<.52)foam*=mix(smoothstep(.12,.70,fb3.b*.62+.30*vn(duv*73.)+fth*1.5),1.,max(smoothstep(.22,.52,fth),1.-fks));float fr_=.70;
  // 手套擦过剩下的沫：碎成一粒粒细泡挂在拖痕上，中间就是湿漆，不蒙灰
  {float fm=smoothstep(.44,.32,S.b);if(fm>0.){float q_=textureLod(tFoam,duv*8.5+.3,lo0+2.09).b*.55+textureLod(tFoam,duv.yx*21.+.8,lo0+3.39).b*.45;float sk=smoothstep(.185,.36,S.b+(q_-.62)*.34);fr_*=mix(1.,mix(.25,1.,sk),fm);foam=mix(foam,mix(foam*.30,max(foam,.80),sk*sk*(1.6-.6*sk)),fm);}}
  foam=sat(max(foam,max(ha.y*h1_,hc.y*h2_)*fr_*smoothstep(.02,.10,S.b)));  // 薄处一颗颗泡：中间透底，边上一圈亮
  thick=smoothstep(.22,.62,fth);foam+=(1.-foam)*smoothstep(.88,.96,foam);  // 盖到九成六就算盖严，底下全不用算
  #ifdef MAC
  if(mk){mP_=vR;mX_=dXr;mY_=dYr;domM(abs(vNr));}
  #endif
  if(foam>.002){
  #ifdef MAC
  Nb=normalize(mix(N,Nb,smoothstep(.05,.28,fth)));
  #endif
  // 斜着看时压低起伏，背过去的法线往镜头这边拨：真沫一团挡着一团，看不到团的背面，不然会成一片片竖着的尖鳞
  float gk_=1.-.35*gz_;vec3 Nf=normalize(Nb-lw.xyz*(.16+.38*thick)*gk_+(TU*(fb3.r*2.-1.)+TV*(fb3.g*2.-1.))*.16*gk_);Nf=normalize(Nf+V*max(0.,.24-dot(Nf,V)));lcv*=gk_;
  vec3 fcol=mix(vec3(.95,.965,.98),vec3(.63,.55,.44),sat(S.g*.34+S.r*.5)*(1.-thick*.8));
  vec3 fl_=irr(vW,normalize(mix(Nf,vec3(0.,1.,0.),.18)));float fk_=dot(Nf,vec3(.22,.90,.37))-dot(Nb,vec3(.22,.90,.37));
  float lao=clamp(.90+.26*lh+.62*lcv*thick,.66,1.10);fo_=fcol*(fl_*(.72+.28*mix(aoF,1.,.42*thick))*(.86+.05*l1.z+.95*fk_)*lao+.10)*(.94+.12*fb3.b);
  // 厚沫面上的泡：不打洞，只是一颗颗浅浅的圆顶
  {vec3 uk_=max(ha,hc*vec3(.9,.9,.7))*(1.-tf_)*smoothstep(.80,.55,fth);fo_*=1.-.09*uk_.x-.18*uk_.y;fo_+=.30*uk_.z*fl_;}
  #ifdef HI
  {float lo_=clamp(.74+.50*lh+1.25*lcv*thick,.34,1.14);vec3 ns=normalize(Nf+(TU*(fb3.r*2.-1.)+TV*(fb3.g*2.-1.))*.30);
  fo_=fcol*vec3(.835,.845,.855)*(fl_*(.72+.28*mix(aoF,1.,.42*thick))*max(.18,.86+1.30*fk_)*lo_*mix(vec3(.88,.94,1.05),vec3(1.),smoothstep(.45,1.,lo_))+.055)*(.90+.20*fb3.b);
  vec3 uk_=max(ha,hc*vec3(.9,.9,.7))*(1.-tf_)*smoothstep(.80,.55,fth);fo_*=1.-.12*uk_.x-.22*uk_.y;fo_+=.34*uk_.z*fl_;
  fo_+=(hexB(vW,reflect(-V,ns),.10)*LMP*(.045+.30*pow(1.-sat(dot(ns,V)),4.))+fl_*.012)*mix(.6,1.,lo_);}
  #else
  fo_*=1.+.85*smoothstep(.36,1.,fo_.g);  // 受光的沫面再提亮一截，凹处不动：白得起来，也更有体积
  fo_+=(hexB(vW,reflect(-V,Nf),.14)*LMP+fl_*.3)*.03;  // 沫面的微光；房间倒影在这里看不出，用受光代替，省一次采样
  #endif
  fsh=1.-.45*smoothstep(.03,.22,fth)*(1.-foam)*smoothstep(.3,.7,S.b);  // 厚沫边缘投在漆面上的影子
  }}
  #endif
  // 盖严的地方底下全不用算
  bool see=foam<.995;
  // ---- 遮罩
  float n=mix(g1.r,g2.r,.62);
  // 立面积灰薄，露出底下漆色；顶面厚
  float dcap=mix(1.,.30+.62*smoothstep(.10,.72,L.r),side);
  #if defined(GLASS)
  dcap*=.86;
  #elif defined(CHROME)
  dcap*=uKi>.5?1.:.72;
  #elif defined(LENS)
  dcap*=.72;
  #endif
  float dust=smoothstep(n*.72,n*.72+.30,S.r*1.03)*dcap;dust*=1.-L.a*.93;
  // 门上手写字：距离场贴图，槽底露漆、两侧堆灰脊
  #ifdef PAINT
  vec2 tq=vec2((uTxt.x-vR.z)/uTxt.z,(vR.y-uTxt.y)/uTxt.w);float tx=0.;if(vR.x>.5&&vNr.x>.4&&min(tq.x,tq.y)>0.&&max(tq.x,tq.y)<1.)tx=textureGrad(tTxt,tq,vec2(-ddx_.x,ddx_.y)/uTxt.zw,vec2(-ddy_.x,ddy_.y)/uTxt.zw).r;
  float cutT=smoothstep(.46,.60,tx+(g2.r-.5)*.10);float ridge=smoothstep(.10,.40,tx)*(1.-cutT);dust=mix(dust,min(1.,dust*1.25+.12),ridge*step(.02,dust));dust*=1.-cutT*.94;
  #else
  const float cutT=0.,ridge=0.;
  #endif
  #ifdef MUDDY
  vec2 mg;float mh,me,mgl=0.,mam=sat(L.g*1.06),mthin=smoothstep(.12,.50,L.r);mg=vec2(0.);mh=me=0.;dust=0.;bool md=S.r>.012;if(md)dust=mud(duv,side,S.r,mam,mthin,mg,mh,me);
  vec3 mgv=TU*mg.x+TV*mg.y,mc2=vec3(0.);float mw,mg2=0.;{vec3 an=abs(vNr);float m1=max(an.x,max(an.y,an.z)),m3=min(an.x,min(an.y,an.z));mw=.5*smoothstep(.55,1.,(an.x+an.y+an.z-m1-m3)/m1);}
  if(md&&mw>MW){vec2 s0=duv,s1=ddx_,s2=ddy_,gg;vec3 t0=tu,t1=tv;float hh,ee,l_=lo0;dom2();float dd=mud(duv,side,S.r,mam,mthin,gg,hh,ee);mc2=mudC(duv,hh,mam,S.a,mg2);mgv=mix(mgv,normalize(M*tu)*gg.x+normalize(M*tv)*gg.y,mw);dust=mix(dust,dd,mw);me=mix(me,ee,mw);duv=s0;ddx_=s1;ddy_=s2;tu=t0;tv=t1;lo0=l_;}
  dust*=1.-cutT*.94;
  #endif
  // 平面上的灰被雨点砸出一圈圈小坑，立面靠下溅满泥点；再从灰的厚薄求出坡度，冲掉一半时看得出断面
  #ifdef HI
  float pit=0.,rm_=0.,spk=0.;vec2 pN=vec2(0.);vec3 bG=vec3(0.);
  #if !defined(MUDDY)&&!defined(BARE)
  if(S.r>.02&&see){float w_=max(length(ddx_),length(ddy_)),kf=.05+.62*smoothstep(.42,.74,vn(duv*3.1)*.55+g1.r*.45),ks=sat(L.g*1.25-.12);vec2 q_=duv+(vec2(vn(duv*23.),vn(duv*23.+7.))-.5)*.005;
    vec4 p1=pox(q_*52.,2.3,mix(kf,ks*.80,side),w_*52.,side*.72),p2=pox(q_*121.+.37,6.1,mix(kf*.8,ks,side),w_*121.,side*.6);
    pit=max(p1.x,p2.x)*(1.-side);rm_=max(p1.y,p2.y*.8)*(1.-side);spk=max(p1.x,p2.x)*side*(1.-L.a)*(1.-cutT);pN=(p1.zw+p2.zw*.7)*mix(-.55,.9,side)*(1.-cutT);
    dust*=1.-.34*pit;dust=max(dust,spk*smoothstep(.06,.34,S.r)*.95);}
  {vec3 sx=dFdx(vWr),sy=dFdy(vWr),r1=cross(sy,N),r2=cross(N,sx);float dt=dot(sx,r1);bG=(dFdx(dust)*r1+dFdy(dust)*r2)*(sign(dt)/max(abs(dt),1e-10)*.0013);bG*=1./(1.+length(bG)*1.6);}
  #endif
  #endif
  // 冲洗后残留的油膜成片附着，边缘带竖向拖痕，其余地方已经干净
  float film=0.;if(S.g>.004&&see){float fpn=g1.g*.40+g2.r*.22+L.r*.20+textureLod(tGrime,duv*mix(vec2(1.7,1.7),vec2(3.1,.55),side)+vec2(.7,.2),lo0+1.).r*.34;
  film=S.g*smoothstep(.98-S.g*1.02,1.20-S.g*.98,fpn)*mix(.70,1.05,g1.g)*(1.-cutT*.55);}
  float wet=S.a;
  // ---- 水：水膜流动 + 水珠
  float cs=smoothstep(5.5,1.8,foot(2.7)),cs2=smoothstep(5.5,2.2,foot(.95))*(1.-cs);bool wt=wet>.04&&wet<.92&&see;vec3 bt=vec3(0.),b2=vec3(0.);if(wt){if(cs>0.)bt=tl(tBeads,2.7,vec2(0.)).rgb;if(cs2>0.)b2=tl(tBeads,.95,vec2(.31,.17)).rgb;}
  float hz=sat(film*.55+dust*.5+S.b*.55);float bead=smoothstep(.0,.10,wet*1.18-(1.-bt.b)*1.0-.08)*step(.02,bt.b)*(1.-smoothstep(.70,.92,wet));
  #if !defined(PAINT)&&!defined(GLASS)&&!defined(CHROME)&&!defined(LENS)
  bead*=.18;
  #elif defined(CHROME)
  if(uKi>.5)bead*=.18;
  #endif
  float bdB=smoothstep(.0,.10,wet*1.1-(1.-b2.b)*1.0-.05)*step(.02,b2.b)*(1.-smoothstep(.70,.92,wet));
  #if !defined(PAINT)&&!defined(GLASS)&&!defined(CHROME)&&!defined(LENS)
  bdB*=.18;
  #elif defined(CHROME)
  if(uKi>.5)bdB*=.18;
  #endif
  // 水膜：一个低频、低幅的波面（避免焦散状白纹），立面再叠几条往下跑的细股
  float flow=smoothstep(.66,.95,wet),fv=see?flow*smoothstep(.12,.05,S.b):0.;float cw=1.,cc=0.,rk=0.;vec2 wv=vec2(0.);
  if(fv>.002){vec2 wf=mix(vec2(3.1,2.3),vec2(5.2,1.5),side);vec3 w1=vnd(duv*wf+mix(vec2(uTime*.05,uTime*.11),vec2(0.,uTime*.55),side));wv=w1.xy*wf*mix(.0010,.0024,side);
  float cx=duv.x*11.,ci=floor(cx);vec2 cr=h22(vec2(ci,3.7));cc=fract(cx)-.5-(cr.x-.5)*.45-(vn(vec2(duv.y*4.3+cr.y*30.,ci))-.5)*.34;cw=.05+.07*cr.y;
  float rp=smoothstep(.46,.66,vn(vec2(duv.y*1.25+uTime*(.55+.6*cr.x),ci*7.3)));rk=smoothstep(cw,cw*.72,abs(cc))*rp*fv*side*smoothstep(.012,.004,length(ddx_)+length(ddy_));}
  vec2 wn=((bt.rg*2.-1.)*bead*1.15*cs+(b2.rg*2.-1.)*bdB*.95*cs2)*(1.-rk)+wv*fv+vec2(cc/cw*(.42*smoothstep(.0042,.0012,length(ddx_)+length(ddy_)))*rk,0.);  // 细股远看只有一两个像素宽，弧度收小，不然反光成一串白点
  #ifdef CHROME
  wn*=.4;  // 镀铬是整面镜子，水珠的法线照搬过来只会满屏黑白噪点
  #endif
  vec3 Nc=normalize(N+(TU*wn.x+TV*wn.y));float bq=smoothstep(.06,.5,wet)*(1.-flow)*(1.-foam);
  float ndv=sat(dot(N,V));vec3 R=reflect(-V,Nc);float fr=pow(1.-sat(dot(Nc,V)),5.);hxD=length(fwidth(R));
  float so=sat(pow(ndv+ao,1.6)-1.+ao);vec3 E=vec3(0.);if(see)E=irr(vW,N)*ao;vec3 cB=vec3(0.);float cM=1.,aT=1.;
  #ifdef LIN
  {float lk=lining(camP);if(lk>0.){if(!see)E=irr(vW,N)*ao;LAY(vec3(.0125,.0125,.013)*(.55+.9*g1.r)*(E*.45+.05*uLamp),lk)}}
  #endif
  if(uSweep.y>0.){  // 庆祝：一圈灯框从车头滑到车尾，车身映出它流过去的亮线；漫射只跟着微微一亮
    vec3 ha=(vec3(5.,3.55,7.2)-vW)/R,hb=(vec3(-5.,0.,-6.4)-vW)/R,hm=max(ha,hb),hp=vW+R*min(min(hm.x,hm.y),hm.z);
    float hd=hp.z-uSweep.x,hw=.13+min(.6,hxD*2.2)+hz*.8,hl=(exp(-hd*hd/(hw*hw))*.13/hw+.10*exp(-max(0.,hd)*1.5)*step(0.,hd))*smoothstep(.15,.9,hp.y),hc=(1.-S.r)*(1.-S.b),dz=(vW.z-uSweep.x*.5)*1.1;
    #if defined(PAINT)||defined(GLASS)||defined(LENS)||defined(LAMPGLASS)
    float hf=.05+.95*fr;
    #elif defined(CHROME)
    float hf=.62;
    #elif defined(LAMPS)
    float hf=.25;
    #else
    float hf=.015+.12*fr;
    #endif
    cB+=cM*vec3(1.,.97,.91)*(hl*hf*26.*uSweep.y*hc);cM*=1.+.30/(1.+dz*dz)*uSweep.y*hc;}
  {float hq=hint(S,vWr,1.);
  #ifdef MUDDY
  cB+=cM*vec3(.045,.045,.042)*hq;cM*=1.+1.1*hq;
  #else
  cB+=cM*vec3(.046,.050,.055)*hq;cM*=1.+.8*hq;
  #endif
  }cM*=handSh(vW);
  // 水枪底下的流水：立面上拉着白沫成片往下跑，平面上向四周推开
  if(uJet.w>.01){vec3 jd=vW-uJet.xyz;vec2 jp=vec2(dot(jd,TU),dot(jd,TV));float jn=1.-smoothstep(.10,.22,abs(dot(jd,Nc))),T=uTime,W=uJetT.w,jf=0.;
    if(jn>0.){if(side>.5){float d=-jp.y,wb=vn(vec2(jp.x*9.,T*1.3))-.5,x=jp.x+(vn(vec2(d*7.-T*3.,jp.x*4.))-.5)*.05*min(1.,d*6.);float mk=smoothstep(W*1.05,W*.55,abs(x)+wb*.10+max(0.,d-.12)*.12)*smoothstep(-W*.30,W*.12,d)*smoothstep(.95+wb*.5,.10,d);
      float s=vn(vec2(x*46.,d*4.2-T*6.5))*.45+vn(vec2(x*105.+3.,d*11.-T*12.))*.35+vn(vec2(x*210.,d*31.-T*21.))*.20;jf=mk*smoothstep(.40,.78,s+.30*exp(-max(0.,d)*9.)-.10*min(1.,d*1.6));}
      else{float r=length(jp)+1e-4,g0=T*4.3,g1=g0+.5,h0=fract(g0),z0=mix(1.6,.68,h0),z1=mix(1.6,.68,fract(g1));vec2 o0=h22(vec2(floor(g0),5.))*30.,o1=h22(vec2(floor(g1),8.))*30.;float s=mix(vn(jp*56.*z0+o0)*.5+vn(jp*130.*z0+o0)*.5,vn(jp*56.*z1+o1)*.5+vn(jp*130.*z1+o1)*.5,abs(h0*2.-1.));jf=smoothstep(W*1.8,W*.3,r+(vn(jp*8.+T)-.5)*.16)*smoothstep(.42,.80,s+.22*exp(-r*7.));}
      jf*=jn*uJet.w;LAY(vec3(.86,.90,.94)*uJetT.rgb*(irr(vW,Nc)*.62+.05),jf*.62)aT*=1.-jf*.6;}}
  // 水珠自带高光与边缘暗圈
  if(wt)cB+=cM*(max(bead*cs,bdB*cs2*.8)*pow(sat(dot(reflect(-V,Nc),normalize(vec3(.25,.9,.35)))),40.)*1.1*(1.-foam)*uLamp);
  LAY(fo_,foam)cM*=fsh;aT*=1.-foam;
  // 槽边灰脊的明暗
  cM*=1.+ridge*dust*.22;
  // 泥水：立面上成股往下淌，平面上漫开；厚的地方不透明，薄处能透出底下的漆
  #ifdef MUDDY
  if(slur>.015){float T=uTime,fp=length(ddx_)+length(ddy_),hf=smoothstep(.012,.003,fp);vec2 sp=side>.5?vec2(duv.x+(vn(vec2(duv.x*7.,duv.y*3.1+T*.5))-.5)*.035,duv.y):duv;
    float s1,s2,s3;if(side>.5){s1=vn(vec2(sp.x*17.,sp.y*1.5+T*1.05));s2=vn(vec2(sp.x*44.+3.,sp.y*3.6+T*2.7));s3=vn(vec2(sp.x*118.,sp.y*10.+T*8.));}else{s1=vn(sp*9.+T*.45);s2=vn(sp*23.-T*.8);s3=vn(sp*61.+T*1.7);}
    float s=s1*.50+s2*.34+mix(.5,s3,hf)*.16,th=slur*.86+(s-.62)*1.75,cv=smoothstep(.0,.20,th),thk=smoothstep(.06,.72,th);
    float g_=(vn(vec2(sp.x*44.+3.35,sp.y*3.6+T*2.7))-s2)*2.2+(vn(vec2(sp.x*17.+.3,sp.y*1.5+T*1.05))-s1)*2.0;vec3 sn=normalize(Nc-TU*g_*.75*hf*step(.5,side)+TV*(s3-.5)*.34*hf+TU*(s2-.5)*.4*step(side,.5)),sR=reflect(-V,sn);float sf=.055+.60*pow(1.-sat(dot(sn,V)),5.);
    vec3 sc=mix(vec3(.165,.117,.075),vec3(.088,.060,.038),thk)*(.62+.80*s2)*(.80+.4*s3);vec3 sl_=sc*irr(vW,sn)*ao+(envR(vW,sR,.16)+hexL6(vW,sR,.05)*LMP*.6)*sf*so;
    float al=cv*mix(.42,.92,thk);LAY(sl_,al)aT*=1.-al;}
  #endif
  // ---- 浮灰层：浅灰积尘 -> 泥褐，叠加中尺度深浅斑与干水渍圈
  if(see&&(dust>.002
  #ifdef MUDDY
  ||me>.002
  #endif
  )){vec3 g0=tl(tGrime,.36,vec2(.21,.63)).rgb;vec3 dc=mix(vec3(.47,.44,.385),vec3(.185,.140,.095),sat(L.g*1.05+(g0.g-.5)*.75));
  #if defined(HI)&&!defined(MUDDY)
  dc*=.73+.20*g1.r+.10*(g2.r-.3)+.44*(g0.r-.42);
  #else
  dc*=.62+.38*g1.r+.34*(g2.r-.3)+.42*(g0.r-.42);
  #endif
  dc*=1.+.30*(g1.b*.7+g2.b*.5)*(1.-L.g)-.22*g0.b;
  #if defined(HI)&&!defined(MUDDY)
  {float g3=tl(tGrime,17.,vec2(.31,.87)).g;dc*=vec3(.87,.855,.83)*(.88+.24*g3)*(1.-.30*pit+.30*rm_);dc=mix(dc,mix(vec3(.128,.092,.060),vec3(.070,.047,.030),g3)*(.75+.5*g2.r),spk*.86);}
  #endif
  dc=mix(dc,vec3(.085,.105,.040),sat(L.b*1.3)*.85);
  dc=mix(dc,dc*vec3(.36,.33,.30),wet*.95);vec3 dn=normalize(N+(TU*(g2.r-.5)+TV*(g2.g-.5))*.35);
  #if defined(HI)&&!defined(MUDDY)
  dn=normalize(N+(TU*(g2.r-.5+pN.x)+TV*(g2.g-.5+pN.y))*mix(.12,1.,step(.001,abs(pN.x)+abs(pN.y)))-bG*smoothstep(.02,.30,dust)*smoothstep(.98,.70,dust));
  #endif
  #ifdef MUDDY
  dc=mudC(duv,mh,mam,wet,mgl);if(mw>MW){dc=mix(dc,mc2,mw);mgl=mix(mgl,mg2,mw);}dn=normalize(N-mgv);
  #endif
  float edge=dust*(1.-dust)*4.;vec3 dl=dc*irr(vW,dn)*ao*(1.-edge*.28);
  dl+=(envR(vW,R,.35)+hexB(vW,R,.12)*LMP)*(.02+.25*fr)*wet*so;
  #ifdef MUDDY
  {vec3 dm=normalize(N+(dn-N)*.45);vec3 Rm=reflect(-V,dm);float Fm=.045+.40*pow(1.-sat(dot(dm,V)),5.);dl=dc*irr(vW,dn)*ao*max(.18,.72+1.15*dot(dn-N,vec3(.32,.80,.38)))+(envR(vW,Rm,.24)+hexL5(vW,Rm,.075)*LMP*.55)*Fm*mgl*so;}
  #else
  // 掠射角绒感
  #ifdef HI
  dl*=1.+.62*pow(1.-ndv,3.)*(1.-wet);
  #else
  dl*=1.+.35*pow(1.-ndv,3.)*(1.-wet);
  #endif
  #endif
  LAY(dl,dust)aT*=1.-dust;
  #ifdef MUDDY
  cM*=1.-.62*me*(1.-cutT);
  #endif
  }
  // ---- 油膜/水痕：灰褐色半透明膜，带干涸水渍圈
  float spot=max(g1.b*.8,g2.b*.55)*S.g*(.35+.65*step(.001,film));
  if(S.g>.004&&see){vec3 fc=mix(vec3(.20,.185,.155),vec3(.125,.105,.080),L.g);float fa=sat(film*.60+spot*.22)*(1.-.45*wet);
  #if defined(GLASS)||defined(LENS)
  fa*=.62;
  #endif
  LAY(fc*E*mix(1.,.55,wet)+envR(vW,R,.5)*.02*so,fa)aT*=1.-fa;}
  // ---- 底材。清晰的灯阵倒影每种料子只算一次，放在最末：hb 糊几分  hk 亮几分
  vec3 c=vec3(0.),hk=vec3(0.);float a=1.,hb=0.;
  hxP=length(fwidth(vWr));hxN=length(fwidth(vN));
  #ifdef CHROME
  float gf_=abs(dot(normalize(cross(dFdx(vW),dFdy(vW))),uMn.xyz));
  #endif
  #if defined(PAINT)||defined(CHROME)||defined(GLASS)||defined(LENS)
  {vec3 n0=normalize(vN),r0=reflect(-V,n0);hxX=reflect(-V,normalize(n0+dFdx(n0)))-r0;hxY=reflect(-V,normalize(n0+dFdy(n0)))-r0;}
  #endif
  #ifdef PAINT
  vec2 fp=vW.xz-R.xz*vW.y/min(R.y,-.02),fu_=vec2((fp.x+5.)/10.,(7.2-fp.y)/13.6),fx_=dFdx(fu_),fy_=dFdy(fu_);  // 立面映出的那一点地面
  #endif
  if((1.-dust)*(1.-foam)>.012){  // 被厚泥或厚沫盖严的地方不用算
  #if defined(PAINT)
    float wg=max(wet*.8,uWax*.35);
    vec3 pc=uKi>.5?uPB:uPA;float met=uKi>.5?.92:.72;
    vec3 fN=N;float fk=0.;
    #ifdef FLAKE
    {float fp=max(length(ddx_),length(ddy_));if(fp<.95/460.){float fs=460.*exp2(clamp(floor(log2(.40/max(fp*460.,1e-4))),0.,4.));vec2 q=duv*fs;vec2 id=floor(q);vec2 r=h22(id)-.5;float vis=smoothstep(.95,.45,fp*460.)*smoothstep(.46,.20,length(fract(q)-.5-r.yx*.25));fN=normalize(N+(TU*r.x+TV*r.y)*.55);float fb=h21(id+7.);if(vis*fb>.01)fk=hexL1(vW,reflect(-V,fN),.05)*vis*fb*fb*.8;}}
    #endif
    vec3 Rn=reflect(-V,N);
    vec3 spec=pc*(envR(vW,Rn,uKi>.5?.30:.38)*1.15+(uKi>.5?hexL2(vW,Rn,.050)*.34:hexB(vW,Rn,.17)*.80)*LMP);
    float vs=smoothstep(uVs.x,uVs.y,vW.y);  // 顶灯照立面：靠上的亮，靠下的暗
    c=(pc*E*(1.-met*.75)+spec*so*met)*mix(mix(.66,1.36,vs),1.,smoothstep(.30,.75,abs(N.y)))+pc*fk*LMP*.22*so+(pc+.012)*E*jm*1.6;
    float F=.045+.955*fr;float bl=.006+hz*.16+flow*.003+bq*(.010+.030*(1.-cs)+.05*max(bead*cs,bdB*cs2));
    float ck=F*so*(1.-film*.62)*(1.+wg*.25)*(1.-.55*sat(S.b*1.6));
    // 立面映出地面和排水沟
    if(R.y<0.){vec3 FL=unlog(textureGrad(tFl,fu_,fx_,fy_).rgb);float ax_=abs(abs(fp.x)-1.55),in_=step(abs(fp.y-.2),4.6),fw_=max(.012,length(abs(fx_)+abs(fy_))*11.8),fa_=mix(1.,mix(1.7,.22,smoothstep(.098+fw_,.098-fw_,ax_)),smoothstep(.112+fw_,.112-fw_,ax_)*in_);fa_*=.75+.5*textureGrad(tGrime,fp*.31,fx_*vec2(3.1,-4.216),fy_*vec2(3.1,-4.216)).g;ck*=mix(1.,clamp(dot(FL,vec3(.34))*2.6,0.,2.2)*fa_,smoothstep(0.,-.05,R.y));}
    c=c*(1.-F)+envM(vW,R,.45,sat(hz*1.5+jm*.8))*ck;hb=bl+jm*.2;hk=vec3(ck*(1.-.94*jm));  // 门框里头顶是车顶，照不到蜂巢灯
  #elif defined(CHROME)
    if(uKi>.5){c=envS(vW,R,.0)*.78;hb=.004;hk=vec3(.78);  // 后视镜片
      // 平的那一面用另画的倒影，边上的倒角照旧。沿反射线走到墙上，再看那一点落在倒影图的哪里
      if(uMn.w>0.){vec3 mq=vW-uMc.xyz,mR=reflect(-V,normalize(uMn.xyz+mq*.75+(Nc-N))),mb=max((vec3(5.,3.55,7.2)-vW)/mR,(vec3(-5.,0.,-6.4)-vW)/mR);vec4 mp=uMv*vec4(vW+mR*min(min(mb.x,mb.y),mb.z),1.);
      float mk=uMn.w*smoothstep(.80,.95,gf_);c=mix(c,unlog(textureLod(tMir,mp.xy/mp.w*.5+.5,uMc.w).rgb)*mix(.25,1.,uLamp)*.82,mk);hk*=1.-mk;}}
    else{vec3 f0=vec3(.80,.81,.83);hb=.004+hz*.14+bq*(.012+.030*(1.-cs)+.05*max(bead*cs,bdB*cs2));hk=mix(f0,vec3(1.),fr)*so*(1.-film*.55);c=envM(vW,R,.4,sat(hz*1.6+bq*.35))*hk;
    // 机盖中脊是拉丝不锈钢：镜面会把灯阵切成黑白断点
    float sp_=smoothstep(.040,.022,abs(vW.x))*smoothstep(.70,.88,N.y);if(sp_>0.){vec3 bs=vec3(.80,.81,.83)*so*(1.-film*.55);c=mix(c,envR(vW,R,.30)*1.35*bs,sp_);hk=mix(hk,bs*.46,sp_);hb=mix(hb,.085,sp_);}
    // 排气管口的内壁：反射线射进管子深处，是黑的
    float pi_=mix(1.,.012,smoothstep(.72,.62,vR.y)*smoothstep(-.02,.24,-dot(R.xz,normalize(vR.xz*vec2(2.2,1.)))));c*=pi_;hk*=pi_;}
  #elif defined(GLASS)
    float F=.045+.955*fr;c=envM(vW,R,.4,sat(hz*1.5))*F*(1.-film*.5);hb=.003+hz*.13+bq*(.010+.026*(1.-cs)+.05*max(bead*cs,bdB*cs2));hk=vec3(F*(1.-film*.5));
    a=uGA;c+=vec3(.008,.010,.011)*(1.-F)*a;
  #elif defined(LENS)
    // 透明灯罩：罩内反射碗、灯条是独立几何
    float F=.05+.95*fr;c=envM(vW,R,.4,sat(hz*1.5))*F*so;hb=.004+hz*.12+bq*.02;hk=vec3(F*so);
    if(uKi>.5){if(!gl_FrontFacing)discard;/* 灯罩是有厚度的壳，里外两层都叠上去会把灯带压没 */a=.45;c+=vec3(.045,.0008,.0006)*E+vec3(.02,.0003,.0002)*uDrl;}else{a=.10;c+=vec3(.010,.011,.012)*E;}
  #elif defined(LAMPS)
    // 0 灯碗  1 日行灯条  2 尾灯灯条
    hb=uKi<.5?.02:uKi<1.5?.06:.01;
    if(uKi<.5){hk=vec3(.62,.63,.65)*(.35+.65*so);c=(envS(vW,R,1.5)*.6+envR(vW,R,.12)*.5)*hk+vec3(4.2,4.7,5.6)*uDrl*.10*pow(ndv,3.);}
    else if(uKi<1.5){hk=vec3(.05+.6*fr);c=vec3(.42,.43,.45)*E*.8+envR(vW,R,.3)*hk+vec3(4.6,5.1,6.)*uDrl;}
    else{hk=vec3(.05+.95*fr);c=vec3(.06,.0013,.0010)*E+vec3(2.4,.018,.009)*uDrl*mix(.02,.70+.45*ndv,step(.1,vU.x))+envS(vW,R,1.)*hk;}
  #elif defined(LAMPGLASS)
    float F=.06+.94*fr;hb=.004;hk=vec3(F);c=envS(vW,R,0.)*F+vec3(1.2,1.35,1.6)*uDrl*pow(ndv,4.);a=.16;
  #else
    bool hg_=uKi>.5&&uKi<1.5;float jg=uJp>.5?0.:jm;vec3 pc=hg_?mix(vec3(.012),vec3(.100),jg):mix(vec3(.026,.026,.027),vec3(.135,.137,.142),jm);float ro=hg_?mix(.12,.35,jg):.55,sp=hg_?1.:uKi>1.5?.22:.7;vec3 f0=vec3(.04);
    if(uKi>1.5){float mt=vQ.y;pc=mix(pc*(1.-.6*mt),vec3(.56,.55,.50),vQ.z);ro=mix(ro,.34,max(mt,vQ.z*.5));sp=mix(sp,1.,mt);f0=mix(f0,vec3(.46,.465,.48),mt);}  // 锁扣板、铰链座、螺栓是金属，胎压标签是浅色
    hb=ro*.4+hz*.1;hk=(f0+.9*fr)*sp*so*(1.-film*.6);c=pc*E+envR(vW,R,ro+hz*.3)*hk+vec3(.050,.050,.052)*(1.-ao)*(.5-.4*N.y)*(.6+.6*g1.r)*.20*uLamp;
    // 剪刀门掀起来时门的内壳、门框整片朝着镜头：和车身喷的是同一道漆
    // 越往里越暗；离外皮十来厘米处绕一圈黑色密封条
    if(!hg_&&uJp*jm>.01){float F=.045+.955*fr,dx=uDr1.x-abs(vR.x),dp=mix(1.,.34,smoothstep(.03,.30,dx)),wd=abs(dXr.x)+abs(dYr.x),sl=smoothstep(.013+wd,.009,abs(dx-.115));vec3 jc=(uPA*(E*1.10+envR(vW,R,.30)*.55)+.006*E)*dp+(envM(vW,R,.30,.25)+hexL2(vW,R,.03)*LMP*.10)*F*mix(1.,dp,.6);jc=mix(jc,vec3(.012)*E*dp+envR(vW,R,.5)*.03,sl);c=mix(c,jc,jm);hk*=1.-jm;}
  #endif
  // 灯阵只在头顶：反射线朝下的不用数
  if(R.y>.02)
  #if defined(PAINT)||defined(CHROME)||defined(GLASS)||defined(LENS)
  c+=hk*(hexA1(vW,R,hb)*LMP);
  #else
  c+=hk*(hexL1(vW,R,hb)*LMP);
  #endif
  }
  o=outc(cB+cM*c,1.);a=1.-(1.-a)*aT;
  #ifdef LENS
  o=vec4(o.rgb*bw,a*bw);
  #elif defined(GLASS)||defined(LAMPGLASS)
  o.a=a;
  #endif
}`;

// 材质分类 [宏, uKi]。只差几个常数的合用一份着色器，用 uKi 区分：每多一份，头一次打开就要多编、多配一套
export const CLS = {
  paintA: [{ PAINT: 1, FLAKE: 1, LIN: 1 }, 0], paintB: [{ PAINT: 1, FLAKE: 1, LIN: 1 }, 1], chrome: [{ CHROME: 1 }, 0], mirror: [{ CHROME: 1 }, 1], glass: [{ GLASS: 1, TWO: 1 }, 0], matte: [{ TWO: 1, LIN: 1 }, 0], gloss: [{ TWO: 1, LIN: 1 }, 1], liner: [{ TWO: 1, LIN: 1 }, 2],
  lens: [{ LENS: 1, TWO: 1 }, 0], lensred: [{ LENS: 1, TWO: 1 }, 1], lampin: [{ LAMPS: 1, BARE: 1, TWO: 1 }, 0], drl: [{ LAMPS: 1, BARE: 1, TWO: 1 }, 1], lampred: [{ LAMPS: 1, BARE: 1, TWO: 1 }, 2], lampglass: [{ LAMPGLASS: 1, BARE: 1, TWO: 1 }, 0],
  rubber: [{ RUBBER: 1, WHL: 1 }, 0], rim: [{ RIM: 1, WHL: 1 }, 0], caliper: [{ DISC: 1, WHL: 1 }, 0], brake: [{ DISC: 1, WHL: 1 }, 1],
};
const NODIRT = new Set(['lampred', 'lampin', 'drl', 'lampglass', 'liner']); export const dirty = (m) => !NODIRT.has(m.mat);
const BLEND = { transparent: true, blending: CustomBlending, blendEquation: AddEquation, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor };
export function makeMat(frag, defines, uniforms, m, extra = {}) {
  const seam = m.geo?.attributes.aE ? 1 : 0; if (defines.SKIN) defines = { ...defines, SEAM: 1 }; // 有没有缝线只差一个参数，皮面共用一份着色器
  return new ShaderMaterial({ glslVersion: GLSL3, vertexShader: VERT, fragmentShader: frag.replace('mat3(modelMatrix_)', 'mat3(vM0,vM1,vM2)').replace('out vec4 o;', 'out vec4 o;uniform vec3 vM0,vM1,vM2;'), defines,
    uniforms: { uTile: { value: new Vector3(0, 0, 1) }, uSeam: { value: seam }, ...uniforms, uOrg: { value: new Vector3(...m.org) }, uScl: { value: m.scl }, vM0: { value: new Vector3(1, 0, 0) }, vM1: { value: new Vector3(0, 1, 0) }, vM2: { value: new Vector3(0, 0, 1) } }, ...extra });
}
export function bindRot(mesh) {   // 门开合时细节切线随门旋转
  mesh.onBeforeRender = () => { const e = mesh.matrixWorld.elements, u = mesh.material.uniforms; u.vM0.value.set(e[0], e[1], e[2]); u.vM1.value.set(e[4], e[5], e[6]); u.vM2.value.set(e[8], e[9], e[10]); mesh.material.uniformsNeedUpdate = true; };
}
// 轮子模板 -> 车身坐标。右侧绕竖轴转 180 度；卡钳按前后轮翻到刹车盘内侧
export function wheelMatrix(w, caliper) {
  const s = Math.sign(w.c[0]), m = new Matrix4().makeRotationY(s > 0 ? 0 : Math.PI).scale(new Vector3(w.kw, w.k, w.k)).setPosition(...w.c); if (caliper && (s > 0) !== (w.c[2] > 0)) m.multiply(new Matrix4().makeRotationX(Math.PI)); return m;
}
// 左前门与箱盖各自的包围盒（关着时的车身坐标）：着色器据此找到门腔和箱口
function edges(M) {
  const o = {}; for (const [k, g] of [['D', 'doorFL'], ['T', 'trunk']]) { const a = new Vector3(9, 9, 9), b = new Vector3(-9, -9, -9); for (const m of M) if (m.group === g) { a.min(new Vector3(...m.lo)); b.max(new Vector3(...m.hi)); } o[`u${k}r0`] = { value: a }; o[`u${k}r1`] = { value: b }; } return o;
}
const carM = (U, mud, mat, uniforms, m) => { const [q, k] = CLS[mat] || CLS.matte, d = { ...U.defines, ...(mud ? { MUDDY: 1 } : {}), ...(q.WHL || q.BARE ? {} : { MAC: 1 }), ...q }, tr = d.GLASS || d.LENS || d.LAMPGLASS; return makeMat(q.WHL ? FRAGW : FRAG, d, { ...uniforms, uKi: { value: k } }, m, { side: d.TWO ? DoubleSide : FrontSide, ...(tr ? { ...BLEND, depthWrite: !!d.GLASS } : {}) }); };
// 只写深度：开着抗锯齿时，被挡住的面显卡照样逐点算颜色。漆面和黑件叠得最多，先把深度铺好，背后的就直接跳过。往后让一丝，正式画的时候才压得过它
const zM = (m, both) => { const q = new ShaderMaterial({ glslVersion: GLSL3, vertexShader: 'uniform vec3 uOrg;uniform float uScl;void main(){vec4 w=modelMatrix*vec4(uOrg+position*uScl,1.);gl_Position=projectionMatrix*viewMatrix*w;}', fragmentShader: 'precision mediump float;out vec4 o;void main(){o=vec4(0.);}', uniforms: { uOrg: { value: new Vector3(...m.org) }, uScl: { value: m.scl } }, colorWrite: false, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 2 }); q.both = both; return q; };
// 供提前编译：一款车会用到的全部车身材质
export const carSeed = (U, mud, wheel) => (wheel ? ['rubber', 'rim', 'brake'] : ['paintA', 'chrome', 'glass', 'matte', 'lens', 'lampin', 'lampglass']).map((k) => carM(U, mud, k, {}, { org: [0, 0, 0], scl: 1 })).concat(U.z && !wheel ? [zM({ org: [0, 0, 0], scl: 1 }, false)] : []);
export class Car {
  constructor(pk, U) {
    this.group = new Group(); this.parts = {}; this.mats = []; this.hinge = pk.h.hinge; const c = pk.cfg, t = pk.h.tyre, b = pk.h.cabin, cz = { value: new Vector2(-b.rear_y, -b.firewall_y) };
    this.u = { uPA: { value: new Vector3(...c.paints[0].a) }, uPB: { value: new Vector3(...c.paints[0].b) }, uGA: { value: 1 }, uWax: { value: 0 }, uDrl: { value: 0 }, uIron: { value: 0 }, uScr: { value: 0 }, uOil: { value: 0 }, uPol: { value: 0 }, uSlur: { value: 0 }, uOpn: { value: new Vector2() }, uJp: { value: c.jamb || 0 }, uVs: { value: new Vector2(Math.min(b.sill.z, b.belt_z - 0.58), b.belt_z) }, ...edges(pk.geo.meshes), tFl: { value: pk.tFloor }, uRim: { value: new Vector4(...c.rim) }, uCal: { value: new Vector3(...c.cal) }, uTxt: { value: new Vector4(...c.txt) }, tTxt: { value: U.txt }, ...(pk.tMud ? { tMud: { value: pk.tMud } } : {}) };
    for (const g of ['body', 'doorFL', 'doorRL', 'trunk']) { const q = this.parts[g] = new Group(); this.group.add(q); }
    const add = (m, tex, par, extra = {}, tile) => { const mat = carM(U, c.grime === 'mud', m.mat, { ...U.shared, ...this.u, ...tex, ...extra, ...(CLS[m.mat] && CLS[m.mat][0].CHROME ? wingU() : {}) }, m), d = mat.defines, tr = mat.transparent; if (tile) mat.uniforms.uTile.value.set(...tile);
      const q = new Mesh(m.geo, mat); q.name = m.name; bindRot(q); if (tr) q.renderOrder = d.LAMPGLASS ? 4 : d.LENS ? 6 : 5; par.add(q); this.mats.push(mat); if (U.z && d.LIN) { const z = new Mesh(m.geo, zM(m, !!d.TWO)); z.renderOrder = -1; par.add(z); if (d.TWO) q.renderOrder = 0.5; } return q; };
    const mg = pk.geo.meshes.find((m) => m.name === 'body__mirror'), mb = mg && -mg.hi[0] < b.x_in + 0.09 ? new Vector4(mg.lo[1] - 0.01, mg.hi[1] + 0.01, mg.lo[2] - 0.005, mg.hi[2] + 0.13) : new Vector4(9, 9, 9, 9);  // 只有轿车的镜壳贴得这么近
    const tx = { tS: pk.sim.state, tL: { value: pk.sim.look.texture }, tAO: { value: pk.tAO } }; for (const m of pk.geo.meshes) add(m, tx, this.parts[m.group], { uCz: cz, tMac: { value: pk.mac.t }, uMac0: { value: pk.mac.o }, uMac1: { value: pk.mac.s }, uMb: { value: mb }, uCb: { value: new Vector4(b.x_in, b.floor_z, b.roof_in_z, { body: 1, doorRL: 2 }[m.group] || 0) } });
    const wt = { tS: pk.wsim.state, tL: { value: pk.wsim.look.texture }, tAO: { value: pk.tWAO }, tTyre: { value: pk.tTyre }, tTread: { value: pk.tTread }, uTy: { value: new Vector4(t.r_bead, t.r_shoulder, t.tread_width, t.tread_repeat) } };
    this.wheels = pk.h.wheels.map((w, i) => pk.wgeo.meshes.filter((m) => m.geo).map((m) => { const q = add(m, wt, this.parts.body, {}, pk.tiles[i]); q.matrixAutoUpdate = false; q.matrix.copy(wheelMatrix(w, m.mat === 'caliper')); return q; }));
    this.open = { doorFL: 0, trunk: 0 }; this.paints = c.paints; this.cal = c.cal;
  }
  // 人在车里往外看时玻璃不占深度：景深才知道后头是远处的车间，不会在玻璃边上切出一块清楚的背景
  through(on) { if (on === this.thru) return; this.thru = on; for (const m of this.mats) if (m.defines.GLASS) m.depthWrite = !on; }
  paint(i) { const p = this.paints[i % this.paints.length]; { this.u.uPA.value.set(...p.a); this.u.uPB.value.set(...p.b); const c = p.cal || this.cal; if (c) this.u.uCal.value.set(...c); } }
  setOpen(name, t) {
    const h = this.hinge[name], g = this.parts[name]; if (!h) return; this.open[name] = t; if (name === 'doorFL') this.u.uOpn.value.x = t; else if (name === 'trunk') this.u.uOpn.value.y = t; g.quaternion.setFromAxisAngle(new Vector3(...h.axis).normalize(), t * h.deg * Math.PI / 180); g.position.set(...h.o).sub(new Vector3(...h.o).applyQuaternion(g.quaternion)); g.updateMatrixWorld(true);
  }
  dispose() { this.group.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); o.material.dispose(); } }); this.group.removeFromParent(); }
}
