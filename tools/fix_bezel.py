#!/usr/bin/env python3
"""把饰板圆孔里被减面切歪的边推回镀铬圈底下。

减面把饰板上的圆孔切成七八边形，弦伸进表盘、出风口里，贴近看缺一牙一牙的。
镀铬圈自己还是圆的：按它量出圆心、轴线和内外径，凡是饰板伸进圈里的顶点，沿半径推到圈宽的中间。
只改顶点位置和杯托底的法线，不增减数据。用法：fix_bezel.py 输入.bin 输出.bin
"""
import json, struct, sys
import numpy as np
from collections import defaultdict

T = [None, np.uint16, np.int16, np.uint32]


def main(src, dst):
    buf = bytearray(open(src, 'rb').read()); n = struct.unpack('<I', buf[:4])[0]; h = json.loads(bytes(buf[4:4 + n])); base = 4 + n
    arr = lambda i: np.frombuffer(buf, T[h['buf'][i][0]], h['buf'][i][2], base + h['buf'][i][1])
    M = []
    for m in h['meshes']:
        P = arr(m['a']['p'][0]).reshape(-1, 4); I = arr(m['a']['i'][0]).astype(int).reshape(-1, 3); X = P[:, :3].astype(float) * m['scl'] / 65535 + np.array(m['org'])
        _, w = np.unique(P[:, :3], axis=0, return_inverse=True); w = w.ravel(); par = np.arange(w.max() + 1)

        def fd(a):
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        for a, b, c in w[I]:
            r = fd(a)
            for o in (b, c):
                q = fd(o)
                if q != r: par[q] = r
        M.append(dict(m=m, P=P, X=X, comp=np.array([fd(a) for a in w]), I=I, w=w))
    rings = []
    for q in M:
        if q['m']['mat'] != 'chrome': continue
        for c in np.unique(q['comp']):
            k = q['comp'] == c; X = q['X'][k]; d = np.sort(X.max(0) - X.min(0))[::-1]
            if not (0.04 < d[0] < 0.16) or d[1] < 0.7 * d[0] or k.sum() < 40: continue
            # 轴线：顶点分布最扁的方向
            cen = X.mean(0); u, s, vt = np.linalg.svd(X - cen, full_matrices=False); ax = vt[2]; z = (X - cen) @ ax; r = np.linalg.norm(X - cen - np.outer(z, ax), axis=1)
            # 圆心用外沿拟合
            o = X[r > r.max() * 0.93]; A = np.c_[2 * (o - cen) @ vt[0], 2 * (o - cen) @ vt[1], np.ones(len(o))]; b = ((o - cen) @ vt[0]) ** 2 + ((o - cen) @ vt[1]) ** 2; s2 = np.linalg.lstsq(A, b, rcond=None)[0]; cen = cen + s2[0] * vt[0] + s2[1] * vt[1]
            z = (X - cen) @ ax; r = np.linalg.norm(X - cen - np.outer(z, ax), axis=1); R = np.percentile(r, 97); ri = r.min()
            if ri < 0.55 * R or np.ptp(r[r > 0.97 * R]) > 0.05 * R or len(np.unique(np.round(np.arctan2((X - cen) @ vt[0], (X - cen) @ vt[1]) / 0.26))) < 20: continue
            rings.append((q['m']['group'], cen, ax, ri, R, z.min(), z.max()))
    tot = 0
    for g, cen, ax, ri, R, z0, z1 in rings:
        goal = ri + (R - ri) * 0.62; hit = []
        for q in M:
            if q['m']['group'] != g or q['m']['mat'] in ('chrome', 'gauge', 'glass', 'screen', 'light'): continue
            X = q['X']; z = (X - cen) @ ax; rad = X - cen - np.outer(z, ax); r = np.linalg.norm(rad, axis=1); near = (r < goal) & (z > z0 - 0.006) & (z < z1 + 0.006)
            if not near.any(): continue
            for c in np.unique(q['comp'][near]):
                k = q['comp'] == c
                if r[k].max() < 1.4 * R: continue  # 圈里自己的小件：叶片、旋钮、盘面
                e = near & k & (r > 0.35 * R)
                if not e.any(): continue
                X[e] += rad[e] / r[e][:, None] * (goal - r[e])[:, None]
                v = np.round((X[e] - np.array(q['m']['org'])) / q['m']['scl'] * 65535)
                if v.min() < 0 or v.max() > 65535: print('  越出量化范围，跳过'); continue
                q['P'][e, :3] = v.astype(np.uint16); hit.append(f"{q['m']['mat']}×{e.sum()} 最深{(goal - r[e].min()) * 1000:.1f}mm"); tot += int(e.sum())
        # 杯托底：减面后中心挤着一圈碎三角，法线各歪一点，镜面反光碎成星芒。底本来是平的，法线一律朝上
        if abs(ax[1]) > 0.9:
            up = ax * np.sign(ax[1])
            for q in M:
                if q['m']['group'] != g or q['m']['mat'] in ('chrome', 'gauge', 'glass', 'screen', 'light'): continue
                N = arr(q['m']['a']['n'][0]).reshape(-1, 4); d = N[:, :3] / (np.linalg.norm(N[:, :3].astype(float), axis=1)[:, None] + 1e-9); z = (q['X'] - cen) @ up; r = np.linalg.norm(q['X'] - cen - np.outer(z, up), axis=1); e = (r < R) & (z < -0.012) & (z > -0.16) & (d @ up > 0.97)
                if e.any(): N[e, :3] = np.round(up * 32767).astype(np.int16); hit.append(f"{q['m']['mat']} 底面法线×{e.sum()}")
        if hit: print(g, np.round(cen, 3), f'内{ri * 1000:.1f} 外{R * 1000:.1f}mm', ' '.join(hit))
    open(dst, 'wb').write(buf); print(src.split('/')[-3:], '镀铬圈', len(rings), '推了', tot, '个顶点')


main(*sys.argv[1:3])
