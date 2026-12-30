"""烘出来的 .npy → 游戏用的 log 编码 JPG：python3 encode.py <烘焙目录> <pc/assets 目录> [只做哪些]"""
import sys,os
import numpy as np
from PIL import Image
src,dst=sys.argv[1:3];only=sys.argv[3:]
J={'env':'assets/envx.jpg','room':'assets/room.jpg','floor_sedan':'assets/car/floor.jpg','floor_sport':'sport/assets/floor.jpg','floor_suv':'suv/assets/floor.jpg'};rng=np.random.default_rng(3)
for k,f in J.items():
    p=f'{src}/{k}.npy'
    if (only and k not in only) or not os.path.exists(p): continue
    a=np.maximum(np.load(p).astype(np.float32),0);e=np.log2(1+8*a)/9
    if k=='env': e[:]=e
    # 三角抖动：大片渐变压成八位才不断层
    n=rng.random(e.shape[:2]+(1,),np.float32)-rng.random(e.shape[:2]+(1,),np.float32);u=np.clip(e[::-1]*255+n*.5+.5,0,255).astype(np.uint8);o=f'{dst}/{f}';os.makedirs(os.path.dirname(o),exist_ok=True)
    Image.fromarray(u).save(o,quality=93 if k!='room' else 92,subsampling=0 if k!='room' else 2,optimize=True);print(k,a.shape,'均值',a.mean((0,1)).round(3),'最大',a.max().round(2),os.path.getsize(o)//1024,'KB')
