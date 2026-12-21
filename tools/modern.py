# -*- coding: utf-8 -*-
r"""D2 모던 컨트롤(탱크 → 카메라 기준) 훅 (2026-12-21) — subhook.build() 뒤에 같은 1ST_READ 에 끼운다.
끼우는 곳: 필드 패드 과제(0x8C0EAD24~)가 패드 변환 0x8C0EA814 를 부른 뒤 꼬리 점프하는 상수 0x8C0EAE44(= 0x8C0F1E88)
  → mc_hook → 끝에 0x8C0F1E88 로 jmp. 이 과제는 필드에서만 매 프레임 돎(메뉴·이벤트에선 멈춤, 카운터 0x8C4DF224 로 확인).
게이트: 필드 과제 카운터 [0x8C4DF224] ≥ 30(진입 직후 표가 덜 찬 동안 안 돎) · 표·객체 주소 = 0x8C……이고 4의 배수 · 번호 < 65536(표 칸 주소가 RAM 안이면 됨 — 로라 번호 실측 109·4475, 이벤트 뒤 커짐 12-21) · 로라 객체 = [[0x8C2CE104] + [0x8C4DEC40]×8], 처리 함수 [obj] 가 서 있기 0x8C1B1F66 · 걷기 0x8C1B021C 일 때만.
동작: 패드 사본 0x8C4DEC48(+0x1C x, +0x1E y s16, 십자키도 ±128 로 섞여 있음)의 크기² ≥ 32² 이면
  스틱각 = atan2(x, −y)(위 0, 오른쪽 +, 도) · 카메라 화면 위 = [0x8C3A3E18]×360/65536 + 180
  목표 회전 rotY = 카메라도 + 90 − 스틱각 (로라 +0x164 float 도, 왼쪽 = 증가, 사본 정수 = (rotY+90)×65536/360)
  → +0x164 = 현재 + wrap180(목표 − 현재) · on(+8)·press(+0x10)의 방향 비트(0xF0)를 «위(0x10)»만 · 스틱 x=0, y=−127.
atan 근사: z∈[0,1] → 45z + 15.64·z(1−z) (최대 오차 약 0.2°).
레지스터: r0~r7·fr0~fr10 만 씀(r8~r14 안 건드림), pr 은 저장·복원(안에서 bsr)."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import sh4asm

BASE = 0x8C010000
CAVE2 = 0x8C2CB000; CAVE2_END = 0x8C2CBCF0
LIT = 0x8C0EAE44; ORIG = 0x8C0F1E88
IDLE, WALK = 0x8C1B1F66, 0x8C1B021C
fb = lambda x: struct.unpack('<I', struct.pack('<f', x))[0]

SRC = f'''
mc_hook:
    sts.l   pr,@-r15
    bra     mc_start
    nop
mc_x:
    bra     mc_out
    nop
mc_start:
    mov.l   #0x8C4DF224,r0
    mov.l   @r0,r0
    mov     #30,r1
    cmp/hs  r1,r0
    bf      mc_x
    mov.l   #0xFF000003,r6
    mov.l   #0x8C000000,r7
    mov.l   #0x8C2CE104,r0
    mov.l   @r0,r1
    mov     r1,r0
    and     r6,r0
    cmp/eq  r7,r0
    bf      mc_x
    mov.l   #0x8C4DEC40,r0
    mov.l   @r0,r0
    mov     #1,r5
    shll16  r5
    cmp/hs  r5,r0
    bt      mc_x
    shll2   r0
    shll    r0
    mov.l   @(r0,r1),r2
    mov     r2,r0
    and     r6,r0
    cmp/eq  r7,r0
    bf      mc_x
    mov.l   @r2,r0
    mov.l   #0x{IDLE:08X},r1
    cmp/eq  r1,r0
    bt      mc_go
    mov.l   #0x{WALK:08X},r1
    cmp/eq  r1,r0
    bf      mc_x
mc_go:
    mov.l   #0x8C4DEC48,r3
    mov.w   @(28,r3),r0
    lds     r0,fpul
    float   fpul,fr4
    mov.w   @(30,r3),r0
    lds     r0,fpul
    float   fpul,fr5
    fneg    fr5
    fmov    fr4,fr6
    fmul    fr4,fr6
    fmov    fr5,fr7
    fmul    fr5,fr7
    fadd    fr7,fr6
    mov.l   #0x{fb(32.0 * 32.0):08X},r0
    lds     r0,fpul
    fsts    fpul,fr7
    fcmp/gt fr6,fr7
    bt      mc_out
    fmov    fr4,fr0
    fabs    fr0
    fmov    fr5,fr1
    fabs    fr1
    fcmp/gt fr0,fr1
    bt      mc_small
    fmov    fr1,fr2
    fdiv    fr0,fr2
    bsr     mc_atan
    nop
    mov.l   #0x{fb(90.0):08X},r0
    lds     r0,fpul
    fsts    fpul,fr2
    fsub    fr3,fr2
    bra     mc_quad
    fmov    fr2,fr3
mc_small:
    fmov    fr0,fr2
    fdiv    fr1,fr2
    bsr     mc_atan
    nop
mc_quad:
    fldi0   fr0
    fcmp/gt fr5,fr0
    bf      mc_q2
    mov.l   #0x{fb(180.0):08X},r0
    lds     r0,fpul
    fsts    fpul,fr2
    fsub    fr3,fr2
    fmov    fr2,fr3
mc_q2:
    fcmp/gt fr4,fr0
    bf      mc_q3
    fneg    fr3
mc_q3:
    mov.l   #0x8C3A3E18,r0
    mov.l   @r0,r0
    lds     r0,fpul
    float   fpul,fr6
    mov.l   #0x{fb(360.0 / 65536.0):08X},r0
    lds     r0,fpul
    fsts    fpul,fr7
    fmul    fr7,fr6
    mov.l   #0x{fb(90.0):08X},r0
    lds     r0,fpul
    fsts    fpul,fr7
    fadd    fr7,fr6
    fsub    fr3,fr6
    mov.l   #0x164,r0
    fmov.s  @(r0,r2),fr8
    fmov    fr6,fr9
    fsub    fr8,fr9
    mov.l   #0x{fb(180.0):08X},r1
    lds     r1,fpul
    fsts    fpul,fr1
    mov.l   #0x{fb(360.0):08X},r1
    lds     r1,fpul
    fsts    fpul,fr10
    mov     #8,r4
mc_w1:
    fcmp/gt fr1,fr9
    bf      mc_w2
    fsub    fr10,fr9
    dt      r4
    bf      mc_w1
mc_w2:
    fneg    fr1
mc_w3:
    fcmp/gt fr9,fr1
    bf      mc_w4
    fadd    fr10,fr9
    dt      r4
    bf      mc_w3
mc_w4:
    fadd    fr9,fr8
    fmov.s  fr8,@(r0,r2)
    mov.l   #0xFFFFFF0F,r4
    mov     #16,r5
    mov.l   @(8,r3),r1
    and     r4,r1
    or      r5,r1
    mov.l   r1,@(8,r3)
    mov.l   @(16,r3),r1
    mov     r1,r0
    tst     #240,r0
    bt      mc_np
    and     r4,r1
    or      r5,r1
    mov.l   r1,@(16,r3)
mc_np:
    mov     #0,r0
    mov.w   r0,@(28,r3)
    mov     #-127,r0
    mov.w   r0,@(30,r3)
mc_out:
    lds.l   @r15+,pr
    mov.l   #0x{ORIG:08X},r0
    jmp     @r0
    nop
mc_atan:
    fldi1   fr3
    fsub    fr2,fr3
    fmul    fr2,fr3
    mov.l   #0x{fb(15.64):08X},r0
    lds     r0,fpul
    fsts    fpul,fr7
    fmul    fr7,fr3
    mov.l   #0x{fb(45.0):08X},r0
    lds     r0,fpul
    fsts    fpul,fr7
    fmov    fr2,fr10
    fmul    fr7,fr10
    rts
    fadd    fr10,fr3
.pool
'''


def blob():
    """12-21: MPV 작업 구역(0x8C2CA084~0x8C2CBCF8 은 CRI MPV 1.21 의 구역 — 0x8C23BBF4 설정표) 대신 D2KR.BIN 에 넣는 위치 독립 코드.
    mc_hook 이 맨 앞(+0). 자막 훅 load 가 읽기 성공 뒤 [0x8C0EAE44] = 버퍼 + 머리[+0x20] 로 바꾼다."""
    base = 0x8C000000
    code = sh4asm.assemble(SRC, base)
    sh4asm.verify(code, base)
    assert sh4asm.LABELS['mc_hook'] == base
    return code


def apply(exe):   # (옛 방식 — MPV 구역에 넣어 이어하기 진입 크래시. 쓰지 말 것)
    code = sh4asm.assemble(SRC, CAVE2)
    sh4asm.verify(code, CAVE2)
    assert CAVE2 + len(code) <= CAVE2_END, '자리 넘침'
    o = CAVE2 - BASE
    assert not any(exe[o:o + len(code)]), '모던 컨트롤 자리가 0 이 아님'
    exe[o:o + len(code)] = code
    lo = LIT - BASE
    assert struct.unpack_from('<I', exe, lo)[0] == ORIG
    struct.pack_into('<I', exe, lo, sh4asm.LABELS['mc_hook'])
    return code, dict(sh4asm.LABELS)


if __name__ == '__main__':
    exe = bytearray(open(os.path.join(ROOT, 'work', '1ST_READ_d1.bin'), 'rb').read())
    code, L = apply(exe)
    print('모던 컨트롤 코드 %d B (%08X~%08X) mc_hook=%08X' % (len(code), CAVE2, CAVE2 + len(code), L['mc_hook']))
