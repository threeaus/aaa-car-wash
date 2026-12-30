"""内饰软包件：SDF 建模 + marching cubes。坐标：米，车头 -Y，驾驶位 +X，地面 z=0。
材质: 0 皮A(干邑棕) 1 皮B(深蓝黑) 2 木纹 3 镀铬 4 钢琴黑 5 地毯 6 滚边(浅色)"""
import numpy as np,sys,os,time
from multiprocessing import Pool
from skimage.measure import marching_cubes
F=np.float32
def L(*a): return np.sqrt(sum(x*x for x in a))
def rb(p,c,h,r):
    q=[np.abs(p[i]-c[i])-h[i]+r for i in range(3)]
    return L(*[np.maximum(x,0) for x in q])+np.minimum(np.maximum(np.maximum(q[0],q[1]),q[2]),0)-r
def cap(p,a,b,r):
    a=np.array(a,F);b=np.array(b,F);d=b-a;t=np.clip(sum((p[i]-a[i])*d[i] for i in range(3))/(d@d),0,1)
    return L(*[p[i]-a[i]-t*d[i] for i in range(3)])-r
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1);return b+(a-b)*h-k*h*(1-h)
def smax(a,b,k): return -smin(-a,-b,k)
def pipe(a,b,r=.0036): return L(a,b)-r
def diamond(u,v,s,amp,edge=1.0):
    a=np.abs(np.sin(np.pi*(u+v)/s));b=np.abs(np.sin(np.pi*(u-v)/s))
    return amp*(np.sqrt(np.clip(a*b,0,1))-.35)*edge
def flute(u,s,amp): return amp*(np.sqrt(np.abs(np.sin(np.pi*u/s))+1e-6)-.5)
def frame(p,o,ang):
    """靠背局部坐标: x, q 向上, n 朝前(-Y)"""
    s,c=np.sin(ang),np.cos(ang);y=p[1]-o[1];z=p[2]-o[2]
    return [p[0]-o[0], y*s+z*c, -y*c+z*s]
def wob(p,a=.0012): # 皮革自然起伏
    return a*(np.sin(p[0]*37+p[1]*23)*np.sin(p[1]*31-p[2]*29+1.3)+.6*np.sin(p[2]*53+p[0]*41))
def seat(p,cx,rear=False,dy=0):
    """只留硬质件：椅背木饰板、镀铬框、地图袋、头枕杆；软包由 uph.py 放样"""
    out=[];o=(cx,.085 if not rear else 1.045,.505);q=frame(p,o,np.radians(17 if not rear else 21))
    if not rear:
        out.append((rb(q,(0,.36,-.120),(.170,.120,.0085),.006),2))
        fr=np.maximum(rb(q,(0,.36,-.120),(.178,.128,.0070),.006),-rb(q,(0,.36,-.120),(.170,.120,.05),.006));out.append((fr,3))
        out.append((rb(q,(0,.13,-.104),(.185,.085,.018),.016),1))
    for s in(-1,1): out.append((cap(q,(s*.052,.52,-.03),(s*.052,.69,-.012),.0068),3))
    return out
def dash(p):
    x,y,z=p;bow=.045*(x/.75)**2;y1=y+bow*0+0
    pp=[x,y-bow*.6,z];out=[]
    # 木饰板
    t=np.radians(-9);yy=pp[1]+.700;zz=z-.940
    fp=[x,yy*np.cos(t)-zz*np.sin(t),yy*np.sin(t)+zz*np.cos(t)]
    fas=rb(fp,(0,0,0),(.752,.030,.078),.010)-.004*np.cos(np.clip(fp[2]/.078,-1,1)*1.57)
    rec=rb([x,pp[1],z],(.42,-.675,.955),(.165,.05,.068),.03);fas=smax(fas,-rec,.004)
    for vx,vr in((-.655,.046),(-.135,.046),(.135,.046),(.665,.041),(0,.027)): fas=np.maximum(fas,-(L(x-vx,fp[2]-.005)-vr))
    out.append((fas,2))
    out.append((rb(fp,(0,-.022,0),(.75,.018,.085),.004),4))
    # 上下镀铬腰线
    out.append((rb(fp,(0,.032,-.084),(.753,.006,.0042),.004),3))
    out.append((rb([x,pp[1]+.5*(z-.65),z],(0,-.80,.665),(.745,.10,.070),.05),1))
    return out
def console(p):
    x,y,z=p;out=[]
    # 中控斜台 + 中央通道
    t=np.radians(38);yy=y+.612;zz=z-.745
    s=[x,yy*np.cos(t)+zz*np.sin(t),-yy*np.sin(t)+zz*np.cos(t)]
    st=rb(s,(0,-.045,0),(.150,.060,.150),.030);out.append((st,0))
    out.append((rb(s,(0,.012,.008),(.122,.008,.118),.006),2))
    tun=rb(p,(0,-.215,.520),(.135,.46,.140),.040);hol=np.maximum(np.minimum(L(x-.046,y+.255),L(x+.046,y+.255))-.0385,.61-z);tun=np.maximum(tun,-hol);out.append((tun,0))
    lid=rb(p,(0,-.310,.655),(.104,.185,.0095),.006);hol=np.minimum(L(x-.046,y+.255),L(x+.046,y+.255))-.0385
    out.append((np.maximum(lid,-hol),2))
    fr=np.maximum(rb(p,(0,-.310,.655),(.1105,.1915,.0085),.007),-rb(p,(0,-.310,.655),(.104,.185,.05),.006));out.append((fr,3))
    out.append((rb(p,(0,.252,.555),(.112,.014,.085),.010),4))
    return out
def rearc(p):
    x,y,z=p;out=[]
    # 后排中央扶手台 + 中间靠背
    hol=np.maximum(np.minimum(L(x-.040,y-.60),L(x+.040,y-.60))-.0345,.55-z)
    b=np.maximum(rb(p,(0,.80,.500),(.108,.285,.100),.028),-hol);out.append((b,1))
    out.append((np.maximum(rb(p,(0,.66,.602),(.082,.130,.008),.005),-hol),2))
    fr=np.maximum(rb(p,(0,.66,.602),(.088,.136,.007),.006),-rb(p,(0,.66,.602),(.082,.130,.05),.005));out.append((fr,3))
    q=frame(p,(0,1.05,.505),np.radians(21))
    out.append((rb(q,(0,.30,-.075),(.735,.33,.030),.02),1))
    # 外侧翼
    for s in(-1,1): out.append((rb([x-s*.0,y,z],(s*.700,1.10,.745),(.052,.16,.225),.045),1))
    return out
def door(p,y0,y1,rear):
    x,y,z=p;ym=(y0+y1)/2;hl=(y1-y0)/2;out=[]
    lean=.05*(z-.75);x1=x-0.0+lean*0.6
    pp=[x1,y,z]
    # 门板底板
    out.append((rb(pp,(.792,ym,.640),(.026,hl,.345),.02),1))
    wd=rb(pp,(.757,ym,.898),(.012,hl-.012,.030),.008);out.append((wd,2))
    out.append((rb(pp,(.757,ym,.9335),(.0145,hl-.010,.0028),.0025),3))
    out.append((rb(pp,(.757,ym,.8635),(.0145,hl-.010,.0028),.0025),3))
    c=ym+(.05 if not rear else -.03);al=hl-.12
    out.append((rb(pp,(.744,c,.650),(.036,al-.02,.028),.024),1))
    out.append((rb(pp,(.722,c-al*.45*(1),.7215),(.024,.085,.0045),.004),4))
    # 地图袋
    pk=rb(pp,(.752,ym+.02,.455),(.024,hl-.13,.085),.022);cut=rb(pp,(.757,ym+.02,.56),(.014,hl-.15,.12),.01)
    out.append((smax(pk,-cut,.006),0))
    out.append((pipe(pk,rb(pp,(.752,ym+.02,.44),(.1,hl-.1,.098),.01),.0025),6))
    return out
def mats(p):
    out=[]
    for s in(-1,1):
        x,y,z=p
        for c,h in(((s*.445,-.640,.243),(.215,.235,.011)),((s*.420,.470,.243),(.225,.150,.011))):
            out.append((rb(p,c,h,.010)-.002*np.sin(x*140)*np.sin(y*150),5))
            q=[p[0],p[1],p[2]];out.append((np.maximum(rb(p,c,(h[0]+.006,h[1]+.006,.0145),.010),-rb(p,c,(h[0]-.007,h[1]-.007,.08),.006)),1))
    return out
def tub(p):
    """地毯浴盆：地板、前隔板斜面、中央隧道根部"""
    x,y,z=p
    fl=rb(p,(0,.05,.208),(.775,1.20,.018),.01)
    t=np.radians(48);yy=y+1.03;zz=z-.36
    sl=rb([x,yy*np.cos(t)+zz*np.sin(t),-yy*np.sin(t)+zz*np.cos(t)],(0,0,0),(.76,.24,.018),.01)
    t=smin(fl,sl,.09)
    for s in(-1,1): t=smin(t,rb(p,(s*.772,.05,.245),(.022,1.15,.050),.015),.05)
    for s in(-1,1): t=smin(t,rb(p,(s*.790,-.985,.52),(.022,.175,.33),.02),.03)   # 前踢脚板，挡住门轴处漏光
    return [(t,5)]
OBJ={ # name:(fn,bounds,voxel)
 'seatFL':(lambda p:seat(p,.435,dy=-.03),((.22,.05,.55),(.65,.42,1.25)),.0036),
 'seatFR':(lambda p:seat(p,-.435,dy=-.03),((-.65,.05,.55),(-.22,.42,1.25)),.0036),
 'seatRL':(lambda p:seat(p,.385,True),((.28,1.15,.90),(.47,1.42,1.25)),.0036),
 'seatRR':(lambda p:seat(p,-.385,True),((-.47,1.15,.90),(-.28,1.42,1.25)),.0036),
 'dash':(dash,((-.78,-1.14,.56),(.78,-.58,1.15)),.0045),
 'console':(console,((-.17,-.84,.36),(.17,.29,.92)),.0031),
 'rearc':(rearc,((-.77,.49,.38),(.77,1.50,1.20)),.0062),
 'doorFLi':(lambda p:door(p,-.83,.065,False),((.66,-.86,.28),(.83,.10,1.03)),.0036),
 'doorRLi':(lambda p:door(p,.215,.965,True),((.66,.18,.28),(.83,1.0,1.03)),.0036),
 'mats':(mats,((-.70,-.90,.218),(.70,.65,.268)),.0036),
 'tub':(tub,((-.83,-1.24,.17),(.83,1.28,.87)),.012)}
def quilt(n,V):
    """解析缝线：Q=(沿缝坐标,沿缝坐标,菱格遮罩) E=(到缝的有符号距离,.2)。平面上线性插值精确"""
    x,y,z=[V[:,i].astype(np.float64) for i in range(3)];Q=np.zeros((len(V),3));E=np.full((len(V),3),.2)
    if n=='console':
        t=np.radians(38);sy=(y+.612)*np.cos(t)+(z-.745)*np.sin(t);sz=-(y+.612)*np.sin(t)+(z-.745)*np.cos(t)
        st=(z>.665)&(y<-.46)|(sy>-.10)&(z>.60)&(y<-.545);side=np.abs(x)>.118
        E[:,0]=np.where(side,np.where(st,sy+.012,z-.628),.2);Q[:,1]=np.where(st,sz,y)
    return Q,E
def run(n):
    t=time.time();fn,(a,b),h=OBJ[n]
    ax=[np.arange(a[i],b[i]+h,h,dtype=F) for i in range(3)]
    P=np.meshgrid(*ax,indexing='ij',sparse=False)
    parts=fn(P)
    D=np.full(P[0].shape,9,F)
    for d,m in parts: D=np.minimum(D,d.astype(F))
    V,T,_,_=marching_cubes(D,0,spacing=(h,)*3,allow_degenerate=False);V=V+np.array(a,F)
    T=T[:,::-1] if False else T
    # 顶点投影 + 解析法线
    def ev(Q):
        ds=np.stack([np.broadcast_to(d,Q[0].shape) for d,m in fn([Q[0],Q[1],Q[2]])]);return ds
    e=4e-4;Q=[V[:,i].astype(np.float64) for i in range(3)]
    def g(Q):
        G=[]
        for i in range(3):
            q=list(Q);q[i]=Q[i]+e;f1=ev(q).min(0);q[i]=Q[i]-e;G.append((f1-ev(q).min(0))/(2*e))
        G=np.stack(G,1);return G/np.maximum(np.linalg.norm(G,axis=1,keepdims=True),1e-6)
    for _ in range(2):
        N=g(Q);d=np.clip(ev(Q).min(0),-h*.6,h*.6);Q=[Q[i]-N[:,i]*d*.9 for i in range(3)]
    N=g(Q);V=np.stack(Q,1).astype(F)
    m=np.array([m for d,m in parts]);nm=8
    def bym(V):
        ds=ev([V[:,i].astype(np.float64) for i in range(3)]);r=np.full((nm,len(V)),9.)
        for k,mm in enumerate(m): r[mm]=np.minimum(r[mm],ds[k])
        return r
    B=bym(V);lab=B.argmin(0);LT=lab[T]
    same=(LT[:,0]==LT[:,1])&(LT[:,1]==LT[:,2]);keepT=T[same];keepM=LT[same,0]
    nv=[];cache={};nt=[];nmv=[]
    def cut(i,j):
        key=(min(i,j),max(i,j))
        if key not in cache:
            i,j=key;a_,b_=lab[i],lab[j];fi=B[a_,i]-B[b_,i];fj=B[a_,j]-B[b_,j]
            t=float(np.clip(fi/(fi-fj) if abs(fi-fj)>1e-9 else .5,.04,.96));cache[key]=len(V)+len(nv);nv.append(V[i]*(1-t)+V[j]*t)
        return cache[key]
    for tri,l in zip(T[~same],LT[~same]):
        if len(set(l))==2:
            k=[k for k in range(3) if (l==l[k]).sum()==1][0]
            a_,b_,c_=tri[k],tri[(k+1)%3],tri[(k+2)%3];p_=cut(a_,b_);q_=cut(a_,c_)
            nt+=[(a_,p_,q_),(p_,b_,c_),(p_,c_,q_)];nmv+=[lab[a_],lab[b_],lab[b_]]
        else:
            nt.append(tuple(tri));nmv.append(l[0])
    if nv: V=np.concatenate([V,np.array(nv,F)]);T=np.concatenate([keepT,np.array(nt)]);mt=np.concatenate([keepM,np.array(nmv)])
    else: T=keepT;mt=keepM
    mt=mt.astype(np.int8);N=g([V[:,i].astype(np.float64) for i in range(3)])
    fn_=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);
    if (fn_*N[T[:,0]]).sum()<0: T=T[:,::-1]
    d_=os.path.join(sys.argv[1],n);Q_,E_=quilt(n,V)
    for a_,b_,t_ in(('V',V,'f4'),('N',N,'f4'),('T',T,'u4'),('M',mt,'i1'),('Q',Q_,'f4'),('E',E_,'f4')): b_.astype(t_).tofile(d_+'.'+a_)
    np.savez(os.path.join(sys.argv[1],n+'.npz'),V=V,N=N.astype(F),T=T.astype(np.int32),M=mt)
    return n,len(V),len(T),round(time.time()-t,1)
if __name__=='__main__':
    os.makedirs(sys.argv[1],exist_ok=True)
    names=sys.argv[2].split(',') if len(sys.argv)>2 else list(OBJ)
    with Pool(5) as po:
        for r in po.imap_unordered(run,names): print(*r,flush=True)
