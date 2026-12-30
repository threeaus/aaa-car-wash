"""电脑版洗护工作室：几何按材质分开，光照只烘受光（不带颜色），材质留给着色器。单位米，Z 向上，车头 -Y
Blender -b --python room_pc.py -- <输出.blend>"""
import bpy,bmesh,math,random,sys
import numpy as np
from mathutils import Vector,Matrix
X0,X1,Y0,Y1,H=-5.0,5.0,-7.2,6.4,3.55
HEX={'z':3.22,'R':.62,'w':.028,'x':2.05,'y0':-3.55,'y1':3.35}
# 名字: (本色, 粗糙, 金属, 类别, 自发光)。类别与 world.js 里的着色分支一致：0 素色 1 抹灰/混凝土 2 亮面瓷板 3 木 4 金属 5 橡胶 6 织物/海绵 7 采光窗 8 灯带 9 随顶灯开关的长灯
MATS={
 'plaster':((.150,.152,.160),.62,0,1,None),'conc':((.270,.270,.278),.66,0,1,None),'dark':((.030,.031,.035),.45,0,0,None),'tile':((.024,.026,.030),.10,0,2,None),
 'slat':((.135,.073,.036),.42,0,3,None),'pit':((.006,.006,.007),.7,0,0,None),'ceil':((.018,.018,.021),.8,0,1,None),'steel':((.56,.57,.59),.30,1,4,None),'anod':((.045,.046,.050),.34,1,4,None),
 'white':((.70,.70,.69),.30,0,0,None),'blk':((.014,.014,.016),.38,0,0,None),'red':((.42,.013,.010),.20,0,0,None),'yellow':((.66,.37,.008),.24,0,0,None),'rubber':((.022,.022,.023),.72,0,5,None),
 'alloy':((.62,.63,.65),.22,1,4,None),'blue':((.014,.062,.30),.22,0,0,None),'amber':((.56,.17,.012),.18,0,0,None),'green':((.02,.20,.07),.22,0,0,None),'pink':((.60,.09,.20),.20,0,0,None),
 'label':((.62,.62,.60),.55,0,0,None),'labeld':((.02,.02,.024),.5,0,0,None),'grey':((.20,.205,.215),.9,0,6,None),'orange':((.72,.20,.02),.9,0,6,None),'cblue':((.05,.16,.42),.9,0,6,None),'cwhite':((.66,.66,.64),.9,0,6,None),
 'duct':((.20,.205,.215),.38,1,4,None),'pipe':((.24,.010,.008),.35,0,0,None),
 'sky':((0,0,0),1,0,7,((.80,.90,1.0),3.4)),'warm':((0,0,0),1,0,8,((1,.62,.30),9)),'cool':((0,0,0),1,0,8,((.90,.95,1.0),5)),'wash':((0,0,0),1,0,8,((1,.66,.36),20)),'line':((0,0,0),1,0,9,((1,.985,.96),17)),
}
MAT={}
def mat(n):
    if n in MAT: return MAT[n]
    c,r,m_,t,e=MATS[n];m=bpy.data.materials.new('room_'+n);m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=m_
    if e: b.inputs['Emission Color'].default_value=(*e[0],1);b.inputs['Emission Strength'].default_value=e[1]
    if t in(1,3):  # 倒影全景里也要有材质的深浅
        tc=nt.nodes.new('ShaderNodeNewGeometry');no=nt.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=1.7;no.inputs['Detail'].default_value=8;no.inputs['Roughness'].default_value=.62
        v=tc.outputs['Position']
        if t==3: mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(9,9,.7);nt.links.new(v,mp.inputs['Vector']);v=mp.outputs[0]
        mr=nt.nodes.new('ShaderNodeMapRange');mr.inputs['From Min'].default_value=.3;mr.inputs['From Max'].default_value=.72;mr.inputs['To Min'].default_value=.72;mr.inputs['To Max'].default_value=1.16
        mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs['Factor'].default_value=1;mx.inputs['A'].default_value=(*c,1)
        nt.links.new(v,no.inputs['Vector']);nt.links.new(no.outputs[0],mr.inputs['Value']);nt.links.new(mr.outputs[0],mx.inputs['B']);nt.links.new(mx.outputs['Result'],b.inputs['Base Color'])
    MAT[n]=m;return m
OBJ=[]
def add(bm,m,smooth=0):
    me=bpy.data.meshes.new('m');bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free();me.materials.append(mat(m));o=bpy.data.objects.new('o',me);bpy.context.scene.collection.objects.link(o);OBJ.append(o)
    if smooth: me.shade_smooth();me.set_sharp_from_angle(angle=math.radians(smooth))
    return o
def box(c,s,m,bev=0,rz=0,seg=2,rot=None):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.scale(bm,vec=s,verts=bm.verts)
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bev,min(s)*.45),segments=seg,profile=.6,affect='EDGES')
    if rot: bmesh.ops.rotate(bm,matrix=Matrix.Rotation(rot[1],3,rot[0]),verts=bm.verts)
    if rz: bmesh.ops.rotate(bm,matrix=Matrix.Rotation(rz,3,'Z'),verts=bm.verts)
    bmesh.ops.translate(bm,vec=c,verts=bm.verts);return add(bm,m,38 if bev else 0)
AX={'Z':Matrix.Identity(3),'X':Matrix.Rotation(math.pi/2,3,'Y'),'Y':Matrix.Rotation(-math.pi/2,3,'X')}
def lathe(c,P,m,axis='Z',seg=24,sharp=40,rot=None,flip=False):
    """P=[(r,h)…] 绕轴旋成；两头半径为 0 就收口"""
    bm=bmesh.new();V=[]
    for r,h in P:
        if r<1e-5: v=bm.verts.new((0,0,h));V.append([v]*seg)
        else: V.append([bm.verts.new((r*math.cos(2*math.pi*i/seg),r*math.sin(2*math.pi*i/seg),h)) for i in range(seg)])
    for j in range(len(P)-1):
        for i in range(seg):
            q=[V[j][i],V[j][(i+1)%seg],V[j+1][(i+1)%seg],V[j+1][i]];u=[]
            for v in q:
                if v not in u: u.append(v)
            if len(u)>2:
                try: bm.faces.new(u)
                except ValueError: pass
    R=AX[axis].copy()
    if flip: R=R@Matrix.Rotation(math.pi,3,'X')
    if rot: R=Matrix.Rotation(rot[1],3,rot[0])@R
    bmesh.ops.rotate(bm,matrix=R,verts=bm.verts);bmesh.ops.translate(bm,vec=c,verts=bm.verts);return add(bm,m,sharp)
def cyl(c,r,h,m,axis='Z',seg=24,bev=0,r2=None):
    r2=r if r2 is None else r2;e=min(bev,h*.45,r*.45)
    P=[(0,-h/2),(r-e,-h/2),(r,-h/2+e),(r2,h/2-e),(r2-e,h/2),(0,h/2)] if e else [(0,-h/2),(r,-h/2),(r2,h/2),(0,h/2)]
    return lathe(c,P,m,axis,seg)
def tube(P,r,m,seg=8,closed=False):
    P=[Vector(p) for p in P];n=len(P);bm=bmesh.new();V=[];up=None
    for i in range(n):
        a=P[(i-1)%n] if closed or i else P[0];b=P[(i+1)%n] if closed or i<n-1 else P[-1];t=(b-a).normalized()
        if up is None: up=Vector((0,0,1)) if abs(t.z)<.9 else Vector((1,0,0))
        s=t.cross(up).normalized();up=s.cross(t).normalized();V.append([bm.verts.new(P[i]+(s*math.cos(2*math.pi*k/seg)+up*math.sin(2*math.pi*k/seg))*r) for k in range(seg)])
    for i in range(n if closed else n-1):
        for k in range(seg): bm.faces.new([V[i][k],V[(i+1)%n][k],V[(i+1)%n][(k+1)%seg],V[i][(k+1)%seg]])
    if not closed: bm.faces.new(V[0]);bm.faces.new(V[-1])
    return add(bm,m,50)
def ring(c,R,r,m,axis='X',seg=48,sg=10):
    A=AX[axis];return tube([Vector(c)+A@Vector((R*math.cos(2*math.pi*i/seg),R*math.sin(2*math.pi*i/seg),0)) for i in range(seg)],r,m,sg,True)
def quad(c,s,m,axis):
    """朝房间里的单面板：axis 是朝向"""
    bm=bmesh.new();u,v=s;n=Vector(axis);t=Vector((0,0,1)) if abs(n.z)<.5 else Vector((0,1,0));a=t.cross(n).normalized()*u/2;b=t*v/2;c=Vector(c)
    f=bm.faces.new([bm.verts.new(p) for p in(c-a-b,c+a-b,c+a+b,c-a+b)]);me=bpy.data.meshes.new('q');bm.normal_update()
    if f.normal.dot(n)<0: f.normal_flip()
    bm.to_mesh(me);bm.free();me.materials.append(mat(m));o=bpy.data.objects.new('q',me);bpy.context.scene.collection.objects.link(o);OBJ.append(o);return o
def hexsegs():
    R=HEX['R'];w=math.sqrt(3)*R;S={}
    for i in range(-8,9):
        for j in range(-12,13):
            cx=(i+.5*(j&1))*w;cy=j*1.5*R
            if abs(cx)>HEX['x'] or cy<HEX['y0'] or cy>HEX['y1']: continue
            P=[(cx+R*math.sin(k*math.pi/3),cy+R*math.cos(k*math.pi/3)) for k in range(6)]
            for k in range(6):
                a,b=P[k],P[(k+1)%6];S[tuple(sorted([(round(a[0],3),round(a[1],3)),(round(b[0],3),round(b[1],3))]))]=(a,b)
    return list(S.values())
def bottle(x,y,z,kind,c,cap,lab,rng):
    """药剂瓶：0 圆肩瓶 1 喷壶 2 方桶 3 膏罐。瓶身贴一圈标签"""
    if kind==0:
        r=rng.uniform(.034,.046);h=rng.uniform(.17,.25);lathe((x,y,z),[(0,0),(r*.93,0),(r,.006),(r,h*.72),(r*.93,h*.80),(r*.60,h*.90),(r*.34,h*.95),(r*.34,h)],c,seg=20);lathe((x,y,z+h),[(r*.42,-.002),(r*.42,.030),(r*.38,.034),(0,.034)],cap,seg=14)
        lathe((x,y,z),[(r*1.012,h*.17),(r*1.012,h*.60)],lab,seg=20);return r*2+.014
    if kind==1:
        r=rng.uniform(.038,.046);h=.20;lathe((x,y,z),[(0,0),(r*.95,0),(r,.006),(r,h*.60),(r*.86,h*.76),(r*.44,h*.96),(r*.36,h)],c,seg=20);lathe((x,y,z),[(r*1.012,h*.12),(r*1.012,h*.52)],lab,seg=20);cyl((x,y,z+h+.012),r*.44,.026,cap,seg=14)
        a=rng.uniform(-.5,.5);d=Vector((math.sin(a),-math.cos(a),0));p=Vector((x,y,z+h+.042));box(p+d*.022,(.022,.082,.030),cap,.006,a);box(p+d*.016+Vector((0,0,-.034)),(.009,.014,.052),cap,.003,a);cyl(p+d*.068,.011,.014,lab,'Y',12);return r*2+.018
    if kind==2:
        w=rng.uniform(.13,.17);h=rng.uniform(.19,.24);box((x,y,z+h*.44),(w,.10,h*.88),c,.018,seg=3);box((x,y-.051,z+h*.40),(w*.72,.002,h*.46),lab,0);cyl((x-w*.26,y,z+h*.92),.018,.034,cap,seg=14);tube([(x-w*.02,y,z+h*.87),(x+.01,y,z+h*1.0),(x+w*.30,y,z+h*1.0),(x+w*.38,y,z+h*.87)],.010,c,8);return w+.018
    r=rng.uniform(.044,.056);h=rng.uniform(.055,.075);lathe((x,y,z),[(0,0),(r*.94,0),(r*.96,h*.58)],c,seg=24);lathe((x,y,z),[(r,h*.56),(r,h*.96),(r*.95,h),(0,h)],cap,seg=24);return r*2+.014
def tyre(c,side,alloy,ph=0):
    """轮胎 + 十辐轮圈，绕 X 轴；side=+1 正面朝 +X"""
    PR=[(.205,-.085),(.235,-.105),(.262,-.109),(.264,-.106),(.290,-.106),(.292,-.103),(.312,-.096),(.324,-.080),(.331,-.066),(.331,-.040),(.321,-.038),(.321,-.030),(.331,-.028),(.332,-.006),(.322,-.004),(.322,.004),(.332,.006),(.331,.028),(.321,.030),(.321,.038),(.331,.040),(.331,.066),(.324,.080),(.312,.096),(.292,.103),(.290,.106),(.264,.106),(.262,.109),(.235,.105),(.205,.085),(.198,.070),(.198,-.070),(.205,-.085)]
    lathe(c,[(r,h) for r,h in PR],'rubber','X',56,34)
    if not alloy: return
    F=lambda p:Vector(c)+Vector((p[0]*side,p[1],p[2]))
    lathe(c,[(.196,-.070*side),(.182,-.060*side),(.178,.030*side),(.190,.058*side),(.190,.066*side),(.204,.072*side),(.206,.086*side),(.200,.092*side),(.190,.084*side),(.186,.076*side)],'alloy','X',56,34)
    lathe(c,[(0,-.020*side),(.182,-.020*side)],'blk','X',40);cyl(F((.030,0,0)),.150,.012,'steel','X',40,.003)
    lathe(F((0,0,0)),[(.0,.078*side),(.022,.078*side),(.024,.074*side),(.026,.070*side),(.046,.062*side),(.050,.040*side)],'alloy','X',28)
    for k in range(5):
        for q in(-1,1):
            a=2*math.pi*k/5+ph;bm=bmesh.new();u=Vector((0,math.cos(a),math.sin(a)));v=Vector((0,-math.sin(a),math.cos(a)));S=[]
            for r,w,x,off in((.036,.0100,.060,.010),(.080,.0085,.064,.013),(.130,.0085,.068,.021),(.170,.0095,.074,.030),(.192,.0120,.082,.034)):
                S.append([bm.verts.new(F(Vector((x+dx,0,0))+u*r+v*(q*off+w*sw))) for dx,sw in((0,-.72),(0,.72),(-.010,1.0),(-.030,.9),(-.030,-.9),(-.010,-1.0))])
            for i in range(len(S)-1):
                for j in range(6): bm.faces.new([S[i][j],S[i][(j+1)%6],S[i+1][(j+1)%6],S[i+1][j]])
            add(bm,'alloy',30)
        a=2*math.pi*(k+.5)/5+ph;cyl(F((.066,math.cos(a)*.034,math.sin(a)*.034)),.0065,.014,'steel','X',8,.002)
def build():
    rng=random.Random(7);W=X1-X0;D=Y1-Y0;cy=(Y0+Y1)/2
    # ---- 围护。长墙：抹灰大板，板间留 1 厘米暗缝；底下一圈亮面瓷板
    col=[Y0+1.6+k*3.5 for k in range(4)]
    for s in(X0,X1):
        g=1 if s<0 else -1;quad((s+g*.001,cy,H/2),(D,H),'pit',(g,0,0));e=[Y0]+[y+q for y in col for q in(-.17,.17)]+[Y1]
        for a,b in zip(e[::2],e[1::2]):
            n=2 if b-a>2 else 1
            for k in range(n):
                y0=a+(b-a)*k/n+.005;y1=a+(b-a)*(k+1)/n-.005;box((s+g*.010,(y0+y1)/2,(1.262+H)/2),(.020,y1-y0,H-1.262),'plaster',.003)
        for a,b in zip(e[::2],e[1::2]):
            n=max(1,round((b-a)/.80))
            for k in range(n):
                y0=a+(b-a)*k/n+.0025;y1=a+(b-a)*(k+1)/n-.0025
                for z0,z1 in((.09,.655),(.660,1.225)): box((s+g*.016,(y0+y1)/2,(z0+z1)/2),(.032,y1-y0,z1-z0),'tile',.0035)
        for a,b in zip(e[::2],e[1::2]): box((s+g*.020,(a+b)/2,1.243),(.040,b-a,.026),'steel',.003);box((s+g*.018,(a+b)/2,.043),(.036,b-a,.086),'anod',.004)
        for y in col: box((s+g*.12,y,H/2),(.24,.34,H),'conc',.018,seg=3);box((s+g*.122,y,.05),(.25,.35,.10),'anod',.004)
        # 灯带：铝槽里嵌一条
        for a,b in zip(e[::2],e[1::2]):
            box((s+g*.034,(a+b)/2,2.640),(.030,b-a,.010),'anod',.002);box((s+g*.034,(a+b)/2,2.600),(.030,b-a,.010),'anod',.002);quad((s+g*.050,(a+b)/2,2.620),(b-a,.026),'warm',(g,0,0));box((s+g*.038,(a+b)/2,2.620),(.020,b-a,.030),'anod',0);[quad((s+g*.033,(a+b)/2,2.620+q*.0265),(.020,b-a-.02),'wash',(0,0,q)) for q in(-1,1)]
        # 插座、开关、灭火器
        for y in(col[1]+.9,col[2]+1.15): box((s+g*.040,y,.42),(.012,.150,.082),'blk',.004);[box((s+g*.047,y+q,.42),(.004,.055,.055),'anod',.003) for q in(-.034,.034)]
    for s,y in((X0,col[2]),(X1,col[0])):
        g=1 if s<0 else -1;x=s+g*.24+g*.085;lathe((x,y,.62),[(0,0),(.060,0),(.066,.010),(.066,.36),(.050,.41),(.022,.44),(.020,.47)],'red',seg=24);cyl((x,y,1.10),.026,.03,'blk',seg=14);box((x,y-.03,1.13),(.020,.11,.012),'blk',.004);tube([(x,y+.02,1.095),(x,y+.10,1.08),(x+g*.01,y+.115,.98),(x+g*.02,y+.09,.80)],.011,'blk',8);lathe((x,y,.62),[(.0668,.10),(.0668,.27)],'label',seg=24);box((s+g*.25,y,.92),(.02,.05,.10),'steel',.004)
    # 顶
    quad((0,cy,H),(W,D),'ceil',(0,0,-1))
    for y in(-5.4,-2.4,.6,3.6): box((0,y,3.47),(W,.012,.14),'dark',.002);box((0,y,3.545),(W,.11,.012),'dark',.002);box((0,y,3.400),(W,.11,.012),'dark',.002)
    for x in(-3.1,3.1):
        for q in(-.09,.09): box((x+q,cy,3.385),(.004,D,.055),'duct',0)
        for k in range(28): box((x,Y0+.25+k*.485,3.362),(.18,.018,.004),'duct',0)
        for k,r in((-.045,.012),(-.012,.016),(.030,.010),(.055,.013)): tube([(x+k,Y0+.02,3.378),(x+k,Y1-.02,3.378)],r,'blk',8)
    for y in np.arange(Y0+.3,Y1-.2,1.36): lathe((-4.32,float(y),3.26),[(.150,-.62),(.156,-.62),(.156,-.60),(.150,-.60),(.150,.72),(.156,.72),(.156,.74),(.150,.74)],'duct','Y',28)
    tube([(4.28,Y0+.05,3.36),(4.28,Y1-.05,3.36)],.024,'pipe',12)
    for y in(-4.6,-1.4,1.8,5.0): cyl((4.28,y,3.36),.033,.07,'pipe','Y',14,.004);cyl((4.28,y,3.315),.010,.07,'steel',seg=10);cyl((4.28,y,3.275),.022,.006,'steel',seg=14)
    # ---- 后墙：胡桃木格栅主景 + 上下灯槽
    quad((0,Y1-.001,H/2),(W,H),'pit',(0,-1,0))
    for a,b in((-4.76,-2.32),(2.32,4.76)): box(((a+b)/2,Y1-.010,H/2),(b-a,.020,H),'plaster',.003)
    box((0,Y1-.010,3.40),(4.62,.020,.29),'plaster',.003);box((0,Y1-.010,.185),(4.62,.020,.36),'plaster',.003)
    for k in range(43): box((-2.1+k*.10,Y1-.050,1.81),(.050,.080,2.76),'slat',.004,seg=2)
    quad((0,Y1-.008,1.81),(4.52,2.86),'pit',(0,-1,0))
    for z,q in((3.245,-1),(.375,1)): box((0,Y1-.085,z),(4.62,.170,.030),'anod',.004);box((0,Y1-.166,z+q*.022),(4.62,.008,.044),'anod',.002);quad((0,Y1-.115,z+q*.0155),(4.50,.018),'warm',(0,0,q))
    for x in(-2.30,2.30): box((x,Y1-.085,1.81),(.030,.170,2.90),'anod',.004)
    for s in(-1,1):
        xc=s*3.62;box((xc,Y1-.012,1.45),(1.80,.012,2.12),'dark',.003)
        for z in(.52,.97,1.42,1.87,2.32): box((xc,Y1-.19,z),(1.74,.34,.022),'blk',.004);box((xc,Y1-.358,z),(1.74,.006,.032),'anod',.002)
        for z in(.97,1.42,1.87,2.32): box((xc,Y1-.330,z-.017),(1.70,.018,.012),'anod',.002);quad((xc,Y1-.330,z-.0235),(1.68,.010),'cool',(0,0,-1))
        for dx in(-.885,.885): box((xc+dx,Y1-.19,1.42),(.026,.36,1.94),'anod',.004)
        for zi,z in enumerate((.531,.981,1.431,1.881)):
            x=xc-.80
            while x<xc+.77:
                q=rng.random()
                if q<.10: x+=rng.uniform(.04,.10);continue
                k=0 if q<.45 else 1 if q<.72 else 2 if q<.86 else 3;c=rng.choice(['white','white','blk','red','blue','amber','green','pink','steel' if k==0 else 'white']);cap=rng.choice(['blk','blk','white','red']);lab='labeld' if c in('white','amber','pink') else 'label'
                m=1 if rng.random()<.35 or k==2 else rng.choice([2,2,3])
                w=0
                for j in range(m):
                    if x+.10>xc+.80: break
                    st=rng.getstate();w=bottle(x+(.085 if k==2 else .046),Y1-.18+rng.uniform(-.02,.02),z,k,c,cap,lab,rng);x+=w
                    if j<m-1: rng.setstate(st);rng.random()
                x+=rng.uniform(.01,.05)
    # ---- 前墙：磨砂采光卷帘门
    for a,b in((X0,-3.12),(3.12,X1)): box(((a+b)/2,Y0+.010,H/2),(b-a-.004,.020,H),'plaster',.003)
    box((0,Y0+.010,3.40),(6.24,.020,.29),'plaster',.003)
    for i in range(6):
        for j in range(4): quad((-2.55+i*1.02,Y0+.030,.42+j*.74),(.95,.67),'sky',(0,1,0))
    for i in range(7): box((-3.06+i*1.02,Y0+.055,1.53),(.070 if 0<i<6 else .11,.110,3.02),'anod',.006);
    for j in range(5): box((0,Y0+.052,.05+j*.74),(6.2,.090,.070),'anod',.006)
    for i in range(6):
        for j in range(4):
            for q in(-1,1): box((-2.55+i*1.02+q*.470,Y0+.040,.42+j*.74),(.012,.030,.67),'blk',.003);box((-2.55+i*1.02,Y0+.040,.42+j*.74+q*.330),(.95,.030,.012),'blk',.003)
    box((0,Y0+.14,3.30),(6.5,.26,.30),'dark',.02,seg=3)
    for x in(-3.16,3.16): box((x,Y0+.09,1.58),(.08,.16,3.16),'steel',.006)
    # ---- 右墙(+X)：工具柜、洞洞板、抛光盘、水管盘、毛巾架
    box((X1-.36,2.6,.50),(.62,2.52,.82),'blk',.012);box((X1-.36,2.6,.045),(.56,2.46,.09),'anod',.004);box((X1-.36,2.6,.935),(.67,2.58,.045),'steel',.006,seg=3)
    for k in range(4):
        for j in range(4):
            h=(.150,.170,.210,.245)[3-j];z=(.115+sum((.150,.170,.210,.245)[3-i]+.006 for i in range(j)))+h/2;y=1.655+k*.630;box((X1-.678,y,z),(.020,.618,h),'red' if k!=3 else 'dark',.007,seg=3);box((X1-.700,y,z+h/2-.028),(.022,.560,.012),'steel',.004);box((X1-.692,y,z+h/2-.022),(.012,.540,.010),'anod',.002)
    for k in range(4): lathe((X1-.30,1.50+k*.11,.958),[(0,0),(.036,0),(.038,.006),(.038,.15),(.030,.17),(.014,.19),(.014,.20)],['white','amber','blk','red'][k],seg=20);cyl((X1-.30,1.50+k*.11,1.172),.016,.028,'blk',seg=12)
    # 抛光机两台
    for y,c in((2.35,'yellow'),(2.86,'red')):
        x=X1-.38;z=1.02;lathe((x,y,z),[(0,-.17),(.030,-.165),(.036,-.12),(.036,.06),(.044,.09),(.044,.15),(.034,.165),(0,.165)],c,'Y',22);cyl((x,y+.150,z-.030),.030,.05,'steel','Z',18,.004);cyl((x,y+.150,z-.058),.078,.014,'blk','Z',30,.004);cyl((x,y+.150,z-.052),.074,.004,'orange','Z',30);tube([(x+.03,y+.10,z+.03),(x+.06,y+.10,z+.09),(x-.06,y+.10,z+.09),(x-.03,y+.10,z+.03)],.010,'blk',8);tube([(x,y-.17,z),(x+.02,y-.24,z-.01),(x+.10,y-.30,z-.055),(x+.22,y-.26,z-.058)],.006,'blk',8)
    box((X1-.030,2.6,1.80),(.020,2.52,1.16),'dark',.004);[box((X1-.034,2.6+q*1.26,1.80),(.030,.018,1.18),'anod',.003) for q in(-1,1)];[box((X1-.034,2.6,1.80+q*.585),(.030,2.54,.018),'anod',.003) for q in(-1,1)]
    for k in range(9):  # 一排扳手
        y=1.48+k*.105;L=.17+.022*k;z=2.02;box((X1-.048,y,z-L/2),(.007,.014+.0012*k,L),'steel',.003);cyl((X1-.048,y,z),.015+.0014*k,.009,'steel','X',18,.002);cyl((X1-.048,y,z-L),.017+.0014*k,.009,'steel','X',6,.002)
    for k in range(6):  # 起子、钳子
        y=1.52+k*.13;cyl((X1-.055,y,1.52),.012,.095,['red','yellow','blk'][k%3],'Z',12,.004);cyl((X1-.055,y,1.42),.0032,.11,'steel','Z',8)
    for r in range(3):
        for k in range(7): y=2.55+k*.180;z=2.18-r*.250;cyl((X1-.060,y,z),.078-.012*(r==2),.030,['orange','cwhite','cblue','grey','blk','orange','cblue'][(k+r*3)%7],'X',32,.007);cyl((X1-.078,y,z),.020,.004,'pit','X',16)
    for y,c in((-1.10,'red'),(-2.05,'blk')):
        cyl((X1-.055,y,1.95),.10,.07,'anod','X',24,.006)
        for q in(-.20,-.36): lathe((X1+q,y,1.95),[(.150,-.004),(.268,-.004),(.272,0),(.268,.004),(.150,.004)],'anod','X',48);[box((X1+q,y+math.cos(a)*.13,1.95+math.sin(a)*.13),(.007,.020,.24),'steel',.002,rot=('X',a+math.pi/2)) for a in(0,2.094,4.189)]
        cyl((X1-.28,y,1.95),.120,.16,'anod','X',32)
        for j in range(3):
            for k in range(7): ring((X1-.216-k*.0205,y,1.95),.132+.021*j+.0105*(k%2),.0105,c,'X',44,7)
        tube([(X1-.29,y+.18,1.93),(X1-.29,y+.205,1.70),(X1-.28,y+.20,1.42),(X1-.26,y+.17,1.30)],.0105,c,8);cyl((X1-.255,y+.163,1.25),.014,.11,'steel','Z',12,.003);cyl((X1-.40,y+.05,2.06),.010,.07,'blk','X',10,.003)
    # 毛巾架
    for z in(1.44,1.80,2.16): box((X1-.20,5.62,z),(.34,.92,.022),'blk',.004);box((X1-.045,5.62,z-.03),(.02,.92,.05),'anod',.002)
    for zi,z in enumerate((1.451,1.811,2.171)):
        for k in range(3):
            c=['cblue','grey','orange','cwhite','grey','cblue','cwhite','orange','grey'][zi*3+k];n=5-(k+zi)%2
            for j in range(n): box((X1-.20+rng.uniform(-.006,.006),5.32+k*.30+rng.uniform(-.006,.006),z+.021+j*.041),(.275,.255,.040),c,.0165,rng.uniform(-.03,.03),3)
    # ---- 左墙(-X)：高压机、水桶、轮胎架
    x=X0+.42;y=-1.6;box((x,y,.60),(.56,.74,.70),'yellow',.045,seg=4);box((x,y,.985),(.48,.62,.09),'blk',.030,seg=3);box((x,y,.20),(.60,.78,.10),'blk',.02,seg=3);box((x+.286,y,.60),(.010,.56,.46),'blk',.006)
    for k in range(9): box((x+.294,y,.42+k*.045),(.010,.50,.014),'anod',.003)
    lathe((x+.288,y+.20,.90),[(0,.026),(.040,.026),(.046,.020),(.046,0)],'steel','X',28);lathe((x+.288,y+.20,.90),[(0,.0275),(.036,.0275)],'label','X',28);cyl((x+.30,y-.18,.90),.026,.04,'red','X',20,.005);cyl((x+.30,y-.02,.90),.016,.03,'blk','X',16,.004)
    for q in(-.34,.34): cyl((x+.18,y+q,.115),.115,.055,'rubber','Y',36,.012);cyl((x+.18,y+q,.115),.060,.060,'steel','Y',24,.004);cyl((x-.20,y+q*.9,.06),.060,.035,'rubber','Y',24,.008)
    tube([(x-.22,y-.30,.95),(x-.26,y-.30,1.16),(x-.24,y-.26,1.22),(x-.24,y+.26,1.22),(x-.26,y+.30,1.16),(x-.22,y+.30,.95)],.014,'steel',12)
    for j in range(4): ring((x+.02,y+.02,1.045+j*.022),.17-.004*j,.0115,'blk','Z',44,8)
    for y,c in((-3.00,'red'),(-3.46,'blk'),(-3.92,'white')):
        cx=X0+.46;lathe((cx,y,.075),[(0,0),(.138,0),(.146,.010),(.170,.330),(.180,.332),(.180,.350),(.171,.352),(.168,.340),(.144,.020),(0,.018)],c,seg=36);lathe((cx,y,.075),[(0,.262),(.163,.262)],'blk' if c!='blk' else 'grey',seg=36);tube([(cx,y+.181,.395),(cx+.045,y+.17,.30),(cx+.10,y+.10,.235),(cx+.128,y,.215),(cx+.10,y-.10,.235),(cx+.045,y-.17,.30),(cx,y-.181,.395)],.0045,'steel',8);lathe((cx,y,.02),[(.10,.035),(.165,.035),(.168,.045),(.165,.055),(.10,.055)],'blk',seg=36)
        for k in range(4): a=k*math.pi/2+.6;cyl((cx+math.cos(a)*.135,y+math.sin(a)*.135,.022),.021,.018,'rubber','X',14,.004)
    # 轮胎架：立柱、横杆、六只轮子
    for yy in(1.72,2.80,3.88):
        for q in(.10,.52): box((X0+q,yy,1.00),(.030,.030,1.98),'anod',.004)
        for z in(.22,1.10,1.97): box((X0+.31,yy,z),(.42,.026,.026),'anod',.003)
    for z in(.30,1.18):
        for q in(.155,.465): tube([(X0+q,1.66,z),(X0+q,3.94,z)],.017,'steel',14)
    for j in range(2):
        for k in range(3): tyre((X0+.31,2.05+k*.755,.30+j*.88+.297),1,(k+j)%3!=1,rng.uniform(0,1.2))
    # 顶层码着纸箱和收纳盒
    for yy,w,h,c in((2.02,.44,.26,'grey'),(2.55,.50,.30,'dark'),(3.12,.40,.22,'grey'),(3.60,.36,.28,'dark')): box((X0+.31,yy,1.985+h/2),(.36,w,h),c,.012,seg=3);box((X0+.492,yy,1.985+h*.55),(.003,w*.42,h*.30),'label',0)
    # ---- 两侧吊装长灯：给车身肩线拉出一道通长的高光
    for s in(-1,1):
        x=s*3.62;box((x,cy-.1,3.285),(.074,D-1.0,.060),'anod',.004);quad((x,cy-.1,3.2535),(.056,D-1.02),'line',(0,0,-1))
        for y in np.arange(Y0+.9,Y1-.4,1.9): cyl((x,float(y),3.43),.0035,.24,'steel',seg=8);cyl((x,float(y),3.542),.026,.012,'anod',seg=16)
    # ---- 蜂巢灯
    bm=bmesh.new();z=HEX['z'];w=HEX['w']
    for a,b in hexsegs():
        a=Vector(a);b=Vector(b);d=(b-a).normalized();n=Vector((-d.y,d.x))*w;a=a+d*.03;b=b-d*.03;bm.faces.new([bm.verts.new((p.x,p.y,z)) for p in(a+n,a-n,b-n,b+n)])
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z>0: f.normal_flip()
    me=bpy.data.meshes.new('lamps');bm.to_mesh(me);bm.free();m=bpy.data.materials.new('room_lamp');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(0,0,0,1);b.inputs['Emission Color'].default_value=(1,.985,.96,1);b.inputs['Emission Strength'].default_value=46;me.materials.append(m);lamp=bpy.data.objects.new('lamps',me);bpy.context.scene.collection.objects.link(lamp)
    K=len(OBJ);J=set()
    bm=bmesh.new()
    for a,b in hexsegs():
        a=Vector(a);b=Vector(b);d=(b-a).normalized();n=Vector((-d.y,d.x))*(w+.007);V=[bm.verts.new((p.x,p.y,zz)) for zz in(z+.003,z+.045) for p in(a+n,a-n,b-n,b+n)];J|={tuple(round(q,3) for q in a),tuple(round(q,3) for q in b)}
        for f in((0,1,2,3),(0,4,5,1),(2,6,7,3),(4,7,6,5)): bm.faces.new([V[k] for k in f])
    add(bm,'blk')
    for p in J: cyl((p[0],p[1],z+.020),.044,.056,'blk','Z',6,.004)
    bl=OBJ[K:];del OBJ[K:]
    # 地面
    bm=bmesh.new();bm.faces.new([bm.verts.new(p) for p in((X0,Y0,0),(X1,Y0,0),(X1,Y1,0),(X0,Y1,0))]);me=bpy.data.meshes.new('floor');bm.to_mesh(me);bm.free();m=bpy.data.materials.new('room_floor');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.046,.047,.051,1);b.inputs['Roughness'].default_value=.075;me.materials.append(m);fl=bpy.data.objects.new('floor',me);bpy.context.scene.collection.objects.link(fl)
    uv=me.uv_layers.new(name='uv1')
    for k,lp in enumerate(me.loops): v=me.vertices[lp.vertex_index].co;uv.data[k].uv=((v.x-X0)/W,(v.y-Y0)/D)
    def join(L,name):
        bpy.ops.object.select_all(action='DESELECT')
        for o in L: o.select_set(True)
        bpy.context.view_layer.objects.active=L[0];bpy.ops.object.join();L[0].name=name;L[0].data.name=name;return L[0]
    return join(OBJ[:],'room'),lamp,join(bl,'lampbox'),fl
def cull(o):
    """删掉贴墙的、埋在里头的面，光照图留给看得见的地方"""
    from mathutils.bvhtree import BVHTree
    bm=bmesh.new();bm.from_mesh(o.data);bv=BVHTree.FromBMesh(bm);D=[];bm.faces.ensure_lookup_table()
    for k in range(32): z=1-2*(k+.5)/32;q=math.sqrt(1-z*z);D.append(Vector((q*math.cos(k*2.39996),q*math.sin(k*2.39996),z)))
    def hid(f):
        c=f.calc_center_median();n=f.normal
        if not(X0-.002<c.x<X1+.002 and Y0-.002<c.y<Y1+.002 and .0005<c.z<H+.002): return True
        if f.calc_area()>1.5: return False
        P=[c]+[c.lerp(v.co,.8) for v in f.verts[:4]]
        for p in P:
            for d in D:
                if d.dot(n)>.06:
                    h=bv.ray_cast(p+n*.0015,d,6)
                    if h[0] is None or h[3]>.10: return False
        return True
    L=[f for f in bm.faces if hid(f)];n=len(L);bmesh.ops.delete(bm,geom=L,context='FACES');bm.to_mesh(o.data);bm.free();print('LOG cull',n)
if __name__=='__main__':
    out=sys.argv[sys.argv.index('--')+1];bpy.ops.wm.read_factory_settings(use_empty=True);r,l,b,f=build();n=lambda o:sum(len(p.vertices)-2 for p in o.data.polygons);print('LOG tris',n(r),n(b));cull(r);print('LOG tris',n(r));bpy.context.scene.world=bpy.data.worlds.new('w');bpy.ops.wm.save_as_mainfile(filepath=out)
