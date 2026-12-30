#!/usr/bin/env python3
"""轿车内饰五处收口：
1. 驾驶侧仪表台端头：皮面和木板的断口原来从封板里戳出来。断口收回去，封板往前包出 9 毫米，内侧斜着埋进仪表台。
2. 左右两个出风口陷在木板里约 2 厘米，孔边露着歪多边形，镀铬圈还缺了几截。换成中间那个完整的出风口，和木板齐平、盖过孔边。
3. 座垫前下角的皮面对折了一层，露出斜缝和小洞。折进去的那几点沿下摆重新排开；烘焙光照里原来被挡住的那几块按周围补上。
4. 皮料坐标存成 ±1.5 米的定点数，仪表台那三条皮从头量到尾超了，最后几厘米皮纹拉丝、针脚连成一条线。改成从中间往两头量。
5. 门板储物袋两头的侧片上沿往门板方向低下去，不再像立着一个尖角。
用法：python3 tools/fix_dash_seat.py <原始 int.bin> <输出 int.bin> [原始光照图目录 输出目录]（在 fix_pillar.py 之后跑）"""
import json, struct, sys, numpy as np
SRC, DST = sys.argv[1:3]
raw = open(SRC, 'rb').read(); n = struct.unpack('<I', raw[:4])[0]; h = json.loads(raw[4:4 + n]); base = 4 + n; TY = {1: np.uint16, 2: np.int16, 3: np.uint32}
DIM = dict(p=4, n=4, u=2, q=4, e=2, i=3)
class Part:
    def __init__(s, m):
        s.m = m; s.a = {}
        for k, (b, c) in m['a'].items(): t, o, l = h['buf'][b]; s.a[k] = np.frombuffer(raw, TY[t], l, base + o).reshape(-1, DIM[k]).copy()
        s.i = s.a['i'].astype(int); s.v = s.a['p'][:, :3] * m['scl'] / 65535 + np.array(m['org']); s.n = s.a['n'][:, :3] / 32767 if 'n' in s.a else None; s.v0 = s.v.copy(); s.n0 = None if s.n is None else s.n.copy(); s.link()
    def link(s):  # 按位置焊起来，分出一个个零件
        s.w = np.unique(np.round(s.v, 4), axis=0, return_inverse=True)[1].ravel(); up = np.arange(s.w.max() + 1)
        def f(a):
            while up[a] != a: up[a] = up[up[a]]; a = up[a]
            return a
        for t in s.w[s.i]:
            for o in t[1:]: up[f(o)] = f(t[0])
        s.c = np.array([f(a) for a in s.w])
    def face(s, t):
        g = np.cross(s.v[t[:, 1]] - s.v[t[:, 0]], s.v[t[:, 2]] - s.v[t[:, 0]]); a = np.linalg.norm(g, axis=1); return g / np.maximum(a, 1e-12)[:, None], a
    def smooth(s, idx, deg=50):  # 按面积重算法线，超过 deg 度的棱保留
        k = np.isin(s.w, s.w[idx]); t = s.i[k[s.i].any(1)]; f, a = s.face(t); own = {i: [] for i in idx}; at = {}
        for j, q in enumerate(t):
            for i in q:
                if i in own: own[i].append(j)
                at.setdefault(s.w[i], []).append(j)
        for i in idx:
            if not own[i]: continue
            g = (f[own[i]] * a[own[i], None]).sum(0); g /= max(np.linalg.norm(g), 1e-12); e = [j for j in set(at[s.w[i]]) if f[j] @ g > np.cos(np.radians(deg))] or own[i]
            g = (f[e] * a[e, None]).sum(0); s.n[i] = g / max(np.linalg.norm(g), 1e-12)
    def drop(s, comps):  # 删掉整件
        k = ~np.isin(s.c, comps); s.i = s.i[k[s.i].all(1)]; to = np.cumsum(k) - 1; s.i = to[s.i]
        for q in s.a:
            if q != 'i': s.a[q] = s.a[q][k]
        s.v, s.n, s.v0, s.n0, s.c, s.w = s.v[k], s.n[k], s.v0[k], s.n0[k], s.c[k], s.w[k]
    def add(s, v, nn, rows, tri):  # 接上一件；rows 是抄来的贴图坐标等
        o = len(s.v)
        for q in s.a:
            if q != 'i': s.a[q] = np.r_[s.a[q], rows[q]]
        s.v = np.r_[s.v, v]; s.n = np.r_[s.n, nn]; s.v0 = np.r_[s.v0, v + 1]; s.n0 = np.r_[s.n0, nn]; s.i = np.r_[s.i, tri + o]; s.w = np.r_[s.w, s.w.max() + 1 + np.unique(np.round(v, 4), axis=0, return_inverse=True)[1].ravel()]; s.c = np.r_[s.c, np.full(len(v), s.c.max() + 1)]; return np.arange(o, o + len(v))
    def out(s):
        k = np.abs(s.v - s.v0).max(1) > 1e-6
        if len(s.v): s.a['p'][k, :3] = np.round((s.v[k] - np.array(s.m['org'])) / s.m['scl'] * 65535)
        if s.n is not None: k = np.abs(s.n - s.n0).max(1) > 1e-6; s.a['n'][k, :3] = np.round(s.n[k] * 32767)
        s.a['i'] = s.i; s.m['nv'], s.m['ni'] = len(s.v), s.i.size
        if s.n is not None: s.m['lo'], s.m['hi'] = s.v.min(0).tolist(), s.v.max(0).tolist()
P = {m['name']: Part(m) for m in h['meshes']}
SEDAN = 'int__cabin__wood' in P and 'int__cabin__gauge' in P  # 前三条只有轿车要做；第四条三台车都查一遍
if SEDAN: A, L, W, C, K, G = (P['int__cabin__' + q] for q in ('leatherA', 'leatherB', 'wood', 'chrome', 'piano', 'piping'))

# 四、皮料坐标改成从中间量（先做，后面挪点不影响它）
def recentre(q):
    Q = q.a['q'] / 32767 * 1.5; done = []
    for c in np.unique(q.c):
        k = np.where((q.c == c) & (Q[:, 3] > .75))[0]
        if not len(k) or not (Q[k, 1] > 1.4998).any(): continue
        w, o = np.unique(q.w[k], return_index=True); v, y, x = q.v[k[o]], Q[k[o], 1].copy(), Q[k[o], 0]; bad = y > 1.4998; err = 0
        for _ in range(9):  # 一段一段往外推：皮是平铺着裁的，坐标随位置线性变化，拿紧挨着的一段定这条直线
            if not bad.any(): break
            d = np.linalg.norm(v[bad][:, None] - v[~bad][None], axis=2).min(1); go = np.where(bad)[0][d <= max(d.min() + .03, .03)]; best = None
            for rad in (.25, .18, .13, .10, .08):  # 皮面弯得厉害就只看更近的一小块
                e = np.where(~bad & (np.linalg.norm(v[:, None] - v[go][None], axis=2).min(1) < rad))[0]
                if len(e) < 6: continue
                M = lambda e: np.c_[v[e] - v[go].mean(0), x[e], np.ones(len(e))]; cf = np.linalg.lstsq(np.r_[M(e), np.eye(5)[:4] * 1e-3], np.r_[y[e], np.zeros(4)], rcond=None)[0]; z = np.abs(M(e) @ cf - y[e]).max()
                if best is None or z < best[0] * .7: best = z, M(go) @ cf
            if best[0] > .003:  # 直线定不准（皮面拐着弯）：按到相邻好点的实际距离推
                tri = q.w[q.i[np.isin(q.i, k).all(1)]]; at = {g: i for i, g in enumerate(w)}; z = {}
                for i in np.where(bad)[0]:
                    nb = {at[g] for t in tri[(tri == w[i]).any(1)] for g in t} - {i}; a = [y[b] + np.sqrt(max(((v[i] - v[b]) ** 2).sum() - (x[i] - x[b]) ** 2, 0)) for b in nb if not bad[b]]
                    if a: z[i] = np.median(a)
                go = np.array(list(z)); best = 0, np.array(list(z.values()))
            err = max(err, best[0]); y[go] = best[1]; bad[go] = False
        y = dict(zip(w, y))
        m = (min(y.values()) + max(y.values())) / 2; m = round(m / .25) * .25; q.a['q'][k, 1] = [round((y[q.w[i]] - m) / 1.5 * 32767) for i in k]; done.append((int(c), len(k), '最长 %.3f 直线误差 %.1f 毫米' % (max(y.values()), err * 1e3)))
    return done
for q in P.values():
    if 'q' in q.a and 'e' in q.a or q.m['mat'] == 'suede':
        r = recentre(q)
        if r: print('皮料坐标', q.m['name'], r)

if SEDAN:
    # 一、端头。封板是四圈各 32 点的盖子，下面依次是外圈新位置 (y, z) 和埋进仪表台那一圈 (x, y, z)
    cap = next(k for k in (np.where(L.c == c)[0] for c in np.unique(L.c)) if len(k) == 187 and L.v[k, 0].min() > .75)
    OLD = np.array([(.8665, .6475), (.863, .632), (.8565, .6203), (.8455, .6107), (.8225, .6075), (.788, .6107), (.7585, .619), (.734, .633), (.714, .6525), (.698, .678), (.6855, .7175), (.676, .773), (.679, .882), (.693, 1.0475), (.783, 1.13), (.947, 1.13), (1.039, 1.0975), (1.057, 1.032), (1.0715, .9625), (1.083, .887), (1.0885, .8125), (1.089, .737), (1.088, .685), (1.083, .655), (1.071, .633), (1.053, .619), (1.038, .614), (1.0275, .6165), (1.02, .627), (1.0145, .6458), (.976, .655), (.904, .655)])
    NEW = np.array([(.892, .5930), (.868, .5930), (.845, .5932), (.822, .5938), (.798, .5958), (.774, .6005), (.750, .6085), (.7275, .6225), (.7075, .6435), (.6915, .672), (.6795, .715), (.670, .773), (.674, .882), (.690, 1.0475), (.783, 1.13), (.947, 1.13), (1.0425, 1.0985), (1.0625, 1.032), (1.077, .9625), (1.0885, .887), (1.0945, .8125), (1.0955, .737), (1.0945, .682), (1.0885, .6455), (1.0755, .6215), (1.0575, .6055), (1.0375, .5975), (1.016, .5943), (.993, .5932), (.969, .5930), (.944, .5930), (.918, .5930)])
    FOOT = np.array([(.722, .892, .672), (.722, .868, .672), (.724, .850, .655), (.728, .830, .622), (.730, .800, .612), (.730, .776, .618), (.730, .752, .627), (.730, .731, .641), (.732, .712, .661), (.734, .698, .688), (.738, .690, .728), (.742, .682, .778), (.752, .679, .882), (.752, .693, 1.0475), (.752, .783, 1.13), (.752, .947, 1.13), (.752, 1.032, 1.094), (.745, 1.046, 1.028), (.740, 1.062, .958), (.736, 1.076, .884), (.734, 1.084, .8125), (.734, 1.086, .740), (.733, 1.083, .690), (.731, 1.072, .664), (.728, 1.058, .648), (.725, 1.044, .650), (.723, 1.030, .664), (.722, 1.014, .672), (.722, .993, .672), (.722, .969, .672), (.722, .944, .672), (.722, .918, .672)])
    d = np.roll(NEW, -1, 0) - np.roll(NEW, 1, 0); inw = np.stack([d[:, 1], -d[:, 0]], 1); inw /= np.linalg.norm(inw, axis=1, keepdims=True); inw *= np.sign(((NEW.mean(0) - NEW) * inw).sum(1))[:, None]
    j = np.linalg.norm(L.v[cap][:, None, 1:] - OLD[None], axis=2).argmin(1); x = L.v[cap, 0]
    for i, k, q in zip(cap, j, x):
        if q < .7540: L.v[i] = FOOT[k]
        else: px, off = (.7560, 0) if q < .7615 else (.7625, .0022) if q < .7642 else (.7650, .0072); L.v[i] = px, *(NEW[k] + inw[k] * off)
    L.w[cap] = L.w.max() + 1 + np.unique(np.round(L.v[cap], 4), axis=0, return_inverse=True)[1].ravel(); L.smooth(cap); t = L.i[np.isin(L.i, cap).all(1)]; f, a = L.face(t); flat = np.ptp(L.v[t][:, :, 0], axis=1) < 1e-4; assert (f[flat, 0] > .99).all(), '封板端面有翻面'
    for q in (A, L, G):  # 皮面、滚边的断口收到封板里面
        k = (q.v[:, 0] > .757) & (q.v[:, 0] < .768) & (q.v[:, 1] > .99) & (q.v[:, 2] > .58) & (q.v[:, 2] < 1.16)
        if q is L: k[cap] = False
        q.v[k, 0] = .757

    # 二、左右出风口：量出木板在孔周围的高低和倾斜，把中间那个完整的搬过来贴上
    nv = np.array([0, .16, -1.]); nv /= np.linalg.norm(nv); ux = np.array([1., 0, 0]); vv = np.cross(nv, ux); wt = W.i; wf, wa = W.face(wt); wt = wt[(wf @ nv > .6) & (wa > 1e-9)]
    loc = lambda v, c: np.stack([(v - c) @ ux, (v - c) @ vv, (v - c) @ nv], -1)
    def group(q, c, r1): l = loc(q.v, c); near = (np.hypot(l[:, 0], l[:, 1]) < r1) & (np.abs(l[:, 2]) < .025); return [g for g in np.unique(q.c[near]) if near[q.c == g].all()]
    c0 = np.array([.135, .945, .674]); kit = {}
    for q in (C, K): k = np.where(np.isin(q.c, group(q, c0, .0585)))[0]; to = np.full(len(q.v), -1); to[k] = np.arange(len(k)); t = q.i[np.isin(q.i, k).all(1)]; kit[q.m['mat']] = (loc(q.v[k], c0), np.stack([q.n[k] @ ux, q.n[k] @ vv, q.n[k] @ nv], -1), {e: q.a[e][k].copy() for e in q.a if e != 'i'}, to[t])
    for cx, sc, r1 in ((.665, .9, .0535), (-.655, 1., .0535)):
        c = np.array([cx, .945, .674]); T = loc(W.v[wt], c); T = T[np.linalg.norm(T[:, :, :2], axis=2).min(1) < .12]
        def wood(u, v):
            a0, a1, a2 = T[:, 0], T[:, 1], T[:, 2]; de = (a1[:, 1] - a2[:, 1]) * (a0[:, 0] - a2[:, 0]) + (a2[:, 0] - a1[:, 0]) * (a0[:, 1] - a2[:, 1]); de = np.where(np.abs(de) < 1e-12, 1e-12, de)
            p = ((a1[:, 1] - a2[:, 1]) * (u - a2[:, 0]) + (a2[:, 0] - a1[:, 0]) * (v - a2[:, 1])) / de; q = ((a2[:, 1] - a0[:, 1]) * (u - a2[:, 0]) + (a0[:, 0] - a2[:, 0]) * (v - a2[:, 1])) / de; k = (p > -1e-3) & (q > -1e-3) & (1 - p - q > -1e-3)
            return (p * a0[:, 2] + q * a1[:, 2] + (1 - p - q) * a2[:, 2])[k].max()
        th = np.linspace(0, 2 * np.pi, 72, endpoint=False); ro = .055 if sc == 1 else .050; pt = np.array([(ro * np.cos(t), ro * np.sin(t), wood(ro * np.cos(t), ro * np.sin(t))) for t in th]); co = np.linalg.lstsq(np.c_[pt[:, :2], np.ones(72)], pt[:, 2], rcond=None)[0]; res = np.abs(pt[:, 2] - np.c_[pt[:, :2], np.ones(72)] @ co).max()
        e3 = np.array([-co[0], -co[1], 1.]); e3 /= np.linalg.norm(e3); e1 = np.array([1., 0, co[0]]); e1 /= np.linalg.norm(e1); e2 = np.cross(e3, e1); R = np.stack([e1, e2, e3])
        for q in (C, K):
            q.drop(group(q, c, r1)); l, nn, rows, t = kit[q.m['mat']]; l = l.copy(); r = np.hypot(l[:, 0], l[:, 1])
            if q is C:  # 外圈收窄一点、陡一点：木板有起伏，斜边太缓交线会弯弯扭扭
                for a, b, z in ((.052, .0525, .010), (.057, .0553, .0035)): m = np.abs(r - a) < .0006; l[m, :2] *= (b / r[m])[:, None]; l[m, 2] = z
            l *= sc; l[:, 2] -= .007 * sc - .0004; l = l @ R; l[:, 2] += co[2]; nn = nn @ R; i = q.add(c + l[:, :1] * ux + l[:, 1:2] * vv + l[:, 2:] * nv, nn[:, :1] * ux + nn[:, 1:2] * vv + nn[:, 2:] * nv, rows, t)
            if q is C: q.smooth(i[r > .0405], 60)
        print('出风口', cx, '往前 %.1f 毫米，倾斜 %.1f°，木板起伏 ±%.1f 毫米' % ((co[2] - .007 * sc) * 1e3, np.degrees(np.arccos(e3[2])), res * 1e3))

# 三、座垫前下角：下摆往回折的那几点在前后两个好点之间重新排开，被带翻的内侧点再松弛开
holes = []
def unfold(q, comp):
    t = q.i[q.c[q.i[:, 0]] == comp]; w = q.w[t]; pos = {}; ed = {}; rim = {}; nb = {}; done = 0
    for i in np.unique(t): pos[q.w[i]] = q.v[i].copy()
    for e in w:
        for a, z in ((e[0], e[1]), (e[1], e[2]), (e[2], e[0])): k = (min(a, z), max(a, z)); ed[k] = ed.get(k, 0) + 1
    for (a, z), k in ed.items():
        nb.setdefault(a, set()).add(z); nb.setdefault(z, set()).add(a)
        if k == 1: rim.setdefault(a, []).append(z); rim.setdefault(z, []).append(a)
    xs = np.array(list(pos.values()))[:, 0]; mid = (xs.min() + xs.max()) / 2; far = np.ptp(xs) * .32
    for a in list(rim):  # a = 折返前最靠前的好点；沿下摆往里走，走到比它更靠前的点为止
        for z in rim[a]:
            S = pos[a]
            if not (S[1] < .42 and abs(S[0] - mid) > far and pos[z][2] < S[2] - .004 and len(rim[a]) == 2): continue
            if pos[[k for k in rim[a] if k != z][0]][2] > S[2]: continue
            H, last, cur = [], a, z
            while pos[cur][2] <= S[2] and len(H) < 12: H.append(cur); last, cur = cur, next(k for k in rim[cur] if k != last)
            if not 3 <= len(H) < 12 or abs(pos[cur][0] - S[0]) > .03: continue
            side = np.sign(S[0] - mid); hem = set(H)
            for k, i in enumerate(H): pos[i] = S + (pos[cur] - S) * (k + 1) / (len(H) + 1)
            free = set()
            def bad():
                r = []
                for e in w:
                    X = np.array([pos[i] for i in e]); g = np.cross(X[1] - X[0], X[2] - X[0]); m = np.linalg.norm(g)
                    if m > 4e-6 and g[0] * side < m * (.5 if hem.union(free) & set(e.tolist()) else -.5 if np.linalg.norm(X.mean(0) - S) < .12 else -2): r.append(e)
                return r
            for _ in range(6):
                u = bad()
                if not u: break
                free |= {i for e in u for i in e.tolist() if i not in rim}
                for _ in range(300):
                    for i in free: pos[i] = np.mean([pos[k] for k in nb[i]], 0)
            print('座垫角', q.m['mat'], S.round(3), '下摆', len(H), '点，内侧', len(free), '点，还翻着', len(bad())); done += 1
            mv = np.isin(q.w, list(hem | free)) & (q.c == comp); holes.append((q, t[mv[t].any(1)], t[~mv[t].any(1)]))
            for i in np.where(mv)[0]: q.v[i] = pos[q.w[i]]
            q.smooth(np.where(np.isin(q.w, list(hem | free | {k for i in hem | free for k in nb[i]})) & (q.c == comp))[0])
    return done
if SEDAN:
    got = sum(unfold(q, c) for q in (L, A) for c in np.unique(q.c) if 200 < (q.c == c).sum() < 600 and q.v[q.c == c][:, 1].max() < .63 and q.v[q.c == c][:, 1].min() > .3); assert got == 8, got

# 五、门板储物袋两头：侧片的上沿原来一路平着顶到门板，斜着看像立着一个尖角。改成往门板方向低下去
if SEDAN:
    for g in ('cabin', 'doorFL', 'doorRL'):
        q = P[f'int__{g}__leatherA']; t = 0
        for c in np.unique(q.c):
            k = q.c == c; v = q.v[k]
            if not (100 < k.sum() < 130 and abs(v[:, 1].max() - .5038) < .002 and abs(v[:, 1].min() - .3515) < .003): continue
            x = np.abs(q.v[:, 0]); e = k & (x > .7245) & (q.v[:, 1] > .478) & (np.minimum(q.v[:, 2] - v[:, 2].min(), v[:, 2].max() - q.v[:, 2]) < .012); s = np.clip((x[e] - .7245) / .04, 0, 1); q.v[e, 1] -= .030 * s * s * (3 - 2 * s); t += int(e.sum()); q.smooth(np.where(e)[0])
        q = P[f'int__{g}__chrome']  # 袋口那条亮边跟着低下去
        for c in np.unique(q.c):
            k = q.c == c; v = q.v[k]
            if not (abs(v[:, 1].min() - .505) < .0015 and abs(v[:, 1].max() - .509) < .0015 and .713 < np.abs(v[:, 0]).min() and np.abs(v[:, 0]).max() < .738): continue
            s = np.clip((np.abs(q.v[k, 0]) - .7245) / .04, 0, 1); q.v[k, 1] -= .030 * s * s * (3 - 2 * s); t += int(k.sum())
        print('储物袋', g, t, '点')

# 写回：几何包重新排一遍
bufs, dat, off = [], [], 0
for q in P.values():
    q.out()
    for k in q.m['a']:
        a = q.a[k].ravel(); ty = 3 if k == 'i' and len(q.v) > 65535 else 1 if k in 'pui' else 2; a = a.astype(TY[ty]); b = a.tobytes(); q.m['a'][k] = [len(bufs), len(a)]; bufs.append([ty, off, len(a)]); b += b'\0' * (-len(b) % 4); dat.append(b); off += len(b)
h['buf'] = bufs; s = json.dumps(h, separators=(',', ':')).encode(); s += b' ' * (-(4 + len(s)) % 4); open(DST, 'wb').write(struct.pack('<I', len(s)) + s + b''.join(dat)); print('写出', DST, 4 + len(s) + off, '字节')

# 光照图：折返处原来被挡住，烘出来是暗的；用同一片皮上没动过的地方往里补
if len(sys.argv) > 4:
    from PIL import Image, ImageDraw
    for f in ('int_light.jpg', 'int_dir.jpg'):
        im = Image.open(f'{sys.argv[3]}/{f}'); qt, S = im.quantization, im.width; a = np.asarray(im.convert('RGB')).astype(np.float32); n_ = 0
        for q, mv, ok in holes:
            U = q.a['u'] / 65535 * [S, -S] + [0, S]; pts = U[mv].reshape(-1, 2); x0, y0 = (pts.min(0) - 14).astype(int); x1, y1 = (pts.max(0) + 15).astype(int)
            def mask(t, grow=0, k=8):
                m = Image.new('L', ((x1 - x0) * k, (y1 - y0) * k)); d = ImageDraw.Draw(m)
                for e in t:
                    p = [tuple((U[i] - [x0, y0]) * k) for i in e]; d.polygon(p, fill=255)
                    if grow: d.line(p + [p[0]], fill=255, width=int(grow * 2 * k))
                return np.asarray(m.resize((x1 - x0, y1 - y0), Image.BOX)) / 255
            hot = mask(mv, 1.3) > .02; good = (mask(ok) > .98) & ~hot; fill = hot | (~good & (mask(mv, 6) > .02)); z = a[y0:y1, x0:x1]; v = z.copy(); wt = good.astype(np.float32)
            from scipy.ndimage import distance_transform_edt
            idx = distance_transform_edt(~good, return_distances=False, return_indices=True); v[~good] = z[idx[0], idx[1]][~good]
            for _ in range(600):
                p = np.pad(v, ((1, 1), (1, 1), (0, 0)), 'edge'); m = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4; v[~good] = m[~good]
            z[fill] = v[fill]; n_ += int(fill.sum())
        Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8)).save(f'{sys.argv[4]}/{f}', qtables=qt, subsampling=2 if im.layer[0][1] == 2 else 0, optimize=True, progressive=im.info.get('progressive', 0) == 1); print(f, '补了', n_, '像素')
