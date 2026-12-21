r"""4장 통계 화면 Q_I31PROBLEM/000~004 (1024×1024, 불투명 검정 바탕, 회색 189 명조) 한글화
줄 = 밝기 합 >150 인 행 띠(높이 ≥8), 순서대로 GFX_Q_I31PROBLEM_00N_NN
지우기 = 줄 띠 ±3 행을 검정(0,0,0)으로, 글자 = 나눔명조, 잉크 높이 = 원래 띠 높이, 원래 가운데에 맞춤
결과 work/gfx/ko/Q_I31PROBLEM/00N.png, 미리보기 work/gfx/preview/i31_00N.png(원본/한글 나란히, 절반 크기)"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfx_comt import ko_map

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = r'C:\claude\utils\font\nanum-myeongjo\NanumMyeongjo.ttf'
S = 4


def rows_of(a):
    ink = a[..., :3].astype(int).sum(2) > 150
    rows, s = [], None
    for y in range(a.shape[0] + 1):
        on = y < a.shape[0] and ink[y].any()
        if on and s is None: s = y
        if not on and s is not None: rows.append((s, y - 1)); s = None
    out = []
    for y0, y1 in rows:
        if y1 - y0 < 8: continue
        xs = np.nonzero(ink[y0:y1 + 1].any(0))[0]
        out.append((y0, y1, xs.min(), xs.max()))
    return out


def glyph(t, h, width):
    for scale in np.arange(1.1, 0.6, -0.02):
        px = h * scale
        f = ImageFont.truetype(F, int(px * S * 1.08))
        l, tp, r, b = f.getbbox(t)
        im = Image.new('L', (r - l + 8 * S, int(px * S * 1.8)), 0)
        ImageDraw.Draw(im).text((4 * S - l, int(px * S * 0.3)), t, font=f, fill=255)
        arr = np.array(im); ys, xs = np.nonzero(arr > 30)
        im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
        if im.width / S <= width:
            return np.array(im.resize((round(im.width / S), round(im.height / S)), Image.BOX)) / 255.0
    raise SystemExit(t)


def main():
    ko = ko_map()
    for n in range(5):
        src = os.path.join(ROOT, 'work', 'gfx', 'png', 'Q_I31PROBLEM.PVM_EXT', '%03d.png' % n)
        o = np.array(Image.open(src).convert('RGBA')); a = o.copy().astype(float)
        rs = rows_of(o)
        for j, (y0, y1, x0, x1) in enumerate(rs):
            t = ko['GFX_Q_I31PROBLEM_%03d_%02d' % (n, j)]
            a[y0 - 3:y1 + 4, :, :3] = 0
            g = glyph(t, y1 - y0 + 1 - 2, 1000)
            h, w = g.shape
            cx = (x0 + x1) // 2; x = max(8, min(1016 - w, cx - w // 2)); y = (y0 + y1) // 2 - h // 2
            reg = a[y:y + h, x:x + w, :3]
            reg[...] = reg * (1 - g[..., None]) + 189 * g[..., None]
        out = a.round().astype(np.uint8)
        os.makedirs(os.path.join(ROOT, 'work', 'gfx', 'ko', 'Q_I31PROBLEM'), exist_ok=True)
        Image.fromarray(out).save(os.path.join(ROOT, 'work', 'gfx', 'ko', 'Q_I31PROBLEM', '%03d.png' % n))
        pv = Image.new('RGB', (1024 + 8, 512), (60, 0, 0))
        pv.paste(Image.fromarray(o).convert('RGB').resize((512, 512), Image.LANCZOS), (0, 0))
        pv.paste(Image.fromarray(out).convert('RGB').resize((512, 512), Image.LANCZOS), (520, 0))
        pv.save(os.path.join(ROOT, 'work', 'gfx', 'preview', 'i31_%03d.png' % n))
        print(n, len(rs))


if __name__ == '__main__':
    main()
