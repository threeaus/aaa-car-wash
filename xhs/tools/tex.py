"""贴图重压：图集先按 UV 覆盖补边（留白处填成平滑色），再在几种编码里按误差/体积取舍，凑到总预算
python3 tex.py scan <缓存目录>          各贴图各档编码，记下体积与误差
python3 tex.py pick <缓存目录> <预算KB> <输出目录>"""
import sys,os,glob,json,struct,subprocess,shutil,io
import numpy as np
from multiprocessing import Pool
from PIL import Image,ImageDraw,ImageFilter
G=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../game/')
A={'sedan':('assets/car/','detail/assets/car/','detail/assets/car/props'),'sport':('sport/assets/',)*2+('bits/assets/sport',),'suv':('suv/assets/',)*2+('bits/assets/suv',)}
# 名字: (文件, 类型, 覆盖来源, 权重)。c 彩色 g 灰度 d 三通道互不相关的数据图
L={}
for k,(e,i,b) in A.items():
    L[k+'_ao']=(e+'ext_ao.jpg','g',e+'ext.bin',1.0);L[k+'_floor']=(e+'floor.jpg','keep',None,1);L[k+'_wao']=(e+'wheel_ao.jpg','g',e+'wheel.bin',1.0)
    L[k+'_tyre']=(e+'tyre_h.jpg','g',None,1.5);L[k+'_tread']=(e+'tread_h.jpg','g',None,1.0);L[k+'_light']=(i+'int_light.jpg','c',i+'int.bin',3.0);L[k+'_dir']=(i+'int_dir.jpg','d',i+'int.bin',.5)
    L[k+'_envi']=(i+'envi.jpg','c',None,3);L[k+'_ui']=(i+'ui.jpg','c',None,1.5);L[k+'_pc']=(b+'_c.jpg','c',b+'.bin',1.2);L[k+'_pn']=(b+'_n.jpg','d',b+'.bin',.5);L[k+'_po']=(b+'_orm.jpg','d',b+'.bin',.4)
for n,t,w in [('beads','d',.8),('grime','d',.5),('lather','d',.8),('foam','d',.8),('conc','g',.5)]:L[n]=(f'assets/{n}.jpg',t,None,w)
L['room']=('assets/room.jpg','keep',None,1);L['envx']=('assets/envx.jpg','keep',None,1);L['mud']=('suv/assets/mud.jpg','d',None,.8);L['walnut']=('detail/assets/walnut.jpg','c',None,3)
# 车库大图：画面偏暗，取的是整屏看的那一眼，不凑近
for k in A:
    for n in range(4):L[f'show_{k}{n}']=(f'detail/assets/show/{k}{n}.jpg','c',None,1.0)
# 皮革与地毯只存高度，法线在显卡上由高度现算（系数按原图拟合）
L['leather']=('detail/assets/leather_n.jpg','h',None,2.2);L['carpet']=('detail/assets/carpet_h.jpg','g',None,.5)
def cover(f,W,H):
    b=open(G+f,'rb').read();n=struct.unpack('<I',b[:4])[0];h=json.loads(b[4:4+n]);o=4+n;D={1:np.uint16,2:np.int16,3:np.uint32};a=lambda i:np.frombuffer(b,D[h['buf'][i][0]],h['buf'][i][2],o+h['buf'][i][1])
    im=Image.new('L',(W,H));d=ImageDraw.Draw(im)
    for m in h['meshes']:
        if 'u' not in m['a']:continue
        u=a(m['a']['u'][0]).reshape(-1,2)/65535.;p=np.stack([u[:,0]*W-.5,(1-u[:,1])*H-.5],1);t=p[a(m['a']['i'][0]).reshape(-1,3)].reshape(-1,6)
        for q in t.tolist():d.polygon(q,fill=255,outline=255)
    return im
def fill(a,m):
    """推拉法：无效处用逐级降采样的有效均值补"""
    P=[(a*m[...,None],m)]
    while min(P[-1][1].shape)>1:
        c,w=P[-1];s=lambda x:x[0::2,0::2]+x[1::2,0::2]+x[0::2,1::2]+x[1::2,1::2];c2,w2=s(c),s(w);k=np.minimum(1,w2)/np.maximum(w2,1e-6);P.append((c2*k[...,None],w2*k))
    c,w=P[-1];r=c/np.maximum(w,1e-6)[...,None]
    for c,w in P[-2::-1]:
        u=np.asarray(np.repeat(np.repeat(r,2,0),2,1));r=c+u*(1-w)[...,None]
    return r
def src(n):
    f,t,cv,w=L[n];im=Image.open(G+f);im=im.getchannel(2) if t=='h' else im.convert('L' if t=='g' else 'RGB');a=np.asarray(im,np.float32);a=a[...,None] if a.ndim==2 else a;M=np.ones(a.shape[:2],np.float32)
    if cv:
        c=cover(cv,im.width,im.height);M=np.asarray(c,np.float32)/255;q=5 if im.width>=1024 else 3;k=np.asarray(c.filter(ImageFilter.MaxFilter(q*2+1)),np.float32)/255
        a=np.clip(np.round(fill(a,k)),0,255).astype(np.float32);M=np.asarray(c.filter(ImageFilter.MaxFilter(5)),np.float32)/255
    return a,M
def enc(n,q,mode,d,a):
    """返回文件与解码结果。stack：各通道上下叠成一张灰度图"""
    H,W,C=a.shape;u=a.astype(np.uint8);f=f'{d}/{n}_{mode}{q}'
    if mode=='s':
        s=Image.fromarray(u.transpose(2,0,1).reshape(H*C,W));s=s.convert('RGB')
    else:s=Image.fromarray(u if C==3 else np.repeat(u,3,2))
    if mode=='j':
        s.save(f+'.jpg',quality=q,subsampling=0,optimize=True,progressive=False);f+='.jpg'
    else:
        s.save(f+'.png',compress_level=1);subprocess.run(['cwebp','-quiet','-q',str(q),'-m','6','-pass','6','-sharp_yuv','-sns','0','-f','0' if mode=='s' else '10','-segments','4',f+'.png','-o',f+'.webp'],check=True);os.remove(f+'.png');f+='.webp'
    r=np.asarray(Image.open(f).convert('RGB'),np.float32)
    if mode=='s':r=r[...,1].reshape(C,H,W).transpose(1,2,0)
    elif C==1:r=r[...,1:2]
    return f,r
def one(n):
    f,t,cv,w=L[n];d=sys.argv[2];sz=os.path.getsize(G+f)
    if t=='keep':
        o=f'{d}/{n}.jpg';shutil.copy(G+f,o);return n,[(sz,0,o,'k')],sz
    a,M=src(n);R=[]
    for mode in ({'g':'w','h':'w','c':'w','d':'sw'}[t]):
        for q in ((12,20,30,40,50,60,70,80,88,94) if t=='d' else (30,40,50,60,70,80,88,94)):
            p,r=enc(n,q,mode,d,a);e=float((((r-a)**2).mean(2)*M).sum()/M.sum());R.append((os.path.getsize(p),e,p,mode))
    return n,R,sz
if __name__=='__main__':
    d=sys.argv[2]
    if sys.argv[1]=='scan':
        os.makedirs(d,exist_ok=True);names=sys.argv[3:] or list(L);D=json.load(open(d+'/scan.json')) if os.path.exists(d+'/scan.json') else {}
        with Pool(8) as p:
            for n,R,sz in p.imap_unordered(one,names):D[n]=[R,sz];json.dump(D,open(d+'/scan.json','w'))
        print(len(D),'/',len(L))
    else:
        D={n:v for n,v in json.load(open(d+'/scan.json')).items() if n in L};B=float(sys.argv[3])*1024;lo,hi=1e-9,1e3
        px=lambda n:np.prod(Image.open(G+L[n][0]).size)
        P={n:px(n) for n in D};pick=lambda l:{n:min(R,key=lambda r:r[1]*L[n][3]*P[n]/1e6+l*r[0]/1e3) for n,(R,_) in D.items()}
        for _ in range(60):
            m=(lo*hi)**.5
            if sum(r[0] for r in pick(m).values())>B:lo=m
            else:hi=m
        S=pick(hi);print('总计KB',sum(r[0] for r in S.values())//1024)
        for n in sorted(S,key=lambda n:-S[n][0]):r=S[n];print(f"{n:14}{D[n][1]//1024:5}K -> {r[0]//1024:4}K  {os.path.basename(r[2]):22} psnr {10*np.log10(65025/max(r[1],1e-3)):.1f}")
        if len(sys.argv)>4:
            # 首车与共用贴图放 core/ 随主包；另两台车与车库大图放 assets/，可由平台按需下发
            o=sys.argv[4];J={}
            for q in ('core','assets'):shutil.rmtree(f'{o}/{q}',ignore_errors=True);os.makedirs(f'{o}/{q}')
            for n,r in S.items():
                e=r[2].rsplit('.',1)[1];w=('assets' if n[:4] in('spor','suv_','show') or n=='mud' else 'core')+f'/{n}.{e}';shutil.copyfile(r[2],f'{o}/{w}');t=L[n][1];u=L[n][0]
                J[u]=[w,'n',.016] if t=='h' else [w,'s'] if r[3]=='s' else [w,'w']
                if n=='carpet':J['detail/assets/carpet_n.jpg']=[w,'n',.026]
            json.dump(J,open(o+'/tex.json','w'))
