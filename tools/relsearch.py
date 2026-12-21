# -*- coding: utf-8 -*-
"""상대 검색: 글자 반복 모양(같은 글자=같은 값, 다른 글자=다른 값)이 맞는 자리를 찾는다.
python relsearch.py 파일 문자열 [단위 1|2] [엔디언 le|be]"""
import sys, numpy as np
path, text = sys.argv[1], sys.argv[2]
unit = int(sys.argv[3]) if len(sys.argv) > 3 else 2
end = sys.argv[4] if len(sys.argv) > 4 else 'le'
b = open(path, 'rb').read()
res = []
for align in range(unit):
    a = np.frombuffer(b[align:len(b) - (len(b) - align) % unit], dtype={1: 'u1', 2: '<u2' if end == 'le' else '>u2'}[unit]).astype(np.int32)
    n = len(text); N = len(a) - n
    if N <= 0: continue
    first = {}
    eq = []; ne = []
    for i, c in enumerate(text):
        if c in first: eq.append((first[c], i))
        else:
            for c2, j in first.items(): ne.append((j, i))
            first[c] = i
    ok = np.ones(N, bool)
    for i, j in eq: ok &= a[i:i + N] == a[j:j + N]
    for i, j in ne[:400]:
        ok &= a[i:i + N] != a[j:j + N]
    for p in np.nonzero(ok)[0][:20]:
        off = align + p * unit
        res.append(off)
        vals = a[p:p + n]
        print(hex(off), ' '.join('%s=%x' % (c, v) for c, v in list(zip(text, vals))[:24]))
print('후보', len(res))
