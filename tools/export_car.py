"""多车导出：ext/int/轮/道具 blend -> 原始数组（three 坐标 x,z,-y）+ meta.json；同时存 scene_<车>.blend 供烘焙
python -- <源目录(含 ext_/int_/meta_ …)> <车> <输出目录> <scene.blend>"""
import bpy,sys,os,json,bmesh
import numpy as np
from mathutils import Vector,Matrix,Quaternion
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.dont_write_bytecode=True
import room as RM
src,car,out,scene=sys.argv[sys.argv.index('--')+1:][:4];os.makedirs(out,exist_ok=True)
J=lambda f:json.load(open(f'{src}/{f}_{car}.json'));meta=[]
base=lambda n:n.split('.')[0]
def grab(o,extra=None,uv='uv1',M=None):
    me=o.data;me.calc_loop_triangles();n=len(me.loop_triangles)
    lt=np.zeros(n*3,np.int32);me.loop_triangles.foreach_get('loops',lt);mi=np.zeros(n,np.int32);me.loop_triangles.foreach_get('material_index',mi)
    nl=len(me.loops);vi=np.zeros(nl,np.int32);me.loops.foreach_get('vertex_index',vi)
    co=np.zeros(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3)[vi]
    no=np.zeros(nl*3,np.float32);me.corner_normals.foreach_get('vector',no);no=no.reshape(-1,3)
    uvs=np.zeros(nl*2,np.float32)
    if uv in me.uv_layers: me.uv_layers[uv].data.foreach_get('uv',uvs)
    A=[co[:,[0,2,1]]*[1,1,-1],no[:,[0,2,1]]*[1,1,-1],uvs.reshape(-1,2)]
    if extra=='int':
        for k in('quilt','seam'): q=np.zeros(len(me.vertices)*3,np.float32);me.attributes[k].data.foreach_get('vector',q);A.append(q.reshape(-1,3)[vi].copy())
    if extra=='part':
        a=me.attributes['part'];q=np.zeros(len(a.data)*4,np.float32);a.data.foreach_get('color',q);q=q.reshape(-1,4)[:,:3];A+=[q if a.domain=='CORNER' else q[vi],np.full((nl,3),.2,np.float32)]
    return np.concatenate(A,1).astype(np.float32),lt.reshape(-1,3),mi
def write(name,A,T,**k):
    K=np.round(A*np.array([2e4]*3+[3e2]*3+[3e4]*2+[1e4]*(A.shape[1]-8))).astype(np.int64)
    idx=T.ravel();U,first,inv=np.unique(K[idx],axis=0,return_index=True,return_inverse=True)
    V=A[idx][first];t=inv.reshape(-1,3).astype(np.uint32);t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])]
    V.astype(np.float32).tofile(f'{out}/{name}.v');t.tofile(f'{out}/{name}.i');meta.append(dict(name=name,nv=len(V),nt=len(t),stride=A.shape[1],**k));print('LOG',name,len(V),len(t),flush=True)
def append(f,pre):
    with bpy.data.libraries.load(f) as (a,b): b.objects=[n for n in a.objects if n.startswith(pre)]
    for o in b.objects: bpy.context.scene.collection.objects.link(o)
    return list(b.objects)
def proxy(name,objs,target,file='proxy'):
    bm=bmesh.new()
    for o in objs: bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=2e-4)
    me=bpy.data.meshes.new('px');bm.to_mesh(me);bm.free();me.materials.clear();o=bpy.data.objects.new('px',me);bpy.context.scene.collection.objects.link(o)
    n=sum(len(p.vertices)-2 for p in me.polygons)
    if n>target:
        m=o.modifiers.new('d','DECIMATE');m.ratio=target/n;bpy.context.view_layer.update();o.data=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));o.modifiers.clear()
    A,T,_=grab(o,uv='-');write('px_'+name,A,T,file=file,group=name,mat='proxy');bpy.data.objects.remove(o)
# ---- 外观 + 内饰
bpy.ops.wm.open_mainfile(filepath=f'{src}/ext_{car}.blend');E=[o for o in bpy.data.objects if o.type=='MESH'];I=append(f'{src}/int_{car}.blend','int__')
for o in E: A,T,_=grab(o);g,c=o.name.split('__');write(o.name,A,T,file='ext',group=g,mat=c)
for o in I:
    A,T,mi=grab(o,'int')
    for m in np.unique(mi): n=base(o.data.materials[m].name);write(f'{o.name}__{n}',A,T[mi==m],file='int',group=o.name.split('__')[1],mat=n)
SKIP=('lampin','drl','lampred','lampglass')
for g,t in(('body',17000),('doorFL',1700),('doorRL',1500),('trunk',1700)):
    L=[o for o in E if o.name.split('__')[0]==g and o.name.split('__')[1] not in SKIP]
    if L: proxy(g,L,t)
for g,t in(('cabin',16000),('doorFL',1700),('doorRL',1500),('bay',2400),('trunk',1300)):
    L=[o for o in I if o.name=='int__'+g]
    if L: proxy(g+'_i',L,t,'iproxy')
# ---- 房间（光照用）
r,l,f=RM.build()
f.data.uv_layers.new(name='uv1');u=f.data.uv_layers['uv1'].data
for k,lp in enumerate(f.data.loops): v=f.data.vertices[lp.vertex_index].co;u[k].uv=((v.x-RM.X0)/(RM.X1-RM.X0),(v.y-RM.Y0)/(RM.Y1-RM.Y0))
bpy.context.scene.world=bpy.data.worlds.new('w')
M=J('meta')
# 轮子占位参与 AO / 地面阴影
W=append(f'{src}/wheels/{car}/wheel.blend','wheel__');wm=json.load(open(f'{src}/wheels/{car}/meta.json'))
for q in W:
    A,T,_=grab(q,'part');write(q.name,A,T,file='wheel',group='wheel',mat=q.name.split('__')[1])
proxy('wheel',[q for q in W if q.name.split('__')[1]!='caliper'],2600,'wheel')
for w in M['wheels']:
    k=w['r']/wm['radius'];x=1 if w['c'][0]>0 else -1
    for q in W: o=bpy.data.objects.new('whl_'+w['name']+q.name,q.data);bpy.context.scene.collection.objects.link(o);o.matrix_world=Matrix.Translation(w['c'])@Matrix.Rotation(0 if x>0 else np.pi,4,'Z')@Matrix.Diagonal((w['w']/wm['width'],k,k,1))
for q in W: bpy.data.objects.remove(q)
bpy.ops.wm.save_as_mainfile(filepath=scene)
# ---- 道具
for q in append(f'{src}/props_{car}.blend','prop__'): A,T,_=grab(q,uv='uv0');write(q.name,A,T,file='props',group='prop',mat=q.name.split('__')[1])
c3=lambda p:[p[0],p[2],-p[1]]
S=J('stations');S=S.get('stations',S) if isinstance(S,dict) else S
def cam(s): return dict(p=c3(s['pos']),t=c3(s['target']),**({'fov':s['fov']} if 'fov' in s else {}),**({'open':s['need_open']} if s.get('need_open') else {}))
st=[dict(id=s['id'],name=s['name'],group=s['group'],opt=bool(s.get('optional')),via=[cam(v) for v in s.get('via') or []],**cam(s)) for s in S]
pr=[dict(id=p['id'],zone=p['zone'],p=c3(p['pos']),q=[p['quat'][1],p['quat'][3],-p['quat'][2],p['quat'][0]],s=p.get('scale',1),g=p.get('attach') or 'body',hide=p.get('hide_when_closed')) for p in J('props_place')]
hg={g:dict(o=c3(h['o']),axis=c3(h['axis']),deg=h['deg']) for g,h in M['hinge'].items()}
json.dump(dict(meshes=meta,car=car,dims=M['dims'],hinge=hg,cabin=M['cabin'],wheels=[dict(c=c3(w['c']),r=w['r'],w=w['w'],k=w['r']/wm['radius'],kw=w['w']/wm['width']) for w in M['wheels']],tyre={k:wm[k] for k in('radius','width','r_bead','r_shoulder','tread_width','tread_repeat')},stations=st,props=pr),open(f'{out}/meta.json','w'),ensure_ascii=False)
print('LOG done',len(st),'stations',len(pr),'props')
