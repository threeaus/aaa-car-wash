"""站点覆盖率与走位间隙检查：-- <轿车目录> <int.blend>
覆盖率 = 站点画面(9:19.5)内看得见的面积 / 可达面积（站点 1.4 米内、入射角大于 14 度、同一分区）；走位间隙 = 镜头折线到任何表面(内饰+车身，按 need_open 开合)的最小距离"""
import bpy,sys,json,math
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
D,IB=sys.argv[sys.argv.index('--')+1:][:2];S=json.load(open(D+'/stations.json'));H=json.load(open(D+'/meta.json'))['hinge']
bpy.ops.wm.open_mainfile(filepath=IB)
with bpy.data.libraries.load(D+'/ext_sedan.blend') as (a,b): b.objects=a.objects
O=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('int__')]+[o for o in b.objects if o and o.type=='MESH' and '__glass' not in o.name]
def mov(g): h=H[g];o=Vector(h['o']);return Matrix.Translation(o)@Matrix.Rotation(math.radians(h['deg']),4,Vector(h['axis']))@Matrix.Translation(-o)
grp=lambda o:o.name.split('__')[1].split('.')[0] if o.name.startswith('int__') else o.name.split('__')[0]
TC={}
def tree(st):
    if st in TC: return TC[st]
    V=[];F=[]
    for o in O:
        g=grp(o);M=mov(g) if g in st else None;k=len(V);V+=[(M@v.co if M else v.co.copy()) for v in o.data.vertices];F+=[tuple(k+i for i in p.vertices) for p in o.data.polygons]
    TC[st]=BVHTree.FromPolygons(V,F);return TC[st]
key=lambda s:tuple(g for g in('doorFL','trunk') if g in str(s))
I=[o for o in O if o.name.startswith('int__')];C=[];NN=[];A=[];Mt=[];G=[]
rng=np.random.default_rng(0);DEN=2500   # 每平方米采样点
for o in I:
    me=o.data;me.calc_loop_triangles();V=np.array([v.co for v in me.vertices]);T=np.array([t.vertices for t in me.loop_triangles]);mi=np.array([me.polygons[t.polygon_index].material_index for t in me.loop_triangles])
    e=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);l=np.linalg.norm(e,axis=1);ar=l/2;n=max(int(ar.sum()*DEN),50);k=rng.choice(len(T),n,p=ar/ar.sum());u=rng.random((n,2));f=u.sum(1)>1;u[f]=1-u[f]
    C+=(V[T[k,0]]+(V[T[k,1]]-V[T[k,0]])*u[:,:1]+(V[T[k,2]]-V[T[k,0]])*u[:,1:]).tolist();NN+=(e[k]/np.maximum(l[k,None],1e-12)).tolist();A+=[ar.sum()/n]*n;Mt+=[me.materials[i].name.split('.')[0] for i in mi[k]];G+=[grp(o)]*n
NN=np.array(NN);C=np.array(C);A=np.array(A);Mt=np.array(Mt);G=np.array(G);reach=np.zeros(len(C),bool);cov=np.zeros((len(S),len(C)),bool)
for si,s in enumerate(S):
    k=key(s['need_open']);T=tree(k);P=Vector(s['pos']);W=C.copy();Wn=NN.copy()
    for g in k: M=np.array(mov(g));m=G==g;W[m]=W[m]@M[:3,:3].T+M[:3,3];Wn[m]=Wn[m]@M[:3,:3].T
    d=W-np.array(P);l=np.linalg.norm(d,axis=1);f=np.array(s['target'])-np.array(s['pos']);f/=np.linalg.norm(f);r=np.cross(f,(0,0,1));r/=np.linalg.norm(r);u=np.cross(r,f);z=d@f;t=math.tan(math.radians(s['fov']/2));inf=(z>.01)&(np.abs(d@u)<z*t)&(np.abs(d@r)<z*t*9/19.5)
    zone=np.isin(G,('bay','trunk')) if s['group']=='trunk' else ~np.isin(G,('bay','trunk'))
    for i in np.where((l<(1.4 if s['group']!='trunk' else 1.9))&zone&(np.abs((d*Wn).sum(1))>.24*l))[0]:
        if reach[i] and not inf[i]: continue
        if T.ray_cast(P,Vector(d[i]/l[i]),l[i]-.002)[0] is None: reach[i]=True;cov[si,i]=inf[i]
c=cov.any(0);top=(C[:,2]>1.29)&(G=='cabin')|(C[:,2]<.225)
print('LOG 总覆盖',round(A[c].sum()/A[reach].sum()*100,1),'%  除顶棚/头顶件/门槛底',round(A[c&(Mt!='headliner')&~top].sum()/A[reach&(Mt!='headliner')&~top].sum()*100,1),'%')
for g in np.unique(G): m=(G==g)&reach&(Mt!='headliner')&~top;print('LOG',g,round(A[m&c].sum()/A[m].sum()*100,1),'% 面积',round(A[m].sum(),2))
m=reach&~c&(Mt!='headliner')&~top;B={}
for i in np.where(m)[0]: k=(G[i],Mt[i],*(round(float(v)/.25)*.25 for v in C[i]));B[k]=B.get(k,0)+A[i]
for k,v in sorted(B.items(),key=lambda x:-x[1])[:24]: print('LOG 漏',str(k[0]),str(k[1]),k[2:],round(v,3))
for s,q in zip(S,cov): print('LOG 站',s['id'],'画面内软/硬内饰面积',round(A[q].sum(),2))
K=[(s['id'],s['pos'],s['need_open']) for s in S[:1]]
for p,q in zip(S,S[1:]): K+=[(q['id']+' via%d'%i,v['pos'],v.get('need_open') or q['need_open']) for i,v in enumerate(q.get('via',[]))]+[(q['id'],q['pos'],q['need_open'])]
for a,b in zip(K,K[1:]):
    T=tree(key([a[2],b[2]]));m=min((T.find_nearest(Vector(a[1]).lerp(Vector(b[1]),t))[3] or 9) for t in np.linspace(0,1,12))
    if m<.12: print('LOG 间隙',a[0],'->',b[0],round(m,3))
