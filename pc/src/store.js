import { unpack, VER } from './core/save.js';

// 存档：云端每人一份（整份一条，读到了才许写，两次写至少隔 3 秒），本机同步留一份兜底
const KEY = 'aaa_carwash_pc', later = (n) => [3000, 10000, 30000][Math.min(n, 2)], twelve = (o) => Array.from({ length: 12 }, (_, i) => o[i] ?? -1), parse = (s) => { try { return unpack(JSON.parse(s || 'null')); } catch (e) { return null; } };
export class Store {
  constructor(late) { this.late = late; this.ok = this.taken = false; this.go = null; this.timer = null; this.at = this.miss = this.bad = 0; this.sent = this.cur = ''; }
  of(ctx, car, cars, nu) { return { v: VER, car, cars, nu: nu ? 1 : 0, fu: ctx.plan || 0, got: [...ctx.got], rk: twelve(ctx.rank), tr: twelve(ctx.tier), lot: ctx.lot }; }
  local() { try { const s = dy.getStorageSync && dy.getStorageSync(KEY); return s ? parse(typeof s === 'string' ? s : JSON.stringify(s)) : null; } catch (e) { return null; } }
  // 答应的是开场要用的那份：云端有就用云端的，没有就用本机的
  load() { return this.go || (this.go = this.read().finally(() => { this.go = null; })); }
  async read() {
    if (this.ok) return null; if (typeof dy.loadArchive !== 'function') { this.ok = true; return this.local(); } let a = null;
    try { const r = await dy.loadArchive(); if (r && r.ok) { this.ok = true; if (r.exist) a = parse(r.archive); } } catch (e) { console.warn('[洗车] 读档失败', e && e.message); }
    if (!this.ok && this.miss < 9) setTimeout(() => this.load(), later(this.miss++)); a = a || (this.taken ? null : this.local()); if (a && this.taken) { this.late(a); return null; } return a;
  }
  save(o) { this.taken = true; this.cur = JSON.stringify(o); try { if (dy.setStorageSync) dy.setStorageSync(KEY, this.cur); } catch (e) { /* 本机存不下就只靠云端 */ } if (this.ok && dy.saveArchive && !this.timer) this.timer = setTimeout(() => this.put(), Math.max(400, 3200 - (Date.now() - this.at))); }
  async put() {
    clearTimeout(this.timer); this.timer = null; const t = this.cur; if (!t || t === this.sent || !this.ok || typeof dy.saveArchive !== 'function') return; this.at = Date.now(); let r = null; try { r = await dy.saveArchive(t); } catch (e) { r = { code: e && e.message }; }
    if (r && r.ok) { this.sent = t; this.bad = 0; return; } console.warn('[洗车] 存档失败', r && r.code); if (!this.timer && this.bad < 9) this.timer = setTimeout(() => this.put(), later(this.bad++));
  }
}
