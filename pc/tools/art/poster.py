"""封面调色：python3 poster.py <底图> <投稿封面.png> [加载封面.jpg]
底图用 tools/test/cover.mjs 拍。横版 2560x1440（裁掉底边露头的灯管倒影），竖版 1440x2560"""
import sys, numpy as np
from PIL import Image
b = Image.open(sys.argv[1]).convert('RGB'); wide = b.width > b.height; b = b.crop((0, 0, 2528, 1422)) if wide else b
I = np.asarray(b, np.float32) / 255 * 1.10; L = (I @ np.array([.3, .59, .11], np.float32))[..., None]
I = L + (I - L) * 1.12; I = np.where(I > .74, .74 + (1 - np.exp(-(I - .74) / .26)) * .26, I); I = np.clip(I, 0, 1); I = I * (1 - .16) + (I * I * (3 - 2 * I)) * .16
if wide:
    h, w = I.shape[:2]; y, x = np.mgrid[0:h, 0:w]; I = I * (1 - .22 * np.clip((np.hypot((x - w * .46) / (w * .74), (y - h * .50) / (h * .74)) - .60) / .75, 0, 1))[..., None]
g = Image.fromarray((np.clip(I, 0, 1) * 255 + .5).astype(np.uint8)).resize((1920, 1080) if wide else (1080, 1920), Image.LANCZOS)
g.save(sys.argv[2], optimize=True)
if len(sys.argv) > 3: g.save(sys.argv[3], quality=90, optimize=True, progressive=True, subsampling=0)
