"""中置跑车内饰 · 装配（Blender）
  blender -b --factory-startup --python int_sport_scene.py -- hf    <ext.blend> <hf.npz>
  blender ... -- build <ext.blend> <减面后的放样目录> <int_sport.blend>
放样件来自 int_sport_soft.py；硬质件复用 int_scene.py 的 lathe/box/tube/basis。"""
import bmesh, bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import int_scene as I, int_sport_mats as MT
from int_sport_ui import RECT
I.MATN = MT.MATN
lathe, tube, basis = I.lathe, I.tube, I.basis
V3 = Vector; T_ = Matrix.Translation

# ---------- 外壳采样 ----------
def hf(ext, out):
    bpy.ops.wm.open_mainfile(filepath=ext)
    def tree(f):
        V = []; T = []
        for o in bpy.data.objects:
            if o.type == 'MESH' and f(o.name): n = len(V); V += [v.co[:] for v in o.data.vertices]; T += [[n+i for i in p.vertices] for p in o.data.polygons]
        return BVHTree.FromPolygons(V, T)
    def cast(b, A, B, f, d):
        R = np.full((len(A), len(B)), np.nan, np.float32); s = [abs(k) for k in d]
        for i, a in enumerate(A):
            for j, c in enumerate(B):
                h = b.ray_cast(V3(f(a, c)), V3(d), 9)
                if h[0]: R[i, j] = sum(h[0][k]*s[k] for k in range(3))
        return R
    g = lambda a, b, s=.01: np.round(np.arange(a, b+s/2, s), 4)
    door = tree(lambda n: n.startswith('doorFL') and 'glass' not in n); body = tree(lambda n: n.startswith('body') and 'glass' not in n); gl = tree(lambda n: n == 'body__glass'); hood = tree(lambda n: n.startswith('trunk'))
    Y, Z, X, Y2, Y3 = g(-1.12, .42), g(.16, 1.12), g(-.8, .8), g(-1.5, .85), g(-2.35, -1.2); o = dict(dy=Y, dz=Z, x=X, y=Y2, y3=Y3)
    o['door'] = cast(door, Y, Z, lambda y, z: (.2, y, z), (1, 0, 0)); o['bodyL'] = cast(body, Y, Z, lambda y, z: (.2, y, z), (1, 0, 0))
    o['roof'] = cast(body, X, Y2, lambda x, y: (x, y, .9), (0, 0, 1)); o['wind'] = cast(gl, X, Y2, lambda x, y: (x, y, .70), (0, 0, 1))
    o['hood'] = cast(hood, X, Y3, lambda x, y: (x, y, .3), (0, 0, 1)); o['tub'] = cast(body, X, Y3, lambda x, y: (x, y, 1.), (0, 0, -1)); np.savez(out, **o); print('LOG hf saved')

# ---------- 硬质件 ----------
L = []
def P(o):
    L.extend(o if isinstance(o, list) else [o]); return o
def setuv(o, U):
    """逐 loop 写 uv1，并标记为整块占位打包"""
    (o.data.uv_layers.get('uv1') or o.data.uv_layers.new(name='uv1')).data.foreach_set('uv', np.asarray(U, np.float32).ravel()); o['rect'] = 1
def loops(o): me = o.data; vi = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); fi = np.repeat(np.arange(len(me.polygons)), [p.loop_total for p in me.polygons]); return vi, fi
def box(n, c, h, r, mat, mw=Matrix(), seg=2, group='cabin'):
    """倒角盒；UV 按纸盒展开，底面缩成 1/4"""
    o = I.box(n, c, h, r, mat, mw, seg, group); me = o.data; inv = mw.inverted(); q = np.array([(inv@v.co)-V3(c) for v in me.vertices]); vi, fi = loops(o); fc = np.array([q[list(p.vertices)].mean(0) for p in me.polygons])/np.array(h); nn = np.array([(inv.to_3x3()@p.normal)[:] for p in me.polygons]); ax = np.abs(nn).argmax(1); sg = np.sign(nn[np.arange(len(nn)), ax]); p = q[vi]; a, g = ax[fi], sg[fi]; hx, hy, hz = h; U = p[:, :2].copy()
    k = (a == 2) & (g < 0); U[k] = np.c_[hx+2.2*hz+.25*(p[k, 0]+hx), .25*p[k, 1]]; k = a == 0; U[k] = np.c_[g[k]*(hx+hz-p[k, 2]), p[k, 1]]; k = a == 1; U[k] = np.c_[p[k, 0], g[k]*(hy+hz-p[k, 2])]; setuv(o, U); return P(o)
def tb(n, pts, r, mat, seg=8, closed=False, sq=(1, 1), group='cabin'):
    o = tube(n, pts, r, mat, seg, closed, sq, group); m = len(pts); d = np.r_[0, np.cumsum([(V3(pts[(i+1) % m])-V3(pts[i])).length for i in range(m)])]; R_ = np.mean([r(t) for t in np.linspace(0, 1, 5)]) if callable(r) else r; st = 2*math.pi*R_*max(sq)/seg; vi, fi = loops(o); i, k = vi//seg, vi % seg; U = np.c_[d[i], k*st]; nf = (m if closed else m-1)*seg; q = fi < nf
    fi0, fk = fi//seg, fi % seg; w = q & (fk == seg-1) & (k == 0); U[w, 1] = seg*st; w = q & closed & (fi0 == m-1) & (i == 0); U[w, 0] = d[m]
    e = ~q; U[e] = np.c_[np.where(i[e] == 0, -R_*1.3, d[m-1]+R_*1.3)+R_*np.cos(2*math.pi*k[e]/seg), seg*st/2+R_*np.sin(2*math.pi*k[e]/seg)]; setuv(o, U); return P(o)
def la(n, prof, mat, seg=32, mw=Matrix(), deg=40, group='cabin'):
    """回转体：截面须按 外侧自下而上→顶→内侧 走向；自带规整 UV"""
    V = []; F = []; MI = []; U = []; rs = [p[0] for p in prof]; sl = np.r_[0, np.cumsum([math.dist(prof[i][:2], prof[i+1][:2]) for i in range(len(prof)-1)])]; idx = []; Rm = max(rs)
    for r, z, *_ in prof:
        if r < .001: idx.append([len(V)]*seg); V.append(tuple(mw@V3((0, 0, z))))
        else: idx.append([len(V)+k for k in range(seg)]); V += [tuple(mw@V3((r*math.cos(2*math.pi*k/seg), r*math.sin(2*math.pi*k/seg), z))) for k in range(seg)]
    disc = len(prof) == 2 and rs[-1] < .001
    for i in range(len(prof)-1):
        m = prof[i][2] if len(prof[i]) > 2 else mat
        for k in range(seg):
            k2 = (k+1) % seg; f = [(idx[i][k], (k, i)), (idx[i][k2], (k+1, i)), (idx[i+1][k2], (k+1, i+1)), (idx[i+1][k], (k, i+1))]
            if rs[i] < .001: f = [f[0], f[2], f[3]]
            elif rs[i+1] < .001: f = f[:3]
            F.append(tuple(a for a, _ in f)); MI.append(MT.MATN.index(m)); U += [(rs[b]*math.cos(2*math.pi*a/seg), rs[b]*math.sin(2*math.pi*a/seg)) if disc else (a*2*math.pi*Rm/seg, sl[b]) for _, (a, b) in f]
    o = I.obj(n, V, F, MI, group=group); o.data.set_sharp_from_angle(angle=math.radians(deg)); setuv(o, U); return P(o)
def griduv(o, rows, seg, d, circ, closed):
    """rows×seg 的管状网格：u=沿长度 d[row]，v=绕周"""
    vi, fi = loops(o); i, k = vi//seg, vi % seg; U = np.c_[np.asarray(d)[i], k*circ/seg]; r, c = fi//seg, fi % seg; w = (c == seg-1) & (k == 0); U[w, 1] = circ
    if closed: w = (r == rows-1) & (i == 0); U[w, 0] = d[rows]
    setuv(o, U)
def rdp(P_, e):
    """折线抽稀"""
    P_ = np.asarray(P_, float); a, b = P_[0], P_[-1]; d = b-a; L_ = np.linalg.norm(d); h = np.linalg.norm(P_-a, axis=1) if L_ < 1e-9 else np.linalg.norm(np.cross(P_-a, d/L_), axis=1); i = int(h.argmax()); return [a, b] if h[i] < e or len(P_) < 3 else rdp(P_[:i+1], e)[:-1]+rdp(P_[i:], e)
def rrect(hx, hy, r, k=5):
    R = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for j in range(k): a = math.radians(a0+90*j/(k-1)); R.append((sx*(hx-r)+r*math.cos(a), sy*(hy-r)+r*math.sin(a)))
    return R
def ui(n, key, hx, hy, r, mat, mw, group='cabin', z=0., flipu=False):
    """圆角矩形发光面，quilt=(u,v,0)"""
    p = rrect(hx, hy, r); u0, v0, u1, v1 = RECT[key]; V = [mw@V3((x, y, z)) for x, y in p]+[mw@V3((0, 0, z))]; k = len(p); o = I.obj(n, [tuple(v) for v in V], [(i, (i+1) % k, k) for i in range(k)], [MT.MATN.index(mat)]*k, group=group)
    q = np.array([[u0+(u1-u0)*(.5+x/hx/2), v0+(v1-v0)*(.5+y/hy/2), 0] for x, y in p+[(0, 0)]], np.float32)
    if flipu: q[:, 0] = u0+u1-q[:, 0]
    I.qat(o, q, np.full((k+1, 3), .2)); vi, _ = loops(o); setuv(o, np.array(p+[(0, 0)])[vi]); L.append(o); return o
def plate(n, outer, holes, mw, mat, group='cabin', th=.002):
    """带圆孔/异形孔的面板（三角填充 + 倒边）"""
    bm = bmesh.new(); E = []
    for lp in [outer]+holes: v = [bm.verts.new((x, y, 0)) for x, y in lp]; E += [bm.edges.new((v[i], v[(i+1) % len(v)])) for i in range(len(v))]
    bmesh.ops.triangle_fill(bm, edges=E, use_beauty=True, use_dissolve=False); F = bm.faces[:]
    for f in F:
        if f.normal.z < 0: f.normal_flip()
    top = [e for e in bm.edges if e.is_boundary]; r = bmesh.ops.extrude_edge_only(bm, edges=top); vs = [v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)]
    for v in vs: v.co.z -= th
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); 
    if sum(f.normal.z for f in F) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    ce = [v.co.copy() for v in bm.verts]; bm.verts.index_update()
    for v in bm.verts: v.co = mw@v.co
    me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free()
    for m in I.M: me.materials.append(m)
    me.polygons.foreach_set('material_index', np.full(len(me.polygons), MT.MATN.index(mat), np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.set_sharp_from_angle(angle=math.radians(35)); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); o['group'] = group; vi, fi = loops(o); q = np.array([c[:] for c in ce]); ct = q[:, :2].mean(0); d = q[:, :2]-ct; d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6); setuv(o, (q[:, :2]-d*q[:, 2:3])[vi]); L.append(o); return o
def ribbon(n, pts, nrm, w, e, mat, group='cabin'):
    """扁带：沿 pts 扫掠，nrm 为带面法线"""
    pts = [V3(p) for p in pts]; V = []; F = []; cs = [(-1, 0), (-.94, 1), (.94, 1), (1, 0), (.94, -1), (-.94, -1)]
    for i, p in enumerate(pts):
        t = (pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]).normalized(); nn = V3(nrm(i/(len(pts)-1)) if callable(nrm) else nrm); nn = (nn-t*nn.dot(t)).normalized(); s = t.cross(nn); V += [tuple(p+s*a*w/2+nn*b*e/2) for a, b in cs]
    for i in range(len(pts)-1): F += [(i*6+k, i*6+(k+1) % 6, i*6+6+(k+1) % 6, i*6+6+k) for k in range(6)]
    F += [tuple(range(6)), tuple((len(pts)-1)*6+k for k in range(6))[::-1]]
    o = I.obj(n, V, F, [MT.MATN.index(mat)]*len(F), group=group); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.set_sharp_from_angle(angle=math.radians(50)); d = np.r_[0, np.cumsum([(pts[i+1]-pts[i]).length for i in range(len(pts)-1)])]; vi, fi = loops(o); i, k = vi//6, vi % 6; vv = np.array([0, .05, .95, 1, 1.95, 1.05])[k]*w; q = (fi % 6 == 5) & (k == 0) & (fi < (len(pts)-1)*6); vv[q] = 2*w; q = (fi % 6 == 4) & (k == 4) & (fi < (len(pts)-1)*6); setuv(o, np.c_[d[i], vv]); L.append(o); return o
def both(f):
    """左右各做一遍；f(sd, group)"""
    f(1, 'doorFL'); f(-1, 'cabin')
def screw(c, n, r=.0055, mat='chrome', group='cabin'):
    mw = basis(c, n); la('screw', [(r, -.001), (r*.90, .0019), (r*.48, .0020), (r*.42, .0006), (.0001, .0006)], mat, 8, mw, 40, group)
CONY, CONZ = [-.690, -.60, -.50, -.38, -.22, 0, .16, .335], [.618, .590, .548, .512, .492, .482, .480, .482]
def pchip(x, X, Y):
    """与 scipy PchipInterpolator 一致的单调插值（Blender 内无 scipy）"""
    X, Y = np.array(X), np.array(Y); h = np.diff(X); m = np.diff(Y)/h; d = np.zeros(len(X))
    for k in range(1, len(X)-1):
        if m[k-1]*m[k] > 0: a, b = 2*h[k]+h[k-1], h[k]+2*h[k-1]; d[k] = (a+b)/(a/m[k-1]+b/m[k])
    def end(h0, h1, m0, m1): q = ((2*h0+h1)*m0-h0*m1)/(h0+h1); return 0 if q*m0 <= 0 else 3*m0 if m0*m1 <= 0 and abs(q) > 3*abs(m0) else q
    d[0] = end(h[0], h[1], m[0], m[1]); d[-1] = end(h[-1], h[-2], m[-1], m[-2]); i = int(np.clip(np.searchsorted(X, x)-1, 0, len(h)-1)); t = (x-X[i])/h[i]; return (1+2*t)*(1-t)**2*Y[i]+t*(1-t)**2*h[i]*d[i]+t*t*(3-2*t)*Y[i+1]+t*t*(t-1)*h[i]*d[i+1]
def conb(x, y, up=0.):
    """中央通道面上的局部系：x 朝车右(-X 观感为右)，y 朝车头"""
    z = pchip(y, CONY, CONZ); s = (pchip(y+.01, CONY, CONZ)-pchip(y-.01, CONY, CONZ))/.02; n = V3((0, -s, 1)).normalized(); yy = V3((0, -1, -s)).normalized(); xx = yy.cross(n); m = Matrix((xx, yy, n)).transposed().to_4x4(); m.translation = V3((x, y, z))+n*up; return m

def wheel():
    c = V3((.335, -.420, .738)); ax = V3((0, .925, .38)).normalized(); mw = basis(c, ax); R = .176
    # 平底轮廓
    n = 88; K = []
    for k in range(n):
        a = 2*math.pi*k/n; x, y = R*math.cos(a), R*.965*math.sin(a); y = max(y, -.136-.0*x); K.append((x, y))
    for _ in range(3): K = [tuple((K[i-1][j]+2*K[i][j]+K[(i+1) % n][j])/4 for j in (0, 1)) for i in range(n)]
    ang = [math.degrees(math.atan2(y, x)) % 360 for x, y in K]; seg = 16; V = []; F = []; MI = []; Q = []; E = []
    carb = lambda a: 58 < a < 122 or 236 < a < 304
    acc = np.r_[0, np.cumsum([math.dist(K[i], K[(i+1) % n]) for i in range(n)])]
    for i in range(n):
        x, y = K[i]; xp, yp = K[i-1]; xn, yn = K[(i+1) % n]; t = V3((xn-xp, yn-yp, 0)).normalized(); o = V3((t.y, -t.x, 0)); a = ang[i]; g = math.exp(-((min(abs(a-28), abs(a-152)))/17)**2)+.6*math.exp(-((min(abs(a-335), abs(a-205)))/22)**2); rr = .0140+.0026*g
        for k in range(seg):
            w = 2*math.pi*k/seg; e_ = .86; cx = math.copysign(abs(math.cos(w))**e_, math.cos(w)); sx = math.copysign(abs(math.sin(w))**e_, math.sin(w)); V.append(tuple(mw@(V3((x, y, 0))+o*cx*rr*1.02+V3((0, 0, 1))*sx*rr*1.12))); d = abs((k-seg/2+seg/2) % seg-seg/2)*(2*math.pi*rr/seg); Q.append((k*2*math.pi*rr/seg, acc[i], 0)); d2 = min(abs(math.radians((a-b+180) % 360-180))*R for b in (58, 122, 236, 304)); E.append((d if not carb(a) else .2, .2, 0))
    for i in range(n):
        for k in range(seg): F.append((i*seg+k, i*seg+(k+1) % seg, ((i+1) % n)*seg+(k+1) % seg, ((i+1) % n)*seg+k)); MI.append(MT.MATN.index('carbon' if carb(ang[i]) and carb(ang[(i+1) % n]) else 'suede'))
    o = I.obj('rim', V, F, MI); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); I.qat(o, np.array(Q), np.array(E)); griduv(o, n, seg, acc, 2*math.pi*.0155, True); L.append(o)
    def ring(a, r, w, mat):
        i = min(range(n), key=lambda q: abs((ang[q]-a+180) % 360-180)); x, y = K[i]; xn, yn = K[(i+1) % n]; xp, yp = K[i-1]; t = V3((xn-xp, yn-yp, 0)).normalized(); oo = V3((t.y, -t.x, 0)); pts = [mw@(V3((x, y, 0))+oo*math.cos(q)*.0143+V3((0, 0, 1))*math.sin(q)*.0157) for q in np.linspace(0, 2*math.pi, 20, endpoint=False)]; tb('rr', pts, r, mat, 6, True)
    for a in (58, 122, 236, 304): ring(a, .0011, 0, 'chrome')
    # 顶部红色回正标：包住轮圈的一段红带
    top = [i for i in range(n) if abs(ang[i]-90) < 5.2]; V = []; F = []; q = []; u0, v0, u1, v1 = RECT['red']; m_ = len(top)
    for i in top:
        x, y = K[i]
        for k in range(seg): w = 2*math.pi*k/seg; e_ = .86; cx = math.copysign(abs(math.cos(w))**e_, math.cos(w)); sx = math.copysign(abs(math.sin(w))**e_, math.sin(w)); V.append(tuple(mw@V3((x, y+cx*.0151, sx*.0165)))); q.append(((u0+u1)/2, (v0+v1)/2, 0))
    F = [(i*seg+k, i*seg+(k+1) % seg, (i+1)*seg+(k+1) % seg, (i+1)*seg+k) for i in range(m_-1) for k in range(seg)]; o = I.obj('mark', V, F, [MT.MATN.index('decal')]*len(F)); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); I.qat(o, np.array(q), np.full((len(q), 3), .2)); griduv(o, m_, seg, np.arange(m_)*.012, .1, False); L.append(o)
    # 辐条：左右宽扁碳翼 + 下方双辐
    def blade(p0, p1, w0, w1, d0, d1, mat='carbon', th=.0065):
        S = 12; V = []; F = []; p0, p1 = V3(p0), V3(p1); t = (p1-p0).normalized(); s = V3((-t.y, t.x, 0)); N = 12
        for i in range(S):
            f = i/(S-1); p = p0.lerp(p1, f); w = w0+(w1-w0)*(f*f*(3-2*f))-.004*math.sin(f*math.pi); z = d0+(d1-d0)*f
            for k in range(N): a = 2*math.pi*k/N; ca, sa = math.cos(a), math.sin(a); V.append(tuple(mw@(p+s*math.copysign(abs(ca)**.5, ca)*w+V3((0, 0, z+math.copysign(abs(sa)**.8, sa)*th)))))
        F = [(i*N+k, i*N+(k+1) % N, (i+1)*N+(k+1) % N, (i+1)*N+k) for i in range(S-1) for k in range(N)]; o = I.obj('spk', V, F, [MT.MATN.index(mat)]*len(F)); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); griduv(o, S, N, [(p1-p0).length*i/(S-1) for i in range(S)], 4*(w0+w1)/2, False); L.append(o)
    for s in (-1, 1):
        blade((s*.045, .002, 0), (s*(R-.006), .012, 0), .030, .021, .012, .002); blade((s*.020, -.035, 0), (s*.044, -.134, 0), .0125, .0095, .010, .002)
        # 拨片
        pd = [(s*x, y) for x, y in ((.060, .030), (.092, .052), (.128, .066), (.140, .052), (.137, .010), (.124, -.028), (.104, -.034), (.075, -.012))]; m2 = mw@T_((0, 0, -.026)); pl = pd if s > 0 else pd[::-1]; plate('pad', pl, [], m2, 'carbon', th=.004); plate('padb', [(x, y) for x, y in pl], [], m2@T_((0, 0, -.004))@Matrix.Rotation(0, 4, 'X'), 'carbon', th=.001); tb('padr', [m2@V3((x, y, -.002)) for x, y in pl], .0024, 'chrome', 6, True)
        ui('wbtn', 'wl' if s > 0 else 'wr', .036, .0135, .006, 'decal', mw@T_((s*.105, .008, .0155))@Matrix.Rotation(math.pi, 4, 'Z')@Matrix.Rotation(math.pi, 4, 'Z')); box('wbtb', (s*.105, .008, .0095), (.040, .0165, .0055), .004, 'piano', mw, 2)
        la('wkn', [(.0115, .006), (.0115, .018), (.0105, .0200), (.0080, .0205), (.0074, .0195), (.0001, .0195)], 'chrome', 22, mw@T_((s*.052, -.046, 0))); la('wknf', [(.0076, .0200), (.0001, .0200)], 'piping', 18, mw@T_((s*.052, -.046, 0)))
    # 中央盖：圆角三角盾形，皮面
    pts = [(math.cos(a)*(.052+.010*math.cos(3*(a+math.pi/2))), math.sin(a)*(.050+.010*math.cos(3*(a+math.pi/2)))) for a in np.linspace(0, 2*math.pi, 48, endpoint=False)]; prof = [(1.06, -.022), (1.08, .004), (1.05, .0115), (.97, .0168), (.86, .0190), (.60, .0205), (.30, .0212), (.02, .0214)]; V = [tuple(mw@V3((x*q, y*q, z))) for q, z in prof for x, y in pts]; F = [(i*48+k, i*48+(k+1) % 48, (i+1)*48+(k+1) % 48, (i+1)*48+k) for i in range(len(prof)-1) for k in range(48)]; o = I.obj('hub', V, F, [MT.MATN.index('leatherB')]*len(F)); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    dd = {0: .02, 1: .02, 2: .012, 3: .006, 4: 0., 5: .013, 6: .03, 7: .05}; I.qat(o, np.array([(dd[i], math.atan2(p[1], p[0])*.045, 0) for i in range(len(prof)) for p in pts]), np.array([(min(dd[i], .2) if 2 <= i <= 6 else .2, .2, 0) for i in range(len(prof)) for p in pts])); vi, _ = loops(o); al = [.115, .088, .078, .066, .056, .036, .017, .001]; setuv(o, np.array([(math.cos(2*math.pi*(v % 48)/48)*al[v//48], math.sin(2*math.pi*(v % 48)/48)*al[v//48]) for v in vi])); L.append(o)
    # 虚构徽记：两道斜杠
    for q in (-1, 1): box('emb', (q*.0062, 0, .0222), (.0026, .0125, .0011), .0009, 'chrome', mw@Matrix.Shear('XZ', 4, (0, 0))@Matrix.Rotation(-.42, 4, 'Z'), 1)
    # 转向柱罩 + 调节
    back = -ax; tb('col', [c+back*.022, c+back*.060, c+back*.14, c+back*.27], lambda t: .036+.018*min(1, t*2.2), 'plastic', 20, sq=(1.2, 1.0)); tb('colr', [c+back*.018, c+back*.024], .034, 'chrome', 24, sq=(1.18, 1.))
def cluster_and_center():
    # 仪表：独立薄屏，两端阳极氧化转轴，可翻折
    c = V3((.335, -.617, .826)); mw = basis(c, (0, .972, .235)); hx, hy = .131, .053
    box('cl', (0, 0, -.003), (hx, hy, .0085), .006, 'piano', mw, 3); ui('clf', 'cluster', hx-.006, hy-.005, .006, 'gauge', mw, z=.0060); tb('clr', [mw@V3((x, y, .0040)) for x, y in rrect(hx+.0008, hy+.0008, .007)], .0016, 'chrome', 6, True); box('clb', (0, 0, -.0135), (hx-.012, hy-.010, .005), .004, 'carbon', mw, 2)
    for s in (-1, 1):
        m2 = mw@T_((s*(hx+.010), 0, -.006))@Matrix.Rotation(math.pi/2, 4, 'Y')@T_((0, 0, -.0095)); la('piv', [(.0001, 0), (.0100, 0), (.0118, .0015), (.0118, .0075), (.0105, .0085), (.0105, .0105), (.0118, .0115), (.0118, .0175), (.0100, .019), (.0001, .019)], 'chrome', 22, m2, 30)
        for k in (.0035, .0155): la('pvg', [(.0121, k-.0006), (.0121, k+.0006)], 'piping', 22, m2)
        p = mw@V3((s*(hx+.010), 0, -.006)); tb('arm_', [p, p+V3((0, -.012, -.020)), p+V3((0, -.030, -.050)), p+V3((0, -.055, -.078))], .0072, 'carbon', 10, sq=(1., 1.5))
    # 竖置中控
    c = V3((0, -.596, .716)); mw = basis(c, (0, .955, .297)); hx, hy = .0790, .1290
    box('ct', (0, 0, -.004), (hx, hy, .0090), .006, 'piano', mw, 3); ui('ctf', 'center', hx-.006, hy-.007, .006, 'screen', mw, z=.0055); tb('ctr', [mw@V3((x, y, .0028)) for x, y in rrect(hx+.001, hy+.001, .007)], .0019, 'chrome', 6, True); box('ctb', (0, -.012, -.040), (hx-.012, hy-.026, .034), .010, 'carbon', mw, 3)
def vents(fz=.7215):
    def dy(x): return .055*(abs(x)/.735)**2.6
    for x0 in (-.605, -.155, .155, .605):
        w = .056 if abs(x0) > .3 else .046; sl = (dy(x0+.01)-dy(x0-.01))/.02; mw = basis((x0, -.6815+dy(x0), fz), (-sl, 1, .02)); hx, hy = w, .0185
        box('vb', (0, 0, -.007), (hx-.001, hy-.001, .007), .004, 'piano', mw, 1); tb('vr', [mw@V3((x, y, .0022)) for x, y in rrect(hx, hy, .011, 4)], .0028, 'chrome', 6, True)
        for k in (-1, 0, 1): box('vs', (0, k*.0100, .0012), (hx-.0035, .0009, .0050), .0007, 'plastic', mw@T_((0, 0, 0)), 1)
        for k in range(-3, 4): box('vv', (k*hx*.27, 0, -.0012), (.0007, hy-.003, .0024), .0004, 'plastic', mw, 1)
        box('vt', (0, 0, .0072), (.0065, .0052, .0022), .0016, 'piping', mw, 2)
    # 副驾侧细长屏，嵌在碳饰板里
    x0 = -.385; sl = (dy(x0+.01)-dy(x0-.01))/.02; mw = basis((x0, -.6805+dy(x0), fz+.001), (-sl, 1, .02)); box('psb', (0, 0, -.003), (.105, .0165, .0045), .003, 'piano', mw, 2); ui('psf', 'pass', .101, .0135, .002, 'screen', mw, z=.0018); tb('psr', [mw@V3((x, y, .0008)) for x, y in rrect(.1055, .0170, .004, 3)], .0010, 'chrome', 5, True)
    # 饰条
    X = np.linspace(-.728, .728, 41); tb('fl', [(x, -.6830+dy(x), .6965) for x in X], .0021, 'chrome', 6)
def console():
    # 启动键 + 掀起的安全盖
    m = conb(0, -.500); la('stb', [(.0290, -.004), (.0290, .0030), (.0272, .0052), (.0238, .0052), (.0226, .0030)], 'chrome', 32, m); la('st0', [(.0235, .0022), (.0001, .0022)], 'piano', 28, m); box('st1', (0, 0, .0062), (.0165, .0165, .0045), .0035, 'plastic', m, 2); ui('st2', 'start', .0150, .0150, .0025, 'decal', m@Matrix.Rotation(math.pi, 4, 'Z')@Matrix.Rotation(math.pi, 4, 'Z'), z=.0108)
    h = m@T_((0, .0330, .0060))@Matrix.Rotation(math.radians(108), 4, 'X')  # 铰在车头一侧，向前翻起
    for s in (-1, 1): box('cvs', (s*.0205, -.022, .004), (.0016, .024, .0075), .0014, 'piping', h, 1)
    box('cvt', (0, -.022, .0110), (.0215, .024, .0016), .0014, 'piping', h, 1); box('cvf', (0, -.0450, .004), (.0215, .0016, .0075), .0014, 'piping', h, 1); tb('cvh', [h@V3((x, .001, .002)) for x in (-.026, .026)], .0032, 'chrome', 10)
    # 挡位三键
    m = conb(0, -.415); pl = rrect(.060, .0215, .007); plate('gp', pl, [], m@T_((0, 0, .0022)), 'piano', th=.004); tb('gpr', [m@V3((x, y, .0014)) for x, y in pl], .0013, 'chrome', 6, True)
    for k, s in enumerate('DNR'): x = (k-1)*.0375; box('gk', (x, 0, .0068), (.0155, .0150, .0048), .0032, 'plastic', m, 2); ui('gkf', s, .0125, .0125, .003, 'decal', m@T_((x, 0, 0))@Matrix.Rotation(0, 4, 'Z'), z=.01175)
    # 拨杆开关一排
    m = conb(0, -.355)
    for k in range(4): x = (k-1.5)*.030; la('tg', [(.0085, 0), (.0085, .0022), (.0055, .0034), (.0048, .0030)], 'chrome', 16, m@T_((x, 0, 0))); tb('tgl', [m@V3((x, 0, .001)), m@V3((x, .0025, .010)), m@V3((x, .0060, .0190))], lambda t: .0021+.0014*t, 'chrome', 8)
    # 杯架嵌板（两杯前后排列）
    y0, y1 = -.325, -.105; cy = (y0+y1)/2; z0, z1 = pchip(y0, CONY, CONZ), pchip(y1, CONY, CONZ); s = (z1-z0)/(y1-y0); n = V3((0, -s, 1)).normalized(); yy = V3((0, -1, -s)).normalized(); m = Matrix((yy.cross(n), yy, n)).transposed().to_4x4(); m.translation = V3((0, cy, (z0+z1)/2-.0004)); hh = [[(.0362*math.cos(a), q+.0362*math.sin(a)) for a in np.linspace(0, 2*math.pi, 36, endpoint=False)] for q in (-.050, .050)]; pl = rrect(.066, .108, .014)
    plate('cp', pl, hh, m@T_((0, 0, .0022)), 'piano', th=.006); tb('cpr', [m@V3((x, y, .0010)) for x, y in pl], .0018, 'chrome', 6, True)
    for q in (-.050, .050):
        mc = m@T_((0, q, 0)); la('cup', [(.0425, .0018), (.0425, .0046), (.0405, .0060), (.0372, .0056), (.0362, .0030), (.0362, -.002, 'rubber'), (.0345, -.062, 'rubber'), (.0325, -.0665, 'rubber'), (.0001, -.0665)], 'chrome', 34, mc, 42)
        for a in range(3): a = a*2*math.pi/3+.5; box('cpt', (math.cos(a)*.0356, q+math.sin(a)*.0356, -.016), (.0020, .0050, .0085), .0014, 'rubber', m, 1)
    # 杯架下的支柱：遮住杯底、把悬浮桥落到通道上
    o = box('ped', (0, -.215, .383), (.066, .125, .092), .020, 'plastic', Matrix(), 3); b_ = bmesh.new(); b_.from_mesh(o.data); bmesh.ops.delete(b_, geom=[f for f in b_.faces if f.normal.z > .95 and f.calc_center_median().z > .47], context='FACES'); b_.to_mesh(o.data); b_.free(); tb('pedl', [(x, -.215+y, .345) for x, y in rrect(.0672, .1262, .020)], .0018, 'piping', 6, True)
    # 储物格
    m = conb(0, -.030); pl = rrect(.064, .058, .012); plate('tr', pl, [], m@T_((0, 0, .0008)), 'rubber', th=.003); tb('trr', [m@V3((x, y, .0022)) for x, y in pl], .0032, 'rubber', 8, True)
    for k in range(9): box('trg', (0, (k-4)*.0115, .0014), (.055, .0018, .0009), .0007, 'rubber', m, 1)
    m = conb(0, .315)
def wind_belt():
    for s in (-1, 1):
        g = V3((s*.556, .285, .955)); la('bgr', [(.0001, 0), (.020, 0), (.022, .003), (.020, .008), (.008, .010), (.0001, .010)], 'chrome', 22, basis(g+V3((s*.010, 0, 0)), (-s, -.35, 0)), 40)
        path = [(.549, .278, .957), (.556, .276, .90), (.566, .270, .80), (.590, .262, .66), (.612, .252, .54), (.622, .245, .452)]; pts = [V3((s*x, y, z)) for x, y, z in path]
        import itertools; C = []
        for i in range(len(pts)-1):
            for t in np.linspace(0, 1, 6, endpoint=False): C.append(pts[i].lerp(pts[i+1], t))
        C.append(pts[-1]); ribbon('blt', C, (-s, -.45, .1), .046, .0022, 'belt'); ribbon('blt2', [p+V3((-s*.006, -.004, 0)) for p in C[6:]], (-s, -.45, .1), .046, .0022, 'belt'); p = V3((s*.562, .268, .775)); m = basis(p, (-s, -.45, .1)); box('tng', (0, 0, 0), (.030, .010, .0035), .003, 'plastic', m, 2); box('tn2', (0, -.028, -.0003), (.012, .020, .0013), .001, 'chrome', m, 1); box('blb', (s*.625, .245, .440), (.007, .030, .012), .003, 'chrome')
        # 锁扣
        m = basis((s*.112, .055, .512), (-s*.1, -.45, 1)); box('buk', (0, 0, -.020), (.0105, .017, .030), .004, 'plastic', m, 2); box('bkr', (0, 0, .0095), (.0075, .012, .0022), .0012, 'decal', m, 1); L[-1]['ui'] = 'red'; tb('bks', [m@V3((0, 0, -.045)), V3((s*.108, .075, .40)), V3((s*.104, .085, .28))], .0065, 'plastic', 8)
def roofbits():
    mw = basis((0, -.530, 1.074), (0, .985, -.10)); box('mir', (0, 0, 0), (.112, .0285, .009), .0085, 'piano', mw, 3); ui('mirg', 'tick', .106, .0235, .010, 'chrome', mw, z=.0094); tb('mirs', [(0, -.537, 1.080), (0, -.552, 1.096), (0, -.562, 1.106)], .0085, 'plastic', 12); la('mirp', [(.024, 0), (.022, .008), (.012, .013), (.0001, .014)], 'plastic', 20, basis((0, -.566, 1.108), (0, .35, -.94)))
    for s in (-1, 1):
        z = 1.128; m = basis((s*.255, -.372, 1.1265), (0, .175, -.985))@Matrix.Rotation(-s*.03, 4, 'Z'); box('vis', (0, 0, .004), (.150, .056, .0062), .0058, 'suede', m, 3); tb('visr', [m@V3((-.150, .050, .004)), m@V3((.150, .050, .004))], .0045, 'plastic', 8); box('vism', (0, -.008, .0102), (.060, .026, .0010), .0008, 'piano', m, 1)
    m = basis((0, -.352, 1.1395), (0, .13, -.99)); box('ohc', (0, 0, .003), (.074, .052, .0075), .006, 'carbon', m, 3); ui('ohk', 'roof', .052, .013, .004, 'decal', m@T_((0, .026, 0)), z=.0112)
    for s in (-1, 1): la('lam', [(.0165, .009), (.0165, .0125), (.0148, .0138), (.0130, .0120)], 'chrome', 24, m@T_((s*.034, -.014, 0))); ui('laf', 'white', .0092, .0092, .0045, 'decal', m@T_((s*.034, -.014, 0)), z=.0122)
def pedals():
    for x, w, h, y, z in ((.225, .024, .060, -1.012, .335), (.330, .040, .034, -1.000, .372)):
        n = V3((0, .82, .57)); m = basis((x, y, z), n); hs = [[(cx+.0052*math.cos(a), cy+.0052*math.sin(a)) for a in np.linspace(0, 2*math.pi, 10, endpoint=False)] for cx in ((-.011, .011) if w < .03 else (-.024, 0, .024)) for cy in np.arange(-h+.017, h-.010, .019)]; pl = rrect(w, h, .009); plate('pd', pl, hs, m@T_((0, 0, .003)), 'chrome', th=.006); box('pdb', (0, 0, -.0035), (w-.003, h-.003, .0025), .002, 'rubber', m, 1); tb('pda', [m@V3((0, .0, -.006)), V3((x, y-.030, z+.09)), V3((x, y-.045, z+.21))], .0085, 'plastic', 8)
    m = basis((.442, -1.030, .300), (0, .80, .60)); pl = rrect(.034, .070, .010); plate('dp', pl, [], m@T_((0, 0, .012)), 'chrome', th=.012)
    for k in range(5): box('dpr', (0, (k-2)*.026, .0132), (.026, .0042, .0016), .0013, 'rubber', m, 1)
    # 副驾金属踏脚板
    m = basis((-.285, -1.040, .285), (0, .80, .60)); pl = rrect(.150, .070, .014); plate('fp', pl, [], m@T_((0, 0, .010)), 'chrome', th=.010)
    for k in range(4): box('fpr', (0, (k-1.5)*.032, .0112), (.132, .0045, .0016), .0013, 'rubber', m, 1)
    for x in (-1, 1): [screw(m@V3((x*.138, y, .0105)), (0, .80, .60)) for y in (-.058, .058)]
    # 驾驶侧脚跟垫
    pl = rrect(.110, .085, .014); m = T_((.300, -.790, .2068)); plate('hp', pl, [], m@T_((0, 0, .0022)), 'rubber', th=.003)
    for k in range(9): box('hpr', (0, (k-4)*.017, .0026), (.098, .0032, .0012), .0010, 'rubber', m, 1)
def sill_seat():
    for s in (-1, 1):
        m = T_((s*.692, -.390, .4310)); pl = rrect(.040, .235, .010); plate('kp', pl, [], m@T_((0, 0, .0020)), 'chrome', th=.004)
        for k in range(12): box('kpr', ((-.020 if k % 2 else .020)*0+0, (k-5.5)*.036, .0024), (.030, .0045, .0012), .0010, 'rubber', m, 1)
        for y in (-.222, .222): screw(m@V3((0, y, .0024)), (0, 0, 1), .005)
        for q in (-1, 1):
            x = s*.335+q*.150; box('rail', (x, -.200, .2060), (.014, .235, .0085), .003, 'chrome'); box('rlt', (x, -.200, .2165), (.0085, .235, .0045), .002, 'plastic', seg=1)
            for y in (-.395, -.02): box('brk', (x, y, .238), (.011, .026, .034), .004, 'chrome', seg=1)
        # 座椅前缘解锁拉杆
        tb('sle', [(s*.335+q*.10, y, z) for q, y, z in ((-1, -.38, .262), (-1, -.470, .262), (-.85, -.488, .262), (.85, -.488, .262), (1, -.470, .262), (1, -.38, .262))], .0055, 'plastic', 8)
def doors():
    def X(y, z): return DX(y, z)
    def f(s, g):
        def pt(y, z, o): return V3((s*(X(y, z)-o), y, z))
        # 内拉手：深槽 + 金属扳手
        y, z = -.135, .682; mw = basis(pt(y, z, .0215), (-s, 0, .04)); box('hin', (0, 0, -.001), (.050, .0185, .0045), .004, 'piano', mw, 2, g); tb('hr', [mw@V3((a, b, .0030)) for a, b in rrect(.051, .0195, .0085)], .0024, 'chrome', 8, True, group=g); tb('hl', [mw@V3((-s*a, .001, .006+.008*math.sin((a+.042)/.086*math.pi))) for a in np.linspace(-.040, .042, 10)], lambda t: .0050+.0040*math.sin(t*math.pi), 'chrome', 10, sq=(1.5, .7), group=g)
        # 拉带端头
        for y, z in ((-.612, .6527), (-.328, .6717)): mw = basis(pt(y, z, .0262), (-s, 0, 0)); box('ste', (0, 0, 0), (.013, .0165, .0026), .0022, 'chrome', mw, 2, g); screw(mw@V3((0, 0, .0026)), (-s, 0, 0), .0055, 'chrome', g)
        # 扬声器：六边孔罩
        y, z, r = .088, .508, .050; mw = basis(pt(y, z, .0165), (-s, 0, .02)); la('spr', [(r+.006, -.002), (r+.006, .0035), (r+.002, .0062), (r-.003, .0050), (r-.004, .002)], 'chrome', 40, mw, 50, g); la('spf', [(r-.003, .0018), (.0001, .0034)], 'piano', 32, mw, 60, g)
        for q in np.arange(r-.0095, .005, -.0092): la('spg', [(q+.0024, .0018), (q+.0018, .0050), (q-.0006, .0050), (q-.0012, .0018)], 'plastic', 24, mw, 40, g)
        la('spc', [(.0065, .002), (.0065, .0062), (.0045, .0074), (.0001, .0078)], 'piping', 18, mw, 40, g)
        # 车窗键
        for k in range(2): yy = -.355+k*.036; zz = float(np.interp(yy, [-.55, -.25, .05], [.556, .582, .600]))+.0305; box('ws', (s*(X(yy, .6)-.036), yy, zz), (.0085, .0135, .0032), .0020, 'chrome', seg=2, group=g)
        # 迎宾灯
        m = basis(pt(-.80, .497, .0125), (-s, 0, 0)); ui('wl_', 'red', .020, .0075, .003, 'decal', m, g, .002); box('wlb', (0, 0, 0), (.0225, .010, .0016), .0014, 'plastic', m, 1, g)
        if s > 0:
            for yy, zz in ((-.86, .235), (-.45, .225), (-.10, .230), (-.88, .425), (.16, .432)): screw((X(yy, .5)-.0045 if zz > .3 else .7655, yy, zz), (-1, 0, 0), .0065, 'chrome', g)
    both(f)
def bay():
    zf = .338; hw = .338
    # 充气泵盒 + 工具卷
    bx = (-.195, -1.625); box('kit', (bx[0], bx[1], .398), (.135, .040, .060), .012, 'plastic', seg=3, group='bay'); tb('kitl', [(bx[0]+x, bx[1]+y, .425) for x, y in rrect(.1355, .0405, .012)], .0014, 'piano', 6, True, group='bay')
    for x in (-.07, .07): box('ktc', (bx[0]+x, bx[1]-.0415, .425), (.012, .0035, .013), .0022, 'chrome', group='bay')
    ui('ktw', 'warn', .034, .017, .002, 'decal', basis((bx[0], bx[1]-.0402, .378), (0, -1, 0)), 'bay', .0006)
    m = T_((.185, -1.625, .3805))@Matrix.Rotation(math.pi/2, 4, 'Y'); la('rol', [(.0001, -.150), (.026, -.150), (.036, -.146), (.0405, -.136), (.0415, -.05), (.0405, 0), (.0415, .05), (.0405, .136), (.036, .146), (.026, .150), (.0001, .150)], 'leatherB', 28, m, 50, 'bay')
    for x in (-.085, .085): m2 = T_((.185+x, -1.625, .3805))@Matrix.Rotation(math.pi/2, 4, 'Y'); la('rst', [(.0405, -.011), (.0432, -.010), (.0436, 0), (.0432, .010), (.0405, .011)], 'belt', 28, m2, 60, 'bay'); box('rbk', (.185+x, -1.6680, .3860), (.014, .0024, .010), .002, 'chrome', group='bay')
    # 固定带、绑扣环、灯
    ribbon('stp', [(-.372+0*t, -1.985+.29*t, .455-.020*math.sin(math.pi*t)) for t in np.linspace(0, 1, 16)], (1, 0, 0), .026, .0026, 'belt', 'bay'); [box('spb', (-.3695, y, .455), (.0042, .013, .018), .003, 'chrome', group='bay') for y in (-1.985, -1.695)]
    for x in (-.30, .30):
        for y in (-2.005, -1.72 if x > 0 else -1.74): la('dr', [(.013, 0), (.013, .0022), (.010, .0034), (.0001, .0034)], 'chrome', 18, T_((x, y, zf)), 40, 'bay'); tb('drr', [(x+.011*math.cos(a), y+.002, zf+.0095+.011*math.sin(a)) for a in np.linspace(0, 2*math.pi, 16, endpoint=False)], .0018, 'chrome', 6, True, group='bay')
    m = basis((.3625, -1.80, .600), (-1, 0, 0)); box('lmb', (0, 0, .001), (.026, .010, .004), .003, 'plastic', m, 2, 'bay'); ui('lmf', 'white', .021, .0062, .003, 'decal', m, 'bay', .0054)
    # 托盘上的加注口与锁扣
    for x, k, r in ((-.455, 'keyA', .030), (.455, 'keyC', .030)):
        z = TRAY(x, -1.690); m = basis((x, -1.690, z), (-.10*np.sign(x), -.18, 1)); la('cap', [(r+.006, -.004), (r+.006, .003), (r+.002, .006), (r, .006), (r, .016), (r-.003, .019), (r-.009, .020), (.0001, .0205)], 'plastic', 30, m, 36, 'bay'); ui('capf', k, .0165, .0110, .003, 'decal', m@T_((0, 0, 0)), 'bay', .0212)
        for a in range(10): a = a*math.pi/5; box('cpg', (math.cos(a)*(r+.0003), math.sin(a)*(r+.0003), .010), (.0022, .0022, .0052), .0012, 'plastic', m, 1, 'bay')
    z = TRAY(0, -2.105); box('ltc', (0, -2.112, z+.004), (.034, .017, .006), .004, 'plastic', group='bay'); tb('ltu', [(-.013, -2.112, z+.008), (-.013, -2.112, z+.024), (.013, -2.112, z+.024), (.013, -2.112, z+.008)], .0034, 'chrome', 8, group='bay')
    for x, y in ((.44, -1.93), (.49, -1.62), (.39, -2.02), (.20, -2.095)):
        for s in (-1, 1): screw((s*x, y, TRAY(s*x, y)+.0012), (0, 0, 1), .0070, 'plastic', 'bay')
    # 箱盖内侧：卡扣、锁舌、警示贴、拉带
    for x, y in ((.0, -1.62), (.24, -1.62), (.43, -1.68), (.40, -1.90), (.26, -2.08), (.0, -2.13)):
        for s in ((-1, 1) if x else (1,)): z = HOODZ(s*x, y); la('clp', [(.0085, -.001), (.0085, .0014), (.0070, .0026), (.0030, .0028), (.0026, .0014), (.0001, .0014)], 'plastic', 10, basis((s*x, y, z-.0002), (0, .25, -1)), 40, 'trunk')
    z = HOODZ(0, -2.175); m = basis((0, -2.198, z-.004), (0, .2, -1)); box('stk', (0, 0, .004), (.030, .016, .005), .004, 'plastic', m, 2, 'trunk'); tb('sth', [m@V3((-.011, 0, .006)), m@V3((-.011, 0, .024)), m@V3((.011, 0, .024)), m@V3((.011, 0, .006))], .0034, 'chrome', 8, group='trunk')
    z = HOODZ(0, -1.755); ui('hwr', 'warn', .070, .035, .004, 'decal', basis((0, -1.755, z-.0008), (0, .24, -1))@Matrix.Rotation(math.pi, 4, 'Z'), 'trunk', .0008)
    P_ = [V3((.250+.0*t, -2.035+.13*t, HOODZ(.25, -2.035+.13*t)-.004-.028*math.sin(math.pi*t)**.8)) for t in np.linspace(0, 1, 14)]; ribbon('pul', P_, (0, .2, -1), .024, .003, 'leatherA', 'trunk')
    for p in (P_[0], P_[-1]): screw(p+V3((0, .0, -.002)), (0, .2, -1), .0065, 'chrome', 'trunk')
def rearbits():
    m = basis((0, .52, .9155), (0, -.145, 1)); pl = rrect(.300, .088, .018); plate('eng', pl, [], m@T_((0, 0, .0085)), 'carbon', th=.007); tb('engr', [m@V3((x, y, .0052)) for x, y in pl], .0022, 'piping', 6, True); [screw(m@V3((x, y, .0088)), (0, -.145, 1)) for x in (-.275, .275) for y in (-.066, .066)]
    # 顶拉杆
    tb('bar', [(x, .475, .972) for x in np.linspace(-.412, .412, 9)], .0145, 'carbon', 18)
    for s in (-1, 1): m = basis((s*.418, .475, .972), (-s, 0, 0)); la('brc', [(.030, -.010), (.030, -.002), (.027, .002), (.019, .003), (.0185, .030), (.0170, .032), (.0140, .032)], 'chrome', 26, m); la('brg', [(.0190, .012), (.0190, .018)], 'piping', 26, m); [screw(m@V3((math.cos(a)*.0235, math.sin(a)*.0235, .0015)), (-s, 0, 0), .0035) for a in (.8, 2.4, 3.9, 5.5)]

# ---------- 组装 ----------
def grid_fn(k, a, b, z, lo=None):
    A, B, R = z[a], z[b], z[k].astype(float).copy()
    def f(u, v):
        i = int(np.clip(round((u-A[0])/(A[1]-A[0])), 1, len(A)-2)); j = int(np.clip(round((v-B[0])/(B[1]-B[0])), 1, len(B)-2)); w = R[i-1:i+2, j-1:j+2]; return float(np.nanmedian(w))
    return f
DENS = {}
def build(ext, src, out):
    global DX, TRAY, HOODZ
    bpy.ops.wm.read_factory_settings(use_empty=True); I.M = MT.make(); hz = dict(np.load(os.path.join(os.path.dirname(src.rstrip('/')), 'hf.npz'))); d0 = grid_fn('door', 'dy', 'dz', hz); DX = lambda y, z: d0(y, min(z, .80)) if z > .60 else .7785
    J = json.load(open(src+'/uph.json')); NP = [0]; bk = 0; obs = {}
    for n, g, mats, soft, dens, tol in J['parts']:
        q = f'{src}/{n}'; d = {k: np.fromfile(q+'.'+k, t).reshape(*sh) for k, t, sh in (('V', 'f4', (-1, 3)), ('N', 'f4', (-1, 3)), ('T', 'i4', (-1, 3)), ('M', 'i1', (-1,)), ('Q', 'f4', (-1, 3)), ('E', 'f4', (-1, 2)), ('U', 'f4', (-1, 2)))}
        mi = np.array([MT.MATN.index(m) for m in mats])[d['M']]; o = I.obj(n, d['V'], d['T'], mi, d['N'], g); I.qat(o, d['Q'], np.c_[d['E'], np.full(len(d['V']), .0)]); bk += 1; o['blk'] = bk; o['soft'] = soft; DENS[bk] = dens; o.data.uv_layers.new(name='uv1').data.foreach_set('uv', d['U'][d['T'].ravel()].astype(np.float32).ravel()); L.append(o); obs[n] = o
    for c, r, m, g, cl in J['curves']:
        if cl: h = len(c)//2; c = rdp(c[:h+1], .0005)[:-1]+rdp(c[h:]+c[:1], .0005)[:-1]
        else: c = rdp(c, .0005)
        tb('seam', c, r, m, 6 if r < .005 else 8, bool(cl), group=g)
    # 托盘/箱盖面高度：直接对减面后的网格打射线
    def ray(nm, sg):
        me = obs[nm].data; b = BVHTree.FromPolygons([v.co[:] for v in me.vertices], [list(p.vertices) for p in me.polygons])
        def f(x, y):
            for dx in (0, .004, -.004, .01, -.01, .02, -.02):
                for dy in (0, .004, -.004, .012, -.012):
                    h = b.ray_cast(V3((x+dx, y+dy, 1.2 if sg > 0 else .2)), V3((0, 0, -sg)))
                    if h[0]: return h[0].z
            raise ValueError((nm, x, y))
        return f
    TRAY, HOODZ = ray('tray', 1), ray('hoodl', -1)
    wheel(); cluster_and_center(); vents(); console(); wind_belt(); roofbits(); pedals(); sill_seat(); doors(); bay(); rearbits()
    cnt = {}
    for o in L: k = o.name.split('.')[0]; cnt[k] = cnt.get(k, 0)+sum(len(p.vertices)-2 for p in o.data.polygons)
    print('LOG by part', sorted(cnt.items(), key=lambda q: -q[1])[:46])
    bpy.context.view_layer.update(); G = {}; dg = bpy.context.evaluated_depsgraph_get()
    for o in L:
        if o.modifiers: me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
        me = o.data; nv = len(me.vertices)
        if 'quilt' not in me.attributes:
            q = np.zeros((nv, 3), np.float32)
            if 'ui' in o: u0, v0, u1, v1 = RECT[o['ui']]; q[:] = ((u0+u1)/2, (v0+v1)/2, 0)
            I.qat(o, q, np.full((nv, 3), .2, np.float32))
        nn = np.zeros(len(me.loops)*3, np.float32); me.corner_normals.foreach_get('vector', nn); me.normals_split_custom_set(nn.reshape(-1, 3).tolist())
        if 'rect' in o and 'blk' not in o: bk += 1; o['blk'] = bk; DENS[bk] = .8
        if 'blk' not in o:
            while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
            me.uv_layers.new(name='uv1')
        soft = o.get('soft', 0) or o.name.split('.')[0] in ('rim', 'hub')
        if soft: NP[0] += 1
        me.attributes.new('uph', 'FLOAT', 'FACE').data.foreach_set('value', np.full(len(me.polygons), float(NP[0] if soft else 0), np.float32)); me.attributes.new('blk', 'FLOAT', 'FACE').data.foreach_set('value', np.full(len(me.polygons), float(o.get('blk', 0)), np.float32)); G.setdefault(o['group'], []).append(o)
    res = []
    for g, S in G.items():
        bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in S]; bpy.context.view_layer.objects.active = S[0]; bpy.ops.object.join(); o = S[0]; o.name = 'int__'+g; o.data.name = o.name; tri(o); slots(o); res.append(o)
    unwrap(res); 
    for o in res:
        a = o.data.attributes.get('blk'); o.data.attributes.remove(a); [o.pop(k, None) for k in ('blk', 'soft', 'ui', 'group', 'rect')]
    tot = 0
    for o in res:
        n = len(o.data.polygons); tot += n; mi = np.zeros(n, np.int32); o.data.polygons.foreach_get('material_index', mi); print('LOG', o.name, n, {m.name: int((mi == i).sum()) for i, m in enumerate(o.data.materials)})
    print('LOG total', tot); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
def tri(o):
    """三角化时保住自定义法线"""
    m = o.modifiers.new('t', 'TRIANGULATE'); m.keep_custom_normals = True; m.min_vertices = 4; bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); nm = o.data.name; o.data = me; me.name = nm
def slots(o):
    """只留用到的材质槽"""
    me = o.data; mi = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi); ms = [me.materials[i] for i in range(len(me.materials))]; names = {}; k = []
    for i in np.unique(mi): names.setdefault(ms[i].name, len(names))
    mi2 = np.array([names[ms[i].name] for i in mi], np.int32); me.materials.clear(); [me.materials.append(bpy.data.materials[n]) for n in names]; me.polygons.foreach_set('material_index', mi2)
def skyline(R, W, H):
    """天际线装箱，R:[(w,h,id)]；放得下返回 {id:(x,y,转90°)}"""
    sk = [(0., 0., W)]; out = {}
    for w, h, i in R:
        best = None
        for rw, rh, ro in ((w, h, 0), (h, w, 1)):
            if rw > W: continue
            for a in range(len(sk)):
                x = sk[a][0]
                if x+rw > W+1e-9: break
                y = 0.; b = a
                while b < len(sk) and sk[b][0] < x+rw-1e-9: y = max(y, sk[b][1]); b += 1
                if y+rh <= H and (best is None or (y+rh, x) < best[:2]): best = (y+rh, x, y, rw, ro)
        if best is None: return None
        t, x, y, rw, ro = best; out[i] = (x, y, ro); n = []
        for sx, sy, sw in sk:
            e = sx+sw
            if e <= x+1e-12 or sx >= x+rw-1e-12: n.append((sx, sy, sw)); continue
            if sx < x: n.append((sx, sy, x-sx))
            if e > x+rw: n.append((x+rw, sy, e-x-rw))
        n.append((x, t, rw)); n.sort(); sk = []
        for q in n:
            if sk and abs(sk[-1][1]-q[1]) < 1e-12: sk[-1] = (sk[-1][0], q[1], sk[-1][2]+q[2])
            else: sk.append(q)
    return out
def unwrap(S0, name='uv1', margin=.0016):
    """每件一块规整矩形，按 面积×密度 定大小，天际线装箱；岛间距 = margin"""
    parts = []; data = []
    for oi, o in enumerate(S0):
        me = o.data; n = len(me.polygons); k = np.zeros(n, np.float32); me.attributes['blk'].data.foreach_get('value', k); ar = np.zeros(n, np.float32); me.polygons.foreach_get('area', ar); u = np.zeros(len(me.loops)*2, np.float32); me.uv_layers[name].data.foreach_get('uv', u); u = u.reshape(-1, 2); data.append(u); assert (k > .5).all(), o.name
        for i in np.unique(k):
            t = np.where(k == i)[0]; lp = (t[:, None]*3+np.arange(3)).ravel(); q = u[lp]; e, f = q[1::3]-q[::3], q[2::3]-q[::3]; ua = np.abs(e[:, 0]*f[:, 1]-e[:, 1]*f[:, 0]).sum()/2; lo, hi = q.min(0), q.max(0); z = (ar[t].sum()/max(ua, 1e-9))**.5*DENS[int(i)]**.5; parts.append((oi, lp, lo, (hi-lo), z))
    lo_, hi_ = .02, .6; best = None
    for _ in range(22):
        sc = (lo_+hi_)/2; R = sorted([(p[3][0]*p[4]*sc+margin, p[3][1]*p[4]*sc+margin, i) for i, p in enumerate(parts)], key=lambda r: (-max(r[0], r[1]), -min(r[0], r[1]))); q = skyline(R, 1-margin, 1-margin)
        if q: best = (sc, q); lo_ = sc
        else: hi_ = sc
    sc, q = best; a = 0
    for i, (oi, lp, lo, wh, z) in enumerate(parts):
        x, y, ro = q[i]; t = (data[oi][lp]-lo)*z*sc
        if ro: t = np.c_[wh[1]*z*sc-t[:, 1], t[:, 0]]
        data[oi][lp] = t+np.array([x, y])+margin
    b = 0
    for o, u in zip(S0, data): o.data.uv_layers[name].data.foreach_set('uv', u.ravel()); w = u.reshape(-1, 3, 2); e, f = w[:, 1]-w[:, 0], w[:, 2]-w[:, 0]; a += np.abs(e[:, 0]*f[:, 1]-e[:, 1]*f[:, 0]).sum()/2; b += sum(p.area for p in o.data.polygons); assert u.min() >= 0 and u.max() <= 1
    print('LOG uv fill', round(float(a), 3), 'islands', len(parts), 'area', round(b, 2), 'texel/m @2048', round(2048*sc), flush=True)
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:]; {'hf': hf, 'build': build}[a[0]](*a[1:])
