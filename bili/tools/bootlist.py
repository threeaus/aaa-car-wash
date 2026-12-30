# 用法: python3 bootlist.py <req.mjs 的各份输出…>：生成 src/boot.json
# all 每次都要；sedan/sport/suv 这款车都要；sedan0… 这种车漆的车主多出来的，两份：[画质够的机器, 入门机]
import sys, json, os
X = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); F = json.load(open(X + '/build/files.json')); back = {v[0]: k for k, v in F.items()}; R = {}
for p in sys.argv[1:]:
    for l in open(p):
        if not l.startswith('REQ '): continue
        o = json.loads(l[4:]); R[o['car'], o['n'], o['rich']] = list(dict.fromkeys(back[u] for u in o['files'] if u in back and not any(s in back[u] for s in ('snd/', 'show', 'fonts/'))))
C = ('sedan', 'sport', 'suv'); want = [(c, n, r) for c in C for n in range(4) for r in (True, False)]; miss = [k for k in want if k not in R]
if miss: sys.exit('缺 %s' % miss)
both = lambda L: [u for u in L[0] if all(u in s for s in L)]; al = both([R[k] for k in want]); out = {'all': al}
for c in C:
    own = [u for u in both([R[k] for k in want if k[0] == c]) if u not in al]; out[c] = own
    for n in range(4):
        out[c + str(n)] = [[u for u in R[c, n, r] if u not in al and u not in own] for r in (True, False)]
        print(c, n, *['%.2f MB' % (sum(F[u][1] for u in al + own + L) / 1e6) for L in out[c + str(n)]])
json.dump(out, open(X + '/src/boot.json', 'w'), ensure_ascii=False)
