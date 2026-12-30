// 打出 B站 Toy 包：node build.mjs <esbuild 所在 node_modules> [输出目录] [代替 src/boot.json 的清单]
import fs from 'fs';import path from 'path';import zlib from 'zlib';import crypto from 'crypto';import { createRequire } from 'module';
const X = path.resolve(path.dirname(decodeURIComponent(new URL(import.meta.url).pathname)), '..'), G = path.join(X, '../game'), B = path.join(X, 'build'), D = path.resolve(process.argv[3] || path.join(X, 'dist')), LIST = process.argv[4] && path.resolve(process.argv[4]), es = createRequire(path.resolve(process.argv[2]) + '/')('esbuild');
// 对抖音版源码的最小改动，每条必须恰好命中一次；抖音版改了相关行，这里会立刻报错
const PATCH = {
  // 文件从包里取：名字带指纹、几何包压过
  'core/assets.js': [["import { tally } from './net.js';", "import { tally } from './net.js'; import { blobOf, fileOf, take } from '../../bili/src/files.js';"], ["const b = await (await fetch(url)).arrayBuffer(); if (b.byteLength > min) return b; throw new Error('empty ' + url);", 'return (await take(url)).buffer;'], ["const r = await fetch(url); if (r.status >= 400) throw new Error('tex ' + url); return createImageBitmap(await r.blob(), OPT);", 'return createImageBitmap(await blobOf(url), OPT);'], ['im.src = url;', 'im.src = fileOf(url);']],
  'core/audio.js': [["import { loadBin } from './assets.js';", "import { loadBin } from './assets.js'; import { fileOf } from '../../bili/src/files.js';"], ["new Audio(BASE + n + '.mp3')", "new Audio(fileOf(BASE + n + '.mp3'))"]],
  // 横屏时收窄视角，见 src/lens.js
  'core/session.js': [['if (Math.abs(C.fov - o.fov) > 0.01) { C.fov = o.fov;', 'const F = o.fov * (this.zoom || 1); if (Math.abs(C.fov - F) > 0.01) { C.fov = F;']],
  // 界面放大后边缘会落在半个像素上，渐暗和底色之间露一条细线：让两块叠住
  'detail/garage.js': [['H.rect(X, (y1 + H.h + 4) / 2, W + 4, H.h + 4 - y1, 0, NIGHT);', 'H.rect(X, (y1 + H.h + 2) / 2, W + 4, H.h + 6 - y1, 0, NIGHT);']],
  // 平板和电脑上界面放大，字图跟着备大一号
  'core/ui.js': [['this.c.width = 1024; this.c.height = 512;', 'this.c.width = this.cw = r.big ? 2048 : 1024; this.c.height = this.ch = this.cw / 2; this.top = r.big ? 3.6 : 2;'], ['x.clearRect(0, 0, 1024, 512);', 'x.clearRect(0, 0, this.cw, this.ch);'], ['this.S = Math.min(2, Math.max(this.lo, this.px));', 'this.S = Math.min(this.top, Math.max(this.lo, this.px));'], ['if (this.sx + w > 1024)', 'if (this.sx + w > this.cw)'], ['if (this.sy + h > 512)', 'if (this.sy + h > this.ch)'],
    ['{ u0: p[0] / 1024, v0: p[1] / 512, u1: (p[0] + w) / 1024, v1: (p[1] + h) / 512,', '{ u0: p[0] / this.cw, v0: p[1] / this.ch, u1: (p[0] + w) / this.cw, v1: (p[1] + h) / this.ch,'], ['this.px > this.S + 0.01 && this.S < 2)', 'this.px > this.S + 0.01 && this.S < this.top)']],
};
const all = [], walk = (d) => { for (const f of fs.readdirSync(d, { withFileTypes: true })) { if (f.name.startsWith('.') || f.name === 'vendor') continue; const p = path.join(d, f.name); if (f.isDirectory()) walk(p); else if (/\.(bin|jpg|png|mp3|ttf)$|assets\/.*\.json$/.test(p)) all.push([path.relative(G, p), p]); } }; walk(G);
// 横屏车库的照片只有这一版用
{ const d = path.join(X, 'assets'); if (fs.existsSync(d)) for (const f of fs.readdirSync(d)) if (/^\w.*\.jpg$/.test(f)) all.push(['bili/' + f, path.join(d, f)]); }
fs.rmSync(D, { recursive: true, force: true }); fs.mkdirSync(path.join(D, 'a'), { recursive: true }); fs.mkdirSync(B, { recursive: true });
const tag = (b) => crypto.createHash('sha256').update(b).digest('hex').slice(0, 8), FILES = {}, put = (b, name, ext) => { const f = `./a/${name}-${tag(b)}${ext}`; fs.writeFileSync(path.join(D, f), b); return f; };
for (const [k, p] of all.sort((a, b) => (a[0] < b[0] ? -1 : 1))) { const b = fs.readFileSync(p), e = path.extname(p), z = e === '.bin' ? zlib.gzipSync(b, { level: 9 }) : b; FILES[k] = [put(z, k.replace(/assets\/|detail\/|fonts\//g, '').slice(0, -e.length).replace(/[^\w]+/g, '-'), e), z.length, b.length]; }
fs.writeFileSync(path.join(B, 'files.json'), JSON.stringify(FILES));
const hit = new Set(), plug = { name: 'bili', setup(b) {
  b.onResolve({ filter: /^three$/ }, () => ({ path: path.join(G, 'vendor/three/build/three.module.js'), sideEffects: false }));
  // 场景里的车库换成 src/garage.js（竖屏还是原来那版，横屏另排）
  b.onResolve({ filter: /detail\/garage\.js$/ }, (a) => (path.relative(G, a.importer) === 'scenes/detail.js' ? { path: path.join(X, 'src/garage.js') } : undefined));
  if (LIST) b.onResolve({ filter: /boot\.json$/ }, () => ({ path: LIST }));
  b.onLoad({ filter: /\.js$/ }, (a) => { const r = path.relative(G, a.path); if (!PATCH[r]) return; hit.add(r); let s = fs.readFileSync(a.path, 'utf8'); for (const [o, n] of PATCH[r]) { if (s.split(o).length !== 2) throw new Error(`补丁未命中 ${r}: ${o}`); s = s.replace(o, () => n); } return { contents: s, loader: 'js', resolveDir: path.dirname(a.path) }; });
} };
const r = await es.build({ entryPoints: [path.join(X, 'src/main.js')], bundle: true, minify: true, write: false, format: 'iife', target: ['es2018', 'chrome67', 'safari14'], charset: 'utf8', legalComments: 'none', plugins: [plug], logLevel: 'warning' }), js = Buffer.from(Buffer.from(r.outputFiles[0].contents).toString('utf8').replace(/https:\/\/discourse\.threejs\.org[^\s'"`]*/g, '')); // 去掉三维库提示语里的站外网址，免得审核误判
for (const k in PATCH) if (!hit.has(k)) throw new Error('补丁文件没用上 ' + k);
const img = (f) => put(fs.readFileSync(path.join(X, 'src', f)), f.slice(0, -4), '.jpg');
let h = fs.readFileSync(path.join(X, 'src/index.html'), 'utf8'); for (const [k, v] of [['%APP%', put(js, 'app', '.js')], ['%COVER%', img('boot.jpg')], ['%WIDE%', img('boot-wide.jpg')]]) h = h.replace(k, v); fs.writeFileSync(path.join(D, 'index.html'), h);
fs.copyFileSync(path.join(X, 'src/credits.json'), path.join(D, 'credits.json'));
let n = 0, z = 0; const sum = (d) => { for (const f of fs.readdirSync(d, { withFileTypes: true })) { const p = path.join(d, f.name); if (f.name.startsWith('._')) { fs.rmSync(p); continue; } if (f.isDirectory()) sum(p); else { n++; z += fs.statSync(p).size; } } }; sum(D); console.log('app.js', (js.length / 1024).toFixed(0) + 'KB', '共', n, '个文件', (z / 1048576).toFixed(2) + 'MB');
