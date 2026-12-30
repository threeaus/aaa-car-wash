// save.mjs <情形…>：存档。wash 真洗几处、切后台、只留云端重进；old 1.0.0 的旧档；pick 两边不一样时挑哪份；late 云端晚到；limit 被限流；guest 没登录；none SDK 没下来；deny 本机也存不了
import {arc,bot,ready,reopen,stocked} from './lib.mjs';
export default async c=>{const p=c.page,E=(f,a)=>p.evaluate(f,a),ok=(n,v,x='')=>console.log(`${v?'  通过':'✗ 不对'} ${n} ${x}`),
  at=()=>E(()=>{const G=__gameApp,i=G.active.info;return {car:G.s.key,k:i.k,oi:i.oi,pl:i.plan,op:i.op,got:[...G.got].join(),rk:JSON.stringify(G.rank),lot:Object.keys(G.lot).join(),room:!!i.room,ask:i.ask}}),show=o=>JSON.stringify(o),
  hide=h=>E(h=>{Object.defineProperty(document,'hidden',{value:h,configurable:true});document.dispatchEvent(new Event('visibilitychange'))},h),calls=n=>E(n=>(__toy.calls[n]||[]).length,n),cloud=()=>E(()=>({...__toy.store})),sl=c.sleep,
  // 实时循环停掉，走几百帧，等它把手上这台摆好
  calm=async()=>{for(let i=0;i<200;i++){if(await E(()=>{const G=__gameApp;G.manual(true);G.tick(1/60,4,false);return !G.active.info.swap&&!G.active.info.moving}))break;await sl(15)}await stocked(p)};
 const wash=async(k,n,pl)=>{await E(([k,pl])=>{__gameApp.manual(true);window.ST=(k,oi=0,n=30,plan)=>{__gameApp.active.jump(k,oi,plan);__gameApp.tick(1/60,n)};ST(k,0,2,pl)},[k,pl]);await stocked(p);await bot(p);await E(([k,n])=>{const L={until:k+n};for(let i=0;i<40;i++){PROBES();const r=BOT(3,L);if(r.end||r.stuck)break}LIFT();__gameApp.tick(1/60,30,false)},[k,n])};
 await p.goto(c.url);await ready(p);
 for(const what of c.args){console.log('—',what);
  if(what==='wash'){
   await reopen(c);await wash(30,4,0);await sl(300);const n0=await calls('setCloudStorage');await hide(true);await sl(400);const a=await at(),m0=await E(()=>JSON.stringify(__gameApp.lot[0])),S=await cloud(),big=Object.entries(S).map(([k,v])=>[k,new TextEncoder().encode(v).length]);
   ok('切后台写云端',(await calls('setCloudStorage'))>n0||n0>0,show(big));ok('每条不超过 1024 字节',big.every(q=>q[1]<=1024));ok('没有被拒的写入',!(await calls('坏写入')));
   const L=await E(()=>localStorage.getItem('aaa_carwash_10'));await reopen(c,{},S);const b=await at(),m1=await E(()=>JSON.stringify(__gameApp.lot[0]));ok('只剩云端，接着洗',b.car===a.car&&b.k>=a.k-1&&b.k<=a.k,show([a,b]));ok('车里的格子图一字不差',JSON.parse(m0).mp&&JSON.parse(m0).mp===JSON.parse(m1).mp,JSON.parse(m0).mp?.length+' 字');
   await reopen(c,{aaa_carwash_10:L},{});const d=await at();ok('只剩本机，接着洗',d.k===b.k,show(d));}
  if(what==='old'){
   const o={v:6,car:'sedan',cars:4,task:30,md:3,got:[0,4],rk:[1,-1,-1,-1,0]};await reopen(c,{aaa_carwash:o},{});await calm();let a=await at();ok('旧档在本机',a.car==='sedan'&&a.k>0&&a.pl===2,show(a));await reopen(c,{},{aaa_carwash:{...o,car:'suv',cars:1}});await calm();a=await at();ok('旧档在云端',a.car==='suv'&&a.k>0&&a.pl===2,show(a));
   await hide(true);await sl(300);ok('旧键原样留着',(await cloud()).aaa_carwash===JSON.stringify({...o,car:'suv',cars:1}));}
  if(what==='pick'){
   const T=Date.now(),rec=(k)=>({task:k,oi:0,pl:0,w:300,op:'dry'}),zero=(o)=>Array.from({length:12},(_,i)=>o[i]||0),head=(car,cars,t,ct,x={})=>JSON.stringify({v:10,car,cars,nu:0,fu:0,t,ct:zero(ct),got:[],rk:[],tr:[],...x});
   await reopen(c,arc('sedan',0,{t:T-9e5,ct:zero({0:T-9e5}),lot:{0:rec(22)},got:[1],rk:[-1,2]}),{aaa_carwash_h:head('sport',2,T-1000,{10:T-1000,1:0},{got:[1,5],rk:[-1,0,-1,-1,-1,1]}),aaa_carwash_c10:JSON.stringify({...rec(24),at:T-1000})});await calm();let a=await at();
   ok('云端新：跟云端那台',a.car==='sport'&&a.k===24,show(a));ok('两边的记录都在',a.lot==='0,10'&&a.got==='1,5',show(a));ok('评级取最好的',a.rk==='{"1":0,"5":1}',a.rk);
   await reopen(c,arc('sedan',0,{t:T,ct:zero({0:T}),lot:{0:rec(25)}}),{aaa_carwash_h:head('sport',2,T-9e5,{10:T-9e5,0:T-9e5}),aaa_carwash_c10:JSON.stringify({...rec(24),at:T-9e5}),aaa_carwash_c0:JSON.stringify({...rec(12),at:T-9e5})});await calm();a=await at();ok('本机新：跟本机那台',a.car==='sedan'&&a.k===25&&a.lot==='0,10',show(a));
   await reopen(c,arc('sedan',0),{aaa_carwash_h:'{坏掉的',aaa_carwash_c0:'x'});a=await at();ok('云端坏了：照常开',a.car==='sedan',show(a));await reopen(c,{aaa_carwash_10:'{坏'},{});a=await at();ok('本机坏了：照常开',a.car==='sedan',show(a));}
  if(what==='late'){// 环境变量 SLOW=4000
   const T=Date.now(),cl=()=>({aaa_carwash_h:JSON.stringify({v:10,car:'suv',cars:1,nu:0,fu:0,t:T,ct:Array.from({length:12},(_,i)=>i===5?T:0),got:[8],rk:[],tr:[]}),aaa_carwash_c5:JSON.stringify({task:23,oi:0,pl:0,w:500,op:'dry',at:T})});
   await reopen(c,{},cl());let a=await at();ok('没等云端先开了',a.car==='sedan'&&a.k===0,show(a));for(let i=0;i<120;i++){await sl(100);a=await at();if(a.car==='suv'&&await E(()=>!__gameApp.active.info.swap))break}a=await at();ok('人没动手：换到云端那台',a.car==='suv'&&a.k===23,show(a));
   await reopen(c,{},cl());await sl(300);await p.mouse.move(c.W/2,c.H*.5);await p.mouse.down();for(let i=0;i<30;i++){await p.mouse.move(c.W/2+60*Math.sin(i/5),c.H*.5);await sl(16)}await p.mouse.up();await sl(5000);a=await at();ok('已经动手：手上不变，记录并进来',a.car==='sedan'&&a.lot.split(',').includes('5')&&a.got==='8',show(a));}
  if(what==='limit'){
   await reopen(c);await E(()=>{__toy.bad=true;const G=__gameApp;G.manual(true);const A=G.active;window.go=(k)=>{A.go(k);G.tick(1/60,4,false)};go(6);go(14);go(20)});await sl(700);const n=await calls('setCloudStorage');await E(()=>{go(24);go(29)});await hide(true);await sl(400);ok('限流后不连着撞',(await calls('setCloudStorage'))<=n+1,show([n,await calls('setCloudStorage'),await E(()=>__gameApp.store.hold)]));ok('本机照样存着',!!(await E(()=>localStorage.getItem('aaa_carwash_10'))))}
  if(what==='guest'||what==='none'){await E(()=>{const G=__gameApp;G.manual(true);for(const k of [6,14,20,24]){G.active.go(k);G.tick(1/60,4,false)}});await sl(500);const a=await at();ok('没有云端也照常洗、照常存',JSON.parse(await E(()=>localStorage.getItem('aaa_carwash_10'))||'null')!==null,show(a));ok('不弹提示',await E(()=>document.getElementById('note').className===''));if(what==='guest')ok('没登录就不再打扰云端',(await calls('getCloudStorage'))<=1&&(await calls('setCloudStorage'))===0,show([await calls('getCloudStorage'),await calls('setCloudStorage')]));await p.reload();await ready(p);const b=await at();ok('重进接着洗',b.k===a.k,show(b))}
  if(what==='deny'){await E(()=>{Storage.prototype.setItem=()=>{throw new Error('QuotaExceeded')};const G=__gameApp;G.manual(true);for(const k of [6,14]){G.active.go(k);G.tick(1/60,4,false)}});await sl(300);ok('提示一次',await E(()=>document.getElementById('note').className==='on'),await E(()=>document.getElementById('note').textContent))}
 }}
