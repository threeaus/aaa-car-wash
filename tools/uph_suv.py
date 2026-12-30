"""越野车软包放样（座椅 / 靠背 / 头枕 / 扶手 / 仪表台软包 / 门板软包 / 方向盘皮圈）。
复用 uph.py 的裁片思路：规则网格 + 缝距 E + 裁片坐标 Q。通风竖条是真实起伏（不写进菱格通道）。
用法: python3 uph_suv.py <输出目录>；随后 node uph_lo.mjs 减面。坐标：米，车头 -Y，驾驶位 +X"""
import numpy as np,sys,os,json
sys.dont_write_bytecode=True;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from uph import spl,sm,sect,surf,outward,path2,strip,mirror,crvs,FAR
import uph as _U
def pad(c,h,axis,r,*a,end=(),**k):
    """端部收口处让纵缝淡出，避免四条线脚在圆角挤成一团"""
    s=_U.pad(c,h,axis,r,*a,end=end,**k)
    if end and k.get('edge'):
        P=s['P'];w=(2,1,0)[(2,1,0).index(2 if axis==2 else axis)] if 0 else axis;t=np.abs(P[...,w]-c[w]);x=np.clip((t-(h[w]-end[0]))/.012,0,1)*.05;E=s['E'].reshape(*P.shape[:2],2);E[...,0]=np.maximum(E[...,0],x);s['E']=E.reshape(-1,2)
    return s
FL=np.array([0,.05,.14,.30,.5,.70,.86,.95])            # 一条竖条内的采样
def flutes(ins,w):
    """半幅竖条：返回采样 a 与起伏 0..1（0=条间压槽）"""
    n=ins/w;half=abs(n-round(n))>.25;a=[];
    if half: a+=list((FL[FL>=.5]-.5)*w);k0=.5
    else: k0=0
    for k in range(int(round(n-k0))): a+=list((k0+k+FL)*w)
    a=np.array(sorted(set(np.round(a+[ins],6))));t=a/w+(.5 if half else 0);return a,np.abs(np.sin(np.pi*t))**.62
def half_sect(ins,w,rest):
    a,f=flutes(ins,w);H=np.stack([a,-.010*(a/ins)**8],1);R,c=sect(rest);R=np.concatenate([H,R[1:]]);k=len(H)-1
    S=np.concatenate([R[::-1]*[-1,1],R[1:]]);n0=len(R)-1;ff=np.zeros(len(R));ff[:len(f)]=f
    c=[k]+[k+x for x in c];return S,np.concatenate([ff[::-1],ff[1:]]),n0,c
def cushion(cx,ctrl,seam_y,hw,ins,bh,w=.05,amp=.0085,A=0,B=1,rows=54,back=.06):
    S,ff,n0,c=half_sect(ins,w,[([(ins,-.010),(ins+.010,.014),(ins+.034,bh*.90),(hw-.030,bh),(hw-.007,bh*.60),(hw,bh*.10)],13),([(hw,bh*.10),(hw+.005,-.034),(hw+.002,-.085),(hw-.010,-.150)],8)])
    ci=[n0-c[1],n0-c[0],n0+c[0],n0+c[1]];C,t=path2(ctrl,rows);nn=np.stack([-t[:,1],t[:,0]],1);nn*=np.sign(nn[len(nn)//3,1])
    rj=int(np.argmin(np.abs(C[:rows*2//3,0]-seam_y)));sj=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))];f=sj/sj[-1]
    wd=1-.040*sm(.80,1,f)**2-.02*sm(.25,0,f);b=(.82+.30*sm(0,.5,f))*(1-.40*sm(.66,.98,f));a=S[:,0];h=S[:,1];inside=np.abs(a)<=ins+1e-6
    d=np.abs(sj-sj[rj]);gr=-.011*np.exp(-(d/.010)**2);puff=np.where(np.arange(rows)>rj,.011*np.sin(np.pi*np.clip((sj-sj[rj])/(sj[-1]-sj[rj]),0,1))**.7,.005*np.sin(np.pi*np.clip(sj/sj[rj],0,1))**.6)
    wa=np.clip(1-(np.abs(a)/ins)**6,0,1);fj=sm(0,.016,sj[rj]-sj)*sm(0,back,sj);H=np.zeros((len(S),rows))
    for j in range(rows): H[:,j]=np.where(inside,h+(gr[j]+puff[j])*wa+(ff*amp-amp*.55*np.clip(1-(np.abs(a)/ins)**12,0,1))*fj[j],np.where(h>0,h*b[j],h))
    P=np.zeros((len(S),rows,3));P[...,0]=cx+a[:,None]*wd[None];P[...,1]=C[None,:,0]+nn[None,:,0]*H;P[...,2]=C[None,:,1]+nn[None,:,1]*H
    s=surf(P,ci,[rj],lambda i,j:A if ci[1]<=i<ci[2] else B,None,u0=n0,v0=0,wr=.00035);E=s['E'].reshape(len(S),rows,2);E[~inside,:,1]=FAR;s['E']=E.reshape(-1,2);s['ci']=ci;s['rj']=rj;s['ab']=(A,B,None);s=outward(s,(cx,C[:,0].mean(),C[:,1].min()-.05));s['rj']=[rj];s=regrid(s,ff);s['rj']=rj;return s
def backrest(cx,o,ang,H,hw,ins,bh,w=.05,amp=.0085,A=0,B=1,back=1,yoke=.47,rows=58,th=.120,h0=-.03,taper=.10,lum=.014,r=.045):
    w_=hw-ins;s_,c_=np.sin(ang),np.cos(ang)
    S,ff,n0,c=half_sect(ins,w,[([(ins,-.010),(ins+.12*w_,.012*min(1,w_/.08)),(ins+.34*w_,bh*.92),(hw-.26*w_,bh),(hw-.06*w_,bh*.60),(hw,bh*.10)],13),([(hw,bh*.10),(hw+.003,-.36*th),(hw-.004,-.70*th),(hw-.028,-.92*th),(hw*.5,-.985*th),(0,-th)],14)])
    ci=[n0-c[1],n0-c[0],n0+c[0],n0+c[1]];a=S[:,0];n=S[:,1];ix=np.arange(len(S));inside=(np.abs(a)<=ins+1e-6)&(ix>=ci[1])&(ix<=ci[2])
    hs=np.concatenate([np.linspace(h0,H-r,rows-12),H-r+r*np.sin(np.linspace(0,np.pi/2,13))[1:]]);ph=np.concatenate([np.zeros(rows-12),np.linspace(0,np.pi/2,13)[1:]]);rows=len(hs)
    rj=[int(np.argmin(np.abs(hs-yoke)))] if yoke else [];Y=hs[rj[0]] if rj else H;P=np.zeros((len(S),rows,3));mid=-.46*th;wa=np.clip(1-(np.abs(a)/ins)**6,0,1)*inside
    for j,(h,p) in enumerate(zip(hs,ph)):
        wd=(1-.07*sm(.22,h0,h)-taper*sm(H*.62,H,h)**1.5)*(1-(1-np.cos(p))*r/hw);b=(.55+.55*sm(h0,.22,h))*(1-.62*sm(Y-.17,Y+.10,h) if yoke else 1-.8*sm(H*.6,H*.9,h))
        q=np.where(inside,n,np.where(n>0,n*b,n));fj=(sm(0,.016,Y-h) if yoke else sm(H-.01,H-.06,h));q=q+(ff*amp-amp*.55*np.clip(1-(np.abs(a)/ins)**12,0,1))*inside*fj
        if rj:
            q=q-.011*np.exp(-(abs(h-Y)/.010)**2)*wa;q=q+(.006*np.sin(np.pi*np.clip((h-h0)/(Y-h0),0,1))**.6 if h<=Y else .014*np.sin(np.pi*np.clip((h-Y)/(H-Y),0,1))**.8)*wa
            if h>Y: q=np.where(np.abs(np.abs(a)-ins)<.03,q+.010*sm(0,.05,h-Y)*np.exp(-((np.abs(a)-ins)/.012)**2),q)
        q=mid+(q-mid)*np.cos(p)**.9+lum*np.exp(-((h-.17)/.12)**2)*(np.where(n>-.5*th,1,.0))
        P[:,j,0]=cx+a*wd;P[:,j,1]=o[0]+h*s_-q*c_;P[:,j,2]=o[1]+h*c_+q*s_
    s=surf(P,ci,rj,lambda i,j:back if(i<ci[0] or i>=ci[3]) else A if ci[1]<=i<ci[2] else B,None,u0=n0,v0=0,loop=True,wr=.00035);E=s['E'].reshape(len(S),rows,2);E[~inside,:,1]=FAR
    E[:,-7:,0]=np.maximum(E[:,-7:,0],np.linspace(0,.05,7)[None]);s['E']=E.reshape(-1,2);s['ci']=ci;s['rj']=rj;s['ab']=(A,B,back);return regrid(outward(s,(cx,P[:,:,1].mean(),P[:,:,2].mean())),ff)
def pick_rows(P,tol=.0006,mx=.075,keep=()):
    """沿行方向按弦高误差挑行：直段稀、弯段密"""
    m=P.shape[1];o=[0];
    while o[-1]<m-1:
        a=o[-1];b=a+1
        while b+1<m and not any(a<k<b+1 for k in keep):
            q=P[::4];A_=q[:,a];B_=q[:,b+1];L=np.linalg.norm(B_-A_,axis=1);
            t=((q[:,a+1:b+1]-A_[:,None])*(B_-A_)[:,None]).sum(2)/np.maximum(L**2,1e-9)[:,None];d=np.linalg.norm(q[:,a+1:b+1]-A_[:,None]-t[...,None]*(B_-A_)[:,None],axis=2).max()
            if d>tol or L.max()>mx: break
            b+=1
        o.append(b)
    return o
def pick_cols(P,ff,ci,tol=.0007):
    """竖条内固定取 槽底/两肩/顶，其余按弦高误差"""
    n=P.shape[0];q=np.swapaxes(P,0,1);k0,k1=ci[1],ci[2];fixed=[i for i in range(k0,k1+1) if ff[i]<.02 or i in(k0,k1)];o=set(fixed)
    for a,b in zip(fixed[:-1],fixed[1:]):
        r=np.arange(a+1,b)
        if len(r): o|={r[np.argmin(np.abs(ff[r]-.62)+(r>(a+b)/2)*9)],r[np.argmin(np.abs(ff[r]-.62)+(r<(a+b)/2)*9)],r[np.argmax(ff[r])]}
    s1=[k1+i for i in pick_rows(q[:,k1:],tol,.05,[c-k1 for c in ci if c>k1])];s0=[k0-i for i in pick_rows(q[:,:k0+1][:,::-1],tol,.05,[k0-c for c in ci if c<k0])]
    return sorted(o|set(s0)|set(s1))
def regrid(s,ff,tr=.0013,tc=.0014):
    """高密网格算好法线后抽成规整四边网，竖条不会被通用减面打乱"""
    P=s['P'];n,m=P.shape[:2];R=pick_rows(P,tr,.12,s['rj']) if s['rj'] or 1 else range(m);C=pick_cols(P,ff,s['ci'],tc);ix=(np.array(C)[:,None]*m+np.array(R)[None]).ravel()
    s['Nf']=s['N']
    for k in('V','N','Q','E','U'): s[k]=s[k][ix]
    a,b=len(C),len(R);idx=np.arange(a*b).reshape(a,b);p,q,r,t=idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:];T=np.stack([p,q,r,p,r,t],2).reshape(-1,3);ci=s['ci'];Cm=np.array(C[:-1]);mm=np.where((Cm>=ci[1])&(Cm<ci[2]),s['ab'][0],s['ab'][1])
    if s['ab'][2] is not None: mm=np.where((Cm<ci[0])|(Cm>=ci[3]),s['ab'][2],mm)
    M=np.repeat(np.repeat(mm[:,None],b-1,1).ravel(),2);g=np.cross(s['V'][T[:,1]]-s['V'][T[:,0]],s['V'][T[:,2]]-s['V'][T[:,0]])
    if (g*s['N'][T[:,0]]).sum()<0: T=T[:,::-1]
    k=np.linalg.norm(g,axis=1)>1e-10;s['T']=T[k];s['M']=M[k];s['raw']=1;return s
def headrest(cx,o,ang,hc,hx,hz=.082,hy=.050,off=.0,A=0):
    c_,s_=np.cos(ang),np.sin(ang)
    return pad((cx,o[0]+hc*s_-off*c_,o[1]+hc*c_),(hx,hy,hz),0,.040,2.9,48,46,end=(.034,),mat=A,bend=lambda P:P+np.stack([0*P[...,0],.016*((P[...,0]-cx)/hx)**2,0*P[...,0]],2),R=[[1,0,0],[0,c_,s_],[0,-s_,c_]])
def rim(c,n,R,ro=.0165,N=150,m=30):
    """方向盘皮圈：内圈对缝，十点/两点位置略粗"""
    c=np.array(c,float);n=np.array(n,float)/np.linalg.norm(n);x=np.array([1.,0,0]);y=np.cross(n,x);t=np.linspace(0,2*np.pi,N+1)-np.pi/2;w=np.linspace(0,2*np.pi,m+1);P=np.zeros((m+1,N+1,3))
    for j,a in enumerate(t):
        e=x*np.cos(a)+y*np.sin(a);k=1+.16*sum(np.exp(-((abs((a-q+np.pi)%(2*np.pi)-np.pi))/.20)**2) for q in(np.radians(28),np.radians(152)))
        q=np.cos(w)[:,None]*(-e)*ro*k*1.02+np.sin(w)[:,None]*n*ro*k*(1.14);P[:,j]=c+e*R*(.985 if 0 else 1)+q
    s=surf(P,(0,),(),1,None,u0=0,loop=True,wr=.0004);sh=(m+1,N+1);V=s['V'].reshape(*sh,3);V[:,-1]=V[:,0];s['V']=V.reshape(-1,3);n_=s['N'].reshape(*sh,3);k=n_[:,0]+n_[:,-1];n_[:,0]=n_[:,-1]=k/np.linalg.norm(k,axis=1,keepdims=True);s['N']=n_.reshape(-1,3)
    q=np.zeros((*sh,3));q[...,0]=w[:,None]*ro*1.08;q[...,1]=(t+np.pi/2)*R;s['Q']=q.reshape(-1,3);return outward_t(s,c,n,R)
def outward_t(s,c,n,R):
    V=s['V']-c;V=V-np.outer(V@n,n);e=c+V/np.linalg.norm(V,axis=1,keepdims=True)*R;d=((s['V']-e)*s['N']).sum()
    if d<0: s['N']=-s['N'];s['T']=s['T'][:,::-1]
    g=np.cross(s['V'][s['T'][:,1]]-s['V'][s['T'][:,0]],s['V'][s['T'][:,2]]-s['V'][s['T'][:,0]])
    if (g*s['N'][s['T'][:,0]]).sum()<0: s['T']=s['T'][:,::-1]
    return s
# ───────────── 关键尺寸（int_suv.py 也用） ─────────────
FA=np.radians(13);FO=(.130,.872);FX=.385            # 前座靠背根点/角度/座椅中线
RA=np.radians(17);RO=(1.088,.878);RX=.377           # 后座
SW=dict(c=(.385,-.338,1.122),n=(0,.905,.425),R=.187)
DOORS=dict(doorFL=dict(y0=-.640,y1=.226,b0=-.385,a0=-.300,a1=.190,s=-.505),doorRL=dict(y0=.308,y1=1.128,b0=.545,a0=.560,a1=1.030,s=.440))
def door(O,g,d):
    y0,y1=d['y0'],d['y1'];add=lambda n,s,**k:(O.append((n,g,s)),O.append((n+'_m','cabin',mirror(s))));ln=lambda z:.0
    Y=np.linspace(y0,y1,54);ref=(1.1,(y0+y1)/2,1.1);nm=g[4]
    F=lambda S,y:np.stack([S[:,0],np.full(len(S),y),S[:,1]],1)
    # 上沿：黑皮卷边，外侧收进窗框
    S,c=sect([([(.794,1.350),(.778,1.357),(.757,1.353),(.741,1.338)],8),([(.741,1.338),(.731,1.316),(.731,1.290),(.744,1.274),(.760,1.271)],11)])
    add(nm+'up',strip(S,c,Y,F,mat=1,ref=(.79,ref[1],1.30),wr=.0006))
    # 竖条镶板
    Yb=[];w=.05;b0=d['b0'];n=int(round((y1-.012-b0)/w));w=(y1-.012-b0)/n
    for k in range(n): Yb+=list(b0+(k+FL)*w)
    Yb=np.array(Yb+[y1-.012]);S,c=sect([([(.764,1.268),(.750,1.2655),(.7415,1.254),(.739,1.22),(.7385,1.175),(.739,1.13),(.7415,1.100),(.750,1.089),(.764,1.0865)],22)])
    def Fb(S,y):
        t=(y-b0)/w;f=abs(np.sin(np.pi*t))**.62;e=np.clip(np.minimum(S[:,1]-1.0865,1.268-S[:,1])/.022,0,1);return np.stack([S[:,0]-.0085*f*e**.6+.004,np.full(len(S),y),S[:,1]],1)
    s=strip(S,(),Yb,Fb,mat=0,ref=ref,wr=.0002);s['P']=np.swapaxes(s['P'],0,1);n_,m_=s['P'].shape[:2];ix=np.arange(n_*m_).reshape(m_,n_).T.ravel()
    for k in('V','N','Q','E','U'): s[k]=s[k][ix]
    f_=np.abs(np.sin(np.pi*(Yb-b0)/w))**.62;s['ci']=[0,0,n_-1,n_-1];s['rj']=[];s['ab']=(0,0,None);add(nm+'bd',regrid(s,f_,.0006))
    # 扶手
    a0,a1=d['a0'],d['a1'];add(nm+'ar',pad((.7125,(a0+a1)/2,.998),(.056,(a1-a0)/2,.034),1,.026,3.4,44,46,end=(.034,),edge=(55,128),mat=0))
    # 扶手下方软质中段
    S,c=sect([([(.764,.972),(.750,.968),(.743,.950),(.742,.90),(.744,.862),(.752,.846),(.764,.842)],16)]);Ym=np.linspace(b0+.012 if 1 else 0,y1-.004,30)
    add(nm+'lw',strip(S,(),Ym,F,mat=1,rj=(2,27),ref=ref,wr=.0007))
def bin_(O,g,y0,y1):
    """门板储物格外壁：内壁 -> 卷边 -> 外壁，两端收回门板"""
    nm=g[4];Y=np.concatenate([y0+.045*(1-np.cos(np.linspace(0,np.pi/2,12))),np.linspace(y0+.05,y1-.05,26),y1-.045+.045*np.sin(np.linspace(0,np.pi/2,12))])
    S,c=sect([([(.716,.655),(.712,.72),(.7085,.800),(.7035,.812),(.697,.814),(.690,.806)],15),([(.690,.806),(.6865,.775),(.688,.715),(.696,.660),(.714,.632),(.756,.622)],18)])
    S=S.copy();S[:,0]-=.027*np.clip((.756-S[:,0])/.042,0,1)   # 袋口内宽约 7.5 cm，放得下水杯和球
    def F(S,y):
        e=min(1,min(y-y0,y1-y)/.045);e=(1-(1-max(e,0))**2)**.5;x=.762-(.762-S[:,0])*e;return np.stack([x,np.full(len(S),y),S[:,1]],1)
    s=surf(np.stack([F(S,y) for y in Y],1),c,(),1,None,wr=.0006);k=c[0]+4;n=s['N'].reshape(len(S),len(Y),3)[k,len(Y)//2]
    if n[0]>0: s['N']=-s['N']
    g_=np.cross(s['V'][s['T'][:,1]]-s['V'][s['T'][:,0]],s['V'][s['T'][:,2]]-s['V'][s['T'][:,0]])
    if (g_*s['N'][s['T'][:,0]]).sum()<0: s['T']=s['T'][:,::-1]
    O.append((nm+'bn',g,s));O.append((nm+'bn_m','cabin',mirror(s)))
def everything():
    O=[];C=[];add=lambda n,s,g='cabin':O.append((n,g,s));two=lambda n,s:(add(n+'L',s),add(n+'R',mirror(s)))
    # ---- 前座
    fc=[(.170,.870),(.08,.868),(-.04,.876),(-.16,.889),(-.255,.902),(-.312,.897),(-.345,.868),(-.355,.818),(-.349,.752)]
    cu=cushion(FX,fc,-.205,.250,.150,.046);bk=backrest(FX,FO,FA,.640,.248,.150,.056,yoke=.47);hd=headrest(FX,FO,FA,.733,.128,.080,.048,.030)
    two('fcu',cu);two('fbk',bk);two('fhd',hd)
    # ---- 后座三联
    rc=[(1.125,.872),(1.03,.872),(.90,.884),(.78,.897),(.690,.903),(.632,.892),(.603,.860),(.597,.812),(.604,.752)]
    rcu=cushion(RX,rc,.735,.187,.125,.020,rows=46);rbk=backrest(RX,RO,RA,.600,.186,.125,.026,yoke=.455,th=.100,taper=.035,rows=50);rhd=headrest(RX,RO,RA,.676,.122,.070,.042,.026)
    two('rcu',rcu);two('rbk',rbk);two('rhd',rhd)
    add('mcu',cushion(0,rc,.735,.184,.125,.010,rows=46));mb=backrest(0,RO,RA,.590,.184,.125,.012,yoke=.455,th=.100,taper=.03,rows=44,h0=.205,lum=0);add('mbk',mb);add('mhd',headrest(0,RO,RA,.640,.112,.050,.040,.026))
    add('rarm',pad((0,.925,1.018),(.088,.160,.040),1,.028,3.4,44,44,end=(.030,),edge=(48,132)))
    # 后座两侧与立柱之间的填充侧翼
    two('rsb',pad((.648,1.170,1.190),(.072,.062,.250),2,.040,3.6,40,40,end=(.032,),mat=1,R=[[1,0,0],[0,np.cos(RA),np.sin(RA)],[0,-np.sin(RA),np.cos(RA)]]))
    for s in(cu,rcu):
        m=s['P'].shape[1]
        for i in s['ci'][1:3]:
            q=crvs(dict(P=s['P'],N=s['Nf']),[(i,2,m-4)],lift=.0024)[0];C+=[(q,.0031,'piping','cabin'),([[-x,y,z] for x,y,z in q],.0031,'piping','cabin')]
    for s in(bk,rbk):
        y=s['rj'][0]
        for i in s['ci'][1:3]:
            q=crvs(dict(P=s['P'],N=s['Nf']),[(i,2,y+1)],lift=.0024)[0];C+=[(q,.0031,'piping','cabin'),([[-x,yy,z] for x,yy,z in q],.0031,'piping','cabin')]
    # ---- 扶手箱对开盖
    for s in(-1,1): add('arm%d'%s,pad((s*.0590,.112,.968),(.0575,.168,.034),1,.024,3.8,44,46,end=(.030,),edge=(48,132)))
    # ---- 仪表台顶面
    S,c=sect([([(-.772,1.316),(-.735,1.336),(-.66,1.346),(-.575,1.346),(-.522,1.339)],18),([(-.522,1.339),(-.500,1.329),(-.489,1.313),(-.493,1.299),(-.507,1.294),(-.540,1.294)],14)]);X=np.linspace(-.724,.724,70)
    Ft=lambda S,x:np.stack([np.full(len(S),x),S[:,0]+.012*(x/.72)**2*sm(-.75,-.55,S[:,0]),S[:,1]-.012*sm(.712,.724,abs(x))],1);add('dtop',strip(S,c,X,Ft,mat=1,ref=(0,-.65,1.20),wr=.0009))
    # ---- 副驾前方软包（扶手把后面）
    S,c=sect([([(-.545,1.290),(-.526,1.287),(-.515,1.272),(-.512,1.250)],8),([(-.512,1.250),(-.510,1.225),(-.513,1.197),(-.526,1.183),(-.545,1.180)],10)]);Xp=np.linspace(-.712,-.176,46);add('dpas',strip(S,c,Xp,lambda S,x:np.stack([np.full(len(S),x),S[:,0]+.010*(x/.72)**2+.02*sm(.012,0,min(x+.712,-.176-x)),S[:,1]],1),mat=0,ref=(-.4,-.7,1.2),wr=.0008))
    # ---- 膝部软包（驾驶侧 / 手套箱）
    S,c=sect([([(-.545,1.052),(-.503,1.049),(-.481,1.040),(-.473,1.022)],9),([(-.473,1.022),(-.467,.985),(-.470,.940),(-.488,.903),(-.535,.884),(-.66,.874)],20)])
    for s,n in((1,'dlL'),(-1,'dlR')):
        Xl=np.linspace(.170,.716,54);k=[int(np.argmin(np.abs(Xl-x))) for x in(.186,.700)];p=strip(S,c,Xl,lambda S,x:np.stack([np.full(len(S),x),S[:,0]+.010*(x/.72)**2-.025*sm(.010,0,min(x-.170,.716-x))*(S[:,1]>.895),S[:,1]],1),mat=0,rj=k,ref=(.44,-.72,.97),wr=.0009);add(n,p if s>0 else mirror(p))
    # ---- 中央通道侧面：下段黑、上沿主色
    S,c=sect([([(.150,.590),(.147,.70),(.142,.800)],10),([(.142,.800),(.139,.862),(.134,.892),(.122,.906),(.106,.909)],13)]);Y=np.linspace(-.520,.284,40)
    two('csd',strip(S,c,Y,lambda S,y:np.stack([S[:,0]-.006*sm(.270,.284,y),np.full(len(S),y),S[:,1]],1),mat=lambda i,j:1 if i<c[0] else 0,ref=(0,-.1,.75),wr=.0007))
    # ---- 门板
    for g,d in DOORS.items(): door(O,g,d)
    bin_(O,'doorFL',-.618,.196);bin_(O,'doorRL',.336,.860)
    add('rim',rim(SW['c'],SW['n'],SW['R']))
    # ---- 前座靠背地图袋（皮面袋口带松紧）
    s_,c_=np.sin(FA),np.cos(FA)
    S,c=sect([([(.235,.002),(.300,.010),(.322,.020),(.3265,.026),(.322,.031)],10),([(.322,.031),(.290,.034),(.22,.036),(.14,.030),(.085,.016),(.066,.000)],18)]);Xq=np.concatenate([-.178+.03*(1-np.cos(np.linspace(0,np.pi/2,9))),np.linspace(-.145,.145,24),.148+.03*np.sin(np.linspace(0,np.pi/2,9))])
    def Fp(S,x):
        e=max(0,1-(max(0,abs(x)-.148)/.030)**2)**.5;q=.1285+S[:,1]*e+.004*np.sin(x*21+1)*np.clip((S[:,0]-.24)/.08,0,1);h=S[:,0]-.010*(1-(x/.178)**2)*np.clip((S[:,0]-.27)/.05,0,1);return np.stack([np.full(len(S),FX+x),FO[0]+h*s_+q*c_,FO[1]+h*c_-q*s_],1)
    two('map',strip(S,c,Xq,Fp,mat=1,ref=(FX,.15,1.05),wr=.0014))
    # ---- 遮阳板
    for s in(-1,1): add('vis%d'%s,pad((s*.372,-.312,1.842),(.170,.074,.011),0,.0105,4.5,36,40,end=(.014,),mat=1,R=[[1,0,0],[0,np.cos(.16),-np.sin(.16)],[0,np.sin(.16),np.cos(.16)]]))
    return O,C
if __name__=='__main__':
    d=sys.argv[1];os.makedirs(d,exist_ok=True);rd=d+'_raw';os.makedirs(rd,exist_ok=True);RAW=[];O,C=everything();L=[]
    for f in os.listdir(d): os.remove(d+'/'+f)
    for n,g,s in O:
        assert np.isfinite(s['V']).all() and np.isfinite(s['N']).all(),n
        if s.get('raw'): RAW.append(n)
        for k,t_ in(('V','f4'),('N','f4'),('T','u4'),('M','i1'),('Q','f4'),('E','f4'),('U','f4')): s[k].astype(t_).tofile(f"{rd if s.get('raw') else d}/{n}.{k}")
        L.append([n,g])
    # 滚边曲线抽稀到 12 mm
    def thin(c):
        c=np.array(c);o=[c[0]]
        for p in c[1:-1]:
            if np.linalg.norm(p-o[-1])>.012: o.append(p)
        return np.round(np.array(o+[c[-1]]),5).tolist()
    json.dump(dict(parts=[x for x in L if x[0] not in RAW],curves=[]),open(d+'/uph.json','w'))
    json.dump(dict(parts=L,raw=RAW,rawdir=rd,curves=[[thin(c),r,m,g] for c,r,m,g in C]),open(rd+'/uph.json','w'))
    print('规整网格',sum(len(s['T']) for _,_,s in O if s.get('raw')),sum(len(s['T']) for _,_,s in O),len(L),len(C))
