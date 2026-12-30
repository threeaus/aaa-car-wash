"""硬派方盒子越野车外观：解析曲面 -> 钣金分件（真实卷边/翻边/开缝）-> 剔除不可见面 -> 脏污图集 uv1 -> blend + meta.json
用法: Blender -b --factory-startup --python build_suv.py -- <输出目录> [--fast]
坐标: 米, Z 上, 车头 -Y, 驾驶侧 +X。所有曲面 F(uv)->xyz, 法线 = Pu x Pv 朝外。"""
import bpy,bmesh,sys,os,math,json,time,random
import numpy as np
from collections import defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
ARG=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
OUT=next((a for a in ARG if not a.startswith('--')),'/tmp/suv');FAST='--fast' in ARG;os.makedirs(OUT,exist_ok=True)
T0=time.time()
def log(*a): print('LOG',round(time.time()-T0,1),*a,flush=True)
A=np.array;PARTS=[]
def nz(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
RIGHT={'doorFL':'body','doorRL':'body'}

# ───────────── 几何核心 ─────────────
CORE={'srcline','emit','panel','ribbon','lathe','tube','slab','bar'}
def srcline():
    f=sys._getframe(1)
    while f.f_code.co_name in CORE: f=f.f_back
    return f'{f.f_code.co_name}:{f.f_lineno}'
def emit(g,m,V,F,N=None,UV=None,mir=False,ang=42,keep=False):
    """N/UV 为逐面角列表；N=None 时按面积加权并在 ang 度处断开"""
    V=np.asarray(V,float)
    F2=[];N2=[];U2=[];k=0
    if N is None: N=wnorm(V,F,ang)
    for f in F:
        q=[]
        for j,i in enumerate(f):
            if not any(np.abs(V[i]-V[f[p]]).max()<2e-7 for p in q): q.append(j)
        if len(q)>=3:
            F2.append(tuple(f[j] for j in q));N2+=[N[k+j] for j in q]
            if UV is not None: U2+=[UV[k+j] for j in q]
        k+=len(f)
    src=srcline();PARTS.append(dict(g=g,m=m,V=V,F=F2,N=np.array(N2),UV=np.array(U2) if UV is not None else None,keep=keep,src=src))
    if mir:
        s=A([-1,1,1]);F3=[];N3=[];U3=[];k=0
        for f in F2:
            n=len(f);F3.append(f[::-1]);N3+=[N2[k+n-1-j]*s for j in range(n)]
            if UV is not None: U3+=[U2[k+n-1-j]*A([-1,1]) for j in range(n)]
            k+=n
        PARTS.append(dict(g=RIGHT.get(g,g),m=m,V=V*s,F=F3,N=np.array(N3),UV=np.array(U3) if UV is not None else None,keep=keep,src=src+'R'))
def wnorm(V,F,ang):
    fn=[];
    for f in F:
        p=V[list(f)];n=np.zeros(3)
        for i in range(1,len(f)-1): n+=np.cross(p[i]-p[0],p[i+1]-p[0])
        fn.append(n)
    fn=np.array(fn).reshape(-1,3);un=nz(fn);inc=defaultdict(list)
    for i,f in enumerate(F):
        for v in f: inc[v].append(i)
    c=math.cos(math.radians(ang));o=[]
    for i,f in enumerate(F):
        for v in f:
            L=inc[v];w=un[L]@un[i]>c;o.append(fn[L][w].sum(0))
    return list(nz(np.array(o)))
def nrm(F,uv,sgn=1,h=2e-4):
    a=F(uv+[h,0])-F(uv-[h,0]);b=F(uv+[0,h])-F(uv-[0,h]);return nz(np.cross(a,b))*sgn
def fil(P,r=.02,da=15,closed=True):
    """折线倒圆角；点可写 (u,v) 或 (u,v,r)"""
    n=len(P);o=[]
    for i,p in enumerate(P):
        q=A(p[:2],float);R=p[2] if len(p)>2 else r
        if (not closed and i in(0,n-1)) or R<=0: o.append(q);continue
        a=nz(A(P[i-1][:2],float)-q);b=nz(A(P[(i+1)%n][:2],float)-q)
        th=math.acos(np.clip(a@b,-1,1))
        if th>math.pi-1e-3: o.append(q);continue
        d=min(R/math.tan(th/2),.49*min(np.linalg.norm(A(P[i-1][:2])-q),np.linalg.norm(A(P[(i+1)%n][:2])-q)));R=d*math.tan(th/2)
        c=q+nz(a+b)*(R/math.sin(th/2));s=q+a*d-c;tot=math.pi-th;k=max(1 if da>=60 else 2,int(math.ceil(math.degrees(tot)/da)))
        sg=1 if a[0]*b[1]-a[1]*b[0]<0 else -1
        for j in range(k+1):
            t=sg*tot*j/k;o.append(c+A([s[0]*math.cos(t)-s[1]*math.sin(t),s[0]*math.sin(t)+s[1]*math.cos(t)]))
    return np.array(o)
def circ(c,r,n=40,ry=None): t=np.arange(n)*2*math.pi/n;return np.stack([c[0]+r*np.cos(t),c[1]+(ry or r)*np.sin(t)],1)
def rrect(u0,u1,v0,v1,r=.01,da=None):
    da=da or(22.5 if r<.015 else 13);return fil([(u0,v0),(u1,v0),(u1,v1),(u0,v1)],r,da)
def area2(p): q=np.roll(p,-1,0);return .5*np.sum(p[:,0]*q[:,1]-q[:,0]*p[:,1])
def split(p,gu,gv,maxl,closed=True):
    o=[];n=len(p)
    for i in range(n if closed else n-1):
        a=p[i];b=p[(i+1)%n];ts=[0.]
        for g,k in((gu,0),(gv,1)):
            if len(g) and abs(b[k]-a[k])>1e-9:
                t=(np.asarray(g)-a[k])/(b[k]-a[k]);ts+=list(t[(t>.02)&(t<.98)])
        L=np.linalg.norm(b-a);ts=sorted(ts)+[1.];z=[0.]
        for t in ts[1:]:
            if (t-z[-1])*L<.0012 and t<1: continue
            k=int(math.ceil((t-z[-1])*L/maxl-1e-6));s=z[-1]
            z+=[s+(t-s)*(j+1)/max(k,1) for j in range(max(k,1))]
        o+=[a+(b-a)*t for t in z[:-1]]
    if not closed: o.append(p[-1])
    o=np.array(o);keep=np.linalg.norm(o-np.roll(o,1,0),axis=1)>1e-6;keep[0]=True;return o[keep]
def outn(p,closed=True):
    """行进方向右侧的斜接法线"""
    d=nz(np.roll(p,-1,0)-p)
    if not closed: d[-1]=d[-2]
    e=np.roll(d,1,0)
    if not closed: e[0]=d[0]
    a=np.stack([d[:,1],-d[:,0]],1);b=np.stack([e[:,1],-e[:,0]],1)
    return (a+b)/np.maximum(1+np.sum(a*b,1),.3)[:,None]
def offs(p,d): p=np.asarray(p);p=p if area2(p)>0 else p[::-1];return p+outn(p)*d
def inside(q,poly):
    x,y=q[:,0],q[:,1];r=np.zeros(len(q),bool);a=poly;b=np.roll(poly,-1,0)
    for (x0,y0),(x1,y1) in zip(a,b):
        if y0==y1: continue
        c=(y0>y)!=(y1>y);r^=c&(x<(x1-x0)*(y-y0)/(y1-y0)+x0)
    return r
def dseg(q,p):
    a=p;b=np.roll(p,-1,0);d=b-a;L=np.maximum((d*d).sum(1),1e-12);o=np.full(len(q),9.)
    for i in range(len(a)):
        t=np.clip(((q-a[i])@d[i])/L[i],0,1);o=np.minimum(o,np.linalg.norm(q-a[i]-t[:,None]*d[i],axis=1))
    return o
def panel(g,m,F,outer,holes=(),r=.003,seg=2,depth=.02,gu=(),gv=(),sgn=1,back=None,rf=None,skirt=None,hr=None,hd=None,mir=False,maxl=.12,fm=None,noflange=False,hskirt=None,keep=False,gap=.006,hnofl=False):
    """曲面 F 上的一块钣金。r 卷边半径, depth 翻边深度(含卷边), rf(uv)->逐点 r 系数, skirt(P,N,T,uv)->[(P,N)..] 自定义翻边, back 背面封底材质, fm 翻边材质"""
    gu=np.sort(np.asarray(gu,float));gv=np.sort(np.asarray(gv,float));loops=[]
    for i,p in enumerate([outer,*holes]):
        p=np.asarray(p,float)
        if (area2(p)>0)!=(i==0): p=p[::-1]
        loops.append(split(p,gu,gv,maxl))
    rings0=[];V=[];N=[];FF=[];UV=[];nv=0;VF=[];NF=[];FFl=[];nvf=0;ends=[];segE=[];q2=[]
    for li,p in enumerate(loops):
        no=outn(p);n=len(p);R=np.full(n,(r if li==0 or hr is None else hr));D=depth if li==0 or hd is None else hd
        if rf is not None and li==0: R=R*rf(p)
        nof=noflange if li==0 else hnofl;sk=skirt if li==0 else hskirt
        t3=F(p+no*3e-4)-F(p-no*3e-4);idx=[];base=nv
        sg=seg if R.max()>0 else 0
        for k in range(sg+1):
            a=math.pi/2*k/max(sg,1) if sg else math.pi/2
            q=p-no*(R*(1-math.sin(a)))[:,None];Nq=nrm(F,q,sgn)
            Tq=nz(t3-Nq*np.sum(t3*Nq,1)[:,None])
            V.append(F(q)-Nq*(R*(1-math.cos(a)))[:,None])
            ca=math.cos(a) if sg else 1.;sa=math.sin(a) if sg else 0.
            z=(R>1e-6)[:,None];N.append(np.where(z,nz(Nq*ca+Tq*sa),Nq));UV.append(p+no*(R*(a-1) if sg else 0*R)[:,None])
            if k==0: q2.append(q)
            idx.append(nv+np.arange(n));nv+=n
        for k in range(sg):
            for i in range(n):
                j=(i+1)%n;f=(idx[k+1][i],idx[k+1][j],idx[k][j],idx[k][i]);FF.append(f if sgn>0 else f[::-1])
        rings0.append(idx[0]);Pe,Ne=V[-1],Tq
        E=[(Pe,Ne)]
        if sk: E+=sk(Pe,Nq,Tq,p)
        elif not nof: E+=[(Pe-Nq*(D-R)[:,None],Tq)]
        ends.append(E[-1][0])
        if len(E)>1:
            # 翻边：浅的并入主图块，深的单独展开
            shallow=sk is None and D<=.027 and fm is None
            tgt=(V,N,FF) if shallow else (VF,NF,FFl);b0=nv if shallow else nvf
            for k,(pp,nn) in enumerate(E):
                tgt[0].append(pp);tgt[1].append(nn)
                if shallow: UV.append(p+no*(R*(math.pi/2-1)+(D-R)*k)[:,None])
            for k in range(len(E)-1):
                a=b0+k*n;b=a+n
                for i in range(n):
                    j=(i+1)%n;f=(b+i,b+j,a+j,a+i);tgt[2].append(f if sgn>0 else f[::-1])
            if shallow: nv+=n*len(E)
            else: nvf+=n*len(E)
    # 内部：规则四边网格（法线逐行插值无折线）+ 边带约束三角化
    q=np.concatenate(q2);nb=len(q);ed=[];c=0;quads=[]
    for l in q2: ed+=[(c+i,c+(i+1)%len(l)) for i in range(len(l))];c+=len(l)
    if len(gu) and len(gv):
        gu=np.unique(gu);gv=np.unique(gv);nu,nw=len(gu),len(gv)
        G=np.stack(np.meshgrid(gu,gv),-1).reshape(-1,2);w=inside(G,q2[0])
        for h in q2[1:]: w&=~inside(G,h)
        for l in q2: w[w]=dseg(G[w],l)>gap
        ix=np.full(len(G),-1);ix[w]=nb+np.arange(w.sum());q=np.concatenate([q,G[w]]);ix=ix.reshape(nw,nu)
        dn=np.concatenate([split(l,[],[],.008) for l in q2]);iu=np.searchsorted(gu,dn[:,0])-1;iv=np.searchsorted(gv,dn[:,1])-1;hit=set(zip(iv.tolist(),iu.tolist()));ec=defaultdict(int)
        for i in range(nw-1):
            for j in range(nu-1):
                f=(ix[i,j],ix[i,j+1],ix[i+1,j+1],ix[i+1,j])
                if min(f)>=0 and (i,j) not in hit:
                    quads.append((i,j,f))
                    for k in range(4): ec[tuple(sorted((int(f[k]),int(f[(k+1)%4]))))]+=1
        ed+=[e for e,n in ec.items() if n==1]
    cell={(i,j) for i,j,_ in quads}
    vo,_,fo,orv,_,_=delaunay_2d_cdt([Vector(x) for x in q],ed,[],0,1e-7)
    mp=[o[0] if o else None for o in orv]
    tri=np.array([[mp[i] for i in f] for f in fo if len(f)==3 and all(mp[i] is not None for i in f)])
    ce=q[tri].mean(1);w=inside(ce,q2[0])
    for h in q2[1:]: w&=~inside(ce,h)
    if cell:
        iu=np.searchsorted(gu,ce[:,0])-1;iv=np.searchsorted(gv,ce[:,1])-1;w&=np.array([(int(a),int(b)) not in cell for a,b in zip(iv,iu)])
    pt=q[tri];cr=(pt[:,1,0]-pt[:,0,0])*(pt[:,2,1]-pt[:,0,1])-(pt[:,1,1]-pt[:,0,1])*(pt[:,2,0]-pt[:,0,0]);w&=np.abs(cr)>1e-9
    tri=[tuple(t) if c>0 else tuple(t[::-1]) for t,c,k in zip(tri.tolist(),cr,w) if k]+[tuple(int(x) for x in f) for _,_,f in quads]
    if sgn<0: tri=[t[::-1] for t in tri]
    ni=len(q)-nb;im=np.concatenate([*rings0,nv+np.arange(ni)]).astype(int)
    if ni:
        qi=q[nb:];V.append(F(qi));N.append(nrm(F,qi,sgn));UV.append(qi)
    FF+= [tuple(im[i] for i in t) for t in tri]
    V=np.concatenate(V);N=np.concatenate(N);UV=np.concatenate(UV)
    emit(g,m,V,FF,[N[i] for f in FF for i in f],[UV[i] for f in FF for i in f],mir,keep=keep)
    if FFl:
        VF=np.concatenate(VF);NF=np.concatenate(NF);emit(g,fm or m,VF,FFl,[NF[i] for f in FFl for i in f],None,mir,keep=keep)
    if back:
        D=depth;vb=np.concatenate(ends+([F(q[nb:])-nrm(F,q[nb:],sgn)*D] if ni else []));nb2=-nrm(F,np.concatenate([*loops,q[nb:]]),sgn)
        fb=[t[::-1] for t in tri];emit(g,back,vb,fb,[nb2[i] for f in fb for i in f],None,mir,keep=keep)
def ribbon(g,m,F,path,prof,closed=False,caps=True,mir=False,ang=38,ends=None,chunk=1.5,maxl=.3,gu=(),gv=(),hdir=None,taper=None,keep=False):
    """沿曲面路径扫掠；prof=[(a 右侧偏移, h 法向高度)]，面朝 t x d。taper(i,s)->(ka,kh)"""
    p=split(np.asarray(path,float),gu,gv,maxl,closed);no=outn(p,closed);n=len(p);prof=np.asarray(prof,float);k=len(prof)
    L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(np.concatenate([p,p[:1]]) if closed else p,axis=0),axis=1))])
    S=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(prof,axis=0),axis=1))]);V=[]
    for j,(a,h) in enumerate(prof):
        ka=np.ones(n);kh=np.ones(n)
        if taper: ka,kh=taper(L[:n]/L[-1])
        q=p+no*(a*ka)[:,None];H=nrm(F,q) if hdir is None else np.tile(A(hdir,float),(n,1));V.append(F(q)+H*(h*kh)[:,None])
    V=np.stack(V,1).reshape(-1,3);f=[];uv=[]
    for i in range(n if closed else n-1):
        i2=(i+1)%n;c=int(L[i]/chunk)
        for j in range(k-1):
            f.append((i*k+j,i2*k+j,i2*k+j+1,i*k+j+1));o=c*50.
            uv+=[A([L[i],S[j]+o]),A([L[i+1],S[j]+o]),A([L[i+1],S[j+1]+o]),A([L[i],S[j+1]+o])]
    nf=len(f)
    if caps and not closed:
        a=[j for j in range(k)];b=[(n-1)*k+j for j in range(k)]
        f+=[tuple(a),tuple(b[::-1])];uv+=[A([prof[j][0]+9,prof[j][1]-70]) for j in range(k)]+[A([-prof[j][0]+19,prof[j][1]-70]) for j in range(k)[::-1]]
    emit(g,m,V,f,None,uv,mir,ang,keep)
def rprof(P,r=.003,da=30): return fil(P,r,da,closed=False)
def frame(o,u,v):
    """局部平面 -> 世界；法线 u x v"""
    o=A(o,float);u=nz(A(u,float));w=nz(np.cross(u,A(v,float)));v=np.cross(w,u)
    f=lambda uv,h=0:o+np.outer(uv[:,0],u)+np.outer(uv[:,1],v)+np.multiply.outer(np.broadcast_to(h,len(uv)),w)
    f.o,f.u,f.v,f.w=o,u,v,w;f.at=lambda h:frame(o+w*h,u,v);f.sh=lambda a,b,h=0:frame(o+u*a+v*b+w*h,u,v);f.p=lambda a,b,h=0:o+u*a+v*b+w*h
    return f
def onto(F,uv,flip=False):
    uv=A([uv],float);o=F(uv)[0];n=nrm(F,uv)[0];u=F(uv+[1e-3,0])[0]-F(uv-[1e-3,0])[0];return frame(o,u,np.cross(n,u))
def slab(g,m,f,outline,h,r=.002,seg=2,back=False,**k): panel(g,m,f.at(h),outline,r=r,seg=seg,depth=h,back=m if back else None,**k)
def bar(g,m,f,outline,h0,h1,r=.002,seg=2,mir=False):
    """两端都倒角的实心块"""
    c=(h0+h1)/2;panel(g,m,f.at(h1),outline,r=r,seg=seg,depth=h1-c,mir=mir)
    f2=frame(f.o+f.w*h0,f.v,f.u);q=np.asarray(outline)[:,::-1];panel(g,m,f2,q,r=r,seg=seg,depth=c-h0,mir=mir)
def lathe(g,m,f,prof,n=48,ang=38,mir=False,a0=0,a1=360,keep=False):
    """prof=[(r,h)]，外侧 = 行进方向右侧；f 局部系, h 沿法线"""
    n=max(6,int(round(n*.72)));full=abs(a1-a0)>=360;k=len(prof);nn=n if full else n+1;V=[]
    for i in range(nn):
        t=math.radians(a0+(a1-a0)*i/n)
        for r,h in prof: V.append(f.p(r*math.cos(t),r*math.sin(t),h))
    F=[]
    for i in range(n):
        i2=(i+1)%nn
        for j in range(k-1): F.append((i*k+j,i2*k+j,i2*k+j+1,i*k+j+1))
    if not full: F+=[tuple(range(k))[::1],tuple((nn-1)*k+j for j in range(k))[::-1]]
    emit(g,m,A(V),F,None,None,mir,ang,keep)
def tube(g,m,P,r,n=10,mir=False,sq=None,caps=True):
    """圆/矩形截面管；r 可为逐点"""
    P=A(P,float);R=np.broadcast_to(r,len(P));d=np.gradient(P,axis=0);d=nz(d);u=nz(np.cross(d[0],[0,0,1] if abs(d[0][2])<.9 else [0,1,0]));V=[]
    C=circ((0,0),1,n) if sq is None else rrect(-sq[0],sq[0],-sq[1],sq[1],min(sq)*.45,45);k=len(C)
    for i in range(len(P)):
        u=nz(u-d[i]*(u@d[i]));w=np.cross(d[i],u)
        for c in C: V.append(P[i]+(u*c[0]+w*c[1])*(R[i] if sq is None else 1))
    F=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for i in range(len(P)-1) for j in range(k)]
    if caps: F+=[tuple(range(k))[::-1],tuple((len(P)-1)*k+j for j in range(k))]
    emit(g,m,A(V),F,None,None,mir,40)
class Path:
    """直线+圆弧精确参数化路径（弧长）"""
    def __init__(s,P):
        s.S=[];n=len(P);cur=A(P[0][:2],float)
        for i in range(1,n):
            q=A(P[i][:2],float)
            if i<n-1 and len(P[i])>2:
                R=P[i][2];a=nz(A(P[i-1][:2],float)-q);b=nz(A(P[i+1][:2],float)-q);th=math.acos(np.clip(a@b,-1,1));d=R/math.tan(th/2)
                e=q+a*d;s._line(cur,e);c=q+nz(a+b)*(R/math.sin(th/2));v=e-c;sg=1 if a[0]*b[1]-a[1]*b[0]<0 else -1
                s.S.append(('A',c,R,math.atan2(v[1],v[0]),sg,R*(math.pi-th)));cur=q+b*d
            else: s._line(cur,q);cur=q
        s.L=np.concatenate([[0],np.cumsum([x[-1] for x in s.S])]);s.len=s.L[-1]
    def _line(s,a,b):
        l=np.linalg.norm(b-a)
        if l>1e-6: s.S.append(('L',a,(b-a)/l,None,None,l))
    def __call__(s,t):
        t=np.asarray(t,float);P=np.zeros((len(t),2));N=np.zeros((len(t),2))
        k=np.clip(np.searchsorted(s.L,t,side='right')-1,0,len(s.S)-1)
        for i,x in enumerate(s.S):
            w=k==i
            if not w.any(): continue
            d=t[w]-s.L[i]
            if x[0]=='L': P[w]=x[1]+np.outer(d,x[2]);N[w]=[x[2][1],-x[2][0]]
            else:
                an=x[3]+x[4]*d/x[2];e=np.stack([np.cos(an),np.sin(an)],1);P[w]=x[1]+e*x[2];N[w]=e*x[4]
        return P,N
    def knots(s,da=9,maxl=.2):
        o=[]
        for i,x in enumerate(s.S):
            k=max(1,int(math.ceil(math.degrees(x[-1]/x[2])/da))) if x[0]=='A' else max(1,int(math.ceil(x[-1]/maxl)))
            o+=[s.L[i]+x[-1]*j/k for j in range(k)]
        return A(o+[s.len])
def lin(a,b,n): return np.linspace(a,b,n)
def ss(t): t=np.clip(t,0,1);return t*t*(3-2*t)
def softp(t,w): return w*np.logaddexp(0,t/w)

# ───────────── 主曲面 ─────────────
YF,YR=-1.445,1.445;RW=.425;ZB=1.30
def X(y,z):
    x=.866-.012*((z-1.06)/.55)**2-.080*softp(z-ZB,.006)-.010*((y-.25)/2)**2
    return x-.030*np.minimum(y+1.2,0)**2
def Yfront(x,z): return -2.185+.060*x*x+.05*(z-.85)+.10*(z-.85)**2
def Yrear(x,z): return 2.205-.030*x*x-.030*(z-.9)-.018*((z-.9)/.9)**2
SIDE=lambda p:np.stack([X(p[:,0],p[:,1]),p[:,0],p[:,1]],1)
REAR=lambda p:np.stack([-p[:,0],Yrear(p[:,0],p[:,1]),p[:,1]],1)
def deep(F,d): return lambda p:F(p)-nrm(F,p)*d
class Corner:
    """侧面 X(y,z) 与端面 Y(x,z) 之间的竖直圆角；sy=-1 车头, +1 车尾"""
    def __init__(s,Y,sy,rho,z0,pin):
        s.Y,s.sy,s.rho,s.pin=Y,sy,rho,pin;ya,xe,L,*_=s.solve(A([z0]));s.A0=ya[0];s.S0=xe[0];s.La=L[0]
    def solve(s,z):
        X_=lambda y:X(s.sy*y,z);Y_=lambda x:s.sy*s.Y(x,z);h=1e-4;ya=np.full(len(z),abs(s.Y(.8,1.))-s.rho)
        for _ in range(14):
            a0=np.arctan(-(X_(ya+h)-X_(ya-h))/(2*h));cx=X_(ya)-s.rho*np.cos(a0);cy=ya-s.rho*np.sin(a0);xe=cx
            for _ in range(3): a1=np.arctan2(1,-(Y_(xe+h)-Y_(xe-h))/(2*h));xe=cx+s.rho*np.cos(a1)
            ya=ya+Y_(xe)-(cy+s.rho*np.sin(a1))
        return ya,xe,s.rho*(a1-a0),cx,cy,a0,a1
    def ev(s,y_side,arc,x_end,z): pass
    def pts(s,k,z):
        """k: <0 侧面(距弧起点), 0..1 弧, >1 端面(1+到弧终点的 x 距离)"""
        ya,xe,L,cx,cy,a0,a1=s.solve(z);t=np.clip(k,0,1);an=a0+(a1-a0)*t;x=cx+s.rho*np.cos(an);y=cy+s.rho*np.sin(an)
        w=k<0;r=(ya-s.pin)/(s.A0-s.pin);ys=ya+k*r;x=np.where(w,X(s.sy*ys,z),x);y=np.where(w,ys,y)
        w=k>1;x2=xe-(k-1)*xe/s.S0;x=np.where(w,x2,x);y=np.where(w,s.sy*s.Y(x2,z),y);return x,s.sy*y
CF=Corner(Yfront,-1,.062,.85,1.2);CR=Corner(Yrear,1,.058,1.1,1.2)
def NOSE(p):    # u: 0=车头中线, 正向 +X 绕过转角到侧面
    s,z=np.abs(p[:,0]),p[:,1];sg=np.where(p[:,0]<0,-1.,1.);e=s-CF.S0
    k=np.where(e<0,1-e,np.where(e<CF.La,1-e/CF.La,-(e-CF.La)));x,y=CF.pts(k,z);return np.stack([sg*x,y,z],1)
def QUART(p):   # u: 侧面=y, 过转角后沿车尾向中线
    s,z=p[:,0],p[:,1];e=s-CR.A0;k=np.where(e<0,e,np.where(e<CR.La,e/CR.La,1+e-CR.La));x,y=CR.pts(k,z);return np.stack([x,y,z],1)
def nose_s(x,z): return x*CF.S0/CF.solve(A([z]))[1][0]
def nose_side(y,z): ya=CF.solve(A([z]))[0][0];return CF.S0+CF.La+(ya+y)*(CF.A0-1.2)/(ya-1.2)
def quart_y(y,z): ya=CR.solve(A([z]))[0][0];return CR.A0+(y-ya)*(CR.A0-1.2)/(ya-1.2) if y>1.2 else y
def quart_x(x,z): xe=CR.solve(A([z]))[1][0];return CR.A0+CR.La+(xe-x)*CR.S0/xe
def QUARTs(p): return np.where((p[:,:1]<1.2),SIDE(p),QUART(np.maximum(p,[1.2,-9])))
def zf(y): t=(y+2.17)/1.4;return 1.090+.120*t+.024*t*(1-t)*1.6
def FTOP(p): x,y=p[:,0],p[:,1];d=np.abs(x)-.66;return np.stack([x,y,zf(y)+.004-.045*d-.16*d*d],1)
def rail(x,y):
    a=.455+.045*(y+2.17)/1.35;return ss((np.abs(x)-a)/.052)
def HOOD(p):
    x,y=p[:,0],p[:,1];t=(y+2.17)/1.32
    z=zf(y)+.030+.018*(1-(x/.66)**2)+.022*rail(x,y)*(1-.25*(1-ss(t/.35)))
    return np.stack([x,y,z],1)
TW=math.radians(29.5);CT,ST=math.cos(TW),math.sin(TW)
def WS(p):  # u=x, v=沿风挡斜长
    x,t=p[:,0],p[:,1];return np.stack([x,-.815+t*ST+.075*x*x-.012*(1-((t-.33)/.36)**2)*0,1.30+t*CT],1)
RIBS=[0,.185,.37,.555]
def ROOF(p):
    x,y=p[:,0],p[:,1];z=1.957-.027*(x/.76)**2-.012*((y-.75)/1.3)**2
    e=ss((y+.36)/.10)*ss((2.03-y)/.10)
    for c in RIBS: z=z+.0065*e*ss((.034-np.abs(np.abs(x)-c))/.020)
    return np.stack([x,y,z],1)

# ───────────── 轮廓与缝线 ─────────────
G=.0021                                  # 半缝宽
def dline(z): return -.70+math.tan(TW)*max(0,z-ZB)
ZD0,ZD1=.565,1.882
FD=fil([(-.70,ZD0,.025),(.264,ZD0,.03),(.264,ZD1,.022),(dline(ZD1),ZD1,.035),(-.70,ZB,.03)],da=18)
RD=fil([(.2684,ZD0,.03),(.893,ZD0,.045),(1.085,.968,.13),(1.166,.99,.03),(1.166,ZD1,.022),(.2684,ZD1,.022)],da=18)
WFD=fil([(-.618,1.352,.028),(.208,1.352,.03),(.208,1.842,.03),(-.618+math.tan(TW)*.49,1.842,.03)],da=22.5)
WRD=rrect(.324,1.110,1.352,1.842,.03);WQ=rrect(1.232,2.022,1.352,1.842,.03)
ARF=[(YF+.522,.47),(YF+.345,.935,.23),(YF-.345,.935,.23),(YF-.500,.701)]      # 开口，行进使右侧=远离车轮
ARR=[(YR+.428,.699),(YR+.310,.912,.22),(YR-.305,.912,.22),(YR-.505,.47)]
FW=.074
def arch(P,d,da=8):
    q=fil(P,da=da,closed=False);return q+outn(q,False)*d
def clipz(a,z):
    """开口折线裁到 z 以上，端点取精确交点（直腿上没有中间点，按点筛会把腿拉直成竖线）"""
    o=[]
    for p,q in zip(a[:-1],a[1:]):
        if p[1]>=z: o.append(p)
        if (p[1]-z)*(q[1]-z)<0: o.append(p+(q-p)*(z-p[1])/(q[1]-p[1]))
    return A(o+([a[-1]] if a[-1][1]>=z else []))
gzBelt=[1.262,1.28,1.29,1.30,1.31,1.32,1.338]
gzLow=[.70,.95,1.18];gzUp=[1.5,1.7]
gz=[*gzLow,*gzBelt,*gzUp]
hw=lambda y:.665+.030*(np.asarray(y)+2.17)/1.32
ZNT=1.036                                 # 前脸板上沿

# ───────────── 前翼子板 ─────────────
yq=YF-.500
def fender():
    # 顶面（平面外轮廓取自前脸/侧面实际位置，大圆角卷到侧面，与侧板相切对接）
    zs=lambda y:float(zf(y))-.046
    s0=nose_s(.668,1.05);s1=nose_side(yq,1.05);S=np.concatenate([lin(s0,CF.S0,5)[:-1],lin(CF.S0,CF.S0+CF.La,9),lin(CF.S0+CF.La,s1,3)[1:]])
    a=NOSE(np.stack([S,np.full(len(S),1.05)],1))[:,:2];ys=lin(yq,-.7045,16)[1:]
    b=np.stack([X(ys,zf(ys)-.041),ys],1);yi=lin(-.7045,-2.13,9);c=np.stack([hw(yi)+.0045,yi],1)
    O=np.concatenate([a,b,c]);O[0,0]=c[-1,0]
    inner=lambda p:(p[:,0]<hw(p[:,1])+.012)|(p[:,1]>-.706)
    def sk(P,Nq,T,p):
        i=inner(p);Q=P.copy();NN=T.copy();fr=p[:,1]<yq-.0004
        zt=np.where(fr,ZNT+.0045,zf(p[:,1])-.046);Q[:,2]=zt
        Q[:,0]=np.where(fr,P[:,0],X(p[:,1],zt));Q[i]=P[i]-Nq[i]*.022
        e=[(Q,NN)];Q2=Q.copy();q3=fr&~i;Q2[q3]-=T[q3]*.012;D=np.tile(A([0,0,-1.]),(len(P),1));D[~q3]=NN[~q3]
        return e+[(Q,D),(Q2,D)]
    panel('body','paintA',FTOP,O,r=.032,seg=5,rf=lambda p:np.where(inner(p),.10,1.),skirt=sk,gu=[.69,.72,.75,.78,.81],gv=lin(-2.1,-.75,11),mir=True)
    # 侧板
    q=split(arch(ARF,.028),[],[],.02,False)[::-1]                # 前->后
    i=np.where(q[:,0]>yq+G)[0][0];t=(yq+G-q[i-1,0])/(q[i,0]-q[i-1,0]);q=np.concatenate([[q[i-1]+(q[i]-q[i-1])*t],q[i:]])
    top=[(y,zs(y)) for y in lin(-.704,yq+G,14)]
    O=np.concatenate([q,A([[YF+.522+.028,.47],[-.704,.47]]),A(top)])
    hole=VENT
    onseam=lambda p:((p[:,0]<yq+G+.001)|(p[:,0]>-.7045)).astype(float)
    panel('body','paintA',SIDE,O,[hole],r=.003,rf=onseam,depth=.022,gu=lin(-1.8,-.8,8),gv=[.6,.75,.95,1.04,1.1,1.17],mir=True,hd=.03)
    vent()
    # 内侧遮挡
    ribbon('body','matte',deep(SIDE,.019),[(yq,.70),(yq,1.06)],[(.012,0),(-.012,0)],caps=False,mir=True)
VENT=fil([(-.945,1.099),(-.757,1.099),(-.757,1.156),(-.945,1.133)],.009)
def vent():
    f=onto(SIDE,(-.85,1.12));Q=VENT-[-.85,1.12];panel('body','matte',f_uv(f.at(-.026)),offs(Q,.004),r=0,noflange=True,mir=True)
    for k in range(3):
        z=-.0135+.0145*k;pr=[(-.092,-.004),(.092,-.004)]
        ribbon('body','gloss',f_uv(f),[(-.092,z-.002*(k+1)),(.092,z+.003*(k+1))],rprof([(-.002,-.024),(.004,-.001),(-.003,-.0015),(-.006,-.024)],.0012),mir=True,caps=False)
    ribbon('body','gloss',f_uv(f),Q,rprof([(.004,-.002),(.004,.0018),(-.003,.0018),(-.003,-.02)],.0012),closed=True,mir=True)
def f_uv(f): return lambda p:f.o+np.outer(p[:,0],f.u)+np.outer(p[:,1],f.v)

# ───────────── 前脸 / 灯 / 格栅 ─────────────
LX,LZ,LS=.633,.873,.119
GX,GZ0,GZ1=.468,.742,1.000
def nose():
    e=nose_side(yq-G,.85);k=[-e,e];ul=nose_s(LX,LZ)
    eg=[(nose_side(yq-G,z),z) for z in lin(.60,ZNT,9)];O=eg+[(-s,z) for s,z in eg[::-1]]
    arc=[*lin(CF.S0,CF.S0+CF.La,9)];gu=sorted([*arc,*[-a for a in arc],*lin(-.76,.76,17)])
    H=[rrect(-GX,GX,GZ0,GZ1,.03),rrect(ul-LS,ul+LS,LZ-LS,LZ+LS,.034),rrect(-ul-LS,-ul+LS,LZ-LS,LZ+LS,.034)]
    panel('body','paintA',NOSE,O,H,r=.004,hr=.006,seg=4,depth=.022,hd=.034,gu=gu,gv=[.66,.72,.78,.84,.90,.96,1.015])
    ribbon('body','matte',deep(NOSE,.02),[(-e,ZNT+.002),(e,ZNT+.002)],[(.012,0),(-.016,0)],caps=False,gu=gu)
    headlamp();grille()
def headlamp():
    ul=nose_s(LX,LZ);f=onto(NOSE,(ul,LZ));B='body';L=LS
    # 灯框
    slab(B,'gloss',f,rrect(-L-.004,L+.004,-L-.004,L+.004,.036),-.013,.0,holes=[circ((0,0),.1005,64)],noflange=True,hr=.004,hd=.05,seg=4,mir=True)
    ribbon(B,'matte',f_uv(f),rrect(-L+.001,L-.001,-L+.001,L-.001,.033),rprof([(.003,-.02),(.003,-.004),(-.006,-.0085),(-.007,-.016)],.0015),closed=True,mir=True)
    lathe(B,'chrome',f,rprof([(.1015,-.02),(.1015,-.0085),(.0965,-.0065),(.0935,-.011),(.0935,-.03)],.0022,60),60,mir=True)
    # 透镜（球冠，前表面鼓出）
    p=[(.0945*math.cos(t),-.012+.021*math.sin(t)) for t in lin(0,math.pi/2,9)];p[-1]=(0,p[-1][1])
    lathe(B,'lens',f,[(.0945,-.02),*p],52,ang=60,mir=True)
    # 反射腔
    bowl=[(0,-.095),(.030,-.095),(.042,-.090),(.050,-.082),(.060,-.066),(.066,-.050),(.069,-.040),(.0735,-.040),(.0735,-.030),(.0915,-.028),(.0935,-.018)]
    lathe(B,'lampin',f,bowl[::-1],52,ang=30,mir=True)
    for i in range(12):   # 反射腔竖直细棱
        a=math.radians(i*30+15);c,s=math.cos(a),math.sin(a)
        g=frame(f.p(.0625*c,.0625*s,-.058),f.u*(-s)+f.v*c,f.w*.75+(f.u*c+f.v*s)*-.66)
        bar(B,'lampin',g,rrect(-.0035,.0035,-.016,.016,.001,90),-.002,.0025,.0008,1,mir=True)
    # LED 环：上下两段 C 形，左右断开
    for a0 in(12,192): lathe(B,'drl',f,rprof([(.0890,-.030),(.0890,-.0220),(.0790,-.0220),(.0790,-.030)],.0025,90),30,a0=a0,a1=a0+156,mir=True,ang=50)
    for a in(0,180): 
        c=.0825*(1 if a==0 else -1);bar(B,'gloss',f.sh(c,0,-.030),rrect(-.0085,.0085,-.0125,.0125,.002),0,.0095,.0015,2,mir=True)
    # 投射透镜 + 桥架
    lathe(B,'gloss',f,rprof([(.0405,-.09),(.0405,-.036),(.037,-.033),(.0335,-.037),(.0335,-.088)],.0015,30),32,mir=True)
    p=[(.0335*math.cos(t),-.046+.017*math.sin(t)) for t in lin(0,math.pi/2,7)];p[-1]=(0,p[-1][1]);lathe(B,'lampglass',f,p,36,ang=60,mir=True)
    for sg in(1,-1): bar(B,'lampin',f.sh(sg*.055,0,-.05),rrect(-.0165,.0165,-.006,.006,.0015),-.03,.008,.0015,2,mir=True)
def grille():
    f=onto(NOSE,(0,(GZ0+GZ1)/2));H=(GZ1-GZ0)/2;B='body'
    N=lambda p:NOSE(np.stack([p[:,0],p[:,1]+(GZ0+GZ1)/2],1));gu=lin(-.45,.45,9);O=rrect(-GX,GX,-H,H,.03)
    # 外框：高光黑厚框 + 内圈镀铬细线
    ribbon(B,'gloss',N,O,rprof([(-.0005,-.03),(-.0005,.006),(-.018,.010),(-.024,.002),(-.024,-.05)],.003,20),closed=True,gu=gu)
    ribbon(B,'chrome',N,O,rprof([(-.0165,.0075),(-.0175,.0118),(-.0215,.0112),(-.0235,.004)],.0014,45),closed=True,gu=gu)
    panel(B,'matte',deep(N,.049),rrect(-GX+.004,GX-.004,-H+.004,H-.004,.02),r=0,noflange=True,gu=gu,gv=[0])
    for x in lin(-.40,.40,15):   # 后置竖向网栅
        ribbon(B,'matte',N,[(x,H-.02),(x,-H+.02)],rprof([(.0035,-.052),(.0035,-.038),(-.0035,-.038),(-.0035,-.052)],.001,45),caps=False)
    n=5;gap=(2*H-.048)/n
    for i in range(n):           # 横条：高光黑叶片 + 镀铬迎面
        z=-H+.024+gap*(i+.5);pt=[(-GX+.022,z),(GX-.022,z)]
        ribbon(B,'gloss',N,pt,rprof([(.0145,-.045),(.0150,-.006),(.010,.000),(-.010,-.002),(-.0125,-.008),(-.0085,-.045)],.0025,40),caps=False,gu=gu)
        ribbon(B,'chrome',N,pt,rprof([(.0118,-.0045),(.0098,.0036),(-.0062,.0026),(-.0098,-.0040)],.0025,20),caps=False,gu=gu,ang=60)
    for x in(-.156,.156):        # 纵向支撑
        ribbon(B,'gloss',N,[(x,H-.022),(x,-H+.022)],rprof([(.006,-.045),(.006,-.010),(-.006,-.010),(-.006,-.045)],.002,45),caps=False)

# ───────────── 机盖 / 导水槽 / 雨刮 ─────────────
def hrear(x): return -.893+.075*x*x
def hood():
    yf=lambda x:Yfront(x,1.05);X0=lin(-.665,.665,15)
    O=[(x,yf(x)) for x in X0]+[(float(hw(y)),y) for y in lin(-2.10,-.90,10)]+[(x,hrear(x)) for x in lin(float(hw(-.86)),-float(hw(-.86)),15)]+[(-float(hw(y)),y) for y in lin(-.90,-2.10,10)]
    O=[(*p,.018) if i in(0,14) else p for i,p in enumerate(O)]
    O=fil(O,0,15)
    def sk(P,Nq,T,p):
        side=np.abs(p[:,0])>hw(p[:,1])-.006;fr=p[:,1]<-2.105;Q=P-Nq*.028;fs=fr;w=fs
        Q[w]=P[w];Q[w,2]=ZNT+.0045;w=side&~fr;Q[w]=P[w];q=p.copy();q[:,0]=np.abs(q[:,0]);Q[w,2]=FTOP(q)[w,2]-.012
        # 前沿：下摆略内收
        Q[fs,1]+=.002;return [(Q,T)]
    def grid():
        o=[]
        return o
    # 棱线随 y 收窄：把 x 参数拉直到 rail 坐标
    k=lambda y:.455+.045*(y+2.17)/1.35
    yw=lambda v,x:v+.060*x*x*np.clip((-1.75-v)/.42,0,1.06)      # v 行跟随前沿弧线
    def FH(p):
        u,v=p[:,0],p[:,1];y=yw(v,u);a=k(y);w=hw(y);s=np.sign(u);m=np.abs(u);U0,U1=.48,.532
        x=np.where(m<U0,m*a/U0,np.where(m<U1,a+(m-U0),a+.052+(m-U1)*(w-a-.052)/(.68-U1)));P=HOOD(np.stack([s*x,y],1));P[:,2]-=.010*np.clip((-2.10-v)/.085,0,1.2)**2;return P
    def inv(q):
        x,y=q;a=k(y);w=float(hw(y));m=abs(x);u=m*.48/a if m<a else(.48+m-a if m<a+.052 else .532+(m-a-.052)*(.68-.532)/(w-a-.052));u=math.copysign(u,x);v=y
        for _ in range(12): v+=y-float(yw(np.array(v),u))
        return (u,v)
    dl=[.48+.052*t for t in(0,.14,.32,.5,.68,.86,1)];gu=sorted([*dl,*[-d for d in dl],*lin(-.40,.40,7),.565,-.565,.6,-.6,.64,-.64])
    O2=[inv(q) for q in split(O,[],[],.07)]
    panel('body','paintA',FH,O2,r=.011,seg=4,skirt=lambda P,Nq,T,p:sk(P,Nq,T,FH(p)[:,:2]),gu=gu,gv=[-2.165,-2.15,-2.135,-2.12,-2.10,-2.0,-1.82,-1.6,-1.35,-1.13,-.93])
    # 边缝遮挡
    ribbon('body','matte',lambda p:FTOP(p)-[0,0,.02],[(float(hw(y))+.002,y) for y in lin(-2.118,-.72,9)],[(.012,0),(-.02,0)],caps=False,mir=True)
    # 导水槽
    C=lambda p:np.stack([p[:,0],p[:,1],1.262-.02*p[:,0]**2+0*p[:,1]],1)
    O=[(x,hrear(x)-.004) for x in lin(-.697,.697,15)]+[(x,-.74) for x in lin(.697,-.697,15)]
    panel('body','matte',C,O,r=.004,depth=.055,gu=lin(-.6,.6,9),gv=[-.8])
    for sx in(-1,1):
        for i in range(9):
            x=sx*(.13+.027*i);y=hrear(x);bar('body','matte',frame((x,y+.031,1.262-.02*x*x),(1,.15*x,0),(0,1,.1)),rrect(-.0065,.0065,-.014,.014,.002,90),-.003,.004,.0015,1)
    wipers()
def wipers():
    WSn=WS;B='body'
    for x0,x1,y in((.52,-.02,0),(-.10,-.60,0)):   # 轴心、刮臂末端（平行摆放）
        piv=A([x0,hrear(x0)+.030,1.266]);lathe(B,'matte',frame(piv,(1,0,0),(0,1,.35)),rprof([(.017,-.01),(.017,.014),(.012,.021),(0,.022)],.003,45),18)
        t0,t1=.075,.115;xb=x1+.27*(1 if x0>x1 else -1);mid=(x1+x0)/2-.05
        b=lambda x:WSn(A([[x,t0+(t1-t0)*(x0-x)/(x0-x1)]]))[0];n=nrm(WS,A([[mid,.1]]))[0]
        end=b(x1+.24)+n*.020
        P=[piv+[0,0,.016],piv+(end-piv)*.10+n*.018+[0,0,.010],piv+(end-piv)*.35+n*.020+[0,0,.006],piv+(end-piv)*.7+n*.012,end]
        tube(B,'matte',P[:3],1,sq=(.0055,.011));tube(B,'matte',P[2:],1,sq=(.0035,.0065))
        lo,hi=x0-.03,x1-.03;pt=[(x,t0+(t1-t0)*(x0-x)/(x0-x1)-.012) for x in lin(lo,hi,9)]
        ribbon(B,'matte',WS,pt,rprof([(.0085,.0065),(.0070,.0115),(.0,.0150),(-.0070,.0115),(-.0085,.0065),(-.0012,.0055),(-.0010,-.0035),(.0010,-.0035),(.0012,.0055),(.0085,.0065)],.001,75),caps=True)
        bar(B,'matte',onto(lambda p:WS(p)+nrm(WS,p)*.012,(x1+.24,t0+(t1-t0)*.62-.012)),rrect(-.024,.024,-.009,.009,.003),0,.012,.002,2)
    for sx in(-1,1):       # 喷嘴（机盖后缘）
        for x in(.20*sx,):
            p=A([[x,-1.005]]);f=onto(HOOD,p[0]);panel(B,'gloss',f_uv(f.at(.010)),fil([(-.016,-.010),(.016,-.010),(.012,.012),(-.012,.012)],.004),r=.005,seg=3,depth=.013)
            for d in(-.006,.006): lathe(B,'chrome',frame(f.p(d,.0125,.0055),f.u,f.w),[(.0018,-.002),(.0018,.0008),(0,.0012)],8)

# ───────────── 风挡框 / 车顶 / 落水槽 ─────────────
def wsframe():
    T1=.685;Z=lambda t:1.30+t*CT
    def ex(t):
        x=.83
        for _ in range(6): y=WS(A([[x,t]]))[0,1]+.03;x=float(X(y,Z(t)))
        return x
    t0=-.155;ts=lin(t0,T1,15);R=[(ex(t),t) for t in ts];O=[(x,t0) for x in lin(-R[0][0],R[0][0],9)][1:-1]+R+[(x,T1) for x in lin(R[-1][0],-R[-1][0],9)][1:-1]+[(-x,t) for x,t in R[::-1]]
    h=fil([(-.745,.05,.05),(.745,.05,.05),(.695,.640,.05),(-.695,.640,.05)],da=11)
    lat=lambda p:np.abs(p[:,0])>np.array([ex(t) for t in p[:,1]])-.004
    def sk(P,Nq,T,p):
        w=lat(p);Q=P-Nq*.02;NN=T.copy()
        z=P[:,2];yd=np.array([dline(v) for v in z])-2*G;Q[w,1]=yd[w];Q[w,0]=np.sign(P[w,0])*X(yd[w],z[w])
        sn=nrm(SIDE,np.stack([yd,z],1));sn[:,0]*=np.sign(P[:,0]);NN[w]=sn[w]
        # 圆角末端贴到真实侧面
        M=Q.copy();NM=NN.copy();ym=P[:,1]*.5+yd*.5;M[w,1]=ym[w];M[w,0]=np.sign(P[w,0])*X(ym[w],z[w]);Rr=Q.copy();yb=np.tile(A([0,1.,0]),(len(P),1));yb[~w]=T[~w];Rr[w,0]-=np.sign(P[w,0])*.02
        return [(M,NM),(Q,NN),(Q,yb),(Rr,yb)]
    gu=sorted([*lin(-.72,.72,11),.80,-.80,.775,-.775]);panel('body','paintA',WS,O,[h],r=.03,seg=4,rf=lambda p:np.where(lat(p),1.,.12),skirt=sk,hr=.004,hd=.05,gu=gu,gv=lin(-.08,.65,8),maxl=.06)
    # 内侧
    panel('body','matte',deep(WS,.05),offs(O,-.010),[h],r=0,noflange=True,sgn=-1,gu=lin(-.7,.7,7),gv=[.02,.66],hnofl=True)
    glass('body',WS,h,.009,.022,gu=lin(-.7,.7,9),gv=lin(.1,.6,5))
def glass(g,F,h,d,w,gu=(),gv=(),mir=False,seal=True):
    panel(g,'glass',deep(F,d),offs(h,.008),r=0,noflange=True,gu=gu,gv=gv,mir=mir)
    if seal: ribbon(g,'matte',deep(F,d+.0015),offs(h,0),[(-w,0),(.007,0)],closed=True,mir=mir,gu=gu);ribbon(g,'matte',deep(F,d+.0035),offs(h,0),[(-w,0),(.009,0)],closed=True,mir=mir,gu=gu);ribbon(g,'matte',F,offs(h,0),[(.0065,-.001),(.0059,.0018),(.0042,.0029),(-.0026,.0026),(-w+.003,-d+.0024),(-w,-d-.0005)],closed=True,mir=mir,gu=gu,ang=50)
def roof():
    yF=lambda x:-.502+.07*x*x;xs=.765
    O=[(x,yF(x)) for x in lin(-xs,xs,13)]+[(xs,2.128)]+[(-xs,2.128)]
    O=fil([(*p,.05) if i in(0,12,13,14) else p for i,p in enumerate(O)],0,11)
    def sk(P,Nq,T,p): Q=P.copy();Q[:,2]=np.minimum(P[:,2]-.006,1.890);return [(Q,T)]
    gu=sorted({round(s*(c+d),5) for c in RIBS for d in(-.034,-.0275,-.0205,-.014,.014,.0205,.0275,.034) for s in(1,-1)}|{.68,-.68,.72,-.72})
    panel('body','paintA',ROOF,O,r=.024,seg=5,skirt=sk,gu=gu,gv=[-.44,-.36,-.335,-.31,-.285,-.26,.4,1.2,1.93,1.955,1.98,2.005,2.03,2.09],maxl=.3,gap=.03)
    # 落水槽底 + 前后封缝
    T=lambda p:np.stack([p[:,0],p[:,1],np.full(len(p),1.893)],1)
    for a in([(.735,-.415),(.785,-.415),(.785,2.085),(.735,2.085)],): panel('body','matte',T,a,r=0,noflange=True,mir=True)
    panel('body','matte',T,[(-.76,2.07),(.76,2.07),(.755,2.105),(.70,2.122),(0,2.138),(-.70,2.122),(-.755,2.105)],r=0,noflange=True)
    panel('body','matte',T,[(-.77,-.425),(-.4,-.455),(0,-.468),(.4,-.455),(.77,-.425),(.77,-.36),(-.77,-.36)],r=0,noflange=True)
    ribbon('body','matte',lambda p:WS(p),[(-.705,.675),(.705,.675)],rprof([(.008,-.002),(.008,.008),(-.012,.016),(-.02,.01)],.003),caps=False,gu=lin(-.7,.7,9))
    # 落水槽：沿 A 柱上行转到车顶边，绕到车尾转角
    y0=lambda z:dline(z)-.040
    P=fil([(y0(1.375),1.375),(y0(1.906),1.906,.075),(CR.A0+CR.La*.2,1.906)],da=8,closed=False)[::-1]
    pr=rprof([(.0085,-.004),(.0105,.0165),(.0065,.0195),(.0030,.0165),(.0015,.006),(-.0065,.0045),(-.0080,-.004)],.0016,45)
    ribbon('body','gloss',QUARTs,P,pr,mir=True,gu=[*lin(CR.A0,CR.A0+CR.La,7)],ang=45,taper=lambda s:(np.ones(len(s)),np.where(s>.985,.55,1)))

# ───────────── 侧围后段 / 后立柱 ─────────────
XT=.642                                    # 尾门半宽
ZT0,ZT1=.706,1.862
FUEL=(1.655,1.205)
def quarter():
    q=arch(ARR,.028);q=q[q[:,0]<9]          # 后->前
    yb=1.166+2*G
    zc=lambda z:[quart_x(XT+2*G,z),z]
    # 门后沿：沿 RD 外扩一条缝
    d=offs(RD,2*G);d=d[(d[:,0]>.90)&(d[:,1]<1.75)&(d[:,1]>ZD0)];d=d[np.argsort(d[:,1])]
    low=[(.86+2*G,.47),(.893+2*G,.565)]
    fr=[tuple(p) for p in d if p[1]>.60]
    ztop=1.914
    cn=offs(TG,2*G);cn=cn[(cn[:,0]<-XT+.031)&(cn[:,1]>ZT1-.0305)];cn=[(quart_x(-a,b),b) for a,b in cn[np.argsort(cn[:,1])]]
    path=[*[(p[0],p[1]) for p in q[::-1]]]    # 前->后 沿轮拱
    P=path+[(quart_y(YR+.53,.60),.60)]+[(quart_x(XT+2*G,.60),.60)]+[zc(z) for z in lin(ZT0,ZT1-.032,9)]+cn+[(quart_x(0,ZT1+2*G),ZT1+2*G),(quart_x(0,ztop),ztop)]
    P+=[(quart_y(2.0,ztop),ztop),(dline(1.9)+.008,ztop),(dline(1.886)+.004,ZD1+2*G),(yb-.02,ZD1+2*G),(yb,ZD1-.02)]+fr[::-1][1:]+[low[1],low[0]]
    P=A(P)
    arcs=lin(CR.A0,CR.A0+CR.La,9);gu=[1.24,1.35,1.5,1.65,1.8,1.95,2.06,*arcs,CR.A0+CR.La+.05,CR.A0+CR.La+.12]
    mid=quart_x(0,1.9)
    rf=lambda p:np.where(np.abs(p[:,0]-mid)<.02,0.,1.)*np.where((p[:,1]<ZD0-.02)&(p[:,0]<1.2),.4,1)
    wq=A([(quart_y(a,b),b) for a,b in WQ])
    panel('body','paintA',QUARTs,P,[wq],r=.0035,rf=rf,depth=.022,hr=.005,hd=.03,gu=gu,gv=gz+[.66,1.865,1.89],maxl=.1)
    fy=quart_y(*FUEL);hole=rrect(fy-.082,fy+.082,FUEL[1]-.073,FUEL[1]+.073,.022)
    M=lambda p:QUARTs(p)*[-1,1,1]                # 右侧单独做（带油箱盖）
    panel('body','paintA',M,P,[wq,hole],r=.0035,rf=rf,depth=.022,hr=.005,hd=.03,gu=gu,gv=gz+[.66,1.865,1.89],maxl=.1,sgn=-1)
    cap=offs(hole,-.0038);panel('body','paintA',M,cap,r=.0035,depth=.016,gu=[fy-.04,fy,fy+.04],gv=[1.17,1.24],sgn=-1)
    panel('body','matte',lambda p:deep(QUARTs,.016)(p)*[-1,1,1],offs(hole,.004),r=0,noflange=True,sgn=-1)
    glass('body',QUARTs,wq,.012,.024,gu=gu[:7],gv=[1.5,1.68],mir=True)
    ribbon('body','matte',deep(QUARTs,.03),wq,[(.006,0),(-.012,-.0),(-.012,-.0879)],closed=True,mir=True)

# ───────────── 车门 ─────────────
def door(g,O,W,yw):
    o=offs(O,-0.0);gu=[-.55,-.30,-.05,.17,.36,.60,.84,1.06]
    panel(g,'paintA',SIDE,o,[W],r=.0038,seg=3,depth=.074,hr=.005,hd=.074,gu=gu,gv=gz,back='matte',mir=True)
    glass(g,SIDE,W,.012,.024,gu=gu[1:-1],gv=[1.6],mir=True)
    ribbon(g,'matte',deep(SIDE,.074),offs(O,-.016),[(-.006,0),(-.0052,-.0045),(0,-.0065),(.0052,-.0045),(.006,0)],closed=True,mir=True)   # 门内圈密封条
    ribbon(g,'matte',deep(SIDE,.012),offs(W,-.012),[(.004,-.002),(-.004,-.008),(-.010,-.05),(-.012,-.0625),(-.012,-.0645),(.020,-.0645)],closed=True,mir=True)  # 窗框内饰条
def aperture(O,opens=True):
    """车身门框：立壁 -> 止口翻边 -> 内沿 + 密封条"""
    if not opens: ribbon('body','matte',deep(SIDE,.019),offs(O,G),[(.012,0),(-.012,0)],closed=True,mir=True,caps=False);ribbon('body','paintA',SIDE,offs(O,2*G),rprof([(-.010,-.083),(-.021,-.083),(-.024,-.086),(-.024,-.1179)],.003,45),closed=True,mir=True,ang=30);return
    q=offs(O,.0032)
    ribbon('body','paintA',SIDE,q,rprof([(.0006,-.014),(.0006,-.083),(-.021,-.083),(-.0232,-.086),(-.0232,-.1179)],.004,30),closed=True,mir=True,ang=30)
    ribbon('body','matte',SIDE,offs(O,-.014),rprof([(.0055,-.083),(.0058,-.0785),(0,-.0765),(-.0058,-.0785),(-.0075,-.090),(-.0075,-.118),(-.0068,-.1185)],.002,90),closed=True,mir=True)
def doors():
    # 门洞圆角、门槛、翼子板交汇处的三角孔封板
    q=offs(FD,.0034);h=.06;r1=q[(q[:,0]>.264-h)&(q[:,1]<ZD0+h)];r1=r1[np.lexsort((r1[:,0],r1[:,1]))];f1=q[(q[:,0]<-.70+h)&(q[:,1]<ZD0+h)];f1=f1[np.argsort(-f1[:,0])]
    e=offs(RD,-.004);e=e[(e[:,0]<.2684+h)&(e[:,1]<ZD0+h)];e=e[np.lexsort((e[:,0],-e[:,1]))]
    for P in([(r1[0,0]-.01,ZD0-.018),(e[-1,0]+.01,ZD0-.018),*e[::-1],*r1[::-1]],[(-.735,ZD0-.018),(f1[0,0]+.01,ZD0-.018),*f1,(-.735,f1[-1,1])]):
        P=[tuple(map(float,p)) for p in P];panel('body','matte',deep(SIDE,.0185),P,r=0,noflange=True,mir=True)
    door('doorFL',FD,WFD,0);door('doorRL',RD,WRD,0);aperture(FD);aperture(RD,False)
    # 门锁扣与锁体
    for g,y,O in(('doorFL',.264,FD),('doorRL',1.166,RD)):
        x=float(X(y,1.02))-.040;bar(g,'gloss',frame((x,y-.0002,1.03),(-1,0,0),(0,0,1)),rrect(-.02,.02,-.045,.045,.004),-.001,.0008,.0005,1,mir=True)
        bar(g,'chrome',frame((x,y,1.03),(-1,0,0),(0,0,1)),rrect(-.012,.012,-.03,.03,.003),0,.0014,.0005,1,mir=True)
        y2=y+.0032;f=frame((x,y2,1.03),(1,0,0),(0,0,1))
        if g=='doorFL': bar('body','chrome',f,rrect(-.014,.014,-.026,.026,.004),0,.0012,.0004,1,mir=True)
    # 门槛饰板
    for y0,y1 in((-.60,.20),):
        F=lambda p:np.stack([X(p[:,1],.565)-p[:,0],p[:,1],np.full(len(p),.5622)],1);panel('body','chrome',F,rrect(.030,.066,y0,y1,.004),r=.0012,seg=2,depth=.0014,sgn=-1,mir=True)

# ───────────── 轮眉 / 轮拱内衬 ─────────────
XF=.982
def endcap(g,m,F,O,mir):
    V=F(A(O));n=len(V);c=V.mean(0);emit(g,m,np.concatenate([V,[c]]),[(i,i+1,n) for i in range(n-1)],None,None,mir)
def flares():
    pr=Path([(.074,-.012),(.0655,.022,.02),(.040,.090,.016),(.0,.098,.0085),(.0,-.03)])
    for P in(ARF,ARR):
        ph=Path([(*p,) for p in P])
        def F(p,ph=ph):
            q,n=ph(p[:,0]);a,_=pr(p[:,1]);s=q+n*a[:,:1];tg=np.stack([-n[:,1],n[:,0]],1)
            w=np.maximum(ss((.13-p[:,0])/.13),ss((p[:,0]-ph.len+.13)/.13));s=s-tg*(a[:,0]*n[:,1]/np.where(np.abs(tg[:,1])<.3,1,tg[:,1])*w)[:,None]   # 端口切成水平
            xs=X(q[:,0]+n[:,0]*.035,q[:,1]+n[:,1]*.035);k=(XF-xs)/.098
            tz=1-.10*ss((.62-q[:,1])/.15);return np.stack([xs+a[:,1]*np.where(a[:,1]>0,k*tz,1),s[:,0],s[:,1]],1)
        e=1e-3;O=[(0,0),(ph.len,0),(ph.len,pr.len),(0,pr.len)]
        panel('body','paintA',F,O,r=.004,rf=lambda p:((p[:,1]>.01)&(p[:,1]<pr.len-.01)).astype(float),depth=.012,gu=ph.knots(9,.25)[1:-1],gv=pr.knots(28,.05)[1:-1],mir=True,noflange=False,gap=.002)
        tt=lin(pr.len,0,26);endcap('body','matte',F,[(.0035,t) for t in tt[::-1]],True);endcap('body','matte',F,[(ph.len-.0035,t) for t in tt],True)
        # 唇边内侧黑色包边
        ribbon('body','matte',lambda p:np.stack([np.zeros(len(p)),p[:,0],p[:,1]],1),arch(P,.004),[(0,XF-.040),(-.0085,XF-.040),(-.0085,XF-.052),(.012,XF-.055),(.012,.60)],hdir=(1,0,0),mir=True,caps=False)
        q=arch(P,.016);c=np.concatenate([[(q[0,0],.45)],q,[(q[-1,0],.45)]])
        for w in(0,-1):
            if q[w,1]<.5: continue
            z0=q[w,1];pt=[(q[w,0],.45),(q[w,0],z0)] if w==0 else [(q[w,0],z0),(q[w,0],.45)]
            ribbon('body','matte',lambda p:np.stack([np.zeros(len(p)),p[:,0],p[:,1]],1),pt,[(0,.927 if w==0 and P is ARR else .86),(0,.60)],hdir=(1,0,0),mir=True,caps=False)
        if P is ARR:
            # 后保险杠内端与轮拱后壁之间、侧裙尾端与轮眉之间的封板
            y=q[0,0];panel('body','matte',lambda p:np.stack([np.full(len(p),.926),p[:,0],p[:,1]],1),[(y-.001,.452),(y+.06,.452),(y+.06,.690),(y-.001,.690)],r=0,noflange=True,mir=True)
            panel('body','matte',deep(SIDE,.019),[(.83,.455),(.930,.455),(.930,.472),(1.040,.700),(.83,.700)],r=0,noflange=True,mir=True)
        panel('body','matte',lambda p:np.stack([np.full(len(p),.602),p[:,0],p[:,1]],1),c,r=0,noflange=True,mir=True)
def sill():
    panel('body','paintA',SIDE,[(-.70,.47),(.86,.47),(.8885,ZD0-2*G),(-.70,ZD0-2*G)],r=.0035,depth=.02,gu=lin(-.5,.8,8),gv=[.5,.53],mir=True)
    # 侧踏板：梁 + 防滑面 + 金属边
    y0,y1=-.845,.835;B='body'
    f=frame((0,y0,0),(0,0,1),(1,0,0));bar(B,'matte',f,fil([(.405,.80),(.405,.918),(.425,.948),(.462,.950),(.466,.935),(.466,.80)],.006,25),0,y1-y0,.004,2,mir=True)
    bar(B,'chrome',f,fil([(.4255,.9515),(.4255,.9465),(.4600,.9465),(.4600,.9555),(.4300,.9555)],.0035,25),.03,y1-y0-.03,.004,2,mir=True)
    T=lambda p:np.stack([p[:,0],p[:,1],np.full(len(p),.466)],1)
    for i in range(5):
        x=.862+.0165*i;ribbon(B,'matte',T,[(x,y0+.05),(x,y1-.05)],rprof([(.0052,-.001),(.0044,.0045),(-.0044,.0045),(-.0052,-.001)],.0016,45),mir=True)
    for y in(-.55,.10,.62): bar(B,'matte',frame((.60,y,.425),(0,1,0),(0,0,1)),rrect(-.03,.03,-.018,.018,.004),0,.24,.003,1,mir=True)
    # 侧排气（双出，后轮前）
    for y in(.60,.725):
        d=nz(A([.86,.30,-.30]));f=frame(A([.905,y,.372]),np.cross([0,0,1],d),np.cross(d,np.cross([0,0,1],d)))
        lathe(B,'chrome',f,rprof([(.0375,-.20),(.0385,-.004),(.0355,.0005),(.0325,-.004),(.0315,-.05)],.002,60),26,mir=True)
        lathe(B,'matte',f,[(.0316,-.045),(.028,-.12),(0,-.12)],28,mir=True);lathe(B,'matte',f,[(.030,-.42),(.030,-.19),(.037,-.19)],20,mir=True)
        lathe(B,'chrome',f,rprof([(.0385,-.105),(.0415,-.100),(.0415,-.088),(.0385,-.083)],.0012,45),40,mir=True)
    # 挡泥板
    for y,z1 in((YF+.562,.60),(YR+.515,.62)):
        f=frame((.80,y+.012,0),(-1,0,0),(0,0,1));O=fil([(-.135,.215),(.115,.235),(.115,z1),(-.135,z1)],.02);bar(B,'matte',f,O,-.004,.004,.0018,2,mir=True)
        f2=frame((.80,y+.007,0),(1,0,0),(0,0,1))
        for k in range(4): bar(B,'matte',f2.sh(-.063+.047*k,.40),rrect(-.004,.004,-.13,.13,.002,90),0,.0022,.001,1,mir=True)
        bar(B,'chrome',f,rrect(-.128,.108,.232,.244,.003),.003,.0052,.0008,1,mir=True)

# ───────────── 保险杠 ─────────────
BP=Path([(-.960,YF-.495),(-.960,-2.195,.07),(-.82,-2.335,.13),(-.46,-2.403,.30),(.46,-2.403,.30),(.82,-2.335,.13),(.960,-2.195,.07),(.960,YF-.495)])
RP=Path([(.955,1.925),(.955,2.225,.10),(.815,2.338,.13),(-.815,2.338,.13),(-.955,2.225,.10),(-.955,1.925)])
def bsurf(P,z0,z1,c,tuck):
    zm=(z0+z1)/2;H=(z1-z0)/2
    def F(p):
        q,n=P(p[:,0]);t=(p[:,1]-zm)/H;o=-c*t*t-tuck*ss(-(t+.15)/.85)**1
        return np.stack([q[:,0]+n[:,0]*o,q[:,1]+n[:,1]*o,p[:,1]],1)
    return F
def s_at(P,x,side):
    s=lin(0,P.len,4001);q=P(s)[0];w=(q[:,1]<-2.2) if side<0 else (q[:,1]>2.23);s=s[w];return float(np.interp(x*(1 if side<0 else -1),q[w][:,0]*(1 if side<0 else -1),s))
def bumper(P,z0,z1,F,holes,ty,side,topz,gvx=()):
    B='body';L=P.len;k=P.knots(9,.25)
    panel(B,'paintA',F,[(0,z0),(L,z0),(L,z1),(0,z1)],holes,r=.012,seg=3,rf=lambda p:np.where(p[:,1]>z1-1e-4,0,np.where((p[:,0]<1e-4)|(p[:,0]>L-1e-4),.35,1.)),hr=.006,hd=.05,
        skirt=lambda Pp,Nq,T,p:[(Pp-np.where((p[:,1]>z1-1e-4)[:,None],0*Nq,Nq*.05),T)],gu=k[1:-1],gv=sorted([*lin(z0,z1,6)[1:-1],*gvx]),gap=.004)
    # 顶板：大圆角卷下来与正面相切
    r=.026;S=P.knots(7.5,.16);e=F(np.stack([S,np.full(len(S),z1)],1))[:,:2]
    dx=.17*np.sign(e[-1,0]);inn=[(e[-1,0]-dx,e[-1,1]),(e[-1,0]-dx,ty),(e[0,0]+dx,ty),(e[0,0]+dx,e[0,1])]
    Tz=lambda p:np.stack([p[:,0],p[:,1],z1+r+.004+topz(p[:,0],p[:,1])],1)
    def out(p):
        o=np.full(len(p),9.)
        for a,b in zip(e[:-1],e[1:]): d=b-a;t=np.clip((p-a)@d/(d@d),0,1);o=np.minimum(o,np.linalg.norm(p-a-t[:,None]*d,axis=1))
        return o<2e-4
    def sk(Pp,Nq,T,p): Q=Pp.copy();Q[:,2]=np.where(out(p),z1,Pp[:,2]-.01);return [(Q,T)]
    O=np.concatenate([e,inn]) if side<0 else np.concatenate([e,inn])
    panel(B,'paintA',Tz,O,r=r,seg=4,rf=lambda p:np.where(out(p),1.,.05),skirt=sk,gu=lin(-.85,.85,15),gv=[ty+(-.05 if side<0 else .05),ty+(-.1 if side<0 else .1)],maxl=.08)
def bend(y,z0,z1,s):
    """保险杠端头封板（朝车轮）"""
    panel('body','matte',lambda p:np.stack([-s*p[:,0],np.full(len(p),y),p[:,1]],1),[(-.92,z0+.012),(-.59,z0),(-.59,z1),(-.935,z1)] if s>0 else [(.59,z0),(.92,z0+.012),(.935,z1),(.59,z1)],r=0,noflange=True,mir=True)
def front_bumper():
    bend(YF-.499,.425,.688,1)
    F=bsurf(BP,.415,.690,.012,.022);z1=.672;s=lambda x:s_at(BP,x,-1);B='body';c=BP.len/2
    cen=fil([(s(-.40),.448),(s(.40),.448),(s(.375),.548),(s(-.375),.548)],.016)
    a,b=s(.475),s(.80);sd=fil([(a+.012,.448),(b-.02,.468),(b,.592),(a-.012,.592)],.018);sdm=np.stack([2*c-sd[:,0],sd[:,1]],1)
    tx=s(.30);tow=rrect(tx-.034,tx+.034,.590,.650,.008)
    bumper(BP,.415,z1,F,[cen,sd,sdm,tow],-2.14,-1,lambda x,y:-.004*(x/.9)**2-.03*np.clip(-2.18-y,0,1),[.448,.548,.592])
    panel(B,'paintA',F,offs(tow,-.0032),r=.003,depth=.014,gu=[tx],gv=[.62]);panel(B,'matte',deep(F,.013),offs(tow,.004),r=0,noflange=True,gu=[tx],gv=[.62])
    k=BP.knots(7,.12)
    for O in(cen,sd,sdm):
        panel(B,'matte',deep(F,.047),offs(O,.006),r=0,noflange=True,gu=k,gv=[.5,.55],gap=.004)
        ribbon(B,'gloss',F,offs(O,0),rprof([(-.0004,-.02),(-.0004,.0008),(-.007,-.002),(-.0075,-.03)],.002,90),closed=True,gu=k)
    # 进气网：横条 + 斜撑
    for z in(.4685,.4865,.5045,.5225): ribbon(B,'gloss',F,[(s(-.40)+.008+.02*(z-.448),z),(s(.40)-.008-.02*(z-.448),z)],rprof([(.0042,-.03),(.0036,-.014),(-.0036,-.014),(-.0042,-.03)],.0014,45),caps=False,gu=k)
    for i in range(25):
        x=s(-.36+.03*i);ribbon(B,'matte',F,[(x,.545),(x,.450)],rprof([(.002,-.046),(.002,-.026),(-.002,-.026),(-.002,-.046)],.0007,45),caps=False)
    for m in(1,-1):
        S=(lambda u:u) if m>0 else (lambda u:2*c-u)
        for z in(.486,.510,.534,.558):
            u0,u1=a+.006,b-.012
            if z<.575 and True: u0=a+.118
            q=[(S(u0),z),(S(u1),z)];q=q if m>0 else q[::-1]
            ribbon(B,'gloss',F,q,rprof([(.0045,-.035),(.0038,-.013),(-.0038,-.013),(-.0045,-.035)],.0014,45),caps=True,gu=k)
        # 雾灯
        f=onto(F,(S(a+.062),.521));lathe(B,'gloss',f,rprof([(.058,-.046),(.056,-.013),(.050,-.009),(.0425,-.013),(.0425,-.03)],.003,45),36)
        lathe(B,'chrome',f,rprof([(.0445,-.016),(.0440,-.0105),(.0415,-.0100),(.0400,-.0145)],.0012,60),36)
        p=[(.0405*math.cos(t),-.016+.008*math.sin(t)) for t in lin(0,math.pi/2,6)];p[-1]=(0,p[-1][1]);lathe(B,'lens',f,p,40,ang=60)
        lathe(B,'lampin',f,[(.0405,-.017),(.034,-.026),(.024,-.036),(.012,-.043),(0,-.045)],36,ang=60)
        lathe(B,'lampglass',f,[(.011,-.044),(.011,-.034),(.0075,-.029),(0,-.0275)],20,ang=60)
        # 雷达探头
        for x in(.26,.67): f=onto(F,(S(s(x)),.632 if x>.5 else .572));lathe(B,'gloss',f,rprof([(.0098,-.003),(.0098,.0016),(.0084,.0016),(.0080,.0008),(0,.0012)],.0004,90),16)
    # 下护板
    U=lambda p:np.stack([p[:,0],-2.350+.10*p[:,0]**2+p[:,1]*.82,.437-p[:,1]*.42-.0*p[:,0]],1)
    W=lambda p:np.stack([p[:,0],-2.350+.10*p[:,0]**2+p[:,1]*.86,.430-.105*ss(p[:,1]/.20)],1)
    panel(B,'gloss',W,[(-.50,-.01),(.50,-.01),(.44,.34),(-.44,.34)],r=.004,depth=.02,sgn=-1,gu=lin(-.4,.4,7),gv=lin(.02,.30,9),back='matte')
    panel(B,'matte',lambda p:np.stack([p[:,0],p[:,1],.424+0*p[:,0]],1),[(-.90,-1.934),(-.935,-2.19),(-.80,-2.30),(-.40,-2.34),(.40,-2.34),(.80,-2.30),(.935,-2.19),(.90,-1.934)],r=0,noflange=True,sgn=-1)
    for x in(-.33,.33): ribbon(B,'matte',W,[(x*.9,.06),(x*.9,.27)],rprof([(.012,.001),(.010,-.006),(-.010,-.006),(-.012,.001)],.002,45)[::-1],caps=True)
def rear_bumper():
    bend(1.929,.455,.690,-1)
    F=bsurf(RP,.445,.690,.010,.016);z1=.668;s=lambda x:s_at(RP,x,1);B='body';k=RP.knots(7,.12);S0=lambda x:(s(x))
    pl=rrect(s(.275),s(-.275),.492,.628,.012);rf=[rrect(s(x+.062),s(x-.062),.548,.590,.008) for x in(.62,-.62)]
    bumper(RP,.445,z1,F,[pl,*rf],2.16,1,lambda x,y:-.003*(x/.9)**2,[.49,.63])
    panel(B,'matte',deep(F,.026),offs(pl,.006),r=0,noflange=True,gu=k,gv=[.56]);ribbon(B,'gloss',F,offs(pl,0),rprof([(-.0004,-.02),(-.0004,.0008),(-.006,-.002),(-.0065,-.03)],.002,90),closed=True)
    f=onto(F,(RP.len/2,.553));bar(B,'gloss',f,rrect(-.225,.225,-.054,.054,.006),-.026,-.019,.0018,2)      # 空白牌托
    for x in(-.12,.12): bar(B,'gloss',f.sh(x,.0655,-.026),rrect(-.024,.024,-.007,.007,.003),0,.014,.002,2);bar(B,'lens',f.sh(x,.0588,-.018),rrect(-.017,.017,-.0025,.0015,.0008,45),0,.004,.0006,1)
    for R in rf:
        panel(B,'lampred',deep(F,.022),offs(R,.004),r=0,noflange=True,gu=k);panel(B,'lensred',F,offs(R,-.0025),r=.003,depth=.012,gu=k,gv=[.569])
    for x in(-.42,.42,-.75,.75): f=onto(F,(s(x),.60));lathe(B,'gloss',f,rprof([(.0098,-.003),(.0098,.0016),(.0084,.0016),(.0080,.0008),(0,.0012)],.0004,90),16)
    # 踏脚防滑垫
    zt=z1+.030;f=frame((0,2.275,zt-.001),(1,0,0),(0,1,0));bar(B,'matte',f,rrect(-.50,.50,-.026,.026,.008),0,.0035,.0012,2)
    for i in range(25): bar(B,'matte',f.sh(-.48+.04*i,0,.003),rrect(-.006,.006,-.020,.020,.002,90),0,.0028,.001,1)
    panel(B,'matte',lambda p:np.stack([-p[:,0],np.full(len(p),2.16),p[:,1]],1),[(-.80,.45),(.80,.45),(.80,.70),(-.80,.70)],r=0,noflange=True)
    panel(B,'matte',lambda p:np.stack([p[:,0],p[:,1],.452+0*p[:,0]],1),[(-.93,1.868),(.93,1.868),(.93,2.20),(.78,2.31),(-.78,2.31),(-.93,2.20)],r=0,noflange=True,sgn=-1)
    # 拖车钩座
    bar(B,'matte',frame((0,2.13,.405),(-1,0,0),(0,0,1)),rrect(-.045,.045,-.04,.04,.008),0,.17,.004,2);bar(B,'gloss',frame((0,2.30,.405),(-1,0,0),(0,0,1)),rrect(-.034,.034,-.029,.029,.006),0,.006,.002,2)

# ───────────── 尾灯 / 转向灯 ─────────────
TX,TZ,TW2,TH=.731,.858,.0445,.150
def lamps():
    B='body';y=float(Yrear(TX,TZ));f=frame((TX,y,TZ),(-1,.03,0),(0,0,1));w,h=TW2,TH
    O=rrect(-w,w,-h,h,.016);I=rrect(-w+.0095,w-.0095,-h+.0095,h-.0095,.009)
    panel(B,'gloss',f.at(.082),O,[I],r=.009,seg=4,depth=.10,hr=.0022,hd=.06,mir=True)
    D=lambda p:f_uv(f.at(.0815))(p)+np.outer(.0045*(1-(p[:,0]/w)**2*.8)*(1-(p[:,1]/h)**4*.5),f.w)
    J=offs(I,-.0012);zz=(-.052,.052)
    seg=[(-h+.0107,zz[0]-.0011,'lensred'),(zz[0]+.0011,zz[1]-.0011,'lensred'),(zz[1]+.0011,h-.0107,'lens')]
    uw=w-.0107
    for a,b,m in seg: panel(B,m,D,rrect(-uw,uw,a,b,.007 if m!='lensred' or a<-.06 else .002),r=.0025,seg=3,depth=.010,gu=[-.02,0,.02],gv=[(a+b)/2],mir=True)
    for z in zz: bar(B,'gloss',f.sh(0,z,.05),rrect(-uw-.002,uw+.002,-.0016,.0016,.0006,45),0,.029,.0006,1,mir=True)
    panel(B,'lampred',f.at(.040),offs(I,.002),r=0,noflange=True,mir=True)
    for i in range(14):   # 竖向导光柱 + 反射棱
        z=-h+.022+.0196*i
        if min(abs(z-q) for q in zz)<.008: continue
        bar(B,'lampred',f.sh(0,z,.040),rrect(-.030,.030,-.0075,.0075,.002,90),0,.010,.003,1,mir=True)
    for u in(-.020,.020): ribbon(B,'lampred',f_uv(f.at(.052)),[(u,-h+.016),(u,h-.016)],rprof([(.0055,-.006),(.0055,.010),(-.0055,.010),(-.0055,-.006)],.0028,45),mir=True,ang=50)
    # 灯体底座与车身的密封垫
    ribbon(B,'matte',f_uv(f),offs(O,0),rprof([(.006,-.02),(.0055,.006),(-.002,.0085)],.002,45),closed=True,mir=True)
    # 高位刹车灯
    g=onto(REAR,(0,1.889));panel(B,'gloss',f_uv(g.at(.010)),rrect(-.15,.15,-.016,.016,.008),[rrect(-.142,.142,-.0095,.0095,.005)],r=.004,seg=3,depth=.02,hr=.0012,hd=.008)
    panel(B,'lampred',f_uv(g.at(.003)),rrect(-.143,.143,-.0105,.0105,.005),r=0,noflange=True);panel(B,'lensred',f_uv(g.at(.0098)),rrect(-.1412,.1412,-.0088,.0088,.0045),r=.002,depth=.005)
    # 翼子板独立转向灯
    p=A([.757,-1.945]);f=onto(FTOP,p);f=frame(f.o,(0.0,1,.10),(-1,0,-.02))   # u=+y, v=-x -> w=+z
    if f.w[2]<0: f=frame(f.o,-f.u,f.v)
    b=lambda s,t:fil([(-.092*s,-.040*t,.030*t),(.078*s,-.034*t,.022*t),(.078*s,.034*t,.022*t),(-.092*s,.040*t,.030*t)],da=11)
    panel(B,'matte',f_uv(f.at(.004)),offs(b(1,1),.0045),r=.0025,depth=.012,mir=True)
    panel(B,'gloss',f_uv(f.at(.014)),b(1,1),r=.005,seg=4,depth=.022,mir=True)
    Lz=lambda p:f_uv(f.at(.050))(p)+np.outer(.004*(1-(p[:,0]/.09)**2)-.045*np.maximum(-p[:,0]-.0,0)**1*.45,f.w)
    panel(B,'lens',Lz,offs(b(1,1),-.0065),r=.019,seg=5,depth=.040,gu=lin(-.05,.05,5),gv=[-.012,.012],mir=True,maxl=.03)
    panel(B,'lampin',f_uv(f.at(.0145)),offs(b(1,1),-.0072),r=0,noflange=True,mir=True)
    for i in range(6): bar(B,'lampin',f.sh(-.050+.020*i,0,.014),rrect(-.0072,.0072,-.021,.021,.003,90),0,.008,.003,1,mir=True)
    bar(B,'drl',f.sh(-.005,0,.022),rrect(-.052,.052,-.0035,.0035,.0015,45),0,.0045,.0012,2,mir=True)

# ───────────── 侧面附件 ─────────────
def trim():
    ZS=1.062;pr=rprof([(.0205,-.002),(.0195,.0095),(.0100,.0128),(-.0100,.0128),(-.0195,.0095),(-.0205,-.002)],.0035,25);pc=rprof([(.0072,.0105),(.0062,.0150),(-.0062,.0150),(-.0072,.0105)],.0022,25)
    for g,a,b in(('body',yq+.006,-.7065),('doorFL',-.6935,.2580),('doorRL',.2740,1.1600),('body',1.1760,2.128)):
        F=QUARTs if a>1 else SIDE
        ribbon(g,'matte',F,[(a,ZS),(b,ZS)],pr,mir=True,gu=lin(a,b,5));ribbon(g,'chrome',F,[(a+.004,ZS),(b-.004,ZS)],pc,mir=True,gu=lin(a,b,5),ang=55)
    # 铰链
    for g,yh in(('doorFL',-.7105),('doorRL',.2795)):
        for z in(.665,.985):
            x=float(X(yh,z))+.0085;f=frame((x,yh,z),(1,0,0),(0,1,0));h=.044
            lathe('body' if g=='doorFL' else g,'paintA',f,rprof([(0,-h-.003),(.0085,-h-.003),(.0108,-h),(.0108,-h*.34)],.0018,45)+0 if False else [(0,-h-.004),(.0080,-h-.004),(.0108,-h),(.0108,-h*.35),(.0098,-h*.35+.0008)],20,mir=True)
            lathe(g,'paintA',f,[(.0098,-h*.35+.0004),(.0108,-h*.35+.0012),(.0108,h*.35-.0012),(.0098,h*.35-.0004)],20,mir=True)
            lathe('body' if g=='doorFL' else g,'paintA',f,[(.0098,h*.35-.0008),(.0108,h*.35),(.0108,h),(.0080,h+.004),(0,h+.004)],20,mir=True)
            s=onto(SIDE,(yh+.030,z));bar(g,'paintA',s,fil([(-.024,-.014),(.018,-.024),(.026,-.018),(.026,.018),(.018,.024),(-.024,.014)],.004),-.002,.0052,.0018,1,mir=True)
            for v in(-.012,.012): lathe(g,'gloss',s.sh(.012,v,.0050),[(.0062,-.001),(.0062,.0026),(.0052,.0034),(0,.0034)],6,ang=20,mir=True)
            if g=='doorFL':
                s=onto(SIDE,(yh-.030,z));bar('body','paintA',s,fil([(-.026,-.018),(-.018,-.024),(.024,-.014),(.024,.014),(-.018,.024),(-.026,.018)],.004),-.002,.0052,.0018,1,mir=True)
                for v in(-.012,.012): lathe('body','gloss',s.sh(-.012,v,.0050),[(.0062,-.001),(.0062,.0026),(.0052,.0034),(0,.0034)],6,ang=20,mir=True)
    for g,y in(('doorFL',.150),('doorRL',1.052)): handle(g,onto(SIDE,(y,1.165)),True)
def handle(g,f,mir):
    """外露按钮式把手：底座凹盘 + 握把 + 圆按钮；u 向后为按钮端"""
    slab(g,'gloss',f,rrect(-.092,.082,-.0215,.0215,.010),.0045,.0025,2,mir=mir)
    P=[(-.074,0,.002),(-.071,0,.020),(-.060,0,.034),(-.040,0,.0395),(.0,0,.0400),(.030,0,.0385),(.046,0,.034)]
    q=fil([(a,c) for a,_,c in P],.012,24,closed=False);tube(g,'gloss',[f.p(a,0,c) for a,c in q],1,sq=(.0125,.0062),mir=mir)
    bar(g,'gloss',f.sh(.056,0),rrect(-.018,.020,-.0165,.0165,.007),.002,.041,.0035,2,mir=mir)
    lathe(g,'chrome',f.sh(.057,0,.041),[(.0118,-.002),(.0118,.0045),(.0105,.0062),(.0085,.0060),(0,.0052)],28,mir=mir)
def mirrors():
    g='doorFL';C=A([1.022,-.575,1.418]);W,H=.112,.088
    E=lambda t,n:(np.sign(np.cos(t))*np.abs(np.cos(t))**n,np.sign(np.sin(t))*np.abs(np.sin(t))**n)
    # u 角度(xz 平面), v 0(后口)->1(前端)
    def F(p):
        c,s=E(p[:,0],.55);v=p[:,1];k=np.where(v<.35,1-.02*(v/.35)**2,.98*np.sqrt(np.maximum(1-((v-.35)/.65)**2.3,0))*1.0)
        y=np.where(v<.35,.052-.070*(v/.35),-.018-.062*np.sin(np.clip((v-.35)/.65,0,1)*math.pi/2));tw=.02*(v)
        x=C[0]+W*c*k;return np.stack([x,C[1]+y-.10*(x-C[0])*-1*.6,C[2]+H*s*k*(1-.05*c)-.004*v],1)
    t=lin(0,2*math.pi,45)[:-1];V=[];nu=len(t)
    # 角向重采样：圆角处更密
    vv=[0,.18,.35,.47,.59,.70,.80,.88,.94,.98,.996]
    for v in vv: V.append(F(np.stack([t,np.full(nu,v)],1)))
    V=np.concatenate(V+[F(A([[0,.9999]]))*0+V[-1].mean(0)-A([0,.0006,0])]);cap=[];low=[];n=len(vv)
    for j in range(n):
        for i in range(nu):
            i2=(i+1)%nu;f=(j*nu+i,j*nu+i2,(j+1)*nu+i2,(j+1)*nu+i) if j<n-1 else (j*nu+i,j*nu+i2,n*nu)
            zc=np.mean([V[k][2] for k in f])-C[2];cap.append(f)
    allN=wnorm(V,cap,60);k=0;A1=[[],[]];N1=[[],[]]
    for f in cap:
        ai=(f[0]%nu+.5)/nu*2;w=0;A1[w].append(f);N1[w]+=allN[k:k+len(f)];k+=len(f)
    emit(g,'paintA',V,A1[0],N1[0],None,True)
    R=frame(C+[0,.052,0],(-1,-.06,0),(0,0,1));ts=lin(0,2*math.pi,45)[:-1];c,s=E(ts,.55)
    rim=np.stack([-W*c,H*s*(1-.05*c)],1);rim=rim[::-1] if area2(rim)<0 else rim
    ribbon(g,'gloss',f_uv(R),offs(rim,.0004),rprof([(.0,-.003),(.0,.0035),(-.006,.0035),(-.0085,-.007),(-.0085,-.016)],.0018,90),closed=True,mir=True)
    MF=lambda p:f_uv(R.at(-.0105))(p)+np.outer(.003*(1-(p[:,0]/.11)**2),R.w)
    panel(g,'mirror',MF,offs(rim,-.0105),r=.0012,depth=.004,gu=lin(-.08,.08,5),gv=[-.04,0,.04],mir=True);panel(g,'matte',f_uv(R.at(-.0145)),offs(rim,-.006),r=0,noflange=True,mir=True)
    # 转向灯条：贴在壳体外前侧
    def G2(p):
        v,h=p[:,0],p[:,1];q=np.abs(h/H)**(2/.55);c=np.maximum(1-q,0)**(.55/2);Q=F(np.stack([0*v,v],1));k=(Q[:,0]-C[0])/W
        x=C[0]+W*c*k;Q[:,1]+=.06*(x-Q[:,0]);Q[:,0]=x;Q[:,2]=C[2]+.006+h*k*.6+h*.4-.004*v;return Q
    sg=1 if (nrm(G2,A([[.5,0.]]))[0]@A([1,-.3,0]))>0 else -1
    for m,o,d in(('gloss',.0006,.0035),('lens',.0024,0)):
        panel(g,m,lambda p,o=o:G2(p)+nrm(G2,p,sg,1e-4)*o,[(.22-d*3,-.0065-d),(.80+d*2,-.0065-d),(.80+d*2,.0065+d),(.22-d*3,.0065+d)],r=0,skirt=lambda P,Nq,T,p:[(P-Nq*.004,T)],gu=lin(.27,.76,14),gv=[-.003,.003],sgn=sg,mir=True,gap=.001)
    # 支臂与底座
    b=onto(SIDE,(-.575,1.322));slab(g,'gloss',b,fil([(-.055,-.026),(.050,-.026),(.044,.026),(-.030,.026)],.010),.010,.004,4,mir=True)
    P=[];c0=b.p(0,0,.004);c1=A([.985,-.572,1.345]);pts=fil([tuple(c0[[0,2]]),(c0[0]+.075,c0[2]+.004),(c1[0]+.012,1.368)],.05,10,closed=False)
    tube(g,'gloss',[(x,-.575+.002*i,z) for i,(x,z) in enumerate(pts)],1,sq=(.030,.0115),mir=True)

# ───────────── 尾门 ─────────────
TG=rrect(-XT,XT,ZT0,ZT1,.030,18);WT=rrect(-.535,.535,1.372,1.800,.045,15);HX=XT+.0105;HY=2.222
SP=A([0.,2.196,1.085])
def tailgate():
    g='trunk';gu=lin(-.55,.55,11);zz=[.8,.92,1.04,1.16,1.28,1.44,1.58,1.72]
    panel(g,'paintA',REAR,TG,[WT],r=.0038,seg=3,depth=.070,hr=.005,hd=.07,gu=gu,gv=zz,back='matte')
    glass(g,REAR,WT,.012,.026,gu=gu,gv=[1.5,1.65])
    ribbon(g,'matte',deep(REAR,.012),offs(WT,-.012),[(.004,-.002),(-.004,-.008),(-.010,-.05),(-.012,-.0585),(-.012,-.0605),(.020,-.0605)],closed=True)
    ribbon(g,'matte',deep(REAR,.070),offs(TG,-.016),[(-.006,0),(-.0052,-.0045),(0,-.0065),(.0052,-.0045),(.006,0)],closed=True)
    q=offs(TG,2*G)
    ribbon('body','paintA',REAR,q,rprof([(.0006,-.014),(.0006,-.079),(-.021,-.079),(-.024,-.082),(-.024,-.120)],.004,30),closed=True,ang=30)
    ribbon('body','matte',REAR,offs(TG,-.014),rprof([(.0055,-.079),(.0058,-.0745),(0,-.0725),(-.0058,-.0745),(-.0075,-.086),(-.0075,-.118),(-.0068,-.1185)],.002,45),closed=True)
    panel('body','paintA',REAR,[(-XT-2*G,.60),(XT+2*G,.60),(XT+2*G,ZT0-.0042),(-XT-2*G,ZT0-.0042)],r=.003,rf=lambda p:(p[:,1]>.69).astype(float),depth=.02,gu=gu,gv=[.65])
    # 备胎罩
    f=frame(SP,(-1,0,0),(0,0,1));R=.384
    lathe(g,'matte',f,rprof([(.13,-.006),(.13,.030),(.09,.055)],.006,25),40)
    lathe(g,'paintA',f,rprof([(.05,.046),(.366,.046),(R,.064),(R+.0015,.17),(R,.288)],.012,24),72)
    lathe(g,'chrome',f,rprof([(R-.004,.284),(R+.0035,.2885),(R+.001,.306),(R-.018,.326),(R-.034,.3295),(R-.037,.318)],.006,30),72,ang=60)
    face=[(R-.0365,.312),(R-.0385,.3255)]+[(r,.3255+.018*(1-(r/.346)**2)) for r in lin(.338,.232,3)]+[(.226,.3265+.0085),(.216,.3265+.0065)]+[(r,.3335+.0045*(1-(r/.214)**2)) for r in lin(.206,0,4)]
    lathe(g,'paintA',f,face,72,ang=50)
    # 铰链
    for z in(.86,1.62):
        x=HX;y=HY;h=.046;c=frame((x,y,z),(1,0,0),(0,1,0))
        lathe('body','paintA',c,[(0,-h-.004),(.0085,-h-.004),(.0115,-h),(.0115,-h*.35),(.010,-h*.35+.0008)],20);lathe('body','paintA',c,[(.010,h*.35-.0008),(.0115,h*.35),(.0115,h),(.0085,h+.004),(0,h+.004)],20)
        lathe(g,'paintA',c,[(.010,-h*.35+.0004),(.0115,-h*.35+.0012),(.0115,h*.35-.0012),(.010,h*.35-.0004)],20)
        s=onto(REAR,(-XT+.034,z));bar(g,'paintA',s,fil([(-.044,-.015),(.020,-.026),(.030,-.018),(.030,.018),(.020,.026),(-.044,.015)],.004),-.002,.0065,.002,2)
        for v in(-.013,.013): lathe(g,'gloss',s.sh(.014,v,.0063),[(.0066,-.001),(.0066,.0028),(.0055,.0036),(0,.0036)],6,ang=20)
    handle(g,onto(REAR,(.505,1.085)),False)
    # 后雨刮
    p=onto(REAR,(0,1.832));lathe(g,'matte',p,rprof([(.019,-.002),(.019,.014),(.013,.022),(0,.023)],.004,30),24)
    tube(g,'matte',[p.p(0,0,.018),p.p(.05,-.012,.022),p.p(.15,-.045,.017),p.p(.22,-.066,.012)],1,sq=(.0085,.0038))
    ribbon(g,'matte',REAR,[(.415,1.772),(.035,1.762)],rprof([(.0075,.0045),(.0060,.0095),(0,.0125),(-.0060,.0095),(-.0075,.0045),(-.0012,.0035),(-.0010,-.0110),(.0010,-.0110),(.0012,.0035),(.0075,.0045)],.001,40))
    # 门锁
    for g2,yy in((g,0),):
        x=-XT;y=float(Yrear(x,1.0))-.040;bar(g2,'gloss',frame((x+.0002,y,1.0),(0,-1,0),(0,0,1)),rrect(-.018,.018,-.045,.045,.004),-.001,.0008,.0005,1)
        bar('body','chrome',frame((x-2*G-.0006,y,1.0),(0,1,0),(0,0,1)),rrect(-.013,.013,-.026,.026,.004),0,.0012,.0004,1)

# ───────────── 座舱内壳 / 底盘 ─────────────
FLZ,CGZ=.575,.722
def shell():
    B='body';M='matte'
    pl=lambda fn:(lambda p:fn(p[:,0],p[:,1]))
    d=2*G-.024
    IN=deep(SIDE,.118);aq=clipz(arch(ARR,.035)[::-1],.5605);O=[(-.76,.56),(aq[0,0],.56),*[tuple(q) for q in aq],(aq[-1,0],.56),(2.12,.56),(2.12,1.895),(dline(1.895)-.035,1.895),(-.735,1.30),(-.76,1.22)]
    panel(B,M,IN,O,[offs(FD,d),offs(RD,d),offs(WQ,-.012)],r=0,noflange=True,hnofl=True,sgn=-1,gu=[1.4,1.6,1.8,2.0],gv=gz,mir=True)
    panel(B,M,deep(REAR,.118),[(-.72,.58),(.72,.58),(.72,1.35),(.69,1.895),(-.69,1.895),(-.72,1.35)],[offs(TG,d)],r=0,noflange=True,hnofl=True,sgn=-1)
    panel(B,M,lambda p:ROOF(p*[1,1])*[1,1,0]+np.stack([0*p[:,0],0*p[:,0],1.893-.028*(p[:,0]/.76)**2-.012*((p[:,1]-.75)/1.3)**2],1),[(-.695,-.44),(.695,-.44),(.695,2.10),(-.695,2.10)],r=0,noflange=True,sgn=-1,gu=lin(-.6,.6,7),gv=lin(-.3,1.9,7))
    P=lambda z:pl(lambda x,y:np.stack([x,y,z+0*x],1))
    panel(B,M,pl(lambda x,y:np.stack([x,y,1.862+.28*(y+.47)-.028*(x/.76)**2],1)),[(-.69,-.470),(.69,-.470),(.69,-.38),(-.69,-.38)],r=0,noflange=True,sgn=-1,gu=lin(-.6,.6,7))   # 顶衬与风挡上沿内框的接缝
    panel(B,M,P(FLZ),[(-.78,-.76),(.78,-.76),(.78,.90),(.595,.935),(.595,1.16),(-.595,1.16),(-.595,.935),(-.78,.90)],r=0,noflange=True)
    panel(B,M,P(CGZ),[(-.595,1.15),(.595,1.15),(.595,1.975),(.72,1.985),(.72,2.10),(-.72,2.10),(-.72,1.985),(-.595,1.975)],r=0,noflange=True)
    panel(B,M,pl(lambda x,z:np.stack([x,1.15+0*x,z],1)),[(-.595,FLZ-.02),(.595,FLZ-.02),(.595,CGZ),(-.595,CGZ)],r=0,noflange=True)
    panel(B,M,pl(lambda x,z:np.stack([-x,-.745+0*x,z],1)),[(-.80,FLZ-.02),(.80,FLZ-.02),(.80,1.335),(-.80,1.335)],r=0,noflange=True)
    # 后轮包
    bar(B,M,frame((.88,0,0),(0,0,1),(0,1,0)),fil([(.60,.93),(.60,1.965),(.90,1.965),(.955,1.80),(.955,1.12),(.90,.955)],.03),-0.0,.31,.02,4,mir=False) if False else None
    for s in(1,-1):
        f=frame((.0,0,0),(0,1,0),(0,0,1)) if s>0 else frame((0,0,0),(0,-1,0),(0,0,1))
        q=fil([(.93,.530,.001),(1.965,.530,.001),(1.965,.535,.001),(1.965,.88),(1.86,.955),(1.04,.955),(.93,.86),(.93,.535,.001)],.05);q=q if s>0 else q*[-1,1]
        # 朝舱内的面
        g=frame((s*.575,0,0),(0,-s,0),(0,0,1));qq=np.stack([-s*q[:,0]*(1 if s>0 else -1),q[:,1]],1)
        panel(B,M,g,qq,r=.022,seg=4,skirt=lambda P,Nq,T,p:[(P-np.where((p[:,1]<.5325)[:,None],0*Nq,Nq*.17),T)])
    # 底盘
    U=lambda z,o:panel(B,M,P(z),o,r=.006,seg=1,depth=.03,sgn=-1)
    U(.452,[(-.604,-2.22),(.604,-2.22),(.604,2.17),(-.604,2.17)])
    U(.4705,[(.59,-.96),(.862,-.96),(.862,.965),(.59,.965)]);U(.4705,[(-.862,-.96),(-.59,-.96),(-.59,.965),(-.862,.965)])
    for x in(-.47,.47): bar(B,M,frame((x,-2.15,.415),(0,0,1),(1,0,0)),rrect(-.045,.045,-.035,.035,.01),0,4.2,.006,1)
    for y in(-.85,-.1,.65): bar(B,M,frame((-.47,y,.42),(0,1,0),(0,0,1)),rrect(-.035,.035,-.03,.03,.008),0,.94,.004,1)
    for y,xo in((YR,.0),(YF,.10)):
        tube(B,M,[(-.66,y,RW),(.66,y,RW)],.043,14);f=frame((xo,y,RW),(1,0,0),(0,0,1));lathe(B,M,f,[(0,-.17),(.07,-.16),(.12,-.10),(.135,0),(.12,.09),(.07,.14),(0,.145)],20,ang=50)
    bar(B,M,frame((-.12,.20,.405),(0,0,1),(1,0,0)),rrect(-.05,.05,-.10,.10,.04),0,.62,.03,3);bar(B,M,frame((.05,-1.0,.40),(0,0,1),(1,0,0)),rrect(-.05,.05,-.18,.18,.03),0,.75,.03,2)
    for s in(1,-1): tube(B,M,[(s*.10,.55,.385),(s*.35,.60,.385),(s*.62,.64,.385),(s*.70,.68,.383)],.030,12)

def build():
    fender();nose();hood();wsframe();roof();quarter();doors();flares();sill();front_bumper();rear_bumper();lamps();trim();mirrors();tailgate();shell()
for fn in(fender,nose,hood,wsframe,roof,quarter,doors,flares,sill,front_bumper,rear_bumper,lamps,trim,mirrors,tailgate,shell):
    n0=len(PARTS);fn();log(fn.__name__,sum(len(f)-2 for p in PARTS[n0:] for f in p['F']))

# ───────────── 合并 / 剔除 / UV ─────────────
hx=float(X(-.7105,.82))+.0085
HINGE={'doorFL':dict(o=[round(hx,4),-.7105,.82],axis=[0,0,-1],deg=70),'trunk':dict(o=[round(HX,4),HY,1.24],axis=[0,0,-1],deg=100)}
def rot(V,h):
    a=math.radians(h['deg'])*h['axis'][2];o=A(h['o']);d=V-o;c,s=math.cos(a),math.sin(a);return np.stack([d[:,0]*c-d[:,1]*s,d[:,0]*s+d[:,1]*c,d[:,2]],1)+o
def vis():
    clear={'glass','lens','lensred','lampglass'};random.seed(1);dirs=[]
    for k in range(72): z=1-2*(k+.5)/72;r=math.sqrt(1-z*z);a=k*2.39996;dirs.append(Vector((r*math.cos(a),r*math.sin(a),z)))
    for p in PARTS: p['vis']=np.zeros(len(p['F']))
    for op in(0,1):
        vs=[];ps=[];b=0
        for p in PARTS:
            V=rot(p['V'],HINGE[p['g']]) if op and p['g'] in HINGE else p['V'];p['Vo']=V
            if p['m'] in clear: continue
            vs+=[tuple(v) for v in V];ps+=[tuple(b+i for i in f) for f in p['F']];b+=len(V)
        bv=BVHTree.FromPolygons(vs,ps)
        # 贴地镜头也算可见：射线降到离地 4 cm 之前已经走出车身轮廓即可
        def free(o,d):
            if d.z<-.02:
                t=(o.z-.04)/-d.z;q=o+d*t
                if abs(q.x)<1.0 and -2.45<q.y<2.4: return False
                return bv.ray_cast(o,d,t)[0] is None
            return bv.ray_cast(o,d,7)[0] is None
        for p in PARTS:
            if op and p['g']=='body' and p['m'] not in('paintA','matte','chrome'): continue
            two=p['m'] in clear
            for i,f in enumerate(p['F']):
                q=p['Vo'][list(f)];c=q.mean(0);n=np.cross(q[1]-q[0],q[2]-q[0]) if len(q)==3 else np.cross(q[2]-q[0],q[3]-q[1])
                l=np.linalg.norm(n)
                if l<1e-14: continue
                n=Vector(n/l);c=Vector(c);h=0;need=0
                pts=[c+n*.0008]
                if l>1e-5: pts+=[Vector((c+(Vector(v)-c)*.8))+n*.0008 for v in q]
                if l>.004: pts+=[Vector((c+(Vector(v)-c)*.985))+n*.0008 for v in q]   # 长条面只露两端时，中段采样会误剔
                for o in pts:
                    for d in dirs:
                        k=d.dot(n)
                        if (abs(k) if two else k)>.05 and free(o,d): h+=1
                    if h and len(pts)>1: break
                p['vis'][i]=max(p['vis'][i],h/32)
def audit():
    """诊断：从背面能射到外界的面（翻面/漏洞），按源码行汇总面积"""
    random.seed(2);dirs=[Vector((math.sqrt(1-z*z)*math.cos(a),math.sqrt(1-z*z)*math.sin(a),z)) for k in range(24) for z,a in[(1-2*(k+.5)/24,k*2.39996)]];
    for op in(0,1):
        vs=[];ps=[];b=0;R=defaultdict(lambda:[0,0,0,[]]);W=[]
        for p in PARTS:
            V=rot(p['V'],HINGE[p['g']]) if op and p['g'] in HINGE else p['V'];W.append(V)
            if p['m'] in('glass','lens','lensred','lampglass'): continue
            vs+=[tuple(v) for v in V];ps+=[tuple(b+i for i in f) for f in p['F']];b+=len(V)
        for w in json.load(open(OUT+'/meta.json'))['wheels'] if os.path.exists(OUT+'/meta.json') else []:
            c=w['c'];n=24;b=len(vs)
            for x in(-w['w']/2,w['w']/2): vs+=[(c[0]+x,c[1]+w['r']*math.cos(2*math.pi*i/n),c[2]+w['r']*math.sin(2*math.pi*i/n)) for i in range(n)]
            ps+=[tuple(range(b,b+n)),tuple(range(b+n,b+2*n))]+[(b+i,b+(i+1)%n,b+n+(i+1)%n,b+n+i) for i in range(n)]
        bv=BVHTree.FromPolygons(vs,ps)
        for p,V in zip(PARTS,W):
            if p['m'] in('glass',): continue
            for f in p['F']:
                q=V[list(f)];c=q.mean(0);n=np.cross(q[1]-q[0],q[2]-q[0]) if len(q)==3 else np.cross(q[2]-q[0],q[3]-q[1]);l=np.linalg.norm(n)
                if l<2e-7: continue
                n=Vector(n/l);c=Vector(c);e=R[p['g'][:5]+' '+p['m'][:5]+' '+p['src']];e[2]+=l/2
                for s in(1,-1):
                    h=sum(1 for d in dirs if d.dot(n)*s>.05 and bv.ray_cast(c+n*s*.0006,d,7)[0] is None);e[0 if s>0 else 1]+=h/12*l/2
                    if s<0 and h: e[3].append((h*l,tuple(round(x,2) for x in c),tuple(round(x,1) for x in n)))
        print('AUDIT open' if op else 'AUDIT closed');T=sorted(R.items(),key=lambda x:-x[1][1])
        for k,e in T[:45]:
            if e[1]>1e-5: print('LOG  %-34s front %.4f back %.4f area %.4f'%(k,*e[:3]),sorted(e[3])[::-1][:3])
def finish():
    if '--audit' in ARG: audit();return
    if not FAST:
        vis();n0=n1=0
        for p in PARTS:
            n0+=sum(len(f)-2 for f in p['F'])
            k=p['vis']>0
            if not k.any() and not p['keep']: p['F']=[];continue
            ve=defaultdict(list)
            for i,f in enumerate(p['F']):
                for a,b in zip(f,f[1:]+f[:1]): ve[(min(a,b),max(a,b))].append(i)
            for _ in range(1):
                w=np.where(k)[0]
                for i in w:
                    f=p['F'][i]
                    for a,b in zip(f,f[1:]+f[:1]): k[ve[(min(a,b),max(a,b))]]=True
            o=[];N=[];U=[];q=0
            for i,f in enumerate(p['F']):
                if k[i]:
                    o.append(f);N+=list(p['N'][q:q+len(f)])
                    if p['UV'] is not None: U+=list(p['UV'][q:q+len(f)])
                q+=len(f)
            p['F'],p['N'],p['vis']=o,np.array(N),p['vis'][k]
            if p['UV'] is not None: p['UV']=np.array(U)
            n1+=sum(len(f)-2 for f in o)
        log('vis',n0,'->',n1)
        if '--tally' in ARG:
            t=defaultdict(lambda:[0,0,0.])
            for p in PARTS:
                e=t[p['src'].rstrip('R')+' '+p['m']];e[0]+=sum(len(f)-2 for f in p['F']);e[1]+=1
            for k,e in sorted(t.items(),key=lambda x:-x[1][0])[:70]: print('LOG  T',k,e[0],e[1])
    else:
        for p in PARTS: p['vis']=np.ones(len(p['F']))
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;res=[];grp=defaultdict(list)
    for p in PARTS:
        if p['F']: grp[(p['g'],p['m'])].append(p)
    for (g,m),L in sorted(grp.items()):
        V=[];F=[];N=[];U=[];S=[];Vi=[];b=0
        for pi,p in enumerate(L):
            used=np.unique(np.concatenate([np.array(f) for f in p['F']]));# 按位置焊接
            key={};mp={}
            for i in used:
                k=tuple(np.round(p['V'][i]*2e6).astype(int));
                if k not in key: key[k]=b+len(key);V.append(p['V'][i])
                mp[i]=key[k]
            b+=len(key);q=0
            for i,f in enumerate(p['F']):
                h=[mp[v] for v in f]
                if len(set(h))<len(h): q+=len(f);continue
                F.append(h);N.append(p['N'][q:q+len(f)]);U.append(p['UV'][q:q+len(f)]+[pi*7000.,0] if p['UV'] is not None else None);Vi.append(p['vis'][i]);q+=len(f)
        me=bpy.data.meshes.new(f'{g}__{m}');me.from_pydata([tuple(v) for v in V],[],F);
        if len(me.polygons)!=len(F): raise SystemExit('face count')
        me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m));o=bpy.data.objects.new(me.name,me);sc.collection.objects.link(o);res.append(o);o['cls']=m
        me.polygons.foreach_set('use_smooth',[True]*len(F))
        a=me.attributes.new('vis','FLOAT','FACE');a.data.foreach_set('value',Vi);a=me.attributes.new('own','BOOLEAN','FACE');a.data.foreach_set('value',[u is not None for u in U])
        a=me.attributes.new('nn','FLOAT_VECTOR','CORNER');a.data.foreach_set('vector',np.concatenate(N).astype(np.float32).ravel())
        uv=me.uv_layers.new(name='uv1');uv.data.foreach_set('uv',np.concatenate([u if u is not None else np.zeros((len(f),2)) for u,f in zip(U,F)]).astype(np.float32).ravel())
    log('objects',len(res))
    if not FAST: uvpack(res)
    for o in res:
        me=o.data;n=np.zeros(len(me.loops)*3,np.float32);me.attributes['nn'].data.foreach_get('vector',n);me.attributes.remove(me.attributes['nn'])
        for a in('own','vis'): me.attributes.remove(me.attributes[a])
        me.normals_split_custom_set([tuple(x) for x in n.reshape(-1,3)])
        for k in list(o.keys()): del o[k]
    tot=0
    for o in res: n=sum(len(p.vertices)-2 for p in o.data.polygons);tot+=n;print('LOG  ',o.name,n)
    log('TOTAL',tot);allv=np.concatenate([[v.co[:] for v in o.data.vertices] for o in res]);log('bbox',allv.min(0),allv.max(0))
    meta(tot);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=OUT+'/ext_suv.blend');log('saved')
def rasterpack(W,ISL,N=1240):
    """栅格位图打包：大岛用 FFT 相关找最低左位（可嵌进窗洞/轮拱），小岛按矩形填空；岛间距 >= 2 格 = 0.0016"""
    UVs={}
    for o in W: a=np.zeros(len(o.data.loops)*2,np.float32);o.data.uv_layers['uv1'].data.foreach_get('uv',a);UVs[o.name]=a.reshape(-1,2).astype(float)
    I=[]
    for n,fs in ISL:
        lo=np.unique(np.concatenate(fs));mp={l:i for i,l in enumerate(lo)};P=UVs[n][lo];P=P-P.mean(0);T=[(mp[f[0]],mp[f[i]],mp[f[i+1]]) for f in fs for i in range(1,len(f)-1)]
        best=min((np.prod(np.ptp(P@A([[math.cos(t),-math.sin(t)],[math.sin(t),math.cos(t)]]),axis=0)+1e-4),t) for t in np.radians(np.arange(0,90,3)))[1]
        c,q=math.cos(best),math.sin(best);P=P@A([[c,-q],[q,c]]);P=P-P.min(0)
        if np.ptp(P[:,0])<np.ptp(P[:,1]): P=np.stack([P[:,1].max()-P[:,1],P[:,0]],1)
        I.append((n,lo,P,np.array(T)))
    def rast(P,T,S):
        Q=P*S;w,h=(np.floor(Q.max(0)+1e-6).astype(int)+1);M=np.zeros((h,w),bool);tt=Q[T];lo=np.floor(tt.min(1)).astype(int);hi=np.floor(tt.max(1)).astype(int)
        for t,l,u in zip(tt,lo,hi):
            if (u-l).max()<=0: M[l[1],l[0]]=True;continue
            x=np.arange(l[0],min(u[0],w-1)+1)+.5;y=np.arange(l[1],min(u[1],h-1)+1)+.5;r=np.ones((len(y),len(x)),bool);cr=(t[1,0]-t[0,0])*(t[2,1]-t[0,1])-(t[1,1]-t[0,1])*(t[2,0]-t[0,0]);sg=1 if cr>=0 else -1
            for i in range(3):
                a,b=t[i],t[(i+1)%3];dx,dy=(b-a)*sg;r&=(dx*(y[:,None]-a[1])-dy*(x[None,:]-a[0])+(abs(dx)+abs(dy))*.5)>=-1e-9
            M[l[1]:l[1]+len(y),l[0]:l[0]+len(x)]|=r
        return M
    def dil(M):
        D=np.zeros((M.shape[0]+4,M.shape[1]+4),bool)
        for i in range(5):
            for j in range(5): D[i:i+M.shape[0],j:j+M.shape[1]]|=M
        return D
    L=1280 if N<=1280 else 2048
    def attempt(S):
        occ=np.zeros((N,N),bool);occ[0]=occ[-1]=True;occ[:,0]=occ[:,-1]=True;O=np.fft.rfft2(occ.astype(np.float32),(L,L));R=[None]*len(I)
        Ms=[rast(P,T,S) for _,_,P,T in I];od=sorted(range(len(I)),key=lambda i:-(max(Ms[i].shape)*4+Ms[i].size**.5));small=[]
        for i in od:
            M=Ms[i];h,w=M.shape
            if max(h,w)>N-4: return None
            if max(h,w)<46 and h*w<700: small.append(i);continue
            best=None
            for rot in(0,1):
                m=M if not rot else np.rot90(M);D=dil(m);hh,ww=D.shape
                if hh>N or ww>N: continue
                K=np.fft.rfft2(D.astype(np.float32),(L,L));C=np.fft.irfft2(O*np.conj(K),(L,L))[:N-hh+1,:N-ww+1]<.5
                ys=C.any(1)
                if not ys.any(): continue
                xs=C.argmax(1);ok=np.where(ys)[0];sc=(ok+hh)+.25*(xs[ok]+ww);k=sc.argmin();y=ok[k];v=(sc[k],rot,y,xs[y],m)
                if best is None or v[0]<best[0]: best=v
            if best is None: return None
            _,rot,y,x,m=best;y+=2;x+=2;occ[y:y+m.shape[0],x:x+m.shape[1]]|=m;E=np.zeros((N,N),np.float32);E[y:y+m.shape[0],x:x+m.shape[1]]=m;O+=np.fft.rfft2(E,(L,L));R[i]=(rot,x,y,m.shape)
        cls=defaultdict(list)
        for i in small: cls[Ms[i].shape].append(i)
        for (h,w),its in sorted(cls.items(),key=lambda c:-(max(c[0])*3+min(c[0]))):
            for rot in(0,1):
                if not its: break
                hh,ww=(h,w) if not rot else (w,h);c=np.zeros((N+1,N+1),np.int32);c[1:,1:]=occ.cumsum(0).cumsum(1);H,Wd=hh+4,ww+4
                C=(c[H:,Wd:]-c[:-H,Wd:]-c[H:,:-Wd]+c[:-H,:-Wd])==0;ys,xs=np.where(C);k=0
                while k<len(ys) and its:
                    y,x=ys[k],xs[k]
                    if occ[y:y+H,x:x+Wd].any(): k+=1;continue
                    i=its.pop();m=Ms[i] if not rot else np.rot90(Ms[i]);occ[y+2:y+2+hh,x+2:x+2+ww]|=m;R[i]=(rot,x+2,y+2,m.shape);k+=1
            if its: return None
        return R
    ar=sum(abs(np.cross(P[T][:,1]-P[T][:,0],P[T][:,2]-P[T][:,0])).sum()/2 for _,_,P,T in I);S=N*math.sqrt(PACK0/ar);R=None
    while R is None: S*=.965;R=attempt(S);log('pack try',round(S/N,4),'fill',round(ar*S*S/N/N,3),R is not None)
    for (n,lo,P,T),(rot,x,y,sh) in zip(I,R):
        Q=P*S
        if rot: Q=np.stack([Q[:,1],sh[0]-Q[:,0]],1)
        UVs[n][lo]=(Q+[x,y])/N
    for o in W: o.data.uv_layers['uv1'].data.foreach_set('uv',UVs[o.name].astype(np.float32).ravel())
PACK0=.70
def uvpack(res):
    CLEAN={'lampglass','lampred','lampin','drl'};W=[o for o in res if o['cls'] not in CLEAN]
    for o in res:
        if o['cls'] in CLEAN: o.data.uv_layers.remove(o.data.uv_layers['uv1'])
    bpy.ops.object.select_all(action='DESELECT')
    for o in W: o.select_set(True)
    bpy.context.view_layer.objects.active=W[0];bpy.context.scene.tool_settings.use_uv_select_sync=False
    for o in W:
        me=o.data;own=np.zeros(len(me.polygons),bool);me.attributes['own'].data.foreach_get('value',own);me.polygons.foreach_set('select',~own);me.update()
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_mode(type='FACE')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=0,area_weight=.6,correct_aspect=False,scale_to_bounds=False)
    bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();log('uv scaled');nis=0;ISL=[]
    for o in W:
        bm=bmesh.from_edit_mesh(o.data);uv=bm.loops.layers.uv['uv1'];lay=bm.faces.layers.float['vis'];seen=set()
        for f0 in bm.faces:
            if f0 in seen: continue
            st=[f0];seen.add(f0);isl=[]
            while st:
                f=st.pop();isl.append(f)
                for l in f.loops:
                    for l2 in l.link_loops:
                        if l2.face in seen: continue
                        if (l[uv].uv-l2.link_loop_next[uv].uv).length<1e-6 and (l.link_loop_next[uv].uv-l2[uv].uv).length<1e-6: seen.add(l2.face);st.append(l2.face)
            nis+=1;S=sum(f.calc_area() for f in isl);Q=sum(f.calc_area()*f[lay] for f in isl)/max(S,1e-9)
            s=.2 if Q<.06 else(.45 if Q<.18 else 1.)
            if o['cls']=='matte': s=min(s,.42)
            if S<.0004: s*=.7
            if s<1:
                c=sum((l[uv].uv for f in isl for l in f.loops),Vector((0,0)))/sum(len(f.loops) for f in isl)
                for f in isl:
                    for l in f.loops: l[uv].uv=c+(l[uv].uv-c)*s
            ISL.append((o.name,[[l.index for l in f.loops] for f in isl]))
        bmesh.update_edit_mesh(o.data)
    log('islands',nis)
    bpy.ops.object.mode_set(mode='OBJECT');rasterpack(W,ISL)
    a2=a3=0;lo=9;hi=-9
    for o in W:
        d=o.data.uv_layers['uv1'].data
        for p in o.data.polygons:
            u=[d[k].uv for k in p.loop_indices];a2+=abs(sum(u[i-1].x*u[i].y-u[i].x*u[i-1].y for i in range(len(u))))/2;a3+=p.area;lo=min(lo,*(min(x) for x in u));hi=max(hi,*(max(x) for x in u))
    log('uv fill',round(a2,3),'area m2',round(a3,2),'range',lo,hi)
def meta(tot):
    xi=round(float(X(.0,1.25))-.118,3);w=[dict(name=n,c=[s*.828,y,RW],r=RW,w=.30) for n,s,y in(('FL',1,YF),('RL',1,YR),('FR',-1,YF),('RR',-1,YR))]
    json.dump(dict(wheels=w,hinge=HINGE,
        cabin=dict(floor_z=FLZ,roof_in_z=1.880,x_in=xi,firewall_y=-.745,rear_y=2.05,windshield=[[-.75,1.33],[-.47,1.86]],belt_z=1.352,sill=dict(x=round(float(X(0,.57))-.118,3),z=.584),seat_front_y=.02,seat_rear_y=.88),
        trunk_bay=dict(x=[-.55,.55],y=[1.18,2.05],z=[CGZ,1.84]),dims=dict(l=4.92,w=1.96,h=1.96,wheelbase=2.89),tris=tot,
        notes='铰链均在 +X 侧：doorFL 绕前缘竖轴外开，trunk 侧开（把手在 -X 侧），备胎罩随 trunk；doorRL 与右侧门不开（右侧门并入 body）。'
              '全车宽含后视镜 2.27，dims.w 不含镜；最低点 z=0.217（挡泥板）。油箱盖在 -X 后侧围。玻璃为单层面，需双面或按外侧渲染。'
              '舱内 y 1.15 处地板由 0.575 抬到货舱 0.722；后轮包 |x|>0.575、y 0.93–1.965、z<0.955。轮拱净空按 r 0.425 / 宽 0.30 预留。'),open(OUT+'/meta.json','w'),ensure_ascii=False,indent=1)
finish()
