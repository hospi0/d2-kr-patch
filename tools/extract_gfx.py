# -*- coding: utf-8 -*-
"""장면(NR/NWAI/STN/STM/CTS) 외 그림·데이터 파일을 4장에서 꺼낸다 → work/gfx/orig/<이름>
같은 이름이 디스크마다 다르면 <이름>__d<n> 로 따로. 목록 work/gfx/orig_index.tsv"""
import os, sys, re, hashlib; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdi import Disc
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OD = os.path.join(ROOT, 'work', 'gfx', 'orig'); os.makedirs(OD, exist_ok=True)
seen = {}; rows = []
for n in (1, 2, 3, 4):
    d = Disc(n)
    for p, l, s in d.files():
        nm = p.lstrip('/')
        if not nm.endswith(('.PVR', '.PVM', '.OSB')): continue
        if re.match(r'N(R\d|WAI|DEAD|DUMMY)', nm): continue
        b = d.read(l, s); h = hashlib.md5(b).hexdigest()
        if nm in seen:
            if h in seen[nm]: rows.append((n, nm, seen[nm][h], h)); continue
            out = '%s__d%d.%s' % (nm[:-4], n, nm[-3:])
        else:
            seen[nm] = {}; out = nm
        seen[nm][h] = out
        open(os.path.join(OD, out), 'wb').write(b); rows.append((n, nm, out, h))
with open(os.path.join(ROOT, 'work', 'gfx', 'orig_index.tsv'), 'w', encoding='utf-8') as f:
    for r in rows: f.write('%d\t%s\t%s\t%s\n' % r)
print(len(os.listdir(OD)), '개')
