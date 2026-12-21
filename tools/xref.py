# -*- coding: utf-8 -*-
"""1ST_READ 에서 상수(주소)를 mov.l @(disp,PC) 로 읽는 명령 찾기: python tools/xref.py 8C024AFC [앞 n] [뒤 n]"""
import sys, struct, capstone
B = 0x8C010000
d = open('work/1ST_READ_d1.bin', 'rb').read()
v = int(sys.argv[1], 16); nb = int(sys.argv[2]) if len(sys.argv) > 2 else 0; na = int(sys.argv[3]) if len(sys.argv) > 3 else 0
lits = set(i for i in range(0, len(d) - 3, 4) if struct.unpack_from('<I', d, i)[0] == v)
md = capstone.Cs(capstone.CS_ARCH_SH, capstone.CS_MODE_SH4A | capstone.CS_MODE_SHFPU | capstone.CS_MODE_LITTLE_ENDIAN)
for pc in range(0, len(d) - 1, 2):
    w = struct.unpack_from('<H', d, pc)[0]
    if w >> 12 == 0xD:
        t = ((pc + 4) & ~3) + (w & 0xFF) * 4
        if t in lits:
            print('== %08X r%d' % (B + pc, (w >> 8) & 15))
            s = pc - nb * 2
            for ins in md.disasm(d[s:pc + na * 2 + 2], B + s):
                print('   %08X %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
