# -*- coding: utf-8 -*-
"""AFS 안 ADX 꺼내기 + 받아쓰기용 16kHz 모노 wav(ffmpeg adpcm_adx).
python extract_adx.py 디스크 [AFS이름=WORLDEV.AFS] → work/adx/d<n>_<AFS>/NNN.adx, work/audio/d<n>_<AFS>_NNN.wav"""
import os, sys, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdi import Disc
from afs import entries
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FF = r"C:\claude\utils\ffmpeg-9.0.1-essentials_build\bin\ffmpeg.exe"
n = int(sys.argv[1]); name = sys.argv[2] if len(sys.argv) > 2 else 'WORLDEV.AFS'
tag = 'd%d_%s' % (n, name.split('.')[0])
d = Disc(n); f, ents, _ = entries(d, name)
od = os.path.join(ROOT, 'work', 'adx', tag); wd = os.path.join(ROOT, 'work', 'audio'); os.makedirs(od, exist_ok=True); os.makedirs(wd, exist_ok=True)
for i, (o, s) in enumerate(ents):
    p = os.path.join(od, '%03d.adx' % i)
    if not os.path.exists(p):
        b = d.read(f[0] + o // 2048, o % 2048 + s)[o % 2048:]
        open(p, 'wb').write(b)
    w = os.path.join(wd, '%s_%03d.wav' % (tag, i))
    if not os.path.exists(w):
        subprocess.run([FF, '-v', 'error', '-y', '-i', p, '-ac', '1', '-ar', '16000', w], check=True)
print(tag, len(ents))
