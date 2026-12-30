"""跑车内饰 · 杂物摆放：从高处落到表面，再转到重心最低的稳定姿态
  blender -b --factory-startup --python int_sport_props.py -- <props_sport.blend> <int.blend> <车目录>
输出 <车目录>/props_place.json；先摆的东西会成为后摆东西的支撑"""
import bpy, sys, json, math
import numpy as np
from mathutils import Vector as V3, Matrix, Euler
from mathutils.bvhtree import BVHTree
PB, INT, D = sys.argv[sys.argv.index('--')+1:][:3]; meta = json.load(open(D+'/meta.json'))
# id, 站点, x, y, 起落高度, 欧拉角°(先立起来再偏航), 允许自行倾倒的角度, 压入 mm
P = [
 ('milktea', 'console', 0, -.166, .80, (0, 0, 35), 0, 1),
 ('lipstick', 'console', .012, -.045, .60, (0, 0, 65), 6, .5),
 ('sunglasses', 'console', -.14, -.95, .90, (0, 0, 200), 10, .5),
 ('tickets', 'dash_p', -.42, -.92, .90, (0, 0, 25), 8, 1),
 ('burger', 'seat_d', .355, -.20, .60, (0, 0, 40), 14, 3),
 ('gum', 'seat_d', .40, -.36, .48, (0, 0, 10), 8, .5),
 ('high_heel', 'foot_d', .33, -.70, .40, (0, 0, 205), 10, 1),
 ('shopping_bag', 'seat_p', -.35, -.10, .80, (0, 0, 176), 22, 3),
 ('fries', 'seat_p', -.33, -.30, .62, (0, 0, 205), 14, 2),
 ('ring_light', 'foot_p', -.33, -.72, .36, (-118, 0, 20), 40, 2),
 ('energy_can', 'shelf', -.10, .398, 1.00, (0, 0, 92), 4, 1),
 ('headphones', 'seat_in', 0, .165, .64, (0, 0, 175), 10, 1),
 ('shoebox', 'frunk_l', -.156, -1.862, .80, (0, 0, 176), 5, 1),
 ('backpack', 'frunk_r', .194, -1.835, 1.00, (66, 0, -90), 25, 1),
 ('skateboard', 'frunk_l', -.02, -1.64, 1.00, (0, 0, 4), 25, 2),
]
bpy.ops.wm.open_mainfile(filepath=PB); PR = {o.name[6:]: o for o in bpy.data.objects if o.name.startswith('prop__')}
VV = []; TT = []
def push(me, M):
    n = len(VV); VV.extend((M@v.co)[:] for v in me.vertices); TT.extend([n+i for i in p.vertices] for p in me.polygons)
def openm(g): h = meta['hinge'][g]; T = Matrix.Translation(V3(h['o'])); return T@Matrix.Rotation(math.radians(h['deg']), 4, V3(h['axis']))@T.inverted()
for path, pre in ((INT, 'int__'), (D+'/ext_sport.blend', '')):
    with bpy.data.libraries.load(path) as (a, b): b.objects = [x for x in a.objects if x.startswith(pre)]
    for o in b.objects:
        if o and o.type == 'MESH' and not o.name.startswith('prop__') and not o.name.endswith('int__trunk'):
            g = o.name.split('__')[0]; push(o.data, openm(g) if g in ('doorFL', 'trunk') else (openm('trunk') if o.name.startswith('int__trunk') else (openm('doorFL') if o.name.startswith('int__doorFL') else Matrix())))
CV = []; CT = []   # 合上的箱盖，用来标出顶盖的道具
for o in [x for x in bpy.data.objects if x.name.startswith(('int__trunk', 'trunk__'))]+[x for x in bpy.data.meshes if 0]: n = len(CV); CV += [v.co[:] for v in o.data.vertices]; CT += [[n+i for i in p.vertices] for p in o.data.polygons]
LID = BVHTree.FromPolygons(CV, CT); DN, UP = V3((0, 0, -1)), V3((0, 0, 1)); out = []
for pid, zone, x, y, z0, e, lim, sink in P:
    o = PR[pid]; c = np.array([v.co for v in o.data.vertices]); tri = [list(p.vertices) for p in o.data.polygons]; mid = V3((c.max(0)+c.min(0))/2); sc = BVHTree.FromPolygons(VV, TT); sv = np.array(VV)
    st = c[np.random.default_rng(1).permutation(len(c))[:900]]; ext = np.concatenate([c[c[:, k].argsort()[[0, 1, -2, -1]]] for k in range(3)]); smp = np.concatenate([st, ext])
    base = Euler([math.radians(q) for q in e]).to_matrix()
    def drop(R, full=False):
        q = (c if full else smp)@np.array(R).T; m = np.array(R@mid); q = q-m+np.array((x, y, z0)); d = 9.
        for p in q:
            h = sc.ray_cast(V3(p), DN)
            if h[0]: d = min(d, h[3])
        if 1:   # 支撑面的顶点（压条、横杆这类细件）反向打道具
            allq = c@np.array(R).T-m+np.array((x, y, z0)); pb = BVHTree.FromPolygons([V3(v) for v in allq], tri); lo, hi = allq.min(0), allq.max(0); near = sv[(sv[:, 0] > lo[0]) & (sv[:, 0] < hi[0]) & (sv[:, 1] > lo[1]) & (sv[:, 1] < hi[1]) & (sv[:, 2] < lo[2]+.02)]
            for p in near:
                h = pb.ray_cast(V3(p), UP)
                if h[0]: d = min(d, h[3])
        return d
    best = (0, 0); R = base; dm = drop(R); step = 8.
    while lim and step > .4:
        mv = False
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            t = (best[0]+a*step, best[1]+b*step)
            if math.hypot(*t) > lim: continue
            R1 = Matrix.Rotation(math.radians(t[0]), 3, 'X')@Matrix.Rotation(math.radians(t[1]), 3, 'Y')@base; d1 = drop(R1)
            if d1 > dm+1e-4: best, R, dm, mv = t, R1, d1, True
        if not mv: step /= 2
    d = drop(R, True); m = R@mid; pos = V3((x, y, z0-d-sink/1000))-m; M = Matrix.Translation(pos)@R.to_4x4()
    q = np.array([(M@V3(v))[:] for v in c]); gap = [sc.ray_cast(V3(p)+V3((0, 0, .006)), DN)[3] for p in q]; touch = q[[g is not None and g < .0095 for g in gap]]; lift = BVHTree.FromPolygons([V3(v)+V3((0, 0, sink/1000+.001)) for v in q], tri); ov = len(lift.overlap(sc)); spread = (touch.max(0)-touch.min(0))[:2] if len(touch) else (0, 0)
    print('LOG', f'{pid:<13}{zone:<9} z {q[:,2].min():.3f}..{q[:,2].max():.3f} x {q[:,0].min():.2f}..{q[:,0].max():.2f} y {q[:,1].min():.2f}..{q[:,1].max():.2f} 倾 {best[0]:.0f},{best[1]:.0f} 接触 {len(touch)} 跨 {spread[0]:.2f}×{spread[1]:.2f} 抬起后交叉 {ov}')
    hits = 0
    if zone.startswith('frunk'):
        for v in q:
            r = LID.ray_cast(V3(v), UP); hits += r[0] is None
        print('LOG    关盖时高出箱盖的顶点', hits)
    qn = R.to_quaternion(); out.append(dict(id=pid, zone=zone, pos=[round(v, 4) for v in pos], quat=[round(v, 5) for v in qn], scale=1, **({'hide_when_closed': 'trunk'} if hits else {}))); push(o.data, M)
json.dump(out, open(D+'/props_place.json', 'w'), ensure_ascii=False, indent=1)
