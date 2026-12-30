import {mkdirSync} from 'fs';import os from 'os';import path from 'path';
export const S=path.join(process.env.TMP_DIR||path.join(os.tmpdir(),'pc-test'),process.env.OUT||'out')+'/';mkdirSync(S,{recursive:true});
// 平台的 CSP 不许 eval，waitForFunction 用不了
export async function ready(p,ms=60000){for(const t=Date.now();Date.now()-t<ms;){if(await p.evaluate(()=>!!(window.__gameApp&&__gameApp.ready)).catch(()=>false))return true;await new Promise(r=>setTimeout(r,40))}throw new Error('一直没到可玩')}
// 打开页面，等封面揭开，停掉实时循环，改成逐帧推进
export async function boot(c){const {page,url}=c;await page.goto(url);await ready(page);
 await page.evaluate(()=>{const G=__gameApp;G.manual(true);window.ST=(k,oi=0,n=30,plan)=>{G.active.jump(k,oi,plan);G.lens.snap=true;G.tick(1/60,n)};for(let i=0;i<9;i++)G.tick(1/60,6,true);window.TK=(st)=>G.s.tasks.map((t,i)=>[t.st,i,t.cam.id]).filter(a=>st===undefined||a[0]===st)});
 return n=>page.screenshot({path:S+(process.env.TAG||'')+n+'.png'})}
// 带着指定的存档重新打开。先离开页面，等它收尾存完再清空重种，免得被它盖掉
export async function reopen(c,local={},cloud={},before){await c.page.goto(c.url+'credits.json');await c.page.evaluate(([l,m])=>{localStorage.clear();for(const k in l)localStorage.setItem(k,typeof l[k]==='string'?l[k]:JSON.stringify(l[k]));const o={};for(const k in m)o[k]=typeof m[k]==='string'?m[k]:JSON.stringify(m[k]);sessionStorage.setItem('s','1');sessionStorage.setItem('m',JSON.stringify(o))},[local,cloud]);if(before)before();const t=Date.now();await c.page.goto(c.url);await ready(c.page);return Date.now()-t}
export const arc=(car,cars,x={})=>({aaa_carwash_10:{v:10,car,cars,nu:0,fu:0,t:Date.now(),got:[],rk:[],tr:[],lot:{},...x}});
// 换车：走车库那条路，等亮灯
export async function setCar(p,key,cars=0,x={}){await p.evaluate(([key,cars,x])=>{const A=__gameApp.active;if(__gameApp.s.key!==key||(__gameApp.active.info.show)||cars)A.change({key,cars,task:0,oi:0,pl:0,...x},true)},[key,cars,x]);await settle(p)}
export async function settle(p,ms=30000){const t=Date.now();while(Date.now()-t<ms){if(await p.evaluate(()=>{const G=__gameApp;G.tick(1/60,6,true);return !G.active.info.swap}))return Date.now()-t;await new Promise(r=>setTimeout(r,12))}return -1}
// 等车内的贴图和着色器在后台备齐
export async function stocked(p,ms=20000){const t=Date.now();while(Date.now()-t<ms){if(await p.evaluate(()=>{const G=__gameApp;if(G.active.info.stock!==false)return true;G.tick(1/60,12,false);return false}))return Date.now()-t;await new Promise(r=>setTimeout(r,10))}return -1}
// 试玩机器人：只通过场景 input() 操作；手速 v（屏宽/秒），朝最近的残留处移动
export async function bot(p){await p.evaluate(()=>{const G=__gameApp;let ptr=[0,0],down=false,tgt=null,re=0,seed=7;const R=()=>(seed=(seed*16807)%2147483647)/2147483647;
 const fix=(x,y)=>{const s=G.s;if(window.PT!=='touch'||s.lo<.05)return [x,y];const k=s.ptr;let p=[x,y];for(let i=0;i<6;i++){s.ptr=p;const l=s.lifted();p=[Math.max(-1,Math.min(1,p[0]+x-l[0])),Math.max(-1,Math.min(1,p[1]+y-l[1]))]}s.ptr=k;return p};
 const inp=(t,x,y)=>{[x,y]=fix(x,y);G.active.input(t,x,y,(x+1)/2*G.hud.w,(1-y)/2*G.hud.h,{pointerId:1,timeStamp:performance.now(),pointerType:window.PT||'mouse'})};
 window.PROBES=()=>{for(const q of [G.s.pk.probe,G.s.pk.wprobe,G.s.interior&&G.s.interior.probe])if(q&&q.mode==='async')q.mode='sync'};PROBES();
 window.LIFT=()=>{if(down){inp('pointerup',...ptr);down=false}};window.BOT=(maxSec,o={})=>{const s=G.s,A=G.active,log=o.log||(o.log={ops:[],key:null});const D=0.0166667,sp=o.v||1.5;let t=0;const k1=o.until??1e9;
  while(t<maxSec){const i=A.info;if(i.end||s.k>=k1)return {...log,end:true};const key=s.k+':'+s.opId;if(key!==log.key){log.key=key;log.cur={k:s.k,id:s.task.cam.id,op:s.opId,t:0,wait:0,p0:-1};log.ops.push(log.cur);tgt=null;re=0}
   const c=log.cur;if(i.moving||i.done||i.swap){if(down){inp('pointerup',...ptr);down=false}c.wait+=D}else{if(c.p0<0)c.p0=+s.measure().toFixed(2);c.t+=D;re-=D;const Y=s.v.camera.aspect>1?1/s.v.camera.aspect:2.1;
    if(s.opId==='pick'){if(re<=0){re=.55;const it=s.interior.props.items.filter(q=>q.d.zone===s.task.cam.id&&!q.state);const vis=it.map(q=>{const w=s.itemNdc(q);return [w.x,w.y,q]}).filter(w=>Math.abs(w[0])<.97&&Math.abs(w[1])<.9);if(vis.length){const q=vis[Math.floor(R()*vis.length)];ptr=[q[0]+(R()-.5)*.05,q[1]+(R()-.5)*.03];inp('pointerdown',...ptr);inp('pointerup',...ptr);down=false;c.taps=(c.taps||0)+1}else c.lost=it.map(q=>q.d.id).join()}}
    else{if(re<=0||!tgt){re=.12;const P=s.probeOf(s.task),op=s.op,L=P.list(s.task.bit,op.only||0);let b=null,bd=1e9,v=s.at.clone(),bj=-1;const H=c.h||(c.h={}),now=c.t;for(const j of L){if(op.ok(P.S,j*4))continue;if(H[j]&&H[j][1]>now)continue;v.set(P.P[j*3],P.P[j*3+1],P.P[j*3+2]);s.toWorld(v,P.G[j]);v.project(s.v.camera);if(Math.abs(v.x)>.99||Math.abs(v.y)>.97)continue;const d=Math.hypot(v.x-ptr[0],(v.y-ptr[1])*Y)*(1+.25*R());if(d<bd){bd=d;b=[v.x,v.y];bj=j}}if(bj>=0&&bd<.10){const h=H[bj]||(H[bj]=[0,0]);h[0]+=.12;if(h[0]>.45){h[0]=0;h[1]=now+4}}if(!b&&(s.opId==='vac'||s.opId==='scrape')&&s.crumbs)for(const D of [s.crumbs,s.inLeaves])for(const d of D.items){if(d.die!==undefined||d.v||!((d.M>>>s.task.bit)&1))continue;v.copy(d.p).project(s.v.camera);if(Math.abs(v.x)>.97||Math.abs(v.y)>.95)continue;const e=Math.hypot(v.x-ptr[0],(v.y-ptr[1])*Y);if(e>.04&&e<bd){bd=e;b=[v.x,v.y]}}tgt=b?[b[0]+(R()-.5)*.05,b[1]+(R()-.5)*.025]:[R()*1.2-.6,R()*1.2-.6]}
     const dx=tgt[0]-ptr[0],dy=tgt[1]-ptr[1],L=Math.hypot(dx,dy*Y)||1,m=Math.min(1,sp*2*D/L);ptr=[ptr[0]+dx*m,ptr[1]+dy*m];if(!down){inp('pointerdown',...ptr);down=true}else inp('pointermove',...ptr);if(m===1)tgt=null}}
   G.tick(D,1,false);t+=D;if(c.t>(o.stuck||70)){c.stuck=+s.measure().toFixed(3);inp('pointerup',...ptr);down=false;return {...log,stuck:true}}}
  return log}})}
