# -*- coding: utf-8 -*-
r"""장면 대사 자막 자료 D2KR.BIN (2026-12-21) — 디스크마다 그 디스크 대사만(글꼴은 네 장 공통, 같은 GBIX).
훅은 현재 디스크 번호([[0x8C2CE564]+4])가 바뀌면 다시 읽는다. 항목 열쇠 = (FAD, 크기).
입력: data/voice_src.tsv(id·시작·끝 초) + data/tr_ko.tsv(V_ 번역) + data/voice_extra.tsv(살린 짧은 말, 번역 포함) + 각 디스크 WORLDEV.AFS 목차 + tools/subfont.py 글꼴.
파일 형식(리틀엔디언, 위치는 파일 시작 기준):
  머리 32B: 'D2KR', u32 판, u32 항목표 위치, u32 항목 수, u32 글자표 위치, u32 글자 수, u32 PVM 위치(=0x40 고정), u32 PVM 크기
  0x40: 글꼴 PVM(네 장 같은 바이트) → 그 뒤 항목표·글자표·큐표·쪽
  항목 16B: u32 FAD(=LBA+150), u32 크기(2KB 올림, ADXF+0x14 와 같음), u32 큐표 위치, u32 큐 수
  큐 12B  : u32 시작 표본, u32 끝 표본(44.1kHz, ADXT+0x2C 와 비교), u32 쪽 위치
  쪽      : u16 줄 수, 줄마다 u16 x0(칸 왼쪽), u16 y(칸 위), u16 글자 수, u16 글자 번호×n · 4 정렬
  글자 16B: f32 u0, f32 v0, u32 GBIX, u32 진행폭(px)
화면 640×480. 줄 폭 ≤ LINE_W, 쪽당 2줄. 위치 = 아래 검은 띠(한 줄 y 430, 두 줄 417·442).
쪽 나눔: 문장 끝에서 우선 자르고(DP), 쪽 수 최소 → 짧은 꼬리 쪽 벌점 → 두 줄은 긴 줄이 가장 짧게.
시각: 줄 시간을 쪽 글자 수 비례로 나눔, 마지막 쪽은 끝+0.5초(다음 줄 시작 −0.05초까지), 쪽 최소 1.0초(겹치지 않는 한).
  python tools/subdata.py → work/build/sub/D2KR_dN.BIN + pages_dN.tsv(쪽 나눔 확인용)"""
import os, sys, csv, struct, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import subfont
from gdi import Disc

LINE_W = 560; SCR_W = 640
Y1 = [430]; Y2 = [417, 442]
SR = 44100
TAIL, MIN_DUR, GAP = 0.5, 1.0, 0.05
OUT = os.path.join(ROOT, 'work', 'build', 'sub')


def load_lines():
    tr = {r[0]: r[2] for r in csv.reader(open(os.path.join(ROOT, 'data', 'tr_ko.tsv'), encoding='utf-8'), delimiter='\t')}
    # 12-21: 잘못 들은 줄 고침(영어 대본·kotoba·같은 대사 대조) — 번역 원본은 그대로 두고 여기서 덮어씀
    for r in list(csv.reader(open(os.path.join(ROOT, 'data', 'voice_fix.tsv'), encoding='utf-8'), delimiter='\t'))[1:]:
        assert 'V_' + r[0] in tr, r[0]
        tr['V_' + r[0]] = r[1]
    src = list(csv.reader(open(os.path.join(ROOT, 'data', 'voice_src.tsv'), encoding='utf-8'), delimiter='\t'))[1:]
    items = {}
    for r in src:
        m = re.match(r'(d\d)_WORLDEV_(\d+)_k?(\d+)$', r[0])   # 12-21: kotoba 전용 줄(_kNN)도
        if not m: continue
        ko = tr.get('V_' + r[0], '').strip()
        if not ko or ko == '-': continue
        items.setdefault((int(m.group(1)[1]), int(m.group(2))), []).append((float(r[1]), float(r[2]), ko, r[0]))
    # 12-21: 받아쓰기 «짧은 외침» 거르기가 버린 진짜 말(おはよう·ありがとう·이름 부르기 …)을 따로 살린 줄
    for r in list(csv.reader(open(os.path.join(ROOT, 'data', 'voice_extra.tsv'), encoding='utf-8'), delimiter='\t'))[1:]:
        m = re.match(r'(d\d)_WORLDEV_(\d+)_x\d+$', r[0])
        if m and r[4].strip(): items.setdefault((int(m.group(1)[1]), int(m.group(2))), []).append((float(r[1]), float(r[2]), r[4].strip(), r[0]))
    for v in items.values(): v.sort()
    return items


def afs_keys():
    keys = {}
    for n in (1, 2, 3, 4):
        d = Disc(n); f = {p.lstrip('/'): (l, s) for p, l, s in d.files()}
        l, s = f['WORLDEV.AFS']; cnt = struct.unpack_from('<I', d.read(l, 8), 4)[0]
        t = d.read(l, 8 + 8 * cnt)
        for i in range(cnt):
            o, sz = struct.unpack_from('<II', t, 8 + 8 * i)
            keys[(n, i)] = (l + o // 2048 + 150, (sz + 2047) // 2048 * 2048)
    return keys


class Layout:
    def __init__(self, table):
        self.t = table

    def w(self, s):
        return sum(self.t[c][3] for c in s)

    def two(self, words):
        """낱말 → 1~2줄(긴 줄이 가장 짧게). 안 들어가면 None"""
        s = ' '.join(words)
        if self.w(s) <= LINE_W: return [s]
        best = None
        for k in range(1, len(words)):
            a, b = ' '.join(words[:k]), ' '.join(words[k:])
            m = max(self.w(a), self.w(b))
            if m <= LINE_W and (best is None or m < best[0]): best = (m, [a, b])
        return best[1] if best else None

    def _fits(self, words, k):
        """낱말을 k 쪽(쪽당 2줄) 안에 넣을 수 있나 — 탐욕"""
        j = 0
        for _ in range(k):
            i = j
            while i < len(words) and self.two(words[j:i + 1]) is not None: i += 1
            if i == j: return False
            j = i
            if j >= len(words): return True
        return j >= len(words)

    def pages(self, text):
        words = text.split(' ')
        n = len(words)
        send = [bool(re.search(r'[.?!…]$', w)) for w in words]
        INF = float('inf'); dp = [(INF, None)] * (n + 1); dp[0] = (0, None)
        full = self.w(text)
        np_ = 1
        while True:                                                       # 필요한 최소 쪽 수(고르게 나눌 목표 폭)
            if self._fits(words, np_): break
            np_ += 1
        target = full / np_
        for i in range(1, n + 1):
            for j in range(i):
                if dp[j][0] == INF: continue
                L = self.two(words[j:i])
                if L is None: continue
                pw = self.w(' '.join(words[j:i]))
                c = dp[j][0] + 1000
                if i < n and not send[i - 1]: c += 60                       # 문장 가운데서 자름
                c += 400 * ((pw - target) / LINE_W) ** 2                     # 쪽 길이 고르게(외톨이 꼬리 막기)
                if c < dp[i][0]: dp[i] = (c, j)
        assert dp[n][0] < INF, text
        cuts = []; i = n
        while i: j = dp[i][1]; cuts.append((j, i)); i = j
        return [self.two(words[j:i]) for j, i in reversed(cuts)]


def build(disc):
    pvm, table, nsh, _, over = subfont.build(set(''.join(t for v in load_lines().values() for _, _, t, _ in v)))
    assert not over, over
    chars = sorted(table)
    gid = {c: i for i, c in enumerate(chars)}
    lay = Layout(table)
    items = {k: v for k, v in load_lines().items() if k[0] == disc}; keys = afs_keys()
    # 열쇠 겹침 검사(자막 있는 항목끼리)
    seen = {}
    for k in items:
        kk = keys[k]; assert kk not in seen, ('열쇠 겹침', k, seen.get(kk)); seen[kk] = k
    # 게임 GBIX 와 겹침 검사는 build_hook 에서 스테이트 표로
    blob = bytearray(); recs = []; rows = []
    def page_bytes(lines):
        ys = Y1 if len(lines) == 1 else Y2
        b = struct.pack('<H', len(lines))
        for s, y in zip(lines, ys):
            x0 = (SCR_W - lay.w(s)) // 2 - subfont.OX
            b += struct.pack('<HHH', x0, y, len(s)) + b''.join(struct.pack('<H', gid[c]) for c in s)
        return b + b'\0' * (-len(b) % 4)
    cue_tabs = []
    for k in sorted(items, key=lambda k: keys[k]):
        lines = items[k]; cues = []
        for li, (st, en, ko, sid) in enumerate(lines):
            nxt = lines[li + 1][0] if li + 1 < len(lines) else None
            pg = lay.pages(ko)
            lens = [sum(len(x.replace(' ', '')) for x in p) for p in pg]
            tot = sum(lens); t = st; dur = en - st
            for pi, p in enumerate(pg):
                a = t; b = t + dur * lens[pi] / tot; t = b
                if pi == len(pg) - 1: b = en + TAIL
                b = max(b, a + MIN_DUR)
                if nxt is not None: b = min(b, nxt - GAP)
                b = max(b, a + 0.2)
                cues.append((int(a * SR), int(b * SR), page_bytes(p)))
                rows.append((sid, '%.2f' % a, '%.2f' % b, ' / '.join(p)))
        cue_tabs.append((keys[k], cues))
    # 배치
    off_pvm = 0x40                                         # 글꼴 PVM = 고정 위치(네 장 같은 자리 — 텍스처 표가 RAM 위치를 기억)
    mc = b''
    if os.environ.get('MODERN', '1') != '0':
        import modern
        mc = bytes(modern.blob())
    off_mc = (off_pvm + len(pvm) + 31) & ~31 if mc else 0        # 모던 컨트롤 코드(네 장 같은 자리)
    head = ((off_mc + len(mc)) if mc else off_pvm + len(pvm)) + 31 & ~31
    off_items = head; n_items = len(cue_tabs)
    off_glyph = off_items + 16 * n_items
    off_cues = off_glyph + 16 * len(chars)
    ncue = sum(len(c) for _, c in cue_tabs)
    off_pages = off_cues + 12 * ncue
    items_b = b''; cues_b = b''; pages_b = b''
    ci = 0
    for (fad, sz), cues in cue_tabs:
        items_b += struct.pack('<IIII', fad, sz, off_cues + 12 * ci, len(cues))
        for a, b, pb in cues:
            cues_b += struct.pack('<III', a, b, off_pages + len(pages_b)); pages_b += pb; ci += 1
    glyph_b = b''.join(struct.pack('<ffII', table[c][1], table[c][2], subfont.GBIX0 + table[c][0], table[c][3]) for c in chars)
    body = items_b + glyph_b + cues_b + pages_b
    out = struct.pack('<4sIIIIIII', b'D2KR', 1, off_items, n_items, off_glyph, len(chars), off_pvm, len(pvm))
    out += struct.pack('<II', off_mc, len(mc))
    out += b'\0' * (off_pvm - len(out)) + pvm
    if mc: out += b'\0' * (off_mc - len(out)) + mc
    out += b'\0' * (head - len(out)) + body
    out += b'\0' * (-len(out) % 2048)
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, 'D2KR_d%d.BIN' % disc), 'wb').write(out)
    with open(os.path.join(OUT, 'pages_d%d.tsv' % disc), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t'); w.writerow(['id', '시작', '끝', '쪽']); w.writerows(rows)
    return out, n_items, ncue, len(chars), nsh


def build_all():
    sizes = []
    for d in (1, 2, 3, 4):
        out, ni, nc, ng, ns = build(d); sizes.append(len(out))
        print('디스크 %d D2KR.BIN %d B (%d KB) · 항목 %d · 쪽 %d · 글자 %d · 글꼴 %d장' % (d, len(out), len(out) // 1024, ni, nc, ng, ns))
    return max(sizes)


if __name__ == '__main__':
    build_all()
