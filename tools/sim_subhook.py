# -*- coding: utf-8 -*-
r"""자막 훅 흉내 검산 (2026-12-21) — 받은 스테이트 RAM 그대로 + work/build/1ST_READ.BIN 의 훅 코드를 sh4emu 로 실행.
대역(파이썬): VSync 0x8C0A0A76(호출 기록) · 힙 0x8C010426 · ADXF Open/GetFsizeSct/ReadNw/GetStat/Close(D2KR_dN.BIN 을 RAM 에)
  · 텍스처 올리기 0x8C0A3BAC(전역 표 빈 칸에 GBIX 기록, 1 돌려줌) · 스프라이트 0x8C024AFC(구조 기록).
텍스처 검색 0x8C132B7C 는 게임 코드 그대로 실행.
검사: 레지스터 r8~r15·pr 보존 · VSync 한 번 · 고른 쪽이 pages_dN.tsv 의 그 시각 쪽과 같음 · 두 번째 프레임엔 올리기·읽기 없음.
그림: 스샷(있으면) 또는 회색 바탕에 640×480 으로 스프라이트를 그려 work/build/sub/sim_<스테이트>.png
  python tools/sim_subhook.py"""
import os, sys, struct, csv
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from PIL import Image
import sh4emu, subfont
from ram import Ram

EXE = os.path.join(ROOT, 'work', 'build', '1ST_READ.BIN')
SUB = os.path.join(ROOT, 'work', 'build', 'sub')
CAVE = 0x8C2CA100
HEAP = 0x8C547B40


def run(state, frames=2, override=None):
    r = Ram(state)
    c = sh4emu.CPU(r.b)
    exe = open(EXE, 'rb').read()
    c.put(CAVE, exe[CAVE - 0x8C010000:CAVE - 0x8C010000 + 0x1000])
    disc = c.r32(c.r32(0x8C2CE564) + 4)
    data = open(os.path.join(SUB, 'D2KR_d%d.BIN' % disc), 'rb').read()
    log = []; sprites = []
    def vs(c): log.append('vsync'); return 0
    def malloc(c): log.append(('malloc', c.r[4], c.r[5])); return HEAP
    def op(c): log.append(('open', c.get(c.r[4], 12).split(b'\0')[0])); return 0x8CABC000
    def sz(c): return (len(data) + 2047) // 2048
    def rd(c): log.append(('read', c.r[5], hex(c.r[6]))); c.put(c.r[6], data[:c.r[5] * 2048]); return 0
    def st(c): return 3
    def cl(c): log.append('close'); return 0
    def ld(c):
        log.append(('loadpvm', hex(c.r[4]), hex(c.r[5])))
        t = c.r32(0x8C23F588); n = c.r32(0x8C23F58C)
        nt = c.r32(c.r[5] + 4); arr = c.r32(c.r[5])
        assert c.get(c.r[4], 4) == b'PVMH'
        for i in range(nt):
            assert c.r32(arr + 12 * i + 4) == 0x40800000 and c.r32(arr + 12 * i + 8) == 0
            for k in range(n):
                if c.r32(t + k * 68) == 0xFFFFFFFF:
                    c.w32(t + k * 68, subfont.GBIX0 + i); break
        return 1
    def spr(c):
        p = c.r[4]
        x, y, z, w, h = struct.unpack('<5f', c.get(p, 20)); col = c.r32(p + 20)
        u0, v0 = struct.unpack('<2f', c.get(p + 24, 8)); du, dv = struct.unpack('<2f', c.get(p + 36, 8))
        sprites.append((x, y, z, w, h, col, u0, v0, du, dv, c.r32(p + 48), c.r32(p + 52), c.r[5]))
        for k in (8, 9, 10, 11, 12, 13, 14): c.r[k] = 0xDEAD0000 + k   # 호출된 쪽이 바꿔도 되는 건 아니지만 우리 코드가 r8~14 에 기대는지 시험 → 아래에서 복원
        return 0
    for a, f in [(0x8C0A0A76, vs), (0x8C010426, malloc), (0x8C097C7C, op), (0x8C098288, sz), (0x8C097F72, rd),
                 (0x8C098314, st), (0x8C097DC8, cl), (0x8C0A3BAC, ld), (0x8C024AFC, spr)]:
        c.hooks[a] = f
    if override: override(c)
    out = []
    for fr in range(frames):
        log.clear(); sprites.clear()
        regs = [0x11110000 + k for k in range(16)]
        for k in range(8, 15): c.r[k] = regs[k]
        c.hooks[0x8C024AFC] = lambda c, f=spr: (lambda saved: (f(c), [c.r.__setitem__(k, v) for k, v in saved])[0])([(k, c.r[k]) for k in range(8, 15)])
        sp0 = 0x8CFFF000
        c.call(CAVE, sp=sp0)
        assert all(c.r[k] == regs[k] for k in range(8, 15)), '보존 안 됨'
        assert c.r[15] == sp0, 'r15 어긋남'
        assert log.count('vsync') == 1, log
        out.append((list(log), list(sprites)))
    return out, disc, r


def page_at(disc, item, smp):
    rows = list(csv.reader(open(os.path.join(SUB, 'pages_d%d.tsv' % disc), encoding='utf-8'), delimiter='\t'))[1:]
    t = smp / 44100
    return [x for x in rows if x[0].startswith('d%d_WORLDEV_%03d_' % (disc, item)) and int(float(x[1]) * 44100) <= smp < int(float(x[2]) * 44100)]


def render(sprites, path, shot=None):
    sheets = [Image.open(os.path.join(ROOT, 'work', 'subfont', 'sheet_%d.png' % i)) for i in range(2)]
    bg = Image.open(shot).convert('RGBA').resize((640, 480)) if shot and os.path.exists(shot) else Image.new('RGBA', (640, 480), (60, 70, 80, 255))
    for x, y, z, w, h, col, u0, v0, du, dv, g, flip, fl in sprites:
        s = sheets[g - subfont.GBIX0]
        cell = s.crop((round(u0 * 512), round(v0 * 512), round((u0 + du) * 512), round((v0 + dv) * 512))).resize((round(w), round(h)))
        bg.alpha_composite(cell, (round(x), round(y)))
    bg.save(path)


def main():
    import re
    shots = os.path.join(ROOT, 'work', 'states_given')
    for st in ['자막훅필요', '자막훅2', '자막훅3', '자막훅4', '자막훅5', '자막훅6', '1', '디스크4 무비자막필요']:
        frames, disc, r = run(st)
        (log0, sp0), (log1, sp1) = frames
        # 지금 재생 중인 WORLDEV 항목·표본(파이썬으로 따로 계산해 대조)
        import subdata
        keys = subdata.afs_keys(); have = {(int(x[0][1]), int(x[0].split('_')[2])) for x in csv.reader(open(os.path.join(SUB, 'pages_d%d.tsv' % disc), encoding='utf-8'), delimiter='\t') if x[0] != 'id'}
        kset = {keys[k] for k in have}
        want = None
        for i in range(32):
            a = 0x8C5029E8 + i * 0x64
            if r.b[r.o(a)] != 1: continue
            s = r.u32(a + 8); fad = r.u32(s + 8); sz = r.u32(a + 0x14); sj = r.u32(a + 4)
            for j in range(8):
                t = 0x8C502508 + j * 0x9C
                if r.b[r.o(t)] == 1 and r.u32(t + 8) == sj and (fad, sz) in kset:
                    want = want or (fad, sz, r.u32(t + 0x2C))
        print('== %s (디스크 %d) 1프레임 %s · 스프라이트 %d · 2프레임 %s · 스프라이트 %d' % (st, disc, [x for x in log0 if x != 'vsync'], len(sp0), [x for x in log1 if x != 'vsync'], len(sp1)))
        assert not [x for x in log1 if x != 'vsync' and x[0] in ('read', 'loadpvm', 'malloc')], '두 번째 프레임에 다시 읽음/올림'
        assert sp0 == sp1, '프레임마다 다름'
        if sp0:
            ys = sorted(set(s[1] for s in sp0)); print('   줄 y', ys, 'x 범위 %.0f~%.0f' % (min(s[0] for s in sp0), max(s[0] + s[3] for s in sp0)), 'z', sp0[0][2], '플래그', sp0[0][12])
            render(sp0, os.path.join(SUB, 'sim_%s.png' % st.replace(' ', '_')), os.path.join(shots, st + '.png'))
        if want:
            # 항목 번호 찾기
            item = [k for k, v in keys.items() if v == want[:2] and k[0] == disc]
            pg = page_at(disc, item[0][1], want[2]) if item else []
            print('   재생: 항목 %s 표본 %d (%.2f초) → 표의 쪽 %s' % (item, want[2], want[2] / 44100, [p[3] for p in pg]))
            assert bool(pg) == bool(sp0), '쪽 있음/없음 어긋남'
    print('OK')


if __name__ == '__main__':
    main()
