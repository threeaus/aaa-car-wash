"""抹除 Poly Haven 贴图上的原有字样（同图补丁覆盖）。python3 -I props_phfix.py <ph3d 目录>；原图移到 orig/"""
import os, sys, shutil
os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import cv2, numpy as np
K = 1024/700
def patch(im, dst, src, fe=6):
    """dst/src: 左上角(x,y,w,h)；羽化覆盖"""
    x, y, w, h = [int(round(q*K)) for q in dst]; u, v = [int(round(q*K)) for q in src[:2]]; s = im[v:v+h, u:u+w].copy()
    s = s[::-1] if len(src) > 2 else s; m = np.zeros((h, w), 'f'); m[fe:-fe, fe:-fe] = 1; m = cv2.GaussianBlur(m, (0, 0), fe/2)
    m = m.reshape(h, w, *([1]*(im.ndim-2))); im[y:y+h, x:x+w] = im[y:y+h, x:x+w]*(1-m)+s*m; return im
def dome(im, c, r0, r1, a0, a1, turn):
    """圆顶 UV：把扇区换成同圈转过 turn 度的内容"""
    H, W = im.shape[:2]; Y, X = np.mgrid[:H, :W].astype('f'); dx, dy = X-c[0]*K, Y-c[1]*K; r = np.hypot(dx, dy)/K; a = np.degrees(np.arctan2(dy, dx)); t = np.radians(turn); ca, sa = np.cos(t), np.sin(t)
    q = cv2.remap(im, (c[0]*K+dx*ca-dy*sa).astype('f'), (c[1]*K+dx*sa+dy*ca).astype('f'), cv2.INTER_LINEAR); sm = lambda x, a, b: np.clip((x-a)/(b-a), 0, 1)
    m = sm(r, r0, r0+4)*sm(r, r1, r1-3)*sm((a-a0) % 360, 0, 9)*sm((a1-a) % 360, 0, 9)*(((a-a0) % 360) < (a1-a0)); m = m.reshape(H, W, *([1]*(im.ndim-2))); return (im*(1-m)+q*m).astype(im.dtype)
def lpg(im):
    im = patch(im, (438, 166, 84, 76), (438, 322, 1), 5); return dome(dome(im, (452, 551), 16, 146, 0, 100, 150), (452, 551), 44, 72, 250, 330, -120)
def boot(im): return patch(patch(im, (297, 25, 56, 35), (297, 66)), (435, 264, 56, 35), (385, 300))
root = sys.argv[1]
for n, fn, keys in (('small_lpg_tank', lpg, ('diff', 'rough', 'metal')), ('rubber_boots', boot, ('dirty',))):
    d = f'{root}/{n}/textures'; o = d+'/orig'; os.makedirs(o, exist_ok=True)
    for f in sorted(os.listdir(d)):
        if f.startswith('._') or 'nor' in f and n[0] == 's' or not any(k in f for k in keys) or not os.path.isfile(f'{d}/{f}'): continue
        if not os.path.exists(f'{o}/{f}'): shutil.copy(f'{d}/{f}', f'{o}/{f}')
        im = cv2.imread(f'{o}/{f}', cv2.IMREAD_UNCHANGED); cv2.imwrite(f'{d}/{f}', fn(im.copy()), [cv2.IMWRITE_JPEG_QUALITY, 97] if f.endswith('jpg') else []); print('phfix', f, im.shape, im.dtype)
