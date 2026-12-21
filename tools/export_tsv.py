# -*- coding: utf-8 -*-
r"""번역 TSV 내보내기(2026-12-21) → my files/tsv/d2_NNN.tsv (UTF-8, 18KB 단위, 열 = id·일본어·한국어)
  순서: 음성(V_ = 장면 소리 WORLDEV/COMMON) → 동영상(M_) → 그림 글자(GFX_)
  - 그림: 영문 부제(_E)는 번역 대상 아님 → 뺌. 같은 일본어가 여러 id 면 첫 id 만(나머지는 data/gfx_alias.tsv).
  - 다시 뽑아도 이미 채운 한국어는 id 로 보존(옛 TSV 를 읽어 병합). 바뀐 원문 id 목록은 work/tsv_changed.txt.
  python tools/export_tsv.py"""
import os, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'my files', 'tsv'); LIMIT = 18 * 1024


def read_tsv(p):
    rows = [l.rstrip('\n').split('\t') for l in open(p, encoding='utf-8') if l.strip()]
    return rows[1:]


def main():
    old = {}
    for p in glob.glob(os.path.join(OUT, 'd2_*.tsv')):
        for r in read_tsv(p):
            if len(r) >= 3: old[r[0]] = (r[1], r[2])
    trp = os.path.join(ROOT, 'data', 'tr_ko.tsv')      # 하스피 번역본(+재점검 고침) 우선
    if os.path.exists(trp):
        for r in read_tsv(trp):
            if len(r) >= 3 and r[0] != 'id' and r[2].strip(): old[r[0]] = (r[1], r[2])
    rows = []
    vs = read_tsv(os.path.join(ROOT, 'data', 'voice_src.tsv'))
    for r in vs:
        rows.append((('M_' if r[0].startswith('mov_') else 'V_') + r[0], r[3]))
    rows.sort(key=lambda r: (r[0].startswith('M_'), r[0]))
    seen, alias = {}, []
    for r in read_tsv(os.path.join(ROOT, 'data', 'gfx_src.tsv')):
        if r[0].endswith('_E') or not r[1].strip(): continue
        if r[1] in seen: alias.append((r[0], seen[r[1]])); continue
        seen[r[1]] = r[0]; rows.append((r[0], r[1]))
    with open(os.path.join(ROOT, 'data', 'gfx_alias.tsv'), 'w', encoding='utf-8') as o:
        for a in alias: o.write('%s\t%s\n' % a)
    os.makedirs(OUT, exist_ok=True)
    for p in glob.glob(os.path.join(OUT, 'd2_*.tsv')): os.remove(p)
    head = 'id\t일본어\t한국어\n'; buf, size, n, changed = [head], len(head.encode()), 0, []
    def flush():
        nonlocal buf, size, n
        if len(buf) > 1:
            n += 1; open(os.path.join(OUT, 'd2_%03d.tsv' % n), 'w', encoding='utf-8', newline='\n').write(''.join(buf))
        buf, size = [head], len(head.encode())
    for i, jp in rows:
        ko = ''
        if i in old:
            ko = old[i][1]
            if old[i][0] != jp: changed.append(i)
        line = '%s\t%s\t%s\n' % (i, jp, ko); b = len(line.encode())
        if size + b > LIMIT: flush()
        buf.append(line); size += b
    flush()
    open(os.path.join(ROOT, 'work', 'tsv_changed.txt'), 'w', encoding='utf-8').write('\n'.join(changed))
    print('TSV %d개 · %d줄 (음성 %d · 동영상 %d · 그림 %d, 같은 글 묶음 %d) · 원문 바뀐 번역 %d' % (
        n, len(rows), sum(r[0].startswith('V_') for r in rows), sum(r[0].startswith('M_') for r in rows),
        sum(r[0].startswith('GFX_') for r in rows), len(alias), len(changed)))


if __name__ == '__main__':
    main()
