# -*- coding: utf-8 -*-
"""그림 모아 보기: python contact.py 출력접두 패턴… → work/gfx/sheet/<접두>_NN.png (한 장 4×4, 칸 256, 이름표)"""
import sys, os, glob
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'work', 'gfx', 'png')
files = []
for pat in sys.argv[2:]: files += sorted(glob.glob(os.path.join(P, pat)))
OD = os.path.join(ROOT, 'work', 'gfx', 'sheet'); os.makedirs(OD, exist_ok=True)
C, N = 256, 4; fnt = ImageFont.truetype('arial.ttf', 12)
for k in range(0, len(files), N * N):
    sh = Image.new('RGB', (C * N, (C + 14) * N), (70, 70, 90)); dr = ImageDraw.Draw(sh)
    for j, f in enumerate(files[k:k + N * N]):
        im = Image.open(f).convert('RGBA'); im.thumbnail((C, C))
        bg = Image.new('RGBA', im.size, (40, 40, 60, 255)); bg.alpha_composite(im)
        x, y = j % N * C, j // N * (C + 14)
        sh.paste(bg.convert('RGB'), (x, y + 14)); dr.text((x + 2, y), os.path.relpath(f, P)[-40:] + ' %dx%d' % Image.open(f).size, fill=(255, 255, 0), font=fnt)
    sh.save(os.path.join(OD, '%s_%02d.png' % (sys.argv[1], k // (N * N))))
print(len(files), '장')
