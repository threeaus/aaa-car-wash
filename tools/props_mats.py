"""道具程序材质集（写实旧化）。颜色为 sRGB hex，内部转线性。"""
from props_lib import *
_n = [0]
def shade(c, k=1., sat=1.):
    c = srgb(c) if isinstance(c, str) else c; l = sum(c)/3; return tuple(min(1, max(0, (l+(x-l)*sat)*k)) for x in c)
def mk(name): _n[0] += 1; return Mat(f'{name}{_n[0]}')
def plastic(col, r=.42, dust=.45, cav=.75, stain=.2, scr=.5, grain=0., aod=.02, tex=None, mt=0, wear=.5, name='pl', dustc='#a2957f', cd=.01, fin=None):
    m = mk(name); n = m.noise(45, 5); c = m.mix(shade(col, .86), shade(col, 1.12), n) if tex is None else tex(m)
    s = m.scratches(70, .03)*scr; e = m.edge()*wear; c = m.mix(c, shade(col, 1.9, .7) if tex is None else '#c9c0b0', (s*.5).max(e*.6)); rr = r+(m.noise(120, 4)-.5)*.22+s*.25+e*.15
    c, rr = m.age(c, rr, dust, cav, stain, cd=cd, dustc=dustc); h = s*-2e-5
    if grain: h = h+(m.noise(grain, 2)-.5)*5e-5
    return m.out(c, rr, mt, h, aod)
def metal(col='#b9b6b0', r=.28, brush=None, tarn=.4, tarnc='#5d4a35', dust=.35, cav=.8, scr=.6, aod=.02, tex=None, stain=.2, cd=.008, rust=0.):
    """brush: (sx,sy,sz) 拉丝拉伸倍率（小=沿该轴延伸）"""
    m = mk('mt'); c = m.mix(shade(col, .9), shade(col, 1.05), m.noise(35, 4)); rr = r+(m.noise(70, 5, .65)-.5)*.35; h = None; mt = 1.
    if brush: b = m.noise(900, 2, .6, st=brush); rr = rr+(b-.5)*.3; c = m.mul(c, m.mix('#d8d8d8', '#ffffff', b)); h = (b-.5)*1.2e-5
    if tex: c = tex(m, c)
    s = m.scratches(90, .025)*scr; rr = rr+s*.3; h = s*-1.5e-5 if h is None else h-s*1.5e-5; t = m.ss(m.noise(28, 6, .7, .5), .5, .72)*tarn; c = m.mix(c, tarnc, t*.75); rr = rr+t*.35; mt = 1-t*.45
    if rust: q = m.ss(m.noise(55, 7, .7, .3)+(1-m.ao(.006))*.35, .56, .66)*rust; c = m.mix(c, m.mix('#6b3315', '#3d2013', m.noise(300, 3)), q); rr = m.lerp(rr, .9, q); mt = mt*(1-q); h = h+q*(m.noise(500, 3))*1.2e-4
    c, rr, mt = m.age(c, rr, dust, cav, stain, cd=cd, mt=mt); return m.out(c, rr, mt, h, aod)
def leather(col, r=.5, peb=750, dust=.35, wear=.7, stain=.4, h0=1.2e-4, tex=None, stitch=None, aod=.03, crack=.5, wc=None):
    m = mk('le'); v = m.vor(peb, 'SMOOTH_F1'); n = m.noise(22, 7, .68); c = m.mix(shade(col, .70), shade(col, 1.15), n); c = m.mul(c, m.mix('#ffffff', '#8b7f74', m.ss(v, .25, .75)), .7)
    if tex: c = tex(m, c)
    e = m.edge(.004, .008, .22); w = (e*m.ss(m.noise(90, 5, .7), .32, .6)*wear).max(m.ss(n, .62, .78)*wear*.35); c = m.mix(c, wc or shade(col, 2.3, .72), w*.75); rr = r+(m.noise(60, 4)-.5)*.2+w*.18-m.ss(n, .45, .3)*.1
    ck = m.ss(m.vor(70, 'DISTANCE_TO_EDGE', v=m.map(m.pos, (1, 2.4, 1))), .035, 0)*m.ss(m.noise(14, 3), .5, .65)*crack; c = m.mix(c, shade(col, .3), ck*.7)
    h = m.ss(v, .2, .8)*-h0+(m.noise(140, 3)-.5)*1.5e-4-ck*2.5e-4
    if stitch: q = stitch(m); c = m.mix(c, q[1], q[0]); h = h+q[2]
    c, rr = m.age(c, rr, dust, .75, stain, cd=.015); return m.out(c, rr, 0., h, aod)
def dash_stitch(m, d, l, pitch=.0045, w=.0011, col='#b9a988', off=.006):
    """d: 到边距离(米) 的 X，l: 沿边长度(米)。返回 (mask, color, height)"""
    ln_ = m.ss((d-off).abs(), w, w*.45); f = m.math('PINGPONG', l, pitch*.5)/(pitch*.5); st = ln_*m.ss(f, .16, .4); gr = m.ss((d-off).abs(), w*2.6, w*.4); return st, col, st*3.5e-4-gr*3.5e-4
def fabric(col, r=.92, weave=1600, dust=.5, stain=.5, tex=None, fuzz=0., aod=.04, cav=.5, h0=1.5e-4, col2=None, extra=None, sc=1., dustc='#a2957f', dirt='#3a2e22'):
    m = mk('fa'); n = m.noise(30*sc, 7, .7); c = m.mix(shade(col, .84), shade(col, 1.08) if col2 is None else col2, n)
    if tex: c = m.mul(tex(m), m.mix('#c4c0ba', '#ffffff', n))
    w = m.math('MULTIPLY', m.math('SINE', m.sep(m.pos, 0)*weave+m.sep(m.pos, 1)*weave*.35), m.math('SINE', m.sep(m.pos, 1)*weave+m.sep(m.pos, 2)*weave)) if weave else m.noise(700, 3)-.5
    c = m.mul(c, m.mix('#a8a8a8', '#ffffff', w*.5+.5), .55); h = w*h0*.5+(m.noise(450, 3)-.5)*h0
    if fuzz: f = m.noise(320, 4, .7, 1.5); c = m.mul(c, m.mix('#8a8a8a', '#ffffff', m.ss(f, .3, .65)), .8); h = h+(f-.5)*fuzz
    if extra: c, h = extra(m, c, h)
    c, rr = m.age(c, r, dust, cav, stain, cd=.02, dustc=dustc, dirt=dirt); return m.out(c, rr, 0., h, aod)
def paper(img=None, col='#e6e0d0', back=None, backimg=None, r=.75, yel=.5, stain=.5, dust=.3, fib=6e-5, tex=None, aod=.03, stc='#7a5a34', cav=.4, uv=None, crease=0., spot=0.):
    """正面 tag<50 用 img(uv)，背面用 back"""
    m = mk('pa'); u = uv(m) if uv else m.uv; f = m.img(img, u) if img else m.mix(shade(col, .94), shade(col, 1.03), m.noise(60, 4))
    if tex: f = tex(m, f)
    b = m.img(backimg, u) if backimg else m.mix(shade(back or col, .92), shade(back or col, 1.02), m.noise(50, 4)); c = m.mix(f, b, m.ss(m.attr('tag'), 40, 60))
    ux, uy = m.sep(m.uv, 0), m.sep(m.uv, 1); ed = ux.min(1-ux).min(uy).min(1-uy); n = m.noise(25, 5, .6); c = m.mul(c, '#d9c08c', (m.ss(ed+(n-.5)*.1, .09, 0)*.8+m.ss(n, .5, .7)*.5)*yel)
    g = 1-m.ao(.006); c = m.mul(c, '#a08c6c', m.ss(g, .15, .7)*.6); h = (m.noise(900, 3)-.5)*fib
    if crease: k = m.ss(m.vor(crease, 'DISTANCE_TO_EDGE', v=m.map(m.pos, (1, 1, .3))), .03, 0)*m.ss(m.noise(20, 3), .4, .6); c = m.mul(c, '#b5a586', k*.7); h = h+k*1.4e-4
    if spot: q = m.ss(m.noise(30, 3, .45, .3), .62, .65); c = m.mul(c, '#b98d55', q*spot); rr = r-q*.35*spot
    else: rr = r+(m.noise(80, 3)-.5)*.1
    c, rr = m.age(c, rr, dust, cav, stain, cd=.012, stc=stc, dirt='#54432f'); return m.out(c, rr, 0., h, aod)
def board(img=None, col='#a9875c', back='#a48457', r=.7, gloss=None, uv=None, dust=.45, stain=.45, scuff=.7, aod=.05, corr=0., tex=None):
    """纸箱/彩盒：棱边露白、污渍、瓦楞"""
    m = mk('bo'); f = m.img(img, uv(m) if uv else m.uv) if img else m.mix(shade(col, .88), shade(col, 1.08), m.noise(30, 5))
    if tex: f = tex(m, f)
    b = m.mix(shade(back, .85), shade(back, 1.08), m.noise(35, 5)); k = m.ss(m.attr('tag'), 40, 60); c = m.mix(f, b, k)
    e = m.edge(.0018, .015, .3); s = m.scratches(45, .035)*m.ss(m.noise(12, 3), .42, .6); w = (e*m.ss(m.noise(110, 5, .7), .36, .58)).max(s*.8)*scuff; c = m.mix(c, '#c6b394', w); rr = (gloss or r)*(1-k)+r*k+w*.25+(m.noise(60, 4)-.5)*.15
    h = (m.noise(120, 4)-.5)*2.5e-4-w*6e-5
    if corr: h = h+m.math('SINE', m.sep(m.pos, 0)*corr)*6e-5
    c, rr = m.age(c, rr, dust, .7, stain, cd=.02); return m.out(c, rr, 0., h, aod)
def wood(lt, dk, axis=0, r=.5, sc=1., dust=.35, tex=None, wear=.5, stain=.3, aod=.03, cav=.8):
    m = mk('wo'); st = [1, 1, 1]; st[axis] = .06; g = m.noise(160*sc, 6, .62, .6, st=tuple(st)); st[axis] = .02; p = m.noise(900*sc, 2, .5, st=tuple(st)); c = m.mix(dk, lt, m.ss(g, .32, .68)); c = m.mul(c, '#6b4a30', m.ss(p, .60, .74)*.7)
    if tex: c = tex(m, c)
    e = m.edge()*wear; c = m.mix(c, shade(lt, 1.35), e*.6); rr = r+(g-.5)*.2+e*.15; c, rr = m.age(c, rr, dust, cav, stain); return m.out(c, rr, 0., (p-.5)*-5e-5+(g-.5)*4e-5, aod)
def rubber(col='#262422', r=.72, dust=.8, mud=0., dustc='#8d7f6a', aod=.02, h=None):
    m = mk('ru'); n = m.noise(50, 5, .65); c = m.mix(shade(col, .8), shade(col, 1.4), n); c, rr = m.age(c, r+(n-.5)*.15, dust, .6, .2, dustc=dustc); hh = (m.noise(500, 2)-.5)*5e-5
    if mud: c, rr, hh = mudify(m, c, rr, hh, mud)
    return m.out(c, rr, 0., hh, aod)
def mudify(m, c, r, h, k=.6, z=(.0, .09), col=('#6d563b', '#94795a')):
    """泥：低处与缝隙堆积，干裂结块"""
    n = m.noise(38, 7, .68, .4); lz = m.ss(m.sep(m.pos, 2), z[1], z[0]); cv = 1-m.ao(.012); f = m.ss(n*.75+lz*.34+cv*.32, .72-k*.24, .82-k*.24); mc = m.mix(col[0], col[1], m.noise(130, 5, .7)); ck = m.ss(m.vor(150, 'DISTANCE_TO_EDGE'), .06, 0)
    mc = m.mul(mc, '#8a7458', ck*.6); sp = m.ss(m.vor(240, 'F1'), .23, .15)*m.ss(m.noise(30, 3), .45, .6); f2 = f.max(sp*.9); return m.mix(c, mc, f2), m.lerp(r, .95, f2), (f2*(8e-4+(m.noise(260, 4)-.5)*7e-4)-ck*f*2e-4)+(1-f2)*h
