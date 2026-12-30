// 下载计数：等待时底部那条细线按它走。每发起一个请求记一笔，结束（成败都算）再记一笔
export const net = { n: 0, d: 0 };
export const tally = (p) => { net.n++; const f = () => { net.d++; }; p.then(f, f); return p; };
