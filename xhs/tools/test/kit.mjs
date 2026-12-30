import { mkdirSync } from 'fs';
// 页面不许 eval，playwright 的 waitForFunction 用不了，自己隔一会儿问一次
export const until = async (c, f, ms = 50000, arg) => { for (const t = Date.now(); Date.now() - t < ms; await c.sleep(30)) if (await c.page.evaluate(f, arg).catch(() => false)) return Date.now() - t; throw new Error('等不到 ' + String(f).slice(0, 90)); };
export const ready = (c, ms) => until(c, () => !!(window.__gameApp && __gameApp.ready) || (document.getElementById('boot') || {}).className === 'stop', ms);
// 进页面前装好：报错收进 ERRS；HOST 管切后台、回前台、看存下的档
export const REC = (task, pl, oi = 0, w = 300, op = 'jet', x = {}) => ({ task, oi, pl, q: [300, 3], w, op, ...x }), ARC = (o) => ({ v: 10, car: 'sedan', cars: 0, nu: 0, fu: 0, got: [], rk: [], tr: [], lot: {}, ...o });
export async function host(c, arc) {
  mkdirSync(c.out, { recursive: true }); await c.page.addInitScript((a) => { if (location.protocol === 'about:') return;
    window.ERRS = []; addEventListener('error', (e) => ERRS.push('页面 ' + (e.message || (e.target && e.target.src)))); addEventListener('unhandledrejection', (e) => ERRS.push('承诺 ' + ((e.reason && e.reason.message) || e.reason))); for (const k of ['error', 'warn']) { const f = console[k]; console[k] = function (...q) { ERRS.push(q.map(String).join(' ').slice(0, 300)); return f.apply(this, q); }; }
    const vis = (h) => { Object.defineProperty(document, 'hidden', { get: () => h, configurable: true }); Object.defineProperty(document, 'visibilityState', { get: () => (h ? 'hidden' : 'visible'), configurable: true }); document.dispatchEvent(new Event('visibilitychange')); };
    window.HOST = { bg: () => vis(true), fg: () => vis(false), get arc() { return __xhs.store.aaa_carwash; }, get saves() { return __xhs.calls.setStorage || []; } };
    if (a !== null && !sessionStorage.getItem('m')) __xhs.store.aaa_carwash = a;
  }, arc === undefined ? null : typeof arc === 'string' ? arc : JSON.stringify(arc));
}
const drive = () => { const G = __gameApp; G.manual(true); window.ST = (k, oi = 0, n = 30, plan) => { G.active.jump(k, oi, plan); G.tick(1 / 60, n); };
  window.W_ = (pts, sec) => { const s = G.s, n = Math.round(sec * 60); for (let i = 0; i < n; i++) { const f = i / (n - 1) * (pts.length - 1), k = Math.min(pts.length - 2, Math.floor(f)), t = f - k, x = pts[k][0] * (1 - t) + pts[k + 1][0] * t, y = pts[k][1] * (1 - t) + pts[k + 1][1] * t; if (!s.down) s.press(x, y); else s.move(x, y); G.tick(1 / 60, 1, false); } G.tick(1 / 60); }; };
// 开场后停住实时循环，由脚本一帧帧推
export async function boot(c, arc) { const p = c.page; if (!c.hosted) { c.hosted = true; await host(c, arc); } await p.goto(c.url); await ready(c); await p.evaluate(drive); await tools(p); await bot(p); return (n) => p.screenshot({ path: `${c.out}/${n}.png` }); }
// 整页重开：存下的档跟着走
export async function reopen(c) { const p = c.page; await p.goto('about:blank'); await p.goto(c.url); await ready(c); await p.evaluate(drive); await tools(p); await bot(p); }
// 每个状态量都得是数：界面上一处算坏了会一直坏下去
export const sane = (p) => p.evaluate(() => { const bad = [], see = (n, o) => { for (const k of Object.keys(o)) if (typeof o[k] === 'number' && o[k] !== o[k]) bad.push(n + '.' + k); }; see('hud', __gameApp.hud); see('s', __gameApp.s); see('info', __gameApp.active.info); return bad.concat(ERRS.slice(0, 4)); });

// 试玩机器人：只通过场景 input() 操作；手速 v(屏宽/秒)，朝最近的残留处移动
export async function bot(p){await p.evaluate(()=>{const G=__gameApp,V=[];let ptr=[0,0],down=false,tgt=null,re=0,seed=7;const R=()=>(seed=(seed*16807)%2147483647)/2147483647;
 const fix=(x,y)=>{const s=G.s;if(window.PT!=='touch'||s.lo<.05)return [x,y];const k=s.ptr;let p=[x,y];for(let i=0;i<6;i++){s.ptr=p;const l=s.lifted();p=[Math.max(-1,Math.min(1,p[0]+x-l[0])),Math.max(-1,Math.min(1,p[1]+y-l[1]))]}s.ptr=k;return p};
 const inp=(t,x,y)=>{[x,y]=fix(x,y);return inp0(t,x,y)},inp0=(t,x,y)=>G.active.input(t,x,y,(x+1)/2*G.hud.w,(1-y)/2*G.hud.h,{pointerId:1,timeStamp:performance.now(),pointerType:window.PT||'mouse'});
 for(const q of [G.s.pk.probe,G.s.pk.wprobe,G.s.interior&&G.s.interior.probe])if(q&&q.mode==='async')q.mode='sync';
 window.LIFT=()=>{if(down){inp('pointerup',...ptr);down=false}};window.BOT=(maxSec,o={})=>{const s=G.s,A=G.active,log=o.log||(o.log={ops:[],cam:[],key:null});const D=0.0166667,sp=o.v||1.5;let t=0;const k1=o.until??1e9;
  while(t<maxSec){const i=A.info;if(i.end||i.off||s.k>=k1)return {...log,end:true,off:i.off};const key=s.k+':'+s.opId;if(key!==log.key){log.key=key;log.cur={k:s.k,id:s.task.cam.id,op:s.opId,t:0,wait:0,p0:-1};log.ops.push(log.cur);tgt=null;re=0}
   const c=log.cur;if(i.moving||i.done||i.swap){if(down&&o.hold){ptr=[ptr[0]+Math.sin(t*9)*.004,ptr[1]];inp('pointermove',...ptr);c.wait+=D}else if(down){inp('pointerup',...ptr);down=false;c.wait+=D}else c.wait+=D}else{if(c.p0<0)c.p0=+s.measure().toFixed(2);c.t+=D;re-=D;
    if(s.opId==='pick'){if(re<=0){re=.55;const it=s.interior.props.items.filter(q=>q.d.zone===s.task.cam.id&&!q.state);const vis=it.map(q=>{const w=s.itemNdc(q);return [w.x,w.y,q]}).filter(w=>Math.abs(w[0])<.97&&Math.abs(w[1])<.9);if(vis.length){const q=vis[Math.floor(R()*vis.length)];ptr=[q[0]+(R()-.5)*.05,q[1]+(R()-.5)*.03];inp('pointerdown',...ptr);inp('pointerup',...ptr);down=false;c.taps=(c.taps||0)+1}else c.lost=it.map(q=>q.d.id).join()}}
    else{if(re<=0||!tgt){re=.12;const P=s.probeOf(s.task),op=s.op,L=P.list(s.task.bit,op.only||0);let b=null,bd=1e9,v=s.at.clone(),bj=-1;const H=c.h||(c.h={}),now=c.t;for(const j of L){if(op.ok(P.S,j*4))continue;if(H[j]&&H[j][1]>now)continue;v.set(P.P[j*3],P.P[j*3+1],P.P[j*3+2]);s.toWorld(v,P.G[j]);v.project(s.v.camera);if(Math.abs(v.x)>.99||Math.abs(v.y)>.97)continue;const d=Math.hypot(v.x-ptr[0],(v.y-ptr[1])*2.1)*(1+.25*R());if(d<bd){bd=d;b=[v.x,v.y];bj=j}}if(bj>=0&&bd<.10){const h=H[bj]||(H[bj]=[0,0]);h[0]+=.12;if(h[0]>.45){h[0]=0;h[1]=now+4}}if(!b&&(s.opId==='vac'||s.opId==='scrape')&&s.crumbs)for(const D of [s.crumbs,s.inLeaves])for(const d of D.items){if(d.die!==undefined||d.v||!((d.M>>>s.task.bit)&1))continue;v.copy(d.p).project(s.v.camera);if(Math.abs(v.x)>.97||Math.abs(v.y)>.95)continue;const e=Math.hypot(v.x-ptr[0],(v.y-ptr[1])*2.1);if(e>.04&&e<bd){bd=e;b=[v.x,v.y]}}tgt=b?[b[0]+(R()-.5)*.05,b[1]+(R()-.5)*.025]:[R()*1.2-.6,R()*1.2-.6]}
     const dx=tgt[0]-ptr[0],dy=tgt[1]-ptr[1],L=Math.hypot(dx,dy*2.1)||1,m=Math.min(1,sp*2*D/L);ptr=[ptr[0]+dx*m,ptr[1]+dy*m];if(!down){inp('pointerdown',...ptr);down=true}else inp('pointermove',...ptr);if(m===1)tgt=null}}
   G.tick(D,1,false);t+=D;if(o.cam){const C=s.v.camera;log.cam.push([C.position.x,C.position.y,C.position.z,C.quaternion.x,C.quaternion.y,C.quaternion.z,C.quaternion.w,s.k])}if(c.t>(o.stuck||70)){c.stuck=+s.measure().toFixed(3);inp('pointerup',...ptr);down=false;return {...log,stuck:true}}}
  return log}})}

// 等车内的贴图和着色器在后台备齐（真人玩到车门口早就齐了）；显卡的答复只在两次调用之间到，所以小步快进、反复让出
export async function stocked(p,ms=20000){const t=Date.now();while(Date.now()-t<ms){if(await p.evaluate(()=>{const G=__gameApp;if(G.active.info.stock!==false)return true;G.tick(1/60,12,false);return false}))return Date.now()-t;await new Promise(r=>setTimeout(r,10))}return -1}

// 点按钮、等换车、核对
export async function tools(p){await p.evaluate(()=>{const G=__gameApp,D=1/60;const e=()=>({pointerId:9,timeStamp:performance.now(),pointerType:'touch'});
 window.HAS=id=>G.hud.hits.some(h=>h.id===id);window.IDS=()=>G.hud.hits.map(h=>h.id).join();
 window.TAP=id=>{const h=G.hud.hits.find(h=>h.id===id);if(!h)return 0;const X=h.x+h.w/2,Y=h.y+h.h/2;for(const t of ['pointerdown','pointerup'])G.active.input(t,X/G.hud.w*2-1,1-Y/G.hud.h*2,X,Y,e());return 1};
 const nap=ms=>new Promise(r=>setTimeout(r,ms));window.NAP=nap;
 // 一直走到不在换车、镜头也停了（最多 ms 真实毫秒）；still=false 时换完车就回
 window.SETTLE=async(ms=25000,still=true)=>{const t0=performance.now();let T=0;while(performance.now()-t0<ms){G.tick(D,2,false);T+=2*D;const I=G.active.info;if(I.swap||!I.stock)await nap(6);else if((T/D|0)%30===0)await nap(4);if(!I.swap&&!I.cab&&(!still||!I.moving&&!I.pend||I.ask))return +T.toFixed(1)}return -1};
 window.OPEN=async()=>{for(let i=0;i<30&&!HAS('gar')&&!HAS('gal');i++){G.tick(D,2,false);await nap(3)}const n=TAP('gar')||TAP('gal');if(!n)return '没有车库按钮：'+IDS();for(let i=0;i<20;i++){G.tick(D,3,false);await nap(4)}return G.active.info.cab?'':'没打开'};
 window.SEL=async(cell)=>{TAP('m'+(cell>>2));for(let i=0;i<4;i++)G.tick(D,3,false);TAP('c'+(cell&3));for(let i=0;i<14;i++){G.tick(D,3,false);await nap(4)}return G.active.info.cab&&G.active.info.cab.sel===cell?'':'没选中 '+cell+' '+JSON.stringify(G.active.info.cab)};
 window.NOW=()=>{const s=G.s,I=G.active.info;return {key:s.key,n:s.interior.props.n,pl:s.plan,k:s.k,oi:s.oi,op:s.opId,room:I.room,ask:I.ask,end:I.end,live:I.live,anew:I.anew}};
 window.LOT=()=>Object.fromEntries(Object.entries(G.lot).map(([c,r])=>[c,[r.pl,r.task,r.oi,r.op,r.w,r.mp?r.mp.length:0]]));
 // 三张污渍判定的平均值，看恢复得像不像
 window.AVG=(P,bit)=>{const L=bit===undefined?null:P.list(bit),n=L?L.length:P.count,v=[0,0,0,0];for(let a=0;a<n;a++){const i=L?L[a]:a;for(let j=0;j<4;j++)v[j]+=P.S[i*4+j]/n}return v.map(x=>+x.toFixed(2))};
 window.FRESH=async()=>{for(const P of [G.s.pk.probe,G.s.pk.wprobe,G.s.interior.probe])P.now&&P.now();await nap(5)}})}

// 换一份存档重新打开；不让正要关掉的这一页把旧进度写回去
export async function withArc(c, arc) { const p = c.page; if (!c.hosted) return boot(c, arc); await p.evaluate((a) => { __xhs.keep = () => {}; sessionStorage.setItem('m', JSON.stringify({ aaa_carwash: a })); }, typeof arc === 'string' ? arc : JSON.stringify(arc)); await reopen(c); }
