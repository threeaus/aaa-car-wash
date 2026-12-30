#!/usr/bin/env python3
"""轿车驾驶侧 B 柱内饰板的下半截和漆面斜着互相穿插，交界处露出两个小尖角。
把饰板朝前的那条边整条挪到漆面前头（始终高出漆面 6 毫米以上），柱脚顺势向前张开，插进门槛踏板里收口。
用法：python3 tools/fix_pillar.py（只对原始模型跑一次）"""
import json, struct, numpy as np
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import squeeze
P = 'game/cabin/assets/int.bin'
b = bytearray(squeeze.plain(open(P, 'rb').read())); n = struct.unpack('<I', b[:4])[0]; h = json.loads(b[4:4 + n]); base = 4 + n
m = next(q for q in h['meshes'] if q['name'] == 'int__cabin__leatherB')
def at(k):
    t, o, c = h['buf'][m['a'][k][0]]; return np.frombuffer(b, dtype=np.uint16 if t == 1 else np.int16, count=c, offset=base + o).reshape(-1, 4)
pos, nrm = at('p'), at('n'); org = np.array(m['org']); v = pos[:, :3] * m['scl'] / 65535 + org; N = nrm[:, :3] / 32767
box = (v[:, 0] > 0.735) & (v[:, 0] < 0.81) & (v[:, 2] > -0.212) & (v[:, 2] < -0.070)
lo, up = box & (np.abs(v[:, 1] - 0.262) < 0.004), box & (np.abs(v[:, 1] - 0.45) < 0.004)
if lo.sum() != 11 or up.sum() != 11: raise SystemExit(f'顶点数不对（{lo.sum()}、{up.sum()}），模型可能已经改过')
f = v[:, 2] > -0.1
# 上面一圈挪到漆面开始往前弯的高度（0.38 米），下面一圈前伸到门槛踏板里
for q, y, dz, ny in ((up & f, 0.38, 0.0225, 0.20), (lo & f, 0.262, 0.0625, 0.33)):
    v[q, 0] += (0.45 - y) * 0.037 if y > 0.3 else 0; v[q, 1] = y; v[q, 2] += dz
    N[q, 1] += ny * np.clip(N[q, 2], 0, 1); N[q] /= np.linalg.norm(N[q], axis=1, keepdims=True)
k = (lo | up) & f; pos[k, :3] = np.round((v[k] - org) / m['scl'] * 65535); nrm[k, :3] = np.round(N[k] * 32767); print('收口', int(k.sum()), '个顶点'); open(P, 'wb').write(squeeze.pack(bytes(b)))
