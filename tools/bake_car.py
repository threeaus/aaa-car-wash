"""多车烘焙：python -- <scene_车.blend> <meta 源目录> <车> <输出目录> <ao|floor|int|intx|inty|intz|envi> [采样倍率]
内饰类目标把驾驶门与后备箱盖摆成打开姿态：玩家洗内饰时就是这个光照"""
import bpy,sys,time,math,json
import numpy as np
from mathutils import Vector,Matrix
src,md,car,out,which=sys.argv[sys.argv.index('--')+1:][:5];Q=float(sys.argv[sys.argv.index('--')+6]) if len(sys.argv)>sys.argv.index('--')+6 else 1
T=time.time();bpy.ops.wm.open_mainfile(filepath=src);sc=bpy.context.scene;O=bpy.data.objects;M=json.load(open(f'{md}/meta_{car}.json'))
sc.render.engine='CYCLES';pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='METAL';pr.get_devices()
for d in pr.devices: d.use=True
sc.cycles.device='GPU';sc.cycles.use_denoising=False;sc.cycles.max_bounces=6;sc.cycles.caustics_reflective=False;sc.cycles.caustics_refractive=False;sc.cycles.sample_clamp_indirect=8
bake=sc.render.bake
whl=[o for o in O if o.name.startswith('whl_')];inn=[o for o in O if o.name.startswith('int__')];ext=[o for o in O if o.type=='MESH' and '__' in o.name and o not in whl and o not in inn]
PA={'sedan':(.010,.018,.05),'suv':(.03,.045,.035),'sport':(.055,.050,.062)}[car]
for n,c,m,ro in(('paintA',PA,.0,.3),('paintB',(.42,.43,.45),.3,.35),('chrome',(.8,.8,.8),1,.12),('gloss',(.01,)*3,0,.1),('matte',(.02,)*3,0,.6),('rubber',(.02,)*3,0,.8),('rim',(.5,)*3,1,.25),('mirror',(.9,)*3,1,.02),('lens',(.5,.5,.5),.8,.05)):
    for q in bpy.data.materials:
        if q.name.split('.')[0]==n and q.use_nodes and any(m_==q for o in ext+whl for m_ in o.data.materials):
            q.node_tree.nodes.clear();b=q.node_tree.nodes.new('ShaderNodeBsdfPrincipled');u=q.node_tree.nodes.new('ShaderNodeOutputMaterial');q.node_tree.links.new(b.outputs[0],u.inputs[0]);b.inputs['Base Color'].default_value=(*c,1);b.inputs['Metallic'].default_value=m;b.inputs['Roughness'].default_value=ro
# 内饰材质统一成纯漫反射近似：只需要正确的反弹颜色
COL={'sedan':dict(leatherA=(.36,.115,.030),leatherB=(.012,.017,.032)),'suv':dict(leatherA=(.16,.020,.018),leatherB=(.018,.017,.016),headliner=(.30,.28,.25)),'sport':dict(leatherA=(.42,.52,.02),leatherB=(.016,.016,.018),headliner=(.03,.03,.032))}[car]
BASE=dict(leatherA=(.3,.1,.03),leatherB=(.015,.016,.02),suede=(.03,.03,.032),wood=(.10,.035,.012),carbon=(.015,)*3,plastic=(.025,)*3,rubber=(.018,)*3,chrome=(.5,.5,.52),piano=(.008,)*3,carpet=(.030,.036,.055),piping=(.4,.2,.1),headliner=(.06,.063,.075),screen=(.01,)*3,gauge=(.01,)*3,belt=(.013,)*3,decal=(.03,)*3)
if car!='sedan': BASE['carpet']=(.03,.03,.032)
for q in {m for o in inn for m in o.data.materials if m}:
    q.use_nodes=True;nt=q.node_tree;nt.nodes.clear();b=nt.nodes.new('ShaderNodeBsdfPrincipled');u=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(b.outputs[0],u.inputs[0]);n=q.name.split('.')[0]
    b.inputs['Base Color'].default_value=(*COL.get(n,BASE.get(n,(.05,)*3)),1);b.inputs['Metallic'].default_value=0;b.inputs['Roughness'].default_value=.6;b.name='Principled BSDF'
def hide(L):
    for o in L: o.hide_render=True
def cls(o): return o.name.split('__')[1]
glass=[o for o in ext if cls(o) in('glass','lampglass','lens')]
def openup():
    for g,h in M['hinge'].items():
        X=Matrix.Translation(h['o'])@Matrix.Rotation(math.radians(h['deg']),4,Vector(h['axis']))@Matrix.Translation(-Vector(h['o']))
        for o in ext+inn:
            if o.name.startswith(g+'__') or o.name=='int__'+g: o.matrix_world=X@o.matrix_world
def target(objs,w,h):
    im=bpy.data.images.new('bk',w,h,float_buffer=True,alpha=False);im.colorspace_settings.name='Non-Color' if which=='ao' else im.colorspace_settings.name
    seen=set()
    for o in objs:
        o.data.uv_layers.active=o.data.uv_layers['uv1'];o.data.uv_layers['uv1'].active_render=True
        for m in o.data.materials:
            if m in seen or m is None: continue
            seen.add(m);nt=m.node_tree;n=nt.nodes.new('ShaderNodeTexImage');n.image=im;nt.nodes.active=n;n.select=True
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0];return im
def save(im,name):
    a=np.zeros(im.size[0]*im.size[1]*4,np.float32);im.pixels.foreach_get(a);np.save(f'{out}/{name}.npy',a.reshape(im.size[1],im.size[0],4)[:,:,:3].astype(np.float16));print('LOG',car,name,round(time.time()-T,1),'mean',a.reshape(-1,4).mean(0).round(3),flush=True)
def cabin_lights():
    C_=M['cabin'];zf,zr,yb,yr,wx=C_['floor_z'],C_['roof_in_z'],C_['firewall_y'],C_['rear_y'],C_['x_in'];B=M['trunk_bay'];front=B['y'][0]<-1
    def area(loc,sx,sy,w,col,rot=(0,0,0),to=None):
        l=bpy.data.lights.new('a','AREA');l.shape='RECTANGLE';l.size=sx;l.size_y=sy;l.energy=w;l.color=col;o=bpy.data.objects.new('a',l);o.location=loc;o.rotation_euler=rot;sc.collection.objects.link(o)
        if to: o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    dz=zr-1.43;C=(.93,.97,1);ym=(yb+min(yr,1.5))/2
    # 主光：驾驶侧前上方的大柔光窗；副光从另一侧后方；顶灯只补暖色
    area((2.55,-1.15,2.15+dz),1.5,1.1,330,C,to=(-.1,ym-.1,zf+.5));area((-1.9,ym+1.7,2.3+dz),1.2,.9,95,C,to=(0,ym+.25,zf+.5));area((2.5,ym+.6,1.5+dz),1.1,1.1,70,C,to=(0,ym,zf+.4))
    W=(1,.90,.76)
    if car=='sport': area((0,-.35,zr-.03),.30,.14,4.,W);area((0,.1,zr-.04),.3,.1,2.,W);area((0,yb-.3,1.9),1.1,.5,60,C,to=(0,ym,zf+.35))
    else:
        area((0,yb+.8,zr-.09),.34,.14,4.2,W);area((0,min(yr,1.5)-.55,zr-.09),.34,.14,5.0,W)
    for x in(-.44,.44): area((x,yb+.17,zf+.38),.22,.10,1.0,W,(.35,0,0))
    # 后备箱：开盖后来自车库的顶光
    bx=(B['x'][0]+B['x'][1])/2;by=(B['y'][0]+B['y'][1])/2
    if car=='suv': area((-.3,B['y'][1]+1.5,2.0),1.3,1.1,170,C,to=(0,by,1.0))
    else: area((bx,by+(-.9 if front else .9),2.35),1.3,.9,120,C,to=(bx,by,B['z'][0]+.2));area((bx,by+(-1.6 if front else 1.7),1.2),1.2,.7,45,C,to=(bx,by+(.3 if front else -.3),1.25))
    O['lamps'].data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=46
if which=='ao':
    hide(inn+glass);hide([O['room'],O['lamps'],O['lampbox']]);W=[o for o in ext if 'uv1' in o.data.uv_layers and cls(o) not in('lampglass','lampred','lampin','drl')]
    for o in W: o.hide_render=False
    sc.world.light_settings.distance=.55;im=target(W,2048,2048);sc.cycles.samples=int(64*Q);bake.margin=6;bpy.ops.object.bake(type='AO');save(im,'ext_ao')
elif which=='floor':
    hide(inn);im=target([O['floor']],768,1024);sc.cycles.samples=int(384*Q);bake.use_pass_color=False;bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'});save(im,'floor_light')
elif which=='envi':
    openup();hide(glass);cabin_lights();cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);sc.collection.objects.link(co);sc.camera=co;cam.type='PANO';cam.panorama_type='EQUIRECTANGULAR';cam.clip_start=.02
    C_=M['cabin'];co.location={'sedan':(0,-.10,1.02),'suv':(0,-.05,1.45),'sport':(0,-.33,.86)}[car];w=1024;co.rotation_euler=(math.pi/2,0,math.pi)
    sc.render.resolution_x=w;sc.render.resolution_y=w//2;sc.cycles.samples=int(512*Q);sc.cycles.use_denoising=True;sc.view_settings.view_transform='Raw';sc.render.image_settings.file_format='OPEN_EXR';sc.render.image_settings.color_depth='32';sc.render.filepath=f'{out}/{which}.exr';bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(f'{out}/{which}.exr');im.colorspace_settings.name='Non-Color';save(im,which)
else:
    openup();hide(glass);cabin_lights();d=which[3:];R=2048 if not d else 1024
    if d:
        ax={'x':(1,0,0),'y':(0,0,1),'z':(0,-1,0)}[d]
        for m in {m for o in inn for m in o.data.materials if m}:
            nt=m.node_tree;g=nt.nodes.new('ShaderNodeNewGeometry');a=nt.nodes.new('ShaderNodeVectorMath');a.operation='ADD';a.inputs[1].default_value=[.5*k for k in ax];n=nt.nodes.new('ShaderNodeVectorMath');n.operation='NORMALIZE'
            nt.links.new(g.outputs['Normal'],a.inputs[0]);nt.links.new(a.outputs[0],n.inputs[0]);nt.links.new(n.outputs[0],nt.nodes['Principled BSDF'].inputs['Normal'])
    im=target(inn,R,R);sc.cycles.samples=int((256 if not d else 384)*Q);bake.margin=14 if not d else 7;bake.use_pass_color=False
    bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'});save(im,'int_light'+d)
