// 加载画面：主包里头一帧就画出来。三维引擎还没起来，自己带一份最小的着色器；引擎起来以后共用同一个上下文，画完请它重置状态
import { sheet2d } from './platform.js';

const VS = '#version 300 es\nout vec2 v;void main(){v=vec2(gl_VertexID&1,gl_VertexID>>1)*2.;gl_Position=vec4(v*2.-1.,0.,1.);}';
const FS = `#version 300 es
precision highp float;uniform sampler2D tC,tW;uniform vec2 uR;uniform vec4 uP;uniform float uT;in vec2 v;out vec4 o;
float line(vec2 p,float h,float r){vec2 q=abs(p)-vec2(h,r);return clamp(.5-(length(max(q,0.))+min(max(q.x,q.y),0.)),0.,1.);}
void main(){vec2 p=v*uR,s=uR/uP.w,c=uR*.5;float A=${(1920 / 1080).toFixed(5)},k=max(uR.x/A,uR.y);vec2 u=(p-c)/vec2(k*A,k)+.5;
  vec3 b=texture(tC,u).rgb*uP.y;float y=p.y/uR.y;b*=mix(.10,1.,smoothstep(.02,.34,y));b*=1.-.35*smoothstep(.80,1.,y);
  float w=min(uR.x*.22,220.*uP.w),d=line(p-vec2(c.x,uR.y*.115),w,1.*uP.w),x=(p.x-c.x+w)/(2.*w);
  vec3 L=mix(vec3(1.),vec3(1.,.80,.58),.8);b=mix(b,vec3(1.),d*.20*uP.z);b=mix(b,L,d*step(x,uP.x)*uP.z);
  float g=exp(-pow((x-uP.x)*w/(26.*uP.w),2.))*exp(-pow((p.y-uR.y*.115)/(7.*uP.w),2.));b+=L*g*.45*uP.z*step(.001,uP.x)*(.8+.2*sin(uT*5.));
  if(uP.z<1.){vec2 q=(p-vec2(c.x,uR.y*.17))/(uP.w*vec2(360.,120.))+.5;if(q.x>0.&&q.x<1.&&q.y>0.&&q.y<1.)b=mix(b,vec3(1.),texture(tW,q).a*(1.-uP.z));}
  b+=(fract(52.98292*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))-.5)/255.;o=vec4(b,1.);}`;
export class Cover {
  constructor(gl) {
    this.gl = gl; const sh = (t, s) => { const q = gl.createShader(t); gl.shaderSource(q, s); gl.compileShader(q); if (!gl.getShaderParameter(q, gl.COMPILE_STATUS)) throw new Error('加载画面 ' + gl.getShaderInfoLog(q)); return q; }, p = this.p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('加载画面 ' + gl.getProgramInfoLog(p));
    this.vao = gl.createVertexArray(); this.u = {}; for (const k of ['tC', 'tW', 'uR', 'uP', 'uT']) this.u[k] = gl.getUniformLocation(p, k); this.pic = this.tex(new Uint8Array([6, 6, 7, 255])); this.word = this.tex(new Uint8Array([0, 0, 0, 0])); this.k = 0; this.v = 0; this.lit = 0; this.stop = 0; this.at = null; this.has = false;
  }
  tex(src) { const gl = this.gl, t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); if (src instanceof Uint8Array) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, src); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); return t; }
  picture(bmp) { this.gl.deleteTexture(this.pic); this.pic = this.tex(bmp); this.has = true; }
  // 只进不退
  to(v) { this.k = Math.max(this.k, Math.min(1, v)); }
  // 出错：一句话加一个重试
  fail(msg, face) { const c = sheet2d(720, 240), x = c.getContext('2d'); x.translate(0, 240); x.scale(2, -2); x.textAlign = 'center'; x.fillStyle = '#fff'; x.font = '500 17px ' + face; x.fillText(msg, 180, 34); if (this.again !== false) { x.lineWidth = 1.2; x.strokeStyle = 'rgba(255,255,255,.62)'; x.beginPath(); x.roundRect ? x.roundRect(130, 58, 100, 38, 19) : x.rect(130, 58, 100, 38); x.stroke(); x.font = '500 15px ' + face; x.fillText('重新加载', 180, 82); } this.gl.deleteTexture(this.word); this.word = this.tex(c); this.stop = 1; }
  // 按到「重新加载」没有（窗口像素）
  hit(x, y, w, h) { return this.stop > 0 && Math.abs(x - w / 2) < 90 && y > h * 0.76 && y < h * 0.90; }
  draw(W, H, dpr, dt, t) {
    const gl = this.gl; this.v += (this.k - this.v) * Math.min(1, dt * 7); if (this.k - this.v < 0.002) this.v = this.k; if (this.has) this.lit = Math.min(1, this.lit + dt * 2.2); const e = this.lit * this.lit * (3 - 2 * this.lit); if (this.stop) this.dim = Math.min(1, (this.dim || 0) + dt * 3);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); for (const k of [gl.BLEND, gl.DEPTH_TEST, gl.CULL_FACE, gl.SCISSOR_TEST, gl.STENCIL_TEST]) gl.disable(k); gl.colorMask(true, true, true, true); gl.useProgram(this.p); gl.bindVertexArray(this.vao);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.word); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.pic); gl.uniform1i(this.u.tC, 0); gl.uniform1i(this.u.tW, 1); gl.uniform2f(this.u.uR, W, H); gl.uniform4f(this.u.uP, this.v, e, 1 - (this.dim || 0), dpr); gl.uniform1f(this.u.uT, t); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindVertexArray(null); gl.useProgram(null);
  }
  dispose() { const gl = this.gl; gl.deleteTexture(this.pic); gl.deleteTexture(this.word); gl.deleteProgram(this.p); gl.deleteVertexArray(this.vao); }
}
