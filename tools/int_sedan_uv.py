"""uv1 展开：取自 assemble.py 的 unwrap（软包整块占位）"""
import bpy,math,os
import numpy as np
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
    # 顶棚、地毯、织带离镜头远，密度让给座椅/门板/仪表台
    bpy.ops.object.mode_set(mode='OBJECT');SC=dict(headliner=.55,carpet=.80,belt=.8,rubber=.85)
    for o in L:
        d=o.data.uv_layers[name].data;u=np.zeros(len(d)*2,np.float32);d.foreach_get('uv',u);u=u.reshape(-1,2);nm=[m.name.split('.')[0] for m in o.data.materials]
        for p in o.data.polygons:
            k=SC.get(nm[p.material_index])
            if k: u[p.loop_start:p.loop_start+p.loop_total]*=k
        d.foreach_set('uv',u.ravel())
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM',rotate=True,margin_method='FRACTION',margin=margin,shape_method=os.environ.get('SM','CONCAVE'),rotate_method=os.environ.get('RM','CARDINAL'));bpy.ops.object.mode_set(mode='OBJECT')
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
