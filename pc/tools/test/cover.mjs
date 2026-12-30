// 封面：W=1920 H=1080 DPR=1.333 cap.mjs <dist> cover.mjs <名> <px,py,pz> <tx,ty,tz> <fov> <左界,右界,上界,下界> <终点x,终点y> [曝光] [虚化] [水汽几成]
// 固定机位，把框里冲干净，最后停在终点、水还开着
import {boot} from './lib.mjs';
export default async(c)=>{const p=c.page,[n,P,T,fov,R,E,ex='1.12',bl='.1',ms='.3']=c.args,sh=await boot(c),N=(s)=>s.split(',').map(Number);
 await p.evaluate(([P,T,fov,R,E,ex,bl,ms])=>{const G=__gameApp,s=G.s,C=s.v.camera,U=s.v.U.shared;ST(0,0,1,2);s.camera=()=>{C.position.set(...P);C.lookAt(...T);C.fov=fov;C.updateProjectionMatrix();C.updateMatrixWorld()};G.hud.render=()=>{};G.lens.update=()=>{};s.zoom=1;s.measure=()=>0;s.hint=()=>{};U.uExpo.value*=ex;
  const F=G.view.focus;G.view.focus=(d,dt)=>{F.call(G.view,d,dt);G.view.post.fo.y=bl};const D=G.view.post.run;G.view.post.run=function(...a){const m=this.fog.uMist.value,w=m.w;m.w=w*ms;D.apply(this,a);m.w=w};window.CV={R,E};G.tick(1/60,3)},[N(P),N(T),+fov,N(R),N(E),+ex,+bl,+ms]);
 const [a,b,y1,y0]=N(R),n0=14;for(let r=0;r<n0;r++)await p.evaluate(([r,n0,a,b,y1,y0])=>{const s=__gameApp.s,y=y1+(y0-y1)*r/(n0-1);for(let i=0;i<=46;i++){const x=a+(b-a)*(r%2?i/46:1-i/46)+Math.sin(r*3.7)*.04,q=s.ray(x,y);if(q){s.down?s.move(x,y):s.press(x,y)}else s.release();__gameApp.tick(1/60,1,false)}s.release()},[r,n0,a,b,y1,y0]);
 await p.evaluate(()=>{const G=__gameApp,s=G.s,[ex,ey]=CV.E;for(let i=0;i<70;i++){const k=Math.min(1,i/50),x=ex-.16+.16*k;s.down?s.move(x,ey):s.press(x,ey);G.tick(1/60,1,i>40)}for(let i=0;i<10;i++)G.tick(1/240,1,true)});await sh(n)}
