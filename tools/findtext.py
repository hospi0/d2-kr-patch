# -*- coding: utf-8 -*-
"""디스크 n 의 모든 파일(큰 STN/AFS/SFD 제외)에서 문자열 검색 — SJIS·UTF-16LE·EUC.  python findtext.py n 문자열..."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdi import Disc
d = Disc(int(sys.argv[1])); keys = sys.argv[2:]
pats = []
for k in keys:
    for enc in ('cp932','utf-16-le','euc_jp'):
        pats.append((k, enc, k.encode(enc)))
for p, l, s in d.files():
    if p.endswith(('.STN','.AFS','.SFD','.M1V')): continue
    b = d.read(l, s)
    for k, enc, pb in pats:
        i = b.find(pb)
        if i >= 0: print(p, enc, k, hex(i), b.count(pb))
