#!/usr/bin/env python3
"""把几何包里的顶点法线抹顺：减面留下的细碎偏差会让漆面、玻璃、木漆里的灯影断成麻花。
  python3 smooth_nrm.py <in.bin> <out.bin> 材质:强度,材质:强度 …
只改法线，位置、贴图坐标、文件大小都不变；夹角超过 8 度的棱线与圆角不动，单个法线最多转 5 度。
材质名后加 ! 的先做一遍“大面说了算”：平板开孔处的顶点被窄孔壁带歪，会在大面上拉出一把扇形的反光。
"""
import sys, json, struct
import numpy as np
from scipy.sparse import coo_matrix, identity, diags
from scipy.sparse.linalg import splu
src, dst, spec = sys.argv[1:4]; K = {a.rstrip('!'): (float(b), a.endswith('!')) for a, b in (s.split(':') for s in spec.split(','))}
B = bytearray(open(src, 'rb').read()); n = struct.unpack('<I', B[:4])[0]; h = json.loads(bytes(B[4:4+n])); base = 4+n; T = [None, np.uint16, np.int16, np.uint32]
arr = lambda i: np.frombuffer(B, T[h['buf'][i][0]], h['buf'][i][2], base+h['buf'][i][1])
CUT, FULL, MAX = np.radians(8), np.radians(3), np.radians(5)
unit = lambda v: v/np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
def weld(P, N):
    """同一位置、朝向相近的顶点算一个（贴图接缝两边不能各抹各的）"""
    _, g = np.unique(P, axis=0, return_inverse=True); g = g.ravel(); o = np.argsort(g, kind='stable'); idx = np.empty(len(P), int); c = 0; s = 0; G = g[o]
    while s < len(o):
        e = s
        while e < len(o) and G[e] == G[s]: e += 1
        rep = []
        for i in o[s:e]:
            for r, k in rep:
                if r@N[i] > np.cos(CUT): idx[i] = k; break
            else: rep.append((N[i], c)); idx[i] = c; c += 1
        s = e
    return idx, c
def flat(P, N, I):
    """一个顶点周围若有一片大平面，法线就跟着大平面走（只看真正用到这个顶点的三角形，硬棱两侧各走各的）"""
    X = np.cross(P[I[:, 1]]-P[I[:, 0]], P[I[:, 2]]-P[I[:, 0]]); S = np.linalg.norm(X, axis=1)/2; F = X/np.maximum(S[:, None]*2, 1e-12); near = [[] for _ in range(len(P))]; out = N.copy(); c = 0
    for t in range(len(I)):
        for v in I[t]: near[v].append(t)
    sgn = np.sign(np.median((F*N[I[:, 0]]).sum(1))) or 1; F = F*sgn
    for v in range(len(P)):
        T = np.array(near[v])
        if not len(T): continue
        b = T[np.argmax(S[T])]; f = F[b]; q = F[T]@f > np.cos(np.radians(12)); big, rest = S[T][q].sum(), S[T][~q].sum(); a = np.degrees(np.arccos(np.clip(f@N[v], -1, 1)))
        if S[b] < 4e-5 or rest*5 > big or a < 3: continue
        out[v] = unit((F[T][q]*S[T][q][:, None]).sum(0, keepdims=True))[0]; c += 1
    return out, c
def noise(A, E): d = np.arccos(np.clip((A[E[:, 0]]*A[E[:, 1]]).sum(1), -1, 1)); return np.degrees(d[d < CUT].mean())
for m in h['meshes']:
    k = K.get(m.get('mat'))
    if not k or 'n' not in m['a']: continue
    k, big = k
    P = arr(m['a']['p'][0]).reshape(-1, 4)[:, :3]; R = arr(m['a']['n'][0]).reshape(-1, 4); N = unit(R[:, :3]/32767.); I = arr(m['a']['i'][0]).reshape(-1, 3).astype(int); fixed = 0
    if big: N, fixed = flat(P/65535.*m['scl'], N, I)
    idx, c = weld(P, N); A0 = unit(np.stack([np.bincount(idx, N[:, j], c) for j in range(3)], 1)); J = idx[I]; E = np.sort(np.concatenate([J[:, [0, 1]], J[:, [1, 2]], J[:, [2, 0]]]), 1); E = np.unique(E[E[:, 0] != E[:, 1]], axis=0); A = A0
    for _ in range(3):
        a = np.arccos(np.clip((A[E[:, 0]]*A[E[:, 1]]).sum(1), -1, 1)); w = np.clip((CUT-a)/(CUT-FULL), 0, 1); W = coo_matrix((np.r_[w, w], (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(c, c)).tocsr(); d = np.asarray(W.sum(1)).ravel()
        A = unit(splu((identity(c)+k*(diags(d)-W)).tocsc()).solve(A0))
    t = np.arccos(np.clip((A*A0).sum(1), -1, 1)); f = np.minimum(1, MAX/np.maximum(t, 1e-6))[:, None]; A = unit(A0+(A-A0)*f)
    R[:, :3] = np.clip(np.round(A[idx]*32767), -32767, 32767).astype(np.int16)
    print(f"{m['name']:26s} 顶点 {len(P)} → {c}  相邻夹角 {noise(A0, E):.2f}° → {noise(A, E):.2f}°  最大转动 {np.degrees(t.max()):.1f}°" + (f"  跟大面走 {fixed}" if big else ''))
open(dst, 'wb').write(B)
