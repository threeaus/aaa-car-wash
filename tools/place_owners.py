"""按 owners.py 的名单自动摆放：从该站点机位能看到的朝上表面里随机取落点，落下、找重心最低的静止姿态，
再按「撑得住、不穿插、机位里看得见、不挡先放的东西」打分取优。只落在车身固定部分，不放门上和箱盖上。
Blender -b --factory-startup --python place_owners.py -- <source/v2> <车> <颜色> <输出 json> [种子]"""
import bpy, sys, os, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from mathutils import Vector as V3, Matrix, Euler
from mathutils.bvhtree import BVHTree
from owners import R as OWN
SRC, CAR, N, OUT, *S_ = sys.argv[sys.argv.index('--')+1:]; N = int(N); rng = np.random.default_rng(int(S_[0]) if S_ else 7+N*13+len(CAR)); ov_ = json.loads(S_[1]) if len(S_) > 1 else {}
J = lambda f: json.load(open(f'{SRC}/{f}_{CAR}.json')); meta = J('meta'); ST = J('stations'); ST = ST.get('stations', ST) if isinstance(ST, dict) else ST; ST = {s['id']: s for s in ST}
def lib(f, ok):
    with bpy.data.libraries.load(f) as (a, b): b.objects = [n for n in a.objects if ok(n)]
    return [o for o in b.objects if o and o.type == 'MESH']
PR = {}
for c in ('sedan', 'sport', 'suv'):
    for o in lib(f'{SRC}/props_{c}.blend', lambda n: n.startswith('prop__')): PR[o.name[6:]] = o
def openm(g): h = meta['hinge'][g]; T = Matrix.Translation(V3(h['o'])); return T@Matrix.Rotation(math.radians(h['deg']), 4, V3(h['axis']).normalized())@T.inverted()
soup = {}
for o in lib(f'{SRC}/int_{CAR}.blend', lambda n: n.startswith('int__'))+lib(f'{SRC}/ext_{CAR}.blend', lambda n: '__' in n and not n.startswith(('prop__', 'int__')) and n.split('__')[1] not in ('glass', 'lens', 'lampglass')):
    p = o.name.split('.')[0].split('__'); g = p[1] if p[0] == 'int' else p[0]; g = g if g in ('doorFL', 'trunk') else 'body'
    for k, M in ([('body', None)] if g == 'body' else [('open', openm(g)), ('shut', None)]):
        V, F = soup.setdefault(k, ([], [])); n = len(V); V.extend(((M@v.co) if M else v.co)[:] for v in o.data.vertices); F.extend([n+i for i in q.vertices] for q in o.data.polygons)
T = {k: BVHTree.FromPolygons(*v) for k, v in soup.items()}; DN = V3((0, 0, -1)); placed = []; out = []
def cam(s):
    p = np.array(s['pos'], float); f = np.array(s['target'], float)-p; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); return p, f, r, np.cross(r, f), math.tan(math.radians(s.get('fov') or 66)/2)
def ndc(C, q): p, f, r, u, t = C; d = q-p; z = d@f; return np.stack([d@r/z/(t*.47), d@u/z/t], -1), z
def hit(o, d, extra=()):   # 最近的遮挡
    b = None
    for k, t in [('body', T['body']), ('open', T['open'])]+[('prop', q['t']) for q in extra]:
        h = t.ray_cast(o, d)
        if h[0] is not None and (b is None or h[3] < b[3]): b = (h[0], h[1], k, h[3])
    return b
def shown(C, W, own, extra):
    p = V3(C[0]); q, z = ndc(C, W); n = 0
    for w, a, zz in zip(W, q, z):
        if zz < .1 or abs(a[0]) > .9 or a[1] < -.80 or a[1] > .74: continue
        d = V3(w)-p; L = d.length; d /= L; h = own.ray_cast(p, d); b = hit(p, d, extra); n += (b is None or (h[0] is not None and h[3] <= b[3]+1e-4))
    return n/len(W)
ZR = {'sedan': {'wheel': (.8, 9), 'trunkL': (0, .5), 'trunkR': (0, .5), 'foot': (0, .35)}, 'sport': {'foot_d': (0, .3), 'foot_p': (0, .3), 'seat_d': (.2, .40), 'seat_p': (.2, .42), 'frunk_l': (0, .6), 'frunk_r': (0, .6)},
      'suv': {'wheel': (1.1, 9), 'foot': (0, .75), 'pfoot': (0, .75), 'cargo': (0, 1), 'cargoL': (0, 1), 'cargoR': (0, 1)}}[CAR]   # 落点高度范围：不停在门槛、箱口边沿上
fails = []; GRP = lambda z: 'bay' if ST[z]['group'] == 'trunk' else 'cab'; NO = {'sedan': ('door', 'doorF', 'lidL', 'lidR', 'rdoor', 'rdoorR'), 'sport': ('door', 'hood', 'roof', 'sill', 'door_p'), 'suv': ('door', 'doorlow', 'gateA', 'gateB', 'rdoorL', 'rdoorR')}[CAR]
# 名单上的站点放不下就换同一舱里东西最少的站点
todo = [(it, 0) for it in OWN[CAR][N]]
while todo:
    it, turn = todo.pop(0); pid, zone, pre, *o_ = it; opt = o_[0] if o_ else {}; o = PR[pid]; V = np.array([v.co[:] for v in o.data.vertices]); F = [tuple(p.vertices) for p in o.data.polygons]; C = cam(ST[zone]); size = np.ptp(V, axis=0); big = max(size)
    soft = pid in ('blanket', 'necktie', 'leash', 'tow_rope', 'trail_map', 'contract', 'tickets', 'cards', 'umbrella', 'chair_bag', 'golf_bag', 'backpack', 'shovel', 'branch', 'skateboard'); lim = math.radians(opt.get('lim', 14 if big > .25 else 9)); B0 = Euler([math.radians(a) for a in (pre or (0, 0, 0))]).to_matrix()
    ix = np.unique(np.r_[rng.permutation(len(V))[:260], *[np.argsort(V@d)[-2:] for d in rng.normal(0, 1, (60, 3))]]); P = V[ix]; com = (V.max(0)+V.min(0))/2
    # 落点：画面里朝上的面
    K = []; tries = 0; lid = zone in ('trunkL', 'trunkR', 'frunk_l', 'frunk_r', 'cargo', 'cargoL', 'cargoR')
    while len(K) < (46 if big < .3 else 150) and tries < 6000:
        tries += 1; x, y = rng.uniform(-.78, .78), rng.uniform(-.74, .56); d = C[1]+C[2]*x*C[4]*.47+C[3]*y*C[4]; d /= np.linalg.norm(d); h = hit(V3(C[0]), V3(d))
        if h and h[2] == 'body' and h[1].z*(1 if h[1].dot(V3(d)) < 0 else -1) > .72 and .15 < h[3] < 2.6 and ZR.get(zone, (0, 9))[0] < h[0].z < min(ZR.get(zone, (0, 9))[1], 1.25 if CAR != 'suv' else 1.45): K.append(np.array(h[0]))
    near0 = [q for q in placed]; best = None; ntry = 0
    def ev(M, xy, z0, near, pts):
        Q = pts@np.array(M).T; Q = Q+[*xy, z0-Q[:, 2].min()]; m = 9.
        for q in Q:
            v = V3(q)
            for t in near:
                h = t.ray_cast(v, DN, 2.)
                if h[0] is not None and h[3] < m: m = h[3]
        return Q, m
    for c in K:
        # 落点上方到第一个遮挡之间才有空间
        up = T['body'].ray_cast(V3(c)+V3((0, 0, .01)), V3((0, 0, 1)), 2.); top = min(up[3] if up[0] is not None else 2., 2.); yaw = math.radians(opt['yaw']) if 'yaw' in opt else rng.uniform(0, 6.283); M = Matrix.Rotation(yaw, 3, 'Z')@B0; hgt = np.ptp((P@np.array(M).T)[:, 2])
        if top < hgt+.03: continue
        near = [T['body']]+[q['t'] for q in near0 if math.hypot(q['c'][0]-c[0], q['c'][1]-c[1]) < q['r']+big/2]; z0 = c[2]+min(top-hgt-.012, .30); xy = c[:2]-((np.array(M)@com)[:2]); sub = P[::3]
        a = [0., 0.]; cz = lambda a, pts: (lambda M1: (lambda r: (-(r[1])+(np.array(M1)@com)[2]-(pts@np.array(M1).T)[:, 2].min(), M1))(ev(M1, xy, z0, near, pts)))(Matrix.Rotation(a[0], 3, 'X')@Matrix.Rotation(a[1], 3, 'Y')@M)
        b = cz(a, sub)[0]; st = .10
        while st > .012:
            mv = False
            for dx, dy in ((st, 0), (-st, 0), (0, st), (0, -st)):
                t = [a[0]+dx, a[1]+dy]
                if math.hypot(*t) > lim: continue
                e = cz(t, sub)[0]
                if e < b-2e-5: a, b, mv = t, e, True; break
            if not mv: st *= .5
        M = Matrix.Rotation(a[0], 3, 'X')@Matrix.Rotation(a[1], 3, 'Y')@M; Q, m = ev(M, xy, z0, near, P)
        if m > .32: continue
        z = z0-(P@np.array(M).T)[:, 2].min()-m-.0025; pos = np.array([*xy, z]); W = P@np.array(M).T+pos; cw = np.array(M)@com+pos
        # 支撑：接触点要围住重心
        A = []
        for q in W:
            for t in near:
                h = t.ray_cast(V3(q)+V3((0, 0, .006)), DN, .02)
                if h[0] is not None: A.append(math.atan2(q[1]-cw[1], q[0]-cw[0])); break
        if len(A) < 3: continue
        A = np.sort(A); gap = np.max(np.diff(np.r_[A, A[0]+2*math.pi]))
        if gap > math.radians(200): continue
        a_, zz = ndc(C, cw[None]); a_ = a_[0]
        if abs(a_[0]) > .66 or a_[1] < -.58 or a_[1] > .50: continue
        full = V@np.array(M).T+pos; own = BVHTree.FromPolygons([V3(v) for v in full+[0, 0, .004]], F); ov = len(own.overlap(T['body'])); op = sum(len(own.overlap(q['t'])) for q in near0); lx = len(own.overlap(T['shut']))+len(own.overlap(T['open'])) if lid else len(own.overlap(T['open'])); 
        if ov > (60 if soft else 14) or op > (12 if soft else 3) or lx > 0: continue
        own = BVHTree.FromPolygons([V3(v) for v in full], F); vis = shown(C, W[rng.permutation(len(W))[:60]], own, near0); ntry += 1
        if vis < .42: continue
        block = min([1]+[shown(C, q['w'], q['t'], [r for r in near0 if r is not q]+[dict(t=own)])/max(q['v'], .01) for q in near0 if q['zone'] == zone])
        if block < .75: continue
        s = 1.6*vis-.95*math.hypot(a_[0]-.0, (a_[1]+.08)*1.2)-.9*math.hypot(*a)/max(lim, .01)*.4-ov*.01+.35*rng.random()-(.25*max(0, gap-2.4))-.12*max(0, .22-min([9]+[math.hypot(*(q['c'][:2]-cw[:2])) for q in near0 if q['zone'] == zone]))*10
        if best is None or s > best[0]: best = (s, M, pos, full, own, vis, ov, op, a_, cw)
    if not best:
        print('LOG   换地方', pid, zone, '落点', len(K), '过几何', ntry); cnt = lambda z: sum(q['zone'] == z for q in placed)+sum(t[0][1] == z for t in todo); alt = sorted([z for z in ST if z != zone and z not in NO and not ST[z].get('optional') and GRP(z) == GRP(OWN[CAR][N][[i[0] for i in OWN[CAR][N]].index(pid)][1])], key=lambda z: (cnt(z), rng.random()))
        if turn < 6 and turn < len(alt): todo.insert(0, ((pid, alt[turn], pre, opt), turn+1))
        else: fails.append(pid)
        continue
    s, M, pos, full, own, vis, ov, op, a_, cw = best; q = M.to_quaternion(); placed.append(dict(t=own, c=cw, r=big/2, zone=zone, w=full[rng.permutation(len(full))[:60]], v=vis, id=pid)); e = dict(id=pid, zone=zone, p=[round(float(pos[0]), 4), round(float(pos[2]), 4), round(-float(pos[1]), 4)], q=[round(float(x), 5) for x in (q[1], q[3], -q[2], q[0])])
    for k in 'hv':
        if k in opt: e[k] = opt[k]
    if 's' in opt: e['sa'] = opt['s']
    out.append(e); print('LOG', f'{pid:<13}{zone:<9} ndc {a_[0]:+.2f},{a_[1]:+.2f} 可见 {vis:.2f} 穿 {ov}/{op} 高 {full[:, 2].min():.3f}..{full[:, 2].max():.3f} 分 {s:.2f}')
json.dump(out, open(OUT, 'w'), ensure_ascii=False); print('LOG 完成', CAR, N, len(out), '件，未放下', fails)
