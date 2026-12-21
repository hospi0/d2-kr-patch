r"""설명문 그림(P_COMT*) 한글화 — 아이템 IT·무기 WP·지도 IT18__dN·단어 WD
배치(원본 측정, 2026-12-21):
  IT·WP·지도: 사진 칸 x0..112 y0..90(그대로) · 제목 = 사진 오른쪽 x114~210, 영문 부제(파란 글자) 위 · 본문 y92~255, 화면에 보이는 폭 ~204
  WD: 제목 【】 가운데 y1~21 · 영문 부제 y~30~45(그대로) · 본문 y≥부제 밑+20, 폭 ~250, 24px 간격 8줄
글자 = 검정(0,0,0), ARGB4444(알파 16단계), 4배 초과 표본 AA. 부호 뒤 공백은 지움(전 프로젝트 규칙).
입력 data/gfx_ko.tsv · data/gfx_src.tsv(그림 열) → work/gfx/ko/<그림>.png, 미리보기 work/gfx/preview/comt_NN.png
"""
import os, re, csv, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PNG = os.path.join(ROOT, 'work', 'gfx', 'png')
OUT = os.path.join(ROOT, 'work', 'gfx', 'ko'); os.makedirs(OUT, exist_ok=True)
PV = os.path.join(ROOT, 'work', 'gfx', 'preview'); os.makedirs(PV, exist_ok=True)
F_REG = r'C:\Windows\Fonts\malgun.ttf'
F_BOLD = r'C:\Windows\Fonts\malgunbd.ttf'
F_BODY = F_BOLD   # 본문도 굵게 — 실기에서 가늘어 흐림(하스피 12-21)
S = 4
PUNCT_SP = re.compile(r'([.,!?。、，．！？:;])\s+')


def ko_map():
    """그림 번역: data/gfx_ko.tsv(내 초벌·새로 생긴 줄) 위에 data/tr_ko.tsv(하스피 번역본, 12-21~) 덮어씀"""
    m = {}
    for ln in open(os.path.join(ROOT, 'data', 'gfx_ko.tsv'), encoding='utf-8').read().splitlines()[1:]:
        k, v = ln.split('\t', 1); m[k] = v.strip()
    tr = os.path.join(ROOT, 'data', 'tr_ko.tsv')
    if os.path.exists(tr):
        for r in csv.reader(open(tr, encoding='utf-8'), delimiter='\t'):
            if r and r[0].startswith('GFX_') and len(r) > 2 and r[2].strip(): m[r[0]] = r[2].strip()
        # TSV 에서 같은 원문이라 한 줄로 묶은 id(data/gfx_alias.tsv: 사본 → 대표)도 번역본을 따름
        al = os.path.join(ROOT, 'data', 'gfx_alias.tsv')
        for ln in open(al, encoding='utf-8').read().splitlines():
            if '\t' in ln:
                dup, rep = ln.split('\t')[:2]
                if rep in m: m[dup] = m[rep]
    return {k: PUNCT_SP.sub(r'\1', v) for k, v in m.items()}


def text_mask(t, font_path, px, extra_w=1.0):
    """글자 높이 px(한글 기준 잉크 높이)로 그린 알파(0~255) 배열 — 4배로 그려 줄임"""
    f = ImageFont.truetype(font_path, int(px * S * 1.05))
    l, tp, r, b = f.getbbox(t)
    im = Image.new('L', (r - l + 8 * S, int(px * S * 1.9)), 0)
    ImageDraw.Draw(im).text((4 * S - l, int(px * S * 0.25) - tp + int(px * S * 0.1)), t, font=f, fill=255)
    w = max(1, round(im.width / S * extra_w)); h = round(im.height / S)
    return np.array(im.resize((w, h), Image.BOX))


def ink_w(t, font_path, px):
    f = ImageFont.truetype(font_path, int(px * S * 1.05))
    return (f.getlength(t)) / S


def wrap(t, font_path, px, width):
    """띄어쓰기·부호 뒤에서만 줄 바꿈(낱말 안 자르기). 한 낱말이 폭보다 길면 None"""
    toks = re.findall(r'\S+\s*', re.sub(r'(?<=\S)(?=[(（])', '\u200b', re.sub(r'([.,!?。、:;])(?=\S)', '\\1\u200b', t)))
    lines, cur = [], ''
    for tok in toks:
        for piece in tok.split('\u200b'):
            if not piece: continue
            cand = cur + piece
            if ink_w(cand.rstrip(), font_path, px) <= width: cur = cand
            else:
                if not cur.strip(): return None
                lines.append(cur.rstrip()); cur = piece.lstrip()
                if ink_w(cur.rstrip(), font_path, px) > width: return None
    if cur.strip(): lines.append(cur.rstrip())
    return lines


def put(a, mask, x, y):
    """검정 글자 얹기 — 알파 16단계"""
    h, w = mask.shape
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(a.shape[1], x + w), min(a.shape[0], y + h)
    m = mask[y0 - y:y1 - y, x0 - x:x1 - x]
    q = (np.round(m / 17) * 17).astype(np.uint8)
    reg = a[y0:y1, x0:x1]
    on = q > 0
    reg[..., 0:3][on] = 0
    reg[..., 3] = np.maximum(reg[..., 3], q)


def put_color(a, mask, x, y, col):
    """색 글자 얹기(빈 바탕 위) — 알파 16단계"""
    h, w = mask.shape
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(a.shape[1], x + w), min(a.shape[0], y + h)
    q = (np.round(mask[y0 - y:y1 - y, x0 - x:x1 - x] / 17) * 17).astype(np.uint8)
    reg = a[y0:y1, x0:x1]; on = q > 0
    reg[..., 0][on], reg[..., 1][on], reg[..., 2][on] = col[0], col[1], col[2]
    reg[..., 3] = np.maximum(reg[..., 3], q)


def crop_ink(m):
    ys, xs = np.nonzero(m > 8)
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def body(a, t, x0, y0, width, y_end, sizes=(15, 14, 13, 12)):
    for px in sizes:
        pitch = px + 6   # 원본 15px 글자·24px 간격보다 조금 좁게(한글이 길어서)
        n = (y_end - y0 - px) // pitch + 1
        ls = wrap(t, F_BODY, px, width)
        if ls and len(ls) <= n: break
    else:
        raise SystemExit('본문 넘침: %s' % t[:30])
    for i, ln in enumerate(ls):
        m = text_mask(ln, F_BODY, px)
        ys, xs = np.nonzero(m > 8)
        # 잉크 위쪽을 줄 칸 위에 맞춤(한글 높이 = px)
        put(a, m[:, xs.min():], x0, y0 + i * pitch - ys.min() + 0)
    return px, len(ls)


def is_blue(a):
    r, g, b, al = [a[..., i].astype(int) for i in range(4)]
    return (b > r + 25) & (al > 30)


def do_item(a, title, text):
    blue = is_blue(a)
    reg = blue[0:88, 113:].copy()
    reg[reg.sum(1) < 3] = False          # 제목 AA 가장자리의 파란 점 하나씩은 부제가 아님
    ys, xs = np.nonzero(reg)
    eng_top = ys.min() if len(ys) else 60
    eb = (ys.min(), ys.max(), xs.min() + 113, xs.max() + 113)
    # 제목 지우기: 사진 오른쪽, 부제 위
    a[0:eng_top - 1, 113:, :] = 0
    # 부제 상자 밖(사진 오른쪽·y<91)도 정리 — 부제 위·아래 남은 제목 찌꺼기
    keep = np.zeros(a.shape[:2], bool); keep[eb[0] - 1:eb[1] + 2, eb[2] - 1:eb[3] + 2] = True
    zone = np.zeros(a.shape[:2], bool); zone[0:91, 113:] = True
    a[zone & ~keep] = 0
    # 본문 지우기
    a[91:, :, :] = 0
    # 제목: 굵게, 사진 오른쪽 x116~210, 부제 위 공간(최대 두 줄)
    avail_w = 210 - 116; top_h = eng_top - 2
    ls = None
    for px in (18, 17, 16, 15):                     # 한 줄에 들어가면 한 줄이 먼저(파이어 박스 두 줄로 쪼개지 않게)
        if ink_w(title, F_BOLD, px) <= avail_w: ls = [title]; break
    if ls is None:
        for px in (18, 17, 16, 15, 14, 13, 12, 11):
            ls = wrap(title, F_BOLD, px, avail_w)
            if ls and len(ls) * (px + 3) - 3 <= top_h - 2: break
        else:
            raise SystemExit('제목 안 들어감: %s' % title)
    lh = px + 3
    y = 2   # 원본처럼 위에서부터
    for i, ln in enumerate(ls):
        m = text_mask(ln, F_BOLD, px); ys, xs = np.nonzero(m > 8)
        put(a, m[:, xs.min():], 116, y + i * lh - ys.min())
    return body(a, text, 1, 96, 203, 255)


def do_word(a, title, text):
    blue = is_blue(a)
    bb = blue[0:64].copy(); bb[bb.sum(1) < 3] = False
    ys, xs = np.nonzero(bb)
    eb = (ys.min(), ys.max(), xs.min(), xs.max())
    a[0:eb[0] - 1] = 0
    a[eb[1] + 2:] = 0
    keep = np.zeros(a.shape[:2], bool); keep[eb[0] - 1:eb[1] + 2, eb[2] - 1:eb[3] + 2] = True
    band = np.zeros(a.shape[:2], bool); band[eb[0] - 1:eb[1] + 2] = True
    a[band & ~keep] = 0
    for px in (20, 19, 18, 17, 16, 15, 14, 13):   # 원본 【】 제목 잉크 높이 21
        if ink_w(title, F_BOLD, px) <= 250: break
    m = crop_ink(text_mask(title, F_BOLD, px))
    put(a, m, (256 - m.shape[1]) // 2, 1 + max(0, (20 - m.shape[0]) // 2))
    return body(a, text, 3, eb[1] + 24, 250, 255)


def preview(pairs, tag):
    cell = 256 * 2
    cols = 2
    for page in range(0, len(pairs), 6):
        chunk = pairs[page:page + 6]
        sheet = Image.new('RGB', (cols * cell + 12, len(chunk) * (cell + 24)), (20, 20, 20))
        d = ImageDraw.Draw(sheet)
        for i, (n, o, k) in enumerate(chunk):
            for j, im in enumerate((o, k)):
                bg = Image.new('RGBA', (256, 256), (236, 222, 180, 255)); bg.alpha_composite(Image.fromarray(im))
                sheet.paste(bg.resize((cell, cell), Image.LANCZOS), (j * (cell + 12), i * (cell + 24) + 22))
            d.text((4, i * (cell + 24) + 4), '%s  (왼쪽 원본 / 오른쪽 한글)' % n, fill=(255, 255, 0), font=ImageFont.truetype(F_REG, 15))
        sheet.save(os.path.join(PV, '%s_%02d.png' % (tag, page // 6)))


def main():
    ko = ko_map()
    src = list(csv.DictReader(open(os.path.join(ROOT, 'data', 'gfx_src.tsv'), encoding='utf-8'), delimiter='\t'))
    imgs = []
    for r in src:
        if r['id'].endswith('_T') and r['그림'].startswith('P_COMT'):
            imgs.append((r['그림'], r['id'][:-2]))
    only = set(sys.argv[1:])
    pairs, log = [], []
    for img, base in imgs:
        if only and img not in only: continue
        o = np.array(Image.open(os.path.join(PNG, img + '.png')).convert('RGBA'))
        a = o.copy()
        t, b = ko[base + '_T'], ko[base + '_B']
        px, n = (do_word if 'TWD' in img else do_item)(a, t, b)
        Image.fromarray(a).save(os.path.join(OUT, img + '.png'))
        pairs.append((img, o, a)); log.append('%s\t%d\t%d' % (img, px, n))
    preview(pairs, 'comt')
    open(os.path.join(ROOT, 'work', 'gfx', 'comt_log.tsv'), 'w', encoding='utf-8').write('그림\t본문px\t줄\n' + '\n'.join(log) + '\n')
    print(len(pairs), '장')


if __name__ == '__main__':
    main()
