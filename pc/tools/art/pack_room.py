"""把 bake_pc.py 导出的原始网格打成 room.bin：整间屋子一个网格，每个顶点带材质编号和所在零件的随机数
python3 pack_room.py <raw 目录> <输出 room.bin>"""
import json,re,struct,sys,os
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
raw,out=sys.argv[1:3];src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'room_pc.py')).read();ns={};exec(re.search(r'^MATS=\{.*?^\}',src,re.S|re.M).group(0),ns);MATS=ns['MATS']
meta=json.load(open(raw+'/meta.json'))['meshes'];ORG=np.array([-8,-.2,-8.]);SCL=16.
def load(m): return np.fromfile(f"{raw}/{m['name']}.v",np.float32).reshape(-1,8),np.fromfile(f"{raw}/{m['name']}.i",np.uint32).reshape(-1,3)
names=[];V=[];T=[];E=[];n=0;rng=np.random.default_rng(5)
for m in meta:
    if not m['name'].startswith('room__'): continue
    v,t=load(m);mi=len(names);names.append(m['mat'])
    _,w=np.unique(np.round(v[:,:3]*5e3).astype(np.int64),axis=0,return_inverse=True);w=w.reshape(-1);k=w.max()+1
    e=np.concatenate([w[t[:,[0,1]]],w[t[:,[1,2]]]]);c,lab=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(k,k)),directed=False);r=rng.integers(0,65536,c)
    V.append(v);T.append(t+n);E.append(np.stack([np.full(len(v),mi),r[lab[w]]],1).astype(np.uint16));n+=len(v)
bufs=[];meshes=[]
def put(a,ty): bufs.append((ty,a));return len(bufs)-1
def mesh(name,mat,v,t,e=None):
    p=np.zeros((len(v),4),np.uint16);p[:,:3]=np.clip(np.round((v[:,:3]-ORG)/SCL*65535),0,65535);q=np.zeros((len(v),4),np.int16);q[:,:3]=np.round(np.clip(v[:,3:6],-1,1)*32767);u=np.round(np.clip(v[:,6:8],0,1)*65535).astype(np.uint16)
    # 顶点顺着三角形出现的先后重排，压缩率和显卡缓存命中都更好
    f=np.full(len(v),-1,np.int64);o=t.ravel();un,fi=np.unique(o,return_index=True);un=un[np.argsort(fi)];f[un]=np.arange(len(un));t=f[t];p,q,u=p[un],q[un],u[un]
    a=dict(p=[put(p,1)],n=[put(q,2)],u=[put(u,1)],i=[put(t.astype(np.uint16 if len(un)<65536 else np.uint32),1 if len(un)<65536 else 3)])
    if e is not None: a['e']=[put(e[un],1)]
    meshes.append(dict(name=name,group='room',mat=mat,nv=len(un),ni=int(t.size),lo=[round(float(x),4) for x in v[:,:3].min(0)],hi=[round(float(x),4) for x in v[:,:3].max(0)],org=ORG.tolist(),scl=SCL,a=a))
mesh('room','room',np.concatenate(V),np.concatenate(T),np.concatenate(E))
for m in meta:
    if m['name'] in('lamps','lampbox'): v,t=load(m);mesh(m['name'],m['name'],v,t)
assert len(names)<=32
mats=[dict(n=k,a=[round(x*(MATS[k][4][1] if MATS[k][4] else 1),4) for x in(MATS[k][4][0] if MATS[k][4] else MATS[k][0])],r=MATS[k][1],m=MATS[k][2],c=MATS[k][3]) for k in names]
off=0;tab=[];blob=b''
for ty,a in bufs: tab.append([ty,off,int(a.size)]);b=a.tobytes();b+=b'\0'*(-len(b)%4);blob+=b;off+=len(b)
h=json.dumps(dict(meshes=meshes,mats=mats,buf=tab),separators=(',',':')).encode();h+=b' '*(-len(h)%4);open(out,'wb').write(struct.pack('<I',len(h))+h+blob)
import gzip;print(len(names),'材质',[ (m['name'],m['nv'],m['ni']//3) for m in meshes],round(len(blob)/1e6,2),'MB gz',round(len(gzip.compress(blob,6))/1e6,2))
