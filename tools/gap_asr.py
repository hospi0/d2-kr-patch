# -*- coding: utf-8 -*-
r"""목소리는 있는데 자막이 없는 구간 찾기 + 그 구간만 다시 받아쓰기 (2026-12-21, 하스피 «쿳소 자막 없음»).
work/vocals/<키>.npy(16kHz) 의 0.1초 rms > TH 인 구간(0.3초 이상, 0.3초 틈은 이음) 에서 자막 쪽(pages_dN.tsv) 시각을 빼고
0.35초 이상 남은 곳을 large-v3 로 받아쓰기 → work/gap_asr.tsv (키·시작·끝·rms·받아쓰기)
  C:\claude\utils\whisper-venv\Scripts\python.exe tools/gap_asr.py"""
import os, sys, csv, glob, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 16000; TH = 0.02
def main():
    from faster_whisper import WhisperModel
    cues = {}
    for p in glob.glob(os.path.join(ROOT, 'work', 'build', 'sub', 'pages_d*.tsv')):
        for r in list(csv.reader(open(p, encoding='utf-8'), delimiter='\t'))[1:]:
            cues.setdefault(r[0].rsplit('_', 1)[0], []).append((float(r[1]), float(r[2])))
    silent = {l.split('\t')[0] for l in open(os.path.join(ROOT, 'work', 'voice_silent.tsv'), encoding='utf-8').read().splitlines() if l.strip()}
    keys = sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(ROOT, 'work', 'vocals', '*WORLDEV*.npy')))
    keys = [k for k in keys if k not in silent and k not in ('d4_WORLDEV_071',)]
    m = WhisperModel('large-v3', device='cuda', compute_type='float16')
    out = []
    for k in keys:
        a = np.load(os.path.join(ROOT, 'work', 'vocals', k + '.npy')).astype(np.float32)
        n = len(a) // 1600
        e = np.array([np.sqrt((a[i * 1600:(i + 1) * 1600] ** 2).mean()) for i in range(n)])
        on = e > TH
        segs = []; i = 0
        while i < n:
            if on[i]:
                j = i
                while j < n and (on[j] or (j + 3 < n and on[j + 1:j + 4].any())): j += 1
                if j - i >= 3: segs.append((i / 10, j / 10))
                i = j
            else: i += 1
        cv = cues.get(k, [])
        for s, t in segs:
            # 자막이 덮은 부분 빼기
            parts = [(s, t)]
            for c0, c1 in cv:
                parts = [q for p0, p1 in parts for q in ([(p0, min(p1, c0)), (max(p0, c1), p1)] if c0 < p1 and p0 < c1 else [(p0, p1)]) if q[1] - q[0] > 0.01]
            for p0, p1 in parts:
                if p1 - p0 < 0.35: continue
                x = a[int(max(0, p0 - 0.3) * SR):int((p1 + 0.3) * SR)]
                x = x / max(1e-4, abs(x).max()) * 0.9
                r, _ = m.transcribe(x, language='ja', beam_size=5, vad_filter=False, condition_on_previous_text=False)
                txt = ' / '.join(q.text.strip() for q in r)
                rms = float(np.sqrt((a[int(p0 * SR):int(p1 * SR)] ** 2).mean()))
                out.append((k, '%.2f' % p0, '%.2f' % p1, '%.3f' % rms, txt))
                print(*out[-1], sep='\t', flush=True)
    with open(os.path.join(ROOT, 'work', 'gap_asr.tsv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t'); w.writerow(['키', '시작', '끝', 'rms', '받아쓰기']); w.writerows(out)
if __name__ == '__main__': main()
