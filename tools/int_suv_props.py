"""越野车杂物摆放：每件给出落点/朝向/起落高度，向下投射到内饰曲面上，再在小角度内找重心最低的静止姿态。
Blender -b --factory-startup --python int_suv_props.py -- <suv目录> <int.blend> <props_suv.blend>
输出 props_place.json；attach 非空的件随 doorFL/trunk 一起转动，pos/quat 按关闭位给出"""
import bpy,sys,os,json,math
import numpy as np
from mathutils import Vector,Matrix,Euler
from mathutils.bvhtree import BVHTree
SD,IB,PB=sys.argv[sys.argv.index('--')+1:][:3];R=math.radians
# id, zone, attach, (x,y), 起落z, 偏航°, 预转(欧拉°), 锁定倾角
PL=[
('leash','door','doorFL',None,0,0,(0,0,0),1),
('straw_bottle','doorlow','doorFL',(.7185,-.12),.675,86,(0,0,0),1),
('branch','foot',None,(.40,-.46),.72,68,(0,0,0),0),
('lunchbox','seat',None,(.40,-.02),1.12,24,(0,0,0),0),
('crayons','wheel',None,(.17,-.60),1.36,-28,(0,0,0),0),
('tennis_ball','console',None,(-.036,-.115),.96,35,(0,0,0),1),
('trail_map','pdash',None,(-.40,-.585),1.37,6,(0,0,0),0),
('hiking_boots','pfoot',None,(-.44,-.47),.66,172,(0,0,0),0),
('trail_map','pdoor',None,(-.742,-.085),.670,90,(90,0,0),1,.78),
('cookie_box','pseat',None,(-.40,-.03),1.12,-33,(0,0,0),0),
('teddy','rearR',None,(-.42,.90),1.20,12,(0,0,0),0),
('crayons','rearC',None,(.02,.70),1.12,25,(0,0,0),0),
('blanket','rearL',None,(.42,.86),1.20,14,(0,0,0),0),
('straw_bottle','rdoorL',None,(.7185,.47),.675,96,(0,0,0),1),
('football','backL',None,(.41,.485),.66,30,(0,0,0),1),
('tennis_ball','backC',None,(.05,.44),.72,70,(0,0,0),1),
('kid_shoes','backR',None,(-.40,.42),.75,205,(0,0,0),0),
('tennis_ball','rdoorR',None,(-.60,.50),.70,40,(0,0,0),1),
('leash','gateB','trunk',None,0,0,(0,0,0),1),
('crayons','gateA','trunk',None,0,0,(0,0,0),1),
('gas_tank','cargoL',None,(.38,1.66),1.12,72,(0,0,0),0),
('tow_rope','cargoL',None,(.20,1.93),.95,8,(0,0,0),0),
('chair_bag','cargo',None,(-.03,1.44),.95,3,(0,0,0),0),
('shovel','cargo',None,(-.02,1.70),.95,-14,(0,0,0),0),
('rubber_boots','cargoR',None,(-.39,1.76),1.15,164,(0,0,0),0),
]
bpy.ops.wm.open_mainfile(filepath=IB);INT={o.name:o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('int__')}
with bpy.data.libraries.load(PB) as (a,b): b.objects=[n for n in a.objects if n.startswith('prop__')]
PR={o.name[6:]:o for o in b.objects}
def tree(ns):
    V=[];F=[]
    for n in ns: k=len(V);o=INT[n];V+=[v.co.copy() for v in o.data.vertices];F+=[tuple(k+i for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(V,F)
fix=tree([n for n in INT if n not in('int__doorFL','int__trunk')]);TR={None:fix,'doorFL':tree(['int__doorFL']),'trunk':tree(['int__trunk'])};out=[];used=[]
DN=Vector((0,0,-1));SINK=.0025
def drop(T,P,M,z0):
    """P 预抽样顶点；返回 (下落量)"""
    Q=P@np.array(M).T;Q[:,2]+=z0-Q[:,2].min();return Q
def fall(T,Q,extra):
    m=9.
    for q in Q:
        v=Vector(q)
        for t in(T,*extra):
            h=t.ray_cast(v,DN,2.)
            if h[0] is not None: m=min(m,h[3])
    return m
for pid,zone,att,xy,z0,yaw,pre,lock,*sc in PL:
    sc=sc[0] if sc else 1;o=PR[pid];V=np.array([v.co[:] for v in o.data.vertices])*sc;T=TR[att]
    if xy is None:
        # 挂在尾门上的两件：绳圈套在拉手上、蜡笔盒插在网兜里（尾门关闭位坐标）
        if att=='doorFL': M=Matrix.Rotation(R(-90),3,'Z')@Matrix.Rotation(R(90),3,'X')@Matrix.Rotation(R(-5),3,'Z');g=V@np.array(M).T;p=np.array([0,-.334-(g[:,1].max()+g[:,1].min())/2,1.071-g[:,2].max()]);dirv=Vector((1,0,0))
        elif pid=='leash': M=Matrix.Rotation(R(90),3,'X')@Matrix.Rotation(R(4),3,'Z');g=V@np.array(M).T;p=np.array([.080-(g[:,0].max()+g[:,0].min())/2,0,1.236-g[:,2].max()]);dirv=Vector((0,1,0))
        elif 0: pass
        else: M=Matrix.Rotation(R(-7),3,'Y')@Matrix.Rotation(R(90),3,'X');g=V@np.array(M).T;p=np.array([-.33-(g[:,0].max()+g[:,0].min())/2,0,.905-g[:,2].min()]);dirv=Vector((0,1,0))
        g=g+p;ax,st=(0,.60) if att=='doorFL' else (1,1.95);ref=float(g[:,ax].max());g[:,ax]+=st-ref;hits=[T.ray_cast(Vector(q),dirv,1.) for q in g[::3]]
        if pid=='crayons':   # 网面在外，取底板：越过网
            hits=[]
            for q in g[::3]:
                v=Vector(q)
                for _ in range(6):
                    h=T.ray_cast(v,dirv,1.)
                    if h[0] is None: break
                    if INT['int__trunk'].data.materials[INT['int__trunk'].data.polygons[h[2]].material_index].name.split('.')[0]=='carpet': hits.append((h[0],h[1],h[2],(h[0]-Vector(q)).length));break
                    v=h[0]+dirv*1e-4
        d=min(h[3] for h in hits if h[0] is not None)-.001;pos=list(p);pos[ax]+=st-ref+d;q=M.to_quaternion();B=np.array(M);res=pos
    else:
        k=np.random.default_rng(0).permutation(len(V))[:1100];hull=np.unique(np.r_[k,*[np.argsort(V@d)[-3:] for d in np.random.default_rng(1).normal(0,1,(80,3))]]);P=V[hull];com=(V.max(0)+V.min(0))/2;com[2]=V[:,2].mean();B0=Matrix.Rotation(R(yaw),3,'Z')@Euler([R(a) for a in pre]).to_matrix()
        near=[t for t,c,r in used if (Vector((*xy,0))-Vector((c[0],c[1],0))).length<r+max(o.dimensions)/2 and not att]
        def ev(a,b,full=False):
            M=Matrix.Rotation(a,3,'X')@Matrix.Rotation(b,3,'Y')@B0;Q=P@np.array(M).T;off=z0-Q[:,2].min();W=Q+[*xy,off];m=fall(T,W,near);z=off-m-SINK;c=(np.array(M)@com)[2]+z
            return (c,M,z) if full else c
        x=[0.,0.];best=ev(0,0)
        if not lock:
            st=.12
            while st>.002:
                im=False
                for d in((st,0),(-st,0),(0,st),(0,-st),(st*.7,st*.7),(-st*.7,-st*.7),(st*.7,-st*.7),(-st*.7,st*.7)):
                    c=ev(x[0]+d[0],x[1]+d[1])
                    if abs(x[0]+d[0])<.6 and abs(x[1]+d[1])<.6 and c<best-1e-5: best=c;x=[x[0]+d[0],x[1]+d[1]];im=True;break
                if not im: st*=.5
        c,M,z=ev(*x,full=True);pos=[*xy,z];q=M.to_quaternion();B=np.array(M)
    # 与内饰的相交检查：抬高 4mm 后仍相交的三角形数
    W=V@B.T+pos;F=[tuple(f.vertices) for f in o.data.polygons];L=W+([0,0,.004] if xy else -.004*np.array(dirv));t=BVHTree.FromPolygons([Vector(w) for w in L],F);ov=len(t.overlap(T));op=sum(len(t.overlap(u)) for u,_,_ in used if not att)
    q0=np.array([v for v in W]);gap=None
    if not att or xy: used.append((BVHTree.FromPolygons([Vector(w) for w in W],F),pos,max(o.dimensions)/2)) if not att else None
    print('LOG','!!没落稳' if ov>25 and xy and pid!='blanket' else '',pid,zone,'pos',[round(float(v),3) for v in pos],'倾',[round(math.degrees(a)) for a in M.to_euler()],'穿插',ov,'互穿',op,'z',round(W[:,2].min(),3),round(W[:,2].max(),3))
    e=dict(id=pid,zone=zone,pos=[round(float(v),5) for v in pos],quat=[round(float(v),6) for v in q],scale=sc)
    if att: e['attach']=att
    out.append(e)
json.dump(out,open(SD+'/props_place.json','w'),ensure_ascii=False,indent=1);print('LOG',len(out),'件 种类',len({e['id'] for e in out}),'/',len(PR))
