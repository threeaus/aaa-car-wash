import { FrontSide, Mesh, Vector2, Vector3, Vector4 } from 'three';
import { COMMON, ENV, LAMP, BBL } from '../core/glsl.js';
import { DIRT_LIB, bindRot, carSeed, makeMat } from '../core/car.js';
import { CARS } from '../core/cars.js';
import { BVH } from '../core/bvh.js';
import { DirtSim, patchSeed, Probe } from '../core/dirt.js';
import { RICH, loadBin, loadTex, parseGeo, parsePoints, utf8 } from '../core/assets.js';
import { soften } from '../core/round.js';
import { home } from '../core/depot.js';
import { TURNED } from './turned.js';
import { buildEnv, ENVD } from '../core/world.js';
import { bitGeo, bitSeed } from '../core/debris.js';
import { dot, isRipe, raise, tri } from '../core/seed.js';
import { toolBit, toolSeed } from '../core/tools.js';
import { GROUP } from '../core/pack.js';
import { Props, propSeed } from './props.js';
import { SPLAT, Splats } from './splat.js';
import { dropBits, fetchBits } from './bits.js';

const FRAG = /* glsl */`
precision highp float;precision highp sampler2D;
${COMMON}${ENV}${DIRT_LIB}
uniform sampler2D tLit,tDir,tLea,tWal,tCar,tCarH,tUI;uniform float uStar,uPow,uGloss,uStn,uMirY,uRoof,uSeam,uShell,uThin,uLb;uniform vec2 uSill;uniform vec3 uSpk[2],uUi,uLA,uTA,uLB,uTB,uPipe,uHead,uCarp,uSue;
const float LMP=${LAMP};
// 车机与按键背光的主题色跟着饰条换
// 红色自发光一超过 1 就被色调映射冲成粉的，按“有多红”压一压
float redk(vec3 u){float k=max(u.r,max(u.g,u.b));return smoothstep(.45,.85,(u.r-max(u.g,u.b))/max(k,.02));}
vec3 ui(vec2 q){vec3 u=TX(tUI,q).rgb;if(uUi.x>0.)u=mix(u,uUi*u.g,smoothstep(.12,.40,min(u.r,u.g)-u.b)*smoothstep(-.02,.05,u.g-u.r));return u;}
uniform highp int uMt,uGm;uniform bool uSd;uniform vec2 uFk;uniform vec3 uGc,uD0,uD1;  // uGm 脏法：0 烟灰 1 泥浆 2 油污；uSd 轿车；污渍色、灰的浅深两色
#ifdef SKIN
in vec2 vE;
// 标量场在曲面上的世界空间梯度
vec3 sgr(vec3 X,vec3 Y,vec3 N,float f){vec3 a=cross(Y,N),b=cross(N,X);float d=dot(X,a);return abs(d)<1e-14?vec3(0.):(a*DX(f)+b*DY(f))/d;}
float cl(float x,float m){return clamp(x,-m,m);}
const float SP_=.0068;
// 车线：x=沿缝(m) r=离针脚行(m)；返回遮罩，n=横向圆柱法线分量
float thr(float x,float r,float px,out float n){float a=abs(fract(x/SP_)-.5)*SP_;float d=length(vec2(max(a-.0020,0.),r)),w=.00062,b=max(px*.6,.00012);n=clamp(r/w,-1.,1.);return smoothstep(w+b,w-b,d)*min(1.,w*2.2/max(px,1e-5));}
// 分缝（压槽+双针明线）与菱格绗缝：一次求出法线扰动、遮蔽与线脚
void sew(vec3 P,inout vec3 N,out float occ,out float th,out vec3 thN){
  vec3 X=DX(P),Y=DY(P);float px=.7*max(length(X),length(Y));occ=1.;th=0.;thN=N;vec3 g=vec3(0.);vec3 N0=N,Q0=sgr(X,Y,N0,vQ.x),Q1=sgr(X,Y,N0,vQ.y);
  for(int k=0;k<2;k++){
    float d=abs(k==0?vE.x:vE.y),s=k==0?vQ.y:vQ.x;if(d>.03)continue;
    vec3 G=sgr(X,Y,N0,d);float gl=length(G);G/=max(gl,.35);vec3 Gs=k==0?Q1:Q0;
    // 缝绕过前沿就拐了弯，原来那个方向不走了，针脚会连成一条实线：换另一个方向数针距
    {vec3 T=cross(N0,G),Go=k==0?Q0:Q1;float a=abs(dot(Gs,T)),b=abs(dot(Go,T));if(a<.5&&b>a){Gs=Go;s=k==0?vQ.x:vQ.y;}}float w=.0019+px*.6,f=min(1.,.0019/w*1.25);
    float e=exp(-d*d/(w*w)),q=d-.0050,qw=.0014+px*.5,c=exp(-q*q/(qw*qw));
    float dh=.0021*2.*d/(w*w)*e*f+.00042*2.*q/(qw*qw)*c*f;
    // 针脚拉出的细皱：沿缝方向随针距起伏
    float pk=.00030*sin(s*6.2832/SP_)*6.2832/SP_*exp(-pow((d-.0062)/.0036,2.))*sat(1.4-px*700.);
    g+=G*cl(dh,1.5)+Gs*pk*step(length(Gs),3.);
    occ*=1.-.80*exp(-pow(d/(.0011+px*.55),2.))*f;occ*=1.-.16*exp(-pow(d/.0065,2.));
    float n;float t=thr(s,q,px,n)*smoothstep(.35,.62,gl);if(t>th){th=t;thN=normalize(N0-G*(-n)*.75);}
    occ*=1.-.35*exp(-q*q/(.0016*.0016))*sat(1.3-px*900.)*(1.-t);
  }
  if(vQ.z>.004){
    float s=.072;vec2 q=vQ.xy;float a=PI*(q.x+q.y)/s,b=PI*(q.x-q.y)/s,sa=sin(a),sb=sin(b),pr=abs(sa*sb),r=sqrt(pr+.012);
    float m=min(1.,vQ.z*1.3),gg=.5/r*sign(sa*sb)*PI/s;vec2 d=vec2(cos(a)*sb+sa*cos(b),cos(a)*sb-sa*cos(b))*gg*.0088*m;
    vec3 Gu=sgr(X,Y,N0,q.x),Gv=sgr(X,Y,N0,q.y);g+=Gu*d.x+Gv*d.y;
    vec2 f=vec2(q.x+q.y,q.x-q.y)/s,e=(fract(f+.5)-.5)*s*.7071;bool c=abs(e.x)<abs(e.y);float sd=c?e.x:e.y,al=(c?q.x-q.y:q.x+q.y)*.7071;
    float ad=abs(sd);occ*=mix(1.,(1.-.62*exp(-pow(ad/(.0014+px*.5),2.)))*(.70+.30*smoothstep(0.,.010,ad)),m);
    float n,t=thr(al,sd,px,n)*smoothstep(.25,.6,vQ.z);if(t>th){th=t;thN=normalize(N0+normalize(Gu+(c?Gv:-Gv)+1e-6)*n*.7);}
    float pk=.00026*sin(al*6.2832/SP_)*6.2832/SP_*exp(-pow((ad-.0030)/.0026,2.))*sat(1.4-px*700.)*m;g+=(c?Gu-Gv:Gu+Gv)*.7071*pk;
  }
  N=normalize(N0-g);
}
#endif
${BBL}void grm(out vec3 a,out vec3 b,out vec3 c,out float d){a=td(tGrime,vec2(.9),vec2(.4,.1)).rgb;b=td(tGrime,vec2(2.6),vec2(0.)).rgb;c=td(tGrime,vec2(11.),vec2(.37,.11)).rgb;d=td(tGrime,vec2(41.),vec2(.73,.19)).r;}
void main(){
  dom();vec3 vW=vWr,V=normalize(cameraPosition-vW),N=normalize(vN);
  if(uSeam<.5&&!gl_FrontFacing)N=-N;
  mat3 M=mat3(modelMatrix_);vec3 TU=M*tu,TV=M*tv;
  vec4 S=texture(tS,vS),L=TX(tL,vS);
  if(uShell>.5&&vR.y<uSill.y&&abs(vR.x)>uSill.x)S=vec4(0.);  // 门槛外侧属于车身，外观阶段已经洗净
  #ifdef PILE
  bool hd=uMt>0;vec3 E=unlog(hd?textureLod(tLit,vU,3.5).rgb:TX(tLit,vU).rgb);  // hd：顶棚
  #else
  vec3 E=unlog(TX(tLit,vU).rgb);
  #endif
  float el=dot(E,vec3(.33));
  // 洗干净的地方用不着这几张杂点图
  vec3 g0=vec3(.5),g1=g0,g2=g0;float g3=.5;bool dt=S.r+S.g>.004;if(dt){grm(g0,g1,g2,g3);
  // 圆边上投影方向从顶面换到侧面：换向处两边各取一半，不留拼缝
  vec3 an=abs(vNr);float m1=max(an.x,max(an.y,an.z)),m3=min(an.x,min(an.y,an.z)),w2=.5*smoothstep(.62,1.,(an.x+an.y+an.z-m1-m3)/m1);if(w2>.003){vec2 s0=duv,s1=ddx_,s2=ddy_;vec3 t0=tu,t1=tv;float l_=lo0;dom2();vec3 h0,h1,h2;float h3;grm(h0,h1,h2,h3);duv=s0;ddx_=s1;ddy_=s2;tu=t0;tv=t1;lo0=l_;g0=mix(g0,h0,w2);g1=mix(g1,h1,w2);g2=mix(g2,h2,w2);g3=mix(g3,h3,w2);}}
  E=mix(vec3(dot(E,vec3(.3,.5,.2))),E,.62);
  E+=vec3(.030,.029,.030)+vec3(.034,.034,.036)*exp(-el*14.);E*=mix(.6,1.,uLamp);vec3 No=N;vec3 alb=vec3(.02),f0=vec3(.04);float ro=.5,coat=0.,ao=1.,th=0.,sh=0.;vec3 Nt=N;vec3 em=vec3(0.);float mir=0.,ck=1.;
  float ch=0.,gq=uGloss*sat(1.-S.r-S.g*1.6-S.b*1.6);  // gq：至尊洗打过泡沫、擦干净了的地方。皮色更深更润，缝线更白，地毯理顺了毛，亮面更亮
  #if defined(SKIN)
    bool fab=uSeam>.5&&vQ.w>.5;if(uSeam>.5){sew(vWr,N,ao,th,Nt);No=N;}
  if(uMt<1){
    alb=uLb>.5?uLB:uLA;vec3 tc=uLb>.5?uTB:uTA;
    // 皮纹跟随裁片坐标；只有硬质包覆件退回主轴投影
    vec3 X=DX(vWr),Y=DY(vWr);vec2 lu=(fab?vQ.xy:duv)*9.1;vec3 gl=TX(tLea,lu).rgb;vec2 gn=(gl.xy*2.-1.);float lod=length(FW(lu))*1024.,gk=sat(1.5-lod*.16);
    vec3 a1=cross(Y,N),b1=cross(N,X);float dd=dot(X,a1);vec2 lx=DX(lu),ly=DY(lu);vec3 T=normalize(a1*lx.x+b1*ly.x+1e-9)*sign(dd),B=normalize(a1*lx.y+b1*ly.y+1e-9)*sign(dd);
    N=normalize(N+(T*gn.x+B*gn.y)*.55*(1.-.35*gq)*(1.-th));ao*=mix(1.,.80+.26*gl.b,gk);
    // 使用痕迹级别的明暗：大尺度极弱，避免绒面感
    alb*=.955+.09*vn((fab?vQ.xy:duv)*6.+3.);ro=mix(.47,.345,gq)+(.5-gl.b)*.16*gk;f0*=1.+.35*gq;alb=pow(alb,vec3(1.+.11*gq));alb=mix(alb,tc*(1.+.6*gq),th);N=normalize(mix(N,Nt,th));ro=mix(ro,.62,th);sh=.06;
  }else{
    // 翻毛皮：短绒随机倒向形成深浅斑，掠射角起绒光
    float nap=vnd(duv*vec2(9.,7.)+3.).z*.6+vnd(duv*31.).z*.4;vec3 sn=td(tGrime,vec2(23.),vec2(.3)).rgb;alb=uSue*(.62+.76*nap)*(.75+.5*sn.r)*(1.+.16*gq);
    alb=mix(alb,uTB,th);
    N=normalize(N+(TU*(sn.r-.5)+TV*(sn.g-.5))*.35);ro=.95;f0=vec3(.015);sh=.34;
  }
  #elif defined(PILE)
  if(hd){
    alb=uHead*(.86+.28*td(tGrime,vec2(29.),vec2(.1)).r);E=vec3(dot(E,vec3(.3,.5,.2)))*vec3(.98,1.,1.04);ro=.95;f0=vec3(.02);
    float spx=length(FW(vR.xz))*.8;if(uStar>.001&&vR.y>uRoof&&abs(vNr.y)>.35){vec2 c=vR.xz*30.;for(int k=0;k<2;k++){vec2 id=floor(c),r=h22(id+float(k)*31.),p=(fract(c)-.5-(r-.5)*.7);vec2 cw=abs(fract(c)-.5);float d=length(p)/30.,wn_=smoothstep(.5,.32,max(cw.x,cw.y));float on=step(.45,h21(id+float(k)*13.));float tw=.65+.35*sin(uTime*(.6+r.x*1.7)+r.y*40.);
      float stk=uStar*smoothstep(2.3,1.2,distance(cameraPosition,vW));float rad=mix(.0011,.0022,r.x*r.x);float px=spx;em+=mix(vec3(.70,.84,1.),vec3(1.,.92,.78),r.y)*on*tw*smoothstep(rad+px,rad*.4,d)*min(1.,rad/px*1.4)*stk*(3.+11.*r.x*r.x);em+=vec3(.55,.7,1.)*on*tw*stk*.09*exp(-d*230.)*wn_;c=c*1.83+7.;}}
  }else{
    vec3 cn=td(tCar,vec2(7.7),vec2(0.)).rgb*2.-1.;ch=td(tCarH,vec2(7.7),vec2(0.)).r;N=normalize(N+(TU*cn.x+TV*cn.y)*.9);float br=vnd(duv*vec2(5.,3.5)+2.).z*.6+vnd(duv*13.+5.).z*.4;N=normalize(N+(TU*(br-.5)+TV*(.5-br))*.35);
    // 长绒：倒伏方向决定明暗，掠射角绒尖发亮
    float sp_=gq*smoothstep(.6,.9,abs(vNr.y)),nb_=smoothstep(-.35,.35,sin(vR.x*57.+(vn(vR.xz*vec2(9.,2.3))-.5)*1.1));  // 吸尘刷来回推出来的一道道顺毛纹
    alb=uCarp*(.10+1.8*ch*ch)*(.90+.20*br)*(1.+.12*gq)*mix(1.,.72+.70*nb_,sp_);ro=.95;f0=vec3(.012);sh=.30;ao*=.55+.6*ch;
  }
  #else
  if(uMt==0){  // screen
    alb=vec3(.003);ro=.25;coat=1.;if(vR.y>uMirY)mir=1.;else{
    if(uSd&&vQ.z>-.5){if(vR.z>.5&&vNr.z<.9){vec2 q=vec2(vR.x/.108,(vR.y-.822)/.022);float w=sin(q.x*7.+uTime*.8)*.25+sin(q.x*13.-uTime*1.1)*.12;em=vec3(.25,.42,.75)*uPow*smoothstep(.10,.02,abs(q.y-w))*smoothstep(1.,.7,abs(q.x))*1.2;}}else{vec3 u=ui(vQ.xy);em=u*u*uPow*mix(2.6,1.05,redk(u));}}
  }else if(uMt==1){  // gauge
    alb=vec3(.006);ro=.5;coat=1.;ck=.30;
    if(!uSd){vec3 u=ui(vQ.xy);em=u*u*uPow*mix(2.6,1.05,redk(u));alb+=u*.012;}
    else{float cx=abs(vR.x-.42)<.056?.42:(vR.x>.42?.518:.322);float R=cx==.42?.054:.042;vec2 q=vec2(-(vR.x-cx),(vR.y-.950)*1.025)/R;float c0=0.;if(vR.x<.1){q=vec2(-vR.x,(vR.y-.945)*1.01)/.025;c0=1.;}
      float r=length(q),a=atan(q.x,q.y);float n=c0>.5?12.:24.;float tk=abs(fract(a/6.2831853*n+.5)-.5)/n*6.283*r;float mj=step(abs(fract(a/6.2831853*n*.25+.5)-.5),.125);
      float t=smoothstep(.030,.012,tk)*smoothstep(mx_(.76,.70,mj),mx_(.78,.72,mj),r)*smoothstep(.90,.88,r)*(c0>.5?1.:step(abs(a),2.42));
      float na=mix(-2.3,cx==.42?-2.3:-.6,uPow);vec2 nd=vec2(sin(na),cos(na));float al=dot(q,nd),pe=abs(dot(q,vec2(nd.y,-nd.x)));float ne=smoothstep(.026,.010,pe)*step(-.12,al)*step(al,.74);
      if(c0>.5){float m1=.7,h1=-1.05;vec2 d1=vec2(sin(m1),cos(m1)),d2=vec2(sin(h1),cos(h1));ne=max(smoothstep(.05,.02,abs(dot(q,vec2(d1.y,-d1.x))))*step(0.,dot(q,d1))*step(dot(q,d1),.72),smoothstep(.06,.03,abs(dot(q,vec2(d2.y,-d2.x))))*step(0.,dot(q,d2))*step(dot(q,d2),.5));alb=mix(vec3(.62,.60,.55),vec3(.01),max(t,ne));}
      else{alb=mix(alb,vec3(.55),t);em=(vec3(.8,.88,1.)*t+vec3(1.,.25,.08)*ne*1.6)*uPow*1.6;alb=mix(alb,vec3(.5,.1,.03),ne);}ao*=1.-.4*smoothstep(.8,1.,r);}
  }else if(uMt==2){  // piano
    alb=vec3(.005);ro=.3;coat=1.;if(abs(vR.x)>uSill.x&&vR.y<uSill.y){coat=0.;f0=vec3(.004);}  // 门槛外侧照不到车内光
  }else if(uMt==3){  // carbon
    // 2x2 斜纹碳布：经纬两组丝束的高光方向相差 90 度
    vec2 cu=duv/.0042;vec2 ci=floor(cu);float tw=mod(ci.x+ci.y,4.);bool warp=tw<2.;vec2 cf=fract(cu)-.5;float cpx=length(FW(cu)),cv=smoothstep(1.1,.35,cpx);float bow=(warp?cf.x:cf.y)*1.5;vec3 cn=normalize(N+(warp?TU:TV)*bow*cv);vec3 ax_=normalize(cross(cn,warp?TU:TV));float an_=pow(1.-abs(dot(normalize(reflect(-V,cn)),warp?TV:TU)),2.);
    alb=vec3(.010)*(1.+.8*cv*(warp?.6:-.3));f0=vec3(.035)*(1.+cv*(warp?.9:-.5))+.05*an_*cv;N=cn;ro=.34;coat=1.;
  }else if(uMt==4){  // wood
    vec2 w=abs(vNr.y)>.8?vR.zx:abs(vNr.x)>.7?vR.zy:vR.xy;vec3 w3=TX(tWal,w.yx*vec2(1.1,1.1)*vec2(1.9,.95)).rgb;float wl=dot(w3,vec3(.34));alb=pow(w3,vec3(2.9))*vec3(.30,.125,.052)*(.55+1.1*smoothstep(.35,.75,wl));ro=.38;coat=1.;
  }else if(uMt==5){  // chrome
    f0=vec3(.80,.81,.83)*(1.+.14*gq);alb=vec3(0.);ro=mix(.16,.09,gq);
  }else if(uMt==6){  // decal
    {vec3 u=ui(vQ.xy);float k=max(u.r,max(u.g,u.b));alb=mix(vec3(.007),.42*pow(u/max(k,.02),vec3(2.2)),k*.8);float rk=redk(u);em=u*u*uPow*mix(1.1,.42,rk);f0*=1.-.7*rk;}ro=.42;
  }else if(uMt==7){  // pipe
    alb=uPipe;ro=.42;E=max(E,vec3(.21,.205,.20)*(.75+.35*N.y));  // 滚边半埋在皮里，烘焙光里有一截截的死黑，按周围的亮度托底
  }else if(uMt==8){  // plastic
    vec3 pg=TX(tLea,duv*21.).rgb;float plod=sat(1.4-length(FW(duv*21.))*1024.*.16);N=normalize(N+(TU*(pg.x*2.-1.)+TV*(pg.y*2.-1.))*.35*plod);alb=vec3(.0185,.0185,.0195)*(1.-.22*gq);ro=mix(.60,.46,gq);
  }else if(uMt==9){  // rubmat
    alb=vec3(.016,.016,.0165)*(.85+.3*td(tGrime,vec2(11.),vec2(.37,.11)).r)*(1.-.25*gq);ro=mix(.72,.52,gq);
  }else{  // belt
    alb=mix(vec3(.014,.015,.02),uTB*.8,uLA.g>.3?1.:0.)*(.7+.6*step(.5,fract(vR.y*300.)));ro=.7;
  }
  #endif
  // ---- 污垢遮罩
  float n=mix(g1.r,g2.r,.6);float dust=smoothstep(n*.66,n*.66+.42,S.r*1.09)*L.r;
  #ifdef PILE
  if(hd)dust*=.40;
  #endif
  // 积灰压在缝里、绒根和皮纹上，薄处仍透出底材
  dust=sat(dust*(.66+.26*smoothstep(.25,.75,g2.r*.5+g3*.5)+.10*sat(vNr.y))+S.r*(1.-ao)*.35);
  #ifdef PILE
  if(!hd)dust*=mix(.62,1.,smoothstep(.15,.6,ch));
  #endif
  float wet=S.a;
  float film=L.g*(.6+.6*g1.g);film=sat(S.g*(uGm>1?.14+.90*film:.35+.75*film));
  vec3 R=reflect(-V,N),Rc=reflect(-V,No);hxD=length(FW(Rc));float ndv=sat(dot(N,V)),fr=pow(1.-ndv,5.),fc=pow(1.-sat(dot(No,V)),5.);
  // 方向光照图：法线扰动沿三个世界轴的分量换算成辐照度增减
  vec3 rat_=vec3(0.);
  #ifdef PILE
  if(!hd)
  #endif
  {vec3 rat=TX(tDir,vU).rgb*2.-1.;rat_=rat;E*=clamp(1.+dot(rat,N-normalize(vN))*1.9,.22,2.4);}
  #ifdef TRIM
  if(uMt==5)ro=mix(ro,.62,smoothstep(.05,.50,hxD));  // 弯得急的窄镀铬边：一个像素里扫过大半个车厢，照清晰倒影取会碎成虚线
  #endif
  float so=sat(.035+el*2.4)*ao;ro=mix(ro,.75,film*.7);float qk=gq;
  #ifdef TRIM
  if(uMt>2)qk*=1.-smoothstep(.005,.022,hxD);  // 碳纤、木饰只有平整的面照得出灯影；弯角把灯带缩成一根细线，碎成白丝，退回一团光
  #endif
  ck*=1.+.95*qk;E*=1.+.08*gq;
  vec3 c=alb*E*ao*(1.+sh*8.*pow(1.-ndv,3.));
  // 门槛朝车外，不该映出座舱的橙色
  bool ext=vR.y<uSill.y&&abs(vR.x)>uSill.x;vec3 sp=envR(vW,R,ro);if(ext)sp=vec3(dot(sp,vec3(.2)));
  #ifdef TRIM
  if(uMt<3)sp=vec3(dot(sp,vec3(.3,.5,.2)))*.6;
  #endif
  #ifndef PILE
  #ifdef TRIM
  if(uMt>6&&uMt<10)
  #else
  if(uMt<1)
  #endif
  // 粗糙面掠射时只泛一点哑光，映到的多半是旁边的暗处；不压住，藏青皮的侧面会反成一片粉橙色
  {sp=mix(sp,vec3(dot(sp,vec3(.3,.5,.2)))*.75,sat(fr*4.));fr*=.42;}
  #endif
  c+=sp*mix(f0,vec3(1.),fr*(1.-ro*.7))*so*(1.-film*.55);
  #ifdef TRIM
  if(uMt<2){
  // 玻璃：再脏也是一块黑玻璃，脏只是反光里蒙的一层雾和指印
  float gs=film*(.30+.70*smoothstep(.42,.70,vn(duv*vec2(23.,61.)+g1.rg*2.)*.6+vn(duv*vec2(140.,90.))*.4));so=max(so,.55);
  vec3 e0=mix(envS(vW,Rc,1.),envR(vW,Rc,.30),sat(gs*1.1)),e1=envR(vW,Rc,.55);e0=mix(vec3(dot(e0,vec3(.3,.5,.2))),e0,.30);e1=vec3(dot(e1,vec3(.3,.5,.2)));
  // 侧窗在玻璃上拖出的一道斜光：一眼就认得出是屏幕
  float wd=dot(Rc,normalize(vec3(.62,.55,.56)))+vR.x*1.3+vR.y*.7,gl=smoothstep(.02,.0,abs(fract(wd*2.1)-.36)-.10)*.75+smoothstep(.02,.0,abs(fract(wd*2.1)-.56)-.025)*.45;
  if(coat>.5)c+=(e0*(.035+.95*fc)+vec3(.80,.90,1.)*gl*.030*(1.-.55*gs)*uLamp+e1*vec3(.96,1.,1.04)*gs*.022)*ck*so;
  }else if(coat>.5){float cl=uMt<3?smoothstep(.05,.50,hxD):0.;c+=mix(uMt<3?envS(vW,Rc,1.):mix(envR(vW,Rc,.22),envS(vW,Rc,1.8),qk),envR(vW,Rc,.5),max(film,cl))*(.05+.95*fc*(1.-.6*cl))*ck*so*(1.-film*.7);}  // cl：出风口叶片的窄圆边，一两个像素里扫过半个车厢，照清晰倒影取会碎成麻花；  // 碳纤、木饰的清漆底下是布纹、木纹的起伏，灯带映进来是一团光，不是一根细折线
  if(mir>.5)c=envS(vW,Rc,.6)*vec3(.80,.84,.86)*(1.-film*.8);
  #endif
  {float ww=max(0.,smoothstep(.04,.34,wet)*(1.-coat)-.002);c*=1.-.40*ww;
  #ifndef PILE
  #ifdef SKIN
  if(uMt<1&&ww>.002)
  #else
  if(ww>.002)
  #endif
  c+=envR(vW,normalize(mix(R,Rc,.6)),.24)*ww*(.055+.42*fc)*so;
  #endif
  }
  // 油垢/咖啡渍
  c=mix(c,uGc*E*ao*(.6+.8*g2.r),film*uFk.x);
  // 油污：反复按上去的手印和抹痕，薄处发亮、厚处发黑
  if(uGm>1&&film>.004){vec2 q=duv*19.;vec3 o1=vnd(q*vec2(.7,2.2)+g1.rg*1.5),o2=vnd(duv*61.+o1.xy*.2);float ot=film*(.22+1.05*smoothstep(.40,.74,o1.z)+.28*o2.z);vec3 on_=normalize(No+(TU*(o1.x*.10+o2.x*.05)+TV*(o1.y*.10+o2.y*.05)));vec3 Ro=reflect(-V,on_);
  // 绒面与地毯把油吸进去：只会发暗、结绺，绝不反光；皮面留一层半哑的油光
  #ifndef TRIM
  #ifdef SKIN
  if(uMt>0)
  #endif
  {float mt=sat(ot*(.70+.5*smoothstep(.35,.7,vn(duv*vec2(130.,55.)+o1.xy*2.))));c=mix(c,c*.34+vec3(.018,.0125,.007)*E*ao*.35,mt*.80);}
  #endif
  #ifndef PILE
  #ifdef SKIN
  if(uMt<1){const vec3 oq=vec3(.62,.44,1.3);
  #else
  if(uMt>1){vec3 oq=uMt==7?vec3(.62,.44,1.3):vec3(.42,.36,1.);
  #endif
  c=mix(c,vec3(.018,.0125,.007)*E*ao,sat(ot*oq.x));c+=envR(vW,Ro,oq.y)*(.030+.22*pow(1.-sat(dot(on_,V)),4.))*so*sat(ot*oq.z)*(1.-dust);}
  #endif
  }
  // 不打泡沫的洗法，擦之前渍得一眼看得出来，不然不知道往哪儿擦。擦着擦着缩成几小块，再没了
  if(uStn*S.g>.01&&uGm!=1){vec2 p=vec2(vR.x+vR.y*.73,vR.z-vR.y*.61);float q=vn(p*8.+3.)*.52+vn(p*21.)*.30+g2.r*.18,h=mix(.78,.34,smoothstep(.08,.55,S.g)),m=smoothstep(h-.04,h+.34,q)*uStn;c=mix(c,vec3(.150,.130,.104)*(.86+.28*g2.g)*E*ao,m*sat(uFk.x*1.35)*(uGm>1?.40:.27));}
  // 浮灰
  if(dt){vec3 dc=mix(uD0,uD1,sat(L.g*.85))*(.80+.40*g3)*(.55+.62*g2.r+.32*g1.b)*(.66+.50*smoothstep(.28,.72,g0.g));vec3 dn=normalize(No+(TU*(g2.r-.5)+TV*(g2.g-.5))*.4);
  if(uGm==1){vec2 mg;float mh,me,mgl;float mam=sat(L.g),mth=smoothstep(.10,.55,L.r);
  #ifdef PILE
  float md=mud(duv,hd?0.:1.-abs(vNr.y),S.r,mam,mth,mg,mh,me);
  #else
  float md=mud(duv,1.-abs(vNr.y),S.r,mam,mth,mg,mh,me);
  #endif
  if(md>.002||me>.002){
  dc=mudC(duv,mh,mam,S.a,mgl);mgl=max(mgl,smoothstep(.34,.62,vn(duv*5.3+2.)*.6+vn(duv*19.)*.4)*smoothstep(.2,.5,mh));dc=mix(dc,dc*dc*2.2+dc*.22,mgl*.8);dn=normalize(normalize(vN)-(TU*mg.x+TV*mg.y)*.80);c*=1.-.62*me;vec3 Em=mix(vec3(el),E,.35);Em*=.62/(.35+dot(Em,vec3(.33)));float ma=mix(ao,1.,.65);
  vec3 dm=normalize(normalize(vN)+(dn-normalize(vN))*.40);vec3 Rm=reflect(-V,dm);c=mix(c,dc*Em*ma*(.62+.62*max(0.,dot(dn,normalize(vec3(.3,.85,.35))))+.55*dot(dn-normalize(vN),vec3(.3,.8,.4)))*.80+vec3(min(.9,dot(envR(vW,Rm,.42),vec3(.33))))*(.10+.34*pow(1.-sat(dot(dm,V)),4.))*mgl*so,md);}dust=md;}
  else{
  // 烟灰：成片的浅灰粉末里夹着没碎的灰片
  if(uGm<1){float fl=smoothstep(.56,.72,vn(duv*190.)*.42+vn(duv*83.+5.)*.26+g3*.42)*L.b*smoothstep(.14,.44,S.r);dc=mix(dc,vec3(.31,.30,.285)*(.6+.8*g3),sat(L.b*.7));dc=mix(dc,vec3(.44,.43,.41)*(.62+.72*g3),fl*.8);dc*=1.-.50*smoothstep(.58,.84,vn(duv*420.+9.)*.45+g3*.55)*L.b;dust=max(dust,S.r*fl*.9);}
  c=mix(c,dc*E*ao*(1.+.4*pow(1.-ndv,3.))*(.85+.3*dot(dn,vec3(0.,1.,0.))),dust);}
  }
  // 内饰清洁剂：刷子打出来的沫。厚处是一小团一小团的，迎光亮、背光暗；往外越铺越薄，露出底下湿亮的皮，边上挂着一颗颗圆泡
  if(S.b>.008){float tn=uThin,sm=1.,foam=0.;
  vec3 l1=vnd(duv*9.+7.),l2=vnd(duv*23.+vec2(3.,1.7)),A=tl(tLath,6.3,vec2(.37,.11)).rgb,B=tl(tLath,13.7,vec2(.12,.53)).rgb,C=tl(tLath,2.5,vec2(0.)).rgb,fb=textureLod(tFoam,duv*17.+.4,lo0+3.09).rgb;float cv=A.b-tl(tLath,6.3,vec2(.382,.140)).b;
  vec2 ga=(A.rg*2.-1.)*vec2(1.,-1.)+(B.rg*2.-1.)*vec2(1.,-1.)*.62;vec3 rl=TU*ga.x+TV*ga.y;
  {vec3 an=abs(vNr);float m1=max(an.x,max(an.y,an.z)),m3=min(an.x,min(an.y,an.z)),w2=.5*smoothstep(.55,1.,(an.x+an.y+an.z-m1-m3)/m1);if(w2>.003){vec2 s0=duv,s1=ddx_,s2=ddy_;vec3 t0=tu,t1=tv;float l_=lo0;dom2();
    vec3 l1b=vnd(duv*9.+7.),l2b=vnd(duv*23.+vec2(3.,1.7)),A2=tl(tLath,6.3,vec2(.37,.11)).rgb,B2=tl(tLath,13.7,vec2(.12,.53)).rgb,C2=tl(tLath,2.5,vec2(0.)).rgb;float cb=A2.b-tl(tLath,6.3,vec2(.382,.140)).b;
    vec2 gb=(A2.rg*2.-1.)*vec2(1.,-1.)+(B2.rg*2.-1.)*vec2(1.,-1.)*.62;vec3 r2=(tu-N*dot(tu,N))*gb.x+(tv-N*dot(tv,N))*gb.y;
    duv=s0;ddx_=s1;ddy_=s2;tu=t0;tv=t1;lo0=l_;A=mix(A,A2,w2);B=mix(B,B2,w2);C=mix(C,C2,w2);cv=mix(cv,cb,w2);l1=mix(l1,l1b,w2);l2=mix(l2,l2b,w2);rl=mix(rl,r2,w2);sm=1.-2.*w2;}}
  float lh=.58*A.b+.42*B.b,pw=max(length(ddx_),length(ddy_));
  // 刷子打着圈蹭出来的弧纹：拿一片平滑起伏的等高线当沟，绕着高点低点自然成圈
  vec3 a3=vnd(vec2(l1.z*15.+l2.z*1.2,C.b*5.+l2.z*2.));float ar=a3.z;vec2 as_=l1.xy*a3.x*sm;rl-=(TU*as_.x+TV*as_.y)*.42;
  float s_=S.b*uFk.y;
  // 沫面高低：刷子给的量 + 沫团 + 弧痕。加在一起再去截，边就沿着沫团一颗颗鼓出去，不是一片雾
  float fth=max(0.,s_+(lh-.57)*(.55-.25*smoothstep(.2,.5,s_))+(ar-.5)*.12+(l1.z-.5)*.10+(l2.z-.5)*.08);
  vec3 u1=bbl(duv/.0062,3.1,.60,pw/.0062),u2=bbl(duv.yx/.0040+.37,8.7,.50,pw/.0040);
  float e1=smoothstep(.46,.22,fth)*sm,e2=smoothstep(.38,.16,fth)*sm;
  foam=smoothstep(.09,.21,fth);foam*=1.-max(u1.x*e1,u2.x*e2*.75)*.45;
  if(foam<.99)foam*=mix(smoothstep(.10,.62,fb.b*.55+.35*vn(duv*97.)+foam*.8),1.,smoothstep(.3,.8,foam));
  foam=max(foam,max(max(u1.y*e1,u2.y*e2*.6)*.42,(.08+.30*smoothstep(.10,.30,s_))*(.45+.85*fb.b*fb.b)))*smoothstep(.01,.09,s_);
  float thick=smoothstep(.14,.46,fth);
  // 屏幕、仪表、扬声器、后备箱毛毡：只抹薄薄一层皂液，底下的材质要透得出来
  if(abs(vR.x)>.735)for(int i=0;i<2;i++)tn=max(tn,smoothstep(uSpk[i].z+.012,uSpk[i].z+.003,length(vR.zy-uSpk[i].xy)));
  if(uSd)tn=max(tn,smoothstep(.084,.075,length(vec2(abs(vR.x)-.42,vR.z+1.66)))*step(abs(vR.y-1.062),.03));
  if(tn>0.){float bb=smoothstep(.12,.55,u2.x)*.5+smoothstep(.2,.7,u1.x)*.5;float f=.055+.075*smoothstep(.25,.75,C.b)+.05*ar+.05*bb*(.4+fb.b)+.17*max(u1.y,u2.y*.8);
  #ifndef TRIM
  #ifdef SKIN
  if(uMt>0)
  #endif
  {float tip=tl(tCarH,7.7,vec2(0.)).r,cl=smoothstep(.44,1.02,A.b*.45+C.b*.45+l1.z*.10+(fb.b-.62)*.20);f=.030+.10*smoothstep(.42,.86,tip)*(.72+.34*l1.z+.22*l2.z)+cl*(.05+.30*smoothstep(.40,.90,fb.b));}  // 绒面上：绒尖挂一点沫，再零星浮着几簇泡
  #endif
  foam=mix(foam,sat(f)*smoothstep(.02,.34,S.b),tn);thick*=1.-tn;}
  foam*=smoothstep(.008,.032,S.b);
  if(foam>.002){
  vec3 Nb_=No;  // 碳纤维的编织纹、绒毛都埋在沫底下；皮面的绗缝还留一点
  #ifdef SKIN
  Nb_=mix(N,No,.35+.6*thick);
  #endif
  float gk=1.-.4*smoothstep(.52,.12,ndv);vec3 Nf=normalize(Nb_+rl*(.36+.26*thick)*gk*(1.-.6*tn)+(TU*(fb.r*2.-1.)+TV*(fb.g*2.-1.))*.15*gk);
  const vec3 LK=vec3(.301,.688,.301)/.808;float fd=dot(Nf,LK)-dot(No,LK),hs=max(0.,dot(Nf,normalize(V+LK)));vec3 Ef=mix(vec3(el),E,.45)*clamp(1.+dot(rat_,Nf-No)*1.5,.45,1.9);
  vec3 fcol=mix(vec3(.93,.94,.95),vec3(.58,.50,.40),sat(S.g*.8*L.g+S.r*.4)*(1.-.6*thick));
  float lao=clamp(.80+.34*lh+1.10*cv*(.35+.65*thick),.58,1.14)*mix(1.,.84+.16*smoothstep(.12,.24,fth),1.-tn);
  vec3 fo=fcol*Ef*mix(ao,1.,.30+.45*thick)*lao*(.80+.62*fd+.16*(fb.b-.62));
  fo*=1.-.08*max(u1.x,u2.x)*thick-.13*max(u1.y,u2.y)*thick;
  c*=1.-.34*smoothstep(.0,.14,fth)*(1.-foam)*smoothstep(.06,.25,s_)*(1.-tn);  // 沫团在底下压出的一圈影
  c=mix(c,fo,foam);
  c+=(envR(vW,reflect(-V,Nf),.22)*(.05+.45*pow(1.-sat(dot(Nf,V)),4.))+Ef*(.36*pow(hs,24.)+.30*u1.z*sm+.5*pow(hs,140.)*smoothstep(.55,.85,fb.b)*smoothstep(.0009,.0004,pw)))*so*smoothstep(.05,.40,foam)*(1.-.6*tn);
  c+=(vec3(.03)+.24*E)*u1.z*e1*(1.-.7*tn)*smoothstep(0.,.03,foam);}
  em*=1.-foam;}
  c*=handSh(vW);c+=em*(1.-dust*.92)*(1.-film*.4);c+=(c*.8+vec3(.045,.049,.054))*hint(S,vW,1.9);if(uSweep.y>0.)c+=swp(vW,S)*.16;o=outc(c,1.);
}`.replace(/mx_/g, 'mix');
// 料子分三类，每类一份着色器，类里再用 uMt 挑。每多一份，头一次拿它画显卡就要停下来现编一百来毫秒
const ICLS = { leatherA: ['SKIN', 0], leatherB: ['SKIN', 0], suede: ['SKIN', 1], carpet: ['PILE', 0], headliner: ['PILE', 1] }; ['screen', 'gauge', 'piano', 'carbon', 'wood', 'chrome', 'decal', 'piping', 'plastic', 'rubber', 'belt'].forEach((k, i) => { ICLS[k] = ['TRIM', i]; });
// 不同底材挂脏的方式不同：玻璃、烤漆、金属上只是一层薄翳，不会糊成一张纸板；硬质件上也挂不住厚沫，只留一层薄泡
const FILM = { screen: 0.10, gauge: 0.10, piano: 0.14, chrome: 0.30, decal: 0.30, carbon: 0.30, wood: 0.42, suede: 0.50, carpet: 0.50 }, HOLD = new Set(['screen', 'gauge', 'piano', 'chrome', 'decal', 'carbon', 'wood']);
// 不吃泡沫的面：屏幕与仪表、后备箱里的毛毡衬面；亮黑面板、后备箱其余内衬折中
const thinK = (m) => m.mat === 'screen' || m.mat === 'gauge' || ((m.group === 'bay' || m.group === 'trunk') && (m.mat === 'carpet' || m.mat === 'suede' || m.mat === 'headliner')) ? '1.' : m.mat === 'piano' ? '.6' : (m.group === 'bay' || m.group === 'trunk') && m.mat !== 'chrome' && m.mat !== 'decal' ? '.78' : '0.';
const LOOK = /* glsl */`
${SPLAT}
uniform float uFl,uMudK,uGr;
void main(){vec4 P=texture(tP,v);if(P.a<.1){o=vec4(.8,.3,0.,0.);return;}vec3 p=P.xyz,n=normalize(texture(tN,v).xyz);vec2 q=abs(n.y)>.7?p.xz:(abs(n.x)>abs(n.z)?p.zy:p.xy);float up=n.y;
  float f=fb(q*5.+3.),f2=fb(q*17.+9.),f3=fb(q*52.);float th=.20+.74*smoothstep(.05,.80,up)+.62*(f-.5)+.42*(f2-.5)+.18*(f3-.5);if(up<-.3)th*=.45;float side=1.-smoothstep(.25,.7,abs(up));
  float st=smoothstep(.52,.70,fb(q*3.1+20.)*.7+f2*.3);float hue=.25+.5*(f-.4)+st*.45;
  // 立面：水渍流痕，上重下轻
  vec2 dq=vec2(q.x*26.,q.y*1.7);float dr=smoothstep(.50,.72,fb(dq+vec2(0.,fb(q*3.)*1.5)));hue+=side*dr*.75;th+=side*(dr*.22-.05);
  // 咖啡渍圈与泼溅
  for(int i=0;i<6;i++){vec2 r=h22(vec2(float(i),9.1));vec2 c=vec2((r.x-.5)*1.15,mix(-1.15,.75,r.y));float d=length(p.xz-c)+(f2-.5)*.02;float R=.032+.03*r.x;float g=(exp(-pow((d-R)/.0035,2.))*.9+.35*smoothstep(R,R-.01,d))*step(.6,up);hue=max(hue,g*1.1);}
  float foot=smoothstep(uFl+.20,uFl+.10,p.y);th+=foot*(.35*smoothstep(.4,.6,f2*.6+f3*.4)+.18*(uMudK-1.));hue+=foot*.5*uMudK;
  float b=0.,mk=0.;
  if(uGr<.5){  // 烟灰：座椅、扶手、脚垫上成片，越靠前排越多
    b=smoothstep(.48,.70,fb(q*2.6+31.)*.6+f2*.4)*smoothstep(.2,.8,up)*smoothstep(-1.6,.2,p.z);th=max(th*.95,b*(.55+.5*f2));hue=min(hue,.75)*(1.-b*.6);}
  else if(uGr<1.5){  // 泥浆：随机溅上去的，一摊一摊，旁边带着甩出来的泥点；没溅到的地方只有一层薄薄的土渍
    float cl;mk=splats(p,n,q,f,f2,f3,cl);float low=smoothstep(uFl+.95,uFl+.15,p.y),pat=smoothstep(.40,.60,f*.55+f2*.45);
    hue=mix(.10+.30*pat*(.45+.55*low)+.30*cl,.50+.34*f2+.16*pat,smoothstep(.05,.5,mk));th=mix(.6,.97,mk);}
  else{  // 油污：灰不多，手碰得到的地方全是油印
    th*=.50;float sm=smoothstep(.44,.66,fb(q*vec2(6.,14.)+7.)*.6+f2*.4);hue=max(hue*.55,.10+.80*sm);}
  o=vec4(sat(th),sat(hue),b,mk);}`;


// 三款车共用同一批着色器：各自的脏法与配色走 uniform。写成宏的话，换一款车就得整批重编，头一次画又要一份份停下来现编
const DEFS = { ...ENVD, INTERIOR: 1 }, GRIME = { ash: [0, [0.100, 0.070, 0.034], [0.335, 0.325, 0.305], [0.175, 0.158, 0.135]], mud: [1, [0.075, 0.050, 0.031], [0, 0, 0], [0, 0, 0]], oil: [2, [0.026, 0.020, 0.0125], [0.250, 0.225, 0.190], [0.120, 0.090, 0.058]] };
const grimeU = (c, key) => { const [g, a, b, d] = GRIME[c.grime]; return { uGm: { value: g }, uSd: { value: key === 'sedan' }, uGc: { value: new Vector3(...a) }, uD0: { value: new Vector3(...b) }, uD1: { value: new Vector3(...d) } }; };
const TWOSIDED = new Set(['headliner', 'belt', 'leatherA', 'leatherB', 'suede', 'wood']); // 门板、椅背的边缘会从背后露出来
const trimM = (mat, u, m) => { const [c, i] = ICLS[mat], q = makeMat(FRAG, { ...DEFS, [c]: 1 }, { ...u, uMt: { value: i }, uFk: { value: new Vector2(FILM[mat] ?? (u.uGm && u.uGm.value > 1 ? 0.5 : mat === 'leatherB' ? 0.56 : 0.72), HOLD.has(mat) ? 0.52 : 1) } }, m, { side: FrontSide }); q.both = TWOSIDED.has(mat) || !!m.geo?.attributes.aE; return q; };
// 着色器先在后台编好，每批只备一次（记在 view 上：显卡重来时 view 是新的，自然重备）。车内的三款车共用一批（in）；车身分糊着泥的（mud，大G）和不糊泥的（dry）两批，开场那款用的早就编好了。
// 返回两个承诺：base 建车内场景就要用的几份，all 全部；v 编了几成。rush 有人在等了，剩下的一次全交出去。
// sip：编好的着色器头一回拿来画，显卡还要停下来现编一百来毫秒。挑画面静着的时候一次画一份（画一个看不见的点），没得画了返回 false
export function nurse(view, id = 'in') {
  const N = view.nursed || (view.nursed = {}), ext = id !== 'in', mud = id === 'mud'; if (N[id]) return N[id]; const r = view.renderer, U = { defines: DEFS, shared: view.U.shared }, kin = [], body = { geo: tri() }, full = { geo: tri(true) };
  const base = ext ? Promise.resolve() : raise(r, [[patchSeed([LOOK])]]), L = ext ? [[carSeed(view.U, mud, false), body], [carSeed(view.U, mud, true), full]] : [[['leatherA', 'carpet', 'chrome'].map((k) => trimM(k, {}, { org: [0, 0, 0], scl: 1 })), full], [propSeed(U), body], [toolSeed(U), { geo: toolBit() }], [bitSeed(U, ['crumb', 'clod', 'chip', 'butt']), { inst: true, geo: bitGeo() }]];
  const o = (N[id] = { v: 0, rush: false, base, all: base.then(() => raise(r, L, 8000, (v) => { o.v = v * 0.99; }, kin, () => o.rush)), sip() { const i = kin.findIndex((q) => isRipe(r, [q])); if (i < 0) return false; dot(r, kin.splice(i, 1)[0]); return true; }, /* 编完了，也都拿来画过一遍 */ get done() { return o.v === 1 && !kin.length; } }), end = () => { o.v = 1; }; o.all.then(end, end); return o;
}

// 换到这款车还得另备哪一批车身；用不着就是 null
export const coat = (view, key) => { const mud = (k) => CARS[k].grime === 'mud'; return mud(key) === mud(view.born) ? null : nurse(view, mud(key) ? 'mud' : 'dry'); };

let common = null;
// 皮革/胡桃木/地毯细节贴图三辆车共用
const shared3 = () => { const M = { repeat: true, aniso: 8 }, A = 'trim/assets/'; return common || (common = home(A).then(() => Promise.all(['leather_n', 'walnut', 'carpet_n', 'carpet_h'].map((n) => loadTex(A + n + '.jpg', M)))).catch((e) => { common = null; throw e; })); };
// 显卡丢了上下文：传过的图已经放掉，缓存作废，下次重新取
export const forget = () => { common = null; dropBits(); };
// 硬料的轮廓亮，差半毫米就看得出折角；皮面软，大面上差得多才管
// 圆环、旋钮每段都不到两厘米，再长的是方框的直边；门板上的皮贴着拉手、开关的底板，鼓一点就戳出来，不动
const HARD = [13, 0.25, 2, 0.02, true], SOFT = [10, 0.8, 1, 0.10, false], FLAT = [0, 0, 0, 0, true], CURVY = { chrome: HARD, piano: HARD, plastic: HARD, carbon: HARD, rubber: HARD, wood: HARD, gauge: HARD, leatherA: SOFT, leatherB: SOFT, suede: SOFT, belt: SOFT, piping: SOFT, decal: FLAT, screen: FLAT };
export async function fetchInt(key, cfg, n = 0, hurry) {
  const A = cfg.int, on = home(A), raw = (f, min) => on.then(() => loadBin(A + f, min)), tex = (f, o) => on.then(() => loadTex(A + f, o)), [T, bits, bin, px, pb, lit, dir, envT, ui, pl] = await Promise.all([shared3(), fetchBits(key, n), raw('int.bin'), raw('ipx.bin'), raw('iprobe.bin'), tex('int_light.jpg', { aniso: 4 }), tex('int_dir.jpg', { aniso: 4 }), tex('envi.jpg', { mip: false }), tex('ui.jpg', { aniso: 4 }), raw('plit.json', 40)]);
  const geo = parseGeo(bin); if (RICH.on) await soften(geo.meshes, (m) => { const q = CURVY[m.mat]; return q === SOFT && m.group.startsWith('door') ? null : q; }, hurry, TURNED[key]);
  return { key, cfg, T, geo, px: parseGeo(px), bits, pts: parsePoints(pb), lit, dir, envT, ui, plit: JSON.parse(utf8(new Uint8Array(pl))) };
}
// 取来没用上的一份：解开的图很占内存，马上放掉。共用的料子、车主的东西另有人管
export const toss = (d) => { for (const t of [d.lit, d.dir, d.envT, d.ui]) { t.dispose(); t.image?.close?.(); } };
// 大G 后排中间放下了扶手：把那块靠背接着往下延到座垫，不然扶手后面空着一截，直接看到后备箱
function reach(k) {
  if (k.key !== 'suv' || k.reach) return; k.reach = true; const go = (x, y, z) => { if (Math.abs(x) > 0.19 || y > 1.30 || y < 1.04 || z > -1.11 || z < -1.36) return 0; return 0.215 * ((1.30 - y) / 0.245) ** 1.5; };
  for (const m of [...k.geo.meshes, ...k.px.meshes]) { if (m.group !== 'cabin') continue; const P = m.pos, q = m.scl / 65535; for (let i = 0; i < P.length; i += 4) { const d = go(m.org[0] + P[i] * q, m.org[1] + P[i + 1] * q, m.org[2] + P[i + 2] * q); if (d) { P[i + 1] -= Math.round(d / q); P[i + 2] += Math.round(d * 0.28 / q); } } }
  const P = k.pts.P; for (let i = 0; i < P.length; i += 3) { const d = go(P[i], P[i + 1], P[i + 2]); if (d) { P[i + 1] -= d; P[i + 2] += d * 0.28; } }
}
// 一口气建完（换车时黑着灯，停一下看不出来）
export function buildInt(view, k) { for (const g = buildSteps(view, k); ;) { const r = g.next(); if (r.done) return r.value; } }
// 分段建：每个 yield 都可以歇一帧；交出来的若是函数，等它答 true 再往下走。wait：外面肯等，读回显卡就走异步
// 半路不建了（return），做出来的那些当场放掉
export function* buildSteps(view, k, wait = false) { const bin = []; let it = null; try { return (it = yield* build(view, k, wait, bin)); } finally { if (!it) for (const f of bin) f(); } }
function* build(view, k, wait, bin) {
  reach(k); if (wait) yield;
  const c = k.cfg, h = view.pack.h, cab = h.cabin, env = buildEnv(view.renderer, k.envT); bin.push(() => { env.dispose(); toss(k); for (const m of k.geo.meshes) m.geo.dispose(); /* 烘位置图时就传进显卡了，这时还没挂到车上 */ }); k.envT.dispose(); const V3 = (a) => ({ value: new Vector3(...a) });
  const sim = new DirtSim(view.renderer, k.geo.meshes.map((m) => ({ ...m, code: GROUP[m.group] })), k.lit, { size: view.simSize, look: Math.min(view.simSize, 2048), half: view.half, flow: false, later: true }); bin.push(() => sim.dispose()); while (sim.todo.length) { yield; sim.todo.shift()(); } yield; const mud = c.grime === 'mud', spl = new Splats(cab); bin.push(() => spl.dispose()); const draw = () => sim.makeLook(LOOK, { ...spl.u, uFl: { value: cab.floor_z }, uMudK: { value: c.mud }, uGr: { value: mud ? 1 : c.grime === 'oil' ? 2 : 0 } }, mud); if (!mud) draw(); yield;
  const zf = -cab.firewall_y, zr = -Math.min(cab.rear_y, 1.6), shared = { ...view.U.shared, tEnvPM: { value: env.pm }, tEnvC: { value: env.cube }, uBxL: V3([-cab.x_in - 0.04, cab.floor_z, zr]), uBxH: V3([cab.x_in + 0.04, cab.roof_in_z, zf]), uBxC: V3(c.cap), uEt: { value: new Vector4(1, 1, 1, 0) }, ...grimeU(c, k.key) };
  const u = { tMud: { value: view.pack.tMud || null }, tLit: { value: k.lit }, tDir: { value: k.dir }, tLea: { value: k.T[0] }, tWal: { value: k.T[1] }, tCar: { value: k.T[2] }, tCarH: { value: k.T[3] }, tUI: { value: k.ui }, uStar: { value: 0 }, uPow: { value: 0 }, uGloss: { value: 0 }, uStn: { value: 0 }, uMirY: { value: c.mirY }, uRoof: { value: cab.roof_in_z - 0.19 }, uSill: { value: new Vector2(cab.sill.x - 0.045, cab.sill.z + 0.01) }, uLA: V3(c.leaA), uTA: V3(c.thA), uLB: V3(c.leaB), uTB: V3(c.thB), uPipe: V3(c.pipe), uHead: V3(c.head), uCarp: V3(c.carpet), uSue: V3(c.suede), uUi: V3([0, 0, 0]), uSpk: { value: [0, 1].map((i) => new Vector3(...(c.spk[i] || [0, 0, -1]))) } }, meshes = []; bin.push(() => { for (const q of meshes) { q.geometry.dispose(); q.material.dispose(); q.removeFromParent(); } });
  const map = { cabin: 'body', bay: 'body', doorFL: 'doorFL', doorRL: 'doorRL', trunk: 'trunk' };
  for (const m of k.geo.meshes) {
    const mat = trimM(m.mat, { ...shared, ...u, uThin: { value: +thinK(m) }, uLb: { value: m.mat === 'leatherB' ? 1 : 0 }, uShell: { value: m.group === 'cabin' || m.group === 'bay' ? 1 : 0 }, tS: sim.state, tL: { value: sim.look.texture } }, m);
    const q = new Mesh(m.geo, mat); q.name = m.name; q.visible = false; bindRot(q); view.car.parts[map[m.group]].add(q); meshes.push(q); if (meshes.length % 24 === 0) yield;
  }
  const bvh = {}; for (const m of k.px.meshes) { yield; const B = new BVH(m, true); yield* B.grow(); bvh[m.group] = B; } yield;
  const probe = new Probe(view.renderer, sim, k.pts, wait); bin.push(() => probe.dispose()); if (probe.sync) { yield () => probe.got(); probe.proof(); yield; } const toolU = { defines: DEFS, shared }, props = new Props(view, k, toolU, bvh, true); bin.push(() => props.dispose()); yield* props.place(k.bits); const TN = { uLA: 'leaA', uTA: 'thA', uLB: 'leaB', uTB: 'thB', uPipe: 'pipe', uHead: 'head', uCarp: 'carpet', uSue: 'suede' };
  // 同款车不同车漆，内饰是另一套选配
  const tone = (n) => { const t = (c.tones || [])[n & 3] || {}; for (const q in TN) u[q].value.set(...(t[TN[q]] || c[TN[q]])); u.uUi.value.set(...(t.ui || [0, 0, 0])); { const a = t.leaA, m = a ? (a[0] + a[1] + a[2]) / 3 : 1; shared.uEt.value.set(...(a ? a.map((v) => 0.35 + 0.65 * Math.min(2.2, v / m)) : [1, 1, 1]), a ? 0.9 : 0); } }; tone(k.bits.n);
  // 每次重新开洗，泥都重新溅一遍
  // 大G 是甩进来的泥，另两台是烟灰与油渍；都是一摊一摊的，不铺满
  const splash = function* (cover, bits, wait, rnd) { const thin = bits ? 0.10 : mud ? 1 : 0.11; if (mud) { spl.roll(probe, cover, bits, rnd); draw(); sim.seed(thin); } else { const q = Splats.spots(probe, cover, bits, cab.floor_z, rnd); spl.hit = q.hit; sim.patch(q.B, thin); } yield; yield* spl.mark(probe, thin, wait); };
  // top：比这更高的点（顶棚）不算这一站的活，镜头也不往上带
  k.pts.h.st.forEach((q, b) => { if (c.cams && c.cams[q.id]) Object.assign(q, c.cams[q.id]); if (q.top) for (let i = 0; i < probe.count; i++) if (probe.P[i * 3 + 1] > q.top) probe.M[i] &= ~(1 << b); });
  let shown = false; const it = { sim, probe, u, meshes, tone, splash, cover: () => spl.cover, dress(b) { props.layout(b); tone(b.n); }, env, bvh, toolU, props, stations: k.pts.h.st, key: k.key, get shown() { return shown; }, show(v) { shown = v; for (const q of meshes) q.visible = v; props.show(v); },
    dispose() { for (const q of meshes) { q.geometry.dispose(); q.material.dispose(); q.removeFromParent(); } props.dispose(); spl.dispose(); sim.dispose(); probe.dispose(); env.dispose(); for (const t of [k.lit, k.dir, k.ui]) t.dispose(); } };
  return it;
}
