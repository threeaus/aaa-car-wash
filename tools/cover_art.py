# 封面：只有实机画面，不放字。底图由 test/cov.mjs 渲染
# 用法: python3 cover_art.py <底图1080x1920.png> <输出.png>
import sys, numpy as np
from PIL import Image
I = np.asarray(Image.open(sys.argv[1]).convert('RGB').resize((1080, 1920), Image.LANCZOS), np.float32) / 255
I = I * 1.42; L = I.mean(2, keepdims=True); I = L + (I - L) * 1.10
I = np.where(I > .70, .70 + (1 - np.exp(-(I - .70) / .30)) * .30, I)
y, x = np.mgrid[0:1920, 0:1080]; v = 1 - .34 * np.clip((np.hypot((x - 540) / 760, (y - 980) / 1080) - .55) / .75, 0, 1)
Image.fromarray((np.clip(I * v[..., None], 0, 1) * 255).astype(np.uint8)).save(sys.argv[2], optimize=True)
