"""越野车内饰用的几何核心：取自 build_suv.py（曲面钣金 panel / 扫掠 ribbon / 车削 lathe / 倒角块 bar），
改成内饰分组、材质槽与点属性。曲面 F(uv)->xyz，法线=Pu x Pv 朝外；PARTS 收集所有硬质件。"""
import math,sys
import numpy as np
from collections import defaultdict
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
A=np.array;PARTS=[]
def nz(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
RIGHT={'doorFL':'cabin','doorRL':'cabin'}
CUR=dict(w=1.,qf=None)   # 当前部件的贴图密度权重 / 屏幕 uv 函数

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
    src=srcline();PARTS.append(dict(g=g,m=m,V=V,F=F2,N=np.array(N2),UV=np.array(U2) if UV is not None else None,keep=keep,src=src,w=CUR['w'],qf=CUR['qf']))
    if mir:
        s=A([-1,1,1]);F3=[];N3=[];U3=[];k=0
        for f in F2:
            n=len(f);F3.append(f[::-1]);N3+=[N2[k+n-1-j]*s for j in range(n)]
            if UV is not None: U3+=[U2[k+n-1-j]*A([-1,1]) for j in range(n)]
            k+=n
        PARTS.append(dict(g=RIGHT.get(g,g),m=m,V=V*s,F=F3,N=np.array(N3),UV=np.array(U3) if UV is not None else None,keep=keep,src=src+'R',w=CUR['w'],qf=(lambda P,q=CUR['qf']:q(P*A([-1,1,1]))) if CUR['qf'] else None))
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
# ───────────── 外观基准曲面与开口轮廓（与 build_suv.py 保持一致） ─────────────
def lin(a,b,n): return np.linspace(a,b,n)
def ss(t): t=np.clip(t,0,1);return t*t*(3-2*t)
def softp(t,w): return w*np.logaddexp(0,t/w)

# ───────────── 主曲面 ─────────────
YF,YR=-1.445,1.445;RW=.40;ZB=1.30
def X(y,z):
    x=.866-.012*((z-1.06)/.55)**2-.080*softp(z-ZB,.006)-.010*((y-.25)/2)**2
    return x-.030*np.minimum(y+1.2,0)**2
def Yfront(x,z): return -1.985+.060*x*x+.05*(z-.85)+.10*(z-.85)**2
def Yrear(x,z): return 2.205-.030*x*x-.030*(z-.9)-.018*((z-.9)/.9)**2
SIDE=lambda p:np.stack([X(p[:,0],p[:,1]),p[:,0],p[:,1]],1)
REAR=lambda p:np.stack([-p[:,0],Yrear(p[:,0],p[:,1]),p[:,1]],1)
def deep(F,d): return lambda p:F(p)-nrm(F,p)*d
TW=math.radians(29.5);CT,ST=math.cos(TW),math.sin(TW)
def WS(p):  # u=x, v=沿风挡斜长
    x,t=p[:,0],p[:,1];return np.stack([x,-.815+t*ST+.075*x*x-.012*(1-((t-.33)/.36)**2)*0,1.30+t*CT],1)
G=.0021                                  # 半缝宽
def dline(z): return -.70+math.tan(TW)*max(0,z-ZB)
ZD0,ZD1=.565,1.882
FD=fil([(-.70,ZD0,.025),(.264,ZD0,.03),(.264,ZD1,.022),(dline(ZD1),ZD1,.035),(-.70,ZB,.03)],da=18)
RD=fil([(.2684,ZD0,.03),(.893,ZD0,.045),(1.085,.968,.13),(1.166,.99,.03),(1.166,ZD1,.022),(.2684,ZD1,.022)],da=18)
WFD=fil([(-.618,1.352,.028),(.208,1.352,.03),(.208,1.842,.03),(-.618+math.tan(TW)*.49,1.842,.03)],da=22.5)
WRD=rrect(.324,1.110,1.352,1.842,.03);WQ=rrect(1.232,2.022,1.352,1.842,.03)
TG=rrect(-.642,.642,.706,1.862,.030,18);WT=rrect(-.535,.535,1.372,1.800,.045,15)
def wt(w):
    CUR['w']=w
