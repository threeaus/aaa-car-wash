"""滚边/分缝的精确曲线：在两个软包 SDF 的交线上做预测-校正追踪，输出 seams.json；并重算菱格坐标。
python seams.py <sdf_dir>   —— 细于体素的线条不走 marching cubes，由 int_scene 生成管状几何"""
import numpy as np,json,sys,os
import int_sdf as I
D=sys.argv[1]
def parts(fn,p): return np.array([float(np.asarray(d).reshape(-1)[0]) for d,_ in fn([np.array([v]) for v in p])])
def trace(fn,a,b,p0,stop,ds=.012,n=140):
    """a,b: 部件序号；双向追踪直到 stop 或被别的部件埋住"""
    f=lambda p:parts(fn,p);e=1e-4
    def J(p): return np.array([(f(p+e*np.eye(3)[k])[[a,b]]-f(p-e*np.eye(3)[k])[[a,b]])/(2*e) for k in range(3)]).T
    def fix(p):
        for _ in range(12):
            r=f(p)[[a,b]]
            if np.abs(r).max()<2e-5: break
            s=np.linalg.pinv(J(p),rcond=.02)@r;s*=min(1,.02/max(np.linalg.norm(s),1e-9));p=p-s
        return p,np.abs(f(p)[[a,b]]).max()
    loop=False;skip={a,b};p0,e0=fix(np.array(p0,float));out=[]
    if e0>1e-3: return None
    for sg in(1,-1):
        if loop: out.append([]);break
        p=p0;last=None;L=[]
        for _ in range(n):
            j=J(p);t=np.cross(j[0],j[1]);l=np.linalg.norm(t)
            if l<.05: break
            t=t/l*(sg if last is None else 1)
            if last is not None and t@last<0: t=-t
            q,er=fix(p+t*ds)
            if er>1e-3 or np.linalg.norm(q-p)<ds*.3 or np.linalg.norm(q-p)>ds*2: break
            v=(q-p)/np.linalg.norm(q-p)
            if last is not None and v@last<.3: break
            d=f(q);bur=min([d[k] for k in range(len(d)) if k not in skip and K[k]!=6] or [1])
            L.append(q);p=q;last=v
            if len(L)>6 and np.linalg.norm(q-p0)<ds*.9: loop=True;break
            if stop(q) or bur<-.004: break
        out.append(L)
    return np.array(out[1][::-1]+[p0]+out[0])
R={}
def put(obj,C,r,mat):
    if C is None or len(C)<3: print('miss',obj,mat);return
    R.setdefault(obj,[]).append({'p':np.round(C,5).tolist(),'r':r,'m':mat});print(obj,len(C),np.round(C[0],2),np.round(C[-1],2))
def seat(n,cx,rear,dy):
    global K
    fn=lambda p:I.seat(p,cx,rear,dy=dy);K=[m for _,m in fn([np.array([0.]),np.array([0.]),np.array([0.])])]
    iw,L2,cy,bx=(.165,.235,-.15,.226) if not rear else (.175,.24,.80,.232)
    # 部件序：0 ins 1 roll；每侧 bol,pipe,pipe；pipe(ins,roll)；底座；bi,yoke,pipe；每侧 bb,pipe,pipe
    bol={-1:2,1:5};bi,yo=10,11;bb={-1:13,1:16};ang=np.radians(17 if not rear else 21);o=(cx,(.115+dy) if not rear else 1.045,.505);s_,c_=np.sin(ang),np.cos(ang)
    W=lambda x,h,n:(o[0]+x,o[1]+h*s_-n*c_,o[2]+h*c_+n*s_)
    qn=lambda p:-(p[1]-o[1])*c_+(p[2]-o[2])*s_
    lowz=lambda p:p[2]<.507
    for s in(-1,1):
        put(n,trace(fn,0,bol[s],(cx+s*iw*.98,cy+dy,.540),lowz),.0046,'piping')
        put(n,trace(fn,1,bol[s],(cx+s*iw*.98,cy+dy-L2-.03,.545),lambda p:p[2]<.476),.0046,'piping')
        put(n,trace(fn,bi,bb[s],W(s*(iw-.01),.29,.045),lambda p:qn(p)<.0),.0046,'piping')
    put(n,trace(fn,0,1,(cx,cy+dy-L2+.004,.55),lowz),.0046,'piping')
    put(n,trace(fn,bi,yo,W(0,.29+(.255 if not rear else .245),.045),lambda p:qn(p)<.0),.0046,'piping')
seat('seatFL',.435,False,-.03);seat('seatFR',-.435,False,-.03);seat('seatRL',.375,True,0);seat('seatRR',-.375,True,0)
fn=I.console;K=[m for _,m in fn([np.array([0.]),np.array([0.]),np.array([0.])])]
put('console',trace(fn,0,2,(0,-.47,.665),lambda p:p[1]<-.625),.0046,'piping')
put('console',[(0,y,.6965-max(0,abs(y-.055)-.135)**1.6*3) for y in np.linspace(-.105,.215,24)],.0046,'piping')
# 手套箱缝：圆角矩形投影到下部软包表面
fn=I.dash;K=[m for _,m in fn([np.array([0.]),np.array([0.]),np.array([0.])])];lo=[k for k,m in enumerate(K) if m==0][1]
def rr(cx,cz,hx,hz,r,n=9):
    P=[]
    for (sx,sz,a0) in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for k in range(n): a=np.radians(a0+90*k/(n-1));P.append((cx+sx*(hx-r)+r*np.cos(a),cz+sz*(hz-r)+r*np.sin(a)))
    Q=[]
    for k in range(len(P)):
        a=np.array(P[k]);b=np.array(P[(k+1)%len(P)]);m=max(1,int(np.linalg.norm(b-a)/.02));Q+=[a+(b-a)*j/m for j in range(m)]
    return Q
C=[]
for x,z in rr(-.42,.785,.225,.052,.018):
    ys=np.linspace(-.60,-.75,301);d=np.asarray(fn([np.full(301,x),ys,np.full(301,z)])[lo][0]);k=np.argmax(d<0);C.append((x,ys[k]-.0004,z))
R['dash']=[{'p':np.round(C,5).tolist(),'r':.0021,'m':'piano','c':1}]
json.dump(R,open(D+'/seams.json','w'))
for f in os.listdir(D):
    if f.endswith('.V'):
        n=f[:-2];I.quilt(n,np.fromfile(f'{D}/{f}','f4').reshape(-1,3)).astype('f4').tofile(f'{D}/{n}.Q')
