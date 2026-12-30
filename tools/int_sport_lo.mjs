// 跑车放样件减面：同 uph_lo.mjs，公差按件取 uph.json 里的系数
import fs from 'fs';import {createRequire} from 'module';
const [dir,out,nm,err='.0011']=process.argv.slice(2);const req=createRequire(nm+'/');const {MeshoptSimplifier:S}=await import(req.resolve('meshoptimizer'));await S.ready;S.useExperimentalFeatures=true;
const rd=(f,C)=>{const b=fs.readFileSync(f);return new C(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))};const J=JSON.parse(fs.readFileSync(dir+'/uph.json'));fs.mkdirSync(out,{recursive:true});fs.copyFileSync(dir+'/uph.json',out+'/uph.json');let A0=0,A1=0;
for(const [n,,,,,tol=1] of J.parts){const f=dir+'/'+n,V=rd(f+'.V',Float32Array),N=rd(f+'.N',Float32Array),T=rd(f+'.T',Uint32Array),M=rd(f+'.M',Int8Array),Q=rd(f+'.Q',Float32Array),E=rd(f+'.E',Float32Array),U=rd(f+'.U',Float32Array);
 const key=new Map(),pv=[],pm=[],I=new Uint32Array(T.length);for(let t=0;t<M.length;t++)for(let k=0;k<3;k++){const v=T[t*3+k],kk=v*2+M[t];let i=key.get(kk);if(i===undefined){i=pv.length;key.set(kk,i);pv.push(v);pm.push(M[t])}I[t*3+k]=i}
 const K=10,P=new Float32Array(pv.length*3),A=new Float32Array(pv.length*K);pv.forEach((v,i)=>{for(let q=0;q<3;q++){P[i*3+q]=V[v*3+q];A[i*K+q]=N[v*3+q];A[i*K+3+q]=Q[v*3+q]}A[i*K+6]=Math.min(E[v*2],.03);A[i*K+7]=Math.min(E[v*2+1],.03);A[i*K+8]=U[v*2];A[i*K+9]=U[v*2+1]});
 let [r]=tol===0?[I]:S.simplifyWithAttributes(I,P,3,A,K,[.011,.011,.011,.25,.25,.004,.8,.8,.05,.05],new Uint8Array(pv.map(v=>Math.abs(E[v*2])<2e-4||Math.abs(E[v*2+1])<2e-4?1:0)),300,+err*tol,['ErrorAbsolute']);
 // 针状三角会在光照图里被拆成孤岛、烘出黑线：翻转它的最长边并入邻面；最长边是开口边就直接去掉
 let fl=0,dr=0;for(let pass=0;pass<(tol===0?0:12);pass++){let ch=0;const key=(a,b)=>pv[a]<pv[b]?pv[a]*1e6+pv[b]:pv[b]*1e6+pv[a],nt=r.length/3,em=new Map();for(let t=0;t<nt;t++)if(r[t*3]!==r[t*3+1])for(let k=0;k<3;k++){const q=key(r[t*3+k],r[t*3+(k+1)%3]);let l=em.get(q);if(!l)em.set(q,l=[]);l.push(t)}
  const D=(a,b)=>Math.hypot(U[pv[a]*2]-U[pv[b]*2],U[pv[a]*2+1]-U[pv[b]*2+1]),W=(a,b,c)=>{const o=pv[a]*2,p=pv[b]*2,q=pv[c]*2;return(U[p]-U[o])*(U[q+1]-U[o+1])-(U[p+1]-U[o+1])*(U[q]-U[o])},dirty=new Uint8Array(nt);let sg=0;for(let t=0;t<nt;t++)sg+=W(r[t*3],r[t*3+1],r[t*3+2]);sg=Math.sign(sg);
  const Qa=(a,b,c)=>{const m=Math.max(D(a,b),D(b,c),D(c,a));return sg*W(a,b,c)/(m*m+1e-20)};
  for(let t=0;t<nt;t++){const x=[r[t*3],r[t*3+1],r[t*3+2]];if(dirty[t]||x[0]===x[1]||Qa(...x)>.07)continue;let k=0,m=-1;for(let j=0;j<3;j++){const d=D(x[j],x[(j+1)%3]);if(d>m){m=d;k=j}}const a=x[k],b=x[(k+1)%3],c=x[(k+2)%3],l=em.get(key(a,b));
   if(l.length===1){if(Math.abs(Qa(...x))<.02){r[t*3]=r[t*3+1]=r[t*3+2];dirty[t]=1;dr++;ch++}continue}const u=l[0]===t?l[1]:l[0];if(dirty[u]||pm[r[u*3]]!==pm[a])continue;const y=[r[u*3],r[u*3+1],r[u*3+2]],d=y.find(v=>pv[v]!==pv[a]&&pv[v]!==pv[b]);if(d===undefined||D(d,c)<1e-9)continue;
   if(Math.min(Qa(a,d,c),Qa(d,b,c))<=Math.min(Qa(...x),Qa(...y)))continue;r.set([a,d,c],t*3);r.set([d,b,c],u*3);dirty[t]=dirty[u]=1;fl++;ch++}
  if(!ch)break}
 {let w=0;for(let t=0;t<r.length;t+=3)if(r[t]!==r[t+1]){r.copyWithin(w,t,t+3);w+=3}r=r.subarray(0,w)}if(fl||dr)console.log('  needles flipped',fl,'dropped',dr);
 const map=new Map(),o={V:[],N:[],Q:[],E:[],U:[]},nT=new Uint32Array(r.length),nM=new Int8Array(r.length/3);for(let t=0;t<r.length;t++){const v=pv[r[t]];let k=map.get(v);if(k===undefined){k=map.size;map.set(v,k);o.V.push(V[v*3],V[v*3+1],V[v*3+2]);o.N.push(N[v*3],N[v*3+1],N[v*3+2]);o.Q.push(Q[v*3],Q[v*3+1],Q[v*3+2]);o.E.push(E[v*2],E[v*2+1]);o.U.push(U[v*2],U[v*2+1])}nT[t]=k;if(t%3==0)nM[t/3]=pm[r[t]]}
 for(const k in o)fs.writeFileSync(out+'/'+n+'.'+k,Buffer.from(new Float32Array(o[k]).buffer));fs.writeFileSync(out+'/'+n+'.T',Buffer.from(nT.buffer));fs.writeFileSync(out+'/'+n+'.M',Buffer.from(nM.buffer));A0+=M.length;A1+=nM.length;console.log(n,M.length,'->',nM.length)}
console.log('total',A0,A1);
