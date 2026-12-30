// cmp.mjs <g|x> <car> k:oi[:t] ... 同一状态截图
import * as X from './lib.mjs';
export default async(c)=>{const [w,car,...L]=c.args,p=c.page;const lib=w==='g'?await import('/private/tmp/claude-501/-Volumes-ORICO----------/86b5241f-810b-41ea-9e89-9944ac3cc626/scratchpad/dev/lib.mjs'):X;await lib.boot(c,'detail');await lib.setCar(p,car);
for(const q of L){const [k,oi,t]=q.split(':').map(Number);await p.evaluate(([k,oi,t])=>{__gameApp.s.seed&&0;ST(k,oi||0,t||90)},[k,oi,t]);await p.screenshot({path:X.S+`c_${car}_${k}_${oi||0}_${w}.png`})}}
