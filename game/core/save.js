import { SLOT } from './cars.js';
import { PLAN } from './session.js';

// 云存档：每个玩家一份，12 台车各记各的。
// { v, car, cars 手上（或该轮到）的那台, nu 刚点了重新洗、头一处还没洗完, fu 上回选的洗法, got 洗过的, rk 各台评级, tr 各台洗过的最讲究的洗法, lot 没洗完的：编号 → 记录 }
// 一条记录：task 第几处，oi 那处的第几道，pl 洗法，q 成绩 [分 × 100, 几笔]，sd 脏在哪儿，mp 车里洗成什么样，w 整辆洗到千分之几，op 停在哪道工序
export const VER = 10;
// 展柜共 3 款 × 4 色：编号 = 车型 × 4 + 车漆
export const code = (key, n) => SLOT.indexOf(key) * 4 + (n & 3);
// 接下来怎么洗这台：有记录就从那儿接着，没有就从头
export const jobOf = (key, cars, r) => (r ? { key, cars, task: r.task, oi: r.oi, op: r.op, pl: r.pl, q: r.q ? [r.q[0] / 100, r.q[1]] : null, sd: r.sd, mp: r.mp, rec: r } : { key, cars, task: 0, oi: 0 });
// 打开这份档，手上是哪台、从哪儿开始
export const turn = (o) => ({ ...jobOf(o.car, o.cars, o.nu ? null : o.lot[code(o.car, o.cars)]), anew: !!o.nu });

const int = (v) => Number.isInteger(v) && v >= 0;
// 第 9 版的站位表：车外各有几处，整辆大约各有几处（更旧的档没记洗到几成，按这个估）
const EXT = [24, 40, 64], ABOUT = [40, 70, 144];
// v2 到 v8 只记手上那一台。没有 pl 的更旧，只分快洗（车外 24 处）和精洗（64 处），v7 之前一律按 64 处编号，都先换算到第 9 版的站位表：
// 精洗接到至尊洗，从车内头一遍开始，已经净了的地方到了会自己跳过；快洗接到普通洗
const carry = (a) => {
  const o = { task: a.task, oi: 0, pl: 0, q: a.q }, k = a.task;
  if (a.v >= 8 && a.pl >= 0 && a.pl < 3) { o.pl = a.pl; if (a.oi > 0 && k >= EXT[o.pl]) o.oi = a.oi; }
  else if (a.md === 1 || a.v < 7 && (a.md === 3 || a.md === undefined && k >= 64)) { o.pl = PLAN.FULL; o.task = Math.min(k, 64); }
  else if (a.v < 7) o.task = a.md === 2 || a.o === 1 || k >= 64 ? 24 : k < 12 ? Math.floor(k / 3) : k < 16 ? k - 8 : 8 + Math.floor((k - 16) / 3);
  else if (k >= 24) { o.task = 24 + Math.min(k - 24, 7); o.oi = a.oi > 0 ? 1 : 0; }
  if (a.v >= 8) { o.sd = a.sd; o.mp = a.mp; } o.w = o.task / ABOUT[o.pl] * 1000; return o;
};
// 第 9 版到现在：三种洗法的车外工序统一了站位，至尊洗的车内从四遍并成三遍（收拾和吸尘同一趟），多了轮胎抹油。
// 车外按道换算（冲、轮、沫、擦、冲净、擦干各停几处），洗到这一道的几成就接到几成
const WAS = [[4, 4, 4, 4, 4, 4], [4, 4, 4, 12, 4, 12], [12, 4, 12, 12, 12, 12]], NOW = [4, 4, 4, 6, 4, 6], IN = [28, 28, 32];
// 至尊洗在车厢、箱子里从前各停几处，现在各停几处
const CAB = { sedan: [17, 12, 4, 3], suv: [18, 12, 5, 3], sport: [13, 11, 3, 3] };
const shift = (r, key) => {
  let k = r.task, b = 0; for (let i = 0; i < 6; i++) { const n = WAS[r.pl][i]; if (k < n) return { ...r, task: Math.max(1, b + Math.floor(k * NOW[i] / n)) }; k -= n; b += NOW[i]; }
  if (r.pl !== PLAN.FULL) return { ...r, task: IN[r.pl] + k };
  const [a0, a1, b0, b1] = CAB[key], bay = k >= a0 * 4, n = bay ? b0 : a0, m = bay ? b1 : a1, q = Math.min(4 * n - 1, bay ? k - a0 * 4 : k), leg = Math.floor(q / n), j = Math.floor((q % n) * m / n), base = 32 + (bay ? a1 * 3 : 0);
  // 只收拾过的那一遍接不到半道上：东西是都拿走了，灰得从头吸
  return { ...r, task: base + (leg === 0 ? 0 : m * (leg - 1) + j), oi: leg === 1 ? 1 : 0 };
};
// 一条条验过才收，坏了一条不连累别的
const sane = (r) => (r && int(r.task) && r.task > 0 && int(r.pl) && r.pl < 3 ? {
  task: r.task, oi: int(r.oi) ? r.oi : 0, pl: r.pl, q: Array.isArray(r.q) && r.q[0] >= 0 && r.q[1] > 0 ? [r.q[0], r.q[1]] : undefined, sd: Number.isInteger(r.sd) ? r.sd : undefined, mp: typeof r.mp === 'string' ? r.mp : undefined,
  w: Math.max(1, Math.min(999, Math.round(r.w) || 1)), op: typeof r.op === 'string' ? r.op : undefined } : null);
// 读到的档统一成上面的样子；认不出来答 null
export function unpack(a) {
  if (!a || !(a.v >= 2 && a.v <= VER) || !SLOT.includes(a.car) || !int(a.cars) || a.v < 9 && !int(a.task)) return null; const lot = {}, L = a.v < 9 ? { [code(a.car, a.cars)]: carry(a) } : a.lot || {}, fu = a.v < 9 && a.pl === undefined ? (a.fu === 1 ? PLAN.FULL : 0) : a.fu;
  for (let c = 0; c < SLOT.length * 4; c++) { const r = sane(L[c]); if (r) lot[c] = a.v < 10 ? shift(r, SLOT[c >> 2]) : r; }
  return { v: VER, car: a.car, cars: a.cars, nu: a.nu ? 1 : 0, fu: int(fu) && fu < 3 ? fu : 0, got: (Array.isArray(a.got) ? a.got : []).filter((c) => int(c) && c < SLOT.length * 4), rk: Array.from({ length: SLOT.length * 4 }, (_, i) => { const r = Array.isArray(a.rk) ? a.rk[i] : -1; return int(r) && r < 3 ? r : -1; }), tr: Array.from({ length: SLOT.length * 4 }, (_, i) => { const r = Array.isArray(a.tr) ? a.tr[i] : -1; return int(r) && r < 3 ? r : -1; }), lot };
}
