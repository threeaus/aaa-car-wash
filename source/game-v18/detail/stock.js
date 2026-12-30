import { dot as mark, fence, isRipe } from '../core/seed.js';

// 车内要用的贴图、网格和显卡状态提前分批备好。头一次进车若现配现传，手机会卡住好几秒，正好卡在开门那一下。
// ready：这款车的着色器在后台编了几成（1 = 编完）
export function stocker(s, view, ready = () => 1) {
  const r = view.renderer, it = s.interior, C = view.camera, J = [], E = [], T = new Set(), seen = new Set(); let i = 0, e = 0, f = 0, c = 0, w = 0, idle = () => true; const wait = (ms) => { const t = performance.now(); w = w || t; if (t - w < ms) return true; w = 0; return false; };
  const L = [...it.meshes, ...it.props.items.flatMap((q) => [q.mesh, q.blob]), ...Object.values(s.kit.int), s.crumbs.mesh, s.inLeaves.mesh];
  const key = ({ material: m }) => [m.type, m.side, m.vertexShader?.length, m.fragmentShader?.length, JSON.stringify(m.defines)].join(), head = L.filter((m) => { const k = key(m); return !seen.has(k) && seen.add(k); }), rest = L.filter((m) => !head.includes(m));
  // 重活：传一批贴图（大图单独一批，小图凑到一百万像素）、头一次拿某份着色器画。各要几毫秒到上百毫秒
  let G = null, n = 0;
  for (const m of L) for (const k in m.material.uniforms || {}) { const t = m.material.uniforms[k].value; if (t && t.isTexture && !t.isRenderTargetTexture && t.version > 0 && !T.has(t)) { T.add(t); if (r.properties.get(t).__version !== t.version) { const p = t.image ? t.image.width * t.image.height || 0 : 0; if (p > 6e5 || n + p > 1e6) { n = 0; G = null; } if (!G) { const g = G = []; J.push([null, () => { for (const t of g) r.initTexture(t); }]); } G.push(t); n += p; if (p > 6e5) G = null; } } }
  for (const m of head) J.push([m, () => mark(r, m)]);
  // 轻活：其余网格只差顶点没传
  for (const m of rest) E.push(() => mark(r, m));
  // 着色器认领完（编好的直接拿来用，每份不到半毫秒）、手上这件编好了、显卡也腾出手来，才做下一件；驱动老不答复就不等了
  const free = (n, ms = 1000) => { if (c < head.length) { if (ready() < 1 && wait(9000)) return false; w = 0; while (n-- > 0 && c < head.length) r.compile(head[c++], C, view.scene); if (c < head.length) return false; } const m = i < J.length && J[i][0]; if ((!idle() || m && !isRipe(r, [m])) && wait(ms)) return false; w = 0; return true; };
  const o = {
    of: it, get done() { return e >= E.length; },
    get v() { return 0.5 * ready() + 0.5 * (i + e) / (J.length + E.length || 1); },
    // 不挑时候，尽快往下做（已经到车门口了还没备完）。late：在门口等了几毫秒，等久了就不再一件件等显卡，一口气做完，车门不能老不开
    // 返回这一次有没有往前走；没走是在等显卡
    step(n, late = 0) { if (o.done || s.interior !== it) { i = J.length; e = E.length; return false; } while (n-- > 0 && !o.done) { if (i >= J.length) { E[e++](); continue; } if (!free(99, late > 2500 ? 0 : 250)) return false; const m = J[i][0]; J[i++][1](); if (m || i % 4 === 0 || i === J.length) idle = fence(r); /* 头一次拿来画的那几份，一帧只碰一份 */ } return true; },
    // 黑着灯的时候：一口气做 ms 毫秒
    rush(ms) { for (const t = performance.now(); !o.done && performance.now() - t < ms && o.step(1);); },
    // 重活会让画面顿一下：趁一道刚洗完、镜头还停着，或人半天没动手的空当做；拖到车外快洗完还没备齐，才在洗的途中零星补上。
    // 头一次拿某份着色器画最费时，还要等画面上连提示手指都不动的那一刻（hush）
    idle(lull, late, hush = true) { if (++f % 4) return; if (i >= J.length || s.interior !== it) o.step(1); else if (free(2) && (lull && (hush || !J[i][0]) || late && f % 24 === 0)) { J[i++][1](); idle = fence(r); } },
  };
  return o;
}
