# 厚沫盖在车上是一层圆滑的壳：门缝、格栅、台阶、后视镜根部都被埋平。这里离线把壳算好，游戏里 core/soft.js 读它，core/car.js 的 macN() 从零件表面走到壳面去画沫
# 用法：python3 tools/build_shell.py [sedan|sport|suv …]   读各车的 ext.bin，写同目录的 soft.bin；改过 ext.bin 就要重跑（一辆约一分钟，要 numpy/scipy/numba）
# 做法：窄于 12 厘米的缝填平 → 再用 14 厘米的大球裹一遍（大凹口也收成缓坡）→ 剔掉薄于 2.6 厘米的挂件（挡泥板、雨刮臂，抹圆后没有像样的朝向）→ 抹圆 → 整体外扩 1.5 厘米
# 文件：前 4 字节 = 三个方向各多少格 + 0，接三个 float32 = 角点（米），再接每格一字节：离壳面的距离 −6…+14 厘米（正数在壳里），x 走得最快，存的是与左边一格的差
import sys,os,json,struct,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import squeeze
import numpy as np
from numba import njit,prange
from scipy import ndimage as nd
from scipy.spatial import cKDTree
C=.036;R=.06;R1=.14;MG=.03;SMOOTH=.028;THIN=.013;KEEP=.008;GROW=.015
GAME=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','game');SRC={'sedan':'assets/car/','sport':'sport/assets/','suv':'suv/assets/'}
NOD={'lampred','lampin','drl','lampglass','liner'}   # 不沾沫的件（和 car.js 的 NODIRT 一致）不参与定范围
def load(p):
    b=squeeze.plain(open(p,'rb').read());n=struct.unpack('<I',b[:4])[0];h=json.loads(b[4:4+n]);T=[None,np.uint16,np.int16,np.uint32];o=[]
    def arr(i): t,s,l=h['buf'][i];return np.frombuffer(b,T[t],l,4+n+s)
    for m in h['meshes']: o.append((m['mat'],np.array(m['lo']),np.array(m['hi']),arr(m['a']['p'][0]).reshape(-1,4)[:,:3].astype(float)/65535*m['scl']+np.array(m['org']),arr(m['a']['i'][0]).reshape(-1,3).astype(int)))
    return o
@njit(cache=True,error_model='numpy')
def pt(px,py,pz,a,b,c):
    # 点到三角形的距离平方（Ericson）
    abx,aby,abz=b[0]-a[0],b[1]-a[1],b[2]-a[2];acx,acy,acz=c[0]-a[0],c[1]-a[1],c[2]-a[2];apx,apy,apz=px-a[0],py-a[1],pz-a[2]
    d1=abx*apx+aby*apy+abz*apz;d2=acx*apx+acy*apy+acz*apz
    if d1<=0 and d2<=0: return apx*apx+apy*apy+apz*apz
    bpx,bpy,bpz=px-b[0],py-b[1],pz-b[2];d3=abx*bpx+aby*bpy+abz*bpz;d4=acx*bpx+acy*bpy+acz*bpz
    if d3>=0 and d4<=d3: return bpx*bpx+bpy*bpy+bpz*bpz
    vc=d1*d4-d3*d2
    if vc<=0 and d1>=0 and d3<=0:
        v=d1/(d1-d3);x,y,z=apx-v*abx,apy-v*aby,apz-v*abz;return x*x+y*y+z*z
    cpx,cpy,cpz=px-c[0],py-c[1],pz-c[2];d5=abx*cpx+aby*cpy+abz*cpz;d6=acx*cpx+acy*cpy+acz*cpz
    if d6>=0 and d5<=d6: return cpx*cpx+cpy*cpy+cpz*cpz
    vb=d5*d2-d1*d6
    if vb<=0 and d2>=0 and d6<=0:
        w=d2/(d2-d6);x,y,z=apx-w*acx,apy-w*acy,apz-w*acz;return x*x+y*y+z*z
    va=d3*d6-d5*d4
    if va<=0 and d4-d3>=0 and d5-d6>=0:
        w=(d4-d3)/((d4-d3)+(d5-d6));x,y,z=bpx-w*(c[0]-b[0]),bpy-w*(c[1]-b[1]),bpz-w*(c[2]-b[2]);return x*x+y*y+z*z
    k=1./(va+vb+vc);v=vb*k;w=vc*k;x,y,z=apx-v*abx-w*acx,apy-v*aby-w*acy,apz-v*abz-w*acz;return x*x+y*y+z*z
@njit(cache=True,error_model='numpy')
def near(V,og,hh,N,B):
    D=np.full((N[0],N[1],N[2]),np.float32(B*B))
    for t in range(len(V)):
        a,b,c=V[t,0],V[t,1],V[t,2]
        L=max(np.abs(b-a).max(),np.abs(c-a).max());k=max(1,int(np.ceil(L/.12)))   # 大三角切小，免得包围盒太空
        for u in range(k):
            for v in range(k-u):
                for s in range(2):
                    if s and v>=k-u-1: continue
                    if s==0: p,q,r=a+(b-a)*(u/k)+(c-a)*(v/k),a+(b-a)*((u+1)/k)+(c-a)*(v/k),a+(b-a)*(u/k)+(c-a)*((v+1)/k)
                    else: p,q,r=a+(b-a)*((u+1)/k)+(c-a)*((v+1)/k),a+(b-a)*(u/k)+(c-a)*((v+1)/k),a+(b-a)*((u+1)/k)+(c-a)*(v/k)
                    i0=np.zeros(3,np.int64);i1=np.zeros(3,np.int64)
                    for j in range(3):
                        i0[j]=max(0,int(np.ceil((min(p[j],q[j],r[j])-B-og[j])/hh)));i1[j]=min(N[j]-1,int(np.floor((max(p[j],q[j],r[j])+B-og[j])/hh)))
                    for x in range(i0[0],i1[0]+1):
                        for y in range(i0[1],i1[1]+1):
                            for z in range(i0[2],i1[2]+1):
                                e=pt(og[0]+x*hh,og[1]+y*hh,og[2]+z*hh,p,q,r)
                                if e<D[x,y,z]: D[x,y,z]=e
    return np.sqrt(D)
@njit(parallel=True,cache=True)
def opening(S,h,r,top,lo,K):
    X,Y,Z=S.shape;O=np.full(S.shape,np.float32(lo))
    m=2*K+1;D=np.zeros((m,m,m),np.float32)
    for a in range(m):
        for b in range(m):
            for c in range(m): D[a,b,c]=h*np.sqrt((a-K)**2+(b-K)**2+(c-K)**2)
    for x in prange(X):
        for y in range(Y):
            for z in range(Z):
                if S[x,y,z]<=lo: continue
                v=np.float32(lo)
                if S[x,y,z]>=r: v=S[x,y,z]
                else:
                    for a in range(max(0,x-K),min(X,x+K+1)):
                        for b in range(max(0,y-K),min(Y,y+K+1)):
                            for c in range(max(0,z-K),min(Z,z+K+1)):
                                s=S[a,b,c]
                                if s>=r and s<=top:
                                    e=s-D[a-x+K,b-y+K,c-z+K]
                                    if e>v: v=e
                O[x,y,z]=v
    return O
def build(car):
    T0=time.time();M=load(f'{GAME}/{SRC[car]}ext.bin');lo=np.min([m[1] for m in M if m[0] not in NOD],0);hi=np.max([m[2] for m in M if m[0] not in NOD],0)
    n=np.ceil((hi-lo)/C).astype(int)+4;o=lo-1.5*C;F=4;hh=C/F;pad=4;N=(n+2*pad)*F;og=o-pad*C   # 细格 9 毫米，四周多留几格
    V=np.concatenate([P[I] for _,_,_,P,I in M]).astype(np.float64);V=V[np.linalg.norm(np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]),axis=1)>1e-10]
    B=R1+2*hh
    d=near(V,og,hh,N.astype(np.int64),B);print('  到面距离 %.1f 秒'%(time.time()-T0))
    # 车身里头当成实心，免得从车底绕进发动机舱、把格栅背面也当成外面。实心只到离各处表皮还有一截的地方，不能戳出车身
    sf=d<hh;has=sf.any(1);NY=d.shape[1];top=NY-1-np.argmax(sf[:,::-1],axis=1);bot=np.argmax(sf,axis=1)
    q=lambda m:int(round(m/hh))
    foot=has&((top-bot)*hh>.30);foot=nd.binary_erosion(foot,nd.generate_binary_structure(2,2),iterations=q(.25))
    top=nd.minimum_filter(np.where(has,top,0),2*q(.10)+1);bot=nd.maximum_filter(np.where(has,bot,NY),2*q(.10)+1)
    c=(lo+hi)/2;H=(hi-lo)/2;ax=og[0]+np.arange(N[0])*hh;foot&=(np.abs(ax-c[0])<H[0]-.42)[:,None]
    yy=np.arange(NY)[None,:,None];core=foot[:,None,:]&(yy<(top-q(.12))[:,None,:])&(yy>(bot+q(.08))[:,None,:]);d[core]=0;del core,sf
    big=d>R1;lab,k=nd.label(big);big=lab==lab[0,0,0];del lab
    D1=nd.distance_transform_edt(~big,sampling=hh).astype(np.float32)
    lim=R1-R+MG;fr=(d>R)&(D1<lim+hh);lab,k=nd.label(fr);w=lab[0,0,0];fr=lab==w;del lab
    # 外面区域的边界（离面正好 R）取精确点，再量每个粗格点到它的距离：缝窄过 2R 的都被填平，凹角变成圆角
    def skin(f,v,name):
        # f=v 的等值面上取精确点（沿梯度挪过去）；只要 fr 这一侧贴边的格子
        nb=nd.binary_dilation(~fr,iterations=1)&fr&(np.abs(f-v)<1.8*hh);I=np.array(np.nonzero(nb)).T;G=np.zeros((len(I),3),np.float32)
        for j in range(3):
            e=np.zeros(3,int);e[j]=1;p=np.minimum(I+e,np.array(f.shape)-1);m=np.maximum(I-e,0);G[:,j]=(f[tuple(p.T)]-f[tuple(m.T)])/(2*hh)
        gl=np.linalg.norm(G,axis=1);ok=gl>.6;y=og+I[ok]*hh-G[ok]/gl[ok][:,None]*(f[nb][ok]-v)[:,None];return y
    Y=np.concatenate([skin(d,R,'边界点'),skin(D1,lim,'包络点')]);del D1
    tr=cKDTree(Y)
    h2=C/2;N2=(n+2*pad)*2;gx=[og[k]+np.arange(N2[k])*h2 for k in range(3)]
    dc=d[::2,::2,::2];fc=fr[::2,::2,::2];S=np.where(fc,-dc,R*0+.5).astype(np.float32)   # 外面：负的到面距离
    Q=np.array(np.nonzero(~fc)).T;pts=og+Q*h2;dd,_=tr.query(pts,distance_upper_bound=R+.16,workers=-1);dd=np.minimum(dd,R+.16);S[~fc]=dd-R
    S=np.clip(S,-(R+2*hh),.16)
    # 薄件剔掉：先腐蚀再长回来，长不回来的就是薄的
    lw=float(S.min())+1e-4;K=int(np.ceil((THIN+3*h2-lw)/h2));T=np.minimum(S,opening(S,h2,THIN,THIN+3*h2,lw,K)+KEEP);print('  剔掉薄件 %d 格'%int(((S>-.01)&(S-T>.01)).sum()))
    q=slice(pad*2,-pad*2);W=nd.gaussian_filter(T,SMOOTH/h2,truncate=4.)[q,q,q][::2,::2,::2];assert W.shape==tuple(n)
    b=np.clip(np.round((W+GROW+.06)/.2*255),0,255).astype(np.uint8).transpose(2,1,0);d=np.diff(b.astype(int),axis=2,prepend=0).astype(np.uint8)
    f=f'{GAME}/{SRC[car]}soft.bin';open(f,'wb').write(struct.pack('<4B3f',*n,0,*(o-C/2))+d.tobytes());print('  ',car,tuple(n),os.path.getsize(f),'字节 %.1f 秒'%(time.time()-T0))
for c in sys.argv[1:] or list(SRC): print(c);build(c)
