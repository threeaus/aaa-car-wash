"""每辆车的烘焙结果编码 + 轮子/界面/道具贴图 + 道具受光：python textures_car.py <车> <bake目录> <raw目录> <source/v2> <道具目录> <外观输出> <内饰输出>"""
import sys,os,json,struct
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,median_filter
from scipy.spatial import cKDTree
car,BK,RAW,SRC,PR,E,I=sys.argv[1:8];BK+='/';E+='/';I+='/';os.makedirs(E,exist_ok=True);os.makedirs(I,exist_ok=True)
def sv(p,a,q=88): Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(p,quality=q,subsampling=0,optimize=True);print(car,os.path.basename(p),os.path.getsize(p)//1024,'KB')
log=lambda c:np.log2(1+8*np.maximum(c,0))/9
def rs(a,w,h): return np.stack([np.asarray(Image.fromarray(a[...,k]).resize((w,h),Image.LANCZOS if a.shape[1]>w else Image.BICUBIC)) for k in range(3)],-1)
def load(n): return np.load(BK+n+'.npy').astype(np.float32)[::-1].copy()
def crev(a):
    l=a.mean(-1);ok=(l>gaussian_filter(l,14)*.22)&(l>1e-3);w=ok.astype(np.float32);W=gaussian_filter(w,7)+1e-4;b=np.stack([gaussian_filter(a[...,k]*w,7)/W for k in range(3)],-1)
    a=np.maximum(a,b*.42);k=np.minimum(1,(b.mean(-1)*3.2+.02)/(a.mean(-1)+1e-4));return a*k[...,None]
sv(E+'ext_ao.jpg',rs(load('ext_ao'),1024,1024)[...,0],86)
sv(E+'floor.jpg',log(gaussian_filter(load('floor_light'),(1.2,1.2,0))),90)
sv(I+'envi.jpg',log(load('envi')),93)
a=load('int_light');m=median_filter(a,(3,3,1));d=np.abs(a-m)/(m+.02);L=crev(np.where(d>.5,m,a));sv(I+'int_light.jpg',log(L),90)
lu=lambda c:c@np.array([.3,.55,.15],np.float32);e0=lu(rs(load('int_light'),1024,1024));r=[]
for k in 'xyz':
    e=lu(load('int_light'+k));w=((e0>2e-3)&(e>1e-4)).astype(np.float32);g=lambda x:gaussian_filter(x*w,1.1)/(gaussian_filter(w,1.1)+1e-4);r.append(np.where(gaussian_filter(w,1.1)>.05,g(e)/(g(e0)+1e-3),1))
sv(I+'int_dir.jpg',np.clip(np.stack(r,-1)*.5,0,1),90)
W=f'{SRC}/wheels/{car}/'
def cp(s,o,w=None,h=None,mode='L',q=88): im=Image.open(s).convert(mode);im=im.resize((w,h),Image.LANCZOS) if w else im;im.save(o,quality=q,subsampling=0,optimize=True);print(car,os.path.basename(o),os.path.getsize(o)//1024,'KB')
cp(W+'wheel_ao.png',E+'wheel_ao.jpg',512,512);cp(W+'tyre_h.png',E+'tyre_h.jpg',2048,256,q=90);cp(W+'tread_h.png',E+'tread_h.jpg',256,512)
cp(f'{SRC}/ui_{car}.png',I+'ui.jpg',1024,1024,'RGB',88)
cp(f'{PR}/props_{car}_c.jpg',I+'props_c.jpg',1024,1024,'RGB',88);cp(f'{PR}/props_{car}_orm.jpg',I+'props_orm.jpg',512,512,'RGB',86);cp(f'{PR}/props_{car}_n.jpg',I+'props_n.jpg',1024,1024,'RGB',88)
# 道具受光：取附近朝上内饰表面的光照图均值
b=open(I+'iprobe.bin','rb').read();n=struct.unpack('<I',b[:4])[0];h=json.loads(b[4:4+n]);o=4+n;dt={1:'<u2',2:'<i2',3:'<u4'};A=[np.frombuffer(b,dt[t],l,o+off) for t,off,l in h['buf']]
P=A[0].reshape(-1,4)[:,:3]/65535*h['scl']+np.array(h['org']);N=A[1].reshape(-1,4)[:,:3]/32767;U=A[2].reshape(-1,2)/65535
H=L.shape[0];C=L[np.clip(((1-U[:,1])*H).astype(int),0,H-1),np.clip((U[:,0]*H).astype(int),0,H-1)];up=N[:,1]>.35;T=cKDTree(P[up]);C=C[up];out=[]
for p in h['props']: dd,ii=T.query(np.array(p['p'])+[0,.02,0],k=24);w=np.exp(-(dd/.09)**2)+1e-6;e=(C[ii]*w[:,None]).sum(0)/w.sum();out.append([round(float(x),4) for x in e])
json.dump(out,open(I+'plit.json','w'));print(car,'plit',np.round(np.array(out).mean(-1),2))
