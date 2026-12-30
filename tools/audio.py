"""离线合成全部音效 -> 44.1kHz 单声道 MP3。循环音为整周期（FFT 噪声天然首尾相接），首尾各多录 .3s 供 loopStart/End 使用"""
import numpy as np,sys,os,subprocess
from scipy.signal import fftconvolve
OUT,TMP=sys.argv[1:3];os.makedirs(OUT,exist_ok=True);os.makedirs(TMP,exist_ok=True)
SR=44100;L=6;N=SR*L;PAD=int(.3*SR);rng=np.random.default_rng(11);t=np.arange(N)/SR
def noise(pts,n=N,seed=None):
    """pts: [(Hz,dB)…] 对数频率插值谱形的周期噪声"""
    r=np.random.default_rng(seed) if seed is not None else rng
    f=np.fft.rfftfreq(n,1/SR);f[0]=1;g=10**(np.interp(np.log(f),[np.log(p[0]) for p in pts],[p[1] for p in pts])/20)
    x=np.fft.irfft(np.fft.rfft(r.normal(size=n))*g,n);return x/x.std()
def slow(lo,hi,n=N):   # 周期慢调制 0..1
    f=np.fft.rfftfreq(n,1/SR);X=np.fft.rfft(rng.normal(size=n));X[(f<lo)|(f>hi)]=0;x=np.fft.irfft(X,n);x/=x.std();return np.clip(.5+x*.22,0,1)
def grains(rate,fn,n=N):
    y=np.zeros(n)
    for _ in range(int(rate*n/SR)):
        g=fn();i=rng.integers(0,n);j=(np.arange(len(g))+i)%n;y[j]+=g
    return y
def chirp(f0,f1,d,dec): 
    m=int(d*SR);u=np.arange(m)/SR;ph=2*np.pi*(f0*u+(f1-f0)*u*u/(2*d));return np.sin(ph)*np.exp(-u/dec)*np.minimum(1,u/.0008)
def hum(f,harm,n=N): return sum(a*np.sin(2*np.pi*round(f*k*n/SR)*np.arange(n)/n+k) for k,a in harm)
def comp(x,p=.35): x=x/np.abs(x).max();return np.sign(x)*np.abs(x)**(1-p)
def save(n,x,db,loop=False,br='80k'):
    if loop: x=np.concatenate([x[-PAD:],x,x[:PAD]])
    x=x-x.mean();x=x/np.abs(x).max()*10**(db/20);p=f'{TMP}/{n}.wav'
    import wave;w=wave.open(p,'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x*32767).astype('<i2').tobytes());w.close()
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',p,'-ac','1','-ar','44100','-b:a',br,f'{OUT}/{n}.mp3'],check=True);print(n,round(len(x)/SR,2),'s',os.path.getsize(f'{OUT}/{n}.mp3')//1024,'KB rms',round(20*np.log10(x.std()+1e-9),1))
# 高压水枪：嘶声主体 + 打在钣金上的低频轰响 + 水滴颗粒 + 泵机
j=noise([(60,-34),(200,-20),(700,-9),(2200,0),(5200,1),(9500,-5),(15000,-14),(20000,-30)])*(.80+.35*slow(3,14))
b=noise([(40,-26),(110,-2),(260,0),(520,-7),(1200,-24),(6000,-60)])*(.55+.8*slow(1,9))
d=grains(900,lambda:rng.uniform(.2,1)*chirp(rng.uniform(1400,5200),rng.uniform(1800,6500),.010,.0022))
save('jet',comp(j+b*.62+d*.35+.10*hum(94,[(1,1),(2,.6),(3,.4),(5,.2)]),.18),-3,True)
# 泡沫枪：柔和的湿喷 + 气泡
f=noise([(80,-20),(300,-4),(900,0),(2400,-3),(5000,-13),(10000,-28),(18000,-46)])*(.7+.5*slow(4,18))
g=grains(260,lambda:rng.uniform(.2,1)*chirp(rng.uniform(380,1100),rng.uniform(900,2400),.030,.008))
save('foam',f*.8+g*.75,-4,True)
# 擦洗：来回推抹的湿泡沫（约 2.67 次/秒，整周期）
st=np.abs(np.sin(np.pi*16*t/L))**1.6
s=noise([(100,-30),(350,-9),(900,0),(2000,-2),(4200,-10),(9000,-24),(16000,-44)])*(.18+st)
g=grains(520,lambda:rng.uniform(.1,1)*chirp(rng.uniform(500,1700),rng.uniform(1200,3600),.018,.004))
save('scrub',s*.7+g*(.35+.65*st)*.8,-4,True)
# 干布：轻的织物摩擦
save('towel',noise([(120,-34),(500,-12),(1500,0),(3200,-2),(7000,-10),(14000,-24)])*(.12+np.abs(np.sin(np.pi*14*t/L))**1.8)+.10*noise([(80,-6),(160,0),(400,-14),(1000,-40)])*(.3+st),-6,True)
# 吸尘器：串激电机（每秒 383 转，7 片叶轮的过频啸叫 2.7 千赫、换向器 9.2 千赫）+ 软管里的气流 + 市电百赫兹的颤
# 单用自己的随机数，不动别的声音；下面空抽两次，后面各条才跟以前一样
noise([(100,0),(12000,0)]);slow(2,8)
def vac(R=np.random.default_rng(77),rps=382.6):
    def nz(pts,pk):
        f=np.fft.rfftfreq(N,1/SR);f[0]=1;g=10**(np.interp(np.log(f),[np.log(p[0]) for p in pts],[p[1] for p in pts])/20)
        for fc,q,db in pk: g=g*10**(db/20/(1+(np.log2(f/fc)*q)**2))
        x=np.fft.irfft(np.fft.rfft(R.normal(size=N))*g,N);return x/x.std()
    def sl(lo,hi): f=np.fft.rfftfreq(N,1/SR);X=np.fft.rfft(R.normal(size=N));X[(f<lo)|(f>hi)]=0;x=np.fft.irfft(X,N);return x/x.std()
    af=nz([(60,-19.8),(200,-7.9),(500,-.2),(1200,0),(3000,-6.4),(6000,-7.2),(11000,-13.5),(18000,-34)],((233,3,.3),(589,4,3.2),(1453,4,1.7)))
    bz=1+.306*(np.abs(np.sin(2*np.pi*50*t))-.637);af=af*(1+.07*sl(.4,5))*bz
    d=sl(.3,9)*.0048;ph=2*np.pi*np.cumsum(rps*(1+d-d.mean()))/SR;ph*=2*np.pi*round(ph[-1]/2/np.pi)/ph[-1];m=np.zeros(N)   # 转速轻轻地晃，各次谐波跟着走，首尾相位接得上
    for k,a,w in ((1,.49,0),(2,.81,0),(3,.21,0),(4,.26,0),(7,1.,.52),(14,.54,.77),(21,.05,1.2),(24,.24,.74)):
        p=R.uniform(0,6.28);am=1+.22*sl(1,24);j=0
        if w: j=np.cumsum(sl(5,120*w));j=j-np.linspace(j[0],j[-1],N);j=j/j.std()*w   # 叶片和换向器的声音不是纯音，带一点宽度
        m+=a*am*np.sin(k*ph+p+j)
    m*=bz;h=sum(a*np.sin(2*np.pi*100*k*t+k) for k,a in ((1,1),(2,.55),(3,.3),(4,.2)));return af+.8565*m/m.std()+.075*h/h.std()
save('vac',vac(),-5.2,True)
# ---- 一次性
def ir(d,dec,lo=300,hi=7000,seed=3): m=int(d*SR);x=noise([(lo/3,-30),(lo,0),(hi,-3),(hi*2.2,-26)],m,seed)*np.exp(-np.arange(m)/SR/dec);return x/np.sqrt((x**2).sum())
def mix(d,parts): y=np.zeros(int(d*SR)); [y.__setitem__(slice(int(o*SR),int(o*SR)+len(x[:len(y)-int(o*SR)])),y[int(o*SR):int(o*SR)+len(x)]+x[:len(y)-int(o*SR)]) for o,x in parts];return y
def rev(x,wet,d=1.4,dec=.32): return x+wet*fftconvolve(x,ir(d,dec))[:len(x)]
def fade(x,d=.05): m=int(d*SR);x=x.copy();x[-m:]*=np.linspace(1,0,m);return x
def env(n,a,d): u=np.arange(n)/SR;return np.minimum(1,u/a)*np.exp(-u/d)
def thunk(f,d,a=1): m=int(.5*SR);u=np.arange(m)/SR;return a*np.sin(2*np.pi*(f*u+f*.9*.03*(1-np.exp(-u/.03))))*env(m,.002,d)
def click(d,lo,hi,a): m=int(.12*SR);return a*noise([(lo/3,-30),(lo,0),(hi,0),(hi*2,-24)],m)*env(m,.0005,d)
save('door',fade(rev(mix(1.1,[(0,click(.006,1800,6500,.35)),(.035,click(.010,900,3800,.45)),(.05,thunk(148,.03,.5)),(.22,.10*noise([(80,-10),(300,0),(1200,-14),(4000,-34)],int(.5*SR))*np.sin(np.pi*np.linspace(0,1,int(.5*SR)))),(.62,thunk(82,.06,1.3)),(.622,click(.014,500,2600,.5))]),.22,.7,.12)),-3)
save('tick',fade(mix(.22,[(o,chirp(rng.uniform(1500,3800),rng.uniform(1200,3000),.02,.0035)*rng.uniform(.3,1)) for o in (0,.018,.041,.07,.11)]),.02),-6)

# ---- 实物拟音：扳机、泄压、布料、取放杂物、门锁、滴水、电闸。全部是噪声与低频撞击，没有音高明确的铃声
def burst(d,pts,a=1,at=.01,dec=.05,seed=None): m=int(d*SR);return a*noise(pts,m,seed)*env(m,at,dec)
CL=[(120,-26),(400,-6),(1100,0),(2600,-5),(6000,-18),(12000,-34)]
save('trigger',fade(rev(mix(.34,[(0,click(.0025,1100,3800,.5)),(.004,thunk(230,.010,.35)),(.052,click(.004,700,2600,.7)),(.056,thunk(150,.016,.5))]),.12,.4,.05),.03),-7)
save('release',fade(rev(mix(.75,[(0,click(.003,900,3200,.6)),(.005,thunk(170,.014,.4)),(.012,burst(.6,[(300,-26),(1500,-6),(5000,0),(11000,-6),(18000,-20)],.30,.004,.085)),*[(.16+rng.uniform(0,.45),rng.uniform(.04,.14)*chirp(rng.uniform(900,1900),rng.uniform(1300,2600),.03,.006)) for _ in range(9)]]),.16,.5,.08)),-8)
save('clank',fade(rev(mix(.32,[(0,thunk(210,.014,.5)),(.001,click(.005,500,2200,.55)),(.074,thunk(260,.010,.25)),(.075,click(.004,700,2600,.22))]),.14,.4,.05),.03),-8)
save('cloth',fade(mix(.42,[(0,burst(.3,CL,.45,.035,.040)),(.085,burst(.3,CL,1.,.008,.030)),(.16,burst(.22,CL,.30,.03,.04))]),.04),-9)
RS=[(300,-22),(900,-6),(2400,0),(6000,-4),(11000,-14),(18000,-30)]
save('pick',fade(rev(mix(.62,[(0,thunk(190,.012,.22)),(0,burst(.2,CL,.35,.006,.03)),*[(.03+k*.055+rng.uniform(0,.03),burst(.16,RS,rng.uniform(.25,.8),.008,rng.uniform(.012,.035))) for k in range(6)],(.40,burst(.2,CL,.25,.04,.05))]),.10,.4,.06)),-9)
save('latch',fade(rev(mix(.6,[(0,click(.004,900,3400,.35)),(.05,thunk(135,.022,.7)),(.052,click(.007,500,2300,.6)),(.13,.20*noise([(90,-8),(260,0),(900,-12),(3500,-32)],int(.35*SR))*np.sin(np.pi*np.linspace(0,1,int(.35*SR))))]),.2,.6,.10)),-6)
save('water',fade(rev(mix(2.8,[(0,burst(1.6,[(200,-24),(800,-8),(2500,0),(7000,-8),(15000,-26)],.12,.25,.35)),*[(q,.55*np.exp(-q/1.3)*rng.uniform(.3,1)*chirp(rng.uniform(420,1100),rng.uniform(800,2100),.05,.010)) for q in np.sort(rng.uniform(0,2.4,34))]]),.35,1.2,.28)),-9)
save('switch',fade(rev(mix(1.0,[(0,click(.004,700,2600,.7)),(.004,thunk(112,.040,1.1)),(.030,click(.006,400,1700,.35))]),.45,.9,.20)),-5)
# 手扣喷壶：每秒约 3.3 下，扳机回弹 + 细雾
y=np.zeros(N)
for k in range(20):
    a=int(k*N/20);g=mix(.28,[(0,click(.003,900,3000,.16)),(.012,burst(.24,[(500,-28),(2200,-6),(6500,0),(12000,-3),(19000,-16)],rng.uniform(.8,1),.012,.040)),(.17,click(.003,700,2200,.10))]);y[(np.arange(len(g))+a)%N]+=g
save('spray',y,-6,True,'64k')
# 车间底噪：排风与远处偶尔的滴水
r=noise([(35,-14),(70,0),(150,-4),(420,-15),(1400,-30),(6000,-52)])*(.85+.2*slow(.3,1.2))
save('room',r+.05*fftconvolve(np.concatenate([grains(.7,lambda:rng.uniform(.3,1)*chirp(rng.uniform(700,1300),rng.uniform(1100,1900),.05,.012))]*2),ir(1.2,.35))[N:2*N]*8,-9,True,'48k')
