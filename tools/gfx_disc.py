r"""디스크 교체 안내 Q_DISCCHANGE/002~005 한글화
원본 모양: 회색(187) 가는 글자(높이 ~17) + 붉은(153,0,0) 번짐(알파 ≤187, 둘레 ~4px)
배치: 숫자 틈 앞 조각 = 원래 오른끝에 맞춤, 틈 뒤 조각 = 원래 왼끝, 단독 줄 = 원래 가운데
결과 work/gfx/ko/Q_DISCCHANGE/00N.png, 미리보기 work/gfx/preview/disc.png"""
import os, sys, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfx_seg import seg
from gfx_comt import ko_map

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = r'C:\Windows\Fonts\malgun.ttf'
S = 4
# 그림: [(상자, id, 맞춤)]  맞춤 R=오른끝 L=왼끝 C=가운데
MAP = {
    '002': [(0, 'GFX_DISC_01#0', 'R'), (1, 'GFX_DISC_01#1', 'L')],
    '003': [(0, 'GFX_DISC_02#0', 'R'), (1, 'GFX_DISC_02#1', 'L'), (2, 'GFX_DISC_03#0', 'R'), (3, 'GFX_DISC_03#1', 'L')],
    '004': [(0, 'GFX_DISC_04', 'C'), (1, 'GFX_DISC_05', 'C'), (2, 'GFX_DISC_06#0', 'R'), (3, 'GFX_DISC_06#1', 'L')],
    '005': [(0, 'GFX_DISC_07', 'C'), (1, 'GFX_DISC_05', 'C'), (2, 'GFX_DISC_06#0', 'R'), (3, 'GFX_DISC_06#1', 'L')],
}


def glyph(t, px, font=None):
    f = ImageFont.truetype(font or F, int(px * S * 1.05))
    l, tp, r, b = f.getbbox(t)
    pad = 6 * S
    im = Image.new('L', (r - l + 2 * pad, int(px * S * 1.6) + 2 * pad), 0)
    ImageDraw.Draw(im).text((pad - l, pad + int(px * S * 0.1)), t, font=f, fill=255)
    core = im.resize((im.width // S, im.height // S), Image.BOX)
    glow = im.filter(ImageFilter.MaxFilter(2 * S + 1)).filter(ImageFilter.GaussianBlur(1.6 * S)).resize(core.size, Image.BOX)
    c = np.array(core) / 255.0; g = np.array(glow) / 255.0 * (187 / 255.0)
    ys, xs = np.nonzero((c > 0.1) | (g > 0.05))
    sl = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    cy, cx = np.nonzero(c > 0.1)
    return c[sl], g[sl], (cx.min() - xs.min(), cx.max() - xs.min())


def comp(a, c, g, x, y):
    """붉은 번짐 위에 회색 글자(알파 합성), 알파 16단계"""
    h, w = c.shape
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(a.shape[1], x + w), min(a.shape[0], y + h)
    c = c[y0 - y:y1 - y, x0 - x:x1 - x]; g = g[y0 - y:y1 - y, x0 - x:x1 - x]
    al = c + g * (1 - c)
    rgb = (np.array([187, 187, 187]) * c[..., None] + np.array([153, 0, 0]) * (g * (1 - c))[..., None]) / np.maximum(al, 1e-6)[..., None]
    q = np.round(al * 255 / 17) * 17
    reg = a[y0:y1, x0:x1]
    on = q > 0
    reg[..., :3][on] = rgb[on].round().astype(np.uint8)
    reg[..., 3][on] = np.maximum(reg[..., 3][on], q[on].astype(np.uint8))


def main():
    ko = ko_map()
    pvs = []
    for n, items in MAP.items():
        src = os.path.join(ROOT, 'work', 'gfx', 'png', 'Q_DISCCHANGE.PVM_EXT', n + '.png')
        a, boxes = seg(src, 16)
        o = a.copy()
        for bi, _, _ in items:
            x0, y0, x1, y1 = boxes[bi]
            a[max(0, y0 - 5):y1 + 6, max(0, x0 - 5):x1 + 6] = 0
        for bi, key, al in items:
            x0, y0, x1, y1 = boxes[bi]
            k, _, part = key.partition('#')
            t = ko[k]
            if part: t = re.split(r'　+', t)[int(part)].strip()
            for px in (17, 16, 15, 14, 13):
                c, g, (cl, cr) = glyph(t, px)
                if cr - cl <= a.shape[1] - 8: break
            cw = cr - cl
            if al == 'R': cx = x1 - cw
            elif al == 'L': cx = x0
            else: cx = (x0 + x1) // 2 - cw // 2
            cx = max(4, min(a.shape[1] - 4 - cw, cx))
            cy = (y0 + y1) // 2 - 9          # 글자 높이 ~17 가운데
            ys, _ = np.nonzero(c > 0.1)
            comp(a, c, g, cx - cl, cy - ys.min())
        os.makedirs(os.path.join(ROOT, 'work', 'gfx', 'ko', 'Q_DISCCHANGE'), exist_ok=True)
        Image.fromarray(a).save(os.path.join(ROOT, 'work', 'gfx', 'ko', 'Q_DISCCHANGE', n + '.png'))
        pvs.append((o, a))
    k = 2
    H = sum(o.shape[0] * k * 2 + 12 for o, _ in pvs)
    pv = Image.new('RGB', (512 * k, H), (0, 0, 0)); y = 0
    for o, a in pvs:
        for im in (o, a):
            bg = Image.new('RGBA', (im.shape[1], im.shape[0]), (20, 20, 30, 255)); bg.alpha_composite(Image.fromarray(im))
            pv.paste(bg.resize((im.shape[1] * k, im.shape[0] * k), Image.NEAREST).convert('RGB'), (0, y)); y += im.shape[0] * k + 6
    pv.save(os.path.join(ROOT, 'work', 'gfx', 'preview', 'disc.png'))
    print('ok')


if __name__ == '__main__':
    main()
