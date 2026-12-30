import { dot, fence, isRipe } from './seed.js';

// 几把工具的网格先传进显卡，后视镜里的倒影先画一次：不然头一回拿起来、头一回照到镜子时画面会顿一下。
// 每帧最多做一小份，上一份显卡干完了才做下一份；还没编完的先等着，绝不为它停住画面
export function primer(s, view) {
  const { renderer: r, camera: C, scene } = view, pk = s.pk, J = [], kit = Object.values(s.kit.ext); let i = 0, w = 0, idle = () => true;
  for (const m of kit) r.compile(m, C, scene);
  for (const m of kit) J.push([m.material, () => dot(r, m)]);
  if (view.wing) { r.compile(view.wing.s, view.wing.cam); J.push(...view.wing.warm(dot)); }
  return { get done() { return i >= J.length; }, step() { if (this.done) return; if (s.pk !== pk) { i = J.length; return; } const [m, f] = J[i]; if ((!idle() || m && !isRipe(r, [m])) && w++ < 600) return; w = 0; i++; f(); idle = fence(r); } };
}
