"""道具贴图印刷图案（全部虚构品牌/机构；字体均为 OFL 开源字体）。用法: python3 props_art.py <out> <fonts>"""
import sys, os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
OUT, FD = sys.argv[1:3]
FN = dict(sans='NotoSansSC%5Bwght%5D.ttf', serif='NotoSerifSC%5Bwght%5D.ttf', brush='MaShanZheng-Regular.ttf', wei='ZCOOLXiaoWei-Regular.ttf', cute='ZCOOLKuaiLe-Regular.ttf', bebas='BebasNeue-Regular.ttf',
          play='PlayfairDisplay%5Bwght%5D.ttf', paci='Pacifico-Regular.ttf', anton='Anton-Regular.ttf', mono='ShareTechMono-Regular.ttf', hand='LongCang-Regular.ttf')
def font(n, s, w=None):
    f = ImageFont.truetype(os.path.join(FD, FN[n]), int(s))
    if w and n in ('sans', 'serif', 'play'): f.set_variation_by_axes([w])
    return f
def new(w, h, c): return Image.new('RGB', (int(w), int(h)), c)
def save(im, n): im.convert('RGB').save(os.path.join(OUT, n+'.png'))
def T(d, xy, t, f, c, a='mm', **k): d.text(xy, t, font=f, fill=c, anchor=a, **k)
def V(d, x, y, t, f, c, gap=1.05):  # 竖排
    for ch in t: d.text((x, y), ch, font=f, fill=c, anchor='mt'); y += f.size*gap
def rotT(im, xy, t, f, c, ang):
    l = Image.new('L', im.size, 0); ImageDraw.Draw(l).text(xy, t, font=f, fill=255, anchor='mm'); l = l.rotate(ang, center=xy, resample=Image.BICUBIC); im.paste(Image.new('RGB', im.size, c), (0, 0), l)
def noise(w, h, s, seed=0, oct=4):
    r = np.random.default_rng(seed); o = np.zeros((h, w), 'f'); a = 1; tot = 0
    for k in range(oct):
        n = Image.fromarray(r.random((max(2, int(h/s)+2), max(2, int(w/s)+2))).astype('f')).resize((w, h), Image.BICUBIC); o += a*np.asarray(n); tot += a; a *= .55; s = max(1, s/2.1)
    return o/tot
def wear(im, seed=0, k=.05):
    """印刷/老化的整体微差"""
    n = noise(im.width, im.height, im.width/6, seed)[..., None]; x = np.asarray(im, 'f'); return Image.fromarray(np.clip(x*(1+(n-.5)*k*4), 0, 255).astype('u1'))
def mountains(d, W, y0, H, col, seed, n=3):
    r = random.Random(seed)
    for l in range(n):
        ph = [r.random()*6.28 for _ in range(6)]; pts = []
        for x in range(0, W+8, 8):
            t = x/W*2*math.pi; y = sum(math.sin(t*(k+1)*(2 if k > 2 else 1)+ph[k])/(k+1.3) for k in range(6)); pts.append((x, y0+l*H*.28-H*.22*abs(y)-H*.05*y))
        d.polygon(pts+[(W+8, y0+H*2), (0, y0+H*2)], fill=col[l])
def grid6(cells, S=512):
    im = new(S*3, S*2, 'white')
    for i, c in enumerate(cells): im.paste(c.convert('RGB').resize((S, S), Image.LANCZOS), (i % 3*S, i//3*S))
    return im
def seal(sz, lines, c='#a32018', f='serif'):
    im = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle((4, 4, sz-4, sz-4), sz*.08, outline=c, width=max(2, sz//22)); n = len(lines); s = sz*.8/max(n, max(map(len, lines)))
    for i, l in enumerate(lines[::-1]):
        V(d, sz/2+(i-(n-1)/2)*s*1.02, sz*.5-len(l)*s*.5, l, font(f, s*.94, 900), c, 1.04)
    return im
def barcode(d, x, y, w, h, seed, c='#1c1a18'):
    r = random.Random(seed); p = x
    while p < x+w: b = r.choice((2, 2, 3, 5)); d.rectangle((p, y, p+b-1, y+h), fill=c); p += b+r.choice((2, 3, 5))
def qrish(d, x, y, s, seed, n=25, c='#1c1a18'):
    r = random.Random(seed); u = s/n
    for i in range(n):
        for j in range(n):
            fx = min(i, n-1-i) < 7 and j < 7 or i < 7 and n-1-j < 7
            if fx: a_, b_ = (i if i < 7 else n-1-i), (j if j < 7 else n-1-j); on = a_ in (0, 6) or b_ in (0, 6) or (2 <= a_ <= 4 and 2 <= b_ <= 4)
            else: on = r.random() < .48
            if on: d.rectangle((x+i*u, y+j*u, x+(i+1)*u-.5, y+(j+1)*u-.5), fill=c)

# ================================================================ A 老板
def sedan():
    W, H = 2048, 844; im = new(W, H, '#17392c'); d = ImageDraw.Draw(im); g = '#b99a5b'
    mountains(d, W, 560, 260, ('#24523f', '#1d4536', '#12302a'), 3); d.rectangle((0, 24, W, 34), fill=g); d.rectangle((0, 42, W, 45), fill=g); d.rectangle((0, H-34, W, H-24), fill=g); d.rectangle((0, H-46, W, H-43), fill=g)
    for k in (0, 1):
        x = 512+k*1024; d.rounded_rectangle((x-150, 110, x+150, 700), 24, fill='#d9c79c', outline=g, width=8); d.rounded_rectangle((x-134, 126, x+134, 684), 16, outline='#7a2a1c', width=3)
        V(d, x+18, 160, '云隐', font('brush', 210), '#231c14', 1.0); V(d, x-92, 190, '高山乌龙', font('serif', 44, 700), '#4b2a1a', 1.2); s = seal(76, ['隐', '云']); im.paste(s, (int(x-122), 560), s)
        T(d, (x, 648), '清香 · 特级', font('serif', 30, 600), '#4b2a1a')
        x2 = (x+512) % W; V(d, x2+60, 170, '一叶藏山色', font('wei', 62), g, 1.12)
        for i, t in enumerate(('品名  云隐乌龙', '净含量  125克', '贮存  避光密封', '产地  云隐山')): V(d, x2-20-i*40, 180, t.replace('  ', ' '), font('serif', 25, 500), '#cdb67f', 1.1)
    save(wear(im, 1), 'tea_label')
    im = new(512, 512, '#17392c'); d = ImageDraw.Draw(im)
    for r_, w in ((240, 6), (222, 2), (120, 3)): d.ellipse((256-r_, 256-r_, 256+r_, 256+r_), outline=g, width=w)
    T(d, (256, 250), '隐', font('brush', 200), g)
    for k in range(24): a = k*math.pi/12; d.line((256+138*math.cos(a), 256+138*math.sin(a), 256+206*math.cos(a+.13), 256+206*math.sin(a+.13)), fill=g, width=3)
    save(im, 'tea_top')
    im = new(1024, 1024, 'black'); d = ImageDraw.Draw(im); T(d, (512, 420), '赢', font('brush', 380), 'white'); T(d, (512, 680), '年 终 答 谢', font('serif', 80, 700), 'white'); save(im, 'thermos_logo')
    # 雪茄盒内盖画 & 茄标
    im = new(1400, 960, '#c9a45c'); d = ImageDraw.Draw(im); d.rectangle((30, 30, 1370, 930), fill='#6d1f17'); d.rectangle((46, 46, 1354, 914), outline='#d9b66d', width=6)
    d.ellipse((400, 150, 1000, 690), fill='#d9b66d'); d.ellipse((418, 168, 982, 672), fill='#234a4a'); mountains(d, 1400, 560, 90, ('#4f7d6d', '#3c6656', '#2a4a3c'), 5)
    d.rectangle((0, 640, 1400, 960), fill='#6d1f17'); d.rectangle((0, 0, 28, 960), fill='#c9a45c'); d.rectangle((1372, 0, 1400, 960), fill='#c9a45c'); d.rectangle((0, 932, 1400, 960), fill='#c9a45c'); d.rectangle((46, 640, 1354, 914), outline='#6d1f17', width=2)
    for k in range(-9, 10): a = -math.pi/2+k*.16; d.line((700+110*math.cos(a), 430+110*math.sin(a), 700+240*math.cos(a), 430+240*math.sin(a)), fill='#e8c877', width=9)
    d.ellipse((610, 340, 790, 520), fill='#e8c877'); d.ellipse((400, 150, 1000, 690), outline='#d9b66d', width=16)
    T(d, (700, 765), 'LA TORVENTA', font('play', 150, 800), '#ecd595'); T(d, (700, 868), 'H E C H O   A   M A N O', font('play', 46, 500), '#d9b66d')
    for x in (190, 1210): T(d, (x, 420), '★', font('sans', 170), '#d9b66d'); T(d, (x, 560), 'N° 7', font('play', 70, 700), '#d9b66d')
    save(wear(im, 2), 'cigar_label')
    im = new(512, 128, '#8f1f17'); d = ImageDraw.Draw(im); d.rectangle((0, 8, 512, 18), fill='#d8b765'); d.rectangle((0, 110, 512, 120), fill='#d8b765')
    for x in (128, 384): d.ellipse((x-62, 6, x+62, 122), fill='#d8b765'); d.ellipse((x-52, 14, x+52, 114), fill='#1c1814'); T(d, (x, 62), 'LT', font('play', 66, 800), '#e6cb84')
    save(im, 'cigar_band')
    # 名片：黑金 / 白
    im = new(1080, 648, '#1f1d1c'); d = ImageDraw.Draw(im); g2 = '#c3a162'; d.rectangle((34, 34, 1046, 614), outline=g2, width=3); T(d, (540, 250), '金螭子', font('wei', 190), g2); T(d, (540, 400), '控 股 集 团', font('serif', 54, 600), g2); d.line((390, 460, 690, 460), fill=g2, width=2); T(d, (540, 510), 'JINCHIZI HOLDINGS', font('play', 40, 500), g2); save(im, 'card_a')
    im = new(1080, 648, '#e9e3d4'); d = ImageDraw.Draw(im); d.rectangle((0, 0, 250, 648), fill='#1f1d1c'); T(d, (125, 200), '螭', font('brush', 190), g2); T(d, (640, 200), '董 事 长', font('serif', 118, 800), '#26221e'); T(d, (640, 330), '金螭子控股集团', font('serif', 54, 600), '#4a4036'); d.line((330, 400, 960, 400), fill=g2, width=4)
    for i, t in enumerate(('主营：贸易 / 地产 / 茶业 / 会所', '螭子大厦  顶层')): T(d, (640, 460+i*62), t, font('sans', 38, 400), '#5b5046')
    save(im, 'card_b')
    # 合同
    def page(n, title=None, sign=False):
        im = new(1240, 1754, '#e8e3d6'); d = ImageDraw.Draw(im); r = random.Random(n); f = font('serif', 27, 450); y = 170; ch = '甲方乙方应于本协议签署后若干日内按约定比例支付转让价款并办理交割手续任何一方逾期履行的须承担违约责任标的股权不存在质押冻结或其他权利负担双方确认已充分阅读并理解全部条款附件与正文具有同等效力'
        T(d, (1100, 90), f'第 {n} 页', font('serif', 22), '#6b655a')
        if title: T(d, (620, 230), title, font('serif', 76, 900), '#211e1a'); T(d, (930, 330), '编号：JCZ-〇七', font('serif', 26), '#3a352e'); y = 420
        k = 1
        while y < (1120 if sign else 1600):
            T(d, (150, y), f'第{"一二三四五六七八九十"[(k+n*3)%10]}条', font('serif', 29, 800), '#25221d', 'lm'); y += 50; k += 1
            for _ in range(r.randint(2, 5)):
                m = r.randint(18, 34); T(d, (150, y), ''.join(r.choice(ch) for _ in range(m)), f, '#3b372f', 'lm'); y += 45
            y += 18
        if sign:
            T(d, (170, 1260), '甲方（盖章）：', font('serif', 34, 700), '#25221d', 'lm'); T(d, (690, 1260), '乙方（签字）：', font('serif', 34, 700), '#25221d', 'lm'); T(d, (900, 1370), '同意', font('hand', 150), '#27314f'); d.line((690, 1420, 1080, 1420), fill='#3b372f', width=2)
            o = Image.new('RGBA', im.size, (0, 0, 0, 0)); q = ImageDraw.Draw(o); cx, cy, R_ = 370, 1380, 165; q.ellipse((cx-R_, cy-R_, cx+R_, cy+R_), outline='#b5291f', width=11); T(q, (cx, cy), '★', font('sans', 120), '#b5291f')
            for i, c in enumerate('金螭子控股集团有限公司'):
                a = math.radians(-205+i*230/10); l = Image.new('RGBA', (90, 90), (0, 0, 0, 0)); T(ImageDraw.Draw(l), (45, 45), c, font('serif', 42, 700), '#b5291f'); l = l.rotate(-math.degrees(a)-90, resample=Image.BICUBIC); o.alpha_composite(l, (int(cx+130*math.cos(a)-45), int(cy+130*math.sin(a)-45)))
            T(q, (cx, cy+92), '合同样章', font('serif', 34, 700), '#b5291f'); na = noise(1240, 1754, 40, 4); al = np.asarray(o).copy(); al[..., 3] = (al[..., 3]*np.clip(na*3-.6, .35, 1)).astype('u1'); im.paste(Image.fromarray(al), (0, 0), Image.fromarray(al[..., 3]))
        return im
    save(page(1, '股权转让协议书'), 'contract_1'); save(page(8, None, True), 'contract_2'); save(page(5), 'contract_3')
    im = new(1024, 1400, 'black'); d = ImageDraw.Draw(im); T(d, (512, 420), '合 同', font('serif', 170, 900), 'white'); T(d, (512, 580), 'CONTRACT', font('play', 70, 700), 'white'); d.rectangle((260, 330-20, 764, 330-14), fill='white'); d.rectangle((260, 650, 764, 656), fill='white'); save(im, 'folder_foil')
    im = new(512, 512, '#e4d8ba'); d = ImageDraw.Draw(im); d.rectangle((14, 14, 498, 498), outline='#9a7431', width=8); T(d, (256, 205), '檀韵', font('brush', 210), '#3b2212'); T(d, (256, 375), '车载香座', font('serif', 62, 700), '#6b4420'); T(d, (256, 445), 'SANDAL NO.9', font('play', 40, 600), '#8a6a35'); save(im, 'perfume')
    im = new(512, 512, 'white'); d = ImageDraw.Draw(im); T(d, (256, 200), 'KOVO', font('anton', 170), '#22304f'); T(d, (256, 360), '3', font('anton', 130), '#a3231c'); save(im, 'golf')
    # 白酒：外箱 / 礼盒 / 瓶标
    kr, rd, gd = '#b08a5a', '#8e1d17', '#cfa95a'
    def carton(w, h, kind):
        im = new(1024, int(1024*h/w), rd); d = ImageDraw.Draw(im); Hh = im.height; d.rectangle((0, 0, 1024, Hh*.07), fill=kr); d.rectangle((0, Hh*.93, 1024, Hh), fill=kr); d.rectangle((20, Hh*.1, 1004, Hh*.9), outline=gd, width=7)
        if kind == 'main': T(d, (512, Hh*.40), '玄谷老窖', font('brush', 235), gd); T(d, (512, Hh*.64), '浓香型白酒  52%vol', font('serif', 58, 700), gd); T(d, (512, Hh*.78), '500ml×6瓶', font('serif', 62, 800), gd)
        else: T(d, (512, Hh*.33), '玄谷', font('brush', 300), gd); [T(d, (512, Hh*(.62+i*.1)), t, font('serif', 56, 600), gd) for i, t in enumerate(('小心轻放', '向上↑  防潮'))]
        return wear(im, 4)
    m_, s_ = carton(38, 30, 'main'), carton(27, 30, 'side'); save(grid6([s_, s_, m_, m_, new(64, 64, kr), new(64, 64, kr)]), 'baijiu_case')
    b = new(700, 700, '#7e1712'); d = ImageDraw.Draw(b); d.rectangle((20, 20, 680, 680), outline=gd, width=10); d.ellipse((130, 130, 570, 570), outline=gd, width=8); T(d, (350, 345), '谷', font('brush', 330), gd)
    c = new(700, 700, '#7e1712'); d = ImageDraw.Draw(c); [d.rectangle((x, 0, x+5, 700), fill=gd) for x in (30, 665)]; V(d, 350, 60, '玄谷', font('brush', 270), gd, .95)
    save(grid6([c, c, c, c, b, new(64, 64, '#7e1712')]), 'baijiu_box')
    im = new(1400, 700, '#e9e2d0'); d = ImageDraw.Draw(im); d.rounded_rectangle((420, 30, 980, 670), 40, fill=rd, outline=gd, width=14); V(d, 760, 70, '玄谷老窖', font('brush', 150), gd, .95); V(d, 560, 110, '陈酿十五年', font('serif', 58, 700), gd, 1.2); s = seal(110, ['老', '窖'], gd); im.paste(s, (505, 520), s)
    for i, t in enumerate(('原料：水、高粱、小麦', '酒精度：52%vol', '净含量：500ml', '过量饮酒有害健康')): T(d, (200, 220+i*62), t, font('sans', 30, 500), '#6a1b14')
    T(d, (1200, 330), '浓香', font('brush', 170), rd); save(im, 'baijiu_label')
    im = new(1024, 512, 'black'); d = ImageDraw.Draw(im); T(d, (512, 230), 'KOVO', font('anton', 300), 'white'); T(d, (512, 440), 'T O U R   S T A F F', font('bebas', 80), 'white'); save(im, 'golfbag')

# ================================================================ B 网红/富二代
def sport():
    r = random.Random(3)
    # 奶茶杯身（绕周两次）、封口膜
    W, H = 1600, 860; im = new(W, H, 'black'); d = ImageDraw.Draw(im)
    for k in (0, 1):
        x = 400+k*800; d.ellipse((x-190, 130, x+190, 510), fill='white'); d.polygon([(x-165, 220), (x-150, 70), (x-50, 150)], fill='white'); d.polygon([(x+165, 220), (x+150, 70), (x+50, 150)], fill='white')
        for s in (-1, 1): d.ellipse((x+s*75-26, 270, x+s*75+26, 330), fill='black'); d.arc((x+s*30-30, 350, x+s*30+30, 410), 0, 180, fill='black', width=10)
        T(d, (x, 600), '嗷呜奶茶', font('cute', 128), 'white'); T(d, (x, 710), 'AO WU MILK TEA', font('bebas', 58), 'white')
    save(im, 'milktea')
    im = new(700, 700, '#d8a7ae'); d = ImageDraw.Draw(im)
    for i in range(-8, 9):
        for j in range(-8, 9):
            x, y = 350+i*92+(j % 2)*46, 350+j*80; T(d, (x, y), '嗷呜', font('cute', 34), '#f0dcd8')
    d.ellipse((170, 170, 530, 530), fill='#b8525f'); T(d, (350, 320), '七分糖', font('cute', 92), '#f3e6dc'); T(d, (350, 420), '少冰 + 珍珠', font('cute', 46), '#f3e6dc'); save(im, 'milktea_film')
    # 薯条盒 前/后
    im = new(900, 900, '#b8231c'); d = ImageDraw.Draw(im); [d.rectangle((x, 0, x+34, 900), fill='#c9382c') for x in range(20, 900, 110)]; d.ellipse((180, 230, 720, 770), fill='#e3b23c'); T(d, (450, 455), '大嘴', font('cute', 210), '#8f1a14'); T(d, (450, 610), '炸 物 铺', font('cute', 82), '#8f1a14'); save(wear(im, 2), 'fries')
    # 汉堡纸：满版印花
    im = new(1200, 1200, '#dcd3bd'); d = ImageDraw.Draw(im)
    for i in range(-1, 8):
        for j in range(-1, 11): x, y = i*200+(j % 2)*100, j*130; T(d, (x, y), '大嘴', font('cute', 58), '#b8362a'); T(d, (x+100, y), '★', font('sans', 26), '#d29a34')
    save(im, 'burger')
    # 能量饮料（绕周）
    W, H = 1500, 960; im = new(W, H, '#15181c'); d = ImageDraw.Draw(im); L_ = Image.new('L', (W, H), 0); ld = ImageDraw.Draw(L_)
    for k in (0, 1):
        x = 375+k*750; b = [(x-20, 60), (x+120, 60), (x+45, 300), (x+150, 300), (x-90, 720), (x-15, 400), (x-125, 400)]; d.polygon(b, fill='#a7c81e'); d.line(b+[b[0]], fill='#e4f08a', width=8)
        T(d, (x, 770), '雷狰', font('brush', 190), '#dfe3e0'); T(d, (x, 890), 'ENERGY  能量饮料', font('bebas' if 0 else 'sans', 44, 800), '#a7c81e')
        x2 = (x+375) % W
        for i, t in enumerate(('配料：水、白砂糖、牛磺酸', '咖啡因、维生素B6', '净含量 330毫升', '不建议孕妇儿童饮用')): T(d, (x2, 250+i*48), t, font('sans', 26, 500), '#a9aeac')
        d.rectangle((x2-95, 480, x2+95, 600), fill='#dcdcd6'); barcode(d, x2-80, 495, 160, 80, 5+k); 
    for i in range(40): x, y = r.randrange(W), r.randrange(H); d.line((x, y, x+r.randint(20, 90), y-r.randint(40, 160)), fill='#30363b', width=3)
    save(im, 'can')
    # 停车票据（虚构停车场）
    def tick(title, col, rows, w=560, h=1200, c2='#2a2724'):
        im = new(w, h, col); d = ImageDraw.Draw(im); T(d, (w/2, 90), title[0], font('sans', 58, 900), c2); T(d, (w/2, 160), title[1], font('sans', 30, 600), c2); y = 220; d.line((30, y, w-30, y), fill=c2, width=4); y += 50
        for a, b in rows: T(d, (40, y), a, font('sans', 31, 500), c2, 'lm'); T(d, (w-40, y), b, font('mono' if b.isascii() else 'sans', 38), c2, 'rm'); y += 58
        d.line((30, y, w-30, y), fill=c2, width=3); return im, d, y
    im, d, y = tick(('停车缴费单', '星渊里地下停车场'), '#e4dfd2', [('入场', '21:07'), ('出场', '--:--'), ('时长', '71h 42m'), ('费率', '15.00'), ('车牌', '无法识别'), ('应缴', '1080.00')]); T(d, (280, y+70), '未 缴', font('sans', 100, 900), '#2a2724'); qrish(d, 170, y+150, 220, 9); T(d, (280, y+420), '请于离场前缴费', font('sans', 28), '#2a2724'); save(im, 'ticket_a')
    im, d, y = tick(('违停告知单', '星渊里物业车管处'), '#d9b84a', [('位置', 'B2 消防通道'), ('时间', '02:35'), ('车型', '跑车'), ('次数', '第 9 次')]); T(d, (280, y+70), '□ 占用消防通道', font('sans', 38, 700), '#2a2724'); T(d, (280, y+130), '□ 一车占两位', font('sans', 38, 700), '#2a2724'); T(d, (92, y+66), '√', font('sans', 60, 900), '#a3221c'); T(d, (110, y+126), '√', font('sans', 60, 900), '#a3221c'); T(d, (280, y+260), '请立即挪车！', font('sans', 68, 900), '#a3221c'); barcode(d, 90, y+350, 380, 110, 4); save(im, 'ticket_b')
    # 购物袋（3x2 网格：正反面大 logo）
    b = new(780, 990, '#1b1a1c'); d = ImageDraw.Draw(b); T(d, (390, 430), 'VAEL', font('play', 210, 700), '#c9a86a'); T(d, (390, 580), 'M A I S O N', font('play', 50, 500), '#c9a86a'); d.rectangle((24, 24, 756, 966), outline='#c9a86a', width=3); save(b, 'bag')
    # 滑板底图
    W, H = 2048, 520; im = new(W, H, '#d2653a'); d = ImageDraw.Draw(im)
    for i in range(16): d.polygon([(i*150-200, 0), (i*150-125, 0), (i*150+175, 520), (i*150+100, 520)], fill='#e3a23f' if i % 2 else '#2d6f73')
    d.ellipse((740, -60, 1320, 580), fill='#ece2c8'); d.ellipse((770, -30, 1290, 550), fill='#24262c')
    for s in (-1, 1): d.polygon([(1030+s*200, 150), (1030+s*60, 210), (1030+s*70, 270), (1030+s*190, 240)], fill='#e3a23f'); d.ellipse((1030+s*120-14, 195, 1030+s*120+14, 250), fill='#24262c')
    d.polygon([(860, 330), (1200, 330), (1150, 450), (910, 450)], fill='#ece2c8'); [d.line((910+i*48, 330, 910+i*48, 450), fill='#24262c', width=8) for i in range(6)]; d.line((880, 390, 1180, 390), fill='#24262c', width=8)
    im = im.convert('RGB'); rotT(im, (400, 260), 'GRUNK', font('anton', 260), '#ece2c8', 0); rotT(im, (1670, 260), '不服', font('brush', 330), '#ece2c8', 0); save(wear(im, 6), 'deck')
    # 鞋盒 3x2
    o_ = '#c8552b'; k_ = '#26262a'
    def fc(w, h, big): im = new(1000, int(1000*h/w), o_); d = ImageDraw.Draw(im); T(d, (500, im.height*.52), 'FLÖK', font('anton', im.height*.62 if big else im.height*.5), '#efe4d2'); return wear(im, 3)
    e = new(1000, 560, o_); d = ImageDraw.Draw(e); d.rectangle((520, 60, 960, 500), fill='#e9e4d8'); T(d, (740, 130), '疾风 07', font('sans', 66, 800), k_); T(d, (740, 215), '尺码 42.5', font('sans', 52, 600), k_); barcode(d, 570, 270, 340, 130, 8); T(d, (740, 450), 'BLK / ORG', font('mono', 44), k_); T(d, (260, 280), 'FLÖK', font('anton', 200), '#efe4d2')
    top = new(1000, 640, k_); d = ImageDraw.Draw(top); T(d, (500, 320), 'FLÖK', font('anton', 380), o_); save(grid6([e, fc(21, 11, 0), fc(33, 11, 1), fc(33, 11, 1), top, new(64, 64, '#9b8a6d')]), 'shoebox'); save(grid6([fc(21, 5, 0), fc(21, 5, 0), new(9, 9, k_), new(9, 9, k_), top, new(64, 64, '#9b8a6d')]), 'shoelid')
    im = new(512, 256, 'black'); d = ImageDraw.Draw(im); T(d, (256, 100), 'NOVAE', font('bebas', 150), 'white'); T(d, (256, 200), 'STUDIO', font('bebas', 60), 'white'); save(im, 'phones')
    im = new(640, 480, 'black'); d = ImageDraw.Draw(im); T(d, (320, 200), 'RYDD', font('anton', 260), 'white'); T(d, (320, 390), 'ATHLETICS', font('bebas', 90), 'white'); save(im, 'backpack')
    im = new(700, 300, '#3f7f6b'); d = ImageDraw.Draw(im); [T(d, (x, y), '冰弹', font('cute', 70), '#dfe8d8') for x, y in ((120, 80), (420, 80), (270, 220), (580, 220))]; save(im, 'gum')
    im = new(256, 256, 'black'); d = ImageDraw.Draw(im); T(d, (128, 128), 'V', font('play', 200, 800), 'white'); save(im, 'lip')

# ================================================================ C 户外/带娃/养狗家庭
def bear(d, x, y, s, c, k='#2c2320', m='#ead9ba'):
    for q in (-1, 1): d.ellipse((x+q*.62*s-.32*s, y-.95*s, x+q*.62*s+.32*s, y-.31*s), fill=c); d.ellipse((x+q*.62*s-.17*s, y-.80*s, x+q*.62*s+.17*s, y-.46*s), fill=m)
    d.ellipse((x-.9*s, y-.8*s, x+.9*s, y+.8*s), fill=c); d.ellipse((x-.42*s, y-.02*s, x+.42*s, y+.58*s), fill=m); d.ellipse((x-.14*s, y+.04*s, x+.14*s, y+.22*s), fill=k)
    for q in (-1, 1): d.ellipse((x+q*.36*s-.09*s, y-.24*s, x+q*.36*s+.09*s, y-.04*s), fill=k)
    d.arc((x-.18*s, y+.16*s, x+.18*s, y+.44*s), 10, 170, fill=k, width=max(2, int(.05*s)))
def suv():
    r = random.Random(8); cw = 700
    def face(w, h, k):
        im = new(1000, int(1000*h/w), '#d79a2b'); d = ImageDraw.Draw(im); H = im.height; d.polygon([(0, H*.72), (1000, H*.60), (1000, H), (0, H)], fill='#2f6d8a')
        if k == 'main':
            bear(d, 250, H*.46, H*.27, '#8a5426'); T(d, (680, H*.27), '小熊饼仔', font('cute', 130), '#6a2418'); T(d, (680, H*.45), '牛奶味夹心饼干', font('cute', 58), '#6a2418')
            for x, y in ((560, H*.70), (720, H*.78), (870, H*.68)): d.ellipse((x-78, y-78, x+78, y+78), fill='#b9793a'); d.ellipse((x-64, y-64, x+64, y+64), outline='#8f5826', width=6); T(d, (x, y), '熊', font('cute', 70), '#8f5826')
            T(d, (120, H*.90), '净含量 180克', font('sans', 40, 700), '#efe6d2', 'lm')
        else: T(d, (500, H*.35), '小熊饼仔', font('cute', min(170, H*.5)), '#6a2418'); 
        return wear(im, 5)
    bk = new(1000, 640, '#d79a2b'); d = ImageDraw.Draw(bk); d.rectangle((60, 60, 940, 580), fill='#e6dcc3')
    for i in range(6): T(d, (90, 130+i*66), ('营养成分表' if i == 0 else ('能量', '蛋白质', '脂肪', '碳水化合物', '钠')[i-1]), font('sans', 40, 700 if i == 0 else 450), '#4a3526', 'lm'); d.line((90, 163+i*66, 560, 163+i*66), fill='#8a7458', width=2)
    barcode(d, 620, 380, 270, 130, 3); save(grid6([face(14, 5, 0), face(14, 5, 0), face(22, 5, 0), face(22, 5, 0), face(22, 14, 'main'), bk]), 'cookie')
    im = new(512, 512, '#b37a3e'); d = ImageDraw.Draw(im); d.ellipse((20, 20, 492, 492), outline='#8a5626', width=16); T(d, (256, 262), '熊', font('cute', 230), '#855121'); [d.ellipse((256+205*math.cos(a)-9, 256+205*math.sin(a)-9, 256+205*math.cos(a)+9, 256+205*math.sin(a)+9), fill='#7a4a20') for a in np.linspace(0, 6.28, 25)[:-1]]; save(im, 'cookie_top')
    im = Image.new('RGBA', (1400, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in (0, 1): x = 350+k*700; bear(d, x, 280, 170, '#c98a3c'); T(d, (x, 500), '小肚肚', font('cute', 100), '#2f6d8a'); [T(d, (x+dx, dy), '★', font('sans', 60), '#d9a63a') for dx, dy in ((-260, 150), (250, 200), (-240, 420))]
    im.save(os.path.join(OUT, 'bottle.png'))
    im = new(900, 300, '#e6dfcd'); d = ImageDraw.Draw(im); d.rectangle((0, 0, 900, 40), fill='#2a2724'); d.rectangle((0, 260, 900, 300), fill='#2a2724'); [T(d, (x, 150), '小画家', font('cute', 100), '#2a2724') for x in (220, 680)]; save(im, 'crayon')
    # 折叠地图：等高线 + 步道
    W, H = 2048, 1400; n = noise(W, H, 460, 12, 5); n = (n-n.min())/np.ptp(n); a = np.zeros((H, W, 3), 'f'); lo, hi = np.array([188, 200, 158.]), np.array([226, 214, 182.]); a[:] = lo+(hi-lo)*np.clip(n*1.5-.2, 0, 1)[..., None]; fr = noise(W, H, 200, 5, 4); a[fr > .56] = a[fr > .56]*np.array([.86, .93, .80]); a[n < .22] = (142, 176, 188)
    q = n*26; e = np.abs(q-np.round(q)); g = np.hypot(*np.gradient(q)); ln_ = e/np.maximum(g, 1e-4); mj = np.round(q) % 5 == 0; a = np.where(((ln_ < .75) | ((ln_ < 1.7) & mj))[..., None] & (n > .22)[..., None], a*np.array([.72, .60, .46]), a); im = Image.fromarray(a.astype('u1')); d = ImageDraw.Draw(im)
    def trail(c, sd, w): rr = random.Random(sd); p = [(rr.randint(0, 200), rr.randint(200, 1200))]; [p.append((p[-1][0]+rr.randint(90, 190), min(1330, max(70, p[-1][1]+rr.randint(-170, 170))))) for _ in range(14)]; d.line(p, fill=c, width=w, joint='curve'); return p
    p = trail('#b23a26', 4, 9); trail('#7a4a8a', 9, 7); trail('#e9e2cc', 2, 14); f = font('sans', 38, 700)
    for (x, y), t in zip(p[2::3], ('松针营地', '黑熊垭口', '望星台', '野鹿溪')): d.ellipse((x-15, y-15, x+15, y+15), fill='#b23a26', outline='#efe8d6', width=4); d.text((x+22, y-24), t, font=f, fill='#2e2a24', stroke_width=5, stroke_fill='#e4ddc6')
    for k in range(1, 8): d.line((k*W/8, 0, k*W/8, H), fill='#b9b79c', width=2)
    x, y = p[5]; d.ellipse((x-70, y-60, x+75, y+65), outline='#27314f', width=8); d.text((x+90, y+30), '在这扎营！', font=font('hand', 96), fill='#27314f')
    d.rectangle((40, 40, 700, 250), fill='#e9e2cc', outline='#3a5a44', width=8); d.text((70, 60), '鹿鸣山', font=font('sans', 86, 900), fill='#3a5a44'); d.text((74, 176), '徒步与露营导览  1:25000', font=font('sans', 40, 600), fill='#3a5a44'); save(im, 'map')
    im = new(1024, 1400, '#3a5a44'); d = ImageDraw.Draw(im); mountains(d, 1024, 900, 420, ('#5b7a5c', '#47664d', '#2c4435'), 4); T(d, (512, 330), '鹿鸣山', font('sans', 210, 900), '#e6dcc0'); T(d, (512, 500), '徒步与露营导览', font('sans', 78, 600), '#e6dcc0'); save(im, 'map_cover')
    im = Image.new('RGBA', (512, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.ellipse((10, 10, 502, 502), fill='#d8c79a'); bear(d, 256, 250, 150, '#8a5a34'); T(d, (256, 445), '好好吃饭', font('cute', 62), '#6a2f1c'); im.save(os.path.join(OUT, 'sticker.png'))
    im = new(1024, 300, 'black'); d = ImageDraw.Draw(im); T(d, (512, 130), '山野小队', font('sans', 170, 900), 'white'); T(d, (512, 250), 'OUTDOOR  FOLDING  CHAIR', font('bebas', 60), 'white'); save(im, 'chairbag')
    im = new(256, 160, 'black'); d = ImageDraw.Draw(im); T(d, (128, 80), '旺财', font('cute', 96), 'white'); save(im, 'dogtag')

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); random.seed(1); which = sys.argv[3:] or ['sedan', 'sport', 'suv']
    for w in which:
        if w in globals(): globals()[w]()
