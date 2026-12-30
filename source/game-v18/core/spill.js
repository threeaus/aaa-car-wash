import { HalfFloatType, LinearFilter, RGBAFormat, UnsignedByteType, Vector3, Vector4, WebGLRenderTarget } from 'three';
import { fsMat, fsPass } from './dirt.js';

// 地面积沫：滴落、溅落、冲下来的泡沫真的留在地上，慢慢漂向排水沟、一点点消泡
// R 泡沫厚度  G 混入的泥  B 泥水膜（向排水沟流得快）  A 抹匀后的沫高：漂流扯出来的细尖须在这里化掉，地面着色器拿它垒沫堆
// 泡沫漂移必须带左右蜿蜒：只有朝沟的速度差时，边缘会被拉成笔直的一道；蜿蜒用流函数 psi 求旋度，不会把沫团挤成尖角
export const SPILL = { x: 3.2, z: 4.2 }; const NQ = 20;
export class Spill {
  constructor(r, tier, half) {
    this.r = r; const w = [192, 448, 768][tier], h = Math.round(w * SPILL.z / SPILL.x), rt = () => new WebGLRenderTarget(w, h, { type: half ? HalfFloatType : UnsignedByteType, format: RGBAFormat, minFilter: LinearFilter, magFilter: LinearFilter, depthBuffer: false, generateMipmaps: false });
    this.a = rt(); this.b = rt(); this.q = []; this.live = 0; this.acc = 0; this.wa = 0; this.wet = 0; this.pop = 0.006; this.flow = 0.006; this.tex = { value: this.a.texture };
    this.u = { tS: { value: null }, uN: { value: 0 }, uAdv: { value: 0 }, uWat: { value: 0 }, uPop: { value: 0 }, uT: { value: 0 }, uQ: { value: Array.from({ length: NQ }, () => new Vector4()) }, uM: { value: Array.from({ length: NQ }, () => new Vector3()) } };
    this.m = fsMat(`precision highp float;uniform sampler2D tS;uniform int uN;uniform float uAdv,uPop,uWat,uT;uniform vec4 uQ[${NQ}];uniform vec3 uM[${NQ}];
      float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
      float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
      float psi(vec2 p){vec2 q=mat2(.8,.6,-.6,.8)*p;return vn(q*6.7+3.)*.16+vn(q.yx*14.3+21.)*.042;}
      void main(){const vec2 D=vec2(${SPILL.x.toFixed(2)},${SPILL.z.toFixed(2)});vec2 p=(v*2.-1.)*D;vec4 S=texture(tS,v);float n2=vn(p*17.+4.),n3=vn(p*46.);
        if(uAdv>0.){float s=sign(p.x)*sign(1.55-abs(p.x));float e=.012,c0=psi(p);vec2 vel=vec2(s*(.35+.9*vn(mat2(.8,.6,-.6,.8)*p*5.)),(vn(p*1.7+9.)-.5)*1.1)+vec2(psi(p+vec2(0.,e))-c0,c0-psi(p+vec2(e,0.)))/e;S=texture(tS,v-vel*uAdv/(D*2.));float dr=smoothstep(.10,.05,abs(abs(p.x)-1.55)+(n2-.5)*.07)*step(abs(p.y-.2),4.6);S.r-=uPop*(.25+3.*n2*n3)*(1.+.8*smoothstep(.45,.10,S.r))+dr*uPop*30.;S.g-=uPop*.3+dr*uPop*8.;}
        if(uWat>0.){float s=sign(p.x)*sign(1.55-abs(p.x)),e0=smoothstep(.0,.22,abs(abs(p.x)-1.55));float mz=vn(vec2(p.x*1.3,p.y*3.1)),m2=vn(p*vec2(3.,9.)+20.);vec2 vel=vec2(s*(.12+.46*mz*m2*2.)*e0,(vn(p*2.3+9.)-.5)*.34);vec2 q=v-vel*uWat/(D*2.),px=vec2(.011)/(D*2.);
          float w=texture(tS,q).b*.60+(texture(tS,q+vec2(px.x,0.)).b+texture(tS,q-vec2(px.x,0.)).b+texture(tS,q+vec2(0.,px.y)).b+texture(tS,q-vec2(0.,px.y)).b)*.10;float dr=smoothstep(.10,.05,abs(abs(p.x)-1.55))*step(abs(p.y-.2),4.6);
          S.b=max(0.,w-uWat*(.020+.05*w+.9*dr));S.g=clamp(S.g+w*uWat*.10,0.,1.);}
        for(int i=0;i<uN;i++){vec4 q=uQ[i];vec2 d2=(p-q.xy)/q.z;float d=length(d2)+(n2-.5)*.55+(n3-.5)*.50;float k=1.-smoothstep(.45,1.,d);S.r=S.r+k*q.w*(1.-S.r*.55);S.g=mix(S.g,uM[i].x,k*.35);S.b+=k*uM[i].y*(1.-S.b*.7);}
        vec2 e=smoothstep(vec2(0.),vec2(.02),v)*smoothstep(vec2(0.),vec2(.02),1.-v);S.rb*=mix(.9,1.,e.x*e.y);
        vec2 a1=vec2(.026)/(D*2.),a2=vec2(.034)/(D*2.);float A=S.r*2.4;for(int i=0;i<4;i++){vec2 k=i<2?vec2(i==0?1.:-1.,0.):vec2(0.,i==2?1.:-1.),j=vec2(k.x-k.y,k.x+k.y);A+=texture(tS,v+k*a1).r*1.15+texture(tS,v+j*a2).r*.75;}
        o=vec4(clamp(S.rgb,0.,1.),clamp(A/10.,0.,1.));}`, this.u);
    this.wipe = fsMat('void main(){o=vec4(0.);}', {}); // 刚建的贴图本来就是全零
  }
  // 落一团：位置、半径、厚度、泥量
  add(x, z, r, k, mud = 0, wat = 0) { if (Math.abs(x) > SPILL.x || Math.abs(z) > SPILL.z || this.q.length > 60) return; this.q.push([x, z, r, k, mud, wat]); if (wat) this.wet = 14; this.live = 90; }
  clear() { this.q.length = 0; this.live = 0; this.wet = 0; for (const t of [this.a, this.b]) fsPass(this.r, this.wipe, t); }
  pass() { const u = this.u; u.tS.value = this.a.texture; fsPass(this.r, this.m, this.b); [this.a, this.b] = [this.b, this.a]; this.tex.value = this.a.texture; }
  step(dt) {
    if (this.live <= 0) return; this.live -= dt; this.acc += dt; const u = this.u, slow = this.acc > 0.3; if (this.wet > 0) { this.wet -= dt; this.wa += dt; } const wa = this.wa > 0.05 ? this.wa : 0; if (!slow && !this.q.length && !wa) return; u.uWat.value = wa; if (wa) this.wa = 0;
    u.uAdv.value = slow ? this.acc * this.flow : 0; u.uPop.value = slow ? this.acc * this.pop : 0; if (slow) this.acc = 0;
    const L = this.q.splice(0, NQ); u.uN.value = L.length; L.forEach((q, i) => { u.uQ.value[i].set(q[0], q[1], q[2], q[3]); u.uM.value[i].x = q[4]; u.uM.value[i].y = q[5]; }); this.pass();
  }
}
