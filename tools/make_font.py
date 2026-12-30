# 界面字库：中文、字母取未来荧黑 Glow Sans SC Extended Medium，数字取 Anybody（宽 135、细 300），并成一个 .ttf。
# 两份字体都是 SIL OFL 1.1，授权文本在 game/fonts/。只收界面用得到的字：core/ui.js 的 WORDS 表，加上 session.js 里的工序名。
# 源字体：https://github.com/welai/glow-sans/releases（v0.93，GlowSansSC-Extended）、https://github.com/google/fonts/tree/main/ofl/anybody
# 用法 make_font.py <GlowSansSC-Extended-Medium.otf> <Anybody[wdth,wght].ttf> <game 目录>
import os, re, sys
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

cn, nu, g = sys.argv[1:4]
han = lambda s: set(re.findall(r'[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef]', s))
code = lambda p: re.sub(r'/\*.*?\*/', '', re.sub(r'(^|\s)//.*', '', open(f'{g}/{p}', encoding='utf8').read(), flags=re.M), flags=re.S)
want = han(''.join(re.findall(r"const WORDS = \{.*?\};", code('core/ui.js'), re.S)))
for p in ('core/session.js', 'core/ui.js', 'scenes/feed.js', 'scenes/detail.js', 'detail/garage.js'):
    if os.path.exists(f'{g}/{p}'): want |= han(''.join(re.findall(r"'[^'\n]*'", code(p))))
want |= set('SA+ ')

A = TTFont(cn); B = instantiateVariableFont(TTFont(nu), {'wdth': 135, 'wght': 300}); UP = 1000
order, cmap, glyphs, adv = ['.notdef'], {}, {'.notdef': TTGlyphPen(None).glyph()}, {'.notdef': (600, 0)}
def take(font, ch):
    n = font.getBestCmap().get(ord(ch))
    if n is None: raise SystemExit(f'源字体里没有「{ch}」')
    k = UP / font['head'].unitsPerEm; t = TTGlyphPen(None); q = Cu2QuPen(t, 0.6, reverse_direction='CFF ' in font)
    font.getGlyphSet()[n].draw(TransformPen(q, (k, 0, 0, k, 0, 0))); name = f'uni{ord(ch):04X}'
    order.append(name); cmap[ord(ch)] = name; glyphs[name] = t.glyph(); glyphs[name].recalcBounds(None) if glyphs[name].numberOfContours else None; adv[name] = (round(font['hmtx'][n][0] * k), getattr(glyphs[name], 'xMin', 0) or 0)
for ch in sorted(want): take(A, ch)
for ch in '0123456789': take(B, ch)
f = FontBuilder(UP, isTTF=True); f.setupGlyphOrder(order); f.setupCharacterMap(cmap); f.setupGlyf(glyphs); f.setupHorizontalMetrics(adv); f.setupHorizontalHeader(ascent=1160, descent=-288)
f.setupNameTable({'familyName': 'Wash UI', 'styleName': 'Regular', 'uniqueFontIdentifier': 'WashUI-1', 'fullName': 'Wash UI', 'psName': 'WashUI', 'version': 'Version 1.0',
                  'copyright': 'Glow Sans (c) 2020-2021 Celestial Phineas / Project Welai; Copyright 2020 The Anybody Project Authors',
                  'licenseDescription': 'This Font Software is licensed under the SIL Open Font License, Version 1.1.', 'licenseInfoURL': 'https://scripts.sil.org/OFL'})
f.setupOS2(sTypoAscender=880, sTypoDescender=-120, sTypoLineGap=0, usWinAscent=1160, usWinDescent=288, usWeightClass=500, fsSelection=0x40); f.setupPost()
p = f'{g}/fonts/WashUI.ttf'; f.save(p); print(len(cmap), '字', os.path.getsize(p), '字节', ''.join(sorted(want)))
