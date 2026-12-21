# -*- coding: utf-8 -*-
"""파일별 SJIS 2바이트 연속 문자열(4자 이상) 개수와 예시."""
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdi import Disc
d = Disc(int(sys.argv[1]))
R = re.compile(rb'(?:[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc]){4,}')
for p, l, s in d.files():
    if p.endswith(('.STN','.AFS','.SFD','.M1V')): continue
    b = d.read(l, s); ms = []
    for m in R.finditer(b):
        try:
            t = m.group().decode('cp932')
        except: continue
        if sum('\u3040' <= c <= '\u30ff' for c in t) >= 2: ms.append(t)
    if ms: print(p, len(ms), ms[:4])
