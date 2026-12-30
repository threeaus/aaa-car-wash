"""跑车内饰 UI 自发光贴图 1024²：仪表 / 竖置中控 / 按键字符。python3 int_sport_ui.py <字体目录> <输出.png>
RECT 供建模脚本取 uv（u0,v0,u1,v1，v 向上）"""
import math
PX = dict(cluster=(0, 0, 1024, 400), center=(0, 408, 384, 1024), start=(400, 408, 528, 536), D=(536, 408, 632, 504), N=(640, 408, 736, 504), R=(744, 408, 840, 504), red=(848, 408, 912, 472), warn=(400, 544, 720, 704), keyA=(728, 512, 824, 576), keyB=(832, 512, 928, 576), keyC=(728, 584, 824, 648), keyD=(832, 584, 928, 648), roof=(728, 656, 984, 720), wl=(400, 720, 656, 816), wr=(664, 728, 920, 824), white=(920, 408, 984, 472), lamp=(400, 832, 528, 896), **{'pass': (536, 832, 1016, 896)}, tick=(536, 920, 1016, 1016))
RECT = {k: ((a+1.5)/1024, 1-(d-1.5)/1024, (c-1.5)/1024, 1-(b+1.5)/1024) for k, (a, b, c, d) in PX.items()}
def draw(fd, out):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    S = 3; im = Image.new('RGB', (1024*S, 1024*S)); d = ImageDraw.Draw(im); f = lambda n, z: ImageFont.truetype(fd+'/'+n, int(z*S)); AC = (196, 232, 30); W = (228, 236, 240); G = (96, 106, 112); RED = (255, 38, 22)
    B, A, M = 'BebasNeue-Regular.ttf', 'Anton-Regular.ttf', 'ShareTechMono-Regular.ttf'
    def T(x, y, s, z, c=W, n=B, a='mm'): d.text((x*S, y*S), s, font=f(n, z), fill=c, anchor=a)
    def L(p, c, w): d.line([(x*S, y*S) for x, y in p], fill=c, width=max(1, int(w*S)), joint='curve')
    def arc(cx, cy, r, a0, a1, c, w): d.arc([(cx-r)*S, (cy-r)*S, (cx+r)*S, (cy+r)*S], a0, a1, fill=c, width=int(w*S))
    def rr(x0, y0, x1, y1, r, fill=None, ol=None, w=1): d.rounded_rectangle([x0*S, y0*S, x1*S, y1*S], r*S, fill=fill, outline=ol, width=int(w*S))
    # 仪表：横贯式转速条 + 档位
    n = 90
    for k in range(n):
        q = k/(n-1); x = 60+904*q; h = 40+46*q; y = 116-70*math.sin(q*math.pi*.5)*.35; c = RED if q > .86 else AC if q < .30 else (38, 44, 48); L([(x, y), (x, y+h)], c, 6)
    for k in range(10): q = k/9; x = 60+904*q; T(x, 186+10*q, str(k), 34, RED if k > 7 else W)
    T(512, 282, '0', 132, W, A); T(512, 368, 'km/h', 30, G); T(250, 290, 'P', 120, AC, A); T(250, 368, 'TRACK', 28, G)
    for i, (a, b) in enumerate((('OIL', '88'), ('H2O', '84'))): x = 720+i*140; T(x, 262, a, 28, G); T(x, 304, b, 56, W); d.rectangle([(x-46)*S, 344*S, (x+46)*S, 350*S], fill=(40, 46, 50)); d.rectangle([(x-46)*S, 344*S, (x+10+i*8)*S, 350*S], fill=AC)
    T(100, 268, '18:42', 44, W); T(100, 310, '26°C', 32, G); L([(60, 340), (140, 340)], (40, 46, 50), 3)
    # 中控竖屏
    y0 = 408; T(30, y0+30, '18:42', 34, W, a='lm'); T(354, y0+30, '26°', 34, G, a='rm'); rr(16, y0+56, 368, y0+330, 14, (10, 14, 16)); 
    import random; rnd = random.Random(4)
    for k in range(9): yy = y0+80+k*30; L([(18, yy+rnd.uniform(-18, 18)), (190, yy+rnd.uniform(-10, 10)), (366, yy+rnd.uniform(-18, 18))], (30, 38, 42), 3)
    for k in range(7): xx = 40+k*52; L([(xx, y0+58), (xx+rnd.uniform(-20, 20), y0+190), (xx+rnd.uniform(-30, 30), y0+328)], (30, 38, 42), 3)
    L([(190, y0+326), (192, y0+250), (150, y0+206), (156, y0+140), (250, y0+110), (262, y0+60)], AC, 9); d.ellipse([178*S, (y0+266)*S, 206*S, (y0+294)*S], fill=W); T(70, y0+92, '350 m', 40, W)
    rr(16, y0+342, 368, y0+446, 14, (14, 18, 20)); rr(28, y0+354, 108, y0+434, 8, (60, 20, 80)); d.ellipse([48*S, (y0+374)*S, 88*S, (y0+414)*S], fill=(230, 90, 160)); T(124, y0+376, 'NIGHT DRIVE', 34, W, a='lm'); d.rectangle([124*S, (y0+412)*S, 350*S, (y0+417)*S], fill=(44, 50, 54)); d.rectangle([124*S, (y0+412)*S, 240*S, (y0+417)*S], fill=AC)
    for i, s in enumerate(('COMFORT', 'SPORT', 'TRACK')): x = 16+i*119; rr(x, y0+460, x+113, y0+516, 10, AC if i == 2 else (18, 22, 24)); T(x+57, y0+489, s, 28, (8, 10, 4) if i == 2 else G)
    for i, s in enumerate(('21°', '21°')): T(80+i*224, y0+566, s, 60, W)
    for k in range(5): d.rectangle([(166+k*12)*S, (y0+580-k*7)*S, (173+k*12)*S, (y0+584)*S], fill=AC if k < 3 else (44, 50, 54))
    # 启动键：红底白字
    x0, y1 = 400, 408; d.rectangle([x0*S, y1*S, (x0+128)*S, (y1+128)*S], fill=(150, 10, 6)); T(464, 456, 'ENGINE', 25); T(464, 492, 'START', 36)
    for k, c in (('D', W), ('N', AC), ('R', W)): a, b, c_, e = PX[k]; T((a+c_)/2, (b+e)/2+4, k, 84, c, A)
    a, b, c, e = PX['red']; d.rectangle([a*S, b*S, c*S, e*S], fill=(200, 14, 8)); a, b, c, e = PX['white']; d.rectangle([a*S, b*S, c*S, e*S], fill=(255, 244, 225))
    a, b, c, e = PX['warn']; d.rectangle([a*S, b*S, c*S, e*S], fill=(150, 150, 146)); d.rectangle([a*S, b*S, c*S, (b+44)*S], fill=(190, 150, 10)); T((a+c)/2, b+24, 'CAUTION', 40, (10, 10, 10)); [d.rectangle([(a+18)*S, (b+62+i*22)*S, (c-30-i*37 % 70)*S, (b+70+i*22)*S], fill=(50, 50, 50)) for i in range(4)]
    def icon(k, fn): a, b, c, e = PX[k]; fn((a+c)/2, (b+e)/2)
    icon('keyA', lambda x, y: [L([(x-24, y+14), (x-14, y-12), (x+14, y-12), (x+24, y+14), (x-24, y+14)], W, 4), L([(x, y-4), (x, y+10)], W, 4)])
    icon('keyB', lambda x, y: [L([(x-24+k*16, y+14), (x-18+k*16, y), (x-24+k*16, y-14)], W, 4) for k in range(3)])
    icon('keyC', lambda x, y: [L([(x-20, y+16), (x, y-16), (x+20, y+16), (x-20, y+16)], RED, 5)])
    icon('keyD', lambda x, y: [arc(x, y, 18, -60, 240, W, 4), L([(x, y-22), (x, y-4)], W, 4)])
    a, b, c, e = PX['roof']; [T(a+44+i*84, (b+e)/2, s, 34, W if i != 1 else RED) for i, s in enumerate(('L', 'SOS', 'R'))]
    for k in ('wl', 'wr'):
        a, b, c, e = PX[k]; xs = [a+44+i*84 for i in range(3)]; y = (b+e)/2; L([(xs[0]-14, y), (xs[0]+14, y)], W, 5)
        if k == 'wr': L([(xs[0], y-14), (xs[0], y+14)], W, 5)
        T(xs[1], y+2, 'ESC' if k == 'wl' else 'M', 38, AC); L([(xs[2]-8, y-14), (xs[2]+10, y), (xs[2]-8, y+14)], W, 5)
    a, b, c, e = PX['pass']; T(a+10, (b+e)/2, 'ZERO', 44, AC, a='lm'); T(a+92, (b+e)/2, 'APEX', 44, W, a='lm'); d.rectangle([(a+180)*S, ((b+e)/2-2)*S, (c-90)*S, ((b+e)/2+2)*S], fill=(44, 50, 54)); d.rectangle([(a+180)*S, ((b+e)/2-2)*S, (a+300)*S, ((b+e)/2+2)*S], fill=AC); T(c-10, (b+e)/2, '18:42', 38, G, a='rm')
    a, b, c, e = PX['tick']
    for k in range(24): L([(a+10+k*20, e-20), (a+10+k*20, e-(60 if k % 4 else 90))], G, 3)
    im = im.resize((1024, 1024), Image.LANCZOS); gl = im.filter(ImageFilter.GaussianBlur(5)); from PIL import ImageChops; ImageChops.add(im, gl.point(lambda v: int(v*.22))).save(out)
if __name__ == '__main__':
    import sys; draw(*sys.argv[1:3])
