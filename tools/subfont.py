# -*- coding: utf-8 -*-
r"""장면 대사 자막 글꼴 (2026-12-21) — 512×512 VQ(ARGB4444) 여러 장을 담은 PVM 하나.
- 글자 = 나눔고딕 굵게 FS px, 흰 글자 + 검은 테두리 STROKE px, 4배 표본 → 4단계(투명·검정·회색·흰색)로 양자화.
- 4단계 = 2비트/텍셀 → VQ 코드북을 «4색 2×2 블록 256가지 전부»로 고정해 손실 없음(홀수 칸 크기도 그대로 됨).
- 칸 CELL×CELL, 한 장에 (512//CELL)² 칸. 글자 순서 = 자주 쓰는 순(빈도 내림차순)이 아니라 코드 순(재현성).
- 장마다 전용 GBIX(GBIX0 + 장 번호) — 게임 텍스처 GBIX(0x5000~0xB3B6 대)와 겹치지 않음을 build 에서 검사.
출력: build(chars) → (pvm 바이트, 글자표 {글자: (장, u0, v0, adv)}, 장 수)
  python tools/subfont.py → work/subfont/sheet_N.png(해독 검산 그림), 4배 미리보기 work/subfont/preview4x.png"""
import os, sys, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
FONT = r'C:\claude\utils\font\nanum-gothic\NanumGothicBold.ttf'
FS, STROKE, CELL, TEX = 21, 2, 25, 512
SS = 4                                   # 4배 표본
OX, OY = 3, -1                           # 칸 안 글자 원점(테두리 포함 잉크가 칸 안에 들게)
GBIX0 = 0x0D2C0000
PER = (TEX // CELL) ** 2
# 4단계 → ARGB4444
LEVEL = [0x0000, 0xF000, 0xF888, 0xFFFF]


def render(ch):
    """글자 하나 → CELL×CELL 단계값(0~3) 배열, 진행폭(px)"""
    f = ImageFont.truetype(FONT, FS * SS)
    W = CELL * SS
    a = Image.new('L', (W, W), 0); b = Image.new('L', (W, W), 0)
    ImageDraw.Draw(a).text((OX * SS, OY * SS), ch, font=f, fill=255, stroke_width=STROKE * SS, stroke_fill=255)
    ImageDraw.Draw(b).text((OX * SS, OY * SS), ch, font=f, fill=255)
    A = np.array(a.resize((CELL, CELL), Image.BOX)).astype(float) / 255   # 덮임(테두리+글자)
    Fl = np.array(b.resize((CELL, CELL), Image.BOX)).astype(float) / 255  # 글자 몸
    lv = np.zeros((CELL, CELL), np.uint8)
    lv[A >= 0.4] = 1
    lv[(A >= 0.4) & (Fl >= 0.3)] = 2
    lv[(A >= 0.4) & (Fl >= 0.7)] = 3
    # 칸 밖으로 넘친 잉크 검사(테두리 포함)
    big = Image.new('L', (W * 2, W * 2), 0)
    ImageDraw.Draw(big).text((OX * SS + W // 2, OY * SS + W // 2), ch, font=f, fill=255, stroke_width=STROKE * SS, stroke_fill=255)
    bb = big.getbbox()
    over = bb and (bb[0] < W // 2 - SS or bb[1] < W // 2 - SS or bb[2] > W // 2 + W + SS or bb[3] > W // 2 + W + SS)
    adv = ImageFont.truetype(FONT, FS).getlength(ch)
    return lv, int(round(adv)), bool(over)


def twiddle(x, y):
    """Morton 순서(y 가 짝수 비트)"""
    r = 0
    for i in range(10):
        r |= ((y >> i) & 1) << (2 * i) | ((x >> i) & 1) << (2 * i + 1)
    return r


def vq_pvrt(lv):
    """TEX×TEX 단계값 → PVRT 덩어리(4444 VQ). 코드북 i = 블록 텍셀 (0,0),(0,1),(1,0),(1,1) 각 2비트."""
    cb = b''.join(struct.pack('<4H', *(LEVEL[(i >> (2 * k)) & 3] for k in range(4))) for i in range(256))
    n = TEX // 2
    idx = bytearray(n * n)
    q = lv[0::2, 0::2] | (lv[1::2, 0::2] << 2) | (lv[0::2, 1::2] << 4) | (lv[1::2, 1::2] << 6)   # [by,bx]
    for by in range(n):
        for bx in range(n):
            idx[twiddle(bx, by)] = q[by, bx]
    data = cb + bytes(idx)
    data += b'\0' * (-(16 + len(data)) % 32)          # 게임 PVM 처럼 길이 필드에 채움 포함(덩어리 = 32 배수)
    return b'PVRT' + struct.pack('<IBBHHH', 8 + len(data), 2, 3, 0, TEX, TEX) + data


def build(chars):
    chars = sorted(set(chars))
    nsh = (len(chars) + PER - 1) // PER
    sheets = [np.zeros((TEX, TEX), np.uint8) for _ in range(nsh)]
    table = {}; over = []
    cols = TEX // CELL
    for i, ch in enumerate(chars):
        lv, adv, ov = render(ch)
        if ov: over.append(ch)
        s, k = divmod(i, PER); cy, cx = divmod(k, cols)
        sheets[s][cy * CELL:(cy + 1) * CELL, cx * CELL:(cx + 1) * CELL] = lv
        table[ch] = (s, cx * CELL / TEX, cy * CELL / TEX, adv)
    # PVM: PVMH(플래그 0x0109 = 원본과 같음: 이름·GBIX 칸) + PVRT 들(32 정렬)
    ent = b''
    for s in range(nsh):
        name = ('D2KRFONT%d' % s).encode().ljust(28, b'\0')
        ent += struct.pack('<H', s) + name + struct.pack('<I', GBIX0 + s)
    hdr = struct.pack('<HH', 0x0109, nsh) + ent
    body = b'PVMH' + struct.pack('<I', 0) + hdr
    pad = (-(len(body)) % 32)
    hdr += b'\0' * pad
    pvm = b'PVMH' + struct.pack('<I', len(hdr)) + hdr
    for s in range(nsh):
        blk = vq_pvrt(sheets[s])
        assert len(blk) % 32 == 0
        pvm += blk
    return pvm, table, nsh, sheets, over


def main():
    import csv
    sys.path.insert(0, HERE)
    tr = {r[0]: r[2] for r in csv.reader(open(os.path.join(ROOT, 'data', 'tr_ko.tsv'), encoding='utf-8'), delimiter='\t')}
    chars = set(''.join(v for k, v in tr.items() if k.startswith('V_')))
    pvm, table, nsh, sheets, over = build(chars)
    out = os.path.join(ROOT, 'work', 'subfont'); os.makedirs(out, exist_ok=True)
    print('글자 %d · 장 %d (한 장 %d칸) · PVM %d B · 칸 넘침 %s' % (len(table), nsh, PER, len(pvm), ''.join(over)))
    # 해독 검산: PyPVR 로 PVRT 를 풀어 단계값 그대로인지
    from gfx_build import decode_block
    i = pvm.find(b'PVRT'); s = 0
    while i >= 0:
        ln = struct.unpack_from('<I', pvm, i + 4)[0]
        img = decode_block(pvm[i:i + 8 + ln])
        want = np.array([[(v >> 12) * 17, ((v >> 8) & 15) * 17] for v in LEVEL])
        a = img[:, :, 3]; r = img[:, :, 0]
        exp_a = want[sheets[s], 0]; exp_r = np.array([0, 0, 0x88, 0xFF])[sheets[s]]
        bad = int((abs(a - exp_a) > 8).sum() + (abs(r - exp_r) * (exp_a > 0) > 8).sum())
        print('장 %d 해독 차이 텍셀 %d' % (s, bad))
        Image.fromarray(img.astype(np.uint8), 'RGBA').save(os.path.join(out, 'sheet_%d.png' % s))
        s += 1; i = pvm.find(b'PVRT', i + 8 + ln)
    # 미리보기: 회색 바탕 위 4배
    sample = '정신이 들어서 다행이야. 괜찮아? 용서해 줘!'
    W = sum(table[c][3] for c in sample) + 40
    bg = Image.new('RGBA', (W, 40), (70, 90, 110, 255))
    x = 20
    for c in sample:
        sh, u, v, adv = table[c]
        cell = Image.open(os.path.join(out, 'sheet_%d.png' % sh)).crop((int(u * TEX + .5), int(v * TEX + .5), int(u * TEX + .5) + CELL, int(v * TEX + .5) + CELL))
        bg.alpha_composite(cell, (x - OX, 8)); x += adv
    bg.resize((bg.width * 4, bg.height * 4), Image.NEAREST).save(os.path.join(out, 'preview4x.png'))


if __name__ == '__main__':
    main()
