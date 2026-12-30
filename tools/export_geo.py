"""scene.blend -> 原始数组（glTF 坐标：x, z, -y），交给 pack_geo.mjs 做缓存优化与量化"""
import bpy,sys,os,json,bmesh
import numpy as np
from mathutils import Vector
src,out=sys.argv[sys.argv.index('--')+1:][:2];os.makedirs(out,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src);meta=[]
def grab(o,quilt=False,uv='uv1'):
    me=o.data;me.calc_loop_triangles();n=len(me.loop_triangles)
    lt=np.zeros(n*3,np.int32);me.loop_triangles.foreach_get('loops',lt);mi=np.zeros(n,np.int32);me.loop_triangles.foreach_get('material_index',mi)
    nl=len(me.loops);vi=np.zeros(nl,np.int32);me.loops.foreach_get('vertex_index',vi)
    co=np.zeros(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3)[vi]
    no=np.zeros(nl*3,np.float32);me.corner_normals.foreach_get('vector',no);no=no.reshape(-1,3)
    uvs=np.zeros(nl*2,np.float32)
    if uv in me.uv_layers: me.uv_layers[uv].data.foreach_get('uv',uvs)
    uvs=uvs.reshape(-1,2);A=[co[:,[0,2,1]]*[1,1,-1],no[:,[0,2,1]]*[1,1,-1],uvs]
    if quilt:
        q=np.zeros(len(me.vertices)*3,np.float32);me.attributes['quilt'].data.foreach_get('vector',q);A.append(q.reshape(-1,3)[vi]);q=q.copy();me.attributes['seam'].data.foreach_get('vector',q);A.append(q.reshape(-1,3)[vi])
    A=np.concatenate(A,1).astype(np.float32);return A,lt.reshape(-1,3),mi
def write(name,A,T,**k):
    K=np.round(A*np.array([2e4]*3+[3e2]*3+[3e4]*2+[1e4]*(A.shape[1]-8))).astype(np.int64)
    idx=T.ravel();U,first,inv=np.unique(K[idx],axis=0,return_index=True,return_inverse=True)
    V=A[idx][first];I=inv.reshape(-1).astype(np.uint32);t=I.reshape(-1,3);t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])]
    V.astype(np.float32).tofile(f'{out}/{name}.v');t.tofile(f'{out}/{name}.i');meta.append(dict(name=name,nv=len(V),nt=len(t),stride=A.shape[1],**k));print('LOG',name,len(V),len(t),flush=True)
O=bpy.data.objects
for o in O:
    if o.type!='MESH': continue
    if o.name.startswith('int__'):
        A,T,mi=grab(o,True)
        for m in np.unique(mi): write(f"{o.name}__{o.data.materials[m].name}",A,T[mi==m],file='int',group=o.name.split('__')[1],mat=o.data.materials[m].name)
    elif '__' in o.name: A,T,mi=grab(o);g,c=o.name.split('__');write(o.name,A,T,file='ext',group=g,mat=c)
    elif o.name in('room','lamps','lampbox'): A,T,mi=grab(o);write(o.name,A,T,file='room',group='room',mat=o.name)
# 轮心
r=O['body__rubber'];P=np.array([v.co[:] for v in r.data.vertices]);W=[]
for sx in(1,-1):
    for sy in(-1,1):
        q=P[(P[:,0]*sx>0)&(P[:,1]*sy>0)];lo,hi=q.min(0),q.max(0);c=(lo+hi)/2;W.append([float(c[0]),float(c[2]),float(-c[1]),float((hi[2]-lo[2])/2),float((hi[0]-lo[0])/2)])
# 射线代理
def proxy(name,objs,target,skip=()):
    bm=bmesh.new()
    for o in objs:
        if any(s in o.name for s in skip): continue
        bm.from_mesh(o.data)
    me=bpy.data.meshes.new('px');bm.to_mesh(me);bm.free();me.materials.clear();o=bpy.data.objects.new('px',me);bpy.context.scene.collection.objects.link(o)
    n=sum(len(p.vertices)-2 for p in me.polygons)
    if n>target:
        m=o.modifiers.new('d','DECIMATE');m.ratio=target/n;bpy.context.view_layer.update();me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));o.data=me
    A,T,_=grab(o,uv='-');write('px_'+name,A,T,file='proxy',group=name,mat='proxy');bpy.data.objects.remove(o)
E=[o for o in O if o.type=='MESH' and '__' in o.name and not o.name.startswith('int__')]
proxy('body',[o for o in E if o.name.startswith('body__')],15000,('lampin','drl','lampred'))
proxy('doorFL',[o for o in E if o.name.startswith('doorFL__')],1500);proxy('doorRL',[o for o in E if o.name.startswith('doorRL__')],1500)
proxy('cabin',[O['int__cabin']],14000);proxy('doorFLi',[O['int__doorFL']],1500);proxy('doorRLi',[O['int__doorRL']],1500)
json.dump(dict(meshes=meta,wheels=W),open(f'{out}/meta.json','w'))
