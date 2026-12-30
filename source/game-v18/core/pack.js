import { CanvasTexture, ClampToEdgeWrapping, Matrix4, NoColorSpace, Vector4 } from 'three';
import { BVH } from './bvh.js';
import { Car, dirty, wheelMatrix } from './car.js';
import { DirtSim, Probe } from './dirt.js';
import { shell } from './soft.js';
import { loadBin, loadTex, parseGeo, parsePoints } from './assets.js';
import { decalCanvas, EXT_LOOK, WHEEL_LOOK } from './world.js';
import { CARS } from './cars.js';

// 贴图里的分区码：1 车身/车厢 2 主驾门 3 箱盖 4 前后备箱。带码的笔刷只作用于同码区域，隔着隔板洗不到对面
export const GROUP = { body: 1, cabin: 1, bay: 4, doorRL: 1, doorFL: 2, trunk: 3 };
export const TILES = [[0, 0, 0.5], [0.5, 0, 0.5], [0, 0.5, 0.5], [0.5, 0.5, 0.5]];

// 下载与解析（不碰 GPU 状态贴图），tick 用于进度
export async function fetchExt(key, aniso, tick = (p) => p) {
  const c = CARS[key], A = c.ext, tex = (n, o) => tick(loadTex(A + n, o));
  const [e, px, w, pb, wb, soft, tAO, tFloor, tWAO, tTyre, tTread, tMud] = await Promise.all([...['ext.bin', 'px.bin', 'wheel.bin', 'probe.bin', 'wprobe.bin', 'soft.bin'].map((n) => tick(loadBin(A + n))), tex('ext_ao.jpg'), tex('floor.jpg', { mip: false }), tex('wheel_ao.jpg'), tex('tyre_h.jpg', { repeat: true, aniso }), tex('tread_h.jpg', { repeat: true, aniso }), c.grime === 'mud' ? tex('mud.jpg', { repeat: true, aniso }) : null]);
  tTyre.wrapT = ClampToEdgeWrapping; return { key, cfg: c, soft, geo: parseGeo(e), px: parseGeo(px), wgeo: parseGeo(w), pts: parsePoints(pb), wpts: parsePoints(wb), tAO, tFloor, tWAO, tTyre, tTread, tMud };
}
// 建立污渍贴图、判定点与网格，一口气做完
export function buildExt(v, k) { for (const _ of extSteps(v, k)); return k; }
// 分段建：每个 yield 都可以歇一帧；交出来的若是函数，等它答 true 再往下走。wait：外面肯等，读回显卡就走异步
export function* extSteps(v, k, wait = false) {
  const { renderer, tier, half, U } = v, c = k.cfg, h = k.h = k.pts.h, look = tier ? (v.lite ? 1024 : 2048) : 512, H = h.dims.h, W = h.cabin.windshield; k.tiles = TILES;
  k.sim = new DirtSim(renderer, k.geo.meshes.filter(dirty).map((m) => ({ ...m, code: GROUP[m.group] })), k.tAO, { size: v.simSize, look, half, later: wait, dense: true }); while (k.sim.todo.length) { yield; k.sim.todo.shift()(); } k.mac = yield* shell(k.soft); k.soft = null; renderer.initTexture(k.mac.t); { const u = k.sim.u; u.tMac.value = k.mac.t; u.uMac0.value = k.mac.o; u.uMac1.value = k.mac.s; } yield;
  const dc = new CanvasTexture(decalCanvas()); dc.colorSpace = NoColorSpace; const uMudK = { value: c.mud };
  k.sim.makeLook(EXT_LOOK, { tDecal: { value: dc }, uWs: { value: new Vector4(-W[0][0], W[0][1], -W[1][0], W[1][1]) }, uHs: { value: 1.5 / H }, uMudK }); dc.dispose();
  k.wsim = new DirtSim(renderer, h.wheels.flatMap((w, i) => k.wgeo.meshes.filter((m) => m.geo).map((m) => ({ ...m, code: m.mat === 'rubber' ? 2 : 1, tile: TILES[i], M: wheelMatrix(w, m.mat === 'caliper') }))), k.tWAO, { size: tier ? 1024 : 512, look: tier ? 1024 : 512, half, flow: false, later: wait }); while (k.wsim.todo.length) { yield; k.wsim.todo.shift()(); } k.wsim.makeLook(WHEEL_LOOK, { uMudK }); yield;
  k.probe = new Probe(renderer, k.sim, k.pts, wait); if (k.probe.sync) { yield () => k.probe.got(); k.probe.proof(); } yield;
  // 轮子判定点的 uv 是模板坐标，按所属轮位平移到对应分格
  const w = k.wpts, U2 = new Uint16Array(w.U.length); for (let i = 0; i < w.n; i++) { let b = 0; while (!((w.M[i] >>> b) & 1)) b++; const t = TILES[h.wst[b].wi]; for (let q = 0; q < 2; q++) U2[i * 2 + q] = Math.round((t[q] + w.U[i * 2 + q] / 65535 * t[2]) * 65535); }
  const wp = new Float32Array(w.n * 3), wn = new Float32Array(w.n * 3), wm = h.wheels.map((q) => [wheelMatrix(q, false), wheelMatrix(q, true)]); for (let i = 0; i < w.n; i++) { let b = 0; while (!((w.M[i] >>> b) & 1)) b++; const e = wm[h.wst[b].wi][w.mt[i] === 2 ? 0 : 0].elements, p = i * 3; for (let q = 0; q < 3; q++) { wp[p + q] = e[q] * w.P[p] + e[4 + q] * w.P[p + 1] + e[8 + q] * w.P[p + 2] + e[12 + q]; wn[p + q] = e[q] * w.N[p] + e[4 + q] * w.N[p + 1] + e[8 + q] * w.N[p + 2]; } }
  k.wprobe = new Probe(renderer, k.wsim, { ...w, U: U2, P: wp, N: wn }, wait); if (k.wprobe.sync) { yield () => k.wprobe.got(); k.wprobe.proof(); }
  const tree = function* (m) { yield; const B = new BVH(m, true); yield* B.grow(); return B; }; k.bvh = {}; for (const m of k.px.meshes) k.bvh[m.group] = yield* tree(m); k.wbvh = yield* tree(k.wgeo.meshes.find((m) => m.name === 'px_wheel')); yield; k.wmat = h.wheels.map((q) => wheelMatrix(q)); k.winv = k.wmat.map((m) => new Matrix4().copy(m).invert());
  k.car = new Car(k, U);
}
export function disposeExt(k) { k.car.dispose(); for (const x of [k.sim, k.wsim, k.probe, k.wprobe, k.tAO, k.tFloor, k.tWAO, k.tTyre, k.tTread, k.tMud, k.mac && k.mac.t]) if (x) x.dispose(); }
