# 车内机位表：从三款车的判定点包里抄出来，随洗车页的代码走。内饰还没下完时，任务表、进度、存档就已经是全的。
# 改了内饰的机位（重出 iprobe.bin）以后重跑：python3 tools/int_stations.py game
import json, os, struct, sys
G = sys.argv[1]; HOME = dict(sedan='cabin/assets/', suv='suvin/assets/', sport='sportin/assets/')
def head(p):
    b = open(os.path.join(G, p), 'rb').read(); n = struct.unpack('<I', b[:4])[0]; return json.loads(b[4:4 + n])
def js(v):
    if isinstance(v, dict): return '{ ' + ', '.join(f'{k}: {js(x)}' for k, x in v.items()) + ' }'
    if isinstance(v, list): return '[' + ', '.join(js(x) for x in v) + ']'
    if isinstance(v, str): return "'" + v + "'"
    return json.dumps(v)
L = []
for k, A in HOME.items():
    R = [{a: v for a, v in q.items() if a not in ('name', 'open') and not (a == 'opt' and not v)} for q in head(A + 'iprobe.bin')['st']]
    L.append(f'  {k}: [\n' + ''.join(f'    {js(q)},\n' for q in R) + '  ],\n')
open(os.path.join(G, 'detail/stations.js'), 'w', encoding='utf8').write('''import { CARS } from '../core/cars.js';

// 车内机位表，由 tools/int_stations.py 从 iprobe.bin 抄出来，不要手改。随洗车页的代码走：内饰还在路上，任务表、进度、存档就已经是全的
const T = {
''' + ''.join(L) + '''};
const made = {};
// 这款车的机位，个别站位按 cars.js 里的 cams 改过
export const stations = (key) => made[key] || (made[key] = T[key].map((q) => ({ ...q, ...((CARS[key].cams || {})[q.id] || {}) })));
''')
