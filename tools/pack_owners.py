"""owners 摆放结果 + 附近内饰表面的受光 -> game/detail/owners.js
python3 -I pack_owners.py <place_owners 输出目录> <game 目录>"""
import sys, json, struct, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
D, G = sys.argv[1:3]; DIR = dict(sedan=G+'/cabin/assets/', suv=G+'/suvin/assets/', sport=G+'/sportin/assets/'); OUT = {}
for car, I in DIR.items():
    L = (2**(np.asarray(Image.open(I+'int_light.jpg').convert('RGB'), np.float32)/255*9)-1)/8
    b = open(I+'iprobe.bin', 'rb').read(); n = struct.unpack('<I', b[:4])[0]; h = json.loads(b[4:4+n]); o = 4+n; dt = {1: '<u2', 2: '<i2', 3: '<u4'}; A = [np.frombuffer(b, dt[t], l, o+off) for t, off, l in h['buf']]
    P = A[0].reshape(-1, 4)[:, :3]/65535*h['scl']+np.array(h['org']); N = A[1].reshape(-1, 4)[:, :3]/32767; U = A[2].reshape(-1, 2)/65535; H = L.shape[0]; C = L[np.clip(((1-U[:, 1])*H).astype(int), 0, H-1), np.clip((U[:, 0]*H).astype(int), 0, H-1)]; up = N[:, 1] > .35; T = cKDTree(P[up]); C = C[up]
    def lit(p): dd, ii = T.query(np.array(p)+[0, .02, 0], k=24); w = np.exp(-(dd/.09)**2)+1e-6; return [round(float(x), 4) for x in (C[ii]*w[:, None]).sum(0)/w.sum()]
    old = json.load(open(I+'plit.json')); chk = [lit(p['p']) for p in h['props']]; print(car, '与原受光的偏差', round(float(np.abs(np.array(old)-np.array(chk)).max()), 4))
    OUT[car] = {n: [{**{('sa' if k == 's' else k): v for k, v in e.items()}, 'e': lit(e['p'])} for e in json.load(open(f'{D}/{car}_{n}.json'))] for n in (1, 2, 3)}
# 这几件躺在中控上，归中控那一站捡：要是留给副驾那站，刷中控时它们还杵在台面上
for c, n, i, z in [('sedan', 2, 'cookie_box', 'pseat'), ('sedan', 3, 'fries', 'pseat'), ('sport', 2, 'golf_ball', 'dash_p'), ('sport', 3, 'tissue', 'dash_p')]:
    e = [e for e in OUT[c][n] if e['id'] == i and e['zone'] == z]; assert len(e) == 1, (c, n, i); e[0]['zone'] = 'console'
row = lambda e: json.dumps(e, ensure_ascii=False, separators=(',', ':'))
s = '// 自动生成（tools/pack_owners.py）：每种颜色的车主各自落下的东西。p/q 位姿，e 附近受光，h/s/v 换色\nexport const OWNERS = {\n'+''.join(f"  {c}: {{\n"+''.join(f"    {n}: [\n"+''.join('      '+row(e)+',\n' for e in L)+'    ],\n' for n, L in d.items())+'  },\n' for c, d in OUT.items())+'};\n'
open(G+'/detail/owners.js', 'w').write(s); print(len(s)//1024, 'KB')
