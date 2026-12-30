// vib.mjs <android|ios|ios-old>：核对振动调用次数与时长，机器人洗两步
import {boot,bot} from './lib.mjs';
export default async c=>{const p=c.page,m=c.args[0];await p.addInitScript(m=>{window.__v=[];if(m==='android'){navigator.vibrate=x=>{__v.push(x);return true};return}
  Object.defineProperty(Navigator.prototype,'vibrate',{value:undefined,configurable:true});Object.defineProperty(navigator,'userAgent',{get:()=>'Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) BiliApp/9100000'});
  if(m==='ios')Object.defineProperty(HTMLInputElement.prototype,'switch',{value:false,writable:true,configurable:true});addEventListener('change',e=>{if(e.target.type==='checkbox')__v.push('tick')},true)},m);
 await boot(c);await p.evaluate(()=>ST(0,0,2,0));await bot(p);const r=await p.evaluate(()=>{const L={until:3};let r;for(let i=0;i<9;i++){r=BOT(4,L);if(r.end||r.stuck)break}return {ops:L.log.ops.length,end:!!r.end,stuck:!!r.stuck,v:__v,sw:document.querySelectorAll('input[switch]').length,focus:document.activeElement.tagName,h:document.documentElement.scrollHeight-innerHeight}});console.log(m,JSON.stringify(r))}
