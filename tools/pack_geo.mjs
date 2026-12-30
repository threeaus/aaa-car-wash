// 顶点缓存重排 + 量化打包成 .bin（JSON 头 + 类型数组）
import fs from 'fs';import path from 'path';import {createRequire} from 'module';
const [dir,out,nm]=process.argv.slice(2);const req=createRequire(nm+'/');const {MeshoptEncoder:E}=await import(req.resolve('meshoptimizer'));await E.ready;
const meta=JSON.parse(fs.readFileSync(dir+'/meta.json'));const files={};
for(const m of meta.meshes){const rb=e=>{const b=fs.readFileSync(`${dir}/${m.name}.${e}`);return b.buffer.slice(b.byteOffset,b.byteOffset+b.length)};
 const V0=new Float32Array(rb('v')),I=new Uint32Array(rb('i')),s=m.stride;const [remap,uniq]=E.reorderMesh(I,true,false);const n=uniq,V=new Float32Array(n*s);
 for(let i=0;i<m.nv;i++){const r=remap[i];if(r!==0xffffffff)for(let k=0;k<s;k++)V[r*s+k]=V0[i*s+k]}
 const lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9];for(let i=0;i<n;i++)for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],V[i*s+k]);hi[k]=Math.max(hi[k],V[i*s+k])}
 // 位置用统一包围盒量化，避免相邻零件错缝
 const B=m.file==='room'?[[-8,-.2,-8],16]:[[-3.2,-.1,-3.2],6.4];const P=new Uint16Array(n*4);for(let i=0;i<n;i++)for(let k=0;k<3;k++)P[i*4+k]=Math.round((V[i*s+k]-B[0][k])/B[1]*65535);
 const h={name:m.name,group:m.group,mat:m.mat,nv:n,ni:I.length,lo,hi,org:B[0],scl:B[1],a:{}};const parts=files[m.file]??=[{},[]];const L=parts[1];(parts[0].meshes??=[]).push(h);
 const put=(k,a)=>{h.a[k]=[L.length];L.push(a);h.a[k]=[L.length-1,a.length]};put('p',P);
 if(m.file!=='proxy'){const N=new Int16Array(n*4),U=new Uint16Array(n*2);for(let i=0;i<n;i++){for(let k=0;k<3;k++)N[i*4+k]=Math.round(Math.max(-1,Math.min(1,V[i*s+3+k]))*32767);for(let k=0;k<2;k++)U[i*2+k]=Math.round(Math.max(0,Math.min(1,V[i*s+6+k]))*65535)}put('n',N);put('u',U)}
 if(s>8){let any=false;const Q=new Int16Array(n*4);for(let i=0;i<n;i++)for(let k=0;k<3;k++){const x=V[i*s+8+k];if(k==2&&x>0)any=true;Q[i*4+k]=Math.round(Math.max(-1,Math.min(1,x/1.5))*32767);Q[i*4+3]=V[i*s+13]<.1?32767:0}const E=new Int16Array(n*2);for(let i=0;i<n;i++)for(let k=0;k<2;k++){const x=V[i*s+11+k];if(Math.abs(x)<.19)any=true;E[i*2+k]=Math.round(Math.max(-1,Math.min(1,x/.2))*32767)}if(any){put('q',Q);put('e',E)}}
 put('i',n<65536?new Uint16Array(I):I)}
for(const f in files){const [h,L]=files[f];if(f==='ext')h.wheels=meta.wheels;const T={Uint16Array:1,Int16Array:2,Uint32Array:3};let off=0;h.buf=L.map(a=>{const o=off;off+=(a.byteLength+3)&~3;return [T[a.constructor.name],o,a.length]});
 let j=Buffer.from(JSON.stringify(h));const pad=(4-(j.length+4)%4)%4;j=Buffer.concat([j,Buffer.alloc(pad,32)]);const b=Buffer.alloc(4+j.length+off);b.writeUInt32LE(j.length,0);j.copy(b,4);L.forEach((a,i)=>Buffer.from(a.buffer,a.byteOffset,a.byteLength).copy(b,4+j.length+h.buf[i][1]));
 fs.mkdirSync(out,{recursive:true});fs.writeFileSync(`${out}/${f}.bin`,b);console.log(f,(b.length/1e6).toFixed(2)+'MB',h.meshes.length)}
