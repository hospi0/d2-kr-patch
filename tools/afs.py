# -*- coding: utf-8 -*-
"""AFS 목록: python afs.py 디스크 AFS이름 → 번호·오프셋·크기·머리 16B (이름표 있으면 이름)"""
import sys, struct; sys.path.insert(0, __file__.rsplit('\\',1)[0].rsplit('/',1)[0])
from gdi import Disc
def entries(d, name):
    f = {p.lstrip('/'):(l,s) for p,l,s in d.files()}[name]
    h = d.read(f[0], 0x80000)
    n = struct.unpack('<I', h[4:8])[0]
    ents = [struct.unpack('<II', h[8+8*i:16+8*i]) for i in range(n)]
    nt = struct.unpack('<II', h[8+8*n:16+8*n])
    names = None
    if nt[0] and nt[1] == n*48:
        t = d.read(f[0] + nt[0]//2048, nt[0]%2048 + nt[1])[nt[0]%2048:]
        names = [t[48*i:48*i+32].split(b'\0')[0].decode('ascii','replace') for i in range(n)]
    return f, ents, names
if __name__ == '__main__':
    d = Disc(int(sys.argv[1])); f, ents, names = entries(d, sys.argv[2])
    for i,(o,s) in enumerate(ents):
        hd = d.read(f[0] + o//2048, 2048)[o%2048:o%2048+16] if s else b''
        print('%4d %10x %9d %-24s %s' % (i, o, s, names[i] if names else '', hd.hex(' ')))
