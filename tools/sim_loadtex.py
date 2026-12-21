# -*- coding: utf-8 -*-
r"""글꼴 PVM 을 게임 텍스처 올리기 0x8C0A3BAC 로 «그대로» 흉내 실행 (2026-12-21).
RAM = 스테이트, VRAM(0x04/0x05/0x06/0x07xxxxxx)·하드웨어 레지스터·SQ(0xE0…) 는 빈 메모리로 받아 줌. pref·ocb* 는 아무것도 안 함.
검사: 돌려준 값 1 · 전역 표에 GBIX0+i 생김 · 그 칸의 VRAM 주소 범위에 우리 PVR 자료가 그대로 써졌는지(가능하면).
  python tools/sim_loadtex.py [스테이트]"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import sh4emu, subfont
from ram import Ram

class Mem2(sh4emu.Mem):
    def __init__(self, b):
        super().__init__(b); self.io = {}
    def _io(self, a): return a & 0xFFFFFFFF
def install():
    orig_t = sh4emu._t
    IO = {}
    def r(a):
        a &= 0xFFFFFFFF
        p = a & 0x1FFFFFFF
        if a >= 0xE0000000 or not (0x0C000000 <= p < 0x0D000000): return None
        return p - 0x0C000000
    return IO, r

# pref/ocbwb/ocbp/ocbi = 0x0n83/0x0nB3/0x0nA3/0x0n93
old = sh4emu.decode
def dec(w, pc):
    if w & 0xF00F == 0x0003 and (w & 0xF0) in (0x80, 0x90, 0xA0, 0xB0): return lambda c: None
    n = (w >> 8) & 15
    if w & 0xF0FF == 0x0002:                      # stc sr,Rn
        def f(c): c.r[n] = getattr(c, 'sr', 0x600000F0) & 0xFFFFFFFF
        return f
    if w & 0xF0FF == 0x400E:                      # ldc Rm,sr
        def f(c): c.sr = c.r[n]
        return f
    if w & 0xF0FF == 0x0012:                      # stc gbr,Rn
        def f(c): c.r[n] = c.gbr
        return f
    return old(w, pc)
sh4emu.decode = dec


def main():
    st = sys.argv[1] if len(sys.argv) > 1 else '자막훅필요'
    R = Ram(st)
    io = {}
    def _t(a):
        a &= 0xFFFFFFFF; p = a & 0x1FFFFFFF
        if a < 0xE0000000 and 0x0C000000 <= p < 0x0D000000: return p - 0x0C000000
        raise KeyError(a)
    class M:
        def __init__(s, b): s.b = bytearray(b)
        def __getitem__(s, a):
            try: return s.b[_t(a)]
            except KeyError: return io.get(a & 0xFFFFFFFF, 0)
        def __setitem__(s, a, v):
            try: s.b[_t(a)] = v
            except KeyError: io[a & 0xFFFFFFFF] = v & 0xFF
    c = sh4emu.CPU(R.b); c.m = M(R.b)
    def r8(a):
        try: return c.m.b[_t(a)]
        except KeyError: return io.get(a & 0xFFFFFFFF, 0)
    def rn(a, n):
        return int.from_bytes(bytes(r8(a + i) for i in range(n)), 'little')
    def wn(a, v, n):
        for i in range(n): c.m[a + i] = (v >> (8 * i)) & 0xFF
    c.r8 = r8; c.r16 = lambda a: rn(a, 2); c.r32 = lambda a: rn(a, 4)
    c.w8 = lambda a, v: wn(a, v, 1); c.w16 = lambda a, v: wn(a, v, 2); c.w32 = lambda a, v: wn(a, v, 4)
    data = open(os.path.join(ROOT, 'work', 'build', 'sub', 'D2KR_d1.BIN'), 'rb').read()
    BUF = 0x8C547B40
    c.put(BUF, data)
    pvm = BUF + struct.unpack_from('<I', data, 24)[0]
    # texlist (훅과 같은 꼴) 을 BUF 앞 빈 힙에 만들어 둠
    TL = 0x8C5B0000 - 0x200
    nt = 2
    c.w32(TL, TL + 8); c.w32(TL + 4, nt)
    for i in range(nt):
        c.w32(TL + 8 + 12 * i, TL + 0x80 + 28 * i); c.w32(TL + 12 + 12 * i, 0x40800000); c.w32(TL + 16 + 12 * i, 0)
    calls = {}
    def trace(a):
        def f(c): calls[a] = calls.get(a, 0) + 1
        return f
    r0 = c.call(0x8C0A3BAC, (pvm, TL), limit=20_000_000)
    t = c.r32(0x8C23F588); n = c.r32(0x8C23F58C)
    found = []
    for k in range(n):
        g = c.r32(t + 68 * k)
        if g in (subfont.GBIX0, subfont.GBIX0 + 1):
            e = [c.r32(t + 68 * k + 4 * j) for j in range(17)]
            found.append((k, e))
    print('돌려준 값', r0, '· 명령', c.steps, '· IO 쓰기 바이트', len(io))
    for k, e in found:
        print(' 칸 %d: %s' % (k, ' '.join('%08X' % x for x in e)))
    print(' texlist:', [hex(c.r32(TL + 8 + 12 * i + 8)) for i in range(nt)], '이름', [bytes(c.get(TL + 0x80 + 28 * i, 12)) for i in range(nt)])
    # VRAM 에 쓴 자료 대조: 칸 +0x34 = VRAM 주소, +0x2C = 크기
    for k, e in found:
        va = e[13]; sz = e[11]
        got = bytes(io.get((0xA5000000 + va + i) & 0xFFFFFFFF, io.get((0xA4000000 + va + i) & 0xFFFFFFFF, 0)) for i in range(min(sz, 4096)))
        i = data.find(b'PVRT', struct.unpack_from('<I', data, 24)[0] + 8 + 0x10820 * (e[0] - subfont.GBIX0))
        want = data[i + 16:i + 16 + len(got)]
        print(' GBIX %X VRAM %06X 크기 %X 앞 4KB 같음 %s (쓴 곳 예 %s)' % (e[0], va, sz, got == want, sorted(io)[:2] and ['%08X' % sorted(io)[0], '%08X' % sorted(io)[-1]]))



def full(st='자막훅필요'):
    """훅 전체: ADXF·힙·VSync 만 대역, 텍스처 검색·올리기·스프라이트(0x8C024AFC→0x8C0AD454 SQ 쓰기)는 게임 코드 그대로."""
    R = Ram(st); io = {}
    def _t(a):
        a &= 0xFFFFFFFF; p = a & 0x1FFFFFFF
        if a < 0xE0000000 and 0x0C000000 <= p < 0x0D000000: return p - 0x0C000000
        raise KeyError(a)
    class M:
        def __init__(s, b): s.b = bytearray(b)
        def __getitem__(s, a):
            try: return s.b[_t(a)]
            except KeyError: return io.get(a & 0xFFFFFFFF, 0)
        def __setitem__(s, a, v):
            try: s.b[_t(a)] = v
            except KeyError: io[a & 0xFFFFFFFF] = v & 0xFF
    c = sh4emu.CPU(R.b); c.m = M(R.b)
    def r8(a):
        try: return c.m.b[_t(a)]
        except KeyError: return io.get(a & 0xFFFFFFFF, 0)
    rn = lambda a, n: int.from_bytes(bytes(r8(a + i) for i in range(n)), 'little')
    def wn(a, v, n):
        for i in range(n): c.m[a + i] = (v >> (8 * i)) & 0xFF
    c.r8 = r8; c.r16 = lambda a: rn(a, 2); c.r32 = lambda a: rn(a, 4)
    c.w8 = lambda a, v: wn(a, v, 1); c.w16 = lambda a, v: wn(a, v, 2); c.w32 = lambda a, v: wn(a, v, 4)
    exe = open(os.path.join(ROOT, 'work', 'build', '1ST_READ.BIN'), 'rb').read()
    CAVE = 0x8C2CA100; c.put(CAVE, exe[CAVE - 0x8C010000:CAVE - 0x8C010000 + 0x400])
    data = open(os.path.join(ROOT, 'work', 'build', 'sub', 'D2KR_d1.BIN'), 'rb').read()
    log = []
    c.hooks[0x8C0A0A76] = lambda c: log.append('vsync') or 0
    c.hooks[0x8C010426] = lambda c: 0x8C547B40
    c.hooks[0x8C097C7C] = lambda c: 0x8CABC000
    c.hooks[0x8C098288] = lambda c: (len(data) + 2047) // 2048
    c.hooks[0x8C097F72] = lambda c: c.put(c.r[6], data[:c.r[5] * 2048]) or 0
    c.hooks[0x8C098314] = lambda c: 3
    c.hooks[0x8C097DC8] = lambda c: 0
    nspr = [0]
    orig = 0x8C024AFC
    for fr in range(2):
        io.clear(); s0 = c.steps
        c.call(CAVE, limit=50_000_000)
        sq = sorted(a for a in io if a >= 0xE0000000)
        print('프레임 %d: 명령 %d · VSync %d · SQ 쓰기 %d B · VRAM 쓰기 %d B' % (fr, c.steps - s0, log.count('vsync'), len(sq), sum(1 for a in io if (a & 0x1FFFFFFF) >> 24 in (4, 5))))
        # SQ 32B 묶음 중 꼭짓점(머리 0xE0/0xF0…)의 x,y 읽기
        pts = []
        for a in range(0xE0000000, 0xE0000040, 4): pass
        log.clear()



if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'full':
        for st in sys.argv[2:] or ['자막훅필요']: full(st)
    else:
        main()
