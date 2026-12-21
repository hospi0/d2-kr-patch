r"""사냥·사진 메뉴 단추 P_SUBST02/001 (256~383 × 312+40k, 다섯 개) 한글화
빈 단추: 글자 칸(x261~379, 단추 안 y+3~y+33)을 «다섯 단추의 같은 행 글자 칸 점들 중앙값»으로 메움(전 단추 공통 판)
글자: 맑은 고딕 굵게 + 획 굵힘, 검정 + 오른쪽 아래 1px 밝은 노랑(원본 양각), 4배 AA
결과 work/gfx/ko/P_SUBST02/001.png, 미리보기 work/gfx/preview/menu.png"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfx_comt import ko_map

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = r'C:\Windows\Fonts\malgunbd.ttf'
S = 4
X0, X1 = 256, 384
TOPS = [312, 352, 392, 432, 472]
TX0, TX1 = 261, 380            # 글자 칸
TY0, TY1 = 3, 34               # 단추 안 행


def glyph(t, px, width):
    for p in range(px, 10, -1):
        f = ImageFont.truetype(F, int(p * S * 1.05))
        l, tp, r, b = f.getbbox(t)
        im = Image.new('L', (r - l + 12 * S, int(p * S * 2)), 0)
        ImageDraw.Draw(im).text((6 * S - l, int(p * S * 0.4)), t, font=f, fill=255, stroke_width=S // 2, stroke_fill=255)
        arr = np.array(im); ys, xs = np.nonzero(arr > 30)
        im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
        w = im.width / S; sx = min(1.0, width / w)
        if sx >= 0.8:
            return np.array(im.resize((max(1, round(w * sx)), round(im.height / S)), Image.BOX)) / 255.0
    raise SystemExit(t)


def main():
    ko = ko_map()
    src = os.path.join(ROOT, 'work', 'gfx', 'png', 'P_SUBST02.PVM_EXT', '001.png')
    o = np.array(Image.open(src).convert('RGBA')); a = o.copy().astype(float)
    # 원본 글자색: 검정, 테두리 노랑 — 단추 0 에서 측정
    b0 = o[TOPS[0]:TOPS[0] + 37, TX0:TX1].astype(int)
    lum = b0[..., :3].sum(2)
    hi = b0[..., :3][(b0[..., 0] > 230) & (b0[..., 1] > 190) & (b0[..., 2] < 120)]
    hl = hi.mean(0) if len(hi) else np.array([250, 220, 90])
    # 행별 바탕: 다섯 단추 같은 행 글자 칸에서 글자·노랑 테두리 뺀 점들 중앙값
    for dy in range(TY0, TY1):
        samp = np.concatenate([o[t + dy, TX0:TX1, :3] for t in TOPS]).astype(int)
        lum = samp.sum(1)
        yel = (samp[:, 1] > 185) & (samp[:, 2] < 110)                 # 노랑 테두리
        ok = (lum > np.percentile(lum, 90) - 70) & ~yel                # 검정 글자·그늘 제외 = 나무 바탕
        rowc = np.median(samp[ok], 0)
        for t in TOPS:
            a[t + dy, TX0:TX1, :3] = rowc
    for i, t in enumerate(TOPS):
        txt = ko['GFX_MENU_%02d' % (i + 1)]
        g = glyph(txt, 18, TX1 - TX0 - 8)
        h, w = g.shape
        x = TX0 + (TX1 - TX0 - w) // 2; y = t + (TY0 + TY1 - h) // 2
        # 노랑 테두리(오른쪽 아래 1px) 먼저, 그 위에 검정
        for (ox, oy, col, mk) in ((1, 1, hl, g), (0, 0, np.array([12, 6, 0]), g)):
            reg = a[y + oy:y + oy + h, x + ox:x + ox + w, :3]
            reg[...] = reg * (1 - mk[..., None]) + col * mk[..., None]
    out = a.round().clip(0, 255).astype(np.uint8)
    os.makedirs(os.path.join(ROOT, 'work', 'gfx', 'ko', 'P_SUBST02'), exist_ok=True)
    Image.fromarray(out).save(os.path.join(ROOT, 'work', 'gfx', 'ko', 'P_SUBST02', '001.png'))
    k = 4
    crop = lambda im: Image.fromarray(im[308:512, 240:390]).resize((150 * k, 204 * k), Image.NEAREST)
    pv = Image.new('RGB', (150 * k * 2 + 8, 204 * k), (0, 0, 0))
    pv.paste(crop(o).convert('RGB'), (0, 0)); pv.paste(crop(out).convert('RGB'), (150 * k + 8, 0))
    pv.save(os.path.join(ROOT, 'work', 'gfx', 'preview', 'menu.png'))
    print('ok', hl)


if __name__ == '__main__':
    main()
