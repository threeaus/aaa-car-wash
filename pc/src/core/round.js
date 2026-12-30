import { BufferAttribute } from 'three';
import { beat } from './seed.js';

// 把手、圆环、旋钮在模型里只有十几段，贴近了看轮廓是折线。包里不多装一个字节：把弯的边从中间顶起来，一条变两条；
// 平的地方、硬棱不动。同一条棱两侧各有各的顶点，顶起来的位置必须一致，不然会裂缝。
// A = { position, normal, … } 各自 { array, itemSize }，scl 是坐标的量化尺度（米）。ang 弯到几度才管，sag 弦比弧矮多少毫米才管，
// far 多少米以上的长棱不管：长边框两头的法线被圆角带歪，顶起来会鼓成一张弓；rim 成圈的开口边也照圆补；near 旁边有没有硬件；turn 哪些是绕轴一圈的零件。
// 一大张皮要算几十毫秒，写成分步的：每千来个三角停一下，忙过了头就先让出主线程
export function* round(A, idx, scl, ang = 13, sag = 0.25, far = 0.02, rim = true, near = null, turn = null) {
  const P = A.position.array, N = A.normal.array, n = P.length >> 2, u = scl / 65535, c0 = Math.cos(ang / 57.3), c1 = Math.cos(78 / 57.3), s2 = (sag / 1000) ** 2, f2 = (far / u) ** 2, weld = new Int32Array(n), seen = new Map();
  for (let i = 0; i < n; i++) { if (!(i & 4095)) yield; const k = P[i * 4] + P[i * 4 + 1] * 65536 + P[i * 4 + 2] * 4294967296; let w = seen.get(k); if (w === undefined) seen.set(k, (w = i)); weld[i] = w; }
  // 每个点连着哪些点，留着看一条棱往两头接下去是什么样
  const hd = new Int32Array(n + 1), nx = new Int32Array(idx.length * 2); for (let t = 0; t < idx.length; t++) { hd[weld[idx[t]]] += 2; } for (let i = 0, c = 0; i <= n; i++) { const k = hd[i]; hd[i] = c; c += k; }
  { const w = hd.slice(); for (let t = 0; t < idx.length; t += 3) for (let k = 0; k < 3; k++) { const a = weld[idx[t + k]], b = weld[idx[t + (k + 1) % 3]]; nx[w[a]++] = b; nx[w[b]++] = a; } }
  // 从 a 往外接着走的那条棱有多长（方向最顺的一条）
  const on = (a, b) => { const x = P[a * 4] - P[b * 4], y = P[a * 4 + 1] - P[b * 4 + 1], z = P[a * 4 + 2] - P[b * 4 + 2], l = Math.hypot(x, y, z) || 1; let m = 0.5, L = 0; for (let i = hd[a]; i < hd[a + 1]; i++) { const c = nx[i]; if (c === b || c === a) continue; const p = P[c * 4] - P[a * 4], q = P[c * 4 + 1] - P[a * 4 + 1], r = P[c * 4 + 2] - P[a * 4 + 2], e = Math.hypot(p, q, r); if (e < 1) continue; const d = (p * x + q * y + r * z) / l / e; if (d > m) { m = d; L = e; } } return L / l; };
  // 每条棱该顶起来多少。先找出要动的，再把两侧的法线都收齐
  const E = new Map(), no = new Set(), key = (a, b) => (a < b ? a * 1048576 + b : b * 1048576 + a); let ax = 0, ay = 0, az = 0, bx = 0, by = 0, bz = 0, X = 0, Y = 0, Z = 0, da = 0, db = 0;
  const bend = (a, b) => {
    const i = a * 4, j = b * 4, na = Math.hypot(N[i], N[i + 1], N[i + 2]) || 1, nb = Math.hypot(N[j], N[j + 1], N[j + 2]) || 1; ax = N[i] / na; ay = N[i + 1] / na; az = N[i + 2] / na; bx = N[j] / nb; by = N[j + 1] / nb; bz = N[j + 2] / nb;
    const x = (P[j] - P[i]) * u, y = (P[j + 1] - P[i + 1]) * u, z = (P[j + 2] - P[i + 2]) * u; da = -(x * ax + y * ay + z * az) / 8; db = (x * bx + y * by + z * bz) / 8; X = ax * da + bx * db; Y = ay * da + by * db; Z = az * da + bz * db; return ax * bx + ay * by + az * bz;
  };
  for (let t = 0; t < idx.length; t += 3) for (let k = 0; k < 3; k++) {
    if (!(t % 3072) && !k) yield; const a = idx[t + k], b = idx[t + (k + 1) % 3]; if ((P[a * 4] - P[b * 4]) ** 2 + (P[a * 4 + 1] - P[b * 4 + 1]) ** 2 + (P[a * 4 + 2] - P[b * 4 + 2]) ** 2 > f2) continue; const c = bend(a, b); if (c > c0 || c < c1) continue;
    // 真是一段弧，两头弯得一样多。细长条的端头只有一头歪，那是法线抹过去的，顶起来会鼓成匙子
    if (da * db <= 0 || Math.min(da / db, db / da) < 0.45) continue;
    const s = X * X + Y * Y + Z * Z; if (s < s2) continue; const w = key(weld[a], weld[b]), e = E.get(w); if (no.has(w)) continue;
    // 圆弧前后几段差不多长；直边两头接着圆角，接下去的都是一小段一小段的，顶起来方框会长出毛刺
    if (!e && (on(weld[a], weld[b]) < 0.4 || on(weld[b], weld[a]) < 0.4 || (near && near(P, a, b)))) { no.add(w); continue; }
    if (!e) E.set(w, { x: X, y: Y, z: Z, s, n: [] }); else if (s > e.s) { e.x = X; e.y = Y; e.z = Z; e.s = s; }
  }
  // 软包的一格里横棱顶了、斜棱没顶，长边上会留一串小疙瘩：斜棱也跟着顶，但不比带它的那条顶得多
  const soft = !rim && E.size, hot = soft && new Uint8Array(n), warm = (w) => { hot[Math.floor(w / 1048576)] = hot[w % 1048576] = 1; };
  if (soft) { for (const w of E.keys()) warm(w); for (let r = 0, go = 1; go && r < 4; r++) { go = 0; for (let t = 0; t < idx.length; t += 3) { if (!(t % 6144)) yield; if (hot[weld[idx[t]]] + hot[weld[idx[t + 1]]] + hot[weld[idx[t + 2]]] < 2) continue; for (let k = 0; k < 3; k++) {
    const a = idx[t + k], b = idx[t + (k + 1) % 3], e = E.get(key(weld[a], weld[b])); if (!e) continue; bend(a, b); if (X * X + Y * Y + Z * Z < e.s / 4) continue;
    for (const [i, j] of [[b, idx[t + (k + 2) % 3]], [idx[t + (k + 2) % 3], a]]) { const w = key(weld[i], weld[j]); if (E.has(w) || weld[i] === weld[j]) continue; const c = bend(i, j), s = X * X + Y * Y + Z * Z; if (c < c1 || s < Math.max(e.s / 16, 6e-8) || da * db <= 0 || Math.min(da / db, db / da) < 0.2 || (near && near(P, i, j))) continue; const q = Math.min(1, Math.sqrt(e.s / s)); E.set(w, { x: X * q, y: Y * q, z: Z * q, s: s * q * q, n: [] }); warm(w); go = 1; }
  } } } }
  if (E.size) for (let t = 0; t < idx.length; t += 3) for (let k = 0; k < 3; k++) { if (!(t % 6144) && !k) yield; const a = idx[t + k], b = idx[t + (k + 1) % 3], e = E.get(key(weld[a], weld[b])); if (!e) continue; bend(a, b); const x = ax + bx, y = ay + by, z = az + bz, l = Math.hypot(x, y, z) || 1; e.n.push(x / l, y / l, z / l, (X * x + Y * y + Z * z) / l); }
  for (const [k, e] of E) if (e.n.length < 8) E.delete(k); // 只有一边的是开口：多半接着别的部件，动了会露缝
  // 棱的另一侧是平面或别的弧面：顶起来的点也得落在它上面
  for (const e of E.values()) for (let k = 0; k < e.n.length; k += 4) { const d = e.x * e.n[k] + e.y * e.n[k + 1] + e.z * e.n[k + 2] - e.n[k + 3]; e.x -= d * e.n[k]; e.y -= d * e.n[k + 1]; e.z -= d * e.n[k + 2]; }
  // 到了边上没人跟着顶的，顺着矮下去
  if (soft) { const T = [], H = (e) => (e ? Math.hypot(e.x, e.y, e.z) : 0); for (let t = 0; t < idx.length; t += 3) { if (!(t % 6144)) yield; const a = weld[idx[t]], b = weld[idx[t + 1]], c = weld[idx[t + 2]]; if (hot[a] + hot[b] + hot[c] < 2) continue; const e = [E.get(key(a, b)), E.get(key(b, c)), E.get(key(c, a))]; if (e[0] || e[1] || e[2]) for (let k = 0; k < 3; k++) if (e[k] && bend(idx[t + k], idx[t + (k + 1) % 3]) < 0.9998) T.push(e[k], e[(k + 1) % 3], e[(k + 2) % 3]); }
    for (let r = 0, go = 1; go && r < 6; r++) { go = 0; for (let i = 0; i < T.length; i += 3) { const e = T[i], h = H(e), l = 1.8 * Math.max(H(T[i + 1]), H(T[i + 2])) + 0.0003; if (h > l) { const q = l / h; e.x *= q; e.y *= q; e.z *= q; go = 1; } } } }
  if (rim) rings(P, idx, weld, u, sag / 1000, (a, b, x, y, z) => E.set(key(a, b), { x, y, z, flat: true }));
  if (turn) yield* spin(P, N, idx, u, turn, (a, b, x, y, z) => E.set(key(weld[a], weld[b]), { x, y, z }));
  yield; if (!E.size) return null;
  const names = Object.keys(A), out = {}, mid = new Map(), add = [], I = []; let m = n;
  const half = (a, b, c) => { const e = E.get(key(weld[a], weld[b])); if (!e) return -1; const k = key(a, b); let v = mid.get(k); if (v === undefined) { mid.set(k, (v = m++)); add.push(a, b, e, c); } return v; };
  for (let t = 0; t < idx.length; t += 3) {
    if (!(t % 6144)) yield; const a = idx[t], b = idx[t + 1], c = idx[t + 2], x = half(a, b, c), y = half(b, c, a), z = half(c, a, b), k = (x >= 0) + (y >= 0) * 2 + (z >= 0) * 4;
    if (k === 0) I.push(a, b, c); else if (k === 7) I.push(a, x, z, x, b, y, z, y, c, x, y, z); else if (k === 1) I.push(a, x, c, x, b, c); else if (k === 2) I.push(b, y, a, y, c, a); else if (k === 4) I.push(c, z, b, z, a, b);
    else if (k === 3) I.push(x, b, y, a, x, c, x, y, c); else if (k === 6) I.push(y, c, z, b, y, a, y, z, a); else I.push(z, a, x, c, z, b, z, x, b);
  }
  const at = (i, k) => P[i * 4 + k] * u;
  for (const k of names) {
    yield; const s = A[k].itemSize, src = A[k].array, R = new src.constructor(m * s); R.set(src); out[k] = R;
    for (let i = 0; i < add.length; i += 4) { const a = add[i] * s, b = add[i + 1] * s, e = add[i + 2], c = add[i + 3] * s, o = (n + i / 4) * s;
      if (k === 'normal') { let x = src[a] + src[b], y = src[a + 1] + src[b + 1], z = src[a + 2] + src[b + 2]; const l = 32767 / (Math.hypot(x, y, z) || 1); R[o] = x * l; R[o + 1] = y * l; R[o + 2] = z * l; R[o + 3] = src[a + 3]; }
      else if (k === 'position') { const f = (v, d) => Math.max(0, Math.min(65535, Math.round(v + d / u))); R[o] = f((src[a] + src[b]) / 2, e.x); R[o + 1] = f((src[a + 1] + src[b + 1]) / 2, e.y); R[o + 2] = f((src[a + 2] + src[b + 2]) / 2, e.z); R[o + 3] = src[a + 3]; }
      else {
        // 平盘的边挪了多远，贴图也跟着挪多远，不然表盘的刻度会被扯弯
        let g = 0; if (e.flat && k === 'uv') { const p = add[i], q = add[i + 1], r = add[i + 3], cx = at(r, 0) - (at(p, 0) + at(q, 0)) / 2, cy = at(r, 1) - (at(p, 1) + at(q, 1)) / 2, cz = at(r, 2) - (at(p, 2) + at(q, 2)) / 2; g = (e.x * cx + e.y * cy + e.z * cz) / (cx * cx + cy * cy + cz * cz || 1); g = Math.max(-0.5, Math.min(0.5, g)); }
        for (let q = 0; q < s; q++) { const v = (src[a + q] + src[b + q]) / 2; R[o + q] = g ? Math.max(0, Math.min(65535, Math.round(v + (src[c + q] - v) * g))) : Math.round(v); }
      }
    }
  }
  return { A: out, idx: m > 65535 ? new Uint32Array(I) : new Uint16Array(I) };
}

// 表盘、圆孔、管口：平的东西从法线上看不出弯。把只有一边三角的棱连成圈，点都落在同一个圆上的，就照着圆补
function rings(P, idx, weld, u, sag, put) {
  // 每条棱挨着几个三角：开放寻址的小哈希，比 Map 省一大截
  let cap = 1024; while (cap < idx.length * 1.5) cap *= 2; const H = new Int32Array(cap * 3).fill(-1), to = new Map(), L = [];
  for (let t = 0; t < idx.length; t += 3) for (let k = 0; k < 3; k++) { const p = weld[idx[t + k]], q = weld[idx[t + (k + 1) % 3]]; if (p === q) continue; const a = p < q ? p : q, b = p < q ? q : p; let h = (Math.imul(a, 73856093) ^ Math.imul(b, 19349663)) & (cap - 1); while (H[h * 3] !== -1 && (H[h * 3] !== a || H[h * 3 + 1] !== b)) h = (h + 1) & (cap - 1); if (H[h * 3] === -1) { H[h * 3] = a; H[h * 3 + 1] = b; H[h * 3 + 2] = p < q ? 1 : 2; } else H[h * 3 + 2] = 0; }
  for (let h = 0; h < cap; h++) { const d = H[h * 3 + 2]; if (d < 1) continue; const a = H[h * 3], b = H[h * 3 + 1], p = d === 1 ? a : b, q = d === 1 ? b : a; to.set(p, to.has(p) ? -1 : q); }
  const done = new Set(), x = (i) => P[i * 4] * u, y = (i) => P[i * 4 + 1] * u, z = (i) => P[i * 4 + 2] * u;
  for (const s of to.keys()) {
    if (done.has(s)) continue; L.length = 0; let p = s; while (p !== undefined && p !== -1 && !done.has(p) && L.length < 97) { done.add(p); L.push(p); p = to.get(p); } const m = L.length; if (p !== s || m < 5 || m > 96) continue;
    let cx = 0, cy = 0, cz = 0, nx = 0, ny = 0, nz = 0; for (const i of L) { cx += x(i) / m; cy += y(i) / m; cz += z(i) / m; }
    for (let k = 0; k < m; k++) { const i = L[k], j = L[(k + 1) % m], a = x(i) - cx, b = y(i) - cy, c = z(i) - cz, d = x(j) - cx, e = y(j) - cy, f = z(j) - cz; nx += b * f - c * e; ny += c * d - a * f; nz += a * e - b * d; }
    const l = Math.hypot(nx, ny, nz); if (l < 1e-9) continue; nx /= l; ny /= l; nz /= l; let ex = x(s) - cx, ey = y(s) - cy, ez = z(s) - cz; const g = ex * nx + ey * ny + ez * nz; ex -= g * nx; ey -= g * ny; ez -= g * nz; const r = Math.hypot(ex, ey, ez) || 1; ex /= r; ey /= r; ez /= r; const fx = ny * ez - nz * ey, fy = nz * ex - nx * ez, fz = nx * ey - ny * ex;
    let uu = 0, vv = 0, uv = 0, a3 = 0, b3 = 0; const Q = L.map((i) => { const a = x(i) - cx, b = y(i) - cy, c = z(i) - cz, U = a * ex + b * ey + c * ez, V = a * fx + b * fy + c * fz; uu += U * U; vv += V * V; uv += U * V; a3 += U * U * U + U * V * V; b3 += V * V * V + V * U * U; return [U, V, a * nx + b * ny + c * nz]; });
    const D = uu * vv - uv * uv; if (Math.abs(D) < 1e-18) continue; const U = (a3 * vv - b3 * uv) / 2 / D, V = (b3 * uu - a3 * uv) / 2 / D, R = Math.sqrt(U * U + V * V + (uu + vv) / m), eps = Math.max(0.02 * R, 0.00008); if (R < 0.002 || R > 0.09 || Q.some((q) => Math.abs(Math.hypot(q[0] - U, q[1] - V) - R) > eps || Math.abs(q[2]) > eps * 1.5)) continue;
    // 切了角的方块，八个顶点也正好在一个圆上：哪一段跨得太开就不是圆
    if (Q.some((a, k) => Math.hypot(a[0] - Q[(k + 1) % m][0], a[1] - Q[(k + 1) % m][1]) > 0.8 * R)) continue;
    for (let k = 0; k < m; k++) { const a = Q[k], b = Q[(k + 1) % m], M = (a[0] + b[0]) / 2 - U, W = (a[1] + b[1]) / 2 - V, d = Math.hypot(M, W); if (d < 0.4 * R || R - d < sag) continue; const t = R / d - 1, p = M * t, q = W * t; put(L[k], L[(k + 1) % m], p * ex + q * fx, p * ey + q * fy, p * ez + q * fz); }
  }
}

// 绕轴一圈的零件（表在 detail/turned.js）：减面以后各圈剩的段数不一样，正对着法线的那一圈从法线上看不出弯，镀铬圈的反光就折成一截一截的。
// 知道了轴和圆心就好办：法线先摆正到过轴的平面里，每条棱在柱坐标里取中点，弧就是真圆。L = { org, first, list: [[圆心, 轴, 半径起止, 高度起止]…] }
function* spin(P, N, idx, u, L, put) {
  const n = P.length >> 2, id = new Uint8Array(n), R = new Float32Array(n), H = new Float32Array(n), W = new Float32Array(n), F = new Float32Array(n), B = [], tol = L.first ? 0.00025 : 0.0015, [ox, oy, oz] = L.org;
  for (let g = 0; g < L.list.length; g++) {
    if (!(g & 7)) yield; const q = L.list[g], cx = q[0] / 1e4 - ox, cy = q[1] / 1e4 - oy, cz = q[2] / 1e4 - oz, l = Math.hypot(q[3], q[4], q[5]), ax = q[3] / l, ay = q[4] / l, az = q[5] / l, r0 = q[6] / 1e4 - tol, r1 = q[7] / 1e4 + tol, h0 = q[8] / 1e4 - tol, h1 = q[9] / 1e4 + tol, far = r1 + Math.max(-h0, h1);
    let ex = 0, ey = az, ez = -ay; if (Math.abs(ax) > 0.7) { ex = -az; ey = 0; ez = ax; } const e = Math.hypot(ex, ey, ez); ex /= e; ey /= e; ez /= e; const fx = ay * ez - az * ey, fy = az * ex - ax * ez, fz = ax * ey - ay * ex; B.push([cx, cy, cz, ax, ay, az, ex, ey, ez, fx, fy, fz]);
    for (let i = 0, k = 0; i < n; i++, k += 4) {
      const x = P[k] * u - cx; if (x > far || x < -far) continue; const y = P[k + 1] * u - cy; if (y > far || y < -far) continue; const z = P[k + 2] * u - cz; if (z > far || z < -far) continue;
      const h = x * ax + y * ay + z * az; if (h < h0 || h > h1) continue; const p = x * ex + y * ey + z * ez, o = x * fx + y * fy + z * fz, r = Math.hypot(p, o); if (r < r0 || r > r1) continue;
      let a = N[k] / 32767, b = N[k + 1] / 32767, c = N[k + 2] / 32767, nh = a * ax + b * ay + c * az, np = a * ex + b * ey + c * ez, no = a * fx + b * fy + c * fz, nr = 0; const m = Math.hypot(nh, np, no) || 1; nh /= m;
      if (r > 0.0012) { nr = (np * p + no * o) / r / m; if (Math.abs(no * p - np * o) / r / m > 0.34) continue; const s = Math.hypot(nr, nh) || 1; nr /= s; nh /= s; if (L.first) { p1(N, k, nr * p / r, nr * o / r, nh, B[g]); } }
      id[i] = g + 1; R[i] = r; H[i] = h; W[i] = Math.atan2(o, p); F[i] = Math.atan2(nh, nr); if (r <= 0.0012) F[i] = nh > 0 ? 1.5708 : -1.5708;
    }
  }
  for (let t = 0; t < idx.length; t += 3) {
    if (!(t % 6144)) yield; const g = id[idx[t]]; if (!g || id[idx[t + 1]] !== g || id[idx[t + 2]] !== g) continue; const [cx, cy, cz, ax, ay, az, ex, ey, ez, fx, fy, fz] = B[g - 1];
    for (let k = 0; k < 3; k++) {
      const i = idx[t + k], j = idx[t + (k + 1) % 3], nri = Math.cos(F[i]), nrj = Math.cos(F[j]), nhi = Math.sin(F[i]), nhj = Math.sin(F[j]); if (Math.abs(nri) < 0.12 && Math.abs(nrj) < 0.12) continue; // 平的端面里头不动，外沿归侧壁那边管
      const c = R[i] < 0.0012 || R[j] < 0.0012; let d = c ? 0 : W[j] - W[i]; d -= Math.round(d / 6.28319) * 6.28319; let b = F[j] - F[i]; b -= Math.round(b / 6.28319) * 6.28319; if (Math.abs(d) > 0.9 || Math.abs(b) > 1.75) continue;
      const r = (R[i] + R[j]) / 2, dr = R[j] - R[i], dh = H[j] - H[i]; if (!((Math.abs(d) > 0.17 && r * (1 - Math.cos(d / 2)) > 1.2e-4) || (Math.abs(b) > 0.2 && Math.hypot(dr, dh) * Math.abs(b) > 2e-3))) continue;
      const da = -(dr * nri + dh * nhi) / 8, db = (dr * nrj + dh * nhj) / 8, on = da * db > 0, rm = r + (on ? nri * da + nrj * db : 0), hm = (H[i] + H[j]) / 2 + (on ? nhi * da + nhj * db : 0), w = c ? (R[i] < R[j] ? W[j] : W[i]) : W[i] + d / 2, p = rm * Math.cos(w), o = rm * Math.sin(w), a = i * 4, e = j * 4;
      put(i, j, cx + ex * p + fx * o + ax * hm - (P[a] + P[e]) * u / 2, cy + ey * p + fy * o + ay * hm - (P[a + 1] + P[e + 1]) * u / 2, cz + ez * p + fz * o + az * hm - (P[a + 2] + P[e + 2]) * u / 2);
    }
  }
}
const p1 = (N, k, a, b, c, [, , , ax, ay, az, ex, ey, ez, fx, fy, fz]) => { N[k] = Math.round((ex * a + fx * b + ax * c) * 32767); N[k + 1] = Math.round((ey * a + fy * b + ay * c) * 32767); N[k + 2] = Math.round((ez * a + fz * b + az * c) * 32767); };

// 嵌在皮里的开关、饰条只比皮高一点点，皮一鼓就把它吞了：硬件占着的格子（2 厘米见方）记下来，旁边的皮不动
const cell = (x, y, z) => ((Math.floor(x * 50) & 127) * 128 + (Math.floor(y * 50) & 127)) * 512 + (Math.floor(z * 50) & 511);
function solid(meshes) {
  const B = new Uint8Array(1 << 20);
  for (const { pos: P, idx: I, scl, org: [ox, oy, oz] } of meshes) { const u = scl / 65535; for (let t = 0; t < I.length; t += 3) {
    const a = I[t] * 4, b = I[t + 1] * 4, c = I[t + 2] * 4, x = P[a] * u + ox, y = P[a + 1] * u + oy, z = P[a + 2] * u + oz, bx = (P[b] - P[a]) * u, by = (P[b + 1] - P[a + 1]) * u, bz = (P[b + 2] - P[a + 2]) * u, cx = (P[c] - P[a]) * u, cy = (P[c + 1] - P[a + 1]) * u, cz = (P[c + 2] - P[a + 2]) * u;
    const L = Math.max(Math.abs(bx), Math.abs(by), Math.abs(bz), Math.abs(cx), Math.abs(cy), Math.abs(cz)); if (L > 0.16) continue; const n = Math.ceil(L * 50) || 1;
    for (let i = 0; i <= n; i++) for (let j = 0; i + j <= n; j++) { const p = i / n, q = j / n, h = cell(x + bx * p + cx * q, y + by * p + cy * q, z + bz * p + cz * q); B[h >> 3] |= 1 << (h & 7); }
  } }
  return (m) => { const u = m.scl / 65535, [ox, oy, oz] = m.org; return (P, a, b) => { a *= 4; b *= 4; for (let t = 0.25; t < 1; t += 0.25) { const x = (P[a] + (P[b] - P[a]) * t) * u + ox, y = (P[a + 1] + (P[b + 1] - P[a + 1]) * t) * u + oy, z = (P[a + 2] + (P[b + 2] - P[a + 2]) * t) * u + oz; for (let k = 0; k < 8; k++) { const h = cell(x + (k & 1 ? 0.01 : -0.01), y + (k & 2 ? 0.01 : -0.01), z + (k & 4 ? 0.01 : -0.01)); if (B[h >> 3] & (1 << (h & 7))) return true; } } return false; }; };
}

// 一批部件：rule(部件) 给出 [弯几度, 弦高几毫米, 做几遍, 棱长几米以内, 成圈的开口要不要补]，不用补的给空。一帧只忙几毫秒；有人在等（hurry）就多做一些
export async function soften(meshes, rule, hurry = () => false, turned = {}) {
  let t = performance.now(); const rest = async () => { if (performance.now() - t > (hurry() ? 12 : 4)) { await beat(); t = performance.now(); } }; const near = solid(meshes.filter((m) => { const q = m.geo && rule(m); return q && q[4]; }));
  for (const m of meshes) {
    const q = m.geo && rule(m); if (!q) continue; const g = m.geo, by = q[4] ? null : near(m), list = q[4] && turned[m.name.replace('int__', '')];
    for (let k = 0; k < q[2]; k++) { const A = g.attributes, it = round(A, g.index.array, m.scl, q[0], q[1], q[3], q[4], by, list && { org: m.org, first: !k, list }); let s; while (!(s = it.next()).done) await rest(); const r = s.value; if (!r) break; for (const n in r.A) g.setAttribute(n, new BufferAttribute(r.A[n], A[n].itemSize, true)); g.setIndex(new BufferAttribute(r.idx, 1)); m.pos = r.A.position; m.idx = r.idx; }
    await rest();
  }
}
