# -*- coding: utf-8 -*-
r"""목소리만 분리(demucs htdemucs, GPU) → work/vocals/<키>.npy (16 kHz 모노 float32)
  (2026-12-21 D의 식탁 tools/sep.py 를 옮김 — 원음을 ffmpeg 로 44.1 kHz 스테레오 그대로 읽음)
  키 = d<n>_WORLDEV_NNN · d1_COMMON_NNN(4장 같음) · mov_<이름>
  C:\claude\utils\demucs-venv\Scripts\python.exe tools/sep.py (GPU) [키…]  (없으면 전부, 이미 한 것 건너뜀)"""
import os, sys, glob, subprocess
import numpy as np
import torch
from demucs.pretrained import get_model
from demucs.apply import apply_model
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'work', 'vocals')
FF = r'C:\claude\utils\ffmpeg-9.0.1-essentials_build\bin\ffmpeg.exe'


def src_path(k):
    if k.startswith('mov_'): return os.path.join(ROOT, 'work', 'movie', k[4:] + '.SFD')
    t, a, i = k.rsplit('_', 2)
    return os.path.join(ROOT, 'work', 'adx', '%s_%s' % (t, a), i + '.adx')


def all_keys():
    ks = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'work', 'adx', 'd?_WORLDEV', '*.adx'))):
        ks.append('%s_%s' % (os.path.basename(os.path.dirname(p)), os.path.basename(p)[:-4]))
    ks += ['d1_COMMON_%s' % os.path.basename(p)[:-4] for p in sorted(glob.glob(os.path.join(ROOT, 'work', 'adx', 'd1_COMMON', '*.adx')))]
    ks += ['mov_' + os.path.basename(p)[:-4] for p in sorted(glob.glob(os.path.join(ROOT, 'work', 'movie', '*.SFD')))]
    return ks


def load(k):
    r = subprocess.run([FF, '-v', 'quiet', '-i', src_path(k), '-vn', '-f', 's16le', '-ac', '2', '-ar', '44100', '-'], capture_output=True)
    x = np.frombuffer(r.stdout, '<i2').astype(np.float32).reshape(-1, 2).T / 32768
    return np.ascontiguousarray(x)


def main():
    os.makedirs(OUT, exist_ok=True)
    m = get_model('htdemucs'); m.eval(); dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    keys = sys.argv[1:] or all_keys()
    for k in keys:
        dst = os.path.join(OUT, k + '.npy')
        if os.path.exists(dst): continue
        a = load(k)
        if a.shape[1] < 4410: np.save(dst, np.zeros(1, np.float32)); continue
        with torch.no_grad():
            src = apply_model(m, torch.from_numpy(a)[None], device=dev, split=True, overlap=0.25)[0]
        v = src[m.sources.index('vocals')].mean(0).cpu().numpy()
        v16 = v[np.round(np.arange(0, len(v), 44100 / 16000)).astype(int).clip(0, len(v) - 1)]
        np.save(dst, v16.astype(np.float32))
        print('%s %.1fs vocals rms %.4f / 원래 %.4f' % (k, len(v) / 44100, np.sqrt((v ** 2).mean()), np.sqrt((a.mean(0) ** 2).mean())), flush=True)


if __name__ == '__main__':
    main()
