"""ElevenLabs 生成的布料/刮泥素材 -> 6 秒整周期循环。python audio_el.py <素材目录> <输出目录>"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from audio_cloth import rd,runs,bed,save,SR
S,O=sys.argv[1:3];os.makedirs(O,exist_ok=True);r=lambda *n:np.concatenate([(lambda x:x/x.std())(rd(f'{S}/{k}.mp3')) for k in n])
a=r('towel_a');b=r('towel_b');w=r('wipe_a','wipe_b');m=r('mud_b','mud_a')
ta=bed(a,[(0,len(a))],3,.8,hp=220,tilt=3400,warm=6);tb=bed(b,runs(b,.3,.7),4,.6,hp=220,tilt=3600,warm=5,flat=.35)
save('towel',ta/ta.std()+.75*tb/tb.std(),-20,O)
save('wipe',bed(w,runs(w,.32,.7),7,.6,hp=150,tilt=2600,warm=8,flat=.4),-20,O)
save('mud',bed(m,runs(m,.16,.6),9,.45,hp=110,tilt=2400,warm=9,flat=.42),-18,O)
