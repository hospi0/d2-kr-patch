# -*- coding: utf-8 -*-
"""디스크마다 AFS 안 ADX 길이(초) 합계·채널 — 읽기 전용."""
import sys, struct; sys.path.insert(0, __file__.rsplit('\\',1)[0].rsplit('/',1)[0])
from gdi import Disc
from afs import entries
tot = {}
for n in (1,2,3,4):
    d = Disc(n)
    for name in ('WORLDEV.AFS','COMMON.AFS'):
        f, ents, _ = entries(d, name)
        m = s = 0; secs = 0
        for o,sz in ents:
            h = d.read(f[0]+o//2048, 2048)[o%2048:o%2048+16]
            ch = h[7]; rate = struct.unpack('>I', h[8:12])[0]; ns = struct.unpack('>I', h[12:16])[0]
            secs += ns/rate
            if ch == 1: m += 1
            else: s += 1
        print('disc%d %-12s 항목 %3d (모노 %3d 스테레오 %3d) 합계 %6.1f분' % (n, name, len(ents), m, s, secs/60))
