import { BufferAttribute } from 'three';
import { RICH, loadBin, loadTex, parseGeo, texBytes, utf8 } from '../core/assets.js';
import { home } from '../core/depot.js';
import { OWNERS } from './owners.js';

// 车主的物品分三套，各在一个分包。同一套可以被别的车借用，按当前摆放只留用得到的
const HOME = { sedan: 'bagsedan/assets/props', sport: 'bagsport/assets/sport', suv: 'bagsuv/assets/suv' }, IDS = { sedan: 'tea_tin thermos beads cigar_box cards contract golf_ball briefcase perfume tissue baijiu_case baijiu_bottle umbrella necktie golf_bag', sport: 'milktea fries burger energy_can high_heel sunglasses ring_light lipstick tickets shopping_bag headphones gum skateboard backpack shoebox' };
const OF = new Map(); for (const k in IDS) for (const id of IDS[k].split(' ')) OF.set(id, k);
const setOf = (id) => OF.get(id) || 'suv', live = new Map(); let on = null; // live 取过的几套；on 眼下摆在车里的那份
// 画质够的机器每件东西单独一张贴图（_hd.bin：新的贴图坐标 + 颜色、法线、粗糙度），只解眼前这位车主带来的。合图里每件分到的像素太少，凑近看字是糊的
const rich = async (b, geo) => {
  const n = new DataView(b).getUint32(0, true), h = JSON.parse(utf8(new Uint8Array(b, 4, n))), at = 4 + n, got = new Map(), pic = (q, k, aniso) => texBytes(new Uint8Array(b, at + q[k], q[k + 1]), { aniso });
  const skin = (id) => { let p = got.get(id); if (!p) { const q = h.it[id]; p = Promise.all([pic(q, 3, 4), pic(q, 5, 4), pic(q, 7, 2)]).then(([c, n, o]) => ({ tC: { value: c }, tO: { value: o }, tN: { value: n } })); got.set(id, p); p.catch(() => got.delete(id)); } return p; };
  await skin(h.own[0]); for (const id in h.it) { const q = h.it[id]; geo.get(id).geo.setAttribute('uv', new BufferAttribute(new Uint16Array(b, at + q[1], q[2] * 2), 2, true)); } // 先解一件，解不开就整套退回合图
  return { own: h.own, skin, keep: (ids) => { for (const id of [...got.keys()]) if (!ids.includes(id)) got.delete(id); } };
};
const free = (s) => { for (const t of [s.tC, s.tO, s.tN]) t.value.dispose(); };
const load = async (k) => {
  const A = HOME[k]; await home(A); const hd = RICH.on ? loadBin(A + '_hd.bin').catch(() => null) : null, geo = new Map(parseGeo(await loadBin(A + '.bin')).meshes.map((m) => [m.name.replace('prop__', ''), m]));
  if (hd) try { return { k, geo, ...await rich(await hd, geo) }; } catch (e) { console.warn('[洗车] 单件贴图用不了，换合图', e && e.message); }
  const [c, o, n] = await Promise.all([loadTex(A + '_c.jpg', { aniso: 4 }), loadTex(A + '_orm.jpg', { aniso: 2 }), loadTex(A + '_n.jpg', { aniso: 4 })]); return { k, geo, tC: { value: c }, tO: { value: o }, tN: { value: n } };
};
// 要用到哪几套
const needs = (key, n) => (n ? [...new Set(OWNERS[key][n].map((d) => setOf(d.id)))] : [key]);
export const bagsOf = (key, n) => needs(key, n & 3).map((k) => 'bag' + k);
// 某款车某种颜色的摆放：n = 0 是手工摆放（随车资源），其余来自 owners.js
export async function fetchBits(key, n) {
  n &= 3; const list = n ? OWNERS[key][n] : null, S = await Promise.all(needs(key, n).map((k) => { let p = live.get(k); if (!p) { p = load(k); live.set(k, p); p.catch(() => { if (live.get(k) === p) live.delete(k); }); } return p; }));
  const of = (id) => S.find((q) => q.geo.has(id)), skins = new Map(); await Promise.all([...new Set(list ? list.map((d) => d.id) : S[0].own || [])].map(async (id) => { const s = of(id); if (s && s.skin) skins.set(id, await s.skin(id)); }));
  return { key, n, list, S, skins, get: (id) => { const s = of(id); return s && { m: s.geo.get(id), s: skins.get(id) || s }; } };
}
export const dropBits = () => { live.clear(); on = null; };
// 换了摆放：撤下来又用不到的贴图和网格让出显存，取过没摆上的也不再留
export function keepBits(b) {
  if (on) { const use = new Set(b.skins.values()); for (const q of on.skins.values()) if (!use.has(q)) free(q); for (const s of on.S) if (!b.S.includes(s)) { for (const m of s.geo.values()) m.geo.dispose(); if (!s.keep) free(s); } }
  on = b; live.clear(); for (const s of b.S) { live.set(s.k, Promise.resolve(s)); if (s.keep) s.keep([...b.skins.keys()]); }
}
