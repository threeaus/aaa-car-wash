import { AddEquation, BufferAttribute, BufferGeometry, CustomBlending, DoubleSide, DynamicDrawUsage, GLSL3, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, OneFactor, OneMinusSrcAlphaFactor, PlaneGeometry, ShaderMaterial, Vector3 } from 'three';
import { COMMON, ROOM } from './glsl.js';

const PRE = { transparent: true, depthWrite: false, blending: CustomBlending, blendEquation: AddEquation, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor };
const mark = (m) => { m.rct = true; return m; };
export const MIST = 0, DROP = 1, BLOB = 2, DUST = 3, GOO = 4, STREAM = 5;

// 雾和水花都是薄片，直接插进车身会被切出一道硬边：离车壳多近，就按近的程度化开
const OCC = `uniform highp sampler3D tMac;uniform vec3 uMac0,uMac1;float occ(vec3 p){vec3 q=(p-uMac0)*uMac1;return smoothstep(-.055,.005,textureLod(tMac,q,0.).w*.2-.06-length(max(abs(q-.5)-.5,0.)/uMac1));}`;
const occU = () => ({ tMac: { value: null }, uMac0: { value: new Vector3() }, uMac1: { value: new Vector3(1, 1, 1) } });
export class Particles {
  constructor(U, max = 640) {
    this.max = max; this.n = 0; this.p = [];
    const g = new InstancedBufferGeometry(), q = new PlaneGeometry(1, 1); g.setAttribute('position', q.attributes.position); g.setAttribute('uv', q.attributes.uv); g.setIndex(q.index);
    const at = (k, s) => { const a = new InstancedBufferAttribute(new Float32Array(max * s), s); a.setUsage(DynamicDrawUsage); g.setAttribute(k, a); return a; };
    this.A = at('iA', 4); this.B = at('iB', 4); this.C = at('iC', 4); g.instanceCount = 0; this.g = g;
    this.mat = mark(new ShaderMaterial({ glslVersion: GLSL3, ...PRE, side: DoubleSide, defines: U.defines.HI ? { HI: 1 } : {}, uniforms: { ...U.shared, ...occU() }, // 水珠按速度方向摆放，手性会翻，必须双面
      vertexShader: `uniform vec2 uRes;in vec4 iA,iB,iC;out vec2 u,uu;out vec4 c;out vec3 vP;out float fy;flat out float ty,sd,ag,as_;void main(){u=uv*2.-1.;fy=1.;c=iC;ag=iB.y;as_=iB.x/max(iA.w,1e-4);ty=floor(iB.w);sd=fract(iB.w);vec4 m=viewMatrix*vec4(iA.xyz,1.);vec2 q=position.xy;uu=u;
        if(ty==1.){vec3 v=mat3(viewMatrix)*iB.xyz;float s=length(v.xy);vec2 d=s>1e-3?v.xy/s:vec2(0.,1.);
        #ifdef HI
        float len=iA.w*1.25+min(s*.0062,.055)
        #else
        float len=iA.w+min(s*.026,.20)
        #endif
        ,wm=max(iA.w,-3.6*m.z/(projectionMatrix[1][1]*uRes.y));c.a*=iA.w/wm;m.xy+=d*q.y*len+vec2(-d.y,d.x)*q.x*wm;}
        else if(ty>=4.){vec4 g=viewMatrix*vec4(iA.x,iA.y-(.5-q.y)*iB.x,iA.z,1.);g.x+=q.x*iA.w;m=g;}
        else{if(ty==0.)q*=vec2(1.30,.60+.40*fract(sd*7.));float a=sd*6.283+iB.x;mat2 r=mat2(cos(a),sin(a),-sin(a),cos(a));vec2 e=r*q*iA.w;m.xy+=e;uu=r*u;if(ty!=2.)fy=iA.y+dot(viewMatrix[1].xy,e);}
        gl_Position=projectionMatrix*m;float z=min(m.z+(ty==0.?.065+iA.w*.45:ty==3.?.02+iA.w*.42:ty>=4.?.012:.005),-.06);gl_Position.z=(projectionMatrix[2][2]*z+projectionMatrix[3][2])/-z*gl_Position.w;vP=cameraPosition+m.xyz*(z/m.z)*mat3(viewMatrix);}`,
      fragmentShader: `precision highp float;in vec2 u,uu;in vec4 c;in vec3 vP;in float fy;flat in float ty,sd,ag,as_;out vec4 o;${COMMON}${OCC}uniform sampler2D tFoam,tGrime;void main(){float r=dot(u,u);float a;vec3 k=c.rgb;
        if(ty==5.){  // 泥水柱：从车身下沿一直落到地面，越往下越散
          float v=(1.-u.y)*.5,L=as_*.5,x=u.x+(vn(vec2(v*L*.55-uTime*3.+sd*50.,sd*9.))-.5)*.55*v,w=mix(.92,.55,v)*(.6+.5*vn(vec2(v*L*.8-uTime*9.,sd*31.)))*mix(.30,1.,smoothstep(0.,.10,v))*mix(.25,1.,smoothstep(1.,.90,v));float bk=smoothstep(.12+.36*v,.42+.36*v,vn(vec2(x*1.6+sd*7.,v*L*.7-uTime*13.))*.6+vn(vec2(x*4.,v*L*1.9-uTime*24.+sd*5.))*.4);
          a=smoothstep(w,w*.35,abs(x))*mix(1.,bk,smoothstep(.0,.35,v))*c.a*smoothstep(0.,.05,v)*smoothstep(1.,.94,v);if(a<.01)discard;k*=.70+.75*smoothstep(-.5,.4,-x)*(.4+.6*bk);vec4 q=outc(k*(.25+.75*uLamp),1.);o=vec4(q.rgb*a,a);return;}
        if(ty==4.){  // 挂在下边缘的泡沫：上端铺开、中段收细、底部坠成一滴；ag=1 挂着，0 已断开
          float v=(1.-u.y)*.5,wv=(vn(vec2(v*as_*1.6+sd*40.,sd*9.))-.5)*.22,x=u.x+wv*smoothstep(0.,.3,v)*(1.-v);float yb=(1.-v)*as_*2.;float R=.62;
          float body=mix(mix(.16,1.15,ag*exp(-v*as_*1.5)),.40,smoothstep(.0,.9,v))*mix(smoothstep(0.,.7,v),1.,ag);float dB=length(vec2(x,yb-R))-R,dN=abs(x)-body;if(yb<R)dN=1.;float h=clamp(.5+.5*(dN-dB)/.42,0.,1.);float d=mix(dN,dB,h)-.42*h*(1.-h);
          float px=max(fwidth(d),.02);a=smoothstep(px,-px,d)*c.a*mix(1.,smoothstep(.0,.30/max(as_,1.),v),ag);if(a<.01)discard;vec3 f=texture(tFoam,vec2(u.x*.10,v*as_*.10)+sd*3.).rgb;float nx=x/max(.25,yb<R*2.?sqrt(max(.05,1.-pow((yb-R)/R,2.)))*R:body);
          k*=(.62+.30*sat(.5-nx*.35)+.22*smoothstep(R*2.,0.,yb)*sat(.6-nx*.4))*(.80+.36*f.b)+(f.g-.5)*.18;k*=mix(1.,.80,smoothstep(.55,1.,abs(nx)));k*=1.+.6*smoothstep(.40,.85,k.g);vec4 q=outc(k*(.25+.75*uLamp),1.);o=vec4(q.rgb*a,a);return;}
        if(r>1.)discard;
        if(ty==1.){
          #ifdef HI
          // 水珠：头圆尾细，身子半透明，一侧有一点很亮的反光，交给泛光去晕开
          float h=u.y,x=u.x/mix(.22,1.,smoothstep(-1.,.45,h)),w=1.-x*x;if(w<=0.)discard;a=c.a*smoothstep(0.,.55,w)*smoothstep(-1.,.10,h)*smoothstep(1.,.72,h);float g=fract(sd*17.3);a*=mix(.42,1.,g);k*=.34+.70*smoothstep(.45,1.,w)*(.55+.45*x)+(.9+5.5*g*g*g)*exp(-((x-.30)*(x-.30)*9.+(h-.50)*(h-.50)*11.))*step(.5,dot(c.rgb,vec3(.33)));
          #else
          float w=1.-u.x*u.x;a=c.a*w*smoothstep(1.,.2,abs(u.y));k*=.55+.9*smoothstep(.2,.9,w)*step(0.,u.x+.2);
          #endif
        }
        else if(ty==2.){vec2 s2=vec2(sd*7.3,sd*3.1);float n=texture(tFoam,u*.12+s2).b,g=vn(u*1.9+s2*9.),h=vn(u*4.3-s2*5.);float d=length(u*vec2(1.,1.25+.5*sd))+(g-.5)*.95+(h-.5)*.45;a=c.a*smoothstep(.66,.44,d)*(.78+.3*n);k*=(.56+.40*sat(.5+.62*uu.y-.22*uu.x+(g-.5)*.8))*(.86+.28*n);}
        else{vec2 w=u*vec2(.19,.13);float n=texture(tGrime,w+sd*3.7).g*.62+texture(tGrime,w*2.6+sd*7.1).r*.52;float r2=r+(.55-n)*1.5,th=mix(.16,.60,ag);a=c.a*1.25*smoothstep(1.,.05,r2)*smoothstep(1.,.0,r)*1.35*smoothstep(th,th+.42,n+.16*(1.-r))*smoothstep(0.,.15,fy);if(ty==0.&&a>.002)a*=(1.-occ(vP))*(1.-.55*occ(vP+normalize(vP-cameraPosition)*.10));}  // 贴近地面处化开，不被地面切出一道平边
        vec4 q=outc(k*(.25+.75*uLamp),1.);o=vec4(q.rgb*a,a);}` }));
    this.mesh = new Mesh(g, this.mat); this.mesh.frustumCulled = false; this.mesh.renderOrder = 20;
  }
  add(o) { if (this.p.length < this.max) this.p.push(o); }
  mist(p, v, s, a, life, col = [1.0, 1.03, 1.08]) { this.add({ t: MIST, p: [...p], v: [...v], s, g: 0.25, dr: 2.6, gr: s * 2.6, a, life, age: 0, c: col, sd: Math.random(), w: (Math.random() - 0.5) * 0.8 }); }
  drop(p, v, s, col, a = 0.8, life = 0.7) { this.add({ t: DROP, p: [...p], v: [...v], s, g: 9.8, dr: 0.5, gr: 0, a, life, age: 0, c: col, sd: Math.random() }); }
  blob(p, v, s, life) { this.add({ t: BLOB, p: [...p], v: [...v], s, g: 5.2, dr: 1.6, gr: s * 0.5, a: 0.95, life, age: 0, c: [0.92, 0.94, 0.97], sd: Math.random(), w: 1 }); }
  goo(p, w, len, hang, v, sd) { const q = { t: GOO, p: [...p], v: v ? [...v] : [0, 0, 0], s: w, len, hang, g: hang ? 0 : 9.8, dr: 0, gr: 0, a: 0.97, life: hang ? 1e9 : 1.2, age: 0, c: [0.80, 0.82, 0.85], sd: sd ?? Math.random() }; this.add(q); return q; }
  stream(p, w, len, life, k = 1) { this.add({ t: STREAM, p: [...p], v: [0, 0, 0], s: w, len, g: 0, dr: 0, gr: 0, a: 0.55 + 0.4 * k, life, age: 0, c: [0.24 - 0.10 * k, 0.178 - 0.08 * k, 0.122 - 0.062 * k], sd: Math.random() }); }
  dust(p, v, s, a, life) { this.add({ t: DUST, p: [...p], v: [...v], s, g: 0.1, dr: 2, gr: s * 1.8, a, life, age: 0, c: [0.42, 0.36, 0.28], sd: Math.random(), w: 0.4 }); }
  update(dt) {
    const { A, B, C } = this; let n = 0;
    for (let i = this.p.length - 1; i >= 0; i--) {
      const q = this.p[i]; q.age += dt;
      const hit = q.p[1] < 0.004 && (q.t === DROP || q.t === GOO || q.t === BLOB); if (hit && this.land) this.land(q);
      if (q.age >= q.life || hit || q.kill) { this.p[i] = this.p[this.p.length - 1]; this.p.pop(); continue; }
      const k = Math.exp(-q.dr * dt); q.v[0] *= k; q.v[1] = q.v[1] * k - q.g * dt; q.v[2] *= k; for (let a = 0; a < 3; a++) q.p[a] += q.v[a] * dt; q.s += q.gr * dt;
    }
    for (const q of this.p) {
      const f = q.age / q.life, al = q.t === DROP || q.t === GOO ? 1 : q.t === STREAM ? Math.min(1, f * 7, (1 - f) * 3.5) : q.t === BLOB ? Math.min(1, f * 6) * (1 - f * f * 0.5) : Math.min(1, f * 8) * (1 - f) ** 1.4, i = n * 4;
      A.array[i] = q.p[0]; A.array[i + 1] = q.p[1]; A.array[i + 2] = q.p[2]; A.array[i + 3] = q.s;
      if (q.t === DROP) { B.array[i] = q.v[0]; B.array[i + 1] = q.v[1]; B.array[i + 2] = q.v[2]; } else if (q.t === STREAM) { B.array[i] = q.len * Math.min(1, q.age * 5); B.array[i + 1] = 1; B.array[i + 2] = 0; } else if (q.t === GOO) { B.array[i] = q.len; B.array[i + 1] = q.hang ? 1 : 0; B.array[i + 2] = 0; } else { B.array[i] = (q.w || 0) * q.age; B.array[i + 1] = f; B.array[i + 2] = 0; }
      B.array[i + 3] = q.t + Math.min(0.99, q.sd); C.array[i] = q.c[0]; C.array[i + 1] = q.c[1]; C.array[i + 2] = q.c[2]; C.array[i + 3] = q.a * al; n++;
    }
    for (const a of [A, B, C]) { a.clearUpdateRanges(); if (n) a.addUpdateRange(0, n * 4); a.needsUpdate = true; }
    this.g.instanceCount = n; this.mesh.visible = n > 0;
  }
  clear() { this.p.length = 0; }
}

// 扇形水束：面向相机的梯形，内部高速滚动的拉丝。横向分成一缕缕，各自飞到自己撞上的地方为止，
// 整片扇面就不会被辐条、门把手从中间齐齐切断；落到地面的那几缕也到地面为止
const COL = 24;
export class Jet {
  constructor(U) {
    const g = new PlaneGeometry(1, 1, COL, 12), n = (COL + 1) * 13; this.q = new Float32Array(COL + 1).fill(1); this.odd = 0; this.idle = 9; this.a = new BufferAttribute(new Float32Array(n * 3), 3); this.a.setUsage(DynamicDrawUsage); g.setAttribute('position', this.a); this.w = new BufferAttribute(new Float32Array(n * 3), 3); this.w.setUsage(DynamicDrawUsage); g.setAttribute('aW', this.w); this.g = g;
    this.u = { uK: { value: 0 }, uFoam: { value: 0 }, uAir: { value: 0 }, uLen: { value: 1 } };
    this.mesh = new Mesh(g, mark(new ShaderMaterial({ glslVersion: GLSL3, ...PRE, defines: U.defines.HI ? { HI: 1 } : {}, uniforms: { ...U.shared, ...this.u }, vertexShader: 'in vec3 aW;out vec3 w;out float y,hy;void main(){w=aW;y=1.-uv.y;hy=position.y;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}',
      fragmentShader: `precision highp float;in vec3 w;in float y,hy;out vec4 o;${COMMON}uniform float uK,uFoam,uAir,uLen;void main(){float x=w.x/w.y,Y=w.z,T=uTime;  // y：这一缕飞了自己全程的几成，只用来收尾；Y：飞出去多远。花纹都按 Y 取，否则相邻两缕一长一短，纹路就错开成一把羽毛扇
        // 一整股白水锥：喷口致密，越远越松成团、夹着被拉长的水丝，边缘始终是软的
        float g1=vn(vec2(x*13.,Y*3.2-T*21.)),g2=vn(vec2(x*37.+7.,Y*7.-T*38.)),g3=vn(vec2(x*96.+2.,Y*19.-T*63.)),pf=vn(vec2(x*2.4+T*2.6,Y*2.-T*13.));
        float ax=abs(x)+(pf-.5)*.34*Y+(g1-.5)*.20*Y;float ed=smoothstep(1.,mix(.70,.18,smoothstep(0.,.7,Y)),ax);
        float dn=mix(.96,.50,smoothstep(0.,.85,Y));float gr=mix(.92,(.34+.66*g1)*(.52+.70*g2)*(.72+.56*g3)*1.55,smoothstep(.03,.38,Y));
        float a=ed*dn*gr*(.80+.40*pf)*smoothstep(0.,.012,Y)*smoothstep(1.02,.86,y);float k0=.84+.26*g2;
        float sh_=0.;
        #ifdef HI
        if(uFoam<.5){float g4=vn(vec2(x*173.+5.,Y*31.-T*88.)),g5=vn(vec2(x*61.+pf*3.,Y*11.-T*52.)),fr=smoothstep(.04,.45,Y);a*=mix(1.,.46+.95*smoothstep(.30,.78,g4*.45+g5*.55),fr);k0=mix(k0,.58+.62*g2,fr)+fr*(2.2*smoothstep(.74,.97,g4*.55+g5*.45)+.5*smoothstep(.62,.9,g3))*(.55+.45*smoothstep(-1.,.6,x));}
        #endif
        if(uFoam>.5){  // 稠沫从喷口铺成一片扇面：一绺绺白沫中间透空，越往外越松，最后两三成散成一团团飞沫，不在半空齐齐断掉
          float q=T*11.,b=(pf-.5)*.5,X=x*(1.+.25*Y),f1=vn(vec2(X*5.+b,Y*1.7-q*.55)),f2=vn(vec2(X*14.+4.+b*2.,Y*4.6-q*1.25)),f3=vn(vec2(X*33.+9.,Y*12.-q*2.4)),f=f1*.32+f2*.38+f3*.30;
          vec2 cp=vec2(w.x,Y*uLen-T*3.4);float g0=vn(cp*21.),g4=vn(cp*50.+3.),cl=g0*.62+g4*.38,far=smoothstep(.36,.88,Y);
          float bd=mix(smoothstep(.27,.50,f),smoothstep(.44,.62,cl*.72+f*.28-(Y-.70)*.28),far);bd=mix(mix(.80,1.,smoothstep(.2,.5,f)),bd,smoothstep(.03,.30,Y));
          float e=abs(x)+(f-.5)*.62*smoothstep(.02,.7,Y)+(f3-.5)*.22*Y,en=smoothstep(1.,.70,e)*smoothstep(0.,.02,Y),tl=smoothstep(1.,.60,y+(.5-f2)*.50*smoothstep(.35,1.,y)+(.5-cl)*.36*far);
          a=en*bd*tl;sh_=en*tl*(1.-bd)*.13*smoothstep(.02,.25,Y);  // 绺与绺之间：沫束投在后面白沫上的一点影子，白对白也看得出来
          float l=vn(vec2((X+.05)*5.+b,Y*1.7-q*.55+.05))*.54+vn(vec2((X+.024)*14.+4.+b*2.,Y*4.6-q*1.25+.08))*.46,s=mix((f1*.54+f2*.46-l)*2.6,(g0-vn(cp*21.+vec2(.34,-.40)))*1.5,far);
          k0=mix(.74,1.34,sat(.30+s*.8+.55*smoothstep(.34,.66,mix(f,cl,far))))*mix(.86,1.,smoothstep(1.,.35,abs(x+.12)));}
        // 打空：没有东西挡着，水越飞越散，碎成一缕一缕就没了
        if(uAir>.5){sh_=0.;a*=(1.-smoothstep(.28,1.,Y))*mix(1.,smoothstep(.62*Y-.10,.62*Y+.26,g1*.5+pf*.5),smoothstep(.12,.55,Y))*mix(1.,smoothstep(${(ROOM.h - 0.03).toFixed(2)},${(ROOM.h - 0.38).toFixed(2)},hy),smoothstep(.05,.30,Y));  // 快碰到顶棚就化开，不留一道被天花板切齐的边
          if(uFoam>.5)a*=mix(1.,.30+.95*smoothstep(.24,.70,vn(vec2(x*6.+3.,Y*9.-T*17.))*.62+vn(vec2(x*17.,Y*22.-T*33.))*.38),smoothstep(.04,.40,Y));}
        a=sat(a*uK);vec3 k=mix(vec3(.88,.93,.98),vec3(.97),uFoam)*k0;vec4 q=outc(k*(.3+.7*uLamp),1.);float al=a*mix(.9,1.,uFoam);o=vec4(q.rgb*a,al+(1.-al)*sat(sh_*uK));}` })));
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 19; this.mesh.visible = false; this._a = new Vector3(); this._b = new Vector3(); this._c = new Vector3(); this._o = new Vector3();
  }
  // drop：打空时水飞到头往下坠多少米；0 = 前面有东西挡着。cast：查某一缕会撞在哪儿
  set(from, to, w0, w1, cam, k, foam = 0, drop = 0, cast = null, dt = 0) {
    this.mesh.visible = k > 0.01; this.u.uK.value = k; this.u.uFoam.value = foam; this.u.uAir.value = drop > 0 ? 1 : 0; if (!this.mesh.visible) { this.idle++; return; } const was = this.idle < 2; this.idle = 0;  // 外面每帧先收一次再放，收了两回以上才算真停过
    const d = this._a.copy(to).sub(from); this.u.uLen.value = d.length(); const s = this._b.copy(cam).sub(from).cross(d).normalize();
    // 每帧只重查一半，轮着来；头一帧全查
    const Q = this.q, all = !was || !cast; this.odd ^= 1; for (let j = 0; j <= COL; j++) { let q = 1; const v = this._c.copy(d).addScaledVector(s, (j / COL - 0.5) * w1), g = drop > 0 ? (v.y + Math.sqrt(v.y * v.y + 4 * drop * from.y)) / (2 * drop) : v.y < 0 ? -from.y / v.y : 9; if (cast) { if (!all && (j & 1) === this.odd) continue; const l = v.length(), h = cast(this._o.copy(from).addScaledVector(v, 0.3), v.divideScalar(l), l); if (h) q = Math.max(0.45, 0.3 + (h.t + 0.012) / l); } if (g < q) q = Math.max(0.3, g); Q[j] += (q - Q[j]) * (all ? 1 : 1 - Math.exp(-dt * 56)); }
    for (let i = 0; i <= 12; i++) for (let j = 0; j <= COL; j++) { const t = i / 12 * Q[j], w = w0 + (w1 - w0) * Math.pow(t, 0.9), e = (j / COL - 0.5) * w, n = i * (COL + 1) + j; this.w.setXYZ(n, e, w * 0.5, t); this.a.setXYZ(n, from.x + d.x * t + s.x * e, from.y + d.y * t + s.y * e + (foam ? Math.sin(i / 12 * 3.14) * 0.03 : 0) - drop * t * t, from.z + d.z * t + s.z * e); }
    this.a.needsUpdate = this.w.needsUpdate = true;
  }
}

// 水束打在漆面上炸开的薄水片：贴着表面向四周飞散的放射状水丝，边缘翘起
export class Splash {
  constructor(U) {
    const A = 40, R = 5, p = [], q = [], ix = []; for (let r = 0; r <= R; r++) for (let a = 0; a <= A; a++) { const t = a / A * Math.PI * 2, d = r / R; p.push(Math.cos(t) * d, Math.sin(t) * d, 0); q.push(t, d); if (r < R && a < A) { const i = r * (A + 1) + a, j = i + A + 1; ix.push(i, j, i + 1, i + 1, j, j + 1); } }
    const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(p), 3)); g.setAttribute('uv', new BufferAttribute(new Float32Array(q), 2)); g.setIndex(ix);
    this.u = { uK: { value: 0 }, uC: { value: new Vector3() }, uX: { value: new Vector3() }, uY: { value: new Vector3() }, uN: { value: new Vector3() }, uSz: { value: 0.3 }, uTint: { value: new Vector3(1, 1, 1) } }; this.k = 0;
    this.mesh = new Mesh(g, mark(new ShaderMaterial({ glslVersion: GLSL3, ...PRE, side: DoubleSide, uniforms: { ...U.shared, ...this.u, ...occU() }, vertexShader: 'uniform vec3 uC,uX,uY,uN;uniform float uSz,uTime;out vec2 w;out vec3 vP;void main(){w=uv;float r=uv.y;vec3 p=uC+(uX*cos(uv.x)*(.34*min(1.,r*5.)+.78*r)*(1.+.14*sin(uv.x*3.+uTime*23.))+uY*sin(uv.x)*(.10*min(1.,r*5.)+.74*r)*(1.+.14*sin(uv.x*4.-uTime*29.)))*uSz+uN*(.012+uSz*(.36*r*r+.04*sin(uv.x*5.+uTime*31.)*r))-vec3(0.,.20*r*r*uSz,0.);vec4 m=viewMatrix*vec4(p,1.);gl_Position=projectionMatrix*m;float z=min(m.z+.20,-.06);gl_Position.z=(projectionMatrix[2][2]*z+projectionMatrix[3][2])/-z*gl_Position.w;vP=cameraPosition+m.xyz*(z/m.z)*mat3(viewMatrix);}',
      fragmentShader: `precision highp float;in vec2 w;in vec3 vP;out vec4 o;${COMMON}${OCC}uniform float uK;uniform vec3 uTint;void main(){float T=uTime,r=w.y;vec2 d=vec2(cos(w.x),sin(w.x)),p=d*r;
        // 两层噪声交替放大：碎水一直从落点往外涌，绕一圈没有接缝，也不会梳成羽毛
        float f0=T*5.3,f1=f0+.5,p0=fract(f0),p1=fract(f1),m=abs(p0*2.-1.),z0=mix(1.9,.75,p0),z1=mix(1.9,.75,p1);vec2 s0=h22(vec2(floor(f0),3.))*40.,s1=h22(vec2(floor(f1),9.))*40.;
        #define SP(f) mix(vn(p*f*z0+s0),vn(p*f*z1+s1),m)
        // 贴着表面炸开的碎水，中心一小团白沫，外圈全靠飞溅与水雾
        float b=vn(d*1.7+vec2(T*5.,T*7.)),s2=SP(5.),n2=SP(14.),n3=SP(37.),ry=vn(d*8.+vec2(T*11.,-T*9.))*.6+vn(d*21.+vec2(-T*17.,T*13.))*.4;
        float len=.36+.78*b,bd=smoothstep(len,len*.22,r+(s2-.5)*.36);float dash=smoothstep(.40+.22*r,.90,s2*.30+n2*.32+n3*.20+ry*.26+.08*(1.-r))*bd;
        float core=exp(-r*r*12.)*(.35+.80*n2);float a=sat((dash*.60*(1.-r*.6)*smoothstep(1.,.76,r)+core*.88)*uK);if(a>.002)a*=1.-occ(vP);
        vec3 k=mix(vec3(.90,.95,1.),uTint,.75*smoothstep(.02,.30,r))*(.62+.55*s2);vec4 q=outc(k*(.3+.7*uLamp),1.);o=vec4(q.rgb*a,a*.92);}` })));
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 18; this.mesh.visible = false; this._x = new Vector3();
  }
  // at 落点 n 法线 side 扇面方向 s 尺寸 dirt 含泥量 0..1
  set(at, n, side, s, on, dirt, dt) {
    this.k += ((on ? 1 : 0) - this.k) * Math.min(1, dt * (on ? 20 : 12)); this.mesh.visible = this.k > 0.02; if (!this.mesh.visible) return; const u = this.u; u.uK.value = this.k; if (!on) return;
    u.uC.value.copy(at); u.uN.value.copy(n); this._x.copy(side).addScaledVector(n, -side.dot(n)).normalize(); u.uX.value.copy(this._x); u.uY.value.crossVectors(n, this._x); u.uSz.value = s; const t = Math.min(1, dirt * 1.3), m = u.uTint.value, k = Math.min(1, dt * 6); m.x += (0.95 - 0.47 * t - m.x) * k; m.y += (0.98 - 0.58 * t - m.y) * k; m.z += (1.02 - 0.72 * t - m.z) * k;
  }
}
