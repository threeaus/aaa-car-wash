// solo.mjs <命令>：把两道显卡锁一次占住，跑完一串量测再放。里头的脚本用自己的排队目录，不会再等
import fs from 'fs'; import path from 'path'; import { spawn } from 'child_process';
const D = process.env.SLOTS_DIR, own = process.env.TMP_DIR + '/slots-own', mine = []; fs.mkdirSync(own, { recursive: true });
const grab = (i) => { const f = path.join(D, 's' + i); try { fs.writeFileSync(f, String(process.pid), { flag: 'wx' }); return f; } catch (e) { let pid = 0, on = true; try { pid = +fs.readFileSync(f, 'utf8'); } catch (e) {} try { if (pid) process.kill(pid, 0); else on = Date.now() - fs.statSync(f).mtimeMs < 3000; } catch (e) { on = e.code === 'EPERM'; } if (!on) try { fs.unlinkSync(f); } catch (e) {} return null; } };
const t0 = Date.now(), free = () => { for (const f of mine) try { if (+fs.readFileSync(f, 'utf8') === process.pid) fs.unlinkSync(f); } catch (e) {} }; process.on('exit', free); for (const s of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(s, () => process.exit(5));
while (mine.length < 2) { const f = grab(mine.length); if (f) mine.push(f); else await new Promise((r) => setTimeout(r, 120 + Math.random() * 80)); }
console.log('[独占] 等了', Math.round((Date.now() - t0) / 1000), '秒'); await new Promise((r) => setTimeout(r, 800));
const c = spawn('zsh', ['-c', process.argv[2]], { stdio: 'inherit', env: { ...process.env, SLOTS_DIR: own } }); c.on('exit', (k) => { console.log('[独占] 用了', Math.round((Date.now() - t0) / 1000), '秒（含等待）'); process.exit(k || 0); });
