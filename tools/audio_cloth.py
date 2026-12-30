import numpy as np,subprocess,sys,os,wave
from scipy.signal import butter,sosfiltfilt
SR=44100;L=6;N=SR*L;PAD=int(.3*SR)
def rd(f): return np.frombuffer(subprocess.run(['ffmpeg','-loglevel','error','-i',f,'-ac','1','-ar','44100','-f','s16le','-'],capture_output=True).stdout,'<i2')/32768
def runs(x,thr,mn):
    x=sosfiltfilt(butter(3,300,'high',fs=SR,output='sos'),x)
    e=np.sqrt(np.convolve(x**2,np.ones(2205)/2205,'same'));on=e>thr*np.percentile(e,95);d=np.diff(np.r_[0,on.astype(int),0]);return [(a,b) for a,b in zip(np.where(d==1)[0],np.where(d==-1)[0]) if b-a>mn*SR]
def bed(x,segs,seed,g=.55,hp=140,lp=15000,flat=.55,tilt=6000,warm=0):
    """把真实擦拭里匀速的中段随机叠接成整周期循环；起伏交给手速"""
    r=np.random.default_rng(seed);x=sosfiltfilt(butter(3,[hp,lp],'band',fs=SR,output='sos'),x);f=np.fft.rfftfreq(len(x),1/SR);X=np.fft.rfft(x)/np.sqrt(1+(f/tilt)**2)*10**(warm/20*np.exp(-(np.log2(np.maximum(f,1)/800)/1.4)**2));x=np.fft.irfft(X,len(x));y=np.zeros(N);w=np.zeros(N);G=int(g*SR);H=G//2;win=np.sin(np.pi*(np.arange(G)+.5)/G);k=round(N/H);last=None;m=int(.06*SR);C=[q for q in segs if q[1]-q[0]-2*m>G+400];print('用段',len(C))
    for i in range(k):
        for _ in range(40):
            a,b=C[r.integers(len(C))];o=r.integers(a+m,b-m-G)
            if last is None or abs(o-last)>G*.6: break
        last=o;s=x[o:o+G].copy();s/=s.std();j=(int(i*N/k)+np.arange(G))%N;y[j]+=s*win
    e=np.sqrt(np.convolve(np.r_[y[-4410:],y,y[:4410]]**2,np.ones(4410)/4410,'same')[4410:-4410]);return y/e**flat
def save(n,x,db,out,br='96k'):
    x=np.concatenate([x[-PAD:],x,x[:PAD]]);x=x/np.sqrt((x**2).mean())*10**(db/20);x=np.tanh(x*1.05)/1.05;p=n+'.wav';w=wave.open(p,'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x*32767).astype('<i2').tobytes());w.close();subprocess.run(['ffmpeg','-y','-loglevel','error','-i',p,'-ac','1','-ar','44100','-b:a',br,f'{out}/{n}.mp3'],check=True)
    f=np.fft.rfftfreq(len(x),1/SR);P=np.abs(np.fft.rfft(x))**2;print(n,os.path.getsize(f'{out}/{n}.mp3')//1024,'KB peak',round(np.abs(x).max(),2),'centroid',int((f*P).sum()/P.sum()),'bands',[round(10*np.log10(P[(f>=a)&(f<b)].sum()/P.sum()),1) for a,b in((0,300),(300,1000),(1000,3000),(3000,7000),(7000,20000))])
if __name__=='__main__':
    a=rd('dl/713009.mp3');b=rd('dl/362772.mp3');A=runs(a,.2,.8);B=[q for q in runs(b,.35,.75)];print('petting',[(round(p/SR,1),round(q/SR,1)) for p,q in A]);print('sheet',[(round(p/SR,1),round(q/SR,1)) for p,q in B])
    os.makedirs('out',exist_ok=True);save('wipe',bed(a,A,3,.6,tilt=3600,warm=7),-19,'out');save('towel',bed(b,B,5,.5,hp=240,tilt=5000,warm=2),-19,'out')
