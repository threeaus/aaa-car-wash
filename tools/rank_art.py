# 立体金属字标：字形 → 距离场倒角 → 法线 → 用车库环境图做反射。评级字标与封面标题共用
# 用法: python3 rank_art.py <字体.ttf> <envx.jpg> <输出.png>
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf, zoom
GOLD, SILVER, BRONZE = (1.0, .74, .30), (.93, .95, 1.0), (.95, .56, .34)
def metal(font, text, size, tint, env, SS=4, bevel=.034, pad=.22, track=0, wght=None, bold=0):
    f = ImageFont.truetype(font, size * SS)
    if wght: f.set_variation_by_axes([wght])
    x0, y0, x1, y1 = f.getbbox(text); xs = [f.getlength(text[:i]) + i * track * size * SS for i in range(len(text))]; p = int(size * SS * pad); W = int(x1 - x0 + (len(text) - 1) * track * size * SS) + 2 * p; H = y1 - y0 + 2 * p
    m = Image.new('L', (W, H)); d = ImageDraw.Draw(m)
    for c, x in zip(text, xs): d.text((p - x0 + x, p - y0), c, 255, f, stroke_width=int(bold * size * SS), stroke_fill=255)
    M = np.asarray(m, np.float32) / 255; b = bevel * size * SS; D = gf(np.where(M > .5, edt(M > .5) - .5, .5 - edt(M <= .5)), SS * 1.1).clip(0); t = np.clip(D / b, 0, 1)
    h = b * .95 * np.sin(t * np.pi / 2) + gf(np.clip(D, 0, b * 3), b * .4) * .10; h = gf(h, SS * .9); gy, gx = np.gradient(h); n = np.dstack([-gx, gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    yy, xx = np.mgrid[0:H, 0:W]; u = (xx / W - .5) * 1.1; v = (.5 - yy / H) * .5; V = np.dstack([-u, -v, np.full_like(u, 1.6)]); V /= np.linalg.norm(V, axis=2, keepdims=True); r = 2 * (n * V).sum(2, keepdims=True) * n - V
    E = np.asarray(env, np.float32) / 255; E = E ** 2.2; eh, ew = E.shape[:2]; E = np.dstack([gf(E[..., c], (3, 5), mode=('nearest', 'wrap')) for c in range(3)]); az = np.arctan2(r[..., 0], r[..., 2]) / (2 * np.pi) + .5; el = np.arccos(np.clip(r[..., 1], -1, 1)) / np.pi; R = E[np.clip((el * eh).astype(int), 0, eh - 1), (az * ew).astype(int) % ew]
    lum = R.mean(2); lum = np.clip(lum * 1.1, 0, 2.2)
    # 摄影棚式的三道光：上方大柔光箱、地平线暗带、下方反光
    ry = r[..., 1]; soft = 1.7 / (1 + np.exp(-(ry - .16) * 26)) * (1 - .5 * np.clip((ry - .4) / .6, 0, 1)); hor = .02 + .50 * np.exp(-((ry + .62) / .20) ** 2)
    ys = np.where(M.max(1) > .5)[0]; q = (yy - ys[0]) / max(1, ys[-1] - ys[0]) + .10 * (xx / W - .5) + .018 * np.sin(xx / H * 7); sm = lambda a, b, x: (lambda k: k * k * (3 - 2 * k))(np.clip((x - a) / (b - a), 0, 1))
    face = np.where(q < .54, 1.15 - 1.55 * np.clip(q, 0, 1) ** 1.25, 0); lower = .10 + 1.05 * np.clip((q - .54) / .46, 0, 1) ** 1.4; face = face * (1 - sm(.525, .555, q)) + lower * sm(.525, .555, q)
    face += .55 * np.exp(-(((xx + yy * .55) / W - .60) / .045) ** 2) + .22 * np.exp(-(((xx + yy * .55) / W - .74) / .018) ** 2); fl = gf(sm(.86, 1, t).astype(np.float32), SS * .5); L = (soft + hor) * (1 - fl) + face * fl + lum * .22
    T = np.array(tint, np.float32); C = L[..., None] * T ** (1.6 + 1.1 * np.clip(1 - L, 0, 1)[..., None]) + np.clip(L - .82, 0, 1)[..., None] * (1 - T) * .75
    C = C / (1 + C * .22); C = np.clip(C, 0, 1) ** (1 / 2.2)
    # 外圈深色细边 + 柔影，亮背景上也站得住
    o = edt(M <= .5); w = .010 * size * SS; rim = np.clip(1.5 + w - o, 0, 1); sh = gf(np.clip(M + rim, 0, 1), size * SS * .045); sh = np.roll(sh, int(size * SS * .03), 0) * .62
    A = np.clip(M + (1 - M) * rim + (1 - np.clip(M + rim, 0, 1)) * sh, 0, 1); rc = np.array([.055, .035, .02]); rgb = C * M[..., None] + rc * (1 - M[..., None]) * rim[..., None]; rgb = np.where(A[..., None] > 1e-4, rgb / np.maximum(A, 1e-4)[..., None], 0)
    im = Image.fromarray((np.clip(np.dstack([rgb, A]), 0, 1) * 255).astype(np.uint8), 'RGBA'); return im.resize((W // SS, H // SS), Image.LANCZOS)
if __name__ == '__main__':
    font, env, out = sys.argv[1:4]; E = Image.open(env).convert('RGB'); N = 256; S = Image.new('RGBA', (N * 3, N))
    for i, (t, c) in enumerate([('S', GOLD), ('A+', SILVER), ('A', BRONZE)]):
        im = metal(font, t, 292, c, E, pad=.09); im.thumbnail((N, N), Image.LANCZOS); S.alpha_composite(im, (i * N + (N - im.width) // 2, (N - im.height) // 2))
    S.save(out, optimize=True); print(S.size)
