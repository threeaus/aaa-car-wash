// 按容器的安全策略起静态服务：node serve.mjs <目录> <端口>
import http from 'http';import fs from 'fs';import path from 'path';
const [dir, port] = process.argv.slice(2), MT = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.woff2': 'font/woff2' };
const CSP = "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' data: blob:; font-src 'self' data:; connect-src 'none'; worker-src 'self'; frame-src 'none'; base-uri 'none'; form-action 'none'";
http.createServer((q, r) => { let p = path.join(dir, decodeURIComponent(q.url.split('?')[0])); if (p.endsWith('/')) p += 'index.html'; fs.readFile(p, (e, b) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': MT[path.extname(p)] || 'application/octet-stream', 'cache-control': 'no-store', 'content-security-policy': CSP }); r.end(b); }); }).listen(+port, '127.0.0.1');
