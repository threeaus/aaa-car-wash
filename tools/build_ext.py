"""外观模型流水线：导入 -> 归一到米 -> 修正错位车轮 -> 分组 -> 去除不可见面 -> 脏污图集 UV2 -> 导出 blend"""
import bpy,bmesh,sys,time,math,random
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SRC,OUT=sys.argv[sys.argv.index('--')+1:][:2]
T=time.time()
def log(*a): print('LOG',round(time.time()-T,1),*a,flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
S=2.7;GZ=0.733
CLS={'primary_paint':'paintA','secondary_paint':'paintB','ext_chrome':'chrome','ext_gloss':'gloss','ext_matte':'matte','windshield1':'glass',
'mirror_glass':'mirror','light_glass':'lens','extra_light_glass':'lens','brake_light_glass':'lensred','hdlight_inner_glass':'lampglass','tailinght_inner_glass':'lampred',
'tailight_red_strip':'lampred','ext_light':'lampin','headlight_beam':'lampin','hdlight_inner_chrome':'lampin','tailight_int_chrome':'lampin','small_light':'drl',
'wheel_rubber':'rubber','rim':'rim','brake':'brake','int_blocking':'int'}
def part(i):
    if 39<=i<=51: return 'doorRL'       # +X 后门
    if 52<=i<=63 or i==112: return 'body'
    if 82<=i<=99: return 'doorFL'       # +X 前门
    return 'body'
drop={39:0}
objs=[]
for o in list(bpy.data.objects):
    if o.type!='MESH': continue
    i=int(o.name.split('.')[1]) if '.' in o.name else 0
    c=CLS[o.data.materials[0].name.replace('_shad','')]
    if c=='int': bpy.data.objects.remove(o);continue
    if i==129: bpy.data.objects.remove(o);continue
    me=o.data;mw=o.matrix_world.copy()
    dz=0.0535 if 164<=i<=168 else 0
    for v in me.vertices: v.co=(mw@v.co)*S+Vector((0,0,GZ+dz))
    o.parent=None;o.matrix_world.identity()
    o['cls']=c;o['part']=part(i);objs.append(o)
for o in list(bpy.data.objects):
    if o.type!='MESH': bpy.data.objects.remove(o)
log('imported',len(objs))
# 面可见性：从面中心向外半球投射，用于剔除与 UV 权重
from collections import defaultdict
verts=[];polys=[]
for o in objs:
    b=len(verts);verts+=[tuple(v.co) for v in o.data.vertices];polys+=[tuple(b+k for k in p.vertices) for p in o.data.polygons]
n=len(verts);verts+=[(-9,-9,0),(9,-9,0),(9,9,0),(-9,9,0)];polys.append((n,n+1,n+2,n+3))
bvh=BVHTree.FromPolygons(verts,polys)
random.seed(1)
dirs=[]
for k in range(28):
    z=1-2*(k+.5)/28;r=math.sqrt(1-z*z);a=k*2.39996;dirs.append(Vector((r*math.cos(a),r*math.sin(a),z)))
mats={}
def mat(n):
    if n not in mats: mats[n]=bpy.data.materials.new(n)
    return mats[n]
tot=hid=0
for o in objs:
    me=o.data
    at=me.attributes.new('vis','FLOAT','FACE')
    gl=o['cls'] in('glass','lens')
    vis=[]
    for p in me.polygons:
        c=p.center;N=p.normal;h=0
        for d in dirs:
            for s in (1,-1) if gl else (1,):
                if d.dot(N)*s>0.05 and bvh.ray_cast(c+N*s*0.0025,d,6)[0] is None: h+=1
        vis.append(h/14)
    at.data.foreach_set('value',vis)
    # 邻域平滑：一整块岛只要有可见面就保留
    if o['part']=='body' and o['cls'] not in('glass','rubber','rim'):
        bm=bmesh.new();bm.from_mesh(me);lay=bm.faces.layers.float['vis']
        keep=set(f for f in bm.faces if f[lay]>0)
        for _ in range(2): keep|={g for f in list(keep) for e in f.edges for g in e.link_faces}
        dl=[f for f in bm.faces if f not in keep];hid+=sum(len(f.verts)-2 for f in dl)
        bmesh.ops.delete(bm,geom=dl,context='FACES');bm.to_mesh(me);bm.free()
    tot+=sum(len(p.vertices)-2 for p in me.polygons)
log('vis done; kept tris',tot,'removed',hid)
# 合并
groups=defaultdict(list)
for o in objs:
    if len(o.data.polygons): groups[(o['part'],o['cls'])].append(o)
    else: bpy.data.objects.remove(o)
res=[]
for (p,c),L in groups.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in L: o.select_set(True);o.data.materials.clear();o.data.materials.append(mat(c))
    bpy.context.view_layer.objects.active=L[0]; 
    if len(L)>1: bpy.ops.object.join()
    o=L[0];o.name=f'{p}__{c}';o.data.name=o.name
    me=o.data
    while len(me.uv_layers)>1: me.uv_layers.remove(me.uv_layers[-1])
    me.uv_layers[0].name='uv0';me.uv_layers.new(name='uv1');me.uv_layers.active=me.uv_layers['uv1']
    res.append(o);print('LOG  ',o.name,sum(len(q.vertices)-2 for q in me.polygons),round(sum(q.area for q in me.polygons),2))
CLEAN={'lampglass','lampred','lampin','drl'}
wash=[o for o in res if o['cls'] not in CLEAN]
bpy.ops.object.select_all(action='DESELECT')
for o in wash: o.select_set(True)
bpy.context.view_layer.objects.active=wash[0]
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(70),island_margin=0,area_weight=0.6,correct_aspect=False,scale_to_bounds=False)
bpy.ops.uv.average_islands_scale()
log('smart done')
# 低可见岛缩小
from bpy_extras import mesh_utils
nis=0
for o in wash:
    bm=bmesh.from_edit_mesh(o.data);uv=bm.loops.layers.uv['uv1'];lay=bm.faces.layers.float['vis']
    seen=set()
    for f0 in bm.faces:
        if f0 in seen: continue
        st=[f0];seen.add(f0);isl=[]
        while st:
            f=st.pop();isl.append(f)
            for l in f.loops:
                l2=l.link_loop_radial_next
                if l2 is l or l2.face in seen: continue
                if (l[uv].uv-l2.link_loop_next[uv].uv).length<1e-6 and (l.link_loop_next[uv].uv-l2[uv].uv).length<1e-6:
                    seen.add(l2.face);st.append(l2.face)
        nis+=1
        A=sum(f.calc_area() for f in isl);V=sum(f.calc_area()*f[lay] for f in isl)/max(A,1e-9)
        s=0.22 if V<0.03 else (0.5 if V<0.12 else 1.0)
        if o['cls'] in('matte','brake'): s=min(s,0.45)
        if o['cls'] in('rubber','rim'): s*=0.6
        if A<0.0004: s*=0.7
        if s<1:
            c=sum((l[uv].uv for f in isl for l in f.loops),Vector((0,0)))/sum(len(f.loops) for f in isl)
            for f in isl:
                for l in f.loops: l[uv].uv=c+(l[uv].uv-c)*s
    bmesh.update_edit_mesh(o.data)
log('islands',nis)
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM',rotate=True,margin_method='FRACTION',margin=0.0016,shape_method='CONCAVE')
bpy.ops.object.mode_set(mode='OBJECT')
log('packed')
a2=0;a3=0
for o in wash:
    me=o.data;uvl=me.uv_layers['uv1'].data
    for p in me.polygons:
        u=[uvl[k].uv for k in p.loop_indices]
        a2+=abs(sum(u[i-1].x*u[i].y-u[i].x*u[i-1].y for i in range(len(u))))/2;a3+=p.area
log('uv fill',round(a2,3),'area m2',round(a3,2))
for o in res:
    o.data.attributes.remove(o.data.attributes['vis'])
bpy.ops.wm.save_as_mainfile(filepath=OUT);log('saved')
