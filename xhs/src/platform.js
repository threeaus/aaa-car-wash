// 小红书小工具容器能力。每项都按文档核对客户端版本与方法是否存在；缺了就停用该项，不影响洗车
const mt = () => (window.xhs && window.xhs.miniTool) || null, call = (n, a) => { const m = mt(); return Promise.resolve().then(() => m[n](a)); };
const env = () => { const o = window.xhs && window.xhs.launchOptions; return (o && o.miniToolEnv) || null; };
const verOf = (e) => { const v = e && e.buildVersion; if ((typeof v !== 'number' && typeof v !== 'string') || !/^[1-9]\d{6,}$/.test(String(v))) return null; const n = Number(v); return Number.isSafeInteger(n) ? Math.floor(n / 1000) : null; };
const limit = (p, ms) => Promise.race([p, new Promise((_, r) => setTimeout(() => r(new Error('timeout')), ms))]);
let version; const client = () => version || (version = (async () => { const v = verOf(env()); if (v !== null) return v; const m = mt(); if (!m || typeof m.getLaunchOptions !== 'function') return null; try { const o = await limit(call('getLaunchOptions'), 1500); return verOf(o && o.miniToolEnv); } catch (e) { return null; } })());
const able = async (min, n) => { const v = await client(), m = mt(); return v !== null && v >= min && !!m && typeof m[n] === 'function'; };

const KEY = 'aaa_carwash';
// 读档。没有存过：{ ok, data: null }；读到了：{ ok, data }。
// 读不了时说清是哪一种：none 客户端不支持，fail 这次没读成（可以再试），bad 内容认不出来。后两种都不等于没有旧进度，绝不能写新的盖上去
export async function loadSave() {
  if (!(await able(9460, 'getStorage'))) return { ok: false, why: 'none' };
  let d; try { const r = await limit(call('getStorage', { key: KEY }), 2500); d = r && r.data; } catch (e) { console.warn('[洗车] 读档失败', e && (e.errMsg || e.message)); return { ok: false, why: 'fail' }; }
  if (d === null || d === undefined || d === '') return { ok: true, data: null };
  try { const v = JSON.parse(d); if (v && typeof v === 'object') return { ok: true, data: v }; } catch (e) { /* 见下 */ } console.warn('[洗车] 存档认不出来'); return { ok: false, why: 'bad' };
}
export async function writeSave(t) { if (!(await able(9460, 'setStorage'))) return false; try { const r = await limit(call('setStorage', { key: KEY, data: t }), 8000); return !!r && r.errMsg === 'setStorage:ok'; } catch (e) { return false; } }
let canV = null, lastV = 0; export function vibrate() { const now = Date.now(); if (canV === false || now - lastV < 90) return; lastV = now; if (canV === null) able(9500, 'vibrateShort').then((v) => { canV = v; if (v) call('vibrateShort', { type: 'light' }).catch(() => {}); }); else call('vibrateShort', { type: 'light' }).catch(() => {}); }
export async function keepOn(on) { if (await able(9550, 'setKeepScreenOn')) call('setKeepScreenOn', { keepScreenOn: on }).catch(() => {}); }
// 界面可用范围：系统安全区减去右上角胶囊（或旧版独立按钮）。先问接口，问不到用启动时的快照，都没有就按刘海与胶囊的常见位置留边
const css = (n) => { const d = document.createElement('div'); d.style.cssText = `position:fixed;left:0;top:0;width:0;height:env(safe-area-inset-${n},0px);visibility:hidden`; document.body.appendChild(d); const v = d.getBoundingClientRect().height; d.remove(); return v || 0; };
const real = (r) => !!r && r.width > 0 && r.height > 0;
export async function windowBox(w, h) {
  const m = { l: 14, r: 14, b: 12 }, t = css('top'), b = css('bottom'); let box = { l: css('left'), t, r: w - css('right'), b: h - b }, top = Math.max(t, 24) + 52, i = null;
  if (await able(9490, 'getWindowInfo')) try { i = await limit(call('getWindowInfo'), 1200); } catch (e) { /* 用快照 */ }
  if (!i || !real(i.safeArea)) i = (env() || {}).windowInfo; const a = i && i.safeArea;
  if (real(a)) { const q = i.menuButtons || {}; box = { l: Math.max(0, a.left), t: Math.max(0, a.top), r: Math.min(w, a.right), b: Math.min(h, a.bottom) }; top = (real(q.capsule) ? [q.capsule] : [q.back, q.me, q.share].filter(real)).reduce((v, r) => Math.max(v, r.bottom), box.t) + 8; }
  return { safeArea: { left: box.l + m.l, top: Math.min(top, h * 0.25), right: box.r - m.r, bottom: box.b - m.b }, avoidAreas: [] };
}
