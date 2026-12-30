// cln.mjs <g|x> <car> k... ：全洗净后各机位（同一车漆），高倍
import * as X from './lib.mjs';
export default async(c)=>{const [w,car,...L]=c.args,p=c.page;const lib=w==='g'?await import('/private/tmp/claude-501/-Volumes-ORICO----------/86b5241f-810b-41ea-9e89-9944ac3cc626/scratchpad/dev/lib.mjs'):X;await lib.boot(c,'detail');await lib.setCar(p,car);
for(const k of L){await p.evaluate(k=>{const s=__gameApp.s;__gameApp.view.car.paint(1);ST(+k,0,4);s.polish&&s.polish();__gameApp.tick(1/60,40)},k);await p.screenshot({path:X.S+`n_${car}_${k}_${w}.png`})}}
