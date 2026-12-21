# -*- coding: utf-8 -*-
r"""음성 받아쓰기 초안(2026-12-21) — work/asr3/<키>.v3.json(낱말 시각) + <키>.kotoba.json → data/voice_src.tsv
  열: id · 시작 · 끝 · 일본어(채택) · v3 · kotoba · 표시
  - 채택 = v3 문장(시각이 있음). kotoba 와 닮음 < 0.6 이면 표시 «대조»(귀로 확인할 줄).
  - 헛것(유튜브 인사·자막 크레딧·같은 말 반복)·짧은 외침(비명·숨소리)은 버리고 work/voice_dropped.tsv 에 남김.
  - 목소리 없음(분리 뒤 rms<0.002) 파일은 work/voice_silent.tsv 로.
  python tools/voice_draft.py"""
import os, re, json, glob, difflib
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, 'work', 'asr3')

SONG = {'d1_COMMON_003', 'd4_WORLDEV_071'}   # 합창 곡·킴벌리 노래(하스피 12-21: 노래 자막 안 함)
HALLU = re.compile(r'ご視聴|チャンネル登録|お楽しみに|字幕|次回予告|早送り|BGM|お祈りします|^[-‐\s]*\d+[-‐\s]*$|おやすみなさい。?$|ありがとうございました。?$|^(はい|うん|ん)[。、!！?？]*$')
SHOUT = re.compile(r'^[ぁ-んァ-ヶー〜っッ!！?？…・、。\s]{0,6}$')   # 짧은 가나 소리(あっ·うわぁ·はぁ…)


def norm(t):
    return re.sub(r'[\s、。!！?？…・「」『』]', '', t)


def repeated(t):
    n = norm(t)
    if len(n) < 8: return False
    for L in range(1, 6):
        u = n[:L]
        if n.count(u) * L >= len(n) * 0.8: return True
    return False


def overlap_text(segs, s, e):
    return ''.join(x[2] for x in segs if min(e, x[1]) - max(s, x[0]) > 0.3 * min(e - s, x[1] - x[0]))


SCREAM = re.compile(r'(ー|ァ|ぁ|ア){3,}')
FOREIGN = re.compile(r'[А-яЁёıİ]|(?=.*[ぁ-んァ-ヶ一-龥])(?=.*[A-Za-z]?[a-z]{3,})')   # 키릴·터키 글자, 일본어 속 소문자 영어 낱말 = 헛것(DNA·UFO 같은 대문자 약어·순수 영어 줄은 둠)


def load_clip():
    # tools/clip_recheck.py 결과: 줄 시각으로 잘라 kotoba 로 다시 받아쓴 글과의 일치도 (파일, 시작) → (일치, 글)
    p = os.path.join(ROOT, 'work', 'clip_recheck.tsv'); d = {}
    if os.path.exists(p):
        src = {r.split('\t')[0]: r.split('\t') for r in open(os.path.join(ROOT, 'work', 'clip_src_index.tsv'), encoding='utf-8').read().splitlines()} if os.path.exists(os.path.join(ROOT, 'work', 'clip_src_index.tsv')) else {}
        for ln in open(p, encoding='utf-8').read().splitlines()[1:]:
            c = ln.split('\t')
            if c[0] in src: d[(src[c[0]][1], src[c[0]][2])] = (float(c[1]), c[3])
    return d


def main():
    rows, dropped, silent = [], [], []
    clip = load_clip()
    for p in sorted(glob.glob(os.path.join(A, '*.v3.json'))):
        k = os.path.basename(p)[:-8]
        j = json.load(open(p, encoding='utf-8'))
        if k in SONG: silent.append((k, -1)); continue   # 노래·합창(가사 자막 대상 아님 — 확인 필요)
        if j.get('skip'):
            silent.append((k, j.get('rms', 0))); continue
        kp = os.path.join(A, k + '.kotoba.json')
        ko = json.load(open(kp, encoding='utf-8'))['segs'] if os.path.exists(kp) else []
        n = 0
        for s in j['segs']:
            st, en, t, nsp, lp = s[0], s[1], s[2].strip(), s[3], s[4]
            why = ''; forced = False
            if not t: why = '빈 줄'
            elif HALLU.search(t): why = '헛것 문구'
            elif repeated(t): why = '반복'
            elif SHOUT.match(t): why = '짧은 외침'
            elif SCREAM.search(t) and len(re.sub(r'[ーァぁアッっ!！?？、。\s]', '', t)) <= 4: why = '비명'
            elif FOREIGN.search(t):
                t2 = re.sub(r'\s*[A-Za-zА-яЁёıİ][A-Za-zА-яЁёıİ\-\d]*', '', t).strip()
                if len(norm(t2)) >= 10: t, forced = t2, True    # 뒤에 붙은 외국 글자 헛것만 떼고 귀 확인
                else: why = '헛것(외국 글자)'
            elif nsp > 0.8 and lp < -1.0: why = '말소리 아님(%.2f/%.2f)' % (nsp, lp)
            kt = overlap_text(ko, st, en)
            if why:
                dropped.append((k, st, en, t, kt, why)); continue
            nt = norm(t); full = norm(''.join(x[2] for x in ko))
            sm = difflib.SequenceMatcher(None, nt, full, autojunk=False)
            cov = sum(b.size for b in sm.get_matching_blocks()) / max(1, len(nt))
            flag = '' if cov >= 0.7 else '대조(%.2f)' % cov
            if forced: flag = '대조(헛것 뗌)'
            cc = clip.get((k, '%.2f' % st))
            if flag and cc and cc[0] >= 0.8: flag = ''          # 잘라서 다시 받아쓰니 같음
            elif flag and cc: kt = cc[1]                        # 비교 글은 같은 시각 것으로
            rows.append(('%s_%02d' % (k, n), st, en, t, t, kt, flag)); n += 1
        # v3 가 놓친 구간: kotoba 구간 중 v3 와 겹치지 않고 목소리 세기가 있는 것 → «kotoba만»
        v = np.load(os.path.join(ROOT, 'work', 'vocals', k + '.npy'))
        kept = [(s[0], s[1]) for s in j['segs'] if s[2].strip()]
        for s in ko:
            st, en, t = s[0], s[1], s[2].strip()
            if not t or HALLU.search(t) or repeated(t) or SHOUT.match(t): continue
            if any(min(en, b) - max(st, a) > 0.2 for a, b in kept): continue
            seg = v[int(st * 16000):int(en * 16000)]
            if len(seg) == 0 or float(np.sqrt((seg ** 2).mean())) < 0.01: continue
            nt = norm(t)
            dup = any(sum(b.size for b in difflib.SequenceMatcher(None, nt, norm(x[2]), autojunk=False).get_matching_blocks()) / max(1, len(nt)) >= 0.7 for x in j['segs'])
            if dup: dropped.append((k, st, en, t, '', 'kotoba 시각 밀린 중복')); continue
            cc = clip.get((k, '%.2f' % st))
            flag = 'kotoba만(시각 확인)' if cc and cc[0] < 0.5 else 'kotoba만'
            rows.append(('%s_k%02d' % (k, n), st, en, t, '', t, flag)); n += 1
    # 재점검 결정(data/recheck_decisions.tsv, 12-21 세 갈래 받아쓰기 비교): 삭제 → 버림, 고침 → 원문 교체
    dp = os.path.join(ROOT, 'data', 'recheck_decisions.tsv')
    if os.path.exists(dp):
        dec = {l.split('\t')[0]: l.split('\t') for l in open(dp, encoding='utf-8').read().splitlines()[1:] if l.strip()}
        keep = []
        for r in rows:
            d = dec.get(r[0])
            if d and d[1] == '삭제':
                dropped.append((r[0].rsplit('_', 1)[0], r[1], r[2], r[3], r[5], '재점검 삭제: ' + d[4])); continue
            if d and d[1] == '고침':
                r = (r[0], r[1], r[2], d[2], r[4], r[5], '재점검 고침')
            keep.append(r)
        rows = keep
    rows.sort(key=lambda r: (r[0].rsplit('_', 1)[0], r[1]))
    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    with open(os.path.join(ROOT, 'data', 'voice_src.tsv'), 'w', encoding='utf-8') as o:
        o.write('id\t시작\t끝\t일본어\tv3\tkotoba\t표시\n')
        for r in rows: o.write('%s\t%.2f\t%.2f\t%s\t%s\t%s\t%s\n' % r)
    with open(os.path.join(ROOT, 'work', 'voice_dropped.tsv'), 'w', encoding='utf-8') as o:
        for r in dropped: o.write('%s\t%.2f\t%.2f\t%s\t%s\t%s\n' % r)
    with open(os.path.join(ROOT, 'work', 'voice_silent.tsv'), 'w', encoding='utf-8') as o:
        for r in silent: o.write('%s\t%.5f\n' % r)
    nf = sum(1 for r in rows if r[6].startswith('대조')); print('kotoba만 %d줄' % sum(1 for r in rows if r[6].startswith('kotoba만')))
    print('채택 %d줄(대조 %d) · 버림 %d · 목소리 없음 %d파일 · 글자 %d' % (len(rows), nf, len(dropped), len(silent), sum(len(norm(r[3])) for r in rows)))


if __name__ == '__main__':
    main()
