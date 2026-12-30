import { Hud } from './core/ui.js';

// 眼下是横是竖：横到这个程度，车库换横版照片、按钮排成一行
export const form = { wide: false };
const WIDE = 1.15;
// 界面跟着窗口整体放缩：手机上一个单位就是一个像素，平板和电脑放大一些，矮窗口缩小一点；横屏再保证一行排得下
const scale = (w, h) => { const ui = Math.max(h < 460 ? 0.82 : 1, Math.min(1.8, Math.min(w / 520, h / 720) ** 0.8)); return w / h > WIDE ? Math.min(ui, w / 880) : ui; };
export class WideHud extends Hud {
  // 画法不用改，只要让它按放缩以后的倍率算抗锯齿、写字图。big：会放大的机器，字图备大一号
  constructor(r, lo, font, big) { const eye = { ui: 1, big, getPixelRatio: () => r.getPixelRatio() * eye.ui }; super(eye, lo, font); this.eye = eye; }
  // 屏幕宽，字只占左上一角：只在字底下垫一团影，不把整条天花板压黑
  shade(t, b = 0, all = 0) { super.shade(t * 0.22, b, all * 0.6); const k = this.val('vt') * 3.2; if (k > 0.01) this.rect(this.box.l + 96, this.box.t + 24, 330, 92, 46, [0, 0, 0], Math.min(0.6, k), { soft: 86 }); }
  // m 是四边要让开的像素
  fit(w, h, m) {
    const ui = this.eye.ui = scale(w, h), W = w / ui, H = h / ui, land = W > H, x = land ? 28 : 14, y = land ? 22 : 14; form.wide = w / h > WIDE;
    this.layout(W, H, { l: m.l / ui + x, t: m.t / ui + (m.t ? 8 : y), r: W - m.r / ui - x, b: H - Math.max(m.b / ui + 4, y) });
  }
}
