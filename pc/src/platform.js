// 抖音 PC 容器：没有真实 DOM、没有 fetch，只用全局 dy。带 ? 的接口宿主不一定给，用前先看有没有
const has = (k) => typeof dy[k] === 'function';
// 第一块画布就是上屏那块，归 WebGL；往后要的都是离屏
export const stage = dy.createCanvas();
export const sheet2d = (w, h) => { const c = dy.createCanvas(); c.width = w; c.height = h; return c; };

let win = null;
export function size() { if (!win) { const w = has('getWindowInfo') ? dy.getWindowInfo() : dy.getSystemInfoSync(); win = [w.windowWidth || stage.width || 1280, w.windowHeight || stage.height || 720, w.pixelRatio || 1]; } return win; }
export function onResize(fn) {
  const hear = (e) => { const w = e && (e.windowWidth || e.size && e.size.windowWidth), h = e && (e.windowHeight || e.size && e.size.windowHeight); if (!(w > 0 && h > 0)) return; /* 最小化会报 0×0 */ let d = e.pixelRatio; if (!(d > 0)) try { d = (has('getWindowInfo') ? dy.getWindowInfo() : dy.getSystemInfoSync()).pixelRatio; } catch (x) { d = 0; } win = [w, h, d > 0 ? d : size()[2]]; fn(); };
  if (has('onWindowResize')) dy.onWindowResize(hear); else if (typeof globalThis.addEventListener === 'function') globalThis.addEventListener('resize', () => { win = null; fn(); });
}

// ---- 四边要让开的地方。浏览态时宿主在左上放返回和搜索、右边一列互动钮、底下是作者和进度条；沉浸态只剩右上的退出
let area = null, scene = null;
export const setScene = (s) => { scene = s; };
export function onArea(fn) { const take = (a) => { if (a) { area = a; fn(); } }; if (has('getSafeArea')) try { area = dy.getSafeArea(); } catch (e) { /* 用默认留边 */ } if (has('onSafeAreaChange')) dy.onSafeAreaChange(take); else if (has('onHostSafeAreaChange')) Promise.resolve(dy.onHostSafeAreaChange(take)).catch(() => {}); }
export function insets(w, h) {
  const m = { l: 0, t: 0, r: 0, b: 0 }, s = area && area.safeArea, n = (v) => (v > 0 ? v : 0); if (s) { m.l = n(s.left); m.t = n(s.top); m.r = n(w - s.right); m.b = n(h - s.bottom); }
  let told = false; for (const a of (area && area.avoidAreas) || []) { const aw = a.right - a.left, ah = a.bottom - a.top; if (!(aw > 0 && ah > 0) || ah > h * 0.5) continue; told = true; const c = (a.top + a.bottom) / 2; if (c < h * 0.3) m.t = Math.max(m.t, a.bottom); else if (c > h * 0.7) m.b = Math.max(m.b, h - a.top); }
  // 宿主没报的时候按它实际摆的位置留。它那几块是跟着窗口等比放大的（1920×1080 时搜索栏底边在 101、右边一列宽 85、底下一条高 59），只按固定像素留，屏幕一大就压上了
  if (!told && scene !== 'detail') { const k = Math.min(w / 1920, h / 1080) * 1.02; m.t = Math.max(m.t, Math.min(84, h * 0.12), 117 * k); m.b = Math.max(m.b, Math.min(52, h * 0.07), 62 * k); m.r = Math.max(m.r, Math.min(80, w * 0.06), 88 * k); }
  m.t = Math.min(m.t, h * 0.25); m.b = Math.min(m.b, h * 0.25); m.l = Math.min(m.l, w * 0.2); m.r = Math.min(m.r, w * 0.2); return m;
}

// ---- 前后台与沉浸
export function onLife(fn) { if (has('onLifecycleChange')) dy.onLifecycleChange((s) => fn(s && s.visible !== false && s.type !== 'hide', s ? s.scene : null)); else fn(true, null); }

// ---- 键鼠：换成引擎认的那几个名字
export function onPointer(fn) {
  const at = (e) => [e.x ?? e.clientX, e.y ?? e.clientY], go = (type) => (e) => { const [x, y] = at(e || {}); fn(type, x, y, e || {}); };
  if (has('onMouseDown')) { dy.onMouseDown(go('pointerdown')); dy.onMouseMove(go('pointermove')); dy.onMouseUp(go('pointerup')); return; }
  const t = (type) => (e) => { const q = e.changedTouches && e.changedTouches[0] || e; fn(type, q.clientX, q.clientY, { button: 0 }); }; dy.onTouchStart(t('pointerdown')); dy.onTouchMove(t('pointermove')); dy.onTouchEnd(t('pointerup')); if (has('onTouchCancel')) dy.onTouchCancel(t('pointercancel'));
}
// 宿主眼里左键按着没有；不给这个接口的答 null
export const pressed = () => { try { return has('isPointerDown') ? !!dy.isPointerDown() : null; } catch (e) { return null; } };
export function onKey(fn) { if (has('onKeyDown')) dy.onKeyDown((e) => fn(true, e)); if (has('onKeyUp')) dy.onKeyUp((e) => fn(false, e)); }
export function onWheel(fn) { if (has('onWheel')) dy.onWheel(fn); }

export function audioContext() {
  if (has('getAudioContext')) return dy.getAudioContext(); if (has('createWebAudioContext')) return dy.createWebAudioContext();
  const A = globalThis.AudioContext || globalThis.webkitAudioContext; return A ? new A() : null;
}
export const frame = (f) => globalThis.requestAnimationFrame(f), unframe = (i) => globalThis.cancelAnimationFrame(i);
