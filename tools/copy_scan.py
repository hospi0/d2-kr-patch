r"""바꿀 그림 텍스처의 «같은 바이트 사본»이 디스크의 다른 파일 안에도 있는지 검색(읽기 전용)
표본 = 각 텍스처 PVRT 덩어리의 데이터 앞 64 B(머리 뒤 16~80) · ADX/SFD/M1V 는 건너뜀"""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdi import Disc
from gfx_build import jobs, pvrt_blocks, ORIG
samples = {}
for store, ti, _ in jobs():
    d = open(os.path.join(ORIG, store), 'rb').read(); a, b = pvrt_blocks(d)[ti]
    samples[(store, ti)] = d[a + 16:a + 80]
for n in (1, 2, 3, 4):
    dc = Disc(n); hits = {}
    for path, lba, size in dc.files():
        if path.upper().endswith(('.ADX', '.SFD', '.M1V')) or size == 0: continue
        if path.upper().endswith('.AFS') and size > 50_000_000: continue
        data = dc.read(lba, size)
        for k, s in samples.items():
            i = data.find(s)
            while i >= 0:
                hits.setdefault(k, set()).add(path); i = data.find(s, i + 1)
    extra = {k: v for k, v in hits.items() if any(os.path.basename(p).upper().split('.')[0] not in k[0].upper() for p in v)}
    print('디스크', n, '찾은 텍스처', len(hits), '· 다른 파일에도 있는 것', len(extra))
    for k, v in list(extra.items())[:20]: print('  ', k, sorted(v))
