"""A 老板（sedan）"""
from props_mats import *
Rm = lambda ax, d: Matrix.Rotation(math.radians(d), 4, ax)
Tm = lambda *t: Matrix.Translation(t)
ITEMS = []
def item(f): ITEMS.append(f); return f

@item
def tea_tin():
    I = Item('tea_tin', '茶叶铁罐', 'console/floor', '盖子歪扣在罐口，罐内残茶可见', 1.15)
    def lab(m, c): return m.mix(c, m.img('tea_label', m.vec(m.sep(m.uv, 0), m.ss(m.sep(m.pos, 2), 0, .098)*0+m.sep(m.pos, 2)/.098, 0.)), 1.)
    def paint(img, top=False):
        m = mk('tin'); u = m.vec(m.sep(m.uv, 0), m.sep(m.pos, 2)/.098, 0.) if not top else m.vec(m.sep(m.pos, 0)/.086+.5, m.sep(m.pos, 1)/.086+.5, 0.); c = m.img(img, u, ext='EXTEND')
        c = m.mul(c, m.mix('#c9c4b8', '#ffffff', m.noise(30, 4))); e = m.edge(.0015, .01, .2); chip = (e*m.ss(m.noise(260, 4, .7), .42, .55)).max(m.ss(m.noise(75, 7, .72), .66, .69)); s = m.scratches(70, .035)*.8
        c = m.mix(c, m.mix('#8d8579', '#6b4a2e', m.noise(140, 4)), chip.max(s*.7)); mt = chip*.75; r = .36+(m.noise(80, 4)-.5)*.25+s*.2+chip*.2; h = chip*-6e-5-s*2e-5; c, r, mt = m.age(c, r, .5, .8, .35, mt=mt); return m.out(c, r, mt, h, .025)
    p = fil([(0, .001), (.0385, .001), (.0405, .0, .001), (.0425, .0035, .002), (.0425, .0945, .002), (.0412, .0985, .001), (.0402, .0985)], 5)
    b = lathe(p, 128, .0025); dent(b, (.03, -.031, .05), .022, .0045, (-.7, .7, 0)); dent(b, (-.043, .002, .022), .015, .003, (1, 0, .1)); dent(b, (.012, .042, .075), .012, .002, (0, -1, 0)); I.add(b, paint('tea_label'), 620)
    n = lathe(fil([(.0408, .0975), (.0402, .0985), (.0402, .1085, .0006), (.0409, .1095, .0006), (.0402, .1105, .0006), (.0394, .1095, .0005), (.0392, .099, .002), (.0345, .086, .002), (.0345, .03)], 4), 96, .004); I.add(n, metal('#a79d8a', .38, (1, 1, .02), .6, dust=.2), 420)
    t = surf(lambda u, v: (v*.0352*np.cos(u*2*np.pi), v*.0352*np.sin(u*2*np.pi), .064+0*u), 160, 60, cu=True); d = facets(t.v[:, :2]*1., .0042, .0048, 3, 2); t.v[:, 2] += d+vnoise(t.v, 60)*.004; t.fix()
    m = mk('leaf'); c = m.mix('#1c1a10', '#4a3d22', m.noise(420, 4, .7)); I.add(t, m.out(c, .82, 0., (m.noise(700, 3)-.5)*4e-4, .012), 220, ext=.004)
    h = .019; s = .013; L_ = lathe(fil([(0, h), (.036, h), (.0375, h-.0012, .001), (.0405, h-.0002, .001), (.0436, h-.0012, .0014), (.0436, .0012), (.0442, .0006, .0005), (.0434, 0, .0004), (.0428, .0006), (.0428, h-.0022, .001), (0, h-.0014)], 4), 128, .003); dent(L_, (.02, .02, h), .014, .0018, (0, 0, -1))
    L_.uv[:, 1] = 0; m1 = paint('tea_top', True); ph = math.degrees(math.asin((h-.0014)/.034)); L_.move(-.0405+s, 0, 0).mat(Tm(.0403, 0, .1105+.0004)@Rm('Y', ph)@Tm(0, 0, -(h-.0016))); L_.mat(Rm('Z', 25)); I.add(L_, m1, 620)
    return I

@item
def thermos():
    I = Item('thermos', '不锈钢保温杯', 'console', '杯身多处磕碰，茶渍从杯口流下', 1.1)
    p = fil([(0, .0015), (.0285, .0015), (.0305, 0, .001), (.0325, .0025, .002), (.0325, .012, .0004), (.0318, .0128, .0004), (.0318, .0138, .0004), (.0325, .0146, .0004), (.0325, .158, .01), (.0288, .171, .003), (.0288, .1765)], 6)
    b = lathe(p, 144, .0022)
    for c, r, d, n in (((.0325, 0, .045), .017, .0042, (-1, .1, .1)), ((0, -.033, .10), .013, .003, (.1, 1, 0)), ((-.024, -.022, .018), .011, .0032, (.7, .7, .3)), ((-.03, .012, .135), .014, .0025, (1, -.3, 0)), ((.02, -.026, .015), .008, .002, (-.6, .6, 0))): dent(b, c, r, d, n)
    def tx(m, c):
        g = m.img('thermos_logo', m.vec((m.sep(m.uv, 0)-.62)*4.0, (m.sep(m.pos, 2)-.058)/.0511, 0.), nc=True); c = m.mix(c, '#4a4743', g*.75)
        d = m.noise(75, 4, .5, .6, st=(1, 1, .05)); f = m.ss(d+m.ss(m.sep(m.pos, 2), .03, .17)*.22, .66, .74); return m.mix(c, '#5b3c1f', f*.55)
    I.add(b, metal('#a5a29c', .3, (1, 1, .015), .35, tex=tx, dust=.4), 900)
    I.add(lathe(fil([(.0288, .1755), (.0312, .1758, .0008), (.0312, .1815, .0008), (.0295, .1822)], 4), 96, .002), plastic('#2a2826', .6), 160)
    k = lathe(fil([(.0292, .182), (.0318, .1824, .0008), (.0322, .210, .003), (.0302, .2135, .002), (.024, .2142, .002), (.022, .2128, .001), (0, .2128)], 6), 144, .002); a = np.arctan2(k.v[:, 1], k.v[:, 0]); r = np.hypot(k.v[:, 0], k.v[:, 1]); z = k.v[:, 2]
    q = sm(z, .184, .187)*sm(z, .206, .203)*(r > .028)*.0007*np.cos(a*36); k.v[:, :2] *= (1-q/np.maximum(r, 1e-3))[:, None]; I.add(k, plastic('#2d2b29', .5, grain=900, wear=.8), 620)
    I.add(lathe(fil([(0, .2133), (.0205, .2133), (.0213, .2130)], 3), 72, .002), metal('#a5a29c', .3, tarn=.3), 60)
    lp = spline([(.031, 0, .196), (.039, .004, .197), (.046, .010, .186), (.047, .011, .172), (.040, .006, .166), (.033, .002, .176), (.0305, -.002, .188)], 60); I.add(sweep(lp, rsec(.0016, .010, .0007), up=(0, .3, 1), cap=True), fabric('#3a3733', weave=2600, dust=.4), 260)
    return I

@item
def beads():
    I = Item('beads', '佛珠手串', 'dash/console', '挂过后视镜，绳结穗子散开', 1.25)
    n = 17; path = spline([(-.036, -.012, 0), (-.022, -.034, 0), (.008, -.034, 0), (.036, -.026, 0), (.043, .004, 0), (.026, .030, 0), (-.004, .026, 0), (-.030, .024, 0)], 400, True); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); Lk = l[-1]; r = Lk/n*.5
    bs, sp, th = [], [], []; rg = np.random.default_rng(4)
    for i in range(n):
        s = i*Lk/n; c = np.array([np.interp(s, l, path[:, k]) for k in range(3)]); c2 = np.array([np.interp((s+Lk*.004) % Lk, l, path[:, k]) for k in range(3)]); d = nrm(c2-c); rr = r*(.955+.03*rg.random()) if i else r*1.1
        b = lathe(fil([(.0012, -rr*.96), (.0022, -rr*.93, .0006)]+[(rr*math.cos(t), rr*math.sin(t)) for t in np.linspace(-1.15, 1.15, 17)]+[(.0022, rr*.93, .0006), (.0012, rr*.96)], 2), 40); b.settag(rg.random())
        b.rot('Z', rg.random()*360).fix(); b.rest += rg.random(3)*3; m = Vector((0, 0, 1)).rotation_difference(Vector(d)).to_matrix().to_4x4(); b.mat(m).move(c[0], c[1], rr); bs.append(b)
    def bead_m():
        m = mk('bead'); t = m.attr('tag'); g = m.noise(420, 6, .6, 1.2, st=(1, 1, .18)); c = m.mix('#3a170c', '#7d3f1e', m.ss(g+t*.22, .38, .78)); c = m.mul(c, '#2a120a', m.ss(m.noise(1500, 2), .62, .72)*.8); r = .24+(m.noise(300, 3)-.5)*.2; c, r = m.age(c, r, .45, .9, .1, cd=.004); return m.out(c, r, 0., m.ss(m.noise(1500, 2), .62, .72)*-1e-4, .01)
    bm_ = bead_m(); I.add(join(bs), bm_, 1750, ext=.0008)
    g0 = bs[0]; c = path[0]; 
    out = nrm(A(-1, -.35, 0)); I.add(sweep(np.array([(p[0], p[1], r) for p in path[::8]]), .0007, True, m=6), fabric('#6b1f18', weave=0), 200, ext=.0008)
    g = lathe([(.0015, 0), (.0045, .001), (.0055, .005), (.0045, .0095), (.0028, .013), (.0022, .017), (.0012, .018)], 32); q = Vector((0, 0, 1)).rotation_difference(Vector(out)).to_matrix().to_4x4(); g.mat(q).move(*(c+out*(r+.0005)+A(0, 0, .0056))); I.add(g, metal('#b08d4e', .4, tarn=.7), 170)
    # 穗子：平行细股散开
    st = c+out*(r+.018)+A(0, 0, .0045); hs, hl = [], []; pr = A(-out[1], out[0], 0)
    for i in range(24):
        a = (i/23-.5); w = a*.028+rg.normal()*.0014; L2 = .040+rg.random()*.009; z0 = .0032*rg.random(); k_ = rg.normal()*.003
        pts = [st+pr*a*.004+A(0, 0, (rg.random()-.5)*.004), st+out*L2*.3+pr*w*.45+A(0, 0, -.0012+z0), st+out*L2*.7+pr*(w+.004+k_)+A(0, 0, -.0030+z0*.7), st+out*L2+pr*(w*1.15+.011+k_*2)+A(0, 0, -.0036+z0*.4)]; hs.append(sweep(spline(pts, 14), .00105, m=8, twist=np.linspace(0, 9, 14), sc=np.linspace(1, .75, 14)[:, None])); hl.append(sweep(spline(pts, 5), .00115, m=3))
    I.add(join(hs), fabric('#7a2018', weave=0, dust=.45, stain=.3, h0=3e-4), 260, low=join(hl), ext=.0010, ang=80)
    k = ico(.0034, 3).scale(1.3, 1, 1); k.move(*(st-out*.0005)); I.add(k, fabric('#6b1f18', weave=0), 60)
    return I

@item
def cigar_box():
    I = Item('cigar_box', '雪茄盒与半截雪茄', 'dash/rear', '盖内彩标，盒里剩两支，旁边一截抽剩带灰', 1.05)
    w, d, h, t = .205, .140, .042, .006; wd = lambda ax: wood('#9a5f38', '#6b3a20', ax, .5, dust=.4)
    b = [rbox((w, t, h), .0012, 3).move(0, -d/2+t/2, h/2), rbox((w, t, h), .0012, 3).move(0, d/2-t/2, h/2)]; b2 = [rbox((t, d-2*t, h), .0012, 3).move(s*(w/2-t/2), 0, h/2) for s in (-1, 1)]+[rbox((w-2*t, d-2*t, .004), .0008, 2).move(0, 0, .003)]
    I.add(join(b).fix(), wd(0), 260); I.add(join(b2).fix(), wd(1), 300)
    # 内衬雪松片（低于上口）、盖
    I.add(join([rbox((w-2*t-.001, .002, h+.006), .0005, 1).move(0, s*(d/2-t-.0012), (h+.006)/2+.004) for s in (-1, 1)]).fix(), wood('#c08a5c', '#93603a', 0, .7), 90)
    M_ = Tm(0, d/2, h)@Rm('X', -112)@Tm(0, -d/2, 0); lid = rbox((w, d, .007), .0015, 3, (4, 3, 1)).move(0, 0, .0035).fix()
    def lt(m, c):
        g = m.ss(m.noise(20, 5), .3, .7); q = m.vor(1, 'F1'); return c
    lid.mat(M_); I.add(lid, wd(0), 160)
    lb = surf(lambda u, v: ((u-.5)*(w-.016)*-1, (v-.5)*(d-.012), -.0004+0*u), 24, 16); lb.v[:, 2] -= np.maximum(0, vnoise(lb.v, 25, 2))*.0008; lb.uv = 1-lb.uv; lb.mat(M_); I.add(lb, paper('cigar_label', back='#c9b489', r=.45, stain=.35, crease=0), 60, thick=.0004, ext=.0015)
    I.add(join([sweep(np.array([(x-.011, d/2+.0012, h), (x+.011, d/2+.0012, h)]), .0017, m=10) for x in (-.06, .06)]+[rbox((.014, .002, .010), .0006, 2).move(0, -d/2-.0009, h-.006)]), metal('#a98a4c', .35, tarn=.6), 200)
    def tob():
        m = mk('tob'); g = m.noise(260, 6, .65, .8, st=(.12, 1, 1)); c = m.mix('#38200f', '#7a4b28', m.ss(g, .25, .75)); sp = m.math('SINE', (m.sep(m.pos, 0)*1.+m.sep(m.uv, 0)*.03)*2*math.pi/.03); l = m.ss(sp, .985, 1.); c = m.mix(c, '#2a170b', l*.6)
        ash = m.ss(m.sep(m.pos, 0)+(m.noise(300, 4)-.5)*.006, .0405, .042); bn = m.ss(m.sep(m.pos, 0)+(m.noise(300, 4)-.5)*.006, .036, .0405); at = m.ss(m.attr('tag'), .5, .6); c = m.mix(c, '#17110c', bn*at*.9); c = m.mix(c, m.mix('#5a5650', '#b4aea5', m.ss(m.noise(420, 5, .7), .35, .62)), ash*at)
        v = m.noise(110, 5, .6, 1., st=(.5, 1, 1)); r = .62+(g-.5)*.2+ash*at*.3; c, r = m.age(c, r, .3, .6, 0); return m.out(c, r, 0., (v-.5)*5e-4+l*-1.5e-4+(m.noise(500, 4)-.5)*ash*at*1.6e-3, .015)
    def cig(L, R_, half=False):
        n = 60; x = np.linspace(-L/2, L/2, n); r = R_*np.sqrt(np.clip(1-np.clip((-L/2+.011-x)/.011, 0, 1)**2.2, 0, 1)); pr = np.stack([r, x], 1)
        if half: pr[-1, 0] *= .8; e = np.array([(R_*.86, L/2+.002), (R_*.5, L/2+.0035), (0, L/2+.003)])
        else: e = np.array([(R_*.97, L/2+.0004), (R_*.5, L/2+.0004), (0, L/2+.0002)])
        g = lathe(np.vstack([[(0, -L/2)], pr, e]), 40); g.rot('Y', 90).fix().settag(1. if half else 0.); g.uv[:, 1] *= L; v = g.v; f = 1+vnoise(v, 70, L*100)*.05; g.v[:, 1:] *= f[:, None]
        if half: g.v[:, 1:] *= (1+(vnoise(v, 300, 5)*.10*sm(v[:, 0], L/2-.012, L/2-.004)))[:, None]
        return g
    def band(R_, x): g = lathe([(R_*1.03, -.008), (R_*1.055, -.0075), (R_*1.055, .0075), (R_*1.03, .008)], 40); return g.rot('Y', 90).move(x, 0, 0)
    bmat = paper('cigar_band', r=.35, yel=.2, stain=.3, uv=lambda m: m.vec(m.sep(m.uv, 0), m.sep(m.uv, 1), 0.)); cg, bd = [], []
    for i, (y, a, x) in enumerate(((-.047, 1.5, .004), (-.028, -2, -.006))): m = Tm(x, y, .0135)@Rm('Z', a)@Rm('X', 40*i); cg.append(cig(.150, .0092).mat(m)); bd.append(band(.0092, -.045).mat(m))
    m = Tm(-.03, -d/2-.026, .0088)@Rm('Z', -17); cg.append(cig(.084, .0088, True).mat(m)); bd.append(band(.0088, -.022).mat(m)); I.add(join(cg), tob(), 760, ext=.0008); I.add(join(bd), bmat, 260, ext=.0006)
    ash = surf(lambda u, v: (v*.013*np.cos(u*2*np.pi)*1.5+.033, v*.013*np.sin(u*2*np.pi)-d/2-.043, .0022*(1-v**2)), 60, 20, cu=True); ash.v[:, 2] += np.abs(vnoise(ash.v, 260, 3))*.0025*(1-np.hypot((ash.v[:, 0]-.033)/1.5, ash.v[:, 1]+d/2+.043)/.013).clip(0, 1)**.5
    m = mk('ash'); I.add(ash.fix(), m.out(m.mix('#4d4943', '#a8a298', m.ss(m.noise(500, 5, .7), .35, .65)), .95, 0., (m.noise(700, 4)-.5)*8e-4, .008), 90, ext=.002)
    return I

@item
def cards():
    I = Item('cards', '散落名片', 'seat/floor', '“董事长”名片七张，有折角和茶渍', 1.0)
    w, d = .090, .054; rg = np.random.default_rng(12); pos = [(-.046, .020, 17), (.034, .032, -28), (-.012, -.010, 64), (.052, -.022, 12), (-.052, -.040, -14), (.006, .004, -7), (.030, -.012, 158)]; A_, B_ = [], []
    for i, (x, y, a) in enumerate(pos):
        g = surf(lambda u, v: ((u-.5)*w, (v-.5)*d, 0*u), 30, 18); k = A(*g.v.T); b = rg.normal()*.0022; g.v[:, 2] += b*(1-(k[0]/(w/2))**2)+np.abs(b)
        c = rg.integers(0, 4); sx, sy = (1 if c & 1 else -1), (1 if c & 2 else -1); q = np.maximum(0, (k[0]*sx/(w/2)+k[1]*sy/(d/2))-1.45); g.v[:, 2] += q*.012*(i in (1, 3, 4, 6)); g.fix(); g.rest += rg.random(3)
        g.rot('X', rg.normal()*1.2).rot('Y', rg.normal()*1.4).rot('Z', a); g.move(x, y, 0); g.v[:, 2] += -g.v[:, 2].min()+.0004+i*.0009; (A_ if i in (0, 2, 4, 6) else B_).append(g)
    for L_, im, bk in ((A_, 'card_a', 'card_b'), (B_, 'card_b', 'card_a')): I.add(join(L_), paper(im, backimg=bk, r=.5, yel=.35, stain=.45, dust=.2, spot=.5), 170, thick=.0005, ext=.00045)
    return I

@item
def contract():
    I = Item('contract', '翻开的合同文件夹', 'rear/seat', '封皮塌折、纸页卷边，盖着红章', 1.0)
    w, d = .225, .312; bl = '#22365a'
    def cov(u, v):
        x = (u-.5)*2*(w+.008); z = .0015+.0025*np.exp(-(x/.012)**2)+np.maximum(0, np.abs(x)-.15)*.0*u+.010*sm(x, -.17, -.24)*sm(v, .45, 0)+.004*sm(x, .19, .235)*v; return x, (v-.5)*d, z
    c = surf(cov, 90, 50); c.v[:, 2] += (vnoise(c.v, 14)*.0012+.0012); c.fix()
    def ct(m, f):
        g = m.img('folder_foil', m.vec(m.sep(m.uv, 0)*2.07, m.sep(m.uv, 1), 0.), nc=True); return f
    m = mk('cov'); n = m.noise(20, 5); cc = m.mix(shade(bl, .8), shade(bl, 1.2), n); e = m.edge(.002, .01, .2); ux, uy = m.sep(m.uv, 0), m.sep(m.uv, 1); ed = (ux.min(1-ux)*.466).min(uy.min(1-uy)*.312); w_ = m.ss(ed+(m.noise(150, 5, .7)-.5)*.010, .004, .0005); cc = m.mix(cc, '#8f8672', w_*.85); v_ = m.vor(900); cr = m.ss((m.sep(m.pos, 0)).abs()+(m.noise(200, 3)-.5)*.004, .0045, .002)*.6; cc = m.mix(cc, '#77705f', cr)
    c_, r_ = m.age(cc, .48+w_*.3, .5, .6, .3); I.add(c, m.out(c_, r_, 0., v_*-6e-5+(m.noise(90, 3)-.5)*1e-4, .04), 420, thick=.0024, offset=-1, ext=.002)
    I.add(join([sweep(np.array([(0, y-.010, .0052), (0, y+.010, .0052)]), .0018, m=8) for y in (-.04, .04)]+[rbox((.018, .13, .0016), .0006, 2).move(.004, 0, .0046)]), metal('#a8a49c', .3, rust=.6), 200)
    def sheet(img, side, z, curl, seed, sh=(0, 0, 0), n=(46, 60), cr=.0010, bk=None):
        W_, D_ = .210, .297
        def f(u, v):
            x = u*W_; y = (v-.5)*D_; cx = np.maximum(0, (u*1.0+(1-v)*curl[1]+v*curl[2])-curl[0]); a = cx*3.2; k = W_/3.2; X_ = np.where(cx > 0, x-cx*W_+np.sin(a)*k, x); Z = z+np.where(cx > 0, (1-np.cos(a))*k, 0)+.004*np.sin(np.pi*np.clip(u*1.4, 0, 1))*(1-u)*1.5; return X_, y, Z
        g = surf(f, *n); q = g.v.copy(); g.fix(); g.v[:, 2] += np.abs(creases(np.column_stack([g.uv[:0].sum()+q[:, 0], q[:, 1]]), 26, cr*2.2, .05, seed)); g.rest += seed
        if side < 0: g.v[:, 0] *= -1; g.flip(); g.uv[:, 0] = 1-g.uv[:, 0]
        return g.rot('Z', sh[2]).move(sh[0]+side*.010, sh[1], 0)
    blk = rbox((.206, .294, .0075), .0008, 2, (8, 10, 1)).move(.114, 0, .0085); blk.v[:, 0] += (blk.v[:, 2]-.0085)*.9+vnoise(blk.v, 30)*.0008; m = mk('blk'); l = m.math('SINE', m.sep(m.pos, 2)*9000.+(m.noise(40, 3))*8); cb = m.mix('#b7ad95', '#ddd5c2', l*.5+.5); cb, rb_ = m.age(cb, .8, .2, .5, .5); I.add(blk.fix(), m.out(cb, rb_, 0., l*8e-5, .02), 120)
    P1 = paper('contract_1', col='#ded7c6', r=.72, yel=.6, stain=.6, crease=0, spot=.55, stc='#8a6434'); 
    I.add(sheet('contract_1', 1, .0135, (.80, .55, .05), 3, (0, 0, -1.2)), P1, 300, thick=.0004, ext=.0016)
    I.add(join(sheet(0, 1, .0128, (.9, .22, .2), 9, (.002, -.003, 1.6)).settag(100)), paper(col='#ddd6c5', r=.75, yel=.6), 130, thick=.0004, ext=.0010)
    I.add(sheet(0, -1, .0072, (.72, .10, .52), 5, (0, 0, 1.)), paper('contract_2', col='#ded7c6', r=.72, yel=.6, stain=.5, stc='#8a6434'), 300, thick=.0004, ext=.0016)
    I.add(sheet(0, -1, .0046, (1.2, 0, 0), 15, (-.006, -.006, -2.2)), paper('contract_3', r=.75, yel=.6), 90, thick=.0004, ext=.0008)
    return I

@item
def golf_ball():
    I = Item('golf_ball', '高尔夫球', 'floor/console', '泥点、球杆擦痕', 1.6)
    b = ico(.02135, 6); n = 336; i = np.arange(n)+.5; ph = np.arccos(1-2*i/n); th = np.pi*(1+5**.5)*i; D = np.stack([np.cos(th)*np.sin(ph), np.sin(th)*np.sin(ph), np.cos(ph)], 1); d = nrm(b.v); c = (d@D.T).max(1); a = np.arccos(np.clip(c, -1, 1)); q = np.sqrt(np.clip(1-(a/.098)**2, 0, 1)); b.v = d*(.02135-.0006*q)[:, None]; b.fix().settag(q).move(0, 0, .0213)
    m = mk('gb'); c = m.mix('#d8d4c8', '#e4e0d6', m.noise(40, 3)); o = m.map(m.pos, loc=(0, 0, 0)); u = m.vec(m.sep(o, 0)/.022+.5, m.sep(o, 2)/.022+.5, 0.); g = m.ss(m.sep(o, 1), -.013, -.016); c = m.mul(c, m.img('golf', u, ext='EXTEND'), g); s = m.scratches(120, .05, n=3); c = m.mix(c, '#6d675c', s*.6); dv = m.ss(m.noise(60, 6, .7), .55, .66); c = m.mix(c, '#7b6644', dv*.65); g2 = m.ss(m.noise(38, 3), .62, .70); c = m.mix(c, '#5c6b34', g2*.45)
    c = m.mix(c, '#6e604a', m.ss(m.attr('tag')*.6+m.noise(90, 6, .7)*.8, .80, 1.2)*.5); c, r = m.age(c, .35+dv*.4+s*.2, .3, 1., .3, cd=.0012); I.add(b, m.out(c, r, 0., dv*(m.noise(300, 4))*1.5e-4-s*3e-5, .004), 700, ext=.0008); return I

@item
def briefcase():
    I = Item('briefcase', '皮质公文包', 'rear/seat', '瘪塌起皱、搭扣松开，边角磨白', 1.12)
    w, d, h = .40, .295, .082; b = rbox((w, d, h), .026, 3, (40, 30, 5)); b = from_mesh(b.mesh())
    b.v[:, 2] += h/2+.004; pr = rbox((.345, .235, .036), .010, 3, 5).move(.005, -.005, .020)
    pr2 = rbox((.11, .15, .054), .02, 3, 4).rot('Z', 14).move(-.07, .01, .028)
    s = cloth(b, 45, grav=1., pressure=0, shrink=-.028, bend=6, tens=30, mass=.6, cols=[pr, pr2], quality=6, selfd=.004, cold=.003, damp=12); s = subdiv(s, 1); s.fix()
    col = '#5c3620'; I.add(s, leather(col, .46, 620, .35, .9, .45, crack=.7), 1500, ext=.004)
    T_ = bvh(s); cx, cy = (s.lo+s.hi)[:2]/2; y1 = s.hi[1]; x0, x1 = s.lo[0], s.hi[0]
    # 包盖：从脊背翻到正面，圆角下摆，略微翘起
    fw = w*.965; fl = .215
    def flap(u, v):
        x = (u-.5)*fw; edge = np.maximum(0, np.abs(u-.5)*2-.86)/.14; y = y1-.004-v*(fl-.032*edge**2); return x+cx, y, 0*u
    f = surf(flap, 70, 46, flip=True); P = f.v.copy(); P[:, 2] = .3; H, hit = ray(T_, P); z = np.where(hit, H[:, 2], np.nan); Z = z.reshape(71, 47)
    for i in range(71): r_ = Z[i]; ok = ~np.isnan(r_); Z[i] = np.interp(np.arange(47), np.where(ok)[0], r_[ok]) if ok.any() else np.nanmax(Z)
    # 皮革桥接凹陷：取局部最大后平滑
    for _ in range(5): Zp = np.pad(Z, 1, 'edge'); Z = np.maximum(Z, (Zp[2:, 1:-1]+Zp[:-2, 1:-1]+Zp[1:-1, 2:]+Zp[1:-1, :-2])/4)
    for _ in range(4): Zp = np.pad(Z, 1, 'edge'); Z = np.maximum(Z, (Zp[2:, 1:-1]+Zp[:-2, 1:-1]+Zp[1:-1, 2:]+Zp[1:-1, :-2]+Z)/5)
    U_, V_ = np.meshgrid(np.linspace(0, 1, 71), np.linspace(0, 1, 47), indexing='ij'); Z = Z+.0045+.016*sm(V_, .8, 1.)*sm(np.abs(U_-.22), .30, 0)+.006*sm(V_, .9, 1)
    Z -= .5*np.maximum(0, .06-V_)*.9+.016*sm(np.abs(U_-.5)*2, .84, 1.)**1.5; f.v[:, 2] = Z.ravel(); f.v[:, 2] += vnoise(f.v, 26, 4)*.0018; f.fix()
    def st(m): ux, uy = m.sep(m.uv, 0), m.sep(m.uv, 1); return dash_stitch(m, ((ux.min(1-ux))*fw).min((1-uy)*fl), m.sep(m.pos, 0)+m.sep(m.pos, 1), .006, .0011, '#a88f66', .007)
    I.add(f, leather(col, .42, 620, .45, 1., .5, stitch=st, crack=.9), 720, thick=.0032, ext=.0035, offset=1)
    F_ = bvh(join(s, f)); pt = lambda x, y, o=0.: ray(F_, [(x, y, .3)])[0][0]+A(0, 0, o)
    lm = leather('#4b2b1a', .45, 620, .4, 1., .4, stitch=lambda m: dash_stitch(m, (m.sep(m.uv, 0)*1000).min(1)*.02, m.sep(m.pos, 1), .006, .0001), crack=.8); br = metal('#a88748', .34, tarn=.7, dust=.3)
    ss, bk = [], []
    for sx in (-1, 1):
        x = cx+sx*.112; pts = []
        for t in np.linspace(0, 1, 26): y = y1-.02-t*.232; p = pt(x+sx*.004*t, y, .0052); pts.append(p)
        pts = np.array(pts); pts[-4:, 2] += np.array([.001, .004, .008, .013])*(1.4 if sx > 0 else .35); pts[1:-1, 2] = (pts[:-2, 2]+pts[1:-1, 2]+pts[2:, 2])/3
        ss.append(sweep(spline(pts, 40), rsec(.021, .0032, .0012, 2), up=(0, 0, 1)))
        c = pts[17]; n_ = [(-.0145, -.011), (.0145, -.011), (.0145, .011), (-.0145, .011)]; L_ = spline([(a*1., b_, .003) for a, b_ in n_], 5) if 0 else None
        fr = np.array([(a, b_, 0) for a, b_ in fil([(.0, -.0115), (.0148, -.0115, .004), (.0148, .0115, .004), (-.0148, .0115, .004), (-.0148, -.0115, .004), (0, -.0115)], 5)[:-1]]); bk.append(sweep(fr, .0018, True, m=10).move(c[0], c[1], c[2]+.0028)); bk.append(sweep(np.array([(0, .0115, .001), (0, 0, .0022), (0, -.0125, .0016)]), .0012, m=8).move(c[0], c[1], c[2]+.0028))
        for yy in (3,): q = pts[yy]; e = ico(.0042, 3).scale(1, 1, .5); bk.append(e.move(q[0], q[1], q[2]+.0018))
    I.add(join(ss).fix(), lm, 420, ext=.0016); I.add(join(bk).fix(), br, 700, ext=.0010)
    # 提手：D 环 + 弯折下垂的拱把
    hz = pt(cx, y1-.01, 0)[2]; hp = spline([(cx-.062, y1+.002, hz*.62), (cx-.060, y1+.022, hz*.70), (cx-.030, y1+.052, .030), (cx+.012, y1+.060, .018), (cx+.046, y1+.046, .024), (cx+.063, y1+.020, hz*.66), (cx+.064, y1+.001, hz*.6)], 60); e = np.linspace(0, 1, 60); I.add(sweep(hp, rsec(.017, .011, .005, 3), sc=.62+.38*np.sin(np.pi*e)[:, None]**.5).fix(), leather('#4b2b1a', .4, 620, .4, 1., .4, crack=.8), 380, ext=.002)
    rings = [sweep(np.array([(0, .009*math.cos(a), .009*math.sin(a)) for a in np.linspace(0, 2*np.pi, 24, endpoint=False)]), .0016, True, m=8).rot('Z', 12*sx).move(cx+sx*.0625, y1+.006, hz*.66) for sx in (-1, 1)]; I.add(join(rings), br, 240, ext=.001)
    return I

@item
def perfume():
    I = Item('perfume', '车载香水座', 'dash', '玻璃瓶残留半瓶琥珀色香水，镀金底座发乌', 1.45)
    def gl(m, c):
        z = m.sep(m.pos, 2); x, y = m.sep(m.pos, 0), m.sep(m.pos, 1); lv = .026+0*0; n = m.noise(30, 3); liq = m.ss(z+(n-.5)*.002, .0275, .0270); a = m.mix('#7d4a16', '#b8752a', m.ss(z, .012, .028)); e = m.ss((x.abs()).max(y.abs()), .0135, .0172)
        rf = m.ss((x+y*.6-.003).abs(), .0035, .0015)*.35+m.ss((x-y*.6+.010).abs(), .002, .0008)*.25; g = m.mix(m.mix('#77756a', '#4b4a42', m.ss(z, .030, .050)), '#24241f', e); g = m.mix(g, '#b7b3a6', rf); a = m.mix(a, '#d59a48', rf*.8); mn = m.ss((z-.0274).abs(), .0007, .0002); g = m.mix(g, m.mix(a, '#4a2a0d', e*.8), liq); return m.mix(g, '#d9b679', mn*.6)
    b = rbox((.038, .038, .040), .0045, 5, 3).move(0, 0, .030).fix(); v = b.v; k = 1-.05*sm(v[:, 2], .036, .05); b.v[:, :2] *= k[:, None]
    I.add(b, plastic('#8a6a3a', .08, .28, .5, .12, .12, tex=lambda m: gl(m, None), wear=.15), 260)
    lb = surf(lambda u, v: ((u-.5)*.024, -.0191+0*u, .0200+v*.022), 10, 10); I.add(lb.fix(), paper('perfume', r=.5, yel=.6, stain=.6), 20, thick=.0003, offset=0, ext=.0008)
    gd = lambda: metal('#b99349', .24, tarn=.6, dust=.5, stain=.4)
    I.add(join(lathe(fil([(0, 0), (.0275, 0, .001), (.0275, .004, .0012), (.0255, .0052, .001), (.0245, .0092, .001), (.0225, .0102, .0008), (0, .0102)], 4), 96), lathe(fil([(.0105, .0495), (.0115, .0500, .0006), (.0115, .0550, .0006), (.0100, .0555)], 4), 64)).fix(), gd(), 1000)
    # 切面瓶盖（八棱宝石形）
    p = [(0, .055), (.0085, .055), (.0135, .0625), (.0135, .068), (.0095, .0745), (0, .0755)]; c = lathe(p, 10); me = c.mesh(); o = tmpo(me); mm = o.modifiers.new('b', 'BEVEL'); mm.width = .0006; mm.segments = 3; mm.angle_limit = math.radians(12); c = evalg(o); kill(o); c.rest = c.v.copy(); I.add(tidy(c), plastic('#4a2a10', .08, .25, .6, .1, .15, wear=.6), 260)
    fl_ = join([sweep(np.array([(.0265*math.cos(a), .0265*math.sin(a), .0066) for a in np.linspace(0, 2*np.pi, 60, endpoint=False)]), .0011, True, m=8)]); I.add(fl_, gd(), 200, ext=.0008)
    return I

@item
def tissue():
    I = Item('tissue', '皱纸巾团', 'floor/seat', '两团用过的面巾纸，一团沾了茶渍', .95)
    a = wad((.19, .19), .030, 46, 150, 3); b = wad((.17, .17), .025, 42, 150, 8, sq=(1.15, 1, .75))
    a.mat(settle(a)); b.mat(settle(b)); a.move(*(-(a.lo+a.hi)/2)[:2], -a.lo[2]).move(-.026, .006, 0); b.move(*(-(b.lo+b.hi)/2)[:2], -b.lo[2]).move(.036, -.022, 0)
    mt = lambda s: fabric('#d9d5ca', .95, 0, .25, s, h0=5e-5, cav=.25, stcol=None) if 0 else paper(col='#d3cec1', r=.95, yel=.35, stain=s, dust=.45, fib=1.2e-4, cav=.5, stc='#8a6a3c', tex=lambda m, c: m.mul(m.mul(c, '#b98f58', m.ss(m.noise(24, 5, .6, .4), .50, .56)*s), '#8f6434', m.ss((m.noise(24, 5, .6, .4)-.505).abs(), .016, .004)*s*.7))
    for g, k, n in ((a, .7, 640), (b, .3, 520)): h = smooth(subdiv(g, 1), 3, .5); h.uv = h.uv*0+.5; I.add(solidify(h, .0005), mt(k), n, low=shell(g, .0022, .0014, n), ext=.0035, ang=180)
    return I

@item
def baijiu_case():
    I = Item('baijiu_case', '成箱白酒礼盒', 'trunk', '拆开的外箱，六盒剩五盒，虚构品牌“玄谷老窖”', 1.05)
    w, d, h = .375, .262, .285; t = .0045
    B = rbox((w, d, h), .003, 2, (30, 22, 24), faces=[0, 1, 2, 3, 5]).move(0, 0, h/2).fix(); v = B.v; n = vnoise(v, 9, 2)*.003; B.v += nrm(v-A(0, 0, h/2))*n[:, None]; 
    q = np.maximum(0, .035-np.linalg.norm(B.v-A(w/2, -d/2, h*.45), axis=1)); B.v += A(-.35, .35, 0)*q[:, None]; q = np.maximum(0, .05-np.linalg.norm(B.v-A(-w/2, -d/2, 0), axis=1)); B.v += A(.25, .25, .12)*q[:, None]
    bm_ = board('baijiu_case', back='#a58558', r=.62, gloss=.42, dust=.5, stain=.7); I.add(B, bm_, 420, thick=t, offset=-1, ext=.004)
    fl = []
    def flap(L, D, seed):
        g = surf(lambda u, v: ((u-.5)*(L-.004-.006*v), v*D, 0*u), 30, 14); g.v[:, 2] += vnoise(g.v, 14, seed)*.0025+.010*sm(g.v[:, 1]/D, .3, 1)*np.sin(seed*2.1); return g
    for (L, D, rz, off, an, sd) in ((w, d/2, 0, (0, -d/2), 118, 1), (w, d/2, 180, (0, d/2), 132, 2), (d, d/2, 90, (w/2, 0), 104, 3), (d, d/2, -90, (-w/2, 0), 142, 4)): fl.append(flap(L, D, sd).rot('X', an).rot('Z', rz).move(off[0], off[1], h-.002))
    f = join(fl).fix(); I.add(f, board(None, '#8e1d17', '#a58558', dust=.4, stain=.5, tex=lambda m, c: m.mix(c, '#a58558', .0)), 260, thick=t*.8, ext=.004)
    # 内部礼盒：3x2，缺一
    gb = []; bw, bd, bh = .116, .118, .262
    for i in range(3):
        for j in range(2):
            if (i, j) == (2, 0): continue
            g = rbox((bw, bd, bh), .0022, 3, faces=[0, 1, 2, 3, 4]); g.rot('Z', rng_(i, j)).move((i-1)*(bw+.004), (j-.5)*(bd+.005), bh/2+.006+.004*((i*2+j) % 3)); gb.append(g)
    I.add(join(gb), board('baijiu_box', r=.4, gloss=.33, dust=.55, stain=.4, scuff=.8), 420, ext=.0015)
    return I
def rng_(i, j): return [1.2, -1.6, .5, 2.2, -.8, 1.][i*2+j]

@item
def baijiu_bottle():
    I = Item('baijiu_bottle', '空白酒瓶', 'trunk/floor', '白瓷瓶空了倒着，红盖在旁边', 1.1)
    p = fil([(0, .003), (.026, .003, .002), (.030, 0, .002), (.0335, .003, .004), (.0395, .075, .05), (.0385, .118, .03), (.024, .152, .02), (.0135, .164, .008), (.0125, .186, .002), (.0148, .1875, .001), (.0148, .1925, .0015), (.0125, .1935, .001), (.0092, .193, .001), (.0088, .165)], 8)
    b = lathe(p, 144, .0025)
    def tx(m):
        u = m.vec((m.sep(m.uv, 0)-.5)*1.5+.5, (m.sep(m.pos, 2)-.030)/.082, 0.); c = m.mix('#d6d0c2', '#e0dbcf', m.noise(25, 4)); L_ = m.img('baijiu_label', u, ext='CLIP'); al = m.img('baijiu_label', u, out=1); zz = m.sep(m.pos, 2); ins = m.ss(zz, .029, .0305)*m.ss(zz, .1125, .111)*m.ss((m.sep(m.uv, 0)-.5).abs()*1.5, .5, .496); tr = m.ss(m.noise(45, 5, .6)+m.ss(zz, .07, .115)*.2, .74, .75); c = m.mix(c, m.mul(L_, '#d8c8a8', m.noise(30, 3)), ins*(1-tr)); return m.mix(c, '#5a3a22', m.ss(zz, .188, .19)*0)
    I.add(b, plastic('#ddd8cc', .16, .5, .7, .35, .5, tex=tx, wear=.15), 1000)
    c = lathe(fil([(0, .026), (.013, .026, .002), (.0165, .024, .002), (.0175, .002, .001), (.0170, 0, .0005), (.0158, .0005), (.0152, .021, .001), (0, .0215)], 5), 96, .002); a = np.arctan2(c.v[:, 1], c.v[:, 0]); r = np.hypot(c.v[:, 0], c.v[:, 1]); c.v[:, :2] *= (1-.0006*(np.cos(a*30))*(r > .0155)*(c.v[:, 2] < .021)/np.maximum(r, .01))[:, None]; c.fix()
    b.rot('Y', 90).rot('X', 100); m = settle(b); b.mat(m); b.rot('Z', 20); b.move(0, 0, -b.lo[2]); I.add(c.rot('X', 74).rot('Z', 35).move(.05, -.062, 0), metal('#9c241b', .3, tarn=.35, tarnc='#3a120d', dust=.5), 420); c.move(0, 0, -c.lo[2]); return I

@item
def umbrella():
    I = Item('umbrella', '折叠伞', 'trunk/floor', '没收好的三折伞，伞布松垮', 1.0)
    L = .205; n = 8
    def f(u, v):
        x = u*L; a = v*2*np.pi; env = np.interp(u, [0, .04, .12, .45, .60, .72, .9, .985, 1], [.012, .017, .0215, .0245, .0195, .0235, .0270, .0250, .021]); tw = a*n+u*2.6+.6*np.sin(a*2+1)
        saw = (np.mod(tw/(2*np.pi), 1)); pl = np.where(saw < .82, saw/.82, (1-saw)/.18); am = np.interp(u, [0, .2, .5, .62, .8, 1], [.20, .34, .42, .12, .42, .60]); r = env*(1-am*.5+am*pl*(1+.35*np.sin(a*3+.5))); return x, r*np.cos(a), r*np.sin(a)
    g = surf(f, 110, 200, cv=True); g.v += nrm(g.v*A(0, 1, 1))*(vnoise(g.v, 60, 3)*.0016)[:, None]; g.v[:, 2] = np.where(g.v[:, 2] < -.0205, -.0205+(g.v[:, 2]+.0205)*.25, g.v[:, 2]); g.fix(); e0 = np.array([(0, 0, 0)])
    if (np.cross(g.v[g.idx[1]]-g.v[g.idx[0]], g.v[g.idx[2]]-g.v[g.idx[0]])@(g.v[g.idx[0]]*A(0, 1, 1))) < 0: g.flip()
    I.add(g, fabric('#1d1f27', .66, 2600, .22, .3, col2=shade('#30343f', 1.1)), 1150, ext=.003, ang=70)
    cp = lathe(fil([(0, .0010), (.018, 0, .001), (.020, .006, .002), (.012, .012, .002), (.0, .012)], 4), 48).rot('Y', 90).move(L-.012, 0, 0); pl = plastic('#22211f', .38, grain=700, wear=.8, dust=.5)
    hd = lathe(fil([(0, 0), (.0125, 0, .002), (.0145, .006, .003), (.0138, .030, .01), (.0155, .050, .006), (.0150, .0545, .002), (.0120, .056, .001), (0, .056)], 6), 64, .002).rot('Y', 90).move(L-.004, 0, 0); I.add(join(cp, hd).fix(), pl, 420)
    I.add(join(lathe([(0, -.018), (.0022, -.0175), (.0032, -.015), (.0034, 0), (.011, .001), (.0125, .004), (.0125, .009), (0, .009)], 32).rot('Y', 90), lathe([(0, 0), (.0040, 0), (.0040, .012), (0, .012)], 24).rot('Y', 90).move(L+.05, 0, 0)).fix(), metal('#b3b0a9', .28, rust=.45), 240)
    a = np.linspace(0, 2*np.pi, 64, endpoint=False); rr = np.array([max(np.hypot(*g.v[np.abs(g.v[:, 0]-.123) < .004][:, 1:].T)[np.abs(np.angle(np.exp(1j*(np.arctan2(*g.v[np.abs(g.v[:, 0]-.123) < .004][:, [2, 1]].T)-t)))) < .25], default=.02) for t in a]); rr = np.convolve(np.tile(rr, 3), np.ones(5)/5, 'same')[64:128]+.0006
    I.add(sweep(np.stack([.123+0*a+.002*np.sin(a), rr*np.cos(a), np.maximum(rr*np.sin(a), -.0218)], 1), rsec(.0010, .016, .0004), True, up=(1, 0, 0)).fix(), fabric('#26282f', .8, 3000, .25), 300, ext=.0015)
    vt = sweep(np.stack([.1235+0*a, (rr+.0011)*np.cos(a), np.maximum((rr+.0011)*np.sin(a), -.021)], 1)[6:17], rsec(.0010, .0145, .0004), up=(1, 0, 0)); I.add(vt.fix(), fabric('#3a3d45', .9, 0, .2, .2), 60, ext=.0012)
    lp = spline([(L+.052, 0, .0), (L+.064, .012, -.010), (L+.082, .034, -.0205), (L+.062, .058, -.0205), (L+.030, .046, -.0205), (L+.036, .016, -.018), (L+.052, .002, -.004)], 60); I.add(sweep(lp, rsec(.0035, .0014, .0006), up=(0, 0, 1)).fix(), fabric('#1f1e20', .8, 0, .4), 260, ext=.001)
    return I

@item
def necktie():
    I = Item('necktie', '随手折起的真丝领带', 'seat/rear', '酒局后扯下来，酒渍', .95)
    LN = 1.32; nu, nv = 330, 14; u = np.linspace(0, 1, nu+1); wd = np.interp(u, [0, .030, .06, .36, .55, .965, .985, 1], [.003, .078, .078, .052, .036, .046, .046, .003]); s_ = u*LN; P = np.stack([np.repeat(s_[:, None], nv+1, 1), (np.linspace(0, 1, nv+1)-.5)[None]*wd[:, None], np.zeros((nu+1, nv+1))], -1); rest = P.reshape(-1, 3).copy()
    # 自末端向前依次折：上、下交替，最后一折把整叠翻到大头之上
    k = rest*A(1, 1, 1); wv = (vnoise(k, 9, 5, 2)*.0045+vnoise(k*A(1, .3, 1), 26, 8, 2)*.0016).reshape(nu+1, nv+1); edge = (np.linspace(-1, 1, nv+1)**2)[None]
    P = fold(P, (1.02, 0), (.42, 1), .0050); P[..., 2] *= -1; P = fold(P, (.70, 0), (-.24, 1), .0065); P[..., 2] *= -1; P = fold(P, (.345, 0), (.20, 1), .0095); P[..., 1] += .012*np.sin(P[..., 0]*11)
    P[..., 2] += wv*np.interp(s_, [0, .3, .5, LN], [.5, .8, 1.2, 1.6])[:, None]+edge*.0012+np.maximum(0, s_-1.08)[:, None]*-.02; P[..., 2] = np.maximum(P[..., 2], .0028)
    g = surf(lambda u, v: (P[..., 0], P[..., 1], P[..., 2]), nu, nv); g.uv[:, 0] *= 1.35; g.uv[:, 1] = (g.uv[:, 1]-.5)*.07; g.rest = rest; g = smooth(g, 2)
    def tx(m):
        x, y = m.sep(m.pos, 0), m.sep(m.pos, 1); s = m.math('PINGPONG', x+y, .011)/.011; c = m.mix('#4d1418', '#1f2a44', m.ss(s, .42, .46)); c = m.mix(c, '#b59a5c', m.ss((s-.44).abs(), .10, .07)); d = m.ss(m.math('PINGPONG', x-y, .005)/.005, .8, .9)*m.ss(s, .85, .95); return m.mix(c, '#b59a5c', d)
    I.add(g, fabric('#5a1a1e', .42, 2400, .4, .45, tex=tx, h0=5e-5), 900, thick=.0032, ext=.003, ang=70); return I

@item
def golf_bag():
    I = Item('golf_bag', '高尔夫球杆袋', 'trunk', '横放塌扁，三支铁杆一支木杆露头', 1.12)
    L = .86; wh, nv = '#cfcabd', '#1f2b42'
    def f(u, v):
        x = (u-.5)*L; a = v*2*np.pi; e = 1-.30*sm(np.abs(u-.5)*2, .93, 1)**2; sg = .5+.5*np.cos((u-.5)*2*np.pi); ry = (.128+.012*sg)*e; rz = (.105-.020*sg)*e; y = ry*np.sign(np.cos(a))*np.abs(np.cos(a))**.85; z = rz*np.sign(np.sin(a))*np.abs(np.sin(a))**.85; return x, y, z
    b = surf(f, 150, 120, cv=True, flip=False); n = nrm(b.v*A(0, 1, 1)); x = b.v[:, 0]; a = np.arctan2(b.v[:, 2], b.v[:, 1]); w_ = np.exp(-((x-.05)/.22)**2); fold = np.maximum(0, np.cos(x*62+np.sin(a*2)*1.6+vnoise(b.v, 6)*3))**3*w_; b.v -= n*(fold*.0095+np.maximum(0, vnoise(b.v, 11, 4))*.009)[:, None]; b.v[:, 2] = np.where(b.v[:, 2] < -.078, -.078+(b.v[:, 2]+.078)*.12, b.v[:, 2]); b.fix()
    if (np.cross(b.v[b.idx[1]]-b.v[b.idx[0]], b.v[b.idx[2]]-b.v[b.idx[0]])@(b.v[b.idx[0]]*A(0, 1, 1))) < 0: b.flip()
    def tx(m, c):
        x, y, z = m.sep(m.pos, 0), m.sep(m.pos, 1), m.sep(m.pos, 2); s = m.ss((x+.02).abs(), .20, .203); s2 = m.ss((x+.02).abs(), .215, .218)*m.ss((x+.02).abs(), .222, .219); c = m.mix(m.mix(wh, '#bdb7a8', m.noise(14, 4)), nv, s); c = m.mix(c, '#a3261e', s2)
        g = m.img('golfbag', m.vec((x+.02)/.34+.5, (y+.030)/.17+.5, 0.), nc=True)*m.ss(z, .0, .02); return m.mix(c, nv, g)
    lt = lambda c, t=None, **k: leather(c, .48, 800, .45, .6, .55, 6e-5, tex=t, crack=.35, **k)
    I.add(b, lt(wh, tx, wc='#8f8a7d'), 1050, ext=.006)
    # 端部：袋口领圈(+x)与底座(-x)
    ov = lambda ry, rz, x, m=80: np.array([(x, ry*math.cos(a), rz*math.sin(a)) for a in np.linspace(0, 2*np.pi, m, endpoint=False)])
    I.add(join(sweep(ov(.100, .075, L/2-.004), rsec(.016, .034, .006), True, up=(1, 0, 0)), sweep(ov(.098, .072, -L/2+.012), rsec(.016, .050, .006), True, up=(1, 0, 0)), extrude([(.100*math.cos(a), .074*math.sin(a)) for a in np.linspace(0, 2*np.pi, 60, endpoint=False)], .012, .003).rot('Y', -90).move(-L/2-.006, 0, 0)).fix(), plastic('#1f2022', .5, .55, grain=800, wear=.9, cd=.02), 620, ext=.003)
    in_ = join(surf(lambda u, v: (L/2-.030+0*u, v*.099*np.cos(u*2*np.pi), v*.073*np.sin(u*2*np.pi)), 40, 6, cu=True), rbox((.05, .19, .006), .002, 2).move(L/2-.020, 0, 0), rbox((.05, .006, .13), .002, 2).move(L/2-.020, .02, 0)); I.add(in_.fix(), fabric('#2a2c31', dust=.4), 150, ext=.002)
    # 侧袋 + 拉链
    pk = rbox((.30, .15, .050), .022, 5, (26, 16, 3)); pk.rot('X', 24).move(-.18, -.075, .062); pk.v += nrm(pk.v-A(-.18, -.06, .03))*(vnoise(pk.v, 15, 5)*.006)[:, None]; pk.fix(); I.add(pk, lt(nv, wc='#7d7e85'), 380, ext=.004)
    T_ = bvh(pk); 
    zp = np.array([(-.18+.125*math.copysign(abs(math.cos(t))**.35, math.cos(t)), -.075+.050*math.copysign(abs(math.sin(t))**.35, math.sin(t)), .3) for t in np.linspace(-2.9, .1, 50)]); H, h_ = ray(T_, zp); I.add(sweep(H[h_]+A(0, 0, .0006), rsec(.008, .0030, .001), up=(0, 0, 1)).fix(), metal('#8d8778', .4, tarn=.6, tex=lambda m, c: m.mix(c, '#24262b', m.ss((m.sep(m.uv, 0)*0+m.math('PINGPONG', m.sep(m.uv, 1), .0016)/.0016), .5, .6))), 220, ext=.0025)
    # 背带
    BB = bvh(join(b, pk)); sp = spline([(.30, .05, .3), (.18, .085, .3), (.05, .11, .3), (-.08, .135, .3), (-.02, .20, .3), (.12, .215, .3), (.24, .17, .3), (.33, .09, .3)], 90); H, h_ = ray(BB, sp, miss=-.0835); P = H.copy(); P[:, 2] = np.convolve(np.pad(np.maximum(H[:, 2], -.083), 6, 'edge'), np.ones(13)/13, 'valid'); P[:, 2] = np.maximum(P[:, 2], H[:, 2])+.006
    I.add(sweep(P, rsec(.045, .010, .004), up=(0, 0, 1), sc=np.column_stack([np.interp(np.linspace(0, 1, 90), [0, .15, .3, .7, .85, 1], [.55, .6, 1, 1, .6, .55]), np.ones(90)])).fix(), fabric('#23262d', weave=1800, dust=.7), 420, ext=.004)
    # 球杆
    sh, hd_, gr = [], [], []
    for (y, z, a1, a2, ln_, kind) in ((-.045, .030, 3, 2, .115, 7), (.050, .034, -4, 4, .085, 5), (-.035, -.030, -3, -6, .10, 9), (.055, -.026, 5, -3, .13, 0)):
        d = nrm(A(1, math.tan(math.radians(a1)), math.tan(math.radians(a2)))); p0 = A(L/2-.06, y, z); p1 = p0+d*(ln_+.055); sh.append(sweep(np.array([p0, p1]), .0046, m=14)); gr.append(sweep(np.array([p1-d*.022, p1+d*.004]), .0066, m=16))
        if kind:
            ol = [(-.012, -.006), (.0, -.013), (.030, -.017), (.062, -.018), (.074, -.010), (.076, .010), (.066, .030), (.050, .036), (.020, .016), (0, .009), (-.012, .006)]; g = tidy(extrude(np.array(ol), .011, .003, 3)); k = g.v; g.v[:, 2] *= np.interp(k[:, 1], [-.018, .036], [1.5, .55]); gv = np.exp(-((k[:, 0]-.040)/.022)**4-((k[:, 1]-.004)/.013)**4)*(k[:, 2] < 0); g.v[:, 2] += gv*.0035
            hz = sweep(np.array([(-.008, 0, 0), (.010, -.002, 0)]), .0072, m=16, sc=np.array([.92, 1.05])[:, None]); g = join(g, hz).fix(); b1 = d; fx = nrm(A(0, 1 if y < .0 else -1, .25)); fx = nrm(fx-b1*(fx@b1)); th = math.radians(28); X_ = nrm(b1*math.cos(math.radians(62))+fx*math.sin(math.radians(62))); Z_ = nrm(np.cross(X_, b1)); Y_ = np.cross(Z_, X_); M4 = np.eye(4); M4[:3, 0] = X_; M4[:3, 1] = Y_; M4[:3, 2] = Z_; M4[:3, 3] = p1; hd_.append(g.mat(M4))
    I.add(join(sh).fix(), metal('#a7a49d', .25, (.02, 1, 1), .4, rust=.5), 130, ext=.0015); I.add(join(gr).fix(), plastic('#26231f', .4), 100, ext=.001); I.add(join(hd_).fix(), metal('#9a968e', .32, (1, .03, 1), .4, rust=.6, dust=.45), 560, ext=.0015)
    # 木杆头套（毛线针织）
    hc = ico(1, 5); hc.v = hc.v*A(.062, .046, .040); q = hc.v; hc.v[:, 1:] *= np.interp(q[:, 0], [-.062, -.02, .062], [.55, .9, 1.05])[:, None]; hc.v += nrm(hc.v)*(np.maximum(0, np.sin(np.arctan2(q[:, 2], q[:, 1])*18))*.0014)[:, None]; hc.fix(); hc.mat(Vector((1, 0, 0)).rotation_difference(Vector((1, math.tan(math.radians(5)), -.05))).to_matrix().to_4x4()).move(L/2+.112, .068, -.036)
    def hk(m): s = m.math('PINGPONG', m.sep(m.pos, 0), .016)/.016; return m.mix('#7e1d1b', '#c9c2b0', m.ss(s, .62, .66))
    I.add(hc, fabric('#7e1d1b', .95, 1400, .6, .5, tex=hk, fuzz=5e-4), 340, ext=.003); return I
