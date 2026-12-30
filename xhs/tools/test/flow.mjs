// 收工 → 评级 → 下一辆（跨车型加载）→ 展柜 → 存档
import {boot,S} from './lib.mjs';
export default async c=>{const p=c.page;await boot(c);const run=(f,a)=>p.evaluate(f,a),sleep=c.sleep;
 for(let r=0;r<4;r++){await run(()=>{const s=__gameApp.s;ST(s.tasks.length-1,0,10);s.mark=[19.4,20];__gameApp.active.finish()});
  const o=await run(()=>{const G=__gameApp;let n=0;while(G.active.info.show.ph!==2&&n++<1200)G.tick(1/60,1,false);G.tick(1/60,260);return JSON.stringify([G.s.key,G.s.rank,G.rank,G.active.info.open])});await p.screenshot({path:`${S}f${r}a.png`});
  await run(()=>__gameApp.active.press('next'));let t=Date.now(),mx=0;for(let i=0;i<400;i++){const e=await run(()=>{const t=performance.now();__gameApp.tick(1/60,2,false);return [__gameApp.active.info.swap,performance.now()-t]});mx=Math.max(mx,e[1]);if(!e[0])break;await sleep(16)}
  await run(()=>__gameApp.tick(1/60,60));await p.screenshot({path:`${S}f${r}b.png`});console.log('[flow]',r,o,'→',await run(()=>JSON.stringify([__gameApp.s.key,__gameApp.s.k,__gameApp.view.renderer.info.memory])),Date.now()-t,'ms 最长步',mx.toFixed(0),'档',await run(()=>__xhs.store.aaa_carwash))}
 await run(()=>{const G=__gameApp;G.active.press('gal');G.tick(1/60,80)});await sleep(500);await run(()=>__gameApp.tick(1/60,30));await p.screenshot({path:`${S}fcab.png`})}
