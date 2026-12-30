"""分目标烘焙：python -- scene.blend outdir <ao|int|room|floor|envx|envi>"""
import bpy,sys,time,math
import numpy as np
from mathutils import Vector
src,out,which=sys.argv[sys.argv.index('--')+1:][:3];Q=float(sys.argv[-1]) if len(sys.argv[sys.argv.index('--')+1:])>3 else 1
T=time.time();bpy.ops.wm.open_mainfile(filepath=src);sc=bpy.context.scene;O=bpy.data.objects
sc.render.engine='CYCLES';pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='METAL';pr.get_devices()
for d in pr.devices: d.use=True
sc.cycles.device='GPU';sc.cycles.use_denoising=False;sc.cycles.max_bounces=5;sc.cycles.caustics_reflective=False;sc.cycles.caustics_refractive=False;sc.cycles.sample_clamp_indirect=8
bake=sc.render.bake
ext=[o for o in O if o.type=='MESH' and '__' in o.name and not o.name.startswith('int__')];inn=[o for o in O if o.name.startswith('int__')]
for n,c,m,ro in(('paintA',(.010,.018,.05),.0,.3),('paintB',(.42,.43,.45),.3,.35),('chrome',(.8,.8,.8),1,.08),('gloss',(.01,)*3,0,.1),('matte',(.02,)*3,0,.6),('rubber',(.02,)*3,0,.8),('rim',(.5,)*3,1,.25),('mirror',(.9,)*3,1,.02),('lens',(.5,.5,.5),.8,.05)):
    q=bpy.data.materials.get(n)
    if q: b=q.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Metallic'].default_value=m;b.inputs['Roughness'].default_value=ro
def hide(L): 
    for o in L: o.hide_render=True
glass=[o for o in ext if o.name.split('__')[1] in('glass','lampglass','lens')]
def target(objs,w,h):
    im=bpy.data.images.new('bk',w,h,float_buffer=True,alpha=False);im.colorspace_settings.name='Non-Color' if which=='ao' else im.colorspace_settings.name
    seen=set()
    for o in objs:
        o.data.uv_layers.active=o.data.uv_layers['uv1'];o.data.uv_layers['uv1'].active_render=True
        for m in o.data.materials:
            if m in seen: continue
            seen.add(m);nt=m.node_tree;n=nt.nodes.new('ShaderNodeTexImage');n.image=im;nt.nodes.active=n;n.select=True
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0];return im
def save(im,name):
    a=np.zeros(im.size[0]*im.size[1]*4,np.float32);im.pixels.foreach_get(a);np.save(f'{out}/{name}.npy',a.reshape(im.size[1],im.size[0],4)[:,:,:3].astype(np.float16));print('LOG',name,round(time.time()-T,1),'mean',a.reshape(-1,4).mean(0),flush=True)
def cabin_lights():
    def area(loc,sx,sy,w,col,rot=(0,0,0),to=None):
        l=bpy.data.lights.new('a','AREA');l.shape='RECTANGLE';l.size=sx;l.size_y=sy;l.energy=w;l.color=col;o=bpy.data.objects.new('a',l);o.location=loc;o.rotation_euler=rot;sc.collection.objects.link(o)
        if to: o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    # 主光：驾驶侧前上方的大柔光窗，透过侧窗与风挡斜射进来；顶灯只做暖色补光
    C=(.93,.97,1);area((2.35,-1.15,2.15),1.5,1.1,330,C,to=(-.1,.15,.7));area((-1.9,1.9,2.3),1.2,.9,90,C,to=(0,.5,.7))
    W=(1,.90,.76);area((0,-.22,1.335),.34,.14,4.2,W);area((0,.80,1.335),.34,.14,5.0,W)
    for x in(-.44,.44): area((x,-.86,.60),.22,.10,1.0,W,(.35,0,0));area((x,.36,.40),.22,.06,.7,W,(-.5,0,0))
    O['lamps'].data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=46
if which=='ao':
    hide(inn+glass);hide([O['room'],O['lamps'],O['lampbox']]);W=[o for o in ext if 'uv1' in o.data.uv_layers and o.name.split('__')[1] not in('lampglass','lampred','lampin','drl')]
    for o in W: o.hide_render=False
    sc.world.light_settings.distance=.55;im=target(W,2048,2048);sc.cycles.samples=int(64*Q);bake.margin=6;bpy.ops.object.bake(type='AO');save(im,'ext_ao')
elif which.startswith('int'):
    # int=基准辐照度；intx/y/z=着色法线朝三个世界轴（three 坐标）各偏一点后的辐照度，运行时据此让凹凸响应光的方向
    hide(glass);cabin_lights();d=which[3:];R=2048 if not d else 1024
    if d:
        ax={'x':(1,0,0),'y':(0,0,1),'z':(0,-1,0)}[d]
        for m in {m for o in inn for m in o.data.materials}:
            nt=m.node_tree;g=nt.nodes.new('ShaderNodeNewGeometry');a=nt.nodes.new('ShaderNodeVectorMath');a.operation='ADD';a.inputs[1].default_value=[.5*k for k in ax];n=nt.nodes.new('ShaderNodeVectorMath');n.operation='NORMALIZE'
            nt.links.new(g.outputs['Normal'],a.inputs[0]);nt.links.new(a.outputs[0],n.inputs[0]);nt.links.new(n.outputs[0],nt.nodes['Principled BSDF'].inputs['Normal'])
    im=target(inn,R,R);sc.cycles.samples=int((256 if not d else 384)*Q);bake.margin=14 if not d else 7;bake.use_pass_color=False
    bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'});save(im,'int_light'+d)
elif which=='room':
    hide(ext+inn);im=target([O['room']],2048,2048);sc.cycles.samples=int(256*Q);bake.margin=4
    bpy.ops.object.bake(type='COMBINED',pass_filter={'DIRECT','INDIRECT','DIFFUSE','EMIT','COLOR'});save(im,'room')
elif which=='floor':
    im=target([O['floor']],768,1024);sc.cycles.samples=int(384*Q);bake.use_pass_color=False;bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'});save(im,'floor_light')
else:
    cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);sc.collection.objects.link(co);sc.camera=co;cam.type='PANO';cam.panorama_type='EQUIRECTANGULAR';cam.clip_start=.02
    if which=='envx': O['lamps'].visible_camera=False;O['lampbox'].visible_camera=False;hide(ext+inn);co.location=(0,-.2,.95);w=1024
    else:
        hide(glass);cabin_lights()
        co.location=(0,-.10,1.02);w=1024
    co.rotation_euler=(math.pi/2,0,math.pi)   # 视线朝 -Y（车头）
    sc.render.resolution_x=w;sc.render.resolution_y=w//2;sc.cycles.samples=int(512*Q);sc.cycles.use_denoising=True
    sc.view_settings.view_transform='Raw';sc.render.image_settings.file_format='OPEN_EXR';sc.render.image_settings.color_depth='32';sc.render.filepath=f'{out}/{which}.exr';bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(f'{out}/{which}.exr');im.colorspace_settings.name='Non-Color';save(im,which)
