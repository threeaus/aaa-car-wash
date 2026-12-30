"""中置跑车外观资产：归一 → 开真实板缝/分件 → 车门厚壳与门框 → 座舱/轮拱/底盘/前备箱 → 灯具与格栅 → 剔除与补衬 → 法线 → UV → 存盘
用法: Blender -b --factory-startup --python build_sport.py -- [SRC.glb] [OUT_DIR]
源模型: C87.glb，作者 marciomeireles，CC-BY；车轮、座椅、仪表台、方向盘与卡钳未使用
"""
import bpy,bmesh,sys,math,json,time
from mathutils import Vector,Matrix
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
import numpy as np
ARG=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
SRC=ARG[0] if ARG else '/Volumes/ORICO/抖音小站-洗车模拟/source/C87.glb'
OUTDIR=ARG[1] if len(ARG)>1 else '/private/tmp/claude-501/-Volumes-ORICO----------/86b5241f-810b-41ea-9e89-9944ac3cc626/scratchpad/v2/sport'
# 门铰链由随机搜索得到：全程与车身/前轮零碰撞（初始 10° 内仅压在密封条与 A 柱根部黑件上）
HINGE=dict(doorFL=dict(o=[.793,-1.094,.946],axis=[.451,-.726,-.518],deg=88),trunk=dict(o=[0,-1.26,.80],axis=[-1,0,0],deg=60))
WHEELS=[dict(name=n,c=[sx*.8025,y,.3483],r=.3483,w=.262) for n,sx,y in(('FL',1,-1.3355),('FR',-1,-1.3355),('RL',1,1.3341),('RR',-1,1.3341))]
META=dict(hinge=HINGE)
T0=time.time()
def log(*a):print('LOG',round(time.time()-T0,1),*a,flush=True)
V=Vector
YS=-.1475   # 使前后轴中点落在 y=0
XF=Matrix.Translation((0,YS,.6038))@Matrix.Scale(.906,4)
def tris(bm):return sum(len(f.verts)-2 for f in bm.faces)
def load(i,quad=True):
    o=bpy.data.objects[f'Object_{i}'];bm=bmesh.new();bm.from_mesh(o.data);bm.transform(XF@o.matrix_world)
    for l in list(bm.loops.layers.uv.values()):bm.loops.layers.uv.remove(l)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5)
    if quad:bmesh.ops.join_triangles(bm,faces=bm.faces,angle_face_threshold=math.radians(40),angle_shape_threshold=math.radians(60))
    for f in bm.faces:f.smooth=True;f.material_index=0
    bm.normal_update();return bm
def via_mod(bm,typ,**kw):
    me=bpy.data.meshes.new('t');bm.to_mesh(me);o=bpy.data.objects.new('t',me);bpy.context.scene.collection.objects.link(o)
    m=o.modifiers.new('m',typ)
    for k,v in kw.items():setattr(m,k,v)
    dg=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dg);r=bmesh.new();r.from_mesh(ev.to_mesh());ev.to_mesh_clear()
    bpy.data.objects.remove(o);bpy.data.meshes.remove(me)
    for f in r.faces:f.smooth=True
    r.normal_update();return r
def crease(bm,deg=35):
    lay=bm.edges.layers.float.get('crease_edge') or bm.edges.layers.float.new('crease_edge')
    for e in bm.edges:
        if len(e.link_faces)==2 and e.calc_face_angle(0)>math.radians(deg):e[lay]=1.0
def subd(bm,n=1,deg=35):
    crease(bm,deg);return via_mod(bm,'SUBSURF',levels=n,render_levels=n,boundary_smooth='PRESERVE_CORNERS',use_limit_surface=True)
def deci(bm,ratio,sym=False):return via_mod(bm,'DECIMATE',ratio=ratio,use_collapse_triangulate=False)
def half(bm):
    bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,0),plane_no=(1,0,0),clear_inner=True,dist=1e-5)
    for v in bm.verts:
        if abs(v.co.x)<2e-5:v.co.x=0
    return bm
def comps(bm):
    seen=set();cs=[]
    for f in bm.faces:
        if f in seen:continue
        st=[f];seen.add(f);c=[]
        while st:
            g=st.pop();c.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h not in seen:seen.add(h);st.append(h)
        cs.append(c)
    return sorted(cs,key=len,reverse=True)
def sub(bm,faces):
    """把 faces 抽成新 bmesh"""
    vm={};r=bmesh.new()
    for f in faces:
        vs=[]
        for v in f.verts:
            if v not in vm:vm[v]=r.verts.new(v.co)
            vs.append(vm[v])
        try:g=r.faces.new(vs);g.smooth=True;g.material_index=f.material_index
        except ValueError:pass
    r.normal_update();return r
def join(*bs):
    r=bmesh.new()
    for b in bs:
        vm={v:r.verts.new(v.co) for v in b.verts}
        for f in b.faces:
            g=r.faces.new([vm[v] for v in f.verts]);g.smooth=True;g.material_index=f.material_index
    r.normal_update();return r
def mirror(b):
    r=bmesh.new();vm={v:r.verts.new((-v.co.x,v.co.y,v.co.z)) for v in b.verts}
    for f in b.faces:
        g=r.faces.new([vm[v] for v in reversed(f.verts)]);g.smooth=True;g.material_index=f.material_index
    r.normal_update();return r
def flip(b):bmesh.ops.reverse_faces(b,faces=b.faces[:]);return b
def resample(P,step,closed=False):
    P=[V(p) for p in P]+([V(P[0])] if closed else []);L=[0]
    for a,b in zip(P,P[1:]):L.append(L[-1]+(b-a).length)
    n=max(1,round(L[-1]/step));out=[];j=0
    for k in range(n+(0 if closed else 1)):
        s=L[-1]*k/n
        while j<len(L)-2 and L[j+1]<s:j+=1
        d=L[j+1]-L[j];out.append(P[j].lerp(P[j+1],(s-L[j])/d if d>1e-12 else 0))
    return out
def smooth_poly(P,it=20,closed=False):
    P=[V(p) for p in P]
    for _ in range(it):
        Q=[p.copy() for p in P]
        for i in range(len(P)):
            if closed or 0<i<len(P)-1:Q[i]=P[i]*.5+(P[i-1]+P[(i+1)%len(P)])*.25
        P=Q
    return P
class Field:
    """到一组折线的最近距离"""
    def __init__(s,lines):
        pts=[p for L in lines for p in resample(L,.0004)];s.k=KDTree(len(pts));s.p=pts
        for i,p in enumerate(pts):s.k.insert(p,i)
        s.k.balance()
    def d(s,p):return s.k.find(p)[2]
    def near(s,p):return s.k.find(p)[0]
def iso_cut(bm,F,D,snap=.0005):
    d={v:F.d(v.co) for v in bm.verts}
    iso={v for v in bm.verts if abs(d[v]-D)<snap}
    for v in iso:d[v]=D
    for e in list(bm.edges):
        a,b=e.verts
        if a in iso or b in iso:continue
        if (d[a]-D)*(d[b]-D)<0:
            lo,hi=(a.co.copy(),b.co.copy())
            sa=d[a]-D
            for _ in range(18):
                m=(lo+hi)/2
                if (F.d(m)-D)*sa>0:lo=m
                else:hi=m
            t=(lo-a.co).length/max((b.co-a.co).length,1e-9)
            ne,nv=bmesh.utils.edge_split(e,a,min(max(t,.001),.999));nv.co=lo;d[nv]=D;iso.add(nv)
    fs=[f for f in bm.faces if sum(v in iso for v in f.verts)>=2]
    for f in fs:
        vs=[v for v in f.verts if v in iso]
        if len(vs)==2 and len({(d[v]>D) for v in f.verts if v not in iso})==2:
            try:bmesh.utils.face_split(f,vs[0],vs[1])
            except ValueError:pass
        elif len(vs)>2:
            bmesh.ops.connect_verts(bm,verts=vs)
    bm.normal_update()
    return iso,d
def pre_bisect(bm,p,n,R):
    p=V(p);fs=[f for f in bm.faces if (f.calc_center_median()-p).length<R or any((v.co-p).length<R for v in f.verts)]
    bmesh.ops.bisect_plane(bm,geom=fs+list({e for f in fs for e in f.edges})+list({v for f in fs for v in f.verts}),plane_co=p,plane_no=V(n),dist=1e-5);bm.normal_update()
def groove_open(bm,lines,D=.0045,gap=.004,r=.002,depth=.012,mind=None):
    """沿折线切开一条真实板缝：删掉原来的浅槽，两侧倒圆后向内折边。返回两侧折边底部的边"""
    F=Field(lines);iso,d=iso_cut(bm,F,D)
    kill=[f for f in bm.faces if F.d(f.calc_center_median())<D and all(d.get(v,D)<=D+1e-6 for v in f.verts)]
    bmesh.ops.delete(bm,geom=kill,context='FACES')
    E=[e for e in bm.edges if e.is_boundary and all(abs(F.d(v.co)-D)<.0012 for v in e.verts)]
    bm.normal_update()
    return lip(bm,E,lambda p:F.near(p)-p,D-gap/2,r,depth)
def lip(bm,E,towards,ext,r,depth,seg=3):
    """边界边 E 向外延伸 ext(含圆角 r) 后折入 depth；towards(p)->指向缝中心的向量"""
    vs={v for e in E for v in e.verts};O={};N={}
    for v in vs:
        n=sum((f.normal for f in v.link_faces),V());n.normalize();N[v]=n
        o=towards(v.co);o=o-n*o.dot(n)
        if o.length<1e-7:o=V((0,0,-1))
        O[v]=o.normalized()
    prof=[]
    if ext-r>2e-4:prof.append((ext-r,0))
    for k in range(1,seg+1):
        a=math.pi/2*k/seg;prof.append((ext-r+r*math.sin(a),r*(1-math.cos(a))))
    prof.append((ext,depth))
    rings=[{v:v for v in vs}]
    for a,b in prof:rings.append({v:bm.verts.new(v.co+O[v]*a-N[v]*b) for v in vs})
    for e in E:
        f=e.link_faces[0]
        l=[l for l in f.loops if l.edge==e][0];a,b=l.vert,l.link_loop_next.vert
        for R,S in zip(rings,rings[1:]):
            g=bm.faces.new((R[b],R[a],S[a],S[b]));g.smooth=True;g.material_index=1
    bm.normal_update()
    last=rings[-1];return dict(E=[(last[e.verts[0]],last[e.verts[1]]) for e in E],O={last[v]:O[v] for v in vs},N={last[v]:N[v] for v in vs},top={last[v]:v for v in vs})
def to_obj(bm,name,mat=None):
    me=bpy.data.meshes.new(name);bm.to_mesh(me);o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    if mat:
        m=bpy.data.materials.get(mat) or bpy.data.materials.new(mat);me.materials.append(m)
    return o
def groove_line(bm,box,key,step,maxw=.006,smooth=30,ext0=.02,ext1=.02,ok=None):
    """在 box 范围内提取浅槽中线：凹边聚类按 key 参数分箱平均"""
    P=[]
    for e in bm.edges:
        if len(e.link_faces)!=2:continue
        a=e.calc_face_angle_signed(0)
        if a>-math.radians(8):continue
        w=sum(f.calc_area()/max(max(q.calc_length() for q in f.edges),1e-6) for f in e.link_faces)/2
        m=(e.verts[0].co+e.verts[1].co)/2
        if w<maxw and (ok is None or ok(m)) and all(box[i][0]<=m[i]<=box[i][1] for i in range(3)):P.append((key(m),m,-a*e.calc_length()))
    lo,hi=min(p[0] for p in P),max(p[0] for p in P);n=max(2,int((hi-lo)/step));B=[[V(),0] for _ in range(n)]
    for k,m,w in P:
        b=B[min(n-1,int((k-lo)/(hi-lo)*n))];b[0]+=m*w;b[1]+=w
    L=[b[0]/b[1] for b in B if b[1]>0]
    L=resample(L,.004);L=smooth_poly(L,smooth)
    if ext0:L=[L[0]+(L[0]-L[3]).normalized()*ext0]+L
    if ext1:L=L+[L[-1]+(L[-1]-L[-4]).normalized()*ext1]
    return L

def strips(rows,closed=False,toward=None,away=None):
    """rows: 同长度点列的列表 -> 网格；toward/away: 参考点，决定法线朝向"""
    b=bmesh.new();vs=[[b.verts.new(p) for p in r] for r in rows];n=len(rows[0])
    for A,B in zip(vs,vs[1:]):
        for i in range(n if closed else n-1):
            j=(i+1)%n;q=[A[i],A[j],B[j],B[i]]
            u=[]
            for v in q:
                if not any((v.co-w.co).length<1e-6 for w in u):u.append(v)
            if len(u)>2:b.faces.new(u)
    return orient(b,toward,away)
def orient(b,toward=None,away=None):
    bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-6);b.normal_update()
    s=0
    for f in b.faces:
        c=f.calc_center_median()
        if toward is not None:s+=f.normal.dot((V(toward) if not callable(toward) else toward(c))-c)*f.calc_area()
        if away is not None:s-=f.normal.dot((V(away) if not callable(away) else away(c))-c)*f.calc_area()
    if s<0:bmesh.ops.reverse_faces(b,faces=b.faces[:])
    for f in b.faces:f.smooth=True
    b.normal_update();return b
def lerp1(x,T):
    if x<=T[0][0]:return T[0][1]
    for (a,p),(b,q) in zip(T,T[1:]):
        if x<=b:return p+(q-p)*(x-a)/(b-a)
    return T[-1][1]
def cap(loop,g=.05,lift=None,toward=None,away=None):
    """平面(y,z) 多边形约束三角化，内部撒点；lift(y,z)->x"""
    from mathutils.geometry import delaunay_2d_cdt
    P=[V((p[1],p[2])) for p in loop];n=len(P);ys=[p.x for p in P];zs=[p.y for p in P]
    def inside(q):
        c=False
        for i in range(n):
            a,b=P[i],P[i-1]
            if (a.y>q.y)!=(b.y>q.y) and q.x<(b.x-a.x)*(q.y-a.y)/(b.y-a.y)+a.x:c=not c
        return c
    I=[]
    y=min(ys)+g/2
    while y<max(ys):
        z=min(zs)+g/2
        while z<max(zs):
            q=V((y,z))
            if inside(q) and min((q-p).length for p in P)>g*.5:I.append(q)
            z+=g
        y+=g
    r=delaunay_2d_cdt(P+I,[],[list(range(n))],1,1e-6)
    b=bmesh.new();vs=[]
    for k,q in enumerate(r[0]):
        o=r[3][k];x=loop[o[0]][0] if o and o[0]<n else (lift(q.x,q.y) if lift else 0);vs.append(b.verts.new((x,q.x,q.y)))
    for f in r[2]:
        try:b.faces.new([vs[i] for i in f])
        except ValueError:pass
    return orient(b,toward,away)
def tube(P,rad,seg=6,closed=False,squash=1,up=V((0,0,1))):
    rows=[];n=len(P);a=None
    for i,p in enumerate(P):
        t=(P[(i+1)%n]-P[i-1]) if closed or 0<i<n-1 else (P[1]-P[0] if i==0 else P[-1]-P[-2]);t.normalize()
        if a is None:
            a=t.cross(up)
            if a.length<1e-3:a=t.cross(V((1,0,0)))
        a=(a-t*a.dot(t)).normalized();c=a.cross(t)
        rows.append([p+a*rad*math.cos(2*math.pi*k/seg)+c*rad*squash*math.sin(2*math.pi*k/seg) for k in range(seg)])
    if closed:rows.append(rows[0])
    b=strips(rows,closed=True)
    # 朝外
    s=sum(f.normal.dot(f.calc_center_median()-min(P,key=lambda q:(q-f.calc_center_median()).length))*f.calc_area() for f in b.faces)
    if s<0:bmesh.ops.reverse_faces(b,faces=b.faces[:]);b.normal_update()
    if not closed:
        E=[e for e in b.edges if e.is_boundary];bmesh.ops.holes_fill(b,edges=E,sides=0);bmesh.ops.recalc_face_normals(b,faces=b.faces[:]);
        for f in b.faces:f.smooth=True
    return b
def box(lo,hi,skip=(),inward=False,bev=0):
    b=bmesh.new();bmesh.ops.create_cube(b,size=1)
    for v in b.verts:v.co=V([lo[i]+(v.co[i]+.5)*(hi[i]-lo[i]) for i in range(3)])
    b.normal_update();D={'-x':(-1,0,0),'+x':(1,0,0),'-y':(0,-1,0),'+y':(0,1,0),'-z':(0,0,-1),'+z':(0,0,1)}
    if bev:bmesh.ops.bevel(b,geom=b.edges[:],offset=bev,segments=2,affect='EDGES',profile=.5)
    dl=[f for f in b.faces if any(f.normal.dot(V(D[k]))>.99 for k in skip)];bmesh.ops.delete(b,geom=dl,context='FACES')
    if inward:bmesh.ops.reverse_faces(b,faces=b.faces[:])
    b.normal_update();return b
def rmfaces(b,fn):
    bmesh.ops.delete(b,geom=[f for f in b.faces if fn(f,f.calc_center_median())],context='FACES');return b
def cutx(b,co,no,region=None):
    fs=[f for f in b.faces if region is None or region(f.calc_center_median())]
    bmesh.ops.bisect_plane(b,geom=fs+list({e for f in fs for e in f.edges})+list({v for f in fs for v in f.verts}),plane_co=co,plane_no=no,dist=1e-5);b.normal_update();return b
def bloops(b):
    """边界环（有序顶点列表）"""
    E={e for e in b.edges if e.is_boundary};out=[]
    while E:
        e=E.pop();L=[e.verts[0],e.verts[1]]
        for end in(1,0):
            go=True
            while go:
                go=False;v=L[-1] if end else L[0]
                for q in v.link_edges:
                    if q in E:
                        E.discard(q);w=q.other_vert(v);L.append(w) if end else L.insert(0,w);go=True;break
        cl=L[0]==L[-1]
        out.append((L[:-1] if cl else L,cl))
    return out
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=SRC);bpy.context.view_layer.update();log('imported',len(bpy.data.objects))
# ---------- 0 法线与漆面减面 ----------
ANG=dict(matte=62,gloss=48,chrome=55,paintA=52)
def fans(b,lim):
    """角加权法线：窄面（倒角、折边、细条）按宽度降权，大面反射不被板缝带偏。逐角返回 (顶点, 扇内角, 法线)"""
    W={}
    for e in b.edges:e.smooth=not(len(e.link_faces)!=2 or e.calc_face_angle(0)>lim)
    for f in b.faces:f.smooth=True;W[f]=min(1,(f.calc_area()/max(e.calc_length() for e in f.edges)/.007))**2+1e-4
    for v in b.verts:
        L=set(v.link_loops)
        while L:
            st=[L.pop()];fan=[st[0]]
            while st:
                l=st.pop()
                for e in(l.edge,l.link_loop_prev.edge):
                    if not e.smooth:continue
                    for g in e.link_faces:
                        for q in g.loops:
                            if q.vert is v and q in L:L.discard(q);st.append(q);fan.append(q)
            n=V()
            for l in fan:n+=l.face.normal*l.calc_angle()*W[l.face]
            yield v,fan,(n.normalized() if n.length>1e-9 else v.normal.copy())
REF={}
def red(b,r,m='paintA'):
    """漆面减面；密网格的法线留作参考，减面后再插值回来，反射保持原曲面"""
    c=sub(b,b.faces[:]);bmesh.ops.triangulate(c,faces=c.faces[:]);c.normal_update();c.faces.index_update();N={}
    for v,fan,n in fans(c,math.radians(ANG[m])):
        for l in fan:N.setdefault(l.face.index,{})[l.vert]=n
    P=[];T=[]
    for f in c.faces:P.append([l.vert.co.copy() for l in f.loops]);T.append([N[f.index][l.vert] for l in f.loops])
    REF.setdefault(m,[]).append((BVHTree.FromBMesh(c),P,T))
    # 板缝折边与开口边不参与塌边，否则缝宽会忽宽忽窄
    dl=b.verts.layers.deform.new();keep={v for f in b.faces if f.material_index==1 for v in f.verts}|{v for v in b.verts if v.is_boundary}
    for v in b.verts:v[dl][0]=0.0 if v in keep else 1.0
    return deci_vg(b,r)
def deci_vg(bm,r):
    me=bpy.data.meshes.new('t');bm.to_mesh(me);o=bpy.data.objects.new('t',me);bpy.context.scene.collection.objects.link(o);o.vertex_groups.new(name='g')
    m=o.modifiers.new('m','DECIMATE');m.ratio=r;m.vertex_group='g';m.vertex_group_factor=1000
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());q=bmesh.new();q.from_mesh(ev.to_mesh());ev.to_mesh_clear();bpy.data.objects.remove(o);bpy.data.meshes.remove(me)
    for d in list(q.verts.layers.deform.values()):q.verts.layers.deform.remove(d)
    for f in q.faces:f.smooth=True
    q.normal_update();return q
def refn(p,n,R_):
    from mathutils.geometry import barycentric_transform
    s=-1 if p.x<0 else 1;best=None
    for sg_ in((s,-s) if abs(p.x)<.6 else (s,)):
        q=V((p.x*sg_,p.y,p.z));m=V((n.x*sg_,n.y,n.z))
        for B,P,T in R_:
            c,fn,i,d=B.find_nearest(q,.002)
            if c is None or fn.dot(m)<.80:continue
            if best is None or d<best[0]:
                a=barycentric_transform(c,*P[i],*T[i]).normalized()
                if a.dot(m)>.9:best=(d,V((a.x*sg_,a.y,a.z)))
    return best[1] if best else n
def weighted(o):
    me=o.data;m=me.materials[0].name;b=bmesh.new();b.from_mesh(me);bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>4]);b.normal_update()
    b.faces.index_update();N=[None]*sum(len(f.verts) for f in b.faces);k=0;ix={}
    for f in b.faces:
        for l in f.loops:ix[l]=k;k+=1
    for v,fan,n in fans(b,math.radians(ANG.get(m,50))):
        if m in REF:n=refn(v.co,n,REF[m])
        for l in fan:N[ix[l]]=n[:]
    b.to_mesh(me);b.free();me.normals_split_custom_set(N)

# ---------- 1 漆面：细分 / 开缝 / 分件 ----------
OUT={}
def add(g,m,b,mir=True):
    if len(b.faces)==0:return
    OUT.setdefault((g,m),[]).append(b)
    if mir and g=='body':OUT[(g,m)].append(mirror(b))
f=half(load(42))
ang=lambda m:math.atan2(m.x,-(m.y+1.45))
g1=groove_line(f,((-.01,.75),(-2.4,-1.2),(.5,.9)),ang,.012,ext0=0,ext1=.03,ok=lambda m:not(m.x>.455 and m.y<-2.055))
g1=[V((-p.x,p.y,p.z)) for p in reversed(g1) if p.x>.004][-6:]+[p for p in g1 if p.x>.004]
g2=groove_line(f,((.452,.52),(-2.25,-2.07),(.596,.69)),lambda m:m.x,.006,smooth=10,ext0=.012,ext1=0)+[V(p) for p in((.5335,-2.111,.587),(.540,-2.112,.578),(.531,-2.112,.559),(.524,-2.112,.542))]
g3a=groove_line(f,((.85,.905),(-1.9,-1.80),(.46,.6)),lambda m:m.x,.004,smooth=10,ext0=0,ext1=.012);g3a=[V((.805,-1.845,.503)),V((.835,-1.845,.503))]+g3a
groove_open(f,[g1,g2,g3a])
C=comps(f);log('front comps',[len(c) for c in C])
hood=next(c for c in C if any(abs(x.calc_center_median().x)<.05 and abs(x.calc_center_median().y+1.8)<.03 and x.calc_center_median().z>.68 for x in c))
hood=sub(f,hood);front=join(*[sub(f,c) for c in C if not any(abs(x.calc_center_median().x)<.05 and abs(x.calc_center_median().y+1.8)<.03 and x.calc_center_median().z>.68 for x in c)])
# 侧面：原网格较稀，先 Catmull-Clark 一级
d=load(47);log('side',tris(d));d=half(d)
g4a=groove_line(d,((.86,.96),(.25,.45),(.762,.848)),lambda m:m.z,.006,ext0=0,ext1=0,smooth=8);g4a=[V((.882,.366,.756)),V((.905,.366,.756)),V((.9145,.366,.7575))]+g4a+[V((.861,.361,.854)),V((.8555,.361,.8525)),V((.853,.361,.835))]
g4b=groove_line(d,((.69,.775),(.25,.45),(.866,.95)),lambda m:-m.x,.006,ext0=0,ext1=0,smooth=8);g4b=[V((g4b[0].x+.003,g4b[0].y,.845))]+g4b+[V((.704,g4b[-1].y,.876)),V((.703,g4b[-1].y,.866))]
g5=groove_line(d,((.7,.96),(-.05,.3),(.195,.455)),lambda m:m.z,.01,ext0=0,ext1=0);g5=[V((.80,g5[0].y-.004,.189)),V((.834,g5[0].y-.004,.190))]+g5+[V((.9275,g5[-1].y+.007,.466)),V((.924,g5[-1].y+.009,.4715)),V((.915,g5[-1].y+.009,.473)),V((.89,g5[-1].y+.009,.475))]
g6=groove_line(d,((.9,.99),(.62,1.13),(.55,.8)),lambda m:m.y,.012,ext0=0,ext1=0);g6=[V((.87,.612,.716)),V((.90,.614,.716))]+g6+[V((.946,1.150,.680)),V((.90,1.156,.6735)),V((.62,1.157,.672))]
for n,g in zip(('g1','g2','g3a','g4a','g4b','g5','g6'),(g1,g2,g3a,g4a,g4b,g5,g6)):log(n,tuple(round(c,3) for c in g[0]),tuple(round(c,3) for c in g[-1]))
PB=[]
for p,n in(((.898,.366,.756),(0,1,0)),((.905,g5[-1].y,.474),(0,1,0)),((.925,g5[-1].y,.468),(0,1,0)),((.926,g5[-1].y-.006,.466),(0,1,0)),((.82,g5[0].y,.189),(0,1,0)),((.90,.614,.716),(0,0,1)),((.86,1.157,.6735),(0,1,0)),((.74,1.157,.672),(0,1,0)),((.853,.361,.845),(0,1,0)),((.703,g4b[-1].y,.87),(0,1,0)),((.769,g4b[0].y,.86),(0,1,0))):PB.append((p,n))
d=subd(d);log('side sub',tris(d))
for p,n in PB:pre_bisect(d,p,n,.02)
groove_open(d,[g4a,g4b,g5,g6])
C=comps(d)
for c in C:
    vs={v for x in c for v in x.verts};log('  side comp',len(c),[tuple(round(fn(v.co[k] for v in vs),3) for fn in(min,max)) for k in range(3)])

# ---------- 2 源部件归类 ----------
WY=(-1.335,1.335);WZ=.3483
def arch_r(yc,a):   # 轮拱唇半径(角度: 0=车尾方向, 90=正上)
    T=[(-40,.407),(-30,.391),(-20,.388),(-10,.379),(0,.376),(20,.371),(40,.368),(60,.364),(80,.362),(100,.359),(120,.361),(140,.365),(160,.371),(170,.375),(180,.379),(190,.384),(200,.396),(210,.41),(220,.42)] if yc<0 else \
      [(-40,.43),(-20,.414),(-10,.402),(0,.395),(10,.39),(20,.385),(40,.38),(60,.38),(80,.374),(100,.375),(120,.372),(140,.373),(160,.376),(170,.379),(180,.386),(190,.391),(200,.402),(210,.425),(220,.43)]
    return lerp1(a,T)
def trim_arch(b,xcut):
    """去掉轮拱里多余的漆面内翻边，只留 xcut 以外"""
    for yc in WY:
        inr=lambda c:math.hypot(c.y-yc,c.z-WZ)<.46
        cutx(b,(xcut,0,0),(1,0,0),inr)
        rmfaces(b,lambda f,c:c.x<xcut and math.hypot(c.y-yc,c.z-WZ)<.44 and f.normal.dot(V((0,yc-c.y,WZ-c.z)).normalized())>.25)
    return b
def part(b,box):
    return next(c for c in comps(b) if all(box[i][0]<=sum((f.calc_center_median() for f in c),V())[i]/len(c)<=box[i][1] for i in range(3)))
CC=comps(d)
bb=lambda c:[(min(v.co[k] for f in c for v in f.verts),max(v.co[k] for f in c for v in f.verts)) for k in range(3)]
upper=lower=rear=None
for c in CC:
    B=bb(c)
    if len(c)<200:continue
    if B[1][1]>1:rear=sub(d,c)
    elif B[2][1]>.8:upper=sub(d,c)
    else:lower=sub(d,c)
trim_arch(front,.80);trim_arch(rear,.80)
cutx(front,(.80,0,0),(1,0,0),lambda c:-1.45<c.y<-1.0 and .55<c.z<.67 and c.x<.86);rmfaces(front,lambda f,c:c.x<.80 and -1.45<c.y<-1.0 and .55<c.z<.67)
cutx(lower,(.785,0,0),(1,0,0),lambda c:c.y<-.8);rmfaces(lower,lambda f,c:c.x<.785 and c.y<-.8)
cutx(upper,(.785,0,0),(1,0,0),lambda c:c.z<.68);rmfaces(upper,lambda f,c:c.x<.785 and c.z<.68)
skin=join(upper,lower)
D=[]   # 门件 (mat,bm)
D.append(('paintA',red(skin,.50)))
D.append(('gloss',half(load(48))));D.append(('gloss',half(load(52))))
D.append(('gloss',deci(half(load(70)),.45)))
D.append(('paintA',deci(half(load(91)),.36)));D.append(('gloss',deci(half(load(93)),.6)));D.append(('mirror',half(load(94))))
add('body','paintA',red(front,.70));add('body','paintA',red(rear,.50))
add('body','paintA',half(subd(load(45))));add('body','paintA',red(trim_arch(half(subd(load(54))),.80),.55))
add('body','glass',half(subd(load(77))));add('body','glass',half(subd(load(74))))
sg=half(subd(load(68)))
add('body','matte',deci(half(load(66)),.55))
for i,m,r in((75,'gloss',1),(56,'gloss',1),(79,'gloss',1),(43,'gloss',1),(50,'gloss',1),(60,'gloss',1),(106,'gloss',1),(100,'gloss',.4),(72,'matte',.8)):
    b=half(load(i))
    if r==1 and tris(b)>600 and tris(b)/sum(f.calc_area() for f in b.faces)>7800:r=.55   # 面密度过高的小饰件
    add('body',m,deci(b,r) if r<1 else b)
def shift(b,dx):
    bmesh.ops.translate(b,verts=b.verts,vec=(dx,0,0));return b
add('body','gloss',half(shift(load(58),-.002)))
add('body','gloss',deci(half(shift(load(89),-.0035)),.8))
for i in(161,163,165,167):add('body','matte',deci(load(i),.5),mir=False)

# ---------- 3 侧窗分割 / 车门厚壳 / 门框 ----------
LY=lambda z:.241+(z-.875)*(.258-.241)/(1.06-.875)     # B 柱分缝线
pn=V((0,1,-(.258-.241)/(1.06-.875))).normalized()
for s in(-.005,.005):cutx(sg,V((0,.241,.875))+pn*s,pn)
gd=sub(sg,[f for f in sg.faces if (f.calc_center_median()-V((0,.241,.875))).dot(pn)<-.005])
gq=sub(sg,[f for f in sg.faces if (f.calc_center_median()-V((0,.241,.875))).dot(pn)>.005])
add('body','glass',gq);D.append(('glass',gd))
def off(P,d,closed=True):   # (y,z) 多边形外扩
    n=len(P);A=sum(P[i-1][0]*P[i][1]-P[i][0]*P[i-1][1] for i in range(n));s=1 if A>0 else -1;R=[]
    for i in range(n):
        a,b=V(P[i-1][:2] if closed or i else P[0][:2]),V(P[(i+1)%n][:2] if closed or i<n-1 else P[-1][:2])
        t=(b-a).normalized();R.append(V((t.y,-t.x))*s)
    return R
G5=resample(g5,.035);G5=[p for p in G5 if .20<p.z<.462]
BELT=[(.352,.655),(.2,.683),(-.3,.738),(-.6,.765),(-.92,.785)][::-1]
xb=lambda y:lerp1(y,BELT)
def xin(y,z):
    lo=.768+.012*min(1,max(0,(z-.19)/.2))
    return lo+(xb(y)-lo)*(lambda t:t*t*(3-2*t))(min(1,max(0,(z-.52)/.28)))
RD=[(-.915,.793,.80),(-.985,.705,.925),(-1.060,.626,.93),(-1.006,.568,.925),(-.966,.452,.915),(-.946,.336,.89),(-.950,.197,.845),(-.6,.197,.83),(-.3,.197,.83),(-.012,.197,.826)]
RD+=[(p.y-.006,p.z+.004,p.x-.011) for p in G5]
RD+=[(.258,.487,.905),(.322,.597,.92),(.358,.69,.915),(.353,.752,.895),(.352,.80,.885),(.350,.846,.845),(.351,.863,.768),(.351,.880,.712),(.2,.872,.712),(-.05,.838,.735),(-.3,.810,.762),(-.6,.799,.787),(-.85,.793,.80)]
def dens(P,step):
    Q=[]
    for i,p in enumerate(P):
        q=P[(i+1)%len(P)];n=max(1,round(math.hypot(q[0]-p[0],q[1]-p[1])/step))
        for k in range(n):Q.append(tuple(p[j]+(q[j]-p[j])*k/n for j in range(3)))
    return Q
RCB=BVHTree.FromBMesh(half(load(48)))
def behind(y,z,x):
    m=x
    for dy,dz in((0,0),(.02,0),(-.02,0),(0,.015),(0,-.015)):
        h=RCB.ray_cast(V((1.5,y+dy,z+dz)),V((-1,0,0)))
        if h[0]:m=min(m,h[0].x-.004)
    return m
RO=dens(RD,.045);RD=[(y,z,behind(y,z,x) if (y<-.98 or y>.20) else x) for y,z,x in RO];NR=off(RD,1)
inner=[(xin(y,z),y,z) for y,z,x in RD];R=.012
rows=[[(x,y,z) for y,z,x in RD],[(xin(y,z)+R,y,z) for y,z,x in RD],
      [(xin(y,z)+R*.3,y-n.x*R*.3,z-n.y*R*.3) for (y,z,x),n in zip(RD,NR)],[(xin(y,z),y-n.x*R,z-n.y*R) for (y,z,x),n in zip(RD,NR)]]
cen=lambda c:V((c.x,-.35,.5))
wall=strips(rows[:3],closed=True,away=cen);
edge=strips(rows[2:],closed=True,toward=lambda c:V((0,c.y,c.z)))
door_in=cap([(0,q[1],q[2]) for q in rows[3]],.09,toward=(-1,0,0))
for v in door_in.verts:v.co.x=xin(v.co.y,v.co.z)
door_in.normal_update()
if sum(f.normal.x*f.calc_area() for f in door_in.faces)>0:flip(door_in);door_in.normal_update()
D.append(('matte',join(wall,edge,door_in)))
door_cap_mir=join(edge,door_in)          # 镜像后作为 -X 侧固定门板
# 腰线浮桥断面封口（门侧 / 车身侧）
SEC=[(.858,.850),(.863,.850),(.869,.845),(.877,.837),(.887,.823),(.897,.803),(.904,.786),(.911,.768),(.913,.760),(.908,.758),(.897,.758),(.868,.80),(.855,.846)]
def seccap(y,to):
    b=bmesh.new();b.faces.new([b.verts.new((x-.0015,y,z)) for x,z in SEC]);bmesh.ops.triangulate(b,faces=b.faces[:]);return orient(b,toward=to)
D.append(('matte',seccap(.3515,(.88,3,.8))));add('body','matte',seccap(.3745,(.88,-3,.8)))
OUT.setdefault(('body','matte'),[]).append(mirror(door_cap_mir))
for m,b in D:add('doorFL',m,b)
for m,b in D:
    if m!='matte':OUT.setdefault(('body',m),[]).append(mirror(b))
# 门框：前后立面（底边由门槛接管，窗沿上方由窗框接管）
def jamb(P,fr):
    xr=lambda x,z:max(x-.022,xin(0,z)) if fr or z<.60 else lerp1(z,[(.60,.822),(.69,.805),(.752,.752),(.80,.745)])
    P.sort(key=lambda q:q[0][1]);R=[[] for _ in range(9)];S=[]
    for (y,z,x,xo),n in P:
        xi=xin(y,z);low=fr and z<.60
        if low:
            dv_=V((y-WY[0],z-WZ));rl=arch_r(WY[0],math.degrees(math.atan2(dv_.y,dv_.x)));u=dv_.normalized();y,z=WY[0]+u.x*(rl+.030),WZ+u.y*(rl+.030);n=-u
        q=lambda d,xx:V((xx,y+n.x*d,z+n.y*d))
        pr=(q(.016,xi-.004),q(.013,xi-.004),q(.010,xi-.004),q(.006,xi-.006)) if low else (q(.05,xo-.02) if not fr and z<.77 else q(.030 if fr else .036,xr(x,z)),q(.030 if fr else .036,xr(x,z)),q(.006,max(xr(x,z)-.002,xi-.001)),q(.006,xi-.006))
        for k,p in enumerate((*pr,q(.002,xi-.010),q(-.032,xi-.010),q(-.044,xi-.022),q(-.046,xi-.085),V((xi-.085,-.902 if fr else .362,z)))):R[k].append(p)
        S.append(q(-.016,xi-.006))
    c=V((1.2,-.35,.6));return strips(R,toward=c),tube(S,.0085,6)
JP=[((*a,b[2]),n) for a,b,n in zip(RD,RO,NR)]
JF=[q for q in JP if q[0][0]<-.9 and .2<q[0][1]<.79]+[((-.955,z,.85,.85),V((-1,0))) for z in(.135,.17,.2)]+[((-.918,.80,.80,.80),V((-.8,.6)))]
JR=[q for q in JP if q[0][0]>-.02 and q[0][1]>.21 and q[0][2]>.7 and q[0][1]<.875 and not(q[0][0]<.3 and q[0][1]>.79)]
for P_,fr in((JF,True),(JR,False)):
    j,s=jamb(P_,fr);add('body','matte',j);add('body','matte',s)
# 门槛
prof=[(.80,.176),(.775,.186),(.768,.196),(.770,.35),(.765,.385),(.752,.408),(.73,.420),(.67,.425),(.635,.420),(.612,.402),(.60,.37),(.583,.27),(.57,.215),(.545,.193),(.52,.19)]
ys=[-.934,-.905,-.6,-.3,0,.18,.362]
add('body','gloss',strips([[(x,y,z) for x,z in prof] for y in ys],toward=lambda c:c+V((.3 if c.x>.7 else -.1,0,1))))
# 窗框（A 柱—顶边—B 柱）：沿门玻璃上缘
top=max(bloops(gd),key=lambda q:len(q[0]))[0];P=[v.co.copy() for v in top]
P=[p for p in P if p.z>lerp1(p.y,[(-.95,.81),(-.6,.82),(.3,.90)]) and (p.y<.23 or p.z>1.0) and p.z>lerp1(p.y,[(-.95,.80),(-.80,.86),(-.6,.96),(-.3,1.05),(.3,1.04)])]
P.sort(key=lambda p:p.y);P=resample(P,.05);P=[V((.79,-.945,.80))]+[p for p in P if p.y>-.90];log('win top',P[0],P[-1],len(P))
P=smooth_poly(P,2);WT=P
rows=[[] for _ in range(5)]
for i,p in enumerate(P):
    t=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized();m=V((-.82,0,-.57));m=(m-t*m.dot(t)).normalized();w=t.cross(m)
    if w.z>0:w=-w
    for k,(a,b_) in enumerate(((.004,-.012),(.012,-.008),(.012,.022),(.022,.030),(.065,.030))):rows[k].append(p+m*a+w*b_)
add('body','matte',strips(rows,toward=V((1.5,-.3,.2))));WF=rows[-1]
bs=[V((0,LY(z),z)) for z in(.86,.95,1.04,1.085)]
def gx(y,z):
    h=GB.ray_cast(V((1.5,y,z)),V((-1,0,0)));return h[0].x if h[0] else None
GB=BVHTree.FromBMesh(join(gd,gq))
def orient_out(b):
    c=sum((v.co for v in b.verts),V())/len(b.verts);return orient(b,away=lambda q:V((gxl(q.z),LY(q.z)+.003,q.z)))
gxl=lambda z:(gx(LY(max(z,.885))-.012,max(z,.885)) or .6)-.045
cols=[]
for z in(.80,.885,.92,.97,1.02,1.075):
    r=[]
    for dy,dx in((-.030,.075),(-.030,.018),(-.022,.012),(.03,.012),(.036,.018),(.036,.075)):
        x=gx(LY(max(z,.885))+(-.012 if dy<0 else .012),max(z,.885)) or gx(LY(.90)-.012,.90)-(z-.90)*.7;r.append(V((x-dx,LY(z)+dy,z)))
    cols.append(r+[r[0]])
cc=sum(cols[0][:6],V())/6;cols.insert(0,[cc]*7);add('body','matte',orient_out(strips(cols)))

# 板缝底部密封带
SK=BVHTree.FromBMesh(join(front,rear,upper,lower,hood))
def ribbon(L,w=.0075,dep=.0105):
    P=[p for p in resample(L,.02)];rows=[[],[]]
    for i,p in enumerate(P):
        t=(P[min(i+1,len(P)-1)]-P[max(0,i-1)]).normalized();h=[SK.find_nearest(p+o_) for o_ in(V((0,0,0)),)]
        n=V()
        for dq in(t.cross(V((0,0,1)))*.012,t.cross(V((0,0,1)))*-.012,t.cross(V((1,0,0)))*.012,t.cross(V((1,0,0)))*-.012):
            c,nn,_,_=SK.find_nearest(p+dq);n+=nn
        n=(n-t*n.dot(t)).normalized();s_=t.cross(n)
        rows[0].append(p-n*dep+s_*w);rows[1].append(p-n*dep-s_*w)
    b=strips(rows);c=len(P)//2;b.normal_update()
    if sum((SK.find_nearest(f.calc_center_median())[1]).dot(f.normal) for f in b.faces)<0:flip(b);b.normal_update()
    return b
for g in(g2,g3a,g4a,g4b,g5,g6):add('body','matte',ribbon(g[3:] if g is g4a else g))

# ---------- 4 座舱内壳 / 轮拱内衬 / 底盘 / 前备箱 / 机舱 ----------
RB=BVHTree.FromBMesh(join(*[b for b in OUT[('body','paintA')] if max(v.co.z for v in b.verts)>1.15]))
def roofz(x,y):
    h=RB.ray_cast(V((x,y,.9)),V((0,0,1)));return h[0].z if h[0] else None
ws=half(load(77));L=max(bloops(ws),key=lambda q:len(q[0]))[0]
Wb=[v.co.copy() for v in L];cx=[p for p in Wb if p.x<1e-4];Wb=[p for p in Wb if p.x>1e-4]+[min(cx,key=lambda p:p.y),max(cx,key=lambda p:p.y)]
topc=sorted([p for p in Wb if p.y>-.62 and p.z>1.02],key=lambda p:p.x)
side=sorted([p for p in Wb if p.x>.55 and p.z<1.06],key=lambda p:p.y)
botc=sorted([p for p in Wb if p.y<-.99 and p.z<.80],key=lambda p:p.x)
log('ws top',topc[0],topc[-1],'side',side[0],side[-1],'bot',botc[0],botc[-1])
def at(L,x,k=0):
    L=sorted(L,key=lambda p:p[k])
    if x<=L[0][k]:return L[0].copy()
    for a,b in zip(L,L[1:]):
        if x<=b[k]:return a.lerp(b,(x-a[k])/max(b[k]-a[k],1e-9))
    return L[-1].copy()
rows=[];N=9
for i in range(N+1):
    u=i/N;r=[]
    for k in range(9):
        t=k/8;yq=-.47+(.59+.47)*t;yq=yq
        e=at(WF,max(yq,-.52) if yq<.2 else .2,1);xm=e.x if yq<.2 else e.x+(.40-e.x)*min(1,(yq-.2)/.38)
        x=u*xm
        if k==0:
            q=at(topc,u*topc[-1].x);p=q+V((0,-.004,-.007))
        else:
            z=roofz(min(x,.40),yq);z=(z or 1.13)-.032;ez=e.z if yq<.2 else 1.02
            p=V((x+(.014 if i==N else 0),yq,z+(ez-.003-z)*max(0,(u-.72)/.28)**1.6))
        r.append(p)
    rows.append(r)
OUT_LINER=strips(rows,toward=(0,0,.6));add('body','matte',OUT_LINER)
fan=[V((topc[-1].x+.01,topc[-1].y,topc[-1].z-.006))]+[at(WF,y,1)+V((.004,0,.004)) for y in(-.60,-.52,-.44,-.36,-.32)]
_b=bmesh.new();_v=[_b.verts.new(p) for p in fan]
for k in range(1,len(_v)-1):_b.faces.new((_v[0],_v[k],_v[k+1]))
add('body','matte',orient(_b,toward=(0,-.2,.5)))
# A 柱内饰面
r1=[];r2=[];r3=[]
for k in range(10):
    y=-1.08+k*(1.08-.50)/9
    a=at(side,y,1);b_=at(WF,y,1);r1.append(a+V((.016,.0,-.006)));r3.append(b_);r2.append((r1[-1]+b_)/2+V((-.02,.012,-.012)))
add('body','matte',strips([r1,r2,r3],toward=(0,.2,.7)))
FY,RY=-1.12,.36;FZ=.19
add('body','matte',strips([[(x,y,FZ) for y in(FY,-.9,-.5,0,RY)] for x in(0,.27,.53)],toward=(0,0,1)))
add('body','matte',strips([[(x,FY,z) for z in(FZ,.47,.747)] for x in(0,.25,.50)],toward=(0,1,.5)))
add('body','matte',strips([[(.50,y,z) for z in(FZ,.47,.747)] for y in(FY,-1.0,-.90)],toward=(0,-1,.5)))
add('body','matte',strips([[(x,-.90,z) for z in(FZ,.47,.747)] for x in(.50,.63,.80)],toward=(.5,1,.5)))
add('body','matte',strips([[(min(x,.655) if z>.6 else x,RY,z) for z in(FZ,.45,.70,.885)] for x in(0,.3,.6,.80)],toward=(0,-1,.5)))
add('body','matte',strips([[(x*w,y,z) for x in(0,.5,1)] for y,z,w in((RY,.885,.70),(.5,.90,.62),(.69,.932,.42))],toward=(0,.4,2)))
# 后三角窗后衬
GQ=BVHTree.FromBMesh(gq);lay=[]
for k in range(12):
    y=.262+k*(.765-.262)/11;hs=[]
    for j in range(200):
        z=.84+j*.0014;h=GQ.ray_cast(V((1.5,y,z)),V((-1,0,0)))
        if h[0]:hs.append(h[0])
    if len(hs)<2:continue
    lay.append([hs[0]+V((.012,0,-.018))]+[hs[round(u*(len(hs)-1))].copy() for u in(0,.33,.66,1)]+[hs[-1]+V((-.008,0,.012))])
for o_,to in((.022,(3,.5,1.5)),(.036,(-3,.5,.2))):add('body','matte',strips([[p+V((-.82,0,-.57))*o_ for p in r] for r in lay],toward=to))
# 轮拱内衬
def liner(yc,door):
    a0=math.degrees(math.asin(.2175/(arch_r(yc,-31)+.022)));a1=180+math.degrees(math.asin(.2175/(arch_r(yc,211)+.022)));A=sorted([-a0+k*(a1+a0)/30 for k in range(31)]+([45.3,45.6] if yc<0 else []));rows=[]
    R0=.022
    for a in A:
        c,s=math.cos(math.radians(a)),math.sin(math.radians(a));rl=arch_r(yc,a);lim=door and yc<0 and a<45.4
        o=(.768,.768,.766) if lim else (.815,.806,.797)
        pf=[(o[0],rl+(.004 if not lim else R0)),(o[1],rl+(.006 if not lim else R0)),(o[2],rl+R0),(.70,rl+R0),(.62,rl+R0),(.572,rl+R0-.03),(.548,rl+R0-.09),(.54,.17),(.54,.0)]
        rows.append([(x,yc+r*c,WZ+r*s) for x,r in pf])
    b=strips(rows,toward=lambda c:V((min(1.0,c.x+.25),yc,WZ)))
    return join(b,strips([[(.541,yc+u*.40,z) for u in(-1,0,1)] for z in(.128,.40)],toward=(2,yc,.3)))
for yc in WY:
    OUT[('body','matte')].append(liner(yc,True));OUT[('body','matte')].append(mirror(liner(yc,False)))
# 后轮拱上后方转向灯缺口：在开口后面补一段斜衬
nt=[]
for a in range(33,76,6):
    c,sn=math.cos(math.radians(a)),math.sin(math.radians(a));rl=arch_r(1.3,a);nt.append([(x,WY[1]+r*c,WZ+r*sn) for x,r in((.795,rl+.012),(.83,rl+.050),(.875,rl+.062),(.905,rl+.060))])
add('body','matte',strips(nt,toward=lambda c:V((1.1,WY[1],WZ))))
# 底盘平底
UZ=.128
def under(x0,x1,y0,y1,z0=UZ,z1=UZ,n=3):
    return strips([[(x0+(x1-x0)*i/2,y0+(y1-y0)*k/n,z0+(z1-z0)*k/n) for k in range(n+1)] for i in range(3)],away=(0,0,3))
add('body','matte',under(0,.545,-1.63,1.60,n=6));add('body','matte',under(.535,.80,-.975,.985,.130,.130))
# 前唇底：中段抬到下唇高度，低机位从进气口看进去时不会露出底板上沿
uz=lambda x,y:lerp1(y,[(-1.74,lerp1(x,[(.38,.186),(.70,.142)])),(-1.62,UZ-.002)])
add('body','matte',strips([[(x*w,y,uz(x*w,y)) for x in(0,.25,.5,.75,1)] for y,w in((-2.33,.42),(-2.26,.52),(-2.12,.64),(-1.98,.72),(-1.74,.80),(-1.62,.545))],away=(0,-1.8,3)))
add('body','matte',strips([[(x*w,y,z) for x in(0,.5,1)] for y,z,w in((1.60,UZ,.545),(1.735,.14,.545),(1.76,.15,.73),(1.88,.25,.73),(1.90,.27,.70))],away=(0,1.5,3)))
# 前备箱：盖板与箱口
def lidloop(b):
    L=[l for l,c in bloops(b)];L=max(L,key=len);return L
hl=[v.co.copy() for v in hood.verts if v.is_boundary and v.co.x>1e-4]
rear_e=[e for e in hood.edges if e.is_boundary and all(v.co.x>=0 for v in e.verts) and (e.verts[0].co-e.verts[1].co).length>1e-6 and all(v.co.y>-1.56 and v.link_faces for v in e.verts) and e.link_faces[0].material_index==0 and not all(v.co.x<1e-4 for v in e.verts)]
log('hood rear edges',len(rear_e));re0=sorted([v.co.copy() for v in {v for e in rear_e for v in e.verts}],key=lambda p:-p.x);log('re0',re0[0],re0[-1])
lip(hood,rear_e,lambda p:V((p.x*.3,1,0)),.0025,.002,.012)
bot=[v for v in hood.verts if v.is_boundary and v.co.x>1e-5]
flat=[f for f in hood.faces if f.material_index==0];hin=sub(hood,flat)
E2=[v for v in hin.verts if v.is_boundary and v.co.x>1e-5]
kb=KDTree(len(E2));[kb.insert(v.co,i) for i,v in enumerate(E2)];kb.balance()
kl=KDTree(len(bot));[kl.insert(v.co,i) for i,v in enumerate(bot)];kl.balance()
sm=lambda t:(lambda t:t*t*(3-2*t))(min(1,max(0,t)));new={}
for v in hin.verts:
    dd=kb.find(v.co)[2]
    if dd<1e-6:new[v]=kl.find(v.co)[0];continue
    dep=.012+.026*sm((dd-.035)/.035);rib=max(0,1-abs(abs(v.co.x)-.20-(v.co.y+1.9)*.22)/.05);dep-=.018*sm(rib*1.6)*sm((dd-.06)/.03)
    new[v]=v.co-v.normal*dep
for v,p in new.items():v.co=p
flip(hin);hin.normal_update()
hin=join(hin,mirror(hin));bmesh.ops.remove_doubles(hin,verts=hin.verts,dist=1e-5);hin=deci(hin,.36)
hf=join(hood,mirror(hood));bmesh.ops.remove_doubles(hf,verts=[v for v in hf.verts if abs(v.co.x)<1e-4],dist=1e-4)
add('trunk','paintA',red(hf,.80));add('trunk','matte',hin)
# 箱口框
lb=[p for p in resample([q for q in g1 if q.x>=-1e-4],.03) if p.y<-1.262]
re_=[p+V((0,.0065,0)) for p in resample(re0,.04)]
LB=[p for p in lb if p.x>=0]+[p for p in re_ if (p-lb[-1]).length>.02];LB[0]=V((0,LB[0].y,LB[0].z));LB[-1]=V((0,LB[-1].y,LB[-1].z))
BX,BY0,BY1,BZ=.375,-2.06,-1.545,.33
def rim(i,n):
    # 圆角矩形上的对应点（按弧长）
    r=.06;Q=[V((0,BY0)),V((BX-r,BY0))]+[V((BX-r+r*math.sin(a),BY0+r-r*math.cos(a))) for a in(math.pi/8,math.pi/4,3*math.pi/8,math.pi/2)]+[V((BX,BY1-r))]+[V((BX-r+r*math.cos(a),BY1-r+r*math.sin(a))) for a in(math.pi/8,math.pi/4,3*math.pi/8,math.pi/2)]+[V((0,BY1))]
    Ls=[0]
    for a,b in zip(Q,Q[1:]):Ls.append(Ls[-1]+(b-a).length)
    s=Ls[-1]*i
    for k in range(len(Q)-1):
        if s<=Ls[k+1]+1e-9:return Q[k].lerp(Q[k+1],(s-Ls[k])/(Ls[k+1]-Ls[k]))
    return Q[-1]
Ls=[0]
for a,b in zip(LB,LB[1:]):Ls.append(Ls[-1]+(b-a).length)
hb=BVHTree.FromBMesh(hf);
def offs(a):
    """箱口折线内偏移 a；尖角处自交段收拢到有效端点之间"""
    P=[]
    for i,p in enumerate(LB):
        t=(LB[min(i+1,len(LB)-1)]-LB[max(i-1,0)]);n2=V((-t.y,t.x)).normalized();c=V((-p.x,-1.8-p.y))
        n2=n2 if n2.dot(c)>0 else -n2
        if i==0:n2=V((0,1))
        if i==len(LB)-1:n2=V((0,-1))
        P.append(V((p.x+n2.x*a,p.y+n2.y*a)))
    if a<=.002:return P
    F=resample([V((p.x,p.y,0)) for p in LB],.002);k=KDTree(len(F));[k.insert(f,i) for i,f in enumerate(F)];k.balance()
    ok=[k.find((p.x,p.y,0))[2]>a-.0015 for p in P];ok[0]=ok[-1]=True;i=0
    while i<len(P):
        if ok[i]:i+=1;continue
        j=i
        while not ok[j]:j+=1
        for q in range(i,j):P[q]=P[i-1].lerp(P[j],(q-i+1)/(j-i+1))
        i=j
    return P
def zs(x,y,z):
    h=hb.ray_cast(V((max(x,.001),y,1.5)),V((0,0,-1)));return h[0].z if h[0] else z
rows=[[] for _ in range(13)];seal=[];PR=((-.007,-.010),(-.007,-.026),(.004,-.030),(.040,-.031),(.050,-.036),(.056,-.052));OF=[offs(a) for a,_ in PR];SO=offs(.020)
ci=min(range(len(LB)),key=lambda i:abs(LB[i].y+1.262)+abs(LB[i].x-.69))
for i,p in enumerate(LB):
    # 前段按弧长映射到箱体前边+侧边，后段映射到后边
    f=(Ls[i]/Ls[ci])*.72 if i<=ci else .72+(Ls[i]-Ls[ci])/(Ls[-1]-Ls[ci])*.28
    q=rim(f,1)
    for k,(a,dz) in enumerate(PR):
        w=OF[k][i];rows[k].append(V((max(0,w.x),w.y,(min(zs(w.x,w.y,p.z),p.z+.05) if a>.01 else p.z)+dz)))
    e=rows[5][-1];rz=min(e.z,zs(q.x,q.y,p.z)-.060);m=V((e.x,e.y)).lerp(V((q.x,q.y)),.85)
    for k,w in zip(range(6,13),((m.x,m.y,rz+.002),(q.x,q.y,rz-.006),(q.x,q.y,(rz+BZ)/2),(q.x,q.y,BZ+.02),(q.x*.95,q.y+(.015 if q.y<-1.8 else -.015),BZ),(q.x*.5,-1.8+(q.y+1.8)*.5,BZ),(0,-1.8,BZ))):rows[k].append(V(w))
    s_=SO[i];seal.append(V((s_.x,s_.y,min(zs(s_.x,s_.y,p.z),p.z+.05)-.021)))
add('body','matte',strips(rows,toward=lambda c:V((c.x*.4,-1.8+(c.y+1.8)*.4,2.0))))
seal[0].x=0;seal[-1].x=0;add('body','matte',tube(seal,.008,6))
RIMZ=min(p.z for p in rows[7]);RIMR=rows[7][-1].z
# 发动机舱
for i,m,r in((108,'chrome',.5),(109,'matte',1),(111,'chrome',.45),(112,'gloss',1),(114,'chrome',.25),(116,'chrome',.25),(120,'matte',1),(126,'matte',1),(132,'chrome',.35),(118,'matte',1)):
    b=half(load(i))
    if i==118:cutx(b,(.525,0,0),(1,0,0));rmfaces(b,lambda f,c:c.x>.525)   # 横梁外端会穿进后轮拱
    add('body',m,deci(b,r) if r<1 else b)
add('body','matte',strips([[(x,.70,z) for z in(.20,.55,.90)] for x in(0,.3,.60)],toward=(0,3,.5)))
add('body','matte',strips([[(.530,y,z) for z in(.20,.5,.76)] for y in(.70,1.2,1.75)],toward=(0,1,.8)))
add('body','matte',strips([[(x,y,.25) for y in(.70,1.2,1.75)] for x in(0,.3,.545)],toward=(0,1,2)))
add('body','matte',strips([[(x,1.75+.1*(1-x/.3)*0,z) for z in(.25,.5,.76)] for x in(0,.3,.545)],toward=(0,0,.8)))
add('body','matte',strips([[(x,y,z) for y,z in((.70,.80),(1.2,.78),(1.65,.76),(1.9,.70))] for x in(.545,.62,.70)],toward=(0,1,3)))
rad=half(load(130));cutx(rad,(.392,0,0),(1,0,0));rmfaces(rad,lambda f,c:c.x<.392);add('body','matte',deci(rad,.45))
add('body','matte',strips([[(x,-1.745,z) for z in(.19 if x<.8 else .15,.3,.5,.64)] for x in(.35,.6,.86)],toward=(.6,-3,.3)))
add('body','matte',strips([[(.390,y,z) for z in(.19,.4,.62)] for y in(-2.06,-1.74)],toward=(3,-1.9,.3)))
add('body','matte',strips([[(x,y,.322) for x in(0,.390)] for y in(-2.075,-1.54)],toward=(0,-1.8,-3)))
add('body','chrome',deci(half(subd(load(128))),.4))

# 尾部内封板、门框顶小台
ry=lambda x:1.985-.22*(x/.85)**2.6
add('body','matte',strips([[(x,ry(x)-(.11 if .43<x<.655 else 0),z) for z in(.19 if x>.7 else .24,.36,.52)] for x in(0,.25,.42,.44,.55,.64,.66,.72,.82)],toward=lambda c:c+V((0,1,0))))
r2=lambda x:1.95-.32*(x/.85)**2.6
add('body','matte',strips([[(x,r2(x),z) for z in(.60,.72,.772+.042*(x/.83))] for x in(0,.27,.45,.6,.72,.83)],toward=lambda c:c+V((0,1,0))))
add('body','matte',box((.60,.362,.78),(.742,.43,.8685)))
add('body','matte',strips([[(x,.392,z) for z in(.70,.835)] for x in(.73,.80,.868)],toward=(.8,-1,.7)))
# 仪表台上沿托板（风挡根部下方）
def dash(x):
    p=at(botc,x) if x<=botc[-1].x else at([q for q in side if q.y<-.9]+[botc[-1]],x);y0,z0=p.y+.006,p.z-.006
    return [(x,y0,z0),(x,y0+.05,min(z0,.752)),(x,max(y0+.10,-1.0),.747),(x,-.90,.747)]
XD=[0,.15,.3,.45,.58,.67,.74];add('body','matte',strips([dash(x) for x in XD],toward=(0,-1,2)))
add('body','matte',box((.60,.27,.80),(.655,.362,.868)))

# ---------- 5 灯具与格栅（自有图形） ----------
def one(i,r=1):
    b=half(load(i));return deci(b,r) if r<1 else b
def capcut(b,co,no,region=None):
    """平面切断并封口；删 no 正侧"""
    co,no=V(co),V(no);fs=[f for f in b.faces if region is None or region(f.calc_center_median())]
    r=bmesh.ops.bisect_plane(b,geom=fs+list({e for f in fs for e in f.edges})+list({v for f in fs for v in f.verts}),plane_co=co,plane_no=no,dist=1e-6)
    dl=[f for f in b.faces if (f.calc_center_median()-co).dot(no)>0 and (region is None or region(f.calc_center_median()))];bmesh.ops.delete(b,geom=dl,context='FACES')
    E=[e for e in b.edges if e.is_boundary and all(abs((v.co-co).dot(no))<1e-4 for v in e.verts)]
    if E:bmesh.ops.holes_fill(b,edges=E,sides=0)
    b.normal_update();return b
add('body','lens',deci(half(subd(load(143))),.55))
add('body','gloss',one(137));add('body','lampin',one(134,.4));add('body','lampglass',one(135,.2))
add('body','lampin',one(139,.35))
# 日行灯：去掉末端下钩，只留一道上缘光刃
for i,m,r in((141,'lampglass',.2),(145,'drl',.45)):
    b=one(i);capcut(b,(.826,-1.788,.67),(.35,.75,-.35));add('body',m,deci(b,r))
# 下缘三段短光条
FB=BVHTree.FromBMesh(join(one(139),one(137)));dr=bmesh.new()
def fpt(x,z):
    h=FB.ray_cast(V((x,-3,z)),V((0,1,0)));return h[0] if h[0] else None
bars=[]
for k in range(3):
    x0=.585+k*.040;P=[]
    for (dx,dz) in((0,0),(.028,.0035),(.034,.0125),(.006,.009)):
        q=fpt(x0+dx,.565+k*.0035+dz)
        if q:P.append(q)
    if len(P)==4:
        b=bmesh.new();A_=[b.verts.new(p+V((.0,-.0045,.001))) for p in P];B_=[b.verts.new(p+V((0,.004,0))) for p in P]
        b.faces.new(A_)
        for i in range(4):b.faces.new((A_[i],B_[i],B_[(i+1)%4],A_[(i+1)%4]))
        orient(b,away=sum((p for p in P),V())/4+V((0,.004,0)));bars.append(b)
log('drl bars',len(bars))
if bars:add('body','drl',join(*bars))
# 转向灯/反光片
def shrink(b,d):
    c=sub(b,b.faces[:])
    for v,w in zip(c.verts,b.verts):v.co=w.co-w.normal*d
    c.normal_update();return c
for i in(62,64):
    b=one(i,.28);add('body','lens',b);add('body','lampin',deci(shrink(b,.003),.5))
b=one(87,.3);add('body','lensred',b);add('body','lampred',shrink(b,.0035))
# 尾灯：上弧保留，下回勾改为三段短块
def tail(i,r):
    b=one(i);capcut(b,(0,0,.728),(0,0,-1));return deci(b,r)
add('body','lensred',tail(81,.5));add('body','lampred',tail(104,.55))
def rod(P,w,h):
    """圆角矩形截面短条，两端收口"""
    S=[(math.copysign(abs(math.cos(a))**.5,math.cos(a))*w,math.copysign(abs(math.sin(a))**.5,math.sin(a))*h) for a in [math.pi*(k+.5)/5 for k in range(10)]]
    L=[0,.0025]+[0]*(len(P)-2);t0=(P[1]-P[0]).normalized();t1=(P[-1]-P[-2]).normalized()
    Q=[(P[0],.0),(P[0],.72),(P[0]+t0*.003,1)]+[(p,1) for p in P[1:-1]]+[(P[-1]-t1*.003,1),(P[-1],.72),(P[-1],0)]
    rows=[]
    for p,k in Q:rows.append([p+V((0,0,1))*z*k+V((0,1,0))*y*k for z,y in S])
    b=strips(rows,closed=True);c=sum(P,V())/len(P)
    return orient(b,away=lambda q:min((a.lerp(b_,u) for a,b_ in zip(P,P[1:]) for u in(0,.5,1)),key=lambda m:(m-q).length))
b81=one(81);lo=[f.calc_center_median() for f in b81.faces];gl=[];rd=[]
def lowc(x):
    c=[p for p in lo if abs(p.x-x)<.014 and p.z<.735];return sum(c,V())/len(c) if c else None
for x0 in(.640,.683,.726):
    P=[lowc(x0+d) for d in(0,.011,.022,.033)]
    if None in P:continue
    P=[V((x0+d,p.y,p.z)) for d,p in zip((0,.011,.022,.033),smooth_poly(P,2))];gl.append(rod(P,.0075,.009));rd.append(rod([P[0]+(P[1]-P[0])*.25,P[1],P[2],P[3]+(P[2]-P[3])*.25],.0045,.0055))
log('tail dash',len(gl),[tuple(round(c,3) for c in p) for p in P])
add('body','lensred',join(*gl));add('body','lampred',join(*rd))
def blade(P,chord,th,cdir,ndir):
    """沿折线 P 拉伸的扁叶片，cdir 弦向，ndir 厚度向"""
    rows=[[p+cdir*a+ndir*b_ for a,b_ in((0,0),(chord*.08,th/2),(chord,th/2),(chord,-th/2),(chord*.08,-th/2))] for p in P]
    b=strips(rows,closed=True);c=[sum(r,V())/5 for r in rows]
    s=sum(f.normal.dot(f.calc_center_median()-min(c,key=lambda q:(q-f.calc_center_median()).length))*f.calc_area() for f in b.faces)
    if s<0:flip(b);b.normal_update()
    return b
# 尾灯开口内的横向叶片
SB=BVHTree.FromBMesh(half(load(83)));fins=[]
def ys(x,z):
    H=[]
    for dx in(-.004,0,.004):
        for dz in(-.004,-.002,0,.002,.004):
            h=SB.ray_cast(V((x+dx,2.6,z+dz)),V((0,-1,0)))
            if h[0]:H.append(h[0].y)
    return max(H) if H else None
for k in range(8):
    z=.688+k*.0155;P=[]
    for j in range(27):
        x=.302+j*.0195;y=ys(x,z)
        if y:P.append(V((x,y-.004,z)))
    if len(P)>3:
        P=smooth_poly(P,2);P=P[::2]+([P[-1]] if len(P)%2==0 else []);fins.append(blade(P,.030,.0035,V((0,-1,.12)).normalized(),V((0,.12,1)).normalized()))
add('body','gloss',join(*fins))
for z in(.660,.671,.682):add('body','gloss',blade([V((x,2.000,z)) for x in(0,.14,.272)],.022,.0032,V((0,-1,0)),V((0,0,1))))
# 机舱盖百叶
EB=BVHTree.FromBMesh(join(*[b_ for b_ in [half(load(56))]]))
def openw(y):
    w=0
    for j in range(200):
        x=.001+j*.002
        if EB.ray_cast(V((x,y,1.5)),V((0,0,-1)),.75)[0]:break
        w=x
    return w
bl=[]
for k in range(14):
    y=.735+k*.0385;w=openw(y)
    if w>.02:bl.append(blade([V((x,y,.915)) for x in(0,w*.5,w+.012)],.034,.0045,V((0,.80,-.60)),V((0,.60,.80))))
G98=BVHTree.FromBMesh(half(load(98)))
for k in range(22):
    y=1.175+k*.0265;X=[]
    for j in range(110):
        x=.075+j*.002;h=G98.ray_cast(V((x,y,1.5)),V((0,0,-1)))
        if h[0]:X.append(h[0])
    if len(X)>3:
        a_,b_=X[0],X[-1];bl.append(blade([a_+V((-.006,0,.002)),b_+V((.006,0,.002))],.022,.004,V((0,.80,-.60)),V((0,.60,.80))))
add('body','gloss',join(*bl))

# ---------- 6 可见性剔除 / 背面补衬 ----------
import random
TRANS={'glass','lens','lensred','lampglass'};CLEAN={'lampglass','lampred','lampin','drl'}
H=META['hinge']
def hmat(g,f=1):
    if g not in H or not f:return Matrix.Identity(4)
    h=H[g];o=Matrix.Translation(h['o']);return o@Matrix.Rotation(math.radians(h['deg']*f),4,V(h['axis']))@o.inverted()
GR={}
for (g,m),L in sorted(OUT.items()):
    b=join(*L)
    for f in b.faces:f.material_index=0
    bmesh.ops.remove_doubles(b,verts=[v for v in b.verts if abs(v.co.x)<2e-4],dist=2.5e-4)
    bmesh.ops.dissolve_degenerate(b,edges=b.edges[:],dist=1e-6);b.normal_update();GR[(g,m)]=b
log('before cull',sum(tris(b) for b in GR.values()))
def bvh(state):
    vs=[];ps=[];own=[]
    for (g,m),b in GR.items():
        if m in TRANS:continue
        M=hmat(g,state);n=len(vs);b.verts.index_update();b.faces.index_update()
        vs+=[M@v.co for v in b.verts]
        for f in b.faces:ps.append(tuple(n+v.index for v in f.verts));own.append((g,m,f.index))
    return BVHTree.FromPolygons(vs,ps),own
def sph(n,zmin):
    R=[]
    for k in range(n*2):
        z=1-2*(k+.5)/(n*2)
        if z<zmin:continue
        r=math.sqrt(1-z*z);a=k*2.39996;R.append(V((r*math.cos(a),r*math.sin(a),z)))
    return R
random.seed(2);DIR=sph(48,-.35);vis={k:[0]*len(b.faces) for k,b in GR.items()}
def cull_pass(b2=True):
    for st in(0,1):
        T,own=bvh(st)
        for (g,m),b in GR.items():
            M=hmat(g,st);R=M.to_3x3();two=m in TRANS;b.faces.ensure_lookup_table();W_=vis[(g,m)]
            for f in b.faces:
                N=R@f.normal;c=M@f.calc_center_median();vs=[M@v.co for v in f.verts];S=[c]+[c.lerp(p,.8) for p in vs];h=0
                for i,q in enumerate(S if f.calc_area()>1e-5 else S[:2]):
                    for d in DIR:
                        s=1 if d.dot(N)>.03 else (-1 if two and d.dot(N)<-.03 else 0)
                        if s and T.ray_cast(q+N*s*.0012,d,6)[0] is None:
                            h+=1
                            if i and h:break
                    if i==0 and h>4:break
                W_[f.index]=max(W_[f.index],h)
        log('vis state',st)
cull_pass()
rm=0
for k,b in GR.items():
    lay=b.faces.layers.float.new('vis');b.faces.ensure_lookup_table()
    for f in b.faces:f[lay]=vis[k][f.index]/len(DIR)*2
    keep={f for f in b.faces if f[lay]>0}
    for _ in range(1 if k[1] in('matte','gloss') else 2):keep|={g for f in list(keep) for v in f.verts for g in v.link_faces}
    dl=[f for f in b.faces if f not in keep];rm+=sum(len(f.verts)-2 for f in dl);bmesh.ops.delete(b,geom=dl,context='FACES')
log('culled',rm)
# 从合理机位打光线网格：看得到的不透明背面，补一层反向 matte
def cams():
    R=[]
    for a in range(0,360,20):
        for r,z in((4.2,.25),(4.6,1.2),(3.6,2.6)):
            R.append((V((r*math.sin(math.radians(a)),r*math.cos(math.radians(a)),z)),V((0,0,.55)),.62))
    for x in(-1,1):
        for y,ty in((-2.6,-1.4),(-1.9,-1.3),(-1.0,-.6),(-.35,-.35),(.3,.0),(.6,1.3),(1.6,1.4),(2.6,1.7)):
            for z in(.2,.75,1.25):R.append((V((x*2.0,y,z)),V((x*.6,ty,.6)),.6))
    for y in(-3.4,3.4):
        for x in(-.9,0,.9):
            for z in(.2,.8,1.5):R.append((V((x,y,z)),V((x*.5,y*.5,.55)),.6))
    for x in(-1.6,-1,1,1.6):
        for z in(.2,.6,.95,1.5):R+=[(V((x,3.4,z)),V((x*.2,2.0,.6)),.45),(V((x,3.2,z+.4)),V((x*.15,1.4,.85)),.4),(V((x,-3.5,z)),V((x*.3,-1.9,.5)),.45)]
    return R
from collections import Counter
CA=cams();back=Counter()
for st in(0,1):
    T,own=bvh(st)
    for e,t,h in CA:
        d=(t-e).normalized();r=d.cross(V((0,0,1))).normalized();u=r.cross(d)
        for i in range(150):
            for j in range(96):
                q=(d+r*((i+random.random())/75-1)*h+u*((j+random.random())/48-1)*h*.64).normalized()
                p,n,ix,_=T.ray_cast(e,q,12)
                if p and n.dot(q)>.02:back[own[ix]]+=1
log('back faces hit',len(back),sum(back.values()))
bk=0
for g in('body','doorFL','trunk'):
    B=[]
    for (g2,m),b in GR.items():
        if g2!=g or m in('lampin','lampred','drl'):continue   # 灯芯自身是薄壳，补衬会从灯罩里露出来
        b.faces.ensure_lookup_table()
        S={b.faces[i] for (a,mm,i),c in back.items() if (a,mm)==(g,m)}
        S={f for f in S if back[(g,m,f.index)]>1 or any(h in S for e in f.edges for h in e.link_faces)}
        S|={h for f in S for v in f.verts for h in v.link_faces if sum(q in S for e in h.edges for q in e.link_faces)>1}
        if not S:continue
        c=sub(b,S);src=BVHTree.FromBMesh(c)
        if len(S)>40:c=deci(c,.6)
        # 减面后逐点压回源面内侧，避免补衬从漆面穿出来
        for _ in range(3):
            for v in c.verts:
                q,n,_i,_d=src.find_nearest(v.co)
                if (v.co-q).dot(n)>-.0028:v.co=v.co-n*(.003+(v.co-q).dot(n))
            c.normal_update()
            for f in c.faces:
                q,n,_i,_d=src.find_nearest(f.calc_center_median());h=(f.calc_center_median()-q).dot(n)
                if h>-.001:
                    for v in f.verts:v.co-=n*(.0015+h)
        flip(c);B.append(c)
        if back:log('   back',g,m,len(S))
    if B:
        b=join(*B);b.normal_update();bk+=tris(b);M=GR[(g,'matte')];lay=b.faces.layers.float.new('vis')
        for f in b.faces:f[lay]=.02
        vm={v:M.verts.new(v.co) for v in b.verts};L2=M.faces.layers.float['vis']
        for f in b.faces:
            n=M.faces.new([vm[v] for v in f.verts]);n.smooth=True;n[L2]=.02
        M.normal_update()
tot=0
for k,b in sorted(GR.items()):tot+=tris(b);log(*k,tris(b))
log('backing',bk,'TOTAL',tot)

# ---------- 8 图集 UV ----------
from collections import defaultdict
from mathutils import Vector
def islands(bm,uv):
    seen=set()
    for f0 in bm.faces:
        if f0 in seen:continue
        st=[f0];seen.add(f0);isl=[]
        while st:
            f=st.pop();isl.append(f)
            for l in f.loops:
                r=l.link_loop_radial_next
                if r is l or r.face in seen:continue
                if (l[uv].uv-r.link_loop_next[uv].uv).length<1e-6 and (l.link_loop_next[uv].uv-r[uv].uv).length<1e-6:seen.add(r.face);st.append(r.face)
        yield isl
def make_uv(res,G=620):
    """展开用 smart_project；排布自己做：岛有近三千个，Blender 的打包器会退化成按包围盒排架子"""
    wash=[o for o in res if o.data.materials[0].name not in CLEAN]
    for o in res:
        for l in list(o.data.uv_layers):o.data.uv_layers.remove(l)
        o.data.uv_layers.new(name='uv1')
    bpy.ops.object.select_all(action='DESELECT')
    for o in wash:o.select_set(True)
    bpy.context.view_layer.objects.active=wash[0]
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(70),island_margin=0,area_weight=.6,correct_aspect=False,scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT');I=[]
    for oi,o in enumerate(wash):
        b=bmesh.new();b.from_mesh(o.data);b.faces.index_update();uv=b.loops.layers.uv['uv1'];lay=b.faces.layers.float['vis'];m=o.data.materials[0].name
        for l in(l for f in b.faces for l in f.loops):pass
        for isl in islands(b,uv):
            A=sum(f.calc_area() for f in isl);vv=sum(f.calc_area()*f[lay] for f in isl)/max(A,1e-9)
            T=np.array([[l[uv].uv[:] for l in f.loops][:3] for f in isl]);F=[]
            for f in isl:
                u=[l[uv].uv[:] for l in f.loops];F+=[(u[0],u[k],u[k+1]) for k in range(1,len(u)-1)]
            F=np.array(F,float);d1=F[:,1]-F[:,0];d2=F[:,2]-F[:,0];a=np.abs(d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]).sum()/2
            s=.22 if vv<.04 else(.5 if vv<.12 else 1)
            if m=='matte':s=min(s,.4)
            k=s*math.sqrt(A/max(a,1e-14));P=F.reshape(-1,2)*k      # 单位：米×权重
            best=min(range(0,90,3),key=lambda g:(lambda c,s_:np.ptp(P[:,0]*c-P[:,1]*s_)*np.ptp(P[:,0]*s_+P[:,1]*c))(math.cos(math.radians(g)),math.sin(math.radians(g))))
            I.append(dict(o=oi,f=[f.index for f in isl],k=k,g=best,T=P.reshape(-1,3,2),A=np.abs(a)*k*k))
        b.free()
    log('islands',len(I))
    R=lambda g:np.array([[math.cos(math.radians(g)),-math.sin(math.radians(g))],[math.sin(math.radians(g)),math.cos(math.radians(g))]])
    def mask(T,s):
        """T 旋转后的三角形；返回保守栅格与原点"""
        Q=T*s*G;o=Q.reshape(-1,2).min(0);Q=Q-o+.02;w,h=(np.ceil(Q.reshape(-1,2).max(0)+.02)).astype(int);M=np.zeros((max(h,1),max(w,1)),bool)
        for t in Q:
            lo=np.floor(t.min(0)).astype(int);hi=np.floor(t.max(0)).astype(int)
            if (hi-lo).max()>1:
                X,Y=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5);e=[(t[j][0]-t[i][0])*(Y-t[i][1])-(t[j][1]-t[i][1])*(X-t[i][0]) for i,j in((0,1),(1,2),(2,0))]
                z=(np.minimum.reduce(e)>=0)|(np.maximum.reduce(e)<=0);M[lo[1]:hi[1]+1,lo[0]:hi[0]+1]|=z
            for i,j in((0,1),(1,2),(2,0)):
                n=int(np.abs(t[j]-t[i]).max()*3)+2;L=t[i]+(t[j]-t[i])*np.linspace(0,1,n)[:,None];L=np.floor(L).astype(int);M[np.minimum(L[:,1],M.shape[0]-1),np.minimum(L[:,0],M.shape[1]-1)]=True
        return M,o
    I.sort(key=lambda d:-max(np.ptp(d['T'][:,:,0]),np.ptp(d['T'][:,:,1]))*math.sqrt(d['A']+1e-9))
    N=G-1
    def trial(s):
        O=np.zeros((N,N),bool);place=[]          # O 已含一格外扩 -> 岛间距 ≥ 1 格
        FO=None;pad=2
        for d in I:
            opts=[];big=None
            for g in(d['g'],d['g']+90):
                M,o=mask(d['T']@R(g).T,s);h,w=M.shape
                if h>N-pad or w>N-pad:continue
                box_=M.sum()/(h*w);big=max(h,w)>14 and box_<.82
                for flipd in((0,180) if big else (0,)):
                    if flipd:M,o=mask(d['T']@R(g+180).T,s)
                    if big:
                        if FO is None:FO=np.fft.rfft2(O.astype(np.float32),(N+0,N+0))
                        Z=np.zeros((N,N),np.float32);Z[:h,:w]=M;c=np.fft.irfft2(FO*np.conj(np.fft.rfft2(Z)),(N,N))[1:N-h,1:N-w]>.5
                    else:
                        if not hasattr(trial,'x') or True:
                            S=np.zeros((N+1,N+1),np.int32);S[1:,1:]=O.cumsum(0,dtype=np.int32).cumsum(1,dtype=np.int32)
                        c=(S[h:,w:]-S[:-h,w:]-S[h:,:-w]+S[:-h,:-w])[1:N-h,1:N-w]>0
                    if c.all():continue
                    ys,xs=np.nonzero(~c);q=np.argmin(np.maximum(ys+h,xs+w)*4+ys+xs);opts.append((max(ys[q]+h,xs[q]+w)*4+ys[q]+xs[q],ys[q]+1,xs[q]+1,M,o,g+flipd))
            if not opts:return None
            _,y,x,M,o,g=min(opts,key=lambda t:t[0]);h,w=M.shape
            D=np.zeros((h+2,w+2),bool)
            for a in(0,1,2):
                for b_ in(0,1,2):D[a:a+h,b_:b_+w]|=M
            O[y-1:y+h+1,x-1:x+w+1]|=D[:N-y+1,:N-x+1];FO=None;place.append((g,(x-o[0]+.02)/G,(y-o[1]+.02)/G))
        return place
    A=sum(d['A'] for d in I);s=math.sqrt(.65/A);best=None;t0=time.time()
    for it in range(9):
        r=trial(s);log(' pack',round(s,4),bool(r),round(time.time()-t0,1))
        if r:best=(s,r);break
        s*=.975
    s,r=best
    for d,(g,tx,ty) in zip(I,r):
        me=wash[d['o']].data;ul=me.uv_layers['uv1'].data;m=R(g)*d['k']*s
        for f in d['f']:
            for k in me.polygons[f].loop_indices:
                u=ul[k].uv;ul[k].uv=(m[0][0]*u.x+m[0][1]*u.y+tx,m[1][0]*u.x+m[1][1]*u.y+ty)
    a2=a3=0;dens=defaultdict(lambda:[0,0]);lo,hi=9,-9
    for o in wash:
        me=o.data;ul=me.uv_layers['uv1'].data
        for p in me.polygons:
            u=[ul[k].uv for k in p.loop_indices];a=abs(sum(u[i-1].x*u[i].y-u[i].x*u[i-1].y for i in range(len(u))))/2
            a2+=a;a3+=p.area;d=dens[me.materials[0].name];d[0]+=a;d[1]+=p.area;lo=min(lo,*[min(q) for q in u]);hi=max(hi,*[max(q) for q in u])
    log('uv fill',round(a2,3),'area',round(a3,2),'range',round(lo,4),round(hi,4),{k:round(math.sqrt(a/b)*2048) for k,(a,b) in dens.items()})
# ---------- 9 输出 ----------
r3=lambda v:[round(float(c),4) for c in v]
VS=[v.co for b in GR.values() for v in b.verts];mm=lambda k:(min(v[k] for v in VS),max(v[k] for v in VS))
AX=V(HINGE['doorFL']['axis']).normalized();HINGE['doorFL']['axis']=r3(AX)
roofin=max(v.co.z for v in OUT_LINER.verts)
seen_w=max(abs(v.co.x) for (g,m),b in GR.items() if g=='body' and m=='paintA' for v in b.verts if v.co.z<.7)
cab=dict(floor_z=FZ,roof_in_z=round(roofin,3),x_in=.745,x_in_low=.768,firewall_y=FY,rear_y=RY,windshield=[r3(botc[0][1:]),r3(topc[0][1:])],belt_z=.83,belt_line=[[-.92,.80],[-.6,.80],[-.3,.81],[-.05,.838],[.2,.872]],
    sill=dict(x=.77,x_in=.52,z=.425),seat_front_y=-.02,dash_top_z=.747,footwell=dict(x=.50,y=[FY,-.90]),rear_shelf=[[RY,.885],[.69,.932]],
    door_opening=[r3(p[:2]) for p in RD[::2]],window_frame=[r3(p) for p in WT[::3]],b_pillar=[[.241,.875],[.258,1.06]])
meta=dict(wheels=WHEELS,hinge=HINGE,cabin=cab,trunk_bay=dict(x=[-BX,BX],y=[BY0,BY1],z=[BZ,round(RIMZ,3)],z_top_rear=round(RIMR,3)),
    dims=dict(l=round(mm(1)[1]-mm(1)[0],3),w=round(mm(0)[1]-mm(0)[0],3),w_body=round(2*seen_w,3),h=round(mm(2)[1],3),wheelbase=round(1.3355+1.3341,4)),
    notes=['源模型 C87.glb：marciomeireles，CC-BY，成品需署名','door_opening/belt_line/b_pillar 为 (y,z)，window_frame 为 (x,y,z)，均为 +X 侧','-X 侧门为固定件，已并入 body','铰链旋转为右手定则，角度单位度','trunk_bay.z 上限取最低的前沿，后沿净高见 z_top_rear','lampin/lampred/drl/lampglass 不在 uv1 图集内，仅占位 UV'])
bpy.ops.wm.read_factory_settings(use_empty=True)
for (g,m),b in GR.items():weighted(to_obj(b,g+'__'+m,m))
res=[o for o in bpy.data.objects if o.type=='MESH'];make_uv(res)
for o in res:
    for a in list(o.data.attributes):
        if a.name in('vis','crease_edge'):o.data.attributes.remove(a)
import os
os.makedirs(OUTDIR,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTDIR,'ext_sport.blend'),compress=True)
json.dump(meta,open(os.path.join(OUTDIR,'meta.json'),'w'),ensure_ascii=False,indent=1)
log('saved',{o.name:sum(len(p.vertices)-2 for p in o.data.polygons) for o in res},'TOTAL',sum(len(p.vertices)-2 for o in res for p in o.data.polygons))
