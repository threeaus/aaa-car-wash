import { unpack } from '../../game/core/save.js';
import { able } from './platform.js';

// 存档：本机一份完整的，登录后云端再一份。云端单条不超过 1024 字节，所以拆开放：
//   aaa_carwash_h     总的：手上哪台、洗过哪些、评级、各台车最后动过的时间
//   aaa_carwash_c0…   每台车一条没洗完的记录
//   aaa_carwash_m0_0… 车里洗成什么样的格子图有几千个字，切成几片
// aaa_carwash 是 1.0.0 留下的，只读不改
const N = 12, OLD = 'aaa_carwash', LOCAL = OLD + '_10', HEAD = OLD + '_h', CAR = OLD + '_c', MAP = OLD + '_m', CUT = 1000, PIECES = 6;
const parse = (s) => { try { return JSON.parse(s || 'null'); } catch (e) { return null; } }, ints = (a) => Array.from({ length: N }, (_, i) => (a && a[i] > 0 ? a[i] : 0)), wait = (ms) => new Promise((r) => setTimeout(r, ms));
// 换算到眼下的格式，补上时间：t 整份最后一次写，ct 各台车最后一次动
const open = (a) => { const o = unpack(a); if (!o) return null; o.t = a.t > 0 ? a.t : 0; o.ct = a.ct ? ints(a.ct) : ints().map((_, c) => (o.lot[c] ? o.t : 0)); return o; };
// 手上是哪台，跟较新的那份走；每台车洗到哪，各看各的时间；洗过的取并集，评级取最高
export function merge(a, b) {
  if (!a || !b) return a || b; const n = b.t > a.t ? b : a, o = n === a ? b : a, lot = {}, ct = [], best = (k, f) => n[k].map((v, i) => { const L = [v, o[k][i]].filter((r) => r >= 0); return L.length ? f(...L) : -1; });
  for (let c = 0; c < N; c++) { const x = n.ct[c], y = o.ct[c], p = n.lot[c], q = o.lot[c], r = y > x || y === x && q && (!p || q.mp && !p.mp) ? q : p; ct[c] = Math.max(x, y); if (r) lot[c] = r; }
  return { ...n, lot, ct, got: [...new Set([...n.got, ...o.got])], rk: best('rk', Math.min), tr: best('tr', Math.max) };
}
export function split(a) {
  const { lot, ...h } = a, out = { [HEAD]: JSON.stringify(h) };
  for (const c in lot) { const { mp, ...r } = lot[c], n = mp ? Math.ceil(mp.length / CUT) : 0; r.at = a.ct[c]; if (n && n <= PIECES) { r.ml = mp.length; for (let i = 0; i < n; i++) out[`${MAP}${c}_${i}`] = mp.slice(i * CUT, (i + 1) * CUT); } out[CAR + c] = JSON.stringify(r); }
  return out;
}
export function join(o) {
  const h = parse(o[HEAD]), old = open(parse(o[OLD])); if (!h) return old; const lot = {}, ct = ints(h.ct);
  // 时间和总的那条对不上，就是洗完后留下的旧记录
  for (let c = 0; c < N; c++) { const r = parse(o[CAR + c]); if (!r || !ct[c] || r.at !== ct[c]) continue; if (r.ml) { let s = ''; for (let i = 0, q; s.length < r.ml && (q = o[`${MAP}${c}_${i}`]); i++) s += q; if (s.length === r.ml) r.mp = s; } lot[c] = r; }
  return merge(open({ ...h, lot }), old);
}
const local = { get() { try { return merge(open(parse(localStorage.getItem(LOCAL))), open(parse(localStorage.getItem(OLD)))); } catch (e) { return null; } }, set(s) { try { localStorage.setItem(LOCAL, s); return true; } catch (e) { return false; } } };

export class Store {
  // idle：人还没动手洗；late(a, anew)：云端那份来晚了。anew 为真就按它重新站位，否则只把洗过的、评级这些并进来
  constructor(idle, late) { this.idle = idle; this.late = late; this.ok = this.off = this.fail = false; this.sent = {}; this.at = this.hold = this.tries = 0; this.first = this.cur = null; this.mark = []; this.timer = null; }
  keep(a) { this.cur = a; if (a) for (let c = 0; c < N; c++) this.mark[c] = JSON.stringify(a.lot[c]); return a; }
  async pull() { const t = await able('getCloudStorage'); if (!t) throw new Error('unsupported'); const o = (await t.getCloudStorage()) || {}; this.ok = true; this.sent = { ...o }; return join(o); }
  // 开场等一两秒；没等到的晚些再并进来，没读到的隔 3、10、30 秒再试
  async load() {
    this.first = local.get(); let slow = false; const p = this.pull().catch((e) => { this.note(e); this.again(); return null; }), c = await Promise.race([p, wait(this.first ? 1500 : 2500).then(() => { slow = true; return null; })]);
    if (slow) p.then((v) => this.tell(v)); return this.keep(merge(this.first, c));
  }
  tell(v) { if (!v) return; const anew = this.idle() && v.t > (this.first ? this.first.t : 0); this.late(this.keep(merge(anew ? this.first : this.cur, v)), anew); }
  again() { if (this.off || this.tries > 8) return; setTimeout(() => { if (document.hidden) this.again(); else this.pull().then((v) => this.tell(v), (e) => { this.note(e); this.again(); }); }, [3000, 10000, 30000][Math.min(2, this.tries++)]); }
  // off：没登录、不给授权、不在 B站里打开、预览页，再试也没用
  note(e) { const k = e && (e.type || e.message); if (e && e.code === 307044) this.hold = Math.min(300000, (this.hold || 15000) * 2); else if (k === 'not_logged_in' || k === 'user_denied' || k === 'unsupported') this.off = true; else console.warn('[洗车] 云端存档', k); }
  // o 是场景交来的整份；key 为真：到了关键节点，可以写云端。哪儿都存不下就答 false
  save(o, key) {
    const t = Date.now(), ct = this.cur ? [...this.cur.ct] : ints(); for (let c = 0; c < N; c++) { const s = JSON.stringify(o.lot[c]); if (s !== this.mark[c]) { this.mark[c] = s; ct[c] = t; } }
    this.cur = { ...o, lot: { ...o.lot }, ct, t }; this.fail = !local.set(JSON.stringify(this.cur)); if (key) this.push(); return !this.fail || this.ok;
  }
  // 两次写云端至少隔 20 秒，被限流了就翻倍；now：要离开了，不等。只发变了的那几条
  async push(now) {
    if (!this.ok || this.off || !this.cur) return; const gap = Math.max(20000, this.hold) - (Date.now() - this.at); if (gap > 0 && (!now || this.hold)) { if (!this.timer) this.timer = setTimeout(() => { this.timer = null; this.push(); }, gap); return; }
    const all = split(this.cur), o = {}; for (const k in all) if (all[k] !== this.sent[k] && all[k].length <= 1024) o[k] = all[k]; if (!Object.keys(o).length) return;
    this.at = Date.now(); const t = await able('setCloudStorage'), was = {}; if (!t) return; for (const k in o) { was[k] = this.sent[k]; this.sent[k] = o[k]; }
    try { await t.setCloudStorage(o); this.hold = 0; } catch (e) { for (const k in o) if (this.sent[k] === o[k]) this.sent[k] = was[k]; this.note(e); this.at = Date.now(); if (!this.off) this.push(); }
  }
}
