"""三套高精度车轮一键重建：系统 python3 直接运行（需 pillow/numpy/scipy），网格与烘焙部分自动调用 Blender。
  python3 build_wheels.py [sedan suv sport] [--preview] [--no-bake] [--tex-only]
输出 $WHEELS_OUT/<套>/：wheel.blend  wheel_ao / wheel_id / tyre_h / tread_h (.png+.jpg)  meta.json  preview/

坐标（Blender，米）：原点=轮心，轴=X，外侧 +X，上=+Z。角度 th=atan2(y,z)：正上方为 0，从外侧看顺时针增加。
  胎侧：u=th/2pi（取小数），v=(r-r_bead)/(r_shoulder-r_bead)，r<r_shoulder 时用 tyre_h；
  胎面：u=fract(th/2pi*tread_repeat)，v=x/tread_width+0.5，r>=r_shoulder 时用 tread_h。"""
import sys,os,math,json,subprocess
import numpy as np
OUT=os.environ.get('WHEELS_OUT','/private/tmp/claude-501/-Volumes-ORICO----------/86b5241f-810b-41ea-9e89-9944ac3cc626/scratchpad/v2/wheels')
BLENDER=os.environ.get('BLENDER','/Applications/Blender.app/Contents/MacOS/Blender')
TAU=2*math.pi
SPEC=dict(
 sedan=dict(R=.372,W=.265,size='265/40 R21',load='105Y XL',brand='HALVREN',model='SERAVEL GT',tw='320',lb='925 kg (2039 LBS)',psi='340 kPa (50 PSI)',plies='TREAD 2 RAYON + 2 STEEL + 1 NYLON   SIDEWALL 2 RAYON',
  bead=[(.2800,.1090),(.2850,.1165),(.2888,.1238),(.2918,.1262),(.2952,.1262),(.2985,.1248),(.3085,.1300),(.3245,.1326),(.3400,.1297)],Q=(.3520,.1236),S2=(.3622,.1152),S1=(.3682,.1062),Px=.092,crown=.217,rb=.2860,
  grooves=[(-.064,.0100),(-.0215,.0125),(.0215,.0125),(.0610,.0080)],gd=.0074,tile=[.94,1.05,.98,1.03],rep=20,slot=(.0042,.0048)),
 suv=dict(R=.400,W=.285,size='285/50 R20',load='116T XL',brand='HALVREN',model='KARSTLINE A/T',tw='560',lb='1250 kg (2756 LBS)',psi='340 kPa (50 PSI)',plies='TREAD 2 POLYESTER + 2 STEEL + 1 NYLON   SIDEWALL 2 POLYESTER',
  bead=[(.2680,.1110),(.2725,.1190),(.2760,.1255),(.2795,.1278),(.2845,.1280),(.2890,.1284),(.3030,.1363),(.3230,.1420),(.3460,.1408)],Q=(.3640,.1340),S2=(.3800,.1255),S1=(.3935,.1140),S3=((.3668,.1326),.0026),Px=.080,crown=.260,rb=.2735,
  grooves=[(-.0480,.0115),(.0,.0110),(.0480,.0115)],gd=.0105,K=1,tile=[.92,1.08,1.0],rep=20,slot=(.0100,.0085)),
 sport=dict(R=.345,W=.270,size='265/30 ZR21',load='(96Y) XL',brand='HALVREN',model='VOLTARUN RS',tw='100',lb='710 kg (1565 LBS)',psi='340 kPa (50 PSI)',plies='TREAD 2 RAYON + 2 STEEL + 2 ARAMID   SIDEWALL 2 RAYON',
  bead=[(.2795,.1120),(.2845,.1190),(.2880,.1275),(.2908,.1302),(.2940,.1300),(.2970,.1290),(.3065,.1336),(.3190,.1347)],Q=(.3310,.1296),S2=(.3378,.1225),S1=(.3424,.1130),Px=.100,crown=.110,rb=.2855,
  grooves=[(-.0600,.0105),(-.0160,.0130),(.0280,.0090)],gd=.0058,M=3,K=2,tile=[1.0],rep=28,slot=(.0040,.0030)),
)
def pitches(S):
    t=np.array(S['tile'],float);t/=t.sum();return np.concatenate([[0],np.cumsum(t)[:-1]]),t   # 每个花纹节在一个贴图单元内的起点与宽度
# ============================================================ 贴图（系统 python）
def textures(name):
    from PIL import Image,ImageDraw,ImageFont
    from scipy.ndimage import gaussian_filter,distance_transform_edt as edt
    S=SPEC[name];d=f'{OUT}/{name}';os.makedirs(d,exist_ok=True)
    rng=np.random.default_rng({'sedan':3,'suv':5,'sport':7}[name])
    # ---------- 胎侧：8192x1024 画，缩到 4096x512；单位 mm
    W,H=8192,1024;rb,rs=S['rb'],S['Q'][0];sv=H/(rs-rb)
    FB='/System/Library/Fonts/Supplemental/Arial Black.ttf';FN='/System/Library/Fonts/Supplemental/Arial Bold.ttf';FC='/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf'
    h=np.zeros((H,W),np.float32);vv=((H-.5-np.arange(H))/H)[:,None];rr=rb+vv*(rs-rb);th=((np.arange(W)+.5)/W)[None,:]
    def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
    def V(v): return int(round((1-v)*H))
    def text(s,u,v,hgt,font=FN,track=0,wide=1.0,shear=0):
        """返回 (蒙版,行偏移,列偏移)；hgt=大写字高(米)，按所在半径换算横向像素，避免字被拉宽"""
        K=512;f=ImageFont.truetype(font,K);cap=f.getbbox('H');ch=cap[3]-cap[1];xs=0;L=[]
        for c in s: L.append((c,xs));xs+=f.getlength(c)+track*ch
        im=Image.new('L',(int(xs-track*ch)+40,int(K*1.5)),0);dr=ImageDraw.Draw(im)
        for c,x in L: dr.text((x+20,40),c,fill=255,font=f)
        if shear:
            ex=int(abs(shear)*im.height)+4;q=Image.new('L',(im.width+ex,im.height),0);q.paste(im,(0,0));im=q.transform(q.size,Image.AFFINE,(1,shear,-shear*im.height,0,1,0),Image.BICUBIC)
        r=rb+v*(rs-rb);su=W/(TAU*r);k=hgt/ch;w2=max(1,int(im.width*k*su*wide));h2=max(1,int(im.height*k*sv))
        im=im.resize((w2,h2),Image.LANCZOS);a=np.asarray(im,np.float32)/255
        cy=(40+cap[1]+ch/2)*k*sv;y0=int(round((1-v)*H-cy));x0=int(round(u*W-w2/2));return a,y0,x0,w2/W
    def put(layer,t):
        a,y0,x0,_=t;ya,yb=max(0,y0),min(H,y0+a.shape[0]);cols=(np.arange(a.shape[1])+x0)%W
        layer[ya:yb,cols]=np.maximum(layer[ya:yb,cols],a[ya-y0:yb-y0])
    big=np.zeros((H,W),np.float32);small=np.zeros((H,W),np.float32)
    T={'sedan':dict(v=.56,b=.0165,m=.0115,s=.0105),'suv':dict(v=.60,b=.0270,m=.0185,s=.0130),'sport':dict(v=.56,b=.0145,m=.0105,s=.0095)}[name]
    BF=FB
    for k in (0,.5):
        sh={'sedan':0,'suv':.14,'sport':.22}[name]
        put(big,text(S['brand'],k,T['v'],T['b'],BF,.10,1.10,sh))
        put(big,text(S['model'],k+(.25 if name!='suv' else .262),T['v'],T['m'],FN if name!='suv' else BF,.10,1.08,sh))
        put(big,text(f"{S['size']} {S['load']}",k+(.128 if name!='suv' else .122),T['v'],T['s'],FN,.10,1.0))
    e=.0034 if name!='sport' else .0030;lo={'sedan':.20,'suv':.225,'sport':.235}[name];su_=.128
    rows=[(.372,'TUBELESS   RADIAL   STANDARD LOAD' if 'XL' not in S['load'] else 'TUBELESS   RADIAL   EXTRA LOAD',.0036),(.872,'OUTSIDE',.0062),(.175,f"TREADWEAR {S['tw']}   TRACTION AA   TEMPERATURE A" if name!='suv' else f"TREADWEAR {S['tw']}   TRACTION A   TEMPERATURE B",.0036)]
    for u,s,z in rows: put(small,text(s,u,T['v'] if u>.2 else lo,z if u>.2 else e,FN,.14))
    for u,s in ((.045,f"MAX LOAD {S['lb']}   MAX PRESS {S['psi']}"),(.315,S['plies']),(.56,'DOT HV7K 2R9 3426'),(.70,'SAFETY WARNING: SERIOUS INJURY MAY RESULT FROM TIRE FAILURE DUE TO UNDERINFLATION / OVERLOADING'),(.90,'DESIGNED AND TESTED FOR HIGH SPEED USE' if name!='suv' else 'M+S   SEVERE SNOW SERVICE RATED')): put(small,text(s,u,lo,e,FN,.12))
    # 放射细纹带（mould lines），文字周围留平
    band={'sedan':(.33,.78),'suv':(.34,.86),'sport':(.33,.79)}[name];cnt={'sedan':820,'suv':520,'sport':820}[name]
    allt=np.maximum(big,small);P=300;pad=np.concatenate([allt[:,-P:],allt,allt[:,:P]],1);ds=edt(pad<.5,sampling=(1/sv,TAU*(rb+rs)/2/W))[:,P:-P]
    db=edt(np.concatenate([big[:,-P:],big,big[:,:P]],1)<.5,sampling=(1/sv,TAU*(rb+rs)/2/W))[:,P:-P];clear=smooth(.0011,.0016,ds)*smooth(.0024,.0030,db);tri=np.abs(((th*cnt)%1)*2-1)
    if name=='suv':   # 越野胎：只在型号两侧铺粗锯齿块，其余留素面
        near=np.zeros_like(th)
        for k in (.128,.372,.628,.872): near=np.maximum(near,smooth(.050,.048,np.abs((th-(k-.006)+.5)%1-.5)))
        inb=smooth(band[0],band[0]+.01,vv)*smooth(band[1],band[1]-.01,vv)*near
    else: inb=smooth(band[0],band[0]+.012,vv)*smooth(band[1],band[1]-.012,vv)
    h+=(.34*smooth(.25,.75,tri)-.17)*inb*clear
    for v0 in (band[0]-.012,band[1]+.012): h+=.30*np.exp(-((rr-(rb+v0*(rs-rb)))/.00035)**2)
    for r0 in (rb+.0052,rb+.0066,rb+.0080): h+=.22*np.exp(-((rr-r0)/.00028)**2)      # 护圈筋上的同心细线
    h+=.42*np.exp(-((rr-(rb+.93*(rs-rb)))/.00040)**2)                                # 模具合模线
    for k in range(9): h+=.13*np.exp(-(((th-(k+.37)/9+.5)%1-.5)*W/2.6)**2)*smooth(.02,.05,vv) # 花纹块模具分段缝
    # 胎肩区
    p0,pw=pitches(S);rep=S['rep'];cell=(th*rep)%1
    if name=='suv':
        # 侧咬胶块：与胎肩花纹节对齐，长短交替
        blk=np.zeros((1,W),np.float32);lng=np.zeros((1,W),np.float32)
        for i,(a,w) in enumerate(zip(p0,pw)):
            q=(cell-a)/w;gap=S['slot'][0]*.62/(TAU*rs/rep*w);m=((q>=0)&(q<1))*smooth(gap*.9,gap*1.1,np.abs(q-.5));blk=np.maximum(blk,m);lng=np.maximum(lng,m*(i%2==0))
        side=np.maximum(blk*smooth(.905,.915,vv),lng*smooth(.875,.885,vv)*0+0)
        h+=.95*side
        # 块上的凹槽线
        h-=.55*blk*np.exp(-((rr-(rb+.955*(rs-rb)))/.0006)**2)
    else:
        n=rep*(4 if name=='sedan' else 5);saw=(th*n)%1
        z0,z1=(.955,.995) if name=='sedan' else (.95,.995)
        h+=.45*smooth(z0,z0+.006,vv)*(saw)*smooth(1.0,.97,saw)                       # 胎肩锯齿边
    # 磨损指示三角 + TWI
    twi=np.zeros((H,W),np.float32)
    im=Image.new('L',(W,H),0);dr=ImageDraw.Draw(im)
    for k in range(6):
        u=(k+.5)/6;x=u*W;r=rs-.004;w=.0030*W/(TAU*r);y=V(.905 if name!='suv' else .845);hh=.0040*sv;dr.polygon([(x-w,y+hh/2),(x+w,y+hh/2),(x,y-hh/2)],fill=255)
        put(small,text('TWI',u+.0052*(1.5 if name!='suv' else 1.4),.905 if name!='suv' else .845,.0032,FN,.1))
    twi=np.asarray(im,np.float32)/255
    if name=='suv':   # 三峰雪花标志
        r=rb+.60*(rs-rb);su=W/(TAU*r)
        for u in (.872+.052,):
            im=Image.new('L',(W,H),0);dr=ImageDraw.Draw(im);X=lambda a:u*W+a*su;Y=lambda b:V(.60)-b*sv
            dr.line([(X(-.012),Y(-.008)),(X(-.007),Y(.004)),(X(-.004),Y(.0)),(X(0),Y(.009)),(X(.004),Y(.0)),(X(.007),Y(.004)),(X(.012),Y(-.008)),(X(-.012),Y(-.008))],fill=255,width=9)
            for q in range(3):
                a=math.pi*q/3;c,s_=math.cos(a)*.0042,math.sin(a)*.0042;dr.line([(X(-c),Y(-.003-s_)),(X(c),Y(-.003+s_))],fill=255,width=7)
            twi=np.maximum(twi,np.asarray(im,np.float32)/255)
    t=gaussian_filter(big,(1.6,1.0),mode=('nearest','wrap'));h=h*(1-t)+t*(.95 if name!='suv' else 1.10)
    if name=='suv':   # 大字做成描边凸字：中间略凹
        inn=edt(np.concatenate([big[:,-P:],big,big[:,:P]],1)>.5,sampling=(1/sv,TAU*(rb+rs)/2/W))[:,P:-P];h-=.35*smooth(.0014,.0018,inn)
    h=np.maximum(h,.45*gaussian_filter(np.maximum(small,twi),(1.2,.8),mode=('nearest','wrap'))+np.minimum(h,0)*0+np.where(np.maximum(small,twi)>.02,0,-9))
    # 胎毛（排气孔残胶）与极轻的橡胶流痕
    for _ in range(130 if name!='sport' else 70):
        u,v=rng.random(),rng.choice([.13,.84,.30]);x,y=int(u*W),V(v+rng.normal(0,.006));a=np.arange(-8,9);yy,xx=np.meshgrid(a,a,indexing='ij');q=.55*np.exp(-((yy/sv)**2+(xx*TAU*rs/W)**2)/(.00055**2))
        if 9<y<H-9: h[y-8:y+9,(x+a)%W]=np.maximum(h[y-8:y+9,(x+a)%W],q)
    h=gaussian_filter(h,(1.5,1.1),mode=('nearest','wrap')).reshape(H//2,2,W//2,2).mean((1,3))
    RNG=1.25;g=np.clip(.5+h/(2*RNG)+rng.normal(0,.55/255,h.shape),0,1);im=Image.fromarray(np.round(g*255).astype(np.uint8));im.save(f'{d}/tyre_h.png',optimize=True)
    im.resize((4096,256),Image.BOX).save(f'{d}/tyre_h.jpg',quality=90,subsampling=0);im.resize((2048,256),Image.BOX).save(f'{d}/tyre_h_2k.jpg',quality=92)
    # ---------- 胎面：u 横向一个重复单元，v 竖向（上=外侧 +X）
    W2,H2=1024,2048;tw=2*S['Q'][1];x=((H2-.5-np.arange(H2))/H2-.5)[:,None]*tw;u=((np.arange(W2)+.5)/W2)[None,:];C=TAU*S['R']/rep
    D=np.zeros((H2,W2),np.float32)   # 深度 0..1
    def cut(uc,w,x0,x1,dep=1,soft=.0004,ends=.0008,tip=(0,0),pw_=.5):
        """沿 v 走的槽：uc(x) 为单元内中心(0..1)，w 宽度(米，可为函数)"""
        nonlocal D
        c=uc(x);g_=np.gradient(c[:,0]*C,x[:,0])[:,None];cs=1/np.sqrt(1+g_*g_);du=np.abs((u-c+.5)%1-.5)*C*cs;ww=w(x) if callable(w) else w
        for e_,q in zip(tip,(x-x0,x1-x)):   # 收尖的盲端
            if e_: ww=ww*np.clip(q/e_,0,1)**pw_
        m=smooth(ww/2+soft,ww/2-soft,du)*smooth(x0-ends,x0+ends,x)*smooth(x1+ends,x1-ends,x);D=np.maximum(D,m*dep)
    hw=S['Q'][1];sl=S['slot'][0]
    for c,w in S['grooves']: D=np.maximum(D,smooth(w/2+.0001,w/2-.0007,np.abs(x-c)))
    gs=sorted(S['grooves'])
    if name=='sedan':
        g0,g1,g2,g3=gs
        for i,(a,w) in enumerate(zip(p0,pw)):
            m=a+w/2;bend=lambda x,m=m,s=1,x0=.075:m+s*.30*w*np.sin(np.clip((np.abs(x)-x0)/.045,-1,1)*1.4)
            cut(lambda x:m+.9*w*np.clip((.0915-x)/.05,0,1)**1.3,sl*.92,g3[0]+.012,.1065,.85,tip=(.010,.014))                 # 外肩横沟
            cut(lambda x:m-.9*w*np.clip((.0915+x)/.05,0,1)**1.3,.0040,-.1065,g0[0]-g0[1]/2+.001,.85,tip=(.014,0))            # 内肩横沟，通到纵沟
            for s in (.0,.5):
                cut(lambda x:m+(s-.0)*w+.9*w*np.clip((.0915-x)/.05,0,1)**1.3,.0007,g3[0]+.006,.104,.5,.00022)
                cut(lambda x:m+(s-.0)*w-.9*w*np.clip((.0915+x)/.05,0,1)**1.3,.0007,-.104,g0[0],.5,.00022)
                cut(lambda x:m+s*w+(x-g2[0])/.034*w*.75,.0008,g2[0]+.004,g3[0]-.002,.6,.00022)                 # 肋上斜刀槽
                cut(lambda x:m+s*w+.25*w+(x-g0[0])/.034*w*.75,.0008,g0[0]+.004,g1[0]-.004,.6,.00022)
            cut(lambda x:m+.3*w+(x-g1[0])/.034*w*.6,.0024,g1[0]+.004,g1[0]+.018,.75,tip=(0,.008))                           # 中肋半沟
            cut(lambda x:m+.3*w+(x-g1[0])/.034*w*.6,.0007,g1[0]+.015,g2[0]-.004,.5,.00022)
            cut(lambda x:m+(x-g2[0])/.034*w*.75,.0024,g2[0]+.006,g2[0]+.020,.75,tip=(0,.008));cut(lambda x:m+.25*w+(x-g0[0])/.034*w*.75,.0024,g1[0]-.022,g1[0]-.004,.75,tip=(.008,0))
    elif name=='suv':
        zig=lambda x,k,a:a*(np.abs(((x/k)%1)*2-1)*2-1)
        for i,(a,w) in enumerate(zip(p0,pw)):
            m=a+w/2;g0,g1,g2=gs
            step=lambda x,c,s:s*.17*w*np.tanh((x-c)/.0050)
            cut(lambda x:m+step(x,.076,1),lambda x:sl*np.where(x>.076,1,.72),g2[0],.1130,1,.0006,tip=(0,.033),pw_=1)
            cut(lambda x:m-step(x,-.076,1),lambda x:sl*np.where(x<-.076,1,.72),-.1130,g0[0],1,.0006,tip=(.033,0),pw_=1)
            cut(lambda x:m+.42*w+step(x,.024,-1)+(x-.024)*2.2,.0062,g1[0],g2[0],.9,.0006)
            cut(lambda x:m+.08*w+step(x,-.024,1)+(x+.024)*2.2,.0062,g0[0],g1[0],.9,.0006)
            for s in (.24,.5,.76):
                o=(s-.5)*w
                cut(lambda x:m+.5*w+o+zig(x,.0056,.0011/C),.0008,.058,.106,.55,.00022);cut(lambda x:m+.5*w+o+zig(x,.0056,.0011/C),.0008,-.106,-.058,.55,.00022)
            for s in (.33,.67):
                o=s*w
                cut(lambda x:m+.42*w+o+(x-.024)*2.2+zig(x,.0052,.0011/C),.0008,.0085,.0395,.55,.00022);cut(lambda x:m+.08*w+o+(x+.024)*2.2+zig(x,.0052,.0011/C),.0008,-.0395,-.0085,.55,.00022)
        # 纵沟边缘的台阶缺口，让直沟读起来是锯齿
        for c,w in gs:
            for i,(a,wd) in enumerate(zip(p0,pw)):
                for sg in (1,-1):
                    q=np.abs((u-(a+wd*(.30 if sg>0 else .78))+.5)%1-.5)*C;D=np.maximum(D,.8*smooth(.0060,.0052,q)*smooth(w/2+.0042,w/2+.0034,(x-c)*sg)*((x-c)*sg>0))
    else:
        g0,g1,g2=gs
        # 半热熔：大面积光面 + 少量弧形导水槽，外肩只留短沟和测温凹点
        cut(lambda x:.5+.62*np.clip((.100-x)/.060,0,1)**1.6,lambda x:.0040+.0012*np.clip((.10-x)/.05,0,1),.052,.1125,.8,tip=(.022,.013))
        cut(lambda x:.5-.60*np.clip((.100+x)/.040,0,1)**1.4,.0040,-.1125,g0[0],.85,tip=(.013,0))
        cut(lambda x:.10+(x+.038)*9.0,.0034,g0[0],-.028,.8,tip=(0,.010));cut(lambda x:.62+(x-.004)*9.0,.0034,g1[0],.014,.8,tip=(0,.012));cut(lambda x:.30+(x-.004)*9.0,.0030,.008,g2[0],.8,tip=(.010,0))
        for xx in (.046,.080): D=np.maximum(D,.45*smooth(.0016,.0011,np.hypot(np.abs((u-.05+.5)%1-.5)*C,x-xx)))
    g=1-D;g=gaussian_filter(g.astype(np.float32),(1.2,1.2),mode=('nearest','wrap')).reshape(H2//2,2,W2//2,2).mean((1,3))
    im=Image.fromarray(np.round(np.clip(g,0,1)*255).astype(np.uint8));im.save(f'{d}/tread_h.png',optimize=True);im.save(f'{d}/tread_h.jpg',quality=90)
    print('TEX',name,flush=True)
def to_jpg(name):
    """岛外用最近的岛内像素填满，低 mip 不会渗黑边；再出 JPG"""
    from PIL import Image
    from scipy.ndimage import distance_transform_edt as edt
    d=f'{OUT}/{name}';cov=np.asarray(Image.open(f'{d}/_cover.png').convert('L'))>127;ix=edt(~cov,return_distances=False,return_indices=True)
    for n,m in (('wheel_ao','L'),('wheel_id','RGB')):
        a=np.asarray(Image.open(f'{d}/{n}.png').convert(m))[ix[0],ix[1]];im=Image.fromarray(a);im.save(f'{d}/{n}.png',optimize=True);im.save(f'{d}/{n}.jpg',quality=92,subsampling=0)
    os.remove(f'{d}/_cover.png')
# ============================================================ 网格（Blender python）
def spline(xs,ys):
    """自然三次样条，返回 f(x),f'(x)"""
    x=np.array(xs,float);y=np.array(ys,float);n=len(x);h=np.diff(x);A=np.eye(n);b=np.zeros(n)
    for i in range(1,n-1): A[i,i-1:i+2]=h[i-1],2*(h[i-1]+h[i]),h[i];b[i]=6*((y[i+1]-y[i])/h[i]-(y[i]-y[i-1])/h[i-1])
    m=np.linalg.solve(A,b)
    def ev(q,d=0):
        q=np.asarray(q,float);i=np.clip(np.searchsorted(x,q)-1,0,n-2);H=h[i];a=(x[i+1]-q)/H;c=(q-x[i])/H
        if d: return (y[i+1]-y[i])/H-(3*a*a-1)/6*H*m[i]+(3*c*c-1)/6*H*m[i+1]
        return a*y[i]+c*y[i+1]+((a**3-a)*m[i]+(c**3-c)*m[i+1])*H*H/6
    return ev
def unit(a): a=np.asarray(a,float);return a/np.linalg.norm(a,axis=-1,keepdims=True)
def pol(r,t): return np.stack([r*np.sin(t),r*np.cos(t)],-1)          # (y,z)
class Mesh:
    def __init__(s,name): s.name=name;s.v=[];s.f=[];s.n=[];s.uv=[];s.isl=[];s.cls=[]
    def add(s,P): b=len(s.v);s.v+=[tuple(p) for p in np.asarray(P,float).reshape(-1,3)];return np.arange(b,len(s.v))
    def face(s,idx,nor,uv,isl,cls=0):
        P=np.array([s.v[i] for i in idx]);g=np.zeros(3)
        for k in range(1,len(P)-1): g+=np.cross(P[k]-P[0],P[k+1]-P[0])
        if np.linalg.norm(g)<1e-12: return
        N=np.asarray(nor,float)
        if g@N.sum(0)<0: idx=idx[::-1];N=N[::-1];uv=uv[::-1]
        s.f.append(tuple(int(i) for i in idx));s.n.append(N);s.uv.append(np.asarray(uv,float));s.isl.append(isl);s.cls.append(cls)
    def tris(s): return sum(len(f)-2 for f in s.f)
class Isl:
    """UV 岛登记：scale=相对正面盘的密度；pin=True 的岛固定在正面大圆盘坐标里"""
    def __init__(s): s.d=[]
    def new(s,scale=1.,pin=False): s.d.append((scale,pin));return len(s.d)-1
def quads(M,A,B,nA,nB,uA,uB,isl,cls=0,closed=True):
    """两圈等点数环之间的四边形；nA/nB (n,3)，uA/uB (n+1,2)；isl 可为按段返回的函数"""
    n=len(A)
    for i in range(n if closed else n-1):
        j=(i+1)%n;M.face([A[i],A[j],B[j],B[i]],[nA[i],nA[j],nB[j],nB[i]],[uA[i],uA[i+1],uB[i+1],uB[i]],isl(i) if callable(isl) else isl,cls)
def revolve(M,prof,n,isl,mode='planar',cls=0,ph=0,rho=None,split=1,rref=None,cap=False):
    """旋转体：prof=[(r,x,(nr,nx))...]；相同位置写两次即硬边。planar=正面投影 UV，strip=展开条"""
    t=ph+np.arange(n)*TAU/n;t1=ph+np.arange(n+1)*TAU/n;R=[];last=None
    s=0
    for k,(r,x,no) in enumerate(prof):
        if last is not None and abs(last[0]-r)+abs(last[1]-x)<1e-7: ids=R[-1][0]
        else:
            ids=M.add([(x,r*math.sin(a),r*math.cos(a)) for a in t]) if r>1e-6 else np.repeat(M.add([(x,0,0)]),n)
        if last is not None: s+=math.hypot(r-last[0],x-last[1])
        no=np.array(no,float)/np.hypot(*no);N=np.stack([np.full(n,no[1]),no[0]*np.sin(t),no[0]*np.cos(t)],-1)
        if mode=='planar': uv=pol(r if rho is None else rho[k],t1)
        else: uv=np.stack([(t1-ph)*(rref or prof[0][0]),np.full(n+1,s)],-1)
        R.append((ids,N,uv));last=(r,x)
    il=(lambda i:isl[i*split//n]) if isinstance(isl,(list,tuple)) else isl
    for k in range(len(R)-1):
        if R[k][0] is R[k+1][0]: continue
        a,b=R[k],R[k+1]
        if len(set(b[0]))==1 or len(set(a[0]))==1:
            if len(set(a[0]))==1: a,b=b,a
            for i in range(n): M.face([a[0][i],a[0][(i+1)%n],b[0][0]],[a[1][i],a[1][(i+1)%n],b[1][0]],[a[2][i],a[2][i+1],b[2][i]],il(i) if callable(il) else il,cls)
        else: quads(M,a[0],b[0],a[1],b[1],a[2],b[2],il,cls)
    return R
def autoprof(pts):
    """[(r,x)] 折线 -> 带平均法线的轮廓（法线取左侧=行进方向左手，之后由 face() 统一朝向，故只需自身一致）"""
    P=np.array(pts,float);T=np.gradient(P,axis=0);T=unit(T);return [(p[0],p[1],(t[1],-t[0])) for p,t in zip(P,T)]
def beveled(pts,out):
    """倒角轮廓：每段是一个面，顶点法线取较长邻段（=面积加权法线），out=参考外侧方向 (r,x)"""
    P=np.array(pts,float);E=np.diff(P,axis=0);L=np.linalg.norm(E,axis=1);N=np.stack([E[:,1],-E[:,0]],-1)/L[:,None]
    if (N*out).sum()<0: N=-N
    r=[]
    for i,p in enumerate(P):
        k=0 if i==0 else (len(E)-1 if i==len(E) else (i-1 if L[i-1]>L[i] else i));r.append((p[0],p[1],tuple(N[k])))
    return r
# ---------- 圆角闭合轮廓：边 = ('L',p,q) | ('C',rho) 窗口在圆内 | ('I',rho) 窗口在圆外
def outline(edges,radii,kf=4,seg=.05,arcseg=None):
    """窗口形状（逆时针），radii[i] 为边 i-1 与边 i 之间圆角半径。返回点(n,2)与指向窗口内部的法线"""
    def off(e,R):
        if e[0]=='L': p,q=np.array(e[1]),np.array(e[2]);d=unit(q-p);n=np.array([-d[1],d[0]]);return ('L',p+n*R,d)
        return ('C',e[1]-R if e[0]=='C' else e[1]+R)
    def inter(a,b,near):
        if a[0]=='L' and b[0]=='L': A=np.stack([a[2],-b[2]],1);t=np.linalg.solve(A,b[1]-a[1]);return a[1]+a[2]*t[0]
        if a[0]=='C': a,b=b,a
        p,d=a[1],a[2];B=p@d;c=p@p-b[1]**2;q=math.sqrt(max(B*B-c,0));S=[p+d*(-B+q),p+d*(-B-q)];return min(S,key=lambda s:np.linalg.norm(s-near))
    def foot(e,c):
        if e[0]=='L': p,q=np.array(e[1]),np.array(e[2]);d=unit(q-p);return p+d*((c-p)@d)
        return unit(c)*e[1]
    def corner(a,b,near): return inter(off(a,0),off(b,0),near)
    m=len(edges);mid=[]
    for e in edges:
        if e[0]=='L': mid.append((np.array(e[1])+np.array(e[2]))/2)
    cen=np.mean(mid,0);F=[]
    for i in range(m):
        a,b=edges[i-1],edges[i];near=np.array(a[2]) if a[0]=='L' else np.array(b[1]);c=inter(off(a,radii[i]),off(b,radii[i]),near);F.append((c,foot(a,c),foot(b,c),radii[i]))
    P=[];N=[]
    for i in range(m):
        c,p,q,R=F[i];a0=math.atan2(*(p-c)[::-1]);a1=math.atan2(*(q-c)[::-1]);da=(a1-a0+math.pi)%TAU-math.pi
        k=max(1,int(round(kf*max(.35,min(1.4,abs(da)/1.57)))))
        for j in range(k+1):
            a=a0+da*j/k;v=np.array([math.cos(a),math.sin(a)]);P.append(c+v*R);N.append(-v)
        e=edges[i];s=q;t=F[(i+1)%m][1]
        if e[0]=='L':
            L=np.linalg.norm(t-s);k=max(1,int(round(L/seg)));d=unit(np.array(e[2])-np.array(e[1]))
            for j in range(1,k): P.append(s+(t-s)*j/k);N.append(np.array([-d[1],d[0]]))
        else:
            a0,a1=math.atan2(s[1],s[0]),math.atan2(t[1],t[0]);da=(a1-a0+math.pi)%TAU-math.pi;k=max(1,int(round(abs(da)*e[1]/(arcseg or seg))))
            for j in range(1,k): a=a0+da*j/k;v=np.array([math.cos(a),math.sin(a)]);P.append(v*e[1]);N.append(-v if e[0]=='C' else v)
    return np.array(P),np.array(N)
def poly(pts,radii,kf=4,seg=.05):
    p=[np.array(q,float) for q in pts];A=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))
    if A<0: p=p[::-1];radii=radii[::-1]
    return outline([('L',p[i],p[(i+1)%len(p)]) for i in range(len(p))],radii,kf,seg)
def inpoly(P,q):
    a=P;b=np.roll(P,-1,0);x,y=q;c=(a[:,1]>y)!=(b[:,1]>y)
    with np.errstate(all='ignore'): xi=a[:,0]+(y-a[:,1])*(b[:,0]-a[:,0])/(b[:,1]-a[:,1])
    return bool((c&(x<xi)).sum()%2)
class Surf:
    """正面高度函数 x=F(y,z)；mapf 把设计平面坐标映射到 (y,z)（卡钳用极坐标弯曲）"""
    def __init__(s,F,mapf=None): s.F=F;s.m=mapf or (lambda p:p)
    def pos(s,p): p=np.atleast_2d(p);q=s.m(p);return np.concatenate([s.F(p)[:,None],q],1)
    def dirs(s,p,m):
        """设计平面方向 -> 空间方向（切平面内 x=0）"""
        e=1e-5;q=(s.m(p+m*e)-s.m(p-m*e));return np.concatenate([np.zeros((len(p),1)),unit(q)],1)
    def nor(s,p):
        e=1e-4;p=np.atleast_2d(p);X=s.pos(p+[e,0])-s.pos(p-[e,0]);Y=s.pos(p+[0,e])-s.pos(p-[0,e]);n=unit(np.cross(X,Y));return n*np.sign(n[:,:1])
def loops(M,S,P,m,spec,isl,wall_isl,cls=0,wcls=0,floor=False,fcls=0,sgn=1,uvmap=None):
    """从正面轮廓 P 出发向 m 方向逐层下切。spec=dict(b,sh,sd,b2,back|deep)。返回正面环索引"""
    n=len(P);uvmap=uvmap or (lambda p,q:q[:,1:]);nF=S.nor(P);D=S.dirs(P,m);X=np.array([1.,0,0])
    b,sh,sd,b2=(spec.get(k,0) for k in ('b','sh','sd','b2'));rows=[]
    if 'cw' in spec:   # 辐条面微拱：先在内侧起一圈，再压低边缘，让高光沿辐条滚动
        cw,ct=spec['cw'],math.radians(spec['ct']);q0=P-m*cw;y0=S.pos(q0);rows.append((M.add(y0),S.nor(q0),uvmap(q0,y0),y0));c0=cw*math.tan(ct/2)
    else: c0=0
    def row(o,dep,N): p=P+m*o;q=S.pos(P);y=S.pos(p);y[:,0]=q[:,0]-dep-c0;rows.append((M.add(y),N,uvmap(p,y),y))
    row(0,0,unit(nF*math.cos(ct)+D*math.sin(ct)) if c0 else nF);wn=unit(D*.998+X*.06)
    if sh: a=math.atan2(sd,sh);ns=unit(X*math.cos(a)+D*math.sin(a));row(b,b*math.tan(a/2),ns);d0=b*math.tan(a/2)+sd;row(b+sh,d0,ns);o=b+sh+b2;d0+=b2*1.1
    else: o=b2;d0=b2
    if 'deep' in spec:   # 有底凹坑（或负深度凸台）：全部用正投影 UV
        dp=spec['deep'];s=1 if dp>0 else -1
        if s<0: rows[:]=rows[:1];row(.0010,dp*.7,unit(D*-.8+X*.6));row(.0028,dp,nF);wn=nF
        else: slope=spec.get('slope',.0012);nw=unit(D*.95+X*.3);row(o,d0,nw);row(o+slope,dp,nw)
        for k in range(len(rows)-1):
            a,c=rows[k],rows[k+1];quads(M,a[0],c[0],a[1],c[1],np.vstack([a[2],a[2][:1]]),np.vstack([c[2],c[2][:1]]),isl,cls if k<len(rows)-2 or s<0 else wcls)
        if floor:
            L=rows[-1];fill(M,L[0],L[3][:,1:],nF,L[2],isl,fcls)
        return rows
    row(o,d0,wn)
    for k in range(len(rows)-1): a,c=rows[k],rows[k+1];quads(M,a[0],c[0],a[1],c[1],np.vstack([a[2],a[2][:1]]),np.vstack([c[2],c[2][:1]]),isl,cls if k==0 and (c0 or not sh) else wcls)
    L=rows[-1];back=spec['back'];y=L[3].copy();xb=back(np.linalg.norm(y[:,1:],axis=1)) if callable(back) else np.full(n,back);dep=np.maximum(y[:,0]-xb,.002);y[:,0]-=dep;y[:,1:]+=D[:,1:]*(dep*.018)[:,None]
    E=M.add(y);per=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(np.vstack([L[3],L[3][:1]])[:,1:],axis=0),axis=1))])
    uA=np.stack([per,np.zeros(n+1)],-1);uB=np.stack([per,np.append(dep,dep[0])],-1);quads(M,L[0],E,wn,wn,uA,uB,wall_isl,wcls)
    return rows
def fill(M,ids,P,N,uv,isl,cls=0,holes=(),keep=None,extra=None):
    """约束 Delaunay 填充平面环；holes=[(ids,P,N,uv)]；extra=内部点 (ids,P,N,uv)"""
    from mathutils.geometry import delaunay_2d_cdt
    from mathutils import Vector
    I=list(ids);Q=list(P);NN=list(N);U=list(uv);ed=[(i,(i+1)%len(ids)) for i in range(len(ids))]
    for h in holes:
        b=len(I);k=len(h[0]);I+=list(h[0]);Q+=list(h[1]);NN+=list(h[2]);U+=list(h[3]);ed+=[(b+i,b+(i+1)%k) for i in range(k)]
    if extra is not None: I+=list(extra[0]);Q+=list(extra[1]);NN+=list(extra[2]);U+=list(extra[3])
    vo,_,fo,ov,_,_=delaunay_2d_cdt([Vector(map(float,q)) for q in Q],ed,[],0,1e-7)
    HP=[np.array(h[1]) for h in holes];OP=np.array(P)
    for f in fo:
        k=[ov[i][0] for i in f];c=np.mean([Q[i] for i in k],0)
        if not inpoly(OP,c) or any(inpoly(h,c) for h in HP): continue
        M.face([I[i] for i in k],[NN[i] for i in k],[U[i] for i in k],isl,cls)
# ---------- 轮胎
def tyre(S,I):
    M=Mesh('rubber');p0,pw=pitches(S);rep=S['rep'];N=rep*len(pw);Mc,K=S.get('M',1),S.get('K',0);F4=4+K;tc=np.concatenate([(k+p0+pw/2)/rep for k in range(rep)])*TAU;cc=np.append(tc,tc[0]+TAU);t=np.concatenate([cc[:-1]+(cc[1:]-cc[:-1])*m/Mc for m in range(Mc)]).reshape(Mc,-1).T.ravel();cs=np.append(t,t[0]+TAU);NC=N*Mc
    crown=lambda x:S['R']-S['crown']*x*x
    ctl=S['bead']+[S['Q'],S['S2'],S['S1'],(crown(S['Px']),S['Px']),(crown(S['Px']-.02),S['Px']-.02),(crown(S['Px']-.04),S['Px']-.04)]
    P=np.array(ctl);ch=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]);fr,fx=spline(ch,P[:,0]),spline(ch,P[:,1])
    nr=[tuple(unit([-(-fx(c,1)),-(fr(c,1))])*1.) for c in ch]   # 右手法线：行进自胎圈向胎冠，外侧
    nr=[(fx(c,1)*-1,fr(c,1)) for c in ch]
    def N3(no,ang): no=np.array(no)/np.hypot(*no);return np.stack([np.full(len(ang),no[1]),no[0]*np.sin(ang),no[0]*np.cos(ang)],-1)
    def ring(r,x,ang): return M.add(np.stack([np.full(len(ang),x),r*np.sin(ang),r*np.cos(ang)],-1))
    side=I.new(1,True);k0=len(S['bead']);rho=[S['rl']+.0050+c for c in ch];prev=None
    for k in range(1,k0+1):   # 第 0 点藏在轮辋里，不建
        pass
    rings={}
    for k in range(0,k0+1):
        ids=ring(*P[k],t);n=N3(nr[k],t);uv=pol(rho[k],cs);rings[k]=ids
        if prev is not None: quads(M,prev[0],ids,prev[1],n,prev[2],uv,side)
        prev=(ids,n,uv)
    # 胎面条：分两半
    strip=[I.new(S.get('tread_uv',.5)),I.new(S.get('tread_uv',.5))];Rr=S['R'];st={'v':0.}
    il=lambda i:strip[int(i>=NC//2)]
    def sang(a): return a
    def band(A,B,nA,nB,vA,vB):
        uA=np.stack([cs*Rr,np.full(NC+1,vA)],-1);uB=np.stack([cs*Rr,np.full(NC+1,vB)],-1);quads(M,A,B,nA,nB,uA,uB,il)
    ws,ds=S['slot'];mid=tc
    def fine(r,x,no,dep,up=0.):
        hwid=ws/2/r;nx=cc[1:];ex=[mid+(nx-mid)*m/Mc for m in range(1,Mc)] if Mc-1==K else [mid+hwid*1.15+(nx-mid-2.3*hwid)*m/(K+1) for m in range(1,K+1)];ang=np.stack([mid-hwid*1.15,mid-hwid*.75,mid+hwid*.75,mid+hwid*1.15]+ex,1).ravel();no=np.array(no)/np.hypot(*no)
        q_=np.arange(F4*N)%F4;top=(q_==0)|(q_>=3);rr=np.where(top,r+up*no[0],r-dep*no[0]);xx=np.where(top,x+up*no[1],x-dep*no[1]);return M.add(np.stack([xx,rr*np.sin(ang),rr*np.cos(ang)],-1)),ang,no
    def wn(j,ang,no):
        s=N3(no,ang)
        if j==1 or j>2: return s
        d=1 if j==0 else -1;tg=np.stack([0*ang,np.cos(ang),-np.sin(ang)],-1)*d;return unit(tg*.85+s*.5)
    def fuv(a,v): return (a*Rr,v)
    def finefine(a,b,va,vb):
        for i in range(F4*N):
            j=(i+1)%(F4*N);w=TAU if j==0 else 0;ty=i%F4;A=np.array([a[1][i],a[1][j]+w,b[1][j]+w,b[1][i]]);nn=np.vstack([wn(ty,A[:2],a[2]),wn(ty,A[2:],b[2])])
            M.face([a[0][i],a[0][j],b[0][j],b[0][i]],nn,[fuv(A[0],va),fuv(A[1],va),fuv(A[2],vb),fuv(A[3],vb)],strip[int(i//F4>=N//2)])
    def bridge(c,cn,cv,f,fv):
        """粗环(N) 与细环(4N)：每节 5 个三角形"""
        nc=N3(cn,cs)
        for i in range(N):
            j=(i+1)%N;w=TAU if j==0 else 0;A=np.array([f[1][F4*i+q] for q in range(F4)]+[f[1][F4*j]+w]);F=[f[0][F4*i+q] for q in range(F4)]+[f[0][F4*j]];il_=strip[int(i>=N//2)];b0=i*Mc;cu=fuv(cs[b0],cv)
            for q in range(3):
                nn=wn(q,A[q:q+2],f[2]);M.face([c[b0],F[q],F[q+1]],[unit(nn.mean(0)+(nc[b0]*.4 if q!=1 else nc[b0])),nn[0],nn[1]],[cu,fuv(A[q],fv),fuv(A[q+1],fv)],il_)
            nn=N3(f[2],A);p,q=0,3   # 花纹块面：两条折线拉链式缝合
            while p<Mc or q<F4:
                C0,U0=c[(b0+p)%NC],fuv(cs[b0+p],cv)
                if q>=F4 or (p<Mc and (cs[b0+p+1]+cs[b0+p])/2<(A[q]+A[q+1])/2): M.face([C0,F[q],c[(b0+p+1)%NC]],[nc[b0+p],nn[q],nc[b0+p+1]],[U0,fuv(A[q],fv),fuv(cs[b0+p+1],cv)],il_);p+=1
                else: M.face([C0,F[q],F[q+1]],[nc[b0+p],nn[q],nn[q+1]],[U0,fuv(A[q],fv),fuv(A[q+1],fv)],il_);q+=1
    kQ,kS2,kS1,kP=k0,k0+1,k0+2,k0+3;seglen=lambda a,b:abs(ch[a]-ch[b])
    def shoulder(sgn,Qid,Pid,vQ,geo=True):
        g=lambda k:(nr[k][0],nr[k][1]*sgn);dv=1 if sgn>0 else -1
        v2=vQ+dv*seglen(kQ,kS2);v1=v2+dv*seglen(kS2,kS1);vP=v1+dv*seglen(kS1,kP)
        if geo:
            a=fine(P[kS2][0],P[kS2][1]*sgn,g(kS2),ds*.85);b=fine(P[kS1][0],P[kS1][1]*sgn,g(kS1),ds);q0=Qid,g(kQ),vQ
            if 'S3' in S and sgn>0:   # 越野胎：胎肩块下沿凸出胎侧，形成真实台阶
                (r3,x3),up=S['S3'];n3=unit(np.array(g(kQ))/np.hypot(*g(kQ))+np.array(g(kS2))/np.hypot(*g(kS2)));a=fine(P[kS2][0],P[kS2][1]*sgn,g(kS2),ds*.62,up*.8);e=fine(r3,x3*sgn,n3,0.0004,up);v3=vQ+dv*math.hypot(r3-P[kQ][0],x3-P[kQ][1]);bridge(*q0,e,v3);finefine(e,a,v3,v2)
            else: bridge(*q0,a,v2)
            finefine(a,b,v2,v1);bridge(Pid,g(kP),vP,b,v1)
        else:
            a=ring(P[kS2][0],P[kS2][1]*sgn,t);b=ring(P[kS1][0],P[kS1][1]*sgn,t);L=[(Qid,kQ,vQ),(a,kS2,v2),(b,kS1,v1),(Pid,kP,vP)]
            for u,w in zip(L,L[1:]): band(u[0],w[0],N3(g(u[1]),t),N3(g(w[1]),t),u[2],w[2])
        return vP
    Pout=ring(P[kP][0],P[kP][1],t);v=shoulder(1,rings[k0],Pout,0.);rad=lambda x:N3((1.,2*S['crown']*x),t);cur=(Pout,P[kP][1]);
    def to(x,ids=None,r=None):
        nonlocal cur,v
        ids=ring(crown(x),x,t) if ids is None else ids;d=abs(cur[1]-x);band(cur[0],ids,rad(cur[1]),rad(x),v,v+d);v+=d;cur=(ids,x)
    for c,w in sorted(S['grooves'],reverse=True):
        to(c+w/2);r0=crown(c)-S['gd'];a,b=ring(r0,c+w*.36,t),ring(r0,c-w*.36,t);e=ring(crown(c-w/2),c-w/2,t);n1,n2=N3((.2,-1),t),N3((.2,1),t);g=S['gd']*.45
        band(cur[0],a,n1,n1,v,v+g);band(a,b,rad(c),rad(c),v+g,v+g+w*.72);band(b,e,n2,n2,v+g+w*.72,v+2*g+w*.72);v+=2*g+w*.72;cur=(e,c-w/2)
    Pin=ring(P[kP][0],-P[kP][1],t);to(-S['Px'],Pin);vQ=v+seglen(kP,kS1)+seglen(kS1,kS2)+seglen(kS2,kQ);Qin=ring(P[kQ][0],-P[kQ][1],t);shoulder(-1,Qin,Pin,vQ,S.get('inner_slots',True))
    inn=[I.new(.25),I.new(.25)];prev=(Qin,N3((nr[kQ][0],-nr[kQ][1]),t),0.);L=0
    for k in (2,):
        ids=ring(P[k][0],-P[k][1],t);n=N3((nr[k][0],-nr[k][1]),t);L2=L+.03
        quads(M,prev[0],ids,prev[1],n,np.stack([cs*.33,np.full(NC+1,L)],-1),np.stack([cs*.33,np.full(NC+1,L2)],-1),lambda i:inn[int(i>=NC//2)]);prev=(ids,n);L=L2
    return M
# ---------- 轮辋
RIM=dict(
 sedan=dict(n=100,F=[(.050,.0800),(.095,.0820),(.16,.0915),(.225,.1055),(.270,.1135)],rw=.2620,rf=.2700,lip=[(.2718,.1146),(.2766,.1202),(.2796,.1218),(.2828,.1210),(.2850,.1182),(.2838,.1080)],rl=.2852,cap=.0545,pcd=.0732,bolt=.0118,barrel=[(.2630,.0980),(.2560,.055),(.2470,.008),(.2470,-.050),(.2600,-.118)],thick=.030),
 suv=dict(n=120,F=[(.035,.0700),(.085,.0735),(.13,.0880),(.19,.1045),(.2550,.1130)],rw=.2440,rf=.2560,lip=[(.2585,.1156),(.2640,.1222),(.2670,.1240),(.2700,.1232),(.2723,.1200),(.2712,.1100)],rl=.2725,cap=.0340,pcd=.0600,bolt=.0145,barrel=[(.2450,.0920),(.2360,.050),(.2325,.010),(.2325,-.050),(.2380,-.100),(.2500,-.118)],thick=.046),
 sport=dict(n=98,F=[(.028,.0340),(.075,.0350),(.115,.0450),(.165,.0690),(.215,.0940),(.268,.1140)],rw=.2625,rf=.2705,lip=[(.2722,.1160),(.2766,.1212),(.2794,.1227),(.2824,.1220),(.2846,.1192),(.2832,.1090)],rl=.2848,cap=.0290,pcd=.0580,bolt=.0132,barrel=[(.2634,.0980),(.2560,.050),(.2510,.0),(.2510,-.060),(.2550,-.105),(.2650,-.120)],thick=.026),
)
def rot(p,a): p=np.atleast_2d(p);c,s=math.cos(a),math.sin(a);return np.stack([p[:,0]*c+p[:,1]*s,-p[:,0]*s+p[:,1]*c],-1)     # 局部 (横向,径向) -> (y,z)，顺时针转 a
def ccw(edges):
    """按 edges 顺序取线段中点判断绕向"""
    q=[(np.array(e[1])+np.array(e[2]))/2 if e[0]=='L' else None for e in edges];return q
def xline(p,d,q,e): t=np.linalg.solve(np.stack([d,-e],1),q-p);return p+d*t[0]
def rim(name,S,I):
    M=Mesh('rim');G=RIM[name];f=spline(*zip(*G['F']));Fr=lambda p:f(np.linalg.norm(p,axis=1));Sf=Surf(Fr);n=G['n'];tn=np.arange(n)*TAU/n
    face=I.new(1,True);cap_i=I.new(1,True);wins=[];WS=.5
    def ringrow(r): p=pol(np.full(n,r),tn);q=Sf.pos(p);return M.add(q),p,Sf.nor(p),p
    def window(edges,radii,spec,ang,kf=4,seg=.05,arcseg=.04,cls=1,wcls=0,floor=False,fcls=0,walls=WS):
        P,m=outline(edges,radii,kf,seg,arcseg);P=rot(P,ang);m=rot(m,ang);wi=None if 'deep' in spec else I.new(walls)
        r=loops(M,Sf,P,m,spec,face,wi,cls,wcls,floor,fcls);wins.append((r[0][0],P-m*spec.get('cw',0),r[0][1],r[0][2]))
    back=lambda r:f(r)-G['thick']*np.clip(1.25-.5*np.abs(r-.1)/.16,.7,1.25)
    rw=G['rw'];L=lambda a,b:('L',np.array(a,float),np.array(b,float))
    if name=='sedan':
        k=10;A=TAU/k;w0,w1=.0135,.0112;a=np.array([w0,.10]);b=np.array([w1,.259])   # 辐条右侧边
        l=lambda p:p*[-1,1];q=lambda p:rot(p,A)[0]
        E=[('I',.0965),L(q(l(a)),q(l(b))),('C',rw),L(b,a)]
        for i in range(k):
            window(E,[.0125,.0125,.0135,.0135],dict(cw=.0036,ct=11,b=.0013,sh=.0040,sd=.0046,b2=.0016,back=back),i*A,4,.085,.055)
            g=.0036;window([L((g,.112),(g*.9,.246)),L((g*.9,.246),(-g*.9,.246)),L((-g*.9,.246),(-g,.112)),L((-g,.112),(g,.112))],[.0034,.0031,.0031,.0034],dict(b2=.0008,deep=.0050,slope=.0007),i*A,2,.080,floor=True)
        for i in range(k):   # 后层细辐：六点截面放样
            a0=(i+.5)*A;wi=I.new(WS);rows=[];sec=np.linspace(.082,.2640,3)
            for r in sec:
                w=.0066+.0016*((r-.17)/.09)**2;xf=f(r)-.0150;h=[(-w-.0008,-.022),(-w,-.0022),(-w+.0022,0),(w-.0022,0),(w,-.0022),(w+.0008,-.022)]
                nn=[(-1,0),(-1,0),(0,1),(0,1),(1,0),(1,0)];p=rot([(q[0],r) for q in h],a0);sl=f(r,1);rows.append((M.add([(xf+q[1],y,z) for q,(y,z) in zip(h,p)]),[np.array([c[1],*(rot([c[0],-sl*c[1]],a0)[0])]) for c in nn],r))
            sv=[0,.020,.0231,.0360,.0391,.0591]
            for u,w in zip(rows,rows[1:]):
                for j in range(5): M.face([u[0][j],u[0][j+1],w[0][j+1],w[0][j]],[unit(u[1][j]),unit(u[1][j+1]),unit(w[1][j+1]),unit(w[1][j])],[(u[2],sv[j]),(u[2],sv[j+1]),(w[2],sv[j+1]),(w[2],sv[j])],wi,0)
    elif name=='suv':
        k=5;A=TAU/k;a,b=np.array([.0365,.098]),np.array([.0490,.238]);l=lambda p:p*[-1,1];q=lambda p:rot(p,A)[0]
        E=[('I',.1035),L(q(l(a)),q(l(b))),('C',rw),L(b,a)]
        for i in range(k):
            window(E,[.0170,.0170,.0260,.0260],dict(cw=.0065,ct=20,b=.0020,sh=.0070,sd=.0066,b2=.0026,back=back),i*A,5,.075,.040)
            c,d=np.array([.0088,.106]),np.array([.0215,.232]);window([L(c,d),L(d,l(d)),L(l(d),l(c)),L(l(c),c)],[.0084,.0140,.0140,.0084],dict(cw=.0060,ct=18,b=.0018,sh=.0036,sd=.0044,b2=.0020,back=back),i*A,4,.075)
    else:
        k=7;A=TAU/k;h=A/4;e0=pol(.265,h);K=np.array([0,.150]);d=unit(e0-K);nr_=np.array([d[1],-d[0]]);l=lambda p:p*[-1,1];q=lambda p:rot(p,A)[0]
        t0,t1=np.array([.0165,.080]),np.array([.0132,.150]);kn=xline(t0,t1-t0,K+nr_*.0102,d);en=e0+nr_*.0092
        E=[('I',.0815),L(q(l(t0)),q(l(kn))),L(q(l(kn)),q(l(en))),('C',rw),L(en,kn),L(kn,t0)]
        ap=xline(K-nr_*.0092,d,np.array([0,0.]),np.array([0,1.]));ei=e0-nr_*.0086
        for i in range(k):
            window(E,[.0110,.0110,.0500,.0120,.0120,.0500],dict(cw=.0046,ct=16,b=.0013,sh=.0050,sd=.0064,b2=.0016,back=back),i*A,4,.085,.060)
            window([L(ap,ei),('C',rw),L(l(ei),ap)],[.0085,.0110,.0110],dict(cw=.0042,ct=16,b=.0013,sh=.0032,sd=.0046,b2=.0014,back=back),i*A,4,.085,.060)
            g=.0042;window([L((g*1.15,.0905),(g,.143)),L((g,.143),(-g,.143)),L((-g,.143),(-g*1.15,.0905)),L((-g*1.15,.0905),(g*1.15,.0905))],[.0044,.0038,.0038,.0044],dict(b2=.0008,deep=.0055,slope=.0010),i*A,2,.06,floor=True)
    # 螺栓孔 + 螺栓
    nb=18
    for i in range(5):
        a=(i+(.5 if name!='suv' else 0))*TAU/5+({'sedan':0,'suv':.0,'sport':0}[name]);c=pol(G['pcd'],a);an=-np.arange(nb)*TAU/nb;P=c+np.stack([np.cos(-an),np.sin(-an)],-1)*G['bolt'];m=unit(c-P)
        r=loops(M,Sf,P,m,dict(b2=.0014,deep=.0110,slope=.0012),face,None,1,0,True,0);wins.append((r[0][0],P,r[0][1],r[0][2]));x0=float(f(G['pcd']))
        bi=I.new(1);bs=I.new(.7);R6=.0098;t6=np.arange(6)*TAU/6+a
        def rr(r,x): return M.add([(x,c[0]+r*math.sin(b),c[1]+r*math.cos(b)) for b in t6])
        base,top,tp,rec=rr(R6,x0-.0112),rr(R6,x0-.0020),rr(R6-.0016,x0-.0008),rr(.0045,x0-.0004);cen=M.add([(x0-.0004,*c)])
        for j in range(6):
            j2=(j+1)%6;b=(t6[j]+(TAU if False else 0)+t6[j]+TAU/6)/2;nn=np.array([0,math.sin(b),math.cos(b)]);ux=lambda r,j:(r*math.sin(t6[0]+j*TAU/6),r*math.cos(t6[0]+j*TAU/6));X=np.array([1.,0,0]);nc=unit(nn+X)
            M.face([base[j],base[j2],top[j2],top[j]],[nn]*4,[(j*R6,0),((j+1)*R6,0),((j+1)*R6,.0092),(j*R6,.0092)],bs,2)
            M.face([top[j],top[j2],tp[j2],tp[j]],[nc]*4,[ux(R6,j),ux(R6,j+1),ux(R6-.0016,j+1),ux(R6-.0016,j)],bi,2);M.face([tp[j],tp[j2],rec[j2],rec[j]],[X]*4,[ux(R6-.0016,j),ux(R6-.0016,j+1),ux(.0045,j+1),ux(.0045,j)],bi,2);M.face([rec[j],rec[j2],cen[0]],[X]*3,[ux(.0045,j),ux(.0045,j+1),(0,0)],bi,2)
    # 正面板
    rf=ringrow(G['rf']);nc=40;rc=G['cap']+.0022;nc=40;tc=np.arange(nc)*TAU/nc;pc=pol(np.full(nc,rc),tc);ic=(M.add(Sf.pos(pc)),pc,Sf.nor(pc),pc)
    ex=[]
    if name=='sedan': ex=[pol(.0890,(i+.5)*TAU/20) for i in range(20)]
    elif name=='suv': ex=[pol(.092,i*TAU/5+s*.16) for i in range(5) for s in(-1,1)]
    else: ex=[pol(.0755,(i+.5)*TAU/14) for i in range(14)]
    ex=[p for p in ex if not any(inpoly(w[1],p) or np.min(np.linalg.norm(w[1]-p,axis=1))<.003 for w in wins)]
    E_=None
    if ex: ex=np.array(ex);E_=(M.add(Sf.pos(ex)),ex,Sf.nor(ex),ex)
    fill(M,*rf[:3],rf[3],face,1,[ic]+wins,extra=E_)
    # 唇边
    lp=[(G['rf'],float(f(G['rf'])))]+G['lip'];pr=autoprof(lp);pr=[(r,x,(nr if x_ else nr)) for (r,x,nr),x_ in zip(pr,lp)];sl=float(f(G['rf'],1));pr[0]=(*pr[0][:2],(-sl,1.));pr=[(r,x,(-a[0],-a[1]) if i and a[1]<0 and i<5 or (i>=5 and a[0]<0) else a) for i,(r,x,a) in enumerate(pr)]
    P0=np.array(lp);q=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P0,axis=0),axis=1))]);rho=[p[0] for p in lp[:-1]]+[lp[-2][0]+.0010]
    R=revolve(M,pr,n,face,'planar',1,rho=rho)
    # 与面板共用外环：把面板外环顶点合并（位置相同，后面统一焊接）
    # 中心盖沉槽 + 盖
    xc=float(f(rc));cr=G['cap']
    revolve(M,[(rc,xc,(-float(f(rc,1)),1)),(rc-.0006,xc-.0008,(-1,.6)),(rc-.0010,xc-.0060,(-1,0))],nc,cap_i,'planar',0,rho=[rc,rc-.0006,rc-.0012])
    if name=='sedan': pp=beveled([(cr,xc-.0050),(cr,xc+.0012),(cr-.0014,xc+.0026),(cr-.0085,xc+.0032),(cr-.0098,xc+.0020),(cr-.0108,xc+.0020),(cr-.0122,xc+.0034)],(0,1))+[(cr*.45,xc+.0052,(.10,1)),(0,xc+.0060,(0,1))]
    elif name=='suv': pp=beveled([(cr,xc-.0050),(cr,xc+.0050),(cr-.0024,xc+.0074),(cr-.0085,xc+.0074),(cr-.0098,xc+.0060)],(0,1))+[(cr*.40,xc+.0060,(0,1)),(0,xc+.0060,(0,1))]
    else: pp=beveled([(cr,xc-.0050),(cr,xc+.0018),(cr-.0014,xc+.0032),(cr-.0050,xc+.0032),(cr-.0062,xc+.0020)],(0,1))+[(cr*.40,xc+.0032,(.08,1)),(0,xc+.0036,(0,1))]
    revolve(M,pp,nc,cap_i,'planar',2,rho=[cr-.0009+(-.0009*(i>0)) if i<2 else p[0]-.0012 if p[0]>.01 else p[0] for i,p in enumerate(pp)])
    # 内筒
    nbz=36 if name=='sedan' else 42;B=G['barrel'];bi=[I.new(.4),I.new(.4)];pr=autoprof(B);pr=[(r,x,a if a[0]<0 else (-a[0],-a[1])) for r,x,a in pr];revolve(M,pr,nbz,bi,'strip',0,split=2,rref=.25)
    # 气门嘴
    va={'sedan':TAU*.05+.09,'suv':TAU*.1,'sport':TAU/14}[name]
    vi=I.new(.8);r0=G['rw']+.0012;ax=unit([.62,-.78]);o=np.array([float(f(rw))-.026,r0])   # (x,r)
    if name!='sedan': o[0]-=.004
    pr=[(.0068,-.004),(.0062,.006),(.0042,.009),(.0040,.021),(.0050,.0215),(.0050,.031),(.0038,.0325),(0,.0325)];pb=beveled(pr,(1,.2));m=8;prev=None;bx=np.array([.78,.62]);s=0
    for i,(r,h_,nn) in enumerate(pb):
        ids=[];ns=[];uv=[]
        for j in range(m+1):
            b=j*TAU/m;u_,w_=math.cos(b),math.sin(b);cxr=o+ax*h_+bx*r*u_;lat=r*w_;p=rot([lat,cxr[1]],va)[0];ids.append((cxr[0],p[0],p[1]));d=ax*nn[1]+bx*nn[0]*u_;pn=rot([nn[0]*w_,d[1]],va)[0];ns.append((d[0],pn[0],pn[1]));uv.append((b*.005,s))
        s+=0 if i+1>=len(pb) else math.hypot(pb[i+1][0]-r,pb[i+1][1]-h_)
        v=M.add(ids[:-1]);cur=(list(v)+[v[0]],unit(ns),uv)
        if prev:
            for j in range(m): 
                q=[prev[0][j],prev[0][j+1],cur[0][j+1],cur[0][j]];nq=[prev[1][j],prev[1][j+1],cur[1][j+1],cur[1][j]];uq=[prev[2][j],prev[2][j+1],cur[2][j+1],cur[2][j]]
                if i==len(pb)-1: q,nq,uq=q[:3],nq[:3],uq[:3]
                M.face(q,nq,uq,vi,3 if i<3 else 2)
        prev=cur
    return M
# ---------- 刹车
BRK=dict(
 sedan=dict(r=.190,ri=.112,x=-.004,t=.032,hat=.088,hatx=.038,cal=(.128,.2310,.098,.034),shx=-.070,n=48),
 suv=dict(r=.182,ri=.108,x=-.004,t=.034,hat=.086,hatx=.030,cal=(.1500,.2060,.102,.022),shx=-.072,n=60),
 sport=dict(r=.202,ri=.122,x=-.030,t=.036,hat=.092,hatx=.004,cal=(.1680,.2270,.128,.004),shx=-.092,n=56),
)
def brake(name,S,I):
    M=Mesh('brake');B=BRK[name];x,t,r,ri=B['x'],B['t'],B['r'],B['ri'];n=B['n'];tn=np.arange(n)*TAU/n;X=lambda m:np.tile([1.,0,0],(m,1))
    di=I.new(.62);wins=[];Sf=Surf(lambda p:np.full(len(p),x))
    if name=='sport':   # 碳陶盘：打孔（真几何，带孔壁）
        for i in range(12):
            for j,(rr,da) in enumerate([(.133,.0),(.148,.115),(.163,.235),(.177,.355),(.191,.06)]):
                a=i*TAU/12+da;c=pol(rr,a);b=np.arange(8)*TAU/8;P=c+np.stack([np.cos(b),np.sin(b)],-1)*.0034;ids=M.add(Sf.pos(P));Q_=c+(P-c)*1.08;ids2=M.add(Sf.pos(Q_)-[.0030,0,0]);wins.append((ids,P,X(8),P));M.face(list(ids2),X(8),c+(P-c)*.8,di,3)
    else:               # 弧形划线槽
        k=8 if name=='sedan' else 6
        for i in range(k):
            pts=[];T_=[];q=np.linspace(0,1,4);cu=lambda s:pol(ri+.008+(r-ri-.017)*s,i*TAU/k+.30*s-.05*s*s);w=.0013
            L=[cu(s) for s in q];dd=[unit(cu(s+.01)-cu(s-.01)) for s in q];nn=[np.array([-e[1],e[0]]) for e in dd];P=np.array([a+b*w for a,b in zip(L,nn)]+[a-b*w for a,b in zip(L[::-1],nn[::-1])])
            if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(P,np.roll(P,-1,0)))<0: P=P[::-1]
            m_=unit(np.array([(L[min(range(4),key=lambda j:np.linalg.norm(L[j]-p))]-p) for p in P]));ids=M.add(Sf.pos(P));c_=P+m_*w*.75;ids2=M.add(Sf.pos(c_)-[.0016,0,0]);wins.append((ids,P,X(8),P));N=unit(np.concatenate([np.full((8,1),.6),m_],1))
            quads(M,ids,ids2,N,N,np.vstack([P,P[:1]]),np.vstack([c_,c_[:1]]),di,3)
            for a,b,c,d in ((0,1,6,7),(1,2,5,6),(2,3,4,5)): M.face([ids2[a],ids2[b],ids2[c],ids2[d]],X(4),[c_[a],c_[b],c_[c],c_[d]],di,3)
    p=pol(np.full(n,r-.0012),tn);o=(M.add(Sf.pos(p)),p,X(n),p);p2=pol(np.full(n,ri),tn);i_=(M.add(Sf.pos(p2)),p2,X(n),p2)
    mr=(r+ri)/2;fill(M,*o[:3],o[3],di,1,[i_]+wins)
    e1=[I.new(.4),I.new(.4)];g=t*.30
    revolve(M,[(r-.0012,x,(0,1)),(r,x-.0012,(1,0)),(r,x-g,(1,0)),(r,x-g,(0,-1)),(r-.010,x-g-.001,(0,-1)),(r-.010,x-g-.001,(1,0)),(r-.010,x-t,(1,0))],n,e1,'strip',0,split=2,rref=.2)
    # 盘帽：沉台 + 铆扣/螺钉
    h,hx=B['hat'],B['hatx'];hi=I.new(.55);hp=beveled([(ri,x),(ri-.0015,x-.0035),(h+.012,x-.0035),(h+.004,x+.0030),(h,hx-.004),(h-.005,hx),(.030,hx)],(0,1));hp=[(ri,x,(-1,.3))]+hp[1:]
    s=np.concatenate([[0],np.cumsum([math.hypot(a[0]-b[0],a[1]-b[1]) for a,b in zip(hp,hp[1:])])]);rho=[ri-q for q in s*.90] if ri-s[-1]*.90>.004 else [ri*(1-.93*q/s[-1]) for q in s]
    revolve(M,hp,n//2,hi,'planar',0,rho=rho)
    nbob=10 if name=='sport' else 5;bo=I.new(.5)
    for i in range(nbob):
        a=(i+.5)*TAU/nbob;rr=(ri+h)/2+.004 if name=='sport' else h*.72;c=pol(rr,a);xx=x-.0035 if name=='sport' else hx;R=.0060;m=6;b=np.arange(m)*TAU/m;P=np.stack([np.cos(b),np.sin(b)],-1);lo,hi_,ce=M.add([(xx,*(c+q*R)) for q in P]),M.add([(xx+.0035,*(c+q*R*.85)) for q in P]),M.add([(xx+.0035,*c)])
        off=np.array([(i%5)*.016,(i//5)*.016])
        for j in range(m):
            k=(j+1)%m;nn=np.array([.3,*unit(P[j]+P[k])]);M.face([lo[j],lo[k],hi_[k],hi_[j]],[nn]*4,[off+P[j]*R,off+P[k]*R,off+P[k]*R*.7,off+P[j]*R*.7],bo,2);M.face([hi_[j],hi_[k],ce[0]],X(3),[off+P[j]*R*.7,off+P[k]*R*.7,off],bo,2)
    # 挡尘板：封住后方，避免从辐条间看穿
    si=[I.new(.18),I.new(.18)];bl=sorted((b[1],b[0]) for b in RIM[name]['barrel']);rb=float(np.interp(B['shx']-.008,*zip(*bl)))+.0008
    revolve(M,[(.100,B['shx']-.006,(0,1)),(rb,B['shx']-.008,(.2,1))],{'sedan':36}.get(name,42),si,'strip',3,split=2,rref=.15)
    return M
def caliper(name,S,I):
    """中心在 +Y（th=90°），上下对称：右侧车轮或前/后轮需要换到另一侧时，绕 X 轴转 180° 即可"""
    M=Mesh('caliper');ri,ro,sp,xf=BRK[name]['cal'];B=BRK[name];r0=.2;mp=lambda p:pol(np.atleast_2d(p)[:,1],math.pi/2+np.atleast_2d(p)[:,0]/r0)
    k=.10;Sf=Surf(lambda p:xf+k*(p[:,1]-ri),mp);fi=I.new(.85);wi=I.new(.45);uvm=lambda p,q:p.copy()
    six=name=='sport';slim=name!='sedan';H=ro-ri
    C=[(-sp,ro-H*.24),(-sp*.76,ro),(sp*.76,ro),(sp,ro-H*.24),(sp*.97,ri+H*.36),(sp*.66,ri),(-sp*.66,ri),(-sp*.97,ri+H*.36)]
    P,m=poly(C,[.012,.030,.030,.012,.014,.026,.026,.014] if not slim else [.010,.026,.026,.010,.010,.018,.018,.010],3,.035);m=-m
    r=loops(M,Sf,P,m,dict(b=.0016,sh=.0060,sd=.0062,b2=.0022,back=B['x']-B['t']-.030),fi,wi,1,1,uvmap=uvm);hol=[]
    def boss(c,R,dp,n,fl=1,cls=1,sl=None):
        b=np.arange(n)*TAU/n;Q=np.array(c)+np.stack([np.cos(b),np.sin(b)],-1)*R;mm=unit(np.array(c)-Q);sp_=dict(deep=dp,b2=.0010) ;w=loops(M,Sf,Q,mm,sp_,fi,None,cls,cls,True,fl,uvmap=uvm);hol.append((w[0][0],Q,w[0][1],w[0][2]))
    qm=ri+H*.42
    if six: L=[(-sp*.52,.0128),(0,.0116),(sp*.52,.0128)]
    elif slim: L=[(-sp*.36,.0126),(sp*.36,.0126)]
    else: L=[(-sp*.36,.0215),(sp*.36,.0215)]
    for s,R in L: boss((s,qm),R,-.0045,16)
    for s in (-1,1): boss((s*sp*.83,ri+H*.56),.0062 if not slim else .0054,.0045,8,2)
    # 顶部横向减重凹槽
    zz=ro-H*.17;W=sp*.50;g=.0055 if not slim else .0036
    Q,mm=poly([(-W,zz-g),(W,zz-g),(W,zz+g),(-W,zz+g)],[.0052 if not slim else .0034]*4,2,.05);w=loops(M,Sf,Q,mm,dict(b2=.0012,deep=.0040,slope=.0014),fi,None,1,1,True,3,uvmap=uvm);hol.append((w[0][0],Q,w[0][1],w[0][2]))
    fill(M,r[0][0],P,r[0][1],r[0][2],fi,1,hol)
    # 连通油管 + 两端放气螺钉
    ti=I.new(.5);ns=8;m6=6;prev=None;q=np.linspace(-1,1,ns)
    for i,s in enumerate(q):
        a=s*sp*.80;rr=ri+H*(.02 if abs(s)<.8 else .22);pp=np.array([a,rr-.0055]);xx=Sf.F(np.array([[a,ri+.02]]))[0]-(.012 if abs(s)<.95 else .020);ce=mp(pp)[0];rd=unit(ce);b=np.arange(m6+1)*TAU/m6;R=.0032
        N=np.stack([np.cos(b),np.sin(b)*rd[0],np.sin(b)*rd[1]],-1);ids=M.add(np.array([xx,*ce])+N[:-1]*R);cur=(list(ids)+[ids[0]],N,[(a,z*R) for z in b])
        if prev:
            for j in range(m6): M.face([prev[0][j],prev[0][j+1],cur[0][j+1],cur[0][j]],[prev[1][j],prev[1][j+1],cur[1][j+1],cur[1][j]],[prev[2][j],prev[2][j+1],cur[2][j+1],cur[2][j]],ti,2)
        prev=cur
    for s in (-1,1):
        bi=I.new(.6);c=np.array([s*sp*.74,ro]);prev=None;d2=unit(mp(c)[0]);ce=mp(c)[0];tg=np.array([-d2[1],d2[0]]);xx=xf-.012;v=0
        for i,(R,h) in enumerate([(.0050,-.004),(.0050,.0030),(.0032,.0034),(.0030,.0062),(0,.0066)]):
            b=np.arange(7)*TAU/6;N=np.stack([np.cos(b),np.sin(b)*tg[0],np.sin(b)*tg[1]],-1);ids=M.add(np.array([xx,*(ce+d2*h)])+N[:-1]*R);cur=(list(ids)+[ids[0]],N if i<4 else np.tile([0,*d2],(7,1)),[(z*.005,v) for z in b]);v+=.005
            if prev:
                for j in range(6):
                    q=[prev[0][j],prev[0][j+1],cur[0][j+1],cur[0][j]];e=3 if i==4 else 4;M.face(q[:e],[prev[1][j],prev[1][j+1],cur[1][j+1],cur[1][j]][:e],[prev[2][j],prev[2][j+1],cur[2][j+1],cur[2][j]][:e],bi,2)
            prev=cur
    # 摩擦片背板：从卡钳两端露出一点
    pi=I.new(.4)
    for s in (-1,1):
        x0,x1=B['x']+.0005,B['x']+.016;c=[(s*sp*.90,ri+.012),(s*(sp+.008),ri+.018),(s*(sp+.008),B['r']-.006),(s*sp*.90,B['r']-.002)];q=mp(np.array(c));a,b=M.add([(x1,*p) for p in q]),M.add([(x0,*p) for p in q]);o=np.array([s*.1,0])
        M.face(list(a),np.tile([1.,0,0],(4,1)),[np.array(p)*.5+o*.2 for p in c],pi,3)
        for i,j in ((0,1),(1,2),(2,3)): e=q[j]-q[i];nn=np.array([0,*unit([e[1],-e[0]])]);nn*=np.sign(nn[1:]@((q[i]+q[j])/2-q.mean(0)));M.face([a[i],a[j],b[j],b[i]],[nn]*4,[(i*.03+.2*(s>0),.3),(i*.03+.028+.2*(s>0),.3),(i*.03+.028+.2*(s>0),.31),(i*.03+.2*(s>0),.31)],pi,3)
    return M
# ---------- UV 排布：正面大圆盘固定，其余岛栅格贪心（自动钻进圆盘四角和辐条窗口）
def pack(Ms,I,G=512,mar=2):
    n=len(I.d);T=[[] for _ in range(n)]
    for M in Ms:
        for u,i in zip(M.uv,M.isl):
            for k in range(1,len(u)-1): T[i].append((u[0],u[k],u[k+1]))
    T=[np.array(t) if t else None for t in T];pins=[i for i in range(n) if I.d[i][1] and T[i] is not None];oth=[i for i in range(n) if not I.d[i][1] and T[i] is not None]
    R=max(np.linalg.norm(T[i].reshape(-1,2),axis=1).max() for i in pins)
    def raster(t,w,h):
        m=np.zeros((h,w),bool)
        for a,b,c in t:
            x0,y0=np.floor(np.minimum(np.minimum(a,b),c)-.5).astype(int);x1,y1=np.ceil(np.maximum(np.maximum(a,b),c)+.5).astype(int);x0=max(x0,0);y0=max(y0,0);x1=min(x1,w);y1=min(y1,h)
            if x1<=x0 or y1<=y0: continue
            X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5);ok=np.ones(X.shape,bool);ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);s=1 if ar>=0 else -1
            for p,q in ((a,b),(b,c),(c,a)): e=q-p;L=math.hypot(*e)+1e-12;ok&=(s*(e[0]*(Y-p[1])-e[1]*(X-p[0]))/L>=-.75)
            m[y0:y1,x0:x1]|=ok
        return m
    def dil(m,k):
        for _ in range(k): m=m|np.roll(m,1,0)|np.roll(m,-1,0)|np.roll(m,1,1)|np.roll(m,-1,1)
        return m
    def attempt(disc,k):
        s0=disc/(2*R);c=np.array([R*s0+mar/G,1-R*s0-mar/G]);occ=np.zeros((G,G),bool);xf={}
        for i in pins: occ|=raster((T[i]*s0+c)*G,G,G);xf[i]=(np.eye(2)*s0,c)
        occ=dil(occ,mar);occ[:1]=occ[-1:]=True;occ[:,:1]=occ[:,-1:]=True;L=[]
        for i in oth:
            t=T[i]*s0*k*I.d[i][0];lo=t.reshape(-1,2).min(0);sz=t.reshape(-1,2).max(0)-lo;L.append((sz[0]*sz[1],max(sz),i,lo,sz))
        L.sort(key=lambda a:-a[1]*(a[0]**.25))
        for _,_,i,lo,sz in L:
            best=None
            for r in (0,1):
                if r and max(sz)/max(min(sz),1e-9)<1.15: continue
                A=np.array([[0,-1],[1,0]]) if r else np.eye(2);A=A*s0*k*I.d[i][0];t=T[i]@A.T;l=t.reshape(-1,2).min(0);t=t-l;h=t.reshape(-1,2).max(0)*G;w_,h_=int(math.ceil(h[0]))+2,int(math.ceil(h[1]))+2
                if w_>=G or h_>=G: continue
                m=raster(t*G+1,w_,h_);F=np.fft.irfft2(np.fft.rfft2(occ.astype(np.float32))*np.conj(np.fft.rfft2(m.astype(np.float32),(G,G))),(G,G));fr=F<.5;fr[G-h_:]=False;fr[:,G-w_:]=False
                if not fr.any(): continue
                Y,X=np.nonzero(fr);sc=np.minimum(Y+h_*1.,X*1.+w_)*0+(G-X-w_)*.0+ (Y+h_)*1.0+(G-X)*.35;j=np.argmin(sc)
                if best is None or sc[j]<best[0]: best=(sc[j],X[j],Y[j],A,l,m)
            if best is None: return None
            _,x,y,A,l,m=best;p=np.zeros((G,G),bool);p[y:y+m.shape[0],x:x+m.shape[1]]=m;occ|=dil(p,mar);xf[i]=(A,np.array([(x+1)/G,(y+1)/G])-l)
        return xf,s0
    disc=.735;lo,hi,best=.3,1.6,None
    while best is None:
        lo,hi=.3,1.6
        for _ in range(7):
            k=(lo+hi)/2;r=attempt(disc,k)
            if r: best=(*r,k,disc);lo=k
            else: hi=k
        if best is None: disc-=.03
    print('LOG pack disc',best[3],'k',round(best[2],3),'px/m@512 disc',round(best[1]*512),flush=True);return best[0]
def build(name,out):
    import bpy
    S=dict(SPEC[name]);S['rl']=RIM[name]['rl'];S['inner_slots']=name=='suv';I=Isl();Ms=[tyre(S,I),rim(name,S,I),brake(name,S,I),caliper(name,S,I)];xf=pack(Ms,I)
    bpy.ops.wm.read_factory_settings(use_empty=True);tot={}
    for M in Ms:
        V=np.array(M.v);key=np.round(V*2e5).astype(np.int64);_,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.reshape(-1);F=[];keep=[]
        for i,f in enumerate(M.f):
            g=[int(inv[k]) for k in f]
            if len(set(g))==len(g): F.append(g);keep.append(i)
        u_=np.unique(np.concatenate(F));rm=np.zeros(len(first),int);rm[u_]=np.arange(len(u_));F=[[int(rm[k]) for k in f] for f in F]
        me=bpy.data.meshes.new(f'wheel__{M.name}');me.from_pydata(V[first][u_].tolist(),[],F);me.update()
        if len(me.polygons)!=len(F): raise SystemExit('面数不符')
        uv=me.uv_layers.new(name='uv1');L=[];U=[]
        for i in keep: A,b=xf[M.isl[i]];U.append(M.uv[i]@A.T+b);L.append(unit(M.n[i]))
        uv.data.foreach_set('uv',np.concatenate(U).ravel().astype(np.float32));at=me.attributes.new('cls','INT','FACE');at.data.foreach_set('value',[M.cls[i] for i in keep])
        ca=me.color_attributes.new('part','BYTE_COLOR','CORNER');ca.data.foreach_set('color',np.concatenate([np.tile([float(M.cls[i]==1),float(M.cls[i]==2),float(M.cls[i]==3),1.],(len(f),1)) for i,f in zip(keep,F)]).ravel().astype(np.float32));used=np.zeros(len(me.vertices),bool);used[[k for f in F for k in f]]=True
        me.polygons.foreach_set('use_smooth',[True]*len(F));me.normals_split_custom_set(np.concatenate(L).tolist())
        mt=bpy.data.materials.new(M.name);mt.use_nodes=True;b=mt.node_tree.nodes['Principled BSDF'];c,me_,ro={'rubber':((.018,)*3,0,.72),'rim':((.55,.56,.58),1,.24),'brake':((.32,)*3,1,.35),'caliper':((.45,.02,.015),0,.25)}[M.name];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Metallic'].default_value=me_;b.inputs['Roughness'].default_value=ro
        me.materials.append(mt);o=bpy.data.objects.new(me.name,me);bpy.context.scene.collection.objects.link(o);tot[M.name]=sum(len(f)-2 for f in F)
        if not used.all():
            import bmesh;print('LOG loose verts',M.name,(~used).sum())
    tot['total']=sum(tot.values());print('LOG tris',name,tot,flush=True)
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=f'{out}/wheel.blend',compress=True)
    B=S['bead'];meta=dict(name=name,radius=S['R'],width=S['W'],rim_lip_radius=S['rl'],r_bead=S['rb'],r_shoulder=S['Q'][0],tread_width=round(2*S['Q'][1],4),tread_repeat=S['rep'],pitches=S['rep']*len(S['tile']),
      tyre_h=dict(base=.5,range_mm=1.25,note='h_mm=(g-0.5)*2.5；u=fract(atan2(y,z)/2pi)，v=(r-r_bead)/(r_shoulder-r_bead)，图像上边=胎肩'),tread_h=dict(depth_mm=round(S['gd']*1000,1),note='1=胎面 0=沟底；u=fract(atan2(y,z)/2pi*tread_repeat)，v=x/tread_width+0.5，图像上边=外侧(+X)'),
      tris=tot,rotor_radius=BRK[name]['r'],caliper=dict(center_deg=90,note='中心在 +Y；绕 X 轴转 180° 可换到 -Y 侧（上下对称），不随轮转'),size=f"{S['size']} {S['load']}",part_attr='corner 颜色属性 part：R=车削/摩擦/卡钳漆面 G=紧固件与中心盖 B=黑色件与盘孔；wheel_id 贴图为同内容低清版',tyre_name=f"{S['brand']} {S['model']}")
    json.dump(meta,open(f'{out}/meta.json','w'),ensure_ascii=False,indent=1)
def gpu(sc):
    import bpy
    sc.render.engine='CYCLES';p=bpy.context.preferences.addons['cycles'].preferences
    try:
        p.compute_device_type='METAL';p.get_devices()
        for d in p.devices: d.use=True
        sc.cycles.device='GPU'
    except Exception as e: print('LOG cpu',e)
def bake(name,out):
    import bpy
    bpy.ops.wm.open_mainfile(filepath=f'{out}/wheel.blend');sc=bpy.context.scene;gpu(sc);O=[o for o in bpy.data.objects if o.type=='MESH']
    w=bpy.data.worlds.new('w');sc.world=w;w.light_settings.distance=.16
    for o in O: o.select_set(True)
    bpy.context.view_layer.objects.active=O[0];sc.render.bake.margin=2;sc.render.bake.margin_type='EXTEND'
    D={o.name.split('__')[1]:o for o in O};R_=1024;T={}
    for o in O: nt=o.data.materials[0].node_tree;n=nt.nodes.new('ShaderNodeTexImage');nt.nodes.active=n;T[o]=n
    def go(objs,typ,spp,name_):
        im=bpy.data.images.new(name_,R_,R_,alpha=True,float_buffer=True);im.generated_color=(0,0,0,0);im.colorspace_settings.name='Non-Color'
        for o in O: o.select_set(o in objs);T[o].image=im
        bpy.context.view_layer.objects.active=objs[0];sc.cycles.samples=spp;bpy.ops.object.bake(type=typ);q=np.zeros(R_*R_*4,np.float32);im.pixels.foreach_get(q);return q.reshape(R_,R_,4)
    def save(q,kind):
        im=bpy.data.images.new(kind,R_,R_,alpha=False);im.colorspace_settings.name='Non-Color';q=q.copy();q[...,3]=1;im.pixels.foreach_set(q.ravel());im.filepath_raw=f'{out}/{kind}.png';im.file_format='PNG';im.save()
    # 随轮转的件不能带卡钳的影子；卡钳则对若干轮辋转角取平均
    D['caliper'].hide_render=True;ao=go([D[k] for k in ('rubber','rim','brake')],'AO',192,'a');D['caliper'].hide_render=False;c=[]
    for i in range(4): D['rim'].rotation_euler[0]=i*TAU/{'sedan':10,'suv':5,'sport':7}[name]/4;c.append(go([D['caliper']],'AO',64,f'c{i}'))
    D['rim'].rotation_euler[0]=0;c=np.mean(c,0);save(np.maximum(ao,c),'wheel_ao')   # 烘焙清空后 alpha 全为 1，不能当覆盖蒙版；两张图岛外皆为 0，取大即合并
    for o in O:
        nt=o.data.materials[0].node_tree;a=nt.nodes.new('ShaderNodeVertexColor');a.layer_name='part';e=nt.nodes.new('ShaderNodeEmission');nt.links.new(a.outputs[0],e.inputs[0]);nt.links.new(e.outputs[0],nt.nodes['Material Output'].inputs[0])
    save(go(O,'EMIT',4,'i'),'wheel_id')
    for o in O: nt=o.data.materials[0].node_tree;e=nt.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(1,1,1,1);nt.links.new(e.outputs[0],nt.nodes['Material Output'].inputs[0])
    save(go(O,'EMIT',1,'v'),'_cover')
    print('LOG baked',name,flush=True)
# ============================================================ 预览
def preview(name,out,which,res=900,spp=48):
    import bpy
    from mathutils import Vector
    bpy.ops.wm.open_mainfile(filepath=f'{out}/wheel.blend');sc=bpy.context.scene;gpu(sc);J=json.load(open(f'{out}/meta.json'));O={o.name.split('__')[1]:o for o in bpy.data.objects if o.type=='MESH'}
    def img(f,ext='REPEAT'): im=bpy.data.images.load(f'{out}/{f}');im.colorspace_settings.name='Non-Color';return im
    class NT:
        def __init__(s,m): s.t=m.node_tree;s.b=s.t.nodes['Principled BSDF']
        def math(s,op,a,b=None,c=None):
            n=s.t.nodes.new('ShaderNodeMath');n.operation=op
            for i,x in enumerate((a,b,c)):
                if x is None: continue
                if isinstance(x,(int,float)): n.inputs[i].default_value=x
                else: s.t.links.new(x,n.inputs[i])
            return n.outputs[0]
        def tex(s,im,u=None,v=None,uvname=None,interp='Cubic'):
            n=s.t.nodes.new('ShaderNodeTexImage');n.image=im;n.interpolation=interp
            if uvname: q=s.t.nodes.new('ShaderNodeUVMap');q.uv_map=uvname;s.t.links.new(q.outputs[0],n.inputs[0])
            else: c=s.t.nodes.new('ShaderNodeCombineXYZ');s.t.links.new(u,c.inputs[0]);s.t.links.new(v,c.inputs[1]);s.t.links.new(c.outputs[0],n.inputs[0])
            return n.outputs[0]
        def mix(s,f,a,b,kind='RGBA'):
            n=s.t.nodes.new('ShaderNodeMix');n.data_type=kind;i=(6,7) if kind=='RGBA' else (2,3);s.t.links.new(f,n.inputs[0])
            for k,x in zip(i,(a,b)):
                if isinstance(x,tuple): n.inputs[k].default_value=(*x,1)
                elif isinstance(x,(int,float)): n.inputs[k].default_value=x
                else: s.t.links.new(x,n.inputs[k])
            return n.outputs[2 if kind=='RGBA' else 0]
    ao,idm=img('wheel_ao.png') if os.path.exists(f'{out}/wheel_ao.png') else None,img('wheel_id.png') if os.path.exists(f'{out}/wheel_id.png') else None
    look={'sedan':dict(face=(.74,.75,.77),fr=.16,body=(.16,.165,.175),br=.28,cal=(.03,.03,.032)),'suv':dict(face=(.20,.205,.215),fr=.27,body=(.20,.205,.215),br=.30,cal=(.5,.02,.012)),'sport':dict(face=(.30,.29,.275),fr=.24,body=(.30,.29,.275),br=.26,cal=(.85,.50,.01))}[name]
    clay=which.startswith('clay')
    for k,o in O.items():
        n=NT(o.data.materials[0]);b=n.b
        if clay: b.inputs['Base Color'].default_value=(.5,.5,.5,1);b.inputs['Metallic'].default_value=1;b.inputs['Roughness'].default_value=.08;continue
        A=n.t.nodes.new('ShaderNodeSeparateColor');at_=n.t.nodes.new('ShaderNodeVertexColor');at_.layer_name='part';n.t.links.new(at_.outputs[0],A.inputs[0])
        if k=='rubber':
            tc=n.t.nodes.new('ShaderNodeTexCoord');s=n.t.nodes.new('ShaderNodeSeparateXYZ');n.t.links.new(tc.outputs['Object'],s.inputs[0]);x,y,z=s.outputs;th=n.math('DIVIDE',n.math('ARCTAN2',y,z),TAU);r=n.math('SQRT',n.math('ADD',n.math('MULTIPLY',y,y),n.math('MULTIPLY',z,z)))
            rb,rs=J['r_bead'],J['r_shoulder'];a=n.tex(img('tyre_h.png'),th,n.math('MULTIPLY',n.math('SUBTRACT',r,rb),1/(rs-rb)));c=n.tex(img('tread_h.png'),n.math('MULTIPLY',th,J['tread_repeat']),n.math('ADD',n.math('DIVIDE',x,J['tread_width']),.5))
            f=n.math('GREATER_THAN',r,rs);h=n.mix(f,n.math('MULTIPLY',n.math('SUBTRACT',a,.5),.0025),n.math('MULTIPLY',n.math('SUBTRACT',c,1.0),J['tread_h']['depth_mm']/1000),'FLOAT');bp=n.t.nodes.new('ShaderNodeBump');bp.inputs['Distance'].default_value=1;n.t.links.new(h,bp.inputs['Height'])
            if 'Filter Width' in bp.inputs: bp.inputs['Filter Width'].default_value=1
            n.t.links.new(bp.outputs[0],b.inputs['Normal']);cv=n.mix(f,1.0,n.math('ADD',n.math('MULTIPLY',c,.8),.2),'FLOAT');b.inputs['Roughness'].default_value=.56;col=n.t.nodes.new('ShaderNodeCombineColor');q=n.math('MULTIPLY',cv,.020)
            for i in range(3): n.t.links.new(q,col.inputs[i])
            n.t.links.new(col.outputs[0],b.inputs['Base Color'])
        elif k=='rim': n.t.links.new(n.mix(A.outputs[2],n.mix(A.outputs[1],n.mix(A.outputs[0],look['body'],look['face']),(.62,.63,.65)),(.01,.01,.01)),b.inputs['Base Color']);n.t.links.new(n.mix(A.outputs[0],look['br'],look['fr'],'FLOAT'),b.inputs['Roughness'])
        elif k=='brake':
            f=(.30,.30,.31) if name!='sport' else (.12,.12,.125);n.t.links.new(n.mix(A.outputs[2],n.mix(A.outputs[1],n.mix(A.outputs[0],(.10,.10,.105),f),(.5,.5,.5)),(.012,.012,.013)),b.inputs['Base Color']);b.inputs['Roughness'].default_value=.34;b.inputs['Anisotropic'].default_value=0
        else: n.t.links.new(n.mix(A.outputs[2],n.mix(A.outputs[1],look['cal'],(.4,.4,.41)),(.02,.02,.02)),b.inputs['Base Color']);b.inputs['Roughness'].default_value=.22;b.inputs['Coat Weight'].default_value=1
    # 运行时类似的环境：深灰房间 + 条形灯
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.11,.115,.125,1);w.node_tree.nodes['Background'].inputs[1].default_value=1
    def strip(a,b,wid,e,col=(1,1,1)):
        a,b=Vector(a),Vector(b);d=(b-a).normalized();c=(a+b)/2;nn=(Vector((0,0,0))-c).normalized();s=d.cross(nn).normalized()*wid/2;me=bpy.data.meshes.new('s');me.from_pydata([a-s,a+s,b+s,b-s],[],[(0,1,2,3)]);o=bpy.data.objects.new('s',me);sc.collection.objects.link(o);m=bpy.data.materials.new('s');m.use_nodes=True;q=m.node_tree.nodes['Principled BSDF'];q.inputs['Emission Color'].default_value=(*col,1);q.inputs['Emission Strength'].default_value=e;q.inputs['Base Color'].default_value=(0,0,0,1);me.materials.append(m);o.visible_camera=False
    for y in (-1.6,-.8,0,.8,1.6): strip((.3,y,1.9),(3.4,y,1.9),.09,30)
    strip((2.6,-2.2,1.2),(2.6,2.2,1.2),.35,10);strip((1.6,-2.4,-.2),(1.6,-2.4,1.5),.5,12,(.85,.92,1));strip((1.6,2.6,.0),(1.6,2.6,1.6),.35,9,(1,.93,.85));strip((3.0,-.9,.1),(3.0,-1.5,1.1),.3,6)
    me=bpy.data.meshes.new('fl');z=-J['radius'];me.from_pydata([(-3,-3,z),(4,-3,z),(4,3,z),(-3,3,z)],[],[(0,1,2,3)]);o=bpy.data.objects.new('fl',me);sc.collection.objects.link(o);m=bpy.data.materials.new('fl');m.use_nodes=True;q=m.node_tree.nodes['Principled BSDF'];q.inputs['Base Color'].default_value=(.05,.05,.052,1);q.inputs['Roughness'].default_value=.4;me.materials.append(m)
    R=J['radius'];rs=(J['r_bead']+J['r_shoulder'])/2
    V={'front':((2.6,0,0),(0,0,0),2*R*1.04/2.6),'34':((1.15,-.85,.30),(.03,0,0),.62),'face':((.55,-.12,.10),(.05,.02,.02),.62),'text':((.42,.05,rs+.03),(.12,.02,rs-.005),.62),'spec':((.42,rs*.74+.05,rs*.72+.05),(.12,rs*.72,rs*.69),.55),'graze':((.36,-.62,.12),(.10,.0,.05),.52),'tread':((.42,-1.05,.12),(.0,-.2,.03),.55),'tread0':((0,-1.3,.02),(0,0,.02),.42),'in':((.42,-.20,.16),(.02,.05,-.02),.42),'top':((.55,-.30,R+.25),(.08,0,R-.05),.42),
       'clay':((1.15,-.85,.30),(.03,0,0),.62),'clayface':((.55,-.12,.10),(.05,.02,.02),.62),'flip':((-1.5,.35,.15),(-.05,0,0),.60)}
    if which=='flip':
        for k,o in O.items():
            o.rotation_euler=(0,0,math.pi)
            if k=='caliper': o.rotation_euler=(math.pi,0,math.pi)
        w.node_tree.nodes['Background'].inputs[1].default_value=6
    p,t,span=V[which];cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);sc.collection.objects.link(co);sc.camera=co;co.location=p;co.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler();cam.angle=2*math.atan(span/2);cam.clip_start=.01
    sc.render.resolution_x=sc.render.resolution_y=res;sc.cycles.samples=spp;sc.cycles.use_denoising=True;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.3;os.makedirs(f'{out}/preview',exist_ok=True);sc.render.filepath=f'{out}/preview/{which}.png';bpy.ops.render.render(write_still=True)
def run_blender(*a):
    p=subprocess.run([BLENDER,'-b','--factory-startup','--python',os.path.abspath(__file__),'--',*a],capture_output=True,text=True,env={**os.environ,'WHEELS_OUT':OUT});t=p.stdout+p.stderr
    for l in t.splitlines():
        if l.startswith('LOG') : print(l,flush=True)
    if 'Traceback' in t or p.returncode: print(t[t.find('Traceback'):][:3000]);sys.exit(1)
if __name__=='__main__':
    try: import bpy;INB=True
    except ImportError: INB=False
    if INB:
        a=sys.argv[sys.argv.index('--')+1:];name=a[1];d=f'{OUT}/{name}';os.makedirs(d,exist_ok=True)
        if a[0]=='mesh': build(name,d)
        elif a[0]=='bake': bake(name,d)
        else:
            for v in a[2].split(','): preview(name,d,v)
    else:
        a=sys.argv[1:];names=[x for x in a if x in SPEC] or list(SPEC)
        for nme in names:
            if '--mesh-only' not in a: textures(nme)
            if '--tex-only' in a: continue
            run_blender('mesh',nme)
            if '--no-bake' not in a: run_blender('bake',nme);to_jpg(nme)
            v=[x[8:] for x in a if x.startswith('--views=')]
            if '--preview' in a or v: run_blender('preview',nme,v[0] if v else 'front,34,text,spec,graze,tread,tread0,in,flip')
