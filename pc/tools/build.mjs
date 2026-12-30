// 打出抖音 PC 工程：node build.mjs <esbuild 所在 node_modules> [输出目录]
// 素材取第十八版那份：game/ 已换成优化版，目录重排、几何包换了存法，跟上之前不能直接指过去
// 代码只有主包里的 game.js 一个文件；素材按用途分成几个分包，进到哪一步才取哪一包
import fs from 'fs'; import path from 'path'; import zlib from 'zlib'; import { createRequire } from 'module';
const X = path.resolve(path.dirname(decodeURIComponent(new URL(import.meta.url).pathname)), '..'), G = path.join(X, '../source/game-v18'), B = path.join(X, 'build'), D = path.resolve(process.argv[3] || path.join(X, 'dist')), es = createRequire(path.resolve(process.argv[2]) + '/')('esbuild');
// 原路径 → 文件。pc/assets 底下同名的盖过手机版那份（精度更高）
const all = new Map(), walk = (root, d, pre = '') => { if (fs.existsSync(d)) for (const f of fs.readdirSync(d, { withFileTypes: true })) { if (f.name.startsWith('.') || f.name === 'vendor') continue; const p = path.join(d, f.name); if (f.isDirectory()) walk(root, p, pre); else if (/\.(bin|jpg|png|mp3)$|assets\/.*\.json$/.test(p)) all.set(pre + path.relative(root, p), p); } };
walk(G, G); walk(path.join(X, 'assets'), path.join(X, 'assets'));
const INT = /^(envi|int|int_dir|int_light|iprobe|ipx|plit|ui)\./, packOf = (k) => { const f = path.basename(k); if (k.startsWith('assets/snd/')) return 'snd'; if (/(^|\/)show[-/]/.test(k)) return 'show'; if (k.startsWith('assets/car/')) return 'sedan-x'; if (k.startsWith('assets/')) return 'base'; if (k.startsWith('detail/assets/car/')) return 'sedan-i'; if (k.startsWith('detail/assets/')) return 'cabin'; const c = /^(sport|suv)\/assets\//.exec(k); if (c) return c[1] + (INT.test(f) ? '-i' : '-x'); const b = /^bits\/assets\/(sport|suv)/.exec(k); if (b) return b[1] + '-i'; throw new Error('不知道放哪个包 ' + k); };
fs.rmSync(D, { recursive: true, force: true }); fs.mkdirSync(D, { recursive: true }); fs.mkdirSync(B, { recursive: true });
const FILES = {}, PACKS = {}, cache = path.join(B, 'gz'); fs.mkdirSync(cache, { recursive: true });
for (const [k, p] of [...all].sort((a, b) => (a[0] < b[0] ? -1 : 1))) {
  const e = path.extname(p), b = fs.readFileSync(p), n = packOf(k); let z = b;
  if (e === '.bin') { const c = path.join(cache, k.replace(/\W+/g, '_') + '-' + b.length + '-' + zlib.crc32(b).toString(16)); if (fs.existsSync(c)) z = fs.readFileSync(c); else fs.writeFileSync(c, (z = zlib.gzipSync(b, { level: 9 }))); }
  const f = `p/${n}/${k.replace(/\.[^.]+$/, '').replace(/(^|\/)assets\//g, '$1').replace(/[^\w]+/g, '-')}${e}`; fs.mkdirSync(path.join(D, path.dirname(f)), { recursive: true }); fs.writeFileSync(path.join(D, f), z); FILES[k] = [n, f, z.length, b.length]; PACKS[n] = (PACKS[n] || 0) + z.length;
}
for (const n in PACKS) fs.writeFileSync(path.join(D, 'p', n, 'game.js'), `globalThis.__wash_${n.replace('-', '_')} = 1;\n`);
fs.writeFileSync(path.join(B, 'files.json'), JSON.stringify({ packs: PACKS, files: FILES }));
const r = await es.build({ entryPoints: [path.join(X, 'src/main.js')], bundle: true, minify: !process.env.DEV, write: false, format: 'iife', target: ['es2018', 'chrome80'], charset: 'utf8', legalComments: 'none', logLevel: 'warning', plugins: [{ name: 'pc', setup(b) { b.onResolve({ filter: /^three$/ }, () => ({ path: path.join(G, 'vendor/three/build/three.module.js'), sideEffects: false })); } }] });
// 去掉三维库提示语里的站外网址，免得审核误判
const js = Buffer.from(Buffer.from(r.outputFiles[0].contents).toString('utf8').replace(/https:\/\/discourse\.threejs\.org[^\s'"`]*/g, '')); fs.writeFileSync(path.join(D, 'game.js'), js);
fs.writeFileSync(path.join(D, 'game.json'), JSON.stringify({ displayMode: 'pc', deviceOrientation: 'landscape', subPackages: Object.keys(PACKS).map((n) => ({ name: n, root: `p/${n}/` })) }, null, 1));
fs.writeFileSync(path.join(D, 'project.config.json'), JSON.stringify({ appid: 'touristappid', projectname: 'aaa-carwash-pc', setting: {} }));
fs.mkdirSync(path.join(D, 'fonts'), { recursive: true }); fs.copyFileSync(path.join(G, 'fonts/WashUI.ttf'), path.join(D, 'fonts/WashUI.ttf')); for (const f of ['OFL-Anybody.txt', 'OFL-GlowSans.txt']) fs.copyFileSync(path.join(G, 'fonts', f), path.join(D, 'fonts', f));
fs.copyFileSync(path.join(X, 'art/cover.jpg'), path.join(D, 'cover.jpg')); fs.mkdirSync(path.join(D, 'licenses'), { recursive: true }); for (const f of fs.readdirSync(path.join(G, 'licenses'))) if (!f.startsWith('.')) fs.copyFileSync(path.join(G, 'licenses', f), path.join(D, 'licenses', f));
const MB = (n) => (n / 1048576).toFixed(2) + 'MB'; console.log('game.js', MB(js.length), Object.entries(PACKS).map(([k, v]) => k + ' ' + MB(v)).join('  '), '合计', MB(js.length + Object.values(PACKS).reduce((a, b) => a + b, 0)));
