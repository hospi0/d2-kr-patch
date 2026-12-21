# -*- coding: utf-8 -*-
r"""SFD 동영상 꺼내기(2026-12-21, 블랙매트릭스 드캐 tools/sfd_dump.py 를 옮김) — 원본(D: 읽기만) 4장 *.SFD·*.M1V → work/movie/
  같은 이름·같은 md5 는 하나만. 소리 → work/audio/mov_<이름>.wav(16kHz 모노, 받아쓰기용)"""
import hashlib, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
from gdi import Disc
FF = r'C:\claude\utils\ffmpeg-9.0.1-essentials_build\bin\ffmpeg.exe'
sys.stdout.reconfigure(encoding='utf-8')
wd = os.path.join(ROOT, 'work', 'movie'); ad = os.path.join(ROOT, 'work', 'audio'); os.makedirs(wd, exist_ok=True)
seen = {}
for n in (1, 2, 3, 4):
    d = Disc(n)
    for p, l, s in d.files():
        nm = p.lstrip('/')
        if not nm.endswith(('.SFD', '.M1V')): continue
        b = d.read(l, s); h = hashlib.md5(b).hexdigest()
        if seen.get(nm) == h: print('disc%d %s 같음' % (n, nm)); continue
        if nm in seen: nm = nm[:-4] + '__d%d' % n + nm[-4:]
        seen[nm] = h
        open(os.path.join(wd, nm), 'wb').write(b)
        r = subprocess.run([FF, '-v', 'error', '-i', os.path.join(wd, nm)], capture_output=True, text=True)
        if nm.endswith('.SFD'):
            out = os.path.join(ad, 'mov_%s.wav' % nm[:-4])
            r = subprocess.run([FF, '-v', 'error', '-y', '-i', os.path.join(wd, nm), '-vn', '-ac', '1', '-ar', '16000', out], capture_output=True, text=True)
            print('disc%d %-14s %10d B wav %s' % (n, nm, s, 'OK' if r.returncode == 0 else '실패 ' + r.stderr[-200:]), flush=True)
        else: print('disc%d %-14s %10d B (영상만)' % (n, nm, s))
