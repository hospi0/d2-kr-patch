r"""지도 지명 이름표 한글화 — P_SUBST01/036(1장), P_SUBSTAT/025, P_SUBST01__d2/037(지도 B), P_SUBST01__d3·d4/037(지도 D)
이름표 = 남색 판(41,49,123) 위 흰 글자 + 짙은 남색 테두리. 덩어리 = tools/map_labels_seg.py.
지우기: 글자 상자(±1) 안에서 흰 점·짙은 남색 점만 판 색으로(판·지시선·세로선 «|» 은 그대로 — 1~2px 폭 세로 흰 줄은 건너뜀)
쓰기: 맑은 고딕 굵게, 흰 글자 + 짙은 남색(0,0,57) 1px 테두리, 잉크 높이 = 원래 글자 높이, 판 안쪽(세로선 앞까지) 가운데 정렬
결과 work/gfx/ko/<묶음>/<번호>.png, 미리보기 work/gfx/preview/maps.png(4배)"""
import os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfx_comt import ko_map
from map_labels_seg import labels

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = r'C:\Windows\Fonts\malgunbd.ttf'
S = 4
PLATE = np.array([41, 49, 123])
OUTLINE = np.array([0, 0, 57])
MAP = {
    'P_SUBST01.PVM_EXT/036': ['A02', 'A09', 'A04', 'A05', 'A06', 'A07', 'A08'],
    'P_SUBSTAT.PVM_EXT/025': ['A02', 'A01', 'A03', 'A04', 'A05', 'A06', 'A07'],
    'P_SUBST01__d2.PVM_EXT/037': ['B01', 'B02', 'B03', 'B04', 'B05', 'B06', 'B07', 'B08'],
    'P_SUBST01__d3.PVM_EXT/037': ['D02', 'D01', 'D03', 'D04', None, 'D05', 'D06', 'D07', 'D09', 'D08', 'D10', 'D11'],
    'P_SUBST01__d4.PVM_EXT/037': ['D02', 'D01', 'D03', 'D04', None, 'D05', 'D06', 'D07', 'D09', 'D08', 'D10', 'D11'],
}


def glyph(t, h, width):
    for p in np.arange(h * 1.0, h * 0.7, -0.25):
        f = ImageFont.truetype(F, int(p * S * 1.05))
        l, tp, r, b = f.getbbox(t)
        im = Image.new('L', (r - l + 8 * S, int(p * S * 2)), 0)
        ImageDraw.Draw(im).text((4 * S - l, int(p * S * 0.4)), t, font=f, fill=255)
        arr = np.array(im); ys, xs = np.nonzero(arr > 30)
        im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
        w = im.width / S; sx = min(1.0, width / w)
        if sx >= 0.78:
            return np.array(im.resize((max(1, round(w * sx)), round(im.height / S)), Image.BOX)) / 255.0
    raise SystemExit('안 들어감 %s' % t)


def main():
    ko = ko_map()
    pv_rows = []
    for img, ids in MAP.items():
        src = os.path.join(ROOT, 'work', 'gfx', 'png', img + '.png')
        o, boxes = labels(src)
        o = o.astype(np.uint8)
        assert len(boxes) == len(ids), (img, len(boxes))
        a = o.copy().astype(float)
        r, g, b, al = [o[..., i].astype(int) for i in range(4)]
        white = (r + g + b > 450) & (al > 100)
        dark = (r < 40) & (g < 40) & (b < 115) & (al > 200)
        for (x0, y0, x1, y1), k in zip(boxes, ids):
            if k is None: continue
            h = y1 - y0 + 1
            hh = min(h, 13)                      # 세로선이 붙어 덩어리가 높게 잡힌 이름표도 글자는 13px 이하
            # 세로선(폭 ≤2, 글자 높이 이상 이어진 흰 줄) 열은 건드리지 않음
            cols = []
            for x in range(max(0, x0 - 1), min(o.shape[1], x1 + 2)):
                run = white[max(0, y0 - 4):y1 + 5, x]
                if run.sum() >= h + 3:
                    continue
                cols.append(x)
            ys = slice(max(0, y0 - 1), min(o.shape[0], y1 + 2))
            for x in cols:                       # 글자 칸(판 위) 통째로 판 색 — 남은 중간색 점까지
                m = al[ys, x] > 200
                a[ys, x, :3][m] = PLATE; a[ys, x, 3][m] = 255
            # 판 오른쪽 안쪽 끝: 글자 가운데 행에서 판 색이 이어지는 끝
            cy = (y0 + y1) // 2; xr = x1
            while xr + 1 < o.shape[1] and (np.abs(a[cy, xr + 1, :3] - PLATE).sum() < 40) and a[cy, xr + 1, 3] > 200: xr += 1
            vbar = [x for x in range(x0, x1 + 2) if x not in cols]
            xl = x0                              # 판 왼쪽 안쪽 끝
            while xl - 1 >= 0 and (np.abs(a[cy, xl - 1, :3] - PLATE).sum() < 40) and a[cy, xl - 1, 3] > 200: xl -= 1
            lim = (min(vbar) - 2) if vbar else xr - 1
            xl = xl + 1
            gm = glyph(ko['GFX_MAPP_' + k], hh, lim - xl)
            gh, gw = gm.shape
            # 테두리 = 글자 1px 팽창
            ol = cv2.dilate((gm > 0.25).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(float)
            ol = np.maximum(ol * 0.95, gm)
            yy = y0 + (h - gh) // 2
            gx = xl + (lim - xl - gw + 1) // 2  # 판(세로선 앞까지) 가운데 — 하스피 12-21
            reg = a[yy:yy + gh, gx:gx + gw, :3]
            reg[...] = reg * (1 - ol[..., None]) + OUTLINE * ol[..., None]
            reg[...] = reg * (1 - gm[..., None]) + 255 * gm[..., None]
        out = a.round().clip(0, 255).astype(np.uint8)
        dst = os.path.join(ROOT, 'work', 'gfx', 'ko', img.replace('.PVM_EXT', '') + '.png')
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        Image.fromarray(out).save(dst)
        pv_rows.append((img, o, out))
    k = 3
    pv = Image.new('RGB', (256 * k * 2 + 8, len(pv_rows) * (256 * k + 8)), (0, 0, 0))
    for i, (n, o, out) in enumerate(pv_rows):
        for j, im in enumerate((o, out)):
            bg = Image.new('RGBA', (256, 256), (90, 80, 60, 255)); bg.alpha_composite(Image.fromarray(im))
            pv.paste(bg.resize((256 * k, 256 * k), Image.NEAREST).convert('RGB'), (j * (256 * k + 8), i * (256 * k + 8)))
    pv.save(os.path.join(ROOT, 'work', 'gfx', 'preview', 'maps.png'))
    print('ok')


if __name__ == '__main__':
    main()
