r"""그림 한글판을 원본과 같은 PVR 형식으로 인코딩해 원본 묶음(PVR·PVM) 안 제자리에 끼움 (2026-12-21)
- 원본: work/gfx/orig/<이름>(디스크마다 다르면 <이름>__dN.<확장자>), 디스크별 사본 = work/gfx/orig_index.tsv(디스크·ISO 이름·저장 이름·md5)
- 한글 PNG: work/gfx/ko/…(렌더러들), 키보드 단추 work/kbd/new/00N.png
- 인코딩: PyPVR(원본 픽셀 형식·텍스처 형식 그대로, VQ 는 -vqa1). 뒤집지 않음(왕복 시험 차이 0).
- 끼우기: 원본 GBIX·PVM 머리는 그대로, PVRT 덩어리(머리 16 B + 데이터)만 같은 길이로 교체 — 길이 다르면 실패.
- 검산: 끼운 결과를 PyPVR 로 다시 풀어 한글 PNG 와 평균 차이, 안 바꾼 텍스처는 원본과 바이트 같음.
결과 work/build/gfx/d<n>/<ISO 이름>, 인코딩 캐시 work/build/gfx_enc/
python tools/gfx_build.py"""
import os, sys, csv, struct, glob, shutil, subprocess, tempfile, hashlib
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, 'work', 'gfx', 'orig')
KO = os.path.join(ROOT, 'work', 'gfx', 'ko')
OUT = os.path.join(ROOT, 'work', 'build', 'gfx')
ENC = os.path.join(ROOT, 'work', 'build', 'gfx_enc')
PYPVR = r'C:\claude\utils\dreamcast\PyPVR\pypvr.py'
PXF = {0: '1555', 1: '565', 2: '4444', 3: 'yuv422'}
TEXF = {0x1: 'tw', 0x3: 'vq', 0x9: 're', 0xD: 'twre'}


def jobs():
    """(저장 이름, 텍스처 순번, 한글 PNG)"""
    j = []
    for p in sorted(glob.glob(os.path.join(KO, 'P_COMT*.png'))):
        n = os.path.basename(p)[:-4]
        j.append((n + '.PVR', 0, p))
    k = lambda *a: os.path.join(KO, *a)
    for i in (1, 7, 8, 10): j.append(('P_SUBST02.PVM', i, k('P_SUBST02', '%03d.png' % i)))
    for i in (2, 3): j.append(('P_SUBST02.PVM', i, os.path.join(ROOT, 'work', 'kbd', 'new', '%03d.png' % i)))
    for i in (6, 7): j.append(('TITLELOAD.PVM', i, k('TITLELOAD', '%03d.png' % i)))
    for c in 'ABCD': j.append(('Q_ITEMNAMEW%s.PVM' % c, 1, k('Q_ITEMNAMEWA', '001.png')))
    j.append(('P_SUBST01.PVM', 36, k('P_SUBST01', '036.png')))
    for d in (2, 3, 4): j.append(('P_SUBST01__d%d.PVM' % d, 37, k('P_SUBST01__d%d' % d, '037.png')))
    j.append(('P_SUBSTAT.PVM', 25, k('P_SUBSTAT', '025.png')))
    for i in (2, 3, 4, 5): j.append(('Q_DISCCHANGE.PVM', i, k('Q_DISCCHANGE', '%03d.png' % i)))
    for i in range(5): j.append(('Q_I31PROBLEM.PVM', i, k('Q_I31PROBLEM', '%03d.png' % i)))
    j.append(('ZWARNING.PVR', 0, k('ZWARNING.png')))
    return j


def pvrt_blocks(d):
    """PVM/PVR 안 PVRT 덩어리 (시작, 끝) 순서대로"""
    out, i = [], 0
    while True:
        i = d.find(b'PVRT', i)
        if i < 0: return out
        sz = struct.unpack_from('<I', d, i + 4)[0]
        out.append((i, i + 8 + sz)); i += 8 + sz


def encode(png, px, df, w, h):
    key = hashlib.sha1(open(png, 'rb').read() + bytes([px, df])).hexdigest()[:16]
    cp = os.path.join(ENC, key + '.pvrt')
    if os.path.exists(cp): return open(cp, 'rb').read()
    td = tempfile.mkdtemp(prefix='d2enc')
    try:
        im = Image.open(png).convert('RGBA')
        assert im.size == (w, h), (png, im.size, (w, h))
        src = os.path.join(td, 'a.png'); im.save(src)
        args = [sys.executable, PYPVR, src, '-' + PXF[px], '-' + TEXF[df], '-o', td, '-silent', '-nopvp']
        if TEXF[df] == 'vq': args.append('-vqa1')
        r = subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace')
        outs = glob.glob(os.path.join(td, '*.pvr')) + glob.glob(os.path.join(td, '*.PVR'))
        if not outs: raise RuntimeError('PyPVR 실패: ' + (r.stdout + r.stderr)[-300:])
        d = open(outs[0], 'rb').read(); i = d.find(b'PVRT')
        blk = d[i:]
        os.makedirs(ENC, exist_ok=True); open(cp, 'wb').write(blk)
        return blk
    finally:
        shutil.rmtree(td, ignore_errors=True)


def decode_block(blk):
    td = tempfile.mkdtemp(prefix='d2dec')
    try:
        p = os.path.join(td, 'a.pvr'); open(p, 'wb').write(blk)
        subprocess.run([sys.executable, PYPVR, p, '-o', td, '-silent', '-nopvp'], capture_output=True)
        return np.array(Image.open(glob.glob(os.path.join(td, '*.png'))[0]).convert('RGBA')).astype(int)
    finally:
        shutil.rmtree(td, ignore_errors=True)


def main():
    idx = list(csv.reader(open(os.path.join(ROOT, 'work', 'gfx', 'orig_index.tsv'), encoding='utf-8'), delimiter='\t'))
    by_store = {}
    for disc, iso, store, md5 in idx: by_store.setdefault(store, []).append((int(disc), iso))
    built = {}
    log = []
    for store, ti, png in jobs():
        if store not in built: built[store] = bytearray(open(os.path.join(ORIG, store), 'rb').read())
        d = built[store]
        bl = pvrt_blocks(bytes(d))
        a, b = bl[ti]
        px, df = d[a + 8], d[a + 9]; w, h = struct.unpack_from('<HH', d, a + 12)
        new = encode(png, px, df, w, h)
        if len(new) > b - a or (b - a) - len(new) > 64:
            raise SystemExit('길이 다름 %s #%d %d≠%d' % (store, ti, len(new), b - a))
        if len(new) < b - a:   # 원본은 데이터 뒤 채움(16 B 등)이 PVRT 크기에 들어 있음 → 크기 칸·끝 채움은 원본 그대로
            new = new[:4] + bytes(d[a + 4:a + 8]) + new[8:] + bytes(d[a + len(new):b])
        d[a:b] = new
        dec = decode_block(new); ko = np.array(Image.open(png).convert('RGBA')).astype(int)
        diff = np.abs(dec - ko)[..., :3][ko[..., 3] > 0].mean() if (ko[..., 3] > 0).any() else 0
        log.append('%s\t%d\t%s\t%s\t%.2f' % (store, ti, PXF[px], TEXF[df], diff))
        print(store, ti, PXF[px], TEXF[df], '평균차 %.2f' % diff, flush=True)
    # 안 바꾼 텍스처 바이트 같음 검산 + 디스크별로 쓰기
    changed = {}
    for store, ti, _ in jobs(): changed.setdefault(store, set()).add(ti)
    for store, d in built.items():
        o = open(os.path.join(ORIG, store), 'rb').read()
        bo, bn = pvrt_blocks(o), pvrt_blocks(bytes(d))
        assert len(bo) == len(bn) and len(o) == len(d)
        for t, ((a, b), (c, e)) in enumerate(zip(bo, bn)):
            if t not in changed[store]: assert o[a:b] == bytes(d[c:e]), (store, t)
        # 덩어리 밖(PVM 머리·GBIX) 같음
        mask = bytearray(len(o))
        for t in changed[store]:
            a, b = bo[t]; mask[a:b] = b'\x01' * (b - a)
        assert all(o[i] == d[i] for i in range(len(o)) if not mask[i]), store
        for disc, iso in by_store.get(store, []):
            p = os.path.join(OUT, 'd%d' % disc, iso); os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'wb').write(bytes(d))
    open(os.path.join(ROOT, 'work', 'build', 'gfx_build_log.tsv'), 'w', encoding='utf-8').write('묶음\t순번\t픽셀\t형식\t평균차\n' + '\n'.join(log) + '\n')
    print('묶음', len(built), '텍스처', len(log), '· 디스크별 파일', sum(len(by_store.get(s, [])) for s in built))


if __name__ == '__main__':
    main()
