r"""D2 GD-ROM 빌드 (2026-12-21) — 바뀐 파일을 원본과 같은 LBA 에 제자리로(모두 원본과 같은 크기) 쓰고 섹터 EDC/ECC 새로.
원본 = D: (tools/gdi.py ROMS, 읽기만). 바뀐 파일:
  · 그림 work/build/gfx/d<n>/<ISO 이름>  (tools/gfx_build.py)
  · 동영상 work/build/movie/<이름>.SFD   (tools/moviesub.py) — 그 디스크에 같은 이름이 있을 때만
  · 1ST_READ.BIN work/build/1ST_READ.BIN (tools/subhook.py, 장면 대사 자막 훅 — 같은 크기)
새 파일(2026-12-21): D2KR.BIN = work/build/sub/D2KR_d<n>.BIN 을 LBA 45100(루트 디렉터리 뒤 빈 섹터, 네 장 모두 0 확인)에 쓰고
  루트 디렉터리에 기록 하나를 ISO 이름순 자리에 끼워 섹터를 다시 채움(섹터 수가 늘면 멈춤).
쓰기: OUT/d<n>/ 에 Track 3 사본을 만들어 고치고(Track 1·2·cue 는 원본 그대로라 복사 안 함), 끝에 바뀐 파일 전부 되읽기 비교 +
      바꾸지 않은 섹터 표본이 원본과 같은지 검산.
  python tools/discbuild.py            → 계획만
  python tools/discbuild.py --write    → work/build/disc/d<n>/Track3.bin
"""
import os, sys, glob, shutil, struct, hashlib, importlib.util, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from gdi import Disc, SEC, HDR, USER
_sp = importlib.util.spec_from_file_location('cdmode1', r'C:\claude\project\anearth-kr-patch\tools\cdmode1.py')
cdmode1 = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(cdmode1)
OUT = os.path.join(ROOT, 'work', 'build', 'disc')


NEW_LBA = 45100


def _key(name):
    """ISO9660 이름 정렬 열쇠: 이름·확장자를 따로 공백 채워 비교"""
    b = name.split(b';')[0]
    nm, _, ext = b.partition(b'.')
    return (nm.ljust(32, b' '), ext.ljust(8, b' '))


def newfile_writes(n, dc):
    """D2KR.BIN 자료 섹터 + 다시 채운 루트 디렉터리 섹터 → [(lba, 2048B 덩어리…)]"""
    data = open(os.path.join(ROOT, 'work', 'build', 'sub', 'D2KR_d%d.BIN' % n), 'rb').read()
    nsec = (len(data) + USER - 1) // USER
    assert not any(dc.read(NEW_LBA, nsec * USER)), '새 파일 자리가 비어 있지 않음'
    assert all(not (l < NEW_LBA + nsec and NEW_LBA < l + (sz + USER - 1) // USER) for _, l, sz in dc.files()), '파일과 겹침'
    pvd = dc.read(45016, 2048); root = pvd[156:190]
    rl = struct.unpack('<I', root[2:6])[0]; rs = struct.unpack('<I', root[10:14])[0]
    d = dc.read(rl, rs)
    recs = []; i = 0
    while i < len(d):
        L = d[i]
        if L == 0: i = (i // 2048 + 1) * 2048; continue
        recs.append(d[i:i + L]); i += L
    name = b'D2KR.BIN;1'
    assert not any(r[33:33 + r[32]] == name for r in recs), '이미 있음'
    tpl = recs[2]                                            # 날짜 등은 첫 파일 기록에서
    L = 33 + len(name); L += L & 1
    r = bytearray(L); r[0] = L
    r[2:10] = struct.pack('<I', NEW_LBA) + struct.pack('>I', NEW_LBA)
    r[10:18] = struct.pack('<I', len(data)) + struct.pack('>I', len(data))
    r[18:25] = tpl[18:25]; r[25] = 0; r[28:32] = struct.pack('<H', 1) + struct.pack('>H', 1)
    r[32] = len(name); r[33:33 + len(name)] = name
    pos = next((k for k in range(2, len(recs)) if _key(recs[k][33:33 + recs[k][32]]) > _key(name)), len(recs))
    recs.insert(pos, bytes(r))
    out = bytearray(); cur = bytearray()
    for rec in recs:
        if len(cur) + len(rec) > 2048: out += cur.ljust(2048, b'\0'); cur = bytearray()
        cur += rec
    out += cur.ljust(2048, b'\0')
    assert len(out) <= rs, '루트 디렉터리 섹터가 늘어남 %d > %d' % (len(out), rs)
    out = out.ljust(rs, b'\0')
    writes = [(rl, bytes(out))]
    writes.append((NEW_LBA, data + b'\0' * (nsec * USER - len(data))))
    return writes, pos, len(recs)


def changes(n, dc):
    fl = {p.upper(): (p, lba, size) for p, lba, size in dc.files()}
    ch = [('/1ST_READ.BIN', os.path.join(ROOT, 'work', 'build', '1ST_READ.BIN'))]
    for f in sorted(glob.glob(os.path.join(ROOT, 'work', 'build', 'gfx', 'd%d' % n, '*'))):
        ch.append(('/' + os.path.basename(f).upper(), f))
    for f in sorted(glob.glob(os.path.join(ROOT, 'work', 'build', 'movie', '*.SFD'))):
        k = '/' + os.path.basename(f).upper()
        if k in fl: ch.append((k, f))
    out = []
    for k, f in ch:
        if k not in fl: raise SystemExit('⛔ 디스크 %d 에 없는 파일 %s' % (n, k))
        p, lba, size = fl[k]
        d = open(f, 'rb').read()
        if len(d) != size: raise SystemExit('⛔ 크기 다름 %s %d≠%d' % (k, len(d), size))
        if d == dc.read(lba, size): continue          # 원본과 같으면 건너뜀
        out.append((p, lba, size, d))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
    for n in [int(x) for x in os.environ.get('DISCS', '1234')]:
        dc = Disc(n); ch = changes(n, dc)
        t3 = dc.track_of(45016)
        nw, pos, nrec = newfile_writes(n, dc)
        print('디스크 %d: 바뀐 파일 %d개 · %d 섹터 · 새 D2KR.BIN %d B @LBA %d (루트 기록 %d번째/%d)' % (n, len(ch), sum((s + USER - 1) // USER for _, _, s, _ in ch), len(nw[1][1]), NEW_LBA, pos, nrec), flush=True)
        for lba, blob in nw: ch.append(('<LBA %d>' % lba, lba, len(blob), blob))
        if not a.write: continue
        od = os.path.join(OUT, 'd%d' % n); os.makedirs(od, exist_ok=True)
        dst = os.path.join(od, os.path.basename(t3.path))
        shutil.copyfile(t3.path, dst)
        touched = set()
        with open(dst, 'r+b') as f:
            for p, lba, size, d in ch:
                nsec = (size + USER - 1) // USER
                for k in range(nsec):
                    pos = (lba + k - t3.start_lba + t3.skip) * SEC
                    f.seek(pos); raw = bytearray(f.read(SEC))
                    chunk = d[k * USER:(k + 1) * USER]
                    raw[HDR:HDR + len(chunk)] = chunk                 # 마지막 섹터 나머지는 원본 그대로
                    cdmode1.fix(raw)
                    f.seek(pos); f.write(raw); touched.add(lba + k)
        # 되읽기 검산
        o = open(t3.path, 'rb'); w = open(dst, 'rb')
        for p, lba, size, d in ch:
            w.seek((lba - t3.start_lba + t3.skip) * SEC); raw = w.read(((size + USER - 1) // USER) * SEC)
            got = b''.join(raw[i * SEC + HDR:i * SEC + HDR + USER] for i in range(len(raw) // SEC))[:size]
            assert got == d, ('되읽기 다름', p)
        import random; random.seed(n); bad = 0
        tot = os.path.getsize(t3.path) // SEC
        for s in random.sample(range(tot), 3000):
            if s + t3.start_lba - t3.skip in touched: continue
            o.seek(s * SEC); w.seek(s * SEC)
            if o.read(SEC) != w.read(SEC): bad += 1
        assert bad == 0, ('안 바꾼 섹터가 달라짐', bad)
        assert os.path.getsize(dst) == os.path.getsize(t3.path)
        print('   → %s · 되읽기 %d 파일 같음 · 안 바꾼 섹터 표본 3000 같음' % (dst, len(ch)), flush=True)


if __name__ == '__main__':
    main()
