import { BackSide, BoxGeometry, BufferAttribute, BufferGeometry, CubeCamera, CustomBlending, DoubleSide, GLSL3, HalfFloatType, LinearFilter, LinearMipmapLinearFilter, Mesh, NoBlending, OneFactor, OneMinusSrcColorFactor, PlaneGeometry, PMREMGenerator, RGBAFormat, Scene, ShaderMaterial, Vector3, WebGLCubeRenderTarget } from 'three';
import { COMMON, ENV, HEX, ROOM } from './glsl.js';
import { SPILL } from './spill.js';

const panoM = (tex) => new ShaderMaterial({ glslVersion: GLSL3, side: BackSide, blending: NoBlending, uniforms: { t: { value: tex } }, vertexShader: 'out vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader: 'uniform sampler2D t;in vec3 d;out vec4 o;void main(){vec3 n=normalize(d);vec2 u=vec2(atan(n.z,n.x)/6.2831853+.25,asin(clamp(n.y,-1.,1.))/3.14159265+.5);u.x=fract(u.x);o=vec4((exp2(textureLod(t,u,0.).rgb*9.)-1.)/8.,1.);}' });
// 环境图的模糊工具每个渲染器只建一份：车外、车内、换车都用它，着色器只编一回
const PM = 256, gens = new WeakMap(), genOf = (r) => { let g = gens.get(r); if (!g) { gens.set(r, (g = new PMREMGenerator(r))); g._setSize(PM); g._allocateTargets().dispose(); } return g; };
export const envSeed = (r) => { const g = genOf(r); g.compileCubemapShader(); return [panoM(null), g._cubemapMaterial, g._blurMaterial]; };
// 环境图尺寸固定，这几个常量建图之前就定了
export const ENVD = { ENVMAP_TYPE_CUBE_UV: 1, CUBEUV_TEXEL_HEIGHT: (1 / (PM * 4)).toFixed(10), CUBEUV_TEXEL_WIDTH: (1 / (PM * 3)).toFixed(10), CUBEUV_MAX_MIP: Math.log2(PM).toFixed(1) };
// log 编码的全景 JPG -> 清晰 cubemap（带 mip）+ PMREM
export function buildEnv(renderer, tex, big = 512) {
  const cube = (size) => {
    const rt = new WebGLCubeRenderTarget(size, { type: HalfFloatType, format: RGBAFormat, generateMipmaps: true, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter }), m = panoM(tex);
    const s = new Scene(), g = new BoxGeometry(5, 5, 5); s.add(new Mesh(g, m)); new CubeCamera(1, 10, rt).update(renderer, s); m.dispose(); g.dispose(); return rt;
  };
  const sharp = cube(big), small = cube(PM), pm = genOf(renderer).fromCubemap(small.texture); small.dispose();
  return { cube: sharp.texture, pm: pm.texture, dispose() { sharp.dispose(); pm.dispose(); }, defines: ENVD };
}

const RV = 'uniform vec3 uOrg;uniform float uScl;out vec3 vW;out vec2 vU;out vec3 vN;void main(){vW=uOrg+position*uScl;vU=uv;vN=normal;gl_Position=projectionMatrix*viewMatrix*vec4(vW,1.);}';
const roomM = (U, tex, kind, org, scl) => {
    const frag = kind === 'lamps' ? 'c=vec3(1.,.985,.96)*(.06+26.*uLamp);' : kind === 'lampbox' ? 'c=vec3(.02)*(.2+uLamp*3.);' :
      // 自发光面（灯带/采光门）不随蜂巢灯明灭
      // 贴图是压缩过的：灰墙上的色块、暗处的方块用低几级的采样抹平（跟原样差得多的不采，免得窗边漏光），鲜艳的东西照旧取原样；
      // 抹平后的墙面再添一点批灰的细颗粒，凑近看不发虚
      'vec3 e0=texture(tRoom,vU).rgb,e1=texture(tRoom,vU,3.).rgb,e2=texture(tRoom,vU,4.7).rgb;float g0=dot(e0,vec3(.3,.55,.15)),g1=dot(e1,vec3(.3,.55,.15));vec3 q0=e0-g0,q2=e2-dot(e2,vec3(.3,.55,.15));q0=mix(q2,q0,smoothstep(.028,.075,max(length(q0),length(q2))));{float g2=dot(e2,vec3(.3,.55,.15)),k=.22*g0+.007,w1=exp(-pow((g1-g0)/k,2.)),w2=exp(-pow((g2-g0)/k,2.))*3.;g0=mix((g1*w1+g2*w2+g0*.3)/(w1+w2+.3),g0,smoothstep(.04,.16,g0));}c=unlog(g0+q0);{vec2 q=abs(vN.y)>.6?vW.xz:abs(vN.x)>abs(vN.z)?vW.zy:vW.xy;float px=length(fwidth(q));c*=1.+(vn(q*52.)-.5)*.13*sat(1.4-px*60.)+(vn(q*13.+7.)-.5)*.07*sat(1.4-px*16.);}float lm=dot(c,vec3(.3,.55,.15));c=mix(vec3(lm)*vec3(1.04,1.,.95),c,smoothstep(.01,.10,lm));float e=max(c.r,max(c.g,c.b));c*=mix(mix(.10,1.,uLamp),1.,smoothstep(1.2,2.4,e));';
    return new ShaderMaterial({ glslVersion: GLSL3, vertexShader: RV, fragmentShader: `precision highp float;in vec3 vW,vN;in vec2 vU;out vec4 o;${COMMON}uniform sampler2D tRoom;void main(){vec3 c;${frag}o=outc(c,1.);}`, uniforms: { ...U.shared, tRoom: { value: tex }, uOrg: { value: new Vector3(...org) }, uScl: { value: scl } } });
};
export const roomSeed = (U) => ['lamps', 'lampbox', ''].map((k) => roomM(U, null, k, [0, 0, 0], 1));
export const buildRoom = (geo, tex, U) => geo.meshes.map((m) => { const q = new Mesh(m.geo, roomM(U, tex, m.mat, m.org, m.scl)); q.matrixAutoUpdate = false; q.userData.kind = m.mat; return q; });

// 灯管周围的光晕：每根灯管一片朝向镜头的软边光片
export function buildGlow(U) {
  const W = HEX.R * Math.sqrt(3), S = Math.sqrt(3), E = new Map(), inn = (x, z) => Math.abs(x) <= HEX.x && z >= HEX.z0 && z <= HEX.z1;
  for (let i = -5; i <= 5; i++) for (let j = -5; j <= 5; j++) for (const o of [0, 0.5]) { const x = (i + o) * W, z = (j + o) * S * W; if (!inn(x, z)) continue; for (let k = 0; k < 6; k++) { const a = k * Math.PI / 3, nx = Math.cos(a), nz = Math.sin(a), mx = x + nx * W / 2, mz = z + nz * W / 2; E.set(`${Math.round(mx * 50)},${Math.round(mz * 50)}`, [mx - nz * HEX.R / 2, mz + nx * HEX.R / 2, mx + nz * HEX.R / 2, mz - nx * HEX.R / 2]); } }
  const L = [...E.values()], a = new Float32Array(L.length * 16), c = new Float32Array(L.length * 8), ix = []; L.forEach((e, i) => { for (let v = 0; v < 4; v++) { a.set(e, (i * 4 + v) * 4); c.set([v & 1 ? 1 : -1, v & 2 ? 1 : -1], (i * 4 + v) * 2); } ix.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 1, i * 4 + 3, i * 4 + 2); });
  const g = new BufferGeometry(); g.setAttribute('ab', new BufferAttribute(a, 4)); g.setAttribute('uv', new BufferAttribute(c, 2)); g.setIndex(ix);
  const m = new ShaderMaterial({ glslVersion: GLSL3, transparent: true, depthWrite: false, side: DoubleSide, blending: CustomBlending, blendSrc: OneFactor, blendDst: OneMinusSrcColorFactor, uniforms: { uLamp: U.shared.uLamp, uFade: U.shared.uFade }, vertexShader: `const float G=.13;in vec4 ab;out vec3 q;void main(){vec3 A=vec3(ab.x,${HEX.h.toFixed(3)},ab.y),B=vec3(ab.z,${HEX.h.toFixed(3)},ab.w),d=normalize(B-A),P=uv.y<0.?A:B,s=normalize(cross(d,P-cameraPosition)+1e-5);float l=.5*length(B-A)/G;q=vec3(uv.x,uv.y*(l+1.),l);gl_Position=projectionMatrix*viewMatrix*vec4(P+s*uv.x*G+d*uv.y*G,1.);}`,
    fragmentShader: 'precision highp float;uniform float uLamp,uFade;in vec3 q;out vec4 o;void main(){float d=length(vec2(q.x,max(abs(q.y)-q.z,0.))),e=max(1.-d*d,0.);o=vec4(vec3(1.,.985,.96)*(.20*exp(-10.*d*d)+.055)*e*e*uLamp*uFade,1.);}' });
  const q = new Mesh(g, m); q.frustumCulled = false; q.matrixAutoUpdate = false; q.renderOrder = 2; return q;
}

export function buildFloor(U, T) {
  const W = ROOM.x1 - ROOM.x0, D = ROOM.z1 - ROOM.z0, g = new PlaneGeometry(W, D);
  const u = { uWetF: { value: 0 }, uSoap: { value: 0 }, uMud: { value: 0 }, tFloor: { value: null }, tConc: { value: null }, tSpill: T.spill, tGrime: U.shared.tGrime, tBeads: U.shared.tBeads, tRefl: { value: T.black }, uReflK: { value: 0 }, uRes: U.shared.uRes };
  const mat = new ShaderMaterial({ glslVersion: GLSL3, defines: { ...U.defines }, uniforms: { ...U.shared, ...u }, vertexShader: 'out vec3 vW;out float vF;void main(){vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;vF=projectionMatrix[1][1]*.5;gl_Position=projectionMatrix*viewMatrix*w;}',
    fragmentShader: /* glsl */`precision highp float;in vec3 vW;in float vF;out vec4 o;${COMMON}${ENV}
#ifdef LITE
#define RFN 1
#else
#define RFN 3
#endif
uniform sampler2D tFloor,tConc,tGrime,tBeads,tRefl,tFoam,tLath,tSpill;uniform float uWetF,uSoap,uMud,uReflK;
void main(){vec2 p=vW.xz;vec3 L=unlog(texture(tFloor,vec2((p.x-(${ROOM.x0.toFixed(1)}))/${W.toFixed(2)},(${ROOM.z1.toFixed(1)}-p.y)/${D.toFixed(2)})).rgb)*mix(.12,1.,uLamp);
  vec3 cc=texture(tConc,p*.36).rgb;vec3 g=texture(tGrime,p*.31).rgb,g2=texture(tGrime,p*1.7).rgb;
  vec3 alb=mix(vec3(.165,.168,.175),vec3(.235,.235,.238),cc.r)*(.82+.3*g.g);float nk=smoothstep(3.6,1.3,distance(cameraPosition,vW)),g6=texture(tGrime,p*6.1+.2).r,c3=texture(tConc,mat2(.8,.6,-.6,.8)*p*2.9).r;alb*=1.+nk*((g6-.5)*.20+(c3-.57)*.34);
  // 排水沟篦子
  float ax=abs(abs(p.x)-1.55);float inl=step(abs(p.y-.2),4.6);float dr=smoothstep(.092,.086,ax)*inl;float fr=smoothstep(.112,.104,ax)*inl;
  float slw=fwidth(p.y*26.);float slot=mix(smoothstep(.33-.03-slw*.5,.33+.03+slw*.5,abs(fract(p.y*26.)-.5)),.34,smoothstep(.35,.9,slw))*smoothstep(.074,.068,ax);
  // 地坪分缝
  float jt=min(abs(fract(p.y/2.72+.18)-.5)*2.72,9.);jt=smoothstep(.006,.002,abs(jt));
  alb*=1.-.45*jt;
  float r=length(p*vec2(1.15,.42));float near=smoothstep(2.3,.9,r);
  vec3 gs=textureLod(tGrime,p*.31,3.2).rgb;float wn=gs.g*.92+g2.r*.08;float wet=smoothstep(1.00-uWetF*1.05,1.24-uWetF*.86,wn*.62+near*.62+uWetF*.05);wet=max(wet,near*uWetF*.75);
  float pn=textureLod(tGrime,p*.115+.4,2.6).g;float pud=.8*smoothstep(.46,.68,pn+near*.16)*smoothstep(.5,.95,wet);
  // 泥水/泡沫流向排水沟
  vec2 su=p/vec2(${SPILL.x.toFixed(2)},${SPILL.z.toFixed(2)})*.5+.5;vec4 sl=texture(tSpill,su)*step(0.,su.x)*step(su.x,1.)*step(0.,su.y)*step(su.y,1.);
  float st=texture(tGrime,vec2(p.y*.50+(g.r-.5)*.10,abs(p.x)*.27-uTime*.012)).r*.66+g2.g*.34;float run=smoothstep(.34,.76,st)*smoothstep(2.1,1.2,abs(p.x))*smoothstep(2.9,2.3,abs(p.y));
  vec3 mud=vec3(.17,.135,.095);alb=mix(alb,mud,run*uMud*.34);
  alb*=mix(1.,.46,wet);
  float sh=textureLod(tGrime,vec2(abs(p.x)*.9-uTime*.004,p.y*.9),2.2).g*.72+textureLod(tGrime,p*3.1,1.5).r*.28;float sq=sh+near*.35-(1.02-uSoap*.55);float fbub=texture(tFoam,p*11.).b*.5+texture(tFoam,mat2(.8,.6,-.6,.8)*p*7.3+.3).b*.5;fbub=mix(fbub,.5,smoothstep(1.5,4.5,distance(cameraPosition,vW)));float so=(smoothstep(-.02,.30,sq+(fbub-.5)*.16)*.8+smoothstep(.12,.34,sq)*.2)*uSoap*.30*(.45+.75*fbub)*smoothstep(3.1,1.7,length(p*vec2(1.,.62)));
  alb=mix(alb,vec3(.80,.82,.84)*(.75+.4*fbub),so*.72);
  // 泥水：一层浑黄的水膜往排水沟漫，厚处不透明、表面带细波，退去后留一层泥沙。
  // 水有表面张力：边缘是圆滑的舌头，外面散着几颗小水珠，膜外先洇开一圈湿。形状只用平滑噪声，颗粒只进颜色，否则边缘会毛成锯齿
  float ws=.5,w3=.5,md=0.,mwt=0.,mwo=0.;if(sl.b+sl.g>.004){float sd=sign(1.55-abs(p.x));vec2 q=p+(vec2(vn(p*4.7),vn(p*4.7+17.))-.5)*.20;md=vn(q*7.3)*.52+vn(q*17.+3.)*.31+vn(q*39.+7.)*.17-.5;
   ws=vn(vec2(p.y*7.,abs(p.x)*2.6-uTime*.55*sd))*.55+vn(vec2(p.y*19.+4.,abs(p.x)*7.-uTime*1.5*sd))*.45;w3=vn(vec2(p.y*23.,abs(p.x)*9.-uTime*1.9));
   float mw0=sl.b*1.25+(ws-.55)*.10*smoothstep(0.,.25,sl.b),wd=smoothstep(0.,.10,sl.b);mwt=mw0+md*1.05*wd*(1.-.75*smoothstep(.45,1.,sl.b));mwt=max(mwt,.24*smoothstep(.80,.90,vn(p*31.+q*4.))*smoothstep(.015,.05,sl.b));mwo=smoothstep(.0,.13,mwt+.055*wd);}
  float mwc=smoothstep(.10,.145,mwt),mwk=smoothstep(.13,.80,mwt+(ws-.55)*.30*mwc),mwe=mwc*(1.-smoothstep(.14,.215,mwt));
  alb=mix(alb,mud*(.44+.36*g6),smoothstep(.16,.62,sl.g*1.1+md*.95*smoothstep(0.,.12,sl.g))*.46*(1.-dr));alb*=1.-.34*mwo*(1.-wet)*(1.-mwc);alb=mix(alb,mix(vec3(.122,.092,.064),vec3(.072,.053,.037),mwk)*(.82+.40*ws)*(.86+.28*g6),mwc*mix(.62,.95,mwk));alb*=1.-.17*mwe;wet=max(wet,mwo*.9);pud=max(pud,mwc*.62);
  // 积沫：一堆堆鼓起来的沫，边顺着沫团收成圆弧；外圈是一层半透明的细泡，底下压着湿影
  float lw=log2(max(length(dFdx(p)),length(dFdy(p)))*1024.+1e-4),lh=.57,ff=0.,ft=0.,fz=0.;vec3 Nf=vec3(0.,1.,0.);if(sl.a>.006){
    vec3 l1=textureLod(tLath,p*2.1,max(0.,lw+1.07)).rgb,l2=textureLod(tLath,p.yx*5.3+.31,max(0.,lw+2.41)).rgb;lh=.60*l1.b+.40*l2.b;
    // 沫团贴图里存的是法线，乘回每米的坡度；沫高的坡度用两厘米的差分
    vec2 gl=((l1.rg*2.-1.)*vec2(-1.,1.)*1.26+((l2.rg*2.-1.)*vec2(-1.,1.)).yx*2.12)*24.;const vec2 TS=vec2(.02)/(2.*vec2(${SPILL.x.toFixed(2)},${SPILL.z.toFixed(2)}));
    vec2 ga=vec2(textureLod(tSpill,su+vec2(TS.x,0.),0.).a-textureLod(tSpill,su-vec2(TS.x,0.),0.).a,textureLod(tSpill,su+vec2(0.,TS.y),0.).a-textureLod(tSpill,su-vec2(0.,TS.y),0.).a)*25.;
    float k=.44*smoothstep(.01,.14,sl.a),e=sl.a+(lh-.57)*k,t=sat((e-.17)/.34),pf=t*(2.-t);vec2 gz=(ga+gl*k)*(2.-2.*t)*step(1e-4,t)/.34*(.012+.016*lh)+gl*.011*pf;Nf=normalize(vec3(-gz.x,1.,-gz.y));
    ff=smoothstep(.0,.16,t);ft=pf;fz=smoothstep(.015,.15,e)*(1.-ff)*mix(smoothstep(.42,.70,fbub),.45,smoothstep(1.8,4.2,distance(cameraPosition,vW)));
    float sd=smoothstep(.10,.30,textureLod(tSpill,su-vec2(.006,.010)/vec2(${(SPILL.x * 2).toFixed(2)},${(SPILL.z * 2).toFixed(2)})*2.2,0.).a+(lh-.57)*k);alb*=1.-.36*max(sd,smoothstep(.06,.2,e)*.6)*(1.-ff);wet=max(wet,smoothstep(.0,.12,sl.a)*.9);}
  alb=mix(alb,vec3(.055),dr);alb=mix(alb,vec3(.004),slot*dr);alb=mix(alb,vec3(.30),(fr-dr));
  vec3 V=normalize(cameraPosition-vW);vec2 rp=(textureLod(tBeads,p*.55+uTime*.02,3.6).rg+textureLod(tBeads,p*.37-uTime*.017,3.2).rg-1.)*.05*wet*(1.-.80*pud);rp+=vec2(ws-.5,w3-.5)*.075*mwc;
  float mic=(g2.r-.5)*.032;vec3 N=normalize(vec3(rp.x+mic*(1.-pud),1.,rp.y+mic*(1.-pud)));vec3 R=reflect(-V,N);hxD=length(fwidth(R));
  float F=.04+.96*pow(1.-sat(dot(V,N)),5.);float ro=mix(.32,.17,wet);ro=mix(ro,.03,pud);float shd=sat(dot(L,vec3(.34))*1.6);
  vec3 sp=mix(envR(vW,R,ro),envS(vW,R,0.),pud)+vec3(1.,.985,.96)*hexL1(vW,R,ro*.55+.012)*42.;
  sp*=mix(.12+.88*shd,1.,uReflK*.6);
  // 车的倒影：反射光走到车身有多远就糊多开，轮胎落地处清楚，越往上的部位越淡越散
  vec4 rf=vec4(0.);{float cd=distance(cameraPosition,vW),t=length(max(abs(p)-vec2(.90,2.20),0.))/max(length(R.xz),.25)+.05,rs=float(textureSize(tRefl,0).y),rd=max(t*mix(mix(.30,.17,wet),.020,pud),.012)/(t+cd)*vF*rs;
  vec2 u0=gl_FragCoord.xy/uRes,rw=(textureLod(tBeads,p*.21+uTime*.006,4.5).rg+textureLod(tBeads,p*.47-uTime*.005,4.).rg-1.)*vec2(.030,.050)*(.35+.65*wet)*sat(t/(t+cd)*2.6)+N.xz*vec2(.02,.03)*mwc;
  float lo=clamp(log2(max(rd*.8,1.)),.6,5.2),sr=rd*2.4/rs,sw=0.;for(int i=-RFN;i<=RFN;i++){float k=float(i)/float(RFN),w=exp(-k*k*1.8);rf+=w*textureLod(tRefl,u0+rw+vec2(0.,k*sr),lo);sw+=w;}rf/=sw;}
  rf.rgb/=max(rf.a,.02);{float m=max(rf.r,max(rf.g,rf.b));vec3 rc=rf.rgb*(m*m*3.2+.02);rc=mix(vec3(dot(rc,vec3(.3,.59,.11))),rc,mix(.50,.90,pud));sp=mix(sp,rc,rf.a*uReflK);}
  vec3 c=alb*L+sp*F*mix(.45,1.15,wet)*(1.-so*.8)*(1.-slot*dr);
  if(ff+fz>.003){vec3 fc=mix(vec3(.90,.92,.94),vec3(.52,.44,.34),sl.g*.75);float kf=max(0.,dot(Nf,normalize(vec3(.30,.78,.55)))),cv=smoothstep(.20,.75,lh);
  vec3 lf=fc*(L*.80+.03*uLamp)*(.36+.74*kf)*mix(.76,1.05,cv)*mix(.90,1.,ft)*(.93+.14*fbub);lf*=1.+.7*smoothstep(.34,.9,lf.g);c=mix(c,lf+vec3(1.)*hexL2(vW,reflect(-V,Nf),.2)*.12*uLamp,max(ff,fz*.55)*(1.-slot*dr)*(1.-dr*.55));}
  o=outc(c,1.);}` });
  const m = new Mesh(g, mat); m.rotation.x = -Math.PI / 2; m.position.set((ROOM.x0 + ROOM.x1) / 2, 0, (ROOM.z0 + ROOM.z1) / 2); m.updateMatrix(); m.matrixAutoUpdate = false; m.userData.u = u; return m;
}

// 十年积灰的静态样貌：R 厚度 G 色相(浅灰->泥褐) B 青苔/霉 A 手写与爪印
export const EXT_LOOK = /* glsl */`
uniform sampler2D tDecal;uniform vec4 uWs;uniform float uHs,uMudK;  // 风挡下沿 z,y -> 上沿 z,y；车高比例；泥量
void main(){vec4 P=texture(tP,v);if(P.a<.1){o=vec4(.8,.3,0.,0.);return;}vec3 p=P.xyz,n=normalize(texture(tN,v).xyz);float ao=texture(tAO,v).r;float up=n.y,sx=abs(n.x);
  vec2 q=abs(up)>.7?p.xz:(sx>abs(n.z)?p.zy:p.xy);float col=sx>abs(n.z)?p.z:p.x;
  float f=fb(q*2.3+3.),f2=fb(q*9.+40.),f3=fb(q*31.);
  float py=p.y*uHs,low=smoothstep(.78,.18,py+(f-.5)*.35);
  // 雨水反复冲刷留下的竖向泪痕
  float vert=1.-smoothstep(.35,.75,abs(up));float s1=fb(vec2(col*26.,p.y*1.1)),s2=fb(vec2(col*70.+9.,p.y*2.3));float streak=smoothstep(.44,.66,s1*.62+s2*.38)*vert;
  float th=.50+.34*smoothstep(.2,.95,up)+.30*(f-.5)+.22*(f2-.5)+low*.35-streak*.34;
  float mudspl=smoothstep(.56-.08*(uMudK-1.),.70-.05*(uMudK-1.),f2*.55+f3*.45+low*.16)*smoothstep(0.,.5/uMudK,low);th+=mudspl*.3;
  float hue=.20+.45*(f-.35)+low*.55+mudspl*.4+streak*.20+(1.-ao)*.55;
  // 接缝霉绿：低 AO 且潮湿朝上/雨刮槽/窗框下沿
  float cav=1.-smoothstep(.25,.72,ao);float cowl=smoothstep(.16,.02,distance(p.zy,uWs.xy))*step(abs(p.x),.85);
  float moss=smoothstep(.40,.66,fb(q*13.+7.)*.62+cav*.42+cowl*.32-.12)*(cav+cowl*.8);
  // 风挡雨刮扇形
  float dec=0.;
  if(up>.55){vec2 u=vec2((p.x+1.)/2.,(p.z+2.7)/5.4);dec=texture(tDecal,vec2(u.x*.5,u.y)).r;}
  
  // 雨刮扫过的两片扇形：积灰更薄，边缘堆一道灰线
  vec2 wd=normalize(uWs.zw-uWs.xy),wn=vec2(-wd.y,wd.x);wn*=sign(wn.y);float wz=-dot(p.zy-uWs.xy,wd),wl=distance(uWs.xy,uWs.zw);
  if(dot(n.zy,wn)>.80&&abs(dot(p.zy-uWs.xy,wn))<.20&&-wz>-.02&&-wz<wl*.98)for(int i=0;i<2;i++){float rm=min(.585,wl*.86);vec2 d=vec2(p.x-(i==0?.52:-.06),wz);float R=length(d),A=atan(d.x,-d.y);float in_=smoothstep(.10,.115,R)*smoothstep(rm,rm-.01,R)*smoothstep(-1.42,-1.38,A)*smoothstep(.12,.08,A);float ln=vn(vec2(R*150.,A*2.));th=mix(th,th*.42+.14*(ln-.5),in_*.85);th+=.30*exp(-pow((R-rm)/.008,2.))*smoothstep(-1.45,-1.35,A)*smoothstep(.15,.05,A);}
  // 屋檐式滴痕：侧窗、车门上沿往下拖
  // 鸟粪
  float bd=0.;for(int i=0;i<9;i++){vec2 r=h22(vec2(float(i),3.7));vec2 c=vec2((r.x-.5)*1.3,mix(-2.3,2.2,r.y));float d=length((p.xz-c)*vec2(1.,.75))-.018-.02*h11(float(i));d+=(f3-.5)*.03;bd=max(bd,smoothstep(.012,0.,d)*step(.5,up));}
  th+=bd*.5;hue=mix(hue,-.6,bd);
  // 刚从泥地里开出来：整车糊满，越靠下越厚，车顶和玻璃是甩上去的一层
  if(uMudK>1.3){float z=smoothstep(1.42,.42,py+(f-.5)*.55);hue=mix(.34+.45*smoothstep(.42,.62,f2*.6+f*.4),1.,z);th=max(th,.62+.38*z)-streak*.10*(1.-z);moss=0.;if(up>.55)hue=max(hue,.55+.5*(f-.4));o=vec4(sat(th),sat(hue),0.,0.);return;}
  o=vec4(sat(th),sat(hue+.0),sat(moss),dec);if(bd>.4)o.g=0.;}
`;
// 轮子：胎侧灰褐老化 + 泥，轮毂上放射状的刹车粉与锈
export const WHEEL_LOOK = /* glsl */`
uniform float uMudK;
void main(){vec4 P=texture(tP,v);if(P.a<.1){o=vec4(.8,.4,0.,0.);return;}vec3 p=P.xyz,n=normalize(texture(tN,v).xyz);vec2 q=abs(n.x)>.6?p.zy:vec2(p.x+p.z,p.y);
  float f=fb(q*7.+3.),f2=fb(q*24.+40.),f3=fb(q*70.);float low=smoothstep(.42,.05,p.y);
  float th=.52+.42*(f-.5)+.45*(f2-.5)+.22*(f3-.5)+low*.34*uMudK+.20*smoothstep(.2,.9,n.y);float clod=smoothstep(.55,.68,f2*.6+f3*.4+low*.12*uMudK);th+=clod*.28;
  float hue=.30+.6*(f-.4)+low*.30+clod*.45*uMudK;if(P.a<1.5)hue+=.10;float moss=smoothstep(.60,.75,fb(q*17.+9.))*.35*step(P.a,1.5);
  if(uMudK>1.3){th=.85+.2*f;hue=.80+.4*f2;moss=0.;}
  o=vec4(sat(th),sat(hue),moss,0.);}
`;
export function decalCanvas() {
  const c = document.createElement('canvas'); c.width = 1024; c.height = 1024; const x = c.getContext('2d');
  x.fillStyle = '#000'; x.fillRect(0, 0, 1024, 1024); x.globalCompositeOperation = 'lighter';
  // 左半 = 俯视(R)：x∈[-1,1]→0..512, z∈[-2.7,2.7]→底..顶；右半 = 左侧面(G)：车头在左
  const paw = (cx, cy, s, a) => { x.save(); x.translate(cx, cy); x.rotate(a); x.fillStyle = 'rgba(210,0,0,1)'; x.beginPath(); x.ellipse(0, 0, 4.6 * s, 3.1 * s, 0, 0, 7); x.fill(); for (let k = -1.5; k < 2; k++) { x.beginPath(); x.ellipse(k * 2.7 * s, -(4.9 - Math.abs(k) * 1.1) * s, 1.2 * s, 1.25 * s, 0, 0, 7); x.fill(); } x.restore(); };
  let px = 120, py = 150, a = 2.5; for (let i = 0; i < 26; i++) { a += Math.sin(i * 1.7) * .16 + .025; const s = i % 2 ? 1 : -1; paw(px + Math.cos(a) * 9 * s, py + Math.sin(a) * 9 * s, .95, a); px += Math.sin(a) * 24; py -= Math.cos(a) * 14 * -1; if (px > 470 || px < 40) a = -a; if (py > 960) break; }
  return c;
}

// 门上「洗我」：多层由宽到窄叠描，近似距离场；着色器据此切出槽和两侧灰脊
export function textCanvas() {
  const c = document.createElement('canvas'); c.width = 1024; c.height = 512; const x = c.getContext('2d'); x.fillStyle = '#000'; x.fillRect(0, 0, 1024, 512); x.lineCap = x.lineJoin = 'round';
  const S = [[70, [[[1.2, 1], [2.3, 2.1]], [[.5, 3.6], [1.6, 4.4]], [[.6, 8.4], [1.4, 7.2], [2.3, 5.6]], [[4.7, .7], [4.3, 1.8], [3.6, 2.9]], [[4.2, 2.1], [8.7, 1.8]], [[6.3, .1], [6.25, 4.5]], [[3.1, 4.7], [9.5, 4.4]], [[5.2, 4.7], [4.9, 6.8], [4.2, 8], [3, 9]], [[6.9, 4.6], [6.8, 7.8], [7.2, 8.6], [8.8, 8.7], [9.4, 8.2], [9.5, 7.1]]]],
    [540, [[[3.9, .5], [2.8, 1.2], [1.2, 1.7]], [[.3, 3.6], [9.4, 3.1]], [[2.7, 1.4], [2.8, 8.3], [2.4, 8.8], [1.5, 8]], [[.4, 6.6], [2.6, 5.9], [4.7, 5]], [[5.4, .3], [5.7, 3], [6.5, 5.8], [7.8, 8], [9.3, 8.9], [9.7, 7.1]], [[8.5, 4.5], [7.2, 6.6], [4.5, 9]], [[7.5, .8], [8.7, 1.9]]]]];
  const N = 14; for (let k = 0; k < N; k++) { const f = (k + 1) / N, v = Math.round(255 * f); x.strokeStyle = `rgb(${v},${v},${v})`; x.lineWidth = 62 * (1 - k / N) + 3; for (const [ox, G] of S) for (const st of G) { const q = st.map(([u, w]) => [ox + u * 40 + Math.sin(u * 3 + w * 2) * 3, 44 + w * 42 + Math.cos(u * 2 + w * 3) * 4]); x.beginPath(); x.moveTo(...q[0]); for (let i = 1; i < q.length - 1; i++) x.quadraticCurveTo(...q[i], (q[i][0] + q[i + 1][0]) / 2, (q[i][1] + q[i + 1][1]) / 2); x.lineTo(...q[q.length - 1]); x.stroke(); } }
  return c;
}
