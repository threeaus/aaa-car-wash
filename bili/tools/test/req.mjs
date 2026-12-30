// req.mjs <车>：用空清单打的包，依次打开这款车的四种车漆，记下到可玩之前要了哪些文件，交给 tools/bootlist.py
import {arc,ready,reopen} from './lib.mjs';
export default async c=>{const p=c.page,car=c.args[0];let R=[];p.on('request',r=>{const u=r.url();if(u.includes('/a/'))R.push('./'+u.split('/toy/wash/')[1])});await p.goto(c.url);await ready(p);
 for(let n=0;n<4;n++){const ms=await reopen(c,arc(car,n),{},()=>{R=[]}),files=[...R];const o=await p.evaluate(()=>{const G=__gameApp,v=G.view;return {car:G.s.key,n:G.active.owner??null,rich:v.tier>0&&!v.lite}});if(o.car!==car)throw new Error('开错了车 '+o.car);console.log('REQ '+JSON.stringify({car,n,rich:o.rich,ms,files}))}}
