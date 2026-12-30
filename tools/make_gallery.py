# 展柜图集：gal.mjs 渲出的车模图 + 灯槽、背板、玻璃层板与倒影。用法 make_gallery.py <渲染目录> <输出.jpg>
import sys, numpy as np
from PIL import Image, ImageFilter
D, OUT = sys.argv[1:3]
W, H = 688, 384   # 2× 画，最后缩半
SHOP = ['sedan', 'sport', 'suv']
lin = lambda a: np.power(a, 2.2)
def load(c, i):
    L = [np.asarray(Image.open(f'{D}/{c}{i}_{k}.png').convert('RGB').resize((W, H), Image.LANCZOS), np.float32) / 255 for k in range(4)]
    al = lambda b, w: np.clip(1 - (w - b).mean(2), 0, 1)
    return L[0], al(L[0], L[1]), L[2], al(L[2], L[3])
def cell(c, i):
    car, a, mir, ma = load(c, i)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); u = (x - W / 2) / (W / 2); v = y / H
    rows = np.where(a.max(1) > .5)[0]; top, base = rows[0], rows[-1]
    sh = int(round(H * .90 - base)); mv = lambda im: np.roll(im, sh, 0)          # 前轮落在台面固定高度
    car, a, mir, ma = mv(car), mv(a), mv(mir), mv(ma)
    if sh < 0: mir[sh:], ma[sh:], car[sh:], a[sh:] = 0, 0, 0, 0
    hz = H * .665                                                                  # 背板与台面交线
    back = .010 + .15 * np.exp(-(v * 2.3)) * np.exp(-(u * 1.05) ** 2) + .028 * np.exp(-((v - .45) / .28) ** 2 - (u / .75) ** 2)
    bg = back[..., None] * np.array([1.0, .90, .76])
    fl = (y > hz); t = np.clip((y - hz) / (H - hz), 0, 1)
    pool = .085 * np.exp(-(u / .78) ** 2 - ((t - .45) / .55) ** 2)                  # 台面受光
    refl = back[np.clip((2 * hz - y), 0, H - 1).astype(int), x.astype(int)] * .30 * (1 - t) ** 1.5
    fc = (.012 + pool + refl)[..., None] * np.array([1.0, .92, .82]); bg = np.where(fl[..., None], fc, bg)
    m = np.asarray(Image.fromarray((np.maximum(a, ma) * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(7)), np.float32) / 255
    low = np.clip((y - (H * .90 - (base - top) * .42)) / 40, 0, 1)
    bg = bg * (1 - .80 * m * low * fl)[..., None]                                  # 车底接触阴影
    fade = (np.clip(1 - (y - H * .74) / (H * .26), 0, 1) ** 1.2 * .55 * fl)[..., None]
    bg = bg + lin(mir) * fade * 1.5
    k = lin(car) * 1.75; k = k / (1 + .30 * k)                                     # 车模补光
    im = bg * (1 - a[..., None]) + k
    im += (np.exp(-(y - 5) ** 2 / 9) * np.clip(1.08 - np.abs(u) ** 8, 0, 1) * 1.5)[..., None] * np.array([1, .90, .74])   # 灯槽
    im += (np.exp(-y / 26) * .20 * np.exp(-(u / .9) ** 4))[..., None] * np.array([1, .88, .70])
    im[-7:] = np.array([.085, .080, .074]) * (1 - .55 * np.abs(u[-7:, :, None]) ** 2); im[-7:-5] *= 2.6                   # 层板前沿
    im = np.clip(im, 0, 1) ** (1 / 2.2) * 255
    return Image.fromarray(im.astype('uint8')).resize((W // 2, H // 2), Image.LANCZOS)
o = Image.new('RGB', (W, H // 2 * 6))
for j, c in enumerate(SHOP):
    for i in range(4): o.paste(cell(c, i), ((i % 2) * W // 2, (j * 2 + i // 2) * H // 2))
o.save(OUT, quality=88, subsampling=0, optimize=True)
