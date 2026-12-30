"""轿车软包（升级版）：沿用 uph.py 的座椅/仪表台，重做门板软包端头，新增前排椅背软包、门板地图袋、后隔板。
用法 python3 uph_sedan.py <outdir>"""
import numpy as np,json,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.dont_write_bytecode=True
import uph as U
from uph import sm,sect,surf,outward,spl,mirror,FAR
from sedan_geo import S17,C17,bw,bq,SB
def ends(a,b,n,r=.012):
    e=np.array([0,.0010,.0035,.007])*r/.007*.6;return np.r_[a+e,np.linspace(a+r,b-r,n),(b-e)[::-1]]
def cap(Y,r): # 端头圆收口系数
    d=np.clip(np.minimum(Y-Y[0],Y[-1]-Y)/r,0,1);return np.sqrt(np.clip(1-(1-d)**2,0,1))
def door(y0,y1,rear):
    ln=lambda z:-.03*(z-.75);ym=(y0+y1)/2;O={}
    def go(segs,xb,mat,qz=None,r=.012,a=y0+.012,b=y1-.012,n=40,se=.034,wr=.0008,cols=None):
        ms,c=sect(segs);Y=ends(a,b,n,r);k=cap(Y,r);rj=[int(np.argmin(np.abs(Y-(a+se)))),int(np.argmin(np.abs(Y-(b-se))))] if se else []
        P=np.stack([np.stack([xb+(ms[:,0]-xb)*kk+ln(ms[:,1]),np.full(len(ms),y),ms[:,1]],1) for y,kk in zip(Y,k)],1)
        m=None
        if qz: m=np.clip((qz[1]-np.abs(ms[:,1]-qz[0]))/.010,0,1)[:,None]*np.clip((np.minimum(Y-Y[rj[0]],Y[rj[1]]-Y))/.012,0,1)[None]
        return outward(surf(P,c if cols is None else cols,rj,mat,m,wr=wr),(1.2,ym,ms[:,1].mean()))
    O['md']=go([([(.752,.712),(.744,.722),(.7375,.745),(.735,.785),(.7375,.825),(.744,.848),(.752,.857)],20)],.760,0,(.785,.058),cols=(3,16))
    O['up']=go([([(.752,.934),(.738,.940),(.730,.958),(.732,.982)],8),([(.732,.982),(.742,1.000),(.760,1.007),(.790,1.008),(.806,1.000)],9)],.792,1,n=30)
    cc=ym+(.05 if not rear else -.03);al=(y1-y0)/2-.12
    O['ar']=U.pad((.728,cc,.690),(.047,al,.031),1,.028,3.2,36,40,end=(.034,),edge=(55,128))
    # 地图袋：底边圆弧外鼓，袋口卷边，露出口内
    a,b=(y0+.30,y1-.045) if not rear else (y0+.045,y1-.27)
    O['pk']=go([([(.758,.352),(.740,.355),(.716,.374),(.705,.420),(.703,.480)],13),([(.703,.480),(.703,.497),(.7065,.505),(.712,.504),(.7135,.495),(.717,.440),(.728,.385),(.752,.372)],12)],.757,0,None,.030,a,b,30,None)
    return O
def seatback(cx):
    """前排椅背软包：菱格主板 + 袋口卷边的地图袋"""
    O={}
    # 主板：边框带双针，内为菱格
    n=46;m=58;u=np.r_[-1,-.997,-.985,-.965,np.linspace(-.94,.94,n-8),.965,.985,.997,1];h0,h1=.020,.556;v=np.r_[0,.0012,.004,.009,np.linspace(.016,h1-h0-.016,m-8),h1-h0-.009,h1-h0-.004,h1-h0-.0012,h1-h0];H=h0+v
    W=.203;A=u*W;ed=np.minimum((W-np.abs(A))[:,None],np.minimum(v,v[-1]-v)[None]);rise=.017*np.sqrt(np.clip(1-(1-np.clip(ed/.016,0,1))**2,0,1))
    bd=.030;dc=np.abs(W-bd-np.abs(A))[:,None];dr=np.minimum(np.abs(v-bd),np.abs(v[-1]-bd-v))[None];ins=(np.abs(A)<=W-bd+1e-6)[:,None];inr=((v>=bd-1e-6)&(v<=v[-1]-bd+1e-6))[None]
    rise=rise-.006*np.where(inr,np.exp(-(dc/.008)**2),0)-.006*np.where(ins,np.exp(-(dr/.008)**2),0)
    i0,i1=[int(np.argmin(np.abs(A-s*(W-bd)))) for s in(-1,1)];j0,j1=int(np.argmin(np.abs(v-bd))),int(np.argmin(np.abs(v-(v[-1]-bd))))
    A[i0],A[i1]=-(W-bd),W-bd;P=np.zeros((len(A),len(H),3))
    for j,h in enumerate(H): P[:,j]=SB(cx,A*bw(h),h,bq(h)+.010*(np.abs(A)/.23)**4-rise[:,j]+.001)
    q=np.where(ins&inr,np.clip(np.minimum(W-bd-np.abs(A)[:,None],np.minimum(v-bd,v[-1]-bd-v)[None])/.012,0,1),0)
    s=surf(P,(i0,i1),(j0,j1),0,q);E=s['E'].reshape(len(A),len(H),2);E[:,(H<H[j0]-1e-6)|(H>H[j1]+1e-6),0]=FAR;E[(A<A[i0]-1e-6)|(A>A[i1]+1e-6),:,1]=FAR;s['E']=E.reshape(-1,2);O['q']=outward(s,(cx,-.5,.8))
    # 地图袋：沿 x 扫掠，截面 (h,外凸)
    sec,c=sect([([(.034,.012),(.040,.026),(.064,.044),(.110,.050),(.152,.048)],12),([(.152,.048),(.166,.047),(.172,.043),(.172,.037),(.164,.034),(.12,.030),(.07,.022),(.055,.016)],12)])
    X=ends(-.178,.178,34,.030);k=cap(X,.030);sag=.010*np.exp(-(X/.10)**2)
    P=np.stack([SB(cx,np.full(len(sec),x)*bw(.1),sec[:,0]-g*sm(.10,.17,sec[:,0]),bq(sec[:,0])-.010-(sec[:,1]-.010)*kk-g*.6*sm(.10,.17,sec[:,0])) for x,kk,g in zip(X,k,sag)],1)
    O['p']=outward(surf(P,c,(),0,wr=.0014),(cx,-.5,.6));return O
def everything():
    O,C=U.everything();drop={a+b+c for a in'FR' for b in('md','up','ar') for c in('','_m')};O=[('rcen' if o[0]=='rmid' else o[0],*o[1:]) for o in O if o[0] not in drop]
    for g,y0,y1,nm in(('doorFL',-.83,.065,'F'),('doorRL',.215,.965,'R')):
        for n,s in door(y0,y1,nm=='R').items(): O+=[(nm+n,g,s),(nm+n+'_m','cabin',mirror(s))]
    for n,s in seatback(.435).items(): O+=[('sb_'+n+'L','cabin',s),('sb_'+n+'R','cabin',mirror(s))]
    # 后备箱前隔板：横向软包，三条竖缝
    X=ends(-.555,.555,44,.016);sec,_=sect([([(.440,.0),(.446,.010),(.470,.018),(.60,.022),(.74,.018),(.764,.010),(.770,0)],26)]);k=cap(X,.016);rj=[int(np.argmin(np.abs(X-x))) for x in(-.185,.185)]
    P=np.stack([np.stack([np.full(len(sec),x),1.531+.016*(sec[:,0]-.44)+(sec[:,1]-(.008*np.exp(-(min(abs(x-.185),abs(x+.185))/.007)**2) if .45<1 else 0)*sm(0,.01,sec[:,1]))*kk,sec[:,0]],1) for x,kk in zip(X,k)],1)
    qm=np.clip((np.abs(sec[:,0]-.605)<.140)*(.14-np.abs(sec[:,0]-.605))/.012,0,1)[:,None]*np.clip((.52-np.abs(X))/.012,0,1)[None];O.append(('bayq','bay',outward(surf(P,(3,22),rj,0,qm),(0,1.0,.6))))
    return O,C
if __name__=='__main__':
    d=sys.argv[1];os.makedirs(d,exist_ok=True)
    for f in os.listdir(d): os.remove(d+'/'+f)
    O,C=everything();L=[]
    for n,g,s in O:
        assert np.isfinite(s['V']).all() and np.isfinite(s['N']).all(),n
        for k,t_ in(('V','f4'),('N','f4'),('T','u4'),('M','i1'),('Q','f4'),('E','f4'),('U','f4')): s[k].astype(t_).tofile(f'{d}/{n}.{k}')
        L.append([n,g])
    def thin(c,r): # 曲线抽稀：弦高 .6mm
        P=np.array(c);keep=[0,len(P)-1]
        def rec(a,b):
            if b-a<2: return
            t=P[b]-P[a];l=np.linalg.norm(t)+1e-9;q=P[a+1:b]-P[a];d=np.linalg.norm(q-np.outer(q@t/l,t/l),axis=1);i=int(d.argmax())
            if d[i]>.0006: keep.append(a+1+i);rec(a,a+1+i);rec(a+1+i,b)
        rec(0,len(P)-1);return P[sorted(keep)].tolist()
    J=[[thin(c,r),r,m,g,0] for c,r,m,g in C]+[[U.glove(),.0019,'piano','cabin',1]]
    json.dump(dict(parts=L,curves=J),open(d+'/uph.json','w'));print('软包',sum(len(s['T']) for _,_,s in O),'件',len(L),'曲线点',sum(len(j[0]) for j in J))
