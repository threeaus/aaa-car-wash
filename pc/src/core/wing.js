import { GLSL3, LinearFilter, LinearMipmapLinearFilter, Matrix4, Mesh, PerspectiveCamera, Scene, ShaderMaterial, Vector3, Vector4, WebGLRenderTarget } from 'three';
import { ROOM } from './glsl.js';
import { PALETTE, palette } from './world.js';

// 门外后视镜里的倒影：站到镜面背后的虚像位置，把房间另画一小张。
// 只画墙、灯、地面，着色器只抄贴图（贴图本来就是 log 编码，原样存下，由镜片着色器还原），几乎不花时间
const VS = `uniform vec3 uOrg;uniform float uScl,uPal;${PALETTE}in vec2 aE;flat out vec4 k;out vec2 u;void main(){u=uv;k=vec4(1.,1.,1.,0.);if(uPal>.5){int i=int(aE.x*65535.+.5);k=vec4(uMA[i].rgb*mix(1.,.45,uMB[i].x),step(6.5,uMB[i].y));}gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(uOrg+position*uScl,1.);}`;
// uC.a：1 直接用 uC 的颜色，0 用贴图乘材质本色（自发光的只取本色），负数是地面——乘上地坪本色，再压两道排水沟
const FS = `precision highp float;uniform sampler2D t;uniform vec4 uC;in vec2 u;flat in vec4 k;out vec4 o;void main(){vec3 c=texture(t,u).rgb;
if(uC.a==0.)c=log2(mix((exp2(c*9.)-1.)*k.rgb,k.rgb*8.,k.a)+1.)/9.;
if(uC.a<0.)c=log2((exp2(c*9.)-1.)*uC.rgb*(1.-.72*smoothstep(.110,.085,abs(abs(u.x*10.-5.)-1.55))*step(abs(7.-u.y*13.6),4.6))+1.)/9.;o=vec4(mix(c,uC.rgb,max(uC.a,0.)),1.);}`;
const W = 320, H = 192, CURVE = 0.75;   // 镜面外凸：半径约 1.3 米，和真车一样看得宽一点
const lg = (v) => Math.min(1, Math.log2(v * 8 + 1) / 9), LAMP = new Vector4(lg(26), lg(25.6), lg(25), 1), BOX = new Vector4(lg(0.06), lg(0.06), lg(0.06), 1), PIC = new Vector4(0, 0, 0, 0), CONC = new Vector4(0.075, 0.077, 0.082, -1);
const mat = (t, c, org, scl, mats = null) => new ShaderMaterial({ glslVersion: GLSL3, vertexShader: VS, fragmentShader: FS, uniforms: { t: { value: t }, uC: { value: c }, uOrg: { value: org }, uScl: { value: scl }, uPal: { value: mats ? 1 : 0 }, ...palette(mats) } });
const lo = [ROOM.x0, 0, ROOM.z0], hi = [ROOM.x1, ROOM.h, ROOM.z1];

// 镜片的平面：朝后的那些三角按面积平均。返回车身坐标里的中心、法线、横竖两轴和半宽半高
function fit(m) {
  const g = m.geometry, P = g.attributes.position, I = g.index, u = m.material.uniforms, o = u.uOrg.value, s = u.uScl.value, a = new Vector3(), b = new Vector3(), c = new Vector3(), n = new Vector3(), q = new Vector3(), T = [];
  const at = (i, v) => v.fromBufferAttribute(P, i).multiplyScalar(s).add(o);
  for (let i = 0; i < I.count; i += 3) { at(I.getX(i), a); at(I.getX(i + 1), b); at(I.getX(i + 2), c); q.subVectors(b, a).cross(c.sub(a)); if (q.z < -0.3 * q.length()) { n.add(q); T.push(i); } }
  n.normalize(); const v = new Vector3(0, 1, 0).addScaledVector(n, -n.y).normalize(), h = new Vector3().crossVectors(n, v), B = [9, -9, 9, -9], k = new Vector3(); let d = 0, w = 0;
  for (const i of T) for (let j = 0; j < 3; j++) { at(I.getX(i + j), a); const x = a.dot(h), y = a.dot(v); B[0] = Math.min(B[0], x); B[1] = Math.max(B[1], x); B[2] = Math.min(B[2], y); B[3] = Math.max(B[3], y); d += a.dot(n); w++; }
  k.addScaledVector(h, (B[0] + B[1]) / 2).addScaledVector(v, (B[2] + B[3]) / 2).addScaledVector(n, d / w); return { m, c: k, n, h, v, x: (B[1] - B[0]) / 2, y: (B[3] - B[2]) / 2 };
}

export class Wings {
  constructor(view, room, tRoom, floor) {
    this.v = view; this.s = new Scene(); this.s.matrixWorldAutoUpdate = false; this.cam = new PerspectiveCamera(); this.cam.matrixAutoUpdate = this.cam.matrixWorldAutoUpdate = false; this.L = []; this.last = [];
    for (const m of room) { const u = m.material.uniforms, k = m.userData.kind, q = new Mesh(m.geometry, mat(tRoom, k === 'lamps' ? LAMP : k === 'lampbox' ? BOX : PIC, u.uOrg.value, u.uScl.value, k === 'room' ? m.userData.mats : null)); q.matrixAutoUpdate = false; this.s.add(q); }
    this.f = new Mesh(floor.geometry, mat(null, CONC, new Vector3(), 1)); this.f.matrixAutoUpdate = false; this.f.matrix.copy(floor.matrix); this.f.matrixWorld.copy(floor.matrix); this.s.add(this.f);
    this.rt = [0, 1].map(() => new WebGLRenderTarget(W, H, { generateMipmaps: true, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, samples: 4 }));
  }
  bind(pack) { this.f.material.uniforms.t.value = pack.tFloor; this.L = []; pack.car.group.traverse((m) => { if (m.isMesh && /__mirror$/.test(m.name)) this.L.push(Object.assign(fit(m), { rt: this.rt[this.L.length % 2], key: null })); }); }
  // 头一回照到镜子才现编现配会顿一下：开场闲着时各空画一次（墙和地面的顶点格式不同，两块贴图也各要建一份）
  warm(dot) { return [this.s.children[0], this.f].map((q, i) => [q.material, () => dot(this.v.renderer, q, this.rt[i])]); }
  update() { for (const w of this.L) this.one(w); }
  one(w) {
    const { v: { camera: cam, renderer: r, U }, cam: C } = this, u = w.m.material.uniforms, on = u.uMn.value; w.m.updateWorldMatrix(true, false); const M = w.m.matrixWorld, c = w.c.clone().applyMatrix4(M), n = w.n.clone().transformDirection(M), h = w.h.clone().transformDirection(M), v = w.v.clone().transformDirection(M);
    const e = cam.position, to = c.clone().sub(e), l = to.length(), face = -to.dot(n) / l, px = 2 * w.x / l * cam.projectionMatrix.elements[5] * U.shared.uRes.value.y / 2, s = c.clone().project(cam), out = 1 + 2.4 * w.x / l * cam.projectionMatrix.elements[0];
    // 背对着、擦着边看、太小或在画面外：用环境图那份就够了
    const k = s.z > 1 || Math.abs(s.x) > out || Math.abs(s.y) > out || px < 12 ? 0 : Math.max(0, Math.min(1, (face - 0.10) / 0.12)); on.set(n.x, n.y, n.z, k); if (!k) { w.key = null; return; }
    const key = [e.x, e.y, e.z, c.x, c.y, c.z, n.x, n.y, n.z]; if (w.key && key.every((q, i) => Math.abs(q - w.key[i]) < 2e-4)) return; w.key = key;
    // 虚像：眼睛关于镜面的对称点，从那儿透过镜框往外看
    const d = -to.dot(n), E = e.clone().addScaledVector(n, -2 * d), X = new Vector3().crossVectors(n, v); C.matrixWorld.makeBasis(X, v, n.clone().negate()).setPosition(E); C.matrixWorldInverse.copy(C.matrixWorld).invert();
    // 镜框四周各处看出去落在墙上哪里，取景框就开到哪里
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; const q = new Vector3(), R = new Vector3(), m = new Vector3();
    for (let i = -2; i < 3; i++) for (let j = -2; j < 3; j++) {
      q.copy(c).addScaledVector(h, w.x * i / 2).addScaledVector(v, w.y * j / 2); m.copy(q).sub(c).multiplyScalar(CURVE).add(n).normalize(); R.copy(q).sub(e).normalize(); R.addScaledVector(m, -2 * R.dot(m)); let t = 1e9; ['x', 'y', 'z'].forEach((a, o) => { const z = R[a]; if (Math.abs(z) > 1e-5) t = Math.min(t, ((z > 0 ? hi : lo)[o] - q[a]) / z); });
      q.addScaledVector(R, Math.max(0.05, t)).applyMatrix4(C.matrixWorldInverse); if (q.z > -0.02) continue; const a = q.x / -q.z, b = q.y / -q.z; x0 = Math.min(x0, a); x1 = Math.max(x1, a); y0 = Math.min(y0, b); y1 = Math.max(y1, b);
    }
    if (!(x1 > x0)) { on.w = 0; w.key = null; return; } const gx = (x1 - x0) * 0.03, gy = (y1 - y0) * 0.03, N = Math.max(0.02, d * 0.98); C.projectionMatrix.makePerspective((x0 - gx) * N, (x1 + gx) * N, (y1 + gy) * N, (y0 - gy) * N, N, 40); C.projectionMatrixInverse.copy(C.projectionMatrix).invert();
    r.setRenderTarget(w.rt); r.clear(); r.render(this.s, C); r.setRenderTarget(null); u.tMir.value = w.rt.texture; u.uMv.value.multiplyMatrices(C.projectionMatrix, C.matrixWorldInverse); u.uMc.value.set(c.x, c.y, c.z, Math.max(0, Math.log2(W / px)));
  }
}
export const wingU = () => ({ tMir: { value: null }, uMv: { value: new Matrix4() }, uMn: { value: new Vector4() }, uMc: { value: new Vector4() } });
