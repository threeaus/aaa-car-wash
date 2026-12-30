# 越野车尾门收纳网：源模型的细绳被可见性剔除切断，这里按原网格间距重建完整的菱形网。
# 用法: python3 fix_suv_net.py <raw/suv>   在 export_car.py 之后、pack_car.mjs 之前运行
import numpy as np,collections,sys,os,json
R=sys.argv[1];L=lambda n:(np.fromfile(f'{R}/{n}.v','<f4').reshape(-1,14),np.fromfile(f'{R}/{n}.i','<u4').reshape(-1,3))
N='int__trunk__belt';b,bi=L(N);T=np.concatenate([(lambda v,i:v[i])(*L('int__trunk__'+n)) for n in('carpet','plastic','leatherB','suede')])
def hit(x,y):
    a,q,c=T[:,0],T[:,1],T[:,2];d=(q[:,0]-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(q[:,1]-a[:,1]);ok=abs(d)>1e-10;d=np.where(ok,d,1)
    u=((x-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(y-a[:,1]))/d;w=((q[:,0]-a[:,0])*(y-a[:,1])-(x-a[:,0])*(q[:,1]-a[:,1]))/d;k=np.where(ok&(u>=-1e-6)&(w>=-1e-6)&(u+w<=1+1e-6))[0]
    r=a[k]*(1-u[k]-w[k])[:,None]+q[k]*u[k][:,None]+c[k]*w[k][:,None];r=r[r[:,2]<-2.05]
    return r[r[:,2].argmax()] if len(r) else None
p=list(range(len(b)))
def f(x):
    while p[x]!=x:x=p[x]
    return x
key={}
for i,v in enumerate(b[:,:3].round(4)):
    k=tuple(v)
    if k in key:p[f(i)]=f(key[k])
    else:key[k]=i
for t in bi:p[f(t[0])]=f(t[1]);p[f(t[1])]=f(t[2])
c=collections.defaultdict(list)
for i in range(len(b)):c[f(i)].append(i)
old=set(sum([v for v in c.values() if len(v)<=30 and b[v,0].max()<.045],[]));keep=[t for t in bi if t[0] not in old]
V,I=[list(x) for x in b],[list(t) for t in keep]
X0,X1,Y0,Y1,S,r=-.556,.030,.788,1.054,.0457,.0015
for s in(1,-1):
    lo,hi=(X0-Y1,X1-Y0) if s==1 else (X0+Y0,X1+Y1);k=lo+S*.6
    while k<hi:
        # x = k + s*y
        ys=sorted([(X0-k)*s,(X1-k)*s]);y0,y1=max(Y0,ys[0]),min(Y1,ys[1])
        if y1-y0>.012:
            n=max(2,int((y1-y0)/.045)+1);ring=[]
            for j in range(n+1):
                y=y0+(y1-y0)*j/n;x=k+s*y;h=hit(x,y)
                if h is None:h=hit(min(max(x,X0+.01),X1-.01),min(max(y,Y0+.01),Y1-.01))
                if h is None:continue
                g=np.sin(np.pi*min(1,max(0,(y-Y0)/(Y1-Y0))));z=h[2]+.004+.010*g+.0016*(s>0);t=np.array([s,1,0])/2**.5;u=np.array([t[1],-t[0],0]);base=len(V)
                for q in range(4):
                    a=q*np.pi/2+np.pi/4;m=u*np.cos(a)+np.array([0,0,1])*np.sin(a);w=np.zeros(14);w[:3]=np.array([x,y,z])+m*r;w[3:6]=m;w[6:8]=h[6:8];w[11:14]=.2;V.append(list(w))
                ring.append(base)
            for A,B in zip(ring,ring[1:]):
                for q in range(4):e=(q+1)%4;I+=[[A+q,B+q,A+e],[A+e,B+q,B+e]]
        k+=S
V,I=np.array(V,'<f4'),np.array(I,'<u4');u,inv=np.unique(I,return_inverse=True);V=V[u];I=inv.reshape(-1,3).astype('<u4');V.tofile(f'{R}/{N}.v');I.tofile(f'{R}/{N}.i');print(len(V),len(I))
m=json.load(open(f'{R}/meta.json'))
for q in m['meshes']:
    if q['name']==N:q['nv'],q['nt']=len(V),len(I)
json.dump(m,open(f'{R}/meta.json','w'))
