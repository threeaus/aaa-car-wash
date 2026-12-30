"""int_suv.py 的图集打包：岛提取 + 栅格位图打包（rasterpack 取自 build_suv.py）"""
import math,time,os
import numpy as np
from collections import defaultdict
A=np.array;PACK0=float(os.environ.get('PACK0','.72'))
def log(*a): print('LOG',*a,flush=True)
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
def islands(F,U,key):
    """F[n,3] 顶点号, U[n,3,2]；共边且两端 uv 一致的面并成岛。key 不同的面不并"""
    n=len(F);par=np.arange(n)
    def find(i):
        while par[i]!=i: par[i]=par[par[i]];i=par[i]
        return i
    E={}
    for f in range(n):
        for i in range(3):
            j=(i+1)%3;a,b=F[f,i],F[f,j];ua,ub=U[f,i],U[f,j]
            if a>b: a,b,ua,ub=b,a,ub,ua
            for g,wa,wb in E.setdefault((a,b),[]):
                if key[g]==key[f] and abs(wa-ua).max()<1e-6 and abs(wb-ub).max()<1e-6: par[find(f)]=find(g)
            E[(a,b)].append((f,ua,ub))
    G=defaultdict(list)
    for f in range(n): G[find(f)].append(f)
    return list(G.values())
