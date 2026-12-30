"""游戏里解出来的声音和原始录音比：python3 snd.py <snd.mjs 写的目录> <原始 mp3 目录>。包络差、各频段差、起音前有没有多出来的噪声、削顶"""
import sys,os,glob,subprocess,wave
import numpy as np
W,S=sys.argv[1:3];bad=0
for f in sorted(glob.glob(W+'/*_b_*.wav')):
    n,sr=os.path.basename(f)[:-4].split('_b_');sr=int(sr);w=wave.open(f);b=np.frombuffer(w.readframes(w.getnframes()),np.int16)/32768
    a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'{S}/{n}.mp3','-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).astype(float)
    # 编码器前后会垫几毫秒，先对齐
    m=min(len(a),len(b));N=1<<int(np.ceil(np.log2(2*m)));x=np.fft.irfft(np.fft.rfft(a[:m],N)*np.conj(np.fft.rfft(b[:m],N)),N);k=int(np.argmax(np.abs(np.r_[x[-2400:],x[:2400]])))-2400;A=a[max(0,k):];B=b[max(0,-k):];m=min(len(A),len(B));A=A[:m];B=B[:m]
    h=int(sr*.01);e=lambda x:20*np.log10(np.sqrt((x[:m//h*h].reshape(-1,h)**2).mean(1))+1e-4);EA,EB=e(A),e(B);on=EA>EA.max()-35;pre=max(0,int(np.argmax(EA>EA.max()-20))-2)
    F=np.fft.rfftfreq(m,1/sr);PA,PB=np.abs(np.fft.rfft(A))**2,np.abs(np.fft.rfft(B))**2;lim=[80,250,800,2500,6000,min(12000,sr/2)];band=[10*np.log10((PB[(F>=l)&(F<r)].sum()+1e-9)/(PA[(F>=l)&(F<r)].sum()+1e-9)) if PA[(F>=l)&(F<r)].sum()>PA.sum()*1e-4 else None for l,r in zip(lim,lim[1:]) if r>l]
    c=float((A*B).sum()/np.sqrt((A*A).sum()*(B*B).sum()+1e-12));d=np.abs(EA-EB)[on].mean();loud=20*np.log10(np.sqrt((B*B).mean())/np.sqrt((A*A).mean()));clip=int((np.abs(b)>.999).sum());ok=d<2.5 and abs(loud)<1.5 and clip<8 and abs(len(a)-len(b))<sr*.12;bad+=not ok
    print(f"{'✓' if ok else '✗'} {n:8} {sr}Hz {len(b)/sr:.2f}s(原{len(a)/sr:.2f}) 包络差{d:.1f}dB 响度差{loud:+.1f}dB 相似{c:.2f} 频段 "+' '.join('—' if v is None else f'{v:+.1f}' for v in band)+f" 起音前{EB[:pre].max()-EB.max() if pre else -99:.0f}dB(原{EA[:pre].max()-EA.max() if pre else -99:.0f}) 削顶{clip}")
print('有问题' if bad else '全部通过',bad)
