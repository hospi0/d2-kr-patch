# -*- coding: utf-8 -*-
"""설명문·문구 그림 → OCR 용 흰 바탕 3배 그림 work/ocr/img_<키>.png  (키 = 파일명, PVM 은 묶음_번호)"""
import os, glob
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'work', 'gfx', 'png'); OD = os.path.join(ROOT, 'work', 'ocr'); os.makedirs(OD, exist_ok=True)
pats = ['P_COMT*.png', 'TITLELOAD.PVM_EXT/006.png', 'TITLELOAD.PVM_EXT/007.png', 'P_SUBST02.PVM_EXT/007.png', 'P_SUBST02.PVM_EXT/008.png',
        'P_SUBST02.PVM_EXT/010.png', 'Q_ITEMNAMEWA.PVM_EXT/001.png', 'Q_CONTINUETEXT1.PVM_EXT/000.png', 'Q_DISCCHANGE.PVM_EXT/00[2-5].png',
        'Q_I31PROBLEM.PVM_EXT/*.png', 'ZWARNING.png', 'P_SUBST02.PVM_EXT/001.png']
for pat in pats:
    for f in sorted(glob.glob(os.path.join(P, pat))):
        k = os.path.relpath(f, P).replace('.PVM_EXT' + os.sep, '_').replace('.png', '')
        im = Image.open(f).convert('RGBA')
        a = im.split()[3]; g = im.convert('L')
        # 글자 = 바탕과 밝기 차이 큰 곳 → 검은 글자/흰 바탕
        bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
        light = sum(g.getdata()) / (im.size[0] * im.size[1]) < 128 and 'COMT' not in k
        if light:   # 어두운 바탕에 밝은 글자 → 반전
            from PIL import ImageOps
            g = ImageOps.invert(g.point(lambda v: v))
            out = g
        else:
            bg.alpha_composite(im); out = bg.convert('L')
        out = out.resize((im.size[0] * 3, im.size[1] * 3), Image.LANCZOS)
        out.save(os.path.join(OD, 'img_%s.png' % k))
print(len(os.listdir(OD)))
