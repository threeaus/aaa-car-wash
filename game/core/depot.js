import { retry } from './assets.js';
import { tally } from './net.js';

// 每个分包只装一样东西要用的素材，用到才下。没列在这里的（轿车的车外）随主包，不用等
const GO = {
  wet: () => import('../scenes/wet.js'), snd: () => import('../scenes/snd.js'),
  suv: () => import('../scenes/suv.js'), sport: () => import('../scenes/sport.js'),
  trim: () => import('../scenes/trim.js'), cabin: () => import('../scenes/cabin.js'), suvin: () => import('../scenes/suvin.js'), sportin: () => import('../scenes/sportin.js'),
  bagsedan: () => import('../scenes/bagsedan.js'), bagsuv: () => import('../scenes/bagsuv.js'), bagsport: () => import('../scenes/bagsport.js'), show: () => import('../scenes/show.js'),
};
const got = new Map();
// 没下成的不留着，下回要用再下
export const open = (n) => { let p = got.get(n); if (!p) { p = GO[n] ? tally(retry(GO[n])) : Promise.resolve(); got.set(n, p); p.catch(() => { got.delete(n); }); } return p; };
// 素材路径打头那一段就是它所在的包
export const home = (path) => open(path.split('/')[0]);
