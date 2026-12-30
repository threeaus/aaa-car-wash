#!/usr/bin/env python3
"""几何包换一种存法：内容逐位不变，压缩以后小三成左右。

每个分量只记与前一个顶点的差，再把低字节、高字节分开放。头里 buf 的每一项由 [类型, 起点, 个数]
变成 [类型, 起点, 个数, 分量数]，game/core/assets.js 的 undo() 按它解；没有第四项的就是原样。

  python3 squeeze.py 文件...            就地换存法（已经换过的跳过）
  python3 squeeze.py --undo 文件...     就地还原
  import squeeze; squeeze.plain(字节)   读的时候顺手还原，没换过的原样返回

工具链里别的脚本（fix_*、smooth_nrm、zone.mjs 等）读写的都是原样的包：要改模型先 --undo，全部做完再换一次。
用着新存法的：game 里各处的 ext、wheel、px、int、ipx、props、sport、suv 与 room.bin。
"""
import json, struct, sys, zlib
import numpy as np

T = [None, '<u2', '<i2', '<u4']
WIDE = {'p': 4, 'n': 4, 'u': 2, 'q': 4, 'e': 2, 'i': 1}


def split(b):
    n = struct.unpack('<I', b[:4])[0]
    return json.loads(b[4:4 + n]), b[4 + n:]


def join(h, body):
    j = json.dumps(h, separators=(',', ':'), ensure_ascii=True).encode()
    j += b' ' * (-(4 + len(j)) % 4)
    return struct.pack('<I', len(j)) + j + body


def enc(a, c):
    bits = a.itemsize * 8
    u = np.dtype('u%d' % a.itemsize)
    A = a.astype(u).reshape(-1, c).astype(np.uint64)
    D = np.diff(A, axis=0, prepend=np.zeros((1, c), np.uint64)) & np.uint64((1 << bits) - 1)
    neg = (D >> np.uint64(bits - 1)) & np.uint64(1)
    Z = ((D << np.uint64(1)) ^ (neg * np.uint64((1 << bits) - 1))) & np.uint64((1 << bits) - 1)
    Z = Z.astype('<u%d' % a.itemsize)
    return b''.join(np.ascontiguousarray(Z[:, k]).view(np.uint8).reshape(-1, a.itemsize).T.tobytes() for k in range(c))


def dec(b, t, l, c):
    w = np.dtype(T[t]).itemsize
    n = l // c
    out = np.empty((n, c), np.uint64)
    x = np.frombuffer(b, np.uint8, l * w).reshape(c, w, n)
    for k in range(c):
        z = sum(x[k, i].astype(np.uint64) << np.uint64(8 * i) for i in range(w))
        d = (z >> np.uint64(1)) ^ (np.uint64(0) - (z & np.uint64(1)))
        out[:, k] = np.cumsum(d, dtype=np.uint64)
    return (out & np.uint64((1 << (8 * w)) - 1)).astype('<u%d' % w).tobytes()


def widths(h):
    """每一段是几个分量一组；几个网格共用一段、说法又不一致的不动"""
    W = {}
    for m in h['meshes']:
        for k, v in m['a'].items():
            i = v[0] if isinstance(v, list) else v
            W[i] = WIDE.get(k, 0) if W.get(i, WIDE.get(k, 0)) == WIDE.get(k, 0) else 0
    return W


def pack(b):
    h, body = split(b)
    if any(len(e) > 3 for e in h['buf']):
        return b
    W, out = widths(h), bytearray(body)
    for i, e in enumerate(h['buf']):
        t, o, l = e
        c, w = W.get(i, 0), np.dtype(T[t]).itemsize
        if not c or l % c or not l:
            continue
        a = np.frombuffer(body, T[t], l, o)
        x = enc(a, c)
        if len(zlib.compress(x, 9)) < len(zlib.compress(a.tobytes(), 9)) * .97:
            out[o:o + l * w] = x
            e.append(c)
    return join(h, bytes(out))


def plain(b):
    h, body = split(b)
    if all(len(e) == 3 for e in h['buf']):
        return b
    out = bytearray(body)
    for e in h['buf']:
        if len(e) > 3:
            t, o, l, c = e
            w = np.dtype(T[t]).itemsize
            out[o:o + l * w] = dec(body[o:o + l * w], t, l, c)
            del e[3]
    return join(h, bytes(out))


if __name__ == '__main__':
    back = '--undo' in sys.argv
    tot = [0, 0]
    for f in [a for a in sys.argv[1:] if a != '--undo']:
        b = open(f, 'rb').read()
        r = plain(b) if back else pack(b)
        if not back:  # 还原回来必须一个字节不差，否则不写
            h0, b0 = split(plain(b))
            h1, b1 = split(plain(r))
            assert h0 == h1 and b0 == b1, f
        z = [len(zlib.compress(x, 9)) for x in (b, r)]
        tot = [tot[0] + z[0], tot[1] + z[1]]
        if r != b:
            open(f, 'wb').write(r)
        print('%-60s 压缩后 %5dK → %5dK' % (f[-60:], z[0] / 1024, z[1] / 1024))
    print('合计 %dK → %dK' % (tot[0] / 1024, tot[1] / 1024))
