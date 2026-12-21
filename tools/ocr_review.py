# -*- coding: utf-8 -*-
"""검수 그림: 왼쪽 원본(바탕 흰색), 오른쪽 현재 원문(data/gfx_src.tsv) — 그림마다 한 줄, 한 장 4개 → work/ocr/review/NN.png
python ocr_review.py [그림이름 접두]"""
import os, sys, glob, textwrap
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'work', 'gfx', 'png'); OD = os.path.join(ROOT, 'work', 'ocr', 'review'); os.makedirs(OD, exist_ok=True)
pre = sys.argv[1] if len(sys.argv) > 1 else 'P_COMT'
rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(ROOT, 'data', 'gfx_src.tsv'), encoding='utf-8')][1:]
by = {}
for r in rows: by.setdefault(r[2], []).append(r)
keys = [k for k in by if k.startswith(pre)]
F = ImageFont.truetype('C:/Windows/Fonts/msgothic.ttc', 17); S = ImageFont.truetype('arial.ttf', 13)
for s in range(0, len(keys), 4):
    sh = Image.new('RGB', (900, 4 * 262), 'white'); d = ImageDraw.Draw(sh)
    for j, k in enumerate(keys[s:s + 4]):
        f = os.path.join(P, k + '.png')
        im = Image.open(f).convert('RGBA'); bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im)
        y0 = j * 262; sh.paste(bg.convert('RGB'), (0, y0)); d.line((0, y0 + 259, 900, y0 + 259), fill=(200, 0, 0))
        d.text((262, y0 + 2), k, fill=(0, 0, 200), font=S); yy = y0 + 18
        for r in by[k]:
            for ln in textwrap.wrap(r[1], 36) or ['']:
                d.text((262, yy), ln, fill='black', font=F); yy += 19
    sh.save(os.path.join(OD, '%s_%02d.png' % (pre, s // 4)))
print(len(keys), '그림', (len(keys) + 3) // 4, '장')
