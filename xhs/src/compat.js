// 补齐老内核（Chrome 61 起）缺的少量运行时方法
const put = (o, k, value) => { if (!o[k]) Object.defineProperty(o, k, { value, configurable: true, writable: true }); };
put(Array.prototype, 'flatMap', function (f, t) { return Array.prototype.concat.apply([], this.map(f, t)); });
put(Promise.prototype, 'finally', function (f) { return this.then((v) => Promise.resolve(f()).then(() => v), (e) => Promise.resolve(f()).then(() => { throw e; })); });
put(Object, 'fromEntries', (L) => { const o = {}; for (const [k, v] of L) o[k] = v; return o; });
put(String.prototype, 'matchAll', function (re) { const L = [], q = new RegExp(re.source, re.flags); let m; while ((m = q.exec(this))) { L.push(m); if (!m[0]) q.lastIndex++; } return L[Symbol.iterator](); });
