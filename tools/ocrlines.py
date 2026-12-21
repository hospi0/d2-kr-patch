# -*- coding: utf-8 -*-
"""work/ocr/img_*.txt(낱말·좌표) → 줄 묶기 → work/ocr/lines.tsv (키 \t 줄번호 \t y \t 글)"""
import os, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = []
for f in sorted(glob.glob(os.path.join(ROOT, 'work', 'ocr', 'img_*.txt'))):
    k = os.path.basename(f)[4:-4]; ws = []
    for l in open(f, encoding='utf-8-sig'):
        p = l.rstrip('\n').split('\t')
        if len(p) == 5: ws.append((p[0], float(p[1]), float(p[2]), float(p[3]), float(p[4])))
    if not ws: continue
    hs = sorted(w[4] for w in ws); mh = hs[len(hs) // 2]
    big = sorted([w for w in ws if w[4] >= mh * 0.6], key=lambda w: w[2] + w[4] / 2)
    small = [w for w in ws if w[4] < mh * 0.6]
    lines = []   # [cy, [words], top, bottom]
    for w in big:
        cy = w[2] + w[4] / 2
        if lines and abs(lines[-1][0] - cy) < max(12, w[4] * 0.5):
            L = lines[-1]; L[1].append(w); L[2] = min(L[2], w[2]); L[3] = max(L[3], w[2] + w[4])
        else: lines.append([cy, [w], w[2], w[2] + w[4]])
    for w in small:   # 구두점 = 세로로 겹치거나 바로 위 줄에 붙임
        cy = w[2] + w[4] / 2
        best = min(lines, key=lambda L: 0 if L[2] - 4 <= cy <= L[3] + mh * 0.4 else min(abs(cy - L[2]), abs(cy - L[3])) + 1000) if lines else None
        if best is None: lines.append([cy, [w], w[2], w[2] + w[4]])
        else: best[1].append(w)
    lines = [(L[0], L[1]) for L in lines]
    for i, (cy, l) in enumerate(lines):
        l.sort(key=lambda w: w[1]); t = ''
        for j, w in enumerate(l):
            if j and w[1] - (l[j-1][1] + l[j-1][3]) > 40: t += '　'
            t += w[0]
        rows.append((k, i, int(cy / 3), t))
with open(os.path.join(ROOT, 'work', 'ocr', 'lines.tsv'), 'w', encoding='utf-8') as o:
    for r in rows: o.write('%s\t%d\t%d\t%s\n' % r)
print(len(rows))
