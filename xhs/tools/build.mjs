// 打出小红书包：node build.mjs <esbuild 所在 node_modules>
import fs from 'fs';import path from 'path';import { createRequire } from 'module';
const X = path.resolve(path.dirname(decodeURIComponent(new URL(import.meta.url).pathname)), '..'), G = path.join(X, '../game'), B = path.join(X, 'build'), D = path.join(X, 'dist'), es = createRequire(path.resolve(process.argv[2]) + '/')('esbuild');
const SWAP = { 'core/assets.js': 'src/assets.js', 'core/audio.js': 'src/audio.js' };
// 对抖音版源码的最小改动，每条必须恰好命中一次；抖音版改了相关行，这里会立刻报错
const PATCH = {
  'core/view.js': [["import { loadBin, loadTex, parseGeo } from './assets.js';", "import { bindGL, loadBin, loadTex, parseGeo } from './assets.js';"], ['renderer.autoClear = false; renderer.setClearColor(0x050506, 1);', 'renderer.autoClear = false; renderer.setClearColor(0x050506, 1); bindGL(renderer);']],
  // 圆边补圆挪到开洗以后慢慢做（src/smooth.js），硬件占格也分步算
  'detail/interior.js': [["import { RICH, loadBin, loadTex, parseGeo, parsePoints, utf8 } from '../core/assets.js';", "import { RICH, later, loadBin, loadTex, parseGeo, parsePoints, utf8 } from '../core/assets.js';"], ["if (RICH.on) await soften(geo.meshes, (m) => { const q = CURVY[m.mat]; return q === SOFT && m.group.startsWith('door') ? null : q; }, hurry, TURNED[key]);", "if (RICH.on) later(geo.meshes, (L, busy, live) => soften(L, (m) => { const q = live() && CURVY[m.mat]; return q === SOFT && m.group.startsWith('door') ? null : q; }, busy, TURNED[key]), TURNED[key], key === 'suv' ? (L) => reach({ key, geo: { meshes: L }, px: { meshes: [] }, pts: { P: [] } }) : null);"]],
  'core/round.js': [["import { beat } from './seed.js';", "import { beat } from '../../xhs/src/smooth.js';"], ['function solid(meshes) {', 'async function solid(meshes, rest) {'], ['const u = scl / 65535; for (let t = 0; t < I.length; t += 3) {\n    const a = I[t] * 4,', 'const u = scl / 65535; for (let t = 0; t < I.length; t += 3) {\n    if (!(t % 1536)) await rest(); const a = I[t] * 4,'], ['const near = solid(meshes.filter((m) => { const q = m.geo && rule(m); return q && q[4]; }));', 'const near = await solid(meshes.filter((m) => { const q = m.geo && rule(m); return q && q[4]; }), rest);']],
  'detail/bits.js': [["hd = RICH.on ? loadBin(A + '_hd.bin').catch(() => null) : null", 'hd = null']], // 单件大图装不进包
};
const plug = { name: 'xhs', setup(b) {
  b.onResolve({ filter: /^three$/ }, () => ({ path: path.join(G, 'vendor/three/build/three.module.js'), sideEffects: false }));
  b.onResolve({ filter: /^\./ }, (a) => { const p = path.resolve(a.resolveDir, a.path), r = path.relative(G, p); return SWAP[r] ? { path: path.join(X, SWAP[r]) } : undefined; });
  b.onLoad({ filter: /\.js$/ }, (a) => { const r = path.relative(G, a.path); if (!PATCH[r]) return; let s = fs.readFileSync(a.path, 'utf8'); for (const [o, n] of PATCH[r]) { if (s.split(o).length !== 2) throw new Error(`补丁未命中 ${r}: ${o}`); s = s.replace(o, () => n); } return { contents: s, loader: 'js', resolveDir: path.dirname(a.path) }; });
} };
const r = await es.build({ entryPoints: [path.join(X, 'src/main.js')], bundle: true, minify: true, format: 'iife', target: ['es2017', 'chrome61', 'safari14'], charset: 'utf8', legalComments: 'none', outfile: path.join(B, 'app.js'), plugins: [plug], metafile: true, logLevel: 'warning' });
fs.rmSync(D, { recursive: true, force: true }); fs.mkdirSync(D, { recursive: true });
const cp = (a, b) => { fs.mkdirSync(path.dirname(b), { recursive: true }); fs.writeFileSync(b, fs.readFileSync(a)); }, all = (d, o) => { for (const f of fs.readdirSync(path.join(B, d))) if (!f.startsWith('.')) cp(path.join(B, d, f), path.join(D, o || d, f)); };
cp(path.join(X, 'src/index.html'), path.join(D, 'index.html')); cp(path.join(B, 'app.js'), path.join(D, 'app.js')); all('data'); all('tex/core', 'core'); all('tex/assets', 'assets'); all('ui', 'core'); cp(path.join(X, 'src/credits.json'), path.join(D, 'credits.json'));
let n = 0, z = 0; const walk = (d) => { for (const f of fs.readdirSync(d, { withFileTypes: true })) { const p = path.join(d, f.name); if (f.name.startsWith('._')) { fs.rmSync(p); continue; } if (f.isDirectory()) walk(p); else { n++; z += fs.statSync(p).size; } } }; walk(D); console.log('app.js', (fs.statSync(path.join(D, 'app.js')).size / 1024).toFixed(0) + 'KB', '共', n, '个文件', (z / 1048576).toFixed(2) + 'MB');
