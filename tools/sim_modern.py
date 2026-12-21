# -*- coding: utf-8 -*-
"""모던 컨트롤 훅 흉내 검산 (2026-12-21): 받은 스테이트(mc1~4)에 tools/modern.py 코드를 올려 mc_hook 실행.
기대값 = 파이썬으로 같은 공식 계산(정확한 atan2) — 회전 오차 ≤ 0.5°, 방향 비트 = 위만, 게이트 밖이면 아무것도 안 바뀜."""
import os, sys, struct, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sh4emu, modern
from ram import Ram
PAD = 0x8C4DEC48

def run(state, stick=None, handler=None):
    r = Ram(state); c = sh4emu.CPU(r.b)
    exe = bytearray(open(os.path.join(os.path.dirname(HERE), 'work', '1ST_READ_d1.bin'), 'rb').read())
    code, L = modern.apply(exe); c.put(modern.CAVE2, bytes(code))
    called = []
    c.hooks[modern.ORIG] = lambda c: called.append(1) or 0
    obj = c.r32(c.r32(0x8C2CE104) + c.r32(0x8C4DEC40) * 8)
    if handler: c.w32(obj, handler)
    if stick is not None:
        c.w16(PAD + 0x1C, stick[0] & 0xFFFF); c.w16(PAD + 0x1E, stick[1] & 0xFFFF)
        c.w32(PAD + 8, 0x40 if stick[0] < -32 else 0); c.w32(PAD + 16, 0)
    sx = struct.unpack('<h', bytes(c.get(PAD + 0x1C, 2)))[0]; sy = struct.unpack('<h', bytes(c.get(PAD + 0x1E, 2)))[0]
    rot0 = struct.unpack('<f', c.get(obj + 0x164, 4))[0]
    before = c.get(PAD, 0x34)
    for k in range(8, 15): c.r[k] = 0x12340000 + k
    c.call(L['mc_hook'])
    assert called == [1], '원래 함수로 안 감'
    assert all(c.r[k] == 0x12340000 + k for k in range(8, 15)), 'r8~r14 바뀜'
    rot1 = struct.unpack('<f', c.get(obj + 0x164, 4))[0]
    cam = struct.unpack('<i', c.get(0x8C3A3E18, 4))[0] * 360 / 65536
    want = None
    if sx * sx + sy * sy >= 1024 and c.r32(obj) in (modern.IDLE, modern.WALK) or (handler is None and False):
        pass
    return dict(sx=sx, sy=sy, rot0=rot0, rot1=rot1, cam=cam, on=c.r32(PAD + 8), press=c.r32(PAD + 16),
                ax=struct.unpack('<h', bytes(c.get(PAD + 0x1C, 2)))[0], ay=struct.unpack('<h', bytes(c.get(PAD + 0x1E, 2)))[0],
                changed=c.get(PAD, 0x34) != before, handler=c.r32(obj))

def expect(d):
    st = math.degrees(math.atan2(d['sx'], -d['sy']))
    tgt = d['cam'] + 180 + 90 - 180 - st     # 카메라 화면위 = cam+180, rotY = 화면위 − 90 − 스틱각 … (아래에서 확인)
    tgt = d['cam'] + 90 - st
    diff = (tgt - d['rot0'] + 180) % 360 - 180
    return d['rot0'] + diff

if __name__ == '__main__':
    ok = True
    for st, stick, h in [('mc1_정지', None, None), ('mc2_위', None, None), ('mc3_왼쪽', None, None),
                         ('mc1_정지', (127, 0), None), ('mc1_정지', (0, 127), None), ('mc1_정지', (90, -90), None),
                         ('mc1_정지', (-90, 90), None), ('mc1_정지', (20, -20), None), ('mc1_정지', (127, 0), 0x8C123456)]:
        d = run(st, stick, h)
        moved = d['sx'] ** 2 + d['sy'] ** 2 >= 1024 and d['handler'] in (modern.IDLE, modern.WALK)
        if moved:
            e = expect(d); err = abs(d['rot1'] - e)
            good = err < 0.5 and d['on'] & 0xF0 == 0x10 and d['ax'] == 0 and d['ay'] == -127
        else:
            good = abs(d['rot1'] - d['rot0']) < 1e-6 and not d['changed']; e = d['rot0']; err = 0
        ok &= good
        print('%-8s 스틱(%4d,%4d) 처리 %08X 회전 %.2f → %.2f (기대 %.2f, 오차 %.2f) on %02X press %02X %s' % (
            st[:5], d['sx'], d['sy'], d['handler'], d['rot0'], d['rot1'], e, err, d['on'] & 0xFF, d['press'] & 0xFF, 'OK' if good else '✗'))
    print('전체', 'OK' if ok else '실패')
