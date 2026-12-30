"""B 年轻网红/富二代（sport）"""
from props_mats import *
Rm = lambda ax, d: Matrix.Rotation(math.radians(d), 4, ax)
Tm = lambda *t: Matrix.Translation(t)
ITEMS = []
def item(f): ITEMS.append(f); return f
def outward(g, c=None, ax=(1, 1, 1)):
    """以轴线/中心为参考保证面朝外"""
    o = np.concatenate([[0], np.cumsum(g.sz)])[:-1]; a, b, d = g.v[g.idx[o]], g.v[g.idx[o+1]], g.v[g.idx[o+2]]; n = np.cross(b-a, d-a); c = g.v.mean(0) if c is None else A(*c); return g if (n*((a-c)*A(*ax))).sum() > 0 else g.flip()

@item
def milktea():
    I = Item('milktea', '奶茶杯', 'console', '塑封膜被粗吸管戳破，杯底剩奶渍和珍珠', 1.15)
    H = .148; rz = lambda z: np.interp(z, [0, H], [.0300, .0445]); zs = np.linspace(.0025, H-.004, 60)
    p = [(0, .004), (.024, .004), (.0265, .0005), (.0292, .0005), (.0302, .0025)]+[(rz(z)+(.0005 if .012 < z < .0135 or .126 < z < .128 else 0), z) for z in zs]+[(.0462, H-.0035), (.0470, H-.0020), (.0466, H-.0004), (.0452, H)]
    c = lathe(p, 128); dent(c, (.02, -.036, .075), .026, .0055, (-.5, .85, 0)); dent(c, (-.036, -.004, .10), .02, .004, (1, 0, 0)); c.rest = c.v.copy()
    m = mk('cup'); z = m.sep(m.pos, 2); n = m.noise(40, 4); ed = m.ss(m.noise(60, 5, .6, .4, st=(1, 1, .12)), .50, .66); cl = m.mix('#a9a295', '#c4bdae', n); film = m.mix(cl, '#a88a66', ed*m.ss(z, .13, .04)*.75); lv = z+(n-.5)*.004
    tea = m.mix('#7d5636', '#a07a53', m.ss(z, .004, .036)); pv = m.vor(105, 'F1', v=m.map(m.pos, (1, 1, 1.05))); pearl = m.ss(pv, .47, .36)*m.ss(z+(m.noise(70, 2)-.5)*.03, .030, .022); tea = m.mix(tea, '#1d1310', pearl); c0 = m.mix(film, tea, m.ss(lv, .0365, .0355)); c0 = m.mix(c0, '#c9b393', m.ss((lv-.0372).abs(), .0016, .0004)*.8)
    lg = m.img('milktea', m.vec(m.sep(m.uv, 0), (z-.030)/.110, 0.), nc=True); pr = m.ss(m.noise(110, 5, .7), .66, .60); c0 = m.mix(c0, '#c25561', lg*pr); s = m.scratches(60, .03)*.5; r = .24+(m.noise(80, 4)-.5)*.2+s*.2+lg*.15
    c0, r = m.age(c0, r, .35, .5, .2); I.add(c, m.out(c0, r, 0., (m.noise(150, 3)-.5)*6e-5+pearl*3e-4*0, .02), 900, ext=.002)
    f = surf(lambda u, v: (v*.0461*np.cos(u*2*np.pi), v*.0461*np.sin(u*2*np.pi), H+.0004-.0030*(1-v**2)), 72, 26, cu=True); q = f.v; d = np.hypot(q[:, 0]-.012, q[:, 1]-.006); f.v[:, 2] += (vnoise(q, 70, 2)*.0010-.0045*np.exp(-(d/.010)**2)+.0012*np.abs(np.sin(np.arctan2(q[:, 1]-.006, q[:, 0]-.012)*4))*np.exp(-(d/.022)**2))*sm(np.hypot(q[:, 0], q[:, 1]), .046, .040); f.rest = np.column_stack([q[:, :2], 0*q[:, 0]]); f.uv = None or np.column_stack([q[f.idx][:, 0]/.0925+.5, q[f.idx][:, 1]/.0925+.5]); outward(f, (0, 0, -1), (0, 0, 1))
    def ft(m, c): return m.mix(c, '#7a5638', m.ss(m.noise(55, 5, .6), .56, .68)*.6)
    I.add(f, paper('milktea_film', r=.22, yel=.2, stain=.5, tex=ft, dust=.35, fib=0), 240, ext=.0015)
    a, b = A(.013, .007, .100), A(.030, .022, .222); st = sweep(np.linspace(a, b, 40), .0056, m=28, cap=False); inn = sweep(np.linspace(b, b-(b-a)*.35, 10), .0050, m=28, cap=False); st = join(st, inn); d = nrm(b-a); k = (st.v-b)@d; cut = nrm(A(1, .3, .5)); st.v += d*np.clip(-((st.v-b)@cut)*.0, -1, 1)[:, None]; st.fix()
    I.add(st, plastic('#2a2b2e', .3, .4, .6, .2, tex=lambda m: m.mix('#26272b', '#b7566a', m.ss(m.math('PINGPONG', m.sep(m.uv, 1)+m.sep(m.uv, 0)*.03, .015)/.015, .6, .63))), 300, ext=.0008); return I

@item
def fries():
    I = Item('fries', '薯条盒与散落薯条', 'seat/floor', '放硬发乌的薯条，油渍浸透纸盒', 1.1)
    w0, w1, b0 = .050, .088, .021; hf = lambda u: .078-.026*np.sin(np.pi*u)**1.3; hb = lambda u: .078+.034*np.sin(np.pi*u)**.8
    def side(h, s):
        def f(u, v): z = v*h(u); w = lerp(w0, w1, z/.11); b = b0*lerp(.75, 1., z/.1); return (u-.5)*w, s*b*np.maximum(0, 1-(2*u-1)**2)**.8+vnoise(np.stack([u*3, v*3, 0*u+s], -1), 1.4)*.0012, z
        return surf(f, 48, 30, flip=s > 0)
    F, B = side(hf, -1), side(hb, 1); B.uv[:, 0] = 1-B.uv[:, 0]; bt = surf(lambda u, v: ((u-.5)*w0, (v-.5)*2*b0*.75*np.maximum(0, 1-(2*u-1)**2)**.8, .0006+0*u), 40, 6, flip=True)
    def grease(m, f): return m.mix(f, m.mul(f, '#8a5f3a'), m.ss(m.noise(32, 4, .5), .5, .56)*.75)
    for g, k in ((F, 0), (B, 1)): g.v[:, 1] += creases(np.column_stack([g.v[:, 0], g.v[:, 2]]), 9, .0022, .05, k)
    mt = board('fries', back='#cdbf9f', r=.55, gloss=.38, tex=grease, dust=.25, stain=.5); I.add(join(F, B).fix(), mt, 520, thick=.0007, ext=.0016); I.add(bt.fix(), mt, 60, thick=.0007)
    rg = np.random.default_rng(5); fs = []
    def fry(L, s=.0072, bd=0.):
        g = rbox((s, s*(.9+.2*rg.random()), L), .0011, 2, (2, 2, 14)); z = g.v[:, 2]; g.v[:, 0] += bd*(z/(L/2))**2*L*.5; g.v[:, 1] += rg.normal()*.04*(z/(L/2))**2*L; g.v += vnoise(g.v, 160, rg.integers(99))[:, None]*A(.0006, .0006, 0); tw = z/L*rg.normal()*.5; c_, s_ = np.cos(tw), np.sin(tw); g.v[:, :2] = np.stack([g.v[:, 0]*c_-g.v[:, 1]*s_, g.v[:, 0]*s_+g.v[:, 1]*c_], 1); g.fix(); g.settag(np.abs(z)/(L/2)*.8+rg.random()*.4); g.rest += rg.random(3)*2; return g
    for i in range(13):
        x = (i/12-.5)*.046; y = (rg.random()-.5)*.022*(1-(x/.036)**2); L = .070+rg.random()*.032; fs.append(fry(L, bd=rg.normal()*.10).rot('Z', rg.random()*90).rot('Y', x*420+rg.normal()*6).rot('X', rg.normal()*3).move(x, y+.002, .040+L*.33+rg.random()*.006))
    for x, y, a in ((.075, -.012, 20), (.068, -.040, 95), (-.066, -.034, 150), (.018, -.052, 8), (-.030, -.058, 60), (-.080, .010, 100)): L = .045+rg.random()*.04; g = fry(L, bd=rg.normal()*.08).rot('Y', 90).rot('Z', a); fs.append(g.move(x, y, -g.lo[2]))
    m = mk('fry'); n = m.noise(140, 5, .65); t = m.attr('tag'); c = m.mix('#a8762c', '#cfa250', n); c = m.mix(c, '#6e4015', m.ss(t+(n-.5)*.7, .75, 1.15)*.9); c = m.mix(c, '#5d3a16', m.ss(m.noise(260, 4), .62, .7)*.6); c, r = m.age(c, .5+(n-.5)*.3, .25, .5, .2, cd=.006); I.add(join(fs), m.out(c, r, 0., (m.noise(420, 4)-.5)*6e-4, .012), 900, ext=.0012); return I

@item
def burger():
    I = Item('burger', '汉堡纸包', 'seat/console', '咬了几口的汉堡干硬，油纸皱成一窝', 1.05)
    n = 54; S = .30; U, V = np.meshgrid(np.linspace(-.5, .5, n), np.linspace(-.5, .5, n), indexing='ij'); X = np.stack([U*S, V*S, .002+0*U], -1); X[..., 2] += vnoise(X.reshape(-1, 3), 16, 3).reshape(n, n)*.02+.012+.6*np.hypot(U, V)**2*S
    a_ = np.arctan2(V, U); 
    def ext(X, t):
        r = np.hypot(X[..., 0], X[..., 1]); ang = np.arctan2(X[..., 1], X[..., 0]); lim = lerp(.215, .082, min(1, t*1.2))*(1+.10*np.sin(ang*3+1)+.06*np.sin(ang*5))+.55*np.maximum(0, X[..., 2]-.018); k = np.minimum(1, lim/np.maximum(r, 1e-6)); X[..., 0] *= k; X[..., 1] *= k; X[..., 2] = np.maximum(X[..., 2], .0006)
        rr_ = np.hypot(X[..., 0], X[..., 1]); s = (rr_ < .0565) & (X[..., 2] > .0022); X[..., 2] = np.where(s, .0022, X[..., 2]); zm = .010+.9*np.maximum(0, rr_-.055); X[..., 2] = np.minimum(X[..., 2], np.where(rr_ < .11, zm, .05))
    f = W['tmp']+'/sim/burger_paper2.npy'
    if os.path.exists(f): X = np.load(f)
    else: X = pbd(X, (S/(n-1),)*2, ext, 150, 8, bend=.10, sep=.0034, grav=.00012, damp=.75); np.save(f, X)
    g = grid_g(X, 1); g.fix(); g.v[:, 2] = np.maximum(g.v[:, 2], .0004)
    def grease(m, f): return m.mix(f, m.mul(f, '#a5773f'), m.ss(m.noise(22, 4, .5), .50, .56)*.8)
    I.add(g, paper('burger', back='#cfc3a6', r=.55, yel=.5, stain=.6, tex=grease, dust=.25), 680, thick=.0006, ext=.0028, ang=75)
    bites = [(.010, -.050, .03, .021), (.038, -.036, .03, .020), (-.018, -.054, .03, .018), (.030, -.056, .03, .022), (.056, -.024, .03, .017)]
    def bite(p, d, k=.0):
        x_, y_, z_ = p; w = .0017*np.sin(x_*330+z_*190+1)*np.sin(y_*290-z_*260)+.0012*np.sin(x_*710-y_*420+z_*560)*np.sin(z_*640+y_*380+2)+.0007*np.sin(x_*1500+z_*900)*np.sin(z_*1300-y_*1100); b = None
        for x, y, z, r in bites: e = ln(x_-x, y_-y, (z_-z)*.6)-r; b = e if b is None else smin(b, e, .007)
        return smax(d, -(b+w)+k, .0012)
    lay = {}
    top = lambda p: bite(p, smax(sell(p, (.002, .002, .034), (.050, .049, .029)), .0365-p[2], .004)+.0009*np.sin(p[0]*140+p[1]*90)*np.sin(p[1]*120))
    bot = lambda p: bite(p, sbox(p, (0, 0, .0115), (.046, .046, .0085), .008)*.0+np.maximum(ln(p[0], p[1])-.047, np.abs(p[2]-.0115)-.0085)*.5+smax(ln(p[0], p[1])-.047, np.abs(p[2]-.0115)-.0085, .006)*.5)
    pat = lambda p: bite(p, smax(ln(p[0]+.001, p[1]+.002)-.049-.002*np.sin(np.arctan2(p[1], p[0])*9), np.abs(p[2]-.0262)-.0062, .004), -.0022)
    A_ = (-.055, -.055, 0), (.055, .055, .068)
    def bun(m):
        z = m.sep(m.pos, 2); n = m.noise(45, 5); cr = m.mix('#8a5222', '#b87c39', n); cr = m.mix(cr, '#c99f63', m.ss(z, .044, .037)*m.ss(z, .03, .034)); ins = m.math('MINIMUM', 1., m.ss(1-m.ao(.02), .1, .6)); return cr
    m = mk('bun'); x, y, z = [m.sep(m.pos, i) for i in range(3)]; n_ = m.noise(45, 5); cr = m.mix('#7d481d', '#b07333', n_); db = None
    for bx, by, bz, br_ in bites:
        dd = m.math('SQRT', (x-bx)*(x-bx)+(y-by)*(y-by)+((z-bz)*.6)*((z-bz)*.6))-br_; db = dd if db is None else db.min(dd)
    crumb = m.ss(db, .0050, .0030); po = m.noise(420, 4, .7); cc = m.mix(cr, m.mix('#a98a55', '#cdb27c', po), crumb.max(m.ss(z, .0385, .037)*m.ss(z, .032, .034))); cc = m.mix(cc, '#5e3414', m.ss(m.noise(70, 6, .7), .5, .7)*m.ss(z, .045, .062)*.7); wk = m.ss(m.vor(85, 'DISTANCE_TO_EDGE', v=m.map(m.pos, (1, 1, .6))), .05, 0)*m.ss(m.noise(40, 3), .45, .6); cc = m.mul(cc, '#8a5a30', wk*.5); c, r = m.age(cc, .66-(1-crumb)*.12, .25, .55, .3, cd=.01); I.add(join(sdf(top, *A_, .0011), sdf(bot, *A_, .0011)), m.out(c, r, 0., crumb*(po-.5)*1.8e-3+(m.noise(90, 4)-.5)*9e-4-wk*4e-4, .02), 800, ext=.002)
    m = mk('patty'); n_ = m.noise(230, 6, .7); c = m.mix('#22130c', '#5a3520', n_); I.add(sdf(pat, *A_, .0011), m.out(c, .5+(n_-.5)*.3, 0., (n_-.5)*2.2e-3, .015), 300, ext=.002)
    # 奶酪片、蔫生菜
    def rim(R0, R1, z0, dz, k, sd): return surf(lambda u, v: (lerp(R0, R1, v)*np.cos(u*2*np.pi), lerp(R0, R1, v)*np.sin(u*2*np.pi), z0+(np.sin(u*2*np.pi*k+sd)*.5+np.sin(u*2*np.pi*(k*2+1)))*dz*v**2-.010*v**3), 160, 10, cu=True)
    def cutb(g): 
        me = g.mesh(); bm = bmesh.new(); bm.from_mesh(me); vs = [v for v in bm.verts if min(math.dist((v.co.x, v.co.y), b[:2])-b[3] for b in bites) < .0005]; bmesh.ops.delete(bm, geom=vs, context='VERTS'); bm.to_mesh(me); bm.free(); return from_mesh(me)
    I.add(cutb(rim(.030, .0555, .0338, .0035, 7, 1)).fix(), fabric('#5c6a2c', .5, 0, .1, .7, h0=4e-4, col2=shade('#8a8a45')), 330, thick=.0008, ext=.002, ang=80); sq = surf(lambda u, v: ((u-.5)*.088, (v-.5)*.088, .0328+0*u), 24, 24); r_ = np.hypot(sq.v[:, 0], sq.v[:, 1]); sq.v[:, 2] -= sm(r_, .046, .062)*.012; sq.rot('Z', 20); I.add(cutb(sq).fix(), plastic('#c58a24', .4, .15, .4, .3, 0), 90, thick=.0022, ext=.002)
    rg = np.random.default_rng(3); T_ = bvh(sdf(top, *A_, .002)); ss = []
    for _ in range(46):
        a = rg.random()*6.28; r_ = .040*rg.random()**.5; h = T_.ray_cast(Vector((r_*math.cos(a), r_*math.sin(a), .2)), Vector((0, 0, -1)))
        if h[0] is None or h[0].z < .045 or h[1].z < .35: continue
        e = ico(.0017, 1).scale(.75, 1.25, .5).rot('Z', rg.random()*360); e.mat(Vector((0, 0, 1)).rotation_difference(h[1]).to_matrix().to_4x4()).move(*h[0]); ss.append(e)
    I.add(join(ss).fix(), plastic('#cdb88a', .55, .1, .4, .2, 0), 340, ext=.0006); return I

@item
def energy_can():
    I = Item('energy_can', '捏瘪的能量饮料罐', 'floor', '腰部捏扁折弯', 1.15)
    R_, H = .0290, .146; pr = fil([(0, .006), (.014, .0055), (.0195, .0015, .001), (.0215, 0, .0012), (.0238, .002, .002), (R_, .011, .004), (R_, H-.016, .006), (.0262, H-.0035, .002), (.0266, H-.0012, .0006), (.0258, H, .0006), (.0250, H-.0010, .0005), (.0244, H-.0055, .0015), (0, H-.0050)], 6)
    c = lathe(pr, 160, .0016); c.rest = c.v.copy(); v = c.v; z = v[:, 2]; a = np.arctan2(v[:, 1], v[:, 0]); r = np.hypot(v[:, 0], v[:, 1]); w = np.exp(-np.abs((z-.078)/.040)**2.6)*sm(z, .010, .024)*sm(z, H-.014, H-.03)
    tri = lambda x: np.abs((x/np.pi) % 2-1); n = 3; d1 = tri(a*n+z*95); d2 = tri(a*n-z*95+.7); fc = np.maximum(d1, d2); pin = np.abs(np.cos(a-.4))**1.5; k = 1-w*(.52*pin+.30*(1-fc)+.10*vnoise(np.column_stack([np.cos(a), np.sin(a), z*20]), 2.2, 4)); ell = 1+w*.22*np.abs(np.sin(a-.4))**2
    v[:, 0] = r*k*ell*np.cos(a); v[:, 1] = r*k*ell*np.sin(a); zc = z-.026*sm(z, .04, .115); th = math.radians(24)*sm(z, .055, .10); x0 = v[:, 0].copy(); zz = zc-.066; v[:, 0] = x0*np.cos(th)+np.where(zz > 0, zz*np.sin(th), 0); v[:, 2] = .066+np.where(zz > 0, zz*np.cos(th), zz)-x0*np.sin(th)
    m = mk('can'); z_ = m.sep(m.pos, 2); rr = m.math('SQRT', m.sep(m.pos, 0)*m.sep(m.pos, 0)+m.sep(m.pos, 1)*m.sep(m.pos, 1)); pt = m.ss(z_, .0085, .0095)*m.ss(z_, H-.0125, H-.0135)*m.ss(rr, .0225, .0245); al = m.mix('#a6a4a0', '#b8b5af', m.noise(40, 4)); L_ = m.img('can', m.vec(m.sep(m.uv, 0), (z_-.009)/(H-.022), 0.), ext='EXTEND'); e = m.edge(.002, .03, .4); s = m.scratches(70, .04); ch = (e*m.ss(m.noise(190, 4, .7), .45, .56)).max(s*.7); c0 = m.mix(al, m.mix(L_, '#8f8d88', ch), pt); mt = 1-pt*(.45-ch*.4); r_ = .30+(m.noise(70, 4)-.5)*.2+s*.2; c0, r_, mt = m.age(c0, r_, .35, .7, .35, cd=.006, mt=mt); I.add(c, m.out(c0, r_, mt, s*-2e-5, .015), 1500, ext=.0028)
    # 拉环与开口（贴在顶盖上，随罐弯折）
    tp = join(sweep(np.array([(.0085*math.cos(t)*.75, -.006+.010*math.sin(t), 0) for t in np.linspace(0, 2*np.pi, 30, endpoint=False)]), rsec(.0040, .0014, .0006), True, up=(0, 0, 1)), ico(.0026, 3).scale(1, 1, .5)).move(0, .002, H-.0036); hole = ico(1, 3).scale(.0078, .0065, .0006).move(0, .0128, H-.0049)
    for g in (tp, hole): g.fix(); x0 = g.v[:, 0].copy(); zz = g.v[:, 2]-.026-.066; t_ = math.radians(24); g.v[:, 0] = x0*math.cos(t_)+zz*math.sin(t_); g.v[:, 2] = .066+zz*math.cos(t_)-x0*math.sin(t_)
    I.add(tp, metal('#b8b5af', .28, tarn=.2), 220, ext=.0006); I.add(hole, plastic('#1d1a17', .7, 0, 0, 0, 0), 60, ext=.001); I.settle((-.3, -1, 0)); return I

def heel_sdf(part):
    Y = [-.1225, -.120, -.112, -.095, -.07, -.045, -.015, .02, .05, .08, .096, .103, .1065]; Wd = [.0012, .0052, .0100, .0190, .0300, .0365, .0335, .0270, .0245, .0265, .0215, .0140, .0015]
    zs_ = lambda y: np.interp(y, *(lambda s: (s[:, 0], s[:, 1]))(spline([(-.13, .010), (-.10, .0060), (-.065, .0035), (-.035, .0055), (-.005, .021), (.025, .050), (.055, .0785), (.080, .0885), (.108, .0900)], 200)))
    yw = spline([(a, b) for a, b in zip(Y, Wd)], 200); wd = lambda y: np.interp(y, yw[:, 0], yw[:, 1], 0, 0); hh = lambda y: np.interp(y, [-.122, -.105, -.08, -.05, -.02, .02, .10], [.010, .020, .031, .045, .060, .074, .074])
    def last(p, o=0.):
        x, y, z = p; w = wd(y)+o; s = zs_(y); h = hh(y)+o; q = (z-s); up_ = (np.abs(x)/np.maximum(w, 1e-3))**2.3+(np.maximum(q, 0)/h)**2.0; d = (up_**(1/2.15)-1)*np.minimum(np.maximum(w, .002), .02); return smax(smax(d, -(q+o), .003), np.maximum(y-.1075, -.1235-y), .002), q
    if part == 'upper':
        def f(p):
            x, y, z = p; d, q = last(p); d = renorm(d, p[1][0, 1, 0]-p[1][0, 0, 0]); sh = np.abs(d+.0009)-.0011; tl = np.interp(y, [-.06, -.03, .01, .05, .085, .11], [.060, .036, .030, .036, .052, .058]); thr = -.058+9.*x*x; op = smax(thr-y, tl-q, .006); return smax(sh, -op, .0008)
    elif part == 'insole':
        def f(p): x, y, z = p; w = wd(y)-.0012; q = z-zs_(y); return np.maximum(np.abs(q-.0012)-.0010, (np.abs(x)-w)*.8)
    elif part == 'sole':
        def f(p): x, y, z = p; w = wd(y)+.0004; q = z-zs_(y); t = np.interp(y, [-.12, -.04, .0, .1], [.0030, .0032, .0024, .0020]); return smax(np.abs(q+t/2+.0004)-t/2, (np.abs(x)-w)*.8, .0010)
    elif part == 'heel':
        def f(p):
            x, y, z = p; t = np.clip(z/.088, 0, 1); yc = lerp(.0905, .0800, t**1.6); ry = .0046+.0205*t**3.6; rx = .0044+.0195*t**4.2; front = np.clip((yc-y), 0, None); d = (np.sqrt(((y-yc)/ry)**2+(x/rx)**2)-1)*np.minimum(rx, .008); return np.maximum(np.maximum(d, .0045-z), (z-(zs_(y)-.0015)))
    else:
        def f(p): x, y, z = p; return np.maximum(ln(x, (y-.0905))-.0050, np.abs(z-.0024)-.0024)
    return f
@item
def high_heel():
    I = Item('high_heel', '单只高跟鞋', 'floor/rear', '侧倒，漆皮鞋头磨花', 1.12)
    def inside(g):
        x, y, z = g.v.T; t = lambda q, k: np.interp(y, *zip(*q)); zs_ = t([(-.13, .010), (-.10, .0060), (-.065, .0035), (-.035, .0055), (-.005, .021), (.025, .050), (.055, .0785), (.080, .0885), (.108, .0900)], 0); N = from_mesh(g.mesh(merge=0)); me = g.mesh(merge=0); n = np.empty(len(me.vertices)*3, 'f'); me.vertices.foreach_get('normal', n); n = n.reshape(-1, 3); c = np.column_stack([0*x, np.clip(y, -.09, .075), zs_+.022]); g.settag(((n*(c-g.v)).sum(1) > 0)*1.); return g
    lo, hi = (-.042, -.126, -.002), (.042, .112, .165); red = '#8f1722'; vx = .00095
    def pat(m, c): s = m.scratches(60, .05, n=3); t = m.ss(m.sep(m.pos, 1), -.085, -.118); w = (s*.8).max(t*m.ss(m.noise(130, 6, .7), .44, .56)); return m.mix(c, '#b9877c', w*.7)
    m = mk('pt'); c = m.mix(shade(red, .8), shade(red, 1.1), m.noise(20, 4)); c = pat(m, c); li = m.ss(m.attr('tag'), .4, .6); c = m.mix(c, m.mix('#a88a66', '#c0a27c', m.noise(40, 4)), li); fd = m.ss(m.sep(m.pos, 1), -.060, -.045)*m.ss(m.sep(m.pos, 1), -.02, -.04); cr = m.ss(m.noise(140, 3, .5, st=(.25, 1, .6)), .60, .66)*fd; g = m.ss(m.noise(60, 5), .5, .7); c, r = m.age(c, .13+g*.15+li*.5, .28, .6, .1); I.add(inside(sdf(heel_sdf('upper'), lo, hi, vx)), m.out(c, r, 0., cr*-3e-4+(m.noise(30, 3)-.5)*2e-4, .03), 1350, ext=.0016)
    I.add(sdf(heel_sdf('insole'), lo, hi, vx), leather('#b08a63', .55, 900, .3, .6, .8, 5e-5, crack=.6, tex=lambda m, c: m.mix(m.mix(c, '#4b3322', m.ss(m.noise(28, 4), .48, .64)*.6), '#a88c4c', m.img('lip', m.vec(m.sep(m.pos, 0)/.024+.5, (m.sep(m.pos, 1)-.052)/.024+.5, 0.), nc=True)*.9)), 220, ext=.0016)
    I.add(sdf(heel_sdf('sole'), lo, hi, vx), leather('#33291f', .6, 700, .3, 1., .6, 5e-5, crack=.3, wc='#8e7a5e', tex=lambda m, c: m.mix(c, '#8e7a5e', m.ss(m.sep(m.pos, 1), .0, -.03)*m.ss(m.sep(m.pos, 2), .003, .0018)*m.ss(m.noise(70, 6, .7), .35, .6))), 330, ext=.0016)
    m = mk('ph'); c = pat(m, m.mix(shade(red, .8), shade(red, 1.1), m.noise(20, 4))); sc_ = m.ss(m.noise(160, 6, .7, st=(1, 1, .3))+m.ss(m.sep(m.pos, 2), .05, .005)*.12, .60, .66); c = m.mix(c, '#4a3a31', sc_*.8); c, r = m.age(c, .16+sc_*.5, .3, .5, .1); I.add(sdf(heel_sdf('heel'), lo, hi, vx), m.out(c, r, 0., sc_*-1.5e-4, .03), 420, ext=.0018); I.add(sdf(heel_sdf('tip'), lo, hi, .0007), rubber('#2b2724', .7, .4), 60)
    I.settle((1, .1, -.1)); I.xf(Rm('Z', 25)); return I

@item
def sunglasses():
    I = Item('sunglasses', '墨镜', 'dash/console', '镜片有指印划痕，板材框发白', 1.3)
    cx, hx, hz = .0345, .0290, .0245; yb = lambda x: 2.6*x*x
    def d2(x, z, o=0.): u = (np.abs(x)-cx)*(1-.0*z); q = z+.006*(np.abs(x)-cx)/hx*-1; e = ((np.abs(u)/(hx+o))**3.2+(np.abs(q)/(hz+o))**3.0)**(1/3.1); return (e-1)*(min(hx, hz)+o)*.92
    def fr(p): x, y, z = p; q = y-yb(x); out = smin(d2(x, z, .0048), np.maximum(np.abs(x)-.012, np.abs(z-.0095)-.0042), .007); out = smin(out, np.maximum(np.abs(np.abs(x)-.063)-.0055, np.abs(z-.014)-.0060), .006); return smax(smax(out, -d2(x, z, -.0002), .0012), np.abs(q)-.0024, .0015)
    F = sdf(fr, (-.072, -.006, -.034), (.072, .018, .034), .0007); F.fix()
    ac = lambda: plastic('#2b2220', .22, .4, .6, .1, .8, wear=.7, tex=lambda m: m.mix(m.mix('#1f1816', '#3a261c', m.noise(60, 4, .5, 1.)), '#8a7f74', m.ss(m.noise(90, 6, .7), .68, .74)*.6)); I.add(F, ac(), 760, ext=.0012)
    ls = []
    for s in (-1, 1):
        g = surf(lambda u, v: ((np.sign(np.cos(u*2*np.pi))*np.abs(np.cos(u*2*np.pi))**(2/3.2)*v*hx*1.02+cx)*s, 0*u, np.sign(np.sin(u*2*np.pi))*np.abs(np.sin(u*2*np.pi))**(2/3)*v*hz*1.02), 64, 10, cu=True); q = g.v; g.v[:, 2] += .006*(np.abs(q[:, 0])-cx)/hx; r2 = ((np.abs(q[:, 0])-cx)/hx)**2+(q[:, 2]/hz)**2; g.v[:, 1] = yb(q[:, 0])-.0014*(1-r2); ls.append(outward(g, (0, .05, 0), (0, 1, 0)))
    def lens(m):
        z = m.sep(m.pos, 2); c = m.mix('#3b2f2a', '#17171a', m.ss(z, -.022, .012)); sm_ = m.ss(m.noise(70, 5, .6, 1.2), .52, .66); return m.mix(c, '#5e5a55', sm_*.35)
    I.add(join(ls).fix(), plastic('#1c1c1f', .10, .45, .3, .2, .9, tex=lens, wear=.1), 220, thick=.0016, ext=.0012)
    tp, hg = [], []
    for s, sp in ((-1, 1.5), (1, -5)):
        a = math.radians(sp); P = spline([(s*.0665, yb(.0665)+.000, .0140), (s*.0672, yb(.0665)+.030, .0145), (s*.0665, .100, .0145), (s*.0655, .122, .0105), (s*.0640, .142, -.0075), (s*.063, .152, -.0215)], 60); h = np.array([.0665*s, yb(.0665), .014]); q = P-h; P = h+np.stack([q[:, 0]*math.cos(a)-q[:, 1]*math.sin(a), q[:, 0]*math.sin(a)+q[:, 1]*math.cos(a), q[:, 2]], 1); e = np.linspace(0, 1, 60); tp.append(sweep(P, rsec(.0036, .0105, .0014, 3), up=(1, 0, 0), sc=np.column_stack([np.interp(e, [0, 1], [1.05, .8]), np.interp(e, [0, .1, .5, .85, .97, 1], [1.1, 1, .72, .95, .9, .5])])))
        i = 9; hg.append(rbox((.0006, .010, .0034), .0003, 1).move(P[i][0]+s*.0020, P[i][1], P[i][2])); hg.append(rbox((.005, .005, .006), .001, 2).move(s*.0628, yb(.0665)+.0035, .014))
    I.add(join(tp).fix(), ac(), 420, ext=.001); I.add(join(hg).fix(), metal('#b99349', .25, tarn=.4), 100, ext=.0008); I.settle((0, 0, -1)); I.xf(Rm('Z', 195)); return I

@item
def ring_light():
    I = Item('ring_light', '手机支架补光灯', 'rear/dash', '桌面环形灯，夹子空着，线拖在旁边', 1.1)
    R_ = .088; ang = 14; M_ = Tm(0, .004, .232)@Rm('Z', 180)@Rm('X', 90-ang); pl = lambda **k: plastic('#2a2a2c', .5, .5, grain=900, wear=.8, **k); bodies = []
    sec = np.array(fil([(-.0135, -.004), (-.0135, .006, .004), (.0135, .006, .004), (.0135, -.004)], 5)); rg = sweep(np.array([(R_*math.cos(t), R_*math.sin(t), 0) for t in np.linspace(0, 2*np.pi, 120, endpoint=False)]), np.vstack([sec, [(.0115, -.0040), (-.0115, -.0040)]])[::1], True, up=(0, 0, 1)); 
    df = lathe(fil([(R_-.0118, -.0030), (R_-.0112, -.0056, .002), (R_, -.0066, .02), (R_+.0112, -.0056, .002), (R_+.0118, -.0030)], 5), 120); outward(rg, (0, 0, 0), (0, 0, 1)); outward(df, (0, 0, 10), (0, 0, 1))
    # rg 的截面 y 轴对应 +z：背壳朝 +z、灯面朝 -z；世界里灯面朝 -Y
    c_, bb_ = rg.v.mean(0), None
    I.add(rg.fix().mat(M_), pl(), 780, ext=.0015)
    def dif(m): a = m.math('ARCTAN2', m.sep(m.pos, 1), m.sep(m.pos, 0)); d = m.ss(m.math('PINGPONG', a, .0655)/.0655, .55, 0.); return m.mix(m.mix('#cbc7bb', '#d8d5ca', m.noise(20, 4)), '#d2c08a', d*.4)
    I.add(df.fix().mat(M_), plastic('#d6d3c8', .38, .45, .7, .45, .6, tex=dif, wear=.2), 480, ext=.0015)
    st = [sweep(np.array([(0, -R_-.010, .001), (0, -R_-.034, .001)]), .0075, m=20), rbox((.022, .016, .014), .003, 3).move(0, -R_-.006, .001), sweep(spline([(0, -R_-.002, .010), (0, -R_*.55, .020), (0, -.034, .018)], 16), rsec(.011, .005, .002), up=(1, 0, 0)), rbox((.050, .072, .008), .003, 3).move(0, 0, .013), rbox((.052, .010, .022), .003, 3).move(0, .038, .006), rbox((.052, .010, .022), .003, 3).move(0, -.038, .006), rbox((.052, .004, .007), .0015, 2).move(0, .034, -.007), rbox((.052, .004, .007), .0015, 2).move(0, -.034, -.007)]
    I.add(join(st).fix().mat(M_), pl(), 600, ext=.0014); I.add(join(rbox((.046, .060, .0024), .001, 2).move(0, 0, .0080), rbox((.046, .0024, .010), .001, 2).move(0, .0322, .003), rbox((.046, .0024, .010), .001, 2).move(0, -.0322, .003)).fix().mat(M_), rubber('#3b3a3c', .8), 130, ext=.001)
    q = np.array(M_@Vector((0, -R_-.034, .001))); hub = A(0, q[1]+.004, .070); I.add(join(ico(.0095, 4).move(*q), lathe(fil([(0, .050), (.013, .050, .002), (.013, .068, .003), (.0085, .080, .003), (.0085, q[2]-.004), (0, q[2]-.004)], 4), 40).move(hub[0], hub[1], 0), lathe(fil([(.0132, .054), (.0142, .055, .0006), (.0142, .062, .0006), (.0132, .063)], 3), 40).move(hub[0], hub[1], 0)).fix(), metal('#8d8a85', .35, tarn=.3, dust=.4), 420, ext=.001)
    lg, ft = [], []
    for a in (90, 208, 332):
        d = A(math.cos(math.radians(a)), math.sin(math.radians(a)), 0); p0 = hub*A(1, 1, 0)+d*.010+A(0, 0, .060); p1 = hub*A(1, 1, 0)+d*.112+A(0, 0, .0062); lg.append(sweep(np.linspace(p0, p1, 12), rsec(.012, .0065, .0024), up=(0, 0, 1), sc=np.linspace(1.15, .85, 12)[:, None])); e = nrm(p1-p0); ft.append(sweep(np.array([p1-e*.016, p1-e*.014, p1+e*.004]), rsec(.014, .0095, .004), up=(0, 0, 1)))
    I.add(join(lg).fix(), pl(), 240, ext=.0012); f = join(ft); f.v[:, 2] = np.maximum(f.v[:, 2], .0004); I.add(f.fix(), rubber('#2a2827', .85, .7), 160, ext=.001)
    s0 = np.array(M_@Vector((.020, -R_-.006, .010))); cb = spline([s0, s0+A(.012, .02, -.03), (.060, .050, .040), (.095, .040, .0022), (.120, -.020, .0021), (.090, -.070, .0021), (.030, -.092, .0021), (-.040, -.085, .0021)], 110); I.add(sweep(cb, .0017, m=8), plastic('#3a393a', .6, .5, scr=0), 330, ext=.0008); q = cb[72]; d = nrm(cb[74]-cb[70]); an = math.degrees(math.atan2(d[1], d[0])); I.add(join(rbox((.046, .013, .0085), .003, 3).rot('Z', an).move(q[0], q[1], .0045), rbox((.030, .012, .0060), .001, 2).rot('Z', math.degrees(math.atan2(*(cb[-1]-cb[-4])[[1, 0]]))).move(*cb[-1][:2], .0031)).fix(), pl(), 150, ext=.001); return I

@item
def lipstick():
    I = Item('lipstick', '口红', 'console/seat', '膏体断蚀外旋，盖子滚在一旁', 1.5)
    bs = join(lathe(fil([(0, 0), (.0102, 0, .0012), (.0102, .031, .0006), (0, .031)], 5), 64)); I.add(bs.fix(), plastic('#1e1c1d', .2, .45, scr=.9, wear=.6), 160)
    I.add(join(lathe(fil([(0, .0305), (.0088, .0305, .0004), (.0088, .044, .0008), (.0072, .0445, .0004), (.0070, .040)], 4), 64), lathe(fil([(.0100, .0295), (.0106, .030, .0004), (.0106, .033, .0004), (.0086, .0335)], 3), 64)).fix(), metal('#c09a50', .18, (1, 1, .02), .35), 200, ext=.0008)
    b = lathe([(0, .036), (.0060, .036), (.0060, .058), (.0057, .0605), (.0045, .0632), (.002, .065), (0, .0653)], 48, .0012); v = b.v; cut = .064-(v[:, 0]*.95+.001)+vnoise(v, 170, 2)*.0012; b.v[:, 2] = np.where(v[:, 2] > .05, np.minimum(v[:, 2], np.maximum(cut, .05)), v[:, 2]); b.fix(); m = mk('lp'); n = m.noise(230, 4); c = m.mix('#8a1526', '#b32238', n); c, r = m.age(c, .34+(n-.5)*.3, .5, .4, 0); I.add(b, m.out(c, r, 0., (m.noise(500, 3, st=(1, 1, .2))-.5)*2e-4, .01), 200)
    for p in I.parts: p.g.rot('Y', 90).rot('X', 40).move(0, 0, .0106).rot('Z', 28)
    cp = lathe(fil([(.0094, .001), (.0098, 0, .0004), (.0104, .0006, .0005), (.0104, .0305, .0012), (0, .0312)], 5), 64); ins = lathe([(.0095, .0006), (.0093, .028), (0, .028)], 48).flip(); g = join(cp, ins)
    def cap(m): return m.mix('#1e1c1d', '#b8954e', m.img('lip', m.vec(m.sep(m.pos, 0)/.013+.5, m.sep(m.pos, 1)/.013+.5, 0.), nc=True)*m.ss(m.sep(m.pos, 2), .029, .0305))
    I.add(g.fix(), plastic('#1e1c1d', .2, .45, scr=.9, tex=cap, wear=.6), 280); g.rot('Y', -90).rot('Z', -32).move(.020, -.030, .0104); return I

@item
def tickets():
    I = Item('tickets', '停车罚单', 'dash/seat', '攒了三张没缴的停车单，虚构停车场', 1.1)
    def sheet(w, h, sd, curl, fold, cr, n=(26, 54)):
        g = surf(lambda u, v: ((u-.5)*w, (v-.5)*h, 0*u), *n); q = g.v.copy(); g.fix(); y = q[:, 1]
        z = np.abs(creases(q[:, :2], 18, cr, .035, sd)); Y = y.copy()
        if curl: k = 1/curl; t = (y+h/2)*k; Y = np.sin(t)/k*1.; z = z+(1-np.cos(t))/k; Y -= Y.mean()
        for y0, a in fold: s = y > y0; a = math.radians(a); dy, dz = Y-np.interp(y0, np.sort(y), np.sort(Y)), z; Y = np.where(s, np.interp(y0, np.sort(y), np.sort(Y))+dy*math.cos(a)-dz*math.sin(a), Y); z = np.where(s, dy*math.sin(a)+dz*math.cos(a), z)
        g.v = np.column_stack([q[:, 0], Y, z]); g.v[:, 2] -= g.v[:, 2].min(); return g
    b = sheet(.090, .190, 3, 0, [(.03, 14), (-.035, -9)], .004); b.v[:, 2] = np.maximum(0, b.v[:, 2]-b.lo[2]); I.add(b.rot('Z', 18).move(-.045, 0, .0004), paper('ticket_b', back='#cdbb7a', yel=.4, stain=.5, crease=0, dust=.35), 190, thick=.0003, ext=.0022)
    a = sheet(.080, .172, 5, .085, [], .0022); a.rot('Z', -24).move(.040, .020, .0050); I.add(a, paper('ticket_a', yel=.7, stain=.5, dust=.35, spot=.4), 170, thick=.0003, ext=.0016)
    c = sheet(.080, .172, 8, 0, [(0, 158)], .003); c.rot('Z', 62).move(.030, -.060, .0006); I.add(c, paper('ticket_a', yel=.6, stain=.6, dust=.35), 170, thick=.0003, ext=.0022); return I

@item
def shopping_bag():
    I = Item('shopping_bag', '皱购物纸袋', 'rear/floor', '奢侈品纸袋（虚构），袋口塌陷，露出衬纸', 1.02)
    w, d, h = .250, .100, .310; per = [(-w/2, -d/2), (w/2, -d/2), (w/2, 0), (w/2, d/2), (-w/2, d/2), (-w/2, 0)]; L_ = np.array([w, d/2, d/2, w, d/2, d/2]); cu = np.concatenate([[0], np.cumsum(L_)])/L_.sum(); us = np.unique(np.concatenate([np.linspace(cu[i], cu[i+1], k+1) for i, k in enumerate((36, 8, 8, 36, 8, 8))]).round(9)); vs = np.linspace(0, 1, 47); px = np.array([p[0] for p in per]+[per[0][0]]); py = np.array([p[1] for p in per]+[per[0][1]])
    def f(u, v):
        x = np.interp(u, cu, px); y = np.interp(u, cu, py); side = np.isclose(np.abs(x), w/2); gx = np.interp(u, cu, [0, 0, 1, 0, 0, 1, 0]); sq = 1-.62*sm(v, .25, 1.); y = y*sq; x = x-np.sign(x)*gx*.040*sm(v, .15, 1)*1.; z = v*h; q = np.stack([x*1., y*1.+np.sign(y)*.2, z], -1); fc = np.exp(-((v-.62)/.10)**2); y = y+np.sign(y)*(-.016)*fc*np.cos(x/w*np.pi)*(1-gx)+(vnoise(q, 11, 3)*.008+vnoise(q, 25, 6)*.0035)*sm(v, 0, .2); x = x+vnoise(q, 9, 8)*.006*sm(v, 0, .3)
        sh = sm(v, .5, 1); z = z-sh*.018*(1+np.sin(x*22+y*10)); return x+.035*sh*v, y-.045*sh**1.3*v, z
    g = surf(f, 0, 0, us=us, vs=vs, cu=True); q = np.column_stack([np.repeat(us[:-1]*L_.sum(), len(vs)), np.tile(vs*h, len(us)-1)]); dsp = creases(q, 60, .0075, .075, 2)+facets(q, .045, .0055, 4, 2)*np.tile(sm(vs, 0, .15), len(us)-1); o = np.repeat(us[:-1], len(vs)); g.v[:, 1] += dsp*np.where((o < cu[1]) | ((o > cu[3]) & (o < cu[4])), 1, .3); g.fix(); outward(g, None, (1, 1, 0))
    uf = cu[1]
    def uvm(m): u = m.sep(m.uv, 0); a = u/uf; b = (u-cu[3])/uf; k = m.ss(u, cu[3]-.002, cu[3]); return m.vec(a*(1-k)+b*k, m.sep(m.uv, 1), 0.)
    bd = board('bag', back='#b9ad95', uv=uvm, r=.6, gloss=.5, dust=.5, stain=.3, scuff=1., tex=lambda m, f: m.mix(f, '#1b1a1c', m.ss((m.sep(m.uv, 0)-(uf+cu[3])/2).abs(), (cu[3]-uf)/2, (cu[3]-uf)/2-.002).max(m.ss(m.sep(m.uv, 0), cu[4], cu[4]+.002))))
    # 图片 CLIP 之外返回黑，侧面补袋身色
    I.add(g, bd, 900, thick=.0007, ext=.0035, ang=60); I.add(rbox((w-.002, d-.002, .0012), .0004, 1).move(0, 0, .0012).fix(), board(None, '#1f1e20', dust=.3), 20)
    T_ = bvh(g); hs, ey = [], []
    for s in (-1, 1):
        ps = []
        for xx in (-.05, .06): r = T_.ray_cast(Vector((xx+.02, s*.4-.04, .268)), Vector((0, -s, 0))); ps.append(np.array(r[0]) if r[0] else A(xx, s*.015-.04, .268))
        a, b = ps; o = A(0, s*.003, 0); mid = (a+b)/2+A(.004, s*(.040 if s < 0 else .012), .060 if s > 0 else .005); hs.append(sweep(spline([a+o*.2+A(0, -s*.004, 0), a+o, a+o+A(.006, s*.012, .026), mid, b+o+A(-.006, s*.012, .026), b+o, b+o*.2+A(0, -s*.004, 0)], 50), .0024, m=9))
        for p in ps: ey.append(sweep(np.array([(p[0]+.0048*math.cos(t), p[1]+s*.0008, p[2]+.0048*math.sin(t)) for t in np.linspace(0, 2*np.pi, 20, endpoint=False)]), .0012, True, m=6))
    def tw(m): return m.mix('#3a3532', '#6f6558', m.ss(m.math('SINE', (m.sep(m.uv, 1)*1400.+m.sep(m.uv, 0)*12.566)), -.3, .6))
    I.add(join(hs).fix(), fabric('#4b443d', .85, 0, .5, tex=tw), 420, ext=.0012); I.add(join(ey).fix(), metal('#b8954e', .3, tarn=.5), 200, ext=.0008)
    t = wad((.24, .20), .068, 40, 110, 6, sq=(1.30, .19, .62)); t.v += A(.035, -.036, .262)-(t.lo+t.hi)/2
    for i, p in enumerate(t.v):  # 衬纸限制在袋壁之内
        q = Vector((p[0], -.040*(p[2]/h)**1.3, min(p[2], .270))); e = [T_.ray_cast(q, Vector((0, k, 0)))[0] for k in (-1, 1)]; t.v[i, 1] = np.clip(p[1], (e[0][1] if e[0] else -.06)+.004, max((e[1][1] if e[1] else -.01)-.004, (e[0][1] if e[0] else -.06)+.006))
    t = smooth(t, 1, .4); t.uv = t.uv*0+.5; I.add(t, paper(col='#d6d0c4', r=.85, yel=.25, stain=.3), 260, thick=.0005, ext=.003, ang=80); return I

@item
def headphones():
    I = Item('headphones', '头戴耳机', 'seat/console', '耳罩皮面龟裂掉皮', 1.1)
    R_ = .074; t = np.linspace(-1.42, 1.42, 80); arc = np.stack([R_*np.sin(t), 0*t, .062+R_*1.12*np.cos(t)], 1); e = np.abs(t)/1.42; sh = '#c9c4b8'
    pl = lambda c=sh: plastic(c, .42, .5, scr=.8, wear=.6, stain=.4); I.add(sweep(arc[4:-4], rsec(.030, .0050, .002), up=(0, 1, 0), sc=np.column_stack([1-.35*e[4:-4]**3, np.ones(72)])).fix(), pl(), 420)
    pad = arc[14:-14]*A(.955, 1, .97)+A(0, 0, -.0005); ep = np.linspace(-1, 1, len(pad)); I.add(sweep(pad, rsec(.034, .0125, .0058, 4), up=(0, 1, 0), sc=np.column_stack([(1-.25*np.abs(ep)**4), (1-.35*np.abs(ep)**6)*(1+.05*np.sin(ep*26))])).fix(), leather('#2d2a29', .5, 800, .4, .9, .4, 6e-5, crack=1.), 420, ext=.002)
    cs, ps, ms, yk, sl = [], [], [], [], []
    for s in (-1, 1):
        M_ = Tm(s*.0755, 0, .034)@Rm('Y', s*(90+4))@Rm('Z', 0); el = (.0395, .0325)
        c = lathe(fil([(0, .019), (.55, .0186, .3), (.90, .0140, .10), (1.0, .004, .08), (1.0, -.001, .02), (.90, -.002)], 6), 90); c.v[:, 0] *= el[0]; c.v[:, 1] *= el[1]; c.v[:, 2] *= 1; cs.append(c.fix().mat(M_)); 
        g = sweep(np.array([(.74*el[0]*math.cos(a), .72*el[1]*math.sin(a), -.0095) for a in np.linspace(0, 2*np.pi, 90, endpoint=False)]), rsec(.0215, .017, .0078, 5), True, up=(0, 0, 1)); g.v += vnoise(g.v, 60, 3+s)[:, None]*.0010; g.fix(); ps.append(g.mat(M_))
        q = surf(lambda u, v: (v*.55*el[0]*np.cos(u*2*np.pi), v*.5*el[1]*np.sin(u*2*np.pi), -.0065+0*u), 40, 4, cu=True); ms.append(outward(q, (0, 0, 1), (0, 0, 1)).fix().mat(M_))
        # 叉臂与伸缩金属条
        a = np.linspace(math.radians(8), math.radians(172), 40); Y_ = np.stack([-np.sin(a)*(el[0]+.0055)*1., np.cos(a)*(el[1]+.0050), .006+0*a], 1); y1 = sweep(Y_, rsec(.0085, .0036, .0014), up=(0, 0, 1)); yk.append(y1.mat(M_)); 
        for k in (0, -1): yk.append(ico(.0050, 3).move(*(np.array(Y_[k])+A(0, -.0012 if k == 0 else .0012, 0))).mat(M_))
        i = 5 if s < 0 else -6; top = arc[i]; bot = np.array(M_@Vector((-(el[0]+.006), 0, .006))); sl.append(sweep(np.linspace(bot, top, 10), rsec(.013, .0022, .0008), up=(0, 1, 0)))
    def lg(m): x = m.sep(m.pos, 0); g = m.img('phones', m.vec(m.sep(m.pos, 1)/-.040+.5, x/.020+.5, 0.), nc=True)*m.ss(m.sep(m.pos, 2), .015, .017); return m.mix(m.mix(shade(sh, .9), shade(sh, 1.05), m.noise(30, 4)), '#6b655b', g)
    I.add(join(cs), plastic(sh, .4, .5, .8, .4, .9, tex=lg, wear=.6), 520, ext=.002)
    def flake(m, c): f = m.ss(m.noise(75, 7, .72, .4), .56, .59); return m.mix(c, '#6a5f55', f)
    I.add(join(ps), leather('#2d2a29', .48, 800, .4, .9, .4, 6e-5, crack=1., tex=flake), 900, ext=.0025); I.add(join(ms), fabric('#242326', .95, 2200, .6), 90, ext=.002); I.add(join(yk).fix(), plastic('#8f8a80', .4, wear=.8), 480, ext=.001); I.add(join(sl).fix(), metal('#aaa69e', .28, (1, 1, .02), .3), 80, ext=.001)
    I.settle((0, 1, -.15)); I.xf(Rm('Z', 160)); return I

@item
def gum():
    I = Item('gum', '口香糖纸', 'console', '三张锡纸，一团一皱一半折', 1.2)
    fo = lambda s: metal('#b5b2ab', .30, tarn=.15, dust=.35, stain=.2, tex=lambda m, c: m.mix(c, m.img('gum', m.uv), m.ss(m.attr('tag'), 40, 60)))
    a = wad((.075, .070), .0100, 34, 120, 2, sq=(1.2, 1, .8)); a.mat(settle(a)); a.move(-.034, -.014, -a.lo[2])
    b = wad((.075, .066), .0250, 34, 120, 5, sq=(1.15, .95, .22)); b.rot('Z', 30).move(.014, .014, -b.lo[2]); c = wad((.075, .030), .0290, 40, 110, 9, sq=(1.1, .5, .16), sep=.0016); c.rot('Z', -38).move(.012, -.034, -c.lo[2]); I.add(a, fo(1), 230, thick=.0003, ext=.0014, ang=80); I.add(b, fo(1), 330, thick=.0003, ext=.0014, ang=70); I.add(c, fo(1), 180, thick=.0003, ext=.0014, ang=70); return I

@item
def skateboard():
    I = Item('skateboard', '滑板', 'trunk', '砂纸磨秃、板尾刮残，底图虚构', 1.12)
    L, W_, t = .800, .203, .0105
    def zc(x, y): a = np.maximum(0, np.abs(x)-.232); k = .42*(1 if 1 else 0); return np.where(a < .05, k*a*a/.1, k*(a-.025))+.45*(y*y)*sm(np.abs(x), .33, .2)
    def f(u, v): s = 2*u-1; x = np.sign(s)*(1-(1-np.abs(s))**1.25)*L/2; e = np.clip((np.abs(x)-(L/2-W_/2*.92))/(W_/2*.92), 0, 1); hw = W_/2*np.maximum(0, 1-e**2.25)**.5*(1-.02*(np.abs(x) < .2)); y = (2*v-1)*hw; return x, y, zc(x, y)
    top = surf(f, 120, 30); bot = top.copy().flip(); bot.v[:, 2] -= t; bot.v[:, :2] *= .994; bot.uv = np.column_stack([bot.v[bot.idx][:, 0]/L+.5, .5-bot.v[bot.idx][:, 1]/W_]); top.v[:, :2] *= .994
    th = np.linspace(0, 1, 121)[:-1]; e1 = np.stack(f(th, 0*th), 1); e2 = np.stack(f(1-th, 0*th+1), 1); rim = np.vstack([e1, e2]); rim = rim[np.concatenate([[True], np.linalg.norm(np.diff(rim, axis=0), axis=1) > 1e-5])]; N = nrm(np.stack([np.roll(rim, -1, 0)[:, 1]-np.roll(rim, 1, 0)[:, 1], np.roll(rim, 1, 0)[:, 0]-np.roll(rim, -1, 0)[:, 0], 0*rim[:, 0]], 1)); pf = np.array([(0, 0), (.0008, -.0010), (.0011, -.003), (.0011, -t+.003), (.0008, -t+.0010), (0, -t)]); V_ = rim[:, None]*A(.994, .994, 1)+N[:, None]*pf[None, :, :1]+A(0, 0, 1)*pf[None, :, 1:]; rb = surf(lambda u, v: (V_[..., 0], V_[..., 1], V_[..., 2]), 0, 0, us=np.linspace(0, 1, len(rim)+1)[:-1], vs=np.linspace(0, 1, 6)); n = len(rim); 
    rb = G(V_.reshape(-1, 3), np.concatenate([[[i*6+j, ((i+1) % n)*6+j, ((i+1) % n)*6+j+1, i*6+j+1] for j in range(5)] for i in range(n)]).ravel(), np.full(n*5, 4)); outward(rb, None, (1, 1, 0)); rb.rest = rb.v.copy(); rb.rest[:, 2] -= zc(rb.v[:, 0], rb.v[:, 1]); rb.settag(sm(np.abs(rb.v[:, 0]), .33, .40))
    z0 = .068+t+.0; [g.move(0, 0, z0) for g in (top, bot, rb)]
    m = mk('grip'); n_ = m.noise(16, 6, .65); gr = m.noise(1500, 2); x, y = m.sep(m.pos, 0), m.sep(m.pos, 1); w1 = m.ss(m.math('SQRT', (x-.205)*(x-.205)*.5+y*y), .10, .03)+m.ss(m.math('SQRT', (x+.27)*(x+.27)*.6+y*y), .10, .03); wr = m.ss(n_*.9+w1*.35, .58, .85); c = m.mix(m.mix('#1f1f20', '#33322f', gr), '#5c5750', wr*.8); tr = None
    for k_, (fx, fy, fa) in enumerate(((.10, .012, 1.35), (-.17, -.010, 1.75), (.235, .020, 1.1))):
        q = m.map(m.map(m.pos, loc=(-fx, -fy, 0)), rot=(0, 0, fa)); a_, b_ = m.sep(q, 0), m.sep(q, 1); ol_ = m.ss(m.math('SQRT', (a_/.115)*(a_/.115)+(b_/(.036+.0*k_))*(b_/.036)), 1.02, .90); wv = m.ss(m.math('SINE', a_*520.+m.math('SINE', b_*260.)*1.3), -.1, .35); pr_ = ol_*wv*m.ss(m.noise(40, 5, .65), .40, .58); tr = pr_ if tr is None else tr.max(pr_)
    c = m.mix(c, '#7d715b', tr*.55); c = m.mix(c, '#a5834f', m.ss(m.noise(45, 7, .75)+w1*.05, .705, .72)); c, r = m.age(c, .95-wr*.15, .22, .5, .15, cd=.01); I.add(top.fix(), m.out(c, r, 0., (gr-.5)*3e-4*(1-wr*.6), .03), 420, ext=.002)
    def dk(m): x = m.sep(m.pos, 0); f = m.img('deck', m.uv, ext='EXTEND'); s = m.scratches(26, .07, v=m.map(m.pos, (1, 3, 1)), n=3); mid = m.ss(m.noise(60, 6, .7, st=(1, .12, 1))+m.ss((x.abs()-.02).abs(), .12, 0)*.18, .60, .66); w = s.max(mid).max(m.ss(x.abs()+(m.noise(30, 5)-.5)*.06, .355, .37)); return m.mix(f, m.mix('#a57f4e', '#c39c66', m.noise(120, 4, st=(.06, 1, 1))), w)
    I.add(bot.fix(), plastic('#b0522e', .42, .3, .6, .3, .3, tex=dk, wear=.0), 380, ext=.002)
    m = mk('ply'); z = m.sep(m.pos, 2)-z0; l = m.math('PINGPONG', z, t/7)/(t/7); c = m.mix('#b78c55', '#8a5f33', m.ss(m.math('SINE', z*(2*math.pi*3.5/t)), -.3, .3)); c = m.mix(c, m.mix('#5c4a36', '#94785a', m.noise(200, 5)), m.ss(m.attr('tag')*.5+m.noise(50, 5)*.8, .55, .85)); c, r = m.age(c, .75, .3, .4, .4); I.add(rb, m.out(c, r, 0., (m.noise(180, 5, .7)-.5)*m.attr('tag')*2.4e-3, .02), 520, ext=.002)
    bl = [ico(.0044, 3).scale(1, 1, .35).move(sx*(.175+dx), sy*.0205, z0+.0004) for sx in (-1, 1) for dx in (0, .053) for sy in (-1, 1)]; I.add(join(bl).fix(), metal('#7d7b77', .4, rust=.8), 160, ext=.0008)
    ba, ur, wh, br = [], [], [], []
    for s in (-1, 1):
        cx = s*.2015; zt = z0-t; hz = .026; ba += [rbox((.082, .056, .007), .002, 2).move(cx, 0, zt-.0035), rbox((.030, .026, .018), .006, 3).move(cx-s*.014, 0, zt-.014)]; hp = spline([(cx, -.066, hz), (cx, -.045, hz), (cx, -.020, hz+.006), (cx, 0, hz+.010), (cx, .020, hz+.006), (cx, .045, hz), (cx, .066, hz)], 40); e = np.linspace(-1, 1, 40); ba.append(sweep(hp, .0085, m=16, sc=(1+.45*np.exp(-(e/.28)**2))[:, None])); ba.append(sweep(np.array([(cx+s*.026, 0, zt-.010), (cx+s*.004, 0, hz+.008)]), rsec(.014, .012, .004), up=(0, 1, 0)))
        ur += [lathe(fil([(0, 0), (.0105, 0, .002), (.0125, .008, .003), (.0105, .016, .002), (0, .016)], 3), 32).rot('Y', s*28).move(cx+s*.004, 0, hz+.012)]; br.append(sweep(np.array([(cx, -.103, hz), (cx, .103, hz)]), .0040, m=12))
        for y in (-1, 1):
            w = lathe(fil([(.0110, -.0145), (.0130, -.0165, .001), (.0205, -.0165, .003), (.0260, -.0095, .003), (.0262, .0095, .003), (.0205, .0165, .003), (.0130, .0165, .001), (.0110, .0145)], 5), 64, .002); a = np.arctan2(w.v[:, 1], w.v[:, 0]); w.v[:, :2] *= (1-.018*np.maximum(0, vnoise(np.column_stack([np.cos(a), np.sin(a), 0*a+s+y*3]), 2, 5)))[:, None]; w.fix(); w.rot('X', 90).move(cx, y*.0835, hz); wh.append(w); br.append(lathe(fil([(.0041, -.0135), (.0110, -.0140, .0004), (.0112, .0140, .0004), (.0041, .0135)], 2), 32).rot('X', 90).move(cx, y*.0835, hz)); br.append(lathe([(0, .0), (.0065, 0), (.0065, .006), (0, .006)], 6).rot('X', -90*y).move(cx, y*.0985, hz))
    I.add(join(ba).fix(), metal('#96938d', .42, tarn=.5, rust=.45, dust=.4), 880, ext=.0016); I.add(join(ur).fix(), rubber('#7a2f28', .6), 100); I.add(join(br).fix(), metal('#8c8983', .35, rust=.7), 420, ext=.0010)
    m = mk('whl'); n_ = m.noise(60, 6, .65); c = m.mix('#a89f8b', '#cbc3b0', n_); c = m.mix(c, '#6f6452', m.ss(m.noise(110, 6, .7), .52, .66)*.7); c, r = m.age(c, .6+(n_-.5)*.2, .3, .7, .4); I.add(join(wh), m.out(c, r, 0., (m.noise(200, 5)-.5)*4e-4, .02), 720, ext=.0016); return I

@item
def backpack():
    I = Item('backpack', '运动双肩包', 'trunk/rear', '半空塌着，肩带压在身下', 1.12)
    w, d, h = .295, .440, .150; b = from_mesh(rbox((w, d, h), .055, 4, (24, 36, 6)).mesh()); y = b.v[:, 1]; b.v[:, 0] *= 1-.10*sm(y, .05, .22); b.v[:, 2] *= 1-.18*sm(y, .0, .22); b.v[:, 2] += h/2+.006
    cols = [rbox((.20, .27, .075), .02, 3, 3).move(.01, -.06, .042), rbox((.15, .12, .05), .02, 3, 3).rot('Z', 20).move(-.02, .12, .034)]; s = cloth(b, 45, grav=1., shrink=-.04, bend=1.5, tens=22, mass=.35, cols=cols, quality=5, selfd=.004, cold=.003, damp=12); s = subdiv(s, 1); s.fix()
    ck = '#33383d'; ac = '#c4552c'
    def tx(m):
        y = m.sep(m.pos, 1); return m.mix(m.mix('#2c3136', '#454b50', m.noise(12, 5)), m.mix('#6b6f70', '#54585a', m.noise(30, 4)), m.ss(y+(m.noise(5, 1)-.5)*0, -.118, -.120))
    I.add(s, fabric(ck, .85, 1900, .5, .4, tex=tx), 1700, ext=.006); T_ = bvh(s); cx, cy = (s.lo+s.hi)[:2]/2; k = A(s.hi[0]-cx, s.hi[1]-cy)
    # 前袋：贴合主包上表面的鼓面
    def pock(x0, x1, y0, y1, H_, n=(40, 40), r=4.):
        g = surf(lambda u, v: (lerp(x0, x1, u), lerp(y0, y1, v), 0*u+.4), *n, flip=False); P, _ = ray(T_, g.v); U_ = np.repeat(np.linspace(-1, 1, n[0]+1), n[1]+1); V_ = np.tile(np.linspace(-1, 1, n[1]+1), n[0]+1); Z = P[:, 2].reshape(n[0]+1, -1)
        for _ in range(10): q = np.pad(Z, 1, 'edge'); Z = np.maximum(Z, (q[2:, 1:-1]+q[:-2, 1:-1]+q[1:-1, 2:]+q[1:-1, :-2])/4)
        e = np.maximum(0, 1-np.abs(U_)**r)**.5*np.maximum(0, 1-np.abs(V_)**r)**.5; P[:, 2] = Z.ravel()-.002+e*H_*(1+.16*vnoise(P, 13, 5)-.22*np.exp(-((V_-.35)/.18)**2)); g.v = P; g.fix(); return g
    p1 = pock(cx-.108, cx+.108, cy-.185, cy+.035, .036); 
    def lg(m): return m.mix(m.mix('#2c3136', '#454b50', m.noise(12, 5)), '#c9c5ba', m.img('backpack', m.vec((m.sep(m.pos, 0)-cx)/.110+.5, (m.sep(m.pos, 1)-cy+.105)/.082+.5, 0.), nc=True)*m.ss(m.noise(90, 5, .7), .66, .58))
    I.add(p1, fabric(ck, .85, 1900, .55, .4, tex=lg), 620, ext=.005); F_ = bvh(join(s, p1))
    def zipl(pts, wd=.0135): P = spline([(x, y, .5) for x, y in pts], 80); H, h_ = ray(F_, P); H = H[h_]; H[:, 2] = np.convolve(np.pad(H[:, 2], 2, 'edge'), np.ones(5)/5, 'valid')+.0016; return sweep(H, rsec(wd, .0026, .001, 2), up=(0, 0, 1)), H
    zs, pu = [], []
    for pts in ([(cx-k[0]*.80, cy-.02), (cx-k[0]*.80, cy+k[1]*.55), (cx-k[0]*.55, cy+k[1]*.84), (cx, cy+k[1]*.90), (cx+k[0]*.55, cy+k[1]*.84), (cx+k[0]*.80, cy+k[1]*.55), (cx+k[0]*.80, cy-.02)], [(cx-.095, cy-.015), (cx-.085, cy+.012), (cx, cy+.018), (cx+.085, cy+.012), (cx+.095, cy-.015)]):
        g, H = zipl(pts); zs.append(g); q = H[int(len(H)*.62)]; d = nrm(H[int(len(H)*.62)+2]-q); a = math.degrees(math.atan2(d[1], d[0])); pu.append(join(rbox((.013, .0085, .0045), .0015, 2).rot('Z', a).move(*(q+A(0, 0, .0030))), sweep(spline([q+A(0, 0, .005), q+A(-d[1]*.012, d[0]*.012-.004, .0045), q+A(-d[1]*.020+.006, d[0]*.020-.022, .0035)], 14), rsec(.0045, .0022, .001), up=(0, 0, 1))))
    def zt(m): v = (m.sep(m.uv, 0)-.0); mid = m.ss((m.sep(m.uv, 0)-.29).abs(), .10, .07); t = m.ss(m.math('PINGPONG', m.sep(m.uv, 1), .0016)/.0016, .4, .6); return m.mix('#25282b', m.mix('#6a6862', '#2a2a2a', t), mid)
    I.add(join(zs).fix(), fabric('#25282b', .7, 0, .4, tex=zt), 620, ext=.0022); I.add(join(pu).fix(), plastic(ac, .5, .4), 220, ext=.0012)
    hz = float(ray(F_, [(cx, cy+k[1]*.93, .5)])[0][0][2]); hd = spline([(cx-.040, cy+k[1]*.93, hz*.9), (cx-.036, cy+k[1]*1.05, hz*.95), (cx, cy+k[1]*1.16, hz*.72), (cx+.036, cy+k[1]*1.05, hz*.95), (cx+.040, cy+k[1]*.93, hz*.9)], 40); st = [sweep(hd, rsec(.024, .0050, .002), up=(0, 0, 1))]
    for sg in (-1, 1): st.append(sweep(spline([(cx+sg*k[0]*.45, cy+k[1]*.90, .034), (cx+sg*k[0]*.86, cy+k[1]*.92, .024), (cx+sg*(k[0]+.018), cy+.125+.02*sg, .0095), (cx+sg*(k[0]+.034+.012*sg), cy+.045, .0070), (cx+sg*(k[0]+.016+.02*sg), cy-.045, .0070), (cx+sg*(k[0]+.030*sg), cy-.115, .0060), (cx+sg*(k[0]*.80), cy-.165, .0060)], 60), rsec(.050, .011, .005, 3), up=(0, 0, 1), sc=np.column_stack([np.interp(np.linspace(0, 1, 60), [0, .5, .72, .76, 1], [1, 1, .85, .42, .42]), np.interp(np.linspace(0, 1, 60), [0, .72, .76, 1], [1, 1, .35, .35])])))
    I.add(join(st).fix(), fabric('#2b2e32', .9, 1700, .6, .4), 620, ext=.003); I.add(join([rbox((.030, .034, .008), .003, 2).rot('Z', sg*-12).move(cx+sg*(k[0]+.020+.018*sg), cy-.036, .010) for sg in (-1, 1)]).fix(), plastic('#232324', .5), 100, ext=.002); return I

@item
def shoebox():
    I = Item('shoebox', '球鞋盒', 'trunk', '盒盖斜搭，衬纸外露', 1.05)
    w, d, h, t = .330, .205, .115, .0016; b = rbox((w, d, h), .0016, 2, (22, 16, 10), faces=[0, 1, 2, 3, 5]).move(0, 0, h/2); v = b.v; b.v += nrm((v-A(0, 0, h/2))*A(1, 1, 0))*(vnoise(v, 12, 2)*.003*sm(v[:, 2], 0, .08))[:, None]; q = np.maximum(0, .06-np.linalg.norm(v-A(w/2, -d/2, h), axis=1)); b.v += A(-.3, .35, -.25)*q[:, None]
    I.add(b.fix(), board('shoebox', back='#8f7f66', r=.6, gloss=.42, dust=.45, stain=.45), 350, thick=t, offset=-1, ext=.003)
    l = rbox((w+.006, d+.006, .040), .0016, 2, (22, 16, 4), faces=[0, 1, 2, 3, 4]); l.v[:, 2] += vnoise(l.v, 9, 5)*.0025; l.fix(); l.rot('Y', -5).rot('X', 15).rot('Z', 9).move(-.022, .062, h+.018); I.add(l, board('shoelid', back='#8f7f66', r=.6, gloss=.42, dust=.6, stain=.45), 270, thick=t, offset=-1, ext=.003)
    p = wad((.34, .28), .105, 42, 110, 11, sq=(1.35, .80, .50)); p.v += A(0, -.004, .076)-(p.lo+p.hi)/2; p.v[:, 0] = np.clip(p.v[:, 0], -w/2+.006, w/2-.006); p.v[:, 1] = np.clip(p.v[:, 1], -d/2+.006, d/2-.006); p.uv = p.uv*0+.5; I.add(p, paper(col='#cbbf9f', r=.85, yel=.3, stain=.35), 700, thick=.0005, ext=.0035, ang=80); return I
