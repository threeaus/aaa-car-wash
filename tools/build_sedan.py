"""豪华轿车外观 v2：在 build_ext.py 的流程上去掉车轮、补灯腔、切出 trunk 组（带厚度内板/锁/鹅颈铰链）、箱口翻边与密封条、
行李舱毛坯、门内衬、扩大轮拱内衬 -> ext_sedan.blend + meta.json + lid_surf.npz
Blender -b --factory-startup --python build_sedan.py -- <ghost_kurojishi_ccby.glb> <outdir>"""
import bpy,bmesh,sys,time,math,random,json,os
import numpy as np
from collections import defaultdict
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.dont_write_bytecode=True
import sedan_geo as G
SRC,OUT=sys.argv[sys.argv.index('--')+1:][:2];T0=time.time()
def log(*a): print('LOG',round(time.time()-T0,1),*a,flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=SRC)
S=2.7;GZ=.733
CLS={'primary_paint':'paintA','secondary_paint':'paintB','ext_chrome':'chrome','ext_gloss':'gloss','ext_matte':'matte','windshield1':'glass','mirror_glass':'mirror','light_glass':'lens','extra_light_glass':'lens','brake_light_glass':'lensred','hdlight_inner_glass':'lampglass','tailinght_inner_glass':'lampred','tailight_red_strip':'lampred','ext_light':'lampin','headlight_beam':'lampin','hdlight_inner_chrome':'lampin','tailight_int_chrome':'lampin','small_light':'drl','wheel_rubber':'rubber','rim':'rim','brake':'brake','int_blocking':'int'}
def part(i): return 'trunk' if i in(36,37,38) else 'doorRL' if 39<=i<=51 else 'doorFL' if 82<=i<=99 else 'body'
HINGE=dict(doorFL=dict(o=[.90,-.86,.60],axis=[0,0,1],deg=-70),trunk=dict(o=[0,1.600,.950],axis=[1,0,0],deg=70))
WH=[(n,(sx*.825,y,.372)) for n,sx,y in(('FL',1,-1.784),('FR',-1,-1.784),('RL',1,1.501),('RR',-1,1.501))]
mats={}
def mat(n):
    if n not in mats: mats[n]=bpy.data.materials.new('m_'+n)
    return mats[n]
objs=[];ID={}
for o in list(bpy.data.objects):
    if o.type!='MESH': continue
    i=int(o.name.split('.')[1]) if '.' in o.name else 0;c=CLS[o.data.materials[0].name.replace('_shad','')]
    if i in(88,70): c='matte'   # 前三角窗内饰板
    if c in('int','rubber','rim','brake') or i==129: bpy.data.objects.remove(o);continue
    me=o.data;mw=o.matrix_world.copy()
    for v in me.vertices: v.co=(mw@v.co)*S+Vector((0,0,GZ))
    o.parent=None;o.matrix_world.identity();o['cls']=c;o['part']=part(i);o['src']=i;objs.append(o);ID[i]=o
for o in list(bpy.data.objects):
    if o.type!='MESH': bpy.data.objects.remove(o)
log('imported',len(objs))
# ---------- 新件工具
def add(name,g,c,V,F,sharp=40,ref=None,smooth=True,weld=1e-5):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(map(float,v)) for v in V],[],[tuple(map(int,f)) for f in F]);bm=bmesh.new();bm.from_mesh(me)
    if weld: bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=weld)
    bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=1e-6);bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    if ref is not None:   # 开口件：指定从 ref 点能看到正面
        s=sum((Vector(ref)-f.calc_center_median()).normalized().dot(f.normal)*f.calc_area() for f in bm.faces)
        if s<0: bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
    bm.to_mesh(me);bm.free();me.uv_layers.new(name='uv0');me.polygons.foreach_set('use_smooth',np.full(len(me.polygons),smooth));me.set_sharp_from_angle(angle=math.radians(sharp))
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o['cls']=c;o['part']=g;o['src']=-1;o['new']=1;objs.append(o);return o
def loft(rows,closed=True,capa=False,capb=False):
    """rows: 等长点环列表"""
    n=len(rows[0]);V=[p for r in rows for p in r];F=[]
    for i in range(len(rows)-1):
        for k in range(n if closed else n-1): F.append((i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k))
    if capa: F.append(tuple(range(n)))
    if capb: F.append(tuple((len(rows)-1)*n+k for k in range(n)))
    return V,F
def tube(name,g,c,P,r,seg=10,closed=False,sq=(1,1),up=(1,0,0),sharp=50):
    P=[Vector(p) for p in P];n=len(P);R=[];prev=None
    for i,p in enumerate(P):
        t=((P[(i+1)%n] if closed or i<n-1 else p)-(P[i-1] if closed or i>0 else p)).normalized();a=(prev-t*prev.dot(t)).normalized() if prev else (Vector(up)-t*Vector(up).dot(t)).normalized();prev=a;b=t.cross(a)
        R.append([tuple(p+a*math.cos(2*math.pi*k/seg)*r*sq[0]+b*math.sin(2*math.pi*k/seg)*r*sq[1]) for k in range(seg)])
    if closed: R.append(R[0])
    V,F=loft(R,True,not closed,not closed);return add(name,g,c,V,F,sharp)
def rbox(name,g,c,ce,h,r,mw=Matrix(),seg=2):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=2)
    for v in bm.verts: v.co=Vector((v.co.x*h[0],v.co.y*h[1],v.co.z*h[2]))
    bmesh.ops.bevel(bm,geom=bm.edges[:],offset=r,segments=seg,profile=.5,affect='EDGES');V=[tuple(mw@(v.co+Vector(ce))) for v in bm.verts];bm.verts.index_update();F=[tuple(v.index for v in f.verts) for f in bm.faces];bm.free();return add(name,g,c,V,F,35)
def lathe(name,g,c,prof,mw,seg=28,sharp=35):
    R=[[tuple(mw@Vector((r*math.cos(2*math.pi*k/seg),r*math.sin(2*math.pi*k/seg),z))) for k in range(seg)] for r,z in prof];V,F=loft(R,True,prof[0][0]>1e-3,prof[-1][0]>1e-3);return add(name,g,c,V,F,sharp)
def basis(c,n,up=(0,0,1)):
    n=Vector(n).normalized();x=Vector(up).cross(n).normalized();y=n.cross(x);m=Matrix((x,y,n)).transposed().to_4x4();m.translation=Vector(c);return m
# ---------- 箱盖参考面
bm=bmesh.new();bm.from_mesh(ID[38].data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4);bm.normal_update()
E={e for e in bm.edges if e.is_boundary};L=[]
while E:
    e=E.pop();a,b=e.verts;c=[a,b]
    while True:
        n=[x for x in c[-1].link_edges if x in E]
        if not n: break
        E.discard(n[0]);c.append(n[0].other_vert(c[-1]))
    L.append([tuple(v.co) for v in c[:-1]])
LP=np.array(max(L,key=len));LP[:,0]=np.round(LP[:,0],5);lidbvh=BVHTree.FromBMesh(bm)
# 中截面：用 x=.40 处（避开把手与牌照坑）作形状，抬到中线
yz=[]
for a in np.linspace(0,1,60):
    # 由上方与后方两族射线扫出轮廓
    y=1.90+a*.72;h=lidbvh.ray_cast(Vector((.42,y,1.6)),Vector((0,0,-1)));
    if h[0]: yz.append((h[0].y,h[0].z))
for z in np.linspace(.95,.67,24):
    h=lidbvh.ray_cast(Vector((.42,3.2,z)),Vector((0,-1,0)))
    if h[0]: yz.append((h[0].y,h[0].z))
yz=np.array(yz);k=[0]
for i in range(1,len(yz)):
    if np.linalg.norm(yz[i]-yz[k[-1]])>.008 and yz[i][1]<=yz[k[-1]][1]+1e-4: k.append(i)
C=yz[k];C=np.concatenate([[C[0]+(C[0]-C[1])/np.linalg.norm(C[0]-C[1])*.12],C,[C[-1]+np.array((.02,-1))*.10]])
def resamp(P,n): d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];u=np.linspace(0,d[-1],n);return np.stack([np.interp(u,d,P[:,j]) for j in range(P.shape[1])],1)
C=resamp(C,160)
for _ in range(30): C[1:-1]=C[1:-1]*.5+(C[:-2]+C[2:])*.25
SS=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))];t=np.gradient(C,axis=0);t/=np.linalg.norm(t,axis=1,keepdims=True);Nn=np.stack([-t[:,1],t[:,0]],1)*-1
Nn*=np.sign(Nn[10,1])
for _ in range(60): Nn[1:-1]=Nn[1:-1]*.5+(Nn[:-2]+Nn[2:])*.25
Nn/=np.linalg.norm(Nn,axis=1,keepdims=True)
def proj(p):
    """三维点 -> (s,h)：沿平滑法线场求最近"""
    d=p[1:]-C;hh=(d*Nn).sum(1);r=np.linalg.norm(d-Nn*hh[:,None],axis=1);i=int(np.argmin(r));b=(1e9,0,0)
    for j in(i-1,i):
        if 0<=j<len(C)-1:
            for w in np.linspace(0,1,21):
                c=C[j]*(1-w)+C[j+1]*w;n=Nn[j]*(1-w)+Nn[j+1]*w;n/=np.linalg.norm(n);q=p[1:]-c;h=q@n;e=np.linalg.norm(q-n*h)
                if e<b[0]: b=(e,SS[j]*(1-w)+SS[j+1]*w,h)
    return b[1],b[2]
sh=np.array([proj(p) for p in LP]);O2=np.c_[LP[:,0],sh[:,0]];k=[0]
for i in range(1,len(O2)):
    if np.linalg.norm(O2[i]-O2[k[-1]])>.006: k.append(i)
if np.linalg.norm(O2[k[0]]-O2[k[-1]])<.006: k.pop()
O2=O2[k];Hb=sh[k,1]
gx=np.linspace(-.70,.70,71);gs=np.linspace(max(0,O2[:,1].min()-.05),O2[:,1].max()+.05,71);XX,YY=np.meshgrid(gx,gs,indexing='ij')
q=np.stack([XX.ravel(),YY.ravel()],1);D=np.linalg.norm(q[:,None]-O2[None],axis=2)
def inside(q):
    r=np.zeros(len(q),bool);n=len(O2)
    for i in range(n):
        a,b=O2[i],O2[(i+1)%n];m=((a[1]>q[:,1])!=(b[1]>q[:,1]));r^=m&(q[:,0]<(b[0]-a[0])*(q[:,1]-a[1])/(b[1]-a[1]+1e-15)+a[0])
    return r
ins=inside(q);w=1/np.maximum(D,1e-4)**4;H=(w@Hb)/w.sum(1);fix=(~ins)|(D.min(1)<.012);H=H.reshape(XX.shape);fix=fix.reshape(XX.shape)
for _ in range(4000):
    A=H.copy();A[1:-1,1:-1]=(H[2:,1:-1]+H[:-2,1:-1]+H[1:-1,2:]+H[1:-1,:-2])/4;H=np.where(fix,H,A)
lid=G.Lid(C,Nn,SS,gx,gs,H,O2);os.makedirs(OUT,exist_ok=True);lid.save(OUT+'/lid_surf.npz')
log('lid outline',len(O2),'s',O2[:,1].min().round(3),O2[:,1].max().round(3),'recon err mm',round(1000*max(np.linalg.norm(lid.F(O2[i,0],O2[i,1])-LP[k[i]]) for i in range(len(O2))),1))
# ---------- 箱盖内板：贴着翻边 -> 台阶 -> 主内板
def sheet(rings,depth_in,grid=.09):
    """rings [(内缩,深度,点数)]，最内圈再用 CDT 填满"""
    V2=[];Dp=[];E_=[];n0=0;last=None
    for o,d,n in rings:
        R=G.ring(O2,o,n);m=len(R);E_+=[(n0+i,n0+(i+1)%m) for i in range(m)];V2+=R.tolist();Dp+=[d]*m;n0+=m;last=R
    lo,hi=last.min(0)+grid*.6,last.max(0)-grid*.6
    if depth_in is not None:
        for x in np.linspace(lo[0],hi[0],max(2,int((hi[0]-lo[0])/grid))):
            for s_ in np.linspace(lo[1],hi[1],max(2,int((hi[1]-lo[1])/grid))):
                if np.linalg.norm(last-[x,s_],axis=1).min()>grid*.45 and G.ring is not None and _in(last,x,s_): V2.append([x,s_]);Dp.append(depth_in)
    vo,_,fo,ov,_,_=delaunay_2d_cdt([Vector(v) for v in V2],E_,[list(range(len(G.ring(O2,rings[0][0],rings[0][2]))))],1,1e-6)
    d=np.array([Dp[o[0]] if o else rings[-1][1] for o in ov]);v=np.array([tuple(p) for p in vo]);return lid.F(v[:,0],v[:,1],d),fo
def _in(P,x,y):
    r=False;n=len(P)
    for i in range(n):
        a,b=P[i],P[(i+1)%n]
        if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]: r=not r
    return r
V,F=sheet([(0,0,130),(.007,.003,130),(.012,.006,130),(.030,.0075,120),(.040,.012,110),(.050,.030,110),(.060,.036,100)],.038);add('lidin','trunk','matte',V,F,32,ref=(0,1.9,.6))
# 主内板与外皮的最小间隙
mn=min((lidbvh.find_nearest(Vector(v))[3] for v in V if abs(v[0])<.5 and v[1]<2.55),default=0);log('lid inner tris',len(F),'min gap to skin',round(mn,4))
# 牌照坑/把手处外皮凹得更深：把内板往里推，直到离外皮 >=10mm
o=objs[-1];cnt=0
for v in o.data.vertices:
    p=v.co;h=lidbvh.find_nearest(p)
    if h[0] and h[3]<.010 and abs(p.x)<.45 and .70<p.z<.98: v.co.y-=(.012-h[3]);cnt+=1
log('pushed',cnt)
# ---------- 车身侧：箱口翻边 + 排水槽 + 密封条唇（沿同一轮廓）
def band(name,g,c,prof,n=130,ref=None,sharp=35):
    R=[]
    for o,d in prof: r=G.ring(O2,o,n);R.append(lid.F(r[:,0],r[:,1],d).tolist())
    V,F=loft(R,True);return add(name,g,c,V,F,sharp,ref),R
RING_IN=(.050,.066)
_,R=band('gutter','body','paintA',[(-.0035,.004),(-.0035,.020),(-.001,.026),(.004,.029),(.017,.029),(.022,.026),(.024,.021),(.026,.019),(.030,.019),(.034,.021),(.0355,.026),(.040,.050),RING_IN],ref=(0,2.3,3.2))
RIN=np.array(R[-1])
rs=G.ring(O2,.0275,130);tube('trunkseal','body','matte',lid.F(rs[:,0],rs[:,1],.0165).tolist(),.0062,8,True,sq=(1,1),sharp=80)
# ---------- 行李舱毛坯（外壳，内饰毯在里面 14mm）
def bay(RIN):
    B=G.BAY;n=len(RIN);i0=int(np.argmin(np.abs(RIN[:,0])+10*(RIN[:,1]>2.2)));P=np.roll(RIN,-i0,0)
    if P[5,0]<0: P=np.concatenate([P[:1],P[1:][::-1]])
    # 目标环：前缘 -> 侧壁上沿 -> 后壁
    T=[]
    for x,y,z in P:
        if y<B['y1'] and z>.9: T.append((x,max(y,1.955),min(z-.012,B['zc'])) if not(y<2.05 and abs(x)<.585) else (x,1.955,B['zc']))
        else: T.append((x*.985,B['y1'],z))
    return P,np.array(T)
P,TG=bay(RIN);V,F=loft([P.tolist(),TG.tolist()],True);add('bayneck','body','matte',V,F,40,ref=(0,2.3,1.6))
# 主体：y 站位截面
def bay_box(off,yt=None):
    B=G.BAY;Y=[B['y0'],1.75,1.955,2.02,2.05,2.08,2.15,2.25,2.35,2.42,B['y1']];right=TG[(TG[:,0]>.2)&(TG[:,1]>1.956)&(TG[:,1]<B['y1']-.001)];right=right[np.argsort(right[:,1])]
    rows=[]
    for y in Y:
        xt,zt=(.60,B['zc']) if y<1.96 else (float(np.interp(y,right[:,1],right[:,0])),float(np.interp(y,right[:,1],right[:,2])));s=G.bay_sec(y,xt-off,zt,off);rows.append([(-x,y,z) for x,z in s[::-1]]+[(x,y,z) for x,z in s[1:]])
    rows[0]=[(x,B['y0']+off,z) for x,_,z in rows[0]];return rows
rows=bay_box(0);V,F=loft(rows,False);m=len(rows[0]);V=list(V)
F.append(tuple(range(m)))                                       # 前隔板
b=len(V);V+=[(-.60,1.955,.985),(.60,1.955,.985)]                # 顶（置物板下）
F.append((0,m-1,b+1,b))
add('baybox','body','matte',V,F,35,ref=(0,2.1,.8))
# 后壁：截面外轮廓与箱口环之间
e=[p for p in rows[-1]];tr=TG[(TG[:,1]>G.BAY['y1']-.001)]
tr=tr[np.argsort(np.arctan2(tr[:,2]-.95,tr[:,0]))];pol=[Vector((x,z)) for x,_,z in e]+[Vector((x,z)) for x,_,z in tr[::-1]]
r=delaunay_2d_cdt(pol,[],[list(range(len(pol)))],1,1e-5);add('bayrear','body','matte',[(v.x,G.BAY['y1'],v.y) for v in r[0]],r[2],35,ref=(0,2.1,.8))
json.dump(dict(neck=P.tolist(),tgt=TG.tolist()),open(OUT+'/bay.json','w'))
# ---------- 鹅颈铰链（随箱盖）+ 车身支座 + 气撑 + 锁
HO=Vector(HINGE['trunk']['o'])
for sx in(-1,1):
    # 臂身绕销轴走 r=.40 的弧：开到 70° 时从箱口前缘（离销轴 .37）外侧绕出，不碰后窗玻璃与置物板
    x=sx*.548;P0=[(HO.y+r*math.cos(math.radians(-88)),HO.z+r*math.sin(math.radians(-88))) for r in(0,.08,.16,.24,.31,.36)]+[(HO.y+.402*math.cos(math.radians(f)),HO.z+.402*math.sin(math.radians(f))) for f in(-80,-70,-60,-50,-40,-30,-20,-10,-3)]+[(2.014,.962),(2.045,.988),(2.095,.998),(2.150,.9985),(2.210,.994)]
    p3=np.array([(x,y,z) for y,z in P0]);L_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p3,axis=0),axis=1))];u=np.linspace(0,L_[-1],44);Q=np.stack([np.interp(u,L_,p3[:,k]) for k in range(3)],1)
    for _ in range(3): Q[1:-1]=Q[1:-1]*.5+(Q[:-2]+Q[2:])*.25
    # 贴住箱盖内板的一段
    tube('hinge','trunk','matte',Q.tolist(),.0115,8,False,sq=(.85,1.25),sharp=60)
    lathe('hpin','trunk','chrome',[(.0001,-.017),(.011,-.017),(.0125,-.0155),(.0125,.0155),(.011,.017),(.0001,.017)],basis((x,HO.y,HO.z),(1,0,0)),18)
    rbox('hbr','body','matte',(x+sx*.020,HO.y,HO.z+.012),(.003,.032,.040),.0025);rbox('hbr2','body','matte',(x-sx*.020,HO.y,HO.z+.012),(.003,.032,.040),.0025)
bot=lid.F(0,O2[:,1].max()-.055,.036)
rbox('latch','trunk','chrome',(0,0,0),(.034,.016,.020),.004,Matrix.Translation((0,float(bot[1])-.010,float(bot[2])+.006)));rbox('latch2','trunk','matte',(0,0,0),(.052,.010,.032),.006,Matrix.Translation((0,float(bot[1])+.004,float(bot[2])+.010)))
# ---------- 车门内衬（内饰门板再盖在上面）
for g,y0,y1,sx in(('doorFL',-.815,.050,1),('doorRL',.230,.950,1),('body',-.815,.050,-1),('body',.230,.950,-1)): rbox('dback',g,'matte',(sx*.846,(y0+y1)/2,.632),(.006,(y1-y0)/2,.372),.004,seg=1)
def backing(ids,g,zm=.985,rt=.30):
    # 窗框内侧：复制外框并翻面，内移 1.5mm，避免从车内看到背面
    for i in ids:
        o=ID[i];bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);bm.normal_update();bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.calc_center_median().z<zm],context='FACES')
        for v in bm.verts: v.co-=v.normal*(.0015 if zm>.5 else .005)
        bmesh.ops.reverse_faces(bm,faces=bm.faces[:]);me=bpy.data.meshes.new('bk');bm.to_mesh(me);bm.free();[me.uv_layers.remove(l) for l in list(me.uv_layers)[::-1]];me.uv_layers.new(name='uv0');q=bpy.data.objects.new('bk',me);bpy.context.scene.collection.objects.link(q);m=q.modifiers.new('d','DECIMATE');m.ratio=rt
        me2=bpy.data.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get()));q.modifiers.clear();q.data=me2;me2.polygons.foreach_set('use_smooth',np.ones(len(me2.polygons),bool));me2.set_sharp_from_angle(angle=math.radians(35));q['cls']='matte';q['part']=g;q['src']=-2;objs.append(q)
backing((84,89,86),'doorFL');backing((87,90),'doorFL',0,.45);backing((40,50,51,43),'doorRL');backing((66,71,72,68,112,62,63,55),'body')
# ---------- 轮拱内衬：法线朝车轮、顶部抬高留出余量
for i in(17,12,101,103,110):
    # 唇口半径整体放大：前轮拱原来只有 .359，比轮胎还小；r∈[.357,.45] 单调压缩映射，漆面只在切向微移
    for v in ID[i].data.vertices:
        p=v.co;ax=abs(p.x)
        if ax<.60: continue
        for n,c in WH:
            if p.x*c[0]>0 and abs(p.y-c[1])<.48:
                d=Vector((0,p.y-c[1],p.z-c[2]));r=d.length
                if .30<r<.45 and p.z>.30:
                    r2=max(.388,.388+(r-.357)*(.45-.388)/(.45-.357))
                    if i==17 and ax<.93: r2=max(r2,.388+.022*(1-float(G.sm(.885,.930,ax))))
                    v.co=p+d/r*(r2-r)
                break
log('shapes',len(objs))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'build_sedan2.py')).read())
