"""越野车内饰审看：材质近似运行时着色器 + 柔光窗；渲染站点/过渡中点/任意机位，可带道具。
用法: Blender -b --factory-startup --python int_suv_view.py -- <suv目录> <int.blend> <输出目录> <模式> [参数...]
模式: st [站点序号,..]  竖屏站点图 | mid 相邻站点中间点 | cam "x,y,z;x,y,z;fov;开合" .. | chk 几何净空与平滑检查 | json 写 stations.json
环境变量 PROPS=1 摆入 props_place.json；W=宽像素 SPP=采样"""
import bpy,sys,os,json,math,time
import numpy as np
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.dont_write_bytecode=True
from int_suv_stations import ST
SD,INT,OUT,MODE=sys.argv[sys.argv.index('--')+1:][:4];ARG=sys.argv[sys.argv.index('--')+5:];os.makedirs(OUT,exist_ok=True)
TX='/Volumes/ORICO/抖音小站-洗车模拟/game/trim/assets/';META=json.load(open(SD+'/meta.json'));W=int(os.environ.get('W',420));SPP=int(os.environ.get('SPP',40))
if MODE=='json': json.dump(ST,open(SD+'/stations.json','w'),ensure_ascii=False,indent=1);print('LOG stations',len(ST));sys.exit()
bpy.ops.wm.open_mainfile(filepath=SD+'/ext_suv.blend');O=bpy.data.objects;EXT=[o for o in O if o.type=='MESH']
with bpy.data.libraries.load(INT) as (a,b): b.objects=[n for n in a.objects if n.startswith('int__')]
INN=list(b.objects)
for o in INN: bpy.context.scene.collection.objects.link(o)
PR=[]
if os.environ.get('PROPS'):
    with bpy.data.libraries.load(SD+'/../props/props_suv.blend') as (a,b): b.objects=list(a.objects)
    src={o.name:o for o in b.objects if o.type=='MESH'}
    for p in json.load(open(SD+'/props_place.json')):
        o=src['prop__'+p['id']].copy();bpy.context.scene.collection.objects.link(o);o.matrix_world=Matrix.Translation(p['pos'])@Quaternion(p['quat']).to_matrix().to_4x4()@Matrix.Scale(p['scale'],4);o['zone']=p['zone'];o['at']=p.get('attach','');o['m0']=[x for r in o.matrix_world for x in r];PR.append(o)
def img(n,nc=True):
    i=bpy.data.images.load(n,check_existing=True)
    if nc: i.colorspace_settings.name='Non-Color'
    return i
class N:
    """节点表达式小工具"""
    def __init__(s,m): m.use_nodes=True;s.t=m.node_tree;s.b=s.t.nodes['Principled BSDF']
    def n(s,k,**p):
        x=s.t.nodes.new(k)
        for a,b in p.items(): setattr(x,a,b)
        return x
    def l(s,a,b): s.t.links.new(a,b) if hasattr(a,'links') else setattr(b,'default_value',a)
    def m(s,op,a,b=None,c=None):
        x=s.n('ShaderNodeMath',operation=op)
        for i,v in enumerate((a,b,c)):
            if v is not None: s.l(v,x.inputs[i])
        return x.outputs[0]
    def vm(s,op,a,k):
        x=s.n('ShaderNodeVectorMath',operation=op);s.l(a,x.inputs[0]);s.l(k,x.inputs[3 if op=='SCALE' else 1]);return x.outputs[0]
    def attr(s,n): return s.n('ShaderNodeAttribute',attribute_name=n)
    def mix(s,f,a,b):
        x=s.n('ShaderNodeMix',data_type='RGBA');s.l(f,x.inputs[0]);s.l(a,x.inputs[6]);s.l(b,x.inputs[7]);return x.outputs[2]
    def bump(s,h,d,st=1.,nrm=None):
        x=s.n('ShaderNodeBump');s.l(h,x.inputs['Height']);x.inputs['Distance'].default_value=d;x.inputs['Strength'].default_value=st
        if nrm: s.l(nrm,x.inputs['Normal'])
        return x.outputs[0]
def tex(q,f,sc,uph=False):
    """盒投影 + 软包裁片坐标"""
    g=q.n('ShaderNodeTexCoord');t=q.n('ShaderNodeTexImage',image=img(f),projection='BOX');t.projection_blend=.2;q.l(q.vm('SCALE',g.outputs['Object'],sc),t.inputs[0])
    if not uph: return t.outputs[0]
    u=q.n('ShaderNodeTexImage',image=img(f));q.l(q.vm('SCALE',q.attr('quilt').outputs['Vector'],sc),u.inputs[0]);k=q.m('GREATER_THAN',q.attr('uph').outputs['Fac'],.5);return q.mix(k,t.outputs[0],u.outputs[0])
def leather(m,col,thc):
    q=N(m);b=q.b;h=tex(q,TX+'leather_n.jpg',9.1,True);s=q.n('ShaderNodeSeparateColor');q.l(h,s.inputs[0]);E=q.n('ShaderNodeSeparateXYZ');q.l(q.attr('seam').outputs['Vector'],E.inputs[0]);Q=q.n('ShaderNodeSeparateXYZ');q.l(q.attr('quilt').outputs['Vector'],Q.inputs[0]);SP=.0068;th=0;gr=0
    for d,c in((E.outputs[0],Q.outputs[1]),(E.outputs[1],Q.outputs[0])):
        d=q.m('ABSOLUTE',d);a=q.m('MULTIPLY',q.m('ABSOLUTE',q.m('SUBTRACT',q.m('FRACT',q.m('DIVIDE',c,SP)),.5)),SP);x=q.m('MAXIMUM',q.m('SUBTRACT',a,.0020),0.);y=q.m('SUBTRACT',d,.0050);r=q.m('SQRT',q.m('ADD',q.m('MULTIPLY',x,x),q.m('MULTIPLY',y,y)))
        k=q.n('ShaderNodeMapRange');q.l(r,k.inputs[0]);k.inputs[1].default_value=.0008;k.inputs[2].default_value=.0005;th=q.m('MAXIMUM',th,k.outputs[0]);z=q.m('DIVIDE',d,.0021);gr=q.m('MAXIMUM',gr,q.m('EXPONENT',q.m('MULTIPLY',q.m('MULTIPLY',z,z),-1.)))
    n=q.bump(s.outputs[2],.0006,.55);n=q.bump(q.m('ADD',q.m('MULTIPLY',gr,-1.),q.m('MULTIPLY',th,.45)),.0020,1.,n);q.l(n,b.inputs['Normal']);c=q.mix(q.m('MULTIPLY',gr,.75),(*col,1),(col[0]*.15,col[1]*.15,col[2]*.15,1));q.l(q.mix(th,c,(*thc,1)),b.inputs['Base Color']);q.l(q.m('ADD',.40,q.m('MULTIPLY',th,.2)),b.inputs['Roughness']);b.inputs['Specular IOR Level'].default_value=.5
def simple(m,col,ro,me=0,coat=0,noise=None):
    q=N(m);b=q.b;b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=ro;b.inputs['Metallic'].default_value=me;b.inputs['Coat Weight'].default_value=coat;b.inputs['Coat Roughness'].default_value=.03
    if noise:
        g=q.n('ShaderNodeNewGeometry');t=q.n('ShaderNodeTexNoise');q.l(g.outputs['Position'],t.inputs['Vector']);t.inputs['Scale'].default_value=noise[0];q.l(q.bump(t.outputs[0],noise[1],noise[2]),b.inputs['Normal'])
    return q
def mats():
    M={m.name.split('.')[0]:m for o in INN for m in o.data.materials}
    leather(M['leatherA'],(.092,.0125,.0105),(.55,.44,.33));leather(M['leatherB'],(.0165,.0155,.0150),(.42,.060,.040))
    simple(M['suede'],(.060,.052,.046),.95,noise=(900,.0004,.6)).b.inputs['Sheen Weight'].default_value=.4;simple(M['wood'],(.05,.02,.01),.3,coat=1);simple(M['plastic'],(.022,.0215,.021),.52,noise=(1400,.0002,.35));simple(M['rubber'],(.017,.017,.0172),.68,noise=(1800,.00015,.3))
    simple(M['chrome'],(.72,.72,.73),.20,1);simple(M['piano'],(.005,.005,.0055),.10,coat=1);simple(M['piping'],(.12,.016,.012),.42);simple(M['headliner'],(.27,.250,.225),.95,noise=(1100,.0004,.5));simple(M['belt'],(.030,.030,.032),.62)
    q=simple(M['carpet'],(.034,.033,.034),.95);s=q.n('ShaderNodeSeparateColor');q.l(tex(q,TX+'carpet_h.jpg',7.7),s.inputs[0]);q.l(q.bump(s.outputs[0],.004,.8),q.b.inputs['Normal']);q.l(q.mix(s.outputs[0],(.006,.006,.006,1),(.075,.073,.074,1)),q.b.inputs['Base Color'])
    q=simple(M['carbon'],(.02,.02,.021),.30,.0,1);g=q.n('ShaderNodeNewGeometry');c=q.n('ShaderNodeSeparateXYZ');q.l(q.vm('SCALE',g.outputs['Position'],240.),c.inputs[0]);nn=q.n('ShaderNodeSeparateXYZ');q.l(g.outputs['Normal'],nn.inputs[0]);k=q.m('GREATER_THAN',q.m('ABSOLUTE',nn.outputs[2]),.7);ax=q.m('GREATER_THAN',q.m('ABSOLUTE',nn.outputs[0]),.7)
    U=q.m('ADD',q.m('MULTIPLY',c.outputs[0],q.m('SUBTRACT',1.,ax)),q.m('MULTIPLY',c.outputs[1],ax));V=q.m('ADD',q.m('MULTIPLY',c.outputs[1],k),q.m('MULTIPLY',c.outputs[2],q.m('SUBTRACT',1.,k)));w=q.m('GREATER_THAN',q.m('FRACT',q.m('MULTIPLY',q.m('ADD',q.m('FLOOR',U),q.m('FLOOR',V)),.25)),.49);q.l(q.mix(w,(.010,.010,.011,1),(.052,.052,.055,1)),q.b.inputs['Base Color'])
    for n in('screen','gauge','decal'):
        q=simple(M[n],(.004,.004,.004),.16,coat=1);t=q.n('ShaderNodeTexImage',image=img(SD+'/ui_suv.png',False));q.l(q.attr('quilt').outputs['Vector'],t.inputs[0]);q.l(t.outputs[0],q.b.inputs['Emission Color']);q.b.inputs['Emission Strength'].default_value=1.1 if n!='decal' else .8
    E={m.name.split('.')[0]:m for o in EXT for m in o.data.materials if m}
    for n,c,r,me in(('paintA',(.05,.07,.05),.3,.3),('chrome',(.8,)*3,.1,1),('gloss',(.01,)*3,.12,0),('matte',(.03,)*3,.6,0),('mirror',(.9,)*3,.03,1)):
        if n in E: simple(E[n],c,r,me)
    for m in {m for o in PR for m in o.data.materials}:
        q=N(m);u=q.n('ShaderNodeUVMap',uv_map='uv0')
        for f,k,nc in(('c','Base Color',0),('orm','',1)):
            t=q.n('ShaderNodeTexImage',image=img(f'{SD}/../props/props_suv_{f}.jpg',nc));q.l(u.outputs[0],t.inputs[0])
            if k: q.l(t.outputs[0],q.b.inputs[k])
            else: s=q.n('ShaderNodeSeparateColor');q.l(t.outputs[0],s.inputs[0]);q.l(s.outputs[1],q.b.inputs['Roughness']);q.l(s.outputs[2],q.b.inputs['Metallic'])
def lights():
    sc=bpy.context.scene
    def area(loc,sx,sy,w,col,to):
        l=bpy.data.lights.new('a','AREA');l.shape='RECTANGLE';l.size=sx;l.size_y=sy;l.energy=w;l.color=col;o=bpy.data.objects.new('a',l);o.location=loc;sc.collection.objects.link(o);o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
    C=(.93,.97,1);area((2.7,-1.35,2.7),2.0,1.4,330,C,(-.1,.1,.9));area((-2.4,1.3,2.8),1.8,1.4,190,C,(0,.6,.9));area((0,4.2,2.9),2.0,1.4,220,C,(0,1.2,.8));area((0,-3.4,2.9),2.2,1.0,60,C,(0,.0,1.1))
    Wm=(1,.90,.76)
    for y in(-.33,.62,1.62): area((0,y,1.80 if y<0 else 1.845),.26,.10,3.2,Wm,(0,y,0))
    for x in(-.44,.44): area((x,-.60,.868),.22,.08,.30,Wm,(x,-.55,0));area((x,.40,.66),.20,.05,.22,Wm,(x,.46,0))
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.42,.44,.47,1);w.node_tree.nodes['Background'].inputs[1].default_value=.55
def pose(opn):
    for g in('doorFL','trunk'):
        h=META['hinge'][g];on=opn and g in opn;m=Matrix.Translation(h['o'])@Matrix.Rotation(math.radians(h['deg']),4,Vector(h['axis']))@Matrix.Translation(-Vector(h['o'])) if on else Matrix()
        for o in EXT+INN:
            if o.name.startswith(g+'__') or o.name=='int__'+g: o.matrix_world=m
        for o in PR:
            if o['at']==g: q=o['m0'];o.matrix_world=m@Matrix([q[i:i+4] for i in(0,4,8,12)])
def world_h(g,p):
    h=META['hinge'][g];return Matrix.Translation(h['o'])@Matrix.Rotation(math.radians(h['deg']),4,Vector(h['axis']))@Matrix.Translation(-Vector(h['o']))@Vector(p)
def setup(w,hh):
    sc=bpy.context.scene;sc.render.engine='CYCLES';pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='METAL';pr.get_devices()
    for d in pr.devices: d.use=True
    sc.cycles.device='GPU';sc.cycles.samples=SPP;sc.cycles.use_denoising=True;sc.cycles.max_bounces=5;sc.cycles.sample_clamp_indirect=6;sc.render.use_persistent_data=True;sc.render.resolution_x=w;sc.render.resolution_y=hh;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=float(os.environ.get('EXP','.55'))
    c=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));sc.collection.objects.link(c);sc.camera=c;c.data.sensor_fit='VERTICAL';c.data.clip_start=.02;return c
def shot(c,p,t,fov,name,opn):
    pose(opn);c.location=p;c.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler();c.data.angle=math.radians(fov);sc=bpy.context.scene;sc.render.filepath=f'{OUT}/{name}.png';a=time.time();bpy.ops.render.render(write_still=True);print('LOG',name,round(time.time()-a,1),flush=True)
def bvh():
    V=[];F=[];S=[]
    for o in EXT+INN+PR:
        if o.name.endswith('glass'): 
            pass
        b=len(V);V+=[o.matrix_world@v.co for v in o.data.vertices];F+=[[b+i for i in p.vertices] for p in o.data.polygons];S+=[o.name]*len(o.data.polygons)
    return BVHTree.FromPolygons(V,F),S
def path():
    """展开含 via 的完整镜头路径：[(段序号, pos, target, fov, 开合)]"""
    P=[]
    for i,s in enumerate(ST):
        for v in s.get('via',[]): P.append((i,Vector(v['pos']),Vector(v['target']),None,s['need_open'],'via'))
        P.append((i,Vector(s['pos']),Vector(s['target']),s['fov'],s['need_open'],s['id']))
    return P
if __name__=='__main__':
    for o in EXT: o.hide_render=o.name.split('__')[1] in('glass','lampglass')
    if MODE=='cov':
        # 覆盖率：每 3 cm² 一个采样点。可及 = 从任一站点机位（不限朝向）无遮挡看得到；覆盖 = 落在某站点画面内（留 4% 边）
        from collections import defaultdict
        rng=np.random.default_rng(0);TR=[];cache={};per=defaultdict(float)
        for o in INN:
            o_=np.array([v.co[:] for v in o.data.vertices]);f=np.array([p.vertices[:] for p in o.data.polygons]);P=o_[f];n=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);l=np.linalg.norm(n,axis=1);ar=l/2;K=int(ar.sum()/3e-4);t=rng.choice(len(f),K,p=ar/ar.sum());a_,b_=rng.random((2,K));g=a_+b_>1;a_[g]=1-a_[g];b_[g]=1-b_[g];Q=P[t,0]+(P[t,1]-P[t,0])*a_[:,None]+(P[t,2]-P[t,0])*b_[:,None];mt=np.array([o.data.materials[p.material_index].name.split('.')[0] for p in o.data.polygons])[t];TR.append((o,Q,(n/np.maximum(l,1e-12)[:,None])[t],mt,np.zeros(K,bool),np.zeros(K,bool)))
        for s in ST:
            op=s['need_open'];pose(op);bpy.context.view_layer.update()
            if op not in cache: cache[op]=bvh()[0]
            T=cache[op];p=np.array(s['pos']);d=np.array(s['target'])-p;d/=np.linalg.norm(d);r=np.cross(d,[0,0,1]);r/=np.linalg.norm(r);u=np.cross(r,d);DR=math.radians(float(os.environ.get('DRAG','0')));ty=math.tan(math.radians(s['fov']/2))*.96;tx=ty*9/19.5;ty=math.tan(min(1.5,math.atan(ty)+DR));tx=math.tan(math.atan(tx)+DR)
            for o,C,N_,mt,RE,CO in TR:
                m=np.array(o.matrix_world);c=C@m[:3,:3].T+m[:3,3];n=N_@m[:3,:3].T;v=c-p;z=v@d;fr=(z>.05)&(abs(v@r)<z*tx)&(abs(v@u)<z*ty);dist=np.linalg.norm(v,axis=1);fc=-(v*n).sum(1)/dist>.17
                for i in np.where(fc&(dist<1.7)&~(RE&(CO|~fr)))[0]:
                    q=Vector(c[i]+n[i]*4e-4);w=Vector(p)-q;L=w.length
                    if T.ray_cast(q+w/L*3e-4,w/L,L)[0] is None:
                        RE[i]=True
                        if fr[i] and not CO[i]: CO[i]=True;per[s['id']]+=3e-4
        A0=A1=0;miss=defaultdict(float)
        for o,C,N_,mt,RE,CO in TR:
            A0+=RE.sum();A1+=CO.sum();print('LOG',o.name,'%.1f%%'%(100*CO.sum()/max(RE.sum(),1)),'可及 %.2f m2'%(RE.sum()*3e-4))
            for i in np.where(RE&~CO&(mt!='headliner'))[0]: miss[(o.name[5:],mt[i],*np.round(C[i]*4)/4)]+=3e-4
        bm=defaultdict(lambda:[0,0])
        for _,_,_,mt,RE,CO in TR:
            for q in set(mt): bm[q][0]+=(CO&(mt==q)).sum();bm[q][1]+=(RE&(mt==q)).sum()
        print('LOG 按材质',{k:'%d%%/%.2f'%(100*a/max(b,1),b*3e-4) for k,(a,b) in bm.items()})
        hd=sum((RE&((mt=='headliner')|(C[:,2]>1.62))).sum() for _,C,_,mt,RE,_ in TR);hc=sum((CO&((mt=='headliner')|(C[:,2]>1.62))).sum() for _,C,_,mt,_,CO in TR)
        print('LOG 覆盖 %.1f%%，不计顶棚及 1.62 m 以上窗框 %.1f%%'%(100*A1/A0,100*(A1-hc)/(A0-hd)),'新增面积',{k:round(float(v),2) for k,v in per.items()})
        for k,v in sorted(miss.items(),key=lambda x:-x[1])[:70]: print('LOG 漏',round(v,3),k[0],k[1],[float(x) for x in k[2:]])
    if MODE=='leak':
        # 封闭性：门全关，从舱内站点向全方向投射，首个命中落在外壳毛坯上（玻璃/后视镜等窗外件除外）或射空即算漏
        from collections import defaultdict
        pose(None);bpy.context.view_layer.update();T,S=bvh();rng=np.random.default_rng(0);C=defaultdict(int);E={};K=0
        for s in ST:
            p=Vector(s['pos'])
            if abs(p.x)>.68 or p.y>1.95: continue
            D=rng.normal(0,1,(9000,3));D/=np.linalg.norm(D,axis=1)[:,None]
            for d in D:
                K+=1;h=T.ray_cast(p,Vector(d));n=S[h[2]] if h[0] is not None else 'none'
                if n.startswith('int__') or 'glass' in n: continue
                k=(n,*[round(x*8)/8 for x in(h[0] if h[0] is not None else (0,0,0))]);C[k]+=1;E[k]=s['id']
        print('LOG 漏光射线',sum(C.values()),'/',K)
        for k,v_ in sorted(C.items(),key=lambda x:-x[1])[:24]: print('LOG',v_,k,E[k])
    if MODE=='chk':
        P=path();cache={};bad=0
        for k in range(1,len(P)):
            a,b=P[k-1],P[k];d=(b[1]-a[1]).length;u=(a[2]-a[1]).normalized();v=(b[2]-b[1]).normalized();an=math.degrees(u.angle(v));mn=(9,'')
            for op in {a[4],b[4]}:
                if op not in cache: pose(op);bpy.context.view_layer.update();cache[op]=bvh()
                T,S=cache[op]
                for j in range(13): 
                    h=T.find_nearest(a[1].lerp(b[1],j/12))
                    if h[3]<mn[0]: mn=(h[3],S[h[2]],j/12)
            fl=('MOVE ' if d>.7 else '')+('TURN ' if an>45 else '')+('CLEAR ' if mn[0]<.06 else '');bad+=bool(fl);print('LOG',f'{a[5]:>10s} -> {b[5]:<10s} 移动{d:.2f} 转角{an:4.0f} 净空{mn[0]*100:5.1f}cm {mn[1]} {fl}')
        print('LOG bad',bad)
    else:
        mats();lights();c=setup(W,int(W*19.5/9))
        if MODE=='st':
            sel=[s for i,s in enumerate(ST) if not ARG or str(i) in ARG[0].split(',') or s['id'] in ARG[0].split(',')]
            for s in sel: shot(c,s['pos'],s['target'],s['fov'],'st_%02d_%s'%(ST.index(s),s['id']),s['need_open'])
        if MODE=='mid':
            P=path()
            for k in range(1,len(P)):
                a,b=P[k-1],P[k];p=(a[1]+b[1])/2;d=((a[2]-a[1]).normalized()+(b[2]-b[1]).normalized()).normalized();shot(c,p,p+d,60,'mid_%02d'%k,b[4])
        if MODE=='cam':
            for i,s in enumerate(ARG): q=s.split(';');shot(c,[float(x) for x in q[0].split(',')],[float(x) for x in q[1].split(',')],float(q[2]),'cam_%d'%i,q[3] if len(q)>3 else None)
