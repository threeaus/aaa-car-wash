// 原始数组 -> 量化二进制包 + 判定采样点（按每个机位的真实可见性离线算好）
// node pack_car.mjs <raw/车> <外观输出目录> <内饰输出目录> <node 依赖目录> [报告]
import fs from 'fs';import path from 'path';import {createRequire} from 'module';import {pathToFileURL} from 'url';
const [dir,outE,outI,nm]=process.argv.slice(2);const req=createRequire(nm+'/');const {MeshoptEncoder:E}=await import(req.resolve('meshoptimizer'));await E.ready;
const {BVH}=await import(pathToFileURL(path.resolve(new URL('../game/core/bvh.js',import.meta.url).pathname.replace(/%[0-9A-F]{2}/g,m=>m))).href).catch(()=>import(pathToFileURL(decodeURIComponent(new URL('../game/core/bvh.js',import.meta.url).pathname)).href));
const meta=JSON.parse(fs.readFileSync(dir+'/meta.json'));const files={},raw={};const BOX={props:[[-.55,-.06,-.55],1.2],wheel:[[-.45,-.45,-.45],.9]},DEF=[[-3.2,-.1,-3.2],6.4];
const rb=(n,e)=>{const b=fs.readFileSync(`${dir}/${n}.${e}`);return b.buffer.slice(b.byteOffset,b.byteOffset+b.length)};
for(const m of meta.meshes){
 const V0=new Float32Array(rb(m.name,'v')),I=new Uint32Array(rb(m.name,'i')),s=m.stride;raw[m.name]={V:V0,I:I.slice(),s,m};const [remap,n]=E.reorderMesh(I,true,false),V=new Float32Array(n*s);
 for(let i=0;i<m.nv;i++){const r=remap[i];if(r!==0xffffffff)for(let k=0;k<s;k++)V[r*s+k]=V0[i*s+k]}
 const lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9];for(let i=0;i<n;i++)for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],V[i*s+k]);hi[k]=Math.max(hi[k],V[i*s+k])}
 const px=m.mat==='proxy',B=BOX[m.file]||DEF,P=new Uint16Array(n*4);for(let i=0;i<n;i++)for(let k=0;k<3;k++)P[i*4+k]=Math.round((V[i*s+k]-B[0][k])/B[1]*65535);
 const h={name:m.name,group:m.group.replace(/_i$/,''),mat:m.mat,nv:n,ni:I.length,lo,hi,org:B[0],scl:B[1],a:{}},parts=files[m.file]??=[{meshes:[]},[]],L=parts[1];parts[0].meshes.push(h);
 const put=(k,a)=>{L.push(a);h.a[k]=[L.length-1,a.length]};put('p',P);
 if(!px){const N=new Int16Array(n*4),U=new Uint16Array(n*2);for(let i=0;i<n;i++){for(let k=0;k<3;k++)N[i*4+k]=Math.round(Math.max(-1,Math.min(1,V[i*s+3+k]))*32767);for(let k=0;k<2;k++)U[i*2+k]=Math.round(Math.max(0,Math.min(1,V[i*s+6+k]))*65535)}put('n',N);put('u',U)}
 if(s>8){let any=m.file==='wheel';const Q=new Int16Array(n*4);for(let i=0;i<n;i++)for(let k=0;k<3;k++){const x=V[i*s+8+k];if((k===2&&Math.abs(x)>1e-3)||/screen|gauge|decal/.test(m.mat))any=true;Q[i*4+k]=Math.round(Math.max(-1,Math.min(1,x/1.5))*32767);Q[i*4+3]=V[i*s+13]<.1?32767:0}
  const F=new Int16Array(n*2);let seam=false;for(let i=0;i<n;i++)for(let k=0;k<2;k++){const x=V[i*s+11+k];if(Math.abs(x)<.19)seam=true;F[i*2+k]=Math.round(Math.max(-1,Math.min(1,x/.2))*32767)}
  if(any||seam||/leather|suede/.test(m.mat))put('q',Q);if(seam)put('e',F)}
 put('i',n<65536?new Uint16Array(I):I);
}
const T={Uint16Array:1,Int16Array:2,Uint32Array:3};
function emit(p,h,L){let off=0;h.buf=L.map(a=>{const o=off;off+=(a.byteLength+3)&~3;return [T[a.constructor.name],o,a.length]});let j=Buffer.from(JSON.stringify(h));j=Buffer.concat([j,Buffer.alloc((4-(j.length+4)%4)%4,32)]);const b=Buffer.alloc(4+j.length+off);b.writeUInt32LE(j.length,0);j.copy(b,4);L.forEach((a,i)=>Buffer.from(a.buffer,a.byteOffset,a.byteLength).copy(b,4+j.length+h.buf[i][1]));fs.mkdirSync(path.dirname(p),{recursive:true});fs.writeFileSync(p,b);return (b.length/1e6).toFixed(2)}
const OUT={ext:outE+'/ext.bin',proxy:outE+'/px.bin',wheel:outE+'/wheel.bin',int:outI+'/int.bin',iproxy:outI+'/ipx.bin',props:outI+'/props.bin'};const rep=[];
for(const f in files)rep.push(f+' '+emit(OUT[f],files[f][0],files[f][1])+'MB');
// ---- 机位
const D=meta.dims,hl=D.l/2,hw=(D.w_body||D.w)/2,H=D.h,wb=D.wheelbase,R2=Math.PI/180,YM=3.02,car=meta.car;
const mk=(id,az,el,d,t,fov=52)=>{let e=el*R2;if(t[1]+d*Math.sin(e)>YM)e=Math.asin((YM-t[1])/d);return {id,p:[t[0]+d*Math.sin(az*R2)*Math.cos(e),t[1]+d*Math.sin(e),t[2]+d*Math.cos(az*R2)*Math.cos(e)],t,fov}};
const side=(s)=>{const a=s>0?x=>x:x=>360-x,X=v=>v*s,q=car==='suv'?.54:.50;return [mk(s>0?'FL':'FR',a(42),18,3.45,[X(hw*.52),H*q,hl-.72]),mk(s>0?'L1':'R1',a(86),20,3.05,[X(hw*.55),H*q,wb*.20]),mk(s>0?'L2':'R2',a(95),20,3.05,[X(hw*.55),H*q,-wb*.24]),mk(s>0?'RL':'RR',a(139),18,3.45,[X(hw*.52),H*q,-(hl-.72)])]};
// 越野车车身高，单独排机位：取景整体抬高、视角放宽，车顶边梁落在进度条以下
const tall=(s)=>{const a=s>0?x=>x:x=>360-x,X=v=>v*s,y=1.24;return [mk(s>0?'FL':'FR',a(42),19,3.40,[X(hw*.52),y,hl-.72],57),mk(s>0?'L1':'R1',a(86),20,3.10,[X(hw*.55),y,wb*.20],57),mk(s>0?'L2':'R2',a(95),20,3.10,[X(hw*.55),y,-wb*.24],57),mk(s>0?'RL':'RR',a(139),19,3.40,[X(hw*.52),y,-(hl-.72)],57)]};
const SUV=car==='suv',L=(SUV?tall:side)(1),Rr=(SUV?tall:side)(-1).reverse();
const ext=[SUV?mk('F',0,14,3.05,[0,1.14,hl-.25],56):mk('F',0,10,2.95,[0,H*.46,hl-.25]),mk('FT',0,40,3.3,[0,H*.80,hl-(car==='sport'?1.25:car==='suv'?1.5:1.75)]),...L,mk('RT',180,40,3.2,[0,H*.80,-(hl-(car==='suv'?1.35:1.45))]),SUV?mk('R',180,14,3.05,[0,1.20,-(hl-.25)],56):mk('R',180,10,2.95,[0,H*.48,-(hl-.25)]),...Rr];
const wheels=['FL','FR','RL','RR'].map((n,i)=>{const w=meta.wheels[i],W=['FL','FR','RL','RR'].map(k=>meta.wheels.find(q=>(q.c[0]>0)===(k[1]==='L')&&(q.c[2]>0)===(k[0]==='F')))[i];const s=Math.sign(W.c[0]),az=s>0?(n[0]==='F'?80:100):(n[0]==='F'?280:260);return {...mk('W'+n,az,11,1.62,[W.c[0]+s*.08,W.c[1]+.02,W.c[2]],52),w:W}});
// ---- 场景三角形
const rot=(h,open)=>{if(!open||!h)return p=>p;const [x,y,z]=h.axis,l=Math.hypot(x,y,z),u=[x/l,y/l,z/l],a=h.deg*R2,c=Math.cos(a),s=Math.sin(a),o=h.o;return (p,dir)=>{const v=dir?p:[p[0]-o[0],p[1]-o[1],p[2]-o[2]],d=v[0]*u[0]+v[1]*u[1]+v[2]*u[2],r=[v[0]*c+(u[1]*v[2]-u[2]*v[1])*s+u[0]*d*(1-c),v[1]*c+(u[2]*v[0]-u[0]*v[2])*s+u[1]*d*(1-c),v[2]*c+(u[0]*v[1]-u[1]*v[0])*s+u[2]*d*(1-c)];return dir?r:[r[0]+o[0],r[1]+o[1],r[2]+o[2]]}};
const grp=m=>m.group;const wm=meta.wheels.map(w=>({s:Math.sign(w.c[0]),...w}));// 卡钳：右侧整轮转 180 度后会跑到前缘，前轮右/后轮左需要再绕轮轴翻回来
const wx=(w,p,dir,cal)=>{if(cal&&(w.s>0)!==(w.c[2]>0))p=[p[0],-p[1],-p[2]];const q=[p[0]*w.kw*w.s,p[1]*w.k,p[2]*w.k*w.s];return dir?q:[q[0]+w.c[0],q[1]+w.c[1],q[2]+w.c[2]]};
function soup(sel,open){const P=[];for(const n in raw){const r=raw[n];if(!sel(r.m))continue;const X=r.m.file==='wheel'?wm.map(w=>p=>wx(w,p,0,r.m.mat==='caliper')):[rot(meta.hinge[r.m.group.replace(/_i$/,'')],open)];for(const x of X)for(const i of r.I){const k=i*r.s;P.push(...x([r.V[k],r.V[k+1],r.V[k+2]]))}}
 return new BVH({idx:Uint32Array.from({length:P.length/3},(_,i)=>i),pos:Float32Array.from({length:P.length/3*4},(_,i)=>i%4===3?0:P[(i>>2)*3+i%4]*65535),org:[0,0,0],scl:1})}
const SK=/lampin|drl|lampred|lampglass/;let seed=5;const rnd=()=>((seed=(seed*16807)%2147483647)/2147483647);
function sample(sel,n){const T=[];let tot=0;for(const k in raw){const r=raw[k];if(!sel(r.m))continue;for(let i=0;i<r.I.length;i+=3){const a=r.I[i]*r.s,b=r.I[i+1]*r.s,c=r.I[i+2]*r.s,V=r.V,u=[V[b]-V[a],V[b+1]-V[a+1],V[b+2]-V[a+2]],v=[V[c]-V[a],V[c+1]-V[a+1],V[c+2]-V[a+2]],A=.5*Math.hypot(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]);tot+=A;T.push([tot,r,a,b,c])}}
 const S=[];let t=0;for(let i=0;i<n;i++){const x=(i+rnd())/n*tot;while(t<T.length-1&&T[t][0]<x)t++;let u=rnd(),v=rnd();if(u+v>1){u=1-u;v=1-v}const [,r,a,b,c]=T[t],V=r.V,f=k=>V[a+k]*(1-u-v)+V[b+k]*u+V[c+k]*v,N=[f(3),f(4),f(5)],l=Math.hypot(...N)||1;S.push({p:[f(0),f(1),f(2)],n:N.map(q=>q/l),uv:[f(6),f(7)],m:r.m,M:0})}return [S,tot]}
const AS=.47;function basis(c){const f=[c.t[0]-c.p[0],c.t[1]-c.p[1],c.t[2]-c.p[2]],l=Math.hypot(...f);f.forEach((x,i)=>f[i]=x/l);const r=[-f[2],0,f[0]],rl=Math.hypot(...r);r[0]/=rl;r[2]/=rl;const u=[r[1]*f[2]-r[2]*f[1],r[2]*f[0]-r[0]*f[2],r[0]*f[1]-r[1]*f[0]];return {f,r,u,ty:Math.tan(c.fov*R2/2)}}
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
function vis(S,cams,bvh,W,face,mx=.92,my0=-.80,my1=SUV?.60:.74,reach){cams.forEach((c,ci)=>{const B=basis(c);let k=0,G=null;if(reach){const [pb,rr]=reach;G=new Map();for(let iy=0;iy<110;iy++)for(let ix=0;ix<52;ix++){const nx=((ix+.5)/52*2-1)*.96,ny=my0-.03+(iy+.5)/110*(my1-my0+.06),d=B.f.map((f,q)=>f+B.r[q]*nx*B.ty*AS+B.u[q]*ny*B.ty),l=Math.hypot(...d),h=pb.cast(c.p,d.map(x=>x/l),12);if(!h)continue;const key=h.p.map(x=>Math.floor(x/rr)).join();const a=G.get(key);a?a.push(h):G.set(key,[h])}}let miss=0;
 for(const s of S){const [p,n]=W(s),d=[p[0]-c.p[0],p[1]-c.p[1],p[2]-c.p[2]],z=dot(d,B.f);if(z<.05)continue;const x=dot(d,B.r)/z/(B.ty*AS),y=dot(d,B.u)/z/B.ty;if(Math.abs(x)>mx||y<my0||y>my1)continue;const l=Math.hypot(...d),v=d.map(q=>-q/l);if(dot(v,n)<face)continue;if(bvh.cast([p[0]+n[0]*.004+v[0]*.004,p[1]+n[1]*.004+v[1]*.004,p[2]+n[2]*.004+v[2]*.004],v,l-.03))continue;if(G){const rr=reach[1],q=p.map(x=>Math.floor(x/rr));let ok=false;for(let a=-1;a<2&&!ok;a++)for(let b=-1;b<2&&!ok;b++)for(let e=-1;e<2&&!ok;e++){const L=G.get([q[0]+a,q[1]+b,q[2]+e].join());if(L)for(const h of L)if(Math.hypot(h.p[0]-p[0],h.p[1]-p[1],h.p[2]-p[2])<rr&&dot(h.n,n)>-.1){ok=true;break}}if(!ok){miss++;continue}}
 s.M|=1<<ci;k++}c.n=k;c.miss=miss})}
function thin(S,g){const M=new Map();return S.filter(s=>{if(!s.M)return false;const k=s.m.group+s.p.map(x=>Math.floor(x/g)).join()+'|'+s.n.map(x=>Math.round(x*1.2)).join();if(M.has(k)){M.get(k).M|=s.M;return false}M.set(k,s);return true})}
const GC={body:1,cabin:1,doorFL:2,doorRL:1,trunk:3,bay:1,wheel:1};
function pack(p,S,h,B=DEF){const n=S.length,P=new Uint16Array(n*4),N=new Int16Array(n*4),U=new Uint16Array(n*2),M=new Uint32Array(n),C=/rubber/;S.forEach((s,i)=>{for(let k=0;k<3;k++){P[i*4+k]=Math.round((s.p[k]-B[0][k])/B[1]*65535);N[i*4+k]=Math.round(s.n[k]*32767)}P[i*4+3]=GC[s.m.group]||1;N[i*4+3]=s.m.mat==='rubber'?1:s.m.mat==='brake'||s.m.mat==='caliper'?2:0;U[i*2]=Math.round(s.uv[0]*65535);U[i*2+1]=Math.round(s.uv[1]*65535);M[i]=s.M>>>0});return emit(p,{...h,n,org:B[0],scl:B[1]},[P,N,U,M])}
const epx=soup(m=>m.file==='proxy'||m.name==='px_wheel'),ipx=soup(m=>m.file==='iproxy',true);
const cov=(S,tot)=>{let k=0;for(const s of S)if(s.M)k++;return (k/S.length*100).toFixed(1)+'% of '+tot.toFixed(1)+'m2'};
{const bvh=soup(m=>(m.file==='ext'||m.file==='wheel')&&m.mat!=='proxy');let [S,tot]=sample(m=>m.file==='ext'&&!SK.test(m.mat),60000);vis(S,ext,bvh,s=>[s.p,s.n],.16,.92,-.80,SUV?.57:.74,[epx,.085,.5]);rep.push('ext cover '+cov(S,tot));S=thin(S,.055);
 const pa=S.filter(s=>/paint|glass/.test(s.m.mat)).length;rep.push('ext pts '+S.length+' (漆/玻璃 '+pa+') '+ext.map(c=>c.id+':'+c.n+'-'+c.miss).join(' '));
 // 轮：以左前轮为模板，对四个机位各自判遮挡
 let [Wp]=sample(m=>m.file==='wheel'&&m.mat!=='proxy',9000);const all=[];wheels.forEach((c,ci)=>{const w=wm.find(q=>q.c===c.w.c)||wm.find(q=>q.c[0]===c.w.c[0]&&q.c[2]===c.w.c[2]);const Q=Wp.map(s=>({...s,M:0,L:s}));vis(Q,[c],bvh,s=>[wx(w,s.p,0,s.m.mat==='caliper'),wx(w,s.n,1,s.m.mat==='caliper').map((x,i,a)=>x/Math.hypot(...a))],.14,.95,-.86,.80,[epx,.055,.5]);let T_=thin(Q,.020);T_.forEach(s=>{s.M=1<<ci});all.push(...T_);c.wi=wm.indexOf(w);delete c.w});
 rep.push('wheel pts '+all.length);
 const h={car,dims:D,hinge:meta.hinge,cabin:meta.cabin,wheels:meta.wheels,tyre:meta.tyre,ext,wst:wheels};
 rep.push('probe '+pack(outE+'/probe.bin',S,h)+' '+pack(outE+'/wprobe.bin',all,{},BOX.wheel))}
{const O={doorFL:rot(meta.hinge.doorFL,1),trunk:rot(meta.hinge.trunk,1)},bvh=soup(m=>((m.file==='ext'&&!/glass|lens/.test(m.mat))||m.file==='int'||m.file==='wheel')&&m.mat!=='proxy',true),st=meta.stations;let [S,tot]=sample(m=>m.file==='int',150000);
 vis(S,st,bvh,s=>{const f=O[s.m.group];return f?[f(s.p),f(s.n,1)]:[s.p,s.n]},.15,.92,-.80,SUV?.62:.74,[ipx,.050,1]);const by={};for(const s of S){const g=s.m.group;(by[g]??=[0,0])[1]++;if(s.M)by[g][0]++}rep.push('int cover '+cov(S,tot)+' '+Object.entries(by).map(([k,v])=>k+' '+(v[0]/v[1]*100).toFixed(0)+'%').join(' '));
 S=thin(S,.024);rep.push('int pts '+S.length+' '+st.map(c=>c.id+':'+S.filter(s=>s.M>>>st.indexOf(c)&1).length).join(' '));rep.push('够不到 '+st.map(c=>c.id+':'+(c.miss/(c.n+c.miss)*100).toFixed(0)+'%').join(' '));st.concat(ext,wheels).forEach(c=>{delete c.n;delete c.miss});
 rep.push('iprobe '+pack(outI+'/iprobe.bin',S,{st,props:meta.props}))}
console.log(car,rep.join('\n   '));
