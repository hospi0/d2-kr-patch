# -*- coding: utf-8 -*-
r"""배포 묶음 — dist/<NAME>/ : 디스크 1~4 트랙 3 xdelta + xdelta.exe + readme.txt(CP949) + 한글패치_적용.bat(CP949)
  (스타랜서 tools/make_dist.py 를 옮김, 2026-12-21)
  바뀌는 트랙: 디스크마다 트랙 3(그림·동영상·1ST_READ 자막 훅·새 파일 D2KR.BIN) — 크기 그대로, 트랙 1·2·cue 는 원본.
  검증: 원본 트랙 → xdelta 적용 → md5 = 빌드 트랙 md5 = F: 설치본.  readme «패치md5» = 결과 트랙 md5(xdelta 파일 md5 아님 — 끝에서 기계 확인).
  python tools/make_dist.py   · readme 본문 = tools/dist_readme.txt
"""
import hashlib, os, shutil, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

VER = 'v0.9'
XDELTA = r'C:\claude\utils\xdelta.exe'
DN = 'D2 - D no Shokutaku 2 (Japan) (Disc %d)'
SRCD = lambda n: os.path.join(r'D:\hospi\My Documents\한글패치\DC\dc', DN % n)           # 원본(읽기만)
OUTD = lambda n: os.path.join(ROOT, 'work', 'build', 'disc', 'd%d' % n)                     # discbuild.py 결과
INSTD = lambda n: os.path.join(r'F:\hospi\roms\dc roms', DN % n)
TRACKS = (1, 2, 3, 4)                                                                     # 여기서는 «디스크 번호»(각 디스크 트랙 3)
NAME = 'D2_KR_' + VER
TITLE = 'D2 (D의 식탁 2, 드림캐스트 일본판 4장) 한글 패치 ' + VER
tf = lambda d, t: os.path.join(d(t), (DN % t) + ' (Track 3).bin')


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest().upper()


README = open(os.path.join(HERE, 'dist_readme.txt'), encoding='utf-8').read()
BAT = r"""@echo off
chcp 949 >nul
set "XD=%~dp0xdelta.exe"
set OK=0
{body}
if "%OK%"=="0" echo   [오류] 원본 디스크의 트랙 3 파일을 이 폴더에 넣어 주세요 - readme 참고.
pause
"""
BAT1 = r"""if exist "%~dp0{bin}" (
  "%XD%" -d -f -s "%~dp0{bin}" "%~dp0{patch}" "%~dp0{kbin}"
  if errorlevel 1 (
    echo   [오류] {ebin} 패치 실패 - 원본이 다를 수 있습니다 - readme 의 원본md5 확인.
  ) else (
    echo   완료: "{kbin}"
    set OK=1
  )
)"""


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    d = os.path.join(ROOT, 'dist', NAME)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    fmt = dict(title=TITLE, line='=' * 60, name=NAME); bats = []; wants = []; pats = []
    for t in TRACKS:
        src, out = tf(SRCD, t), tf(OUTD, t); b = os.path.basename(src)
        patch = NAME + '_Disc%d_Track03.xdelta' % t; pp = os.path.join(d, patch)
        subprocess.run([XDELTA, '-e', '-9', '-B', '1073741824', '-f', '-s', src, out, pp], check=True)
        chk = os.path.join(d, '_check.bin')
        subprocess.run([XDELTA, '-d', '-f', '-B', '1073741824', '-s', src, pp, chk], check=True)
        o, want, got = md5(src), md5(out), md5(chk)
        os.remove(chk)
        assert got == want, ('패치 적용 결과가 빌드와 다름', t, got, want)
        assert md5(tf(INSTD, t)) == want, ('F: 설치본과 빌드가 다름', t)
        print('디스크 %d 트랙 3 원본md5 %s → 패치md5 %s · %s %d B' % (t, o, want, patch, os.path.getsize(pp)), flush=True)
        fmt.update({'bin%d' % t: b, 'o%d' % t: o, 'd%d' % t: want})
        bats.append(BAT1.format(bin=b, ebin=b.replace('(', '^(').replace(')', '^)'), patch=patch, kbin=b[:-4] + ' [KR].bin')); wants.append(want); pats.append(pp)   # ebin = 블록 안 echo 괄호 막기
    shutil.copy2(XDELTA, os.path.join(d, 'xdelta.exe'))
    readme = README.format(**fmt)
    for w, pp in zip(wants, pats):
        assert ('패치md5 : ' + w) in readme and md5(pp) not in readme
    open(os.path.join(d, 'readme.txt'), 'wb').write(readme.replace('\n', '\r\n').encode('cp949'))
    open(os.path.join(d, '한글패치_적용.bat'), 'wb').write(BAT.format(body='\n'.join(bats)).replace('\n', '\r\n').encode('cp949'))
    z = os.path.join(ROOT, 'dist', NAME + '.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(os.listdir(d)):
            zf.write(os.path.join(d, f), NAME + '/' + f)
    print('✅', d)
    for f in sorted(os.listdir(d)):
        print('  %-56s %12d' % (f, os.path.getsize(os.path.join(d, f))))
    print('  zip %s %d B · md5 %s' % (os.path.basename(z), os.path.getsize(z), md5(z)))


if __name__ == '__main__':
    main()
