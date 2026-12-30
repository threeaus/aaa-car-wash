"""门/箱盖开合扫掠：-- <轿车目录> <int.blend>，列出各角度与固定件的相交三角形数及位置"""
import bpy,sys,json,math
from collections import Counter
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
D,IB=sys.argv[sys.argv.index('--')+1:][:2];H=json.load(open(D+'/meta.json'))['hinge'];bpy.ops.wm.open_mainfile(filepath=IB)
with bpy.data.libraries.load(D+'/ext_sedan.blend') as (a,b): b.objects=a.objects
O=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('int__')]+[o for o in b.objects if o and o.type=='MESH']
def tree(f):
    V=[];F=[];S=[]
    for o in O:
        if f(o.name): k=len(V);V+=[v.co.copy() for v in o.data.vertices];F+=[tuple(k+i for i in p.vertices) for p in o.data.polygons];S+=[(o.name,p.material_index) for p in o.data.polygons]
    return V,F,S
for g,own in(('doorFL',lambda n:n=='int__doorFL'),('trunk',lambda n:n=='int__trunk'),('trunk',lambda n:n.startswith('trunk__'))):
    V,F,S=tree(own);V2,F2,S2=tree(lambda n:not(n=='int__'+g or n.startswith(g+'__')));T2=BVHTree.FromPolygons(V2,F2);h=H[g];o=Vector(h['o'])
    for a in range(0,int(abs(h['deg']))+1,5):
        M=Matrix.Translation(o)@Matrix.Rotation(math.radians(math.copysign(a,h['deg'])),4,Vector(h['axis']))@Matrix.Translation(-o);W=[M@v for v in V];q=BVHTree.FromPolygons(W,F).overlap(T2)
        if q: c=Counter((S[i][0],S2[j][0]) for i,j in q);P=[W[F[i][0]] for i,_ in q];print('LOG',g,a,dict((str(k),v) for k,v in c.most_common(3)),[round(min(p[k] for p in P),2) for k in range(3)],[round(max(p[k] for p in P),2) for k in range(3)])
        else: print('LOG',g,a,'无')
