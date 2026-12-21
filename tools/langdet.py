# -*- coding: utf-8 -*-
r"""목소리 있는 파일마다 구간별 언어 감지(large-v3, 30초 창) → work/langdet.tsv (키 \t 창시작 \t 언어 \t 확률)
  C:\claude\utils\whisper-venv\Scripts\python.exe tools/langdet.py"""
import os, json, glob
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from faster_whisper import WhisperModel
m = WhisperModel('large-v3', device='cuda', compute_type='float16')
out = open(os.path.join(ROOT, 'work', 'langdet.tsv'), 'w', encoding='utf-8')
for p in sorted(glob.glob(os.path.join(ROOT, 'work', 'asr3', '*.v3.json'))):
    j = json.load(open(p, encoding='utf-8'))
    if j.get('skip') or not j['segs']: continue
    k = j['key']; a = np.load(os.path.join(ROOT, 'work', 'vocals', k + '.npy'))
    a = a / max(1e-4, np.abs(a).max()) * 0.9
    for s in range(0, max(1, len(a) - 16000), 30 * 16000):
        w = a[s:s + 30 * 16000]
        if np.sqrt((w ** 2).mean()) < 0.01: continue
        lang, prob, allp = m.detect_language(w)
        out.write('%s\t%d\t%s\t%.2f\n' % (k, s // 16000, lang, prob)); out.flush()
