# 用法: python3 poster.py <4:3 底图> ：输出项目根目录的 B站封面.png、B站图标.png 与宽屏加载图
import sys, os, numpy as np
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
def grade(im, k=1.42):
    I = np.asarray(im, np.float32) / 255 * k; L = I.mean(2, keepdims=True); I = L + (I - L) * 1.10
    I = np.where(I > .70, .70 + (1 - np.exp(-(I - .70) / .30)) * .30, I); h, w = I.shape[:2]; y, x = np.mgrid[0:h, 0:w]
    v = 1 - .30 * np.clip((np.hypot((x - w * .46) / (w * .72), (y - h * .52) / (h * .72)) - .55) / .75, 0, 1); return Image.fromarray((np.clip(I * v[..., None], 0, 1) * 255).astype(np.uint8))
b = Image.open(sys.argv[1]).convert('RGB'); g = grade(b)
g.resize((1200, 900), Image.LANCZOS).save(R + '/B站封面.png', optimize=True)
w, h = b.size; s = int(h * .72); x = int(w * .068); y = int(h * .19); g.crop((x, y, x + s, y + s)).resize((512, 512), Image.LANCZOS).save(R + '/B站图标.png', optimize=True)
g.resize((1600, 1200), Image.LANCZOS).save(R + '/bili/src/boot-wide.jpg', quality=82, optimize=True, progressive=True)
