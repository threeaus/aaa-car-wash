"""电脑版房间的展开、导出、烘焙。
Blender -b --python bake_pc.py -- prep  <room_pc.blend> <输出目录>
                               -- room|env <room_uv.blend> <输出目录> [倍率]
                               -- floor <room_uv.blend> <输出目录> <倍率> <车> <ext_车.blend> <轮子json>"""
import bpy,sys,math,time,json,os
import numpy as np
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:];what,src,out=a[:3];Q=float(a[3]) if len(a)>3 else 1;T=time.time();os.makedirs(out,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src);sc=bpy.context.scene;O=bpy.data.objects
def log(*k): print('LOG',round(time.time()-T,1),*k,flush=True)
EMI=('sky','warm','cool','wash','line','pit');SMALL=dict(ceil=.45,duct=.55,pipe=.4,dark=.8,anod=.7,rubber=.8,conc=.9)
def edit(sel):
    me=O['room'].data;me.polygons.foreach_set('select',sel);me.update()
def prep():
    o=O['room'];me=o.data
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name='uv1');names=[m.name[5:] for m in me.materials];mi=np.zeros(len(me.polygons),np.int32);me.polygons.foreach_get('material_index',mi);skip=np.isin(mi,[i for i,n in enumerate(names) if n in EMI])
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.context.tool_settings.mesh_select_mode=(False,False,True);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='DESELECT');bpy.ops.object.mode_set(mode='OBJECT');edit(~skip)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=0,area_weight=.3,correct_aspect=False,scale_to_bounds=False);log('smart');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();bpy.ops.object.mode_set(mode='OBJECT')
    uv=me.uv_layers['uv1'].data;u=np.zeros(len(uv)*2,np.float32);uv.foreach_get('uv',u);u=u.reshape(-1,2);lt=np.zeros(len(me.polygons),np.int32);me.polygons.foreach_get('loop_total',lt);k=np.array([SMALL.get(n,1.) for n in names],np.float32)[mi];k[skip]=0;u*=np.repeat(k,lt)[:,None];uv.foreach_set('uv',u.ravel());edit(~skip)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM',rotate=True,margin_method='FRACTION',margin=.0006,shape_method='AABB');bpy.ops.object.mode_set(mode='OBJECT')
    uv=me.uv_layers['uv1'].data;uv.foreach_get('uv',u.ravel());v=np.zeros(len(uv)*2,np.float32);uv.foreach_get('uv',v);v=v.reshape(-1,2);log('uv',v.min(0),v.max(0))
    bpy.ops.wm.save_as_mainfile(filepath=out+'/room_uv.blend');export()
def grab(o):
    me=o.data;me.calc_loop_triangles();n=len(me.loop_triangles);lt=np.zeros(n*3,np.int32);me.loop_triangles.foreach_get('loops',lt);mi=np.zeros(n,np.int32);me.loop_triangles.foreach_get('material_index',mi);nl=len(me.loops);vi=np.zeros(nl,np.int32);me.loops.foreach_get('vertex_index',vi)
    co=np.zeros(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3)[vi];no=np.zeros(nl*3,np.float32);me.corner_normals.foreach_get('vector',no);no=no.reshape(-1,3);uv=np.zeros(nl*2,np.float32)
    if 'uv1' in me.uv_layers: me.uv_layers['uv1'].data.foreach_get('uv',uv)
    return np.concatenate([co[:,[0,2,1]]*[1,1,-1],no[:,[0,2,1]]*[1,1,-1],uv.reshape(-1,2)],1).astype(np.float32),lt.reshape(-1,3),mi
def export():
    o=O['room'];m=o.modifiers.new('w','WEIGHTED_NORMAL');m.mode='FACE_AREA';m.weight=100;m.keep_sharp=True;bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.modifier_apply(modifier='w')
    raw=out+'/raw';os.makedirs(raw,exist_ok=True);meta=[]
    def write(name,mat,A,T):
        K=np.round(A*np.array([2e4]*3+[3e2]*3+[3e4]*2)).astype(np.int64);idx=T.ravel();U,first,inv=np.unique(K[idx],axis=0,return_index=True,return_inverse=True);V=A[idx][first];t=inv.reshape(-1).astype(np.uint32).reshape(-1,3);t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])]
        V.astype(np.float32).tofile(f'{raw}/{name}.v');t.tofile(f'{raw}/{name}.i');meta.append(dict(name=name,nv=len(V),nt=len(t),stride=8,file='room',group='room',mat=mat))
    A,L,mi=grab(O['room'])
    for i,m in enumerate(O['room'].data.materials): 
        if (mi==i).any(): write('room__'+m.name[5:],m.name[5:],A,L[mi==i])
    for n in('lamps','lampbox'): A,L,_=grab(O[n]);write(n,n,A,L)
    json.dump(dict(meshes=meta),open(raw+'/meta.json','w'));log('export',[(m['mat'],m['nt']) for m in meta])
def cyc(spp,b=6):
    sc.render.engine='CYCLES';pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='METAL';pr.get_devices()
    for d in pr.devices: d.use=True
    c=sc.cycles;c.device='GPU';c.use_denoising=False;c.samples=int(spp*Q);c.max_bounces=b;c.diffuse_bounces=b;c.caustics_reflective=False;c.caustics_refractive=False;c.sample_clamp_indirect=6;c.use_adaptive_sampling=False
def flat():
    """烘受光时一律按漫反射算，金属也留个反弹色"""
    for m in bpy.data.materials:
        if not m.use_nodes or 'Principled BSDF' not in m.node_tree.nodes: continue
        b=m.node_tree.nodes['Principled BSDF'];b.inputs['Metallic'].default_value=0;b.inputs['Roughness'].default_value=1;b.inputs['Specular IOR Level'].default_value=0
        if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value=0
def target(o,w,h):
    im=bpy.data.images.new('bk',w,h,float_buffer=True,alpha=False);im.colorspace_settings.name='Non-Color'
    for m in o.data.materials: nt=m.node_tree;n=nt.nodes.new('ShaderNodeTexImage');n.image=im;nt.nodes.active=n;n.select=True
    o.data.uv_layers.active=o.data.uv_layers['uv1'];bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;return im
def save(im,name):
    p=np.zeros(im.size[0]*im.size[1]*4,np.float32);im.pixels.foreach_get(p);p=p.reshape(im.size[1],im.size[0],4)[:,:,:3];np.save(f'{out}/{name}.npy',p.astype(np.float16));log(name,'mean',p.mean((0,1)),'max',p.max())
def clean(im,name):
    """借渲染器自带的降噪：把图贴在一块发光板上正交拍一张"""
    s=bpy.data.scenes.new('dn');w,h=im.size;me=bpy.data.meshes.new('p');k=h/w;me.from_pydata([(-.5,-.5*k,0),(.5,-.5*k,0),(.5,.5*k,0),(-.5,.5*k,0)],[],[(0,1,2,3)]);uv=me.uv_layers.new(name='u');[setattr(uv.data[i],'uv',q) for i,q in enumerate(((0,0),(1,0),(1,1),(0,1)))]
    m=bpy.data.materials.new('dn');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();t=nt.nodes.new('ShaderNodeTexImage');t.image=im;t.interpolation='Closest';e=nt.nodes.new('ShaderNodeEmission');q=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(t.outputs[0],e.inputs[0]);nt.links.new(e.outputs[0],q.inputs[0]);me.materials.append(m)
    o=bpy.data.objects.new('p',me);s.collection.objects.link(o);c=bpy.data.objects.new('c',bpy.data.cameras.new('c'));c.data.type='ORTHO';c.data.ortho_scale=max(1,k);c.location=(0,0,1);s.collection.objects.link(c);s.camera=c;s.world=bpy.data.worlds.new('dn')
    r=s.render;r.engine='CYCLES';r.resolution_x=w;r.resolution_y=h;s.cycles.device='GPU';s.cycles.samples=1;s.cycles.use_adaptive_sampling=False;s.cycles.pixel_filter_type='BOX';s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.denoising_input_passes='RGB';s.view_settings.view_transform='Raw';r.image_settings.file_format='OPEN_EXR';r.image_settings.color_depth='32';r.filepath=f'{out}/{name}.exr';bpy.ops.render.render(write_still=True,scene=s.name)
    d=bpy.data.images.load(f'{out}/{name}.exr');d.colorspace_settings.name='Non-Color';save(d,name)
if what=='prep': prep()
elif what=='export': export()
elif what=='room':
    cyc(64);flat();R=4096;im=target(O['room'],R,R);b=sc.render.bake;b.margin=5;b.use_pass_direct=b.use_pass_indirect=True;b.use_pass_color=False;log('bake');bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'});log('baked');save(im,'room_raw');clean(im,'room')
elif what=='floor':
    car,ext,wj=a[4:7]
    with bpy.data.libraries.load(ext) as (f,t): t.objects=[n for n in f.objects if '__' in n]
    for o in t.objects:
        if o: sc.collection.objects.link(o);o.hide_render=o.name.split('__')[1] in('glass','lampglass','lens')
    PA={'sedan':(.010,.018,.05),'suv':(.03,.045,.035),'sport':(.055,.050,.062)}[car]
    for n,c in(('paintA',PA),('paintB',(.42,.43,.45)),('chrome',(.6,.6,.6)),('gloss',(.01,)*3),('matte',(.02,)*3),('mirror',(.6,)*3)):
        q=bpy.data.materials.get(n)
        if q: q.use_nodes=True;nt=q.node_tree;nt.nodes.clear();b=nt.nodes.new('ShaderNodeBsdfDiffuse');u=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(b.outputs[0],u.inputs[0]);b.inputs['Color'].default_value=(*c,1)
    for w in json.load(open(wj))[car]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=w['r'],depth=w['w']*2*.92,location=(w['c'][0],-w['c'][2],w['c'][1]),rotation=(0,math.pi/2,0));m=bpy.data.materials.get('matte');bpy.context.object.data.materials.append(m)
    cyc(72);flat();im=target(O['floor'],2048,2784);b=sc.render.bake;b.margin=2;b.use_pass_color=False;log('bake');bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'});clean(im,'floor_'+car)
elif what=='env':
    cyc(96,8);sc.cycles.use_denoising=True;O['lamps'].visible_camera=False;O['lampbox'].visible_camera=False;cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);sc.collection.objects.link(co);sc.camera=co;cam.type='PANO';cam.panorama_type='EQUIRECTANGULAR';cam.clip_start=.02;co.location=(0,-.2,.95);co.rotation_euler=(math.pi/2,0,math.pi)
    # 地面映着灯：灯阵在地上的倒影由着色器补，全景里不留，免得车身下半截出现两份
    r=sc.render;r.resolution_x=4096;r.resolution_y=2048;sc.view_settings.view_transform='Raw';r.image_settings.file_format='OPEN_EXR';r.image_settings.color_depth='32';r.filepath=f'{out}/env.exr';bpy.ops.render.render(write_still=True);im=bpy.data.images.load(f'{out}/env.exr');im.colorspace_settings.name='Non-Color';save(im,'env')
log('done')
