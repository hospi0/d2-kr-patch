r"""지도 이름표 글자 덩어리 찾기 — 흰 글자(밝기 합>600)·남색 테두리(R<20,G<20,B<110, 불투명) 점을 4px 띄어 묶음
python tools/map_labels_seg.py <png> → 덩어리 번호·x0·y0·x1·y1"""
import sys
import numpy as np
from PIL import Image
import cv2

def labels(path):
    a = np.array(Image.open(path).convert('RGBA')).astype(int)
    r, g, b, al = [a[..., i] for i in range(4)]
    white = (r + g + b > 600) & (al > 200)
    # 지시선 점(작은 흰 점 덩어리) 빼기: 글자는 남색 테두리가 붙어 있고 덩어리가 큼
    navy = (r < 30) & (g < 30) & (b < 110) & (al > 200)
    near_navy = cv2.dilate(navy.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    white = white & near_navy
    m, l2, st, _ = cv2.connectedComponentsWithStats(white.astype(np.uint8), connectivity=8)
    keep = np.zeros(m, bool); keep[1:] = st[1:, cv2.CC_STAT_AREA] >= 3
    white = keep[l2]
    dil = cv2.dilate(white.astype(np.uint8), np.ones((5, 7), np.uint8))
    n, lab = cv2.connectedComponents(dil, connectivity=8)
    out = []
    for i in range(1, n):
        ys, xs = np.nonzero((lab == i) & white)
        if len(ys) < 15: continue
        out.append((int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())))
    out.sort(key=lambda t: (t[1], t[0]))
    return a, out

if __name__ == '__main__':
    a, out = labels(sys.argv[1])
    for i, t in enumerate(out): print(i, *t)
