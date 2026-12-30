"""轿车后备箱共用几何：箱盖参考面 (x,s,depth) 参数化、行李舱截面。build_sedan / int_sedan 共用
坐标：米，车头 -Y。只依赖 numpy，曲面数据来自 build_sedan 写出的 lid_surf.npz"""
import numpy as np
def sm(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1);return t*t*(3-2*t)
class Lid:
    """F(x,s,d)：沿箱盖中截面弧长 s（0=后窗下沿，向车尾向下增大），d=向车内的深度"""
    def __init__(s,C,Nn,S,gx,gs,H,out): s.C,s.Nn,s.S,s.gx,s.gs,s.H,s.out=C,Nn,S,gx,gs,H,out
    @staticmethod
    def load(p): d=np.load(p);return Lid(*[d[k] for k in('C','Nn','S','gx','gs','H','out')])
    def save(s,p): np.savez(p,C=s.C,Nn=s.Nn,S=s.S,gx=s.gx,gs=s.gs,H=s.H,out=s.out)
    def h(s,x,t):
        fx=np.clip((np.asarray(x)-s.gx[0])/(s.gx[1]-s.gx[0]),0,len(s.gx)-1.001);ft=np.clip((np.asarray(t)-s.gs[0])/(s.gs[1]-s.gs[0]),0,len(s.gs)-1.001)
        i,j=fx.astype(int),ft.astype(int);u,v=fx-i,ft-j;H=s.H
        return H[i,j]*(1-u)*(1-v)+H[i+1,j]*u*(1-v)+H[i,j+1]*(1-u)*v+H[i+1,j+1]*u*v
    def F(s,x,t,d=0):
        x=np.asarray(x,float);t=np.asarray(t,float);c=np.stack([np.interp(t,s.S,s.C[:,k]) for k in(0,1)],-1);n=np.stack([np.interp(t,s.S,s.Nn[:,k]) for k in(0,1)],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True)
        q=(s.h(x,t)-d)[...,None];p=c+n*q;return np.stack([x,p[...,0],p[...,1]],-1)
def ring(out,o,n=None):
    """二维轮廓内缩 o（负=外扩）；轮廓近凸，斜接后剔除自交点，再按弧长重采样 n 点；起点固定在前缘中点"""
    P=np.asarray(out,float);A=np.sum(P[:,0]*np.roll(P[:,1],-1)-P[:,1]*np.roll(P[:,0],-1));P=P if A>0 else P[::-1]
    t=np.roll(P,-1,0)-P;t/=np.linalg.norm(t,axis=1,keepdims=True);nn=np.stack([-t[:,1],t[:,0]],1);a=np.roll(nn,1,0);m=a+nn;m/=np.maximum((m*nn).sum(1,keepdims=True)*1,.35)
    Q=P+m*o
    def dist(q):
        e=np.roll(P,-1,0)-P;w=q[:,None]-P[None];k=np.clip((w*e).sum(2)/np.maximum((e*e).sum(1),1e-12),0,1);return np.linalg.norm(w-e*k[...,None],axis=2).min(1)
    if abs(o)>1e-9: Q=Q[dist(Q)>abs(o)*.985-1e-6]
    k=int(np.argmin(np.abs(Q[:,0])+10*(Q[:,1]>Q[:,1].mean())));Q=np.roll(Q,-k,0)
    if n is None: return Q
    R=np.concatenate([Q,Q[:1]]);L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R,axis=0),axis=1))];u=np.linspace(0,L[-1],n,endpoint=False);return np.stack([np.interp(u,L,R[:,i]) for i in(0,1)],1)
# 行李舱：地板 z、半宽 w(y)、侧壁上沿
BAY=dict(y0=1.50,y1=2.485,z0=.362,zc=.985)
def bay_w(y): return .600+.115*sm(2.015,2.075,y)-.135*sm(2.33,2.50,y)
def bay_sec(y,xt,zt,off=0,n=5):
    """右半截面：地板中线 -> 圆角 -> 侧壁 -> 收口到 (xt,zt)。off>0 向舱内收"""
    w=float(bay_w(y))-off;z=BAY['z0']+off;r=.045;P=[(0,z),(w*.5,z),(w-r,z)]+[(w-r+r*np.sin(a),z+r-r*np.cos(a)) for a in np.linspace(0,np.pi/2,n)[1:]]
    zk=.70;P+=[(w,(z+zk)/2+.02),(w,zk)];a=np.array(P[-1]);b=np.array((xt,zt));P+=[tuple(a+(b-a)*k+np.array((.03*np.sin(k*np.pi)*(1 if w>xt+.03 else 0),0))) for k in(.25,.5,.75,1)];return P

# 前排靠背背面：h 沿靠背高度，q 垂直于靠背（负=朝后）
S17,C17=np.sin(np.radians(17)),np.cos(np.radians(17))
def bw(h): return 1-.10*sm(.22,-.03,h)-.16*sm(.615*.62,.615,h)**1.5       # 靠背随高度收窄
def bq(h): return -.120+.016*np.exp(-((h-.17)/.12)**2)                       # 靠背背面 q
def SB(cx,x,h,q): x,h,q=np.broadcast_arrays(x,h,q);return np.stack([cx+x,.085+h*S17-q*C17,.505+h*C17+q*S17],-1)
