// 车内的圆边补圆（算法在 game/core/round.js）慢手机要算两秒多。不让人等：先按原样开洗，洗着的时候一帧算几毫秒，补好一件原地换一件。
// 换上去的只差一两毫米，污渍贴图和判定点都不用重做
import { BufferAttribute, BufferGeometry } from 'three';
import { beat as tick, dot } from '../../game/core/seed.js';

// 切到后台就停手，回来接着补
export const beat = () => tick().then(() => (document.hidden ? new Promise((k) => { const f = () => { if (document.hidden) return; document.removeEventListener('visibilitychange', f); k(); }; document.addEventListener('visibilitychange', f); }) : undefined));
const Q = []; export const smooth = { busy: false, off: null }; // off：手上这份停在哪一步都作废
// 在影子上算，算完才动真的。大G 建车时要把后排靠背往下延一截，得先补后延：留一份没延过的位置来补，补完再交给 reach 延
export function later(meshes, run, turned = {}, reach = null) {
  const L = meshes.map((m) => { const g = new BufferGeometry(), q = { ...m, geo: g }; Object.assign(g.attributes, m.geo.attributes); g.index = m.geo.index; if (reach && m.group === 'cabin') { q.pos = m.pos.slice(); g.attributes.position = new BufferAttribute(q.pos, 4, true); } return q; });
  Q.push({ key: meshes[0].geo, meshes, L, run, turned, reach }); if (Q.length > 4) Q.shift();
}
export const dropSmooth = () => { Q.length = 0; if (smooth.off) smooth.off(); };
// 只补眼下装在车上的这一套；比它旧的都是换下去的、取了没用上的
export function smoothStep(r, s) { const it = s.interior; if (smooth.busy || !it || !Q.length) return; const i = Q.findIndex((q) => q.key === it.meshes[0].geometry); if (i < 0) return; const q = Q[i]; Q.splice(0, i + 1); work(r, s, it, q); }
async function work(r, s, it, { meshes, L, run, turned, reach }) {
  let on = true; const live = () => on && s.interior === it; smooth.busy = true; smooth.off = () => { on = false; };
  try {
    await run(L, () => false, live); if (reach && live()) reach(L);
    for (let i = 0; i < L.length && live(); i++) {
      const a = meshes[i].geo, b = L[i].geo, m = it.meshes[i]; if (b.index === a.index) { if (!turned[meshes[i].name.replace('int__', '')]) continue; a.attributes.normal.needsUpdate = true; /* 只摆正了法线 */ } else { a.dispose(); for (const n in b.attributes) a.setAttribute(n, b.attributes[n]); a.setIndex(b.index); }
      const p = r.properties.get(m.material).currentProgram; if (p && p.isReady()) dot(r, m); await beat(); // 先传进显卡，进车那一帧不用一起传
    }
  } catch (e) { console.warn('[洗车] 圆边没补成', e); }
  smooth.busy = false; smooth.off = null;
}
