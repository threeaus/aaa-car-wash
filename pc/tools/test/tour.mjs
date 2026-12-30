// tour.mjs <车> [要拍的几样，逗号隔开]：把各种界面状态拍一遍
import {boot,S,bot,setCar,settle,stocked} from './lib.mjs';
export default async c=>{const p=c.page,sh=await boot(c),[car='sedan',only]=c.args,W=(k)=>!only||only.split(',').includes(k),E=(f,a)=>p.evaluate(f,a),tk=(n)=>E(n=>{for(let i=0;i<n;i++)__gameApp.tick(1/60,1,false);__gameApp.tick(1/60,1)},n);
 if(car!=='sedan')await setCar(p,car);await stocked(p);await bot(p);await E(()=>__gameApp.s.setPlan(2));const at=(st,ph)=>E(([st,ph])=>{const T=__gameApp.s.tasks;return T.findIndex(t=>t.st===st&&(ph===undefined||t.ph===ph))},[st,ph]);
 const wash=async(k,oi,sec,name,plan)=>{await E(([k,oi,plan])=>{ST(k,oi,40,plan);PROBES()},[k,oi,plan]);await stocked(p);await E(s=>{const L={until:1e9};window.L0=BOT(s,L)},sec);await sh(name);await E(()=>LIFT())};
 if(W('jet')){await wash(0,0,2.2,'jet',2)}
 if(W('wheel'))await wash(await at(1),1,1.2,'wheel',2);
 if(W('foam'))await wash(await at(2),0,1.6,'foam',2);
 if(W('mitt'))await wash(await at(3),0,2.0,'mitt',2);
 if(W('towel'))await wash((await at(5))+1,0,1.6,'towel',2);
 if(W('oil'))await wash(await at(6),0,1.0,'oil',2);
 if(W('pick')){await E(k=>ST(k,0,90,2),await at(7,0)<0?await at(7):await at(7,0));await stocked(p);await tk(60);await sh('pick')}
 if(W('vac'))await wash(await at(7),1,1.4,'vac',2);
 if(W('scrub'))await wash(await at(7,2),0,1.6,'scrub',2);
 if(W('wipe'))await wash((await at(7,3))+2,0,1.4,'wipe',2);
 if(W('bay'))await wash(await at(8,3)<0?await at(8):await at(8,3),0,1.2,'bay',2);
 if(W('auto')){await E(()=>{const G=__gameApp;for(const c of [0,1])G.got.add(c);G.rank[0]=1;G.rank[1]=0;ST(1,0,40,1)});await tk(30);await sh('auto')}
 if(W('end')){await E(()=>{const G=__gameApp;ST(G.s.tasks.length-1,0,2,2);G.s.polish(2);G.active.finish()});await tk(330);await sh('rank0');await tk(70);await sh('rank1');for(let i=0;i<6;i++){await tk(i?260:200);await sh('tour'+i)}}
 if(W('gar')){await E(()=>{const G=__gameApp;for(const c of [0,1,4,5,9])G.got.add(c);G.rank[4]=0;G.rank[5]=1;G.rank[9]=2;const a=G.active;a.press('gar')});for(let i=0;i<12;i++){await tk(10);await c.sleep(60)}await sh('gar0');await E(()=>{const G=__gameApp;G.lot[6]={task:20,oi:0,pl:0,w:430,op:'dry'};G.active.press('m1')});for(let i=0;i<12;i++){await tk(10);await c.sleep(60)}await sh('gar1');await E(()=>__gameApp.active.press('m2'));for(let i=0;i<12;i++){await tk(10);await c.sleep(60)}await sh('gar2')}
 if(W('ask')){await E(()=>{const G=__gameApp;G.active.press('close');for(const c of [0,1,2,4])G.got.add(c);G.active.change({key:G.s.key,cars:3,task:0,oi:0,pl:0},true)});await settle(p);await tk(120);await sh('ask')}
}
