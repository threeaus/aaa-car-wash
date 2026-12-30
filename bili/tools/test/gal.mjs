// 横屏车库的照片：W=1920 H=1200 DPR=2 cap.mjs <dist> gal.mjs <车> <车漆编号,…> <az,el,dist,tx,ty,tz,fov> [再来一组机位 …]，出 <车><编号>[-组].png，缩一半存成 bili/assets/show-<车><编号>.jpg
import {boot,settle,S} from './lib.mjs';import {writeFileSync} from 'fs';
export default async(c)=>{const p=c.page,[car,ns,...views]=c.args;await boot(c);
 for(const n of ns.split(',').map(Number)){await p.evaluate(([key,cars])=>__gameApp.active.change({key,cars,task:0,show:true},true),[car,n]);await settle(p);
  for(const [j,v] of views.entries()){await p.evaluate(([az,el,d,tx,ty,tz,fov])=>{const G=__gameApp,s=G.s,D=Math.PI/180,U=G.view.U.shared,T=G.active.tour;G.view.setHD(true);G.hud.render=r=>r.clearDepth();G.lens.update=()=>{};s.zoom=1;T.stop();
   const a=az*D,e=el*D,q={p:[tx+d*Math.sin(a)*Math.cos(e),ty+d*Math.sin(e),tz+d*Math.cos(a)*Math.cos(e)],t:[tx,ty,tz],fov};
   for(let i=0;i<90;i++){s.rail.snap(q);s.ry=s.rp=s.offY=s.offP=0;s.time=0;G.view.car.u.uDrl.value=1;G.tick(1/60,1,false)}U.uFade.value=U.uLamp.value=1;G.view.now=true;G.tick(0,2,true)},v.split(',').map(Number));
   writeFileSync(`${S}${car}${n}${views.length>1?'-'+j:''}.png`,await p.screenshot({type:'png'}))}}};
