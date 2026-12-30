// 硬质件减面：位置 + 法线（+屏幕 uv）一起进误差度量；倒角高光由自定义法线保住
// node hard_lo.mjs <目录(parts.json,parts.bin)> <node_modules 所在目录>
import fs from 'fs';import {createRequire} from 'module';
const [dir,nm]=process.argv.slice(2);const req=createRequire(nm+'/');const {MeshoptSimplifier:S}=await import(req.resolve('meshoptimizer'));await S.ready;S.useExperimentalFeatures=true;
const J=JSON.parse(fs.readFileSync(dir+'/parts.json')),b=fs.readFileSync(dir+'/parts.bin'),B=b.buffer.slice(b.byteOffset,b.byteOffset+b.length);let o=0,A0=0,A1=0;const out=[],meta=[];
for(const [nv,ni,err,wn] of J){const P=new Float32Array(B.slice(o,o+=nv*12)),N=new Float32Array(B.slice(o,o+=nv*12)),I=new Uint32Array(B.slice(o,o+=ni*4));let r=I;
 if(err>0&&ni>36)[r]=S.simplifyWithAttributes(I,P,3,N,3,[wn,wn,wn],null,12,err,['ErrorAbsolute']);A0+=ni/3;A1+=r.length/3;out.push(Buffer.from(r.buffer,r.byteOffset,r.length*4));meta.push(r.length)}
fs.writeFileSync(dir+'/lo.bin',Buffer.concat(out));fs.writeFileSync(dir+'/lo.json',JSON.stringify(meta));console.log('hard',A0,'->',A1);
