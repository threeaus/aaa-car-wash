"""把 int_suv_stations.py 的站位（Blender 坐标）写回 raw/meta.json 与 source/v2/stations_suv.json：suv_stations_json.py <raw/suv/meta.json> <stations_suv.json>"""
import sys,json,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from int_suv_stations import ST
q=lambda a:[round(a[0],4),round(a[2],4),round(-a[1],4)]
m=json.load(open(sys.argv[1]));old={s['id']:s for s in m['stations']}
m['stations']=[dict(id=s['id'],name=s['name'],group=s['group'],opt=False,via=[dict(p=q(v['pos']),t=q(v['target'])) for v in s['via']],p=q(s['pos']),t=q(s['target']),fov=s['fov'],**({'open':s['need_open']} if s['need_open'] else {})) for s in ST]
json.dump(m,open(sys.argv[1],'w'),ensure_ascii=False)
f=sys.argv[2];o=json.load(open(f));print(type(o),str(o)[:300])
json.dump(({**o,'stations':ST} if isinstance(o,dict) else ST),open(f,'w'),ensure_ascii=False,indent=1)
