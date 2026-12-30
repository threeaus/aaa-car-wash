import { Matrix4, PerspectiveCamera, Quaternion, Vector3 } from 'three';
import { NB, T } from './dirt.js';
import { hoseAt, makeCloth, makeFoamGun, makeLance, makeMitt, makeScraper, makeSpray, makeVac, makeBrush, makePad, makeWheelBrush } from './tools.js';
import { drape, makeTowel } from './towel.js';
import { Debris } from './debris.js';
import { Halo } from './halo.js';
import { GROUP } from './pack.js';
import { arc, azOf, poseAz, Rail } from './rail.js';
import { dice } from '../detail/splat.js';

// 每件工具：r 作用半径(m) k 强度 need 过关比例 ok 单点是否达标 hint 残留物在状态分量上的权重
// blob：宽松步骤里也不放过的整块空白的半径
// lax：宽松步骤，达标后余下的零星处由工具顺势收尾；接近完成时作用半径渐增
// lift：水冲过去，扒在上面的刹车粉也一起带走
// only 6：轮子上只看轮圈、刹车盘洗到没有。浮灰落在黑胶上肉眼看不出来，不拿它为难人，收尾时一并冲掉
export const OPS = {
  jet: { name: '高压冲洗', tool: 'lance', type: T.JET, r: 0.26, k: 1.7, need: 0.93, ok: (S, k) => S[k] < 0.13, hint: [1, 0, 0, 0, 0] },
  wjet: { name: '冲洗轮毂', tool: 'lance', type: T.JET, r: 0.17, k: 1.35, need: 0.88, lax: 1, only: 6, ok: (S, k) => S[k] < 0.13, hint: [1, 0, 0, 0, 0] },
  iron: { name: '喷除铁锈粉', tool: 'spray', type: T.IRON, r: 0.22, k: 2.6, need: 0.76, lax: 1, only: 6, ok: (S, k) => S[k + 2] > 0.30, hint: [0, 0, -1.6, 0, 0.75] },
  wbrush: { name: '刷洗轮毂', tool: 'brush', type: T.SCRUB, r: 0.135, k: 4.6, need: 0.80, lax: 1, only: 6, ok: (S, k) => S[k + 1] < 0.14 && S[k] < 0.2, hint: [0.6, 1, 0, 0, 0] },
  wrinse: { name: '冲净轮毂', tool: 'lance', type: T.JET, r: 0.21, k: 1.8, need: 0.88, lax: 1, lift: 1, ok: (S, k) => S[k + 2] < 0.12 && S[k + 1] < 0.2, hint: [0, 0.8, 1, 0, 0] },
  oil: { name: '轮胎抹油', tool: 'pad', type: T.OIL, r: 0.085, k: 2.6, need: 0.80, lax: 1, only: 1, g: 2, ok: (S, k) => S[k + 3] > 0.45, hint: [0, 0, 0, -1.6, 0.8] },
  foam: { name: '雪花泡沫', tool: 'foam', type: T.FOAM, r: 0.58, k: 4.0, need: 0.80, lax: 1, blob: 0.17, ok: (S, k) => S[k + 2] > 0.42, hint: [0, 0, -1.6, 0, 0.8] },
  mitt: { name: '手套擦洗', tool: 'mitt', type: T.MITT, r: 0.17, k: 3.0, need: 0.77, lax: 1, ok: (S, k) => S[k + 1] < 0.11, did: (S, k) => S[k + 2] < 0.5, fin: (S, k) => S[k + 1] < 0.11 && S[k + 2] < 0.46, hint: [0, 1.2, 0, 0, 0] },
  rinse: { name: '冲净泡沫', tool: 'lance', type: T.JET, r: 0.29, k: 1.5, need: 0.96, ok: (S, k) => S[k + 2] < 0.12, hint: [0, 0, 1, 0, 0] },
  dry: { name: '擦干车身', tool: 'towel', type: T.TOWEL, r: 0.30, k: 2.1, need: 0.955, ok: (S, k) => S[k + 3] < 0.13 && S[k + 2] < 0.12, hint: [0, 0, 0.6, 0.8, 0] },
  pick: { name: '收拾杂物', tool: '', r: 0.1, k: 0, need: 1, hint: [0, 0, 0, 0, 0] },
  vac: { name: '吸尘', tool: 'vac', type: T.VAC, r: 0.14, k: 2.8, need: 0.765, lax: 1, ok: (S, k) => S[k] < 0.13, hint: [1, 0, 0, 0, 0] },
  scrape: { name: '铲除泥浆', tool: 'scraper', type: T.VAC, r: 0.125, k: 3.0, need: 0.80, lax: 1, only: 7, ok: (S, k) => S[k] < 0.13, hint: [1, 0, 0, 0, 0] },
  brush: { name: '泡沫刷洗', tool: 'brush', type: T.BRUSH, r: 0.16, k: 3.6, need: 0.765, lax: 1, ok: (S, k) => S[k + 1] < 0.13, hint: [0, 1.2, 0, 0, 0] },
  cloth: { name: '擦净', tool: 'cloth', type: T.CLOTH, r: 0.132, k: 1.7, need: 0.77, lax: 1, ok: (S, k) => S[k + 2] < 0.11 && S[k + 3] < 0.16 && S[k + 1] < 0.13 && S[k] < 0.2, hint: [0.6, 0.9, 1, 0.6, 0] },
};
// 东西表面按面积匀匀地取 200 个点（顶点疏密不匀：纸袋的大平面上一个都没有，提手上一大把）
const skinOf = (m, N = 200) => {
  const P = m.pos, I = m.idx, s = m.scl / 65535, at = (k) => [P[k * 4] * s, P[k * 4 + 1] * s, P[k * 4 + 2] * s], C = [0], L = []; for (let t = 0; t < I.length; t += 3) { const a = at(I[t]), b = at(I[t + 1]), c = at(I[t + 2]), u = b[0] - a[0], v = b[1] - a[1], w = b[2] - a[2], x = c[0] - a[0], y = c[1] - a[1], z = c[2] - a[2]; C.push(C[C.length - 1] + Math.hypot(v * z - w * y, w * x - u * z, u * y - v * x)); }
  for (let j = 0, k = 0; j < N; j++) { const g = (j + 0.5) / N * C[C.length - 1]; while (C[k + 1] < g) k++; let p = (j * 0.618034) % 1, q = (j * 0.754878) % 1; if (p + q > 1) { p = 1 - p; q = 1 - q; } const a = at(I[k * 3]), b = at(I[k * 3 + 1]), c = at(I[k * 3 + 2]); L.push(new Vector3(...[0, 1, 2].map((e) => m.org[e] + a[e] + (b[e] - a[e]) * p + (c[e] - a[e]) * q))); } return L;
};
// 糊满厚泥的车：Feed 里那一角一冲就走，进了详情页才慢慢冲
const MUDFAST = { ...OPS, jet: { ...OPS.jet, r: 0.34, k: 1.05 }, wjet: { ...OPS.wjet, k: 2.2 } };
// 手套擦过还留多厚一层薄沫，留给后面冲
const FILM = 0.15;
// 洗法。普通洗：里外都洗，不碰后备箱。精洗：二排洗全，加后备箱。至尊洗：再加轮子喷除铁锈粉、刷洗，轮胎抹油，车内擦之前先打一整遍泡沫。
// 三种洗法共有的工序，力度、站位、脏污全都一样：洗得更讲究只是多做几道，绝不拖慢任何一道
export const PLAN = { EASY: 0, FINE: 1, FULL: 2 };
// 洗得越讲究，擦完车内越亮：皮色更润、台面照得出灯影、地毯有顺毛纹
export const GLOSS = [0, 0.45, 1];
// 每道的 [半径, 力度, 过关比例]。mud 是糊满泥的车，水量更大，泥也更难冲
const DIAL = {
  jet: [0.32, 1.45, 0.90], wjet: [0.17, 0.30, 0.90], iron: [0.15, 1.05, 0.80], wbrush: [0.13, 3.2, 0.80], wrinse: [0.20, 1.40, 0.85], oil: [0.085, 2.6, 0.80],
  foam: [0.44, 1.90, 0.86], mitt: [0.24, 5.0, 0.80], rinse: [0.31, 1.15, 0.92], dry: [0.33, 2.2, 0.90],
  vac: [0.155, 2.4, 0.82], scrape: [0.145, 2.8, 0.82], brush: [0.165, 3.2, 0.80], cloth: [0.150, 1.7, 0.82],
}, MUD = { ...DIAL, jet: [0.40, 1.12, 0.90], wjet: [0.18, 0.45, 0.90], wbrush: [0.135, 3.8, 0.80], mitt: [0.28, 5.2, 0.80], rinse: [0.34, 1.15, 0.92], dry: [0.36, 2.5, 0.90] };
// 轮子只有冲洗这一道的，刹车粉也得冲净才算
const ONCE = { lift: 1, ok: (S, k) => S[k] < 0.13 && S[k + 1] < 0.2, hint: [1, 0.8, 0, 0, 0] };
// 大机位离得远，单点小漏不计较，但不许留整块空白（blob）；车内只弄脏一部分，判定也只看脏过的地方（only 7）。打过泡沫的，沫盖到哪儿就得擦到哪儿
const RIMS = new Set(['wjet', 'iron', 'wbrush', 'wrinse', 'oil']), CAB = new Set(['vac', 'scrape', 'brush', 'cloth']);
// 至尊洗擦的是一整车的沫，不只是脏过的地方：抹布大一圈、更吃水，每处用的时间和普通洗一样
const SOAK = { r: 0.175, k: 2.8 };
const dial = (D, p) => Object.fromEntries(Object.entries(OPS).map(([id, o]) => { const d = D[id]; return [id, !d ? o : { ...o, r: d[0], k: d[1], need: d[2], lax: 1, ...(CAB.has(id) ? (id === 'cloth' && p === PLAN.FULL ? SOAK : { only: 7 }) : RIMS.has(id) ? {} : { blob: 0.20 }), ...(id === 'wjet' && p !== PLAN.FULL ? ONCE : {}) }]; }));
export const WASH = [0, 1, 2].map((p) => [dial(DIAL, p), dial(MUD, p)]), FEED = [OPS, MUDFAST];
// 车内停哪几处：[车厢, 后备箱]，先普通洗，后精洗和至尊洗。次序跟着站位编号走，不走回头路
const STOPS = {
  sedan: [[['door', 'seat', 'wheel', 'console', 'pdash', 'pseat', 'rearR', 'rearL'], []], [['door', 'seat', 'foot', 'wheel', 'console', 'pdash', 'pseat', 'rearR', 'rearL', 'backL', 'backC', 'backR'], ['trunkL', 'trunkR', 'lidR']]],
  sport: [[['door', 'seat_d', 'wheel', 'console', 'dash_p', 'seat_p', 'rear'], []], [['door', 'sill', 'seat_d', 'foot_d', 'wheel', 'console', 'dash_p', 'door_p', 'seat_p', 'rear', 'seat_in'], ['frunk_l', 'frunk_r', 'hood']]],
  suv: [[['door', 'seat', 'wheel', 'console', 'pdash', 'pseat', 'rearR', 'rearC', 'rearL'], []], [['door', 'foot', 'seat', 'wheel', 'console', 'pdash', 'pseat', 'rearR', 'rearC', 'rearL', 'backL', 'backR'], ['cargoR', 'cargo', 'cargoL']]],
};
// 轮子按洗法分几道。糊着厚泥的，喷除铁锈粉之前先冲一遍泥
const RIM = [['wjet'], ['wjet'], ['iron', 'wbrush', 'wrinse']];
// 车外各有几处：存档按这个认出车内从哪儿开始
export const EXT = [28, 28, 32];
// 大工序
export const STAGES = ['冲洗', '轮毂', '泡沫', '擦洗', '冲净', '擦干', '轮胎', '内饰', '后备箱'];
const ROW = { 0: 'jet', 2: 'foam', 3: 'mitt', 4: 'rinse', 5: 'dry' }, GUNS = new Set(['lance', 'foam', 'spray']), LOOSE = new Set(['vac', 'scrape']);
// 喷的站四个斜角（0–3），一眼看到半辆车。擦的离得近些（4–9：车头、左前、左后、车尾、右后、右前）：一侧要分前后两处停，竖着的屏幕装不下整条车侧。
// 次序首尾相接。擦干收在左前，抹油收在左后，两处一转身都是驾驶门
const LOOP = { 0: [0, 1, 2, 3], 2: [0, 1, 2, 3], 3: [4, 5, 6, 7, 8, 9], 4: [3, 2, 1, 0], 5: [4, 9, 8, 7, 6, 5] }, WLOOP = [1, 3, 2, 0], OLOOP = [0, 1, 3, 2];
// 采样点归属的位：0–11 是绕车十二个取样方位看得到的，12–21 是真正停下来洗的大机位
const WIDE = 12;
export const HERO = { sedan: poseAz(20, 6, 6.15, [-0.30, 0.92, 0.70], 68), suv: poseAz(24, 5, 6.0, [-0.28, 1.12, 0.60], 68), sport: poseAz(24, 7, 5.6, [-0.20, 0.72, 0.60], 66) };
export const FEEDCAM = { sedan: poseAz(40, 13, 5.6, [0.12, 0.98, 0.55], 58), suv: poseAz(40, 12, 5.7, [0.12, 1.16, 0.55], 58), sport: poseAz(40, 14, 5.2, [0.12, 0.80, 0.50], 58) };
// 十个大机位。of 是它看得见的取样方位（ring 序号），判定点从那几处拼出来
const wides = (key) => {
  const F = FEEDCAM[key], [x, y, z] = F.t, sport = key === 'sport', d = { sedan: 5.6, suv: 5.7, sport: 5.2 }[key], e = sport ? 1.35 : 1.45, tz = sport ? 0.8 : 1;
  const c = (id, az, sx, sz, of) => ({ id, ...poseAz(az, 13, d, [x * sx, y, z * sz], 58), of }), f = (id, az, el, r, t, fov, of, top) => ({ id, ...poseAz(az, el, r, [t[0], y - 0.12, t[1]], fov), of, top });
  // 侧面的站得高些，看得到车顶靠自己这半边；斜着看过去，翼子板、门板和后翼子板都正对得着
  const side = (id, sx, sz, of) => f(id, sx > 0 ? (sz > 0 ? 64 : 116) : sz > 0 ? 296 : 244, 22, 4.3, [0.4 * sx, tz * sz], 66, of, 2.2);
  return [c('qFL', 40, 1, 1, [0, 1, 2, 3, 4]), c('qRL', 140, 1, -1, [7, 6, 5, 4, 3]), c('qRR', 220, -1, -1, [7, 6, 8, 9, 10]), c('qFR', 320, -1, 1, [0, 1, 11, 10, 9]),
    f('qF', 0, 20, 4.5, [0, e], 58, [0, 1, 2, 11]), side('qLF', 1, 1, [1, 2, 3, 4]), side('qLR', 1, -1, [6, 5, 4, 3]), f('qR', 180, 20, 4.5, [0, -e], 58, [7, 6, 5, 8]), side('qRB', -1, -1, [6, 8, 9, 10]), side('qRA', -1, 1, [1, 11, 10, 9])];
};
// 工具贴面一侧的轮廓点（工具局部坐标，米）
// 车内工具的深度整体前移一截：贴着零件时不会有任何一段扎进去；差得更远的才需要抬起来
const NEAR = 0.18, NEARX = 0.07;
// 工具外轮廓：沿 26 个方向各取最远的顶点，长柄再加杆身中段几点（两头都露着、中间扎进轮胎也要查得到。软管除外：离吸头 30cm 以外的管子碰到座椅，不该把吸头顶起来）
// 枪身取样点：外廓极点、枪杆中线，最后一个是水管接口
const gunPts = (m, hs) => { const g = m.geometry.attributes, A = g.position.array, K = g.aK.array; let y1 = 0; for (let i = 0; i < g.position.count; i++) if (K[i * 2 + 1] >= 0) y1 = Math.max(y1, A[i * 3 + 1]); return [...outline(m).map((q) => new Vector3(...q)), ...[0.15, 0.3, 0.45, 0.6, 0.75, 0.9].map((u) => new Vector3(0, y1 * u, 0)), hs.clone()]; };
const outline = (m) => {
  if (m.userData.foot) return m.userData.foot; const g = m.geometry.attributes, A = g.position.array, K = g.aK && g.aK.array, D = [], S = new Set(); for (let x = -1; x < 2; x++) for (let y = -1; y < 2; y++) for (let z = -1; z < 2; z++) if (x || y || z) D.push([x, y, z, -1e9, 0]);
  for (let i = 0, n = g.position.count; i < n; i++) { const x = A[i * 3], y = A[i * 3 + 1], z = A[i * 3 + 2]; if (K && K[i * 2 + 1] < 0 || x * x + y * y + z * z > 0.09) continue; for (const d of D) { const v = x * d[0] + y * d[1] + z * d[2]; if (v > d[3]) { d[3] = v; d[4] = i; } } }
  for (const d of D) S.add(d[4]); return (m.userData.foot = [...S].map((i) => [A[i * 3], A[i * 3 + 1], A[i * 3 + 2]]).concat(m.userData.spine || []));
};
// 车里每一格的样子：[浮灰, 油污, 泡沫, 水]，null 是照原样。. 没动过 d 没吸但洇湿了 v 吸过 u 吸过又洇湿 c 擦净 w 净了还湿着 p–r 油污去了些 P–R 同前但湿着 e–m 有沫（三档厚薄 × 三档油污）
const MARKS = { d: [null, null, 0, 0.5], v: null, u: [0, null, 0, 0.5], c: [0, 0, 0, 0], w: [0, 0, 0, 0.5] }; [...'pqr'].forEach((q, i) => { MARKS[q] = [0, [0.09, 0.28, 0.6][i], 0, 0]; MARKS[q.toUpperCase()] = [0, [0.09, 0.28, 0.6][i], 0, 0.5]; }); [...'efghijklm'].forEach((q, i) => { MARKS[q] = [0, [0.05, 0.28, 0.6][i % 3], [0.2, 0.42, 0.7][Math.floor(i / 3)], 0.6]; });
const v3 = (a) => new Vector3(a[0], a[1], a[2]), rn = () => Math.random() - 0.5, UP = new Vector3(0, 1, 0);

const TIGHT = 0.75; // 补印半径占到最近一处没洗的地方距离的几成
export class Session {
  constructor(view, audio) {
    this.v = view; this.audio = audio; this.plan = this.sd = 0; this.grip = 0; this.lo = 0; this.holdT = 0; this.pw = 0; this.scr = [390, 844]; this.inOk = false; this.time = 0; this.brushes = []; this.settle = null; this.ci = 0; this.k = 0; this.oi = 0; this.shut = { doorFL: 0, trunk: 0 }; this.gate = { doorFL: 0, trunk: 0 };
    this.rail = new Rail(FEEDCAM.sedan); this.offY = this.offP = 0; this.goY = this.goP = 0; this.roam = 0;
    this.hit = null; this.prev = null; this.down = false; this.ptr = null; this.toolK = 0; this.tip = new Vector3(); this.at = new Vector3(); this.nrm = new Vector3(0, 1, 0); this.vel = new Vector3(); this.way = new Vector3(0.3, -0.9, 0.3).normalize(); this.inv = new Matrix4();
    const U = view.U; this.kit = { ext: { lance: makeLance(U), foam: makeFoamGun(U), spray: makeSpray(U), brush: makeWheelBrush(U), mitt: makeMitt(U), towel: makeTowel(U) }, int: {} }; for (const k in this.kit.ext) { if (!GUNS.has(k)) this.kit.ext[k].material.uniforms.uNear.value = NEARX; this.addTool(this.kit.ext[k]); }
    this.leaves = new Debris(U, 'leaf', 90, 1); this.clods = new Debris(U, 'clod', 170, 1); view.scene.add(this.leaves.mesh, this.clods.mesh); this.wetness = 0; this.p = 0; this.hc = new Vector3(); this.hk = 0; this.hw = null; this.idle = 0; this.bestP = 0; this.auto = null; this.guide = null; this.mess = []; this.slip = false; this.helps = null; this.aidN = 0; this.aidT = 0; this.good = null; view.fx.land = (q) => this.land(q); this.setPack();
  }
  addTool(m) { m.visible = false; m.renderOrder = 8; this.v.scene.add(m); }
  // ---- 车辆与任务表
  setPack() { const k = this.v.pack, h = k.h; this.pk = k; this.mud = k.cfg.grime === 'mud'; this.run = []; this.sb = []; this.offH = 0; this.key = k.key; this.dropInterior(); this.shut = { doorFL: 0, trunk: 0 }; this.gate = { doorFL: 0, trunk: 0 }; this.ring = h.ext; this.wide = wides(k.key); this.stand = null; this.corner = { st: 0, sp: 'ext', bit: 2, cam: h.ext[2], ops: ['jet'] }; this.wst = h.wst; { const W = h.cabin.windshield[0], P = k.probe, L = (P.skip = new Uint8Array(P.count)); for (let i = 0; i < P.count; i++) L[i] = Math.abs(P.P[i * 3 + 2] + W[0]) < 0.20 && Math.abs(P.P[i * 3 + 1] - W[1]) < 0.17 ? 1 : 0; } this.centre(k.probe); this.buildTasks(); this.reset(); }
  // 画面两侧、侧对镜头的地方洗起来别扭，提示圈也总往那儿跑：能在别的站正着洗到的，这一站就不管；
  // 哪一站都不正对的边角不参与判定，收尾时一并带净
  centre(P) {
    if (P.C) return; P.M = Uint32Array.from(P.M); const C = (P.C = P.M.slice()), c = new PerspectiveCamera(50, 0.5, 0.1, 50), v = new Vector3(), n = new Vector3(), d = new Vector3();
    this.ring.forEach((q, b) => { c.position.set(...q.p); c.fov = q.fov; c.lookAt(...q.t); c.updateMatrixWorld(); c.updateProjectionMatrix(); for (let i = 0; i < P.count; i++) if ((P.M[i] >>> b) & 1) { v.set(P.P[i * 3], P.P[i * 3 + 1], P.P[i * 3 + 2]); n.set(P.N[i * 3], P.N[i * 3 + 1], P.N[i * 3 + 2]); const f = d.copy(c.position).sub(v).normalize().dot(n); v.project(c); if (Math.abs(v.x) > 0.70 || f < 0.24) C[i] &= ~(1 << b); } });
    // 大机位离得远：细机位看得见的地方，从这里看可能被轮拱、后视镜、尾翼挡住。喷不到的不算数，留给收尾
    const G = Object.values(this.pk.bvh), hid = (o, i) => { d.set(P.P[i * 3], P.P[i * 3 + 1], P.P[i * 3 + 2]).sub(o); const l = d.length(); d.divideScalar(l); const O = [o.x, o.y, o.z], V = [d.x, d.y, d.z]; return G.some((g) => g.cast(O, V, l - 0.04)); };
    // 同一道工序的几个站位各管一片：两站都看得到的地方归看得最正的那一站，后面的站到了才有活可干
    const share = (L, see) => { const sc = new Float32Array(P.count), ow = new Int8Array(P.count).fill(-1); L.forEach(([q, k]) => { c.position.set(...q.p); c.fov = q.fov; c.lookAt(...q.t); c.updateMatrixWorld(); c.updateProjectionMatrix(); for (let i = 0; i < P.count; i++) { if (!see(i, q, k)) continue; v.set(P.P[i * 3], P.P[i * 3 + 1], P.P[i * 3 + 2]); n.set(P.N[i * 3], P.N[i * 3 + 1], P.N[i * 3 + 2]); const f = d.copy(c.position).sub(v).normalize().dot(n); v.project(c); const x = Math.abs(v.x), o = f * (1 - 0.7 * x) * (q.top && n.y > 0.5 ? q.top : 1); if (f < 0.08 || x > 0.98 || Math.abs(v.y) > 0.95) continue; P.M[i] |= 1 << (WIDE + k); if (x > 0.80 || f < 0.24 || o <= sc[i] || hid(c.position, i)) continue; sc[i] = o; ow[i] = k; } }); for (let i = 0; i < P.count; i++) if (ow[i] >= 0) C[i] |= 1 << (WIDE + ow[i]); };
    const W = this.wide.map((q, k) => [q, k]), of = this.wide.map((q) => q.of.reduce((a, i) => a | (1 << i), 0)), wide = (i, q, k) => P.M[i] & of[k]; share(W.slice(0, 4), wide); share(W.slice(4), wide);
  }
  buildTasks() {
    const L = [], p = this.plan, wheels = (st, A, ops) => { for (const i of A) L.push({ st, sp: 'wheel', bit: i, cam: this.wst[i], ops }); };
    // q：站得远、一眼半辆车的大机位
    for (const st of [0, 1, 2, 3, 4, 5]) if (st === 1) wheels(st, WLOOP, this.mud && p === PLAN.FULL ? ['wjet', ...RIM[p]] : RIM[p]); else for (const i of LOOP[st]) L.push({ st, q: 1, sp: 'ext', bit: WIDE + i, cam: this.wide[i], ops: [ROW[st]] });
    if (p === PLAN.FULL) { wheels(6, OLOOP, ['oil']); if (!this.kit.ext.pad) { const m = (this.kit.ext.pad = makePad(this.v.U)); m.material.uniforms.uNear.value = NEARX; this.addTool(m); this.halo = new Halo(this.v.U); this.v.scene.add(this.halo.mesh); this.v.renderer.compile(this.halo.mesh, this.v.camera, this.v.scene); } } this.extN = L.length;
    const I = this.stInt || this.pk.h.st; this.cab = []; this.bay = []; if (I) I.forEach((c, i) => { if (!c.opt && !(this.pk.cfg.skip || []).includes(c.id)) (c.group === 'trunk' ? this.bay : this.cab).push({ bit: i, cam: c }); });
    // inEnd=1 表示后备箱从最后一站进出
    this.inEnd = this.key === 'suv' ? 1 : 0; this.tasks = L; const dig = this.mud ? 'scrape' : 'vac';
    // 一整遍一整遍地过：去时一处处收拾、吸尘，回来一处处擦净，镜头不空跑回头路。至尊洗在擦净之前多走一遍，全车打上泡沫。
    // ph 是这一遍做完时到了哪一步：1 收拾、吸尘 2 打泡沫 3 擦净
    const legs = p === PLAN.FULL ? [[1, 'pick', dig], [2, 'brush'], [3, 'cloth']] : [[1, 'pick', dig], [3, 'cloth']];
    [this.cab, this.bay].forEach((A, g) => legs.forEach(([ph, ...ops], j) => { const N = []; A.forEach((q, ci) => { if (STOPS[this.key][Math.min(p, 1)][g].includes(q.cam.id)) N.push({ st: 7 + g, sp: 'int', bit: q.bit, cam: q.cam, ci, ph, ops }); }); if ((j + (g ? this.inEnd : 0)) % 2) N.reverse(); L.push(...N); }));
    this.count = STAGES.map((_, s) => L.filter((t) => t.st === s).length);
  }
  // 换洗法：车外已经冲掉的泥原样保留，内饰按新洗法重新弄脏一遍
  setPlan(p, bare) { p = p === PLAN.FULL || p === PLAN.FINE ? p : PLAN.EASY; if (p === this.plan) return; this.plan = p; this.buildTasks(); if (this.interior && !bare) this.resetInterior(); }
  // stand：Feed 里只洗车头左前角，站位和力度都不随洗法变
  opFor(t, id) { return (t && t === this.stand ? FEED : WASH[this.plan])[this.mud ? 1 : 0][id]; }
  get task() { return this.stand || this.tasks[Math.min(this.k, this.tasks.length - 1)]; }
  get op() { return this.more && this.more.id === this.opId ? this.more : this.opFor(this.task, this.opId); }
  // 到站时邻站已顺手洗掉一部分的，得洗得更净才算完，免得工具刚拿出来就换站。四只轮子各洗各的，不抬高
  spare() { const t = this.task, id = this.opId, o = this.opFor(t, id); if (!o.ok || t.sp === 'wheel') return null; const m = this.measureOf(t, id), need = id === 'mitt' ? (m > o.need * 0.45 ? 0.9 : 0) : m > 0.1 && m < o.need ? Math.min(0.95, m + (1 - m) * o.need) : 0; return need > o.need ? { ...o, id, need } : null; }
  get opId() { return this.force || this.task.ops[Math.min(this.oi, this.task.ops.length - 1)]; }
  get stage() { return this.task.st; }
  probeOf(t) { return t.sp === 'ext' ? this.pk.probe : t.sp === 'wheel' ? this.pk.wprobe : this.interior && this.interior.probe; }
  measureOf(t, id) { const op = this.opFor(t, id), P = this.probeOf(t); if (!P) return 0; if (id === 'pick') { const A = this.interior.props.items.filter((i) => i.d.zone === t.cam.id); return A.length ? A.filter((i) => i.state).length / A.length : 1; } const L = P.list(t.bit, op.only || 0), S = P.S; if ((id === 'scrape' || op.only === 7) && L.length < 14) return 1; let n = 0; for (const i of L) if (op.ok(S, i * 4)) n++; return L.length ? n / L.length : 1; }
  measure() { return this.measureOf(this.task, this.opId); }
  // 座椅、副驾这些地方浮灰少，一到站就会被当成已经吸净，可渣子明摆着在那儿。返回眼前还剩几粒，十粒以内不算
  grit(t = this.task) { if (t.sp !== 'int' || !this.crumbs) return 0; let n = 0; for (const D of [this.crumbs, this.inLeaves]) for (const d of D.items) if (d.die === undefined && !d.v && (d.M >>> t.bit) & 1) n++; return n > 10 ? n : 0; }
  get loose() { return LOOSE.has(this.opId) ? this.grit() : 0; }
  // 比例达标但还剩一整块没洗到，也不算完成：任一残点周围一小圈内不许多半是脏的
  patch(t = this.task, id = this.opId) {
    const op = this.opFor(t, id), P = this.probeOf(t); if (!op.ok || !P || (op.lax && !op.blob)) return false; const A = P.list(t.bit, op.only || 0), S = P.S, Q = P.P, L = A.filter((i) => !op.ok(S, i * 4)), sp = t.sp, R = op.blob ? op.blob : sp === 'ext' ? (id === 'jet' ? 0.12 : 0.085) : sp === 'wheel' ? 0.035 : 0.045, R2 = R * R; if (L.length < 4) return false;
    const near = (l, i) => { let n = 0; for (const j of l) { const x = Q[i * 3] - Q[j * 3], y = Q[i * 3 + 1] - Q[j * 3 + 1], z = Q[i * 3 + 2] - Q[j * 3 + 2]; if (x * x + y * y + z * z < R2 && P.G[i] === P.G[j]) n++; } return n; };
    const st = Math.max(1, Math.floor(L.length / 60)); for (let a = 0; a < L.length; a += st) { const n = near(L, L[a]); if (n >= 4 && n > near(A, L[a]) * (op.blob || id === 'jet' ? 0.75 : 0.6)) return true; } return false;
  }
  // ---- 初始状态与续玩
  reset() { for (const _ of this.renew()); }
  *renew(wait, bare) { const k = this.pk; this.mp = null; this.inOk = false; this.mark = [0, 0]; this.tA = this.tH = 0; this.v.spill.clear(); this.v.fx.clear(); if (k.rim) for (const e of k.rim) e.g = null; for (const [s, p] of [[k.sim, k.probe], [k.wsim, k.wprobe]]) { s.fill(1, 0.92, 0, 0); p.fill(1, 0.92, 0, 0); s.pullT = 0; const q = s.u; q.uSlur.value = q.uFilm.value = 0; } const u = k.car.u; u.uWax.value = u.uDrl.value = u.uIron.value = u.uScr.value = u.uOil.value = 0; u.uPol.value = this.plan === PLAN.FULL ? 1 : 0; u.uGA.value = 1; k.wsim.u.uEvap.value = 1; this.scatter(); const f = this.v.floor.userData.u; f.uWetF.value = f.uSoap.value = f.uMud.value = 0; this.wetness = 0; this.k = this.oi = 0; this.force = null; this.settle = this.helps = this.hose = this.held = null; this.hk = 0; this.p = this.bestP = 0; if (this.interior && !bare) { yield; yield* this.refill(wait); } }
  resetInterior() { for (const _ of this.refill()); }
  // 这台车脏在哪儿由 sd 定，进存档；叶子、泥溅、渣子各用各的一串
  luck(n) { let h = 2166136261; for (const c of `${this.key}|${this.sd}|${this.plan}|${n}`) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return dice(h); }
  // 车内重新弄脏，可以分段走
  *refill(wait) { const it = this.interior; this.fall = this.wish = null; it.sim.fill(1, 1, 0, 0); it.probe.fill(1, 1, 0, 0); it.sim.pullT = 0; /* 只弄脏会去的站，不去的地方本来就是干净的 */ const on = this.tasks.filter((t) => t.sp === 'int'); yield* it.splash(this.mud ? 0.20 : 0.42, on.reduce((m, t) => m | (1 << t.bit), 0), wait, this.luck(1)); it.probe.S0 = it.probe.S.slice(); yield; this.tiles(); yield; it.u.uStar.value = it.u.uPow.value = it.u.uGloss.value = 0; it.props.reset(); { const Z = new Set(on.map((t) => t.cam.id)); for (const i of it.props.items) if (!Z.has(i.d.zone)) it.props.drop(i); } it.props.show(it.shown); yield* this.litter(); yield; const P = it.probe, S0 = P.S0; /* 东西底下压着的那一圈本来就没落多少灰，底账上也要减掉 */ for (const q of this.shade()) for (let i = 0; i < P.count; i++) { if (P.G[i] !== q.g) continue; const a = i * 3, d = Math.hypot(P.P[a] - q.a[0], P.P[a + 1] - q.a[1], P.P[a + 2] - q.a[2]) / q.r; if (d < 0.9) S0[i * 4] = Math.min(S0[i * 4], 0.16); } this.stow(true); }
  shade() { const it = this.interior, bz = new Set(this.bay.map((b) => b.cam.id)); const br = it.props.items.map((i) => { let g = GROUP[i.d.g] || 1; const p = i.d.g === 'body' ? [i.wc.x, i.wc.y - i.ex[1], i.wc.z] : i.d.p; return { a: p, b: [p[0], p[1] + 0.001, p[2]], r: Math.max(0.03, Math.min(0.13, Math.min(i.ex[0], i.ex[2]) * 1.05)), type: T.SHADE, k: 1, dir: [0, -1, 0], g: g === 1 && bz.has(i.d.zone) ? 4 : g }; }); for (let i = 0; i < br.length; i += 10) it.sim.step(1 / 60, br.slice(i, i + 10)); return br; }
  // 恢复进度时补上之前的状态；foam 按真喷一样由中间向外变薄，边缘才不会淌成一条条竖纹。车外不分件：真喷会跨过门缝，按件印会在缝上切出一条直边；轮胎和轮圈也是两件，要一起印
  *stamp(s, P, L, e, R, foam) { const seen = new Set(), B = []; for (const i of L) { const r = typeof R === 'function' ? R(i) : R, p = [P.P[i * 3], P.P[i * 3 + 1], P.P[i * 3 + 2]], q = p.map((x) => Math.round(x / (r * 0.8))).join() + P.G[i]; if (seen.has(q)) continue; seen.add(q); B.push({ a: p, b: [p[0], p[1] + 0.001, p[2]], r: r * (0.9 + Math.random() * 0.6), type: foam ? T.FOAM : T.FILL, k: foam ? 45 : 1 + (e[3] || 0), dir: foam ? [-P.N[i * 3], -P.N[i * 3 + 1], -P.N[i * 3 + 2]] : e.slice(0, 3), g: this.interior && P === this.interior.probe ? P.G[i] : 0 }); } yield* this.print(s, P, B); }
  // 一趟印十处，印几趟就等显卡做完再接着印（交出去的是 1）：几百趟一起塞过去，画面会停住小半秒
  *print(s, P, B) { for (let i = 0; i < B.length; i += 10) { s.step(1 / 60, B.slice(i, i + 10)); if (i % 160 === 150) yield 1; } if (P.mode === 'cpu') for (let i = 0; i < B.length; i += 80) { P.step(1 / 60, B.slice(i, i + 80)); yield; } }
  // 只吸走浮灰，底下的污垢原样留着
  // 离这些站（mask）的地盘有 7 厘米以上才算“别人的地方”：补印有晕开，贴着边印会把还没洗的那一站也印干净，回来就没活可干
  apart(P, mask) { const c = 0.07, H = new Map(), at = (i, a = 0, b = 0, d = 0) => (Math.floor(P.P[i * 3] / c) + a + 99) * 40000 + (Math.floor(P.P[i * 3 + 1] / c) + b + 99) * 200 + Math.floor(P.P[i * 3 + 2] / c) + d + 99; for (let i = 0; i < P.count; i++) if (P.M[i] & mask) { const h = at(i), L = H.get(h); L ? L.push(i) : H.set(h, [i]); } return (i) => { if (P.M[i] & mask) return false; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (let d = -1; d < 2; d++) for (const j of H.get(at(i, a, b, d)) || []) if ((P.P[i * 3] - P.P[j * 3]) ** 2 + (P.P[i * 3 + 1] - P.P[j * 3 + 1]) ** 2 + (P.P[i * 3 + 2] - P.P[j * 3 + 2]) ** 2 < c * c) return false; return true; }; }
  // 补印的半径：印有晕开，贴着没洗的站（rest 里、又不归已洗的 done）就印小一点，别把人家也印干净了，回来没活可干
  tight(P, done, rest, r) {
    const c = 0.07, H = new Map(), D = new Set(), at = (i, a = 0, b = 0, d = 0) => (Math.floor(P.P[i * 3] / c) + a + 99) * 40000 + (Math.floor(P.P[i * 3 + 1] / c) + b + 99) * 200 + Math.floor(P.P[i * 3 + 2] / c) + d + 99; for (const b of done) for (const i of P.list(b)) D.add(i);
    for (const b of rest) for (const i of P.list(b)) if (!D.has(i)) { const h = at(i), L = H.get(h); L ? L.push(i) : H.set(h, [i]); }
    return (i) => { let m = c * c; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (let d = -1; d < 2; d++) for (const j of H.get(at(i, a, b, d)) || []) m = Math.min(m, (P.P[i * 3] - P.P[j * 3]) ** 2 + (P.P[i * 3 + 1] - P.P[j * 3 + 1]) ** 2 + (P.P[i * 3 + 2] - P.P[j * 3 + 2]) ** 2); return Math.max(0.018, Math.min(r, Math.sqrt(m) * TIGHT)); };
  }
  // ---- 车里洗成什么样，按 5 厘米一格（分朝向、分件）记一笔随存档走，回来照着摆：抹到哪儿就是哪儿，刷到邻站的沫也在
  tiles() {
    const P = this.interior.probe; if (P.cell) return P.cell; const n = P.count, K = new Float64Array(n), f = (v) => Math.floor(v / 0.05) + 64; let sum = 0;
    for (let i = 0; i < n; i++) { const a = i * 3, [x, y, z] = [P.N[a], P.N[a + 1], P.N[a + 2]], X = Math.abs(x), Y = Math.abs(y), Z = Math.abs(z), d = Y >= X && Y >= Z ? (y > 0 ? 0 : 1) : X >= Z ? (x > 0 ? 2 : 3) : z > 0 ? 4 : 5; K[i] = (((P.G[i] * 8 + d) * 128 + f(P.P[a + 1])) * 128 + f(P.P[a])) * 128 + f(P.P[a + 2]); sum = (sum * 31 + K[i]) % 2176782336; }
    const U = Float64Array.from(new Set(K)).sort(), H = new Map(); U.forEach((k, j) => H.set(k, j)); const of = new Uint16Array(n); for (let i = 0; i < n; i++) of[i] = H.get(K[i]); return (P.cell = { of, n: U.length, tag: sum.toString(36) + ':' });
  }
  // 一格一个字（见 MARKS），连着几格一样的只写一次、后面跟个数；最后是已经收走的东西
  tally() {
    const it = this.interior, P = it && it.probe; if (!P || !P.S0) return null; const { of, n, tag } = this.tiles(), { S, S0 } = P, A = new Float32Array(n * 7); for (let i = 0; i < P.count; i++) { if (P.dead && P.dead[i]) continue; const a = of[i] * 7, b = i * 4; A[a] += S[b]; A[a + 1] += S[b + 1]; A[a + 2] += S[b + 2]; A[a + 3] += S[b + 3]; A[a + 4] += S0[b]; A[a + 5] += S0[b + 1]; A[a + 6]++; }
    let o = tag, last = '', m = 0; const put = () => { if (m) o += last + (m > 1 ? m : ''); };
    for (let j = 0; j < n; j++) {
      const a = j * 7, q = 1 / (A[a + 6] || 1), r = A[a] * q, g = A[a + 1] * q, b = A[a + 2] * q, w = A[a + 3] * q, r0 = A[a + 4] * q, g0 = A[a + 5] * q, wet = w >= 0.16, lv = g < 0.13 ? 0 : g < 0.45 ? 1 : 2, dusty = r > r0 * 0.5 && r0 > 0.1;
      const c = b >= 0.11 ? 'efghijklm'[(b < 0.3 ? 0 : b < 0.55 ? 1 : 2) * 3 + lv] : g < g0 - 0.06 ? (g < 0.06 ? (wet ? 'w' : 'c') : (wet ? 'PQR' : 'pqr')[lv]) : dusty ? (wet ? 'd' : '.') : wet ? 'u' : r0 > 0.1 ? 'v' : '.'; if (c === last) m++; else { put(); last = c; m = 1; }
    } put(); return o + '|' + it.props.items.map((i, j) => (i.state ? j.toString(36) : '')).filter(Boolean).join();
  }
  // 照着摆回第 k 站时的样子。先大后小：离别样的地方远就印一大片，挨着就印小一点，别印过界。格子对不上（换过包）答 false
  *recall(mp, k) {
    const it = this.interior, P = it.probe, { of, n, tag } = this.tiles(); if (typeof mp !== 'string' || !mp.startsWith(tag)) return false; const [body, got = ''] = mp.slice(tag.length).split('|'), A = new Uint8Array(n); let e = 0;
    for (const [, c, m] of body.matchAll(/(\D)(\d*)/g)) { const q = e + (+m || 1); A.fill(c.charCodeAt(0), e, q); e = q; } if (e !== n) return false; yield;
    const N = P.count, V = new Uint8Array(N), [DOT, DAMP, DRY, SOG, CLEAN, WET, SUDSY, LOW, HIGH] = [...'.dvucwhem'].map((c) => c.charCodeAt(0)), t = this.tasks[k], Q = P.P, S0 = P.S0, dead = (i) => P.dead && P.dead[i]; for (let i = 0; i < N; i++) V[i] = A[of[i]];
    // 记的时候上一站可能还没收完尾：走过的站一律按做完算
    for (let j = this.extN; j < k; j++) { const q = this.tasks[j]; for (const i of P.list(q.bit)) { const v = V[i]; if (q.ph === 3) { if (v !== WET) V[i] = CLEAN; } else if (q.ph === 2) { if (v < LOW || v > HIGH) V[i] = SUDSY; } else if (q.ph === 1) { if (v === DOT) V[i] = DRY; else if (v === DAMP) V[i] = SOG; } } for (const i of it.props.items) if (i.d.zone === q.cam.id) it.props.drop(i); if (q.ph > 0) this.suckBit(q.bit, true); }
    for (const q of got.split(',')) { const i = q && it.props.items[parseInt(q, 36)]; if (i) it.props.drop(i); } for (const D of [this.crumbs, this.inLeaves]) { D.items = D.items.filter((d) => V[d.k] === DOT || V[d.k] === DAMP); D.dirty = true; } yield;
    // 反正要整片带净的就不一处处印了：去后备箱时的车厢、大G 回程时的泥
    for (let i = 0; i < N; i++) if (dead(i) || t.st === 8 && P.G[i] < 3 || this.mud && t.ph > 1 && V[i] === DRY) V[i] = DOT;
    const c = 0.08, H = new Map(), at = (i, a, b, d) => (((Math.floor(Q[i * 3] / c) + 64 + a) * 128 + Math.floor(Q[i * 3 + 1] / c) + 64 + b) * 128 + Math.floor(Q[i * 3 + 2] / c) + 64 + d) * 8 + P.G[i], far = (i, j) => (Q[i * 3] - Q[j * 3]) ** 2 + (Q[i * 3 + 1] - Q[j * 3 + 1]) ** 2 + (Q[i * 3 + 2] - Q[j * 3 + 2]) ** 2, near = (i) => { const L = []; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (let d = -1; d < 2; d++) { const M = H.get(at(i, a, b, d)); if (M) L.push(M); } return L; };
    for (let i = 0; i < N; i++) { if (dead(i)) continue; const h = at(i, 0, 0, 0), L = H.get(h); if (L) { L.push(i); if (L.v !== V[i]) L.v = -1; } else { const M = [i]; M.v = V[i]; H.set(h, M); } } yield;
    const R = [[], [], [], []], D = new Float32Array(N), done = new Uint8Array(N), B = []; let u = 0;
    for (const L of H.values()) { if (L.v === DOT) continue; if (++u % 200 === 0) yield; const M = near(L[0]), one = L.v > 0 && M.every((m) => m.v === L.v); for (const i of L) { if (V[i] === DOT) continue; let m = one ? 0.0225 : c * c; if (!one) for (const q of M) if (q.v !== V[i]) for (const j of q) if (V[j] !== V[i] && !(V[j] === DOT && S0[j * 4] <= 0.1 && (V[i] === DRY || S0[j * 4 + 1] <= 0.12))) m = Math.min(m, far(i, j)); D[i] = Math.sqrt(m); R[one ? 0 : D[i] > 0.05 ? 1 : D[i] > 0.03 ? 2 : 3].push(i); } } yield;
    for (const L of R) for (const i of L) { if (done[i]) continue; const a = i * 3, v = V[i], e = MARKS[String.fromCharCode(v)], r = Math.max(0.012, Math.min(0.078, D[i] * 0.55)), p = [Q[a], Q[a + 1], Q[a + 2]]; for (const M of near(i)) for (const j of M) if (V[j] === v && far(i, j) < (r * 0.75) ** 2) done[j] = 1; done[i] = 1; if (B.length % 400 === 399) yield; B.push({ a: p, b: [p[0], p[1] + 0.001, p[2]], r, g: P.G[i], ...(e ? { type: T.FILL, k: 1 + e[3], dir: [e[0] ?? S0[i * 4], e[1] ?? S0[i * 4 + 1], e[2]] } : { type: T.VAC, k: 400, dir: [-P.N[a], -P.N[a + 1], -P.N[a + 2]] }) }); }
    yield* this.print(it.sim, P, B); this.mp = mp; this.laidN = B.length; return true;
  }
  // 同一小格里、朝向也差不多的点，吸一下就都带到了
  *dust(L) { const { sim: s, probe: P } = this.interior, seen = new Set(), at = (A, i, k) => Math.round(A[i * 3 + k]), B = []; for (const i of L) { const q = [0, 1, 2].map((k) => Math.round(P.P[i * 3 + k] / 0.045) + '_' + at(P.N, i, k)).join() + P.G[i]; if (seen.has(q)) continue; seen.add(q); B.push({ a: [P.P[i * 3], P.P[i * 3 + 1], P.P[i * 3 + 2]], b: [P.P[i * 3], P.P[i * 3 + 1] + 0.001, P.P[i * 3 + 2]], r: 0.08, type: T.VAC, k: 400, dir: [-P.N[i * 3], -P.N[i * 3 + 1], -P.N[i * 3 + 2]], g: P.G[i] }); } yield* this.print(s, P, B); }
  // 把第 k 个任务之前的一切恢复成已完成
  preset(k, bare) { for (const _ of this.setup(k, 0, bare)); }
  // 分段走，每个 yield 都可以歇一帧；交出来的若是函数，等它答 true 再往下。bare：只摆车外，车内原样不动。oi：车里或轮毂这一站，前几道已经做完
  // mp：车里洗成什么样（tally 记下的）；没有就按走过的站补印
  *setup(k, wait, bare, oi, mp) {
    k = Math.max(0, Math.min(this.tasks.length - 1, k)); yield* this.renew(wait, bare); yield; const { sim, probe, wsim, wprobe, car } = this.pk, t = this.tasks[k], st = t.st, it = bare ? null : this.interior, E = [[1, 0.92, 0, 0], [0, 0.5, 0, 0.5], [0, 0.5, 0, 0.5], [0, 0.5, 1, 0.8], [0, 0, 0.4, 0.7], [0, 0, 0, 0.6], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]], post = [E[1], 0, E[3], E[4], E[5], E[6]], all = (s, p, e) => { s.fill(...e); p.fill(...e); };
    all(sim, probe, E[st]); all(wsim, wprobe, st === 0 ? E[0] : st === 1 ? (this.mud ? E[0] : [0.55, 0.9, 0, 0.4]) : [0, 0, 0, 0]); yield;
    const stamp = (...a) => this.stamp(...a);
    if (st < 6 && st !== 1) for (let j = 0; j < k; j++) if (this.tasks[j].st === st) { yield* stamp(sim, probe, probe.list(this.tasks[j].bit, 0, 1), post[st], st === 2 ? 0.26 : 0.12, st === 2); yield; }
    if (st === 1) {
      for (let j = 0; j < k; j++) if (this.tasks[j].st === 1) { yield* stamp(wsim, wprobe, wprobe.list(this.tasks[j].bit), [0, 0, 0], 0.10); yield; }
      // 手上这只洗到第几道：几道环环相扣，药液没化开油污，刷子是刷不净的
      const e = oi > 0 && { wjet: [0, 0.5, 0, 0.9], iron: this.mud ? [0, 0.5, 0.5, 0.6] : [0.32, 0.9, 0.5, 0.32], wbrush: [0.03, 0.05, 0.6, 0.4] }[t.ops[oi - 1]]; if (e) { yield* stamp(wsim, wprobe, wprobe.list(t.bit), e, 0.10); yield; }
    }
    if (st > 5 && this.plan === PLAN.FULL) { this.grease(); if (st > 6) all(wsim, wprobe, [0, 0, 0, 1]); else for (let j = 0; j < k; j++) if (this.tasks[j].st === 6) { yield* stamp(wsim, wprobe, wprobe.list(this.tasks[j].bit), [0, 0, 0, 1], 0.10); yield; } }
    // 内饰：每站恢复到它已经走完的那一遍（收拾 / 吸尘 / 刷洗 / 擦净）
    if (mp && it && st > 6 && (yield* this.recall(mp, k))) { if (oi > 0) for (const i of it.props.items) if (i.d.zone === t.cam.id) it.props.drop(i); }
    else if (it) {
      const m = new Map(), P = it.probe, F = [null, [0, 1, 0, 0], [0, 0, 0.75, 0.5], [0, 0, 0, 0]], own = (q) => q.sp === 'int' && q.st === st && q.ph === t.ph; for (let j = 0; j < k; j++) { const q = this.tasks[j]; if (q.sp === 'int') m.set(q.bit, q); } if (oi > 0 && t.sp === 'int') m.set(t.bit, { ...t, ph: 0 });
      const r = this.tight(P, this.tasks.slice(0, k).filter(own).map((q) => q.bit), this.tasks.slice(k).filter(own).map((q) => q.bit), 0.05);
      for (const ph of [1, 2, 3]) for (const q of m.values()) if (q.ph === ph) { if (ph === 1 && this.mud && t.ph > 1) continue; /* 泥下面一并抹掉，油污留着原来的深浅 */ if (ph === 1 && !this.mud) yield* this.dust(P.list(q.bit)); else yield* stamp(it.sim, P, P.list(q.bit), F[ph], q.ph === t.ph ? r : 0.05); yield; }
      for (const q of m.values()) { for (const i of it.props.items) if (i.d.zone === q.cam.id) it.props.drop(i); if (q.ph > 0) this.suckBit(q.bit, true); }
    }
    if (this.mud && it && st > 6) { if (st === 8 || t.ph > 1) this.unmud(false, true); if (st === 8 && t.ph > 1) this.unmud(true, true); } if (it && st === 8) this.finishCabin(true); yield;
    if (st > 0) { this.leaves.clear(); this.clods.clear(); } car.u.uWax.value = st > 5 ? 1 : 0; const f = this.v.floor.userData.u; this.wetness = st > 0 ? 1 : 0; f.uWetF.value = this.wetness; f.uSoap.value = st > 2 && st < 5 ? 0.6 : 0; f.uMud.value = st > 0 && st < 5 ? 0.5 : 0; this.k = k; this.oi = 0;
    if (st === 3 || st === 4) { sim.smear(FILM); this.pool(st === 3 ? 260 : 200); } else if (st === 2 && k > this.tasks.findIndex((q) => q.st === 2)) this.pool(110); yield;
    // 盖章只写在显卡里，立刻读回一次，否则会拿旧状态把这一步误判成已完成
    for (const q of bare && st > 6 ? [] : [probe, wprobe, it && it.probe]) if (q) { if (wait) yield* q.soon(); else q.now(); q.ver++; }
  }
  // 落地：泡沫留成一滩，泥水留成泥印
  land(q) { const s = this.v.spill, x = q.p[0], z = q.p[2]; if (q.t === 4) s.add(x, z, 0.028 + q.s * (1.1 + Math.random() * 1.3), 0.60); else if (q.t === 2) s.add(x, z, 0.02 + q.s * 1.6, 0.45); else if (q.c[0] < 0.5 && Math.random() < 0.4) { if (this.mud) s.add(x, z, 0.03 + Math.random() * 0.06, 0, 0.5, 0.35); else s.add(x, z, 0.03 + Math.random() * 0.05, 0, 0.8); } }
  // 厚泥化成泥浆：顺车身淌到下沿，成股落地，再向排水沟漫过去
  slurry(dt, jet, wheel) {
    const { fx, spill } = this.v, a = this.at; if (jet || wheel) { const d = this.dirtAt(), n = dt * (jet ? 9 + 34 * d : 6 + 22 * d); for (let i = Math.floor(n + Math.random()); i > 0 && this.run.length < 90; i--) { let e; if (wheel) { const w = this.pk.h.wheels[this.task.cam.wi], s = Math.sign(w.c[0]), z = Math.max(-0.75, Math.min(0.75, (a.z - w.c[2]) / w.r + rn() * 0.7)); e = { p: [w.c[0] + s * (0.10 + rn() * 0.12), w.c[1] - w.r * Math.sqrt(1 - z * z) * 0.99, w.c[2] + z * w.r], n: [s, 0, 0], w: 1 }; } else e = this.edge(a, 1); if (e) this.run.push({ e, d, t: Math.max(0, (a.y - e.p[1]) / 0.85) * (0.8 + Math.random() * 0.5) }); } }
    for (let i = this.run.length - 1; i >= 0; i--) { const q = this.run[i]; if ((q.t -= dt) > 0) continue; this.run[i] = this.run[this.run.length - 1]; this.run.pop(); const { p, n } = q.e, k = 0.35 + 0.65 * q.d, o = 0.02 + Math.random() * 0.10; if (q.e.w) { for (let j = 0; j < 3; j++) fx.drop([p[0] + rn() * 0.05, p[1] + 0.02 + Math.random() * 0.05, p[2] + rn() * 0.08], [n[0] * Math.random() * 0.3, -0.2 - Math.random() * 0.5, rn() * 0.3], 0.004 + Math.random() ** 2 * 0.009, [0.16, 0.115, 0.075], 0.92, 0.6); } else fx.stream([p[0] + n[0] * 0.006 + rn() * 0.05 * Math.abs(n[2]), p[1] + 0.01, p[2] + n[2] * 0.006 + rn() * 0.05 * Math.abs(n[0])], 0.016 + Math.random() ** 2 * 0.075 * k, p[1], 0.4 + Math.random() * 0.8, k); if (this.stage === 0 && !q.e.w) this.sb.push({ sp: 'ext', a: [p[0], p[1] + 0.10, p[2]], b: [p[0], p[1] + 0.02, p[2]], r: 0.05 + Math.random() * 0.06, type: T.SLUR, k: 0.35 + 0.5 * k, dir: [-n[0], 0, -n[2]], g: 0 }); spill.add(p[0] + n[0] * o + rn() * 0.08, p[2] + n[2] * o + rn() * 0.08, 0.05 + Math.random() ** 1.5 * (q.e.w ? 0.11 : 0.17), 0, 0.7, 0.30 + 0.45 * k); if (Math.random() < 0.5) fx.drop([p[0] + n[0] * o, 0.015, p[2] + n[2] * o], [n[0] * Math.random() + rn() * 0.8, 0.6 + Math.random() * 0.9, n[2] * Math.random() + rn() * 0.8], 0.003 + Math.random() * 0.004, [0.21, 0.15, 0.10], 0.8, 0.5); }
  }
  // 离落点最近的车身下沿：冲下来、滑下来的泡沫从这里落到地上
  edge(a, low) { const E = this.rim(); let b = null, bd = 1e9; for (let i = 0; i < 26; i++) { const e = E[Math.floor(Math.random() * E.length)]; if (!e) break; if (low && e.p[1] > 0.62) continue; const d = Math.hypot(e.p[0] - a.x, e.p[2] - a.z) + Math.random() * 0.15; if (d < bd) { bd = d; b = e; } } return b; }
  shed(a, r, k, out = 0.10) { const e = this.edge(a); if (e) this.v.spill.add(e.p[0] + e.n[0] * out * Math.random() + rn() * 0.12, e.p[2] + e.n[2] * out * Math.random() + rn() * 0.12, r, k); }
  // 续洗时车底一圈已经有积沫
  pool(n) { const E = this.rim(), s = this.v.spill; for (let i = 0; i < n; i++) { const e = E[Math.floor(Math.random() * E.length)], o = Math.random() ** 2 * 0.34 - 0.05; if (!e) return; s.add(e.p[0] + e.n[0] * o + rn() * 0.05, e.p[2] + e.n[2] * o + rn() * 0.05, 0.035 + Math.random() ** 2 * 0.13, 0.35 + Math.random() * 0.4); if (s.q.length >= 20) { s.step(1 / 60); s.live = 90; } } }
  // 轮子上的“水”从此当油看，不再蒸发
  grease() { this.pk.car.u.uOil.value = 1; this.pk.wsim.u.uEvap.value = 0; }
  // 整车洗净的陈列状态：图鉴与巡游用。q 是这台洗过的最讲究的洗法
  polish(q = 0) { this.preset(this.tasks.length - 1, true); const k = this.pk; for (const [a, b, e] of [[k.sim, k.probe, [0, 0, 0, 0]], [k.wsim, k.wprobe, [0, 0, 0, q === PLAN.FULL ? 1 : 0]]]) { a.fill(...e); b.fill(...e); } if (q === PLAN.FULL) this.grease(); this.leaves.clear(); this.clods.clear(); const u = k.car.u; u.uWax.value = 1; u.uPol.value = q === PLAN.FULL ? 1 : 0; this.v.floor.userData.u.uSoap.value = 0; this.wetness = 1; this.done = true; if (this.interior) this.shine(q); }
  // 车内洗净的样子
  shine(q) { const it = this.interior; it.sim.fill(0, 0, 0, 0); it.probe.fill(0, 0, 0, 0); it.sim.pullT = 0; for (const i of it.props.items) it.props.drop(i); this.crumbs.clear(); this.inLeaves.clear(); it.u.uGloss.value = GLOSS[q] || 0; it.u.uPow.value = 1; it.u.uStar.value = this.pk.cfg.stars; }
  scatter() { const rnd = this.luck(0), rn = () => rnd() - 0.5, L = this.leaves, { P, N, count } = this.pk.probe, W = this.pk.h.cabin.windshield[0]; L.clear(); let n = 0; for (let i = 0; i < 40000 && n < 72; i++) { const k = Math.floor(rnd() * count), y = P[k * 3 + 1], z = P[k * 3 + 2]; if (N[k * 3 + 1] < 0.62 || y < 0.6) continue; const cowl = Math.abs(z + W[0]) < 0.17 && Math.abs(y - W[1]) < 0.15; if (!cowl && rnd() > 0.10) continue; const c = rnd(); L.add([P[k * 3], y + rnd() * 0.006, z], [N[k * 3] + rn() * 0.5, N[k * 3 + 1], N[k * 3 + 2] + rn() * 0.5].map((x, _, a) => x / Math.hypot(...a)), 0.045 + rnd() * 0.045, c < 0.5 ? [0.20, 0.10, 0.035] : c < 0.8 ? [0.30, 0.17, 0.05] : [0.13, 0.085, 0.045], rnd() * 6.28); n++; }
    // 泥地里带回来的整块泥：挂在轮拱、门槛、保险杠和侧面下半截
    const D = this.clods; D.clear(); if (this.pk.cfg.grime !== 'mud') return; for (let i = 0, m = 0; i < 40000 && m < 165; i++) { const k = Math.floor(rnd() * count), y = P[k * 3 + 1], z = P[k * 3 + 2]; if (y > 1.25 || N[k * 3 + 1] < -0.5) continue; const w = Math.min(...this.pk.h.wheels.map((q) => Math.abs(Math.hypot(y - q.c[1], z - q.c[2]) - q.r - 0.09))); if (rnd() > (w < 0.10 ? 1 : y < 0.62 ? 0.55 : 0.07)) continue; const s = 0.020 + rnd() ** 2 * (w < 0.12 ? 0.085 : 0.05), g = 0.8 + rnd() * 0.45; D.add([P[k * 3] - N[k * 3] * s * 0.12, y - N[k * 3 + 1] * s * 0.12, z - N[k * 3 + 2] * s * 0.12], [N[k * 3], N[k * 3 + 1], N[k * 3 + 2]], s, [0.105 * g, 0.070 * g, 0.043 * g], rnd() * 6.28); m++; }
  }
  // ---- 射线拾取
  castAll(o, d) {
    let best = null; const inT = this.task.sp === 'int', B = inT && this.interior ? this.interior.bvh : this.pk.bvh, car = this.pk.car;
    const one = (b, g, M, Mi) => { let O = o, V = d; if (M) { O = o.clone().applyMatrix4(Mi); V = d.clone().transformDirection(Mi); } const s = M && M === Mi ? 1 : 1, h = b.cast([O.x, O.y, O.z], [V.x, V.y, V.z], 30); if (!h) return; let p = h.p, n = h.n; if (M) { p = v3(p).applyMatrix4(M).toArray(); n = v3(n).transformDirection(M).toArray(); } const t = Math.hypot(p[0] - o.x, p[1] - o.y, p[2] - o.z) * s; if (!best || t < best.t) best = { t, p, n, g }; };
    for (const g in B) { const open = car.open[g] > 0, m = open ? car.parts[g].matrixWorld : null; one(B[g], open || inT ? g : 'any', m, m && this.inv.copy(m).invert()); }
    if (!inT) this.pk.wmat.forEach((m, i) => one(this.pk.wbvh, 'wheel', m, this.pk.winv[i])); return best;
  }
  // 短射线，只查车身与挨着的那只车轮；给毛巾贴形用
  castNear(o, d, far) {
    const O = [o.x, o.y, o.z], D = [d.x, d.y, d.z], B = this.pk.bvh; let b = null; for (const g in B) { const h = B[g].cast(O, D, b ? b.t : far); if (h) b = h; }
    this.pk.h.wheels.forEach((q, i) => { const ez = o.z + d.z * far, R = q.r + 0.2; if (Math.min(o.z, ez) > q.c[2] + R || Math.max(o.z, ez) < q.c[2] - R || Math.min(o.y, o.y + d.y * far) > q.r + R || (o.x * q.c[0] < 0 && (o.x + d.x * far) * q.c[0] < 0)) return; const p = o.clone().applyMatrix4(this.pk.winv[i]), v = d.clone().transformDirection(this.pk.winv[i]), h = this.pk.wbvh.cast([p.x, p.y, p.z], [v.x, v.y, v.z], b ? b.t : far); if (h) b = { t: h.t, p: v3(h.p).applyMatrix4(this.pk.wmat[i]).toArray(), n: v3(h.n).transformDirection(this.pk.wmat[i]).toArray() }; }); return b;
  }
  rayDir(nx, ny) { const c = this.v.camera; return new Vector3(nx, ny, 0.5).unproject(c).sub(c.position).normalize(); }
  // 指尖正好压在钣金缝上时射线会漏到车身另一侧：深度突然变远，就改用旁边的落点
  aim(nx, ny) {
    const h = this.ray(nx, ny), L = this.hit; this.out = !h; if (!h && L && this.toolK > 0.3 && (this.task.sp === 'int' || !GUNS.has(this.op.tool))) return this.edgeOf(nx, ny); if (!L || !(this.toolK > 0.3) || (h && h.t < L.t + 0.25)) return h; let b = null, n = 0;
    for (const [x, y] of [[0.022, 0], [-0.022, 0], [0, 0.012], [0, -0.012]]) { const q = this.ray(nx + x, ny + y); if (q && (!h || q.t < h.t - 0.2)) { n++; if (!b || q.t < b.t) b = q; } }
    return n >= 3 ? b : h;
  }
  // 手指滑出能洗的地方（玻璃上、箱外、车身外沿）：工具停在最靠近手指的边沿，沿着边滑，不跟出去。
  // 车外只贴一指宽，划得更远才算离开
  edgeOf(nx, ny) {
    const cam = this.v.camera; if (this.task.sp !== 'int') {
      // 车外：从指尖往车身（轮毂站往轮心）找，先碰到的就是离手指最近的边，手再快也跟得住；找到后再对半细分，滑动时不一格一格地跳
      const w = this.task.sp === 'wheel' && this.pk.h.wheels[this.task.cam.wi], c = (w ? v3(w.c) : new Vector3(0, 0.7, 0)).project(cam), sx = Math.sign(c.x - nx) || 1, sy = Math.sign(c.y - ny) || 1, go = (dx, dy, r) => { const h = this.ray(nx + dx * r, ny + dy * r * cam.aspect); return h && h.t < this.hit.t + 0.4 ? h : null; };
      for (let r = 0.04; r <= 0.34; r += 0.05) for (const [dx, dy] of [[0, sy], [sx, 0], [sx * 0.7, sy * 0.7]]) { let b = go(dx, dy, r); if (!b) continue; let lo = Math.max(0, r - 0.05), hi = r; for (let i = 0; i < 3; i++) { const m = (lo + hi) / 2, h = go(dx, dy, m); if (h) { b = h; hi = m; } else lo = m; } return b; }
      return null;
    }
    const a = this.at.clone().project(cam); if (Math.hypot(a.x - nx, (a.y - ny) / cam.aspect) > 0.55) return null; let lo = 0, hi = 1, b = null;
    for (let i = 0; i < 5; i++) { const f = i ? (lo + hi) / 2 : 0.97, h = this.ray(nx + (a.x - nx) * f, ny + (a.y - ny) * f); if (h && this.at.distanceTo(v3(h.p)) < 0.4) { b = h; hi = f; } else { if (!i) return null; lo = f; } } return b;
  }
  // 抹油只认轮胎：手按在轮毂上、轮拱边上，海绵都就近落到胎壁上，绕着圈走。被翼子板挡住的那一段往里让
  tyre(nx, ny) {
    const H = this.halo, w = this.pk.h.wheels[this.task.cam.wi], o = this.v.camera.position, d = this.rayDir(nx, ny), t = (w.c[0] + Math.sign(w.c[0]) * H.out - o.x) / d.x; if (!(t > 0)) return null; const y = o.y + d.y * t - w.c[1], z = o.z + d.z * t - w.c[2], r = Math.hypot(y, z) / w.r; if (r > 1.5) return null;
    const a = r < 0.2 && this.down ? H.turn(this.at, w) : Math.atan2(z, y), c = Math.cos(a), p = new Vector3(), n = new Vector3(); let q = Math.max(H.lo, Math.min(H.hi, r, c < 0 ? (w.c[1] - 0.055) / (-c * w.r) : 9)), l = 0;
    for (; ; q -= 0.04) { H.spot(p, n, w, a, q); d.copy(p).sub(o); l = d.length(); const h = this.castAll(o, d.divideScalar(l)); if (!h || h.g === 'wheel' || h.t > l - 0.02 || q <= H.lo) break; } return { t: l, p: p.toArray(), n: n.toArray(), g: 'wheel' };
  }
  ray(nx, ny) { if (this.opId === 'oil') return this.tyre(nx, ny); const o = this.v.camera.position, d = this.rayDir(nx, ny), h = this.castAll(o, d); return h && this.reach(o, d, h) ? h : null; }
  // 手伸得到才算：洗车厢时碰不到箱里，洗备箱时碰不到车厢；坐后排摸不到仪表台；中间隔着车壳也不行
  reach(o, d, h) {
    if (this.task.sp !== 'int' || !this.interior) return true; const g = GROUP[h.g] || 1, c = this.task.cam; if (this.stage === 8 ? g < 3 : g > 2) return false; if ((g === 1 || g === 4) && (h.t > (c.r || 9) + 0.12 || h.p[2] > (c.zm || 9) + 0.05 || (g === 1 && h.t > 1.1 && Math.abs(h.n[0] * d.x + h.n[1] * d.y + h.n[2] * d.z) < 0.16))) return false;
    return !(h.t > 0.12 && this.walled(o, d, h.t - 0.08));
  }
  // 中间隔没隔着车壳。镜头还在走的时候，没开到位的车门、箱盖也会挡在中间
  walled(o, d, far) {
    const B = this.pk.bvh, car = this.pk.car; for (const g in B) { if (g !== 'body' && !this.rail.moving) continue; let O = o, V = d; if (car.open[g] > 0) { this.inv.copy(car.parts[g].matrixWorld).invert(); O = o.clone().applyMatrix4(this.inv); V = d.clone().transformDirection(this.inv); } if (B[g].cast([O.x, O.y, O.z], [V.x, V.y, V.z], far)) return true; } return false;
  }
  // 人还在往车里走、往箱口绕（entry 由走位那边记下）：没到位先不下手
  get coming() { return this.task.sp === 'int' && !!this.entry && this.rail.left > 0.35; }
  // 杂物露出来没有：门（箱盖）开够了，中间也没隔着东西
  sight(i, open) { const o = this.v.camera.position, d = i.mesh.localToWorld(i.c.clone()).sub(o), l = d.length(); return this.shut[this.stage === 8 ? 'trunk' : 'doorFL'] >= open && !this.walled(o, d.divideScalar(l), l - 0.06); }
  toRest(p, n) { const g = this.hit && this.hit.g; if (g && this.pk.car.open[g] > 0) { this.inv.copy(this.pk.car.parts[g].matrixWorld).invert(); p.applyMatrix4(this.inv); n.transformDirection(this.inv); } }
  toRest2(a) { const p = a.clone(), g = this.hit && this.hit.g; if (g && this.pk.car.open[g] > 0) p.applyMatrix4(this.inv.copy(this.pk.car.parts[g].matrixWorld).invert()); return p; }
  toWorld(p, code) { const g = code === 2 ? 'doorFL' : code === 3 ? 'trunk' : null; if (g && this.pk.car.open[g] > 0) p.applyMatrix4(this.pk.car.parts[g].matrixWorld); return p; }
  // 杂物在屏幕上的位置（NDC）
  itemNdc(i) { return i.mesh.localToWorld((i.at || i.c).clone()).project(this.v.camera); }
  // 圈和手势落在这件东西的哪一点：镜头停稳后的画面里，它露出来的那部分最集中的地方（它自己的坐标）。树枝、高尔夫包这种长的、被座椅挡住一半的，外框正中常常不在它身上
  mid(i) {
    const { m, c, mesh } = i, R = this.rail, e = R.moving ? R.L[R.L.length - 1] : R.out, C = this.peep || (this.peep = new PerspectiveCamera()), o = C.position, cell = new Map(), d = new Vector3();
    C.fov = e.fov; C.aspect = this.v.camera.aspect; C.updateProjectionMatrix(); o.set(...e.p); C.lookAt(...e.t); C.updateMatrixWorld(); mesh.updateWorldMatrix(true, false);
    // 屏幕上 12 像素一格，各留离镜头最近的一点
    for (const q of i.skin || (i.skin = skinOf(m))) { const w = q.clone().applyMatrix4(mesh.matrixWorld), l = w.distanceTo(o), z = w.clone().project(C); if (z.z > 1 || Math.abs(z.x) > 0.9 || Math.abs(z.y) > 0.86) continue; const x = z.x * C.aspect, y = z.y, k = Math.round(x * 34) * 1000 + Math.round(y * 34), b = cell.get(k); if (!b || l < b.l) cell.set(k, { x, y, l, w, q }); }
    const st = Math.ceil(cell.size / 48), free = (b, f) => { const h = f(d.copy(b.w).sub(o).divideScalar(b.l)); return !h || h.it === i || h.t > b.l - 0.03; };
    let L = [...cell.values()].filter((b, j) => j % st === 0 && free(b, (v) => this.castAll(o, v))); const F = L.filter((b) => free(b, (v) => this.interior.props.hit(o, v, () => true))); if (F.length > 3) L = F; if (!L.length) return c.clone();
    const D = (b, x, y) => (b.x - x) ** 2 + (b.y - y) ** 2, mx = L.reduce((a, b) => a + b.x, 0) / L.length, my = L.reduce((a, b) => a + b.y, 0) / L.length; let B = null, bs = -1, x, y, q;
    for (const b of L) { const v = L.reduce((a, r) => a + Math.max(0, 1 - D(r, b.x, b.y) / 0.01), 0) * (1 - 0.75 * Math.min(1, Math.sqrt(D(b, mx, my)) / 0.3)); if (v > bs) { bs = v; B = b; } } if (!B) return c.clone(); ({ x, y, q } = B);
    for (let k = 0; k < 2; k++) { const N = L.filter((b) => D(b, x, y) < 0.01); if (!N.length) break; x = N.reduce((a, b) => a + b.x, 0) / N.length; y = N.reduce((a, b) => a + b.y, 0) / N.length; q = N.reduce((a, b) => a.add(b.q), new Vector3()).divideScalar(N.length); } return q;
  }
  // 这一站还没收的杂物：[东西, 屏幕 x, y, 半径占半屏高的几成]。快到站、露出来了就给，不等镜头停稳。落点每收走一件重算一次，一帧只算一件，免得顿
  clutter(dt) {
    const L = [], it = this.interior, C = this.v.camera; if (!it || this.opId !== 'pick' || this.done || this.auto || this.rail.left > 0.8) return L; const key = `${this.k}:${this.taken || 0}:${C.aspect.toFixed(2)}`; let busy = false;
    for (const i of it.props.left(this.task.cam.id)) {
      if (this.rail.moving && !this.sight(i, 0.97)) continue; if (i.fk !== key && !busy) { busy = true; i.fk = key; i.to = this.mid(i); if (!i.at) i.at = i.to.clone(); } if (!i.at) continue; i.at.lerp(i.to, 1 - Math.exp(-dt * 9));
      const w = this.itemNdc(i); if (w.z < 1) L.push([i, w.x, w.y, Math.max(...i.ex) / (i.mesh.localToWorld(i.at.clone()).distanceTo(C.position) * Math.tan(C.fov * Math.PI / 360))]);
    } return L;
  }
  pickAt() { let o = null; for (const [, x, y] of this.mess) { if (Math.abs(x) < 0.9 && Math.abs(y) < 0.85) return [x, y]; o = o || [x, y]; } return this.rail.moving ? null : o; }
  zones() { const st = this.stage, Z = this._z && this._z.st === st && this._z.t === this.tasks ? this._z : (this._z = { st, t: this.tasks, s: new Set(this.tasks.filter((t) => t.st === st).map((t) => t.cam.id)) }); return Z.s; }
  // 先按包围盒精确命中；没点中时取指尖附近最近的一件，小物件也点得到
  tryPick(nx, ny, loose) {
    const it = this.interior; if (!it || this.opId !== 'pick') return false; const d = this.rayDir(nx, ny), o = this.v.camera.position, Z = this.zones(), h = it.props.hit(o, d, (z) => Z.has(z)); let i = null;
    if (h) { const w = this.castAll(o, d); if (!w || w.t >= h.t - 0.06) i = h.it; }
    if (!i && loose) { let bd = this.guide ? 0.30 : 0.15; for (const q of it.props.left(this.task.cam.id)) { const w = this.itemNdc(q), r = Math.hypot(w.x - nx, (w.y - ny) / this.v.camera.aspect); if (r < bd) { bd = r; i = q; } } }
    // 走近的路上就点到了：看得见的先记着，门一开到位就拿走，不让它从还没开的门里穿出来
    if (!i) return false; if (this.coming && !this.sight(i, 0.97)) { if (this.sight(i, 0.3)) this.wish = i; return false; } this.grab(i); return true;
  }
  grab(i) { const w = this.itemNdc(i); this.good = [w.x, w.y]; this.interior.props.take(i); this.taken = (this.taken || 0) + 1; this.audio.play('pick', 0.9); }
  press(nx, ny) { this.ptr = [nx, ny]; if (this.opId === 'pick') { this.down = true; if (!this.tryPick(nx, ny, true) && !this.wish) this.slip = true; /* 按空了 */ return true; } if (this.coming) return false; let h = this.ray(nx, ny); const g = this.guide; if (!h && g && Math.hypot(g[0] - nx, (g[1] - ny) / this.v.camera.aspect) < 0.36) h = this.ray(...g);
    // 指尖按在车沿外一点：水和吸头本来就在指尖上方，那里有车就算数
    if (!h && this.grip === 1 && (GUNS.has(this.op.tool) || this.op.tool === 'vac')) { const lo = this.lo; this.lo = 1; h = this.ray(...this.lifted()); if (!h) this.lo = lo; }
    // 其余工具按偏了一指宽以内，就近找一处落下
    if (!h) for (const r of [0.06, 0.12]) for (let a = 0; a < 8 && !h; a++) h = this.ray(nx + Math.cos(a * 0.785) * r, ny + Math.sin(a * 0.785) * r * this.v.camera.aspect); if (!h) return false; this.down = true; this.setHit(h, true); return true; }
  move(nx, ny) { this.ptr = [nx, ny]; if (this.down && this.opId === 'pick') this.tryPick(nx, ny); }
  release() { this.down = false; this.ptr = null; }
  // 手指握着枪，水打在指尖上方：按下那一刻水就在指下，随后往上让开，手不再挡住水花。
  // 越靠近屏幕底边和右边让得越少，边上的角落照样够得着
  lifted() {
    const [x, y] = this.ptr, k = this.lo; if (k < 0.01) return this.ptr; const c = (v) => Math.max(0, Math.min(1, v)), gun = GUNS.has(this.op.tool), [w, h] = this.scr;
    return [x - (gun ? 24 : 8) * 2 / w * k * c((0.96 - x) / 0.3), y + (gun ? 78 : 46) * 2 / h * k * c((y + 0.90) / 0.34)];
  }
  setHit(h, fresh) { if (fresh && this.toolK < 0.08) { this.at.set(...h.p); this.nrm.set(...h.n); } if (this.hit && this.hit.g !== h.g && !GUNS.has(this.op.tool)) this.at.set(...h.p); this.hit = h; }
  // ---- 主循环
  // hold：正黑着灯一段段摆局面，每帧的推进先停下，不跟它抢同一批数据
  update(dt) {
    if (this.hold) return; this.runAuto(dt); if (this.auto) this.tA += dt; else if (this.down) this.tH += dt; this.time += dt; this.aidT -= dt; if (this.wish) { const i = this.wish; if (i.state || this.opId !== 'pick') this.wish = null; else if (!this.coming || this.sight(i, 0.97)) { this.wish = null; this.grab(i); } } const { v } = this, U = v.U.shared, op = this.op, k = this.pk; U.uTime.value = this.time % 3600; const working = this.down && this.ptr && op.tool;
    // 按住不放，水压一点点顶上来；松手就泄掉
    { const gun = GUNS.has(op.tool), user = this.grip && working; this.holdT = user ? this.holdT + dt : this.grip ? this.holdT : 0; const up = this.grip === 1 && (gun || op.tool === 'vac') && this.holdT > 0.10 ? 1 : 0; this.lo += (up - this.lo) * (1 - Math.exp(-dt * (up ? 6 : 14))); const pw = user && gun ? Math.max(0, Math.min(1, (this.holdT - 0.35) / 1.0)) : 0; this.pw += (pw - this.pw) * (1 - Math.exp(-dt * (pw > this.pw ? 8 : 4))); }
    let eye = working ? this.lifted() : null; if (working) {
      // 抬高以后指到了车外：把抬高量一点点还回去，水始终留在车上。连手指正下方都没有车，才算打空
      let h = this.aim(...eye); if (!h && this.lo > 0.01 && GUNS.has(op.tool)) for (const q of [0.75, 0.5, 0.25, 0]) { const e = [0, 1].map((i) => this.ptr[i] + (eye[i] - this.ptr[i]) * q); if ((h = this.aim(...e))) { eye = e; break; } }
      if (h) { this.setHit(h); if (this.miss > 0.35) { this.at.set(...h.p); this.nrm.set(...h.n); this.toolK = Math.min(this.toolK, 0.3); } this.miss = 0; this.air = false; } else if (this.hit && GUNS.has(op.tool)) { const d = this.rayDir(...eye), o = v.camera.position; if (!this.air) this.airT = this.hit.t * 0.95; const t = this.airT; // 水从车边上射空：远近不变，枪才不会一下蹿到眼前
 this.hit = { ...this.hit, p: [o.x + d.x * t, o.y + d.y * t, o.z + d.z * t] }; this.air = true; this.miss = 0; } else this.miss = (this.miss || 0) + dt; } else { this.miss = 0; this.air = false; } this.eyeP = eye;
    // 手指划出车身一小会儿就把工具收起，回到车上时从新位置落下，不横穿画面
    const on = !!(working && this.hit && !(this.miss > 0.35)); const inT = this.task.sp === 'int'; this.toolK += ((on ? 1 : 0) - this.toolK) * Math.min(1, dt * (on ? 16 : !inT ? 5 : op.tool === 'vac' ? 14 : 10)); this.squeeze(dt, on && op.tool === 'spray'); const B = this.brushes; B.length = 0; const touch = !GUNS.has(op.tool);
    if (on) {
      const p = this.at.clone(), g = v3(this.hit.p); if (this.opId === 'oil') this.halo.slide(this.at, g, this.pk.h.wheels[this.task.cam.wi], 1 - Math.exp(-dt * 22), dt * 17); else this.at.lerp(g, 1 - Math.exp(-dt * 22)); this.nrm.lerp(v3(this.hit.n), 1 - Math.exp(-dt * 12)).normalize(); this.vel.copy(this.at).sub(p).divideScalar(Math.max(dt, 1e-3));
      const dir = v.camera.position.clone().sub(this.at).normalize().multiplyScalar(-1), far = p.distanceTo(this.at) > (inT ? 0.35 : 0.7), n = touch ? this.nrm.clone().multiplyScalar(-1) : dir, b = this.at.clone(), a = far ? b.clone() : p, n2 = n.clone(); this.toRest(a, n); this.toRest(b, n2);
      if (op.type === T.MITT) { const d = b.clone().sub(a), l = d.length(), w = this.way; if (l > 2e-3 && l < 0.5) { d.divideScalar(l); if (w.dot(d) < 0) d.negate(); w.lerp(d, 0.2).normalize(); } } // 手正顺着哪个方向擦，来回算同一个方向
      const q = this.p / op.need, wide = (this.auto ? 1.25 : op.lax ? 1 + 0.40 * Math.max(0, Math.min(1, (q - 0.6) / 0.35)) : 1) * (1 + 0.42 * this.pw), kk = (this.auto ? op.k * 2.1 : op.k) * (1 + 0.6 * this.pw);
      if (!this.air) B.push({ a: a.toArray(), b: b.toArray(), r: op.r * wide, type: op.type, k: kk, dir: n.toArray(), g: op.g || (inT ? GROUP[this.hit.g] || 1 : 0) });
      if (op.type === T.FOAM && !this.air) { const u = new Vector3().crossVectors(this.nrm, Math.abs(this.nrm.y) > 0.8 ? new Vector3(1, 0, 0) : UP).normalize(), w = new Vector3().crossVectors(this.nrm, u); for (let i = 0; i < 2; i++) { const t = Math.random() * 6.283, o = op.r * (0.55 + Math.random() * 0.85), q = b.clone().addScaledVector(u, Math.cos(t) * o).addScaledVector(w, Math.sin(t) * o).toArray(); B.push({ a: q, b: [q[0], q[1] + 1e-3, q[2]], r: 0.09 + Math.random() ** 2 * 0.17, type: op.type, k: 9, dir: n2.toArray(), g: 0 }); } }
      // 轮毂：工具顺着轮轴方向探进辐条之间，内桶与卡钳一并洗到
      if (this.task.sp === 'wheel' && op.type !== T.OIL) { const w = this.pk.h.wheels[this.task.cam.wi], s = -Math.sign(w.c[0]); B.push({ a: b.toArray(), b: [b.x + s * 0.17, b.y, b.z], r: op.r * wide * 1.25, type: op.type, k: op.k, dir: n2.toArray(), g: 1 }); if (op.lift && !this.air) B.push({ ...B[0], type: T.LIFT }); }
      if (touch && this.toolK < 0.55) B.length = 0; // 工具还没落到车上，先别见效
      this.aid(dt, op);
    }
    // 达标后的零星残点，用同一件工具在原处补几下，不扩散到别处
    if (this.helps) { const s = this.helps; s.t -= dt; for (let i = 0; i < 6 && s.L.length; i++) B.push(this.dab(s)); if (s.t <= 0) this.helps = null; }
    if (this.fall) this.shake(dt, B);
    if (this.settle) { const s = this.settle; s.t -= dt; const P = s.P; if (s.op.lax && (s.f = (s.f || 0) + 1) % 12 === 0) { const ok = s.op.fin || s.op.ok, L = s.L.filter((i) => !ok(P.S, i * 4)); if (L.length || s.op.fin) s.L = L; } for (let i = 0; i < 8 && s.L.length && B.length < NB; i++) B.push(this.dab(s)); if (s.t <= 0) this.settle = null; }
    // 轮子冲净后，手指够不到的胎面和内侧跟着冲掉，镜头绕过去时不会还挂着一条白沫
    if (this.hose) { const { c, r } = this.hose.w; for (const x of [1, -1]) if (B.length < NB) B.push({ sp: 'wheel', in: 1, a: c, b: [c[0], c[1] + 1e-3, c[2]], r: r * 1.6, type: T.JET, k: 0.9, dir: [x, 0, 0], g: 1 }); if ((this.hose.t -= dt) <= 0) this.hose = null; }
    const sp = (b) => b.s ? b.s.sp : b.sp || this.task.sp; if (this.sb.length) { B.push(...this.sb.slice(0, NB - B.length)); this.sb.length = 0; } const eb = B.filter((b) => sp(b) === 'ext' || (sp(b) === 'wheel' && b.type === T.JET && !b.in)), wb = B.filter((b) => sp(b) === 'wheel' || (sp(b) === 'ext' && k.h.wheels.some((w) => Math.hypot(b.b[0] - w.c[0], b.b[1] - w.c[1], b.b[2] - w.c[2]) < w.r + b.r))).map((b) => (this.mud && this.stage === 0 && !this.stand && sp(b) === 'ext' ? { ...b, k: b.k * 0.22 } : b)), ib = B.filter((b) => sp(b) === 'int');
    k.sim.u.uFilm.value = FILM; { const q = this.mud && this.opId === 'jet' ? 1 : 0, u = k.car.u.uSlur; k.sim.u.uSlur.value = q; u.value += ((this.mud && this.stage < 2 ? 1 : 0) - u.value) * Math.min(1, dt * 3); } k.sim.step(dt, eb); k.probe.step(dt, eb); k.wsim.step(dt, wb); k.wprobe.step(dt, wb); if (this.interior) { this.interior.sim.step(dt, ib); this.interior.probe.step(dt, ib); }
    const pr = this.probeOf(this.task); if (pr) pr.update(dt);
    { // 药液和泡沫共用一个通道：一开始喷就要立刻认成药液，否则头几帧会闪白沫；刷和冲的时候，没刷到的地方还是药液，刷到哪儿白沫才起到哪儿
      const u = k.car.u, id = this.opId, br = id === 'wbrush' || id === 'wrinse' ? 1 : 0, ir = id === 'iron' || br && this.task.ops.includes('iron') ? 1 : 0;
      u.uIron.value += (ir - u.uIron.value) * (id === 'iron' ? 1 : Math.min(1, dt * (ir ? 8 : 2.5))); u.uScr.value += (br - u.uScr.value) * Math.min(1, dt * 4);
      if (this.stage === 6 && !u.uOil.value && !(k.wsim.pullT > 0)) this.grease(); // 等擦干那一下把水收完，再当油看
    }
    this.doors(dt); this.fx(dt, on); this.camera(dt); this.pose(dt, on); this.hint(dt, on); if (this.halo) this.band(dt, on);
    if (this.interior) this.interior.props.update(dt, v.camera, this.opId === 'pick' ? (z) => z === this.task.cam.id : null);
    const f = v.floor.userData.u, wt = this.stage <= 4 ? Math.min(1, this.wetness) : Math.max(0.55, this.wetness); f.uWetF.value += (wt - f.uWetF.value) * dt * 0.6; if (this.stage > 4) { const q = Math.exp(-dt * 0.35); f.uSoap.value *= q; f.uMud.value *= q; }
  }
  // 喷壶是一下一下扣的：扳机、雾团、声音同一拍。sq 这一下还剩多少劲，tr 扳机扣到哪，puff 这一帧刚喷出去
  squeeze(dt, on) { this.puff = false; this.sqT = Math.max(0, (this.sqT || 0) - dt); if (on && this.toolK > 0.6 && !this.sqT) { this.sqT = 0.31 + Math.random() * 0.05; this.sq = 1; this.puff = true; this.audio.slice?.('spray', 3.2, 0.3, 20); } this.sq = (this.sq || 0) * Math.exp(-dt * 8); this.tr = (this.tr || 0) + (this.sq - (this.tr || 0)) * (1 - Math.exp(-dt * 34)); }
  dab(s) { const P = s.P, wipe = s.op.type === T.MITT, w = wipe ? this.way : UP, m = s.T ? Math.max(1, Math.ceil(s.L.length * Math.min(1, 0.06 + 1.5 * (1 - s.t / s.T)))) : s.L.length, q = s.L[Math.floor(Math.random() * m)] * 3; return { s, a: [P.P[q], P.P[q + 1], P.P[q + 2]], b: [P.P[q] + w.x * 1e-3, P.P[q + 1] + w.y * 1e-3, P.P[q + 2] + w.z * 1e-3], r: s.r, type: wipe ? T.WIPE : s.op.lift && Math.random() < 0.5 ? T.LIFT : s.op.type, k: s.k || 1.6, dir: [-P.N[q], -P.N[q + 1], -P.N[q + 2]], g: s.op.g || (s.sp === 'int' ? P.G[q / 3] : 0) }; }
  // 引导处点到、擦到附近就算对：周围一片残留顺势洗净，并回一个轻震。同一步里引导次数越多，一次带走的范围越大
  aid(dt, op) {
    if (this.auto || !this.hw || this.hi === undefined || this.hk < 0.2 || this.aidT > 0 || !op.ok || !this.ptr) return; const e = this.eyeP || this.ptr, w = this.hw.clone().project(this.v.camera), sp = this.task.sp, near = Math.hypot(w.x - e[0], (w.y - e[1]) / this.v.camera.aspect) < 0.36 || this.at.distanceTo(this.hw) < op.r * 1.3; if (!near) return;
    const P = this.probeOf(this.task), Q = P.P, c = this.hi * 3, R = (sp === 'ext' ? (this.task.q ? 0.55 : 0.40) : sp === 'wheel' ? 0.15 : 0.22) * Math.min(2.2, 1 + 0.35 * this.aidN), L = P.list(this.task.bit, op.only || 0).filter((i) => !op.ok(P.S, i * 4) && (Q[i * 3] - Q[c]) ** 2 + (Q[i * 3 + 1] - Q[c + 1]) ** 2 + (Q[i * 3 + 2] - Q[c + 2]) ** 2 < R * R);
    if (!L.length) { this.aidT = 0.5; this.hw = null; this.hi = undefined; this.hk = 0; return; }
    { const a = this.hit ? this.toRest2(this.at) : this.at, d = (i) => (Q[i * 3] - a.x) ** 2 + (Q[i * 3 + 1] - a.y) ** 2 + (Q[i * 3 + 2] - a.z) ** 2; L.sort((x, y) => d(x) - d(y)); } if (this.opId === 'scrape') this.crumble(L, P); else this.helps = { T: 0.7, t: 0.7, L, P, op, sp, k: 4, r: sp === 'ext' ? 0.16 : sp === 'wheel' ? 0.055 : 0.08 }; this.aidN++; this.aidT = 0.5; this.good = [w.x, w.y]; this.hw = null; this.hi = undefined; this.hk = 0; this.idle = 0; this.ht = 0.75;
  }
  // 从第 k 站往后、同一道工序里还没去的站位
  ahead(k) { const t = this.tasks[Math.min(k, this.tasks.length) - 1] || {}; return this.tasks.slice(k).reduce((m, q) => (q.st === t.st && q.ph === t.ph ? m | (1 << q.bit) : m), 0); }
  // 本步收尾：残点补净；大工序最后一站再让整车未入镜的角落慢慢收敛
  // 记一笔成绩：全程自己动手得满分；用了自动洗、靠引导找残点，都会扣一点
  score() { const a = this.tA / Math.max(0.01, this.tA + this.tH); this.mark[0] += Math.max(0.4, 1 - 0.45 * a - 0.09 * Math.min(3, Math.max(0, this.aidN - 1))); this.mark[1]++; this.tA = this.tH = 0; }
  // 0 = S，1 = A+，2 = A
  get rank() { const q = this.mark[1] ? this.mark[0] / this.mark[1] : 0; return q >= 0.93 ? 0 : q >= 0.76 ? 1 : 2; }
  finishOp() {
    this.score();
    const t = this.task, op = this.op, P = this.probeOf(t); if (this.opId === 'pick') return; /* 刷子没到过的地方不会自己长出泡沫：脏处留着，等抹布（轮毂是水枪）过来一并带走 */ if (op.type === T.BRUSH || op.type === T.SCRUB) { this.helps = null; return; } const later = t.sp === 'wheel' || this.stand ? 0 : this.ahead(this.k + 1), own = P.C || P.M, A = P.list(t.bit, op.type === T.JET ? 0 : op.only || 0, 1); let L = A.filter((i) => !(op.fin || op.ok)(P.S, i * 4) && !(own[i] & later)); if (t.sp === 'ext') L = this.joined(P, L, A, op.did || op.ok, (i) => own[i] & later && !op.ok(P.S, i * 4)); { const Q = P.P, a = this.at, c = this.hit ? this.toRest2(a) : a, d = (i) => (Q[i * 3] - c.x) ** 2 + (Q[i * 3 + 1] - c.y) ** 2 + (Q[i * 3 + 2] - c.z) ** 2; L.sort((x, y) => d(x) - d(y)); } /* 原地接着换下一件工具时要赶在它落下之前补完：不然正擦着，别处又自己冒出新沫来 */ const on = this.oi + 1 < t.ops.length, sec = on ? 0.7 : op.lax ? 1.9 : 1.3; if (this.opId === 'scrape') this.crumble(L, P, t.bit); else if (L.length) this.settle = { T: sec, t: sec, L, P, op, sp: t.sp, k: (op.blob ? 5 : t.sp === 'wheel' ? 3 : 1.6) * (on ? 2.6 : 1), r: t.sp === 'ext' ? (op.blob ? 0.21 : op.lax ? 0.15 : 0.10) : op.lax ? 0.075 : 0.045 };
    if (op.lift) this.hose = { w: this.pk.h.wheels[t.cam.wi], t: 0.8 }; if (this.opId === 'vac') this.suckBit(t.bit, false, this.at.clone()); /* 擦过一处，泡沫和水就都收干，不留一层白印子；没洗到的脏处原样留给后面的站 */ /* 至尊洗是整车打完泡沫再一处处擦，别处的沫还要留着，擦到最后一处才收 */ if (this.opId === 'cloth' && (this.plan !== PLAN.FULL || !this.ahead(this.k + 1))) this.interior.sim.pull(-1, -1, 0, 0, 1.8, 2.5, 0);
  }
  // 铲得差不多了：剩下的零星泥块被震松，从铲刀边往外一块接一块崩下来。整块掉，不是在原地慢慢缩没
  crumble(L, P, bit) {
    const Q = P.P, a = this.hit ? this.toRest2(this.at) : this.at, C = [], at = (d) => Math.min(0.5, d * 0.6) + Math.random() * 0.12;
    for (const i of L) { const q = i * 3; if (!C.some((c) => (Q[q] - Q[c.i * 3]) ** 2 + (Q[q + 1] - Q[c.i * 3 + 1]) ** 2 + (Q[q + 2] - Q[c.i * 3 + 2]) ** 2 < 0.0025)) C.push({ i, P, n: 3, m: P.S[i * 4], t: at(Math.hypot(Q[q] - a.x, Q[q + 1] - a.y, Q[q + 2] - a.z)) }); }
    if (bit !== undefined) for (const D of [this.crumbs, this.inLeaves]) for (const d of D.items) if (d.die === undefined && !d.v && (d.M >>> bit) & 1) C.push({ d, D, n: 1, t: at(d.p.distanceTo(this.at)) });
    this.fall = C.length ? [...(this.fall || []), ...C] : this.fall;
  }
  shake(dt, B) {
    let m = 0; for (const c of this.fall) {
      if ((c.t -= dt) > 0 || B.length >= NB) continue; if (c.d) { c.n = 0; if (!c.d.v && c.d.die === undefined) this.hop(c.d, c.D); continue; } if (c.n === 3 && ++m > 3) continue;
      const { P, N, G } = c.P, q = c.i * 3; if (c.n === 3) this.chip(c); c.n--; B.push({ sp: 'int', a: [P[q], P[q + 1], P[q + 2]], b: [P[q], P[q + 1] + 1e-3, P[q + 2]], r: 0.075, type: T.VAC, k: 14, dir: [-N[q], -N[q + 1], -N[q + 2]], g: G[c.i] });
    }
    this.fall = this.fall.filter((c) => c.n > 0); if (!this.fall.length) this.fall = null;
  }
  hop(d, D, n) { d.v = new Vector3((n ? n.x * 0.55 : 0) + rn() * 0.5, 0.45 + Math.random() * 0.5, (n ? n.z * 0.55 : 0) + rn() * 0.5); d.w = new Vector3(rn(), rn(), rn()).multiplyScalar(16); d.die = 0.45 + Math.random() * 0.25; D.dirty = true; }
  chip(c) {
    const { P, N, G } = c.P, q = c.i * 3, n = new Vector3(N[q], N[q + 1], N[q + 2]), w = this.toWorld(new Vector3(P[q], P[q + 1], P[q + 2]), G[c.i]), g = G[c.i] === 2 ? 'doorFL' : G[c.i] === 3 ? 'trunk' : null, D = this.inLeaves, k = Math.min(1, c.m); if (g && this.pk.car.open[g] > 0) n.transformDirection(this.pk.car.parts[g].matrixWorld);
    for (let j = 0; j < 2 && D.items.length < 88; j++) { const s = (0.012 + Math.random() * 0.018) * (0.55 + 0.6 * k), v = 0.45 + Math.random() * 0.3; D.add([w.x + rn() * 0.05 + n.x * 0.01, w.y + rn() * 0.03 + n.y * 0.01, w.z + rn() * 0.05 + n.z * 0.01], n.toArray(), s, [0.17 * v, 0.11 * v, 0.066 * v], Math.random() * 6.28); const d = D.items[D.items.length - 1]; d.M = 0; d.Z = this.stage === 8 ? 1 : 0; d.k = c.i; this.hop(d, D, n); }
    for (let j = 0; j < 3; j++) this.v.fx.drop([w.x + n.x * 0.02 + rn() * 0.06, w.y + n.y * 0.02 + rn() * 0.03, w.z + n.z * 0.02 + rn() * 0.06], [n.x * 0.5 + rn() * 0.5, 0.25 + Math.random() * 0.5, n.z * 0.5 + rn() * 0.5], 0.003 + Math.random() ** 2 * 0.009, [0.105, 0.072, 0.044], 0.98, 0.5); if (Math.random() < 0.5) this.audio.play('tick', 0.45, undefined, { rate: 0.7 + Math.random() * 0.2 });
  }
  // 从已经洗到的地方一格格连过去的才补。隔着一片没洗的那几点不碰，不然整片白沫（泥）上会平白冒出几个圆洞；它们留给后面的站和整道工序的收尾。
  // 起点要成片洗过才算：风挡胶条、窗框这类细边本来就不挂沫，顺着它连过去照样会在远处开出一块洞。手套看的是泡沫抹薄没有：有的地方本来就没油，白沫却还盖着
  // 四周大多还要留给后面几站的（雨刷根部夹在风挡和机盖中间）也一起留着
  joined(P, L, A, did, wait) {
    const { id, near } = this.cells(P), n = near.length, W = new Int16Array(n), Z = new Int16Array(n), H = new Uint8Array(n), M = new Map(), out = [], q = [], sum = (V, c) => near[c].reduce((a, m) => a + V[m], 0);
    for (let i = 0; i < P.count; i++) if (P.M[i]) { W[id[i]] += did(P.S, i * 4) ? 1 : -1; if (wait(i)) Z[id[i]]--; } for (const i of L) Z[id[i]]++;
    for (const i of A) { const c = id[i]; if (H[c] || !did(P.S, i * 4) || sum(W, c) <= 0) continue; H[c] = 1; q.push(c); }
    for (const i of L) { const m = M.get(id[i]); if (m) m.push(i); else if (sum(Z, id[i]) >= 0) M.set(id[i], [i]); }
    while (q.length && M.size) for (const m of near[q.pop()]) { const a = M.get(m); if (!a) continue; M.delete(m); out.push(...a); if (!H[m]) { H[m] = 1; q.push(m); } } return out;
  }
  // 取样点按 8 厘米分格，记下每格挨着哪些格；每辆车只算一次
  cells(P) {
    if (P.grid) return P.grid; const C = 0.08, Q = P.P, at = new Map(), K = [], id = new Uint16Array(P.count);
    for (let i = 0; i < P.count; i++) { const k = (Math.floor(Q[i * 3] / C) + 64) * 16384 + (Math.floor(Q[i * 3 + 1] / C) + 64) * 128 + Math.floor(Q[i * 3 + 2] / C) + 64; let n = at.get(k); if (n === undefined) { at.set(k, n = K.length); K.push(k); } id[i] = n; }
    return P.grid = { id, near: K.map((k) => { const a = []; for (let x = -16384; x <= 16384; x += 16384) for (let y = -128; y <= 128; y += 128) for (let z = -1; z < 2; z++) { const n = at.get(k + x + y + z); if (n !== undefined) a.push(n); } return a; }) };
  }
  finishStage(st) { const { sim, wsim, car } = this.pk; if (st === 0) { sim.pull(0, 0.5, this.mud ? 0 : -1, -1); /* 油膜也降到冲过的样子，路过没停的那一面才不会蒙着灰 */ this.leaves.blow(this.at, 99, UP); this.clods.blow(this.at, 99, UP, 0.2); } if (st === 1) wsim.pull(0, 0, 0, -1); if (st === 2) sim.pull(-1, -1, 0.86, -1, 1.7, 2.6); if (st === 3) sim.pull(0, 0, -1, -1); if (st === 4) { sim.pull(0, 0, 0, -1); wsim.pull(0, 0, 0, -1); } if (st === 5) { sim.pull(0, 0, 0, 0, 2.5, 5); wsim.pull(0, 0, 0, 0, 1.4, 9); car.u.uWax.value = 1; } /* 胎面背后手够不到的地方也抹匀 */ if (st === 6) wsim.pull(-1, -1, -1, 1, 1.6, 4); }
  // 车厢擦完：够不到的边角一并收干净再闪光；还没轮到的后备箱保持原样
  finishCabin(now) { const s = this.interior.sim; s.pull(0, 0, 0, 0, 2.5, now ? 60 : 5, 1); if (now) this.rush(s); }
  rush(s) { for (let i = 0; i < 3; i++) s.step(0.1, []); s.pullT = 0; }
  // 铲完一遍：路过没停的站位上那几点零星泥也一并收掉
  unmud(all, now) { const s = this.interior.sim; s.pull(0, -1, -1, -1, 2.5, now ? 60 : 3, all ? 0 : 1); if (now) this.rush(s); }
  suckBit(bit, now, to) { for (const D of [this.crumbs, this.inLeaves]) if (D) { if (now) D.items = D.items.filter((d) => !((d.M >>> bit) & 1)); else for (const d of D.items) if (d.die === undefined && (d.M >>> bit) & 1) { d.to = to; d.die = to ? 0.36 + Math.min(0.4, d.p.distanceTo(to) * 0.4) + Math.random() * 0.15 : 0.3 + Math.random() * 0.8; } D.dirty = true; } }
  // 被顺手吸净而直接路过的站点没有自己的收尾，那里的碎渣在这里一并收走
  // 整遍吸完，这一厢里一粒都不许留
  tidy(k) { const n = this.tasks[k], t = this.task; if (t.ops.includes('scrape') && (!n || n.ph !== t.ph)) this.unmud(t.st === 8);
    const z = !n || (n.st === 8 && n.ph > 1) ? 1 : n.sp === 'int' && (n.st === 8 || n.ph > 1) ? 0 : -1; if (this.crumbs) for (const D of [this.crumbs, this.inLeaves]) { for (const d of D.items) if (d.Z <= z && d.die === undefined) d.die = 0.3 + Math.random() * 0.5; D.dirty = true; } for (let j = 0; j < k; j++) { const q = this.tasks[j]; if (q.sp === 'int' && q.ph === 1) this.suckBit(q.bit); } }
  // ---- 漏洗提示
  hint(dt, on) {
    const U = this.v.U.shared, op = this.op, up = this.p > this.bestP + 0.004, rest = this.done || this.rail.moving; this.idle = up || rest ? 0 : this.idle + dt; this.grind = up ? 0 : (this.grind || 0) + (on ? dt : 0); this.bestP = Math.max(this.bestP, this.p); this.ht = (this.ht || 0) - dt; const hq = this.k + this.opId; if (hq !== this.hq) { this.hq = hq; this.act = 0; this.hi = undefined; } if (on) this.act += dt; this.off = on || rest ? 0 : (this.off || 0) + dt; const wheel = this.task.sp === 'wheel';
    // 转到新的一面时往往已被上一面带净大半：先让人洗一会儿，进度真停住了才提示最后几处。
    // 轮子不指最后几处：剩的几点多半看不出来，指给人看反倒像在挑刺。只在手停下好一会儿、还没洗完时，指一下从哪儿接着洗
    const green = this.opId === 'oil' && !this.oiled, last = !wheel && this.p > op.need * 0.82 && (this.task.sp !== 'ext' || this.act > 1.2 && this.idle > 0.8), show = op.ok && !rest && !this.auto && (wheel ? this.off > 3.5 || green : last || this.idle > 1.4 || this.fresh);
    if (this.ht <= 0 && show) { this.ht = 0.4; const P = this.probeOf(this.task); if (this.hi === undefined || op.ok(P.S, this.hi * 4) || !this.seen(this.hi, P)) this.hi = this.leftover(P, op); this.hw = this.hi === undefined ? null : this.toWorld(new Vector3(P.P[this.hi * 3], P.P[this.hi * 3 + 1], P.P[this.hi * 3 + 2]), P.G[this.hi]); }
    if (!show) { this.hw = null; this.hi = undefined; } const near = this.hw && this.hw.distanceTo(this.hc) < 0.02, goal = near ? 1 : 0, h0 = op.hint; this.hk += (goal - this.hk) * Math.min(1, dt * (goal ? 3 : 8)); if (this.hw && !near && this.hk < 0.05) this.hc.copy(this.hw); U.uHintC.value.set(this.hc.x, this.hc.y, this.hc.z, (last || this.idle > 2 ? this.hk : 0) * (h0 && h0[4] ? 0.4 : 1)); const h = op.hint; U.uHintM.value.set(h[0], h[1], h[2], h[3]); U.uHintB.value = h[4];
    // 屏幕上的手指引导：两秒没进展，或只剩最后几处时更早出现；目标偏出画面就把镜头轻轻带过去
    if (green && on && this.act > 0.3) this.oiled = true; this.mess = this.clutter(dt); /* 杂物不收，后面什么都做不了：一露面就指出来 */ let g = this.pickAt(); if (op.ok && !rest && !this.auto && (this.fresh || (wheel ? this.off > 3.5 || green : this.idle > (last ? 0.9 : 2))) && this.hw && this.hk > 0.2) { const w = this.hw.clone().project(this.v.camera); if (w.z < 1) g = [w.x, w.y]; }
    if (g && !this.down && !this.rail.moving) { const k = dt * 9; if (Math.abs(g[0]) > 0.72) this.ry = Math.max(-13, Math.min(13, (this.ry || 0) - Math.sign(g[0]) * k)); if (Math.abs(g[1]) > 0.72) this.rp = Math.max(-9, Math.min(9, (this.rp || 0) + Math.sign(g[1]) * k)); } this.guide = g;
  }
  // 抹油站的标圈：快到站就亮出来，抹过的地方收掉，这只抹完整圈熄灭
  band(dt, on) { const H = this.halo, t = this.task, q = this.opId === 'oil' && !this.done && !this.auto && this.rail.left < 0.9; /* 不抹油了就在原处淡掉：这时可能已经换到没有轮子的站，不能再去取轮子 */ if (!q) { H.update(dt, false); return; } H.fit(this.pk); const w = this.pk.h.wheels[t.cam.wi], P = this.pk.wprobe; H.update(dt, true, w, this.key + this.k, P, P.list(t.bit, 1), this.op.ok, on && this.toolK > 0.5 ? this.at : null, 1.1 * this.op.r / (H.mid * w.r)); }
  // 顺着胎壁走的手势：以提醒点为中心，u 从 -1 到 1，返回屏幕位置
  along(u) { const w = this.pk.h.wheels[this.task.cam.wi], p = this.halo.spot(new Vector3(), null, w, this.halo.turn(this.hc, w) + u * 0.62, this.halo.mid).project(this.v.camera); return [p.x, p.y]; }
  // 残点是否在画面内且没被挡住
  seen(i, P) { const w = this.toWorld(new Vector3(P.P[i * 3], P.P[i * 3 + 1], P.P[i * 3 + 2]), P.G[i]), n = w.clone().project(this.v.camera); if (n.z > 1 || Math.abs(n.x) > 1.05 || Math.abs(n.y) > 1.0) return false; const o = this.v.camera.position, d = w.clone().sub(o), l = d.length(), h = this.castAll(o, d.divideScalar(l)); return !h || h.t > l - 0.035; }
  // 最大的一片残留；优先画面内、看得见的
  leftover(P, op) {
    const L = P.list(this.task.bit, op.only || 0).filter((i) => !op.ok(P.S, i * 4)), R = this.task.sp === 'ext' ? 0.26 : 0.12, C = []; const step = Math.max(1, Math.floor(L.length / 40)); for (let a = 0; a < L.length; a += step) { let n = 0; const i = L[a] * 3; for (const b of L) { const j = b * 3; if ((P.P[i] - P.P[j]) ** 2 + (P.P[i + 1] - P.P[j + 1]) ** 2 + (P.P[i + 2] - P.P[j + 2]) ** 2 < R * R) n++; } C.push([n, L[a]]); }
    if (this.task.sp === 'ext') for (const c of C) { const i = c[1] * 3; c[0] *= 1.3 - Math.min(1, Math.abs(new Vector3(P.P[i], P.P[i + 1], P.P[i + 2]).project(this.v.camera).x)); }
    C.sort((a, b) => b[0] - a[0]); for (let i = 0; i < Math.min(14, C.length); i++) if (this.seen(C[i][1], P)) return C[i][1]; if (C.length) return C[0][1];
    if (LOOSE.has(this.opId) && this.crumbs) for (const D of [this.crumbs, this.inLeaves]) for (const d of D.items) if (d.die === undefined && !d.v && (d.M >>> this.task.bit) & 1 && this.seen(d.k, P)) return d.k;
  }
  // ---- 自动洗：同一件工具按就近的脏处走笔；任何时候用户碰车即接管
  setAuto(v) { if (!!v === !!this.auto) return; this.auto = v ? { p: [0, -0.1], v: [0, 0], re: 0, pt: 0.2, H: {}, V: new Map(), none: 0 } : null; this.idle = this.grind = 0; this.release(); }
  runAuto(dt) {
    const A = this.auto; if (!A) return; if (this.done || this.rail.left > 0.35) { if (this.down) this.release(); A.key = ''; return; } A.t = (A.t || 0) + dt;
    if (this.opId === 'pick') { if ((A.pt -= dt) <= 0) { A.pt = 0.42; const i = this.interior.props.left(this.task.cam.id)[0]; if (i) { this.interior.props.take(i); this.taken = (this.taken || 0) + 1; this.audio.play('pick', 0.8); } } return; }
    const op = this.op, P = this.probeOf(this.task), key = this.k + this.opId; if (A.key !== key) { A.key = key; A.H = {}; A.V = new Map(); A.g = null; A.none = 0; A.t = 0; }
    // 就近、顺着走笔方向、往脏得成片的地方去；从镜头看得见的点才去，被挡住的不硬够。只挑半径外缘的点，笔划才拉得开
    if ((A.re -= dt) <= 0 || !A.g || op.ok(P.S, A.g[2] * 4)) {
      A.re = 0.10; const c = this.spots(P, op, A), W = 0.16, N = new Map(), id = (q) => Math.floor(q[0] / W) + 99 * Math.floor(q[1] * 2.1 / W); for (const q of c) N.set(id(q), (N.get(id(q)) || 0) + 1); let mx = 1; for (const n of N.values()) mx = Math.max(mx, n); const sp = Math.hypot(...A.v) || 1, hx = A.v[0] / sp, hy = A.v[1] / sp;
      for (const q of c) { const x = q[0] - A.p[0], y = (q[1] - A.p[1]) * 2.1, d = Math.hypot(x, y); q[3] = d * (1 - 0.30 * (x * hx + y * hy) / (d || 1)) - 0.16 * N.get(id(q)) / mx + (d < 0.10 && sp > 0.4 ? 0.10 : 0); } c.sort((a, b) => a[3] - b[3]);
      let b = null, n = 0; for (const q of c) { if (n >= 14) break; let v = A.V.get(q[2]); if (!v || v[1] < A.t) { n++; v = [this.seen(q[2], P), A.t + 2.5 + Math.random()]; A.V.set(q[2], v); } if (v[0]) { b = q; break; } }
      if (b) { const h = A.H[b[2]] || (A.H[b[2]] = [0, 0]); if (Math.hypot(b[0] - A.p[0], (b[1] - A.p[1]) * 2.1) < 0.07 && (h[0] += 0.14) > 0.40) { h[0] = 0; h[1] = A.t + 5; } A.none = 0; A.g = b; } else { if (n < 14) A.none += 0.14; A.g = A.g && A.none ? A.g : null; }
    }
    if (!A.g) { if (this.down) this.release(); return; } if (A.none) { this.release(); return; }
    const dx = A.g[0] - A.p[0], dy = (A.g[1] - A.p[1]) * 2.1, l = Math.hypot(dx, dy) || 1, sp = Math.min(4.6, l * 15), k = Math.min(1, dt * 16); A.v[0] += (dx / l * sp - A.v[0]) * k; A.v[1] += (dy / l * sp - A.v[1]) * k; A.p[0] = Math.max(-0.98, Math.min(0.98, A.p[0] + A.v[0] * dt)); A.p[1] = Math.max(-0.96, Math.min(0.96, A.p[1] + A.v[1] / 2.1 * dt)); if (this.down) this.move(...A.p); else this.press(...A.p);
  }
  // 画面里还没洗到的点：[屏幕 x, y, 序号]，最多取两百来个
  spots(P, op, A) { const Q = P.P, C = [], w = new Vector3(), L = P.list(this.task.bit, op.only || 0).filter((i) => !op.ok(P.S, i * 4)), st = Math.max(1, Math.floor(L.length / 240)); for (let a = Math.floor(Math.random() * st); a < L.length; a += st) { const i = L[a], h = A.H[i], v = A.V.get(i); if (h && h[1] > A.t || v && !v[0] && v[1] > A.t) continue; w.set(Q[i * 3], Q[i * 3 + 1], Q[i * 3 + 2]); this.toWorld(w, P.G[i]).project(this.v.camera); if (w.z < 1 && Math.abs(w.x) < 0.98 && Math.abs(w.y) < 0.95) C.push([w.x, w.y, i, 0]); } return C; }
  // ---- 车门 / 箱盖：开是推开再停稳，关是越来越快地甩上。关门素材的闷响在 0.62 秒处，提前这么久放，合上的那一下正好对上
  doors(dt) {
    const car = this.pk.car, W = this.way || (this.way = {}), D = this.thud || (this.thud = {}); for (const g of ['doorFL', 'trunk']) {
      let n = this.shut[g]; const w = this.gate[g], up = w > n; if (n === w) continue; if (up && n === 0) this.audio.play('latch', 0.95); if (up || n === 1) D[g] = 0;
      // 半路反向：开关两条曲线不一样，换算到同一个开度再接着走
      if (W[g] !== up && n > 0 && n < 1) { const a = up ? 1 - (1 - n) ** 2 : n * n * (3 - 2 * n); n = up ? 0.5 - Math.sin(Math.asin(1 - 2 * a) / 3) : 1 - Math.sqrt(1 - a); } W[g] = up;
      n = up ? Math.min(w, n + dt / 1.7) : Math.max(w, n - dt / 1.5); this.shut[g] = n; if (!up && !D[g] && n * 1.5 <= 0.62) { D[g] = 1; this.audio.play('door', 0.95, undefined, { at: 0.62 - n * 1.5, rate: 1 }); this.audio.play('latch', 1.9, undefined, { after: Math.max(0, n * 1.5 - 0.055), rate: 1 }); }
      car.setOpen(g, up ? n * n * (3 - 2 * n) : 1 - (1 - n) ** 2);
    }
    this.stow();
  }
  stow(now) { const it = this.interior; if (!it) return; const h = this.key !== 'suv' && this.shut.trunk < (this.key === 'sport' ? 0.25 : 0.05); /* 跑车机盖贴着箱里的包，刚掀开一条缝时包带会从盖面戳出来 */ if (h === this.hid && !now) return; this.hid = h; const Z = h ? new Set(this.bay.map((b) => b.cam.id)) : null; it.props.hide = Z && ((z) => Z.has(z)); it.props.show(it.shown); for (const D of [this.crumbs, this.inLeaves]) { D.off = h ? 1 : -1; D.dirty = true; } }
  setDoors(d, t, now) { this.gate = { doorFL: d, trunk: t }; if (now) { this.shut = { doorFL: d, trunk: t }; this.pk.car.setOpen('doorFL', d); this.pk.car.setOpen('trunk', t); } this.stow(); }
  // ---- 特效
  fx(dt, on) {
    const { fx, jet } = this.v, op = this.op, pw = this.pw, R = op.r * (1 + 0.42 * pw), id = this.opId, cam = this.v.camera.position, a = this.at, n = this.nrm, f = this.v.floor.userData.u; jet.set(this.tip, a, 0.012, 0.3, cam, 0, 0); let spl = false;
    if (on && this.air) {
      const foam = op.tool === 'foam', spray = op.tool === 'spray', u = a.clone().sub(this.tip), l = u.length(), far = spray ? 0.3 : foam ? 1.5 : 2.6, b = a.clone().addScaledVector(u.divideScalar(l), far), w1 = (spray ? 0.13 : R * 1.7) * (1 + far / l), sag = spray ? 0.03 : 0.30; jet.set(this.tip, b, 0.010, w1, cam, this.toolK * (spray ? 0.25 : 0.95), foam ? 1 : 0, sag);
      if (!spray) { const c = Math.min(4, dt * 60), x = new Vector3().setFromMatrixColumn(this.v.camera.matrixWorld, 0), at = (t, w) => { const p = this.tip.clone().lerp(b, t).addScaledVector(x, w); p.y -= sag * t * t; return p.toArray(); }; for (let i = 0; i < c * 3; i++) { const t = 0.30 + Math.random() * 0.60, s = 2.5 + Math.random() * 3.5; fx[foam ? 'blob' : 'drop'](at(t, rn() * w1 * t), [u.x * s + rn() * 0.8, u.y * s + rn() * 0.8, u.z * s + rn() * 0.8], foam ? 0.006 + Math.random() ** 2 * 0.02 : 0.0028 + Math.random() ** 2 * 0.007, ...(foam ? [0.5] : [[0.95, 1.0, 1.06], 0.6, 0.6])); } if (Math.random() < c * 0.3) { const t = 0.5 + Math.random() * 0.4; fx.mist(at(t, rn() * w1 * t), [u.x * 1.8 + rn() * 0.4, u.y * 1.8 - 0.2, u.z * 1.8 + rn() * 0.4], 0.16 + Math.random() * 0.16, 0.13, 0.7 + Math.random() * 0.5); } }
    }
    else if (on && GUNS.has(op.tool)) {
      const foam = op.tool === 'foam', spray = op.tool === 'spray', c = Math.min(4, dt * 60) * (this.mud && id === 'jet' ? 1.5 : 1) * (1 + 0.7 * pw), side = new Vector3().setFromMatrixColumn(this.v.camera.matrixWorld, 0); side.addScaledVector(n, -side.dot(n)); if (side.lengthSq() < 0.05) side.set(-n.z, 0, n.x); side.normalize(); const back = new Vector3().subVectors(this.tip, a).normalize(), W = R * 1.7;
      if (!spray) this.wetness = Math.min(1, this.wetness + dt * 0.05); if (foam) f.uSoap.value = Math.min(0.8, f.uSoap.value + dt * 0.02); else if (!spray) { f.uMud.value = Math.max(0, Math.min(1, f.uMud.value + dt * (id === 'jet' ? (this.mud ? 0.10 : 0.05) : -0.02))); if (id === 'rinse') f.uSoap.value = Math.min(1, f.uSoap.value + dt * 0.03); }
      jet.set(this.tip, a, (foam ? 0.05 : 0.008) * (1 + 0.9 * pw), foam ? 0.86 + 0.34 * pw : spray ? 0.13 + 0.06 * pw : W, cam, this.toolK * (spray ? 0.06 + 0.62 * this.sq : 1), foam ? 1 : 0, 0, (o, d, far) => this.castNear(o, d, far), dt); const dirt = this.dirtAt();
      if (foam) { for (let i = 0; i < c * 3.2; i++) { const t = Math.random(), j = 0.02 + t * 0.12, p = this.tip.clone().lerp(a, 0.08 + t * 0.5).addScaledVector(side, rn() * j), w = a.clone().sub(this.tip).multiplyScalar(4 + Math.random() * 2.6); p.y += rn() * j; fx.blob(p.toArray(), [w.x + rn() * 2.6, w.y + rn() * 2.6 + 0.4, w.z + rn() * 2.6], 0.006 + Math.random() ** 3 * 0.030, 0.10 + Math.random() * 0.12); } /* 落点：整片扇面打上去的地方都在往外溅细沫，还蒙着一层白雾 */ const wf = (0.86 + 0.34 * pw) * 0.62; for (let i = 0; i < c * 1.7; i++) { const w = rn() * wf, r = rn() * 0.10, s = 0.7 + Math.random() * 1.5; fx.blob([a.x + side.x * w + n.x * 0.05 + back.x * 0.04, a.y + side.y * w + n.y * 0.05 + r, a.z + side.z * w + n.z * 0.05 + back.z * 0.04], [n.x * s + side.x * w * 2.6 + rn() * 0.8, n.y * s + 0.35 + Math.random() * 1.1, n.z * s + side.z * w * 2.6 + rn() * 0.8], 0.004 + Math.random() ** 3 * 0.024, 0.28 + Math.random() * 0.34); } if (Math.random() < c * 0.55) { const w = rn() * wf; fx.mist([a.x + side.x * w + n.x * 0.05, a.y + side.y * w + 0.02 + rn() * 0.08, a.z + side.z * w + n.z * 0.05], [n.x * 0.8 + side.x * w * 1.6 + rn() * 0.5, 0.25 + Math.random() * 0.5, n.z * 0.8 + side.z * w * 1.6 + rn() * 0.5], 0.09 + Math.random() * 0.12, 0.17, 0.30 + Math.random() * 0.35, [1.30, 1.30, 1.31]); } if (Math.random() < dt * 9) this.shed(a, 0.05 + Math.random() ** 2 * 0.12, 0.5, 0.45); if (Math.random() < c * 0.16) fx.mist([a.x + n.x * 0.08, a.y + n.y * 0.08, a.z + n.z * 0.08], [n.x * 0.5 + rn(), 0.3 + n.y * 0.4, n.z * 0.5 + rn()], 0.30, 0.11, 0.9, [1.30, 1.30, 1.31]); }
      else if (spray) { if (this.puff) for (let i = 0; i < 7; i++) { const u = rn() * R * 0.9, w = rn() * R * 0.9; fx.mist([a.x + side.x * u + n.x * 0.025, a.y + w, a.z + side.z * u + n.z * 0.025], [n.x * 0.55 + side.x * u * 3 + rn() * 0.5, 0.15 + w * 2 + rn() * 0.4, n.z * 0.55 + side.z * u * 3 + rn() * 0.5], 0.045 + Math.random() * 0.045, 0.30, 0.45 + Math.random() * 0.45); } for (let i = 0; i < c * 2.2 * this.sq; i++) { const t = Math.random() * 0.5, p = this.tip.clone().lerp(a, t), w = a.clone().sub(this.tip).multiplyScalar(6); fx.drop(p.toArray(), [w.x + rn() * 0.9, w.y + rn() * 0.9, w.z + rn() * 0.9], 0.0024, [0.85, 0.95, 0.88], 0.5, 0.13); } }
      else {
        spl = true; this.v.splash.set(a, n, side, R * (id === 'wrinse' ? 1.1 : 1.45), true, dirt, dt);
        if (id === 'rinse' || id === 'wrinse') { const fo = this.nearAt(2, 0.05); if (Math.random() < dt * 26 * fo) this.shed(a, 0.06 + Math.random() ** 2 * 0.17, 0.7, 0.30); }
        const s0 = R / 0.42, mc = dirt > 0.35 ? [0.80, 0.74, 0.65] : undefined, at = (w, h) => [a.x + side.x * w + n.x * h, a.y + side.y * w + n.y * h, a.z + side.z * w + n.z * h];
        // 贴面的小雾团飞得快散得快；再留一层慢悠悠飘走的大雾
        for (let i = 0; i < c * 2.2; i++) { if (Math.random() > 0.8) continue; const w = rn() * R * 1.5, q = w / R, s = 1.2 + Math.random() * 1.6; fx.mist(at(w, 0.025), [side.x * q * s * 1.5 + n.x * 0.7 + rn() * 1.3, side.y * q * s * 1.5 + n.y * 0.7 + rn() * 1.5 + 0.25, side.z * q * s * 1.5 + n.z * 0.7 + rn() * 1.3], (0.060 + Math.random() * 0.105) * s0, 0.40, 0.18 + Math.random() * 0.20, mc); }
        if (Math.random() < c * 0.30) { const w = rn() * R * 1.8; fx.mist(at(w, 0.06), [n.x * 1.1 + back.x * 0.5 + rn() * 0.6, 0.45 + rn() * 0.5, n.z * 1.1 + back.z * 0.5 + rn() * 0.6], (0.18 + Math.random() * 0.20) * s0, 0.18, 0.8 + Math.random() * 0.7, mc); }
        for (let i = 0; i < c * 4.2; i++) { const w = rn() * R * 1.7, s = 1.6 + Math.random() * 3.6, br = Math.random() < dirt * 0.8, q = Math.sign(w || 1); fx.drop([a.x + side.x * w, a.y + side.y * w, a.z + side.z * w].map((x, k) => x + n.getComponent(k) * 0.02), [n.x * s * 0.8 + side.x * q * s * 0.8 + back.x * s * 0.3 + rn() * 1.4, n.y * s * 0.7 + Math.random() * 1.3, n.z * s * 0.8 + side.z * q * s * 0.8 + back.z * s * 0.3 + rn() * 1.4], (0.0025 + Math.random() ** 2 * 0.007) * Math.max(0.6, s0), br ? [0.23, 0.17, 0.11] : [0.95, 1.0, 1.06], br ? 0.85 : 0.6, 0.55); }
      }
    }
    if (!spl) this.v.splash.set(a, n, n, 0, false, 0, dt);
    { const J = this.v.U.shared.uJet.value, T = this.v.U.shared.uJetT.value, k = spl ? 1 : 0; J.w += (k - J.w) * Math.min(1, dt * (k ? 14 : 6)); if (spl) { J.x = a.x; J.y = a.y; J.z = a.z; const d = Math.min(1, this.dirtAt() * 1.2) * (id === 'jet' || id === 'wjet' ? 1 : 0), q = Math.min(1, dt * 5); T.x += (1 - 0.48 * d - T.x) * q; T.y += (1 - 0.58 * d - T.y) * q; T.z += (1 - 0.70 * d - T.z) * q; T.w = R * 0.85; } }
    if (this.mud) this.slurry(dt, spl && id === 'jet', id === 'wjet' && spl);
    if (on && (id === 'jet' || id === 'wjet') && !this.air) { this.leaves.blow(a, 0.26, n); if (this.clods.blow(a, 0.15, n, 0.4)) this.audio.play('tick', 0.5); } this.leaves.update(dt); this.clods.update(dt);
    if (this.crumbs) { if (on && id === 'vac') { const r = op.r * (this.auto ? 1.25 : 1) + 0.04, far = op.r + 0.17, bit = 1 << this.task.bit, s = this.crumbs.suck(a, r, far, bit) + this.inLeaves.suck(a, r + 0.02, far, bit); if (s) this.audio.play('tick', 0.6); if (Math.random() < dt * 20 * this.dirtAt()) fx.dust([a.x, a.y + 0.03, a.z], [rn() * 0.2, 0.12, rn() * 0.2], 0.03, 0.10, 0.8); } for (const D of [this.crumbs, this.inLeaves]) { let die = false; for (const d of D.items) if (d.die !== undefined) { d.die -= dt; if (d.to) { d.p.lerp(d.to, 1 - Math.exp(-dt * 9)); d.s = Math.min(1, d.die / 0.12); D.dirty = true; } else if (d.die < 0.3) { d.s = Math.max(0, d.die / 0.3); if (id === 'vac' && d.p.distanceTo(a) < 0.45) d.p.lerp(a, 1 - Math.exp(-dt * 9)); D.dirty = true; } else if (d.fly && on) { d.p.lerp(a, 1 - Math.exp(-dt * 7)); D.dirty = true; } if (d.die <= 0) { d.dead = true; die = true; } } if (die) D.items = D.items.filter((d) => !d.dead); D.update(dt); if (!this.interior.shown) D.mesh.visible = false; } }
    const sp = this.vel.length(), inT = this.task.sp === 'int'; if (on && op.tool === 'brush' && sp > 0.12 && Math.random() < dt * 9) fx.blob([a.x + n.x * 0.03, a.y + n.y * 0.03, a.z + n.z * 0.03], [this.vel.x * 0.3 + n.x * 0.2, 0.25, this.vel.z * 0.3 + n.z * 0.2], 0.004 + Math.random() * 0.005, 0.35);
    if (on && id === 'mitt' && sp > 0.25 && Math.random() < dt * 30) { if (Math.random() < 0.3) this.shed(a, 0.03 + Math.random() * 0.05, 0.5, 0.15); fx.blob([a.x + n.x * 0.05, a.y + n.y * 0.05, a.z + n.z * 0.05], [this.vel.x * 0.4 + n.x * 0.4 + rn() * 0.5, 0.35 + Math.random() * 0.5, this.vel.z * 0.4 + n.z * 0.4 + rn() * 0.5], 0.006 + Math.random() ** 3 * 0.024, 0.3 + Math.random() * 0.25); }
    if (on && id === 'scrape' && sp > 0.08) { const dk = this.dirtAt(); for (const D of [this.crumbs, this.inLeaves]) { D.blow(a, 0.09, n, 0.4); for (const d of D.items) if (d.v && d.die === undefined) d.die = 0.7; } for (let i = 0; i < 3; i++) if (Math.random() < dt * 34 * dk) fx.drop([a.x + n.x * 0.02 + rn() * 0.08, a.y + n.y * 0.02 + rn() * 0.03, a.z + n.z * 0.02 + rn() * 0.08], [this.vel.x * 0.5 + n.x * 0.5 + rn() * 0.5, n.y * 0.4 + 0.3 + Math.random() * 0.5, this.vel.z * 0.5 + n.z * 0.5 + rn() * 0.5], 0.004 + Math.random() ** 2 * 0.011, [0.105, 0.072, 0.044], 0.98, 0.5); }
    this.drip(dt, inT);
    fx.update(dt); { const s = this.v.spill, q = this.stage; s.pop = q < 4 ? 0.005 : q === 4 ? 0.012 : q === 5 ? 0.030 : 0.06; s.flow = q === 4 ? 0.028 : 0.006; s.step(dt); }
  }
  // 车身真实的下边缘：沿车侧与前后杠每 5cm 取判定点里最低的一点，再用射线往下探到边
  rim() {
    const k = this.pk; if (k.rim) return k.rim; const { P, N, count } = k.probe, D = k.h.dims, E = [], hw = D.w / 2, hl = D.l / 2, C = new Map(); for (let i = 0; i < count; i++) { const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2], nx = N[i * 3], nz = N[i * 3 + 2]; let c = null; if (Math.abs(x) > hw * 0.76 && Math.abs(nx) > 0.45 && x * nx > 0) c = 's' + Math.sign(x) + '_' + Math.round(z / 0.05); else if (Math.abs(z) > hl * 0.80 && Math.abs(nz) > 0.4 && z * nz > 0) c = 'e' + Math.sign(z) + '_' + Math.round(x / 0.05); if (!c) continue; const o = C.get(c); if (o === undefined || P[o * 3 + 1] > y) C.set(c, i); }
    for (const [c, i] of C) { const s = c[0] === 's', a = s ? 0 : 2, S = Math.sign(P[i * 3 + a]); let p = [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]]; if (p[1] > 1.0) continue; for (let y = p[1] - 0.008; y > 0.06; y -= 0.008) { const o = [p[0], y, p[2]], d = [0, 0, 0]; o[a] = S * ((s ? hw : hl) + 0.35); d[a] = -S; let b = null; for (const g in k.bvh) { const h = k.bvh[g].cast(o, d, 0.75); if (h && (!b || h.t < b.t)) b = h; } if (!b || Math.abs(b.p[a] - p[a]) > 0.07) break; p = [b.p[0], y, b.p[2]]; } E.push({ i, p, n: s ? [S, 0, 0] : [0, 0, S], t: 0, g: null }); }
    return (k.rim = E);
  }
  // 泡沫顺车身下坠，在下边缘挂丝、拉长、断落；冲洗阶段同一条边上淌的是水
  drip(dt, inT) {
    const { fx } = this.v, st = this.stage, cam = this.v.camera.position; if (st > 5 || inT || (st < 2 && this.wetness < 0.02)) { if (this.goo) { for (const e of this.pk.rim || []) if (e.g) { e.g.kill = true; e.g = null; } this.goo = false; } return; } if (this.auto && st < 0) return;
    const S = this.pk.probe.S, water = [0.80, 0.85, 0.90], mud = [0.34, 0.26, 0.18], f = this.v.floor.userData.u; this._e = this._e || new Vector3();
    for (const e of this.rim()) {
      const v = this._e.set(cam.x - e.p[0], 0, cam.z - e.p[2]), face = v.x * e.n[0] + v.z * e.n[2] > 0, fo = S[e.i * 4 + 2], wet = S[e.i * 4 + 3], q = e.g;
      if (q) { e.t += dt; const u = e.t / e.T, l = e.L * (0.22 + 0.78 * u * (0.30 + 0.70 * u * u)); q.len = l; q.s = e.w * (1 - 0.22 * u); q.a = Math.min(0.97, e.t * 3); if (fo < 0.12) e.T = Math.min(e.T, e.t + 0.05 + Math.random() * 0.02 + ((e.i * 0.618) % 1) * 0.6); if (u >= 1) { q.kill = true; e.g = null; e.cd = 0.1 + Math.random() * 1.1; if (face) { fx.goo([q.p[0], q.p[1] - l * 0.45, q.p[2]], q.s * 0.78, q.s * 1.25, 0, [0, -0.25, 0], q.sd); f.uSoap.value = Math.min(0.95, f.uSoap.value + 0.0012); } } continue; }
      if (!face) continue; e.cd = (e.cd || 0) - dt;
      if (fo > 0.30 && st >= 2) { if (e.cd <= 0 && Math.random() < dt * 3.4 * fo) { e.t = 0; e.T = 1.1 + Math.random() * 2.8; e.w = 0.020 + Math.random() ** 1.5 * 0.030; e.L = e.w * (1.6 + Math.random() ** 1.6 * 4.6); e.g = fx.goo([e.p[0] - e.n[0] * 0.004, e.p[1] + e.w * 0.3, e.p[2] - e.n[2] * 0.004], e.w, 0.01, 1); this.goo = true; } }
      else if (wet > 0.25 && Math.random() < dt * (this.op.tool === 'lance' && this.toolK > 0.5 && this.at.distanceTo(v.set(...e.p)) < 0.9 ? 5 : 0.15)) fx.drop([e.p[0] + rn() * 0.03, e.p[1], e.p[2] + rn() * 0.03], [0, -0.1, 0], 0.0028 + Math.random() * 0.0034, st === 0 ? mud : water, 0.75, 0.6);
    }
  }
  dirtAt() { if (this._dq === this.time) return this._dv; this._dq = this.time; const pr = this.probeOf(this.task), { P, S, count } = pr, a = this.at, R = this.task.sp === 'ext' ? 0.10 : 0.02; let s = 0, n = 0; for (let i = 0; i < count; i += 3) { const d = (P[i * 3] - a.x) ** 2 + (P[i * 3 + 1] - a.y) ** 2 + (P[i * 3 + 2] - a.z) ** 2; if (d < R) { s += S[i * 4]; n++; } } return (this._dv = n ? s / n : 0); }
  // 工具这会儿打在什么上面：给声音选音色
  get tone() {
    if (this.air) return 'air'; const h = this.hit, c = this.pk.h.cabin; if (!h || this.task.sp === 'int') return 'flat'; if (this.task.sp === 'wheel' || h.g === 'wheel') return 'metal'; if (this.dirtAt() > 0.5) return 'mud'; const [, y, z] = h.p;
    return y > c.belt_z + 0.03 && y < c.roof_in_z + 0.01 && Math.abs(h.n[1]) < 0.9 && z < 1.1 - c.windshield[0][0] * 0.1 && z > -c.rear_y - 0.9 ? 'glass' : 'paint';
  }
  nearAt(c, R) { const { P, S, count } = this.probeOf(this.task), a = this.at; let s = 0, n = 0; for (let i = 0; i < count; i += 2) { if ((P[i * 3] - a.x) ** 2 + (P[i * 3 + 1] - a.y) ** 2 + (P[i * 3 + 2] - a.z) ** 2 < R) { s += S[i * 4 + c]; n++; } } return n ? s / n : 0; }
  pose(dt, on) {
    // 换了工序、手还没重新按下时，手里仍是原来那件，收完再换：否则下一件会半截闪出来
    const H = this.held || (this.held = {}), inT = this.task.sp === 'int', cam = this.v.camera, k = this.toolK, kit = this.kit, keep = H.op && !on && k > 0.02 && H.op.tool !== this.op.tool; if (!keep) { H.op = this.op; H.inT = inT; H.small = this.task.sp !== 'ext'; H.tight = inT && this.task.cam.id === 'wheel'; }
    const { op, small, tight } = H, m = op.tool && H.inT === inT && ((inT && kit.int[op.tool]) || kit.ext[op.tool]);
    for (const s of [kit.ext, kit.int]) for (const n in s) s[n].visible = s[n] === m && k > 0.02; this.v.hand = m && k > 0.02 ? m : null;
    { const a = this.v.act; if (on) { const p = this.at.clone().project(cam); a.set(p.x * 0.5 + 0.5, p.y * 0.5 + 0.5, 0.2, 0.5); } else a.w *= Math.exp(-dt * 3); }
    const hand = this.v.U.shared.uHand.value, gun = GUNS.has(op.tool); hand.set(this.at.x, this.at.y, this.at.z, m && !gun ? k * k : m && op.tool === 'foam' && this.down && !this.air ? k * k : 0); this.v.U.shared.uHandR.value = op.tool === 'foam' ? 0.29 : op.tool === 'vac' ? 0.055 : op.tool === 'brush' ? 0.065 : op.tool === 'pad' ? 0.062 : op.tool === 'cloth' ? 0.068 : op.tool === 'scraper' ? 0.06 : small ? 0.085 : op.tool === 'towel' ? 0.225 : 0.115;
    if (!m || k <= 0.02) { this.exit = null; return; } const born = on && k < 0.35, right = new Vector3().setFromMatrixColumn(cam.matrixWorld, 0), up = new Vector3().setFromMatrixColumn(cam.matrixWorld, 1);
    if (gun) {
      { const f = new Vector3().crossVectors(up, right); m.material.uniforms.uHose.value.copy(cam.position).addScaledVector(right, 0.34).addScaledVector(up, -0.52).addScaledVector(f, 0.05); }
      // 枪离镜头多远：落点忽远忽近时枪身平缓跟上，但不会跑到落点后面去
      const ray = this.at.clone().sub(cam.position), l = ray.length(); this.gd = k < 0.35 || !(this.gd > 0) ? l : Math.min(l, this.gd + (l - this.gd) * (1 - Math.exp(-dt / 0.14))); const at = cam.position.clone().addScaledVector(ray, this.gd / l);
      const fwd = new Vector3().crossVectors(up, right), sp = op.tool === 'spray', near = small ? 0.62 : 1, base = cam.position.clone().addScaledVector(fwd, (sp ? 0.75 : 1.0) * near).addScaledVector(right, 0.36 * near).addScaledVector(up, (sp ? -0.42 : -1.05) * near), gap = sp ? 0.26 : op.tool === 'foam' ? 0.72 : small ? 0.42 : 0.60, j = Math.sin(this.time * 71) * 0.0016 * (on && !sp ? 1 + 2.4 * this.pw : 0);
      // 枪身避开车体：从低处往高处找第一条不穿车的握持方向，再缓慢过渡
      if (!sp && ((this.lt = (this.lt || 0) - dt) <= 0 || k < 0.35)) {
        this.lt = 0.08; const near2 = m.material.uniforms.uNear.value, o = cam.position, H = m.material.uniforms.uHose.value, g = m.userData.pts || (m.userData.pts = gunPts(m, m.material.uniforms.uHs.value)), w = new Vector3(), M = new Matrix4(), hid = (v) => { w.copy(v).sub(o); const l = w.length(), h = this.castAll(o, w.divideScalar(l)); return !!h && l * (1 - near2) > h.t + 0.004; };
        const eye = o.clone().addScaledVector(right, 0.30 * near).addScaledVector(up, -0.16 * near), a = new Vector3(), b = new Vector3(), hv = new Vector3(); let best = 99, was = this.liftG, cost = (u, e, q0) => {
          b.copy(base).addScaledVector(up, u * near); if (e) b.lerp(eye, e); const d = b.sub(at).normalize(), Z = up.clone().addScaledVector(d, -up.dot(d)).normalize().applyAxisAngle(d, q0); M.makeBasis(new Vector3().crossVectors(d, Z), d, Z).setPosition(at.clone().addScaledVector(d, gap)); let n = 0; for (const q of g) { if (hid(a.copy(q).applyMatrix4(M))) n++; if (n >= best) return n; } for (const t of [0.18, 0.42, 0.68]) if (hid(hoseAt(hv, a, up, H, t, m.material.uniforms))) n++; return n; };
        const wr = this.rollG || 0, pick = (u, e, q = 0) => { const n = cost(u, e, q); if (n < best) { best = n; this.liftG = u; this.eyeG = e; this.rollG = q; } return best === 0; }; this.lu = ((this.lu || 0) + 1) % 6; if (!(this.lu && k >= 0.35 && this.eyeG === 0 && pick(was, 0, wr))) { best = 99; // 手不高过视线；泡沫壶碍事时把枪侧过来，都躲不开才往上让
          const fo = op.tool === 'foam'; [0, 0.2, 0.4, 0.6, 0.8].some((u) => pick(u, 0) || (fo && (pick(u, 0, 0.8) || pick(u, 0, 1.4)))) || pick(0.8, 0.5) || pick(0.8, 1) || (best > 2 && [1.2, 1.6, 2.2].some((u) => pick(u, 0))); }
      }
      // 喷低处时瓶底会碰地：手抬高、瓶身往自己这边放平，抬到刚好离地
      if (sp) { const d = new Vector3(), Z = new Vector3(), low = (u) => { d.copy(base).addScaledVector(UP, u).sub(at).normalize(); Z.copy(up).addScaledVector(d, -up.dot(d)).normalize(); return at.y + d.y * (gap + 0.074) - 0.25 * Z.y - 0.043 * Math.sqrt(Math.max(0, 1 - Z.y * Z.y)); }; let u = 0; while (u < 1.2 && low(u) < 0.03) u += 0.05; this.liftG = u; }
      this.lift = (this.lift || 0) + ((this.liftG || 0) - (this.lift || 0)) * (k < 0.35 ? 1 : 1 - Math.exp(-dt * 11)); if (sp) base.addScaledVector(UP, this.lift); else { base.addScaledVector(up, this.lift * near); this.eye = (this.eye || 0) + ((this.eyeG || 0) - (this.eye || 0)) * (k < 0.35 ? 1 : 1 - Math.exp(-dt * 11)); if (this.eye > 0.002) base.lerp(cam.position.clone().addScaledVector(right, 0.30 * near).addScaledVector(up, -0.16 * near), this.eye); } this.roll = (this.roll || 0) + ((op.tool === 'foam' ? this.rollG || 0 : 0) - (this.roll || 0)) * (k < 0.35 ? 1 : 1 - Math.exp(-dt * 9)); const off = base.clone().addScaledVector(up, -0.35 * near), dir = base.sub(at).normalize();
      this.tip.copy(at).addScaledVector(dir, gap + (sp ? this.stepBack(m, at, dir, up, gap, k, dt) : 0)).addScaledVector(up, j).lerp(off, Math.pow(1 - k, 1.4)); m.position.copy(this.tip); const Z = up.clone().addScaledVector(dir, -up.dot(dir)).normalize().applyAxisAngle(dir, this.roll); m.quaternion.setFromRotationMatrix(m.matrix.makeBasis(new Vector3().crossVectors(dir, Z), dir, Z)); if (sp) { m.material.uniforms.uTrg.value = this.tr; m.position.addScaledVector(dir, 0.007 * this.tr); m.rotateX(0.045 * this.tr); } return;
    }
    if (op.tool === 'towel') { drape(m, dt, { at: this.at, nrm: this.nrm, right, eye: cam.position, vel: this.vel, k, cast: (o, d, far) => this.castNear(o, d, far), wet: on }); this.handOff(m, k); return; }
    const fw = this.vel.clone(); fw.addScaledVector(this.nrm, -fw.dot(this.nrm)); this.fw = (this.fw || new Vector3(1, 0, 0)).lerp(fw.lengthSq() > 0.01 ? fw.normalize() : this.fw || fw, Math.min(1, dt * 7)); const y = tight ? this.nrm.clone().addScaledVector(cam.position.clone().sub(this.at).normalize(), 0.9).normalize() : this.nrm, z = this.fw.clone().addScaledVector(y, -this.fw.dot(y)); if (z.lengthSq() < 1e-4) z.copy(right).addScaledVector(y, -right.dot(y)); z.normalize(); const x = new Vector3().crossVectors(y, z);
    const w = Math.sin(this.time * 17) * 0.006 * Math.min(1, this.vel.length()); m.position.copy(this.at).addScaledVector(y, (small ? 0.004 : 0.007) + (1 - k) * (inT ? 0.02 : small ? 0.05 : 0.10)).addScaledVector(x, w * (small ? 0.4 : 1)); m.quaternion.setFromRotationMatrix(m.matrix.makeBasis(x, y, z)); m.scale.setScalar(op.tool === 'brush' ? (inT ? 1.25 : 1.05) : small ? (op.tool === 'vac' ? 1.15 : op.tool === 'cloth' ? 0.8 : 1) : 1.18);
    if (op.tool === 'mitt' || op.tool === 'brush' || op.tool === 'scraper' || op.tool === 'cloth' || op.tool === 'pad') { const bk = cam.position.clone().sub(this.at).addScaledVector(right, 0.9).addScaledVector(up, -1.2); bk.addScaledVector(y, -bk.dot(y)).normalize(); let b2;
      // 车里的面一起一伏：刷子和抹布只跟着倾、不跟着拧。上一帧的朝向随法线转过来，再慢慢靠向手臂那边，差得多才转快
      if (inT && this.by && !born) { b2 = this.bk.applyQuaternion(new Quaternion().setFromUnitVectors(this.by, y)); b2.addScaledVector(y, -b2.dot(y)).normalize(); const a = Math.atan2(new Vector3().crossVectors(b2, bk).dot(y), b2.dot(bk)); b2.applyAxisAngle(y, a * (1 - Math.exp(-dt * (1.2 + 5 * Math.max(0, Math.min(1, Math.abs(a) / 0.7 - 0.5)))))); this.bk = b2.clone(); }
      else { this.bk = (this.bk && !born ? this.bk : bk.clone()).lerp(bk, 1 - Math.exp(-dt * 5)); b2 = this.bk.clone().addScaledVector(y, -this.bk.dot(y)).normalize(); }
      this.by = inT ? y.clone() : null; m.quaternion.setFromRotationMatrix(m.matrix.makeBasis(new Vector3().crossVectors(y, b2), y, b2)); }
    if (op.tool === 'vac') { const d = Math.max(0.20, Math.min(0.5, cam.position.distanceTo(this.at) * 0.6)), h = Math.tan(cam.fov * Math.PI / 360) * d; m.material.uniforms.uHose.value.copy(cam.position).addScaledVector(new Vector3().crossVectors(up, right), d).addScaledVector(right, h * cam.aspect * 0.75 + 0.04).addScaledVector(up, -h - 0.10); }
    if (op.tool === 'vac') { const bk = cam.position.clone().sub(this.at).addScaledVector(right, 0.5); bk.addScaledVector(y, -bk.dot(y)).normalize(); const X = new Vector3().crossVectors(y, bk.multiplyScalar(-1)); m.quaternion.setFromRotationMatrix(m.matrix.makeBasis(X, y, bk)); }
    if (inT && !tight) m.scale.multiplyScalar(Math.max(0.24, Math.min(1, Math.pow(cam.position.distanceTo(this.at) / 0.52, 1.35)))); if (tight) m.scale.multiplyScalar((op.tool === 'cloth' ? 0.62 : op.tool === 'vac' ? 0.72 : 0.60) * Math.max(0.6, Math.min(1, cam.position.distanceTo(this.at) / 0.72)));
    // 吸尘器连着管子，收起时顺着管子抽走、伸出来，看着的大小不变；别的工具由手带着抽走
    if (op.tool !== 'vac') this.handOff(m, k); else if (inT && k < 0.995) { m.position.lerp(m.material.uniforms.uHose.value, Math.pow(1 - k, 1.25)); m.scale.multiplyScalar(Math.max(0.3, Math.min(1, cam.position.distanceTo(m.position) / cam.position.distanceTo(this.at)))); }
    // 姿态滤波模拟手腕惯性，避免软包起伏让长柄逐帧乱跳
    if (!this.wrist || born || this.wristTool !== op.tool) { this.wrist = m.quaternion.clone(); this.wristTool = op.tool; } else m.quaternion.copy(this.wrist.slerp(m.quaternion, 1 - Math.exp(-dt * (op.tool === 'vac' ? 6 : 12))));
    m.material.uniforms.uSway.value.lerp(new Vector3(0, 0, -Math.min(1.2, this.vel.length()) * 0.5), Math.min(1, dt * 9)); {
      // 轮毂刷点在辐条空隙里：手柄转向玩家，刷头真的伸到辐条后面去
      let ins = 0; if (this.task.sp === 'wheel' && op.tool === 'brush') { const c = this.pk.h.wheels[this.task.cam.wi].c, q = this.pk.h.wheels[this.task.cam.wi], deep = (this.face || (this.face = {}))[this.key + this.task.bit] ?? (this.face[this.key + this.task.bit] = this.rimFace(q)); this.spd = (this.spd || 0) + (this.vel.length() - (this.spd || 0)) * Math.min(1, dt * 9); /* 横着划过辐条时贴着轮面走，慢下来才往里探；松手先退出来 */ const g = Math.max(0, Math.min(1, (deep - Math.abs(this.at.x)) / 0.05 - 0.4)) * Math.max(0, Math.min(1, (0.60 - this.spd) / 0.30)) * Math.max(0, Math.min(1, (k - 0.5) / 0.4)); this.ins = (this.ins || 0) + (g - (this.ins || 0)) * Math.min(1, dt * (g < (this.ins || 0) ? 26 : 9)); ins = Math.hypot(this.at.y - c[1], this.at.z - c[2]) < q.r * 0.8 ? this.ins : 0; }
      if (ins > 0.01) { const h = new Vector3(0, 0.50, 0.866).applyQuaternion(m.quaternion), t = cam.position.clone().sub(this.at).normalize().addScaledVector(right, 0.30).addScaledVector(up, -0.50).normalize(), r = new Quaternion().setFromUnitVectors(h, t); m.quaternion.premultiply(new Quaternion().slerp(r, ins)); m.scale.multiplyScalar(1 - 0.22 * ins); m.position.addScaledVector(t, 0.012 * ins); }
      if (!inT && m.userData.spine) this.offFloor(m, y, right, dt, born); if (inT && !tight && op.tool !== 'cloth') this.swing(m, y, right, up, op.tool !== 'brush', dt, born);
      m.material.uniforms.uNear.value = (inT ? NEAR : NEARX) * (1 - ins); this.clear(m, (inT ? NEAR : NEARX) * (1 - ins), dt, 1 - ins);
    }
  }
  // ---- 镜头：轨道位姿 + 跟手的小角度偏转
  camera(dt) {
    // 车身高的车：手指往上，镜头跟着抬高仰起；往下则蹲低
    const C = this.v.camera, big = this.mud, ext = this.task.sp === 'ext', still = this.task.sp === 'wheel'; let goH = 0;
    // 屏幕换了宽窄（Feed 和详情页不一样高，折叠屏展开）：轮子的机位跟着重算
    if (this.asp !== C.aspect) { if (this.asp && still) this.rail.go(arc(this.rail.cur, this.camOf(this.task), 0).slice(1), { vmax: 4, wmax: 60, min: 0.4 }); this.asp = C.aspect; } const o = this.rail.update(dt);
    // 洗轮子时镜头钉住，不跟手、不张望：整只轮子已经在画面里，一转就有一边出了屏幕，手底下的地方也跟着跑
    if (still) this.ry = this.rp = this.goY = this.goP = 0;
    else if (this.down && this.ptr && !this.rail.moving) { const f = (x) => Math.sign(x) * Math.max(0, Math.abs(x) - 0.25) / 0.75; this.goY = this.roamY() - f(this.ptr[0]) * (big ? 8 : 6.5); this.goP = f(this.ptr[1]) * (big ? 9 : 5); if (big && ext) goH = f(this.ptr[1]) * 0.34;
      // 手指已经压到车外：镜头停住，再转车身就从指下溜走了
      if (this.out && this.task.sp !== 'int') { this.goY = this.offY; this.goP = this.offP; goH = this.offH; } } else { this.goY = this.roamY(); this.goP = (this.rp || 0) * 1; }
    const k = 1 - Math.exp(-dt * 1.5); this.offY += (this.goY - this.offY) * k; this.offP += (this.goP - this.offP) * k; if (this.rail.moving) { this.ry = (this.ry || 0) * Math.exp(-dt * 3); this.rp = (this.rp || 0) * Math.exp(-dt * 3); }
    this.offH += (goH - this.offH) * k; /* 镜头那点呼吸摆动；画面吃紧的机器上慢慢收掉，停住时能省下不少 */ const br = this.sway = (this.sway ?? 1) + ((this.v.level >= this.v.L30 - 1 ? 0 : 1) - (this.sway ?? 1)) * Math.min(1, dt * 0.8), D = Math.PI / 180, p = v3(o.p), t = v3(o.t); p.y = Math.min(Math.max(o.p[1], 3.05), p.y + this.offH); t.sub(p); const r = new Vector3().crossVectors(t, UP).normalize(); t.applyAxisAngle(UP, this.offY * D + Math.sin(this.time * 0.31) * 0.0022 * br).applyAxisAngle(r, this.offP * D + Math.sin(this.time * 0.43) * 0.0018 * br); p.y = Math.max(0.12, p.y + Math.sin(this.time * 0.37) * 0.0015 * br); C.position.copy(p); C.lookAt(t.add(p)); if (Math.abs(C.fov - o.fov) > 0.01) { C.fov = o.fov; C.updateProjectionMatrix(); } C.updateMatrixWorld();
  }
  roamY() { return this.ry || 0; }
  // 松手后手往自己右下方抽走，把东西带出画面，不在原地飘着再凭空消失；按下时原路伸回来。看着的大小不变，一路留在车身和地面前头
  handOff(m, k) {
    const u = Math.pow(1 - k, 1.7), cam = this.v.camera, o = cam.position; if (u < 0.002) { this.exit = null; return; }
    if (!this.exit) {
      const D = this.at.distanceTo(o), a = this.at.clone().project(cam), X = 0.7, Y = -1.8; let z = D * 0.75;
      for (const s of [0.3, 0.55, 0.8]) { const d = this.rayDir(a.x + (X - a.x) * s, a.y + (Y - a.y) * s), h = this.castAll(o, d), t = Math.min(h ? h.t : 99, d.y < 0 && this.task.sp !== 'int' ? -o.y / d.y : 99); z = Math.min(z, D + (t * 0.86 - D) / s); }
      this.exit = o.clone().addScaledVector(this.rayDir(X, Y), Math.max(0.3 * D, z)).applyMatrix4(cam.matrixWorldInverse);
    }
    const l = m.position.distanceTo(o); m.position.lerp(this.exit.clone().applyMatrix4(cam.matrixWorld), u); m.scale.multiplyScalar(Math.max(0.3, Math.min(1, m.position.distanceTo(o) / l)));
  }
  // 喷壶对着轮胎后头（轮拱、胎面）喷时，瓶子不跟着落点钻进去：顺着手的方向往回退，退到瓶身整个露在外面
  stepBack(m, at, dir, up, gap, k, dt) {
    if ((this.bt = (this.bt || 0) - dt) <= 0 || k < 0.35) {
      this.bt = 0.07; const o = this.v.camera.position, P = m.userData.body || (m.userData.body = outline(m).map((q) => new Vector3(...q))), w = new Vector3(), Z = up.clone().addScaledVector(dir, -up.dot(dir)).normalize(), M = new Matrix4().makeBasis(new Vector3().crossVectors(dir, Z), dir, Z), top = Math.max(0, at.distanceTo(o) - gap - 0.60);
      const hid = (e) => { M.setPosition(w.copy(at).addScaledVector(dir, gap + e)); return P.some((q) => { w.copy(q).applyMatrix4(M).sub(o); const l = w.length(), h = this.castAll(o, w.divideScalar(l)); return !!h && l > h.t - 0.012; }); };
      let e = 0; while (e < top && hid(e)) e = Math.min(top, e + 0.07); this.backG = e;
    }
    const b = this.backK || 0; return (this.backK = b + (this.backG - b) * (k < 0.35 ? 1 : 1 - Math.exp(-dt * (this.backG > b ? 22 : 7))));
  }
  // 硬柄不碰地：柄先绕着落点的法线往右手边转开，毛面仍旧贴着轮子；刷头本身还低，就整把抬一点
  offFloor(m, n, right, dt, born) {
    const S = m.userData.spine, s = m.scale.x, p = m.position, FL = 0.022 + 0.0165 * s, V = S.map((q) => new Vector3(...q).multiplyScalar(s).applyQuaternion(m.quaternion)), v = new Vector3(), t = V[V.length - 1], c = v.crossVectors(n, t).clone(), side = t.dot(right) > -0.3 * t.length() ? 1 : -1, sg = c.dot(right) * side + c.y > 0 ? 1 : -1;
    const ok = (a) => V.every((q) => p.y + v.copy(q).applyAxisAngle(n, a * sg).y >= FL); let a = 0; if (!ok(0)) { while (a < 2 && !ok(a)) a += 0.15; let b = a - 0.15; for (let i = 0; i < 5; i++) { const h = (a + b) / 2; if (ok(h)) a = h; else b = h; } }
    a *= sg; this.sw = born || this.sw === undefined ? a : this.sw + (a - this.sw) * (1 - Math.exp(-dt * (Math.abs(a) > Math.abs(this.sw) ? 22 : 7))); if (Math.abs(this.sw) > 1e-3) m.quaternion.premultiply(new Quaternion().setFromAxisAngle(n, this.sw));
    let low = 9; for (const q of outline(m)) { v.set(...q); const sh = v.y > 0.045; if (!sh && v.y < 0.026) continue; /* 毛是软的，碰地自己会倒 */ low = Math.min(low, v.multiplyScalar(s).applyQuaternion(m.quaternion).y + p.y - (sh ? FL : 0.012)); } if (low < 0) p.y -= low;
  }
  // 窄缝里（座椅和扶手箱之间）：柄先绕着落点转到不碰零件的方向，还不行就竖起来朝着自己。整把往外抬的那一步只管剩下的一点
  swing(m, n, right, up, stand, dt, born) {
    const o = this.v.camera.position, s = m.scale.x, A = m.userData.arm || (m.userData.arm = outline(m).map((q) => new Vector3(...q)).sort((a, b) => b.lengthSq() - a.lengthSq()).slice(0, 9)), w = new Vector3(), Y = new Quaternion(), R = new Quaternion(), I = new Quaternion(), T = this.dodge || (this.dodge = { a: 0, u: 0, ga: 0, gu: 0, va: 0, vu: 0, t: 0, z: 0 });
    const rot = (a, u, q) => { q.copy(m.quaternion).premultiply(Y.setFromAxisAngle(n, a)); if (u > 0) { const h = w.copy(A[0]).applyQuaternion(q).normalize().clone(), t = o.clone().sub(this.at).normalize().addScaledVector(right, 0.25).addScaledVector(up, -0.30).normalize(); q.premultiply(Y.setFromUnitVectors(h, t).slerp(I, 1 - u)); } return q; };
    const V = m === this.kit.int.vac && m.material.uniforms, a0 = new Vector3(), q0 = new Vector3(), HT = V ? [0.08, 0.17, 0.28] : [];
    const need = (a, u, cap) => {
      rot(a, u, R); let e = 0; const deep = () => { w.sub(o); const l = w.length(), h = this.castAll(o, w.divideScalar(l)); if (h && h.t < l * (1 - NEAR * 0.7)) e = Math.max(e, l * (1 - NEAR * 0.5) - h.t); return e >= cap; };
      for (const q of A) { w.copy(q).multiplyScalar(s).applyQuaternion(R).add(m.position); if (deep()) return e; }
      if (V) { a0.copy(V.uHs.value).multiplyScalar(s).applyQuaternion(R).add(m.position); q0.copy(V.uHd.value).applyQuaternion(R).normalize(); for (const t of HT) { hoseAt(w, a0, q0, V.uHose.value, t, V); if (deep()) return e; } }
      return e;
    };
    if ((T.t -= dt) <= 0 || born) {
      T.t = 0.09; const free = 0.045, was = born ? 9 : need(T.ga, T.gu, 9), held = !born && was <= free, off = T.ga || T.gu;
      // 现在的角度还碰不到东西就先不动；正着拿的位置空出来一会儿了再转回去，免得手一晃柄就来回甩
      T.z = held && off && need(0, 0, free) < free ? T.z + 0.09 : 0;
      if (!held || T.z > 0.3) {
        let b = 9, B = [0, 0]; const far = (a) => (born ? 0 : Math.abs(a - T.ga)) + 0.4 * Math.abs(a), pick = (a, u) => { const p = 0.012 * far(a) + 0.02 * u, e = need(a, u, b - p) + p; if (e < b) { b = e; B = [a, u]; } return e - p < free; };
        if (!((T.z > 0.3 && pick(0, 0)) || [0, 0.6, -0.6, 1.2, -1.2, 1.9, -1.9].sort((a, b) => far(a) - far(b)).some((a) => pick(a, 0)) || !stand)) [0.5, 1].some((u) => pick(0, u)); [T.ga, T.gu] = B; T.z = 0;
      }
    }
    // 手腕转过去有个起停，最快每秒一圈左右
    if (born) { T.a = T.ga; T.u = T.gu; T.va = T.vu = 0; } else for (let d = Math.min(dt, 0.1), h; d > 1e-4; d -= h) { h = Math.min(d, 1 / 60); T.va = Math.max(-6, Math.min(6, T.va + ((T.ga - T.a) * 169 - T.va * 26) * h)); T.vu = Math.max(-4, Math.min(4, T.vu + ((T.gu - T.u) * 169 - T.vu * 26) * h)); T.a += T.va * h; T.u = Math.max(0, Math.min(1, T.u + T.vu * h)); }
    if (Math.abs(T.a) > 2e-3 || T.u > 2e-3) m.quaternion.copy(rot(T.a, T.u, new Quaternion()));
    // 落点跳到另一个面上时，斜着拿的柄也不能一下甩过去：整把转动从零加速，封顶每秒一圈
    const q = m.quaternion, d = born || !T.q || this.time - T.at > 0.15 ? 0 : T.q.angleTo(q); T.w = Math.min(6.2, (T.w || 0) + 45 * dt); if (d > T.w * dt) q.copy(T.q.slerp(q, T.w * dt / d)); else T.w = d / Math.max(dt, 1e-3); (T.q || (T.q = new Quaternion())).copy(q); T.at = this.time;
  }
  // 软硬工具都不许插进零件：从镜头看，工具轮廓前面若有东西挡着，就整体朝镜头抬到它前面
  // 辐条正面离车身中线的距离：朝轮心一圈打几根射线取中位数
  rimFace(q) { const A = [], s = Math.sign(q.c[0]); for (let i = 0; i < 36; i++) { const a = i / 36 * 6.2832, r = q.r * 0.52, h = this.castAll(new Vector3(q.c[0] + s * 0.6, q.c[1] + Math.cos(a) * r, q.c[2] + Math.sin(a) * r), new Vector3(-s, 0, 0)); if (h) A.push(Math.abs(h.p[0])); } A.sort((a, b) => b - a); return A.length ? A[Math.floor(A.length * 0.2)] : 1; }
  clear(m, near, dt, amt = 1) {
    const o = this.v.camera.position, c = o.clone().sub(m.position).normalize(), w = new Vector3(), dist = o.distanceTo(m.position); m.updateMatrix(); let need = 0; for (const q of outline(m)) { w.set(...q).applyMatrix4(m.matrix); const d = w.sub(o), l = d.length(), h = this.castAll(o, d.divideScalar(l)); if (h && h.t < l * (1 - near * 0.7)) need = Math.max(need, l * (1 - near * 0.5) - h.t); } need = Math.min(need, this.task.sp === 'int' ? (m === this.kit.int.scraper ? 0.5 : 0.15) : dist * 0.62) * amt;
    this.lf = this.lf || 0; this.lf += (need - this.lf) * (need > this.lf ? 1 - Math.exp(-dt * 30) : 1 - Math.exp(-dt * 7)); const up = this.lf + (need > this.lf ? (need - this.lf) * 0.7 : 0); m.scale.multiplyScalar(1 - 0.92 * up / Math.max(0.3, dist)); m.position.addScaledVector(c, up);
  }
  // 在空处拖动：原地小幅张望
  look(dx, dy) { this.ry = Math.max(-13, Math.min(13, (this.ry || 0) + dx * 38)); this.rp = Math.max(-9, Math.min(9, (this.rp || 0) + dy * 34)); }
  // 站位。轮子要整只装进画面、两边各留一指宽：视点对着轮心，屏幕越窄站得越远
  camOf(t) {
    const { p, t: a, fov, wi } = t.cam; if (t.sp !== 'wheel') return { p, t: a, fov };
    const q = this.pk.h.wheels[wi], C = new PerspectiveCamera(fov, this.v.camera.aspect, 0.1, 20), at = v3(a), dir = v3(p).sub(at), v = new Vector3(), near = dir.length(), h = Math.tan(fov * Math.PI / 360) * C.aspect; let d = near; dir.divideScalar(d);
    for (let n = 0; n < 4; n++) {
      C.position.copy(at).addScaledVector(dir, d); C.lookAt(at); C.updateMatrixWorld(); let l = 9, r = -9; for (let i = 0; i < 24; i++) { const e = i / 12 * Math.PI; v.set(q.c[0] + Math.sign(q.c[0]) * q.w / 2, q.c[1] + Math.cos(e) * q.r, q.c[2] + Math.sin(e) * q.r).project(C); l = Math.min(l, v.x); r = Math.max(r, v.x); }
      at.addScaledVector(v.setFromMatrixColumn(C.matrixWorld, 0), (l + r) / 2 * d * h); d = Math.max(near, d * (r - l) / 2 / 0.87);
    }
    return { p: at.clone().addScaledVector(dir, d).toArray(), t: at.toArray(), fov };
  }
  // ---- 内饰
  attachInterior(it) { for (const _ of this.moveIn(it)); this.resetInterior(); }
  // 搬进来，还没弄脏
  *moveIn(it) {
    const U = it.toolU, S = this.v.scene, gr = this.pk.cfg.grime, K = {}; let ok = false;
    try { for (const [k, f] of [gr === 'mud' ? ['scraper', makeScraper] : ['vac', makeVac], ['brush', makeBrush], ['cloth', (u) => makeCloth(u, [0.115, 0.19, 0.285])]]) { K[k] = f(U); K[k].material.uniforms.uNear.value = NEAR; yield; } ok = true; } finally { if (!ok) { /* 搬到一半不搬了 */ for (const k in K) { K[k].geometry.dispose(); K[k].material.dispose(); } it.dispose(); } }
    this.interior = it; this.kit.int = K; for (const k in K) this.addTool(K[k]);
    this.crumbs = new Debris(U, 'crumb', 960, 0.55); this.inLeaves = new Debris(U, gr === 'mud' ? 'clod' : gr === 'oil' ? 'chip' : 'butt', 90, 0.6); S.add(this.crumbs.mesh, this.inLeaves.mesh); this.crumbs.mesh.visible = this.inLeaves.mesh.visible = false; if (!this.stInt) { this.stInt = it.stations; this.buildTasks(); } it.show(false); yield;
  }
  // book：各款车的车内机位表。有了它，车内还没到，任务表也已经是全的
  dropInterior() { const it = this.interior; this.stInt = this.book ? this.book(this.key) : null; if (!it) return; for (const k in this.kit.int) { const m = this.kit.int[k]; m.removeFromParent(); m.geometry.dispose(); m.material.dispose(); } this.kit.int = {}; this.fall = this.wish = null; this.crumbs.dispose(); this.inLeaves.dispose(); this.crumbs = this.inLeaves = null; it.dispose(); this.interior = null; }
  *litter() {
    const rnd = this.luck(2), rn = () => rnd() - 0.5, it = this.interior, { P, N, G, M, count } = it.probe, RAYS = [[0, 1, 0], [0.6, 0.8, 0], [-0.6, 0.8, 0], [0, 0.8, 0.6], [0, 0.8, -0.6], [0.9, 0.43, 0]], Bs = [it.bvh.cabin, it.bvh.bay].filter(Boolean), top = this.pk.h.cabin.floor_z + 0.66;
    // 碎屑用几根短射线估环境遮蔽，暗处的才不会发亮
    const lit = (p, c) => { let a = 0.10; for (const d of RAYS) { let q = 1; for (const B of Bs) { const h = B.cast([p[0], p[1] + 0.012, p[2]], d, 0.6); if (h) q = Math.min(q, (h.t / 0.6) ** 2); } a += 0.9 / RAYS.length * q; } return c.map((v) => v * a); };
    // 每辆车掉的东西不一样：烟灰与烟头 / 泥块 / 薯片与零食渣
    const gr = this.pk.cfg.grime, few = 0.6, [nc, nb] = (gr === 'mud' ? [230, 60] : gr === 'oil' ? [940, 88] : [380, 26]).map((v) => Math.round(v * few)), pal = gr === 'mud' ? [[0.17, 0.11, 0.066], [0.11, 0.07, 0.042], [0.25, 0.18, 0.115]] : gr === 'oil' ? [[0.62, 0.33, 0.075], [0.72, 0.50, 0.20], [0.40, 0.16, 0.04]] : [[0.44, 0.43, 0.41], [0.20, 0.195, 0.19], [0.60, 0.59, 0.57]], big = gr === 'mud' ? [0.014, 0.036] : gr === 'oil' ? [0.024, 0.016] : [0.024, 0.008];
    this.crumbs.clear(); this.inLeaves.clear(); let n = 0, l = 0, got = 0; const put = (D, p, nn, s, c, k, z) => { D.add(p, nn, s, lit(p, c), rnd() * 6.28); const d = D.items[D.items.length - 1]; d.M = M[k] & bits[z]; d.Z = z; d.k = k; };
    // 零食渣与烟灰成堆出现：先撒几个中心，再往附近落
    // 只落在够得着的地方，而且在车厢里就得由车厢的站位收走：隔着风挡从前备箱看得见仪表台顶，不算够得着
    const bits = [7, 8].map((st) => this.tasks.reduce((m, t) => (t.st === st && t.ph === 1 ? m | (1 << t.bit) : m), 0)), zone = (p) => { let z = -1, b = 0.05; ['cabin', 'bay', 'trunk'].forEach((g, i) => { const B = it.bvh[g], h = B && B.cast([p[0], p[1] + 0.03, p[2]], [0, -1, 0], b); if (h) { b = h.t; z = i ? 1 : 0; p[1] = h.p[1] + 0.002; } }); return z; };
    const C = []; for (let t = 0; t < 60000 && (n < nc || l < nb); t++) { const k = Math.floor(rnd() * count), y = P[k * 3 + 1]; if (N[k * 3 + 1] < 0.72 || y > top || (G[k] !== 1 && G[k] !== 4) || !(M[k] & (bits[0] | bits[1]))) continue; const p = [P[k * 3] + rn() * 0.03, y + 0.002, P[k * 3 + 2] + rn() * 0.03], z = zone(p); if (++got % 40 === 0) yield; if (z < 0 || !(M[k] & bits[z])) continue; if (it.probe.mudy && !it.probe.mudy[k] && rnd() < 0.94) continue; if (C.length < 16) C.push(p); const d = Math.min(...C.map((q) => Math.hypot(p[0] - q[0], p[2] - q[2]))); if (gr !== 'mud' && rnd() > Math.exp(-d * 7) + 0.12) continue; const nn = [N[k * 3], N[k * 3 + 1], N[k * 3 + 2]], c = rnd(); if (l < nb && rnd() < 0.2) { put(this.inLeaves, p, nn, big[0] + rnd() ** 2 * big[1], gr === 'ash' ? [0.62, 0.62, 0.62] : pal[c < 0.6 ? 0 : 1], k, z); l++; } else if (n < nc) { put(this.crumbs, p, nn, (gr === 'oil' ? 0.0042 : 0.0030) + rnd() ** 3 * (gr === 'ash' ? 0.006 : 0.013), pal[c < 0.5 ? 0 : c < 0.8 ? 1 : 2], k, z); n++; } }
  }
  showInterior(v) { const it = this.interior; if (!it) return; it.show(v); if (!v) this.crumbs.mesh.visible = this.inLeaves.mesh.visible = false; else this.crumbs.dirty = this.inLeaves.dirty = true; }
}
export { arc, azOf };
