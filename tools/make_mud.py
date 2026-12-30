"""厚泥浆的可平铺高度图：成千上万个泥团层层堆叠 + 砂粒 + 流淌。输出 RG=法线 B=高度。用法: python3 make_mud.py out.jpg"""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gf
N = 1024; R = np.random.default_rng(7)
def fbm(beta, lo=1, hi=512, ax=1.0):
    k = np.fft.fftfreq(N) * N; kx, ky = np.meshgrid(k, k); r = np.hypot(kx * ax, ky / ax); r[0, 0] = 1
    a = r ** (-beta) * (r >= lo) * (r <= hi); a[0, 0] = 0
    f = np.fft.ifft2(np.fft.fft2(R.standard_normal((N, N))) * a).real; return f / f.std()
warp = [fbm(1.6, 4, 200) for _ in range(6)]
H = fbm(1.9, 1, 40) * 0.16
yy, xx = np.mgrid[-1:1:1j * 2, -1:1:1j * 2]
def splat(n, r0, r1, amp, p, stack):
    global H
    for r in np.sort(r0 * (r1 / r0) ** (R.random(n) ** p))[::-1]:
        cx, cy = R.integers(0, N, 2); m = int(r * 1.7) + 2; ys = np.arange(cy - m, cy + m + 1) % N; xs = np.arange(cx - m, cx + m + 1) % N; ix = np.ix_(ys, xs)
        a = R.random() * np.pi; e = 1 + R.random() * 0.7; dy, dx = np.mgrid[-m:m + 1, -m:m + 1].astype(float); u = dx * np.cos(a) + dy * np.sin(a); v = (-dx * np.sin(a) + dy * np.cos(a)) * e
        w = warp[R.integers(6)][ix]; w2 = warp[R.integers(6)][ix]
        d = np.hypot(u + w2 * r * 0.10, v) / r + w * 0.17; t = np.clip(1 - d, 0, 1)
        dome = np.clip(t * 3.2, 0, 1); dome = dome * dome * (3 - 2 * dome) * 0.72 + 0.28 * t   # 平顶、陡边
        base = np.median(H[ix]) * stack + H[ix] * (1 - stack); H[ix] = np.where(t > 0, np.maximum(H[ix], base * np.minimum(1, dome * 4) + H[ix] * (1 - np.minimum(1, dome * 4)) + amp * r * dome), H[ix])
splat(150, 60, 150, 0.0040, 1.6, 0.45)
splat(700, 18, 60, 0.0075, 1.8, 0.35)
splat(3200, 5, 18, 0.0110, 1.7, 0.2)
splat(9000, 1.6, 5, 0.018, 1.5, 0.0)
H = H * 0.9 + gf(H, 1.2, mode='wrap') * 0.1
H += fbm(1.35, 3, 420) * 0.020 + fbm(0.6, 60, 480) * 0.006
gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * 0.5; gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * 0.5
S = 9.0; nx, ny = -gx * S, -gy * S; l = np.sqrt(nx * nx + ny * ny + 1); print('坡度', np.percentile(np.hypot(nx, ny), [50, 90, 99]).round(2))
lo, hi = np.percentile(H, [0.4, 99.6]); h = np.clip((H - lo) / (hi - lo), 0, 1)
im = np.dstack([nx / l * .5 + .5, ny / l * .5 + .5, h]); im = Image.fromarray((im * 255 + .5).astype(np.uint8)); im.save(sys.argv[1], quality=88, subsampling=0)
# 预览：斜光打一遍
L = np.array([.45, -.55, .70]); L /= np.linalg.norm(L); d = np.clip((nx * L[0] + ny * L[1] + L[2]) / l, 0, 1); ao = np.clip(.62 + (h - gf(h, 14, mode='wrap')) * 1.6, .25, 1.15); c = np.array([.235, .17, .112])[None, None] * (d * 1.3 * ao + .1)[..., None]
if len(sys.argv) > 2: Image.fromarray((np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(sys.argv[2])
