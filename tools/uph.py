"""软包放样：按真实裁片思路用规则网格建模。每个面片记录 菱格坐标 Q=(u,v,mask) 与 缝距 E=(到纵缝距离,到横缝距离)
坐标：米，车头 -Y，驾驶位 +X。返回 dict(V,N,T,M,Q,E)，M: 0 皮A 1 皮B"""
import numpy as np
from scipy.interpolate import CubicSpline
FAR=.2
def spl(P,n,ends=False):
    """弦长参数化三次样条重采样"""
    P=np.asarray(P,float);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1)**.6)];return CubicSpline(d,P,bc_type='natural')(np.linspace(0,d[-1],n))
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def sect(segs):
    """segs: [(控制点,采样数)]，相邻段共享端点=缝。返回点列与缝所在列号"""
    P=[];S=[];
    for k,(c,n) in enumerate(segs):
        q=spl(c,n);P.append(q if k==0 else q[1:]);S.append(sum(map(len,P))-1)
    return np.concatenate(P),S[:-1]
def nse(p,f,s): x,y,z=[p[...,k]*f+s*(k+1.7) for k in range(3)];return np.sin(x+1.3*np.sin(y*.7))*np.sin(y+1.1*np.sin(z*.8))*np.sin(z+1.2*np.sin(x*.6))
def surf(P,ci=(),rj=(),mat=0,mask=None,u0=None,v0=0,loop=False,flip=False,wr=.0010):
    """P[i,j,3]；ci/rj 缝所在列/行；mat 标量或函数(i,j)->0/1"""
    P=np.asarray(P,float);n,m=P.shape[:2]
    def frames(P):
        if loop:  # 首末列重合
            Pi=np.concatenate([P[-2:-1],P,P[1:2]]);du=(Pi[2:]-Pi[:-2])
        else: du=np.gradient(P,axis=0)
        dv=np.gradient(P,axis=1);N=np.cross(du,dv);return N/np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-9)
    N=frames(P);N=-N if flip else N
    P=P+N*(nse(P,46,.3)*wr+nse(P,95,2.)*wr*.45)[...,None]
    if loop: P[-1]=P[0]
    N=frames(P);N=-N if flip else N
    # 收口处退化的行用邻行法线
    bad=~np.isfinite(N).all(2)|(np.linalg.norm(N,axis=2)<.5);N[bad]=0
    si=np.concatenate([np.zeros((1,m)),np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=2),0)]);sj=np.concatenate([np.zeros((n,1)),np.cumsum(np.linalg.norm(np.diff(P,axis=1),axis=2),1)],1)
    Ei=np.full((n,m),FAR);Ej=np.full((n,m),FAR)
    for c in ci:
        d=si-si[c];
        if loop: L=si[-1];d=np.abs(d);d=np.minimum(d,L-d)
        k=np.abs(d)<np.abs(Ei);Ei=np.where(k,np.abs(d),Ei)
    for r in rj: d=np.abs(sj-sj[:,r:r+1]);Ej=np.minimum(Ej,d)
    u0=n//2 if u0 is None else u0;Q=np.stack([si-si[u0],sj-sj[:,v0:v0+1],np.zeros((n,m)) if mask is None else mask],2)
    idx=np.arange(n*m).reshape(n,m);a,b,c,d=idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:]
    T=np.stack([a,b,c,a,c,d],2).reshape(-1,3);I,J=np.meshgrid(np.arange(n-1),np.arange(m-1),indexing='ij')
    M=np.repeat((np.vectorize(mat)(I,J) if callable(mat) else np.full(I.shape,mat)).ravel(),2)
    if flip: T=T[:,::-1]
    V=P.reshape(-1,3);ar=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1);k=ar>1e-10
    U=np.stack([np.repeat((si-si[u0]).mean(1)[:,None],m,1),np.repeat(sj.mean(0)[None],n,0)],2)
    return dict(V=V,U=U.reshape(-1,2),N=N.reshape(-1,3),T=T[k],M=M[k],Q=Q.reshape(-1,3),E=np.stack([Ei,Ej],2).reshape(-1,2),P=P)
def outward(s,c):
    """整体朝外：与参考点比较决定翻转"""
    d=((s['V']-np.asarray(c))*s['N']).sum()
    if d<0: s['N']=-s['N'];s['T']=s['T'][:,::-1]
    n=np.cross(s['V'][s['T'][:,1]]-s['V'][s['T'][:,0]],s['V'][s['T'][:,2]]-s['V'][s['T'][:,0]])
    if (n*s['N'][s['T'][:,0]]).sum()<0: s['T']=s['T'][:,::-1]
    return s
def path2(ctrl,n):
    C=spl(ctrl,n);t=np.gradient(C,axis=0);t/=np.linalg.norm(t,axis=1,keepdims=True);return C,t
def cushion(cx,ctrl,seam_y,hw,ins,bh,A=0,B=1,quilt=True,rows=58):
    """坐垫：横截面沿 (y,z) 路径扫掠。hw 半宽 ins 插片半宽 bh 侧翼高"""
    k=hw/.262;half=[([(0,0),(ins*.5,-.0012),(ins*.86,-.003),(ins,-.010)],11),([(ins,-.010),(ins+.013,.012),(ins+.036,bh*.90),(hw-.030,bh),(hw-.008,bh*.62),(hw,bh*.18)],13),([(hw,bh*.18),(hw+.0045,-.030),(hw+.001,-.080),(hw-.010,-.150)],8)]
    R,c=sect(half);S=np.concatenate([R[::-1]*[-1,1],R[1:]]);n0=len(R)-1;ci=[n0-c[1],n0-c[0],n0+c[0],n0+c[1]]
    C,t=path2(ctrl,rows);nn=np.stack([-t[:,1],t[:,0]],1);nn*=np.sign(nn[len(nn)//3,1]) # 朝上
    rj=int(np.argmin(np.abs(C[:rows*2//3,0]-seam_y)));sj=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))];f=sj/sj[-1]
    w=1-.055*sm(.80,1,f)**2-.03*sm(.25,0,f);b=(.80+.35*sm(0,.5,f))*(1-.42*sm(.66,.98,f))
    a=S[:,0];h=S[:,1];inside=np.abs(a)<=ins+1e-6
    pil=np.minimum(sj[rj]-sj[:rj+1],1).clip(0);H=np.zeros((len(S),rows))
    # 插片主面与腿托片各自鼓起，压槽处下陷
    d=np.abs(sj-sj[rj]);groove=-.010*np.exp(-(d/.010)**2);puff=np.where(np.arange(rows)>rj,.010*np.sin(np.pi*np.clip((sj-sj[rj])/(sj[-1]-sj[rj]),0,1))**.7,.006*np.sin(np.pi*np.clip(sj/sj[rj],0,1))**.6)
    wa=np.clip(1-(np.abs(a)/ins)**6,0,1)
    for j in range(rows): H[:,j]=np.where(inside,h+(groove[j]+puff[j])*wa,np.where(h>0,h*b[j],h))
    P=np.zeros((len(S),rows,3));P[...,0]=cx+a[:,None]*w[None];P[...,1]=C[None,:,0]+nn[None,:,0]*H;P[...,2]=C[None,:,1]+nn[None,:,1]*H
    qm=np.zeros((len(S),rows));
    if quilt:
        for j in range(rows): qm[:,j]=np.where(inside,np.clip((ins-np.abs(a))/.012,0,1),0)*(np.clip((sj[rj]-sj[j])/.014,0,1))
    s=surf(P,ci,[rj],lambda i,j:A if ci[1]<=i<ci[2] or (i>=ci[1] and i<ci[2]) else B,qm,u0=n0,v0=0)
    # 横缝只在插片内有效
    E=s['E'].reshape(len(S),rows,2);E[~inside,:,1]=FAR;s['E']=E.reshape(-1,2);s['ci']=ci;s['rj']=rj;return outward(s,(cx,C[:,0].mean(),C[:,1].min()-.05))
def backrest(cx,o,ang,H,hw,ins,bh,A=0,B=1,back=1,yoke=.47,quilt=True,rows=62,th=.060,flute=0):
    """靠背：闭合截面沿高度扫掠，顶部收口"""
    w_=hw-ins
    s_,c_=np.sin(ang),np.cos(ang)
    half=[([(0,.0),(ins*.5,-.001),(ins*.86,-.003),(ins,-.010)],11),([(ins,-.010),(ins+.12*w_,.012*min(1,w_/.08)),(ins+.34*w_,bh*.92),(hw-.26*w_,bh),(hw-.06*w_,bh*.60),(hw,bh*.10)],13),([(hw,bh*.10),(hw+.003,-.040),(hw-.004,-.080),(hw-.030,-.108),(hw*.5,-.118),(0,-.120)],14)]
    R,c=sect(half);S=np.concatenate([R[::-1]*[-1,1],R[1:]]);n0=len(R)-1;ci=[n0-c[1],n0-c[0],n0+c[0],n0+c[1]];a=S[:,0];n=S[:,1];inside=np.abs(a)<=ins+1e-6;inside&=np.arange(len(S))>=ci[1];inside&=np.arange(len(S))<=ci[2]
    r=.050;hs=np.concatenate([np.linspace(-.03,H-r,rows-14),H-r+r*np.sin(np.linspace(0,np.pi/2,15))[1:]]);ph=np.concatenate([np.zeros(rows-14),np.linspace(0,np.pi/2,15)[1:]]);rows=len(hs)
    rj=[int(np.argmin(np.abs(hs-yoke)))] if yoke else [];
    if flute: rj=[int(np.argmin(np.abs(hs-x))) for x in np.arange(flute,H-r,flute)]
    P=np.zeros((len(S),rows,3));qm=np.zeros((len(S),rows));mid=-.055
    for j,(h,p) in enumerate(zip(hs,ph)):
        w=(1-.10*sm(.22,-.03,h)-.16*sm(H*.62,H,h)**1.5)*(1-(1-np.cos(p))*r/hw);b=(.55+.55*sm(0,.22,h))*(1-.92*sm(yoke-.10 if yoke else H*.6,(yoke or H*.8)+.05,h))
        lum=.016*np.exp(-((h-.17)/.12)**2)
        q=np.where(inside,n,np.where(n>0,n*b,n));wa=np.clip(1-(np.abs(a)/ins)**6,0,1)*inside
        if rj and not flute:
            d=abs(h-hs[rj[0]]);q=q-.010*np.exp(-(d/.010)**2)*wa;q=q+(.007*np.sin(np.pi*np.clip((h+.03)/(hs[rj[0]]+.03),0,1))**.6 if h<=hs[rj[0]] else .013*np.sin(np.pi*np.clip((h-hs[rj[0]])/(H-hs[rj[0]]),0,1))**.8)*wa
            if h>hs[rj[0]]: q=np.where(np.abs(np.abs(a)-ins)<.03,q+.010*sm(0,.05,h-hs[rj[0]])*np.exp(-((np.abs(a)-ins)/.012)**2),q)
        if flute: q=q+(.010*np.sqrt(np.abs(np.sin(np.pi*h/flute)))-.006)*wa
        q=mid+(q-mid)*np.cos(p)**.9
        q=q+lum
        P[:,j,0]=cx+a*w;P[:,j,1]=o[0]+h*s_-q*c_;P[:,j,2]=o[1]+h*c_+q*s_
        if quilt: qm[:,j]=np.where(inside,np.clip((ins-np.abs(a))/.012,0,1),0)*np.clip((hs[rj[0]]-h)/.014,0,1)
    yj=rj[0] if rj and not flute else 10**9
    def mt(i,j):
        if i<ci[0] or i>=ci[3]: return back
        if ci[1]<=i<ci[2]: return A
        return B
    s=surf(P,ci,rj,mt,qm,u0=n0,v0=0,loop=True);E=s['E'].reshape(len(S),rows,2);E[~inside,:,1]=FAR
    # 收口处纵缝汇聚，避免线脚挤成一团
    E[:,-7:,0]=np.maximum(E[:,-7:,0],np.linspace(0,.05,7)[None]);s['E']=E.reshape(-1,2);s['ci']=ci;s['rj']=rj;return outward(s,(cx,P[:,:,1].mean(),P[:,:,2].mean()))
def pad(c,h,axis,r,ex=3.2,n=44,m=40,end=(),edge=(),mat=0,bend=None,R=None):
    """长条软垫：超椭圆截面沿 axis 扫掠，两端圆收口。h=(hx,hy,hz) end 端部横缝(到端面距离) edge 截面缝角度(度，0=+u 方向,90=朝上)"""
    c=np.asarray(c,float);h=np.asarray(h,float);u,v,w=(1,2,0) if axis==0 else (0,2,1) if axis==1 else (0,1,2)
    cap=12;ph=np.linspace(0,np.pi/2,cap+1);x=np.concatenate([-h[w]+r-r*np.sin(ph[::-1]),np.linspace(-h[w]+r,h[w]-r,m-2*cap)[1:-1],h[w]-r+r*np.sin(ph)]);k=np.concatenate([np.cos(ph[::-1]),np.ones(m-2*cap-2),np.cos(ph)])
    a=np.linspace(0,2*np.pi,n+1);ca,sa=np.cos(a),np.sin(a);U=np.sign(ca)*np.abs(ca)**(2/ex);W=np.sign(sa)*np.abs(sa)**(2/ex)
    P=np.zeros((n+1,len(x),3));inset=(1-k)*r
    for j in range(len(x)):
        P[:,j,u]=c[u]+U*(h[u]-inset[j]);P[:,j,v]=c[v]+W*(h[v]-inset[j]);P[:,j,w]=c[w]+x[j]
        if j in(0,len(x)-1): P[:,j,u]=c[u]+U*(h[u]-r)*1.0;P[:,j,v]=c[v]+W*max(h[v]-r,.002)
    # 端面补成收拢的几圈
    def close(j,s):
        L=[]
        for q in(.6,.25,0.): g=P[:,j].copy();ce=g[:-1].mean(0);L.append(ce+(g-ce)*q+np.eye(3)[w]*s*.0015*(1-q))
        return L
    P=np.stack(close(0,-1)[::-1]+[P[:,j] for j in range(len(x))]+close(len(x)-1,1),1)
    if bend is not None: P=bend(P)
    if R is not None: P=(P-c)@np.asarray(R).T+c
    ax=np.r_[[-9]*3,x,[9]*3];rj=[int(np.argmin(np.abs(ax-(s*(h[w]-e))))) for e in end for s in(-1,1)];ci=[int(round(g/360*n)) for g in edge]
    s=surf(P,ci,rj,mat,None,u0=n//4,loop=True);return outward(s,c)
def strip(S,cols,X,F,rj=(),mat=0,mask=None,ref=(0,0,0),wr=.0008):
    """开口截面沿路径 F(sec(n,2),x)->(n,3)"""
    P=np.stack([F(S,x) for x in X],1);return outward(surf(P,cols,rj,mat,None if mask is None else mask(P,S,X),wr=wr),ref)
def mirror(s):
    s=dict(s);s['V']=s['V']*[-1,1,1];s['N']=s['N']*[-1,1,1];s['T']=s['T'][:,::-1];
    if 'P' in s: s['P']=s['P']*[-1,1,1]
    return s
def crvs(s,cols=(),rows=(),lift=0.):
    """取网格线作滚边曲线"""
    P=s['P'];N=s['N'].reshape(P.shape);L=[]
    for i,a,b in cols: L.append((P[i,a:b]+N[i,a:b]*lift).tolist())
    for j,a,b in rows: L.append((P[a:b,j]+N[a:b,j]*lift).tolist())
    return L
def everything():
    """返回 [(name,group,surf)], [(曲线,半径,材质,group)]"""
    O=[];C=[]
    def add(n,s,g='cabin'): O.append((n,g,s))
    # ---- 前座
    fc=[(.115,.520),(.02,.522),(-.10,.530),(-.22,.543),(-.335,.560),(-.405,.555),(-.443,.522),(-.452,.470),(-.446,.405)]
    cu=cushion(.435,fc,-.300,.262,.158,.040);bk=backrest(.435,(.085,.505),np.radians(17),.615,.258,.156,.046)
    a=np.radians(17);hr=lambda cx,o,ang,hc,hx:pad((cx,o[0]+hc*np.sin(ang)-.004*np.cos(ang),o[1]+hc*np.cos(ang)),(hx,.050,.082),0,.040,2.7,48,46,end=(.036,),bend=lambda P:P+np.stack([0*P[...,0],.022*((P[...,0]-cx)/hx)**2,0*P[...,0]],2),R=[[1,0,0],[0,np.cos(ang),np.sin(ang)],[0,-np.sin(ang),np.cos(ang)]])
    hd=hr(.435,(.085,.505),a,.708,.130)
    base=pad((.435,-.175,.375),(.220,.262,.075),1,.040,5,40,34,mat=1)
    for n,s in(('cu',cu),('bk',bk),('hd',hd),('sb',base)): add('f'+n+'L',s);add('f'+n+'R',mirror(s))
    # ---- 后座
    rc=[(1.13,.505),(1.03,.512),(.90,.524),(.76,.540),(.645,.554),(.570,.550),(.528,.518),(.517,.465),(.524,.395)]
    rcu=cushion(.385,rc,.655,.282,.176,.020,0,0);rbk=backrest(.385,(1.045,.505),np.radians(21),.60,.278,.174,.026,0,0,1);b=np.radians(21)
    rhd=hr(.385,(1.045,.505),b,.672,.132)
    for n,s in(('cu',rcu),('bk',rbk),('hd',rhd)): add('r'+n+'L',s);add('r'+n+'R',mirror(s))
    mid=backrest(0,(1.040,.505),b,.565,.102,.070,.010,0,0,1,yoke=0,quilt=False,flute=.062);E_=mid['E'].reshape(*mid['P'].shape[:2],2);k_=np.abs(np.arange(len(E_))-len(E_)//2)>(mid['ci'][2]-len(E_)//2+6);E_[k_,:,0]=FAR;mid['E']=E_.reshape(-1,2);add('rmid',mid)
    for s in(cu,rcu):
        P=s['P'];m=P.shape[1]
        for f in(lambda q:q,lambda q:[[-x,y,z] for x,y,z in q]):
            for i in s['ci'][1:3]: C.append((f(crvs(s,[(i,2,m-5)],lift=.0012)[0]),.0030,'piping','cabin'))
    for s in(bk,rbk):
        y=s['rj'][0]
        for f in(lambda q:q,lambda q:[[-x,yy,z] for x,yy,z in q]):
            for i in s['ci'][1:3]: C.append((f(crvs(s,[(i,2,y+1)],lift=.0012)[0]),.0030,'piping','cabin'))
    # ---- 扶手箱盖（对开）与后排扶手
    for s in(-1,1): add('arm%d'%s,pad((s*.0595,.055,.688),(.0575,.165,.036),1,.026,3.6,44,46,end=(.030,),edge=(48,132) ))
    add('rarm',pad((0,.925,.628),(.097,.125,.034),1,.026,3.6,44,40,end=(.028,),edge=(42,138)))
    # ---- 仪表台顶面：深蓝主面 + 前沿双针线 + 棕色卷边
    top,c=sect([([(-1.150,1.030),(-1.05,1.066),(-.92,1.092),(-.80,1.101),(-.715,1.099),(-.678,1.090)],22),([(-.678,1.090),(-.655,1.078),(-.644,1.062),(-.648,1.046)],9),([(-.648,1.046),(-.634,1.041),(-.630,1.030),(-.638,1.020),(-.665,1.016)],9)])
    X=np.concatenate([np.linspace(-.765,.08,34),np.linspace(.095,.745,60),[.755,.765]])
    def Ft(S,x):
        f=np.clip((S[:,0]+1.15)/.5,0,1);b=sm(.300,.100,abs(x-.42));e=sm(.765,.735,abs(x));y=S[:,0]+.027*(x/.75)**2*sm(.2,1,f)+.030*b*sm(.62,.95,f);low_=np.arange(len(S))>c[1]+3;z=S[:,1]+.026*b*sm(.45,.88,f)*np.where(low_,np.linspace(1,0,len(S))*0+sm(1.016,1.050,S[:,1]),1)-(1-e)*.012
        return np.stack([np.full(len(S),x),y,z],1)
    add('dtop',strip(top,c,X,Ft,mat=lambda i,j:1 if i<c[1] else 0,ref=(0,-.85,.9)))
    C.append(([Ft(top[c[1]:c[1]+1],x)[0].tolist() for x in X],.0024,'piping','cabin'))
    # ---- 仪表台下部软包：上沿车线 + 两侧竖缝
    low,c2=sect([([(-.672,.858),(-.650,.853),(-.636,.838)],7),([(-.636,.838),(-.631,.806),(-.640,.762),(-.668,.722),(-.715,.700),(-.79,.690)],22)])
    Xl=np.unique(np.r_[np.linspace(-.752,.752,84),np.linspace(-.185,-.150,8),np.linspace(.150,.185,8)]);r1=[int(np.argmin(np.abs(Xl-x))) for x in(-.655,-.185,.185,.655)]
    Fl=lambda S,x:np.stack([np.full(len(S),x),S[:,0]+.027*(x/.75)**2-.050*sm(.181,.156,abs(x)),S[:,1]],1);add('dlow',strip(low,c2,Xl,Fl,rj=r1[1:3],ref=(0,-.85,.80)))
    # ---- 门板
    for g,y0,y1,nm in(('doorFL',-.83,.065,'F'),('doorRL',.215,.965,'R')):
        Y=np.linspace(y0+.012,y1-.012,52);ln=lambda z:-.03*(z-.75);ym=(y0+y1)/2;rear=nm=='R'
        ms,_=sect([([(.752,.712),(.744,.722),(.7375,.745),(.735,.785),(.7375,.825),(.744,.848),(.752,.857)],22)])
        Fm=lambda S,y:np.stack([S[:,0]+ln(S[:,1]),np.full(len(S),y),S[:,1]],1)
        qm=lambda P,S,X:np.clip((.062-np.abs(S[:,1]-.785))/.010,0,1)[:,None]*np.clip((np.minimum(X-X[0],X[-1]-X)-.012)/.012,0,1)[None]
        md=strip(ms,(3,18),Y,Fm,rj=(1,len(Y)-2),mask=qm,ref=(1.2,ym,.78))
        us,uc=sect([([(.752,.934),(.738,.940),(.730,.958),(.732,.982)],9),([(.732,.982),(.742,1.000),(.760,1.007),(.790,1.008),(.806,1.000)],10)])
        up=strip(us,uc,Y,Fm,mat=1,ref=(.80,ym,.95));cc=ym+(.05 if not rear else -.03);al=(y1-y0)/2-.12
        ar=pad((.728,cc,.690),(.047,al,.031),1,.028,3.2,40,44,end=(.034,),edge=(55,128))
        for n,s in(('md',md),('up',up),('ar',ar)): add(nm+n,s,g);add(nm+n+'_m',mirror(s))
    return O,C
def glove():
    """手套箱开口线：圆角矩形投到下部软包截面上"""
    low=spl([(-.636,.838),(-.631,.806),(-.640,.762),(-.668,.722),(-.715,.700)],60);R=[];cx,cz,hx,hz,r=-.42,.774,.205,.046,.018
    for sx,sz,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for k in range(8): a=np.radians(a0+90*k/7);R.append((cx+sx*(hx-r)+r*np.cos(a),cz+sz*(hz-r)+r*np.sin(a)))
    O=[]
    for k in range(len(R)):
        a,b=np.array(R[k]),np.array(R[(k+1)%len(R)]);m=max(1,int(np.linalg.norm(b-a)/.02));O+=[a+(b-a)*j/m for j in range(m)]
    return [[float(x),float(np.interp(z,low[::-1,1],low[::-1,0])+.027*(x/.75)**2+.0002),float(z)] for x,z in O]
if __name__=='__main__':
    import sys,os,json
    d=sys.argv[1];os.makedirs(d,exist_ok=True);O,C=everything();L=[]
    for n,g,s in O:
        assert np.isfinite(s['V']).all() and np.isfinite(s['N']).all(),n
        for k,t_ in(('V','f4'),('N','f4'),('T','u4'),('M','i1'),('Q','f4'),('E','f4'),('U','f4')): s[k].astype(t_).tofile(f'{d}/{n}.{k}')
        L.append([n,g])
    json.dump(dict(parts=L,curves=[[c,r,m,g,0] for c,r,m,g in C]+[[glove(),.0019,'piano','cabin',1]]),open(d+'/uph.json','w'))
    print(sum(len(s['T']) for _,_,s in O),len(L),len(C))
