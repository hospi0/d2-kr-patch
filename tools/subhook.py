# -*- coding: utf-8 -*-
r"""장면 대사 자막 훅 (2026-12-21) — 1ST_READ.BIN 에 끼울 SH-4 코드를 어셈블한다.
끼우는 곳: 메인 루프가 매 프레임 «게임 그리기(0x8C010D12) → jsr r12» 로 부르는 VSync 함수 0x8C0A0A76 의 주소 상수(0x8C010F4C)
  → 우리 hook. hook 은 자막을 그린 뒤 0x8C0A0A76 으로 뛴다(장면 끝내기 0x8C146BA0 전이라 같은 프레임에 그려짐).
코드 자리: 0x8C2CA100~ (1ST_READ 파일 0x2BA100, 0x8C2CA084~0x8C2CBCF8 은 가리키는 상수 없고 13 스테이트 모두 0 인 채움).
동작:
 1. 디스크 번호 d = [[0x8C2CE564]+4] (1~4 아니면 아무것도 안 함). 마지막으로 읽은 디스크와 다르면 load:
    처음 한 번 게임 힙(0x8C010426, 플래그 1)에서 MAXSZ 받기 → ADXF_Open 0x8C097C7C("D2KR.BIN", 0) (0x8C097D1C 는 ADXF_OpenAfs — 처음에 잘못 써 실기 실패)·GetFsizeSct·ReadNw·GetStat(3까지)·Close
    (게임 0x8C019230 과 같은 순서) → 'D2KR' 확인되면 V_OK=1. 실패해도 그 디스크는 다시 안 읽음.
 2. 스트림 칸 32개(0x8C5029E8, 간격 0x64, +0 사용 1)마다 [[+8]+8]=FAD, [+0x14]=크기 → 항목표에서 찾기.
    같은 SJ([+4])를 입력(+8)으로 쓰는 ADXT(0x8C502508, 간격 0x9C, 8개, +0 사용 1)의 +0x2C = 재생 표본 수.
    큐표에서 시작 ≤ 표본 < 끝 인 쪽을 고름(첫 번째 하나만).
 3. 글꼴 텍스처(GBIX0+i, NSH 장)가 전역 표(0x8C132B7C 검색)에 없으면 0x8C0A3BAC(PVM, 우리 texlist)로 올림.
    실패하면 그 쪽(큐)에선 다시 시도 안 함(V_FAIL). 감싸개 0x8C01944C 는 실패 때 «전부 해제»(0x8C0A4BBE)를 할 수 있어 안 씀.
 4. 글자마다 스프라이트 구조(x,y,z,w,h,색,u0,v0,_,du,dv,_,GBIX,뒤집기)를 채워 0x8C024AFC(spr, 1=반투명) 호출.
  python tools/subhook.py → work/build/1ST_READ.BIN (+ 목록 work/build/subhook.lst)"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import sh4asm, subfont

BASE = 0x8C010000
CAVE = 0x8C2CA100; CAVE_END = 0x8C2CBCF0
LIT_VSYNC = 0x8C010F4C; GAME_VSYNC = 0x8C0A0A76
NSH = 2
f2u = lambda x: struct.unpack('<I', struct.pack('<f', x))[0]


def source(maxsz):
    tex_reset = ''.join('    mov.l   r0,@(%d,r1)\n' % (12 * i + 8) for i in range(NSH))
    texarr = ''.join('    .long   NAME%d\n    .long   0x40800000\n    .long   0\n' % i for i in range(NSH))
    names = ''.join('NAME%d:\n' % i + '    .long   0\n' * 7 for i in range(NSH))
    fname = b'D2KR.BIN'.ljust(12, b'\0')
    fname_l = ''.join('    .long   0x%08X\n' % struct.unpack_from('<I', fname, i)[0] for i in range(0, 12, 4))
    return f'''
hook:
    sts.l   pr,@-r15
    mov.l   r8,@-r15
    mov.l   r9,@-r15
    mov.l   r10,@-r15
    mov.l   r11,@-r15
    mov.l   r12,@-r15
    mov.l   r13,@-r15
    mov.l   r14,@-r15
    mov.l   #0x8C2CE564,r0
    mov.l   @r0,r0
    tst     r0,r0
    bt      out
    mov.l   @(4,r0),r8
    mov     #1,r1
    cmp/ge  r1,r8
    bf      out
    mov     #4,r1
    cmp/gt  r1,r8
    bt      out
    mov.l   #V_DISC,r9
    mov.l   @r9,r0
    cmp/eq  r0,r8
    bt      loaded
    mov.l   r8,@r9
    bsr     load
    nop
loaded:
    mov.l   #V_OK,r0
    mov.l   @r0,r0
    tst     r0,r0
    bt      out
    bsr     scan
    nop
out:
    mov.l   @r15+,r14
    mov.l   @r15+,r13
    mov.l   @r15+,r12
    mov.l   @r15+,r11
    mov.l   @r15+,r10
    mov.l   @r15+,r9
    mov.l   @r15+,r8
    lds.l   @r15+,pr
    mov.l   #0x{GAME_VSYNC:08X},r0
    jmp     @r0
    nop

load:
    sts.l   pr,@-r15
    mov.l   #V_OK,r10
    mov     #0,r0
    mov.l   r0,@r10
    mov.l   #V_BUF,r11
    mov.l   @r11,r12
    tst     r12,r12
    bf      lhave
    mov.l   #0x{maxsz:X},r4
    mov.l   #0x8C010426,r0
    jsr     @r0
    mov     #1,r5
    mov     r0,r12
    mov.l   r0,@r11
    tst     r12,r12
    bt      lret
lhave:
    mov.l   #FNAME,r4
    mov.l   #0x8C097C7C,r0
    jsr     @r0
    mov     #0,r5
    mov     r0,r13
    tst     r13,r13
    bt      lret
    mov.l   #0x8C098288,r0
    jsr     @r0
    mov     r13,r4
    mov     r0,r14
    mov.l   #0x{maxsz // 2048:X},r1
    cmp/hi  r1,r14
    bt      lclose
    mov     r13,r4
    mov     r14,r5
    mov.l   #0x8C097F72,r0
    jsr     @r0
    mov     r12,r6
lwait:
    mov.l   #0x8C098314,r0
    jsr     @r0
    mov     r13,r4
    cmp/eq  #3,r0
    bt      lread
    cmp/eq  #4,r0
    bf      lwait
    bra     lclose
    nop
lread:
    mov.l   @r12,r0
    mov.l   #0x524B3244,r1
    cmp/eq  r1,r0
    bf      lclose
    mov     #1,r0
    mov.l   r0,@r10
    mov.l   @(32,r12),r0
    tst     r0,r0
    bt      lclose
    add     r12,r0
    mov.l   #0x8C0EAE44,r1
    mov.l   r0,@r1
lclose:
    mov.l   #0x8C097DC8,r0
    jsr     @r0
    mov     r13,r4
lret:
    lds.l   @r15+,pr
    rts
    nop

scan:
    sts.l   pr,@-r15
    mov.l   #V_BUF,r0
    mov.l   @r0,r14
    mov.l   #0x8C5029E8,r8
    mov     #32,r9
sl:
    mov.b   @r8,r0
    cmp/eq  #1,r0
    bf      snext
    mov.l   @(8,r8),r1
    mov.l   #0xFF000000,r2
    mov     r1,r3
    and     r2,r3
    mov.l   #0x8C000000,r2
    cmp/eq  r2,r3
    bf      snext
    mov.l   @(8,r1),r4
    mov.l   @(20,r8),r5
    mov.l   @(8,r14),r10
    add     r14,r10
    mov.l   @(12,r14),r11
    tst     r11,r11
    bt      snext
il:
    mov.l   @r10,r0
    cmp/eq  r4,r0
    bf      inext
    mov.l   @(4,r10),r0
    cmp/eq  r5,r0
    bt      ifound
inext:
    dt      r11
    bf/s    il
    add     #16,r10
    bra     snext
    nop
ifound:
    mov.l   @(4,r8),r4
    mov.l   #0x8C502508,r12
    mov     #8,r13
tl:
    mov.b   @r12,r0
    cmp/eq  #1,r0
    bf      tnext
    mov.l   @(8,r12),r0
    cmp/eq  r4,r0
    bt      tfound
tnext:
    mov.l   #0x9C,r1
    add     r1,r12
    dt      r13
    bf      tl
    bra     snext
    nop
tfound:
    mov.l   @(44,r12),r4
    mov.l   @(8,r10),r11
    add     r14,r11
    mov.l   @(12,r10),r13
    tst     r13,r13
    bt      snext
cl:
    mov.l   @r11,r0
    cmp/hs  r0,r4
    bf      cnext
    mov.l   @(4,r11),r0
    cmp/hi  r4,r0
    bt      cfound
cnext:
    dt      r13
    bf/s    cl
    add     #12,r11
snext:
    mov     #100,r0
    add     r0,r8
    dt      r9
    bf      sl
    bra     sret
    nop
cfound:
    bsr     draw
    mov     r11,r4
sret:
    lds.l   @r15+,pr
    rts
    nop

draw:
    sts.l   pr,@-r15
    mov     r4,r13
    mov     #0,r12
    mov     #0,r11
dtl:
    mov.l   #0x8C23F588,r0
    mov.l   @r0,r4
    mov.l   #0x8C23F58C,r0
    mov.l   @r0,r5
    mov.l   #0x{subfont.GBIX0:08X},r6
    add     r12,r6
    mov.l   #0x8C132B7C,r0
    jsr     @r0
    nop
    cmp/pz  r0
    bt      dtok
    mov     #1,r11
dtok:
    add     #1,r12
    mov     #{NSH},r0
    cmp/eq  r0,r12
    bf      dtl
    tst     r11,r11
    bt      dspr
    mov.l   #V_FAIL,r10
    mov.l   @r10,r0
    cmp/eq  r13,r0
    bt      dret0
    mov.l   r13,@r10
    mov.l   #TEXARR,r1
    mov     #0,r0
{tex_reset}    mov.l   @(24,r14),r4
    add     r14,r4
    mov.l   #TEXLIST,r5
    mov.l   #0x8C0A3BAC,r0
    jsr     @r0
    nop
    cmp/eq  #1,r0
    bf      dret0
dspr:
    mov.l   @(8,r13),r12
    add     r14,r12
    mov.w   @r12+,r11
    add     #-56,r15
    mov     r15,r10
    mov.l   #0x{f2u(1.0):08X},r0
    mov.l   r0,@(8,r10)
    mov.l   #0x{f2u(float(subfont.CELL)):08X},r0
    mov.l   r0,@(12,r10)
    mov.l   r0,@(16,r10)
    mov     #-1,r0
    mov.l   r0,@(20,r10)
    mov.l   #0x{f2u(subfont.CELL / subfont.TEX):08X},r0
    mov.l   r0,@(36,r10)
    mov.l   r0,@(40,r10)
    mov     #0,r0
    mov.l   r0,@(52,r10)
lline:
    tst     r11,r11
    bt      dret
    mov.w   @r12+,r8
    mov.w   @r12+,r0
    lds     r0,fpul
    float   fpul,fr4
    mov     r10,r1
    add     #4,r1
    fmov.s  fr4,@r1
    mov.w   @r12+,r9
lglyph:
    tst     r9,r9
    bt      lend
    mov.w   @r12+,r0
    extu.w  r0,r0
    shll2   r0
    shll2   r0
    mov.l   @(16,r14),r1
    add     r14,r1
    add     r0,r1
    mov.l   @r1,r0
    mov.l   r0,@(24,r10)
    mov.l   @(4,r1),r0
    mov.l   r0,@(28,r10)
    mov.l   @(8,r1),r0
    mov.l   r0,@(48,r10)
    mov.l   @(12,r1),r0
    mov.l   r0,@-r15
    lds     r8,fpul
    float   fpul,fr4
    fmov.s  fr4,@r10
    mov     r10,r4
    mov.l   #0x8C024AFC,r0
    jsr     @r0
    mov     #1,r5
    mov.l   @r15+,r0
    add     r0,r8
    bra     lglyph
    add     #-1,r9
lend:
    bra     lline
    add     #-1,r11
dret0:
    lds.l   @r15+,pr
    rts
    nop
dret:
    add     #56,r15
    lds.l   @r15+,pr
    rts
    nop
.pool
.align
V_DISC:
    .long   0
V_OK:
    .long   0
V_BUF:
    .long   0
V_FAIL:
    .long   0
TEXLIST:
    .long   TEXARR
    .long   {NSH}
TEXARR:
{texarr}{names}FNAME:
{fname_l}'''


def build(maxsz):
    src = source(maxsz)
    code = sh4asm.assemble(src, CAVE)
    sh4asm.verify(code, CAVE)
    assert CAVE + len(code) <= CAVE_END, '코드 자리 넘침 %X' % (CAVE + len(code))
    exe = bytearray(open(os.path.join(ROOT, 'work', '1ST_READ_d1.bin'), 'rb').read())
    o = CAVE - BASE
    assert not any(exe[o - 0x7C:o + len(code)]), '코드 자리가 0 이 아님'
    exe[o:o + len(code)] = code
    lo = LIT_VSYNC - BASE
    assert struct.unpack_from('<I', exe, lo)[0] == GAME_VSYNC
    struct.pack_into('<I', exe, lo, sh4asm.LABELS['hook'])
    out = os.path.join(ROOT, 'work', 'build'); os.makedirs(out, exist_ok=True)
    open(os.path.join(out, '1ST_READ.BIN'), 'wb').write(exe)
    with open(os.path.join(out, 'subhook.lst'), 'w', encoding='utf-8') as f:
        for k, v in sorted(sh4asm.LABELS.items(), key=lambda x: x[1]): f.write('%08X %s\n' % (v, k))
        for at, ln in sh4asm.LISTING: f.write('%08X  %s\n' % (at, ln))
    return exe, code, dict(sh4asm.LABELS)


if __name__ == '__main__':
    import subdata
    maxsz = subdata.build_all()
    exe, code, L = build(maxsz)
    print('훅 코드 %d B (%08X~%08X) · hook=%08X · MAXSZ %d' % (len(code), CAVE, CAVE + len(code), L['hook'], maxsz))
