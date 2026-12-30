// 头一眼：封面、揭开后、洗几下
import {boot,ready,S,bot,setCar,stocked} from './lib.mjs';
export default async c=>{const p=c.page,T=process.env.TAG||'';const t=Date.now();await p.goto(c.url);await c.sleep(+(c.args[0]||500));await p.screenshot({path:S+T+'cover.png'});await ready(p);console.log('[可玩]',Date.now()-t,'ms');await c.sleep(900);await p.screenshot({path:S+T+'open.png'});
 console.log(await p.evaluate(()=>{const G=__gameApp,h=G.hud;return JSON.stringify({w:h.w,h:h.h,box:h.box,ui:h.eye.ui,px:h.px,S:h.S,sheet:[h.cw,h.ch,h.sy+h.sh],tier:G.view.tier,info:{...G.active.info,show:0}})}))}
