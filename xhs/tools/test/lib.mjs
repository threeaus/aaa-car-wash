export const S='/private/tmp/claude-501/-Volumes-ORICO----------/8e2737a4-4e47-41e5-bc65-575dc0f01d1e/scratchpad/x/shots/';
export async function boot(c,scene='detail'){const {page,url}=c;await page.goto(url);for(let i=0;i<900;i++){if(await page.evaluate(()=>!!(window.__gameApp&&__gameApp.ready)))break;await new Promise(r=>setTimeout(r,60))}
 await page.evaluate((sc)=>{const G=__gameApp;G.manual(true);if(sc!='feed')G.to(sc)},scene);
 await page.evaluate(()=>{const G=__gameApp;window.W=(pts,sec)=>{const s=G.s;const n=Math.round(sec*60);for(let i=0;i<n;i++){const f=i/(n-1)*(pts.length-1),k=Math.min(pts.length-2,Math.floor(f)),t=f-k;const x=pts[k][0]*(1-t)+pts[k+1][0]*t,y=pts[k][1]*(1-t)+pts[k+1][1]*t;if(!s.down)s.press(x,y);else s.move(x,y);G.tick(1/60,1,false)}G.tick(1/60)};
  window.ST=(k,oi=0,n=30)=>{G.active.jump(k,oi);G.tick(1/60,n)};window.TK=(st)=>G.s.tasks.map((t,i)=>[t.st,i,t.cam.id]).filter(a=>st===undefined||a[0]===st)});
 return n=>page.screenshot({path:S+n+'.png'})}

export async function setCar(p,car){const c=await p.evaluate(()=>__gameApp.view.pack.key);if(c!==car)console.log('CAR MISMATCH',c,car)}
// 试玩机器人：只通过场景 input() 操作；手速 v(屏宽/秒)，朝最近的残留处移动
export async function bot(p){await p.evaluate(()=>{const G=__gameApp,V=[];let ptr=[0,0],down=false,tgt=null,re=0,seed=7;const R=()=>(seed=(seed*16807)%2147483647)/2147483647;
 const inp=(t,x,y)=>G.active.input(t,x,y,(x+1)/2*G.hud.w,(1-y)/2*G.hud.h,{pointerId:1,timeStamp:performance.now()});
 for(const q of [G.s.pk.probe,G.s.pk.wprobe,G.s.interior&&G.s.interior.probe])if(q&&q.mode==='async')q.mode='sync';
 window.BOT=(maxSec,o={})=>{const s=G.s,A=G.active,log=o.log||(o.log={ops:[],cam:[],key:null});const D=0.0166667,sp=o.v||1.5;let t=0;const k1=o.until??1e9;
  while(t<maxSec){const i=A.info;if(i.end||s.k>=k1)return {...log,end:true};const key=s.k+':'+s.opId;if(key!==log.key){log.key=key;log.cur={k:s.k,id:s.task.cam.id,op:s.opId,t:0,wait:0,p0:-1};log.ops.push(log.cur);tgt=null;re=0}
   const c=log.cur;if(i.moving||i.done||i.swap){if(down){inp('pointerup',...ptr);down=false}c.wait+=D}else{if(c.p0<0)c.p0=+s.measure().toFixed(2);c.t+=D;re-=D;
    if(s.opId==='pick'){if(re<=0){re=.55;const it=s.interior.props.items.filter(q=>q.d.zone===s.task.cam.id&&!q.state);const vis=it.map(q=>{const w=s.itemNdc(q);return [w.x,w.y,q]}).filter(w=>Math.abs(w[0])<.97&&Math.abs(w[1])<.9);if(vis.length){const q=vis[Math.floor(R()*vis.length)];ptr=[q[0]+(R()-.5)*.05,q[1]+(R()-.5)*.03];inp('pointerdown',...ptr);inp('pointerup',...ptr);c.taps=(c.taps||0)+1}else c.lost=it.map(q=>q.d.id).join()}}
    else{if(re<=0||!tgt){re=.12;const P=s.probeOf(s.task),op=s.op,L=P.list(s.task.bit,op.only||0);let b=null,bd=1e9,v=s.at.clone(),bj=-1;const H=c.h||(c.h={}),now=c.t;for(const j of L){if(op.ok(P.S,j*4))continue;if(H[j]&&H[j][1]>now)continue;v.set(P.P[j*3],P.P[j*3+1],P.P[j*3+2]);s.toWorld(v,P.G[j]);v.project(s.v.camera);if(Math.abs(v.x)>.99||Math.abs(v.y)>.97)continue;const d=Math.hypot(v.x-ptr[0],(v.y-ptr[1])*2.1)*(1+.25*R());if(d<bd){bd=d;b=[v.x,v.y];bj=j}}if(bj>=0&&bd<.10){const h=H[bj]||(H[bj]=[0,0]);h[0]+=.12;if(h[0]>.45){h[0]=0;h[1]=now+4}}tgt=b?[b[0]+(R()-.5)*.05,b[1]+(R()-.5)*.025]:[R()*1.2-.6,R()*1.2-.6]}
     const dx=tgt[0]-ptr[0],dy=tgt[1]-ptr[1],L=Math.hypot(dx,dy*2.1)||1,m=Math.min(1,sp*2*D/L);ptr=[ptr[0]+dx*m,ptr[1]+dy*m];if(!down){inp('pointerdown',...ptr);down=true}else inp('pointermove',...ptr);if(m===1)tgt=null}}
   G.tick(D,1,false);t+=D;if(o.cam){const C=s.v.camera;log.cam.push([C.position.x,C.position.y,C.position.z,C.quaternion.x,C.quaternion.y,C.quaternion.z,C.quaternion.w,s.k])}if(c.t>(o.stuck||70)){c.stuck=+s.measure().toFixed(3);inp('pointerup',...ptr);down=false;return {...log,stuck:true}}}
  return log}})}
