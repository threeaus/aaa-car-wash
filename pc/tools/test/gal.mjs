// 车库照片与静帧：W=1920 H=1200 DPR=1.25 cap.mjs <dist> gal.mjs <车> <车漆编号,…> <az,el,dist,tx,ty,tz,fov[,虚化,曝光]> [再来一组机位 …]，出 <TAG><车><编号>[-组].png
// 定住机位后连画六十帧，让时间抗锯齿把边缘和倒影都收干净
import {boot,settle,S} from './lib.mjs';import {writeFileSync} from 'fs';
export default async(c)=>{const p=c.page,[car,ns,...views]=c.args,T0=process.env.TAG||'';await boot(c);
 for(const n of ns.split(',').map(Number)){await p.evaluate(([key,cars])=>__gameApp.active.change({key,cars,task:0,show:true},true),[car,n]);await settle(p);
  for(const [j,v] of views.entries()){await p.evaluate(([az,el,d,tx,ty,tz,fov,blur=0.16,ex=1])=>{const G=__gameApp,s=G.s,D=Math.PI/180,U=G.view.U.shared,T=G.active.tour;G.hud.render=()=>{};G.lens.update=()=>{};s.zoom=1;T.stop();if(!window.E0)window.E0=U.uExpo.value;
   const a=az*D,e=el*D,q={p:[tx+d*Math.sin(a)*Math.cos(e),ty+d*Math.sin(e),tz+d*Math.cos(a)*Math.cos(e)],t:[tx,ty,tz],fov};
   for(let i=0;i<60;i++){s.rail.snap(q);s.ry=s.rp=s.offY=s.offP=0;s.time=0;G.view.car.u.uDrl.value=1;G.tick(1/60,1,false)}
   const F=G.view.focus;G.view.focus=()=>{};const f=G.view.post.fo;f.x=d-1.6;f.y=blur;f.w=0.35+f.x*0.42;U.uFade.value=U.uLamp.value=1;U.uExpo.value=E0*ex;U.uSweep.value.set(-9,0);
   for(let i=0;i<60;i++){s.rail.snap(q);U.uTime.value+=1/60;G.tick(0,1,true)}G.view.focus=F},v.split(',').map(Number));
   writeFileSync(`${S}${T0}${car}${n}${views.length>1?'-'+j:''}.png`,await p.screenshot({type:'png'}))}}};
