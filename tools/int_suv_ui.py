"""越野车内饰自发光贴图 ui_suv.png（1024²，黑底）：仪表、中控界面、后排空调屏、按键图标。界面与图形均为虚构。
R: 各屏在图集里的像素矩形 (x0,y0,x1,y1)，左上为原点；ICON(k) 返回第 k 个按键格"""
import math
R=dict(cluster=(0,0,640,288),center=(0,296,640,584),rear=(0,592,320,752),lamp=(330,592,640,662),black=(340,680,400,740),mirror=(420,680,630,740))
def ICON(k): x=640+(k%4)*96;y=(k//4)*96;return (x+4,y+4,x+92,y+92)
NAMES=['lockF','lockC','lockR','hazard','fan','ac','defF','defR','seat','heat','cool','recirc','temp+','temp-','off','auto','win1','win2','win3','win4','lockd','mir','child','trunk','vol','next','prev','ok','hill','snow','sand','rock','park','cam','cruise','lane','usb','lampL','lampR','sos']
def uv(r,flip=False):
    """像素矩形 -> 左下原点 uv 矩形 (u0,v0,u1,v1)"""
    return (r[0]/1024,1-r[3]/1024,r[2]/1024,1-r[1]/1024)
def draw(out,font):
    from PIL import Image,ImageDraw,ImageFont,ImageFilter
    S=2;im=Image.new('RGB',(1024*S,1024*S),(0,0,0));d=ImageDraw.Draw(im)
    def F(s,w='Medium'):
        f=ImageFont.truetype(font,int(s*S))
        try: f.set_variation_by_axes([{'Light':300,'Medium':500,'Bold':700}[w]])
        except Exception: pass
        return f
    P=lambda *a:[v*S for v in a]
    def txt(x,y,t,s,c=(225,232,240),a='mm',w='Medium'): d.text((x*S,y*S),t,font=F(s,w),fill=c,anchor=a)
    def line(p,c,w): d.line([(x*S,y*S) for x,y in p],fill=c,width=max(1,int(w*S)),joint='curve')
    def arc(cx,cy,r,a0,a1,c,w): d.arc(P(cx-r,cy-r,cx+r,cy+r),a0,a1,fill=c,width=int(w*S))
    W=(228,234,240);DIM=(92,104,118);AC=(255,150,52);ICE=(120,186,235)
    # ---- 仪表：双环 + 中央地形
    def grad(x0,y0,x1,y1,a,b):
        for i in range(int((y1-y0)*S)):
            t=i/((y1-y0)*S);d.line([(x0*S,y0*S+i),(x1*S,y0*S+i)],fill=tuple(int(p+(q-p)*t) for p,q in zip(a,b)))
    grad(0,0,640,288,(5,8,12),(12,16,22))
    pts=lambda y,amp,s:[(x,y-amp*(.55*math.sin(x*.021+s)+.3*math.sin(x*.047+s*2)+.15*math.sin(x*.11+s*3))) for x in range(196,446,4)]
    for y,amp,s,c in((168,26,1.0,(20,30,40)),(184,20,2.2,(28,42,54)),(204,14,3.7,(38,56,68))):
        q=pts(y,amp,s);d.polygon([(x*S,y_*S) for x,y_ in q+[(446,236),(196,236)]],fill=c)
    for cx,mx,val,un,big in((120,8,1.1,'×1000','0.8'),(520,240,.18,'km/h','0')):
        d.ellipse(P(cx-108,144-108,cx+108,144+108),fill=(7,10,14));arc(cx,144,106,135,405,(70,80,92),2)
        n=8 if mx==8 else 12
        for k in range(n*4+1):
            a=math.radians(135+270*k/(n*4));mj=k%4==0;r0=88 if mj else 95;line([(cx+math.cos(a)*r0,144+math.sin(a)*r0),(cx+math.cos(a)*102,144+math.sin(a)*102)],W if mj else DIM,2.4 if mj else 1.2)
            if mj and (n==8 or k%8==0): txt(cx+math.cos(a)*72,144+math.sin(a)*72,str(k//4 if n==8 else k*5),15,W)
        arc(cx,144,100,135,135+270*(.10 if n==8 else 0)+4,AC,5);a=math.radians(135+270*(.10 if n==8 else 0));line([(cx+math.cos(a)*30,144+math.sin(a)*30),(cx+math.cos(a)*98,144+math.sin(a)*98)],AC,3.4)
        txt(cx,140,big,38,W,w='Bold');txt(cx,170,un,12,DIM)
    txt(320,34,'10:24',22,W);txt(250,34,'23°C',14,DIM);txt(392,34,'P',26,AC,w='Bold')
    d.rounded_rectangle(P(270,214,370,226),5*S,outline=DIM,width=S);d.rounded_rectangle(P(272,216,310,224),3*S,fill=AC);txt(320,246,'续航 168 km',14,W)
    line([(296,120),(320,96),(344,120)],ICE,4);txt(320,142,'NW 312°',14,ICE)
    # ---- 中控：地形图 + 车辆姿态 + 底栏
    grad(0,296,640,584,(7,11,15),(10,14,19))
    import random;random.seed(3)
    for k in range(17):
        q=[];cx,cy=190,430
        for a in range(0,361,6): t=math.radians(a);r=12+k*13+10*math.sin(3*t+k*.35)+6*math.sin(5*t-k*.5);x,y=cx+r*1.25*math.cos(t),cy+r*.75*math.sin(t);q.append((min(max(x,2),386),min(max(y,300),528)))
        line(q,(26,58,52) if k%4 else (44,94,80),1.2)
    rt=[(20,520),(70,470),(110,476),(150,420),(205,412),(236,362),(300,352),(340,316)];line(rt,(16,40,60),9);line(rt,ICE,4.5)
    d.polygon([(x*S,y*S) for x,y in((205,398),(216,424),(205,417),(194,424))],fill=(255,255,255))
    d.rounded_rectangle(P(14,310,150,352),8*S,fill=(16,24,32));txt(26,331,'鹿鸣山营地',16,W,'lm');txt(26,366,'12 km',13,DIM,'lm')
    line([(392,300),(392,528)],(34,42,52),1.5)
    # 姿态
    for cx,t,deg in((455,'俯仰',6),(575,'侧倾',-4)):
        arc(cx,388,46,0,360,(48,58,70),2);a=math.radians(deg);line([(cx-math.cos(a)*44,388-math.sin(a)*44),(cx+math.cos(a)*44,388+math.sin(a)*44)],AC,3);d.rounded_rectangle(P(cx-17,370,cx+17,386),4*S,fill=(150,160,172));d.rectangle(P(cx-13,362,cx+13,371),fill=(110,120,132));txt(cx,410,f'{abs(deg)}°',15,W);txt(cx,452,t,13,DIM)
    for i,(a,b) in enumerate((('前锁','开'),('中锁','开'),('后锁','关'))):
        x=404+i*78;d.rounded_rectangle(P(x,474,x+70,518),7*S,fill=(40,28,14) if b=='开' else (18,24,31));txt(x+35,488,a,13,W);txt(x+35,506,b,12,AC if b=='开' else DIM)
    d.rectangle(P(0,532,640,584),fill=(4,6,9));txt(60,558,'22.0°',22,W);txt(580,558,'23.5°',22,W)
    for i in range(5):
        cx=200+i*60
        if i==2: d.rounded_rectangle(P(cx-20,543,cx+20,573),7*S,fill=(34,44,56))
        c=W if i==2 else (130,142,156)
        if i==0: arc(cx,558,10,0,360,c,2.4);d.ellipse(P(cx-3,555,cx+3,561),fill=c)
        if i==1: line([(cx-10,566),(cx-10,550),(cx+10,546),(cx+10,562)],c,2.4)
        if i==2: line([(cx-10,560),(cx,549),(cx+10,560)],c,2.6);d.rectangle(P(cx-6,559,cx+6,567),fill=c)
        if i==3: d.rounded_rectangle(P(cx-11,550,cx+11,566),4*S,outline=c,width=int(2.4*S))
        if i==4:
            for a in range(3): line([(cx-10,551+a*7),(cx+10,551+a*7)],c,2.4)
    # ---- 后排空调屏
    grad(0,592,320,752,(6,9,12),(10,13,17));txt(160,664,'22.5',58,W,w='Light');txt(238,646,'°C',18,DIM);txt(160,724,'后排',18,DIM);arc(50,672,16,0,360,ICE,3);arc(270,690,1,0,360,W,3)
    for k in range(5): d.rectangle(P(262+k*9,690-k*6,267+k*9,692),fill=AC if k<3 else DIM)
    line([(40,672),(60,672)],ICE,3);line([(50,662),(50,682)],ICE,3)
    d.rounded_rectangle(P(338,600,632,654),12*S,fill=(255,226,178))      # 阅读灯
    # ---- 按键图标
    for k,n in enumerate(NAMES):
        x0,y0,x1,y1=ICON(k);cx,cy=(x0+x1)/2,(y0+y1)/2;c=W;w=4.2
        if n.startswith('lock') and n!='lockd':
            for s in(-1,1): d.rounded_rectangle(P(cx+s*22-7,cy-30,cx+s*22+7,cy-12),3*S,fill=c);d.rounded_rectangle(P(cx+s*22-7,cy+12,cx+s*22+7,cy+30),3*S,fill=c)
            line([(cx-22,cy-21),(cx+22,cy-21)],c,w);line([(cx-22,cy+21),(cx+22,cy+21)],c,w);line([(cx,cy-21),(cx,cy+21)],c,w);q={'lockF':-21,'lockC':0,'lockR':21}[n];line([(cx-9,cy+q-8),(cx+9,cy+q+8)],AC,5);line([(cx+9,cy+q-8),(cx-9,cy+q+8)],AC,5)
        elif n=='hazard':
            for r,cc in((30,(255,60,40)),(17,(255,60,40))): line([(cx,cy-r),(cx+r*.95,cy+r*.72),(cx-r*.95,cy+r*.72),(cx,cy-r),(cx+r*.95,cy+r*.72)],cc,5)
        elif n in('fan','cool'):
            for a in range(4 if n=='fan' else 6):
                t=math.radians(a*(90 if n=='fan' else 60));
                if n=='fan': d.ellipse(P(cx+14*math.cos(t)-10,cy+14*math.sin(t)-10,cx+14*math.cos(t)+10,cy+14*math.sin(t)+10),outline=c,width=int(4*S))
                else: line([(cx,cy),(cx+28*math.cos(t),cy+28*math.sin(t))],ICE,4)
        elif n in('ac','off','auto','sos'): txt(cx,cy,{'ac':'A/C','off':'OFF','auto':'AUTO','sos':'SOS'}[n],24 if n!='ac' else 30,c,w='Bold')
        elif n in('defF','defR','recirc'):
            d.rounded_rectangle(P(cx-30,cy-20,cx+30,cy+22),(18 if n=='defF' else 5)*S,outline=c,width=int(w*S))
            for a in(-1,0,1): line([(cx+a*13+3*math.sin(t*.9),cy-12+t*3) for t in range(9)],AC if n!='recirc' else c,3.4)
        elif n in('seat','heat'):
            line([(cx-16,cy-28),(cx-10,cy+8),(cx+16,cy+8),(cx+18,cy+26)],c,8)
            if n=='heat':
                for a in(0,1,2): line([(cx+a*9+2*math.sin(t),cy-20+t*2.4) for t in range(9)],AC,3)
        elif n in('temp+','temp-'): line([(cx-18,cy),(cx+18,cy)],c,6);n=='temp+' and line([(cx,cy-18),(cx,cy+18)],c,6)
        elif n.startswith('win'): d.rounded_rectangle(P(cx-26,cy-24,cx+26,cy+24),7*S,outline=c,width=int(w*S));line([(cx,cy-12),(cx,cy+12)],c,4);line([(cx-7,cy-5),(cx,cy-12),(cx+7,cy-5)],c,4);line([(cx-7,cy+5),(cx,cy+12),(cx+7,cy+5)],c,4)
        elif n in('lockd','child'): d.rounded_rectangle(P(cx-18,cy-4,cx+18,cy+24),5*S,fill=c);arc(cx,cy-6,13,180,360,c,5)
        elif n=='mir': d.rounded_rectangle(P(cx-28,cy-14,cx+28,cy+14),9*S,outline=c,width=int(w*S))
        elif n in('trunk','cam','park','cruise','lane'):
            line([(cx-28,cy+14),(cx-28,cy),(cx-14,cy-4),(cx-6,cy-18),(cx+22,cy-18),(cx+28,cy+14),(cx-28,cy+14)],c,4);[d.ellipse(P(cx+s-6,cy+9,cx+s+6,cy+21),fill=c) for s in(-15,15)]
        elif n in('vol','next','prev'):
            s=-1 if n=='prev' else 1;d.polygon([(px*S,py*S) for px,py in((cx-14*s,cy-16),(cx+10*s,cy),(cx-14*s,cy+16))],fill=c);line([(cx+15*s,cy-16),(cx+15*s,cy+16)],c,5)
        elif n=='ok': arc(cx,cy,16,0,360,c,5)
        elif n in('hill','rock'): line([(cx-32,cy+20),(cx-10,cy-16),(cx+4,cy+4),(cx+14,cy-8),(cx+32,cy+20),(cx-32,cy+20)],c,4.5)
        elif n=='snow': [line([(cx-26*math.cos(t),cy-26*math.sin(t)),(cx+26*math.cos(t),cy+26*math.sin(t))],c,4) for t in(0,1.047,2.094)]
        elif n=='sand': [line([(cx-28+t*4,cy+q*11+4*math.sin(t*.9)) for t in range(15)],c,4) for q in(-1,0,1)]
        elif n=='usb': line([(cx,cy+26),(cx,cy-22)],c,4);d.polygon([(px*S,py*S) for px,py in((cx-7,cy-18),(cx+7,cy-18),(cx,cy-32))],fill=c);line([(cx,cy+12),(cx-14,cy),(cx-14,cy-8)],c,4);line([(cx,cy+18),(cx+14,cy+6),(cx+14,cy-2)],c,4)
        else: arc(cx,cy,14,180,360,c,5);line([(cx-14,cy),(cx+14,cy)],c,5);[line([(cx+q*12,cy+8),(cx+q*18,cy+22)],AC,4) for q in(-1,0,1)]
    im.resize((1024,1024),Image.LANCZOS).save(out)
if __name__=='__main__':
    import sys;draw(sys.argv[1],sys.argv[2])
