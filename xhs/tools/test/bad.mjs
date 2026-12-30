// 异常启动：nojs / img（图片坏）/ slow（开头几次失败后恢复）/ nogl / nohost / badsave / once
import {S} from './lib.mjs';
export default async c=>{const p=c.page,k=c.args[0],E=(f,a)=>p.evaluate(f,a),sl=c.sleep;const hit={};
 if(k==='nojs')await p.route('**/app.js',r=>r.abort());if(k==='img')await p.route('**/data/sedan_ext.png',r=>r.abort());if(k==='slow')await p.route('**/core/*.webp',r=>{const u=r.request().url();hit[u]=(hit[u]||0)+1;return hit[u]<2&&/beads|light/.test(u)?r.abort():r.continue()});
 if(k==='nogl')await p.addInitScript(()=>{const o=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){return /webgl/.test(t)?null:o.call(this,t,...a)}});
 if(k==='poison')await p.addInitScript(()=>{const o=CanvasRenderingContext2D.prototype.getImageData;CanvasRenderingContext2D.prototype.getImageData=function(...a){const d=o.apply(this,a);for(let i=0;i<d.data.length;i+=997)d.data[i]^=1;return d}});
 await p.goto(c.url);for(let i=0;i<140;i++){if(await E(()=>!!(window.__gameApp&&__gameApp.ready)||!!(document.getElementById('tip')&&document.getElementById('tip').textContent)))break;await sl(60)}if(k==='nojs')await sl(500);
 if(k==='badsave'){await E(()=>{__gameApp.active.go(2)});await sl(4500)}else await sl(900);await p.screenshot({path:`${S}bad_${k}.png`});console.log('['+k+']',await E(()=>JSON.stringify([!!(window.__gameApp&&__gameApp.ready),(document.getElementById('tip')||{}).textContent,(document.getElementById('note')||{}).className])))}
