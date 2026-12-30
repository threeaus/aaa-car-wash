"""跑车内饰 · 站点生成与检查：补过渡点、净空、转角、覆盖率
  blender -b --factory-startup --python int_sport_check.py -- <车目录> <int.blend>
输入 STATIONS（本文件），输出 <车目录>/stations.json；via 写在“到达站”上，表示从上一站走到它要经过的点"""
import bpy, sys, os, json, math, random
import numpy as np
from mathutils import Vector as V3, Matrix
from mathutils.bvhtree import BVHTree
D, INT = sys.argv[sys.argv.index('--')+1:][:2]; meta = json.load(open(D+'/meta.json')); ASP = 9/19.5
S = lambda id, name, group, pos, target, fov, covers, need=None, via=(): dict(id=id, name=name, group=group, pos=pos, target=target, fov=fov, covers=covers, need_open=need, via=[dict(pos=p, target=t) for p, t in via])
STATIONS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'int_sport_stations.json')))
def rot(g): h = meta['hinge'][g]; T = Matrix.Translation(V3(h['o'])); return T@Matrix.Rotation(math.radians(h['deg']), 4, V3(h['axis']))@T.inverted()
bpy.ops.wm.open_mainfile(filepath=D+'/ext_sport.blend')
with bpy.data.libraries.load(INT) as (a, b): b.objects = [o for o in a.objects if o.startswith('int__')]
V = []; T = []; own = []; hd = []
for o in list(bpy.data.objects):
    if o.type != 'MESH': continue
    g, m = o.name.split('__')[:2]; k = m if g == 'int' else g; M = rot(k) if k in ('doorFL', 'trunk') else Matrix(); n = len(V); V += [(M@v.co)[:] for v in o.data.vertices]
    for p in o.data.polygons: T.append([n+i for i in p.vertices]); own.append((g+'__'+m, o.data.materials[p.material_index].name.split('.')[0] if g == 'int' else m)); 
bvh = BVHTree.FromPolygons(V, T); Vn = np.array(V)
gi = [i for i, o in enumerate(own) if o[1] != 'glass']; glass = BVHTree.FromPolygons(V, [T[i] for i in gi])   # 视线可穿玻璃
def near(p): h = bvh.find_nearest(V3(p)); return h[3], own[h[2]]
def ang(a, b): return math.degrees(V3(a).angle(V3(b)))
def lerp(a, b, t): return [x+(y-x)*t for x, y in zip(a, b)]
rnd = lambda v: [round(float(x), 4) for x in v]
out = []; bad = 0
for i, s in enumerate(STATIONS):
    s = dict(s); man = [(v['pos'], v['target']) for v in s.pop('via', [])]
    if i:
        a = STATIONS[i-1]; pts = [(a['pos'], a['target'])]+man+[(s['pos'], s['target'])]; full = [pts[0]]
        for (p, q), (r, u) in zip(pts, pts[1:]):
            d0, d1 = V3(q)-V3(p), V3(u)-V3(r); L0, L1 = d0.length, d1.length; th = d0.angle(d1); n = max(1, math.ceil(math.degrees(th)/44), math.ceil((V3(r)-V3(p)).length/.69)); ax = d0.cross(d1)
            for k in range(1, n+1): t = k/n; dr = (Matrix.Rotation(th*t, 3, ax)@d0.normalized() if ax.length > 1e-6 else d0.normalized()); pp = V3(lerp(p, r, t)); full.append((rnd(pp), rnd(pp+dr*(L0+(L1-L0)*t))) if k < n else (r, u))
        via = [dict(pos=rnd(p), target=rnd(t)) for p, t in full[1:-1]]
        mn = 9; w = None
        for (p, q), (r, u) in zip(full, full[1:]):
            for k in range(25):
                x = lerp(p, r, k/24); d = near(x)
                if d[0] < mn: mn = d[0]; w = (rnd(x), d[1])
        st = max((V3(b[0])-V3(a_[0])).length for a_, b in zip(full, full[1:])); sa = max(ang(V3(a_[1])-V3(a_[0]), V3(b[1])-V3(b[0])) for a_, b in zip(full, full[1:])); fl = '' if mn >= .06 and st <= .7 and sa <= 45 else '  <<<'; bad += bool(fl)
        print(f"LOG {a['id']:>9}->{s['id']:<9} via {len(via)} 净空 {mn*100:.1f}cm 步 {st:.2f} 角 {sa:.0f}° {w if mn < .075 else ''}{fl}")
        if via: s['via'] = via
    d = near(s['pos']); print(f"LOG   站 {s['id']} 净空 {d[0]*100:.1f}cm {d[1] if d[0] < .1 else ''}"); out.append(s)
json.dump(out, open(D+'/stations.json', 'w'), ensure_ascii=False, indent=1)
# 覆盖率：面心可见且在画面内；“可达”= 从任一站点机位全向能看到
fa = np.array([np.mean([V[k] for k in t], 0) for t in T]); fn = np.array([np.cross(np.subtract(V[t[1]], V[t[0]]), np.subtract(V[t[2]], V[t[0]])) for t in T]); ar = np.linalg.norm(fn, axis=1)/2; fn /= np.maximum(ar[:, None]*2, 1e-12); I = [i for i, o in enumerate(own) if o[0].startswith('int__')]; seen = {}; reach = {}
extra = [((x, y, z)) for x in (-.35, 0, .35, .62) for y in (-.45, -.15) for z in (.75, .95)]+[(1.3, .1, 1.), (0, -2.7, 1.3), (0, -2.6, .75)]
def vis(p, i):
    d = V3(fa[i])-V3(p); l = d.length
    if np.dot(fn[i], d) > -.05*l: return False
    h = glass.ray_cast(V3(p), d/l, l-.004); return h[0] is None
for s in out:
    P = V3(s['pos']); f = (V3(s['target'])-P).normalized(); r = f.cross(V3((0, 0, 1))).normalized(); u = r.cross(f); tv = math.tan(math.radians(s['fov']/2)); th = tv*ASP; s['n'] = 0; aa = 0
    d = fa-np.array(P); z = d@np.array(f); ok = (z > .02) & (np.abs(d@np.array(r)) < z*th) & (np.abs(d@np.array(u)) < z*tv); W = 24; H = 52; hit = 0
    for a_ in range(W):   # 画面内容占比：内饰像素
        for b_ in range(H): dr = f+r*((a_+.5)/W*2-1)*th+u*((b_+.5)/H*2-1)*tv; h = glass.ray_cast(P, dr); hit += bool(h[0] and own[gi[h[2]]][0].startswith('int__'))
    for i in I:
        if ok[i] and vis(P, i): seen.setdefault(i, s['id']); aa += ar[i]
    print(f"LOG   画面 {s['id']:<9} 内饰占比 {hit/W/H*100:.0f}%  面积 {aa:.2f} m2"); s.pop('n')
for p in [s['pos'] for s in out]:
    for i in I:
        if i not in reach and vis(p, i): reach[i] = 1
A = sum(ar[i] for i in reach); B = sum(ar[i] for i in reach if i in seen); print('LOG 覆盖率(站点机位可见面)', round(B/A*100, 1), '%', round(A, 2), 'm2')
def slot(i): n = V3(fn[i]); return bvh.ray_cast(V3(fa[i])+n*.002, n, .3 if n.z > .7 and fa[i][2] < .3 else .08)[0] is not None   # 面前 8 cm 内有遮挡 = 座椅与通道夹缝、座椅底下，工具伸不进
op = [i for i in reach if not slot(i)]; print('LOG 覆盖率(去掉夹缝/座椅底下)', round(sum(ar[i] for i in op if i in seen)/sum(ar[i] for i in op)*100, 1), '%', round(sum(ar[i] for i in op), 2), 'm2')
mi = {}
for i in op:
    if i not in seen: c = fa[i]; k = (own[i][0][5:], own[i][1], tuple(np.round(c/.25)*.25)); mi[k] = mi.get(k, 0)+ar[i]
for k, a in sorted(mi.items(), key=lambda q: -q[1])[:24]: print('LOG  缺', round(a*1e4), 'cm2', k[0], k[1], [float(x) for x in k[2]])
for p in extra:
    for i in I:
        if i not in reach and vis(p, i): reach[i] = 1
A = sum(ar[i] for i in reach); B = sum(ar[i] for i in reach if i in seen); print('LOG 覆盖率(任意位置可见面)', round(B/A*100, 1), '%  可达面积', round(A, 2), '未通过段', bad)
