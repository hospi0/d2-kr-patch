r"""단어 목록 그림 P_SUBST02/010 한글화 — 칸 = 1ST_READ 0x58520 스프라이트 표(28바이트×92, 텍스처 0xAFC9, 높이 20)
표 순서 k → 단어 WD: k0=WD00, k12=WD01(캐나다 두 번째 판), k1..11=WD02..12, k13..91=WD14..92
글자 = 원래 칸 안 글자색·왼쪽 시작 그대로, 맑은 고딕 굵게(목록이 줄여 찍힘), 넘치면 가로 75%까지 좁힘 → 크기 줄임
결과 work/gfx/ko/P_SUBST02/010.png, 미리보기 work/gfx/preview/wordlist.png"""
import os, sys, struct
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfx_comt import ko_map, put_color
from gfx_lines import render

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 4


def rects():
    d = open(os.path.join(ROOT, 'work', '1ST_READ_d1.bin'), 'rb').read()
    out = []
    for k in range(92):
        i = 0x58520 + 28 * k
        w, h, u, v, uw, vh, tw, th = struct.unpack_from('<8H', d, i + 8)
        assert struct.unpack_from('<H', d, i + 24)[0] == 0xAFC9
        out.append((u, v, uw, vh))
    return out


def wd_of(k):
    if k == 0: return 0
    if k == 12: return 1
    if k <= 11: return k + 1
    return k + 1   # k13 → WD14


def fit(t, px, width, height):
    for p in range(px, 8, -1):
        im = render(t, p, r'C:\Windows\Fonts\malgunbd.ttf')
        arr = np.array(im); ys, xs = np.nonzero(arr > 30)
        im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
        w = im.width / S; sx = min(1.0, width / w)
        if sx >= 0.75 and im.height / S <= height:
            return np.array(im.resize((max(1, round(w * sx)), round(im.height / S)), Image.BOX))
    raise SystemExit('안 들어감 %s' % t)


def main():
    ko = ko_map()
    src = os.path.join(ROOT, 'work', 'gfx', 'png', 'P_SUBST02.PVM_EXT', '010.png')
    a = np.array(Image.open(src).convert('RGBA')); o = a.copy()
    rs = rects()
    seen = set()
    for k, (u, v, uw, vh) in enumerate(rs):
        if (u, v) in seen: continue      # 같은 칸(캐나다 두 판)
        seen.add((u, v))
        reg = o[v:v + vh, u:u + uw]
        ink = reg[..., 3] > 40
        if not ink.any(): continue
        ys, xs = np.nonzero(ink)
        col = reg[..., :3][reg[..., 3] >= reg[..., 3].max() - 1].mean(0).astype(int)
        lx = u + xs.min()
        t = ko['GFX_P_COMTWD%02d_T' % wd_of(k)].strip('【】')
        a[v:v + vh, u:u + uw] = 0
        m = fit(t, 15, u + uw - lx - 1, vh - 3)
        put_color(a, m, lx, v + (vh - m.shape[0]) // 2, col)
    os.makedirs(os.path.join(ROOT, 'work', 'gfx', 'ko', 'P_SUBST02'), exist_ok=True)
    Image.fromarray(a).save(os.path.join(ROOT, 'work', 'gfx', 'ko', 'P_SUBST02', '010.png'))
    k = 2; W, H = a.shape[1], a.shape[0]
    pv = Image.new('RGB', (W * k * 2 + 8, H * k), (0, 0, 0))
    for j, im in enumerate((o, a)):
        bg = Image.new('RGBA', (W, H), (30, 70, 60, 255)); bg.alpha_composite(Image.fromarray(im))
        pv.paste(bg.resize((W * k, H * k), Image.LANCZOS).convert('RGB'), (j * (W * k + 8), 0))
    pv.save(os.path.join(ROOT, 'work', 'gfx', 'preview', 'wordlist.png'))
    print('ok', len(seen))


if __name__ == '__main__':
    main()
