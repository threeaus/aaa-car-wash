"""洗护工作室：房间几何 + 蜂巢灯。单位米，Z 向上，车头 -Y"""
import bpy,bmesh,math,random
import numpy as np
from mathutils import Vector,Matrix
X0,X1,Y0,Y1,H=-5.0,5.0,-7.2,6.4,3.55
HEX={'z':3.22,'R':.62,'w':.028,'x':2.05,'y0':-3.55,'y1':3.35}   # 蜂巢灯：外接圆半径 R，灯管半宽 w，范围
MAT={}
def mat(n,c,r=.8,e=None,tex=None,metal=0):
    if n in MAT: return MAT[n]
    m=bpy.data.materials.new('room_'+n);m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=metal
    if e: b.inputs['Emission Color'].default_value=(*e[0],1);b.inputs['Emission Strength'].default_value=e[1]
    if tex:
        s,lo,hi,det=tex;tc=nt.nodes.new('ShaderNodeNewGeometry');no=nt.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=s;no.inputs['Detail'].default_value=det;no.inputs['Roughness'].default_value=.62
        mp=nt.nodes.new('ShaderNodeMapRange');mp.inputs['From Min'].default_value=.3;mp.inputs['From Max'].default_value=.72;mp.inputs['To Min'].default_value=lo;mp.inputs['To Max'].default_value=hi
        mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs['Factor'].default_value=1;mx.inputs['A'].default_value=(*c,1)
        nt.links.new(tc.outputs['Position'],no.inputs['Vector']);nt.links.new(no.outputs[0],mp.inputs['Value']);nt.links.new(mp.outputs[0],mx.inputs['B']);nt.links.new(mx.outputs['Result'],b.inputs['Base Color'])
    MAT[n]=m;return m
def add(name,bm,m,col):
    me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();me.materials.append(m);o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);col.append(o);return o
def box(c,s,m,col,rz=0,bev=0):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.scale(bm,vec=s,verts=bm.verts)
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=2,affect='EDGES')
    bmesh.ops.rotate(bm,matrix=Matrix.Rotation(rz,3,'Z'),verts=bm.verts);bmesh.ops.translate(bm,vec=c,verts=bm.verts);return add('b',bm,m,col)
def cyl(c,r,h,m,col,axis='Z',seg=20,r2=None):
    bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r if r2 is None else r2,depth=h)
    if axis!='Z': bmesh.ops.rotate(bm,matrix=Matrix.Rotation(math.pi/2,3,'Y' if axis=='X' else 'X'),verts=bm.verts)
    bmesh.ops.translate(bm,vec=c,verts=bm.verts);o=add('c',bm,m,col)
    for p in o.data.polygons: p.use_smooth=len(p.vertices)==4
    return o
def ring(c,R,r,m,col,axis='X',seg=28,sg=8):
    bm=bmesh.new();V=[]
    for i in range(seg):
        a=2*math.pi*i/seg
        for j in range(sg):
            b=2*math.pi*j/sg;q=(R+r*math.cos(b));V.append(bm.verts.new((r*math.sin(b),q*math.cos(a),q*math.sin(a)) if axis=='X' else (q*math.cos(a),r*math.sin(b),q*math.sin(a)) if axis=='Y' else (q*math.cos(a),q*math.sin(a),r*math.sin(b))))
    for i in range(seg):
        for j in range(sg): bm.faces.new([V[i*sg+j],V[((i+1)%seg)*sg+j],V[((i+1)%seg)*sg+(j+1)%sg],V[i*sg+(j+1)%sg]])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bmesh.ops.translate(bm,vec=c,verts=bm.verts);o=add('r',bm,m,col)
    for p in o.data.polygons: p.use_smooth=True
    return o
def tyre(c,m,rimm,back,col,alloy):
    """轮胎：真实断面（平胎面+鼓胎侧）绕 X 轴旋成；alloy 再加轮辋、10 辐与轮心"""
    PR=[(-.085,.205),(-.105,.235),(-.108,.275),(-.096,.312),(-.080,.324),(-.030,.330),(-.026,.322),(-.018,.322),(-.014,.331),(.014,.331),(.018,.322),(.026,.322),(.030,.330),(.080,.324),(.096,.312),(.108,.275),(.105,.235),(.085,.205),(.070,.198),(-.070,.198)]
    def rev(P,m,seg=36,closed=True):
        bm=bmesh.new();V=[[bm.verts.new((x,r*math.cos(2*math.pi*i/seg),r*math.sin(2*math.pi*i/seg))) for x,r in P] for i in range(seg)];n=len(P)
        for i in range(seg):
            for j in range(n if closed else n-1): bm.faces.new([V[i][j],V[(i+1)%seg][j],V[(i+1)%seg][(j+1)%n],V[i][(j+1)%n]])
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bmesh.ops.translate(bm,vec=c,verts=bm.verts);o=add('ty',bm,m,col)
        for p in o.data.polygons: p.use_smooth=True
        return o
    rev(PR,m)
    if not alloy: return
    rev([(-.07,.200),(.085,.204),(.092,.200),(.088,.190),(.060,.182),(-.06,.178)],rimm)
    cyl((c[0]-.02,c[1],c[2]),.185,.01,back,col,'X',28);cyl((c[0]+.045,c[1],c[2]),.040,.05,rimm,col,'X',18);cyl((c[0]+.074,c[1],c[2]),.024,.008,back,col,'X',14)
    for k in range(10):
        a=2*math.pi*(k//2)/5+(.17 if k%2 else -.17);bm=bmesh.new();u=Vector((0,math.cos(a),math.sin(a)));v=Vector((0,-math.sin(a),math.cos(a)));V=[]
        for r,w,x in((.030,.013,.066),(.110,.010,.070),(.188,.015,.076)):
            for sx,sw in((0,-1),(0,1),(-.028,1.25),(-.028,-1.25)): V.append(bm.verts.new(Vector((x+sx,0,0))+u*r+v*w*sw))
        for i in range(2):
            for j in range(4): bm.faces.new([V[i*4+j],V[i*4+(j+1)%4],V[i*4+4+(j+1)%4],V[i*4+4+j]])
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bmesh.ops.translate(bm,vec=c,verts=bm.verts);add('sp',bm,rimm,col)
def hexsegs():
    """尖顶朝 Y 的蜂巢网格边（去重），与着色器里的解析式一致"""
    R=HEX['R'];w=math.sqrt(3)*R;S={}
    for i in range(-8,9):
        for j in range(-12,13):
            cx=(i+.5*(j&1))*w;cy=j*1.5*R
            if abs(cx)>HEX['x'] or cy<HEX['y0'] or cy>HEX['y1']: continue
            P=[(cx+R*math.sin(k*math.pi/3),cy+R*math.cos(k*math.pi/3)) for k in range(6)]
            for k in range(6):
                a,b=P[k],P[(k+1)%6];key=tuple(sorted([(round(a[0],3),round(a[1],3)),(round(b[0],3),round(b[1],3))]));S[key]=(a,b)
    return list(S.values())
def cull(o):
    """删掉贴墙/房外的不可见面，把光照图像素留给看得见的地方"""
    from mathutils.bvhtree import BVHTree
    bm=bmesh.new();bm.from_mesh(o.data);bv=BVHTree.FromBMesh(bm);D=[]
    for k in range(24):
        z=1-2*(k+.5)/24;q=math.sqrt(1-z*z);D.append(Vector((q*math.cos(k*2.39996),q*math.sin(k*2.39996),z)))
    def hid(f):
        c=f.calc_center_median();n=f.normal
        if not(X0-.01<c.x<X1+.01 and Y0-.01<c.y<Y1+.01 and c.z<H+.01): return True
        if c.z<.01 and n.z<0: return True
        p=c+n*.002
        for d in D:
            if d.dot(n)>.05:
                h=bv.ray_cast(p,d,20)
                if h[0] is None or h[3]>.22: return False
        return f.calc_area()<4
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if hid(f)],context='FACES');bm.to_mesh(o.data);bm.free()
def build(day=1.0):
    random.seed(7);col=[];lamps=[]
    conc=mat('conc',(.42,.42,.43),.7,tex=(1.6,.72,1.12,8));dark=mat('dark',(.050,.052,.058),.6);slat=mat('slat',(.085,.066,.052),.55,tex=(6,.7,1.2,4))
    ceil=mat('ceil',(.035,.036,.040),.9);steel=mat('steel',(.45,.46,.48),.4);white=mat('white',(.78,.78,.77),.4);blk=mat('blk',(.02,.02,.022),.5);tile=mat('tile',(.20,.215,.235),.25,tex=(2.2,.85,1.1,3))
    warm=mat('warm',(0,0,0),e=((1,.62,.30),9));sky=mat('sky',(0,0,0),e=((.80,.90,1.0),3.4*day));lampm=mat('lamp',(0,0,0),e=((1,.985,.96),46))
    red=mat('red',(.42,.022,.018),.4);W=X1-X0;D=Y1-Y0;cx=0;cy=(Y0+Y1)/2
    # 围护
    box((X0-.05,cy,H/2),(.1,D,H),conc,col);box((X1+.05,cy,H/2),(.1,D,H),conc,col);box((0,Y1+.05,H/2),(W+.2,.1,H),conc,col);box((0,Y0-.05,H/2),(W+.2,.1,H),dark,col);box((0,cy,H+.05),(W,D,.1),ceil,col)
    # 墙裙：大块深色瓷砖 + 踢脚
    for s in(X0,X1):
        sg=1 if s<0 else -1
        for k in range(11): box((s+sg*.018,Y0+.62+k*1.235,.62),(.036,1.215,1.16),tile,col)
        box((s+sg*.024,cy,1.225),(.048,D,.025),steel,col)
        for k in range(4): box((s+sg*.12,Y0+1.6+k*3.5,H/2),(.24,.34,H),conc,col)
    # 后墙：木格栅主景 + 灯槽
    for k in range(43): box((-2.1+k*.10,Y1-.045,1.80),(.052,.09,2.75),slat,col)
    box((0,Y1-.012,1.80),(4.5,.02,2.85),blk,col)
    box((0,Y1-.09,3.235),(4.5,.16,.05),dark,col);box((0,Y1-.075,3.20),(4.3,.03,.018),warm,col);box((0,Y1-.09,.39),(4.5,.16,.05),dark,col);box((0,Y1-.075,.422),(4.3,.03,.014),warm,col)
    for s in(-1,1):
        # 层架与药剂瓶
        xc=s*3.62
        for z in(.55,1.0,1.45,1.9,2.35): box((xc,Y1-.19,z),(1.75,.36,.03),blk,col)
        for dx in(-.86,.86):
            for dy in(-.36,-.03): box((xc+dx,Y1+dy,1.45),(.03,.03,2.0),steel,col)
        for z in(.565,1.015,1.465,1.915):
            x=xc-.78
            while x<xc+.76:
                k=random.random();c=random.choice([white,white,blk,red,steel,mat('blue',(.03,.09,.30),.4),mat('amber',(.55,.22,.03),.3)])
                if k<.62: r=random.uniform(.038,.055);h=random.uniform(.17,.26);cyl((x,Y1-.20,z+h/2),r,h,c,col,seg=12);cyl((x,Y1-.20,z+h+.025),r*.42,.05,blk,col,seg=8);x+=r*2+.022
                elif k<.85: box((x+.08,Y1-.2,z+.075),(.19,.26,.15),random.choice([white,mat('grey',(.24,.25,.27),.9)]),col,bev=.02);x+=.23
                else: x+=.14
    # 前墙：采光卷帘门（磨砂分格，给车头一整块柔光）
    for i in range(6):
        for j in range(4): box((-2.55+i*1.02,Y0+.03,.42+j*.74),(.94,.03,.66),sky,col)
    for i in range(7): box((-3.06+i*1.02,Y0+.05,1.53),(.07,.10,3.0),blk,col)
    for j in range(5): box((0,Y0+.05,.05+j*.74),(6.2,.09,.07),blk,col)
    # 右墙(+X)：工具柜、台面、管盘
    box((X1-.36,2.6,.48),(.62,2.5,.88),dark,col,bev=.012);box((X1-.36,2.6,.945),(.66,2.56,.05),steel,col)
    for k in range(4):
        for j in range(4): box((X1-.68,1.65+k*.63,.18+j*.205),(.02,.60,.185),red if k!=3 else dark,col,bev=.006);box((X1-.70,1.65+k*.63,.235+j*.205),(.02,.42,.014),steel,col)
    for k in range(6): cyl((X1-.32,1.6+k*.17,1.09),.042,.23,[white,white,blk,red,white,blk][k],col,seg=12)
    box((X1-.03,2.6,1.85),(.03,2.5,1.05),blk,col)
    for k in range(7): cyl((X1-.09,1.62+k*.32,1.80+.1*(k%3)),.020,.34+.08*(k%2),steel,col,seg=8)
    for y in(-1.2,-2.1):
        for k in range(5): ring((X1-.17-.012*k,y,1.95),.18+.024*k,.013,blk if y<-2 else red,col)
        cyl((X1-.14,y,1.95),.155,.20,steel,col,'X');box((X1-.05,y,1.95),(.08,.5,.5),blk,col,bev=.01)
    # 左墙(-X)：高压机、水桶、吸尘器、轮胎架
    box((X0+.42,-1.6,.55),(.62,.80,.86),mat('yellow',(.62,.40,.02),.45),col,bev=.05);box((X0+.42,-1.6,1.02),(.50,.66,.10),blk,col,bev=.03);cyl((X0+.75,-1.35,.65),.06,.03,blk,col,'X')
    for y,c in((-3.0,red),(-3.45,blk),(-3.9,white)): cyl((X0+.45,y,.21),.155,.40,c,col,r2=.185,seg=24);ring((X0+.45,y,.41),.185,.012,blk,col,'Z')
    for k in range(3):
        for j in range(2): 
            tyre((X0+.34,2.0+k*.78,.64+j*.86),mat('tyre',(.028,.028,.030),.75),mat('alloy',(.52,.53,.55),.35),blk,col,(k+j)%3!=1)
    for z in(.28,1.14): box((X0+.32,2.78,z),(.40,2.5,.04),steel,col)
    for s in(X0,X1): box((s+(.06 if s<0 else -.06),cy,2.62),(.03,D-.6,.022),warm,col)
    # 顶部桁架/线槽
    for y in(-5.4,-2.4,.6,3.6): box((0,y,3.44),(W,.10,.16),dark,col)
    for x in(-3.1,3.1): box((x,cy,3.40),(.18,D,.10),dark,col)
    # 蜂巢灯
    bm=bmesh.new();z=HEX['z'];w=HEX['w']
    for a,b in hexsegs():
        a=Vector(a);b=Vector(b);d=(b-a).normalized();n=Vector((-d.y,d.x))*w;a=a+d*.03;b=b-d*.03
        for q in((1,),): bm.faces.new([bm.verts.new((p.x,p.y,z)) for p in(a+n,a-n,b-n,b+n)][::-1])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    for f in bm.faces:
        if f.normal.z>0: f.normal_flip()
    lamp=add('lamps',bm,lampm,lamps)
    bm=bmesh.new()
    for a,b in hexsegs():
        a=Vector(a);b=Vector(b);d=(b-a).normalized();n=Vector((-d.y,d.x))*(w+.007);V=[bm.verts.new((p.x,p.y,zz)) for zz in(z+.004,z+.05) for p in(a+n,a-n,b-n,b+n)]
        for f in((0,1,2,3),(0,4,5,1),(2,6,7,3)): bm.faces.new([V[k] for k in f])
    add('lampbox',bm,blk,lamps)
    # 地面
    bm=bmesh.new();bm.faces.new([bm.verts.new(p) for p in((X0,Y0,0),(X1,Y0,0),(X1,Y1,0),(X0,Y1,0))]);fl=add('floor',bm,mat('floor',(.17,.172,.178),.5),[])
    bpy.ops.object.select_all(action='DESELECT')
    for o in col: o.select_set(True)
    bpy.context.view_layer.objects.active=col[0];bpy.ops.object.join();r=col[0];r.name='room';cull(r)
    return r,lamp,fl
if __name__=='__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import sys
    a=sys.argv[sys.argv.index('--')+1:]
    bpy.ops.wm.open_mainfile(filepath=a[0])
    r,l,f=build();print('room tris',sum(len(p.vertices)-2 for p in r.data.polygons))
    sc=bpy.context.scene;sc.render.engine='CYCLES';pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='METAL';pr.get_devices()
    for d in pr.devices: d.use=True
    sc.cycles.device='GPU';sc.cycles.samples=48;sc.cycles.use_denoising=True;sc.view_settings.view_transform='AgX';sc.view_settings.exposure=float(a[2])
    for n,c,m,ro in(('paintA',(.006,.012,.045),.3,.25),('paintB',(.55,.56,.58),.9,.25),('chrome',(.8,.8,.8),1,.05),('glass',(.01,.012,.012),0,.02),('gloss',(.01,)*3,0,.1),('matte',(.02,)*3,0,.6),('rubber',(.02,)*3,0,.8),('rim',(.5,)*3,1,.2),('mirror',(.9,)*3,1,.02),('lens',(.5,.5,.5),.8,.05)):
        q=bpy.data.materials.get(n)
        if q: q.use_nodes=True;b=q.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Metallic'].default_value=m;b.inputs['Roughness'].default_value=ro;b.inputs['Coat Weight'].default_value=1 if 'paint' in n else 0
    w=bpy.data.worlds.new('w');sc.world=w
    cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);sc.collection.objects.link(co);sc.camera=co
    V={'f':((3.3,-5.2,1.55),(-.1,-.5,.75),30,(720,1280)),'r':((-3.6,5.2,1.7),(0,.3,.75),30,(720,1280)),'w':((4.6,-6.6,2.4),(-1,1.5,1.2),18,(1280,860)),'v':((-4.4,5.8,2.4),(1,-2,1.2),18,(1280,860))}
    for k in a[3]:
        p,t,ln,rs=V[k];co.location=p;cam.lens=ln;co.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler();sc.render.resolution_x,sc.render.resolution_y=rs;sc.render.filepath=a[1]+k+'.png';bpy.ops.render.render(write_still=True)
