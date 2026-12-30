"""中置跑车内饰 · 放样件（python3 + scipy）：桶椅、仪表台、门板、中央通道、门槛、隔板、前备箱内衬……
规则网格同时给出缝距/菱格坐标/规整 UV。复用 uph.py 的 surf/spl/pad 等基础函数。
用法：python3 int_sport_soft.py <hf.npz 外壳采样> <输出目录>
坐标：米，车头 -Y，驾驶位 +X，与 ext_sport.blend 对齐。"""
import sys, os, json
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uph import spl, sm, surf, pad, FAR
from scipy.interpolate import CubicSpline, RegularGridInterpolator, PchipInterpolator
from scipy.ndimage import gaussian_filter, distance_transform_edt

HF = {}
def field(k, a, b, s=0):
    """外壳采样场 -> 平滑插值函数；空洞用最近值填"""
    R = HF[k].astype(float); bad = np.isnan(R)
    if bad.any(): i = distance_transform_edt(bad, return_distances=False, return_indices=True); R = R[tuple(i)]
    if s: R = gaussian_filter(R, s)
    f = RegularGridInterpolator((HF[a], HF[b]), R, bounds_error=False, fill_value=None)
    return lambda u, v: ev(f, u, v)
def ev(f, u, v): u, v = np.broadcast_arrays(u, v); return f(np.stack([u, v], -1)).reshape(u.shape)
O = []; C = []
def add(name, s, group='cabin', mats=('leatherA', 'leatherB'), soft=1, dens=1., mir=False, tol=1.):
    """登记一片；mir=True 时再镜像一片（副驾侧固定件，归 cabin）"""
    O.append((name, group, s, mats, soft, dens, tol))
    if mir:
        m = dict(s); m['V'] = s['V']*[-1, 1, 1]; m['N'] = s['N']*[-1, 1, 1]; m['T'] = s['T'][:, ::-1]
        O.append((name+'_m', 'cabin', m, mats, soft, dens, tol))
def curve(P, r, mat, group='cabin', closed=0, mir=False):
    P = np.asarray(P, float); C.append([P.tolist(), r, mat, group, closed])
    if mir: C.append([(P*[-1, 1, 1]).tolist(), r, mat, 'cabin', closed])
def face(s, d):
    """统一朝向：d 为方向向量，或 ('to',点)/('from',点)"""
    if isinstance(d[0], str): v = (np.asarray(d[1])-s['V'])*(1 if d[0] == 'to' else -1)
    else: v = np.asarray(d, float)
    if (s['N']*v).sum() < 0: s['N'] = -s['N']; s['T'] = s['T'][:, ::-1]
    n = np.cross(s['V'][s['T'][:, 1]]-s['V'][s['T'][:, 0]], s['V'][s['T'][:, 2]]-s['V'][s['T'][:, 0]])
    if (n*s['N'][s['T'][:, 0]]).sum() < 0: s['T'] = s['T'][:, ::-1]
    return s
def multi(segs):
    """分段样条，段端=硬转折/缝；返回点列与段端列号"""
    P = []; S = []
    for k, (c, n) in enumerate(segs): q = spl(c, n); P.append(q if k == 0 else q[1:]); S.append(sum(map(len, P))-1)
    return np.concatenate(P), S[:-1]

# ============ 座椅 ============
CX = .335
KC = np.array([(-.500, .338), (-.440, .352), (-.300, .318), (-.130, .270), (-.030, .262), (.040, .300), (.082, .400), (.130, .550), (.178, .700), (.215, .815), (.248, .915), (.268, .985), (.274, 1.025)])
KR = np.array([(-.505, .345), (-.445, .392), (-.300, .408), (-.150, .412), (-.065, .432), (-.012, .480), (.018, .555), (.050, .650), (.095, .735), (.158, .812), (.212, .885), (.238, .955), (.262, 1.010)])
KW = np.array([.196, .210, .226, .234, .234, .230, .232, .240, .242, .212, .142, .128, .104])
_d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(KC, axis=0), axis=1))]
_k = PchipInterpolator(np.arange(13), _d)
_C, _R, _W = CubicSpline(_d, KC), PchipInterpolator(_d, KR), PchipInterpolator(_d, KW)
_sec = np.array([(0, 0), (.32, .0), (.58, .025), (.76, .14), (.885, .42), (.955, .74), (1, 1)]); _t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_sec, axis=0), axis=1))]; _t /= _t[-1]; _S = CubicSpline(_t, _sec)
def seatS(a, u):
    """a∈[-1,1] 横向，u∈[0,12] 脊线节点号（0 前唇 5 臀窝 12 头顶）"""
    a, u = np.broadcast_arrays(np.asarray(a, float), np.asarray(u, float)); d = _k(u); c = _C(d); r = _R(d); w = _W(d)*(1-.20*np.clip(1-u/1.1, 0, 1)**2.4-.22*np.clip((u-10.9)/1.1, 0, 1)**2.4); q = _S(np.abs(a)); X = np.sign(a)*q[..., 0]; H = q[..., 1:2]
    p = c+(r-c)*H; return np.stack([CX+w*X, p[..., 0], p[..., 1]], -1)
def seatN(a, u):
    e = 1e-3; n = np.cross(seatS(a+e, u)-seatS(a-e, u), seatS(a, u+e)-seatS(a, u-e)); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
    return n*np.sign((n*(np.array([CX, -.30, .85])-seatS(a, u))).sum(-1).mean())
def roll(d, L, r):
    q = np.clip(np.minimum(d, L-d)/r, 0, 1); return (1-(1-q)**2.5)**(1/2.5)
def padS(a0, a1, u0, u1, T, r=.024, n=30, m=40, crown=.006, cc=.10, sc=(), tc=(), flute=0, fl=(0, 0), depth=.010, mat=0, qm=None, wr=.0010, base=seatS, nrm=seatN):
    """曲面上的独立软垫：圆角矩形外形、边缘翻圆、分缝压槽、可选横向绗条。sc/tc 为缝所在 s/t∈(-1,1)"""
    def grid(n, k):
        g = np.sin(np.linspace(-np.pi/2, np.pi/2, n))*.55+np.linspace(-1, 1, n)*.45
        for x in k: g[np.argmin(np.abs(g-x))] = x
        return np.sort(g)
    tl = list(tc)
    if flute: tl += list(np.linspace(fl[0], fl[1], flute+1))
    s, t = grid(n, sc), grid(m, tl); S, T_ = np.meshgrid(s, t, indexing='ij')
    sp = S*(1-cc*np.abs(T_)**7*np.abs(S)); tp = T_*(1-cc*.8*np.abs(S)**7*np.abs(T_)); U = u0+(u1-u0)*(tp+1)/2
    f = lambda q: q(U) if callable(q) else np.full_like(U, q)
    A = f(a0)+(f(a1)-f(a0))*(sp+1)/2; B = base(A, U); N = nrm(A, U)
    si = np.concatenate([np.zeros((1, m)), np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=2), 0)]); sj = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(B, axis=1), axis=2), 1)], 1)
    h = roll(si, si[-1:], r)*roll(sj, sj[:, -1:], r); h = -.004+(T+.004)*h+crown*(1-S**2)*(1-T_**2)*h
    ci = [int(np.argmin(np.abs(s-x))) for x in sc]; rj = [int(np.argmin(np.abs(t-x))) for x in tl]
    g = np.zeros_like(h)
    for c in ci: g = np.maximum(g, np.exp(-((si-si[c])/.0075)**2))
    inner = (np.arange(n) >= ci[0]) & (np.arange(n) <= ci[-1]) if len(ci) > 1 else np.ones(n, bool)
    for q, j in enumerate(rj):
        x = np.exp(-((sj-sj[:, j:j+1])/.0075)**2)
        if q >= len(tc): x = x*inner[:, None]
        g = np.maximum(g, x)
    h = h-depth*g*np.clip(h/.02, 0, 1)
    if flute:
        ph = np.interp(np.arange(m), rj[len(tc):], np.arange(flute+1)); in_ = (T_ >= fl[0]) & (T_ <= fl[1]); h = h+.008*(np.abs(np.sin(np.pi*ph))**.6)[None]*in_*inner[:, None]*np.clip(h/.02, 0, 1)
    P = B+N*h[..., None]; cu = int(n//2)
    R = surf(P, ci, rj, mat, None, u0=cu, v0=0, wr=wr); E = R['E'].reshape(n, m, 2)
    if flute:
        E2 = np.full((n, m), FAR)
        for j in rj[:len(tc)]: E2 = np.minimum(E2, np.abs(sj-sj[:, j:j+1]))
        E[~inner, :, 1] = E2[~inner]
    # 收边处不出线脚
    ed = np.minimum(np.minimum(si, si[-1:]-si), np.minimum(sj, sj[:, -1:]-sj)); E[ed < .010] = FAR
    if qm is not None: R['Q'][:, 2] = (qm(S, T_)*np.clip((ed-.012)/.01, 0, 1)).ravel()
    R['E'] = E.reshape(-1, 2); R['ci'], R['rj'], R['si'], R['sj'] = ci, rj, si, sj; return face(R, np.asarray(N.reshape(-1, 3)))
def shell_loft():
    """碳纤一体壳：内外两层 + 圆边；肩部安全带孔挖穿"""
    a = np.sin(np.linspace(-np.pi/2, np.pi/2, 35))*.35+np.linspace(-1, 1, 35)*.65; u = np.unique(np.r_[np.linspace(0, 12, 46), 8.62, 9.12]); m = len(u); A, U = np.meshgrid(a, u, indexing='ij')
    I = seatS(A, U); N = seatN(A, U); th = .013; Od = I-N*th
    rim = lambda s: [I[-1 if s > 0 else 0]*(1-q)+Od[-1 if s > 0 else 0]*q+w*(np.array([s, 0, 0])*.5+np.r_[0, 0, 1]*.5) for q, w in ((.18, .0055), (.5, .0085), (.82, .0055))]
    P = np.stack([*I, *rim(1), *Od[::-1], *rim(-1)[::-1], I[0]])   # 闭合环
    # 首尾收口
    def cap(j, d):
        k = 35; q = P[:, j]; mm = (I[:, j]+Od[:, j])/2; full = np.concatenate([mm, np.repeat(mm[-1:], 3, 0), mm[::-1], np.repeat(mm[:1], 3, 0), mm[:1]]); dv = (P[:, j]-P[:, j-d]); dv /= np.linalg.norm(dv, axis=1, keepdims=True)
        return [full+(q-full)*.8+dv*.004, full+(q-full)*.35+dv*.0065, full+dv*.007]
    P = np.stack(cap(0, -1)[::-1]+[P[:, j] for j in range(m)]+cap(m-1, 1), 1)
    s = surf(P, (), (), 0, None, u0=17, loop=True, wr=0)
    # 内层朝向乘员
    n0 = s['N'].reshape(P.shape)[17, 8]; 
    if n0@(np.array([CX, -.3, .85])-P[17, 8]) < 0: s['N'] = -s['N']; s['T'] = s['T'][:, ::-1]
    nn = np.cross(s['V'][s['T'][:, 1]]-s['V'][s['T'][:, 0]], s['V'][s['T'][:, 2]]-s['V'][s['T'][:, 0]])
    if (nn*s['N'][s['T'][:, 0]]).sum() < 0: s['T'] = s['T'][:, ::-1]
    # 挖孔：|x-CX| 与 u 落在带孔矩形内的面
    ct = s['V'][s['T']].mean(1); hx, hz = np.abs(np.abs(ct[:, 0]-CX)-HOLE[0]), np.abs(ct[:, 2]-HOLE[1]); k = (((hx/HOLE[2])**4+(hz/HOLE[3])**4) < 1) & (ct[:, 1] > .10)
    s['T'] = s['T'][~k]; s['M'] = s['M'][~k]; return s
HOLE = (.094, .800, .040, .020)   # 孔心横距、高度、半宽、半高
def seats():
    sh = shell_loft(); add('shell', sh, mats=('carbon', 'carbon'), soft=0, mir=True, tol=1.)
    # 坐垫：前缘皮、中间翻毛皮横条
    ins = .70
    cm = lambda c: (lambda i, j: 0 if c[0] <= i < c[1] else 1)
    p = padS(-.60, .60, .42, 4.55, .036, r=.026, n=32, m=46, sc=(-ins, ins), tc=(), flute=5, fl=(-.50, .80), mat=0)
    ci, rj = p['ci'], p['rj']; j0 = rj[0]; idx = np.repeat(np.arange((32-1)*(46-1)), 2)
    def paint(p, n, m, f, keep=None):
        I, J = np.meshgrid(np.arange(n-1), np.arange(m-1), indexing='ij'); M = np.repeat(np.vectorize(f)(I, J).ravel(), 2)
        V = p['P'].reshape(-1, 3); x = np.arange(n*m).reshape(n, m); a, b, c, d = x[:-1, :-1], x[1:, :-1], x[1:, 1:], x[:-1, 1:]; T = np.stack([a, b, c, a, c, d], 2).reshape(-1, 3)
        ar = np.linalg.norm(np.cross(V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]]), axis=1); p['M'] = M[ar > 1e-10]; assert len(p['M']) == len(p['T'])
    paint(p, 32, 46, lambda i, j: 0 if ci[0] <= i < ci[1] and j >= j0 else 1)
    add('seat_cu', p, mats=('suede', 'leatherB'), dens=1.5, mir=True, tol=.55)
    # 靠背
    b = padS(-.60, .60, 5.45, 8.55, .034, r=.026, n=32, m=50, sc=(-ins, ins), flute=6, fl=(-.84, .60)); ci, rj = b['ci'], b['rj']; j1 = rj[-1]
    paint(b, 32, 50, lambda i, j: 0 if ci[0] <= i < ci[1] and j < j1 else 1); add('seat_bk', b, mats=('suede', 'leatherB'), dens=1.5, mir=True, tol=.55)
    # 翼面软垫：大腿、躯干
    for sg, nm in ((1, 'o'), (-1, 'i')):
        f = lambda lo, hi: (lo, hi) if sg > 0 else (-hi, -lo)
        t = padS(*f(.665, .985), 1.05, 4.75, .021, r=.018, n=22, m=36, crown=.004, cc=.16, sc=(.18*sg,), depth=.008); c = t['ci'][0]
        paint(t, 22, 36, (lambda i, j: 1 if i >= c else 0) if sg > 0 else (lambda i, j: 1 if i < c else 0)); add('seat_t'+nm, t, mats=('leatherA', 'leatherB'), dens=1.35, mir=True, tol=.6)
        t = padS(*f(.665, .985), 5.75, 8.70, .026, r=.020, n=22, m=36, crown=.006, cc=.16, sc=(.18*sg,), depth=.008); c = t['ci'][0]
        paint(t, 22, 36, (lambda i, j: 1 if i >= c else 0) if sg > 0 else (lambda i, j: 1 if i < c else 0)); add('seat_b'+nm, t, mats=('leatherA', 'leatherB'), dens=1.35, mir=True, tol=.6)
    # 头枕
    h = padS(-.80, .80, 9.62, 11.72, .040, r=.028, n=30, m=30, crown=.008, cc=.14, sc=(-.24, .24), depth=.008); ci = h['ci']
    paint(h, 30, 30, lambda i, j: 0 if ci[0] <= i < ci[1] else 1); add('seat_hd', h, mats=('leatherA', 'suede'), dens=1.35, mir=True, tol=.6)
    # 带孔阳极氧化护圈
    for sg in (1, -1):
        L = []
        for t in np.linspace(0, 2*np.pi, 40, endpoint=False):
            x = HOLE[2]*1.06*np.sign(np.cos(t))*abs(np.cos(t))**.5; z = HOLE[3]*1.12*np.sign(np.sin(t))*abs(np.sin(t))**.5
            # 反解 (a,u)
            L.append(onseat(CX+sg*HOLE[0]+x, HOLE[1]+z, .0015))
        curve(L, .0062, 'chrome', closed=1, mir=True)
def onseat(x, z, h=0.):
    """给定 x、z 求座椅内表面点（靠背段）"""
    a, u = (x-CX)/.25, 9.
    for _ in range(12):
        e = 1e-3; p = seatS(a, u); J = np.array([(seatS(a+e, u)-p)/e, (seatS(a, u+e)-p)/e])[:, [0, 2]].T; a, u = np.array([a, u])+np.linalg.lstsq(J, np.array([x-p[0], z-p[2]]), rcond=None)[0]; a = np.clip(a, -.98, .98); u = np.clip(u, 5, 12)
    return seatS(a, u)+seatN(np.array(a), np.array(u))*h

# ============ 仪表台 ============
X0 = .735
def dash():
    bump = lambda x, c, w: np.exp(-((x-c)/w)**4)
    dy = lambda x: .055*(abs(x)/X0)**2.6
    yf = lambda x: -1.285+.46*x*x
    X = np.unique(np.round(np.r_[np.linspace(-X0, X0, 74), -.52, .52, -.105, .105], 4))
    def top(x):
        br = .052*bump(x, .335, .185); pa = -.010*bump(x, -.40, .26); d = dy(x); e = -.010*sm(.70, X0, abs(x))
        return multi([([(yf(x), .762), (-1.10+d*.3, .778), (-.92+d*.6, .795+br*.35+pa*.5+e), (-.79+d, .803+br*.92+pa+e), (-.715+d, .801+br+pa+e), (-.672+d, .792+br*.98+pa+e)], 20), ([(-.672+d, .792+br*.98+pa+e), (-.655+d, .784+br*.95+pa+e), (-.647+d, .770+br*.80+pa+e), (-.655+d, .757+br*.55+pa+e)], 9), ([(-.655+d, .757+br*.55+pa+e), (-.676+d, .753+br*.35+pa+e), (-.700+d, .752)], 5)])
    G = [top(x) for x in X]; c = G[0][1]; P = np.stack([np.c_[np.full(len(g[0]), x), g[0]] for g, x in zip(G, X)], 1)
    # 两道纵缝
    rj = [int(np.argmin(np.abs(X-x))) for x in (-.52, -.105, .105, .52)]; s = surf(P, [c[0], c[1]], rj, lambda i, j: 1 if c[0] <= i < c[1] else 0, None, v0=0)
    E = s['E'].reshape(len(P), len(X), 2); E[c[0]:, :, 1] = FAR; E[c[1]-2:, :, 0] = FAR; s['E'] = E.reshape(-1, 2); add('dtop', face(s, ('from', (0, -.90, .60))), mats=('suede', 'leatherA'), dens=1.1)
    # 碳纤中段（内凹）
    fas = lambda x: multi([([(-.700+dy(x), .7535), (-.690+dy(x), .748), (-.686+dy(x), .725), (-.684+dy(x), .702), (-.688+dy(x), .688)], 9)])[0]
    P = np.stack([np.c_[np.full(9, x), fas(x)] for x in X], 1); add('dfas', face(surf(P, (), (), 0, wr=0), (0, 1, 0)), mats=('carbon', 'carbon'), soft=0)
    # 下部软包
    def low(x):
        d = dy(x); k = .012*bump(x, -.40, .24)
        return multi([([(-.700+d, .690), (-.668+d, .692), (-.642+d+k, .684), (-.632+d+k, .668)], 8), ([(-.632+d+k, .668), (-.630+d+k, .640), (-.641+d, .606), (-.668+d, .586), (-.72+d, .578)], 12), ([(-.72+d, .578), (-.90+d*.5, .572), (-1.108, .566)], 6)])
    G = [low(x) for x in X]; c = G[0][1]; P = np.stack([np.c_[np.full(len(g[0]), x), g[0]] for g, x in zip(G, X)], 1)
    rj = [int(np.argmin(np.abs(X-x))) for x in (-.105, .105)]; s = surf(P, [c[0]], rj, lambda i, j: 1 if i >= c[1] else 0); E = s['E'].reshape(len(P), len(X), 2); E[c[1]:] = FAR; s['E'] = E.reshape(-1, 2); add('dlow', face(s, ('from', (0, -.85, .65))), mats=('leatherB', 'suede'), dens=.9)
    L = [(x, *low(x)[0][c[0]]) for x in X]
    # 端盖：开门可见的仪表台侧面
    x = X0; t = np.concatenate([top(x)[0], fas(x)[1:], low(x)[0][1:]]); t = np.array([q for q in t if q[0] > -1.0] )
    mx = t.mean(0); R = [t+(mx-t)*q for q in (0, .015, .04, .5, .97)]; dx = [0, .004, .0055, .0055, .0055]; P = np.stack([np.c_[np.full(len(t), x+d), r] for d, r in zip(dx, R)], 1); add('dend', face(surf(P, (), (), 0, wr=0), (1, 0, 0)), mats=('carbon', 'carbon'), soft=0, mir=True)
    # 手套箱缝
    gl = [];
    for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for k in range(7): a = np.radians(a0+15*k); gl.append((-.40+sx*(.185-.02)+.02*np.cos(a), .640+sz*(.030-.016)+.016*np.sin(a)))
    def ylow(x, z): q = low(x)[0][c[0]-3:c[1]]; return np.interp(z, q[::-1, 1], q[::-1, 0])
    D = []
    for k in range(len(gl)):
        a, b = np.array(gl[k]), np.array(gl[(k+1) % len(gl)]); n = max(1, int(np.linalg.norm(b-a)/.02)); D += [a+(b-a)*j/n for j in range(n)]
    curve([(x, ylow(x, z)+.0003, z) for x, z in D], .0020, 'piano', closed=1)
    return dict(dy=dy, fas=fas, low=low)

# ============ 中央通道 ============
CON = PchipInterpolator([-.690, -.60, -.50, -.38, -.22, 0, .16, .335], [.618, .590, .548, .512, .492, .482, .480, .482])
CONW = PchipInterpolator([-.690, -.60, -.45, -.25, 0, .335], [.082, .082, .084, .086, .086, .090])
def console():
    Y = np.unique(np.round(np.r_[np.linspace(-.690, -.345, 16), -.319, -.111, np.linspace(-.29, -.14, 6), np.linspace(-.09, .335, 16)], 4))
    half = [([(0, 0), (.36, 0), (.72, 0)], 4), ([(.72, 0), (.86, -.0005), (.93, -.0025)], 5), ([(.93, -.0025), (.985, -.007), (1, -.016), (.985, -.026), (.90, -.036)], 9), ([(.90, -.036), (.5, -.040), (0, -.041)], 6)]
    R, _ = multi(half); n0 = len(R)-1; S = np.concatenate([R[::-1]*[-1, 1], R[1:]]); P = np.zeros((len(S), len(Y), 3))
    for j, y in enumerate(Y):
        w = CONW(y); z = CON(y); sl = (CON(y+.01)-CON(y-.01))/.02 if -.68 < y < .32 else 0; n = np.array([-sl, 1])/np.hypot(sl, 1); P[:, j, 0] = S[:, 0]*w; P[:, j, 1] = y+n[0]*S[:, 1]; P[:, j, 2] = z+n[1]*S[:, 1]
    s = surf(P, (), (), 0, u0=n0, wr=0); ct = s['V'][s['T']]; k = (ct[..., 1] > -.3195).all(1) & (ct[..., 1] < -.1105).all(1) & (np.abs(ct[..., 0]) < .0625).all(1); s['T'] = s['T'][~k]; s['M'] = s['M'][~k]; add('con', face(s, ('from', (0, -.18, .47))), mats=('carbon', 'carbon'), soft=0, dens=1.6, tol=.7)
    # 下部通道：前高后低，前段与悬浮桥之间留空
    zt = PchipInterpolator([-1.112, -.80, -.70, -.60, -.50, -.30, .10, .345], [.560, .555, .515, .400, .335, .315, .315, .330]); Y = np.linspace(-1.112, .345, 44)
    half = [([(0, 0), (.6, 0), (.84, -.003), (.95, -.018)], 8), ([(.95, -.018), (1., -.045), (1.01, -.12), (1.04, -1)], 8)]; R, c = multi(half); n0 = len(R)-1; S = np.concatenate([R[::-1]*[-1, 1], R[1:]]); P = np.zeros((len(S), len(Y), 3))
    for j, y in enumerate(Y):
        h = zt(y)-.196; P[:, j, 0] = S[:, 0]*.084; P[:, j, 1] = y; P[:, j, 2] = zt(y)+np.where(S[:, 1] > -.05, S[:, 1], S[:, 1]*h); P[:, j, 2] = np.maximum(P[:, j, 2], .196)
    s = surf(P, [n0-c[0], n0+c[0]], (), lambda i, j: 0, u0=n0); add('tun', face(s, ('from', (0, -.3, .20))), mats=('suede', 'suede'), dens=.7)
    # 肘托
    e = pad((0, .165, .500), (.076, .115, .024), 1, .020, 3.4, 44, 40, end=(.026,), edge=(40, 140)); V = e['V']; add('arm', e, mats=('leatherB', 'leatherB'), dens=1.2)

# ============ 门槛 / 地板 / 脚坑 ============
def floor():
    rout = PchipInterpolator([-.905, .09, .13, .17, .20, .26, .358], [.766, .766, .752, .702, .690, .688, .686]); Y = np.r_[-.8985, -.42, .05, .09, np.linspace(.11, .21, 6), .26, .355]
    sec = lambda y: multi([([(.546, .1965), (.563, .215), (.571, .255), (.5825, .325), (.592, .375), (.604, .4095), (.624, .4265)], 14), ([(.624, .4265), (.645, .4300), (.675, .4312), (rout(y)-.040, .4306), (rout(y)-.012, .4255), (rout(y), .4130)], 10)])[0]
    P = np.stack([np.c_[sec(y)[:, 0], np.full(23, y), sec(y)[:, 1]] for y in Y], 1); add('sill', face(surf(P, (), (), 0, wr=0), (-.4, 0, 1)), mats=('carbon', 'carbon'), soft=0, dens=1.1, mir=True, tol=0)
    # 地板：碳盆底（副驾/驾驶座下）+ 脚垫
    X, Y = np.linspace(-.574, .574, 9), np.r_[-1.116, -.8995, -.8965, -.40, .352]; P = np.stack([*np.meshgrid(X, Y, indexing='ij'), np.full((9, 5), .1965)], 2); k = (np.abs(P[..., 0]) > .497) & (P[..., 1] < -.8975); P[k, 0] = np.sign(P[k, 0])*.497; add('floor', face(surf(P, wr=0), (0, 0, 1)), mats=('carpet', 'carpet'), soft=0, dens=.7, tol=0)
    # 前围 + 斜踏板 + 侧壁（开口盒），一片绕过来
    toe = [(-.965, .1985), (-1.010, .215), (-1.075, .300), (-1.108, .390), (-1.112, .47), (-1.112, .580)]; T = spl(toe, 14); X = np.linspace(.082, .496, 3); P = np.stack([np.c_[np.full(14, x), T] for x in X], 0); add('toe', face(surf(P, wr=0), (0, 1, .4)), mats=('carpet', 'carpet'), soft=0, dens=.9, mir=True, tol=0)
    kp = np.array([(.4945, -1.115), (.4945, -1.03), (.4945, -.95), (.4955, -.910), (.503, -.8955), (.53, -.8945), (.62, -.8945), (.735, -.8945)]); Z = np.linspace(.197, .600, 3); K = np.concatenate([kp[:4], kp[4:]]); P = np.stack([np.c_[K, np.full(len(K), z)] for z in Z], 1); add('kick', face(surf(P, wr=0), (-.6, .8, 0)), mats=('carpet', 'carpet'), soft=0, dens=.8, mir=True, tol=0)
    # 脚垫
    def mat_(cx, hx, y0, y1, nm):
        cy, hy = (y0+y1)/2, (y1-y0)/2; h = .0065; zt = .2055; al = np.linspace(0, 2*np.pi, 57); r = .05
        def rr(q): # 圆角矩形外沿，q=向内缩
            a, b = hx-q, hy-q; rq = max(r-q, .010); p = []
            for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
                for k in range(14): t = np.radians(a0+90*k/13); p.append((cx+sx*(a-rq)+rq*np.cos(t), cy+sy*(b-rq)+rq*np.sin(t)))
            p.append(p[0]); return np.array(p).T
        prof = [(0, .197), (0, .2025), (.0012, zt), (.004, zt+.0012), (.012, zt+.0008), (.05, zt), (.10, zt), (.16, zt), (.99, zt)]
        P = np.stack([np.stack([*(rr(q) if q < .9 else (np.full(57, cx), cy+(rr(.16)[1]-cy)*.45)), np.full(57, z)], 1) for q, z in prof], 1); add(nm, face(surf(P, loop=False, wr=.0006), (0, 0, 1)), mats=('carpet', 'carpet'), soft=0, dens=1.15, mir=True)
        curve(np.stack([*rr(.003), np.full(57, zt+.0012)], 1)[:-1], .0040, 'piping', closed=1, mir=True)
    mat_(.296, .190, -.960, -.330, 'fmat')

# ============ 门板 ============
BELT = PchipInterpolator([-.92, -.6, -.3, -.05, .2, .36], [.795, .797, .806, .834, .866, .872])
def door():
    raw = field('door', 'dy', 'dz', 1.); D = lambda y, z: np.where(z > .60, raw(y, np.minimum(z, .80)), .7785)
    yr = PchipInterpolator([.20, .245, .29, .34, .39, .444, .524, .60, .69, .80, .88], [-.030, .030, .080, .128, .178, .226, .262, .302, .336, .332, .332]); yfr = PchipInterpolator([.20, .34, .49, .57, .63, .71, .80], [-.930, -.932, -.955, -.972, -.990, -.950, -.905])
    # 下段碳板（贴门内面，关门时藏在门槛外侧，只做驾驶门）
    Z = np.linspace(.205, .452, 9); t = np.linspace(0, 1, 5); P = np.stack([np.stack([np.interp(z, [.2, .24, .28, .4], [.7655, .7715, .7745, .7765])-.0025*np.ones(5), yfr(z)+.012+(yr(z)-yfr(z)-.024)*t, np.full(5, z)], 1) for z in Z], 0); add('d_low', face(surf(P, wr=0), (-1, 0, 0)), 'doorFL', ('plastic', 'plastic'), soft=0, dens=.7, tol=0)
    xl = lambda z: np.interp(z, [.2, .24, .28, .4, .46], [.7655, .7715, .7745, .7765, .7765])-.0025
    def lowp(a, b, q): z = .238+.176*b; ya, yb = -.865+.03*b, yr(z)-.055; return np.array([xl(z)-q, ya+(yb-ya)*a, z])
    G = [np.stack([[lowp(np.clip(.5+(a-.5)*(1-e), 0, 1), np.clip(.5+(b-.5)*(1-e*4), 0, 1), q) for a in np.linspace(0, 1, 5)] for b in np.linspace(0, 1, 9)], 0) for q, e in ((.0012, 0),)]
    P = G[0]; add('d_low2', face(surf(P, wr=0), (-1, 0, 0)), 'doorFL', ('carbon', 'carbon'), soft=0, dens=.9, tol=0)
    curve(np.concatenate([P[0], P[1:, -1], P[-1, ::-1][1:], P[::-1, 0][1:-1]]), .0022, 'piping', 'doorFL', 1)
    # 主软包：自下而上 口袋区(皮B) → 压条 → 嵌片(皮A 菱格) → 上沿翻卷(翻毛皮)
    prof = lambda y: multi([([(.440, .004), (.447, .013), (.468, .0165), (.520, .0165), (.572, .0160)], 11), ([(.572, .0160), (.590, .0170), (.640, .0190), (.690, .0180), (.722, .0150)], 12), ([(.722, .0150), (.742, .0230), (.766, .0300), (BELT(y)-.018, .0270), (BELT(y)-.004, .0170), (BELT(y)+.002, .004)], 13)])
    t = np.unique(np.r_[np.linspace(0, 1, 58)]); G, c = prof(0); n = len(G); P = np.zeros((n, len(t), 3)); fade = lambda y: 1-.62*sm(-.56, -.66, y)
    for j, q in enumerate(t):
        y0 = -.35; g = prof(yfr(.62)+.014+(yr(.62)-yfr(.62)-.028)*q)[0]
        for i in range(n):
            z = g[i, 0]; y = yfr(z)+.014+(yr(z)-yfr(z)-.028)*q; e = min(1, min(q, 1-q)*(yr(z)-yfr(z))/.016); P[i, j] = (D(y, z)-.002-g[i, 1]*fade(y)*(1-(1-e)**2.2), y, z)
    x = np.arange(n); qm = np.zeros((n, len(t))); L = 1.25; mz = np.clip(np.minimum(G[:, 0]-.585, .712-G[:, 0])/.010, 0, 1); mt = np.clip(np.minimum(t, 1-t)*L/.03-.8, 0, 1); qm = mz[:, None]*mt[None]
    s = surf(P, c, (), lambda i, j: 0, qm); E = s['E'].reshape(n, len(t), 2); E[:, :2] = FAR; E[:, -2:] = FAR; s['E'] = E.reshape(-1, 2); M = s['M'].copy()
    def seg(i0, i1, mats, nm, dens):
        a = np.arange(n*len(t)).reshape(n, len(t)); q = dict(P=P[i0:i1+1]); k = a[i0:i1+1].ravel(); r = np.full(n*len(t), -1); r[k] = np.arange(len(k)); T = r[s['T']]; o = (T >= 0).all(1); q.update({w: s[w][k] for w in ('V', 'N', 'Q', 'E', 'U')}); q['T'] = T[o]; q['M'] = np.zeros(o.sum(), int); add(nm, face(q, (-1, 0, 0)), 'doorFL', mats, dens=dens, mir=True)
    seg(0, c[0], ('leatherB', 'leatherB'), 'd_pk', 1.); seg(c[0], c[1], ('leatherA', 'leatherA'), 'd_in', 1.25); seg(c[1], n-1, ('suede', 'suede'), 'd_up', 1.1)
    # 碳纤飞翼扶手：自前下向后上掠起，断面鼓出
    yc = np.linspace(-.80, .245, 40); zc = PchipInterpolator([-.80, -.55, -.25, .05, .245], [.520, .556, .582, .600, .622])(yc); wd = PchipInterpolator([-.80, -.62, -.30, .05, .245], [.012, .026, .040, .036, .014])(yc); ot = PchipInterpolator([-.80, -.62, -.42, -.05, .15, .245], [.010, .020, .054, .060, .034, .010])(yc); al = np.linspace(0, 2*np.pi, 25); P = np.zeros((25, 40, 3))
    for j in range(40):
        cs, sn = np.cos(al), np.sin(al); u = np.sign(cs)*np.abs(cs)**.75; v = np.sign(sn)*np.abs(sn)**.75; bx = D(yc[j], .6)-.016; P[:, j] = np.stack([bx-ot[j]*(.5+.5*u), np.full(25, yc[j]), zc[j]+wd[j]*v*(1-.25*(.5+.5*u))+.006*(.5+.5*u)], 1)
    s = surf(P, wr=0, loop=True); add('d_wing', face(s, ('from', (.735, -.28, .575))), 'doorFL', ('carbon', 'carbon'), soft=0, dens=1.2, mir=True, tol=.7)
    # 扶手软垫：压在飞翼上面
    a = pad((.707, -.10, .635), (.032, .150, .014), 1, .013, 3., 32, 34, end=(), edge=(90,), R=[[1, 0, 0], [0, 1, -.075], [0, .075, 1]]); add('d_arm', a, 'doorFL', ('suede', 'suede'), dens=1., mir=True)
    # 拉带：皮带两端打铆，中段拱起
    tt = np.linspace(0, 1, 30); y = -.62+.30*tt; bow = np.sin(np.pi*np.clip((tt-.10)/.80, 0, 1))**.8*.034; z = .652+.020*tt; w = .0145; e = .0024; cs = [(-w, 0), (-w*.96, e*.8), (-w*.8, e), (0, e*1.15), (w*.8, e), (w*.96, e*.8), (w, 0), (w*.95, -e*.7), (0, -e), (-w*.95, -e*.7), (-w, 0)]
    P = np.stack([np.stack([D(y, .66)-.0225-bow-c1, y, z+c0], 1) for c0, c1 in cs], 0); s = surf(P, (2, 4), (), 0, loop=True, wr=.0003); add('d_strap', face(s, ('from', (.735, -.47, .66))), 'doorFL', ('leatherA', 'leatherA'), dens=1.3, mir=True)
    return D

# ============ 后隔板 / 置物台 / 立柱 ============
def rear():
    hw = .612; X = np.linspace(-hw, hw, 60); sec, c = multi([([(.3535, .1975), (.3535, .30), (.3525, .43)], 6), ([(.3525, .43), (.343, .445), (.341, .56), (.341, .70), (.343, .815), (.3515, .832)], 24), ([(.3515, .832), (.342, .845), (.338, .868), (.346, .893), (.372, .903)], 12), ([(.372, .903), (.386, .8995), (.50, .9135), (.62, .9315), (.686, .943)], 16)])
    P = np.zeros((len(sec), 60, 3))
    for j, x in enumerate(X): e = sm(hw, hw-.03, abs(x)); P[:, j] = np.c_[np.full(len(sec), x), sec[:, 0]+(1-e)*.012*(np.arange(len(sec)) < c[2]), sec[:, 1]]
    i = np.arange(len(sec)); rj = [int(np.argmin(np.abs(X-x))) for x in (-.33, 0, .33)]
    qm = np.zeros(P.shape[:2]); qm[:] = (np.clip(np.minimum(sec[:, 1]-.452, .822-sec[:, 1])/.012, 0, 1)*(i <= c[1]))[:, None]*np.clip((hw-.02-np.abs(X))/.02, 0, 1)[None]
    s = surf(P, c, (), lambda i, j: 1 if c[1] <= i < c[2] else 0, qm); add('bulk', face(s, (0, -1, .6)), mats=('suede', 'leatherA'), dens=1.25)
    # B 柱与后角
    b = field('bodyL', 'dy', 'dz', 1.2); Z = np.linspace(.428, 1.052, 26); Y = np.linspace(.252, .362, 9); YY, ZZ = np.meshgrid(Y, Z, indexing='ij'); lim = np.interp(Z, [.42, .60, .66, .75, .85, .90, .96, 1.0, 1.06], [.690, .686, .640, .590, .570, .572, .552, .515, .455]); xb = np.minimum(b(YY, ZZ), .70); PX = np.minimum(xb-.006, lim-.004)
    PX = gaussian_filter(np.repeat(lim[None]-.006, 9, 0), (0, 1.2)); P = np.stack([PX, YY, ZZ], 2); lead = [np.stack([PX[0]+q, np.full(26, .252+w), Z], 1) for q, w in ((.030, .004), (.014, -.004), (.004, -.003))]; P = np.concatenate([np.stack(lead), P]); add('bpil', face(surf(P, (), (), 0), (-1, -.4, 0)), mats=('suede', 'suede'), dens=.8, mir=True)
def polyfit_roof():
    x, y = HF['x'], HF['y']; R = HF['roof']; X, Y = np.meshgrid(x, y, indexing='ij'); k = ~np.isnan(R) & (np.abs(X) < .43) & (Y > -.45) & (Y < .46) & (R > 1.03); B = lambda X, Y: np.stack([np.ones_like(X), X**2, X**4, X**6, Y, Y**2, Y**3, X**2*Y, X**2*Y**2, X**4*Y], -1); c, *_ = np.linalg.lstsq(B(X[k], Y[k]), R[k], rcond=None); d = (R[k]-B(X[k], Y[k])@c).min(); return lambda X, Y: B(X, Y)@c+d
def roof():
    f = polyfit_roof(); X = np.unique(np.r_[np.linspace(-.445, .445, 26), [-.205, -.19, -.175, -.16, -.145, .145, .16, .175, .19, .205]]); Y = np.linspace(-.452, .475, 30); XX, YY = np.meshgrid(X, Y, indexing='ij'); Z = f(XX, YY)-.007-.006*sm(.0, .03, .175-np.abs(XX))+.004*np.exp(-((np.abs(XX)-.175)/.009)**2); P = np.stack([XX, YY, Z], 2)
    # 前沿卷边
    fr = [np.stack([X, np.full(len(X), -.452-q), Z[:, 0]+w], 1) for q, w in ((.004, .022), (.010, .010), (.007, .002))]; P = np.concatenate([np.stack(fr, 1), P], 1); cc = [int(np.argmin(np.abs(X-x))) for x in (-.175, .175)]; qm = np.zeros(P.shape[:2]); qm[cc[0]:cc[1]+1, 4:-1] = 1; qm *= np.clip((.160-np.abs(X))/.012, 0, 1)[:, None]*np.clip(np.minimum(P[17, :, 1]+.285, .44-P[17, :, 1])/.015, 0, 1)[None]
    s = surf(P, cc, (), lambda i, j: 1 if cc[0] <= i < cc[1] else 0, qm, wr=.0004); E = s['E'].reshape(*P.shape[:2], 2); E[:, :3] = FAR; s['E'] = E.reshape(-1, 2); add('head', face(s, (0, 0, -1)), mats=('headliner', 'suede'), dens=.9)
    # 前横梁软边
    curve([(x, -.462, float(f(np.array(x), np.array(-.45)))-.004) for x in np.linspace(-.44, .44, 21)], .0115, 'leatherB')
    # A 柱 + 顶边梁：扁椭圆截面扫掠
    path = np.array([(.708, -.930, .800), (.688, -.862, .850), (.662, -.765, .902), (.628, -.650, .955), (.592, -.535, 1.004), (.548, -.430, 1.046), (.508, -.335, 1.071), (.488, -.200, 1.082), (.482, -.040, 1.082), (.476, .120, 1.074), (.458, .260, 1.058), (.436, .380, 1.040), (.415, .480, 1.018)])
    Q = spl(path, 46); t = np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); inn = np.array([0, -.05, .62])-Q; inn -= t*(inn*t).sum(1, keepdims=True); inn /= np.linalg.norm(inn, axis=1, keepdims=True); sd = np.cross(t, inn); al = np.linspace(-np.pi*.62, np.pi*.62, 17); P = np.stack([Q+inn*.017*np.cos(a)+sd*.034*np.sin(a) for a in al], 0)
    s = surf(P, (8,), (), 0); add('apil', face(s, np.repeat(inn[None], 17, 0).reshape(-1, 3)), mats=('suede', 'suede'), dens=.7, mir=True)
    return f

# ============ 前备箱 ============
def bay():
    tub = field('tub', 'x', 'y3', .6); al = np.linspace(0, 2*np.pi, 81); cy = -1.812; e = 6.
    k = (np.abs(np.cos(al))**e+np.abs(np.sin(al))**e)**(-1/e); ox, oy = np.cos(al)*k, np.sin(al)*k; rim = lambda q: np.stack([ox*(.366+q), cy+oy*(.237+q)], 1); big = HF_max(HF['tub']); zr = np.maximum(big(*rim(.016).T), big(*rim(.030).T))-.002; zr = gaussian_filter(zr[:-1], 1.6, mode='wrap'); zr = np.r_[zr, zr[0]]
    prof = [(-.99, 0, .337), (-.30, 0, .337), (-.20, 0, .337), (-.10, 0, .337), (-.045, 0, .3375), (-.022, 0, .341), (-.008, 0, .350), (-.002, 0, .366)]; R = []
    for q, w, z in prof: r = rim(q) if q > -.24 else np.stack([ox*(.366+q if q > -.35 else .0), cy+oy*(.237-.2)*(1. if q > -.35 else .6)], 1); R.append(np.c_[r, np.full(81, z)])
    for f in (.30, .55, .78): R.append(np.c_[rim(-.001), .366+(zr-.366)*f])
    for q, h in ((-.0005, -.012), (.003, .0005), (.011, .0065), (.022, .0075), (.030, .0045)): R.append(np.c_[rim(q), zr+h])
    s = surf(np.stack(R, 1), wr=.0010, loop=True); add('tub', face(s, ('to', (0, cy, .60))), 'bay', ('carpet', 'carpet'), soft=0, dens=1.3)
    curve(np.c_[rim(.031), zr+.0035][:-1], .0042, 'piping', 'bay', 1)
    # 口沿托盘：从地毯卷边铺到箱口密封条
    ang = np.linspace(0, 2*np.pi, 97); OUT = PchipInterpolator(np.radians([0, 25, 50, 70, 90]), [1, 1, 1, 1, 1]); T = HF['tub']
    # 密封条内沿轮廓（取自外壳采样）：前缘 y，侧缘 x
    ey = np.array([-2.165, -2.12, -2.05, -1.98, -1.90, -1.80, -1.70, -1.60, -1.545]); ex = np.array([.20, .335, .420, .462, .492, .528, .552, .566, .570]); pts = np.r_[np.stack([ex, ey], 1), [[.44, -1.512], [.30, -1.520], [.14, -1.523]], ]; full = np.r_[pts, (pts*[-1, 1])[::-1]]; th = np.arctan2(full[:, 1]-cy, full[:, 0]); r = np.hypot(full[:, 0], full[:, 1]-cy); o = np.argsort(th); th, r = th[o], r[o]; rf = CubicSpline(np.r_[th, th[0]+2*np.pi], np.r_[r, r[0]], bc_type='periodic')
    a2 = np.arctan2(rim(.03)[:, 1]-cy, rim(.03)[:, 0]); ro = rf(a2); outl = np.stack([np.cos(a2)*ro, cy+np.sin(a2)*ro], 1); i0 = rim(.034); L = []
    for q, h in ((0, -.003), (.03, .0035), (.09, .0055), (.35, .006), (.65, .006), (.90, .0055), (.97, .0035), (1, -.004)): p = i0+(outl-i0)*q; L.append(np.c_[p, big(p[:, 0], p[:, 1])+h])
    s = surf(np.stack(L, 1), wr=0, loop=True); add('tray', face(s, (0, 0, 1)), 'bay', ('plastic', 'plastic'), soft=0, dens=.8)
    # 箱盖内衬：贴箱盖内面，压出 X 形筋与周边台阶
    H = HF['hood']; x, y = HF['x'], HF['y3']; ok = ~np.isnan(H) & (H > .5); hood = field('hood', 'x', 'y3', 1.6); ys = np.linspace(-2.175, -1.565, 40); xm = np.array([x[ok[:, int(np.argmin(np.abs(y-v)))]].max() for v in ys]); xm = gaussian_filter(xm, 2)-.085; t = np.linspace(-1, 1, 56); TT, YY = np.meshgrid(t, ys, indexing='ij'); q7 = 1-.05*np.abs(TT)**8; YY = -1.87+(YY+1.87)*(1-.10*np.abs(TT)**8); XX = TT*xm[None]; ed = np.minimum((1-np.abs(TT))*xm[None], np.minimum(YY-ys[0], ys[-1]-YY)); ed = np.maximum(ed, 0)
    # 翻毛皮箱盖内衬：中央光皮宽带 + 两侧菱格，分缝压槽
    ct = [int(np.argmin(np.abs(t-x))) for x in (-.34, .34)]; g = np.zeros_like(XX)
    for c in ct: g = np.maximum(g, np.exp(-((XX-XX[c:c+1])/.008)**2))
    band = np.abs(TT) < .34; h = .004+.012*sm(0, .016, ed)-.007*g*sm(.0, .02, ed)+.006*np.where(band, 1-(TT/.34)**2, 0)*sm(.0, .05, ed); P = np.stack([XX, YY, hood(XX, YY)-h], 2); qm = np.where(band, 0, 1)*np.clip((ed-.030)/.012, 0, 1)*np.clip((np.abs(np.abs(TT)-.34)*xm[None]-.016)/.012, 0, 1)
    s = surf(P, ct, (), lambda i, j: 1 if ct[0] <= i < ct[1] else 0, qm, wr=.0008); E = s['E'].reshape(*XX.shape, 2); E[ed < .010] = FAR; s['E'] = E.reshape(-1, 2); add('hoodl', face(s, (0, 0, -1)), 'trunk', ('suede', 'leatherB'), dens=1.1)
    b = np.concatenate([P[:, 0], P[-1, 1:], P[::-1, -1][1:], P[0, ::-1][1:-1]]); b = b+np.array([0, 0, .001]); curve(b, .0036, 'piping', 'trunk', 1)
    # 箱底活动垫
    M_ = []
    for q, z in ((0, .338), (0, .3425), (.0015, .3448), (.004, .3458), (.02, .3455), (.10, .3455), (.99, .3455)):
        a, b_ = .300-q, .168-q; rq = max(.035-q, .008); p = []
        for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for k in range(8): v = np.radians(a0+90*k/7); p.append((sx*(a-rq)+rq*np.cos(v), -1.862+sy*(b_-rq)+rq*np.sin(v), z) if q < .9 else (0, -1.862+sy*.02, z))
        M_.append(p+[p[0]])
    P = np.transpose(np.array(M_), (1, 0, 2)); add('bmat', face(surf(P, wr=.0005), (0, 0, 1)), 'bay', ('carpet', 'carpet'), soft=0, dens=1.2); curve(P[:-1, 3], .0038, 'piping', 'bay', 1)
    return tub, big, hood, rim, zr
def HF_max(T):
    """托盘用的上包络：邻域取大再平滑，避免与外壳沟槽打架"""
    from scipy.ndimage import maximum_filter
    R = np.where(np.isnan(T) | (T < .50), 0, T); k = R > 0; i = distance_transform_edt(~k, return_distances=False, return_indices=True); R = R[tuple(i)]; R = gaussian_filter(maximum_filter(R, 5), 2.); f = RegularGridInterpolator((HF['x'], HF['y3']), R, bounds_error=False, fill_value=None); return lambda u, v: ev(f, u, v)

if __name__ == '__main__':
    src, d = sys.argv[1:3]; HF.update(np.load(src)); os.makedirs(d, exist_ok=True)
    for f in os.listdir(d): os.remove(os.path.join(d, f))
    seats(); dash(); console(); floor(); door(); rear(); roof(); bay(); L = []
    for n, g, s, mats, soft, dens, tol in O:
        assert np.isfinite(s['V']).all() and np.isfinite(s['N']).all(), n
        for k, t_ in (('V', 'f4'), ('N', 'f4'), ('T', 'u4'), ('M', 'i1'), ('Q', 'f4'), ('E', 'f4'), ('U', 'f4')): s[k].astype(t_).tofile(f'{d}/{n}.{k}')
        L.append([n, g, list(mats), soft, dens, tol])
    json.dump(dict(parts=L, curves=C), open(d+'/uph.json', 'w')); print('parts', len(L), 'tris', sum(len(o[2]['T']) for o in O), 'curves', len(C))
