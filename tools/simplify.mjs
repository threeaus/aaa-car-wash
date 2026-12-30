// 用 meshoptimizer 减面：锁定材质边界，法线作为属性权重；输出为原顶点子集，保留解析法线
import fs from 'fs';import path from 'path';import {createRequire} from 'module';
const [dir,out,nm]=process.argv.slice(2);const req=createRequire(nm+'/');const {MeshoptSimplifier:S}=await import(req.resolve('meshoptimizer'));await S.ready;S.useExperimentalFeatures=true;
const TG={seatFL:1700,seatFR:1700,seatRL:320,seatRR:320,dash:6500,console:7000,rearc:4200,doorFLi:4600,doorRLi:4600,mats:4600,tub:1600};
const rd=(f,C)=>{const b=fs.readFileSync(f);return new C(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))};
fs.mkdirSync(out,{recursive:true});
for(const n in TG){const f=path.join(dir,n);const V=rd(f+'.V',Float32Array),N=rd(f+'.N',Float32Array),T=rd(f+'.T',Uint32Array),M=rd(f+'.M',Int8Array),Q=rd(f+'.Q',Float32Array),E=rd(f+'.E',Float32Array);
 // 按材质拆分边界顶点（位置相同、材质不同）-> 减面器视作接缝，两侧同步坍缩，边界既平滑又省面
 const key=new Map(),pv=[],pm=[],I=new Uint32Array(T.length);
 for(let t=0;t<M.length;t++)for(let k=0;k<3;k++){const v=T[t*3+k],kk=v*8+M[t];let i=key.get(kk);if(i===undefined){i=pv.length;key.set(kk,i);pv.push(v);pm.push(M[t])}I[t*3+k]=i}
 const P=new Float32Array(pv.length*3),A=new Float32Array(pv.length*4),lock=new Uint8Array(pv.length);
 pv.forEach((v,i)=>{const w=pm[i]>=2&&pm[i]<=4?1.2:.4;for(let q=0;q<3;q++){P[i*3+q]=V[v*3+q];A[i*4+q]=N[v*3+q]*w}A[i*4+3]=pm[i]*3});
 const [r0,err]=S.simplifyWithAttributes(I,P,3,A,4,[1,1,1,1],lock,TG[n]*3,.03,[]);
 const res=[],rm=[];for(let t=0;t<r0.length;t+=3){const a=r0[t],b=r0[t+1],c=r0[t+2];res.push(pv[a],pv[b],pv[c]);rm.push(pm[a]===pm[b]?pm[a]:pm[c])}
 const map=new Map();const nV=[],nN=[],nQ=[],nE=[],nT=new Uint32Array(res.length);res.forEach((v,i)=>{let k=map.get(v);if(k===undefined){k=map.size;map.set(v,k);nV.push(V[v*3],V[v*3+1],V[v*3+2]);nN.push(N[v*3],N[v*3+1],N[v*3+2]);nQ.push(Q[v*3],Q[v*3+1],Q[v*3+2]);nE.push(E[v*3],E[v*3+1],E[v*3+2])}nT[i]=k});
 // 硬质件（木/镀铬/钢琴黑）改用面积加权法线，避免大平面被边缘倒角法线拉出放射状高光
 {const H=new Uint8Array(nV.length/3),A=new Float32Array(nV.length);rm.forEach((m,t)=>{if(m<2||m>4)return;const i=nT.subarray(t*3,t*3+3),p=k=>[nV[i[k]*3],nV[i[k]*3+1],nV[i[k]*3+2]],a=p(0),b=p(1),c=p(2),u=b.map((x,k)=>x-a[k]),w=c.map((x,k)=>x-a[k]),f=[u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0]],l=Math.hypot(...f)||1;
   for(let k=0;k<3;k++){const v=i[k];const d=(f[0]*nN[v*3]+f[1]*nN[v*3+1]+f[2]*nN[v*3+2])/l;if(d>.55){H[v]=1;for(let q=0;q<3;q++)A[v*3+q]+=f[q]}}});
  H.forEach((h,v)=>{if(h){const l=Math.hypot(A[v*3],A[v*3+1],A[v*3+2])||1;for(let q=0;q<3;q++)nN[v*3+q]=A[v*3+q]/l}})}
 const o=path.join(out,n);fs.writeFileSync(o+'.Q',Buffer.from(new Float32Array(nQ).buffer));fs.writeFileSync(o+'.E',Buffer.from(new Float32Array(nE).buffer));fs.writeFileSync(o+'.V',Buffer.from(new Float32Array(nV).buffer));fs.writeFileSync(o+'.N',Buffer.from(new Float32Array(nN).buffer));fs.writeFileSync(o+'.T',Buffer.from(nT.buffer));fs.writeFileSync(o+'.M',Buffer.from(new Int8Array(rm).buffer));
 console.log(n,T.length/3,'->',nT.length/3,'v',map.size,'err',err.toFixed(4))}
