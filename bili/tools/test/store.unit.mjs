// 存档拆合的单元检查：12 台车都写满，拆成云端的小条再拼回来，要和原来一模一样。
// esbuild store.unit.mjs --bundle --platform=node --format=esm --alias:three=<game/vendor/three/build/three.module.js> --define:window=globalThis '--define:document={}' --outfile=<临时>.mjs，再用 node 跑
import { merge, split, join } from '../../src/store.js';
const rnd=(n)=>Array.from({length:n},()=>'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'[Math.random()*64|0]).join(''),T=Date.now();let bad=0;const ok=(n,v,x='')=>{if(!v)bad++;console.log(v?'  通过':'✗ 不对',n,x)};
const full=(len)=>{const lot={},ct=[];for(let c=0;c<12;c++){lot[c]={task:70,oi:2,pl:2,q:[1234567,999],sd:123456789,mp:rnd(len),w:999,op:'towel'};ct[c]=T-c*1000}return {v:10,car:'suv',cars:3,nu:0,fu:2,got:[0,1,2,3,4,5,6,7,8,9,10,11],rk:Array(12).fill(0),tr:Array(12).fill(2),lot,t:T,ct}};
const size=(s)=>new TextEncoder().encode(s).length,sort=(o)=>o&&typeof o==='object'&&!Array.isArray(o)?Object.fromEntries(Object.keys(o).sort().filter(k=>o[k]!==undefined).map(k=>[k,sort(o[k])])):o,same=(a,b)=>JSON.stringify(sort(a))===JSON.stringify(sort(b));
for(const len of [0,1,999,1000,1001,3000,5999,6000]){const a=full(len);if(!len)for(const c in a.lot)delete a.lot[c].mp;const s=split(a),K=Object.keys(s);ok(`格子图 ${len} 字`,same(join(s),{...a,v:10}),`${K.length} 个键 最大 ${Math.max(...K.map(k=>size(s[k])))} 字节`);ok('  键数 ≤128、值 ≤1024、键名合规',K.length<=128&&K.every(k=>size(s[k])<=1024&&/^[A-Za-z0-9_-]{1,128}$/.test(k)&&!k.startsWith('__')))}
{const a=full(7000),j=join(split(a));ok('太大的格子图：丢图不丢进度',j.lot[3].task===70&&j.lot[3].mp===undefined)}
{const a=full(2500),s=split(a);delete s.aaa_carwash_m3_1;const j=join(s);ok('少一片：这台不要图，别的不受影响',j.lot[3].mp===undefined&&j.lot[3].task===70&&j.lot[4].mp===a.lot[4].mp)}
{const a=full(100),s=split(a);const h=JSON.parse(s.aaa_carwash_h);h.ct[2]=T+5;s.aaa_carwash_h=JSON.stringify(h);const j=join(s);ok('洗完后留下的旧记录不认',j.lot[2]===undefined&&!!j.lot[1])}
{const a=full(10),b=full(20);b.t=T+9;b.car='sport';b.ct[1]=T-5e6;delete b.lot[5];b.ct[5]=T+9;const m=merge(a,b),n=merge(b,a);ok('合并与先后无关',same(m,n));ok('跟较新的那台',m.car==='sport');ok('各车看各的时间',m.lot[1].mp===a.lot[1].mp&&m.lot[0]!==undefined);ok('新的那份洗完了，旧记录不回来',m.lot[5]===undefined)}
ok('都没有',merge(null,null)===null&&join({})===null);
console.log(bad?'有 '+bad+' 处不对':'全部通过');
