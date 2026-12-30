// 存档恢复：各车中途
import {boot,S} from './lib.mjs';
export default async c=>{await boot(c);const o=await c.page.evaluate(()=>{__gameApp.tick(1/60,30);const s=__gameApp.s;return [s.key,s.k,s.task.cam.id,s.opId,s.mark,__gameApp.rank]});console.log('[恢复]',JSON.stringify(o));await c.page.screenshot({path:S+'res_'+o[0]+o[1]+'.png'})}
