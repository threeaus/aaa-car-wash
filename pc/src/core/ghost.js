import { DoubleSide, GLSL3, Matrix4, Mesh, Scene, ShaderMaterial, Vector3, Vector4 } from 'three';
import { COMMON, ENV, LAMP } from './glsl.js';

// 地面倒影里的那辆车。隔着粗糙的湿地面看，水珠、字口、针脚全糊掉了，不必把整套车漆再算一遍：
// 全车合用一份着色器，只算底色、灯阵、灰和泡沫。每帧省，头一次打开也少编十几份
const FLIP = new Matrix4().makeScale(1, -1, 1);
const VERT = /* glsl */`uniform vec3 uOrg,uTile;uniform float uScl;out vec3 vW,vN;out vec2 vU,vS;
void main(){vec4 w=modelMatrix*vec4(uOrg+position*uScl,1.);vW=w.xyz;vN=mat3(modelMatrix)*normal;vU=uv;vS=uTile.xy+uv*uTile.z;gl_Position=projectionMatrix*viewMatrix*w;}`;
const FRAG = /* glsl */`
precision highp float;precision highp sampler2D;
${COMMON}${ENV}
in vec3 vW,vN;in vec2 vU,vS;out vec4 o;uniform sampler2D tS,tL,tAO;uniform vec3 uBase,uGlow,uDirt;uniform vec4 uM,uC;uniform float uH,uK,uCap,uDrl;
const float LMP=${LAMP};
void main(){
  // 模型是翻过来摆的，光照按翻回去的位置算
  const vec3 m=vec3(1.,-1.,1.);vec3 W=vW*m,V=normalize(cameraPosition*m-W),N=normalize(vN)*m;if(!gl_FrontFacing)N=-N;hxP=length(fwidth(vW));hxN=length(fwidth(vN));
  float ao=texture(tAO,vU).r;ao=ao*ao*(3.-2.*ao)*.5+ao*.5;float ndv=sat(dot(N,V)),fr=pow(1.-ndv,5.),so=sat(pow(ndv+ao,1.6)-1.+ao);
  vec3 R=reflect(-V,N),I=irr(W,N),E=I*ao;float hl=hexL1(W,R,uC.z)*LMP;
  vec3 c=uBase*(uM.x*E+uM.y*(envR(W,R,uM.z)+mix(hexB(W,R,uM.z*.45)*LMP,hl,uH)*uM.w)*so)+uGlow*uDrl;
  float F=(.045+.955*fr)*uC.x;c=c*(1.-F)+(envR(W,R,uC.y)+hl)*F*so;
  if(uK>0.){vec4 S=texture(tS,vS),L=texture(tL,vS);float side=smoothstep(.72,.45,abs(N.y)),d=mix(smoothstep(.36,.66,S.r)*mix(1.,.30+.62*smoothstep(.10,.72,L.r),side)*uK,smoothstep(-.20,.25,S.r*1.30-.46-(1.-sat(L.g*1.06))*.22-(1.-smoothstep(.12,.50,L.r))*.40),uDirt.r)*(1.-L.a*.93*(1.-uDirt.r));
    c=mix(c,vec3(.165,.150,.120)*E,sat(S.g*.45)*uK);
    c=mix(c,mix(mix(vec3(.47,.44,.385),vec3(.185,.140,.095),sat(L.g*1.05))*.88,vec3(.187,.130,.085),uDirt.r)*mix(1.,.45,S.a)*E,d);
    float f=1.-exp(-6.6*S.b*S.b);c=mix(c,vec3(.95,.965,.98)*(I*(.72+.28*ao)*.92+.10)*1.35,f);}
  if(uCap<1.)c*=mix(.07,1.,smoothstep(-.02,.20,V.x*sign(W.x)));  // 轮圈内壁在车底下，照不到光
  o=outc(min(c,vec3(uCap)),1.);
}`;
// 每种材质一行：底色（字符串＝跟着车漆走），[漫反射, 底层反光, 粗糙, 灯阵]，[清漆, 清漆粗糙, 灯管糊度]，灯管是否清晰，积灰，自发光
const K = {
  paintA: ['uPA', [0.46, 0.83, 0.38, 0.70], [1, 0.12, 0.012], 0, 1], paintB: ['uPB', [0.31, 1.06, 0.30, 0.30], [1, 0.12, 0.012], 0, 1],
  chrome: [[0.80, 0.81, 0.83], [0, 1, 0.12, 1], [0, 0.12, 0.012], 1, 0.72], mirror: [[0.78, 0.78, 0.78], [0, 1, 0.05, 1], [0, 0.12, 0.006], 1, 1],
  glass: [[0.008, 0.010, 0.011], [1, 0, 0.5, 0], [1, 0.12, 0.012], 0, 0.86], matte: [[0.026, 0.026, 0.027], [1, 0, 0.5, 0], [0.7, 0.55, 0.22], 0, 1], gloss: [[0.012, 0.012, 0.012], [1, 0, 0.5, 0], [1, 0.14, 0.048], 0, 1], liner: [[0.026, 0.026, 0.027], [1, 0, 0.5, 0], [0.22, 0.55, 0.22], 0, 0],
  lensred: [[0.16, 0.004, 0.003], [1, 0, 0.5, 0], [1, 0.12, 0.012], 0, 0.72, [0.10, 0.0012, 0.0008]], lampin: [[0.40, 0.41, 0.42], [0, 1.1, 0.12, 1], [0, 0.12, 0.02], 1, 0, [0.30, 0.33, 0.39]], drl: [[0.34, 0.345, 0.36], [1, 0, 0.5, 0], [0.5, 0.30, 0.06], 0, 0, [4.6, 5.1, 6]], lampred: [[0.30, 0.01, 0.008], [1, 0, 0.5, 0], [1, 0.12, 0.012], 0, 0, [1.9, 0.012, 0.006]],
  // 轮子在倒影里压暗：贴着地面那一圈本来就没什么光
  rubber: [[0.045, 0.044, 0.043], [1, 0, 0.5, 0], [0.5, 0.62, 0.24], 0, 0.86, null, 0.16], rim: ['uRim', [0.07, 1, 0.25, 1], [0.3, 0.12, 0.02], 0, 1, null, 0.16], caliper: ['uCal', [0.6, 0, 0.5, 0], [1, 0.14, 0.02], 0, 1, null, 0.16], brake: [[0.30, 0.29, 0.28], [0.1, 0.8, 0.30, 1], [0, 0.12, 0.05], 0, 1, null, 0.16],
};
const v3 = (a) => new Vector3(a[0], a[1], a[2]), mat = (U, u = {}) => new ShaderMaterial({ glslVersion: GLSL3, vertexShader: VERT, fragmentShader: FRAG, defines: U.defines, side: DoubleSide, uniforms: { ...U.shared, uVig: { value: 0 }, ...u } });
// 供提前编译
export const ghostSeed = (U) => [mat(U)];
export class Ghost {
  constructor(view) { this.v = view; this.s = new Scene(); this.s.matrixWorldAutoUpdate = false; this.L = []; }
  bind(pack) {
    for (const q of this.L) { q.removeFromParent(); q.material.dispose(); } this.L = []; const { car } = pack, mud = pack.cfg.grime === 'mud' ? 1 : 0; car.group.updateMatrixWorld(true);
    car.group.traverse((m) => {
      const k = m.isMesh && K[m.name.split('__')[1]]; if (!k) return; const [b, M, C, h, d, g, cap = 99] = k, u = m.material.uniforms, base = typeof b !== 'string' ? { value: v3(b) } : b === 'uRim' ? { value: v3([0, 1, 2].map((i) => car.u.uRim.value.getComponent(i) * 0.65 + 0.27)) } : car.u[b];
      const q = new Mesh(m.geometry, mat(this.v.U, { uOrg: u.uOrg, uScl: u.uScl, uTile: u.uTile, tS: u.tS, tL: u.tL, tAO: u.tAO, uDrl: car.u.uDrl, uBase: base, uM: { value: new Vector4(...M) }, uC: { value: new Vector4(...C, 0) }, uH: { value: h }, uK: { value: d }, uDirt: { value: new Vector3(mud, 0, 0) }, uGlow: { value: v3(g || [0, 0, 0]) }, uCap: { value: cap } }));
      q.name = m.name; q.matrixAutoUpdate = q.matrixWorldAutoUpdate = false; q.of = m; this.s.add(q); this.L.push(q);
    });
  }
  // 门和箱盖会动，每次照着真车摆一遍
  draw(rt) { const { renderer: r, camera } = this.v; for (const q of this.L) q.matrixWorld.multiplyMatrices(FLIP, q.of.matrixWorld); r.setRenderTarget(rt); r.clear(); r.render(this.s, camera); r.setRenderTarget(null); }
}
