import { carSeed } from './car.js';
import { CARS } from './cars.js';
import { bitGeo, bitSeed } from './debris.js';
import { dirtSeed, rehearseDirt, simSeed } from './dirt.js';
import { ghostSeed } from './ghost.js';
import { hudSeed } from './ui.js';
import { dot, fmt, pixel, rehearse, sow, tri } from './seed.js';
import { toolBit, toolSeed } from './tools.js';
import { makeTowel } from './towel.js';
import { buildEnv, envSeed, EXT_LOOK, roomSeed, WHEEL_LOOK } from './world.js';

// 开场预演：素材还在路上时，把第一幕要用的着色器全部交出去编，编好一份就空画一次。
// 头一下点按要用的（水枪、水雾、飞沫、污渍模拟、倒影）也在这儿备齐，封面揭开以后不再有要停下来等的东西
export async function rehearseOpening(r, { U, key, tier, half, spill, floor, glow, jet, fx, splash, post }) {
  const mud = CARS[key].grime === 'mud', body = tri(), wheel = tri(true), looks = [EXT_LOOK, WHEEL_LOOK]; let mini = null;
  const env = sow(r, envSeed(r)), wipe = sow(r, [spill.wipe]), dirt = sow(r, dirtSeed(looks)), room = sow(r, roomSeed(U), { geo: tri(false, true) }), set = sow(r, [floor, glow].filter(Boolean)), car = [...sow(r, carSeed(U, mud, false), { geo: body }), ...sow(r, carSeed(U, mud, true), { geo: wheel })];
  const leaf = sow(r, bitSeed(U, ['leaf']), { inst: true, geo: bitGeo() }), hud = sow(r, hudSeed()), sim = sow(r, [simSeed(true), simSeed(false)]), soak = sow(r, [spill.m]), towel = makeTowel(U), wet = [...sow(r, [jet.mesh, fx.mesh, splash.mesh, towel]), ...sow(r, toolSeed(U), { geo: toolBit() })], ghost = sow(r, ghostSeed(U), { geo: body }), px = pixel(true), screen = pixel(), last = sow(r, post.mats, { geo: post.mesh.geometry }), on = (t) => (q) => [[q], () => dot(r, q, t)];
  const first = [...room, ...set, ...car, ...leaf];
  // 软件渲染画什么都慢，只等编好，不空画
  if (!tier) return rehearse(r, [[[...env, ...wipe, ...dirt, ...first, ...hud, ...last], () => {}]]);
  await rehearse(r, [[env, () => buildEnv(r, null, 8).dispose()], [wipe, () => spill.clear()], [dirt, () => { mini = rehearseDirt(r, body, half, looks, dirt); }], ...first.map(on(null)), ...hud.map(on(screen))]);
  await rehearse(r, [...wet.map(on(null)), [last, () => {}], ...(fmt.refl ? [] : ghost.map(on(px))), ...sim.map((q) => [[q], () => mini.nudge(q)]), [soak, () => spill.pass()]]);
  px.dispose(); screen.dispose(); towel.geometry.dispose(); if (mini) mini.dispose();
}
