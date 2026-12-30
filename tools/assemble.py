"""整车 + 内饰 + 房间装配，生成内饰/房间的光照图 UV -> scene.blend"""
import bpy,sys,math,bmesh,os
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.dont_write_bytecode=True
import int_scene as I,room as RM
ext,sdf,uph,out=sys.argv[sys.argv.index('--')+1:][:4]
bpy.ops.wm.open_mainfile(filepath=ext)
I.build(sdf,uph);I.shell()
bpy.context.view_layer.update()
G={}
for o in list(bpy.data.objects):
    if o.type=='MESH' and 'group' in o: G.setdefault(o['group'],[]).append(o)
res=[];NP=0  # NP：软包部件编号
for g,L in G.items():
    dg=bpy.context.evaluated_depsgraph_get()
    for o in L:
        if o.modifiers:
            me=bpy.data.meshes.new_from_object(o.evaluated_get(dg));o.modifiers.clear();o.data=me
        if 'quilt' not in o.data.attributes:
            a=o.data.attributes.new('quilt','FLOAT_VECTOR','POINT');a=o.data.attributes.new('seam','FLOAT_VECTOR','POINT');a.data.foreach_set('vector',np.full(len(o.data.vertices)*3,.2,np.float32))
        # 焊死法线：join 后保持自定义法线
        n=np.zeros(len(o.data.loops)*3,np.float32);o.data.corner_normals.foreach_get('vector',n);o.data.normals_split_custom_set(n.reshape(-1,3).tolist())
        if 'uph' not in o:
            while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
            o.data.uv_layers.new(name='uv1')
        o.data.attributes.new('uph','FLOAT','FACE').data.foreach_set('value',np.full(len(o.data.polygons),float('uph' in o and (NP:=NP+1)),np.float32))
    bpy.ops.object.select_all(action='DESELECT')
    for o in L: o.select_set(True)
    bpy.context.view_layer.objects.active=L[0];bpy.ops.object.join();o=L[0];o.name='int__'+g;o.data.name=o.name
    o['int']=1;res.append(o)
    print('LOG',o.name,sum(len(p.vertices)-2 for p in o.data.polygons),[m.name for m in o.data.materials])
def unwrap(L,name,ang,margin,scale=None):
    bpy.ops.object.select_all(action='DESELECT')
    # 软包 UV 本来就是规整的整块；自动展开会误伤其中一部分面，拆出几百个不足 1 像素的碎岛、烘出黑三角。
    # 所以每个部件用一块等面积矩形占位参加打包，之后把整块按矩形的位姿贴回去
    parts=[];qv=[];qu=[]
    for oi,o in enumerate(L):
        if 'uph' not in o.data.attributes: continue
        me=o.data;n=len(me.polygons);k=np.zeros(n,np.float32);me.attributes['uph'].data.foreach_get('value',k);ls=np.zeros(n,np.int32);me.polygons.foreach_get('loop_start',ls);ar=np.zeros(n,np.float32);me.polygons.foreach_get('area',ar);u=np.zeros(len(me.loops)*2,np.float32);me.uv_layers[name].data.foreach_get('uv',u);u=u.reshape(-1,2)
        for i in np.unique(k[k>.5]):
            t=np.where(k==i)[0];lp=(ls[t][:,None]+np.arange(3)).ravel();lo,hi=u[lp].min(0),u[lp].max(0);w,h=hi-lo;z=(ar[t].sum()/(w*h))**.5;parts.append((oi,lp,lo,hi,u[lp].copy()));qu+=[(lo[0],lo[1]),(hi[0],lo[1]),(hi[0],hi[1]),(lo[0],hi[1])];qv+=[(0,0,0),(w*z,0,0),(w*z,h*z,0),(0,h*z,0)]
    px=None
    if parts:
        me=bpy.data.meshes.new('px');me.from_pydata([tuple(map(float,v)) for v in qv],[],[tuple(range(i*4,i*4+4)) for i in range(len(parts))]);me.uv_layers.new(name=name).data.foreach_set('uv',np.array(qu,np.float32).ravel());px=bpy.data.objects.new('px',me);bpy.context.scene.collection.objects.link(px)
    S=L+([px] if px else [])
    for o in S: o.select_set(True);o.data.uv_layers.active=o.data.uv_layers[name]
    bpy.context.view_layer.objects.active=L[0];bpy.ops.object.mode_set(mode='EDIT');bpy.context.tool_settings.mesh_select_mode=(False,False,True);bpy.ops.mesh.select_all(action='DESELECT');bpy.ops.object.mode_set(mode='OBJECT')
    def pick(q):
        for o in S:
            k=np.ones(len(o.data.polygons),bool)
            if o is px: k[:]=q
            elif 'uph' in o.data.attributes: u=np.zeros(len(k),np.float32);o.data.attributes['uph'].data.foreach_get('value',u);k=u<.5
            o.data.polygons.foreach_set('select',k);o.data.update()
    pick(False);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(ang),island_margin=0,area_weight=.6,correct_aspect=False,scale_to_bounds=False);bpy.ops.object.mode_set(mode='OBJECT');pick(True);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM',rotate=True,margin_method='FRACTION',margin=margin,shape_method='CONCAVE');bpy.ops.object.mode_set(mode='OBJECT')
    if px:
        c=np.zeros(len(parts)*8,np.float32);px.data.uv_layers[name].data.foreach_get('uv',c);c=c.reshape(-1,4,2)
        for oi in {p[0] for p in parts}:
            d=L[oi].data.uv_layers[name].data;u=np.zeros(len(d)*2,np.float32);d.foreach_get('uv',u);u=u.reshape(-1,2)
            for i,(oj,lp,lo,hi,u0) in enumerate(parts):
                if oj==oi: t=(u0-lo)/(hi-lo);u[lp]=c[i,0]+t[:,:1]*(c[i,1]-c[i,0])+t[:,1:]*(c[i,3]-c[i,0])
            d.foreach_set('uv',u.ravel())
        bpy.data.objects.remove(px)
    a=b=0
    for o in L:
        u=np.zeros(len(o.data.loops)*2,np.float32);o.data.uv_layers[name].data.foreach_get('uv',u);u=u.reshape(-1,2)
        for p in o.data.polygons:
            q=u[p.loop_start:p.loop_start+p.loop_total];a+=abs(np.sum(q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1)))/2;b+=p.area
    print('LOG uv',name,L[0].name,'fill',round(float(a),3),'area',round(b,1),flush=True)
unwrap(res,'uv1',66,.0016)
r,l,f=RM.build()
while r.data.uv_layers: r.data.uv_layers.remove(r.data.uv_layers[0])
r.data.uv_layers.new(name='uv1');unwrap([r],'uv1',60,.0012)
f.data.uv_layers.new(name='uv1');u=f.data.uv_layers['uv1'].data
for k,lp in enumerate(f.data.loops):
    v=f.data.vertices[lp.vertex_index].co;u[k].uv=((v.x-RM.X0)/(RM.X1-RM.X0),(v.y-RM.Y0)/(RM.Y1-RM.Y0))
bpy.context.scene.world=bpy.data.worlds.new('w')
bpy.ops.wm.save_as_mainfile(filepath=out);print('LOG saved')
