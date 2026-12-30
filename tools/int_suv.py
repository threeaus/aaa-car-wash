"""越野车内饰装配：软包(uph_suv -> uph_lo) + 硬质件 -> int__<组> 网格、点属性、uv1 图集。
用法: Blender -b --factory-startup --python int_suv.py -- <软包减面目录> <输出 int_suv.blend>"""
import bpy,bmesh,sys,os,json,math,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.dont_write_bytecode=True
import numpy as np
from suv_kit import *
import suv_kit as K,int_suv_ui as UI
UPH,OUT=sys.argv[sys.argv.index('--')+1:][:2];T0=time.time()
def log(*a): print('LOG',round(time.time()-T0,1),*a,flush=True)
MATN=['leatherA','leatherB','suede','wood','carbon','plastic','rubber','chrome','piano','carpet','piping','headliner','screen','gauge','belt','decal']
C_='cabin';R_=(-1,0,0);U_=(0,0,1);FA=math.radians(13);FO=(.130,.872);FX=.385;RA=math.radians(17);RO=(1.088,.878);RX=.377
SWc,SWn,SWR=A([.385,-.338,1.122]),nz(A([0,.905,.425])),.187
DOORS=dict(doorFL=dict(O=FD,W=WFD,y0=-.640,y1=.226,b0=-.385,a0=-.300,a1=.190,s=-.505,R=.084,b=(-.618,.196)),doorRL=dict(O=RD,W=WRD,y0=.308,y1=1.128,b0=.545,a0=.560,a1=1.030,s=.440,R=.078,b=(.336,.860)))
# ───────────── 小工具 ─────────────
def pan(g,m,F,O,holes=(),to=None,**k):
    """自动判断朝向：法线朝向参考点 to"""
    O=np.asarray([p[:2] for p in O],float) if len(O[0])>2 else np.asarray(O,float);c=O.mean(0)[None];s=1 if (A(to)-F(c)[0])@nrm(F,c)[0]>0 else -1
    panel(g,m,F,O,holes,sgn=s,**k)
def with_uv(f,w,h,rect,fn,c=(0,0)):
    u0,v0,u1,v1=UI.uv(rect);o=f.p(*c)
    def q(P): d=P-o;return np.stack([u0+(u1-u0)*((d@f.u)/w+.5),v0+(v1-v0)*((d@f.v)/h+.5),np.zeros(len(P))],1)
    CUR['qf']=q;fn();CUR['qf']=None
def quad(g,m,f,w,h,mir=False): emit(g,m,[f.p(-w/2,-h/2),f.p(w/2,-h/2),f.p(w/2,h/2),f.p(-w/2,h/2)],[(0,1,2,3)],None,None,mir)
def decal(g,f,name,s,mir=False,m='decal'):
    if f.v[1]>.9 and f.w[2]>.9: f=frame(f.o,-f.u,-f.v)   # 台面上的字符朝坐着的人
    with_uv(f,s,s,UI.ICON(UI.NAMES.index(name)),lambda:quad(g,m,f,s,s,mir))
def btn(g,f,w,h,t=.0045,icon=None,m='piano',r=.0035,mir=False,seg=1,ic=.8,e=.0013):
    slab(g,m,f.at(-.002),rrect(-w/2,w/2,-h/2,h/2,r,45),t+.002,e,seg,mir=mir)
    if icon: decal(g,f.at(t+.00025),icon,min(w,h)*ic,mir)
def loop3(P): return np.asarray(P,float)
def ctube(g,m,P,r,n=8,mir=False,sq=(1,1)):
    """闭合管"""
    P=A(P,float);n=5 if r<.0032 else 6;keep=[0]
    for i in range(1,len(P)):   # 按弦高 0.45 mm 抽点
        a,b=P[keep[-1]],P[(i+1)%len(P)];q=P[keep[-1]+1:i+1];e=nz(b-a);dv=q-a
        if np.linalg.norm(dv-np.outer(dv@e,e),axis=1).max()>.00045 or np.linalg.norm(b-a)>.25: keep.append(i)
    P=P[keep];k=len(P);d=nz(nz(np.roll(P,-1,0)-P)+nz(P-np.roll(P,1,0)));c=P.mean(0);V=[]
    ax=nz(np.cross(P[0]-c,P[k//4]-c))
    for i in range(k):
        u=nz(np.cross(d[i],ax));w=np.cross(d[i],u)
        for j in range(n): a=2*math.pi*j/n;V.append(P[i]+u*math.cos(a)*r*sq[0]+w*math.sin(a)*r*sq[1])
    F=[(i*n+j,i*n+(j+1)%n,((i+1)%k)*n+(j+1)%n,((i+1)%k)*n+j) for i in range(k) for j in range(n)]
    a,b,c_,e=[A(V[i]) for i in F[0]];q=(a+b+c_+e)/4
    if np.cross(b-a,e-a)@(q-P[0])<0: F=[f[::-1] for f in F]
    emit(g,m,A(V),F,None,None,mir,60)
def turbine(g,f,R,mir=False,n=11):
    """涡轮出风口：镀铬外圈 + 后倾叶片 + 中心旋钮"""
    lathe(g,'chrome',f,rprof([(R+.0065,-.003),(R+.0065,.0045),(R+.001,.0095),(R-.0045,.0075),(R-.0065,.0010),(R-.0068,-.004)],.0022,30),56,ang=50,mir=mir)
    lathe(g,'piano',f,[(R-.0068,-.003),(R-.0085,-.026),(0,-.026)],40,mir=mir)
    r0,r1=.0125,R-.0072
    for k in range(n):
        a=2*math.pi*k/n;V=[]
        for r,tw in((r0,.95),((r0+r1)/2,.80),(r1,.62)):
            c=a+.16*(r-r0)/(r1-r0);w=.0062+.0050*(r-r0)/(r1-r0);e=A([math.cos(c),math.sin(c)]);t=A([-e[1],e[0]])
            for s,h in((-1,-1),(0,0),(1,1)): q=e*r+t*w*s*math.cos(tw);V.append(f.p(q[0],q[1],-.0085+w*math.sin(tw)*h+(.0012 if s==0 else 0)))
            q=e*r+t*w*.9*math.cos(tw);V.append(f.p(q[0]+t[0]*.0012,q[1]+t[1]*.0012,-.0085+w*math.sin(tw)*.9-.0022))
        F=[]
        for i in range(2):
            for j in range(3): F.append((i*4+j,(i+1)*4+j,(i+1)*4+j+1,i*4+j+1))
        emit(g,'chrome' if k%1 else 'piano',A(V),F,None,None,mir,35);emit(g,'piano',A(V),[(0,4,7,3),(4,8,11,7)],None,None,mir,35)
    lathe(g,'chrome',f,rprof([(.0145,-.012),(.0145,-.002),(.0115,.0045),(.0085,.0052)],.0015,40)+0 if False else rprof([(.0145,-.012),(.0145,-.001),(.0105,.0050),(.0072,.0040),(0,.0040)],.0014,40),26,ang=40,mir=mir)
def knob(g,f,r,h,mir=False,icon=None,n=36,cap='piano'):
    """滚花旋钮"""
    lathe(g,'piano',f,[(r*1.20,-.001),(r*1.20,.0025),(r*1.12,.0035),(r*.9,.0035)],32,mir=mir)
    V=[];F=[];pr=[(1.,.0030),(1.,h*.80),(.95,h*.95),(.86,h)];k=len(pr)
    for i in range(n*2):
        a=math.pi*i/n;q=1.+(.022 if i%2 else -.022)
        for j,(x,z) in enumerate(pr): x=x*r*(q if j<2 else 1);V.append(f.p(x*math.cos(a),x*math.sin(a),z))
    m=n*2;F=[(i*k+j,((i+1)%m)*k+j,((i+1)%m)*k+j+1,i*k+j+1) for i in range(m) for j in range(k-1)];emit(g,'chrome',A(V),F,None,None,mir,24)
    lathe(g,cap,f,[(r*.86,h),(r*.80,h*.93),(0,h*.93)],28,mir=mir)
    if icon: decal(g,f.at(h*.93+.0003),icon,r*.95,mir)
def screw(g,f,r=.006,mir=False): lathe(g,'chrome',f,[(r,-.0005),(r*.8,.0026),(r*.42,.0028),(0,.0010)],12,ang=30,mir=mir)
def perf(g,f,R,mir=False,p=.0180):
    """冲孔网罩：六角孔阵"""
    H=[]
    for i in range(-8,9):
        for j in range(-8,9):
            x=p*(i+j*.5);y=p*j*.866
            if math.hypot(x,y)<R-.011: H.append(A([(x+p*.36*math.cos(math.radians(30+60*k)),y+p*.36*math.sin(math.radians(30+60*k))) for k in range(6)]))
    F=lambda q:f(q,.0045*(1-(q[:,0]**2+q[:,1]**2)/R**2))
    panel(g,'chrome' if 0 else 'piano',F,circ((0,0),R-.002,40),H,r=0,noflange=True,hnofl=True,maxl=.03,mir=mir)
    lathe(g,'plastic',f,[(R,-.007),(0,-.007)],24,mir=mir)
def speaker(g,f,R,mir=False):
    lathe(g,'chrome',f,rprof([(R+.0085,-.004),(R+.0085,.0035),(R+.004,.0080),(R-.001,.0055),(R-.003,-.004)],.002,30),60,ang=50,mir=mir);perf(g,f,R,mir)
def strap(g,P,w,n=None,m='belt',th=.0016,mir=False):
    """织带：给中心线点与宽度方向"""
    P=A(P,float);d=nz(np.gradient(P,axis=0));u=nz(A(w,float));V=[]
    W=np.linalg.norm(w)
    for p,t in zip(P,d):
        q=nz(u-t*(u@t));h=np.cross(q,t)
        for a,b in((-1,0),(-.92,th*.7),(0,th),(.92,th*.7),(1,0),(.92,-th*.7),(0,-th),(-.92,-th*.7)): V.append(p+q*W/2*a+h*b)
    k=8;F=[(i*k+j,(i+1)*k+j,(i+1)*k+(j+1)%k,i*k+(j+1)%k) for i in range(len(P)-1) for j in range(k)]
    a,b,c,e=[A(V[i]) for i in F[1]];
    if np.cross(b-a,e-a)@((a+b+c+e)/4-(P[0]+P[1])/2)<0: F=[f[::-1] for f in F]
    emit(g,m,A(V),F,None,None,mir,50)
def net(g,F,u0,u1,v0,v1,p=.046,w=.0036,mir=False,m='belt'):
    """菱形网兜：两组斜带，贴在 F(u,v) 面上"""
    for s in(1,-1):
        c=-(v1-v0) if s>0 else 0
        k0=int((u1-u0+v1-v0)/p)
        for k in range(1,k0+1):
            a=u0+k*p-(v1-v0) if s>0 else u0+k*p
            # u=a+s*(v-v0) 与边框求交
            t=[v0,v1];q=[a+(s*(x-v0)) for x in t];lo,hi=v0,v1
            if s>0: lo=max(lo,v0+u0-a);hi=min(hi,v0+u1-a)
            else: lo=max(lo,v0+a-u1);hi=min(hi,v0+a-u0)
            if hi-lo<.01: continue
            n=max(2,int((hi-lo)/.045)+1);vv=np.linspace(lo,hi,n);L=np.stack([a+s*(vv-v0),vv],1);d=A([1,-s])*w/2/math.sqrt(2)
            P=np.concatenate([F(L-d),F(L+d)])+0;emit(g,m,P,[(i,i+1,n+i+1,n+i) for i in range(n-1)],None,None,mir,60)
def dome(f,a,b,h): return lambda p:f(p,h*np.maximum(0,1-(p[:,0]/a)**2-(p[:,1]/b)**2))
fY=lambda y:frame((0,y,0),R_,U_)            # 朝后(+Y)的面，u 向 -X
fS=lambda x,y,z:frame((x,y,z),(0,-1,0),U_)  # 驾驶侧门板朝里(-X)的面
def zfl(y): return .5865+1.25*softp(-.575-y,.022)
FLOOR=lambda p:np.stack([p[:,0],p[:,1],zfl(p[:,1])],1)
FLAT=lambda z:(lambda p:np.stack([p[:,0],p[:,1],np.full(len(p),z)],1))
ROOFIN=lambda p:np.stack([p[:,0],p[:,1],1.880-.028*(p[:,0]/.76)**2-.012*((p[:,1]-.75)/1.3)**2],1)
def above(O,z):
    """取开口轮廓 z 以上的一段（-Y 侧 -> +Y 侧），两端补到 z"""
    O=O if area2(O)<0 else O[::-1];w=O[:,1]>z;k=next(i for i in range(len(O)) if w[i] and not w[i-1]);q=np.roll(O,-k,0);q=q[:int(w.sum())];a,b=O[k-1],q[0];s=(z-a[1])/(b[1]-a[1]);p0=a+(b-a)*s;q2=np.roll(O,-k,0)[int(w.sum())];a,b=q[-1],q2;s=(z-a[1])/(b[1]-a[1]);p1=a+(b-a)*s
    return np.concatenate([[p0],q,[p1]])
# ───────────── 顶棚 / 立柱 / 门洞 ─────────────
def shell():
    wt(.5);gx=lin(-.6,.6,9);gy=lin(-.35,1.95,11)
    pan(C_,'headliner',ROOFIN,rrect(-.690,.690,-.462,2.045,.03),to=(0,.7,1),r=.010,seg=3,depth=.03,gu=gx,gv=gy)
    # 上半侧围：一张带门洞/窗洞缺口的整板
    a,b=above(offs(FD,-.0262),1.350),above(offs(RD,-.0262),1.350);D=deep(SIDE,.127);yf=lambda z:-.712+math.tan(TW)*(z-1.30)
    P=np.concatenate([[(yf(1.350),1.350)],a,b,[(2.038,1.350),(2.038,1.872),(yf(1.872),1.872)]]);P=P[::1]
    pan(C_,'headliner',D,P,[offs(WQ,-.026)],to=(0,.6,1.6),r=.005,seg=2,depth=.011,hr=.008,hd=.035,gu=lin(-.3,1.9,9),gv=[1.42,1.5,1.6,1.7,1.8],mir=True)
    # B 柱下段、前踢脚、门槛
    D2=deep(SIDE,.129);wt(.7)
    for y0,y1 in((.2395,.2930),(-.744,-.6755)): pan(C_,'plastic',D2,rrect(y0,y1,.590,1.349,.006),to=(0,0,1),r=.005,depth=.014,gv=[.8,1.0,1.2,1.3],mir=True)
    for y0,y1 in((-.655,.222),(.325,.850)):
        f=frame((.717,0,.5925),(0,1,0),(-1,0,0));slab(C_,'chrome',f.at(-.004),rrect(y0,y1,-.0265,.0265,.006),.0045,.0022,2,mir=True)
        for k in range(4): slab(C_,'rubber',f,rrect(y0+.03,y1-.03,-.0185+k*.0105,-.0130+k*.0105,.002,45),.0019,.0008,1,mir=True)
    wt(.5)
    # A 柱护板：风挡侧边 -> 门洞前沿 的弧面
    def Fa(p):
        s,z=p[:,0],p[:,1];t=(z-1.30)/CT;w=WS(np.stack([np.full(len(z),.692),t],1))+np.outer(np.ones(len(z)),[-.012,.030,-.012]);y=np.array([dline(q) for q in z])+.034
        e=D(np.stack([y,z],1))+[-.002,0,0];return w*(1-s)[:,None]+e*s[:,None]+np.outer(np.sin(np.pi*np.clip(s,0,1))**.8*.016,[-.80,.55,0])
    pan(C_,'headliner',Fa,rrect(-.12,1.02,1.316,1.862,.01),to=(0,.3,1.3),r=.004,seg=1,depth=.010,gu=[.12,.3,.5,.7,.88],gv=[1.42,1.55,1.68,1.78],mir=True)
    # 后部 D 柱与尾门洞内圈
    pan(C_,'headliner',deep(REAR,.127),A([(-.735,1.20),(.735,1.20),(.69,1.875),(-.69,1.875)]),[A([(-.612,1.10),(.612,1.10),(.612,1.834),(-.612,1.834)])] if 0 else [],to=(0,0,1.5),r=0,noflange=True) if 0 else None
    q=above(offs(TG,-.0262),1.352);P=np.concatenate([q[::-1],[(-.722,1.352),(-.680,1.876),(.680,1.876),(.722,1.352)][::1]]) if q[0,0]<0 else np.concatenate([q,[(-.722,1.352),(-.680,1.876),(.680,1.876),(.722,1.352)]])
    P=np.concatenate([q,[(q[-1,0]+math.copysign(.105,q[-1,0]),1.352),(math.copysign(.684,q[-1,0]),1.876),(-math.copysign(.684,q[-1,0]),1.876),(-(q[-1,0]+math.copysign(.105,q[-1,0])),1.352)]])
    pan(C_,'headliner',deep(REAR,.128),P,to=(0,0,1.5),r=.005,depth=.012,gu=[],gv=[]);wt(1)
def floor():
    wt(.62)
    pan(C_,'carpet',FLOOR,[(-.738,-.736),(.738,-.736),(.738,.912),(.585,.925),(.585,1.148),(-.585,1.148),(-.585,.925),(-.738,.912)],to=(0,0,2),r=0,noflange=True,gu=lin(-.6,.6,5),gv=[-.72,-.70,-.68,-.66,-.64,-.62,-.60,-.58,-.56,-.54,-.52,-.3,0,.4])
    pan(C_,'carpet',fY(-.7365),[(-.738,.70),(.738,.70),(.738,.93),(-.738,.93)],to=(0,2,.8),r=0,noflange=True)
    pan(C_,'plastic',lambda p:np.stack([p[:,0],p[:,1],np.full(len(p),.8785)],1),[(-.724,-.74),(.724,-.74),(.724,-.535),(-.724,-.535)],to=(0,-.6,0),r=0,noflange=True)
    # 全尺寸橡胶脚垫：高围边 + 回字导水槽 + 中部斜向防滑条
    def mat(F,O,mir,nl=2,sl=.034,dirx=1):
        wt(1.15);O=fil(O,.045,18);up=lambda h:(lambda p:F(p)+[0,0,h])
        pan(C_,'rubber',up(.007),O,to=(0,0,3),r=.003,seg=1,depth=.007,gu=lin(O[:,0].min()+.03,O[:,0].max()-.03,4) if O[:,1].min()<-.5 else [],gv=[g for g in(-.68,-.66,-.64,-.62,-.60,-.58,-.56,-.54,-.52,-.48) if O[:,1].min()+.005<g<O[:,1].max()-.02],mir=mir,maxl=.05 if O[:,1].min()<-.5 else .10)
        ribbon(C_,'rubber',up(.007),offs(O,-.0085),[(.0075,-.001),(.0060,.0105),(.0030,.0125),(-.0010,.0120),(-.0055,.0040),(-.0075,-.001)],closed=True,mir=mir,ang=50,maxl=.10)
        for k in range(nl): ribbon(C_,'rubber',up(.007),offs(O,-.030-.017*k),[(.0040,-.0005),(.0026,.0036),(-.0026,.0036),(-.0040,-.0005)],closed=True,mir=mir,ang=30,maxl=.10)
        I=offs(O,-.030-.017*nl);lo,hi=I.min(0),I.max(0);c=lo[1]+lo[0]*0-(hi[0]-lo[0])*dirx*.5
        t=lo[1]-(hi[0]-lo[0])
        while t<hi[1]+(hi[0]-lo[0]):
            # 斜条与内框求交
            x=np.linspace(lo[0]-.001,hi[0]+.001,90);L=np.stack([x,t+dirx*.55*(x-lo[0])],1);w=inside(L,I)
            if w.sum()>6:
                q=L[w];q=q[[0,-1]];n=max(2,int(np.linalg.norm(q[1]-q[0])/.05)+1) if q[:,1].min()<-.50 else 2;q=np.stack([np.linspace(q[0,k],q[1,k],n) for k in(0,1)],1)
                ribbon(C_,'rubber',up(.007),q,[(.0042,-.0005),(.0027,.0036),(-.0027,.0036),(-.0042,-.0005)],mir=mir,ang=30,maxl=9)
            t+=sl
    mat(FLOOR,[(.176,-.690),(.690,-.690),(.698,-.30),(.698,-.075),(.560,-.055),(.176,-.055)],True)
    mat(FLOOR,[(.022 if 0 else .165,.262),(.690,.262),(.690,.600),(.165,.600)],True,1,.036,-1)
    wt(.9);mat(FLOOR,[(-.140,.312),(.140,.312),(.140,.600),(-.140,.600)],False,1,.036,1)
    # 踏板与歇脚板
    wt(1)
    for x,y,z,w,h,n in((.300,-.655,.735,.026,.062,4),(.415,-.640,.755,.042,.030,3),(.590,-.690,.735,.036,.085,5)):
        f=frame((x,y,z),R_,(0,-.45,.89));slab(C_,'chrome',f,rrect(-w,w,-h,h,.008),.006,.002,2,back=True)
        for k in range(n): slab(C_,'rubber',f.at(.0055),rrect(-w*.72,w*.72,-h+h*2*(k+.5)/n-.0045,-h+h*2*(k+.5)/n+.0045,.0035,45),.0028,.001,1)
        if x<.5: tube(C_,'plastic',[(x,y-.004,z),(x,y-.030,z+.05),(x,-.735,z+.16)],.0095,8)
# ───────────── 座椅硬件 ─────────────
def seats():
    s_,c_=math.sin(FA),math.cos(FA);wt(.9)
    f=frame((FX-.232,0,0),(0,1,0),(0,0,1));O=fil([(-.288,.690),(.185,.690),(.215,.735),(.205,.800),(-.262,.822),(-.300,.780)],.02)
    bar(C_,'plastic',f,O,0,.464,.008,2,mir=True)
    # 座椅底座（抽屉式）与滑轨
    bar(C_,'plastic',frame((FX-.185,0,0),(0,1,0),(0,0,1)),fil([(-.235,.580),(.165,.580),(.150,.700),(-.215,.700)],.012),0,.370,.006,2,mir=True)
    for x in(-.205,.205): bar(C_,'chrome',frame((FX+x-.014,0,0),(0,1,0),(0,0,1)),rrect(-.265,.195,.583,.606,.004),0,.028,.003,1,mir=True)
    f=frame((FX,.1625,.640),R_,(0,.12,.99))
    for k in range(5): slab(C_,'piano',f.at(-.004),rrect(-.13,.13,-.034+k*.017-.0045,-.034+k*.017+.0045,.003,45),.0075,.0015,1,mir=True)
    # 座椅调节开关（外侧护板）
    f=frame((FX+.232,-.06,.752),(0,1,0),(0,0,1));slab(C_,'chrome',f,rrect(-.075,.030,-.0065,.0095,.007),.011,.003,2,mir=True);slab(C_,'chrome',f,fil([(.046,-.010),(.066,-.012),(.074,.045),(.058,.047)],.006),.011,.003,2,mir=True)
    # 靠背背壳
    o=(FX,FO[0]+.1195*c_,FO[1]-.1195*s_);B=frame(o,R_,(0,s_,c_));wt(1.1)
    slab(C_,'plastic',B,fil([(-.196,.012,.03),(.196,.012,.03),(.212,.26,.2),(.196,.470,.08),(.150,.560,.05),(-.150,.560,.05),(-.196,.470,.08),(-.212,.26,.2)],.04,12),.0085,.006,3,gu=[-.12,0,.12],gv=[.15,.3,.45],mir=True)
    P=fil([(-.176,.036),(.176,.036),(.188,.26,.2),(.172,.455,.06),(.135,.532,.04),(-.135,.532,.04),(-.172,.455,.06),(-.188,.26,.2)],.03,18)
    ctube(C_,'chrome',B(P,.0088),.0018,6,mir=True)
    # 靠背出风口
    v=B.sh(0,.395,.0085);O=rrect(-.078,.078,-.022,.022,.010)
    ribbon(C_,'chrome',v,O,rprof([(.0055,-.001),(.0055,.0040),(.0015,.0065),(-.0025,.0050),(-.0035,-.001)],.0015,40),closed=True,mir=True,ang=50);panel(C_,'piano',v.at(.0004),O,r=0,noflange=True,mir=True)
    for k in(-1,0,1): slab(C_,'piano',v.sh(0,k*.0115,.0004),rrect(-.074,.074,-.0032,.0032,.0015,45),.0045,.0012,1,mir=True)
    slab(C_,'chrome',v.sh(.030,0,.001),rrect(-.006,.006,-.009,.009,.003,45),.0065,.0012,1,mir=True)
    # 靠背拉手：金属座 + 皮质握把；挂钩
    L=[B.p(x,.492+.006*(1-(x/.085)**2),.0085+h) for x,h in((-.098,.0),(-.096,.016),(-.082,.027),(-.05,.031),(0,.032),(.05,.031),(.082,.027),(.096,.016),(.098,0))];tube(C_,'leatherB',L[2:7],.0088,12,mir=True);[tube(C_,'chrome',q,.0076,10,mir=True) for q in(L[:3],L[6:])]
    for x in(-.098,.098): lathe(C_,'chrome',B.sh(x,.492,.0085),rprof([(.0145,-.001),(.0145,.003),(.0105,.0055),(0,.0055)],.0015,40),24,mir=True)
    # 头枕杆
    for x in(-.055,.055):
        tube(C_,'chrome',[(FX+x,FO[0]+h*s_+.040*c_,FO[1]+h*c_-.040*s_) for h in(.60,.70)],.0062,10,mir=True);lathe(C_,'plastic',frame((FX+x,FO[0]+.632*s_+.040*c_,FO[1]+.632*c_-.040*s_),(1,0,0),(0,c_,-s_)),[(.014,.010),(.013,.0135),(.006,.0135)][::1],18,mir=True)
    s2,c2=math.sin(RA),math.cos(RA)
    for x0 in(-RX,0,RX):
        for x in(-.045,.045): tube(C_,'chrome',[(x0+x,RO[0]+h*s2+.034*c2,RO[1]+h*c2-.034*s2) for h in(.565,.645)],.0058,10)
    # 后座底座与插扣
    wt(.6);f=frame((0,.640,0),(1,0,0),(0,0,1));panel(C_,'carpet',f,rrect(-.572,.572,.570,.800,.012),r=.012,seg=2,depth=.45,maxl=.4);wt(1)
    for x in(-.196,.196,-.120,.120):
        f=frame((x,1.045,.905),(1,0,0),nz(A([0,-.45,.9])));bar(C_,'piano',f,rrect(-.0115,.0115,-.030,.030,.004),-.0055,.0055,.002,1)
        slab(C_,'chrome',f.sh(0,.020,.0052),rrect(-.0075,.0075,-.0055,.0055,.002,45),.002,.0008,1)
    # 前排插扣
    f=frame((.1545,.050,.915),(0,1,0),(0,-.0,1));bar(C_,'piano',frame((.149,.050,.915),(0,1,0),(0,0,1)),rrect(-.014,.014,-.036,.036,.005),0,.013,.003,2,mir=True);tube(C_,'belt',[(.1555,.050,.89),(.156,.052,.80),(.157,.058,.70)],.0075,8,mir=True)
    # 前安全带（B 柱）
    yb=.266
    def xb(z): return float(X(yb,z))-.129
    lathe(C_,'plastic',frame((xb(1.60),yb,1.600),(0,-1,0),U_),rprof([(.030,-.002),(.030,.008),(.022,.0145),(0,.0145)],.003,30),28,mir=True)
    f=frame((xb(1.60)-.016,yb,1.592),(0,-1,0),nz(A([.18,0,1])));ctube(C_,'chrome',f(rrect(-.033,.033,-.017,.017,.012)),.0042,8,mir=True)
    zz=[1.590,1.52,1.42,1.33,1.2,1.0,.86,.76];strap(C_,[(xb(max(z,1.0))-.013-.004*(z<1.4),yb,z) for z in zz],(0,.046,0),mir=True)
    slab(C_,'plastic',fS(xb(.74),yb,.735),rrect(-.0255,.0255,-.055,.045,.008),.022,.005,2,mir=True)
    bar(C_,'piano',fS(xb(1.05)-.011,yb,1.075),rrect(-.028,.028,-.010,.010,.004),0,.007,.002,1,mir=True);slab(C_,'chrome',fS(xb(1.05)-.013,yb,1.052),fil([(-.024,-.030),(.024,-.030),(.026,.014),(-.026,.014)],.006),.0035,.001,1,back=True,mir=True)
    # 后安全带
    strap(C_,[(.683,1.196,1.628),(.679,1.200,1.56),(.674,1.206,1.50),(.668,1.212,1.440)],(.012,-.044,0),mir=True);slab(C_,'plastic',frame((.662,1.215,1.4365),(1,0,0),(0,1,0)),rrect(-.022,.022,-.034,.034,.008),.006,.002,2,mir=True)
    lathe(C_,'plastic',frame((.699,1.195,1.640),(0,-1,0),U_),rprof([(.028,-.004),(.028,.006),(.020,.012),(0,.012)],.003,30),24,mir=True)
# ───────────── 方向盘 ─────────────
def wheel():
    wt(1.2);W=frame(SWc,R_,(0,-SWn[2],SWn[1]));R=SWR
    O=fil([(-.082,.044),(-.074,-.040),(-.036,-.080),(.036,-.080),(.074,-.040),(.082,.044),(.050,.062),(-.050,.062)],.020,15)
    panel(C_,'leatherB',lambda p:W(p,.0215-.012*((p[:,0]/.085)**2+(p[:,1]/.075)**2)),O,r=.007,seg=3,depth=.030,gu=lin(-.06,.06,7),gv=lin(-.06,.05,6))
    ctube(C_,'chrome',W(offs(O,-.010),.0218-.012*((offs(O,-.010)[:,0]/.085)**2+(offs(O,-.010)[:,1]/.075)**2)),.0011,5)
    lathe(C_,'chrome',W.sh(0,-.004,.0208),rprof([(.0205,-.002),(.0205,.0018),(.0170,.0030),(.0160,.0012)],.0008,40),40,ang=50);lathe(C_,'piano',W.sh(0,-.004,.0208),[(.0162,.0014),(0,.0018)],32)
    lathe(C_,'plastic',W,rprof([(.034,-.105),(.060,-.070),(.082,-.030),(.076,-.004),(.05,-.002)][::1],.010,25),40)
    for s in(-1,1):
        # 横辐：黑亮面板 + 金属框 + 按键
        O=fil([(s*.078,-.030),(s*.150,-.024),(s*.1735,-.012),(s*.1735,.016),(s*.150,.030),(s*.078,.036)],.008)
        F=lambda p:W(p,.0075-.0045*np.clip((np.abs(p[:,0])-.09)/.08,0,1))
        panel(C_,'piano',F,O,r=.0035,seg=2,depth=.014,gu=[],gv=[],back='plastic');ctube(C_,'chrome',F(offs(O,-.0015))+W.w*-.0008,.0021,6)
        k=.0062;ic=('vol','next','cruise') if s>0 else ('lane','ok','cam')
        for (x,y),n in zip(((.103,.016),(.103,-.012),(.146,.003)),ic): btn(C_,W.sh(s*x,y,k-.0035*(x>.12)),.030 if x<.12 else .024,.018,.0035,n,'plastic' if x<.12 else 'chrome' if 0 else 'plastic',.005)
        lathe(C_,'chrome',frame(W.p(s*.1245,.002,.0035),W.v,W.w),rprof([(.0045,-.0065),(.0095,-.0055),(.0095,.0055),(.0045,.0065)],.0012,40),24)
        # 下辐：双金属叉
        O=fil([(s*.012,-.070),(s*.034,-.066),(s*.050,-.1705),(s*.030,-.1765)],.004);panel(C_,'chrome',lambda p:W(p,.010-.006*np.clip((-p[:,1]-.08)/.09,0,1)),O,r=.003,seg=2,depth=.012,back='plastic')
        # 拨片与拨杆
        pan(C_,'plastic',lambda p:W(p,-.028),fil([(s*.098,.004),(s*.128,.002),(s*.146,.046),(s*.134,.053),(s*.104,.034)],.008),to=SWc+SWn,r=.002,seg=1,depth=.003)
    O=[(-.0135,-.074),(.0135,-.074),(.026,-.172),(-.026,-.172)];panel(C_,'piano',lambda p:W(p,.0035),A(O[::-1]),r=.001,seg=1,depth=.008)
    c=SWc-SWn*.085
    b=frame(c,R_,(0,-SWn[2],SWn[1]));bar(C_,'plastic',b,rrect(-.058,.058,-.050,.040,.022),-.16,.012,.010,3)
    for s,l in((-1,.150),(1,.150)):
        p=lambda x,y,h:b.p(s*x,y,h);tube(C_,'plastic',[p(.05,.010,-.012),p(.075,.012,-.008),p(.110,.020,0),p(.142,.028,.006)],1,sq=(.0062,.0085));tube(C_,'chrome',[p(.140,.0275,.0055),p(.150,.030,.0075),p(.158,.032,.009)],1,sq=(.0070,.0092))
    lathe(C_,'chrome',frame(b.p(.062,-.022,-.045),U_,(0,1,0)),rprof([(.014,-.004),(.014,.006),(.010,.009),(0,.009)],.002,40),22)
# ───────────── 仪表台 ─────────────
VZ=1.115
def dash():
    wt(.7);pan(C_,'plastic',fY(-.5265),rrect(-.7235,.7235,.885,1.302,.004),to=(0,2,1),r=.002,seg=1,depth=.02,maxl=.4)
    pan(C_,'plastic',frame((.7215,0,0),(0,1,0),U_),fil([(-.742,.880),(-.535,.882),(-.492,.905),(-.476,.95),(-.478,1.030),(-.512,1.062),(-.516,1.175),(-.500,1.29),(-.505,1.322),(-.545,1.339),(-.742,1.330)],.008),to=(2,-.6,1),r=.003,seg=2,depth=.010,mir=True)
    pan(C_,'plastic',frame((.7255,-.625,1.10),(0,1,0),U_),rrect(-.055,.055,-.10,.10,.02),to=(2,-.6,1),r=.002,seg=1,depth=.0035,mir=True)
    # 横贯饰条（碳纤维）+ 上下金属线
    wt(1.1);y=-.5155;f=fY(y);V=[(.655,.043),(.053,.043),(-.053,.043),(-.655,.043)];O=rrect(-.7165,.7165,1.0605,1.1685,.008)
    F=lambda p:f(p)+np.stack([0*p[:,0],.010*(p[:,0]/.72)**2,0*p[:,0]],1)
    panel(C_,'carbon',F,O,[circ((x,VZ),R-.002,36) for x,R in V],r=.0025,seg=2,depth=.012,hr=0,hd=.004,gu=lin(-.55,.55,7),gv=[1.09,1.14],maxl=.15)
    for x,R in V: turbine(C_,frame((-x,y+.010*(x/.72)**2+.0005,VZ),R_,U_),R)
    for z in(1.0565,1.1725): tube(C_,'chrome',[(x,y+.0030+.010*(x/.72)**2,z) for x in lin(-.7165,.7165,13)],1,sq=(.0034,.0034))
    # 联屏：一整块悬浮黑玻璃 + 金属背框
    d=frame((.198,-.4785,1.2555),R_,(0,-.105,.9945));wt(1.3)
    bar(C_,'piano',d,rrect(-.364,.364,-.0785,.0785,.010,18),-.011,.0,.0028,2);bar(C_,'chrome',d,rrect(-.3665,.3665,-.081,.081,.012,18),-.0145,-.0085,.0016,1);wt(.5);bar(C_,'plastic',d,rrect(-.30,.30,-.05,.05,.01),-.05,-.012,.004,1);wt(2.2)
    w,h=.298,.1341
    for x,m,n in((-.202,'gauge','cluster'),(.202,'screen','center')): g=d.sh(x,0,.00035);with_uv(g,w,h,UI.R[n],lambda:quad(C_,m,g,w,h))
    wt(1)
    # 副驾扶手把：金属座 + 皮质把
    P=[(-.232,-.512,1.234),(-.236,-.488,1.235),(-.254,-.468,1.236),(-.30,-.459,1.2365),(-.437,-.453,1.237),(-.575,-.456,1.2365),(-.622,-.464,1.236),(-.640,-.484,1.235),(-.644,-.506,1.234)]
    q=[P[2],P[3],(-.36,-.4555,1.237),P[4],(-.51,-.4545,1.237),P[5],P[6]];tube(C_,'leatherB',q,[.0125,.0145,.0150,.0150,.0150,.0145,.0125],16)
    for a in(P[:3]+[(-.262,-.4655,1.236)],P[-3:][::-1]+[(-.614,-.4622,1.236)]): tube(C_,'chrome',a,1,sq=(.0145,.0125))
    for x in(-.232,-.644): slab(C_,'chrome',frame((x,-.513,1.234),R_,U_),rrect(-.019,.019,-.026,.026,.008),.010,.003,2)
    # 中央控制台面：差速锁大键 / 空调键 / 滚花旋钮
    e=frame((0,-.4645,.992),R_,(0,-.17,.985));slab(C_,'plastic',e.at(-.03),rrect(-.164,.164,-.066,.066,.010),.030,.005,3,gu=[-.08,0,.08],gv=[0])
    slab(C_,'piano',e.at(-.001),rrect(-.152,.152,.012,.058,.006),.0025,.0012,1);wt(1.6)
    for x,n in((-.108,'lockF'),(-.036,'lockC'),(.036,'lockR'),(.108,'hazard')):
        ribbon(C_,'chrome',e.at(.0015),rrect(x-.0315,x+.0315,.0175,.0525,.005),[(.0018,0),(.0010,.0030),(-.0010,.0030),(-.0018,0)],closed=True,ang=30);btn(C_,e.sh(x,.035,.0015),.058,.030,.0045,n,'plastic',.004,ic=.86)
    for k,n in enumerate(('defF','ac','recirc','auto','heat','defR')): btn(C_,e.sh((k-2.5)*.0325,-.026,0),.0290,.0200,.0055,n,'chrome' if 0 else 'piano',.003,ic=.95)
    for x,n in((-.130,'temp+'),(.130,'temp+')): knob(C_,e.sh(x,-.024,0),.0195,.017,icon=None)
    tube(C_,'chrome',[e.p(x,-.0485,.0006) for x in(-.150,.150)],1,sq=(.0014,.0014));wt(1)
    # 手套箱开口线与按钮
    from scipy_free import low_y
    L=[]
    for u,z in rrect(.215,.690,.914,1.026,.018,15): L.append((u,z))
    L=split(A(L),[],[],.02);ctube(C_,'piano',[(-u,low_y(z)+.010*(u/.72)**2+.0004,z) for u,z in L],.0017,6)
    slab(C_,'chrome',frame((-.4525,low_y(1.0)+.0035,1.0),R_,(0,-.12,.99)),rrect(-.030,.030,-.0075,.0075,.004),.0055,.0018,2)
    # 驾驶侧下方：灯光旋钮
    knob(C_,frame((.665,low_y(.985)+.0095,.985),R_,(0,-.12,.99)),.019,.013,icon='lampL')
    # 顶面除雾风口与喇叭点缀
    for x0,x1 in((-.62,-.24),(-.19,.19),(.24,.62)):
        f=frame(((x0+x1)/2,-.712,1.3405),(1,0,0),(0,1,0));l=(x1-x0)/2;ribbon(C_,'plastic',f,rrect(-l,l,-.010,.010,.008),[(.003,0),(.002,.0022),(-.002,.0022),(-.003,0)],closed=True,ang=30);panel(C_,'piano',f.at(.0005),rrect(-l,l,-.010,.010,.008),r=0,noflange=True)
# ───────────── 中央通道 ─────────────
def console():
    wt(1.25);T=frame((0,0,.9075),(1,0,0),(0,1,0));O=rrect(-.1050,.1050,-.462,-.058,.012);cup=[(-.0495,-.120),(.0495,-.120)]
    panel(C_,'carbon',T,O,[circ(c,.0405,36) for c in cup],r=.003,seg=2,depth=.012,hr=0,hd=.004,maxl=.12)
    ctube(C_,'chrome',T(offs(O,.0012),.0008),.0030,7)
    for c in cup:
        f=T.sh(*c);lathe(C_,'chrome',f,rprof([(.0465,-.001),(.0462,.0030),(.0425,.0048),(.0390,.0030),(.0380,-.004)],.0012,40),52,ang=50);lathe(C_,'plastic',f,[(.0382,-.003),(.0362,-.060),(.0330,-.063)],36);lathe(C_,'rubber',f,[(.0350,-.0625),(.030,-.0600),(.026,-.0615),(.010,-.0615),(.008,-.0600),(0,-.0600)],28)
        for a in(90,210,330): t=math.radians(a);slab(C_,'rubber',frame(f.p(.0385*math.cos(t),.0385*math.sin(t),-.020),(-math.sin(t),math.cos(t),0),U_),rrect(-.006,.006,-.014,.010,.004,45),.0065,.0025,1)
    # 排挡
    s=T.sh(.040,-.330);slab(C_,'chrome',s,rrect(-.034,.034,-.050,.050,.014),.0055,.0022,2);slab(C_,'piano',s.at(.0050),rrect(-.029,.029,-.045,.045,.011),.0012,.0006,1)
    lathe(C_,'leatherB',s.at(.005),[(.0275,0),(.0285,.006),(.0245,.013),(.0250,.018),(.0195,.024),(.0198,.029),(.0140,.036),(.0110,.044)],32,ang=80);lathe(C_,'chrome',s,rprof([(.0125,.040),(.0135,.046),(.0125,.055),(.0110,.062)],.002,40),28)
    H=frame((s.o[0]-.0215,s.o[1],s.o[2]),(0,1,0),U_);O=fil([(-.043,.078,.012),(-.030,.056,.012),(.030,.053,.016),(.050,.074,.014),(.047,.100,.016),(.010,.113,.05),(-.036,.106,.016)],.01,12);bar(C_,'leatherB',H,O,0,.043,.0115,4)
    for x,sg in((.0435,1),(-.0005,-1)): slab(C_,'chrome',frame((H.o[0]+x-.0012*sg,s.o[1],s.o[2]),(0,sg,0),U_),(A(offs(O,-.0125))*[sg,1])[::sg],.0030,.0012,1)
    t=frame(s.p(0,-.004,.1105),(1,0,0),nz(A([0,1,.03])));slab(C_,'chrome',t.at(-.004),rrect(-.0135,.0135,-.030,.020,.006),.0055,.0016,2);decal(C_,t.sh(0,-.004,.0019),'park',.016)
    btn(C_,s.sh(-.0,-.073,.0005),.040,.020,.0045,'park','chrome',.004)
    # 驾驶模式旋钮 + 模式键
    k=T.sh(-.052,-.350);lathe(C_,'chrome',k,rprof([(.0385,-.001),(.0385,.0028),(.0350,.0045),(.0315,.0030),(.0312,.001)],.001,40),52,ang=50);lathe(C_,'piano',k,[(.0318,.0015),(.024,.0015)],36);knob(C_,k,.0255,.026,n=44);decal(C_,k.at(.0245),'hill',.026)
    for i,n in enumerate(('hill','snow','sand','rock')): btn(C_,T.sh(-.0835+i*.0225 if i<3 else -.0835+i*.0225,-.262,0),.0195,.0260,.0050,n,'piano',.003,ic=1.)
    btn(C_,T.sh(.020,-.262,0),.034,.026,.005,'cam','piano',.003);btn(C_,T.sh(.060,-.262,0),.034,.026,.005,'off','piano',.003,ic=1.1)
    btn(C_,T.sh(0,-.205,0),.150,.016,.0035,None,'chrome',.006)
    # 前端手机槽
    slab(C_,'rubber',T.sh(0,-.4275,0),rrect(-.090,.090,-.022,.022,.008),.0016,.0008,1);[slab(C_,'rubber',T.sh(-.075+i*.025,-.4275,.0014),rrect(-.0045,.0045,-.017,.017,.004,45),.0016,.0008,1) for i in range(7)]
    # 扶手箱体
    wt(.9);bar(C_,'leatherB',frame((0,0,0),(1,0,0),(0,1,0)),rrect(-.119,.119,-.053,.279,.014),.880,.9375,.006,2)
    slab(C_,'chrome',frame((0,-.0555,.948),(1,0,0),U_),rrect(-.020,.020,-.008,.008,.004),.006,.002,2)
    # 后端面
    wt(1.3);B=fY(.2745);z=.86;O=fil([(-.141,.590),(.141,.590),(.137,.80),(.130,.925),(-.130,.925),(-.137,.80)],.014);N=rrect(-.092,.092,.606,.690,.012)
    panel(C_,'plastic',B.at(.012),O,[N],r=.007,seg=3,depth=.03,hr=.003,hd=.05,gu=[-.05,.05],gv=[.72,.84]);panel(C_,'rubber',B.at(-.036),offs(N,.002),r=0,noflange=True)
    for x in(-.062,.062): turbine(C_,B.sh(x,.868,.0125),.0345,n=9)
    g=B.sh(0,.782,.012);slab(C_,'piano',g,rrect(-.066,.066,-.034,.034,.006),.0028,.0012,2)
    q=g.at(.0032);wt(2);with_uv(q,.120,.060,UI.R['rear'],lambda:quad(C_,'screen',q,.120,.060));wt(1.3)
    for i,n in enumerate(('temp-','fan','heat','temp+')): btn(C_,B.sh((i-1.5)*.034,.727,.012),.030,.016,.004,n,'piano',.003,ic=1.1)
    for x in(-.100,.100):
        slab(C_,'piano',B.sh(x,.782,.012),rrect(-.013,.013,-.024,.024,.004),.002,.0008,1)
        for v in(-.010,.012): ctube(C_,'chrome',B.sh(x,.782+v,.0142)(rrect(-.0062,.0062,-.0030,.0030,.0028,45)),.0009,5)
    wt(1)
# ───────────── 门板硬件 ─────────────
def doors():
    for g,d in DOORS.items():
        O,W=d['O'],d['W'];D=deep(SIDE,.104);q=offs(O,-.0355);q=q if area2(q)>0 else q[::-1]
        c=q[q[:,1]<1.343];# 下半卡板轮廓（到窗台）
        k=next(i for i in range(len(q)) if q[i,1]<1.343 and q[i-1,1]>=1.343);r=np.roll(q,-k,0);r=r[r[:,1]<1.343];P=np.concatenate([[(r[0,0],1.343)],r,[(r[-1,0],1.343)]])
        if g=='doorFL': P[-1]=(P[-1,0],1.343);P=np.array([p if not(p[1]>1.29 and p[0]<0) else (max(p[0],dline(p[1])+.040),p[1]) for p in P])
        wt(.8);pan(g,'plastic',D,P,to=(0,.2,1),r=.010,seg=3,depth=.031,gu=lin(P[:,0].min()+.05,P[:,0].max()-.05,6),gv=[.72,.84,1.0,1.15,1.27],mir=True)
        # 窗框内饰
        a=above(offs(O,-.0255),1.346);wq=offs(W,-.0245);wt(.45)
        pan(g,'plastic',deep(SIDE,.0865),np.concatenate([a,[(a[-1,0],1.330),(a[0,0],1.330)]]),[wq],to=(0,.2,1.6),r=.004,seg=1,depth=.009,hr=.003,hd=.022,mir=True)
        # 前段硬饰板：碳纤维 + 内开把手
        wt(1.25);y0,b0=d['y0']+.010,d['b0']-.010;x=.7455;f=fS(x,0,0);yc=(y0+b0)/2;O2=rrect(-b0,-y0,1.0885,1.2655,.014);hc=(-yc,1.195);cupO=rrect(hc[0]-.068,hc[0]+.068,hc[1]-.026,hc[1]+.026,.018)
        panel(g,'carbon',f,O2,[cupO],r=.004,seg=2,depth=.022,hr=.002,hd=.004,mir=True)
        ribbon(g,'chrome',f,cupO,rprof([(.0045,-.001),(.0042,.0030),(.0005,.0048),(-.0025,.0030),(-.0030,-.003)],.0012,40),closed=True,mir=True,ang=50)
        cu=f.sh(*hc);pan(g,'piano',lambda p:cu(p,-.003-.015*np.clip(1-(p[:,0]/.070)**4,0,1)*np.clip(1-(p[:,1]/.029)**4,0,1)),rrect(-.0665,.0665,-.0245,.0245,.017),to=(0,yc,1.2),r=0,noflange=True,gu=lin(-.055,.055,7),gv=lin(-.016,.016,5),mir=True)
        L=[cu.p(a,.004+.004*math.sin((a+.05)/.1*math.pi),h) for a,h in((-.056,-.004),(-.048,.004),(-.025,.0095),(.005,.0110),(.035,.0095),(.052,.0070))];tube(g,'chrome',L,1,sq=(.0085,.0042),mir=True)
        lk=f.sh(hc[0],1.135);[btn(g,lk.sh(a,0,0),.036,.020,.0045,n,'piano',.004,mir=True,ic=.95) for a,n in((-.040,'lockd'),(0,'seat'),(.040,'mir' if g=='doorFL' else 'heat'))]
        # 腰线金属条
        wt(1);tube(g,'chrome',[(.7480,y,1.0775) for y in lin(d['y0']+.004,d['y1']-.004,6)],1,sq=(.0056,.0050),mir=True)
        # 扶手前端：斜置金属拉手（皮质握段）
        a0=d['a0'];P=[(.752,a0-.030,1.066),(.722,a0-.034,1.064),(.703,a0-.030,1.050),(.695,a0-.022,1.020),(.691,a0-.014,.985),(.691,a0-.008,.945),(.697,a0-.004,.915),(.716,a0-.004,.898),(.752,a0-.006,.894)]
        tube(g,'leatherB',P[3:6],[.0125,.0135,.0125],14,mir=True);tube(g,'chrome',P[:4],[.0110,.0112,.0115,.0118],12,mir=True);tube(g,'chrome',P[5:],[.0118,.0115,.0112,.0110],12,mir=True)
        for z,dy in((1.066,-.030),(.894,-.006)): lathe(g,'chrome',fS(.7475 if z<1 else .7475,a0+dy,z),rprof([(.0185,-.003),(.0185,.006),(.0140,.010),(0,.010)],.002,40),24,mir=True)
        # 扶手上的开关组
        n=4 if g=='doorFL' else 1;yc=a0+.105 if n==4 else a0+.085;f=frame((.703,yc,1.0315),(1,0,0),(0,1,0));l=.072 if n==4 else .034;slab(g,'piano',f.at(-.004),rrect(-.024,.024,-l,l,.010),.0065,.0022,2,mir=True)
        for k in range(n): btn(g,f.sh(0,(k-(n-1)/2)*.0325,.0022),.030,.0255,.0055,'win%d'%(k+1),'chrome' if 0 else 'plastic',.004,mir=True,ic=.85)
        # 扬声器
        s=d['s'];speaker(g,fS(.7485,s,.951),d['R'],True)
        if g=='doorFL': speaker(g,fS(.7365+.0025,-.585,1.306) if 0 else fS(.7300,-.592,1.311),.020,True) if 0 else None
        # 储物格：底垫 + 袋口金属压条 + 固定螺钉
        y0,y1=d['b'];f=frame((0,0,.668),(1,0,0),(0,1,0));wt(.8);panel(g,'rubber',f,rrect(.674,.757,y0+.012,y1-.012,.02),r=0,noflange=True,mir=True);wt(1)
        tube(g,'chrome',[(.6745+.052*max(0,1-min((y-y0)/.045,(y1-y)/.045,1))**2,y,.8155) for y in np.r_[y0+.012,y0+.025,y0+.045,lin(y0+.09,y1-.09,4),y1-.045,y1-.025,y1-.012]],1,sq=(.0030,.0022),mir=True)
        for z,x in((.662,.6955),(.678,.6922),(.694,.6897),(.710,.6882)): slab(g,'rubber',frame((x-.0258,(y0+y1)/2,z),(0,-1,0),(-.16,0,1)),rrect(-(y1-y0)/2+.075,(y1-y0)/2-.075,-.0052,.0052,.005,45),.0034,.0014,1,mir=True)
        for y in(d['y0']+.030,d['y1']-.022 if g=='doorFL' else d['b0']-.02): screw(g,fS(.7555 if y<0 or 1 else .75,y,.838),.0055,True)
        # 门板下沿照地灯/警示片
        with_uv(fS(.7535,.215 if g=='doorFL' else .8,.62),.05,.02,UI.R['black'],lambda:None)
        slab(g,'lens' if 0 else 'chrome',fS(.7525,(y0+y1)/2,.6165),rrect(-.055,.055,-.006,.006,.004),.0022,.0010,1,mir=True)
# ───────────── 顶部件 ─────────────
def roof():
    wt(.9);zr=lambda x,y:float(ROOFIN(A([[x,y]]))[0,2])
    for s in(-1,1):
        f=frame((s*.372,-.320,1.8300),(1,0,0),(0,-1,-.16));slab(C_,'piano',f.sh(0,.004,.0005),rrect(-.075,.075,-.026,.026,.008),.0025,.0010,1);slab(C_,'chrome',f.sh(0,.030 if 0 else -.034,.0005),rrect(-.05,.05,-.003,.003,.002,45),.0022,.0008,1)
        tube(C_,'chrome',[(s*.545,-.378,1.853),(s*.20,-.378,1.853)],.0045,8);slab(C_,'plastic',frame((s*.205,-.380,1.868),(1,0,0),(0,-1,0)),rrect(-.014,.014,-.012,.012,.004),.018,.003,1)
    # 顶置控制台：阅读灯 + 按键
    f=frame((0,-.315,zr(0,-.315)),(1,0,0),(0,-1,-.02));slab(C_,'plastic',f.at(-.004),rrect(-.098,.098,-.075,.085,.022),.024,.008,3)
    for s in(-1,1): g=f.sh(s*.052,.030,.0205);with_uv(g,.056,.034,UI.R['lamp'],lambda:panel(C_,'screen',g,rrect(-.028,.028,-.017,.017,.006),r=0,noflange=True));ctube(C_,'chrome',g(rrect(-.0285,.0285,-.0175,.0175,.0065)),.0014,5)
    for k,n in enumerate(('lampL','sos','lampR')): btn(C_,f.sh((k-1)*.040,-.030,.020),.034,.024,.004,n,'piano',.004)
    # 内后视镜
    m=frame((0,-.462,1.742),R_,nz(A([0,.09,1])));m=frame((0,-.462,1.742),nz(A([-1,-.10,0])),nz(A([.0,.10,1])));O=rrect(-.128,.128,-.036,.036,.022,15);bar(C_,'piano',m,O,-.020,0,.008,3);panel(C_,'screen',m.at(.0006),offs(O,-.006),r=0,noflange=True)
    CUR['qf']=None;PARTS[-1]['qf']=lambda P:np.tile(A([UI.uv(UI.R['mirror'])[0]+.03,UI.uv(UI.R['mirror'])[1]+.02,0.]),(len(P),1))
    tube(C_,'piano',[(0,-.478,1.755),(0,-.492,1.790),(0,-.505,1.822)],.0085,10);slab(C_,'plastic',frame((0,-.490,1.835),R_,(0,.55,.84)),rrect(-.034,.034,-.045,.035,.014),.022,.007,2)
    # 车顶拉手
    for y in(-.02,.72,):
        x=.655;P=[(x+.004,y-.095,1.822),(x-.012,y-.094,1.814),(x-.026,y-.080,1.806),(x-.033,y-.045,1.801),(x-.034,y,1.800),(x-.033,y+.045,1.801),(x-.026,y+.080,1.806),(x-.012,y+.094,1.814),(x+.004,y+.095,1.822)];tube(C_,'leatherB',P[2:7],1,sq=(.0075,.0110),mir=True);[tube(C_,'chrome',q,1,sq=(.0082,.0118),mir=True) for q in(P[:3],P[6:])]
    # A 柱拉手
    Q=[]
    for z in(1.440,1.446,1.462,1.50,1.56,1.62,1.658,1.674,1.680):
        y=dline(z)+.012;Q.append(A([float(X(y,z))-.150,y+.012,z]))
    o=[0,.012,.026,.034,.036,.034,.026,.012,0];Q=[q+nz(A([-.75,.60,0]))*k for q,k in zip(Q,o)];tube(C_,'leatherB',Q[2:7],.0112,12,mir=True);[tube(C_,'chrome',q,[.0118,.0118,.0116],12,mir=True) for q in(Q[:3],Q[6:])]
    # 后顶阅读灯
    for y in(.62,1.62): f=frame((0,y,zr(0,y)),(1,0,0),(0,-1,0));slab(C_,'plastic',f.at(-.003),rrect(-.075,.075,-.035,.035,.012),.012,.004,2);g=f.at(.0094);with_uv(g,.10,.036,UI.R['lamp'],lambda:panel(C_,'screen',g,rrect(-.05,.05,-.018,.018,.008),r=0,noflange=True))
# ───────────── 货舱 ─────────────
def cargo():
    B='bay';wt(.85);z=.7345
    # 轮包外罩 + 侧围
    for s in(1,):
        q=fil([(.922,.42,.001),(2.052,.42,.001),(2.052,.930,.03),(1.93,.966,.06),(1.03,.966,.06),(.922,.868,.05)],.05,11);f=frame((.566,0,0),(0,-1,0),U_);g=np.stack([-q[:,0],q[:,1]],1)
        panel(B,'carpet',f,g,r=.030,seg=4,skirt=lambda P,Nq,T,p:[(P-np.where((p[:,1]<.425)[:,None],0*Nq,Nq*.150),T)],mir=False,maxl=.16);k=PARTS[-2:] if PARTS[-1]['m']=='carpet' and PARTS[-2]['m']=='carpet' else PARTS[-1:]
        for p in list(k):
            V=p['V']*[-1,1,1];F=[f_[::-1] for f_ in p['F']];N=[];i=0
            for f_ in p['F']: N+=[p['N'][i+len(f_)-1-j]*[-1,1,1] for j in range(len(f_))];i+=len(f_)
            emit(B,'carpet',V,F,N)
    D=deep(SIDE,.131);O=fil([(1.146,.94),(2.036,.94),(2.036,1.349),(1.146,1.349)],.012);NO=rrect(1.44,1.93,1.015,1.265,.035);mirr=dict(mir=False)
    def side(sx):
        M=(lambda p:D(p)*[sx,1,1]);wt(.85)
        pan(B,'plastic',M,O,[NO],to=(0,1.6,1.1),r=.008,seg=3,depth=.016,hr=.008,hd=.012,gu=[1.3,1.6,1.8],gv=[1.0,1.1,1.2,1.3])
        M2=lambda h:(lambda p:M(p)+A([sx*h,0,0]))
        fr=lambda y,zz,h=0:(frame(M(A([[y,zz]]))[0]+[-sx*h,0,0],(0,-1,0) if sx>0 else (0,1,0),U_))
        # 凹入储物位
        if sx>0:
            pan(B,'carpet',M2(.008),offs(NO,.003),to=(0,1.6,1.1),r=0,noflange=True)
            bulge=lambda p:M(p)+np.outer(.004+.026*np.sin(np.pi*np.clip((p[:,0]-1.44)/.49,0,1))**.6*np.clip((p[:,1]-1.02)/.19,0,1),[-sx,0,0]);wt(.6);net(B,bulge,1.448,1.922,1.026,1.215)
            top=[bulge(A([[y,1.215]]))[0] for y in lin(1.446,1.924,13)];tube(B,'belt',top,.0042,7);[lathe(B,'chrome',fr(y,1.215,0),rprof([(.010,-.002),(.010,.005),(.007,.008),(0,.008)],.0015,40),18) for y in(1.442,1.928)]
        else:
            pan(B,'plastic',M2(-.003),offs(NO,-.004),to=(0,1.6,1.1),r=.005,seg=2,depth=.010,gu=[1.6,1.8],gv=[1.1,1.2])
            f=fr(1.500,1.140,.003);ribbon(B,'chrome',f,rrect(-.020,.020,-.032,.032,.008),rprof([(.004,-.001),(.0035,.003),(-.0015,.003),(-.0025,-.001)],.001,40),closed=True,ang=50);panel(B,'piano',f.at(.0004),rrect(-.019,.019,-.031,.031,.007),r=0,noflange=True);slab(B,'chrome',f.sh(0,.006,.001),rrect(-.015,.015,-.012,.020,.005),.006,.002,2)
            for zz in(1.055,1.10,1.18,1.225): slab(B,'plastic',fr(1.735,zz,.003),rrect(-.150,.150,-.0055,.0055,.005,45),.0028,.0012,1)
        # 顶部固定环、挂钩、灯
        for y in(1.215,1.985):
            f=fr(y,1.300);slab(B,'chrome',f,rrect(-.019,.019,-.014,.014,.005),.0045,.0018,2);ctube(B,'chrome',[f.p(.0135*math.cos(a),-.016+.020*math.sin(a),.0085-.004*math.sin(a)) for a in lin(0,2*math.pi,21)[:-1]],.0030,7)
        f=fr(1.30,1.10);slab(B,'piano',f,rrect(-.030,.030,-.022,.022,.007),.003,.0012,2);lathe(B,'chrome',f.sh(-.013,0,.003),rprof([(.0095,0),(.0095,.0025),(.0070,.0025),(.0065,-.0015),(0,-.0015)],.0006,40),20);btn(B,f.sh(.014,0,.003),.018,.022,.0025,'usb','plastic',.003)
        pan(B,'headliner',M2(-.0),A([(1.150,1.346),(2.034,1.346),(2.034,1.356),(1.150,1.356)]),to=(0,1.6,1.1),r=0,noflange=True)
    side(1);side(-1)
    # 地毯底板 + 金属防滑条 + 工具盖
    lid=rrect(-.150,.150,1.700,1.965,.018);wt(1);panel(B,'carpet',FLAT(z),rrect(-.5645,.5645,1.205,2.040,.004),[offs(lid,.003)],r=.003,seg=1,depth=.012,hr=.002,hd=.010,maxl=.3)
    panel(B,'carpet',FLAT(z+.0012),lid,r=.004,seg=2,depth=.012);ribbon(B,'chrome',FLAT(z+.0010),offs(lid,.0005),[(.0050,-.001),(.0040,.0020),(-.0030,.0020),(-.0045,0)],closed=True,ang=30)
    f=frame((0,1.755,z+.001),(1,0,0),(0,1,0));slab(B,'chrome',f,rrect(-.036,.036,-.021,.021,.010),.0030,.0012,2);panel(B,'piano',f.at(.0033),rrect(-.027,.027,-.014,.014,.008),r=0,noflange=True);ctube(B,'chrome',[f.p(.021*math.cos(a),.0105*math.sin(a),.0062) for a in lin(0,2*math.pi,25)[:-1]],.0026,7)
    for x in(-.445,-.235,.235,.445):
        g=frame((x,0,z-.0005),(1,0,0),(0,1,0));slab(B,'chrome',g,rrect(-.0145,.0145,1.330,2.025,.005),.0050,.0018,1)
        for u in(-.0055,.0055): slab(B,'rubber',g.sh(u,0,.0046),rrect(-.0030,.0030,1.350,2.005,.0025,45),.0022,.0009,1)
        for y in(1.342,2.013): screw(B,g.sh(0,y,.0050),.0042)
    # 地板固定环
    for x in(-.520,.520):
        for y in(1.300,1.985):
            g=frame((x,y,z),(1,0,0),(0,1,0));slab(B,'chrome',g,rrect(-.021,.021,-.028,.028,.006),.0045,.0018,2);ctube(B,'chrome',[g.p(.0155*math.cos(a),.006+.0185*math.sin(a),.0085+.007*math.sin(a)) for a in lin(0,2*math.pi,21)[:-1]],.0034,7);[screw(B,g.sh(0,v,.0044),.0036) for v in(-.021,)]
    wt(.6);pan(B,'plastic',FLAT(.7365),rrect(.545,.738,2.046,2.098,.004),to=(.6,2,3),r=0,noflange=True);pan(B,'plastic',FLAT(.7365),rrect(-.738,-.545,2.046,2.098,.004),to=(-.6,2,3),r=0,noflange=True)
    [pan(B,'carpet',FLAT(.7330),rrect(min(s_*.53,s_*.70),max(s_*.53,s_*.70),1.90,2.06,.004),to=(s_*.6,2,3),r=0,noflange=True) for s_ in(1,-1)]
    # 尾门槛护板
    wt(.9);g=frame((0,2.075,.7300),(1,0,0),(0,1,0));slab(B,'chrome',g,rrect(-.612,.612,-.032,.030,.006),.0065,.0025,2)
    for k in range(4): slab(B,'rubber',g.at(.0062),rrect(-.560,.560,-.021+k*.0115,-.0155+k*.0115,.0025,45),.0020,.0009,1)
    # 后排靠背背面（6:4 分体）：绒面 + 锁扣拉带 + 儿童座椅锚点
    s2,c2=math.sin(RA),math.cos(RA);b=frame((0,RO[0]+.0985*c2,RO[1]-.0985*s2),R_,(0,s2,c2));wt(.9)
    for x0,x1 in((-.570,.186),(.194,.570)):
        slab(B,'carpet',b,rrect(x0,x1,-.16,.572,.030),.0110,.008,3,maxl=.25)
        for u in((x0+.055,x1-.055) if x1-x0>.5 else((x0+x1)/2,)):
            g=b.sh(u,.500,.0105);slab(B,'plastic',g,rrect(-.026,.026,-.020,.020,.007),.004,.0015,2);strap(B,[g.p(0,.004,.004),g.p(0,.012,.012),g.p(0,.004,.018),g.p(0,-.030,.016),g.p(0,-.070,.012),g.p(0,-.085,.010)],b.u*.022)
        for u in((x0+.19,x1-.19) if x1-x0>.5 else((x0+x1)/2,)):
            g=b.sh(u,.215,.0105);slab(B,'plastic',g,rrect(-.028,.028,-.019,.019,.008),.0045,.0018,2);tube(B,'chrome',[g.p(-.016,-.004,.003),g.p(-.016,-.004,.012),g.p(-.010,-.004,.016),g.p(.010,-.004,.016),g.p(.016,-.004,.012),g.p(.016,-.004,.003)],.0030,8)
    slab(B,'plastic',b.sh(0,0,0),rrect(-.572,.572,.02,.06,.004),.0135,.003,1,maxl=.6);ribbon(B,'chrome',b.at(.0135),[(-.56,.040),(.56,.040)],[(.0030,0),(.0020,.0018),(-.0020,.0018),(-.0030,0)],maxl=2)
    wt(.5);panel(B,'plastic',FLAT(.728),[(-.575,1.150),(.575,1.150),(.575,1.215),(-.575,1.215)],r=0,noflange=True)
    # 靠背与侧窗之间的后部填充
    for s in(-1,1): pan(B,'plastic',frame((s*.655,1.262,0),(1,0,0),U_),rrect(-.092,.092,.93,1.349,.02),to=(s*.655,2,1.1),r=.012,seg=2,depth=.06)
    wt(1)
# ───────────── 尾门 ─────────────
def tailgate():
    g='trunk';wt(.85);D=deep(REAR,.100);O=rrect(-.5985,.5985,.748,1.343,.030);to=(0,0,1.1)
    pan(g,'plastic',D,O,to=to,r=.012,seg=3,depth=.031,gu=lin(-.45,.45,5),gv=[.9,1.05,1.2,1.3])
    a=above(offs(TG,-.0255),1.346);pan(g,'plastic',deep(REAR,.0835),np.concatenate([a,[(a[-1,0],1.335),(a[0,0],1.335)]]),[offs(WT,-.0245)],to=(0,0,1.6),r=.004,seg=1,depth=.010,hr=.003,hd=.020)
    # REAR 的 u 与世界 x 反向；局部面朝车内(-Y)
    f=lambda x,z,h=0:frame(D(A([[-x,z]]))[0]+[0,-h,0],(1,0,0),(0,.028,1));wt(1)
    F=lambda x0,z0:f(x0,z0)
    # 上部皮质包覆板 + 拉手
    b=f(0,1.215);O=rrect(-.545,.545,-.078,.078,.024);skin=lambda h:(lambda p:D(np.stack([-p[:,0],p[:,1]+1.215],1))+np.outer(h+.008*np.maximum(0,1-(p[:,0]/.62)**2-(p[:,1]/.15)**2),[0,-1,0]));panel(g,'leatherB',skin(.013),O,r=.009,seg=3,depth=.016,gu=lin(-.45,.45,7),gv=[-.04,0,.04]);ctube(g,'chrome',skin(-.001)(split(offs(O,.0035),[],[],.12)),.0026,6)
    h=f(.080,1.215,.0165);L=[h.p(x,-.004,z) for x,z in((-.085,-.003),(-.083,.014),(-.070,.026),(-.035,.031),(0,.032),(.035,.031),(.070,.026),(.083,.014),(.085,-.003))];tube(g,'leatherB',L[2:7],.0098,12);[tube(g,'chrome',q,.0092,10) for q in(L[:3],L[6:])];[lathe(g,'chrome',h.sh(x,-.004,-.003),rprof([(.017,-.001),(.017,.004),(.012,.007),(0,.007)],.0015,40),24) for x in(-.085,.085)]
    k=f(.440,1.215,.0165);slab(g,'piano',k,rrect(-.052,.052,-.030,.030,.010),.0035,.0014,2);btn(g,k.sh(-.022,0,.003),.036,.036,.004,'lockd','plastic',.006);q=k.sh(.026,0,.0040);with_uv(q,.034,.036,UI.R['lamp'],lambda:panel(g,'screen',q,rrect(-.017,.017,-.018,.018,.005),r=0,noflange=True))
    # 左侧（-X）网兜
    n0,n1,z0,z1=-.560,.030,.790,1.060;b=f(0,0);Fb=D
    P=lambda p:Fb(np.stack([-p[:,0],p[:,1]],1))+np.outer(.003+.034*np.sin(np.pi*np.clip((p[:,0]-n0)/(n1-n0),0,1))**.55*np.clip((p[:,1]-z0)/(z1-z0),0,1)**.7,[0,-1,0])
    pan(g,'carpet',lambda p:Fb(np.stack([-p[:,0],p[:,1]],1))+[0,-.0015,0],rrect(n0-.006,n1+.006,z0-.006,z1+.040,.02),to=to,r=0,noflange=True);wt(.6);net(g,P,n0,n1,z0,z1,.046,.0038);wt(1)
    tube(g,'belt',P(np.stack([lin(n0,n1,17),np.full(17,z1)],1)),.0050,8)
    ribbon(g,'chrome',lambda p:Fb(np.stack([-p[:,0],p[:,1]],1)),rrect(n0-.008,n1+.008,z0-.008,z1+.042,.022),[(-.004,0),(-.003,.0035),(.003,.0035),(.004,0)],closed=True,hdir=(0,-1,0),ang=30) if 1 else None
    for x in(n0,n1): lathe(g,'chrome',f(x,z1,.0),rprof([(.0115,-.002),(.0115,.006),(.008,.009),(0,.009)],.0015,40),20)
    # 右侧急救包：软包 + 拉链 + 扣带
    c=f(.392,.930,.0);O=rrect(-.155,.155,-.105,.105,.030);panel(g,'suede',dome(c.at(.060),.21,.15,.012),O,r=.024,seg=4,depth=.060,gu=lin(-.10,.10,5),gv=[-.05,0,.05]);
    zp=c(split(offs(O,.0012),[],[],.10),.022);ctube(g,'chrome',zp,.0022,6);ribbon(g,'belt',lambda p:c(p,0),offs(O,-.0004),[(0,.014),(.0012,.017),(.0012,.027),(0,.030)],closed=True,hdir=c.w,ang=60)
    for x in(-.085,.085):
        S=[c.p(x,.122,.001),c.p(x,.118,.012),c.p(x,.112,.045),c.p(x,.098,.0625),c.p(x,.055,.0735),c.p(x,0,.0750),c.p(x,-.055,.0735),c.p(x,-.098,.0625),c.p(x,-.112,.045),c.p(x,-.118,.012),c.p(x,-.122,.001)];strap(g,S,c.u*.030)
        bk=c.sh(x,-.012,.0755);bar(g,'piano',bk,rrect(-.021,.021,-.026,.026,.006),-.002,.0075,.002,2);slab(g,'plastic',bk.at(.0070),rrect(-.012,.012,-.016,.004,.004,45),.0020,.0008,1)
        for v in(.128,-.128): slab(g,'chrome',c.sh(x,v,0),rrect(-.019,.019,-.008,.008,.003),.0030,.0012,1)
    # 急救包标牌：圆角方框 + 加号（非红十字标识）
    t=c.sh(0,.004,.0722);slab(g,'chrome',t,rrect(-.026,.026,-.026,.026,.008),.0020,.0008,1);decal(g,t.at(.0023),'temp+',.040)
    for x,z in((-.575,1.110),(.575,1.110),(-.575,.775),(.575,.775)): screw(g,f(x,z,0),.0055)
# ───────────── 装配 ─────────────
def simplify(err=.00050,wn=.0013):
    import subprocess,tempfile
    d=tempfile.mkdtemp();M=[];buf=[];KP=[]
    for p in PARTS:
        k=0;I=[]
        for f in p['F']:
            n=len(f);I+=[x for i in range(1,n-1) for x in(k,k+i,k+i+1)];k+=n
        vi=np.concatenate([np.asarray(f,int) for f in p['F']]);P=p['V'][vi].astype(np.float32);N=np.asarray(p['N'],np.float32);keys=np.round(np.c_[P*2e5,N*200]).astype(np.int64);_,first,inv=np.unique(keys,axis=0,return_index=True,return_inverse=True);inv=inv.reshape(-1)
        P,N,I=P[first],N[first],inv[np.array(I,int)].astype(np.uint32);t=I.reshape(-1,3);I=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])].ravel()
        M.append([len(P),len(I),0 if p.get('qf') else err*p.get('es',1.),wn]);buf+=[P.tobytes(),N.tobytes(),I.tobytes()];KP.append((P,N))
    json.dump(M,open(d+'/parts.json','w'));open(d+'/parts.bin','wb').write(b''.join(buf));nm=os.environ.get('MESHOPT_DIR',os.path.join(os.environ.get('SP',''),'node'))
    print('LOG',subprocess.run([os.environ.get('NODE','/usr/local/bin/node'),os.path.join(os.path.dirname(os.path.abspath(__file__)),'hard_lo.mjs'),d,nm],capture_output=True,text=True,check=True).stdout.strip())
    L=json.load(open(d+'/lo.json'));B=np.fromfile(d+'/lo.bin',np.uint32);o=0
    for p,(P,N),n in zip(PARTS,KP,L): t=B[o:o+n].reshape(-1,3).astype(int);o+=n;u,iv=np.unique(t,return_inverse=True);iv=iv.reshape(-1,3);p['V']=P[u].astype(float);p['F']=iv.tolist();p['N']=N[t.ravel()]
def rdq(q): return {k:np.fromfile(q+'.'+k,t).reshape(*sh) for k,t,sh in(('V','f4',(-1,3)),('N','f4',(-1,3)),('T','i4',(-1,3)),('M','i1',(-1,)),('Q','f4',(-1,3)),('E','f4',(-1,2)),('U','f4',(-1,2)))}
class scipy_free_:   # 膝部软包截面上按 z 取 y（与 uph_suv 的控制点一致）
    from importlib import util
def low_y(z):
    P=A([(-.473,1.022),(-.467,.985),(-.470,.940),(-.488,.903)]);Pz=P[::-1,1];return float(np.interp(z,lin(.903,1.022,40),_cub(P[::-1],lin(.903,1.022,40))))
def _cub(P,z):   # 四点拉格朗日
    o=np.zeros_like(z)
    for i in range(4):
        t=np.ones_like(z)
        for j in range(4):
            if j!=i: t=t*(z-P[j,1])/(P[i,1]-P[j,1])
        o+=P[i,0]*t
    return o
import types;m_=types.ModuleType('scipy_free');m_.low_y=low_y;sys.modules['scipy_free']=m_
UW=dict(dtop=.8,csd=.8,vis=.55,rsb=.8,mhd=1.,Rlw=.8,Flw=.9)
def build():
    for fn in(shell,floor,seats,wheel,dash,console,doors,roof,cargo,tailgate): n0=len(PARTS);wt(1);fn();log(fn.__name__,sum(len(f)-2 for p in PARTS[n0:] for f in p['F']))
    J=json.load(open(UPH+'/uph.json'));wt(1)
    for c,r,m,g in J['curves']: tube(g,m,c,r,5,caps=False)
    simplify()
    if '--stat' in sys.argv:
        c=defaultdict(int)
        for p in PARTS: c[p['src']+' '+p['m']]+=sum(len(f)-2 for f in p['F'])
        for k,v in sorted(c.items(),key=lambda x:-x[1])[:70]: print('LOG',v,k)
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    mats=[bpy.data.materials.new(n) for n in MATN];G={}
    for i,(n,g) in enumerate(J['parts']):
        d=rdq((UPH if n not in J.get('raw',[]) else J['rawdir'])+'/'+n);w=next((v for k,v in UW.items() if n.startswith(k)),1.);G.setdefault(g,[]).append(dict(V=d['V'],F=d['T'],mi=d['M'],N=d['N'][d['T'].ravel()],Q=d['Q'],E=np.c_[d['E'],np.zeros(len(d['V']))],U=d['U'][d['T'].ravel()],uph=i+1,w=w))
    for p in PARTS:
        n=len(p['V']);Q=p['qf'](p['V']) if p['qf'] and p['m'] in('screen','gauge','decal') else np.zeros((n,3))
        G.setdefault(p['g'],[]).append(dict(V=p['V'],F=p['F'],mi=MATN.index(p['m']),N=p['N'],Q=Q,E=np.full((n,3),.2),U=None,uph=0,w=p['w']))
    res=[];wts={}
    for g in('cabin','doorFL','doorRL','bay','trunk'):
        V=[];F=[];N=[];Q=[];E=[];MI=[];UPi=[];UVs=[];W=[];b=0
        for p in G[g]:
            f=[[int(i)+b for i in x] for x in p['F']]
            # 非三角面拆成扇形，避免自定义法线与四边翘面在导出时不一致
            k=0;t=[];nn=[];uu=[]
            for x in f:
                L=len(x)
                for i in range(1,L-1): t.append((x[0],x[i],x[i+1]));nn+=[p['N'][k],p['N'][k+i],p['N'][k+i+1]];uu+=[p['U'][k],p['U'][k+i],p['U'][k+i+1]] if p['U'] is not None else [(0,0)]*3
                k+=L
            m=p['mi'];MI+=list(m) if hasattr(m,'__len__') else [m]*len(t);F+=t;N+=nn;UVs+=uu;UPi+=[p['uph']]*len(t);W.append(np.full(len(p['V']),p['w']));V.append(p['V']);Q.append(p['Q']);E.append(p['E']);b+=len(p['V'])
        V=np.concatenate(V).astype(np.float32);me=bpy.data.meshes.new('int__'+g);me.from_pydata(V.tolist(),[],F)
        for m in mats: me.materials.append(m)
        me.polygons.foreach_set('material_index',np.array(MI,np.int32));me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
        me.uv_layers.new(name='uv1').data.foreach_set('uv',np.array(UVs,np.float32).ravel())
        for n,a in(('quilt',np.concatenate(Q)),('seam',np.concatenate(E))): me.attributes.new(n,'FLOAT_VECTOR','POINT').data.foreach_set('vector',a.astype(np.float32).ravel())
        me.attributes.new('uph','FLOAT','FACE').data.foreach_set('value',np.array(UPi,np.float32));me.update();N=np.array(N);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9);me.normals_split_custom_set(N.tolist())
        o=bpy.data.objects.new('int__'+g,me);bpy.context.scene.collection.objects.link(o);res.append(o);wts[o.name]=np.concatenate(W);log(o.name,len(F))
    log('TOTAL',sum(len(o.data.polygons) for o in res));return res,wts
def cull(res,wts,njit=7):
    """从镜头路径附近的机位都看不到的三角形删掉（活动件按开启姿态与自身遮挡判断）"""
    from mathutils.bvhtree import BVHTree
    from mathutils import Matrix
    from int_suv_stations import ST
    H=json.load(open(os.path.join(os.path.dirname(OUT) if os.path.exists(os.path.dirname(OUT)+'/meta.json') else os.path.dirname(os.path.dirname(OUT)),'meta.json')))['hinge'];rng=np.random.default_rng(1);D={o.name:([v.co.copy() for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons]) for o in res}
    def tree(ns):
        V=[];F=[]
        for n in ns: b=len(V);V+=D[n][0];F+=[tuple(b+i for i in f) for f in D[n][1]]
        return BVHTree.FromPolygons(V,F)
    fixed=tree([o.name for o in res if o.name not in('int__doorFL','int__trunk')]);C=[]
    for s in ST:
        for p in [v['pos'] for v in s['via']]+[s['pos']]:
            C.append(Vector(p))
            for _ in range(njit): C.append(Vector(p)+Vector(rng.normal(0,.13,3).tolist()))
    C=[c for i,c in enumerate(C) if c.z<1.82 and fixed.find_nearest(c)[3]>.085 and(abs(c.x)<.66 or c.x>.95 or c.y>2.2 or -.5<c.y<.2)]
    for o in res:
        g=o.name[5:];mov=g in H and g!='doorRL'
        if mov: h=H[g];M=Matrix.Translation(h['o'])@Matrix.Rotation(-math.radians(h['deg']),4,Vector(h['axis']))@Matrix.Translation(-Vector(h['o']));cs=C+[M@c for c in C];T=tree([o.name])
        else: cs=C;T=fixed
        V,F=D[o.name];kill=[];last=0
        for i,f in enumerate(F):
            a,b,c=[V[k] for k in f];n=(b-a).cross(c-a)
            if n.length<1e-12: kill.append(i);continue
            big=n.length;n=n.normalized();ce=(a+b+c)/3;S=[ce,ce*.15+a*.85,ce*.15+b*.85,ce*.15+c*.85]
            if big>.0002: S+=[(a+b)/2*.94+c*.06,(b+c)/2*.94+a*.06,(a+c)/2*.94+b*.06,a*.96+b*.02+c*.02,b*.96+a*.02+c*.02,c*.96+a*.02+b*.02]
            ok=False
            for k in range(len(cs)):
                k=(k+last)%len(cs);q=cs[k]
                if n.dot(q-ce)<=0: continue
                for s_ in S:
                    d=q-s_;L=d.length;d/=L
                    if T.ray_cast(s_+n*2e-4+d*2e-4,d,L)[0] is None: ok=True;break
                if ok: last=k;break
            if not ok: kill.append(i)
        bm=bmesh.new();bm.from_mesh(o.data);bm.faces.ensure_lookup_table();n0=len(bm.faces);bm.free()
        # 删面但保住自定义法线：直接重建
        keep=np.ones(n0,bool);keep[kill]=False;wts[o.name]=rebuild(o,keep,wts[o.name]);log('cull',o.name,n0,'->',len(o.data.polygons))
    log('TOTAL',sum(len(o.data.polygons) for o in res),'cams',len(C))
def rebuild(o,keep,w):
    me=o.data;nl=len(me.loops);nv=len(me.vertices);np_=len(me.polygons);g=lambda c,a,n,t=np.float32:(lambda x:(c.foreach_get(a,x),x)[1])(np.zeros(n,t))
    vi=g(me.loops,'vertex_index',nl,np.int32).reshape(-1,3)[keep];N=g(me.corner_normals,'vector',nl*3).reshape(-1,3,3)[keep];U=g(me.uv_layers['uv1'].data,'uv',nl*2).reshape(-1,3,2)[keep];mi=g(me.polygons,'material_index',np_,np.int32)[keep];up=g(me.attributes['uph'].data,'value',np_)[keep];co=g(me.vertices,'co',nv*3).reshape(-1,3);Q=g(me.attributes['quilt'].data,'vector',nv*3).reshape(-1,3);E=g(me.attributes['seam'].data,'vector',nv*3).reshape(-1,3)
    u,iv=np.unique(vi,return_inverse=True);iv=iv.reshape(-1,3);m2=bpy.data.meshes.new(me.name+'_');m2.from_pydata(co[u].tolist(),[],iv.tolist())
    for m in me.materials: m2.materials.append(m)
    m2.polygons.foreach_set('material_index',mi);m2.polygons.foreach_set('use_smooth',np.ones(len(mi),bool));m2.uv_layers.new(name='uv1').data.foreach_set('uv',U.ravel())
    for n,a in(('quilt',Q[u]),('seam',E[u])): m2.attributes.new(n,'FLOAT_VECTOR','POINT').data.foreach_set('vector',a.ravel())
    m2.attributes.new('uph','FLOAT','FACE').data.foreach_set('value',up);m2.update();m2.normals_split_custom_set(N.reshape(-1,3).tolist());n=me.name;o.data=m2;bpy.data.meshes.remove(me);m2.name=n;return w[u]
def unwrap(L,wts,name='uv1',ang=66,margin=.0016):
    """同 assemble.py：软包按整块占位矩形打包，硬质件自动展开；wts 通过临时缩放网格控制各件密度"""
    co={}
    for o in L: c=np.zeros(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',c);co[o.name]=c.copy();o.data.vertices.foreach_set('co',(c.reshape(-1,3)*wts[o.name][:,None]).ravel());o.data.update()
    parts=[];qv=[];qu=[]
    for oi,o in enumerate(L):
        me=o.data;n=len(me.polygons);k=np.zeros(n,np.float32);me.attributes['uph'].data.foreach_get('value',k);ls=np.zeros(n,np.int32);me.polygons.foreach_get('loop_start',ls);ar=np.zeros(n,np.float32);me.polygons.foreach_get('area',ar);u=np.zeros(len(me.loops)*2,np.float32);me.uv_layers[name].data.foreach_get('uv',u);u=u.reshape(-1,2)
        for i in np.unique(k[k>.5]):
            t=np.where(k==i)[0];lp=(ls[t][:,None]+np.arange(3)).ravel();lo,hi=u[lp].min(0),u[lp].max(0);w,h=hi-lo;z=(ar[t].sum()/(w*h))**.5;parts.append((oi,lp,lo,hi,u[lp].copy()));qu+=[(lo[0],lo[1]),(hi[0],lo[1]),(hi[0],hi[1]),(lo[0],hi[1])];qv+=[(0,0,0),(w*z,0,0),(w*z,h*z,0),(0,h*z,0)]
    me=bpy.data.meshes.new('px');me.from_pydata([tuple(map(float,v)) for v in qv],[],[tuple(range(i*4,i*4+4)) for i in range(len(parts))]);me.uv_layers.new(name=name).data.foreach_set('uv',np.array(qu,np.float32).ravel());px=bpy.data.objects.new('px',me);bpy.context.scene.collection.objects.link(px)
    S=L+[px];bpy.ops.object.select_all(action='DESELECT')
    for o in S: o.select_set(True);o.data.uv_layers.active=o.data.uv_layers[name]
    bpy.context.view_layer.objects.active=L[0];bpy.ops.object.mode_set(mode='EDIT');bpy.context.tool_settings.mesh_select_mode=(False,False,True);bpy.ops.mesh.select_all(action='DESELECT');bpy.ops.object.mode_set(mode='OBJECT')
    def pick(q):
        for o in S:
            k=np.ones(len(o.data.polygons),bool)
            if o is px: k[:]=q
            else: u=np.zeros(len(k),np.float32);o.data.attributes['uph'].data.foreach_get('value',u);k=u<.5
            o.data.polygons.foreach_set('select',k);o.data.update()
    pick(False);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(ang),island_margin=0,area_weight=.6,correct_aspect=False,scale_to_bounds=False);bpy.ops.object.mode_set(mode='OBJECT');pick(True);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT');from int_suv_pack import islands,rasterpack
    # 统一到“米×权重”的尺度：硬质件逐岛按面积归一，软包按整块
    ISL=[]
    for oi,o in enumerate(L):
        me=o.data;n=len(me.polygons);f=np.zeros(n*3,np.int32);me.loops.foreach_get('vertex_index',f);f=f.reshape(-1,3);d=me.uv_layers[name].data;u=np.zeros(n*6,np.float32);d.foreach_get('uv',u);u=u.reshape(-1,3,2).astype(float);k=np.zeros(n,np.float32);me.attributes['uph'].data.foreach_get('value',k);ar=np.zeros(n,np.float32);me.polygons.foreach_get('area',ar)
        for i,(oj,lp,lo,hi,u0) in enumerate(parts):
            if oj==oi: u.reshape(-1,2)[lp]=u0
        hard=np.where(k<.5)[0];G=[hard[g] for g in islands(f[hard],u[hard],np.zeros(len(hard)))]+[np.where(k==i)[0] for i in np.unique(k[k>.5])]
        for g in G:
            e=u[g][:,1:]-u[g][:,:1];s2=np.abs(e[:,0,0]*e[:,1,1]-e[:,0,1]*e[:,1,0]).sum()/2;z=(ar[g].sum()/max(s2,1e-12))**.5
            u[g]*=min(z,1e3);ISL.append((o.name,[[x*3,x*3+1,x*3+2] for x in g]))
        d.foreach_set('uv',u.astype(np.float32).ravel())
    log('islands',len(ISL));rasterpack(L,ISL)
    bpy.data.objects.remove(px);a=b=0
    for o in L:
        o.data.vertices.foreach_set('co',co[o.name]);o.data.update();u=np.zeros(len(o.data.loops)*2,np.float32);o.data.uv_layers[name].data.foreach_get('uv',u);u=u.reshape(-1,3,2);e=u[:,1:]-u[:,:1];a+=np.abs(e[:,0,0]*e[:,1,1]-e[:,0,1]*e[:,1,0]).sum()/2;b+=sum(p.area for p in o.data.polygons)
    log('uv fill',round(float(a),3),'area',round(b,1))
if __name__=='__main__':
    res,w=build()
    if '--nocull' not in sys.argv: cull(res,w)
    if '--nouv' not in sys.argv: unwrap(res,w)
    bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True);log('saved')
