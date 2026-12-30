"""厚雪花泡沫的可平铺高度图：大小不一的软团互相挤压，团与团之间是柔和的凹缝，表面有细腻气泡。输出 RG=法线 B=高度。用法: python3 make_lather.py out.jpg [preview.png]
大图放 game/wet/assets/lather.jpg，再缩一张 256 见方的放 game/assets/lather_s.jpg（首包先用小的）"""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gf
N = 1024; R = np.random.default_rng(11)
def fbm(beta, lo=1, hi=512):
    k = np.fft.fftfreq(N) * N; kx, ky = np.meshgrid(k, k); r = np.hypot(kx, ky); r[0, 0] = 1
    a = r ** (-beta) * (r >= lo) * (r <= hi); a[0, 0] = 0
    f = np.fft.ifft2(np.fft.fft2(R.standard_normal((N, N))) * a).real; return f / f.std()
warp = [fbm(2.0, 3, 40) for _ in range(5)]
def lumps(n, r0, r1, amp, p, k):
    # 圆顶做平滑并集：k 越大凹缝越浅
    S = np.zeros((N, N))
    for r in r0 * (r1 / r0) ** (R.random(n) ** p):
        cx, cy = R.integers(0, N, 2); m = int(r * 1.35) + 2; ix = np.ix_(np.arange(cy - m, cy + m + 1) % N, np.arange(cx - m, cx + m + 1) % N)
        a = R.random() * np.pi; e = 1 + R.random() * .5; dy, dx = np.mgrid[-m:m + 1, -m:m + 1].astype(float); u = dx * np.cos(a) + dy * np.sin(a); v = (-dx * np.sin(a) + dy * np.cos(a)) * e
        d = np.hypot(u, v) / r * (1 + .10 * warp[R.integers(5)][ix]); dome = np.sqrt(np.clip(1 - d * d, 0, 1)) * r * amp * (.7 + .6 * R.random())
        S[ix] += np.where(d < 1, np.exp(dome / k) - 1, 0)
    return k * np.log1p(S)
H = lumps(420, 34, 105, .42, 1.3, 5.0)
H = gf(H, 2.2, mode='wrap')
H += lumps(3600, 9, 34, .30, 1.5, 1.6) * .75
H = gf(H, 1.3, mode='wrap')
H += lumps(26000, 2.2, 8, .26, 1.4, .5) * .30
H += fbm(1.7, 1, 12) * 3.0 + fbm(.5, 120, 480) * .10
H = gf(H, .7, mode='wrap')
gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * .5; gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * .5
S = 1.0; nx, ny = -gx * S, -gy * S; l = np.sqrt(nx * nx + ny * ny + 1); print('坡度', np.percentile(np.hypot(nx, ny), [50, 90, 99]).round(2))
lo, hi = np.percentile(H, [.4, 99.6]); h = np.clip((H - lo) / (hi - lo), 0, 1); print('高度', np.percentile(h, [10, 50, 90]).round(2))
Image.fromarray((np.dstack([nx / l * .5 + .5, ny / l * .5 + .5, h]) * 255 + .5).astype(np.uint8)).save(sys.argv[1], quality=86, subsampling=0)
if len(sys.argv) > 2:
    L = np.array([.35, -.60, .72]); L /= np.linalg.norm(L); d = np.clip((nx * L[0] + ny * L[1] + L[2]) / l * .5 + .5, 0, 1); ao = np.clip(.80 + (h - gf(h, 10, mode='wrap')) * 1.1, .4, 1.08); c = (d ** 1.4 * .85 + .12) * ao
    Image.fromarray((np.clip(np.dstack([c * .97, c * .985, c]), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(sys.argv[2])
