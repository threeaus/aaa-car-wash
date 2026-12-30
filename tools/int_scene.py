"""内饰装配：SDF 软包 + 硬质件。返回对象列表，供预览与烘焙共用"""
import bpy,bmesh,math,os,json
import numpy as np
from mathutils import Vector,Matrix
MATN=['leatherA','leatherB','wood','chrome','piano','carpet','piping','headliner','screen','gauge','belt']
def mats():
    r=[]
    col=[(.36,.115,.030),(.012,.017,.032),(.10,.035,.012),(.86,.86,.88),(.006,.006,.007),(.030,.036,.055),(.62,.42,.24),(.010,.012,.020),(.01,.01,.012),(.01,.01,.012),(.012,.013,.016)]
    ro=[.46,.50,.10,.10,.05,.95,.55,.95,.06,.1,.7]
    for n,c,g in zip(MATN,col,ro):
        m=bpy.data.materials.get(n) or bpy.data.materials.new(n);m.use_nodes=True
        b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=g
        b.inputs['Metallic'].default_value=1 if n=='chrome' else 0
        r.append(m)
    return r
M=None
def obj(name,V,T,mi=None,N=None,group='cabin'):
    me=bpy.data.meshes.new(name);me.from_pydata(V.tolist() if hasattr(V,'tolist') else V,[],T.tolist() if hasattr(T,'tolist') else T)
    for m in M: me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool));me.update()
    if N is not None: me.normals_split_custom_set_from_vertices(N.tolist())
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o['group']=group;return o
def lathe(name,prof,mat,seg=40,mw=Matrix(),smooth_deg=35,group='cabin'):
    """prof: [(r,z,mat?)]"""
    V=[];T=[];mi=[]
    for r,z,*_ in prof:
        for k in range(seg):
            a=2*math.pi*k/seg;V.append(mw@Vector((r*math.cos(a),r*math.sin(a),z)))
    for i in range(len(prof)-1):
        m=prof[i][2] if len(prof[i])>2 else mat
        for k in range(seg):
            k2=(k+1)%seg;T.append((i*seg+k,i*seg+k2,(i+1)*seg+k2,(i+1)*seg+k));mi.append(MATN.index(m))
    o=obj(name,[tuple(v) for v in V],T,mi,group=group)
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=1e-6)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    if prof[-1][0]<.001:   # 开口盘面：重算法线方向不定，统一朝轴向
        ax=(mw.to_3x3()@Vector((0,0,1)));
        if sum(f.normal.dot(ax)*f.calc_area() for f in bm.faces)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
    bm.to_mesh(o.data);bm.free()
    o.data.set_sharp_from_angle(angle=math.radians(smooth_deg));return o
def box(name,c,h,r,mat,mw=Matrix(),seg=3,group='cabin'):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=2)
    for v in bm.verts: v.co=Vector((v.co.x*h[0],v.co.y*h[1],v.co.z*h[2]))
    bmesh.ops.bevel(bm,geom=bm.edges[:],offset=r,segments=seg,profile=.5,affect='EDGES')
    for v in bm.verts: v.co=mw@(v.co+Vector(c))
    me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free()
    for m in M: me.materials.append(m)
    me.polygons.foreach_set('material_index',np.full(len(me.polygons),MATN.index(mat),np.int32));me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o['group']=group
    m=o.modifiers.new('wn','WEIGHTED_NORMAL');m.keep_sharp=True
    return o
def tube(name,pts,r,mat,seg=12,closed=False,sq=(1,1),group='cabin'):
    pts=[Vector(p) for p in pts];n=len(pts);V=[];T=[];up=Vector((0,0,1));prev=None
    for i,p in enumerate(pts):
        t=((pts[(i+1)%n] if closed or i<n-1 else p)-(pts[i-1] if closed or i>0 else p)).normalized()
        a=(prev-t*prev.dot(t)).normalized() if prev else t.cross(up if abs(t.z)<.95 else Vector((1,0,0))).normalized()
        prev=a;b=t.cross(a)
        rr=r(i/(n-1)) if callable(r) else r
        for k in range(seg):
            w=2*math.pi*k/seg;V.append(tuple(p+a*math.cos(w)*rr*sq[0]+b*math.sin(w)*rr*sq[1]))
    for i in range(n if closed else n-1):
        for k in range(seg):
            j=(i+1)%n;T.append((i*seg+k,j*seg+k,j*seg+(k+1)%seg,i*seg+(k+1)%seg))
    if not closed: T+= [tuple(range(seg))[::-1],tuple((n-1)*seg+k for k in range(seg))]
    o=obj(name,V,T,[MATN.index(mat)]*len(T),group=group)
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(o.data);bm.free();return o
def basis(c,n,up=Vector((0,0,1))):
    n=Vector(n).normalized();x=up.cross(n).normalized();y=n.cross(x)
    m=Matrix((x,y,n)).transposed().to_4x4();m.translation=Vector(c);return m
def vent(c,n,R=.050,group='cabin'):
    mw=basis(c,n);L=[]
    L.append(lathe('vent',[(R+.006,-.004),(R+.007,.004),(R+.003,.0095),(R-.003,.0100),(R-.007,.006),(R-.009,-.004)],'chrome',44,mw,60,group))
    L.append(lathe('ventin',[(R-.008,.002),(R-.009,-.022),(.0001,-.022)],'piano',32,mw,40,group))
    for k in(-2,-1,0,1,2):
        y=k*(R-.008)*.36;w=math.sqrt(max((R-.0095)**2-y*y,0))
        L.append(box('slat',(0,y,-.004),(w,.0011,.0075),.0009,'chrome' if k==0 else 'piano',mw,1,group))
    L.append(lathe('ventb',[(.0085,-.004),(.0085,.006),(.0065,.0095),(.0001,.0105)],'chrome',20,mw,50,group));return L
def knob(c,n,r,h,group='cabin'):
    mw=basis(c,n)
    return [lathe('knob',[(r*1.18,0),(r*1.18,h*.18),(r,h*.24),(r*.97,h*.86),(r*.88,h),(r*.72,h*1.0),(r*.66,h*.93),(.0001,h*.90)],'chrome',32,mw,38,group)]
def qat(o,Q,E):
    for n,A in(('quilt',Q),('seam',E)): a=o.data.attributes.new(n,'FLOAT_VECTOR','POINT');a.data.foreach_set('vector',A.astype(np.float32).ravel())
def rdq(q): return {k:np.fromfile(q+'.'+k,t).reshape(*sh) for k,t,sh in(('V','f4',(-1,3)),('N','f4',(-1,3)),('T','i4',(-1,3)),('M','i1',(-1,)),('Q','f4',(-1,3)))}
def build(sdfdir,uphdir,parts=None):
    global M
    M=mats();L=[]
    for f in sorted(os.listdir(sdfdir)):
        if not f.endswith('.V'): continue
        n=f[:-2];q=os.path.join(sdfdir,n);d=rdq(q);E=np.fromfile(q+'.E','f4').reshape(-1,3);g='doorFL' if n=='doorFLi' else 'doorRL' if n=='doorRLi' else 'cabin'
        o=obj(n,d['V'],d['T'],d['M'],d['N'],g);qat(o,d['Q'],E);L.append(o)
        if n in('doorFLi','doorRLi'): o=obj(n+'_m',d['V']*[-1,1,1],d['T'][:,::-1],d['M'],d['N']*[-1,1,1],'cabin');qat(o,d['Q'],E);L.append(o)
    # 软包：自带规则 UV，不走自动展开
    J=json.load(open(os.path.join(uphdir,'uph.json')))
    for n,g in J['parts']:
        q=os.path.join(uphdir,n);d=rdq(q);E=np.fromfile(q+'.E','f4').reshape(-1,2);U=np.fromfile(q+'.U','f4').reshape(-1,2)
        o=obj(n,d['V'],d['T'],d['M'],d['N'],g);qat(o,d['Q'],np.c_[E,np.zeros(len(E))]);o['uph']=1
        o.data.uv_layers.new(name='uv1').data.foreach_set('uv',U[d['T'].ravel()].astype(np.float32).ravel());L.append(o)
    for c,r,m,g,cl in J['curves']: L.append(tube('seam',c,r,m,7,bool(cl),group=g))
    # 木饰板四周的镀铬压条
    def rrect(hx,hy,r,k=6):
        P=[]
        for sx,sy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
            for j in range(k): a=math.radians(a0+90*j/(k-1));P.append((sx*(hx-r)+r*math.cos(a),sy*(hy-r)+r*math.sin(a)))
        return P
    ct,st_=math.cos(math.radians(38)),math.sin(math.radians(38))
    if 1:
        L.append(tube('trim',[(x,-.310+y,.6628) for x,y in rrect(.1075,.1885,.010)],.0050,'chrome',8,True))
        L.append(tube('trim',[(x,-.612+.0185*ct-(.008+y)*st_,.745+.0185*st_+(.008+y)*ct) for x,y in rrect(.1225,.1185,.010)],.0034,'chrome',8,True))
    L.append(tube('trim',[(x,.66+y,.6085) for x,y in rrect(.0855,.1335,.009)],.0050,'chrome',8,True))
    # 风口与旋钮
    fy=-.668
    for x in(-.655,-.135,.135): L+=vent((x,fy-.006,.945),(0,1,.16))
    L+=vent((.665,fy-.006,.945),(0,1,.16),.045)
    mw=basis((0,fy-.004,.945),(0,1,.16));L.append(lathe('clock',[(.031,-.004),(.032,.005),(.028,.009),(.025,.004)],'chrome',36,mw,60));L.append(lathe('clockf',[(.026,.003),(.0001,.003)],'gauge',36,mw,60))
    # 仪表三环 + 屏
    gm=basis((.42,-.694,.950),(0,1,.14))
    L.append(box('gpanel',(0,0,-.004),(.158,.060,.004),.003,'piano',gm))
    fz=lambda x,z:(x,-.700+(.0335-.1564*(z-.940))/.9877+.027*(x/.75)**2,z)
    L.append(tube('gtrim',[fz(.42+a,.955+b) for a,b in rrect(.166,.0675,.031,9)],.0036,'chrome',9,True))
    for x,r in((-.098,.042),(0,.054),(.098,.042)):
        m2=gm@Matrix.Translation((x,0,0));L.append(lathe('gr',[(r+.004,.0),(r+.004,.007),(r+.001,.010),(r-.002,.007),(r-.003,.002)],'chrome',40,m2,60));L.append(lathe('gf',[(r-.002,.003),(.0001,.003)],'gauge',40,m2,60))
    # 中控：三旋钮 + 琴键
    def slope(x,s,h=.0): # 斜台局部 -> 世界
        t=math.radians(38);return Vector((x,-.612+s*(0)+ (.0205+h)*math.cos(t)-s*math.sin(t)*1, .745+(.0205+h)*math.sin(t)+s*math.cos(t)))
    nn=Vector((0,math.cos(math.radians(38)),math.sin(math.radians(38))))
    for x in(-.078,0,.078): L+=knob(slope(x,-.030),nn,.0205 if x else .024,.020)
    for k in range(7):
        x=(k-3)*.031;L.append(box('key',(0,0,.004),(.0135,.0085,.004),.0016,'chrome',basis(slope(x,.040),nn),2))
    L.append(box('scr',(0,0,.0015),(.108,.026,.0015),.001,'screen',basis(slope(0,.086),nn),1))
    # 中央台：旋钮、杯架
    L+=knob((0,-.415,.664),(0,0,1),.030,.022)
    for x in(-.046,.046): 
        mw=Matrix.Translation((x,-.255,.6645));L.append(lathe('cup',[(.043,-.001),(.043,.003),(.040,.0045),(.0365,.003,'piano'),(.0355,-.045,'piano'),(.0001,-.047)],'chrome',36,mw,50))
    for k in range(4): L.append(box('btn',((k-1.5)*.036,-.345,.667),(.013,.0075,.003),.0014,'chrome'))
    for x in(-.040,.040):
        mw=Matrix.Translation((x,.60,.6105));L.append(lathe('cup2',[(.039,-.001),(.039,.003),(.036,.0045),(.033,.003,'piano'),(.032,-.045,'piano'),(.0001,-.047)],'chrome',36,mw,50))
    # 方向盘
    sw=Vector((.42,-.432,.918));ax=Vector((0,.90,.42)).normalized();mw=basis(sw,ax);R=.182
    n_=96;aa=np.linspace(0,2*math.pi,n_+1);rm=tube('rim',[mw@Vector((R*math.cos(a),R*.985*math.sin(a),0)) for a in aa],.0142,'leatherB',18,False,(1,1.12))
    # 方向盘内圈对缝：截面角 180° 处为缝，双排交叉针
    ww=np.tile(np.arange(18),n_+1)/18*2*math.pi;dl=np.abs((ww-math.pi+math.pi)%(2*math.pi)-math.pi)*.0142;s_=np.repeat(aa*(R-.014),18);co=np.zeros(len(rm.data.vertices)*3,np.float32);rm.data.vertices.foreach_get('co',co);co=co.reshape(-1,3)
    c_=np.array([mw@Vector((R*math.cos(a),R*.985*math.sin(a),0)) for a in aa]);r0=co.reshape(n_+1,18,3)-c_[:,None];ce=np.array(sw);k_=int(np.argmin(np.linalg.norm(co[:18]-ce,axis=1)));dl=np.abs((np.tile(np.arange(18),n_+1)-k_+9)%18-9)*(2*math.pi*.0142/18)
    qat(rm,np.c_[np.zeros(len(dl)),s_,np.zeros(len(dl))],np.c_[dl,np.full((len(dl),2),.2)]);L.append(rm)
    L.append(tube('rimc',[mw@Vector(((R-.0128)*math.cos(a),(R-.0128)*.985*math.sin(a),.0052)) for a in np.linspace(0,2*math.pi,72,endpoint=False)],.0022,'chrome',6,True))
    L.append(lathe('boss',[(.060,-.030),(.071,-.016),(.074,-.004),(.0725,.0035),(.066,.0085),(.050,.0112),(.030,.0125),(.0001,.0130)],'leatherB',48,mw,70))
    L.append(lathe('bossr',[(.0225,.0110),(.0222,.0142),(.0195,.0150),(.0178,.0135)],'chrome',36,mw,60));L.append(lathe('bossf',[(.0185,.0137),(.0001,.0145)],'piano',36,mw,60))
    for a in(10,170,270):
        a=math.radians(a);c,s=math.cos(a),math.sin(a)
        L.append(tube('spk',[mw@Vector((c*r,s*r,.012*(1-(r-.06)/.12))) for r in np.linspace(.055,R-.004,8)],lambda t:.017-.006*math.sin(t*math.pi*.9),'piano',14,sq=(1,.38)))
        for o in(-1,1): L.append(tube('spc',[mw@Vector((c*r-s*o*.0125,s*r+c*o*.0125,.0135*(1-(r-.06)/.12)+.003)) for r in np.linspace(.062,R-.010,8)],.0017,'chrome',6))
    L.append(tube('bossg',[mw@Vector((.0600*math.cos(a),.0600*math.sin(a),.0098)) for a in np.linspace(0,2*math.pi,56,endpoint=False)],.0011,'piano',6,True))
    L.append(tube('col',[sw-ax*.028,sw-ax*.034,sw-ax*.06,sw-ax*.30],lambda t:.026+.010*min(1,t*1.6),'leatherB',22,sq=(1.45,1.0)))
    L.append(tube('colr',[sw-ax*.026,sw-ax*.032],.0275,'chrome',24,sq=(1.4,1.0)))
    for s in(-1,1): L.append(tube('stalk',[sw-ax*.075+Vector((s*.03,0,0)),sw-ax*.062+Vector((s*.10,0,.012)),sw-ax*.055+Vector((s*.150,0,.022))],lambda t:.0052+.0022*t,'chrome' if s>0 else 'piano',10))
    # 踏板
    for x,w,h in((.345,.028,.075),(.475,.042,.036)): L.append(box('ped',(0,0,0),(w,h,.006),.005,'chrome',basis((x,-.985,.40),(0,.80,.60))))
    # 门硬件
    for g,y0,y1,sd in(('doorFL',-.83,.065,1),('doorRL',.215,.965,1),('cabin',-.83,.065,-1),('cabin',.215,.965,-1)):
        ym=(y0+y1)/2;rear=y0>0;hy=ym-.17 if not rear else ym+.17
        def X(z,off=0): return sd*(.757-.03*(z-.75)-.0135-off)
        nrm=(-sd,0,.02);mw=basis((X(.898),hy,.898),nrm)
        ring=[mw@Vector((.060*math.copysign(abs(math.cos(a))**.6,math.cos(a)),.024*math.copysign(abs(math.sin(a))**.75,math.sin(a)),.004)) for a in np.linspace(0,2*math.pi,48,endpoint=False)]
        L.append(tube('hr',ring,.0046,'chrome',10,True,group=g))
        L.append(box('hin',(0,0,-.0005),(.054,.019,.002),.0015,'piano',mw,1,g))
        L.append(tube('hl',[mw@Vector((x,.001,.013+.006*math.sin((x+.045)/.09*math.pi))) for x in np.linspace(-.047,.040,12)],lambda t:.0052+.0035*math.sin(t*math.pi),'chrome',12,sq=(1.5,.8),group=g))
        c=ym+(.05 if not rear else -.03);al=(y1-y0)/2-.12
        for k in range(4): L.append(box('sw',(sd*(.722-.03*(.72-.75)),c-al*.45+(k-1.5)*.034,.7275),(.013,.0095,.0035),.0018,'chrome',seg=2,group=g))
        sp=ym-(.26 if not rear else -.22);mw=basis((X(.55,-.022),sp,.50),nrm)
        L.append(lathe('spkr',[(.066,0),(.067,.005),(.063,.008),(.060,.005)],'chrome',40,mw,60,g))
        for r in np.arange(.052,.004,-.0095): L.append(lathe('spg',[(r+.0032,.001),(r+.0025,.0052),(r-.0008,.0052),(r-.0015,.001)],'chrome',32,mw,40,g))
        L.append(lathe('spf',[(.062,.0015),(.0001,.0015)],'piano',32,mw,60,g))
    # 门槛亮条、安全带、后视镜、遮阳板、拉手
    for s in(-1,1):
        pass
        for y,zt in((.195,1.18),):
            L.append(box('belt',(s*.716,y,.80),(.0012,.024,.42),.001,'belt'))
            L.append(box('beltg',(s*.714,y,1.22),(.007,.032,.022),.005,'chrome'))
        L.append(box('buck',(s*.150,.02,.585),(.010,.016,.040),.005,'piano'))
        L.append(tube('buckt',[(s*.150,.03,.55),(s*.152,.05,.42)],.008,'belt',8))
        mw=basis((s*.38,-.255,1.405),(0,.26,-.96));L.append(box('visor',(0,0,.006),(.19,.075,.009),.008,'leatherB',mw))
    mw=basis((0,-.415,1.320),(0,.99,-.11));L.append(box('mir',(0,0,0),(.125,.034,.013),.011,'piano',mw));L.append(box('mirg',(0,0,.0125),(.119,.029,.0014),.001,'screen',mw))
    L.append(tube('mirs',[(0,-.425,1.33),(0,-.440,1.372),(0,-.452,1.392)],.010,'piano',12));L.append(tube('mirp',[(0,-.446,1.388),(0,-.456,1.398)],.021,'piano',16))
    hx=[-.70,-.655,-.586,-.495,-.365,-.2,0,.2,.365,.495,.586,.655,.70];hy={0:-.404,.2:-.402,.365:-.393,.495:-.379,.586:-.368,.655:-.372,.70:-.40};hz={0:1.427,.2:1.423,.365:1.416,.495:1.404,.586:1.390,.655:1.352,.70:1.300}
    L.append(tube('header',[(x,hy[abs(x)]+.040,hz[abs(x)]-.013) for x in hx],.0165,'leatherB',16,sq=(3.5,1)))
    for s in(-1,1):
        L.append(box('jamb',(s*.846,.06,.190),(.041,1.02,.052),.010,'piano'));
        for yc,hl in((-.385,.36),(.60,.30)): L.append(box('tread',(s*.842,yc,.2435),(.026,hl,.0028),.002,'chrome'))
        for y0,y1 in((-.83,.065),(.215,.965)):
            for zz in(.9335,.8635): L.append(tube('dtrim',[(s*(.757-.0142-.03*(zz-.75)),y,zz) for y in np.linspace(y0+.016,y1-.016,5)],.0040,'chrome',9,sq=(.75,1),group={(1,-.83):'doorFL',(1,.215):'doorRL'}.get((s,y0),'cabin')))
    ct,st_=math.cos(math.radians(-9)),math.sin(math.radians(-9));yl,zl=.0375,-.084
    L.append(tube('waist',[(x,-.700+yl*ct+zl*st_+.045*(x/.75)**2*.6,.940-yl*st_+zl*ct) for x in np.linspace(-.75,.75,25)],.0052,'chrome',9))
    return L
def shell(src='/Volumes/ORICO/抖音小站-洗车模拟/source/ghost_kurojishi_ccby.glb'):
    """原模型车舱壳：顶棚与立柱（细分平滑），地板由地毯盆替代"""
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=src);new=[o for o in bpy.data.objects if o not in before];r=None
    for o in new:
        if o.type=='MESH' and o.name.split('.')[-1]=='122':
            me=o.data;mw=o.matrix_world.copy();r=o
            for v in me.vertices: v.co=(mw@v.co)*2.7+Vector((0,0,.733))
            o.parent=None;o.matrix_world.identity()
    for o in new:
        if o is not r: bpy.data.objects.remove(o)
    me=r.data;bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.calc_center_median().z<.33],context='FACES')
    bm.to_mesh(me);bm.free();me.materials.clear()
    for m in M: me.materials.append(m)
    me.polygons.foreach_set('material_index',np.array([MATN.index('headliner') if p.center.z>1.05 or abs(p.center.x)>.6 else MATN.index('leatherB') for p in me.polygons],np.int32))
    me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool));r.name='shell';r['group']='cabin'
    return r
