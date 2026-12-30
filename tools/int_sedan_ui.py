"""轿车新增屏幕/按键贴图 ui_sedan.png（1024²，黑底自发光，全部虚构）。python3 int_sedan_ui.py <out.png>"""
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import sys,math
K=3;W=1024*K;im=Image.new('RGB',(W,W),(0,0,0));d=ImageDraw.Draw(im)
AM=(255,176,92);WH=(236,232,224);DM=(118,112,104);BL=(120,168,214);RD=(255,58,34)
FN='/System/Library/Fonts/HelveticaNeue.ttc';CN='/System/Library/Fonts/STHeiti Light.ttc'
def f(s,cn=False,i=7): return ImageFont.truetype(CN if cn else FN,int(s*K),index=0 if cn else i)
def tx(x,y,s,sz,c=WH,a='mm',cn=False): d.text((x*K,y*K),s,font=f(sz,cn),fill=c,anchor=a)
def ln(P,c,w=2): d.line([(x*K,y*K) for x,y in P],fill=c,width=max(1,int(w*K)),joint='curve');[d.ellipse(((x-w/2)*K,(y-w/2)*K,(x+w/2)*K,(y+w/2)*K),fill=c) for x,y in(P[0],P[-1])]
def arc(x,y,r,a,b,c,w=2): d.arc(((x-r)*K,(y-r)*K,(x+r)*K,(y+r)*K),a,b,fill=c,width=max(1,int(w*K)))
def circ(x,y,r,c,w=2,fill=None): d.ellipse(((x-r)*K,(y-r)*K,(x+r)*K,(y+r)*K),outline=c,width=max(1,int(w*K)),fill=fill)
def grad(x,y,w,h,a,b):
    for i in range(h*K): t=i/(h*K);d.line([(x*K,y*K+i),((x+w)*K,y*K+i)],fill=tuple(int(p+(q-p)*t) for p,q in zip(a,b)))
def seat(x,y,s,c,w=2.4): ln([(x-s*.42,y-s*.62),(x-s*.22,y+s*.28),(x+s*.42,y+s*.34)],c,w);ln([(x-s*.18,y+s*.62),(x+s*.40,y+s*.62)],c,w)
def heat(x,y,s,c,w=2): [ln([(x+k*s*.26+math.sin(t*1.2)*s*.07,y-s*.32+t*s*.11) for t in range(7)],c,w) for k in(-1,0,1)]
def fan(x,y,s,c,w=2):
    for k in range(4): a=math.pi/2*k+.3;ln([(x+math.cos(a+u*.9)*s*(.12+u*.5),y+math.sin(a+u*.9)*s*(.12+u*.5)) for u in(0,.3,.6,1)],c,w)
    circ(x,y,s*.12,c,w)
def lvl(x,y,n,c): [d.rounded_rectangle(((x+k*13-17)*K,(y-2)*K,(x+k*13-8)*K,(y+2)*K),2*K,fill=c if k<n else (52,50,48)) for k in range(3)]
# 椅背屏 600x306
grad(0,0,600,306,(7,10,18),(16,12,10));cx,cy=300,140
for k in range(61):
    a=math.radians(150+k*4);on=k<=37;r0,r1=92,(104 if k%5 else 110);ln([(cx+r0*math.cos(a),cy+r0*math.sin(a)),(cx+r1*math.cos(a),cy+r1*math.sin(a))],AM if on else (60,56,52),2)
tx(cx,cy-6,'22.5',66);tx(cx,cy+44,'°C',17,DM)
for x,fn,n in((92,0,2),(508,1,1)):
    circ(x,cy-6,44,(44,42,42),1.5)
    if fn==0: seat(x-7,cy-6,30,WH);heat(x+17,cy-14,22,AM)
    else: fan(x,cy-6,40,WH,2.6)
    lvl(x+12.5,cy+62,n,AM)
for k,(x,s) in enumerate(((150,'帘'),(250,'灯'),(350,'乐'),(450,'椅'))): d.rounded_rectangle(((x-38)*K,254*K,(x+38)*K,288*K),17*K,outline=(70,64,58),width=int(1.4*K),fill=(38,27,17) if k==1 else None);tx(x,270.5,s,17,AM if k==1 else WH,cn=True)
# 警示牌贴标 280x200
d.rounded_rectangle((624*K,4*K,896*K,196*K),14*K,fill=(15,15,16),outline=(90,88,84),width=2*K)
P=[(760,30),(836,162),(684,162),(760,30)];ln(P+[P[1]],RD,17);ln([(760,58),(812,148),(708,148),(760,58),(812,148)],(255,150,120),2)
# 副驾细长屏 1024x152
grad(0,320,1024,152,(8,10,15),(14,11,9))
tx(118,392,'18:42',56);tx(118,434,'周五',15,DM,cn=True);ln([(232,350),(232,442)],(54,50,46),1.5)
import random;random.seed(4)
for k in range(84):
    h=6+34*abs(math.sin(k*.21)*math.sin(k*.083+1))*(.6+.4*random.random());c=AM if k<49 else (72,66,60);x=276+k*5.6;ln([(x,388-h),(x,388+h)],c,2.2)
tx(276,444,'夜航',17,WH,'lm',True);tx(744,444,'2:36',15,DM,'rm')
for x,p in((806,[(8,-12),(-8,0),(8,12)]),(918,[(-8,-12),(8,0),(-8,12)])): ln([(x+a,388+b) for a,b in p],WH,2.6)
circ(862,388,25,AM,2);[ln([(862+s*6,379),(862+s*6,397)],AM,3.4) for s in(-1,1)]
# 后排触控条 540x90
grad(0,480,540,90,(6,7,10),(9,9,11));tx(270,523,'22.0',44)
for x,s in((150,-1),(390,1)): circ(x,524,20,(80,74,68),1.5);ln([(x-8,524),(x+8,524)],WH,2.4);s>0 and ln([(x,516),(x,532)],WH,2.4)
fan(56,518,36,WH);lvl(68.5,553,2,AM);seat(474,514,28,WH);heat(500,506,20,AM);lvl(500,553,1,AM)
# 图标 84 格
def cell(i): return 8+(i%12)*84+38,760+(i//12)*84+38
def ic(i,fn):
    x,y=cell(i);fn(x,y)
R=[(-1,-1),(1,-1),(1,1),(-1,1),(-1,-1)]
ic(0,lambda x,y:(arc(x,y+1,19,-55,235,WH,4.5),ln([(x,y-23),(x,y-3)],WH,4.5)))
ic(1,lambda x,y:(ln([(x-9,y+14),(x-9,y-17),(x+15,y-21),(x+15,y+9)],WH,4.5),circ(x-15,y+15,6.5,WH,4),circ(x+9,y+10,6.5,WH,4)))
ic(2,lambda x,y:ln([(x,y-23),(x+17,y+19),(x,y+9),(x-17,y+19),(x,y-23),(x+17,y+19)],WH,4.5))
ic(3,lambda x,y:ln([(x-17,y-15),(x-9,y-20),(x-3,y-9),(x-8,y-4),(x+5,y+9),(x+10,y+4),(x+20,y+10),(x+15,y+18),(x+4,y+17),(x-15,y-2),(x-17,y-15)],WH,4))
ic(4,lambda x,y:(ln([(x-23,y+9),(x-23,y),(x-13,y-3),(x-6,y-13),(x+9,y-13),(x+16,y-2),(x+23,y+1),(x+23,y+9),(x-23,y+9)],WH,4),circ(x-12,y+11,5.5,WH,4,(0,0,0)),circ(x+13,y+11,5.5,WH,4,(0,0,0))))
ic(5,lambda x,y:seat(x,y,31,WH,4.5));ic(6,lambda x,y:([ln([(x-20,y+k*13),(x+20,y+k*13)],WH,4) for k in(-1,0,1)],circ(x-6,y-13,5,AM,4,(0,0,0)),circ(x+8,y,5,AM,4,(0,0,0)),circ(x-2,y+13,5,AM,4,(0,0,0))))
ic(7,lambda x,y:(circ(x,y,22,AM,4),tx(x,y+1,'P',30,AM)));ic(8,lambda x,y:(ln([(x+a*22,y+3+b*14) for a,b in R],WH,4),circ(x,y+3,8,WH,4),ln([(x-8,y-17),(x+8,y-17)],WH,4)))
ic(9,lambda x,y:ln([(x-18,y+18),(x-15,y-4),(x,y-18),(x+19,y-19),(x+17,y),(x+4,y+13),(x-10,y+11),(x+6,y-6)],WH,4));ic(10,lambda x,y:([ln([(x-22+k*6,y+14-k*13),(x-2+k*6,y+14-k*13)],WH,4) for k in(0,1,2)],ln([(x+12,y+16),(x+22,y-14)],AM,4)))
ic(12,lambda x,y:ln([(x+7,y-15),(x-9,y),(x+7,y+15)],WH,6));ic(13,lambda x,y:circ(x,y,13,WH,6));ic(14,lambda x,y:ln([(x-7,y-15),(x+9,y),(x-7,y+15)],WH,6))
ic(15,lambda x,y:ln([(x-15,y),(x+15,y)],WH,6));ic(16,lambda x,y:(arc(x-4,y,17,-60,60,WH,6),arc(x-14,y,12,-60,60,WH,6)));ic(17,lambda x,y:(ln([(x-15,y),(x+15,y)],WH,6),ln([(x,y-15),(x,y+15)],WH,6)))
ic(18,lambda x,y:ln([(x-14,y+7),(x,y-8),(x+14,y+7)],WH,5));ic(19,lambda x,y:ln([(x-14,y-7),(x,y+8),(x+14,y-7)],WH,5))
for i in(20,21): ic(i,lambda x,y:(arc(x,y-4,14,140,400,WH,4.5),ln([(x-7,y+14),(x+7,y+14)],WH,4.5)))
ic(22,lambda x,y:(ln([(x-22,y+12),(x-22,y),(x-4,y-2),(x+16,y+1),(x+22,y+12)],WH,4),ln([(x+16,y-20),(x+16,y-8)],AM,4),ln([(x+10,y-13),(x+16,y-7),(x+22,y-13)],AM,4)))
ic(23,lambda x,y:(ln([(x+a*14,y+8+b*11) for a,b in R],WH,4),arc(x,y-4,9,180,360,WH,4)))
im=im.resize((1024,1024),Image.LANCZOS);g=im.filter(ImageFilter.GaussianBlur(5));from PIL import ImageChops
im=ImageChops.add(im,g.point(lambda v:int(v*.28)));im.save(sys.argv[1]);print('ok')
