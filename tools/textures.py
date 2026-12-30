"""烘焙结果编码 + 可平铺细节贴图。HDR 统一用 log2(1+8c)/9 存 8bit JPG"""
import numpy as np,sys,os
from PIL import Image
from scipy.ndimage import gaussian_filter,median_filter,distance_transform_edt
SP,OUT=sys.argv[1:3];BK=SP+'/'+(os.environ.get('BK') or 'bake')+'/';M=OUT+'/assets/';C=OUT+'/cabin/assets/';D=OUT+'/trim/assets/';E=OUT+'/wet/assets/'
for _ in (M,C,D,E): os.makedirs(_,exist_ok=True)
rng=np.random.default_rng(5)
def sv(p,a,q=88,sub=0): Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(p,quality=q,subsampling=sub,optimize=True);print(os.path.basename(p),os.path.getsize(p)//1024,'KB')
# 首包里只放小图，头一帧画完再换大的（core/view.js 的 soak）
def small(a,b): Image.open(a).resize((256,256),Image.LANCZOS).save(b,quality=90,subsampling=0,optimize=True)
log=lambda c:np.log2(1+8*np.maximum(c,0))/9
def rs(a,w,h): return np.stack([np.asarray(Image.fromarray(a[...,k]).resize((w,h),Image.LANCZOS if a.shape[1]>w else Image.BICUBIC)) for k in range(3)],-1)
def load(n): return np.load(BK+n+'.npy').astype(np.float32)[::-1].copy()
def bake():
    a=load('ext_ao');sv(M+'ext_ao.jpg',rs(a,1024,1024)[...,0],86)
    a=load('floor_light');a=gaussian_filter(a,(1.2,1.2,0));sv(M+'floor.jpg',log(a),90)
    a=load('room');y=a@np.array([.3,.55,.15]);c=a/(y[...,None]+1e-4);c=np.stack([median_filter(c[...,k],5) for k in range(3)],-1);sv(M+'room.jpg',log(c*y[...,None])+(rng.random(a.shape[:2])[...,None]-.5)/255,93)   # 暗部色噪会被 JPEG 放大成色块：只平滑色度
    a=load('envx');sv(M+'envx.jpg',log(a),93)
    a=load('envi');sv(C+'envi.jpg',log(a),93)
    a=load('int_light');m=median_filter(a,(3,3,1));d=np.abs(a-m)/(m+.02);a=np.where(d>.5,m,a);a=crev(a);sv(C+'int_light.jpg',log(a),90)
    lu=lambda c:c@np.array([.3,.55,.15],np.float32);e0=lu(rs(load('int_light'),1024,1024));r=[]
    for k in 'xyz':
        e=lu(load('int_light'+k));w=((e0>2e-3)&(e>1e-4)).astype(np.float32);g=lambda x:gaussian_filter(x*w,1.1)/(gaussian_filter(w,1.1)+1e-4);r.append(np.where(gaussian_filter(w,1.1)>.05,g(e)/(g(e0)+1e-3),1))
    sv(C+'int_dir.jpg',np.clip(np.stack(r,-1)*.5,0,1),90)
def crev(a):
    # 接缝处采样点落进相邻几何内部会得到近零值：用有效邻域的亮度兜底，保留正常接触阴影
    l=a.mean(-1);ok=(l>gaussian_filter(l,14)*.22)&(l>1e-3);w=ok.astype(np.float32);W=gaussian_filter(w,7)+1e-4;b=np.stack([gaussian_filter(a[...,k]*w,7)/W for k in range(3)],-1)
    a=np.maximum(a,b*.42);k=np.minimum(1,(b.mean(-1)*3.2+.02)/(a.mean(-1)+1e-4));return a*k[...,None]   # 细碎三角上的孤立亮点同理压回邻域水平
# ---- 周期噪声
def pn(n,f,seed):
    r=np.random.default_rng(seed);g=r.normal(size=(f,f));F=np.fft.fft2(g);x=np.arange(n)*f/n;i=np.floor(x).astype(int);t=x-i;t=t*t*t*(t*(t*6-15)+10)
    a=g[np.ix_(i%f,i%f)];b=g[np.ix_(i%f,(i+1)%f)];c=g[np.ix_((i+1)%f,i%f)];d=g[np.ix_((i+1)%f,(i+1)%f)];tx=t[None];ty=t[:,None]
    return (a*(1-tx)+b*tx)*(1-ty)+(c*(1-tx)+d*tx)*ty
def fbm(n,f,o,seed,g=.5): 
    s=0
    for k in range(o):
        if f*2**k>n: break
        s=s+pn(n,f*2**k,seed+k)*g**k
    return s
def nz(a,lo=1,hi=99): p,q=np.percentile(a,[lo,hi]);return np.clip((a-p)/(q-p),0,1)
def normal(h,s):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*s;dy=(np.roll(h,-1,0)-np.roll(h,1,0))*s;l=np.sqrt(dx*dx+dy*dy+1);return np.stack([-dx/l*.5+.5,dy/l*.5+.5],-1)
def grime(n=1024):
    fine=fbm(n,128,3,1,.8);mid=fbm(n,8,7,11,.62);R=nz(fine*.55+mid*.5)
    G=nz(fbm(n,3,8,31,.58))
    # 干涸水渍环 + 飞溅点
    B=np.zeros((n,n));yy,xx=np.mgrid[:n,:n]
    for _ in range(420):
        r=rng.pareto(2.2)*5+3;r=min(r,46);cx,cy=rng.uniform(0,n,2);dx=(xx-cx+n/2)%n-n/2;dy=(yy-cy+n/2)%n-n/2;d=np.hypot(dx,dy*rng.uniform(.8,1.2))
        s=np.exp(-((d-r)/(1.1+r*.05))**2)*rng.uniform(.4,1)+.22*(d<r);B=np.maximum(B,s)
    B=np.clip(B*(.6+.6*R),0,1);sv(M+'grime.jpg',np.stack([R,G,B],-1),88)
def beads(n=1024):
    H=np.zeros((n,n));Mk=np.zeros((n,n))
    occ=np.zeros((n,n),bool)
    for r0,cnt in((15,95),(11,230),(8,560),(5.5,1300),(3.6,3200),(2.3,4200)):
        for _ in range(cnt):
            r=r0*rng.uniform(.8,1.2);cx,cy=rng.integers(0,n,2);R=int(r*1.35)+2;ii=(np.arange(-R,R+1)+cy)%n;jj=(np.arange(-R,R+1)+cx)%n
            if occ[cy,cx] or occ[np.ix_(ii[::max(R//2,1)],jj[::max(R//2,1)])].any(): continue
            y,x=np.mgrid[-R:R+1,-R:R+1];a=rng.uniform(0,6.28);e=rng.uniform(1,1.18);u=(x*np.cos(a)+y*np.sin(a))*e;v=-x*np.sin(a)+y*np.cos(a);w=1+.07*np.sin(3*np.arctan2(v,u)+a);q=(u*u+v*v)/(r*r*w*w)
            h=np.sqrt(np.clip(1.0-q,0,1))*r*.62;I=np.ix_(ii,jj);H[I]=np.maximum(H[I],h);occ[I]|=q<1.12
            Mk[I]=np.where(q<1,np.maximum(Mk[I],.25+.75*(1-_/cnt*.6)*rng.uniform(.6,1)),Mk[I])
    H=gaussian_filter(H,.7,mode='wrap');N=normal(H,.85);sv(E+'beads.jpg',np.dstack([N,Mk]),93);small(E+'beads.jpg',M+'beads_s.jpg')
def foam(n=512):
    # 气泡：多尺度 Voronoi
    H=0
    for k,(c,w) in enumerate(((420,1.0),(1700,.55),(6000,.3))):
        p=np.random.default_rng(80+k).uniform(0,n,(c,2)).astype(int);g=np.ones((n*3,n*3),bool)
        for a in range(3):
            for b in range(3): g[p[:,0]+a*n,p[:,1]+b*n]=False
        d=distance_transform_edt(g)[n:2*n,n:2*n];s=n/np.sqrt(c);H=H+w*s*np.sqrt(np.clip(1-(d/(s*.78))**2,0,1))
    L=nz(fbm(n,5,5,60,.6));H2=H*.22+L*9;sv(M+'foam.jpg',np.dstack([normal(gaussian_filter(H2,.6,mode='wrap'),.5),nz(H)*.55+L*.45]),90)
def leather(n=1024):
    # 荔枝纹：抖动网格 Voronoi 的 F2-F1 给出凸粒与沟壑，叠加大小粒渐变、细毛孔、稀疏长褶。一块 = 0.11 m，粒径约 2.2 mm
    from scipy.spatial import cKDTree
    r=np.random.default_rng(3);c=50;g=np.stack(np.meshgrid(np.arange(c),np.arange(c)),-1).reshape(-1,2)+r.uniform(-.46,.46,(c*c,2))+.5;p=g/c*n
    q=np.concatenate([p+np.array([a,b])*n for a in(-1,0,1) for b in(-1,0,1)]);yy,xx=np.mgrid[:n,:n].astype(np.float32);w=6;xw=xx+w*fbm(n,14,3,91);yw=yy+w*fbm(n,14,3,95)
    d,i=cKDTree(q).query(np.stack([xw,yw],-1).reshape(-1,2),k=2);f=((d[:,1]-d[:,0]).reshape(n,n))/(n/c);id_=i[:,0].reshape(n,n)%len(p)
    h=1-np.exp(-np.clip(f,0,1)*4.2);h=h*(.72+.28*r.random(len(p))[id_]);h+=.10*fbm(n,170,2,7)
    cr=np.abs(fbm(n,5,4,40,.55));cr=np.exp(-(cr/.035)**2)*nz(fbm(n,3,2,60),40,95);h=gaussian_filter(h-cr*.55,.9,mode='wrap')
    sv(D+'leather_n.jpg',np.dstack([normal(h,2.1),nz(h,.5,99.5)]),92)
def carpet(n=1024):
    # 割绒：短纤维逐根压上去，倒向随低频场缓变。一块 = 0.13 m，纤维宽约 0.5 mm 长约 4 mm
    r=np.random.default_rng(9);H=np.zeros((n,n),np.float32);fl=fbm(n,3,3,21)*1.1;c=52000;px=r.uniform(0,n,c);py=r.uniform(0,n,c);z0=np.sort(r.uniform(0,1,c));a=fl[py.astype(int),px.astype(int)]+r.normal(0,.55,c)+.6;ln=r.uniform(16,34,c)
    for t in np.linspace(0,1,30):   # 尖端高、根部低
        for w in(-1.3,-.45,.45,1.3):
            x=(px+np.cos(a)*ln*t-np.sin(a)*w).astype(int)%n;y=(py+np.sin(a)*ln*t+np.cos(a)*w).astype(int)%n;np.maximum.at(H,(y,x),(z0*.62+t*.38)*(1-.10*abs(w)))
    H=gaussian_filter(H,.55,mode='wrap');sv(D+'carpet_n.jpg',np.dstack([normal(H,5.),np.zeros((n,n))]),88);sv(D+'carpet_h.jpg',nz(H,1,99.5),88)
def ph(n,w,o,q=86,box=None):
    im=Image.open(SP+'/ph/'+n).convert('RGB').resize((w,w),Image.LANCZOS);im.save(o,quality=q,subsampling=0,optimize=True);print(os.path.basename(o),os.path.getsize(o)//1024,'KB')
if __name__=='__main__':
    w=sys.argv[3]
    if w=='bake': bake()
    if w=='grime': grime()
    if w=='beads': beads()
    if w=='foam': foam()
    if w=='leather': leather()
    if w=='carpet': carpet()
