# -*- coding: utf-8 -*-
"""D2(D の食卓 2, DC 일판 4장) GD-ROM cue/bin 판독 유틸 — 읽기 전용.
(2026-12-21 쉔무 II tools/gdi.py 에서 옮김 + ISO9660 목록 추가)
원본 = D:\\hospi\\My Documents\\한글패치\\DC\\dc\\ (읽기만). F: 는 설치 자리라 빌더 입력으로 쓰지 않는다.
python gdi.py <디스크번호>  → 파일 목록 출력"""
import os, glob, sys, struct

SEC, HDR, USER = 2352, 16, 2048
ROMS = r"D:\hospi\My Documents\한글패치\DC\dc"
def disc_dir(n):
    return os.path.join(ROMS, "D2 - D no Shokutaku 2 (Japan) (Disc %d)" % n)

def _bcd(b): return (b >> 4) * 10 + (b & 15)
SYNC = b'\x00' + b'\xff' * 10 + b'\x00'

class Track:
    def __init__(self, path, num):
        self.num, self.path = num, path
        self.f = open(path, 'rb')
        n = os.path.getsize(path) // SEC
        self.start_lba = None
        for i in range(min(n, 400)):
            self.f.seek(i * SEC); r = self.f.read(16)
            if r[:12] == SYNC and r[15] in (1, 2):
                self.skip = i
                self.start_lba = _bcd(r[12]) * 4500 + _bcd(r[13]) * 75 + _bcd(r[14]) - 150
                break
        if self.start_lba is not None:
            self.sectors = n - self.skip
    def user(self, lba, count=1):
        self.f.seek((lba - self.start_lba + self.skip) * SEC)
        d = self.f.read(count * SEC)
        return b''.join(d[i*SEC+HDR:i*SEC+HDR+USER] for i in range(count))
    def contains(self, lba):
        return self.start_lba <= lba < self.start_lba + self.sectors

class Disc:
    def __init__(self, n=1):
        self.n = n
        paths = sorted(glob.glob(os.path.join(disc_dir(n), "*(Track *).bin")),
                       key=lambda p: int(p.rsplit('Track ', 1)[1].split(')')[0]))
        self.tracks = []
        for p in paths:
            t = Track(p, int(p.rsplit('Track ', 1)[1].split(')')[0]))
            if t.start_lba is not None: self.tracks.append(t)
    def track_of(self, lba):
        for t in self.tracks:
            if t.contains(lba): return t
        raise KeyError("LBA %d 는 어떤 데이터 트랙에도 없다" % lba)
    def read(self, lba, nbytes):
        t = self.track_of(lba)
        n = (nbytes + USER - 1) // USER
        if n > t.start_lba + t.sectors - lba:
            raise ValueError("LBA %d 에서 %d 섹터 요청, 트랙%d 넘침" % (lba, n, t.num))
        return t.user(lba, n)[:nbytes]

    # ---- ISO9660 (트랙 3 의 PVD = LBA 45016) ----
    def files(self):
        pvd = self.read(45016, 2048)
        assert pvd[1:6] == b'CD001', pvd[:8]
        root = pvd[156:156+34]
        out = []
        def walk(lba, size, path):
            d = self.read(lba, size)
            i = 0
            while i < len(d):
                L = d[i]
                if L == 0:
                    i = (i // 2048 + 1) * 2048; continue
                e = d[i:i+L]
                elba = struct.unpack('<I', e[2:6])[0]; esz = struct.unpack('<I', e[10:14])[0]
                fl = e[25]; nl = e[32]; name = e[33:33+nl]
                i += L
                if name in (b'\x00', b'\x01'): continue
                nm = name.decode('ascii', 'replace').split(';')[0]
                p = path + '/' + nm
                if fl & 2: walk(elba, esz, p)
                else: out.append((p, elba, esz))
        walk(struct.unpack('<I', root[2:6])[0], struct.unpack('<I', root[10:14])[0], '')
        return out

if __name__ == '__main__':
    d = Disc(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
    for t in d.tracks: print('# track%d start_lba=%d skip=%d sectors=%d' % (t.num, t.start_lba, t.skip, t.sectors))
    for p, l, s in d.files(): print('%-40s %8d %10d' % (p, l, s))
