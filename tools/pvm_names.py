# -*- coding: utf-8 -*-
"""4장 모든 PVM 의 텍스처 이름 목록(PVMH 머리) → work/gfx/pvm_names.tsv (디스크 \t PVM \t 번호 \t 이름)"""
import os, sys, struct; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdi import Disc
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = open(os.path.join(ROOT, 'work', 'gfx', 'pvm_names.tsv'), 'w', encoding='utf-8'); seen = set()
for n in (1, 2, 3, 4):
    d = Disc(n)
    for p, l, s in d.files():
        if not p.endswith('.PVM'): continue
        h = d.read(l, min(s, 0x4000))
        if h[:4] != b'PVMH': continue
        hl, flags, cnt = struct.unpack_from('<IHH', h, 4)
        o = 12
        for i in range(cnt):
            idx = struct.unpack_from('<H', h, o)[0]; o += 2
            nm = h[o:o + 28].split(b'\0')[0].decode('ascii', 'replace') if flags & 8 else ''
            o += (28 if flags & 8 else 0) + (2 if flags & 4 else 0) + (2 if flags & 2 else 0) + (4 if flags & 1 else 0)
            key = (p, i, nm)
            if key in seen: continue
            seen.add(key); out.write('%d\t%s\t%d\t%s\n' % (n, p.lstrip('/'), i, nm))
out.close()
