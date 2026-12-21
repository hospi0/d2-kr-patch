r"""부팅 경고 화면 ZWARNING.PVR(1024×512 불투명 그림) 한글화
원래 글자: 밝은 분홍(209,187,186) 글자(높이 ~18) + 붉은 번짐, 두 줄(y181~198 x261~387 가운데 324 / y215~233 x122~517 가운데 320)
지우기: 글자·번짐 점(밝은 점 + R 이 G·B 보다 30 넘게 큰 붉은 점)을 2px 넓혀 그 자리만 cv2 inpaint(TELEA, 반지름 4)로 주변 무늬 메움
쓰기: tools/gfx_disc.py 의 글자+번짐 모양(맑은 고딕), 원래 줄 가운데에 맞춤, 불투명 그림 위에 섞기
결과 work/gfx/ko/ZWARNING.png, 미리보기 work/gfx/preview/warn.png(원본/한글, 2배 글자 부분)"""
import os, sys
import numpy as np
import cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfx_comt import ko_map
from gfx_disc import glyph

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINES = [((181, 198, 261, 387), 'GFX_WARN_01'), ((215, 233, 122, 517), 'GFX_WARN_02')]
TXT = np.array([209, 187, 186]); GLOW = np.array([170, 20, 20])


def main():
    ko = ko_map()
    o = np.array(Image.open(os.path.join(ROOT, 'work', 'gfx', 'png', 'ZWARNING.png')).convert('RGB'))
    a = o.astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    zone = np.zeros(r.shape, bool)
    for (y0, y1, x0, x1), _ in LINES: zone[y0 - 9:y1 + 10, x0 - 10:x1 + 11] = True
    m = zone & ((r + g + b > 330) | ((r > g + 30) & (r > b + 30) & (r > 45)))
    m = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8))
    out = cv2.inpaint(o[..., ::-1].copy(), m * 255, 4, cv2.INPAINT_TELEA)[..., ::-1].astype(float)
    for (y0, y1, x0, x1), key in LINES:
        t = ko[key]
        c, gl, (cl, cr) = glyph(t, 18, r'C:\Windows\Fonts\malgunbd.ttf')
        cw = cr - cl; cx = (x0 + x1) // 2 - cw // 2 - cl
        ys, _ = np.nonzero(c > 0.1); cy = (y0 + y1) // 2 - 9 - ys.min()
        h, w = c.shape
        reg = out[cy:cy + h, cx:cx + w]
        gl2 = np.clip(gl * 1.15, 0, 0.8)
        reg[...] = reg * (1 - gl2[..., None]) + GLOW * gl2[..., None]
        c = np.clip(c * 2.0, 0, 1)   # 가는 획이 번짐에 묻혀 붉게 보이지 않게
        reg[...] = reg * (1 - c[..., None]) + TXT * c[..., None]
    res = out.round().clip(0, 255).astype(np.uint8)
    Image.fromarray(res).save(os.path.join(ROOT, 'work', 'gfx', 'ko', 'ZWARNING.png'))
    crop = lambda im: Image.fromarray(im[150:260, 90:560]).resize((470 * 2, 110 * 2), Image.NEAREST)
    pv = Image.new('RGB', (940, 450), (0, 0, 0)); pv.paste(crop(o), (0, 0)); pv.paste(crop(res), (0, 230))
    pv.save(os.path.join(ROOT, 'work', 'gfx', 'preview', 'warn.png'))
    Image.fromarray(res).resize((512, 256), Image.LANCZOS).save(os.path.join(ROOT, 'work', 'gfx', 'preview', 'warn_full.png'))
    print('ok')


if __name__ == '__main__':
    main()
