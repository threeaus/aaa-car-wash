import { readBin, meshIn, prep, encMesh } from './geo.mjs';import { Enc } from './enc.mjs';import { Dec, codeMesh } from '../src/codec.js';
const G='../game/';let tot=0,ts=0;
for (const [f, q] of [['assets/car/ext.bin',{pb:14,nb:10,ub:12}],['detail/assets/car/int.bin',{pb:14,nb:9,ub:12}],['assets/car/wheel.bin',{pb:12,nb:9,ub:12}],['assets/car/px.bin',{pb:13,nb:8,ub:12}],['detail/assets/car/props.bin',{pb:12,nb:8,ub:11}],['assets/room.bin',{pb:14,nb:8,ub:12}]]) {
  const R=readBin(G+f);let V=0,T=0,NP=0,dt=0,sz=0,bad=0;
  for(const m of R.h.meshes){const r=prep(meshIn(R,m),q),e=new Enc(),E=encMesh(e,r),b=e.end();sz+=b.length;V+=r.d.nv;T+=r.d.nt;NP+=r.d.np;const t=performance.now(),D=codeMesh(new Dec(b),r.d);dt+=performance.now()-t;
   for(const k of ['I','X','vp','N','U','Q'])for(let i=0;i<E[k].length;i++)if(E[k][i]!==D[k][i]){bad++;break}
   // 与源三角集合对比
   if(E.nv!==r.d.nv||E.np!==r.d.np)bad+=100;}
  tot+=sz;ts+=dt;console.log(f,'V',V,'P',NP,'T',T,'bytes',sz,'B/tri',(sz/T).toFixed(2),'dec ms',dt|0,'bad',bad);
}
console.log(tot,ts|0)
