// 补齐老内核（Chrome 61 起）缺的少量运行时方法
const add = (o, k, value) => { if (!o[k]) Object.defineProperty(o, k, { value, configurable: true, writable: true }); };
add(Array.prototype, 'flatMap', function (f, t) { return Array.prototype.concat.apply([], this.map(f, t)); });
add(Promise.prototype, 'finally', function (f) { return this.then((v) => Promise.resolve(f()).then(() => v), (e) => Promise.resolve(f()).then(() => { throw e; })); });
add(Object, 'fromEntries', (L) => { const o = {}; for (const [k, v] of L) o[k] = v; return o; });
add(String.prototype, 'matchAll', function (r) { const L = [], g = new RegExp(r.source, r.flags); let m; while ((m = g.exec(this))) { L.push(m); if (!m[0]) g.lastIndex++; } return L; });
