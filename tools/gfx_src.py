# -*- coding: utf-8 -*-
"""OCR 줄(work/ocr/lines.tsv) → 그림 글자 원문 초안 data/gfx_src.tsv (id \t 일본어 \t 그림 \t 줄y)
  설명문(P_COMT*): _T 제목 · _E 영어 부제(번역 안 함, 참고) · _B 본문(줄 이어 붙임 — 번역 때 다시 줄바꿈)
  그 밖 문구 묶음: 줄마다 한 행.  ★OCR 초안이라 data/gfx_fix.tsv(id \t 바른 일본어)로 눈 검수 고침을 덮어씀."""
import os, re, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L = collections.OrderedDict()
for l in open(os.path.join(ROOT, 'work', 'ocr', 'lines.tsv'), encoding='utf-8'):
    k, i, y, t = l.rstrip('\n').split('\t'); L.setdefault(k, []).append((int(y), t))
fix = {}
fp = os.path.join(ROOT, 'data', 'gfx_fix.tsv')
if os.path.exists(fp):
    for l in open(fp, encoding='utf-8'):
        if l.strip() and not l.startswith('#'): a, b = l.rstrip('\n').split('\t')[:2]; fix[a] = b
import re as _re
def norm(t):
    t = t.replace('　', '').replace('拯寒', '極寒').replace('捶地', '極地').replace('カソリン', 'ガソリン').replace('原子カ', '原子力')
    for a, b in (('バーカー', 'パーカー'), ('バートン', 'パートン'), ('シェニー', 'ジェニー'), ('ショージア', 'ジョージア'), ('入りロ', '入り口'),
                 ('水品', '水晶'), ('PRAWAIR', 'PRAW AIR'), ('ファイヤーポックス', 'ファイヤーボックス'), ('チェリーバイ', 'チェリーパイ'), ('コンバクト', 'コンパクト'), ('絶減', '絶滅'), ('ビアノ', 'ピアノ'), ('ビストル', 'ピストル')):
        t = t.replace(a, b)
    t = _re.sub(r'シェニ(?!ー)', 'ジェニー', t)
    t = _re.sub(r'害(?=[いかきくけこ物])', '書', t)
    t = _re.sub(r'(?<![ァ-ヴー])ー(?![ァ-ヴ])', '一', t)          # 가타카나 뒤가 아닌 ー = 漢数字 一
    t = _re.sub(r'(?<![ァ-ヴー])ニ(?=[\u4e00-\u9fff])', '二', t)   # 가타카나 뒤가 아닌 ニ+한자 = 二
    t = t.replace('?', '？') if False else t
    return t
rows = []
for k, ls in L.items():
    if k.startswith('P_COMT'):
        jp = [(y, t) for y, t in ls if re.search(r'[\u3040-\u30ff\u4e00-\u9fff]', t)]
        en = [t for y, t in ls if not re.search(r'[\u3040-\u30ff\u4e00-\u9fff]', t)]
        # 본문 = 첫 «긴» 일본어 줄부터 (y ≥ 60), 제목 = 그 위
        body = [t for y, t in jp if y >= 60]; title = [t for y, t in jp if y < 60]
        rows.append(('GFX_%s_T' % k, norm(''.join(title)), k, 0))
        rows.append(('GFX_%s_E' % k, ' '.join(t for t in en if t), k, 0))
        rows.append(('GFX_%s_B' % k, norm(''.join(body)), k, 0))
    elif k.startswith('Q_I31'):
        for n, (y, t) in enumerate(ls):
            t = t.replace('　', '').replace('HⅣ', 'HIV').replace('工イズ', 'エイズ').replace('%0', '%')
            rows.append(('GFX_%s_%02d' % (k, n), t, k, y))
    else:
        continue   # 나머지 그림 문구 = data/gfx_manual.tsv(손 옮김)
for l in open(os.path.join(ROOT, 'data', 'gfx_manual.tsv'), encoding='utf-8'):
    if l.strip() and not l.startswith('#'):
        p = l.rstrip('\n').split('\t'); rows.append(('GFX_' + p[0], p[1], p[2], 0))
if False:
        for n, (y, t) in enumerate(ls):
            rows.append(('GFX_%s_%02d' % (k, n), t, k, y))
os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
with open(os.path.join(ROOT, 'data', 'gfx_src.tsv'), 'w', encoding='utf-8') as o:
    o.write('id\t일본어\t그림\ty\n')
    for r in rows: o.write('%s\t%s\t%s\t%d\n' % (r[0], fix.get(r[0], r[1]), r[2], r[3]))
print(len(rows), '행, 고침', len(fix))
