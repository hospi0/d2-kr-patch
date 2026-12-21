# -*- coding: utf-8 -*-
"""받은 스테이트(work/states_raw/*.bin, flycast 풀린 것)에서 주 RAM 16MB 꺼내기. RAM 0x8C000000 = 1ST_READ 첫 256B 가 나오는 곳 −0x10000(스테이트마다 다름)."""
import os, struct
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OFF = 0xAE5B41
NAMES = ['자막훅필요', '자막훅2', '자막훅3', '자막훅4', '자막훅5', '자막훅6', '1', '설명', '세이브', '인벤토리', '폰트', '헌팅메뉴', '디스크4 무비자막필요']
class Ram:
    def __init__(self, name):
        self.name = name
        d = open(os.path.join(ROOT, 'work', 'states_raw', name + '.bin'), 'rb').read()
        e = open(os.path.join(ROOT, 'work', '1ST_READ_d1.bin'), 'rb').read(256)
        i = d.find(e); assert i > 0x10000, name
        self.base = i - 0x10000; self.b = d[self.base:self.base + 0x1000000]
    def o(self, a): return (a & 0x1FFFFFFF) - 0x0C000000
    def u32(self, a): return struct.unpack_from('<I', self.b, self.o(a))[0]
    def u16(self, a): return struct.unpack_from('<H', self.b, self.o(a))[0]
    def f32(self, a): return struct.unpack_from('<f', self.b, self.o(a))[0]
    def raw(self, a, n): return self.b[self.o(a):self.o(a) + n]
