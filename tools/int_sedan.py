"""轿车内饰（升级版）装配。Blender -b --factory-startup --python int_sedan.py -- <sdf_lo> <uph_lo> <轿车目录> <out.blend>
复用 int_scene.py 的小件函数；软包来自 uph_sedan.py；仪表台/中控主体来自 int_sdf.py 的减面结果。"""
import bpy,bmesh,math,os,sys,json
import numpy as np
from mathutils import Vector,Matrix
from mathutils.geometry import delaunay_2d_cdt
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.dont_write_bytecode=True
import int_scene as I,sedan_geo as G
from sedan_geo import SB,bq,bw,S17,C17
I.MATN+=['suede','carbon','plastic','rubber','decal']
def mats(): return [bpy.data.materials.get(n) or bpy.data.materials.new(n) for n in I.MATN]
L=[];rad=math.radians
def add(o): L.extend(o) if isinstance(o,list) else L.append(o);return o
# ---------- 基础件
def rr(hx,hy,r,k=5,sup=None):
    P=[]
    for sx,sy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for j in range(k): a=rad(a0+90*j/(k-1));P.append((sx*(hx-r)+r*math.cos(a),sy*(hy-r)+r*math.sin(a)))
    return P
def orient(o,ref=None,dirv=None):
    """整体朝向：朝外(ref 为内部点，负号用 dirv) """
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6);bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=1e-6);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);s=0
    for f in bm.faces:
        c=f.calc_center_median();s+=f.normal.dot(Vector(dirv) if dirv is not None else c-Vector(ref))*f.calc_area()
    if s<0: bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
    bm.to_mesh(o.data);bm.free();return o
def fin(o,ang=35,wn=True):
    o.data.polygons.foreach_set('use_smooth',np.ones(len(o.data.polygons),bool));o.data.set_sharp_from_angle(angle=rad(ang))
    if wn: m=o.modifiers.new('wn','WEIGHTED_NORMAL');m.keep_sharp=True
    return o
def setq(o,Q):
    for n,A in(('quilt',Q),('seam',np.full((len(o.data.vertices),3),.2))):
        a=o.data.attributes.get(n) or o.data.attributes.new(n,'FLOAT_VECTOR','POINT');a.data.foreach_set('vector',np.asarray(A,np.float32).ravel())
UI=1024.
def uvpx(x,y,w,h): return (x/UI,1-(y+h)/UI,w/UI,h/UI)
def plate(name,mw,out,h,r,mat,g='cabin',seg=2,ui=None,F=None,base=0.,crown=0,cap=None):
    """倒角平板：轮廓 out(局部 xy)，厚 h，沿 mw 法线；F(x,y,z)->世界 时忽略 mw。ui=(u0,v0,du,dv) 写屏幕贴图坐标"""
    F=F or (lambda x,y,z:mw@Vector((x,y,z)));P=np.array(out,float);n=len(P);t=np.roll(P,-1,0)-P;t/=np.linalg.norm(t,axis=1,keepdims=True);nn=np.stack([-t[:,1],t[:,0]],1);
    if np.sum(P[:,0]*np.roll(P[:,1],-1)-P[:,1]*np.roll(P[:,0],-1))<0: nn=-nn
    a=np.roll(nn,1,0);m=a+nn;m/=np.maximum((m*nn).sum(1,keepdims=True),.4)
    R=[(0,base)]+([(r*(1-math.cos(b)),h-r+r*math.sin(b)) for b in np.linspace(0,math.pi/2,seg+1)] if r>0 else [(0,h)]);V=[];XY=[]
    for o,z in R: q=P+m*o;V+=[tuple(F(x,y,z)) for x,y in q];XY+=q.tolist()
    T=[((i*n+k),(i*n+(k+1)%n),((i+1)*n+(k+1)%n),((i+1)*n+k)) for i in range(len(R)-1) for k in range(n)]+[tuple((len(R)-1)*n+k for k in range(n))]
    mi=[I.MATN.index(mat)]*len(T)
    if cap: mi[-1]=I.MATN.index(cap)
    o=I.obj(name,V,T,mi,group=g)
    if ui: lo=P.min(0);hi=P.max(0);q=(np.array(XY)-lo)/(hi-lo);setq(o,np.c_[ui[0]+q[:,0]*ui[2],ui[1]+q[:,1]*ui[3],-np.ones(len(q))])
    c=P.mean(0);d=Vector(F(c[0],c[1],h))-Vector(F(c[0],c[1],h-.01));bm=bmesh.new();bm.from_mesh(o.data);bm.faces.ensure_lookup_table()
    if bm.faces[-1].normal.dot(d)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
    bm.to_mesh(o.data);bm.free();return add(fin(o,38))
def grid(name,P,mat,g='cabin',ref=(0,0,.8),closed=False,ang=40,caps=False,dirv=None):
    """P[i,j,3] 网格面；closed 沿 i 闭合"""
    P=np.asarray(P,float);n,m=P.shape[:2];T=[]
    for i in range(n if closed else n-1):
        k=(i+1)%n
        for j in range(m-1): T.append((i*m+j,k*m+j,k*m+j+1,i*m+j+1))
    if caps: T+=[tuple(i*m for i in range(n)),tuple(i*m+m-1 for i in range(n))]
    return add(fin(orient(I.obj(name,P.reshape(-1,3),T,[I.MATN.index(mat)]*len(T),group=g),ref,dirv),ang,False))
def tube(name,pts,r,mat,seg=8,closed=False,sq=(1,1),g='cabin'): return add(I.tube(name,pts,r,mat,seg,closed,sq,g))
def box(name,c,h,r,mat,mw=Matrix(),seg=2,g='cabin'): return add(I.box(name,c,h,r,mat,mw,seg,g))
def lathe(name,prof,mat,seg,mw,ang=45,g='cabin'): return add(I.lathe(name,prof,mat,seg,mw,ang,g))
def frame(mw,hx,hy,r,t,mat='chrome',g='cabin',z=0,k=5,seg=6): return tube('frm',[mw@Vector((x,y,z)) for x,y in rr(hx,hy,r,min(k,4))],t,mat,min(seg,5),True,g=g)
T_=Matrix.Translation
basis=I.basis
def vent(c,n,R=.050,g='cabin'):
    mw=basis(c,n)
    lathe('vent',[(R+.006,-.004),(R+.007,.004),(R+.002,.0100),(R-.004,.0095),(R-.009,-.004)],'chrome',32,mw,60,g)
    lathe('ventin',[(R-.008,.002),(R-.009,-.020),(.0001,-.020)],'piano',20,mw,40,g)
    for k in(-2,-1,0,1,2):
        y=k*(R-.008)*.36;w=math.sqrt(max((R-.0095)**2-y*y,0));box('slat',(0,y,-.004),(w,.0012,.0075),.0009,'chrome' if k==0 else 'piano',mw,1,g)
    lathe('ventb',[(.0085,-.004),(.0085,.006),(.0065,.0095),(.0001,.0105)],'chrome',14,mw,50,g)
def knob(c,n,r,h,g='cabin'): lathe('knob',[(r*1.18,0),(r*1.18,h*.18),(r,h*.24),(r*.97,h*.86),(r*.88,h),(r*.70,h*.98),(.0001,h*.90)],'chrome',26,basis(c,n),38,g)
def button(mw,x,y,hx,hy,ui=None,g='cabin',mat='piano',h=.0036): mat='piano' if ui else mat;plate('btn',mw@T_((x,y,0)),rr(hx,hy,min(hx,hy)*.45,3),h,.0011,mat,g,1);ui and plate('dec',mw@T_((x,y,h)),[(-min(hx,hy)*.72,-min(hx,hy)*.72),(min(hx,hy)*.72,-min(hx,hy)*.72),(min(hx,hy)*.72,min(hx,hy)*.72),(-min(hx,hy)*.72,min(hx,hy)*.72)],.0003,0,'decal',g,1,ui)
def cell(i): return uvpx(8+(i%12)*84,760+(i//12)*84,76,76)      # ui 图标格
def speaker(mw,R,g='cabin'):
    lathe('spkr',[(R+.004,0),(R+.005,.004),(R+.002,.0075),(R-.003,.0070),(R-.006,.003)],'chrome',30,mw,60,g)
    lathe('spf',[(R-.004,.0030),(.0001,.0030)],'piano',24,mw,60,g)
    for r in np.linspace(R-.015,.012,4): lathe('spg',[(r+.0034,.003),(r+.0008,.0060),(r-.0024,.003)],'chrome',20,mw,60,g)
def soft(sdf,uph):
    for f in sorted(os.listdir(sdf)):
        if not f.endswith('.V'): continue
        n=f[:-2];q=os.path.join(sdf,n);d=I.rdq(q);E=np.fromfile(q+'.E','f4').reshape(-1,3);o=I.obj(n,d['V'],d['T'],d['M'],d['N'],'cabin');I.qat(o,d['Q'],E);add(o)
    J=json.load(open(uph+'/uph.json'))
    for n,g in J['parts']:
        q=os.path.join(uph,n);d=I.rdq(q);E=np.fromfile(q+'.E','f4').reshape(-1,2);U=np.fromfile(q+'.U','f4').reshape(-1,2)
        o=I.obj(n,d['V'],d['T'],d['M'],d['N'],g);I.qat(o,d['Q'],np.c_[E,np.zeros(len(E))]);o['uph']=1
        o.data.uv_layers.new(name='uv1').data.foreach_set('uv',U[d['T'].ravel()].astype(np.float32).ravel());add(o)
    for c,r,m,g,cl in J['curves']: tube('seam',c,r,m,4,bool(cl),g=g)
# ---------- 仪表台与中控
def dash():
    ct,st=math.cos(rad(38)),math.sin(rad(38))
    tube('trim',[(x,-.310+y,.6628) for x,y in rr(.1075,.1885,.010)],.0050,'chrome',7,True)
    tube('trim',[(x,-.612+.0185*ct-(.008+y)*st,.745+.0185*st+(.008+y)*ct) for x,y in rr(.1225,.1185,.010)],.0034,'chrome',7,True)
    tube('trim',[(x,.66+y,.6085) for x,y in rr(.0855,.1335,.009)],.0050,'chrome',7,True)
    fy=-.668
    for x in(-.655,-.135,.135): vent((x,fy-.006,.945),(0,1,.16))
    vent((.665,fy-.006,.945),(0,1,.16),.045)
    mw=basis((0,fy-.004,.945),(0,1,.16));lathe('clock',[(.031,-.004),(.032,.005),(.028,.009),(.025,.004)],'chrome',28,mw,60);lathe('clockf',[(.026,.003),(.0001,.003)],'gauge',28,mw,60)
    gm=basis((.42,-.694,.950),(0,1,.14));box('gpanel',(0,0,-.004),(.158,.060,.004),.003,'piano',gm)
    fz=lambda x,z,d=0:(x,-.700+(.0335-.1564*(z-.940))/.9877+.027*(x/.75)**2+d,z)
    tube('gtrim',[fz(.42+a,.955+b) for a,b in rr(.166,.0675,.031,8)],.0036,'chrome',7,True)
    for x,r in((-.098,.042),(0,.054),(.098,.042)): m2=gm@T_((x,0,0));lathe('gr',[(r+.004,.0),(r+.004,.007),(r+.001,.010),(r-.002,.007),(r-.003,.002)],'chrome',34,m2,60);lathe('gf',[(r-.002,.003),(.0001,.003)],'gauge',34,m2,60)
    # 副驾：细长屏 + 横贯的镀铬线
    c=(-.395,.957);Fp=lambda x,y,z:Vector(fz(c[0]-x,c[1]+y,z))
    def Fp2(x,y,z): return Vector(fz(c[0]-x,c[1]+y,z))
    px=np.linspace(-.158,.158,9);out=[(x,-.0235) for x in px]+[(x,.0235) for x in px[::-1]]
    plate('pbez',None,rr(.166,.0315,.012,5),.0035,.0015,'piano',F=Fp2);plate('pscr',None,out,.0042,0,'screen',ui=uvpx(0,320,1024,152),F=Fp2,base=.0035)
    tube('pfr',[fz(c[0]+a,c[1]+b,.003) for a,b in rr(.169,.0345,.014,6)],.0026,'chrome',6,True)
    tube('pln',[fz(x,.893,.0024) for x in np.linspace(-.725,-.165,15)],.0018,'chrome',5);tube('pln',[fz(x,.893,.0024) for x in np.linspace(.60,.725,4)],.0018,'chrome',5)
    # 手套箱按钮、中控面板
    mg=basis((-.42,-.636+.027*.31+.0015,.806),(0,1,-.12));lathe('gb',[(.0125,-.004),(.0125,.0035),(.0105,.0055),(.0001,.0048)],'chrome',20,mg)
    slope=lambda x,s,h=0.:Vector((x,-.612+(.0205+h)*ct-s*st,.745+(.0205+h)*st+s*ct));nn=Vector((0,ct,st))
    for x in(-.078,0,.078): knob(slope(x,-.030),nn,.0205 if x else .024,.020)
    kb=basis(slope(0,.040),nn)
    for k in range(7): button(kb,(3-k)*-.031,0,.0135,.0085,cell(k),mat='chrome',h=.007)
    mwS=basis(slope(0,.086),nn);plate('scr',mwS,rr(.108,.026,.003,3),.003,.0008,'screen')
    knob((0,-.415,.664),(0,0,1),.030,.022)
    for x in(-.046,.046): lathe('cup',[(.043,-.001),(.043,.003),(.040,.0045),(.0365,.003,'piano'),(.0355,-.045,'piano'),(.0001,-.047)],'chrome',28,T_((x,-.255,.6645)),50)
    fl=Matrix(((1,0,0,0),(0,1,0,-.345),(0,0,1,.6655),(0,0,0,1)))@Matrix.Rotation(math.pi,4,'Z')
    for k in range(4): button(fl,(k-1.5)*.036,0,.013,.0085,cell(7+k),mat='chrome',h=.0045)
    for x in(-.040,.040): lathe('cup2',[(.039,-.001),(.039,.003),(.036,.0045),(.033,.003,'piano'),(.032,-.045,'piano'),(.0001,-.047)],'chrome',28,T_((x,.60,.6105)),50)
    ctw=[(-.75+1.5*k/16) for k in range(17)];c9,s9=math.cos(rad(-9)),math.sin(rad(-9));tube('waist',[(x,-.700+.0375*c9-.084*s9+.027*(x/.75)**2,.940-.0375*s9-.084*c9) for x in ctw],.0052,'chrome',7)
    # 仪表台两端封板（开门时露出）
    for s in(-1,1):
        P=[(-1.130,.700),(-.80,.672),(-.690,.690),(-.640,.722),(-.612,.770),(-.606,.840),(-.625,.862),(-.655,.868),(-.655,1.012),(-.618,1.022),(-.612,1.044),(-.640,1.080),(-.70,1.090),(-.85,1.088),(-1.00,1.066),(-1.130,1.030)]
        for _ in range(2): P=[tuple(np.array(P[i])*(1-t)+np.array(P[(i+1)%len(P)])*t) for i in range(len(P)) for t in(.25,.75)] if _==0 else P
        mw=Matrix(((0,0,s,s*.752),(1,0,0,0),(0,1,0,0),(0,0,0,1)));o=plate('dcap',mw,P,.013,.005,'leatherB',seg=2)
    # 中央储物箱后脸：双出风口、触控条、USB
    rc=basis((0,.266,.555),(0,1,0));frame(rc,.1055,.0785,.012,.0022,z=.0005)
    for x in(-.052,.052): vent(rc@Vector((x,.036,.0015)),(0,1,0),.027)
    plate('rcs',rc@T_((0,-.022,0)),rr(.084,.0155,.005,4),.0022,.0008,'piano');plate('rcd',rc@T_((0,-.022,.0022)),[(-.081,-.0135),(.081,-.0135),(.081,.0135),(-.081,.0135)],.0004,0,'screen',ui=uvpx(0,480,540,90))
    for x in(-.072,.072): knob(rc@Vector((x,-.056,0)),(0,1,0),.0105,.012)
    for x in(-.022,.022): plate('usb',rc@T_((x,-.056,0)),rr(.0135,.0072,.003,3),.0016,.0006,'chrome');plate('usbh',rc@T_((x,-.056,.0016)),rr(.0095,.0036,.0015,2),.0002,0,'piano',seg=1)
def wheel():
    sw=Vector((.42,-.432,.918));ax=Vector((0,.90,.42)).normalized();mw=basis(sw,ax);R=.182;n_=60;K=14
    aa=np.linspace(0,2*math.pi,n_+1);C=np.array([mw@Vector((R*math.cos(a),R*.985*math.sin(a),0)) for a in aa]);rm=I.tube('rim',C.tolist(),.0142,'leatherB',K,False,(1,1.12))
    co=np.array([v.co for v in rm.data.vertices]);k_=int(np.argmin(np.linalg.norm(co[:K]-np.array(sw),axis=1)));dl=np.abs((np.tile(np.arange(K),n_+1)-k_+K//2)%K-K//2)*(2*math.pi*.0142/K);s_=np.repeat(aa*(R-.014),K)
    I.qat(rm,np.c_[np.zeros(len(dl)),s_,np.zeros(len(dl))],np.c_[dl,np.full((len(dl),2),.2)]);add(rm)
    tube('rimc',[mw@Vector(((R-.0128)*math.cos(a),(R-.0128)*.985*math.sin(a),.0052)) for a in np.linspace(0,2*math.pi,56,endpoint=False)],.0022,'chrome',5,True)
    lathe('boss',[(.060,-.030),(.071,-.016),(.074,-.004),(.0725,.0035),(.066,.0085),(.050,.0112),(.030,.0125),(.0001,.0130)],'leatherB',36,mw,70)
    lathe('bossr',[(.0225,.0110),(.0222,.0142),(.0195,.0150),(.0178,.0135)],'chrome',28,mw,60);lathe('bossf',[(.0185,.0137),(.0001,.0145)],'piano',28,mw,60)
    tube('bossg',[mw@Vector((.0600*math.cos(a),.0600*math.sin(a),.0098)) for a in np.linspace(0,2*math.pi,40,endpoint=False)],.0011,'piano',5,True)
    for a in(10,170,270):
        a=rad(a);c,s=math.cos(a),math.sin(a);tube('spk',[mw@Vector((c*r,s*r,.012*(1-(r-.06)/.12))) for r in np.linspace(.055,R-.004,6)],lambda t:.017-.006*math.sin(t*math.pi*.9),'piano',12,sq=(1,.38))
        for o in(-1,1): tube('spc',[mw@Vector((c*r-s*o*.0125,s*r+c*o*.0125,.0135*(1-(r-.06)/.12)+.003)) for r in np.linspace(.062,R-.010,6)],.0017,'chrome',5)
    for i,(sx,ang) in enumerate(((1,10),(-1,170))):
        a=rad(ang);bz=mw@T_((math.cos(a)*.105,math.sin(a)*.105,.0145))@Matrix.Rotation(rad(-sx*0+(10 if sx>0 else -10)),4,'Z');plate('wbz',bz,rr(.024,.0165,.006,4),.004,.0015,'piano')
        for k in range(3): button(bz@T_((0,0,.004)),(k-1)*.0145,0,.0062,.0120,cell(12+i*3+k),h=.0014)
    tube('col',[sw-ax*.028,sw-ax*.034,sw-ax*.06,sw-ax*.30],lambda t:.026+.010*min(1,t*1.6),'leatherB',16,sq=(1.45,1.0));tube('colr',[sw-ax*.026,sw-ax*.032],.0275,'chrome',18,sq=(1.4,1.0))
    for s in(-1,1): tube('stalk',[sw-ax*.075+Vector((s*.03,0,0)),sw-ax*.062+Vector((s*.10,0,.012)),sw-ax*.055+Vector((s*.150,0,.022))],lambda t:.0052+.0022*t,'chrome' if s>0 else 'piano',9)
    # 踏板：金属面 + 橡胶条，吊臂，左脚休息板
    pn=Vector((0,.80,.60)).normalized()
    for x,z,w,h in((.330,.405,.026,.072),(.455,.425,.044,.034)):
        m=basis((x,-.955,z),pn);plate('ped',m,rr(w,h,.008,4),.009,.0025,'chrome')
        for k in range(4 if h>.05 else 3): y=(k-(1.5 if h>.05 else 1))*(.030 if h>.05 else .020);plate('pr',m@T_((0,y,.009)),rr(w*.76,.0055,.003,3),.003,.001,'rubber',seg=1)
        tube('parm',[m@Vector((0,h*.4,0)),(x,-1.00,z+.12),(x,-1.02,z+.30)],.009,'piano',8)
    m=basis((.655,-.93,.345),(0,.72,.69));plate('dead',m,rr(.044,.105,.010,4),.012,.003,'plastic')
    for k in range(5): plate('dr',m@T_((0,(k-2)*.037,.012)),rr(.034,.0065,.003,3),.003,.001,'rubber',seg=1)
# ---------- 车门
def xd(z): return .757-.03*(z-.75)
def doors():
    for g,y0,y1,sd in(('doorFL',-.83,.065,1),('doorRL',.215,.965,1),('cabin',-.83,.065,-1),('cabin',.215,.965,-1)):
        ym=(y0+y1)/2;rear=y0>0;f=lambda x,y,z:(sd*x,y,z);dv=(-sd,0,0)
        fm=lambda z,y,off=0:Matrix(((0,0,-sd,sd*(xd(z)-off)),(sd,0,0,y),(0,1,-0.0,z),(0,0,0,1)))   # 局部 x=y*sd, y=z, 法线朝内
        # 底板：带圆角的整块
        Fs=lambda x,y,z:Vector(f(xd(y+.640)+.045-z,ym+sd*x,.640+y));plate('slab',None,rr((y1-y0)/2,.346,.022,5),.045,.010,'leatherB',g,3,F=Fs)
        Fw=lambda x,y,z:Vector(f(xd(.898+y)-z-.0035*math.cos(min(abs(y)/.031,1)*1.57),ym+sd*x,.898+y))
        hl=(y1-y0)/2-.013;o=[(x,-.030) for x in np.linspace(-hl,hl,5)]+[(hl,0)]+[(x,.030) for x in np.linspace(hl,-hl,5)]+[(-hl,0)];plate('wood',None,o,.0115,.003,'wood',g,2,F=Fw)
        for zz in(.9335,.8635): tube('dtrim',[f(xd(zz)-.0135,y,zz) for y in(y0+.014,ym,y1-.014)],.0040,'chrome',7,sq=(.75,1),g=g)
        hy=ym-.17 if not rear else ym+.17;mw=basis(f(xd(.898)-.0138,hy,.898),(-sd,0,.02))
        tube('hr',[mw@Vector((.060*math.copysign(abs(math.cos(a))**.6,math.cos(a)),.024*math.copysign(abs(math.sin(a))**.75,math.sin(a)),.004)) for a in np.linspace(0,2*math.pi,28,endpoint=False)],.0046,'chrome',6,True,g=g)
        plate('hin',mw,rr(.055,.019,.012,4),.0018,.0008,'piano',g,1);tube('hl',[mw@Vector((x,.001,.013+.006*math.sin((x+.045)/.09*math.pi))) for x in np.linspace(-.047,.040,9)],lambda t:.0052+.0035*math.sin(t*math.pi),'chrome',10,sq=(1.5,.8),g=g)
        # 扶手下托、拉手槽、开关盒
        c=ym+(.05 if not rear else -.03);al=(y1-y0)/2-.12;box('armb',f(.742,c,.648),(.034,al-.022,.024),.016,'leatherB',seg=3,g=g)
        sm_=Matrix(((0,-sd,0,sd*.720),(sd,0,0,c-al*.45),(0,0,1,.7205),(0,0,0,1)));plate('swp',sm_,rr(.088 if not rear else .05,.021,.008,4),.0045,.0015,'piano',g)
        for k in range(4 if not rear else 2): button(sm_@T_((0,0,.0045)),(k-(1.5 if not rear else .5))*.037*sd,0,.0135,.0098,cell(18+k%2),g,'chrome',.0040)
        plate('grip',basis(f(.6815,c+al*.35,.690),(-sd,0,0)),rr(.052,.0095,.0085,5),.0016,.0006,'chrome',g,1)
        # 扬声器、地毯踢脚、袋口镀铬
        sp=y0+.165 if not rear else y1-.150;speaker(basis(f(xd(.47)-.0,sp,.470),(-sd,0,.03)),.068,g)
        plate('kick',fm(.322,ym),rr((y1-y0)/2-.022,.020,.008,4),.006,.003,'carpet',g,1)
        a,b=(y0+.30,y1-.045) if not rear else (y0+.045,y1-.27);tube('pkt',[f(.7090+.0085+(.022*(1-min(1,min(y-a,b-y)/.03))**2),y,.507) for y in np.r_[a+.004,a+.014,a+.03,np.linspace(a+.06,b-.06,4),b-.03,b-.014,b-.004]],.0026,'chrome',6,g=g)
        # 门灯（下沿）
        if not rear: plate('dl',fm(.322,y1-.10,.006),rr(.030,.009,.004,3),.002,.0008,'chrome',g,1)
# ---------- 座椅硬件
def seats():
    for cx,tray in((.435,0),(-.435,1)):
        s=1 if cx>0 else -1;fr=lambda h,off,x=0:basis(SB(cx,x,h,bq(h)-off),(0,C17,-S17))
        for x in(-.052,.052):
            a,b=SB(cx,x,.56,-.024),SB(cx,x,.70,-.012);tube('post',[a,b],.0068,'chrome',10);lathe('pcol',[(.0135,-.004),(.0135,.004),(.010,.007),(.0065,.007)],'chrome',16,basis(SB(cx,x,.612,-.030),(0,S17,C17)))
        # 小桌板
        m=fr(.262,.0185)
        if not tray:
            plate('tbz',m@T_((0,0,-.014)),rr(.180,.078,.014,5),.018,.004,'piano');plate('tw',m@T_((0,0,.004)),rr(.169,.067,.010,5),.0095,.0028,'wood');frame(m,.1725,.0705,.0125,.0040,z=.0065,k=6,seg=7)
            tube('pull',[m@Vector((x,.046,z)) for x,z in((-.062,.012),(-.062,.026),(-.054,.032),(.054,.032),(.062,.026),(.062,.012))],.0044,'chrome',8)
        else:
            plate('tbz',m@T_((0,0,-.014)),rr(.180,.078,.014,5),.018,.004,'leatherB');plate('trc',m@T_((0,0,.004)),rr(.168,.066,.010,5),.0012,.0006,'suede',seg=1);frame(m,.1725,.0705,.0125,.0036,z=.0045,k=6,seg=6)
            tz=.7365;ty=.462;tm=Matrix.Translation((cx,ty,tz))@Matrix.Rotation(rad(1.5),4,'X')
            plate('tdn',tm@Matrix.Rotation(math.pi,4,'X'),rr(.166,.112,.014,5),.010,.004,'piano');plate('ttop',tm,rr(.166,.112,.014,5),.0075,.0030,'wood',seg=2);frame(tm,.168,.114,.016,.0044,z=.0015,k=6,seg=7)
            for sx in(-1,1): tube('tarm',[m@Vector((sx*.150,-.050,.004)),m@Vector((sx*.150,-.036,.030)),tm@Vector((sx*.150,-.095,-.012)),tm@Vector((sx*.150,.02,-.013))],.0058,'chrome',8,sq=(.7,1.3))
            cm=tm@T_((.2035,-.052,-.002));lathe('tcup',[(.0400,-.004),(.0415,.001),(.0390,.0045),(.0345,.0035),(.0335,-.004)],'chrome',28,cm,60);lathe('tcupb',[(.036,-.030),(.0375,-.028),(.0375,-.0245),(.0001,-.0245)],'piano',24,cm)
            for a in(40,140,270): c_,s_=math.cos(rad(a)),math.sin(rad(a));tube('tcr',[cm@Vector((.0385*c_,.0385*s_,.0)),cm@Vector((.0375*c_,.0375*s_,-.027))],.0022,'chrome',6)
            box('tcl',(-.024,-.0,-.003),(.022,.013,.005),.002,'chrome',cm)
        # 屏幕
        m=fr(.468,.0165);plate('sbz',m,rr(.104,.0625,.010,5),.016,.005,'piano',base=-.012);frame(m,.1045,.063,.0105,.0024,z=.0085,k=5,seg=6);plate('scr2',m@T_((0,.0045,.016)),[(-.094,-.048),(.094,-.048),(.094,.048),(-.094,.048)],.0004,0,'screen',ui=uvpx(0,0,600,306))
        for k in range(3): button(m@T_((0,-.0520,.0158)),(k-1)*.020,0,.0062,.0030,None,mat='chrome',h=.0014)
        # 地图袋镀铬扣、主板四周滚边
        E=[]
        for x,h in [(-.203,h) for h in np.linspace(.024,.552,8)]+[(x,.557) for x in(-.193,-.06,.06,.193)]+[(.203,h) for h in np.linspace(.552,.024,8)]: E.append(SB(cx,x*bw(h),h,bq(h)+.010*(abs(x)/.23)**4-.0035))
        tube('sbp',E,.0034,'piping',5)
        lathe('snap',[(.0085,-.002),(.0085,.002),(.0065,.0036),(.0001,.0036)],'chrome',14,fr(.128,.0495),50)
        # 椅底：滑轨、电动调节面板、座下出风口
        for sx in(-1,1): box('rail',(cx+sx*.165,-.150,.247),(.017,.300,.012),.004,'piano',seg=1);box('railt',(cx+sx*.165,-.150,.262),(.008,.290,.006),.002,'chrome',seg=1);box('leg',(cx+sx*.165,-.150,.285),(.022,.230,.030),.006,'plastic',seg=1)
        o=basis((cx+s*.2195,-.150,.392),(s,0,0));plate('sadj',o,rr(.150,.032,.015,5),.007,.003,'plastic')
        lx=1 if s<0 else -1;button(o@T_((0,0,.007)),lx*.045,-.002,.040,.0065,None,mat='chrome',h=.007);button(o@T_((0,0,.007)),-lx*.045,.002,.0065,.018,None,mat='chrome',h=.007)
        for k in range(3): button(o@T_((0,0,.007)),lx*(.098+.0*k),(k-1)*.0145,.010,.005,None,mat='chrome',h=.003)
        # 座椅后下部护板与出风口
        P=np.array([[SB(cx,x*(1-.02*k),h,bq(max(h,-.03))-.004-.006*math.sin(math.pi*k/4)) if k<4 else (cx+x*.93,.150,.300) for k,h in enumerate((.016,-.02,-.06,-.10,0))] for x in np.linspace(-.205,.205,7)]);grid('sbk',P,'plastic',dirv=(0,1,-.2))
        v=basis((cx,.100,.345),(0,1,.05));plate('uv',v,rr(.105,.026,.008,4),.010,.003,'plastic')
        for k in range(4): box('uvs',(0,(k-1.5)*.0105,.011),(.092,.0014,.004),.0008,'piano',v,1)
        # 安全带扣
        box('buck',(s*.150,.02,.585),(.010,.016,.040),.005,'piano',seg=2);box('buckr',(s*.150,.02,.6245),(.0065,.0105,.0018),.001,'chrome',seg=1);tube('buckt',[(s*.150,.03,.55),(s*.152,.05,.42)],.008,'belt',6)
    for s in(-1,1):   # 后排安全带扣
        for x in(.118,): box('buckr2',(s*x,1.035,.560),(.011,.018,.030),.004,'piano',Matrix(),2)
        a,b=(s*.385+.052,0),(s*.385-.052,0)
        for x in(s*.385-.052,s*.385+.052): tube('post',[(x,1.045+.50*.3584+.02,.505+.50*.9336),(x,1.045+.68*.3584+.005,.505+.68*.9336)],.0068,'chrome',9)
# ---------- 地面
def floor():
    def mat_(c,hx,hy,pad=None):
        m=T_((c[0],c[1],.2285));plate('mat',m,rr(hx,hy,.045,6),.013,.004,'carpet',seg=2);tube('matb',[m@Vector((x,y,.0105)) for x,y in rr(hx-.001,hy-.001,.044,6)],.0052,'leatherA',6,True,sq=(1.15,1))
        if pad:
            m2=m@T_((pad[0],pad[1],.012));plate('heel',m2,rr(pad[2],pad[3],.014,5),.004,.0018,'rubber',seg=1)
            for k in range(5): plate('hr',m2@T_((0,(k-2)*pad[3]*.36,.004)),rr(pad[2]*.86,.0045,.002,2),.0022,.0008,'rubber',seg=1)
        for sx in(-1,1): lathe('mst',[(.0105,.012),(.0105,.0165),(.008,.0185),(.0001,.0180)],'chrome',10,m@T_((sx*hx*.62,hy-.030,0)))
    for s in(-1,1): mat_((s*.445,-.640),.205,.232,(-.03,-.095,.105,.068) if s>0 else None);mat_((s*.425,.470),.215,.150)
    for s in(-1,1):   # 后排脚踏
        m=T_((s*.425,.262,.240))@Matrix.Rotation(rad(-24),4,'X');box('frb',(0,0,.010),(.165,.058,.016),.007,'plastic',m);plate('frc',m@T_((0,0,.026)),rr(.150,.044,.008,4),.005,.002,'carpet',seg=1)
        for y in(-.026,0,.026): plate('frr',m@T_((0,y,.031)),rr(.135,.0048,.003,2),.003,.001,'chrome',seg=1)
        for sx in(-1,1): box('fre',(sx*.168,0,.010),(.005,.060,.018),.003,'chrome',m,1)
    for s in(-1,1):   # 门槛
        box('jamb',(s*.846,.06,.190),(.041,1.02,.052),.010,'piano',seg=2)
        for yc,hl in((-.385,.36),(.60,.30)):
            m=Matrix(((0,1,0,s*.842),(1,0,0,yc),(0,0,1,.2422),(0,0,0,1)));plate('tread',m,rr(hl,.029,.008,4),.0040,.0014,'chrome',seg=1)
            for k in(-1,0,1): plate('trr',m@T_((0,k*.0155,.004)),rr(hl*.93,.0042,.003,2),.0022,.0008,'rubber',seg=1)
        # 侧裙内饰（座椅与门槛之间）
        P=[[(s*x,y,z) for x,z in((.800,.244),(.792,.262),(.775,.268),(.760,.262),(.752,.240))] for y in np.linspace(-.95,1.03,3)];grid('sill',P,'plastic',ref=(s*.776,.05,.1))
# ---------- 立柱、顶、后窗台
def shell():
    r=I.shell();bm=bmesh.new();bm.from_mesh(r.data)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if abs(f.calc_center_median().x)>.58 and -.02<f.calc_center_median().y<.36 and f.calc_center_median().z<1.36],context='FACES')
    bm.to_mesh(r.data);bm.free();fin(r,45,False);add(r)
    Z=[.262,.45,.70,.98,1.06,1.14,1.24,1.34,1.405];XZ=[.752,.745,.739,.733,.716,.694,.664,.634,.612];Y0=[.074,.074,.074,.076,.092,.106,.118,.126,.130];Y1=[.208,.208,.208,.208,.226,.244,.262,.272,.276]
    for s in(-1,1):
        P=[]
        for z,x,a,b in zip(Z,XZ,Y0,Y1):
            e=.040 if z>1.0 else .052;P.append([(s*(x+dx),y,z) for y,dx in((a,e),(a+.0015,.012),(a+.006,.0035),(a+.016,0),((a+b)/2,-.003),(b-.016,0),(b-.006,.0035),(b-.0015,.012),(b,e))])
        P=np.array(P);k=5;grid('bpl',P[:k-1],'leatherB',ref=(s*1.2,.14,.8));grid('bpu',P[k-2:],'headliner',ref=(s*1.2,.14,1.1))
        xw=lambda z:float(np.interp(z,Z,XZ));tube('bpt',[(s*(.7285),y,.982) for y in(.076,.09,.141,.192,.206)],.0036,'chrome',6)
        m=basis((s*(xw(.80)-.003),.141,.800),(-s,0,0));plate('bvp',m,rr(.046,.085,.014,5),.006,.0025,'piano');frame(m,.0405,.0785,.011,.0022,z=.0062)
        for k in range(6): box('bvs',(0,(k-2.5)*.0245,.006),(.036,.0016,.0065),.001,'chrome' if k in(2,) else 'piano',m@Matrix.Rotation(rad(-18),4,'X') if 0 else m,1)
        # 安全带：D 环 -> 沿柱垂下 -> 门槛锚点
        dm=basis((s*(xw(1.205)-.012),.178,1.205),(-s,0,.25));plate('dring',dm,rr(.036,.021,.010,5),.012,.004,'plastic',base=-.012);box('dr2',(0,-.004,.013),(.026,.0035,.004),.0018,'chrome',dm,1)
        b=[(1.200,.029),(1.12,.020),(1.0,.014),(.80,.016),(.60,.014),(.42,.014),(.335,.014)];W=.0235;P=[]
        for z,off in b:
            x=s*(xw(z)-off);yy=.178+.012*max(0,1-z)*0;P.append([(x-s*t,yy+w,z) for w,t in((-W,0),(W,0),(W,.0014),(-W,.0014))])
        P=np.array(P)+np.array([0,0,0]);P[:,:,1]+=np.interp([z for z,_ in b],[.33,.95,1.2],[.0,.0,.0])[:,None];P[:,:,0]-=s*np.where(np.array([z for z,_ in b])[:,None]<1.0,0,0)
        add(fin(orient(I.obj('belt',np.transpose(P,(1,0,2)).reshape(-1,3),[(i*7+j,((i+1)%4)*7+j,((i+1)%4)*7+j+1,i*7+j+1) for i in range(4) for j in range(6)]+[(0,7,14,21),(6,13,20,27)],[I.MATN.index('belt')]*26),(s*.72,.178,.76)),50,False))
        tm=basis((s*(xw(.93)-.018),.178,.90),(-s,0,0));plate('tong',tm,rr(.027,.017,.005,4),.006,.002,'plastic',base=-.004);plate('tong2',tm@T_((0,-.030,0)),rr(.015,.017,.003,3),.0025,.0008,'chrome',seg=1);plate('anc',basis((s*(xw(.33)-.014),.178,.325),(-s,0,0)),rr(.027,.020,.008,4),.010,.003,'plastic',base=-.01)
        # 后排安全带（靠背外侧到坐垫）
        P=[]
        for y,z in((1.315,1.085),(1.265,1.000),(1.205,.86),(1.150,.72),(1.098,.60)): P.append([(s*(.640+dx),y-.0,z) for dx in(-W,W)])
        P=np.array(P);grid('beltr',P,'belt',dirv=(0,-1,.4));plate('brs',basis((s*.640,1.320,1.092),(0,-.9,.45)),rr(.034,.014,.006,4),.008,.003,'plastic',base=-.01)
        # 顶部拉手
        for y in(-.10,.62): 
            hz=1.374;hx=.585;P=[(s*(hx+.012),y-.085,hz+.014),(s*(hx-.010),y-.078,hz-.006),(s*(hx-.022),y-.055,hz-.016),(s*(hx-.022),y+.055,hz-.016),(s*(hx-.010),y+.078,hz-.006),(s*(hx+.012),y+.085,hz+.014)];tube('grab',P,.0085,'leatherB',9,sq=(1,1.2));
            for q in(P[1],P[4]): lathe('gcap',[(.012,-.006),(.012,.006),(.009,.009),(.0001,.009)],'chrome',10,basis((q[0]+s*.004,q[1],q[2]+.006),(-s,0,-.6)))
        # 遮阳板
        mw=basis((s*.38,-.255,1.405),(0,.26,-.96));box('visor',(0,0,.006),(.19,.075,.009),.008,'leatherB',mw,3);plate('vism',mw@T_((0,.006,.0145)),rr(.072,.034,.006,4),.002,.0008,'plastic',seg=1)
    mw=basis((0,-.415,1.320),(0,.99,-.11));box('mir',(0,0,0),(.125,.034,.013),.011,'piano',mw,3);box('mirg',(0,0,.0125),(.119,.029,.0014),.001,'screen',mw,1)
    tube('mirs',[(0,-.425,1.33),(0,-.440,1.372),(0,-.452,1.392)],.010,'piano',9);tube('mirp',[(0,-.446,1.388),(0,-.456,1.398)],.021,'piano',12)
    hx=[-.70,-.655,-.586,-.495,-.365,-.2,0,.2,.365,.495,.586,.655,.70];hy={0:-.404,.2:-.402,.365:-.393,.495:-.379,.586:-.368,.655:-.372,.70:-.40};hz={0:1.427,.2:1.423,.365:1.416,.495:1.404,.586:1.390,.655:1.352,.70:1.300}
    tube('header',[(x,hy[abs(x)]+.040,hz[abs(x)]-.013) for x in hx],.0165,'leatherB',12,sq=(3.5,1))
    # 顶灯盒
    m=basis((0,-.205,1.434),(0,.03,-1));plate('ohc',m,rr(.080,.115,.022,5),.024,.009,'leatherB',seg=3,base=-.02)
    for sx in(-1,1): plate('ohl',m@T_((sx*.040,.045,.024)),rr(.026,.030,.009,4),.003,.0012,'chrome',seg=1,cap='plastic');button(m@T_((0,0,.024)),sx*.024,-.035,.018,.012,cell(20+(sx>0)),h=.004)
    m=basis((0,.62,1.452),(0,-.03,-1));plate('ohr',m,rr(.075,.055,.018,5),.018,.007,'leatherB',seg=2,base=-.02)
    for sx in(-1,1): plate('ohrl',m@T_((sx*.036,0,.018)),rr(.024,.030,.009,4),.003,.0012,'chrome',seg=1,cap='plastic')
    # 后窗台：扬声器格栅
    for s in(-1,1): speaker(basis((s*.42,1.66,1.062),(0,-.03,1)),.072)
# ---------- 后备箱内衬
def bay(D):
    J=json.load(open(D+'/bay.json'));P=np.array(J['neck']);TG=np.array(J['tgt']);B=G.BAY;off=.014;n=len(P);c=np.array((0,2.25,.86))
    t=np.roll(P,-1,0)-np.roll(P,1,0);nn=np.cross(t,TG-P);nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-9);nn*=np.sign(((c-P)*nn).sum(1))[:,None]
    for _ in range(3): nn=nn+np.roll(nn,1,0)+np.roll(nn,-1,0);nn/=np.linalg.norm(nn,axis=1,keepdims=True)
    A0=P+nn*.0016;A1=P+(TG-P)*.10+nn*.006;T2=TG+nn*off;R=np.stack([A0,A1,(A1+T2)/2+nn*.002,T2],1);keep=np.r_[0:n:2];grid('neck',R[keep],'plastic','bay',closed=True,dirv=None,ref=(0,2.25,3.0) if 0 else (0,2.25,-50));L[-1]=orient(L[-1],None,(0,0,1)) if 0 else L[-1]
    # 朝向：内圈应朝箱口中心
    o=L[-1];me=o.data;s=sum((Vector(c)-p.center).dot(p.normal)*p.area for p in me.polygons)
    if s<0: me.flip_normals()
    Y=[B['y0']+off,1.75,1.955,2.02,2.05,2.08,2.15,2.25,2.35,2.42,B['y1']-off];rt=T2[(T2[:,0]>.2)&(TG[:,1]>1.956)&(TG[:,1]<B['y1']-.001)];rt=rt[np.argsort(rt[:,1])];rows=[]
    for y in Y:
        xt,zt=(.60-off,B['zc']-off) if y<1.96 else (float(np.interp(y,rt[:,1],rt[:,0])),float(np.interp(y,rt[:,1],rt[:,2])));s=G.bay_sec(y,xt,zt,off);rows.append([(-x,y,z) for x,z in s[::-1]]+[(x,y,z) for x,z in s[1:]])
    rows=np.array(rows);o=grid('liner',rows,'carpet','bay',ref=(0,2,.65));o.data.flip_normals()
    m=rows.shape[1];V=[tuple(v) for v in rows[0]];o=I.obj('part',V,[tuple(range(m))],[I.MATN.index('carpet')],group='bay');add(orient(o,None,(0,1,0)))
    V=[tuple(rows[0][0]),tuple(rows[2][0]),tuple(rows[2][-1]),tuple(rows[0][-1])];o=I.obj('ceil',V,[(0,1,2,3)],[I.MATN.index('carpet')],group='bay');add(orient(o,None,(0,0,-1)))
    e=rows[-1];tr=T2[TG[:,1]>B['y1']-.001];tr=tr[np.argsort(np.arctan2(tr[:,2]-.95,tr[:,0]))];pol=[Vector((x,z)) for x,_,z in e]+[Vector((x,z)) for x,_,z in tr[::-1]]
    r=delaunay_2d_cdt(pol,[],[list(range(len(pol)))],1,1e-5);o=I.obj('rearw',[(v.x,B['y1']-off,v.y) for v in r[0]],r[2],[I.MATN.index('carpet')]*len(r[2]),group='bay');add(orient(o,None,(0,-1,0)))
    z0=B['z0']+off;W=lambda x,y,z=0.:T_((x,y,z0+z))
    # 地板：备胎盖板、滑轨、固定环、皮滚边
    m=W(0,2.005);plate('spare',m,rr(.405,.375,.030,6),.011,.004,'carpet','bay',2);tube('sprb',[m@Vector((x,y,.009)) for x,y in rr(.404,.374,.029,7)],.0046,'leatherA',7,True,g='bay')
    h=m@T_((0,.300,.0108));plate('hnd',h,rr(.052,.030,.008,5),.0032,.0012,'chrome','bay',1);plate('hnd2',h@T_((0,0,.0032)),rr(.043,.021,.005,4),.0004,0,'piano','bay',1);tube('hring',[h@Vector((x,y-.002,.0068)) for x,y in rr(.030,.013,.011,5)],.0030,'chrome',7,True,g='bay');box('hrp',(0,.013,.006),(.012,.004,.004),.0015,'chrome',h,1,'bay')
    for s in(-1,1):
        m=W(s*.478,1.985);plate('rail',m,rr(.015,.40,.005,3),.007,.0022,'chrome','bay',1);plate('railg',m@T_((0,0,.007)),rr(.0052,.385,.002,2),.0004,0,'piano','bay',1)
        for y in(-.30,.31):
            q=m@T_((0,y,.0072));box('dbl',(0,0,.004),(.0125,.017,.005),.002,'chrome',q,1,'bay');tube('dr',[q@Vector((0,.021*math.cos(a),.009+.019*math.sin(a))) for a in np.linspace(0,math.pi,8)]+[q@Vector((0,-.021,.008)),q@Vector((0,.021,.008))],.0030,'chrome',6,True,g='bay')
        # 侧围：凸起饰板 + 皮拉带 + 灯
        sx=.7005-off+.0;m=basis((s*.7005,2.205,.540),(-s,0,0));plate('sidp',m,rr(.112,.105,.022,5),.012,.005,'leatherA','bay',2);frame(m,.0925,.0855,.015,.0018,'piping','bay',.0115);button(m@T_((0,0,.012)),0,.066,.026,.0095,None,'bay','chrome',.005)
        m=basis((s*.5860,1.76,.500),(-s,0,0));plate('sidf',m,rr(.175,.105,.022,5),.010,.004,'leatherA','bay',2);frame(m,.156,.087,.015,.0018,'piping','bay',.0095)
        for k in(-1,1): tube('net',[m@Vector((k*.150,-.09,.012)),m@Vector((k*.150,.03,.012))],.0030,'chrome',6,g='bay')
        P=[[m@Vector((x,y,.012+z*(1-(x/.152)**2)**.5)) for x in np.linspace(-.150,.150,7)] for y,z in((-.094,.002),(-.080,.026),(-.04,.036),(.010,.034),(.026,.030))];grid('pock',P,'leatherB','bay',dirv=(-s,0,0));tube('pockc',P[-1],.0030,'chrome',6,g='bay')
        m=basis((s*.585,1.90,.880),(-s,0,-.2));plate('lampf',m,rr(.034,.013,.006,4),.004,.0015,'chrome','bay',1,cap='plastic')
    # 前隔板两条皮拉带（盖在软包上）与滑雪孔把手
    for x in(-.37,.37):
        q=[(.455,.012),(.475,.0265),(.60,.0305),(.735,.0265),(.756,.012)];P=[[(x+w,1.531+.016*(z-.44)+d,z) for w in(-.017,-.015,.015,.017)] for z,d in q];P=np.array(P);P[:,[0,3],1]-=.003;grid('strap',P,'leatherB','bay',dirv=(0,1,0));m=basis((x,1.5635,.610),(0,1,0));frame(m,.0235,.0165,.004,.0028,'chrome','bay',.002,3);
        for z in(.480,.735): lathe('strs',[(.006,0),(.006,.002),(.0001,.003)],'chrome',10,basis((x,1.558+.0*z,z),(0,1,0)),50,'bay')
    # 箱口后缘镀铬护板
    NK=np.array(J['neck']);sel=[i for i in range(n) if abs(NK[i][0])<.33 and NK[i][1]>2.4 and NK[i][2]<.70]
    P1=np.array(sorted([NK[i] for i in sel],key=lambda p:p[0]))[::3];Q=[];prof=[(-.080,.0025,1),(-.078,.0098,0),(-.074,.0120,0),(-.012,.0120,0),(-.007,.0100,0),(-.005,.002,0)]
    for p in P1: Q.append([(p[0]*(1 if d>-.03 else .985),p[1]+d,p[2]+h) for d,h,_ in prof])
    if len(Q)>2: grid('sillp',Q,'chrome','bay',dirv=(0,-.2,1))
    if len(Q)>2:
        for d in(-.060,-.045,-.030): tube('sillr',[(q[0]*.93,q[1]+d,q[2]+.0126) for q in P1],.0030,'rubber',5,sq=(1.4,.8),g='bay')
# ---------- 箱盖内衬
def lid(D):
    g='trunk';S=G.Lid.load(D+'/lid_surf.npz');O=S.out;V2=[];Dp=[];E_=[];n0=0;last=None
    def push(x,s,d): # 牌照坑一带外皮更深，内衬随之加深
        y=S.F(np.array([x]),np.array([s]),0)[0];return d+.016*G.sm(.52,.42,abs(x))*G.sm(1.01,.95,y[2])*G.sm(.66,.74,y[2])
    def ring_(o,n):
        R=G.ring(O,o,n);sb=O[:,1].max();R=R.copy();lim=sb-.115;R[:,1]=np.where(R[:,1]>lim,lim+(R[:,1]-lim)*.0+.0,R[:,1]) if o>0 else R[:,1];return R
    for o,d,n in((.066,.036,84),(.069,.046,84),(.076,.0515,84),(.088,.0535,72)):
        R=G.ring(O,o,n);lim=O[:,1].max()-.110-(o-.066);R[:,1]=np.minimum(R[:,1],lim);m=len(R);E_+=[(n0+i,n0+(i+1)%m) for i in range(m)];V2+=R.tolist();Dp+=[d]*m;n0+=m;last=R
    lo,hi=last.min(0),last.max(0)
    for x in np.linspace(lo[0]+.05,hi[0]-.05,11):
        for s in np.linspace(lo[1]+.05,hi[1]-.05,9):
            if np.linalg.norm(last-[x,s],axis=1).min()>.035: V2.append([x,s]);Dp.append(.0545)
    vo,_,fo,ov,_,_=delaunay_2d_cdt([Vector(v) for v in V2],E_,[list(range(84))],1,1e-6);d=np.array([Dp[q[0]] if q else .054 for q in ov]);v=np.array([tuple(p) for p in vo]);d=np.array([push(a[0],a[1],b) for a,b in zip(v,d)])
    o=I.obj('lidl',S.F(v[:,0],v[:,1],d),fo,[I.MATN.index('carpet')]*len(fo),group=g);add(fin(orient(o,None,(0,-.3,-1)),40,False))
    def at(x,s,d=.0545):
        p=S.F(np.array([x,x,x+.01]),np.array([s,s+.01,s]),0)+0;q=S.F(np.array([x]),np.array([s]),push(x,s,d))[0];ds=Vector(p[1]-p[0]);dx=Vector(p[2]-p[0]);nz=ds.cross(dx).normalized()
        if nz.z>0: nz=-nz
        u=Vector((-1,0,0));vv=nz.cross(u).normalized();u=vv.cross(nz);m=Matrix((u,vv,nz)).transposed().to_4x4();m.translation=Vector(q);return m   # 开盖后从车尾看：+y 向上
    m=at(0,.36);
    # 三角警示牌盒：槽 + 盒 + 卡扣 + 图标
    plate('wcb',m,rr(.262,.052,.014,5),.008,.003,'plastic',g,2,base=-.012);plate('wc',m@T_((0,0,.008)),rr(.246,.038,.012,5),.026,.007,'leatherA',g,3)
    for sx in(-1,1):
        q=m@T_((sx*.165,0,0));P=[[q@Vector((x,y,z)) for x in(-.013,-.0115,.0115,.013)] for y,z in((-.050,.009),(-.043,.020),(-.040,.0345),(0,.0365),(.040,.0345),(.043,.020),(.050,.009))];grid('wst',P,'leatherB',g,dirv=tuple(m.to_3x3()@Vector((0,0,1))));frame(q,.0165,.0115,.003,.0024,'chrome',g,.0385,3)
    plate('wcd',m@T_((0,0,.034)),rr(.040,.0285,.006,4),.0008,0,'decal',g,1,uvpx(620,0,280,200))
    # 拉手：皮带环 + 镀铬座，位于后缘
    m=at(.165,.640);P=[]
    for t in np.linspace(0,math.pi,9): P.append([m@Vector((-.062*math.cos(t),y,.004+.034*math.sin(t)**.7)) for y in(-.0135,-.012,.012,.0135)])
    P=np.array(P);grid('hdl',P,'leatherA',g,dirv=tuple(m.to_3x3()@Vector((0,0,1))));P2=P-np.array(m.to_3x3()@Vector((0,0,.003)));grid('hdl2',P2,'leatherB',g,dirv=tuple(m.to_3x3()@Vector((0,0,-1))))
    for sx in(-1,1): plate('hdb',m@T_((sx*.064,0,0)),rr(.013,.017,.005,4),.006,.002,'chrome',g,1)
    # 关盖电动按钮、照明灯、镀铬压条
    m=at(-.150,.640);plate('cbz',m,rr(.036,.015,.006,4),.004,.0015,'piano',g,1);button(m@T_((0,0,.004)),-.015,0,.012,.0095,cell(22),g,'chrome');button(m@T_((0,0,.004)),.015,0,.012,.0095,cell(23),g,'chrome')
    m=at(0,.645);plate('lmp',m,rr(.055,.012,.006,4),.004,.0015,'chrome',g,1,cap='plastic')
    R=G.ring(O,.100,70);lim=O[:,1].max()-.148;R[:,1]=np.minimum(R[:,1],lim);pts=S.F(R[:,0],R[:,1],0);nd=[S.F(np.array([a]),np.array([b]),push(a,b,.0550))[0].tolist() for a,b in R];tube('lpp',nd,.0032,'leatherA',5,True,g=g)
# ---------- 剔除任何机位都看不到的硬质面（软包整块保留，uv 占位需要完整）
def cull(D):
    from mathutils.bvhtree import BVHTree
    import random
    random.seed(3);S=json.load(open(D+'/stations.json'));H=json.load(open(D+'/meta.json'))['hinge'];VP=[]
    K=[]
    for e in S: K+=[(k['pos'],k['target']) for k in e.get('via',[])]+[(e['pos'],e['target'])]
    for a,b in zip(K,K[1:]+K[-1:]):
        for t in(0,.5): VP.append(Vector(a[0]).lerp(Vector(b[0]),t))
    VP+=[p+Vector([random.uniform(-.09,.09) for _ in range(3)]) for p in VP for _ in range(2)]
    VP+=[Vector((x,y,z)) for x in(-.35,0,.35) for y in(-.35,.45,.95) for z in(1.0,1.25)]
    OR=[Vector((r*math.cos(a),r*1.25*math.sin(a),z)) for a in np.linspace(0,2*math.pi,14,endpoint=False) for r,z in((2.6,1.25),(3.6,1.7))]
    dg=bpy.context.evaluated_depsgraph_get();Me={}
    for o in L:
        if o.modifiers: me=bpy.data.meshes.new_from_object(o.evaluated_get(dg));o.modifiers.clear();o.data=me
    def tree(gs):
        V=[];F=[]
        for o in L:
            if o['group'] in gs: k=len(V);V+=[v.co.copy() for v in o.data.vertices];F+=[tuple(k+i for i in p.vertices) for p in o.data.polygons]
        return BVHTree.FromPolygons(V,F)
    n0=n1=0
    for g in('cabin','doorRL','doorFL','bay','trunk'):
        T=tree(('cabin','doorRL') if g in('cabin','doorRL') else (g,));P=VP+OR
        if g in('doorFL','trunk'):
            h=H[g];M=(T_(h['o'])@Matrix.Rotation(rad(h['deg']),4,Vector(h['axis']))@T_(-Vector(h['o']))).inverted();P=[M@p for p in VP+OR]+(VP if g=='doorFL' else [])
        for o in L:
            if o['group']!=g or 'uph' in o: continue
            me=o.data;dead=[];last=0
            for f in me.polygons:
                c=f.center;n0+=len(f.vertices)-2;ok=False;q=[c]+[c.lerp(me.vertices[i].co,.8) for i in list(f.vertices)[:4]]
                order=[last]+list(range(len(P)))
                for i in order:
                    p=P[i]
                    for a in q[:1] if i%2 else q:
                        d=a-p;l=d.length;h=T.ray_cast(p,d/l,l-.0012)
                        if h[0] is None: ok=True;last=i;break
                    if ok: break
                if not ok: dead.append(f.index);n1+=len(f.vertices)-2
            if dead:
                ca=np.zeros(len(me.loops)*3,np.float32);me.corner_normals.foreach_get('vector',ca);ca=ca.reshape(-1,3);dd=set(dead);keep=np.concatenate([np.arange(f.loop_start,f.loop_start+f.loop_total) for f in me.polygons if f.index not in dd]) if len(dd)<len(me.polygons) else []
                bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table();bmesh.ops.delete(bm,geom=[bm.faces[i] for i in dead],context='FACES');bm.to_mesh(me);bm.free()
                if len(me.polygons): me.normals_split_custom_set(ca[keep].tolist())
    for o in [o for o in L if not len(o.data.polygons)]: L.remove(o);bpy.data.objects.remove(o)
    print('LOG 剔除',n1,'/',n0)
# ---------- 合并
def join(L):
    Gp={};NP=0;res=[]
    for o in L: Gp.setdefault(o['group'],[]).append(o)
    for g,Q in Gp.items():
        dg=bpy.context.evaluated_depsgraph_get()
        for o in Q:
            if o.modifiers: me=bpy.data.meshes.new_from_object(o.evaluated_get(dg));o.modifiers.clear();o.data=me
            me=o.data
            if 'quilt' not in me.attributes: setq(o,np.zeros((len(me.vertices),3)))
            n=np.zeros(len(me.loops)*3,np.float32);me.corner_normals.foreach_get('vector',n);me.normals_split_custom_set(n.reshape(-1,3).tolist())
            if 'uph' not in o:
                while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
                me.uv_layers.new(name='uv1')
            me.attributes.new('uph','FLOAT','FACE').data.foreach_set('value',np.full(len(me.polygons),float('uph' in o and (NP:=NP+1)),np.float32))
        bpy.ops.object.select_all(action='DESELECT')
        for o in Q: o.select_set(True)
        bpy.context.view_layer.objects.active=Q[0]
        if len(Q)>1: bpy.ops.object.join()
        o=Q[0];o.name='int__'+g;o.data.name=o.name;o['int']=1
        for k in list(o.keys()):
            if k=='uph': del o['uph']
        res.append(o);print('LOG',o.name,sum(len(p.vertices)-2 for p in o.data.polygons),flush=True)
    return res
def main():
    sdf,uph,D,out=sys.argv[sys.argv.index('--')+1:][:4]
    bpy.ops.wm.read_factory_settings(use_empty=True);I.M=mats();cnt={}
    def step(f,*a):
        k=len(L);f(*a);bpy.context.view_layer.update();cnt[f.__name__]=len(L)-k,k
    for f,a in((soft,(sdf,uph)),(dash,()),(wheel,()),(doors,()),(seats,()),(floor,()),(shell,()),(bay,(D,)),(lid,(D,))): step(f,*a)
    dg=bpy.context.evaluated_depsgraph_get();tot=0
    for k,(n,a) in cnt.items(): c=sum(sum(len(p.vertices)-2 for p in o.evaluated_get(dg).data.polygons) for o in L[a:a+n]);tot+=c;print('LOG',k,n,c)
    print('LOG total',tot)
    if os.environ.get('PARTS'):
        C={}
        for o in L: k=o.name.split('.')[0];C[k]=C.get(k,0)+sum(len(p.vertices)-2 for p in o.evaluated_get(dg).data.polygons)
        print('LOG',sorted(C.items(),key=lambda x:-x[1])[:40])
    if not os.environ.get('NOCULL'): cull(D)
    res=join(L)
    if not os.environ.get('NOUV'):
        from int_sedan_uv import unwrap
        res=[o for o in res];unwrap(res,'uv1',66,float(os.environ.get('MG','.0009')))
    bpy.ops.wm.save_as_mainfile(filepath=out)
main()
