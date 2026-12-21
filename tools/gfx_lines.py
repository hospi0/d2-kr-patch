r"""줄 조각 글자 그림(저장 문구·디스크 교체 등) 한글화
data/gfx_boxes.tsv(그림·틈·상자·id) — 상자 = tools/gfx_seg.py 로 나눈 잉크 덩어리 번호.
id 끝 «#n» = 번역을 전각 공백(　)으로 나눈 n번째 조각(숫자 그림이 끼는 틈).
쓰는 폭 = 원래 잉크 시작 x ~ 같은 줄 다음 덩어리 시작-4(없으면 그림 끝-2). 넘치면 가로 85%까지 좁히고, 그래도 넘치면 글자 크기를 줄임.
글자색 = 원래 글자의 가장 진한 점 색(흰색·밝은 회색), 알파 16단계, 4배 AA, 맑은 고딕.
결과 work/gfx/ko/<묶음>/<번호>.png, 미리보기 work/gfx/preview/lines_<그림>.png(원본/한글 2배)"""
import os, sys, csv, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfx_seg import seg
from gfx_comt import ko_map, put_color

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PNG = os.path.join(ROOT, 'work', 'gfx', 'png')
F_REG = r"C:\Windows\Fonts\malgunbd.ttf"   # 게임에서 0.6배로 줄여 찍혀서 굵게
S = 4
RIGHT_ALIGN = {'GFX_SAVE_16', 'GFX_SAVE_17', 'GFX_SAVE_18'}
# 예/아니요 왼쪽 정렬(하스피 12-21): 원래 はい 는 いいえ 와 가운데 맞춤이라 (いいえ폭−はい폭)/2 만큼 들여 있음 → 그만큼 왼쪽으로(자기 칸 안)


def render(t, px, font=F_REG):
    f = ImageFont.truetype(font, int(px * S * 1.05))
    l, tp, r, b = f.getbbox(t)
    im = Image.new('L', (r - l + 8 * S, int(px * S * 1.9)), 0)
    ImageDraw.Draw(im).text((4 * S - l, int(px * S * 0.35)), t, font=f, fill=255)
    return im


def fit(t, px, width, height):
    """폭 width·잉크 높이 ≤ height 안에 — 가로 좁힘(≥0.85) 먼저, 그다음 크기 줄임"""
    for p in range(px, 9, -1):
        im = render(t, p)
        arr = np.array(im); ys, xs = np.nonzero(arr > 30)
        im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
        w = im.width / S
        sx = 1.0 if w <= width else width / w
        if sx >= 0.85 and im.height / S <= height + 1:
            ow, oh = max(1, round(im.width / S * sx)), round(im.height / S)
            return np.array(im.resize((ow, oh), Image.BOX)), p, sx
    raise SystemExit('안 들어감: %s (폭 %d)' % (t, width))


def main():
    ko = ko_map()
    rows = list(csv.DictReader(open(os.path.join(ROOT, 'data', 'gfx_boxes.tsv'), encoding='utf-8'), delimiter='\t'))
    by = {}
    for r in rows: by.setdefault((r['그림'], int(r['틈'])), []).append(r)
    log = []
    for (img, gap), rs in by.items():
        if len(sys.argv) > 1 and img not in sys.argv[1:]: continue
        src = os.path.join(PNG, img + '.png')
        a, boxes = seg(src, gap)
        o = a.copy()
        bw = {r['id']: boxes[int(r['상자'])][2] - boxes[int(r['상자'])][0] for r in rs}
        yes_shift = (bw['GFX_SAVE_15'] - bw['GFX_SAVE_14']) // 2 if 'GFX_SAVE_14' in bw and 'GFX_SAVE_15' in bw else 0
        for r in rs:
            b = boxes[int(r['상자'])]
            x0, y0, x1, y1 = b
            # 같은 줄 다음 덩어리
            nxt = [bb[0] for bb in boxes if bb[0] > x1 and not (bb[3] < y0 or bb[1] > y1)]
            lim = (min(nxt) - 4) if nxt else a.shape[1] - 2
            # 원래 글자 지우기
            reg = a[y0:y1 + 1, x0:x1 + 1]
            opaque = (o[..., 3] > 200).mean() > 0.9
            if opaque:   # 불투명 바탕: 가장 밝은 점 = 글자색, 상자 테두리 바깥 한 줄의 중앙값 = 바탕색
                lum = reg[..., :3].astype(int).sum(2)
                col = reg[..., :3][lum >= np.percentile(lum, 97)].mean(0).astype(int)
                ring = np.concatenate([o[max(0, y0 - 2), x0:x1 + 1, :3], o[min(a.shape[0] - 1, y1 + 2), x0:x1 + 1, :3]])
                bgc = np.median(ring, 0).astype(np.uint8)
                reg[..., :3] = bgc; reg[..., 3] = 255
            else:
                col = reg[..., :3][reg[..., 3] >= reg[..., 3].max() - 1].mean(0).astype(int)
                # 원래 글자에 옅은(알파 17) 그림자 글자가 몇 px 떨어져 겹쳐 있음 → 상자 둘레 4px 까지 통째로 비움
                a[max(0, y0 - 4):y1 + 5, max(0, x0 - 4):min(a.shape[1], x1 + 5)] = 0
            key, _, part = r['id'].partition('#')
            if key == 'GFX_SAVE_14': x0 -= yes_shift
            t = ko[key]
            if part: t = re.split(r'　+', t)[int(part)].strip()
            m, px, sx = fit(t, 18, lim - x0, 20)
            # «세이브·로드·코멘트» 뒤 조각(«할 파일을…», «가 끝났습니다» 등)은 게임이 고정 위치에 찍음 → 낱말을 원래 글자 끝(x1)에 오른쪽 정렬해야
            #  두 글자 «로드» 뒤에 틈이 안 생김(하스피 12-21 스샷)
            if key in RIGHT_ALIGN and m.shape[1] < x1 - x0 + 1:
                x0 = x1 + 1 - m.shape[1]
            yy = y0 + max(0, (y1 - y0 + 1 - m.shape[0]) // 2)
            if opaque:
                q = np.round(m / 17) * 17 / 255.0
                h, w = q.shape; w = min(w, a.shape[1] - x0); q = q[:, :w]
                tgt = a[yy:yy + h, x0:x0 + w, :3].astype(float)
                a[yy:yy + h, x0:x0 + w, :3] = (tgt * (1 - q[..., None]) + col * q[..., None]).round().astype(np.uint8)
            else:
                put_color(a, m, x0, yy, col)
            log.append('%s\t%s\t%s\t%d\t%.2f\t%s' % (img, r['상자'], r['id'], px, sx, t))
        outp = os.path.join(ROOT, 'work', 'gfx', 'ko', img.replace('.PVM_EXT', '') + '.png')
        os.makedirs(os.path.dirname(outp), exist_ok=True)
        Image.fromarray(a).save(outp)
        k = 2; W, H = a.shape[1], a.shape[0]
        pv = Image.new('RGB', (W * k * 2 + 8, H * k), (0, 0, 0))
        for j, im in enumerate((o, a)):
            bg = Image.new('RGBA', (W, H), (40, 40, 80, 255)); bg.alpha_composite(Image.fromarray(im))
            pv.paste(bg.resize((W * k, H * k), Image.NEAREST).convert('RGB'), (j * (W * k + 8), 0))
        pv.save(os.path.join(ROOT, 'work', 'gfx', 'preview', 'lines_%s.png' % img.replace('.PVM_EXT/', '_')))
    open(os.path.join(ROOT, 'work', 'gfx', 'lines_log.tsv'), 'w', encoding='utf-8').write('그림\t상자\tid\tpx\t가로\t글\n' + '\n'.join(log) + '\n')
    print(len(log), '조각')


if __name__ == '__main__':
    main()
