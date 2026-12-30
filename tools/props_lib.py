"""车主遗留杂物：建模 / 程序材质 / 减面 / 图集 / 烘焙工具库（Blender 5.x 内运行）。单位米，Z 向上。"""
import bpy, bmesh, math, os, sys, time
import numpy as np
from mathutils import Vector, Matrix, noise as mnoise

W = {}  # out / tmp / art 目录，由 build_props.py 填
rng = np.random.default_rng(7)
def reseed(s):
    global rng; rng = np.random.default_rng(s); return rng
def R(): return rng
A = lambda *a: np.array(a, float)
sm = lambda x, a, b: (lambda t: t*t*(3-2*t))(np.clip((np.asarray(x, float)-a)/(b-a), 0, 1))
lerp = lambda a, b, t: a+(b-a)*t
nrm = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

# ------------------------------------------------------------------ 几何容器
class G:
    """v:(n,3) 顶点；idx/sz: 面索引；uv: 每 loop；rest: 变换前坐标（程序纹理用）"""
    def __init__(s, v, idx, sz, uv=None, rest=None, tag=None):
        s.v = np.asarray(v, float); s.idx = np.asarray(idx, int); s.sz = np.asarray(sz, int)
        s.uv = np.zeros((len(s.idx), 2)) if uv is None else np.asarray(uv, float)
        s.rest = s.v.copy() if rest is None else rest
        s.tag = np.zeros(len(s.v)) if tag is None else np.broadcast_to(np.asarray(tag, float), (len(s.v),)).copy()
    def copy(s): return G(s.v.copy(), s.idx, s.sz, s.uv.copy(), s.rest.copy(), s.tag.copy())
    def move(s, *t): s.v = s.v+A(*t); return s
    def scale(s, *k): s.v = s.v*(A(*k) if len(k) > 1 else k[0]); return s
    def rot(s, ax, deg, c=(0, 0, 0)):
        m = np.array(Matrix.Rotation(math.radians(deg), 3, ax if isinstance(ax, str) else Vector(ax)))
        s.v = (s.v-A(*c))@m.T+A(*c); return s
    def mat(s, m): m = np.array(m); s.v = s.v@m[:3, :3].T+m[:3, 3]; return s
    def fix(s): s.rest = s.v.copy(); return s
    def settag(s, t): s.tag = np.broadcast_to(np.asarray(t, float), (len(s.v),)).copy(); return s
    def flip(s):
        o = np.concatenate([[0], np.cumsum(s.sz)]); p = np.concatenate([np.arange(o[i+1]-1, o[i]-1, -1) for i in range(len(s.sz))])
        s.idx = s.idx[p]; s.uv = s.uv[p]; return s
    @property
    def lo(s): return s.v.min(0)
    @property
    def hi(s): return s.v.max(0)
    def mesh(s, name='m', merge=1e-6):
        me = bpy.data.meshes.new(name); n = len(s.v)
        me.vertices.add(n); me.vertices.foreach_set('co', s.v.astype('f').ravel())
        me.loops.add(len(s.idx)); me.loops.foreach_set('vertex_index', s.idx.astype('i'))
        me.polygons.add(len(s.sz)); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(s.sz)[:-1]]).astype('i'))
        me.update(calc_edges=True)
        a = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', s.rest.astype('f').ravel())
        a = me.attributes.new('tag', 'FLOAT', 'POINT'); a.data.foreach_set('value', s.tag.astype('f'))
        u = me.uv_layers.new(name='src'); u.data.foreach_set('uv', s.uv.astype('f').ravel())
        if merge:
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge)
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=merge*.5); bm.to_mesh(me); bm.free()
        me.validate(); me.shade_smooth(); return me
def join(*gs):
    gs = [g for g in (gs[0] if len(gs) == 1 and isinstance(gs[0], (list, tuple)) else gs)]
    o = np.cumsum([0]+[len(g.v) for g in gs])
    return G(np.vstack([g.v for g in gs]), np.concatenate([g.idx+o[i] for i, g in enumerate(gs)]), np.concatenate([g.sz for g in gs]),
             np.vstack([g.uv for g in gs]), np.vstack([g.rest for g in gs]), np.concatenate([g.tag for g in gs]))
def from_mesh(me, uvname=None):
    n = len(me.vertices); v = np.empty(n*3, 'f'); me.vertices.foreach_get('co', v)
    i = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', i)
    z = np.empty(len(me.polygons), 'i'); me.polygons.foreach_get('loop_total', z)
    uv = None
    ul = me.uv_layers.get(uvname) if uvname else (me.uv_layers.get('src') or me.uv_layers.active)
    if ul: uv = np.empty(len(me.loops)*2, 'f'); ul.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    rest = tag = None
    if 'rest' in me.attributes: rest = np.empty(n*3, 'f'); me.attributes['rest'].data.foreach_get('vector', rest); rest = rest.reshape(-1, 3).astype(float)
    if 'tag' in me.attributes: tag = np.empty(n, 'f'); me.attributes['tag'].data.foreach_get('value', tag)
    return G(v.reshape(-1, 3), i, z, uv, rest, tag)

# ------------------------------------------------------------------ 基本体
def surf(fn, nu, nv, cu=False, cv=False, flip=False, us=None, vs=None):
    u = np.linspace(0, 1, nu+1) if us is None else np.asarray(us); v = np.linspace(0, 1, nv+1) if vs is None else np.asarray(vs)
    nu, nv = len(u)-1, len(v)-1
    U, V = np.meshgrid(u, v, indexing='ij'); P = np.stack(np.broadcast_arrays(*fn(U, V)), -1).astype(float)
    mu, mv = (nu if cu else nu+1), (nv if cv else nv+1); P = P[:mu, :mv]
    I, J = np.meshgrid(np.arange(nu), np.arange(nv), indexing='ij'); I = I.ravel(); J = J.ravel()
    id = lambda i, j: (i % mu)*mv+(j % mv)
    q = [(I, J), (I+1, J), (I+1, J+1), (I, J+1)]
    if flip: q = q[::-1]
    return G(P.reshape(-1, 3), np.stack([id(*c) for c in q], 1).ravel(), np.full(nu*nv, 4),
             np.stack([np.stack([u[c[0]], v[c[1]]], 1) for c in q], 1).reshape(-1, 2))
def fil(pts, n=5):
    """折线倒圆角：点 (x,y[,r])"""
    out = []; pts = [tuple(p)+(0,)*(3-len(p)) for p in pts]
    for i, p in enumerate(pts):
        r = p[2]
        if i in (0, len(pts)-1) or r <= 0: out.append(p[:2]); continue
        c = A(*p[:2]); a = A(*pts[i-1][:2])-c; b = A(*pts[i+1][:2])-c; la, lb = np.linalg.norm(a), np.linalg.norm(b); a /= la; b /= lb
        th = math.acos(np.clip(a@b, -1, 1))/2
        if th > math.pi/2-.02: out.append(p[:2]); continue
        d = min(r/math.tan(th), la*.49, lb*.49); r2 = d*math.tan(th); o = c+nrm(a+b)*r2/math.sin(th)
        s, e = c+a*d-o, c+b*d-o; w = math.acos(np.clip(s@e/r2/r2, -1, 1))
        for k in range(n+1):
            t = k/n; out.append(tuple(o+(math.sin((1-t)*w)*s+math.sin(t*w)*e)/math.sin(w)))
    return np.array(out, float)
def dens(p, step):
    """加密折线，使每段 ≤ step"""
    p = np.asarray(p, float); o = [p[0]]
    for a, b in zip(p[:-1], p[1:]):
        k = max(1, int(np.ceil(np.linalg.norm(b-a)/step))); o += [a+(b-a)*t/k for t in range(1, k+1)]
    return np.array(o)
def lathe(prof, seg=96, step=None):
    """(r,z) 自下外侧向上再向内：法线朝外。uv: u 绕周, v 弧长比例"""
    p = np.asarray(prof, float)
    if step: p = dens(p, step)
    l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); l /= l[-1]; k = np.arange(len(p))/(len(p)-1)
    def f(U, V):
        r = np.interp(V, k, p[:, 0]); z = np.interp(V, k, p[:, 1]); a = U*2*np.pi; return r*np.cos(a), r*np.sin(a), z
    g = surf(f, seg, len(p)-1, cu=True); g.uv[:, 1] = np.interp(g.uv[:, 1], k, l)
    if p[0, 0] < 1e-6 and p[-1, 0] < 1e-6 and np.sum((p[1:, 0]+p[:-1, 0])**2*np.diff(p[:, 1])) < 0: g.flip()  # 闭合轮廓自动朝外
    return g
def rbox(size, r=.003, k=4, m=1, faces=None):
    """圆角盒，中心在原点。k 倒角段, m 每面内部分段(或三元组)。uv: 3x2 单元格 +x -x +y / -y +z -z"""
    h = A(*size)/2; r = min(r, h.min()*.999); m = (m,)*3 if np.isscalar(m) else m
    ax = []
    for a in range(3):
        c = np.tan(np.linspace(0, np.pi/4, k+1))*r; i = h[a]-r
        ax.append(np.concatenate([-(i+c[::-1]), np.linspace(-i, i, m[a]+1)[1:-1], i+c]))
    gs = []
    for f in range(6):
        a = f//2; s = 1 if f % 2 == 0 else -1; b, c = [(1, 2), (0, 2), (0, 1)][a]
        fl = (s > 0) if a == 1 else (s < 0)
        def fn(U, V, a=a, b=b, c=c, s=s):
            p = [None]*3; p[a] = np.full(U.shape, s*h[a]); p[b] = U; p[c] = V; p = np.stack(p, -1)
            q = np.clip(p, -(h-r), h-r); d = p-q; p = q+r*nrm(d); return p[..., 0], p[..., 1], p[..., 2]
        g = surf(fn, 1, 1, us=ax[b], vs=ax[c], flip=fl)
        u = (g.uv[:, 0]/h[b]+1)/2; v = (g.uv[:, 1]/h[c]+1)/2
        if f in (1, 2): u = 1-u   # 从外侧看不镜像
        if f == 5: u = 1-u
        g.uv = np.stack([(f % 3+np.clip(u, .002, .998))/3, (1-f//3+np.clip(v, .002, .998))/2], 1)
        if faces is None or f in faces: gs.append(g)
    return join(gs)
def frames(p, closed=False, up=None):
    p = np.asarray(p, float); n = len(p)
    t = nrm(np.roll(p, -1, 0)-np.roll(p, 1, 0)) if closed else nrm(np.gradient(p, axis=0))
    if up is not None:
        s = nrm(np.cross(np.broadcast_to(A(*up), p.shape), t)); return t, s, np.cross(t, s)
    a = A(0, 0, 1) if abs(t[0, 2]) < .9 else A(1, 0, 0); s = [nrm(np.cross(a, t[0]))]
    for i in range(1, n):
        v = s[-1]-t[i]*(s[-1]@t[i]); s.append(v/np.linalg.norm(v))
    s = np.array(s); return t, s, np.cross(t, s)
def spline(pts, n, closed=False):
    """Catmull-Rom 等弧长重采样"""
    p = np.asarray(pts, float)
    q = np.vstack([p[-1:], p, p[:2]]) if closed else np.vstack([2*p[0]-p[1], p, 2*p[-1]-p[-2]])
    out = []; k = 24
    for i in range(1, len(q)-2):
        a, b, c, d = q[i-1:i+3]; t = np.linspace(0, 1, k, endpoint=False)[:, None]
        out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(3*b-a-3*c+d)*t**3))
    o = np.vstack(out+[q[-2:-1]]); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))])
    s = np.linspace(0, l[-1], n, endpoint=not closed); return np.stack([np.interp(s, l, o[:, i]) for i in range(o.shape[1])], 1)
def sweep(path, sec, closed=False, up=None, sc=None, twist=None, cap=True, m=12):
    """沿路径扫掠；sec: 半径 或 (m,2) 截面；sc: 每点缩放(可 (n,2))"""
    p = np.asarray(path, float); n = len(p); t, s, b = frames(p, closed, up)
    if np.isscalar(sec): a = np.linspace(0, 2*np.pi, m, endpoint=False); sec = np.stack([np.cos(a), np.sin(a)], 1)*sec
    sec = np.asarray(sec, float); m = len(sec); sc = np.ones((n, 2)) if sc is None else np.broadcast_to(np.asarray(sc, float).reshape(n, -1), (n, 2))
    X = sec[None, :, 0]*sc[:, None, 0]; Y = sec[None, :, 1]*sc[:, None, 1]
    if twist is not None: c, d = np.cos(twist)[:, None], np.sin(twist)[:, None]; X, Y = X*c-Y*d, X*d+Y*c
    P = p[:, None]+X[..., None]*s[:, None]+Y[..., None]*b[:, None]
    l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    nn = n if closed else n-1; I, J = [x.ravel() for x in np.meshgrid(np.arange(nn), np.arange(m), indexing='ij')]
    q = [(I, J), (I+1, J), (I+1, J+1), (I, J+1)][::-1]; L = np.append(l, l[-1]+np.linalg.norm(p[0]-p[-1]))
    g = G(P.reshape(-1, 3), np.stack([(i % n)*m+(j % m) for i, j in q], 1).ravel(), np.full(nn*m, 4),
          np.stack([np.stack([j/m, L[i]], 1) for i, j in q], 1).reshape(-1, 2))
    if cap and not closed:
        cuv = sec/(np.abs(sec).max()*2)+.5
        g = join(g, G(P[0], np.arange(m)[::-1], [m], cuv[::-1]), G(P[-1], np.arange(m), [m], cuv))
        # 端盖与侧壁焊接由 mesh() 的 remove_doubles 完成
    return g
def rsec(w, h, r, n=3):
    """圆角矩形截面"""
    r = min(r, w*.499, h*.499); o = []
    for cx, cy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for k in range(n+1): a = math.radians(a0+90*k/n); o.append((cx*(w/2-r)+r*math.cos(a), cy*(h/2-r)+r*math.sin(a)))
    return np.array(o)
def ico(r=1, sub=3):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r); me = bpy.data.meshes.new('i'); bm.to_mesh(me); bm.free()
    g = from_mesh(me); bpy.data.meshes.remove(me); g.v = nrm(g.v)*r; g.rest = g.v.copy(); return g
def extrude(poly, h, r=0, n=3, m=1):
    """2D 闭合多边形(CCW)沿 z 挤出 h，中心在 z=0；r 上下倒角"""
    p = np.asarray(poly, float); N = nrm(np.stack([np.roll(p, -1, 0)[:, 1]-np.roll(p, 1, 0)[:, 1], np.roll(p, 1, 0)[:, 0]-np.roll(p, -1, 0)[:, 0]], 1))
    rings = []
    for k in range(n+1): a = math.pi/2*k/n if r else 0; rings.append((r*(1-math.sin(a)), -h/2+r*(1-math.cos(a))))
    if not r: rings = [(0, -h/2)]
    for i in range(1, m): rings.append((0, lerp(-h/2+r, h/2-r, i/m)))
    top = [(o, -z) for o, z in rings[:n+1 if r else 1][::-1]]; rings += top
    M = len(p); V = np.vstack([np.column_stack([p-N*o, np.full(M, z)]) for o, z in rings]); K = len(rings)
    I, J = [x.ravel() for x in np.meshgrid(np.arange(K-1), np.arange(M), indexing='ij')]
    q = [(I, J), (I, J+1), (I+1, J+1), (I+1, J)]; bb = p.min(0), np.ptp(p, axis=0)
    uvp = np.tile((p-bb[0])/bb[1], (K, 1)); ix = np.stack([i*M+j % M for i, j in q], 1).ravel()
    return G(V, np.concatenate([ix, np.arange(M)[::-1], (K-1)*M+np.arange(M)]), np.concatenate([np.full(len(I), 4), [M, M]]),
             np.vstack([uvp[ix], uvp[np.arange(M)[::-1]], uvp[np.arange(M)]]))
def tidy(g, tri=True):
    """把 n 边形三角化（供变形/SDF 外的平面使用）"""
    me = g.mesh(); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(me); bm.free()
    o = from_mesh(me); bpy.data.meshes.remove(me); return o

# ------------------------------------------------------------------ SDF
def ln(*a): return np.sqrt(sum(x*x for x in a))
def smin(a, b, k): h = np.clip(.5+.5*(b-a)/k, 0, 1); return b+(a-b)*h-k*h*(1-h)
def smax(a, b, k): return -smin(-a, -b, k)
def sbox(p, c, h, r):
    q = [np.abs(p[i]-c[i])-h[i]+r for i in range(3)]
    return ln(*[np.maximum(x, 0) for x in q])+np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0)-r
def sell(p, c, r):
    q = [(p[i]-c[i]) for i in range(3)]; k0 = ln(*[q[i]/r[i] for i in range(3)]); k1 = ln(*[q[i]/r[i]**2 for i in range(3)])
    return k0*(k0-1)/np.maximum(k1, 1e-9)
def scap(p, a, b, ra, rb=None):
    rb = ra if rb is None else rb; a = A(*a); d = A(*b)-a; t = np.clip(sum((p[i]-a[i])*d[i] for i in range(3))/(d@d), 0, 1)
    return ln(*[p[i]-a[i]-t*d[i] for i in range(3)])-(ra+(rb-ra)*t)
def renorm(d, vox):
    g = np.gradient(d, vox); return d/np.maximum(np.sqrt(sum(x*x for x in g)), .25)
def sdf(fn, lo, hi, vox, adapt=0):
    import openvdb
    ax = [np.arange(lo[i]-3*vox, hi[i]+3*vox, vox, dtype='f') for i in range(3)]; P = np.meshgrid(*ax, indexing='ij')
    d = np.clip(np.asarray(fn(P), 'f'), -4*vox, 4*vox); g = openvdb.FloatGrid(4*vox); g.copyFromArray(d)
    if adapt: v, t, q = g.convertToPolygons(0, adapt)
    else: v, q = g.convertToQuads(0); t = np.zeros((0, 3), int)
    v = v*vox+A(*[a[0] for a in ax]); q = np.asarray(q)[:, ::-1]; t = np.asarray(t).reshape(-1, 3)[:, ::-1]
    o = G(v, np.concatenate([q.ravel(), t.ravel()]).astype(int), np.concatenate([np.full(len(q), 4), np.full(len(t), 3)]))
    # 保证朝外
    a = o.v[q[:, 0]]; vol = (a*np.cross(o.v[q[:, 1]]-a, o.v[q[:, 2]]-a)).sum()
    return o.flip() if vol < 0 else o
def smooth(g, it=2, f=.5):
    me = g.mesh(merge=0); o = tmpo(me); m = o.modifiers.new('s', 'SMOOTH'); m.iterations = it; m.factor = f; r = evalg(o); r.rest = g.rest; kill(o); return r

# ------------------------------------------------------------------ Blender 辅助
def tmpo(me, name='tmp'):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def kill(o): me = o.data; bpy.data.objects.remove(o); (bpy.data.meshes.remove(me) if me and not me.users else None)
def evalg(o):
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    g = from_mesh(me); bpy.data.meshes.remove(me); return g
def decimate(g, tris, thick=0, offset=0.):
    me = g.mesh(); o = tmpo(me); n = sum(p.loop_total-2 for p in me.polygons)
    if tris and n > tris:
        m = o.modifiers.new('d', 'DECIMATE'); m.ratio = tris/n; m.use_collapse_triangulate = True
    r = evalg(o); kill(o); return r
def solidify(g, t, offset=0., rim=True):
    me = g.mesh(); o = tmpo(me); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = t; m.offset = offset; m.use_rim = rim; m.use_quality_normals = True
    m.use_even_offset = False
    # 背面 tag=+100：供材质区分正反面
    n = len(me.vertices); r = evalg(o); kill(o)
    if len(r.v) == 2*n: r.tag[n:] += 100
    return r
def subdiv(g, lv, simple=False):
    me = g.mesh(); o = tmpo(me); m = o.modifiers.new('s', 'SUBSURF'); m.levels = lv; m.subdivision_type = 'SIMPLE' if simple else 'CATMULL_CLARK'; r = evalg(o); kill(o); return r
def cloth(g, *a, **k):
    """带磁盘缓存的布料解算（参数/几何相同则直接复用）"""
    import hashlib
    h = hashlib.md5(g.v.round(6).tobytes()+repr([x for x in a]).encode()+repr(sorted((q, (len(w) if q == 'cols' else (w.round(3).tobytes() if isinstance(w, np.ndarray) else w))) for q, w in k.items())).encode())
    for c in k.get('cols', ()): c, f = c if isinstance(c, tuple) else (c, None); h.update(c.v.round(6).tobytes()); h.update(repr([x.cell_contents if not isinstance(x.cell_contents, G) else 0 for x in (f.__closure__ or ())]).encode() if f else b'')
    p = os.path.join(W['tmp'], 'sim'); os.makedirs(p, exist_ok=True); p = os.path.join(p, h.hexdigest()+'.npy'); out = g.copy()
    if os.path.exists(p): out.v = np.load(p); return out
    t = time.time(); out = _cloth(g, *a, **k); np.save(p, out.v); print(f'   cloth {len(g.v)}v {time.time()-t:.1f}s', flush=True); return out
def _cloth(g, frames=60, floor=True, grav=1., pin=None, pressure=0, shrink=0, bend=.5, tens=15, mass=.3, cols=(), quality=6, selfd=.002, cold=.002, selfc=True, damp=5, anim=None, fric=8):
    """布料模拟，返回变形后的 G（保持 uv/rest）。cols: [G 或 (G, fn(obj,frame))]"""
    sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = frames+1; sc.frame_set(1); sc.gravity = (0, 0, -9.81*grav)
    objs = []
    if floor: cols = list(cols)+[rbox((3, 3, .1), .001, 1).move(0, 0, -.05)]
    for c in cols:
        c, f = c if isinstance(c, tuple) else (c, None); o = tmpo(c.mesh(merge=0)); o.modifiers.new('c', 'COLLISION')
        o.collision.thickness_outer = cold; o.collision.thickness_inner = max(cold, .01); o.collision.cloth_friction = fric; o.collision.use_culling = False; objs.append((o, f))
    o = tmpo(g.mesh(merge=0)); m = o.modifiers.new('cl', 'CLOTH'); s = m.settings; c = m.collision_settings
    s.quality = quality; s.mass = mass; s.tension_stiffness = s.compression_stiffness = tens; s.shear_stiffness = tens; s.bending_stiffness = bend
    s.tension_damping = s.compression_damping = s.shear_damping = damp; s.bending_damping = .5; s.shrink_min = shrink; s.air_damping = 1
    if pressure: s.use_pressure = True; s.uniform_pressure_force = pressure
    c.use_collision = True; c.distance_min = cold; c.use_self_collision = selfc; c.self_distance_min = selfd; c.collision_quality = 3; c.self_friction = 5
    if pin is not None:
        vg = o.vertex_groups.new(name='p')
        for w in np.unique(np.round(pin, 2)):
            if w > 0: vg.add([int(i) for i in np.where(np.round(pin, 2) == w)[0]], float(w), 'REPLACE')
        s.vertex_group_mass = 'p'; s.pin_stiffness = 5
    m.point_cache.frame_start = 1; m.point_cache.frame_end = frames+1
    for f in range(1, frames+2):
        for ob, fn in objs:
            if fn: fn(ob, f/(frames+1))
        sc.frame_set(f)
    r = evalg(o); kill(o); [kill(ob) for ob, _ in objs]; sc.frame_set(1)
    out = g.copy(); out.v = r.v; return out
def settle(g, down=(0, 0, -1), extra=None):
    """按凸包把物体放到最接近 down 朝下的稳定面上；返回 4x4"""
    pts = g.v if extra is None else np.vstack([g.v, extra]); bm = bmesh.new()
    k = pts[np.random.default_rng(0).choice(len(pts), min(len(pts), 6000), replace=False)]; k = np.vstack([k, pts[pts.argmin(0)], pts[pts.argmax(0)]])
    [bm.verts.new(p) for p in k]; r = bmesh.ops.convex_hull(bm, input=bm.verts); c = g.v.mean(0); best = None; d = nrm(A(*down))
    bm.normal_update(); hv = np.array([v.co for v in bm.verts if v.link_faces])
    for f in bm.faces:
        if f.calc_area() < 1e-9: continue
        n = np.array(f.normal); h = np.array(f.verts[0].co)@n
        if n@c > h: n = -n; h = -h
        q = hv[hv@n > h-6e-4]; q0 = c+n*(h-c@n); e1 = nrm(np.cross(n, A(.3, .5, .81))); e2 = np.cross(n, e1)
        a = np.sort(np.arctan2((q-q0)@e2, (q-q0)@e1)); gap = np.max(np.diff(np.append(a, a[0]+2*np.pi)))
        s = n@d-(3 if gap > np.pi*.995 else 0)
        if best is None or s > best[0]: best = (s, n)
    bm.free(); m = Vector(best[1]).rotation_difference(Vector((0, 0, -1))).to_matrix().to_4x4(); return m

# ------------------------------------------------------------------ 位移噪声
def vnoise(p, s, seed=0, oct=3):
    """3D 值噪声(numpy) 约 [-1,1]"""
    p = np.asarray(p, float)*s+seed*17.31+100; o = 0; a = 1; tot = 0
    T = np.random.default_rng(1234).random(4096)*2-1
    for k in range(oct):
        i = np.floor(p).astype(int); f = p-i; f = f*f*f*(f*(f*6-15)+10); r = 0
        for c in range(8):
            d = A(c & 1, c >> 1 & 1, c >> 2 & 1).astype(int); j = i+d
            h = T[(j[..., 0]*73856093 ^ j[..., 1]*19349663 ^ j[..., 2]*83492791) & 4095]; w = np.prod(np.where(d, f, 1-f), -1); r = r+h*w
        o = o+a*r; tot += a; a *= .5; p = p*2.03+7.7
    return o/tot*1.6
def creases(xy, n, amp, size, seed=0, width=.35):
    """纸张折痕：随机直线两侧线性抬升，局部窗口 —— 锐折 + 平面片"""
    r = np.random.default_rng(seed); o = np.zeros(len(xy)); lo, hi = xy.min(0), xy.max(0)
    for _ in range(n):
        c = lo+(hi-lo)*r.random(2); a = r.random()*np.pi; d = A(math.cos(a), math.sin(a)); s = size*(.4+r.random()*1.2)
        u = (xy-c)@d; w = (xy-c)@A(-d[1], d[0]); o += (r.random()*2-1)*amp*np.exp(-(w/s)**2)*np.maximum(0, 1-np.abs(u)/(s*width*2))*(s/size)
    return o
def facets(P, cell, amp, seed=0, lv=2):
    """揉皱：Voronoi 单元内线性面片的最小/最大包络，产生锐利脊线"""
    r = np.random.default_rng(seed); o = 0; lo, hi = P.min(0), P.max(0)
    for k in range(lv):
        n = max(6, int(np.prod(np.maximum((hi-lo)/cell, 1)))); n = min(n, 1200); S = lo+(hi-lo)*r.random((n, P.shape[1])); g = nrm(r.normal(size=(n, P.shape[1]))); b = r.random(n)
        D = np.empty(len(P))
        for i in range(0, len(P), 4000):
            q = P[i:i+4000]; d = np.linalg.norm(q[:, None]-S[None], axis=2); j = np.argpartition(d, 2, 1)[:, :3]
            e = np.take_along_axis(d, j, 1)+b[j]*cell*.3; D[i:i+4000] = np.sort(e, 1)[:, 1]-e.min(1)
        o = o+amp*(np.minimum(D/cell, 1)-.35); amp *= .45; cell *= .5
    return o
def dent(g, c, r, depth, d=None):
    """局部凹陷：沿 d（默认指向 c 的内法线近似）"""
    c = A(*c); w = np.exp(-(np.linalg.norm(g.v-c, axis=1)/r)**2*1.6); d = nrm(A(*d)); g.v = g.v+w[:, None]*d*depth; return g

# ------------------------------------------------------------------ 程序材质
def srgb(c):
    if isinstance(c, str): c = [int(c.lstrip('#')[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c)
class X:
    def __init__(s, m, k): s.m = m; s.k = k
    def _b(s, op, o, r=False): return s.m.math(op, *((o, s) if r else (s, o)))
    def __add__(s, o): return s._b('ADD', o)
    __radd__ = __add__
    def __mul__(s, o): return s._b('MULTIPLY', o)
    __rmul__ = __mul__
    def __sub__(s, o): return s._b('SUBTRACT', o)
    def __rsub__(s, o): return s._b('SUBTRACT', o, True)
    def __truediv__(s, o): return s._b('DIVIDE', o)
    def __pow__(s, o): return s._b('POWER', o)
    def max(s, o): return s._b('MAXIMUM', o)
    def min(s, o): return s._b('MINIMUM', o)
    def abs(s): return s.m.math('ABSOLUTE', s)
class Mat:
    def __init__(s, name):
        s.mat = bpy.data.materials.new(name); s.mat.use_nodes = True; s.nt = s.mat.node_tree; s.nt.nodes.clear(); s.o = s.nt.nodes.new('ShaderNodeOutputMaterial')
        s.pos = s.attr('rest', 'Vector'); s.uv = s.node('ShaderNodeUVMap', {'uv_map': 'src'}); s.world = s.node('ShaderNodeNewGeometry', out='Position'); s.seed = 0
    def put(s, inp, v):
        if isinstance(v, X): s.nt.links.new(v.k, inp)
        elif isinstance(v, str): inp.default_value = (*srgb(v), 1)
        elif isinstance(v, (tuple, list)) and inp.type == 'RGBA' and len(v) == 3: inp.default_value = (*v, 1)
        else: inp.default_value = v
    def node(s, t, props=None, out=0, **inp):
        n = s.nt.nodes.new(t); [setattr(n, k, v) for k, v in (props or {}).items()]
        for k, v in inp.items(): s.put(n.inputs[int(k[1:]) if k[0] == '_' and k[1:].isdigit() else k.replace('_', ' ')], v)
        return X(s, n.outputs[out])
    def attr(s, n, out='Fac'): return s.node('ShaderNodeAttribute', {'attribute_name': n}, out=out)
    def math(s, op, *a):
        n = s.nt.nodes.new('ShaderNodeMath'); n.operation = op; [s.put(n.inputs[i], v) for i, v in enumerate(a)]; return X(s, n.outputs[0])
    def ss(s, x, a, b, lo=0., hi=1.):
        n = s.nt.nodes.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'
        if a > b: a, b, lo, hi = b, a, hi, lo
        for i, v in enumerate((x, a, b, lo, hi)): s.put(n.inputs[i], v)
        return X(s, n.outputs[0])
    def mix(s, a, b, f):
        n = s.nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return X(s, n.outputs[2])
    def mul(s, a, b, f=1.):
        n = s.nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = 'MULTIPLY'; s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return X(s, n.outputs[2])
    def vec(s, x, y, z): return s.node('ShaderNodeCombineXYZ', None, X=x, Y=y, Z=z)
    def sep(s, v, i): return s.node('ShaderNodeSeparateXYZ', None, i, Vector=v)
    def map(s, v, sc=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0)): return s.node('ShaderNodeMapping', None, Vector=v, Scale=sc, Location=loc, Rotation=rot)
    def noise(s, sc, det=4, rough=.55, dist=0., v=None, st=None, off=None):
        s.seed += 1; v = s.pos if v is None else v; v = s.map(v, st or (1, 1, 1), (s.seed*3.7 if off is None else off, s.seed*1.3, 0))
        return s.node('ShaderNodeTexNoise', None, 0, Vector=v, Scale=sc, Detail=det, Roughness=rough, Distortion=dist)
    def vor(s, sc, feat='F1', v=None, out=0, rand=1.): return s.node('ShaderNodeTexVoronoi', {'feature': feat}, out, Vector=s.pos if v is None else v, Scale=sc, Randomness=rand)
    def ao(s, d=.02, inside=False): return s.node('ShaderNodeAmbientOcclusion', {'inside': inside, 'samples': 8}, 1, Distance=d)
    def edge(s, r=.0015, a=.02, b=.35):
        """倒角法线与真实法线夹角 → 棱边磨损遮罩"""
        n = s.nt.nodes.new('ShaderNodeBevel'); n.samples = 6; n.inputs[0].default_value = r; g = s.nt.nodes.new('ShaderNodeNewGeometry')
        d = s.nt.nodes.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; s.nt.links.new(n.outputs[0], d.inputs[0]); s.nt.links.new(g.outputs['Normal'], d.inputs[1])
        return s.ss(1-X(s, d.outputs['Value']), a, b)
    def up(s): return s.sep(s.node('ShaderNodeNewGeometry', out='Normal'), 2)
    def img(s, name, v=None, nc=False, out=0, ext='CLIP', itp='Cubic'):
        p = name if os.path.isabs(name) else os.path.join(W['art'], name+'.png'); im = bpy.data.images.load(p, check_existing=True)
        if nc: im.colorspace_settings.name = 'Non-Color'
        n = s.nt.nodes.new('ShaderNodeTexImage'); n.image = im; n.extension = ext; n.interpolation = itp; s.nt.links.new((s.uv if v is None else v).k, n.inputs[0]); return X(s, n.outputs[out])
    def scratches(s, sc=60, w=.03, v=None, n=2):
        """直而细的划痕：Voronoi 单元内随机平面与表面的交线；sc 约为 1/划痕长度(1/m)"""
        o = None
        for k in range(n+1):
            f = sc*(.45, .9, 1.7, 2.6)[k]; q = s.map(s.pos if v is None else v, loc=(k*3.1, k*1.7, k*.9)); vn = s.nt.nodes.new('ShaderNodeTexVoronoi'); s.put(vn.inputs['Vector'], q); vn.inputs['Scale'].default_value = f
            P = X(s, vn.outputs['Position']); C = X(s, vn.outputs['Color']); vm = lambda op, a, b, i=0: (lambda nd: (setattr(nd, 'operation', op), s.put(nd.inputs[0], a), s.put(nd.inputs[1], b), X(s, nd.outputs[i]))[-1])(s.nt.nodes.new('ShaderNodeVectorMath'))
            d = vm('DOT_PRODUCT', vm('SUBTRACT', q, P), vm('NORMALIZE', vm('SUBTRACT', C, (.5, .5, .5)), (0, 0, 0)), 1).abs(); on = s.ss(s.sep(C, 1), .35, .45); wd = .0045*w/.03/f*60/max(60, sc)
            l = s.ss(d, wd*(1.3-.3*k), wd*.25)*s.ss(X(s, vn.outputs['Distance']), .62, .25)*on*s.ss(s.noise(sc*.4, 3), .42, .6); o = l if o is None else o.max(l)
        return o
    # --- 通用旧化：缝隙积垢 / 朝上落灰 / 污渍
    def age(s, c, r, dust=.5, cav=.7, stain=.35, cd=.012, dirt='#3a2e22', dustc='#a2957f', sc=1., mt=None, stc='#5a452e'):
        a = 1-s.ao(cd); n = s.noise(40*sc, 6, .65); n2 = s.noise(13*sc, 7, .68, .6); n3 = s.noise(260*sc, 3)
        if stain:
            f = s.ss(n2+(n-.5)*.35, .53, .68)*stain; c = s.mul(c, s.mix('#ffffff', stc, .75), f); r = r+f*.15
        if cav:
            f = (s.ss(a+(n-.5)*.5, .18, .75)*cav); c = s.mix(c, dirt, f); r = s.lerp(r, .85, f); mt = None if mt is None else mt*(1-f)
        if dust:  # 均匀薄灰 + 细颗粒 + 指抹掉的干净条痕，避免“云雾状”噪声感
            wipe = s.ss(s.noise(26*sc, 3, .5, 1.2, st=(1, .35, 1)), .60, .68); g = (n-.5)*.7+(n3-.5)*.5; f = s.ss(s.up(), .15, .95)*s.math('MAXIMUM', 0., s.math('MINIMUM', 1., .62+g+(n2-.5)*.7))*(1-wipe*.7)*dust*.62; c = s.mix(c, dustc, f); r = s.lerp(r, .93, f); mt = None if mt is None else mt*(1-f*.9)
        return (c, r) if mt is None else (c, r, mt)
    def lerp(s, a, b, f): return (1-f)*a+f*b
    def out(s, c, r=.5, mt=0., h=None, aod=.03, nmap=None, hs=1.):
        """h: 高度(米)"""
        s.passes = {}
        n = s.nt.nodes
        bs = n.new('ShaderNodeBsdfDiffuse')
        nn = nmap.k if nmap else None
        if h is not None:
            b = n.new('ShaderNodeBump'); b.inputs['Distance'].default_value = 1; b.inputs['Strength'].default_value = hs; s.put(b.inputs['Height'], h)
            if nn: s.nt.links.new(nn, b.inputs['Normal'])
            nn = b.outputs[0]
        if nn: s.nt.links.new(nn, bs.inputs['Normal'])
        e = n.new('ShaderNodeEmission'); s.put(e.inputs[0], c)
        cr = n.new('ShaderNodeCombineColor'); s.put(cr.inputs[0], s.ao(aod)); s.put(cr.inputs[1], s.math('MINIMUM', s.math('MAXIMUM', r, .04), 1.)); s.put(cr.inputs[2], mt)
        e2 = n.new('ShaderNodeEmission'); s.nt.links.new(cr.outputs[0], e2.inputs[0])
        s.mat['p'] = 1; s.passes = dict(c=e.outputs[0], orm=e2.outputs[0], n=bs.outputs[0]); s.set('c'); ALLM[s.mat.name] = s; return s.mat
    def set(s, p): s.nt.links.new(s.passes[p], s.o.inputs[0])
ALLM = {}

# ------------------------------------------------------------------ 道具条目
class Part:
    def __init__(s, g, mat, tris, thick=0., low=None, ang=50, ext=.0018, d=1., offset=0.): s.g = g; s.mat = mat; s.tris = tris; s.thick = thick; s.low = low; s.ang = ang; s.ext = ext; s.d = d; s.offset = offset
class Item:
    def __init__(s, id, cn, place, note='', dens=None): s.id = id; s.cn = cn; s.place = place; s.note = note; s.parts = []; s.dens = dens; s.clones = []
    def add(s, g, mat, tris, **k): p = Part(g, mat, tris, **k); s.parts.append(p); return p
    def all(s): return np.vstack([p.g.v for p in s.parts])
    def xf(s, m):
        m = Matrix(m); s.clones = [m@c@m.inverted() for c in s.clones]
        for p in s.parts:
            p.g.mat(m)
            if p.low: p.low.mat(m)
    def settle(s, down): s.xf(settle(join([p.g for p in s.parts]), down))
    def base(s):
        v = s.all(); lo, hi = v.min(0), v.max(0); t = Matrix.Translation((-(lo[0]+hi[0])/2, -(lo[1]+hi[1])/2, -lo[2])); s.xf(t); return s
def mirrorx(g):
    g = g.copy(); g.v = g.v*A(-1, 1, 1); return g.flip()

def set_sharp(me, ang): me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(ang))
def weighted(me):
    """按面积加权的自定义法线：大平面保持平直，减轻法线贴图负担"""
    o = tmpo(me); m = o.modifiers.new('w', 'WEIGHTED_NORMAL'); m.keep_sharp = True; m.weight = 70
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg).to_mesh(); n = np.empty(len(e.loops)*3, 'f'); e.corner_normals.foreach_get('vector', n)
    o.evaluated_get(dg).to_mesh_clear(); bpy.data.objects.remove(o); me.normals_split_custom_set(n.reshape(-1, 3))
def build(items, car, size=2048, target=None, pad=4, verbose=True):
    """减面 → xatlas 图集 → 逐部件烘焙 → 合并。返回 {id: object}, maps(npy 已存盘)"""
    import xatlas
    sc = bpy.context.scene; t0 = time.time(); atlas = xatlas.Atlas(); recs = []
    for it in items:
        L = max(np.ptp(it.all(), axis=0)); dn = it.dens or 1.; dn = dn*(L/.2)**-.45
        for p in it.parts:
            lo = decimate(p.low or p.g, None if p.low else p.tris)
            hi = p.g
            if p.thick: lo = solidify(lo, p.thick, p.offset); hi = solidify(hi, p.thick, p.offset)
            me = lo.mesh(f'{it.id}_lo'); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='SHORT_EDGE'); bm.to_mesh(me); bm.free(); set_sharp(me, p.ang); weighted(me)
            v = np.empty(len(me.vertices)*3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); ix = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', ix)
            nn = np.empty(len(me.loops)*3, 'f'); me.corner_normals.foreach_get('vector', nn); nn = nn.reshape(-1, 3)
            # 按 (顶点, 角法线) 拆点，让 xatlas 在硬边处切缝
            key = np.column_stack([ix, np.round(nn*50).astype(int)]); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
            atlas.add_mesh((v[ix][first]*dn*p.d).astype('f'), inv.reshape(-1, 3).astype(np.uint32), nn[first].astype('f'))
            recs.append((it, p, me, hi))
    co = xatlas.ChartOptions(); co.max_cost = 3.; co.normal_deviation_weight = 1.4; co.roundness_weight = .01; co.straightness_weight = 4.; co.normal_seam_weight = 2.; co.max_iterations = 4
    lo_t, hi_t, best = 0., None, None; ar = sum(((lambda V, T: np.linalg.norm(np.cross(V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]]), axis=1).sum()/2)(*(lambda me: (np.array([v.co for v in me.vertices]), np.array([p.vertices[:] for p in me.polygons])))(m))*((it.dens or 1)*(max(np.ptp(it.all(), axis=0))/.2)**-.45*p.d)**2 for it, p, m, _ in recs))
    tpu = math.sqrt(size*size*.78/ar)
    for k in range(9):
        po = xatlas.PackOptions(); po.resolution = size; po.texels_per_unit = tpu; po.padding = pad; po.bilinear = True; po.rotate_charts = True; po.bruteForce = k < 0
        atlas.generate(co, po)
        if atlas.atlas_count == 1 and atlas.height <= size: best = [atlas.get_mesh(i) for i in range(len(recs))], tpu, atlas.width, atlas.height, atlas.utilization; break
        tpu *= .955
    ms, tpu, aw, ah, ut = best
    if verbose: print(f'ATLAS {car}: {len(recs)} parts charts={atlas.chart_count} {aw}x{ah} util={ut:.2f} t={time.time()-t0:.0f}s', flush=True)
    imgs = {k: bpy.data.images.new(f'bk_{car}_{k}', size, size, alpha=True, float_buffer=True) for k in ('c', 'orm', 'n')}
    for im in imgs.values(): im.colorspace_settings.name = 'Non-Color'
    imgs['c'].colorspace_settings.name = 'Linear Rec.709' if 'Linear Rec.709' in [i.identifier for i in imgs['c'].colorspace_settings.bl_rna.properties['name'].enum_items] else 'Non-Color'
    bmat = bpy.data.materials.new('bake'); bmat.use_nodes = True; tn = bmat.node_tree.nodes.new('ShaderNodeTexImage'); bmat.node_tree.nodes.active = tn
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.kernel_optimization_level = 'OFF'; pr.get_devices(); [setattr(d, 'use', d.type == 'METAL') for d in pr.devices]
    sc.cycles.use_denoising = False; sc.render.bake.margin = 0; sc.render.bake.use_clear = False; sc.render.bake.normal_space = 'TANGENT'
    out = {}; byit = {}
    for i, (it, p, me, hi) in enumerate(recs):
        vm, idx, uv = ms[i]; u = me.uv_layers.get('src'); me.uv_layers.remove(u) if u else None; u = me.uv_layers.new(name='uv0')
        uu = uv[idx.ravel()]*A(aw, ah)/size if uv.max() <= 1.001 else uv[idx.ravel()]/size
        u.data.foreach_set('uv', uu.astype('f').ravel()); me.materials.clear(); me.materials.append(bmat); byit.setdefault(it.id, [it, []])[1].append((p, me, hi))
    mask = [];
    for id, (it, L) in byit.items():
        his = []; t1 = time.time()
        for p, me, hi in L:
            hm = hi.mesh(f'{id}_hi'); hm.shade_smooth(); hm.set_sharp_from_angle(angle=math.radians(42)); hm.materials.append(p.mat); ho = tmpo(hm, 'hi'); lo = tmpo(me, 'lo'); lo.hide_render = True; his.append((ho, lo, p))
        for ps in ('c', 'orm', 'n'):
            tn.image = imgs[ps]; [ALLM[p.mat.name].set(ps) for _, _, p in his if p.mat.name in ALLM]; sc.cycles.samples = {'c': 12, 'orm': 24, 'n': 12}[ps]
            for ho, lo, p in his:
                for o in bpy.context.selected_objects: o.select_set(False)
                ho.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo; lo.hide_render = False
                bpy.ops.object.bake(type='NORMAL' if ps == 'n' else 'EMIT', use_selected_to_active=True, cage_extrusion=p.ext, max_ray_distance=p.ext*4, margin=0, use_clear=False, normal_space='TANGENT')
                lo.hide_render = True
        for ho, lo, p in his: kill(ho)
        # 合并低模（含镜像/复制件共用 UV）
        gs = [lo for _, lo, _ in his]
        for m in it.clones:
            for lo in list(gs)[:len(his)]:
                c = lo.copy(); c.data = lo.data.copy(); c.data.transform(m)
                if m.determinant() < 0: c.data.flip_normals()
                bpy.context.scene.collection.objects.link(c); gs.append(c)
        for o in bpy.context.selected_objects: o.select_set(False)
        for lo in gs: lo.select_set(True); lo.hide_render = False
        bpy.context.view_layer.objects.active = gs[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = o.data.name = f'prop__{id}'
        v = np.array([x.co for x in o.data.vertices]); lo_, hi_ = v.min(0), v.max(0); o.data.transform(Matrix.Translation((-(lo_[0]+hi_[0])/2, -(lo_[1]+hi_[1])/2, -lo_[2])))
        for a in ('rest', 'tag'):
            if a in o.data.attributes: o.data.attributes.remove(o.data.attributes[a])
        o['cn'] = it.cn; o['place'] = it.place; o['note'] = it.note; o.hide_render = True; out[id] = o
        if verbose: print(f'  {id}: {len(o.data.polygons)} tris  {np.round(hi_-lo_, 3)} bake {time.time()-t1:.0f}s', flush=True)
    os.makedirs(W['tmp'], exist_ok=True)
    for k, im in imgs.items():
        a = np.empty(size*size*4, 'f'); im.pixels.foreach_get(a); np.save(os.path.join(W['tmp'], f'{car}_{k}.npy'), a.reshape(size, size, 4)[..., :3].astype(np.float16)); bpy.data.images.remove(im)
    # UV 三角，用于外部边缘扩展的覆盖遮罩
    T = []
    for o in out.values():
        q = np.empty(len(o.data.loops)*2, 'f'); o.data.uv_layers['uv0'].data.foreach_get('uv', q); T.append(q.reshape(-1, 3, 2))
    np.save(os.path.join(W['tmp'], f'{car}_uvtri.npy'), np.concatenate(T)); print(f'BAKED {car} {time.time()-t0:.0f}s', flush=True)
    return out

# ------------------------------------------------------------------ 贴合 / 揉皱
def bvh(g):
    from mathutils.bvhtree import BVHTree
    o = np.concatenate([[0], np.cumsum(g.sz)]); return BVHTree.FromPolygons([tuple(v) for v in g.v], [tuple(int(k) for k in g.idx[o[i]:o[i+1]]) for i in range(len(g.sz))])
def ray(tree, P, d=(0, 0, -1), miss=0.):
    """每点沿 d 投射，返回命中点（未命中 -> 原点沿 d 到 miss 平面）"""
    d = Vector(d); out = np.empty((len(P), 3)); hit = np.zeros(len(P), bool)
    for i, p in enumerate(P):
        h = tree.ray_cast(Vector(p), d)
        if h[0] is None: q = np.array(p); q[2] = miss; out[i] = q
        else: out[i] = h[0]; hit[i] = True
    return out, hit
def pbd(X, h, ext, steps=140, it=10, stretch=1., shear=.6, bend=.12, sep=.0, grav=0., damp=.92, bend2=0.):
    """网格布片的位置动力学（红黑分组投影）。X:(nu,nv,3)；h:(du,dv) 静止间距；ext(X,t) 外部约束就地修改；sep 自碰撞最小距离"""
    X = X.copy(); V = np.zeros_like(X); nu, nv = X.shape[:2]; I, J = np.meshgrid(np.arange(nu), np.arange(nv), indexing='ij'); I = I.ravel(); J = J.ravel(); far = (np.abs(I[:, None]-I[None]) > 2) | (np.abs(J[:, None]-J[None]) > 2) if sep else None
    du, dv = h; dg = math.hypot(du, dv)
    def con(a, b, L, k):  # a,b: 切片视图
        d = b-a; l = np.linalg.norm(d, axis=-1, keepdims=True)+1e-12; c = d*(.5*k*(l-L)/l); a += c; b -= c
    for s in range(steps):
        t = (s+1)/steps; P = X.copy(); X += V*damp; X[..., 2] -= grav
        for q in range(it):
            for o in (0, 1):
                n = (nu-o)//2*2; con(X[o:o+n:2], X[o+1:o+n:2], du, stretch); m = (nv-o)//2*2; con(X[:, o:o+m:2], X[:, o+1:o+m:2], dv, stretch)
                m = nu-1; con(X[o:m:2, :-1], X[o+1:m+1:2, 1:], dg, shear); con(X[o:m:2, 1:], X[o+1:m+1:2, :-1], dg, shear)
            for o in range(4):
                a = X[o::4]; b = X[o+2::4]; n = min(len(a), len(b)); con(a[:n], b[:n], 2*du, bend); a = X[:, o::4]; b = X[:, o+2::4]; n = min(a.shape[1], b.shape[1]); con(a[:, :n], b[:, :n], 2*dv, bend)
            if bend2:
                for k in (4, 7):
                    for o in range(2*k):
                        a = X[o::2*k]; b = X[o+k::2*k]; n = min(len(a), len(b)); con(a[:n], b[:n], k*du, bend2) if n else 0; a = X[:, o::2*k]; b = X[:, o+k::2*k]; n = min(a.shape[1], b.shape[1]); con(a[:, :n], b[:, :n], k*dv, bend2) if n else 0
            if sep and q % 4 == 3:
                Y = X.reshape(-1, 3); G2 = Y@Y.T; q2 = np.diag(G2); D = q2[:, None]+q2[None]-2*G2; a, b = np.where((D < sep*sep) & far); 
                if len(a): d = Y[a]-Y[b]; l = np.linalg.norm(d, axis=1, keepdims=True)+1e-9; c = d/l*(sep-l)*.5; ac = np.zeros_like(Y); cn = np.zeros(len(Y)); np.add.at(ac, a, c); np.add.at(cn, a, 1); Y += ac/np.maximum(cn, 1)[:, None]*1.3
            ext(X, t)
        V = X-P
    return X
def grid_g(X, sub=1, flip=False):
    """(nu,nv,3) → 曲面，sub 次细分平滑"""
    nu, nv = X.shape[:2]; g = surf(lambda u, v: (X[..., 0], X[..., 1], X[..., 2]), nu-1, nv-1, flip=flip); r = g.uv.copy(); g = subdiv(g, sub) if sub else g; return g
def wad(size, r1, n=44, steps=150, seed=0, bend=.10, sq=(1, 1, .8), sep=None, sub=1, flat=0.):
    """方纸在收缩椭球壳内揉成团"""
    rg = np.random.default_rng(seed); m = max(4, int(n*size[1]/size[0])); U, V = np.meshgrid(np.linspace(-.5, .5, n), np.linspace(-.5, .5, m), indexing='ij'); X = np.stack([U*size[0], V*size[1], 0*U], -1); k = X.reshape(-1, 3)
    X[..., 2] += (vnoise(k, 5/size[0], seed, 3)*size[0]*.14).reshape(n, m); X += rg.normal(size=X.shape)*size[0]*.004; r0 = np.linalg.norm(X, axis=-1).max()*1.02; S = A(*sq); h = (size[0]/(n-1), size[1]/(m-1)); ax = nrm(rg.normal(size=(3, 3)))
    def ext(X, t):
        r = lerp(r0, r1, min(1, t*1.25)**.8); Y = X/S; d = nrm(Y); l = np.linalg.norm(Y, axis=-1, keepdims=True); lim = r*(1+.16*np.sin((d@ax[0])*5+seed)+.12*np.sin((d@ax[1])*8+1))[..., None]; X[:] = np.where(l > lim, d*lim, Y)*S
        if flat: X[..., 2] = np.maximum(X[..., 2], -r1*S[2]*flat)
    f = os.path.join(W['tmp'], 'sim'); os.makedirs(f, exist_ok=True); f = os.path.join(f, 'wad_'+'_'.join(str(x) for x in (*size, r1, n, steps, seed, bend, *sq, sep, flat))+'.npy')
    if os.path.exists(f): X = np.load(f)
    else: X = pbd(X, h, ext, steps, 8, bend=bend, sep=sep or min(h)*.62, damp=.8); np.save(f, X)
    return grid_g(X, sub)

def shell(g, off=.002, vox=.0012, tris=600, back=.0014):
    """揉团外壳：取薄片团外包络（最大外连通面）作低模，褶皱由高模烘焙"""
    import openvdb; from collections import defaultdict
    h = subdiv(g, 1, True); t = bvh(h); lo, hi = g.lo-4*vox-off, g.hi+4*vox+off; ax = [np.arange(lo[i], hi[i], vox) for i in range(3)]; P = np.stack(np.meshgrid(*ax, indexing='ij'), -1); d = np.full(P.shape[:3], 3*vox, 'f')
    for i in np.ndindex(d.shape):
        q = t.find_nearest(Vector(P[i]), off+3*vox)
        if q[0] is not None: d[i] = q[3]-off
    # 外部洪泛：内腔全部填实
    out = d > 0; f = np.zeros_like(out); f[0] = out[0]
    while True:
        n = f.copy()
        for a in range(3): n |= np.roll(f, 1, a) | np.roll(f, -1, a)
        n &= out
        if (n == f).all(): break
        f = n
    d = np.where(out & ~f, -vox, d); gr = openvdb.FloatGrid(3*vox); gr.copyFromArray(np.ascontiguousarray(d)); v, q = gr.convertToQuads(0); q = np.asarray(q)[:, ::-1]; o = G(v*vox+lo, q.ravel().astype(int), np.full(len(q), 4)); a = o.v[q[:, 0]]
    if (a*np.cross(o.v[q[:, 1]]-a, o.v[q[:, 2]]-a)).sum() < 0: o.flip()
    o = smooth(o, 4, .5); o = decimate(o, tris); me = o.mesh(merge=0); N = np.empty(len(me.vertices)*3, 'f'); me.vertices.foreach_get('normal', N); o = from_mesh(me); bpy.data.meshes.remove(me); o.v -= N.reshape(-1, 3)*back; o.rest = o.v.copy(); return o

def fold(P, p0, f, R_):
    """等距折叠：越过折线(p0, 方向 f)的部分绕半径 R_ 向上翻折"""
    f = nrm(A(*f, 0)); n = np.cross(f, A(0, 0, 1)); d = P-A(*p0, 0); q = d@n; z = P[..., 2]; th = np.clip(q/R_, 0, np.pi); e = np.where(q > np.pi*R_, q-np.pi*R_, 0); pq = np.where(q > 0, (R_-z)*np.sin(th)-e, q); nz = np.where(q > 0, R_-(R_-z)*np.cos(th), z); o = P+(pq-q)[..., None]*n; o[..., 2] = nz; return o

def hairs(g, n_, L, w, seed=0, lift=.35, skip=None, clump=60, down=(0, 0, -1), seg=3):
    """真实毛束（细带几何）用于高模烘焙。uv.x = 2+随机亮度"""
    rg = np.random.default_rng(seed); me = g.mesh(merge=0); N = np.empty(len(me.vertices)*3, 'f'); me.vertices.foreach_get('normal', N); N = nrm(N.reshape(-1, 3).astype(float)); bpy.data.meshes.remove(me)
    i = rg.integers(0, len(g.v), n_); i = i if skip is None else i[rg.random(n_) > skip[i]]; P = g.v[i]; N = N[i]; f = np.stack([vnoise(P, clump, seed+k, 2) for k in range(3)], 1)*1.5+A(*down)+rg.normal(size=P.shape)*.35; T = nrm(f-N*(f*N).sum(1)[:, None]); S = np.cross(N, T); l = L*(.6+.7*rg.random(len(P)))[:, None]; W_ = w*(.7+.6*rg.random(len(P)))[:, None]; V = []
    for k in range(seg+1):
        t = k/seg; c = P+T*l*t+N*l*lift*(np.sin(t*2.2)*.75)-N*.0006; hw = W_*(1-.75*t**2)*.5; V += [c-S*hw, c+S*hw]
    V = np.stack(V, 1); m = len(P); b = np.arange(m)[:, None]*(2*(seg+1)); q = np.concatenate([[2*k, 2*k+2, 2*k+3, 2*k+1] for k in range(seg)]); ix = (b+q[None]).reshape(m, seg, 4)
    rnd = np.repeat(2+rg.random(m), seg*4); tt = np.tile(np.concatenate([[k/seg, (k+1)/seg, (k+1)/seg, k/seg] for k in range(seg)]), m); o = G(V.reshape(-1, 3), ix.ravel(), np.full(m*seg, 4), np.column_stack([rnd, tt])); o.tag = np.repeat(g.tag[i], 2*(seg+1)); o.rest = np.repeat(g.rest[i], 2*(seg+1), 0); return o
