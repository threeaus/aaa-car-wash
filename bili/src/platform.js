// B站 Toy 能力。每项先问 isSupport；没有就停用该项，不影响洗车
const wait = (ms) => new Promise((r) => setTimeout(r, ms)), limit = (p, ms) => Promise.race([p, wait(ms).then(() => { throw new Error('timeout'); })]);
let got = null; const sdk = () => got || (got = (async () => { for (let i = 0; i < 40 && !window.toy; i++) await wait(50); return window.toy || null; })());
const known = {}; export const able = (n) => known[n] || (known[n] = (async () => { const t = await sdk(); if (!t || typeof t[n] !== 'function') { if (!window.toy) got = known[n] = null; return null; } try { return (await limit(t.isSupport(n), 1500)) ? t : null; } catch (e) { return null; } })());

// ---- 容器：竖屏沉浸，安全区随状态变化
let state = null; const inApp = /bili/i.test(navigator.userAgent), css = (n) => { const d = document.createElement('div'); d.style.cssText = `position:fixed;left:0;top:0;width:0;height:env(safe-area-inset-${n},0px);visibility:hidden`; document.body.appendChild(d); const v = d.getBoundingClientRect().height; d.remove(); return v || 0; };
export async function container(onChange) {
  const use = (s) => { if (!s || !s.safeArea) return; state = s; onChange(); };
  const a = await able('onContainerChange'); if (a) { try { a.onContainerChange(use); } catch (e) { /* 旧客户端 */ } } const g = await able('getContainerState'); if (g) try { use(await limit(g.getContainerState(), 1500)); } catch (e) { /* 用默认留边 */ }
  const m = await able('setContainerMode'); if (m) try { await m.setContainerMode(state && state.deviceType !== 'phone' ? { immersive: true } : { orientation: 'portrait', immersive: true }); } catch (e) { /* 保持当前模式 */ }
}
export async function refresh() { const g = await able('getContainerState'); if (g) try { const s = await limit(g.getContainerState(), 1500); if (s && s.safeArea) state = s; } catch (e) { /* 沿用上次 */ } }
// 四边要让开的像素
export function insets(w, h) {
  if (state) { const s = state.safeArea, v = state.viewport || {}, n = (x) => (x > 0 ? x : 0), ex = v.height > 0 && v.height < h ? h - v.height : 0; return { l: n(s.left), t: Math.min(n(s.top), h * 0.25), r: n(s.right), b: Math.min(n(s.bottom) + ex, h * 0.25) }; }
  const t = css('top'); return { l: css('left'), t: inApp ? Math.max(t, 24) + 44 : t, r: css('right'), b: css('bottom') };
}
export async function onClose(fn) { const t = await able('onPageClose'); if (t) try { t.onPageClose(fn); } catch (e) { /* 旧客户端 */ } }

// 振动：B站 Toy 没有振动能力。安卓走浏览器接口（短于约 20 ms 很多马达转不起来，取 32 ms）；
// iOS 17.4–26.4 借系统开关控件的触感，26.5 起系统只认手指直接点到开关，点了也无害。
let lastV = 0, tick;
function iosTick() {
  if (tick === undefined) { tick = null; if (/iPhone/.test(navigator.userAgent) && 'switch' in HTMLInputElement.prototype) { tick = document.createElement('label'); tick.setAttribute('aria-hidden', 'true'); tick.style.display = 'none'; const i = document.createElement('input'); i.type = 'checkbox'; i.setAttribute('switch', ''); i.tabIndex = -1; tick.appendChild(i); document.body.appendChild(tick); } }
  if (tick) tick.click();
}
export function vibrate() { const now = Date.now(); if (now - lastV < 90) return; lastV = now; try { if (navigator.vibrate) navigator.vibrate(32); else iosTick(); } catch (e) { /* 无振动能力 */ } }
let lock = null; export async function keepOn(on) { try { if (on) { if (!lock && navigator.wakeLock && !document.hidden) { lock = await navigator.wakeLock.request('screen'); lock.addEventListener('release', () => { lock = null; }); } } else if (lock) { const l = lock; lock = null; await l.release(); } } catch (e) { lock = null; } }
