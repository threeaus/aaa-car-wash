import { BufferAttribute, BufferGeometry, DataTexture, DoubleSide, GLSL3, LinearFilter, Matrix4, Mesh, Quaternion, RedFormat, ShaderMaterial, Vector3, Vector4, MultiplyBlending } from 'three';
import { COMMON, ENV } from '../core/glsl.js';
import { keepBits } from './bits.js';

// 车主留下的杂物：点到或划到就被拎起来带出画面
const FR = `precision highp float;in vec3 vW,vN,vL;in vec2 vU;out vec4 o;${COMMON}${ENV}uniform sampler2D tC,tO,tN;uniform vec3 uE,uTn;uniform float uLift,uGl;uniform highp int uGm;
uniform sampler2D tMud;uniform vec4 uMd;uniform vec3 uMs;uniform mat4 modelMatrix;in vec3 vM;
// 跟着车一起滚过泥地：底下糊得厚，往上是溅上去的点子，每件多少不一。和车里的泥用同一张贴图，三个方向投影，不会拉成条
float m3(vec3 p){return vn(p.xy+p.z*vec2(.71,.37))*.5+vn(p.zy*1.03+p.x*vec2(.43,.67)+9.)*.5;}
float tri(vec3 p,vec3 w,float s,out vec3 g){vec3 a=texture(tMud,p.zy*s+.13).rgb,b=texture(tMud,p.xz*s+.47).rgb,c=texture(tMud,p.xy*s+.71).rgb;g=w.x*vec3(0.,a.g-.5,.5-a.r)+w.y*vec3(.5-b.r,0.,b.g-.5)+w.z*vec3(.5-c.r,c.g-.5,0.);return w.x*a.b+w.y*b.b+w.z*c.b;}
float mudy(vec3 p,out float h,out float gl,out vec3 g){float up=dot(p,uMd.xyz)+uMd.w;vec3 q=p+uMs.x*7.,w=pow(abs(normalize(vM)),vec3(5.)),g1,g2;w/=w.x+w.y+w.z;float h1=tri(q,w,2.3,g1),h2=tri(q,w,8.3,g2);h=.62*h1+.38*h2;g=g1*2.4+g2*1.7;
  float a=m3(q*15.),b=m3(q*46.+3.),r=max(smoothstep(uMs.y+.38,uMs.y-.30,up+(a-.5)*.9),.86*smoothstep(.56,.70,m3(q*10.+13.)+(b-.5)*.16+uMs.z*.05)),x=r*1.30-(1.-h)*.92-.16,m=smoothstep(0.,.06,x);
  g*=1.+1.3*m*(1.-smoothstep(.02,.20,x));gl=smoothstep(.50,.70,m3(q*13.+40.)+(.5-h)*.35);return max(m,smoothstep(.71,.75,m3(q*62.+21.)*.8+h2*.2+uMs.z*.05)*smoothstep(1.3,.1,up));}
// 同一件东西换个颜色：绕灰轴转色相，再调饱和与明度
vec3 tint(vec3 c){float a=uTn.x*6.2832,s=sin(a),k=cos(a);vec3 g=vec3(.57735);c=c*k+cross(g,c)*s+g*dot(g,c)*(1.-k);float l=dot(c,vec3(.3,.55,.15));return max(mix(vec3(l),c,uTn.y)*uTn.z,vec3(0.));}
void main(){vec3 V=normalize(cameraPosition-vW),N=normalize(vN);if(!gl_FrontFacing)N=-N;vec3 X=dFdx(vW),Y=dFdy(vW);vec2 a=dFdx(vU),b=dFdy(vU);vec3 y1=cross(Y,N),x1=cross(N,X);vec3 T=y1*a.x+x1*b.x,B=y1*a.y+x1*b.y;float iv=inversesqrt(max(max(dot(T,T),dot(B,B)),1e-20));
  vec3 tn=texture(tN,vU).xyz*2.-1.;N=normalize(T*iv*tn.x+B*iv*tn.y+N*max(tn.z,.2));vec3 c0=texture(tC,vU,-.6).rgb;c0=tint(pow(c0,vec3(2.2)));vec3 q=texture(tO,vU).rgb;float ao=q.r,ro=max(q.g,.06),mt=q.b;
  float mh=0.,mgl=0.,mm=0.;vec3 mg=vec3(0.);if(uGm==1){mm=mudy(vL,mh,mgl,mg);vec3 Nm=normalize(vN)*(gl_FrontFacing?1.:-1.),gm=mat3(modelMatrix)*mg/max(length(mat3(modelMatrix)[0]),1e-3);gm-=Nm*dot(gm,Nm);
    vec3 mc=mix(vec3(.050,.033,.020),vec3(.122,.086,.055),smoothstep(.34,.72,m3(vL*9.+uMs.x*3.)*.7+mh*.3))*(.30+1.25*mh);float hz=.34*smoothstep(1.1,.0,dot(vL,uMd.xyz)+uMd.w)+.10;c0=mix(c0,vec3(.20,.145,.095)*(.5+dot(c0,vec3(.33))),hz);q.g=mix(q.g,.8,hz);
    N=normalize(mix(N,normalize(Nm-gm),mm));c0=mix(c0,mix(mc,mc*mc*1.8+mc*.20,mgl*.75),mm);ao=mix(ao,mix(ao,1.,.5),mm);ro=mix(max(ro,.35),mix(.88,.42,mgl),mm);mt*=1.-mm;}
  vec3 R=reflect(-V,N);float sk=1.-.72*mm;
  float nv=sat(dot(N,V)),f=pow(1.-nv,5.);vec3 E=uE*(.52+.55*sat(dot(N,normalize(vec3(.35,.86,.25))))+.10*N.y);E=mix(E,vec3(.95),uLift*.6);
  vec3 F=mix(vec3(.04),c0,mt);vec3 c=c0*(1.-mt)*E*ao+envR(vW,R,ro)*(F+(1.-F)*f*(1.-ro*.8))*ao*sk*mix(sat(dot(uE,vec3(.5))+.05),1.,uLift);c+=(c0*1.7+.006)*ao*uGl*(.16+.60*sat(dot(uE,vec3(.8))))*(.35+.65*sat(dot(N,normalize(vec3(.35,.86,.25)))));  // 提示：像有束柔光从上面照到它，只提亮自己的颜色；叠白边会让皮靴、布料亮得像铁皮
  o=outc(c,1.);}`;
// 接触阴影铺在真实表面上：网格点逐个向下投射，贴合座椅、地毯的起伏。深浅按物件真正压着、悬着的部分算，悬得越高越淡；
// 头顶上还有东西的点（靠背、侧翼底下）收掉，免得影子被靠背切出一条硬边
const drape = (B, c, e, m, L) => {
  const n = 15, w = e[0] * 1.1 + 0.03, d = e[2] * 1.1 + 0.03, P = [], I = [], H = new Float32Array(n * n), O = new Float32Array(n * n), K = new Float32Array(n * n), low = c.y - e[1], top = c.y + Math.min(0.02, e[1]);
  const down = (x, y0, z, far) => { let y = null; for (const b of B) { const h = b && b.cast([x, y0, z], [0, -1, 0], y === null ? far : y0 - y); if (h) y = h.p[1]; } return y; };
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const k = j * n + i, x = c.x + (i / (n - 1) * 2 - 1) * w, z = c.z + (j / (n - 1) * 2 - 1) * d, y = down(x, top, z, 0.5);
    H[k] = y === null ? low : y; K[k] = y === null || down(x, top + 0.10, z, 0.0999) !== null ? 0 : Math.max(0, 1 - Math.abs(low - y) / 0.06); P.push(x, H[k] + 0.0015, z);
  }
  // 物件往下投的轮廓：三角形上撒点，按离表面的高度折算。另记一张细图：表面上每一点离物件最近的地方有多远，贴边的深影按这个距离收
  const Z = 64, FAR = 0.016, W = 2 * w / Z, D = 2 * d / Z, Q = new Float32Array(Z * Z).fill(9), X = new Float32Array(Z * Z * 3), HA = (u, v) => { const x = Math.max(0, Math.min(n - 1.001, u * (n - 1))), y = Math.max(0, Math.min(n - 1.001, v * (n - 1))), i = x | 0, j = y | 0, a = x - i, b = y - j, k = j * n + i; return (H[k] * (1 - a) + H[k + 1] * a) * (1 - b) + (H[k + n] * (1 - a) + H[k + n + 1] * a) * b; };
  const put = (x, y, z) => {
    const fu = ((x - c.x) / w + 1) / 2, fv = ((z - c.z) / d + 1) / 2, zi = Math.floor(fu * Z), zj = Math.floor(fv * Z), h = y - HA(fu, fv), i = Math.round(fu * (n - 1)), j = Math.round(fv * (n - 1));
    if (h < FAR + 0.004 && zi >= 0 && zj >= 0 && zi < Z && zj < Z) { const q = zj * Z + zi, t = Math.max(0, h - 0.004) /* 高度网格比绗缝粗，留 4 毫米容差 */, a = (fu * Z - zi - 0.5) * W, b = (fv * Z - zj - 0.5) * D, g = a * a + b * b + t * t; if (g < Q[q]) { Q[q] = g; X[q * 3] = fu * Z; X[q * 3 + 1] = fv * Z; X[q * 3 + 2] = t; } }
    if (i >= 0 && j >= 0 && i < n && j < n) { const k = j * n + i; O[k] = Math.max(O[k], 1 - Math.max(0, y - H[k]) / 0.07); } return h;
  };
  const M = L.elements, p = m.pos, N = p.length / 4, V = new Float32Array(N * 3), E = new Float32Array(N), s = m.scl / 65535, big = Math.max(w, d);
  for (let i = 0, k = 0; i < p.length; i += 4, k += 3) { const x = m.org[0] + p[i] * s, y = m.org[1] + p[i + 1] * s, z = m.org[2] + p[i + 2] * s; for (let a = 0; a < 3; a++) V[k + a] = M[a] * x + M[4 + a] * y + M[8 + a] * z + M[12 + a]; E[i / 4] = put(V[k], V[k + 1], V[k + 2]); }
  // 顶点已经撒过；大三角再往里补点，贴近表面的补密、高处的只管大范围那层
  for (let t = 0; t < m.idx.length; t += 3) {
    const e = m.idx[t], f = m.idx[t + 1], g = m.idx[t + 2], a = e * 3, b = f * 3, q = g * 3, l = Math.sqrt(Math.max((V[b] - V[a]) ** 2 + (V[b + 2] - V[a + 2]) ** 2, (V[q] - V[a]) ** 2 + (V[q + 2] - V[a + 2]) ** 2, (V[q] - V[b]) ** 2 + (V[q + 2] - V[b + 2]) ** 2)), r = Math.min(40, Math.ceil(l / (Math.min(E[e], E[f], E[g]) < FAR + 0.004 ? big / Z * 1.6 : big * 0.1)));
    for (let u = 0; u <= r; u++) for (let v = 0; v <= r - u; v++) { if (u + v === 0 || u === r || v === r) continue; const x = u / r, y = v / r, z = 1 - x - y; put(V[a] * z + V[b] * x + V[q] * y, V[a + 1] * z + V[b + 1] * x + V[q + 1] * y, V[a + 2] * z + V[b + 2] * x + V[q + 2] * y); }
  }
  const blur = (F) => { for (const o of [1, n]) { const G = F.slice(); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const k = j * n + i, x = o === 1 ? i : j; F[k] = G[k] * 0.5 + ((x ? G[k - o] : 0) + (x < n - 1 ? G[k + o] : 0)) * 0.25; } } }; blur(O); blur(O); blur(K);
  // 台沿这类落差大的格子整格不画，它四角的影子也收到零，不然会切出一条直边
  const steep = (a) => { const y = [H[a], H[a + 1], H[a + n], H[a + n + 1]]; return Math.max(...y) - Math.min(...y) > 0.05; }; for (let j = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) { const a = j * n + i; if (steep(a)) K[a] = K[a + 1] = K[a + n] = K[a + n + 1] = 0; }
  const thin = Math.max(0.15, Math.min(1, (e[1] - 0.008) / 0.04)); // 薄东西挡不住多少光，大范围那层影子按厚度减，只留贴边的
  const S = O.map((v, k) => { const i = k % n, j = k / n | 0; return i && j && i < n - 1 && j < n - 1 ? v * K[k] * thin : 0; });
  for (let j = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) { const a = j * n + i, q = [a, a + 1, a + n, a + n + 1]; if (steep(a) || !q.some((k) => S[k] > 0)) continue; I.push(a, a + n, a + 1, a + 1, a + n, a + n + 1); }
  const G = new BufferGeometry(); G.setAttribute('position', new BufferAttribute(new Float32Array(P), 3)); G.setAttribute('f', new BufferAttribute(S, 1)); G.setAttribute('h', new BufferAttribute(K, 1)); G.setIndex(I);
  // 最近点往四周传两遍（来、回各一遍），得到每格到物件的距离
  for (let s = 1; s > -2; s -= 2) for (let y = 0; y < Z; y++) for (let x = 0; x < Z; x++) { const i = s > 0 ? x : Z - 1 - x, j = s > 0 ? y : Z - 1 - y, k = j * Z + i; for (let e = 0; e < 4; e++) { const i1 = i - (e === 3 ? -s : e === 1 ? 0 : s), j1 = j - (e ? s : 0); if (i1 < 0 || j1 < 0 || i1 >= Z || j1 >= Z) continue; const q = j1 * Z + i1; if (Q[q] > 8) continue; const a = (X[q * 3] - i - 0.5) * W, b = (X[q * 3 + 1] - j - 0.5) * D, h = X[q * 3 + 2], g = a * a + b * b + h * h; if (g < Q[k]) { Q[k] = g; X[k * 3] = X[q * 3]; X[k * 3 + 1] = X[q * 3 + 1]; X[k * 3 + 2] = h; } } }
  const px = new Uint8Array(Z * Z); for (let k = 0; k < px.length; k++) { const i = k % Z, j = k / Z | 0; px[k] = i && j && i < Z - 1 && j < Z - 1 ? Math.round(Math.min(1, Math.sqrt(Q[k]) / FAR) * 255) : 255; } const t = new DataTexture(px, Z, Z, RedFormat); t.minFilter = t.magFilter = LinearFilter; t.needsUpdate = true; G.tight = t; G.box = [c.x - w, c.z - d, 0.5 / w, 0.5 / d]; return G;
};
const propM = (U, u) => new ShaderMaterial({ glslVersion: GLSL3, side: DoubleSide, defines: U.defines, uniforms: u, vertexShader: 'uniform vec3 uOrg;uniform float uScl,uNear,uLift;out vec3 vW,vN,vL,vM;out vec2 vU;void main(){vec3 p=uOrg+position*uScl;vL=p;vM=normal;vU=uv;vec4 w=modelMatrix*vec4(p,1.);vW=w.xyz;vN=mat3(modelMatrix)*normal;w=viewMatrix*w;float d=length(w.xyz);w.xyz*=1.-min(uNear*d*12.,uNear*10./d);gl_Position=projectionMatrix*w;float up=smoothstep(.55,.95,uLift)*.7;if(up>0.){float z=min(w.z*(1.-up),-.06);gl_Position.z=(projectionMatrix[2][2]*z+projectionMatrix[3][2])/-z*gl_Position.w;}}', fragmentShader: FR });
const shadeM = () => new ShaderMaterial({ glslVersion: GLSL3, depthWrite: false, side: DoubleSide, blending: MultiplyBlending, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4, uniforms: { k: { value: 1 }, tT: { value: null }, uB: { value: new Vector4() } }, vertexShader: 'uniform vec4 uB;in float f,h;out float u,hh;out vec2 q;void main(){u=f;hh=h;q=(position.xz-uB.xy)*uB.zw;vec4 e=modelViewMatrix*vec4(position,1.);float d=length(e.xyz);e.xyz*=1.-min(.013*d,.011/d);gl_Position=projectionMatrix*e;}', fragmentShader: 'uniform float k;uniform sampler2D tT;in float u,hh;in vec2 q;out vec4 o;void main(){float t=exp(-4.2*texture(tT,q).r)*hh;o=vec4(vec3((1.-.62*k*u*(1.4-.4*u))*(1.-.80*k*t)),1.);}' });
export const propSeed = (U) => [propM(U, {}), shadeM()];
export class Props {
  // later：先不摆，由外面一件件走完 place()
  constructor(view, k, U, bvh, later = false) {
    this.view = view; this.items = []; this.k = k; this.U = U; this.bvh = bvh; this.inv = new Matrix4(); this.v = new Vector3(); this.on = true; if (!later) this.layout(k.bits);
  }
  // 按车主重新摆放；同一款车换颜色时也走这里
  layout(bits) { for (const _ of this.place(bits)); }
  *place(bits) {
    const { view, k, U, bvh } = this; this.clear(); this.n = bits.n; keepBits(bits);
    for (let d of bits.list || k.pts.h.props.map((d, i) => ({ ...d, e: k.plit[i] }))) { if (bits.list) d = { g: 'body', s: 1, ...d }; else { const fx = (view.pack.cfg.fix || {})[d.id + '@' + d.zone]; if (fx) d = { ...d, ...fx }; if (d.off) continue; }
      const B = bits.get(d.id); if (!B) continue; const { m, s } = B, u = { ...U.shared, tC: s.tC, tO: s.tO, tN: s.tN, uTn: { value: new Vector3(bits.list ? d.h || 0 : 0, bits.list && d.sa !== undefined ? d.sa : 1, bits.list && d.v !== undefined ? d.v : 1) }, uE: { value: new Vector3(...d.e) }, uLift: { value: 0 }, uGl: { value: 0 }, uNear: { value: 0 }, uOrg: { value: new Vector3(...m.org) }, uScl: { value: m.scl }, tMud: { value: view.pack.tMud || null } }; if (view.pack.cfg.grime === 'mud') this.soil(u, m, d);
      const mat = propM(U, u);
      const q = new Mesh(m.geo, mat), par = view.car.parts[d.g] || view.car.parts.body; q.position.set(...d.p); q.quaternion.set(...d.q); q.scale.setScalar(d.s); par.add(q); q.updateMatrixWorld(true);
      const c = new Vector3().addVectors(new Vector3(...m.lo), new Vector3(...m.hi)).multiplyScalar(0.5), e = new Vector3(...m.hi).sub(new Vector3(...m.lo)).multiplyScalar(0.5);
      // 接触阴影：物体底部的一块柔边压暗。世界竖直方向上的投影尺寸
      const R = new Matrix4().makeRotationFromQuaternion(q.quaternion).elements, ex = [0, 1, 2].map((a) => Math.abs(R[a]) * e.x + Math.abs(R[4 + a]) * e.y + Math.abs(R[8 + a]) * e.z).map((v) => v * d.s), wc = c.clone().multiplyScalar(d.s).applyQuaternion(q.quaternion).add(q.position);
      const bm = shadeM();
      const bl = new Mesh(drape(d.g === 'body' ? [bvh.cabin, bvh.bay] : [bvh[d.g]], wc, ex, m, q.matrix), bm); bm.uniforms.tT.value = bl.geometry.tight; bm.uniforms.uB.value.set(...bl.geometry.box); bl.renderOrder = 0.3; q.renderOrder = 0.5; u.uNear.value = ex[1] < 0.035 && Math.max(ex[0], ex[2]) > 0.09 || d.id === 'trail_map' ? 0.0022 : 0; par.add(bl); q.visible = bl.visible = false; // 影子先画、东西后画：摊平的地图不会被自己的影子盖住；薄东西再往镜头让一点，免得被台面顶穿
      this.items.push({ d, m, mesh: q, blob: bl, u, c, e, ex, wc, home: { p: q.position.clone(), q: q.quaternion.clone(), par }, state: 0, t: 0, gone: false }); yield;
    }
  }
  // 这件东西的“上”在它自己坐标里是哪个方向，以及泥糊到多高
  soil(u, m, d) {
    const q = new Quaternion(...d.q).invert(), up = new Vector3(0, 1, 0).applyQuaternion(q), lo = m.lo, hi = m.hi; let a = 1e9, b = -1e9; for (let i = 0; i < 8; i++) { const h = up.x * (i & 1 ? hi : lo)[0] + up.y * (i & 2 ? hi : lo)[1] + up.z * (i & 4 ? hi : lo)[2]; a = Math.min(a, h); b = Math.max(b, h); }
    const k = 1 / Math.max(0.02, b - a), r = Math.random; u.uMd = { value: new Vector4(up.x * k, up.y * k, up.z * k, -a * k) }; u.uMs = { value: new Vector3(r() * 9, 0.10 + r() ** 1.4 * 0.34, r()) };
  }
  reset() { for (const i of this.items) { i.state = 0; i.t = 0; i.gone = false; i.home.par.add(i.mesh); i.mesh.position.copy(i.home.p); i.mesh.quaternion.copy(i.home.q); i.mesh.scale.setScalar(i.d.s); i.mesh.visible = i.blob.visible = this.on && !(this.hide && this.hide(i.d.zone)); i.u.uLift.value = 0; i.u.uGl.value = 0; i.blob.material.uniforms.k.value = 1; } }
  show(v) { this.on = v; for (const i of this.items) { const h = this.hide && this.hide(i.d.zone); i.mesh.visible = v && !i.gone && !h; i.blob.visible = v && i.state === 0 && !h; } }
  left(zone) { return this.items.filter((i) => i.d.zone === zone && i.state === 0); }
  // 盒体求交，略放大，手指容易点中
  hit(o, d, zones) {
    let best = null, bt = 1e9; for (const i of this.items) { if (i.state || !zones(i.d.zone)) continue; this.inv.copy(i.mesh.matrixWorld).invert(); const O = o.clone().applyMatrix4(this.inv), D = d.clone().transformDirection(this.inv), g = 0.018; let a = -1e9, b = 1e9;
      for (const k of ['x', 'y', 'z']) { const lo = i.c[k] - i.e[k] - g - O[k], hi = i.c[k] + i.e[k] + g - O[k], q = 1 / (D[k] || 1e-9), s = Math.min(lo * q, hi * q), e = Math.max(lo * q, hi * q); a = Math.max(a, s); b = Math.min(b, e); } if (a < b && b > 0 && a < bt) { bt = a; best = i; } }
    return best && { it: best, t: bt };
  }
  // 捡起来的东西画在最前面（顶点里的 up）：手快的人这时已经按下了下一件工具，不能让手柄从它中间戳出来
  // 离车上的面还悬着多少：从最底下三分之一的顶点往下量
  air(j) {
    if (j.air !== undefined) return j.air; const { m, d } = j, B = d.g === 'body' ? [this.bvh.cabin, this.bvh.bay] : [this.bvh[d.g]], M = new Matrix4().compose(j.home.p, j.home.q, new Vector3().setScalar(d.s)), k = m.scl / 65535, V = [], w = this.v; let lo = 9, hi = -9, g = 9;
    for (let a = 0; a < m.pos.length; a += 4) { w.set(m.org[0] + m.pos[a] * k, m.org[1] + m.pos[a + 1] * k, m.org[2] + m.pos[a + 2] * k).applyMatrix4(M); V.push([w.x, w.y, w.z]); lo = Math.min(lo, w.y); hi = Math.max(hi, w.y); }
    const L = V.filter((q) => q[1] < lo + Math.max(0.012, (hi - lo) * 0.35)), n = Math.max(1, L.length / 60 | 0); for (let a = 0; a < L.length; a += n) for (const b of B) { const h = b && b.cast([L[a][0], L[a][1] + 0.012, L[a][2]], [0, -1, 0], 0.5); if (h) g = Math.min(g, L[a][1] - h.p[1]); } return (j.air = g > 8 ? 0 : g);
  }
  // 上面还压着别的，先拿上面那件：把下面的抽走，它就浮在半空了
  top(i) {
    const a = i.wc, e = i.ex; for (const j of this.items) { if (j === i || j.state || j.d.g !== i.d.g) continue; const b = j.wc, f = j.ex, lo = b.y - f[1]; if (lo > a.y - e[1] + 0.004 && lo < a.y + e[1] + 0.03 && Math.abs(b.x - a.x) < e[0] + f[0] - 0.01 && Math.abs(b.z - a.z) < e[2] + f[2] - 0.01 && this.air(j) > 0.013) return this.top(j); } return i;
  }
  take(i) { i = this.top(i); const w = this.view.scene; i.state = 1; i.t = 0; w.attach(i.mesh); i.p0 = i.mesh.position.clone(); i.q0 = i.mesh.quaternion.clone(); i.side = Math.random() < 0.5 ? -1 : 1; }
  drop(i) { i.state = 2; i.gone = true; i.mesh.visible = i.blob.visible = false; }
  update(dt, cam, glow) {
    for (const i of this.items) {
      if (i.state === 0) { const g = glow && glow(i.d.zone) ? 0.5 + 0.5 * Math.sin(this.view.U.shared.uTime.value * 3.2) : 0; i.u.uGl.value += (g * 0.8 - i.u.uGl.value) * Math.min(1, dt * 5); continue; } if (i.state !== 1) continue;
      i.t += dt; i.u.uNear.value = 0; const f = Math.min(1, i.t / 0.95), a = Math.min(1, f / 0.42), e1 = 1 - (1 - a) ** 3, b = Math.max(0, (f - 0.36) / 0.64), e2 = b * b * (3 - 2 * b), M = cam.matrixWorld, R = new Vector3().setFromMatrixColumn(M, 0), Up = new Vector3().setFromMatrixColumn(M, 1), F = new Vector3().setFromMatrixColumn(M, 2).negate();
      const size = Math.max(i.e.x, i.e.y, i.e.z) * i.d.s, off = cam.position.clone().addScaledVector(F, 0.42 + size).addScaledVector(R, i.side * 0.10).addScaledVector(Up, -0.62 - size * 1.3), lift = i.p0.clone().addScaledVector(Up, 0.10 + size * 0.25).lerp(cam.position, 0.16);
      i.mesh.position.copy(i.p0).lerp(lift, e1).lerp(off, e2); const q = new Quaternion().setFromAxisAngle(R, 0.35 * e1 + 0.7 * e2).multiply(new Quaternion().setFromAxisAngle(F, i.side * (0.10 * e1 + 0.5 * e2))); i.mesh.quaternion.copy(q.multiply(i.q0)); i.u.uLift.value = e1; i.u.uGl.value *= 0.8; i.blob.material.uniforms.k.value = 1 - e1; if (e1 > 0.99) i.blob.visible = false;
      if (f >= 1) this.drop(i);
    }
  }
  clear() { for (const i of this.items) { i.mesh.removeFromParent(); i.blob.removeFromParent(); i.mesh.material.dispose(); i.blob.geometry.tight.dispose(); i.blob.geometry.dispose(); i.blob.material.dispose(); } this.items = []; }
  dispose() { this.clear(); }
}
