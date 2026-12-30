# build_sedan.py 的后半段（同一命名空间执行）：立标、朝向、减面、剔除、图集、检查、导出
# ---------- 机盖前端的方形镀铬座上放自有抽象立标：一片后掠的水滴薄翼
V=[];nz_=16;sg=14;base=Vector((0,-2.525,.9035))
R=[]
for i in range(nz_):
    a=i/(nz_-1);zz=.066*a;ln=.026*(1-a)**.62*(1+.25*math.sin(a*2.6))+.0012;wd=.0048*(1-a)**.8+.0007;yc=.030*a**1.45
    R.append([tuple(base+Vector((wd*math.copysign(abs(math.sin(q))**1.15,math.sin(q)),yc+ln*(math.cos(q)*(1 if math.cos(q)<0 else 1.25)),zz))) for q in [2*math.pi*k/sg for k in range(sg)]])
V,F=loft(R,True,True,True);add('mascot','body','chrome',V,F,60)
lathe('mascotb','body','chrome',[(.0001,-.006),(.017,-.006),(.0185,-.001),(.0165,.0025),(.0001,.0045)],Matrix.Translation(base)@Matrix.Diagonal((.62,1.5,1,1)),28)
# ---------- 下格栅/排气口/车头后方的遮光黑板，低机位不看穿
rbox('nose1','body','matte',(0,-2.36,.52),(.47,.004,.36),.002,seg=1);rbox('nose2','body','matte',(0,-2.30,.42),(.80,.004,.17),.002,seg=1)
for sx in(-1,1): rbox('exh','body','matte',(sx*.510,2.545,.300),(.095,.004,.024),.002,seg=1)
# ---------- 可见性射线
random.seed(1);dirs=[]
for k in range(36):
    z=1-2*(k+.5)/36;r=math.sqrt(1-z*z);a=k*2.39996;dirs.append(Vector((r*math.cos(a),r*math.sin(a),z)))
TR={g:Matrix.Translation(h['o'])@Matrix.Rotation(math.radians(h['deg']),4,Vector(h['axis']))@Matrix.Translation(-Vector(h['o'])) for g,h in HINGE.items()}
def soup(open_):
    verts=[];polys=[]
    for o in objs:
        if o['cls'] in('glass','lens','lensred','lampglass'): continue
        M=TR.get(o['part']) if open_ else None;b=len(verts);verts+=[tuple(M@v.co if M else v.co) for v in o.data.vertices];polys+=[tuple(b+k for k in p.vertices) for p in o.data.polygons]
    n=len(verts);verts.extend([(-9,-9,0),(9,-9,0),(9,9,0),(-9,9,0)]);polys.append((n,n+1,n+2,n+3));return BVHTree.FromPolygons(verts,polys)
bv=[soup(False),soup(True)]
def exposure(o,p,s,st):
    M=TR.get(o['part']) if st else None;c=M@p.center if M else p.center;N=(M.to_3x3()@p.normal if M else p.normal)*s;h=0
    for d in dirs:
        if d.dot(N)>.05 and bv[st].ray_cast(c+N*.0025,d,6)[0] is None: h+=1
    return h/18
# ---------- 减面：灯腔、格栅等高密小件（保留大曲面原样）
def dec(o,ratio,sharp=35,keep=False):
    src=o.copy();src.data=o.data.copy();bpy.context.scene.collection.objects.link(src)
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);bm.to_mesh(o.data);bm.free();m=o.modifiers.new('d','DECIMATE');m.ratio=ratio;dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(o.evaluated_get(dg));o.modifiers.clear();o.data=me
    me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool));me.set_sharp_from_angle(angle=math.radians(sharp))
    # 法线从原始高模按最近面插值取回，减面后高光不变形
    if keep:
        o.data.calc_loop_triangles();sm_=src.data;t=BVHTree.FromPolygons([tuple(v.co) for v in sm_.vertices],[tuple(p.vertices) for p in sm_.polygons]);cn=np.zeros(len(sm_.loops)*3,np.float32);sm_.corner_normals.foreach_get('vector',cn);cn=cn.reshape(-1,3);N=[]
        for p in o.data.polygons:
            for li in p.loop_indices:
                v=o.data.vertices[o.data.loops[li].vertex_index].co;q=v*.985+p.center*.015;h=t.find_nearest(q,.02);b=None
                if h[0]:
                    f=sm_.polygons[h[2]]
                    if f.normal.dot(p.normal)>.6:
                        w=[1/max((sm_.vertices[sm_.loops[k].vertex_index].co-h[0]).length,1e-6) for k in f.loop_indices];b=Vector(np.array([cn[k]*ww for k,ww in zip(f.loop_indices,w)]).sum(0)).normalized()
                N.append(b or p.normal)
        o.data.normals_split_custom_set(N)
    bpy.data.objects.remove(src)
for i,r in {12:.72,110:.55,34:.60,101:.62,103:.62,116:.6,11:.6,81:.5,99:.55,16:.5,35:.5,0:.8,26:.5,108:.7,22:.55,87:.75,69:.65,42:.75,54:.65,1:.7,105:.85,37:.6,39:.6,52:.6,64:.6,82:.6,100:.5,102:.5}.items(): dec(ID[i],r,38,True)
for i,r in {19:.22,24:.35,27:.42,107:.5,111:.4,119:.42,30:.5,118:.6,6:.45,8:.6,18:.6,106:.6,2:.5,4:.5,3:.7,40:.75,112:.6,66:.6,84:.75,113:.5,31:.6,20:.7}.items(): dec(ID[i],r)
bm=bmesh.new();bm.from_mesh(ID[17].data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);bmesh.ops.dissolve_limit(bm,angle_limit=math.radians(1.6),verts=bm.verts,edges=bm.edges);bmesh.ops.triangulate(bm,faces=bm.faces);bm.to_mesh(ID[17].data);bm.free();me=ID[17].data;me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool));me.set_sharp_from_angle(angle=math.radians(35));log('tub/belly',len(me.polygons))
# ---------- 可见性剔除（开/关两种姿态都算；玻璃不挡）
tot=hid=0;SP_=defaultdict(int)
for o in objs:
    me=o.data;at=me.attributes.new('vis','FLOAT','FACE');gl=o['cls'] in('glass','lens','lensred','lampglass');vis=[]
    for p in me.polygons:
        h=exposure(o,p,1,0)+(exposure(o,p,-1,0) if gl else 0)
        if h<.3 or o['part']!='body': h=max(h,exposure(o,p,1,1))
        vis.append(h)
    at.data.foreach_set('value',vis)
    if not gl and o['src']!=17 and 'new' not in o:
        bm=bmesh.new();bm.from_mesh(me);lay=bm.faces.layers.float['vis'];keep=set(f for f in bm.faces if f[lay]>0)
        for _ in range(2): keep|={g for f in list(keep) for e in f.edges for g in e.link_faces}
        dl=[f for f in bm.faces if f not in keep];hid+=sum(len(f.verts)-2 for f in dl);bmesh.ops.delete(bm,geom=dl,context='FACES');bm.to_mesh(me);bm.free()
    k=sum(len(p.vertices)-2 for p in me.polygons);tot+=k;SP_[o['part']+'__'+o['cls']]+=k
log('kept',tot,'removed',hid);print('LOG',dict(SP_))
groups=defaultdict(list)
for o in objs:
    if len(o.data.polygons): groups[(o['part'],o['cls'])].append(o)
    else: bpy.data.objects.remove(o)
res=[]
for (p,c),Ls in groups.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in Ls:
        n=np.zeros(len(o.data.loops)*3,np.float32);o.data.corner_normals.foreach_get('vector',n);o.data.normals_split_custom_set(n.reshape(-1,3).tolist())
        while len(o.data.uv_layers)>1: o.data.uv_layers.remove(o.data.uv_layers[-1])
        o.data.uv_layers[0].name='uv0';o.select_set(True);o.data.materials.clear();o.data.materials.append(mat(c))
    bpy.context.view_layer.objects.active=Ls[0]
    if len(Ls)>1: bpy.ops.object.join()
    o=Ls[0];o.name=f'{p}__{c}';o.data.name=o.name;me=o.data;me.uv_layers.new(name='uv1');me.uv_layers.active=me.uv_layers['uv1'];res.append(o)
for c,m in mats.items(): m.name=c
for m in list(bpy.data.materials):
    if m.users==0: bpy.data.materials.remove(m)
for c,m in mats.items():
    try: m.name=c
    except ReferenceError: pass
CLEAN={'lampglass','lampred','lampin','drl'};wash=[o for o in res if o['cls'] not in CLEAN]
bpy.ops.object.select_all(action='DESELECT')
for o in wash: o.select_set(True)
bpy.context.view_layer.objects.active=wash[0];bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(70),island_margin=0,area_weight=.6,correct_aspect=False,scale_to_bounds=False);bpy.ops.uv.average_islands_scale()
nis=0
for o in wash:
    bm=bmesh.from_edit_mesh(o.data);uv=bm.loops.layers.uv['uv1'];lay=bm.faces.layers.float['vis'];seen=set()
    for f0 in bm.faces:
        if f0 in seen: continue
        st=[f0];seen.add(f0);isl=[]
        while st:
            f=st.pop();isl.append(f)
            for l in f.loops:
                l2=l.link_loop_radial_next
                if l2 is l or l2.face in seen: continue
                if (l[uv].uv-l2.link_loop_next[uv].uv).length<1e-6 and (l.link_loop_next[uv].uv-l2[uv].uv).length<1e-6: seen.add(l2.face);st.append(l2.face)
        nis+=1;A=sum(f.calc_area() for f in isl);Vv=sum(f.calc_area()*f[lay] for f in isl)/max(A,1e-9);s=.22 if Vv<.03 else .5 if Vv<.12 else 1.
        if o['cls']=='matte': s=min(s,.40)
        if A<.0004: s*=.7
        if s<1:
            c=sum((l[uv].uv for f in isl for l in f.loops),Vector((0,0)))/sum(len(f.loops) for f in isl)
            for f in isl:
                for l in f.loops: l[uv].uv=c+(l[uv].uv-c)*s
    bmesh.update_edit_mesh(o.data)
log('islands',nis);bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM',rotate=True,margin_method='FRACTION',margin=.0016,shape_method='CONCAVE');bpy.ops.object.mode_set(mode='OBJECT')
a2=a3=0
for o in wash:
    uvl=o.data.uv_layers['uv1'].data
    for p in o.data.polygons: u=[uvl[k].uv for k in p.loop_indices];a2+=abs(sum(u[i-1].x*u[i].y-u[i].x*u[i-1].y for i in range(len(u))))/2;a3+=p.area
log('uv fill',round(a2,3),'area',round(a3,2))
for o in res:
    o.data.attributes.remove(o.data.attributes['vis'])
    for k in list(o.keys()): del o[k]
# ---------- 检查：箱盖/车门转动过程不穿车身；轮胎与车身
def bvh_of(f,M=None,shr=0):
    V=[];P=[]
    for o in res:
        if not f(o): continue
        b=len(V);V+=[tuple(M@v.co if M else v.co) for v in o.data.vertices];P+=[tuple(b+k for k in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(V,P),V,P
chk={}
for g,h in HINGE.items():
    B,BV,BP=bvh_of(lambda o:not o.name.startswith(g+'__'));w=[]
    for a in range(0,int(abs(h['deg']))+1,4):
        M=Matrix.Translation(h['o'])@Matrix.Rotation(math.radians(math.copysign(a,h['deg'])),4,Vector(h['axis']))@Matrix.Translation(-Vector(h['o']));Q,QV,QP=bvh_of(lambda o:o.name.startswith(g+'__'),M);ov=Q.overlap(B)
        pts=[tuple(round(sum(QV[k][j] for k in QP[i])/len(QP[i]),2) for j in range(3)) for i,_ in ov];w.append((a,len(ov),sorted(set(pts))[:6] if a else ''))
    chk[g]=w;log('sweep',g,w)
B,_,_=bvh_of(lambda o:True);md={}
for n,c in WH:
    m=9
    for i in range(72):
        a=2*math.pi*i/72
        for rr,x in((.372,-.105),(.372,0),(.372,.105),(.355,.128),(.355,-.128)):
            p=Vector((c[0]+x,c[1]+rr*math.sin(a),c[2]+rr*math.cos(a)))
            if p.z<.02: continue
            h=B.find_nearest(p)
            if h[3]<m: m=h[3];at_=tuple(round(q,3) for q in h[0])
    md[n]=round(m*1000,1);print('LOG  ',n,md[n],at_)
log('tyre clearance mm',md)
tris={o.name:sum(len(p.vertices)-2 for p in o.data.polygons) for o in res};log('TOTAL',sum(tris.values()),tris)
json.dump(dict(wheels=[dict(name=n,c=list(c),r=.372,w=.265) for n,c in WH],hinge=HINGE,
 cabin=dict(floor_z=.226,roof_in_z=1.43,x_in=.757,firewall_y=-1.03,rear_y=1.38,windshield=[[-1.0,1.05],[-.40,1.42]],belt_z=1.01,sill=dict(x=.846,z=.243),seat_front_y=-.05,seat_rear_y=.80),
 trunk_bay=dict(x=[-.585,.585],y=[1.53,2.47],z=[.376,.95]),dims=dict(l=5.40,w=1.95,h=1.52,wheelbase=3.285),
 checks=dict(trunk_sweep_overlaps=[x[:2] for x in chk['trunk']],door_sweep_overlaps=[x[:2] for x in chk['doorFL']],tyre_clearance_mm=md),tris=sum(tris.values()),
 notes=['源模型 Ghost (kurojishi) CC-BY，成品需署名','不含车轮；轮拱唇口与胎面最小间隙见 checks','门铰链与旧运行时一致：绕 +Z 转 -70°（glTF 里绕 +Y 转 -1.22 rad）','箱盖绕 +X 正转 70°（尾端上抬），鹅颈臂与销随 trunk 转，支座在 body','lampin/lampred/drl/lampglass 不在 uv1 图集内','机盖前端小立标与镀铬座为自有抽象造型；全车无字标/车标/车牌号']),open(OUT+'/meta.json','w'),ensure_ascii=False,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=OUT+'/ext_sedan.blend');log('saved')
