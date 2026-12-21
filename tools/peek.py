# -*- coding: utf-8 -*-
"""디스크 n 의 파일 앞부분 hex 보기: python peek.py n 이름 [바이트수] [오프셋]"""
import sys; sys.path.insert(0, __file__.rsplit('\\',1)[0].rsplit('/',1)[0])
from gdi import Disc
d = Disc(int(sys.argv[1])); name = sys.argv[2]; nb = int(sys.argv[3]) if len(sys.argv)>3 else 256
off = int(sys.argv[4],0) if len(sys.argv)>4 else 0
f = {p.lstrip('/'):(l,s) for p,l,s in d.files()}[name]
b = d.read(f[0], min(f[1], off+nb))[off:]
for i in range(0, len(b), 16):
    h = b[i:i+16]; print('%08x  %-48s %s' % (off+i, h.hex(' '), ''.join(chr(c) if 32<=c<127 else '.' for c in h)))
