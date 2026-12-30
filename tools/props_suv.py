"""C 户外 / 带娃 / 养狗家庭（suv）"""
from props_mats import *
from props_sport import outward
Rm = lambda ax, d: Matrix.Rotation(math.radians(d), 4, ax)
Tm = lambda *t: Matrix.Translation(t)
ITEMS = []
def item(f): ITEMS.append(f); return f
def rays(tree, O, D):
    o = []
    for a, d in zip(O, D):
        h = tree.ray_cast(Vector(a), Vector(d)); o.append((np.array(h[0]), np.array(h[1])) if h[0] else (np.array(a), -np.array(d)))
    return np.array([x[0] for x in o]), np.array([x[1] for x in o])

@item
def tennis_ball():
    I = Item('tennis_ball', '咬秃的网球', 'floor/seat', '毛面大片脱落，沾泥和口水印', 1.0)
    R_ = .0325; b = ico(R_, 6); d = nrm(b.v); t = np.linspace(0, 2*np.pi, 500); S = np.stack([.75*np.cos(t)+.25*np.cos(3*t), .75*np.sin(t)-.25*np.sin(3*t), .866*np.sin(2*t)], 1); S = nrm(S); a = np.arccos(np.clip((d@S.T).max(1), -1, 1)); b.fix(); b.settag(a)
    bald = sm(vnoise(d, 1.7, 5, 4), .16, .24); b.v = d*(R_*(1+.018*vnoise(d, 2.2, 3))-.0009*sm(a, .075, .035)-.0011*bald+.0007*(1-bald)*vnoise(d, 26, 2, 2)*sm(a, .04, .09))[:, None]; dent(b, d[100]*R_, .012, .003, -d[100]); b.rest = np.column_stack([b.rest[:, :3]]); b.uv = np.column_stack([bald[b.idx], a[b.idx]])
    m = mk('tb'); bd = m.ss(m.sep(m.uv, 0)+(m.noise(150, 5, .7)-.5)*.9, .35, .6); fz = m.noise(520, 4, .75, 2.); c = m.mix('#7d8226', '#b3b446', fz); c = m.mix(c, m.mix('#6b6357', '#8d8575', m.noise(120, 4)), bd); sm_ = m.ss(m.attr('tag')+(m.noise(300, 3)-.5)*.02, .062, .045); c = m.mix(c, '#b9b3a2', sm_*.9); mud = m.ss(m.noise(42, 6, .7), .48, .66); c = m.mix(c, '#66543a', mud*.7); c, r = m.age(c, .95, .2, .5, .4); fl = (1-bd)*(1-sm_); I.add(b, m.out(c, r, 0., fl*fz*1.3e-3, .012), 720, ext=.003); return I

def rope_sec(k=3, r=.5, n=30):
    a = np.linspace(0, 2*np.pi, n, endpoint=False); q = 1+.20*np.abs(np.cos(a*k/2))**.8; return np.stack([np.cos(a)*q, np.sin(a)*q], 1)*r/1.12
def ringpath(rx, ry, n=30, z=0): a = np.linspace(0, 2*np.pi, n, endpoint=False); return np.stack([rx*np.cos(a), ry*np.sin(a), z+0*a], 1)
@item
def leash():
    I = Item('leash', '狗绳与项圈', 'floor/seat', '项圈挂着骨头牌“旺财”，登山扣生锈', 1.1)
    def web(c, st='#c9b98f'): return fabric(c, .85, 0, .35, .9, h0=2e-4, tex=lambda m: (lambda u: m.mix(m.mix(shade(c, .75), shade(c, 1.15), m.noise(40, 5)), st, m.ss((u-.5).abs(), .30, .33)*m.ss((u-.5).abs(), .40, .37)*m.ss(m.math('PINGPONG', m.sep(m.uv, 1), .003)/.003, .3, .45)))(m.math('FRACT', m.sep(m.uv, 0)*2.)), extra=lambda m, c, h: (m.mul(c, m.mix('#9a9a9a', '#ffffff', m.ss(m.math('SINE', m.sep(m.uv, 1)*3400.), -.6, .6)), .5), h+m.math('SINE', m.sep(m.uv, 1)*3400.)*1.0e-4))
    P = spline([(.085, -.030, .012), (.115, -.075, .0025), (.060, -.120, .0022), (-.050, -.125, .0022), (-.135, -.070, .0022), (-.130, .030, .0022), (-.050, .078, .0025), (.055, .070, .0052), (.105, .010, .0060), (.070, -.055, .0052), (-.010, -.085, .0024), (-.090, -.045, .0052), (-.095, .035, .0055), (-.030, .050, .0060), (.040, .030, .0082), (.045, -.030, .0060), (-.02, -.045, .0056), (-.055, -.005, .0082), (-.015, .020, .0110), (.035, -.005, .0112), (.10, -.01, .0095), (.155, .02, .0030), (.170, .065, .0022), (.135, .085, .0022), (.115, .050, .0026), (.135, .015, .0062)], 330)
    tw = np.pi*(sm(np.arange(330), 58, 80)+sm(np.arange(330), 196, 214))+.18*np.sin(np.arange(330)*.11); fl_ = lambda g: (setattr(g, 'v', np.column_stack([g.v[:, :2], np.where(g.v[:, 2] < .0008, .0008-(g.v[:, 2]-.0008)*.02, g.v[:, 2])])), g)[1]; P[:, 2] += .0062*np.abs(np.sin(tw))
    I.add(fl_(sweep(P, rsec(.018, .0024, .0009, 2), up=(0, 0, 1), twist=tw)), web('#24477a'), 1000, ext=.0022, low=fl_(sweep(P[::4], np.array([(.009, .0012), (-.009, .0012), (-.009, -.0012), (.009, -.0012)]), up=(0, 0, 1), twist=tw[::4])))
    # 项圈：直立带环
    a = np.linspace(.25, 2*np.pi-.05, 90); Cc = A(-.02, .165, 0); q = np.stack([.060*np.cos(a)*(1+.10*np.cos(2*a+.5)), .052*np.sin(a), .0125+.0012*np.sin(3*a)], 1)+Cc; I.add(sweep(q, rsec(.0036, .024, .0014, 2), up=(0, 0, 1), cap=True), web('#a3351f', '#d8c39a'), 460, ext=.0018)
    e = q[0]; mt = metal('#a39f97', .32, tarn=.4, rust=.75, dust=.3); bk = sweep(np.array([(0, x, y) for x, y in fil([(0, -.0145), (.010, -.0145, .003), (.010, .0145, .003), (-.010, .0145, .003), (-.010, -.0145, .003), (0, -.0145)], 4)[:-1]]), .0017, True, m=10).rot('Z', 14).move(*(e+A(.003, -.004, .0015))); dr = sweep(np.array([(0, .011*math.cos(t), .012*max(math.sin(t), -.35)) for t in np.linspace(0, 2*np.pi, 26, endpoint=False)]), .0017, True, m=10).rot('Z', -90).rot('X', 78).move(-.030, .1085, .0088)
    # 弹簧扣
    sp = P[0]; hk = join(lathe(fil([(0, 0), (.0055, 0, .001), (.0055, .012, .001), (.0040, .016), (.0040, .026, .001), (0, .026)], 3), 24).rot('Y', 90), sweep(spline([(.024, 0, 0), (.034, .003, 0), (.045, .010, 0), (.056, .008, 0), (.061, -.001, 0), (.055, -.010, 0), (.044, -.0095, 0)], 34), .0031, m=12), sweep(np.array([(.030, -.0055, 0), (.047, -.0095, 0)]), .0024, m=10), sweep(ringpath(.0105, .0085, 26), .0020, True, m=10).rot('Y', 90).move(-.004, 0, 0)); hk.rot('Z', 63).move(sp[0]-.004, sp[1]+.010, .0062)
    I.add(join(bk, dr, hk).fix(), mt, 800, ext=.0010)
    bo = [(.0125*s*1+.0052*math.cos(t), y*.0052+.0052*math.sin(t)) for s, y, a0, a1 in ((1, 1, -40, 170), (-1, 1, 10, 220), (-1, -1, 140, 350), (1, -1, 190, 400)) for t in np.radians(np.linspace(a0, a1, 10))]; g = tidy(extrude(np.array(bo), .0016, .0004, 2)).rot('Z', 24).move(-.026, .0935, .0012); g.fix(); c0 = Matrix.Rotation(math.radians(-24), 4, 'Z')
    I.add(g, metal('#bf9c4c', .28, tarn=.45, dust=.25, tex=lambda m, c: m.mix(c, '#2d2418', m.img('dogtag', m.map(m.map(m.pos, loc=(.026, -.0935, 0)), (1/.026, 1/.016, 1), (.5, .5, 0), (0, 0, math.radians(-24))), nc=True)*.9)), 150, ext=.0008); return I

@item
def teddy():
    I = Item('teddy', '脏毛绒小熊', 'rear/seat', '坐姿塌肩歪头，掉了一只眼睛，毛打结', 1.12)
    def F(p, which):
        x, y, z = p; q = (x*1., y, z); hx = x*np.cos(.20)-(z-.205)*np.sin(.20); hz = x*np.sin(.20)+(z-.205)*np.cos(.20); h = (hx, y+.004, hz)
        body = sell(q, (0, .006, .078), (.066, .056, .080)); head = sell(h, (0, 0, 0), (.060, .055, .053)); ear = np.minimum(*[smax(sell(h, (s*.046, .006, .043), (.024, .013, .024)), -sell(h, (s*.047, -.012, .044), (.014, .010, .014)), .004) for s in (-1, 1)]); muz = sell(h, (0, -.047, -.014), (.028, .022, .021))
        arm = np.minimum(scap(p, (-.054, -.004, .128), (-.088, -.046, .052), .023, .024), scap(p, (.052, -.004, .126), (.092, -.028, .044), .023, .024)); leg = np.minimum(scap(p, (-.036, -.018, .032), (-.068, -.108, .030), .031, .028), scap(p, (.036, -.018, .032), (.082, -.098, .030), .031, .028)); ft = np.minimum(sell(p, (-.072, -.122, .036), (.029, .018, .034)), sell(p, (.088, -.112, .036), (.029, .018, .034)))
        d = smin(body, head, .012); d = smin(d, ear, .006); d = smin(d, arm, .007); d = smin(d, smin(leg, ft, .010), .008); d = smin(d, muz, .003); return np.maximum(d, .0015-z)
    lo, hi = (-.125, -.150, 0), (.130, .072, .285); g = sdf(lambda p: F(p, 0), lo, hi, .0019); me = g.mesh(merge=0); n = np.empty(len(me.vertices)*3, 'f'); me.vertices.foreach_get('normal', n); n = n.reshape(-1, 3); g.fix(); v = g.v
    n = n*np.sign((n*(v-A(0, 0, .1))).sum(1).mean()); tuft = vnoise(v*A(1, 1, .7), 95, 2, 3); fl = vnoise(v, 260, 4, 2); hx = v[:, 0]*np.cos(.20)-(v[:, 2]-.205)*np.sin(.20); hz = v[:, 0]*np.sin(.20)+(v[:, 2]-.205)*np.cos(.20); muz = sm(np.sqrt((hx/.028)**2+((v[:, 1]+.051)/.024)**2+((hz+.014)/.021)**2), 1.12, 1.0)
    pad = np.maximum(sm(np.sqrt(((v[:, 0]+.074)/.023)**2+((v[:, 2]-.037)/.027)**2), 1.03, .97)*sm(v[:, 1], -.124, -.130), sm(np.sqrt(((v[:, 0]-.090)/.023)**2+((v[:, 2]-.037)/.027)**2), 1.03, .97)*sm(v[:, 1], -.114, -.120)); ei = np.maximum(*[sm(np.sqrt(((hx-s*.047)/.014)**2+((hz-.044)/.014)**2), 1.05, .95)*(v[:, 1] < .004) for s in (-1, 1)]); lt = np.maximum(np.maximum(muz, pad), ei); seam = np.exp(-(v[:, 0]/.0012)**2)*(v[:, 1] < 0)*(v[:, 2] < .152)
    fur = (1-lt*.85); g.v = v+n*((tuft*.0030+fl*.0012)*fur-.0018*seam)[:, None]; g.v[:, 2] = np.maximum(g.v[:, 2], .0003); g.settag(lt); g.uv = np.column_stack([seam[g.idx], pad[g.idx]])
    bald = sm(vnoise(v, 16, 9, 3), .42, .62); hr = hairs(g, 95000, .0105, .00085, 3, .42, np.maximum(lt*1.0, bald*.8), 75); hs_ = hairs(g, 30000, .0030, .0007, 5, .5, 1-lt*(1-pad*0), 60)
    m = mk('fur'); u = m.sep(m.uv, 0); H_ = m.ss(u, 1.4, 1.6); rn = (u-2)*H_; tt = m.sep(m.uv, 1)*H_; L_ = m.ss(m.attr('tag'), .35, .65); f1 = m.noise(260, 5, .7); base = m.mix('#4a2f19', '#6e4a2a', f1); c = m.mix(m.mix('#6a4424', '#a87a48', rn), m.mix('#7a5430', '#c0935c', rn), tt); c = m.mix(base, c, H_); cl_ = m.mix(m.mix('#8d7954', '#b7a27a', f1), m.mix('#a5906a', '#d0bc95', rn), H_); c = m.mix(c, cl_, L_); c = m.mul(c, '#4b3728', u*(1-H_)*.7)
    n5 = m.noise(17, 6, .66, .5); gr = m.ss(n5+m.ss(m.sep(m.pos, 2), .07, 0)*.18+(m.noise(110, 4)-.5)*.2, .53, .70); c = m.mix(c, m.mix('#40352a', '#695843', m.noise(200, 4)), gr*.72); c, r = m.age(c, .96, .12, .8, .2, cd=.007)
    I.add(join(g, hr, hs_), m.out(c, r, 0., (m.noise(700, 3)-.5)*3e-4, .03), 3000, low=decimate(g, 2820), ext=.0085, ang=180)
    M_ = Tm(0, -.004, .205)@Rm('Y', math.degrees(.20)); bt = plastic('#1a1512', .14, .3, .6, 0, .6); e = ico(.0072, 4).scale(1, .55, 1).move(-.0225, -.0515, .010).fix(); I.add(e.mat(M_), bt, 110, ext=.001)
    ns = smooth(tidy(ico(.0105, 4).scale(1.15, .5, .78)), 1).move(0, -.0700, -.004); I.add(ns.fix().mat(M_), fabric('#241a16', .6, 0, .2, 0, h0=3e-4), 110, ext=.0012)
    th = [sweep(spline([(0, -.0712, -.012), (0, -.0715, -.020), (-.003, -.0700, -.025)], 10), .0010, m=6), sweep(spline([(0, -.0715, -.020), (.0065, -.0690, -.0265), (.0135, -.0630, -.0250)], 12), .0010, m=6), sweep(spline([(0, -.0715, -.020), (-.0065, -.0690, -.0265), (-.0135, -.0630, -.0250)], 12), .0010, m=6)]
    th += [sweep(spline(q, 14), .00065, m=5) for q in ([(.0215, -.0500, .012), (.024, -.0560, .009), (.021, -.0590, .002), (.0245, -.0600, -.005)], [(.0225, -.0500, .010), (.027, -.0555, .010), (.029, -.0570, .004)])]; I.add(join(th).fix().mat(M_), fabric('#1f1714', .7, 0, 0, 0), 230, ext=.0008)
    # 领结/围巾
    T_ = bvh(sdf(lambda p: F(p, 0), lo, hi, .003)); an = np.linspace(0, 2*np.pi, 48, endpoint=False); H, _ = rays(T_, [(.2*math.cos(a), .003+.2*math.sin(a), .152+.006*math.cos(a)) for a in an], [(-math.cos(a), -math.sin(a), 0) for a in an]); c_ = A(0, .003); r_ = np.linalg.norm(H[:, :2]-c_, axis=1); r_ = np.minimum(r_, np.median(r_)*1.10); r_ = sum(np.roll(r_, k) for k in range(-2, 3))/5+.0030; H = np.column_stack([c_[0]+r_*np.cos(an), c_[1]+r_*np.sin(an), .152+.006*np.cos(an)]); I.add(sweep(H, rsec(.0040, .019, .0018, 2), True, up=(0, 0, 1)).fix(), fabric('#8c2b22', .9, 0, .4, .6, col2=shade('#a8483a'), h0=3e-4), 330, ext=.004)
    f0 = H[36]; def_ = []
    for sx in (-1, 1): g2 = surf(lambda u, v, sx=sx: (f0[0]+sx*(.004+u*.034), f0[1]-.006-.010*np.sin(np.pi*u)*np.cos((v-.5)*np.pi)-.002*np.cos(v*12)*u, f0[2]+(v-.5)*(.010+.024*u)-.006*u*u), 16, 12); def_.append(g2)
    I.add(join(*def_, ).fix(), fabric('#8c2b22', .9, 0, .4, .6, col2=shade('#a8483a'), h0=3e-4), 110, thick=.0030, ext=.004); kn = ico(.0075, 3).scale(.9, .8, 1.15).move(f0[0], f0[1]-.007, f0[2]); I.add(kn.fix(), fabric('#7d2119', .9, 0, .4, .4), 60, ext=.002); return I

@item
def cookie_box():
    I = Item('cookie_box', '饼干盒与碎饼干', 'rear/floor', '盒口撕开，饼干渣撒了一片', 1.08)
    w, d, h, t = .215, .140, .048, .0008; b = rbox((w, d, h), .0012, 2, (26, 18, 6), faces=[1, 2, 3, 4, 5]).move(0, 0, h/2); v = b.v; dent(b, (.02, .03, h), .045, .011, (.1, 0, -1)); b.v[:, 2] -= .012*sm(v[:, 0], .06, w/2)*sm(v[:, 2], .02, h); b.v += nrm((v-A(0, 0, h/2))*A(0, 1, .4))*(vnoise(v, 22, 2)*.0018)[:, None]; b.v[:, 2] = np.maximum(b.v[:, 2], .0002); b.fix(); bd = board('cookie', back='#a89a7c', r=.55, gloss=.35, dust=.35, stain=.5); I.add(b, bd, 370, thick=t, offset=-1, ext=.0025)
    fl = []
    for (L_, D_, an, pos, rz) in ((d, .042, 62, (w/2, 0, h-.013), 0), (d, .040, 176, (w/2, 0, .0012), 0)):
        g = surf(lambda u, v: (v*D_, (u-.5)*(L_-.002-.012*v), 0*u), 20, 12); g.v[:, 2] += vnoise(g.v, 28, int(an))*.0022+.006*(g.v[:, 0]/D_)**2; tr = vnoise(g.v*A(0, 1, 0)+3, 60, 4)*.006*(g.v[:, 0] > D_*.95); g.v[:, 0] += tr; g.fix(); g.rot('Y', -an if an < 90 else 180-an).move(*pos); fl.append(g)
    I.add(join(fl).fix(), board(None, '#d79a2b', '#a89a7c', dust=.3, stain=.5, tex=lambda m, c: m.mix(c, '#2f6d8a', m.ss(m.sep(m.pos, 1)*.3+m.sep(m.pos, 0), .150, .152))), 150, thick=t, ext=.0022)
    # 内袋铝膜
    iw = wad((.15, .15), .060, 34, 100, 13, sq=(.9, 1.0, .30)); iw.v[:, 1] = np.clip(iw.v[:, 1], -.060, .060); iw.v += A(w/2-.006, 0, .021)-(iw.lo+iw.hi)/2*A(1, 0, 1); iw.v[:, 2] = np.clip(iw.v[:, 2], .004, .034-.10*np.maximum(0, .1-iw.v[:, 0])); I.add(iw.fix(), metal('#b3b0a8', .32, tarn=.1, dust=.2, stain=.3), 240, thick=.0004, ext=.002, ang=75)
    def ck(brk=0, seed=0):
        R_ = .0215; g = lathe(fil([(0, 0), (R_-.001, 0, .001), (R_, .0014, .001), (R_-.0004, .0044, .001), (R_-.0022, .0047), (R_-.0022, .0067), (R_-.0004, .0070), (R_, .0080, .001), (R_, .0100, .001), (R_-.001, .0114, .001), (0, .0114)], 3), 72, .0016); q = g.v; a = np.arctan2(q[:, 1], q[:, 0]); r = np.hypot(q[:, 0], q[:, 1]); g.v[:, :2] *= (1+.022*np.cos(a*24)*(r > R_*.9))[:, None]; g.fix(); g.settag(0)
        if brk:
            rg = np.random.default_rng(seed); th = rg.random()*6.28; nn = A(math.cos(th), math.sin(th), 0); me = g.mesh(); bm = bmesh.new(); bm.from_mesh(me); 
            for k in range(brk):
                th2 = th+k*rg.uniform(1.2, 2.2); nn = A(math.cos(th2), math.sin(th2), rg.normal()*.2); r_ = bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=nn*rg.uniform(-.004, .006), plane_no=nn, clear_outer=True); ed = [e for e in bm.edges if e.is_boundary]; f = bmesh.ops.holes_fill(bm, edges=ed)['faces']; f = bmesh.ops.triangulate(bm, faces=f)['faces']; s_ = bmesh.ops.subdivide_edges(bm, edges=list({e for q in f for e in q.edges if not e.is_boundary and all(l in f for l in e.link_faces)}), cuts=2, use_grid_fill=True)
            bm.to_mesh(me); bm.free(); g = from_mesh(me); q = g.v; rr = np.hypot(g.rest[:, 0], g.rest[:, 1]); 
        return g
    m = mk('ck'); r_ = m.math('SQRT', m.sep(m.pos, 0)*m.sep(m.pos, 0)+m.sep(m.pos, 1)*m.sep(m.pos, 1)); z = m.sep(m.pos, 2); n = m.noise(330, 5, .7); tp = m.ss(z, .0108, .0112); im = m.img('cookie_top', m.vec(m.sep(m.pos, 0)/.043+.5, m.sep(m.pos, 1)/.043+.5, 0.), ext='EXTEND'); c = m.mix(m.mix('#94602c', '#bd8848', n), m.mul(im, m.mix('#c9bba5', '#ffffff', n)), tp); cr = m.ss((z-.0057).abs(), .0011, .0008); c = m.mix(c, '#cbbd9a', cr); ins = m.ss(r_, .0185, .0170)*m.ss((m.up()).abs(), .6, .4); c = m.mix(c, m.mix('#a97a42', '#caa069', n), ins*(1-cr)); c, r = m.age(c, .85, .15, .6, .25, cd=.004); ck_m = m.out(c, r, 0., (n-.5)*5e-4+ins*(n-.5)*1.2e-3-(1-m.sep(m.node('ShaderNodeSeparateColor' if 0 else 'ShaderNodeCombineXYZ', None, X=m.math('MULTIPLY', im, 1.)), 0))*0, .012)
    L = []
    for k, (x, y, z_, rx, ry, rz, br_) in enumerate(((.150, .030, 0, 0, 0, 20, 0), (.176, .004, .0112, 24, 6, 70, 0) , (.150, -.040, 0, 0, 0, -30, 1), (.196, -.028, 0, 180, 0, 10, 1), (.128, -.086, 0, 0, 0, 130, 2), (.182, .058, 0, 180, 0, 200, 2))): g = ck(br_, k+3); g.rot('X', rx).rot('Y', ry).rot('Z', rz); g.move(x, y, z_-g.lo[2] if not z_ else -.0+(-g.lo[2])+.0) if not z_ else g.move(x, y, -g.lo[2]+.0002); L.append(g)
    I.add(join(L), ck_m, 560, ext=.0011, ang=45)
    rg = np.random.default_rng(6); cr_ = []
    for k in range(34):
        g = ico(1, 1); g.v *= 1+rg.normal(size=(len(g.v), 1))*.22; s = .0009+.0026*rg.random()**2.2; g.v = g.v*s*A(1, 1, .75); g.rest = g.v+rg.random(3)*.01; g.move(.158+rg.normal()*.030, rg.normal()*.038, 0); g.v[:, 2] -= g.v[:, 2].min(); cr_.append(g)
    I.add(join(cr_), paper(col='#a87a42', r=.9, yel=0, stain=0, dust=.1), 560, ext=.0008); return I

@item
def straw_bottle():
    I = Item('straw_bottle', '儿童吸管奶瓶', 'rear/console', '硅胶吸管咬痕，奶垢发黄', 1.15)
    p = fil([(0, .004), (.022, .004, .002), (.027, 0, .002), (.0315, .004, .004), (.0325, .030, .02), (.0290, .062, .02), (.0315, .092, .015), (.0300, .1045, .003), (.0265, .107)], 8); b = lathe(p, 128, .002)
    def tx(m):
        z = m.sep(m.pos, 2); n = m.noise(45, 4); c = m.mix('#8fa3a4', '#a9b9b6', n); mk_ = m.ss(m.noise(60, 5, .6, .3, st=(1, 1, .15)), .48, .66)*m.ss(z, .09, .02); c = m.mix(c, '#c2b48c', mk_*.8); lv = z+(n-.5)*.003; c = m.mix(c, m.mix('#c4b792', '#d8ceb0', n), m.ss(lv, .0185, .0180)); c = m.mix(c, '#9a7f4c', m.ss((lv-.0187).abs(), .0012, .0003)*.7)
        u = m.vec(m.sep(m.uv, 0), (z-.024)/.082, 0.); im = m.img('bottle', u); al = m.img('bottle', u, out=1); c = m.mix(c, im, al*m.ss(m.noise(140, 5, .7), .66, .58)); tk = m.ss(m.math('PINGPONG', z, .005)/.005, .90, .97)*m.ss((m.sep(m.uv, 0)-.52).abs(), .018, .016)*m.ss(z, .02, .021)*m.ss(z, .09, .089); return m.mix(c, '#3d5a63', tk)
    I.add(b, plastic('#9fb1b0', .22, .3, .5, .2, .5, tex=tx, wear=.2), 580)
    bl = lambda: plastic('#2f6d8a', .38, .4, .8, .3, .8, wear=.6); cp = lathe(fil([(.0268, .1050), (.0320, .1052, .001), (.0330, .108, .001), (.0330, .124, .003), (.027, .132, .006), (.014, .1355, .004), (0, .136)], 6), 128, .002); a = np.arctan2(cp.v[:, 1], cp.v[:, 0]); r = np.hypot(cp.v[:, 0], cp.v[:, 1]); z = cp.v[:, 2]; cp.v[:, :2] *= (1-.022*(np.cos(a*28) > .2)*sm(z, .108, .110)*sm(z, .123, .121))[:, None]; hd = []
    for s in (-1, 1): hd.append(sweep(spline([(s*.030, 0, .099), (s*.046, 0, .101), (s*.060, 0, .088), (s*.058, 0, .062), (s*.045, 0, .046), (s*.029, 0, .044)], 40), rsec(.0135, .0085, .004, 4), up=(0, 1, 0)))
    I.add(join(cp).fix(), bl(), 520); I.add(join(hd+[lathe(fil([(.0296, .0955), (.0336, .096, .0008), (.0336, .1035, .0008), (.0300, .1045)], 4), 96)]).fix(), plastic('#c98a3c', .4, .4, .8, .3, .7), 520)
    g = lathe(fil([(0, 0), (.010, 0, .001), (.0105, .006, .002), (.0052, .009, .003), (.0044, .016, .01), (.0048, .034, .004), (.0040, .0365, .001), (.0022, .0362), (.0020, .02)], 5), 40, .0015); x = g.v[:, 2]; bn = .0040*np.maximum(0, x-.012)**1*2.2; g.v[:, 0] += (np.maximum(0, x-.012)**2)*14; g.v[:, 2] -= np.maximum(0, x-.012)**2*8; dent(g, (.010, -.004, .030), .006, .0016, (0, 1, 0)); g.fix().move(0, 0, .1350); I.add(g, plastic('#c6b48f', .45, .25, .7, .8, .1, wear=0), 260, ext=.0012)
    fl = surf(lambda u, v: ((.026+.0)*np.cos((u-.5)*2.4)*(1-.0*v)*np.cos(v*1.35)-.0, .026*np.sin((u-.5)*2.4)*np.cos(v*1.35), .030*np.sin(v*1.35)), 28, 18); fl.rot('Y', -78, (.018, 0, 0)).move(-.040, 0, .131); I.add(outward(fl).fix(), bl(), 170, thick=.0018, ext=.0015); return I

@item
def crayons():
    I = Item('crayons', '几根蜡笔', 'floor/rear', '包纸撕破，一根断成两截', 1.35)
    cols = ('#b3271e', '#d9a21f', '#2f6db0', '#3c8a45', '#6b3f8a', '#d0672a'); G_, N_ = [], len(cols)
    def cr(L, k, tip=True, cut=False):
        R_ = .0046; g = lathe(fil([(0, 0), (R_*.96, 0, .0006), (R_*.96, .006), (R_*1.05, .0062), (R_*1.05, L-.013), (R_*.96, L-.0128), (R_*.96, L-.0095, .001), (R_*.42, L-.0008, .0012), (0, L)] if tip else [(0, 0), (R_*.96, 0, .0006), (R_*.96, .006), (R_*1.05, .0062), (R_*1.05, L), (0, L)], 3), 36, .002)
        if cut: q = g.v; g.v[:, 2] += (q[:, 2] > L-.0005)*vnoise(q, 420, k)*.0022
        g.settag(k/(N_-1)); g.fix(); g.rest += A(0, k*.05, 0); g.uv[:, 1] = g.rest[g.idx][:, 2]; g.uv[:, 0] = np.where(1, g.uv[:, 0], 0); return g
    for k, (x, y, a, L, tip, z) in enumerate(((-.030, .018, 12, .082, 1, 0), (.018, .026, -35, .074, 1, 0), (.005, -.006, 78, .088, 1, .0092), (-.030, -.026, -20, .064, 1, 0), (.044, -.012, 48, .080, 1, 0))): g = cr(L, k, tip); g.rot('Y', 90).rot('X', 50*k).move(-L/2, 0, 0); g.rot('Y', -0 if not z else 4).rot('Z', a).move(x, y, 0); g.v[:, 2] -= g.lo[2]-z; G_.append(g)
    for x, y, a, L, tip in ((-.012, -.048, 170, .034, 0), (.020, -.050, 14, .046, 1)): g = cr(L, 5, tip, not tip); g.rot('Y', 90).rot('Z', a).move(x, y, 0); g.v[:, 2] -= g.lo[2]; G_.append(g)
    m = mk('cry'); t = m.attr('tag'); c = None
    for k, q in enumerate(cols): c = m.mix('#000000', q, 1.) if c is None else m.mix(c, q, m.ss(t, (k-.6)/(N_-1), (k-.4)/(N_-1)))
    n = m.noise(140, 5, .6); wx = m.mul(c, m.mix('#c9c0b4', '#ffffff', n)); z = m.sep(m.uv, 1); im = m.img('crayon', m.vec((z-.006)/.062, m.sep(m.uv, 0), 0.), ext='EXTEND'); pp = m.mix(m.mul(c, '#c8c0b0'), '#1f1c1a', m.ss(m.sep(im, 0), .5, .2)*.9); tr = m.noise(170, 5, .7); pm = m.ss(z, .0060, .0063)*m.ss(z+(tr-.5)*.030, .062, .061)*m.ss(m.noise(65, 5, .6), .70, .67); cc = m.mix(wx, m.mix(pp, '#b9ab8e', m.ss(m.noise(65, 5, .6), .62, .69)), pm); cc, r = m.age(cc, .42+pm*.35, .35, .8, .3, cd=.004); I.add(join(G_), m.out(cc, r, 0., pm*1.2e-4+(n-.5)*3e-4*(1-pm), .012), 980, ext=.0009); return I

def shoe(I, P, mats, tr):
    """参数化鞋：鞋楦 SDF 减内腔 + 大底花纹 + 鞋舌/领圈/鞋带。返回件列表加入 I"""
    s = P['s']; zs = P['sole']; wy = spline([(y*s, w*s) for y, w in P['w']], 240); wd = lambda y: np.interp(y, wy[:, 0], wy[:, 1]); hh = lambda y: np.interp(y, *(lambda q: (q[:, 0], q[:, 1]))(spline([(y*s, h*s) for y, h in P['h']], 240))); sy, sx, syy, top = P['shaft'][0]*s, P['shaft'][1]*s, P['shaft'][2]*s, P['shaft'][3]*s; y0, y1 = P['w'][0][0]*s, P['w'][-1][0]*s; vox = P['vox']
    off = lambda y: P.get('bend', 0)*s*sm(y, .0, y0)
    def last(p, o=0.):
        x, y, z = p; x = x-off(y); w = wd(y)+o; h = hh(y)+o; q = np.maximum(z-zs, 0); d = ((np.abs(x)/np.maximum(w, .002))**2.5+(q/h)**2.2)**(1/2.35)-1; d = d*np.minimum(np.maximum(w, .004), .035*s/1.); d = smax(d, np.maximum(y-y1-o, y0-y-o), .012*s); lean = .10*(z-zs); e = np.sqrt((x/(sx+o))**2+((y-sy+lean)/(syy+o))**2); sh = smax((e-1)*sx, z-top, .004); return smax(smin(d, sh, .030*s), zs-.002-z, .002)
    def upper(p):
        x, y, z = p; d = last(p); lean = .10*(z-zs); e = np.sqrt((x/(sx-.007*s))**2+((y-sy+lean)/(syy-.007*s))**2); cav = np.maximum((e-1)*sx, zs+.020*s-z); th = P['throat']; tw = th[2]*s; slit = np.maximum(np.maximum(np.abs(x)-tw*np.clip((y-th[0]*s)/(.03*s), 0, 1)**.5, y-sy), np.maximum(th[0]*s-y, zs+.030*s-z)); slit = np.maximum(slit, -(d+.0065*s)); d = smax(d, -cav, .003*s); return smax(d, -slit, .0015*s) if P.get('lace') else d
    lo = (-.075*s, y0-.02*s, -.002), (.075*s, y1+.02*s, top+.012*s); u = sdf(upper, *lo, vox); u.fix(); I.add(u, mats['upper'], tr['upper'], ext=.004*s)
    # 大底
    ys = np.linspace(y0-.004*s, y1+.004*s, 90); wo = np.interp(ys, wy[:, 0], wy[:, 1])+.0045*s; e = np.clip(np.minimum(ys-ys[0], ys[-1]-ys)/(.030*s), 0, 1); wo *= np.sqrt(1-(1-e)**2)
    wof = lambda y: np.interp(y, ys, wo, 0, 0); lug = P['lug']*s
    def sole(p):
        x, y, z = p; x = x-off(y); w = wof(y); toe = .012*s*sm(y, y0*.55, y0)**1.5; dd = (np.abs(x)-w)*.85; zz = z-toe; d = smax(smax(dd, zz-(zs+.006*s), .003*s), -zz, .002*s); per = .021*s; g = np.minimum(np.abs(np.mod(y+per/2, per)-per/2)-.0032*s, np.where(np.abs(x) < .010*s, 1, 1)); g2 = np.abs(np.abs(x)-.012*s)-.0025*s; gr = np.maximum(np.minimum(g, g2), zz-lug); return smax(d, -gr, .001*s)
    I.add(sdf(sole, *lo, vox).fix(), mats['sole'], tr['sole'], ext=.004*s)
    U_ = bvh(u); 
    if P.get('collar'):
        an = np.linspace(0, 2*np.pi, 56, endpoint=False); zt = top-.004*s; lean = .10*(zt-zs); c = np.stack([(sx-.002*s)*np.cos(an), sy-lean+(syy-.002*s)*np.sin(an), zt+.004*s*np.cos(an*2)-.010*s*np.exp(-((np.sin(an)+1)/.35)**2)], 1); I.add(sweep(c, rsec(.017*s, .024*s, .0075*s, 4), True, up=(0, 0, 1)).fix(), mats['collar'], tr['collar'], ext=.004*s)
    if P.get('lace'):
        th = P['throat']; c0 = A(0, sy-.005*s, zs+.028*s); n = P['lace']; A_ = np.radians(np.linspace(*P['angs'], n)); tw = th[2]*s
        def at(x, a, o): r, nn = rays(U_, [(x, c0[1]-.3*math.cos(a), c0[2]+.3*math.sin(a))], [(0, math.cos(a), -math.sin(a))]); return r[0]+nn[0]*o
        # 鞋舌
        q = np.linspace(A_[0]-.03, math.radians(P['tongue']), 26); R_ = [np.linalg.norm((at(tw*1.4, a, 0)-c0)[1:]) for a in q]; R_ = np.array([min(r_, .2*s) for r_ in R_]); k = np.linspace(0, 1, 26); tg = surf(lambda u, v: tuple((lambda a, r_: ((v-.5)*2*tw*lerp(.9, 1.25, u), c0[1]-np.cos(a)*r_, c0[2]+np.sin(a)*r_))(np.interp(u, k, q), np.interp(u, k, R_)-.0025*s+.003*s*np.cos((v-.5)*3)+.020*s*np.maximum(0, u-.86)*7*.3)), 25, 10); I.add(outward(tg, (0, c0[1]+.05*s, c0[2]-.05*s)).fix(), mats['tongue'], tr['tongue'], thick=.006*s, ext=.004*s)
        ls, ey = [], []; e = [[at(sg*(tw+.006*s), a, .0016*s) for a in A_] for sg in (-1, 1)]
        for i in range(n):
            for k in (0, 1): ey.append(sweep(ringpath(.0036*s, .0036*s, 14), .0013*s, True, m=6).mat(Vector((0, 0, 1)).rotation_difference(Vector(rays(U_, [e[k][i]+A(0, -math.cos(A_[i]), math.sin(A_[i]))*.05], [(0, math.cos(A_[i]), -math.sin(A_[i]))])[1][0])).to_matrix().to_4x4()).move(*e[k][i]))
            nx = min(i+1, n-1); up_ = A(0, -math.cos(A_[i]), math.sin(A_[i]))
            for a_, b_ in ((e[0][i], e[1][nx]), (e[1][i], e[0][nx])) if i < n-1 else ((e[0][i], e[1][i]),): m_ = (a_+b_)/2+up_*(.0050 if a_[0] < 0 else .0026)*s; ls.append(sweep(spline([a_-up_*.002*s, a_+(m_-a_)*.2+up_*.0015*s, m_, b_+(m_-b_)*.2+up_*.0015*s, b_-up_*.002*s], 14), .0021*s, m=7))
        a_, b_ = e[0][-1], e[1][-1]; out = lambda q: q
        for q0, sg in ((a_, -1), (b_, 1)):
            z_ = q0[2]; pts = [q0, q0+A(sg*.012, -.010, .004)*s, q0+A(sg*.034, -.018, -.030)*s, q0+A(sg*.046, -.014, -.075)*s, A((q0[0]+sg*.056*s), q0[1]-.030*s, .010*s), A(q0[0]+sg*.060*s, q0[1]-.075*s, .0022*s), A(q0[0]+sg*.040*s, q0[1]-.105*s, .0022*s)]
            H = spline(pts, 40); ls.append(sweep(H, .0021*s, m=7))
        I.add(join(ls).fix(), mats['lace'], tr['lace'], ext=.0012*s+.0004); I.add(join(ey).fix(), mats['eyelet'], tr['eyelet'], ext=.001)
    return U_
def pair(I, gap, back, rz):
    """镜像出另一只，共用贴图"""
    v = I.all(); w = v[:, 0].max(); m0 = Rm('Z', rz[0])@Tm(-gap/2, 0, 0); I.xf(m0); I.clones = [Tm(0, back, 0)@Rm('Z', rz[1])@Tm(gap/2, 0, 0)@Matrix.Scale(-1, 4, (1, 0, 0))@m0.inverted()]
@item
def hiking_boots():
    I = Item('hiking_boots', '泥登山靴一双', 'floor/rear', '鞋带散着，泥干裂在鞋底', 1.12)
    up_ = mk('bootu'); m = up_; z, y, x = m.sep(m.pos, 2), m.sep(m.pos, 1), m.sep(m.pos, 0); n = m.noise(22, 6, .65); c = m.mix('#5b3f26', '#93693f', n); v = m.noise(700, 3); lv = z+(y*y)*.0-y*.10; pn = m.ss(m.ss(y, .045, .055)*m.ss(z, .125, .115)+m.ss(y+z*.25, -.058, -.066), .4, .6); c = m.mix(c, m.mix('#42382e', '#5a4c3d', n), pn); rb_ = m.ss(z+(y+.15)*.22, .052, .050)*m.ss(y, -.055, -.062); c = m.mix(c, '#2d2a27', rb_)
    e1 = (m.ss((m.ss(m.sep(m.pos, 1), .045, .055)*0+(y-.050).abs()), .0016, .0004)*m.ss(z, .122, .118)).max(m.ss((y+z*.25+.062).abs(), .0016, .0004)); st = e1*m.ss(m.math('PINGPONG', z+x, .002)/.002, .35, .5); c = m.mix(c, '#b39a6c', st*.8); cr = m.ss(m.noise(120, 4, .6, st=(.3, 1, .6)), .58, .66)*m.ss(y, -.075, -.055)*m.ss(y, .0, -.03); c = m.mix(c, '#3a2a1c', cr*.6); r = .82+(n-.5)*.15; h = (v-.5)*1.8e-4-cr*4e-4-e1*4e-4+pn*5e-4+rb_*8e-4; c, r = m.age(c, r, .45, .7, .4); c, r, h = mudify(m, c, r, h, .72, (.02, .10)); m.out(c, r, 0., h, .03)
    S_ = rubber('#2b2825', .85, .6, mud=1.05); P = dict(s=1., sole=.030, lug=.0065, vox=.0016, bend=-.012, w=[(-.152, .012), (-.146, .030), (-.128, .044), (-.095, .050), (-.060, .048), (-.015, .040), (.03, .036), (.075, .038), (.115, .036), (.135, .026), (.142, .010)], h=[(-.152, .030), (-.135, .050), (-.10, .060), (-.06, .072), (-.02, .094), (.02, .10), (.15, .09)], shaft=(.080, .046, .060, .165), throat=(-.058, 0, .017), lace=8, angs=(24, 72), tongue=86, collar=1)
    shoe(I, P, dict(upper=up_.mat, sole=S_, collar=leather('#3a3029', .7, 700, .5, .7, .5, crack=.4), tongue=fabric('#4a4034', .9, 1500, .5, .5), lace=fabric('#8a6a35', .85, 0, .4, .6, tex=lambda m: m.mix('#a07a35', '#4a2f1c', m.ss(m.math('SINE', m.sep(m.uv, 1)*900.+m.sep(m.uv, 0)*6.28), .3, .5))), eyelet=metal('#8f8878', .4, rust=.6)), dict(upper=660, sole=420, collar=140, tongue=70, lace=360, eyelet=140)); pair(I, .135, .045, (6, -13)); return I
@item
def kid_shoes():
    I = Item('kid_shoes', '儿童小鞋一双', 'rear/floor', '魔术贴粘满毛絮，鞋头磨白', 1.2)
    m = mk('kidu'); x, y, z = [m.sep(m.pos, i) for i in range(3)]; n = m.noise(40, 5); c = m.mix('#23608a', '#3a83ad', n); tc = m.ss(y+(z-.02)*.35, -.049, -.0505); c = m.mix(c, m.mix('#c9c2b2', '#ddd6c6', n), tc); hl = m.ss(y-z*.2, .038, .0395); c = m.mix(c, '#d1a02c', hl); sm1 = (m.ss((y+(z-.02)*.35+.0497).abs(), .0011, .0004)).max(m.ss((y-z*.2-.0388).abs(), .0011, .0004)); wr = m.ss(m.noise(150, 6, .7)+m.ss(y, -.055, -.075)*.14, .56, .74)*tc; c = m.mix(c, '#8d8372', wr*.6); gm = m.ss(m.noise(60, 6, .7), .48, .72); c = m.mix(c, '#6d5e48', gm*.45); st_ = m.ss(m.vor(38, 'F1'), .20, .17)*(1-tc)*(1-hl); c = m.mix(c, '#d9c36a', st_*.0); c, r = m.age(c, .62, .35, .7, .5); h = (m.noise(900, 2)-.5)*8e-5-sm1*3e-4; c, r, h = mudify(m, c, r, h, .42, (.0, .05)); m.out(c, r, 0., h, .02)
    P = dict(s=.53, sole=.013, lug=.004, vox=.0010, bend=-.010, w=[(-.150, .016), (-.142, .036), (-.122, .048), (-.09, .053), (-.05, .050), (0, .044), (.05, .040), (.09, .040), (.12, .036), (.135, .026), (.142, .010)], h=[(-.150, .036), (-.13, .052), (-.09, .062), (-.05, .075), (-.02, .088), (.15, .09)], shaft=(.062, .047, .072, .115), throat=(-.05, 0, .017), collar=1)
    U_ = shoe(I, P, dict(upper=m.mat, sole=plastic('#cfc6b3', .7, .4, .8, .6, .5, tex=lambda q: q.mix(q.mix('#b7ad99', '#d3cab8', q.noise(50, 5)), '#b04a2c', q.ss((q.sep(q.pos, 2)-.0095).abs(), .0012, .0009))), collar=fabric('#d1a02c', .9, 1800, .4, .6)), dict(upper=560, sole=330, collar=130)); sts = []
    for a in (30, 52):
        A_ = math.radians(a); an = np.linspace(-1.25, 1.25, 26); c0 = A(0, .028, .020); D = [nrm(A(math.sin(t), -math.cos(t)*math.cos(A_), math.cos(t)*math.sin(A_)+.0)) for t in an]; H, N_ = rays(U_, [c0+d*.12 for d in D], [-d for d in D]); H = H+np.array(D)*.0014; sts.append(sweep(H, rsec(.0145, .0022, .0009, 2), up=None if 0 else tuple(np.mean(D, 0)), sc=np.column_stack([np.interp(an, [-1.25, -1.1, 1.25], [.8, 1, 1]), np.ones(26)])))
    I.add(join(sts).fix(), fabric('#d8d0be', .9, 1600, .4, .6, col2=shade('#c5bba5')), 230, ext=.0018); pair(I, .078, -.022, (-9, 24)); return I

@item
def trail_map():
    I = Item('trail_map', '摊开的徒步地图', 'rear/dash', '折痕磨穿、圈了露营点', 1.02)
    W_, H_, nx, ny = .50, .34, 6, 2; N, M = 72, 48; u, v = np.meshgrid(np.linspace(0, 1, N+1), np.linspace(0, 1, M+1), indexing='ij'); pw = W_/nx; hz = np.array([.004, .020, .003, .026, .005, .017, .003]); k = u*nx; i = np.clip(k.astype(int), 0, nx-1); f = k-i; X_ = np.concatenate([[0], np.cumsum(np.sqrt(pw**2-np.diff(hz)**2))]); x = X_[i]+f*np.diff(X_)[i]; z = hz[i]*(1-f)+hz[i+1]*f; e = np.abs(v-.5)*2; z = z*(1-.45*e)+.012*(1-e)*np.where(1, 1, 1); y = (v-.5)*H_*.985; q = np.column_stack([(u*W_).ravel(), (v*H_).ravel()])
    P_ = np.stack([x-X_[-1]/2, y, z+(np.abs(creases(q, 30, .006, .05, 3))+np.abs(vnoise(np.column_stack([q, 0*q[:, 0]]), 9, 2))*.004).reshape(u.shape)], -1); cr = np.maximum(0, (1-u)*.9+(1-v)*.55-1.18); P_[..., 2] += cr*.16; P_[..., 0] += cr*.10; g = surf(lambda a, b: (P_[..., 0], P_[..., 1], P_[..., 2]), N, M); g.fix()
    def fold(m, f): u, v = m.sep(m.uv, 0), m.sep(m.uv, 1); d = (m.math('PINGPONG', u, 1/12)-0.)*W_; d2 = m.math('PINGPONG', u*6., .5)/6*W_; l = m.ss(d2, .0024, .0004).max(m.ss((v-.5).abs()*H_, .0024, .0004))*m.ss(m.noise(70, 5, .7), .35, .55); c = m.mix(f, '#d8d2c0', l*.75); hole = m.ss(m.math('SQRT', d2*d2+(v-.5)*(v-.5)*H_*H_)+(m.noise(300, 3)-.5)*.004, .0036, .0028); return m.mix(c, '#4a4238', hole*.8)
    I.add(g, paper('map', backimg=None, back='#c9c7b2', r=.6, yel=.5, stain=.5, tex=fold, dust=.25, spot=.5), 620, thick=.0004, ext=.0024, ang=60); return I

@item
def lunchbox():
    I = Item('lunchbox', '保温饭盒', 'rear/trunk', '卡扣掀开一边，汤汁干在外壁', 1.08)
    R_ = .066; b = lathe(fil([(0, .002), (R_-.010, .002), (R_-.006, 0, .002), (R_, .004, .004), (R_, .016, .001), (R_-.0012, .017), (R_-.0012, .118), (R_, .119), (R_, .126, .001), (R_-.003, .128)], 6), 144, .003); dent(b, (R_*.7, -R_*.7, .06), .03, .005, (-.7, .7, 0)); dent(b, (-R_*.9, -R_*.3, .085), .02, .003, (1, .3, 0))
    def tx(m, c):
        z = m.sep(m.pos, 2); u = m.vec((m.sep(m.uv, 0)-.70)*7.2+.5, (z-.034)/.0575, 0.); c = m.mix(c, m.img('sticker', u), m.img('sticker', u, out=1)*m.ss(m.noise(80, 5, .7), .68, .62)); d = m.noise(70, 4, .5, .6, st=(1, 1, .06)); return m.mix(c, '#5e3a1a', m.ss(d+m.ss(z, .02, .125)*.24, .68, .76)*.7)
    I.add(b, metal('#a8a59e', .32, (1, 1, .015), .3, tex=tx, dust=.35), 720)
    cm = plastic('#b8ab8b', .42, .5, .8, .5, .8, wear=.5); ld = lathe(fil([(R_-.003, .1275), (R_+.0025, .128, .001), (R_+.0035, .134, .002), (R_+.0025, .147, .004), (R_-.010, .153, .004), (R_-.014, .1515, .001), (0, .1515)], 6), 144, .003); I.add(ld.fix(), cm, 480); I.add(lathe(fil([(.0, .1512), (.012, .1512), (.0125, .1555, .0015), (0, .1565)], 4), 32).fix(), rubber('#7a3a2c', .6), 60)
    cl = []
    for s, op in ((-1, 0), (1, 1)):
        P = [(s*(R_+.0055), 0, .100), (s*(R_+.0065), 0, .118), (s*(R_+.0068), 0, .138), (s*(R_+.0015), 0, .1485)] if not op else [(s*(R_+.004), 0, .101), (s*(R_+.014), 0, .108), (s*(R_+.032), 0, .110), (s*(R_+.046), 0, .103)]; cl.append(sweep(spline(P, 20), rsec(.0045, .034, .0018), up=(0, 1, 0))); cl.append(rbox((.007, .040, .018), .002, 2).move(s*(R_+.0022), 0, .098))
    I.add(join(cl).fix(), cm, 320, ext=.0014); a = np.linspace(0, np.pi, 50); hp = np.stack([(R_+.0105)*np.cos(a), -.006-(R_+.008)*np.sin(a), .0985-.040*np.sin(a)**.9], 1); I.add(join(sweep(hp, rsec(.0055, .0130, .0024), up=(0, .4, 1)), *[ico(.0072, 3).scale(.5, 1, 1).move(s*(R_+.008), -.010, .0985) for s in (-1, 1)]).fix(), plastic('#5b3a2a', .5, .4), 360, ext=.0016); return I

# --------------------------------------------------------------- Poly Haven CC0 模型
def ph(name, pick=None, diff='diff', nor='nor_gl', rough='rough', mud=0., tris=1500, tint=None, extra=None, met=None, scale=1., dust=.3, sat=1.):
    d = f"{W['ph']}/{name}"; 
    with bpy.data.libraries.load(f'{d}/{name}.blend') as (a, b): b.objects = a.objects
    ob = [o for o in b.objects if o and o.type == 'MESH' and (pick is None or pick(o.name))]; gs = []
    for o in ob: bpy.context.scene.collection.objects.link(o) if o.name not in bpy.context.scene.collection.objects else 0
    bpy.context.view_layer.update()
    for o in ob: g = from_mesh(o.data, o.data.uv_layers.active.name); g.rest = g.v.copy(); g.tag = np.zeros(len(g.v)); gs.append(g.mat(o.matrix_world).scale(scale).fix())
    print('   ph', name, [(o.name, len(o.data.polygons), np.round(g.hi-g.lo, 3).tolist()) for o, g in zip(ob, gs)]); [bpy.data.objects.remove(o) for o in b.objects if o]
    m = mk(name); t = lambda k: next(f'{d}/textures/{f}' for f in sorted(os.listdir(d+'/textures')) if k in f and not f.startswith('._')); c = m.img(t(diff), ext='REPEAT'); r = m.sep(m.img(t(rough), nc=True, ext='REPEAT'), 0); mt = m.sep(m.img(t(met), nc=True, ext='REPEAT'), 0) if met else 0.; nn = m.node('ShaderNodeNormalMap', {'uv_map': 'src'}, Color=m.img(t(nor), nc=True, ext='REPEAT'))
    if tint: c = m.mul(c, tint)
    if extra: c, r = extra(m, c, r)
    q = m.age(c, r, dust, .5, .25, mt=mt if met else None); c, r = q[:2]; h = None
    if mud: c, r, h = mudify(m, c, r, m.noise(400, 2)*0, mud, (.02, .22)); mt = mt*0 if met else 0.
    return gs, m.out(c, r, q[2] if met else 0., h, .03, nmap=nn)
@item
def branch():
    I = Item('branch', '捡来的树枝', 'floor/trunk', '狗叼上车的（Poly Haven CC0 模型改制）', .85); gs, mt = ph('dry_branches_medium_01', tint='#e2cdb0', dust=.15); g = max(gs, key=lambda g: max(np.ptp(g.v, axis=0))); L = max(np.ptp(g.v, axis=0)); g.scale(.46/L).fix(); g.mat(settle(g)); I.add(g, mt, 900, ext=.006); return I
@item
def gas_tank():
    I = Item('gas_tank', '便携煤气罐', 'trunk', '露营用小罐，漆面起皮（Poly Haven CC0 模型改制，字样抹除）', 1.02); gs, mt = ph('small_lpg_tank', met='metal', dust=.4); g = join(gs); k = .335/np.ptp(g.v[:, 2]); I.add(g.scale(k).fix(), mt, 1900, ext=.006); return I
@item
def football():
    I = Item('football', '泥足球', 'trunk', 'Poly Haven CC0 模型改制，踢旧沾泥', .95); gs, mt = ph('dirty_football', pick=lambda n: n.endswith('LOD0'), mud=.45, extra=lambda m, c, r: (m.mul(m.mix('#40362a', '#cdc6b7', m.ss(m.sep(c, 0), .07, .42)), m.mix('#a8987c', '#ffffff', m.noise(24, 6, .7))), r)); g = join(gs); k = .216/np.ptp(g.v[:, 0]); g.scale(k); g.move(*(-(g.lo+g.hi)/2)).fix(); I.add(g, mt, 1280, low=ico(np.median(np.linalg.norm(g.v, axis=1)), 4), ext=.006); return I
@item
def rubber_boots():
    I = Item('rubber_boots', '泥水靴', 'trunk', 'Poly Haven CC0 模型改制，靴筒糊泥', 1.0); gs, mt = ph('rubber_boots', diff='dirty_diff', nor='dirty_nor', rough='dirty_rough', pick=lambda n: 'dirty_l_LOD0' in n, mud=.55); g = join(gs); g.move(-(g.lo[0]+g.hi[0])/2, 0, 0); g.rest = g.v.copy(); I.add(g, mt, 1050, ext=.005); pair(I, .118, .035, (5, -9)); return I

@item
def chair_bag():
    I = Item('chair_bag', '折叠椅收纳袋', 'trunk', '抽绳没系，露出椅腿胶脚', 1.08)
    L = .80
    def f(u, v): x = (u-.5)*L; a = v*2*np.pi; e = np.interp(u, [0, .012, .03, .9, .96, 1], [.55, .88, 1, 1, .90, .82]); r = .066*e*(1+.13*np.cos(a*4+.6+u*1.5)*np.interp(u, [0, .2, 1], [.3, .8, 1.2])); return x, r*np.cos(a)*1.12, r*np.sin(a)*.95
    b = surf(f, 170, 90, cv=True); outward(b, None, (0, 1, 1)); n = nrm(b.v*A(0, 1, 1)); x = b.v[:, 0]; a = np.arctan2(b.v[:, 2], b.v[:, 1]); b.v -= n*(np.maximum(0, np.cos(x*85+np.sin(a*2+x*9)*2.2+vnoise(b.v, 9)*4))**3*.0050*(.35+sm(np.abs(x), .15, .38))+np.maximum(0, vnoise(b.v, 14, 4))*.010)[:, None]; b.v[:, 2] = np.where(b.v[:, 2] < -.050, -.050+(b.v[:, 2]+.050)*.15, b.v[:, 2]); b.fix()
    def tx(m): z = m.sep(m.pos, 2); g = m.img('chairbag', m.vec((m.sep(m.pos, 0)+.04)/.40+.5, (m.sep(m.pos, 1)+.012)/.117+.5, 0.), nc=True)*m.ss(z, 0, .01); c = m.mix(m.mix('#3f4a33', '#5c6848', m.noise(10, 5)), '#c8bfa3', g*m.ss(m.noise(90, 5, .7), .68, .6)); return m.mix(c, '#2a2c26', m.ss(m.sep(m.pos, 0), L/2-.052, L/2-.050))
    I.add(b, fabric('#4c573b', .9, 1500, .4, .5, tex=tx, h0=2e-4), 860, ext=.005)
    I.add(surf(lambda u, v: (-L/2+.006+0*u, v*.045*np.cos(u*2*np.pi), v*.038*np.sin(u*2*np.pi)), 32, 3, cu=True, flip=True).fix(), fabric('#4c573b', .9, 1500, .4), 40, ext=.006); I.add(surf(lambda u, v: (L/2-.012+0*u, v*.062*np.cos(u*2*np.pi), v*.052*np.sin(u*2*np.pi)), 32, 3, cu=True).fix(), fabric('#1c1c18', .95, 0, 0, 0), 40, ext=.004)
    tb, ft = [], []
    for y, z, l, a1 in ((-.026, .018, .055, 3), (.024, .024, .075, -2), (.030, -.018, .045, 4), (-.018, -.022, .064, -3)): d = nrm(A(1, math.tan(math.radians(a1)), .02)); p0 = A(L/2-.05, y, z); p1 = p0+d*(l+.05); tb.append(sweep(np.array([p0, p1]), .0080, m=18)); ft.append(lathe(fil([(.0086, -.020), (.0108, -.0195, .001), (.0108, .008, .003), (0, .0095)], 4), 24).rot('Y', 90).move(*p1))
    I.add(join(tb).fix(), metal('#4a4a48', .45, tarn=.2, rust=.5), 150, ext=.0015); I.add(join(ft).fix(), rubber('#242321', .8, .5, mud=.3), 260, ext=.0014)
    st = spline([(-.30, .062, .010), (-.22, .100, -.030), (-.08, .155, -.0575), (.06, .150, -.0575), (.18, .105, -.040), (.27, .064, .010)], 60); I.add(sweep(st, rsec(.030, .0028, .001, 2), up=(0, -.25, 1)).fix(), fabric('#26271f', .9, 0, .4, h0=4e-4), 240, ext=.002); cd = spline([(L/2-.035, -.060, .02), (L/2-.02, -.085, -.030), (L/2+.030, -.110, -.0585), (L/2+.050, -.075, -.0585), (L/2+.010, -.068, -.050), (L/2-.030, -.058, .0)], 50); I.add(sweep(cd, .0020, m=7).fix(), fabric('#8a8168', .85, 0, .3), 190, ext=.001); I.add(rbox((.022, .016, .012), .004, 3).move(L/2+.040, -.108, -.054).fix(), plastic('#b5522a', .45), 60); return I

@item
def shovel():
    I = Item('shovel', '工兵铲', 'trunk', '铲头卷刃带泥，漆面磨掉', 1.02)
    ol = np.array(fil([(-.055, 0), (.055, 0), (.074, .010, .008), (.077, .105, .05), (.052, .160, .04), (0, .200, .012), (-.052, .160, .04), (-.077, .105, .05), (-.074, .010, .008), (-.055, 0)], 8)[:-1])
    def bl(u, v):
        y = v*.200; pl = np.vstack([ol[ol[:, 0] >= -1e-9]]); pl = pl[np.argsort(pl[:, 1])]; w = np.interp(y, pl[:, 1], pl[:, 0]); s = 2*u-1; x = s*w; z = -.018*(1-(s*np.minimum(1, w/.07))**2)*sm(y, .19, .06)-.016*(y/.2)**2+.010*np.exp(-(x/.011)**2)*sm(y, .13, .02); return x, y, z
    b = surf(bl, 70, 80); q = b.v; tt = (q[:, 0] > 0)*np.isclose(b.uv[:0].sum()+np.repeat(np.linspace(0, 1, 71), 81), 1.); b.v[:, 0] -= tt*(np.mod(q[:, 1], .010) < .005)*.0042*(q[:, 1] > .04)*(q[:, 1] < .13); b.v[:, 2] += vnoise(q, 30, 4)*.002; b.fix()
    def pt(m, c): y, x = m.sep(m.pos, 1), m.sep(m.pos, 0); n = m.noise(90, 6, .7); w = m.ss(n*.7+m.ss(y, .05, .20)*.42, .56, .68); return m.mix(m.mix('#343a2a', '#4d5540', m.noise(30, 5)), c, w)
    mt = lambda **k: metal('#8b8780', .42, tarn=.3, rust=.7, dust=.4, **k); m = mk('blade'); y, x = m.sep(m.pos, 1), m.sep(m.pos, 0); n = m.noise(90, 6, .7); w = m.ss(n*.7+m.ss(y, .05, .20)*.40, .56, .68).max(m.scratches(30, .06, n=3)*.9); c = m.mix(m.mix('#343a2a', '#4d5540', m.noise(30, 5)), m.mix('#8f8b84', '#a8a49c', n), w); rs = m.ss(m.noise(60, 6, .7)+m.ss((w-.5).abs(), .5, 0)*.12, .58, .68); c = m.mix(c, m.mix('#70391a', '#452414', m.noise(250, 3)), rs*.85); r = .58-w*.2+rs*.3; mt_ = w*(1-rs); c, r, mt_ = m.age(c, r, .3, .7, .3, mt=mt_); md = m.ss(m.noise(26, 6, .65, .5)+m.ss(y, .08, .2)*.12, .55, .62); c = m.mix(c, m.mix('#5f4a31', '#8b7152', m.noise(150, 5)), md*.92); r = m.lerp(r, .95, md); I.add(b, m.out(c, r, mt_*(1-md), md*(.0009+(m.noise(240, 4)-.5)*9e-4)-w*6e-5, .04), 420, thick=.0022, ext=.003, ang=55)
    I.add(join(lathe(fil([(0, -.012), (.017, -.012, .002), (.017, .012, .002), (0, .012)], 3), 28).rot('Y', 90).move(0, -.012, .006), sweep(np.array([(0, .055, -.004), (0, .01, .006), (0, -.030, .008)]), rsec(.028, .016, .006), up=(1, 0, 0) if 0 else (0, 0, 1), sc=np.array([.5, 1, .95])[:, None]), lathe(fil([(0, 0), (.0155, 0, .001), (.0170, .006, .001), (.0170, .026, .001), (.0150, .030), (0, .030)], 3), 32).rot('X', 90).move(0, -.028, .008)).fix(), mt(tex=pt), 420)
    I.add(join(sweep(np.array([(0, -.050, .008), (0, -.215, .008)]), .0125, m=28), sweep(np.array([(0, -.212, .008), (0, -.355, .008)]), .0105, m=28), lathe(fil([(.0108, 0), (.0150, 0, .001), (.0150, .018, .001), (.0108, .020)], 3), 32).rot('X', 90).move(0, -.206, .008)).fix(), metal('#4a5040', .5, tarn=.2, rust=.5, tex=pt), 300)
    D_ = spline([(-.0, -.350, .008), (-.022, -.366, .008), (-.050, -.392, .008), (-.054, -.420, .008), (0, -.426, .008), (.054, -.420, .008), (.050, -.392, .008), (.022, -.366, .008), (0, -.350, .008)], 70); I.add(join(sweep(D_, rsec(.017, .022, .007, 4), up=(0, 0, 1)), sweep(np.array([(0, -.338, .008), (0, -.368, .008)]), .0145, m=24)).fix(), plastic('#23221f', .55, .5, .7, .3, .8, grain=700, wear=1.), 440)
    I.settle((0, 0, -1)); I.xf(Rm('Z', 90)); return I

@item
def tow_rope():
    I = Item('tow_rope', '拖车绳', 'trunk', '橙色尼龙绳盘成一捆，两端铁钩', 1.05)
    pts = []; rg = np.random.default_rng(2)
    for k in range(4*8): a = k/8*2*np.pi; lay = k/8; rx, ry = .150+rg.normal()*.006-.012*(k//8 % 2), .092+rg.normal()*.005-.010*(k//8 % 2); pts.append((rx*math.cos(a), ry*math.sin(a), .0095+.0165*(lay // 1)*.72+.003*math.sin(a*2)))
    pts = [(.235, -.120, .0095), (.190, -.060, .0095)]+pts[1:]+[(.150, .020, .052), (.070, .080, .060), (.020, .060, .066), (.012, .000, .068), (.010, -.070, .066), (.006, -.112, .036), (.004, -.100, .010), (-.03, -.13, .0095), (-.12, -.150, .0095), (-.20, -.120, .0095)]
    P = spline(pts, 620); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); hi = sweep(P, rope_sec(3, .0088, 18), twist=L*78); lo_ = sweep(P[::5], rsec(.0165, .0165, .00825, 1), m=8) if 0 else sweep(P[np.unique(np.linspace(0, 619, 124).astype(int))], .0086, m=6)
    def tx(m): t = m.math('SINE', (m.sep(m.uv, 0)*6.283*3-m.sep(m.uv, 1)*0.)); f = m.math('SINE', m.sep(m.uv, 1)*2600.+m.sep(m.uv, 0)*40.); c = m.mix('#9c3f12', '#d06a24', m.noise(30, 5)); c = m.mul(c, m.mix('#8a8a8a', '#ffffff', f*.5+.5), .6); return m.mix(c, '#2b2b2a', m.ss(m.sep(m.uv, 0), .30, .27)*.85)
    I.add(hi, fabric('#c05a1e', .85, 0, .3, .7, tex=tx, h0=2.5e-4), 1800, low=lo_, ext=.0035, ang=180)
    hk = []
    for p, q in ((P[0], P[4]), (P[-1], P[-5])):
        d = nrm(p-q); a = math.degrees(math.atan2(d[1], d[0])); h = join(sweep(spline([(.0, .0, 0), (.022, .012, 0), (.046, .018, 0), (.072, .010, 0), (.082, -.012, 0), (.070, -.032, 0), (.048, -.034, 0), (.040, -.022, 0)], 50), .0068, m=14, sc=np.interp(np.linspace(0, 1, 50), [0, .3, .7, .95, 1], [.9, 1.1, 1.25, .8, .5])[:, None]), sweep(ringpath(.013, .013, 24), .0055, True, m=12).move(-.004, 0, 0), sweep(np.array([(.034, -.026, 0), (.052, .012, 0)]), rsec(.010, .0022, .0008), up=(0, 0, 1))); h.rot('Z', a).move(p[0]+d[0]*.012, p[1]+d[1]*.012, .0078); hk.append(h)
    I.add(join(hk).fix(), metal('#9a968c', .4, tarn=.4, rust=.9, dust=.3), 620, ext=.0018); I.add(join([sweep(P[a:b:3], .0104, m=16) for a, b in ((4, 22), (598, 616))]).fix(), fabric('#262522', .9, 0, .3, .3, h0=4e-4), 130, ext=.0016); return I

@item
def blanket():
    I = Item('blanket', '旧毛毯团', 'trunk/rear', '格子毛毯团成一堆，沾满狗毛', 1.02)
    n, m_ = 60, 46; S = (1.05, .80); U, V = np.meshgrid(np.linspace(-.5, .5, n), np.linspace(-.5, .5, m_), indexing='ij'); X = np.stack([U*S[0], V*S[1], 0*U], -1); k = X.reshape(-1, 3); X[..., 2] = .06+(vnoise(k, 3.4, 3, 2)*.10).reshape(n, m_)+.05*np.hypot(U, V)
    def ext(X, t):
        r = np.hypot(X[..., 0]/1.25, X[..., 1]); a = np.arctan2(X[..., 1], X[..., 0]); lim = lerp(.60, .215, min(1, t*1.35)**.8)*(1+.12*np.sin(a*3+.6)+.05*np.sin(a*5)); c = np.minimum(1, lim/np.maximum(r, 1e-6)); X[..., 0] *= c; X[..., 1] *= c; z = X[..., 2]; X[..., 2] = np.maximum(np.where(z > .13, .13+(z-.13)*.6, z), .008)
    f = W['tmp']+'/sim/blanket3.npy'
    if os.path.exists(f): X = np.load(f)
    else: X = pbd(X, (S[0]/(n-1), S[1]/(m_-1)), ext, 200, 8, bend=.5, bend2=.10, sep=.020, grav=.0009, damp=.7); np.save(f, X)
    g = grid_g(X, 2); g = smooth(g, 6); g.v[:, 2] = np.maximum(g.v[:, 2], .0045); g.fix(); g.rest = np.column_stack([np.zeros((len(g.v), 3))]); uvv = np.zeros((len(g.v), 2)); uvv[g.idx] = g.uv; g.rest[:, 0] = uvv[:, 0]*S[0]; g.rest[:, 1] = uvv[:, 1]*S[1]
    def tx(m):
        x, y = m.sep(m.pos, 0), m.sep(m.pos, 1); b = lambda q, a, w: m.ss((m.math('FRACT', q/.21)-a).abs(), w+.012, w-.012); sx = b(x, .30, .20); sy = b(y, .30, .20); c = m.mix('#8a2a22', '#3a1614', sx*.5+sy*.5); l = b(x, .74, .025).max(b(y, .74, .025)); c = m.mix(c, '#c9b487', l*.75); l2 = b(x, .86, .015).max(b(y, .86, .015)); c = m.mix(c, '#27402f', l2*.8); e = x.min(S[0]-x).min(y).min(S[1]-y); return m.mix(c, '#2a1a16', m.ss(e, .014, .011))
    def hair(m, c, h): s = m.scratches(24, .10, n=3); return m.mix(c, '#b8a586', s*.75), h+s*2e-4
    I.add(g, fabric('#8a2a22', .97, 0, .3, .6, tex=tx, fuzz=1.6e-3, h0=4e-4, extra=hair, aod=.05), 1250, thick=.0075, ext=.012, ang=180); return I
